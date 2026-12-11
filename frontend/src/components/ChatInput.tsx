import { useId, useState, type FormEvent, type KeyboardEvent } from "react";
import { copy } from "../copy";

const MAX = 1000;

export function ChatInput({ onSend, loading }: { onSend: (q: string) => void; loading: boolean }) {
  const [text, setText] = useState("");
  const [touched, setTouched] = useState(false);
  const id = useId();
  const trimmed = text.trim();
  const problem = trimmed.length === 0 ? (touched ? copy.emptyValidation : "") : trimmed.length > MAX ? copy.longValidation : "";
  const canSend = trimmed.length > 0 && trimmed.length <= MAX && !loading;

  const submit = (e?: FormEvent) => {
    e?.preventDefault();
    setTouched(true);
    if (!canSend) return;
    onSend(trimmed);
    setText("");
    setTouched(false);
  };
  const onKey = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); submit(); }
  };

  return (
    <form onSubmit={submit} className="space-y-2">
      <label htmlFor={id} className="block text-sm font-semibold">{copy.ui.inputLabel}</label>
      <textarea id={id} className="field resize-y" rows={3} value={text} placeholder={copy.placeholder}
        onChange={(e) => setText(e.target.value)} onKeyDown={onKey}
        aria-invalid={problem ? true : undefined} aria-describedby={`${id}-help`} />
      <div className="flex items-center justify-between gap-3">
        <p id={`${id}-help`} role={problem ? "alert" : undefined} className="text-sm text-muted">
          {problem}
        </p>
        <span className="text-sm text-muted" aria-hidden="true">{trimmed.length}/{MAX}</span>
        <button type="submit" className="btn btn-primary" disabled={!canSend}>{copy.ui.send}</button>
      </div>
    </form>
  );
}
