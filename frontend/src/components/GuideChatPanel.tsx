import { forwardRef, type KeyboardEvent } from "react";
import { copy } from "../copy";
import type { Chat } from "../useChat";
import { ChatInput } from "./ChatInput";
import { ChatView } from "./ChatView";

/** Panel below the step content. Closing it never touches the current step (BB-07). */
export const GuideChatPanel = forwardRef<HTMLElement, { chat: Chat; guideId: number; step: number; onClose: () => void }>(
  ({ chat, guideId, step, onClose }, ref) => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    return (
      <section ref={ref} onKeyDown={onKey} aria-labelledby="ask-step" className="rise mt-6 rounded-card border border-line bg-surface p-4">
        <div className="mb-3 flex items-center justify-between gap-3">
          <h2 id="ask-step" className="text-lg font-bold">{copy.ui.askStep}</h2>
          <button type="button" className="btn" onClick={onClose}>{copy.ui.close}</button>
        </div>
        <ChatView messages={chat.messages} loading={chat.loading} onRate={chat.rate} />
        <div className="mt-3">
          <ChatInput loading={chat.loading} onSend={(q) => chat.send(q, { guide_id: guideId, step })} />
        </div>
      </section>
    );
  });
