import { useEffect } from "react";
import { copy } from "../copy";

export function ErrorToast({ message, onClose }: { message: string | null; onClose: () => void }) {
  useEffect(() => {
    if (message === null) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [message, onClose]);
  if (message === null) return null;
  return (
    <div role="alert" className="rise fixed inset-x-4 bottom-4 z-10 mx-auto flex max-w-xl items-start gap-3 rounded-card bg-ink p-4 text-surface">
      <p className="flex-1">{message || copy.serviceError}</p>
      <button type="button" onClick={onClose} className="btn !border-surface !bg-transparent !text-surface">{copy.ui.close}</button>
    </div>
  );
}
