"""F-01 RAG pipeline in the fixed order of SRS §3. Used by the API and by eval/answers.py.

Privacy (F-06/NF-03): the raw question never leaves this function unmasked and is never logged.
"""
import asyncio
import json
import re
import time
import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import messages
from app.citations import build_sources, check_citations
from app.errors import AppError
from app.llm import LLMUnavailable
from app.masking import mask
from app.models import LangkahPanduan, Pesan, Sesi
from app.prompt import SYSTEM_PROMPT, build_user_message

NOT_FOUND_PHRASE = "tidak ditemukan pada sumber resmi"
REFUSAL_WINDOW = 160  # a real refusal opens the answer (prompt rule 3); the phrase later on is only a trailing hedge


_HONORIFIC = r"(?:\s+(?:kak|kakak|min|mimin|admin|bang|mas|mbak|pak|bu|bot|asisten|ya|yaa|nih|deh|banyak))*"
_GREETING = re.compile(r"^(?:halo+|hallo+|hai+|hi+|hello+|hey+|helo+|permisi|assalamu ?alaikum|salam|p|tes|test|"
                       r"(?:selamat\s+)?(?:pagi|siang|sore|malam))" + _HONORIFIC + r"$")
_THANKS = re.compile(r"^(?:(?:oke?|ok|baik|sip|siap|mantap)\s+)?(?:terima\s*kasih|makasih+|makasi+|thanks?|thank\s+you|thx|tq|"
                     r"oke?|ok|sip|siap|mantap|baik)" + _HONORIFIC + r"$")


def smalltalk_reply(text: str) -> str | None:
    """Greeting or thanks with nothing else in it -> fixed friendly reply (no retrieval, no LLM). Anything longer goes to RAG."""
    t = " ".join(re.sub(r"[^\w\s']", " ", text.lower()).split())
    if _GREETING.match(t):
        return messages.GREETING
    if _THANKS.match(t):
        return messages.THANKS
    return None


def is_refusal(answer: str) -> bool:
    """F-03: the LLM refused iff the phrase opens the answer. A cited answer ending with a hedge stays an answer."""
    return NOT_FOUND_PHRASE in answer.lower()[:REFUSAL_WINDOW]


@dataclass
class Deps:
    settings: object
    engine: object
    embedder: object
    retriever: object
    llm: object


@dataclass
class Result:
    response: dict
    contexts: list[str]


def _valid_uuid4(v: str | None) -> bool:
    try:
        return v is not None and uuid.UUID(v).version == 4
    except ValueError:
        return False


def _history(db: Session, sid: str, turns: int) -> list[dict]:
    """F-08: last `turns` user+assistant pairs, excluding not_found answers."""
    answers = db.scalars(select(Pesan).where(Pesan.sesi_id == sid, Pesan.peran == "assistant", Pesan.status != "not_found")
                         .order_by(Pesan.id.desc()).limit(turns)).all()
    out: list[dict] = []
    for a in reversed(answers):
        u = db.scalar(select(Pesan).where(Pesan.sesi_id == sid, Pesan.peran == "user", Pesan.id < a.id)
                      .order_by(Pesan.id.desc()).limit(1))
        if u:
            out += [{"role": "user", "content": u.isi_tersamar}, {"role": "assistant", "content": a.isi_tersamar}]
    return out


async def run_pipeline(deps: Deps, question: str, session_id: str | None = None, guide=None, persist: bool = True) -> Result:
    t0 = time.perf_counter()
    s = deps.settings
    q = (question or "").strip()  # 1. trim + validate
    if not q:
        raise AppError(422, "VALIDATION_ERROR", messages.EMPTY_QUESTION)
    if len(q) > s.MAX_QUESTION_CHARS:
        raise AppError(422, "VALIDATION_ERROR", messages.LONG_QUESTION)

    step = None  # F-05
    if guide is not None:
        with Session(deps.engine) as db:
            row = db.scalar(select(LangkahPanduan).where(LangkahPanduan.panduan_id == guide.guide_id,
                                                         LangkahPanduan.urutan == guide.step))
            if row is None:
                raise AppError(404, "NOT_FOUND", "Panduan atau langkah tidak ditemukan.")
            step = (row.urutan, row.judul, row.isi)

    mq, masked = mask(q)  # 2. masking
    del q  # raw text must not be used past this point

    sid = session_id if _valid_uuid4(session_id) else str(uuid.uuid4())  # 3. session + user message
    history: list[dict] = []
    g_id, g_step = (guide.guide_id, guide.step) if guide else (None, None)
    if persist:
        with Session(deps.engine) as db:
            if db.get(Sesi, sid) is None:
                db.add(Sesi(id=sid))
            history = _history(db, sid, s.HISTORY_TURNS)
            db.add(Pesan(sesi_id=sid, peran="user", isi_tersamar=mq, masked=int(masked), guide_id=g_id, guide_step=g_step))
            db.commit()

    smalltalk = None if step else smalltalk_reply(mq)
    chunks: list = []
    if smalltalk is None:
        qtext = f"{step[1]}. {mq}" if step else mq  # 4-5. query + retrieve
        chunks = await asyncio.to_thread(deps.retriever.retrieve, qtext, s.TOP_K, s.CHROMA_COLLECTION)
    top = max((c.score for c in chunks), default=0.0)  # best dense cosine, whatever the fused order

    if smalltalk is not None:  # greeting/thanks only: friendly fixed reply, nothing to cite
        status, answer, sources = "answered", smalltalk, []
    elif not chunks or top < s.SCORE_THRESHOLD:  # 6. below tau: LLM is NOT called
        status, answer, sources = "not_found", messages.NOT_FOUND, []
    else:  # 7. LLM
        msgs = history + [{"role": "user", "content": build_user_message(chunks, mq, step)}]
        try:
            answer = await deps.llm.generate(SYSTEM_PROMPT, msgs, temperature=s.TEMPERATURE,
                                             max_tokens=s.MAX_ANSWER_TOKENS, timeout_s=s.LLM_TIMEOUT_S)
        except LLMUnavailable:
            raise AppError(503, "LLM_UNAVAILABLE", messages.SERVICE_ERROR) from None
        if is_refusal(answer):  # F-03: LLM refused
            status, sources = "not_found", []
        else:  # 8. citations
            valid, cited = check_citations(answer, len(chunks))
            if valid:
                status, sources = "answered", build_sources(chunks, cited)
            else:
                status = "warning"
                answer = f"{answer}\n\n{messages.CITATION_WARNING}"
                sources = build_sources(chunks, list(range(1, len(chunks) + 1)))

    latency = int((time.perf_counter() - t0) * 1000)
    mid = None
    if persist:  # 9. store assistant message
        with Session(deps.engine) as db:
            m = Pesan(sesi_id=sid, peran="assistant", isi_tersamar=answer, sumber_json=json.dumps(sources, ensure_ascii=False),
                      skor_teratas=top, status=status, masked=int(masked), guide_id=g_id, guide_step=g_step, latensi_ms=latency)
            db.add(m)
            db.commit()
            mid = m.id
    return Result({"session_id": sid, "message_id": mid, "status": status, "answer": answer, "sources": sources,
                   "masked": masked, "top_score": round(top, 4), "latency_ms": latency}, [c.text for c in chunks])
