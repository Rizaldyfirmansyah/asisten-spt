import { copy } from "../copy";
import type { Msg } from "../useChat";
import { Markdown } from "./Markdown";

function Feedback({ msg, onRate }: { msg: Msg; onRate: (key: string, id: number, v: 1 | -1) => void }) {
  if (msg.messageId === undefined) return null;
  const btn = (v: 1 | -1, glyph: string, label: string) => (
    <button type="button" className={`btn ${msg.feedback === v ? "!border-accent !bg-tint" : ""}`} aria-pressed={msg.feedback === v}
      aria-label={label} onClick={() => onRate(msg.key, msg.messageId!, v)}>
      <span aria-hidden="true">{glyph}</span>
    </button>
  );
  return <div className="mt-3 flex gap-2">{btn(1, "👍", copy.ui.helpful)}{btn(-1, "👎", copy.ui.notHelpful)}</div>;
}

function Assistant({ msg, onRate }: { msg: Msg; onRate: (key: string, id: number, v: 1 | -1) => void }) {
  const muted = msg.status === "not_found";
  return (
    <div className={`rise rounded-card border p-4 ${muted ? "border-line bg-paper" : "border-line bg-surface"}`}>
      {msg.masked && <p className="mb-2 rounded-control bg-tint px-3 py-2 text-sm">{copy.masked}</p>}
      {msg.status === "warning" && (
        <p className="mb-2 font-semibold"><span aria-hidden="true">⚠ </span>{copy.ui.warningLabel}</p>
      )}
      <Markdown text={msg.text} />
      {msg.sources && msg.sources.length > 0 && (
        <section className="mt-3 border-t border-line pt-3" aria-label={copy.ui.sources}>
          <p className="font-bold">{copy.ui.sources}</p>
          <ul className="mt-1 space-y-1 text-sm">
            {msg.sources.map((s) => (
              <li key={s.id} className="flex min-h-11 flex-wrap items-center gap-x-1">
                <span className="badge" aria-hidden="true">{s.label}</span>
                <a className="inline-flex min-h-11 items-center text-accent underline" href={s.url} target="_blank" rel="noopener noreferrer">{s.title}</a>
                <span className="text-muted"> ({copy.ui.accessed} {s.accessed})</span>
              </li>
            ))}
          </ul>
        </section>
      )}
      <Feedback msg={msg} onRate={onRate} />
    </div>
  );
}

export function ChatView({ messages, loading, onRate }: {
  messages: Msg[]; loading: boolean; onRate: (key: string, id: number, v: 1 | -1) => void;
}) {
  return (
    <div role="log" aria-live="polite" className="space-y-3">
      {messages.map((m) =>
        m.role === "user" ? (
          <div key={m.key} className="rise ml-auto w-fit max-w-[85%] whitespace-pre-wrap break-words rounded-card bg-tint px-4 py-2">
            <span className="sr-only">{copy.ui.you}: </span>{m.text}
          </div>
        ) : (
          <div key={m.key}><span className="sr-only">{copy.ui.assistant}: </span><Assistant msg={m} onRate={onRate} /></div>
        ))}
      {loading && <p role="status" className="text-muted">{copy.ui.typing}</p>}
    </div>
  );
}
