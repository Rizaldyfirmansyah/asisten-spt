import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { getGuide } from "../api";
import { ErrorToast } from "../components/ErrorToast";
import { GuideChatPanel } from "../components/GuideChatPanel";
import { Markdown } from "../components/Markdown";
import { copy } from "../copy";
import type { GuideDetail } from "../types";
import { useChat } from "../useChat";

export function GuideStepperPage() {
  const { id = "" } = useParams();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const chat = useChat();
  const [guide, setGuide] = useState<GuideDetail | null>(null);
  const [failed, setFailed] = useState(false);
  const [reached, setReached] = useState(1);
  const [asking, setAsking] = useState(false);
  const [checked, setChecked] = useState<Set<number>>(new Set());
  const askButton = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLElement>(null);

  const load = useCallback(() => {
    setFailed(false);
    getGuide(id).then(setGuide).catch(() => setFailed(true));
  }, [id]);
  useEffect(load, [load]);

  const total = guide?.langkah.length ?? 0;
  const step = Math.min(Math.max(parseInt(params.get("langkah") ?? "1", 10) || 1, 1), Math.max(total, 1)); // clamp to 1..N (BB-06)
  useEffect(() => setReached((r) => Math.max(r, step)), [step]);
  useEffect(() => { if (asking) panel.current?.querySelector("textarea")?.focus(); }, [asking]);

  const go = (n: number) => navigate(`/panduan/${id}?langkah=${Math.min(Math.max(n, 1), total)}`);
  const closePanel = () => { setAsking(false); askButton.current?.focus(); };

  if (failed) return <div role="alert"><p>{copy.ui.guideError}</p><button type="button" className="btn mt-2" onClick={load}>{copy.ui.retry}</button></div>;
  if (guide === null) return <p role="status">{copy.ui.loading}</p>;
  if (total === 0) return <p>{copy.ui.guideEmpty}</p>;

  const cur = guide.langkah[step - 1];
  return (
    <div>
      <p className="mb-1 text-sm"><Link className="text-accent underline" to="/panduan">{copy.ui.tabGuide}</Link></p>
      <h1 className="text-2xl font-bold">{guide.judul}</h1>
      <p className="mt-2 font-semibold">{copy.ui.stepOf(step, total)}</p>
      <div role="progressbar" aria-label={copy.ui.progress} aria-valuemin={1} aria-valuemax={total} aria-valuenow={step}
        className="mt-1 h-2 overflow-hidden rounded-control bg-line">
        <div className="h-full bg-accent transition-[width] duration-150" style={{ width: `${(step / total) * 100}%` }} />
      </div>

      <div className="mt-6 grid gap-6 md:grid-cols-[14rem_1fr]">
        <nav aria-label={copy.ui.stepList}>
          <ol className="space-y-1">
            {guide.langkah.map((s) => (
              <li key={s.urutan}>
                <Link to={`/panduan/${id}?langkah=${s.urutan}`} aria-current={s.urutan === step ? "step" : undefined}
                  className={`flex min-h-11 items-center gap-2 rounded-control px-2 hover:underline ${s.urutan === step ? "bg-tint font-bold" : ""}`}>
                  <span className="w-5 shrink-0 text-accent" aria-hidden="true">{s.urutan < reached ? "✓" : ""}</span>
                  <span>{s.urutan}. {s.judul}</span>
                  {s.urutan < reached && <span className="sr-only">({copy.ui.stepDone})</span>}
                </Link>
              </li>
            ))}
          </ol>
        </nav>

        <article>
          <h2 className="font-serif text-xl font-bold"><span className="mr-2 text-3xl text-accent" aria-hidden="true">{cur.urutan}</span>{cur.judul}</h2>
          <Markdown text={cur.isi} />
          <p className="mt-3 text-sm">
            {copy.ui.sources}: <a className="text-accent underline" href={cur.sumber.url} target="_blank" rel="noopener noreferrer">{cur.sumber.title}</a>
            <span className="text-muted"> ({copy.ui.accessed} {cur.sumber.accessed})</span>
          </p>

          {step === total && (
            <section className="mt-6 rounded-card border border-line bg-surface p-4">
              <h2 className="text-lg font-bold">{copy.ui.summary}</h2>
              <fieldset className="mt-2">
                <legend className="font-semibold">{copy.ui.checklist}</legend>
                <ul className="mt-1 space-y-1">
                  {guide.ringkasan.map((item, i) => (
                    <li key={i}>
                      <label className="flex min-h-11 items-start gap-2 py-2">
                        <input type="checkbox" className="mt-1.5 size-5 accent-accent" checked={checked.has(i)}
                          onChange={() => setChecked((c) => { const n = new Set(c); n.has(i) ? n.delete(i) : n.add(i); return n; })} />
                        <span>{item}</span>
                      </label>
                    </li>
                  ))}
                </ul>
              </fieldset>
            </section>
          )}

          <div className="mt-6 flex flex-wrap gap-2">
            <button type="button" className="btn" disabled={step <= 1} onClick={() => go(step - 1)}>{copy.ui.prev}</button>
            <button type="button" ref={askButton} className="btn" aria-expanded={asking} onClick={() => setAsking((a) => !a)}>{copy.ui.askStep}</button>
            <button type="button" className="btn btn-primary" disabled={step >= total} onClick={() => go(step + 1)}>{copy.ui.next}</button>
          </div>

          {asking && <GuideChatPanel ref={panel} chat={chat} guideId={guide.id} step={step} onClose={closePanel} />}
        </article>
      </div>
      <ErrorToast message={chat.error} onClose={chat.clearError} />
    </div>
  );
}
