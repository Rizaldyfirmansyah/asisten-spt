import { useCallback, useState } from "react";
import { ApiError, postChat, postFeedback } from "./api";
import type { GuideContext, Source, Status } from "./types";

export interface Msg {
  key: string; role: "user" | "assistant"; text: string;
  status?: Status; sources?: Source[]; masked?: boolean; messageId?: number; feedback?: 1 | -1;
}

const SESSION_KEY = "session_id"; // sessionStorage only; localStorage is forbidden (SRS F-08)
const readSession = (): string | null => { try { return sessionStorage.getItem(SESSION_KEY); } catch { return null; } };
const writeSession = (v: string) => { try { sessionStorage.setItem(SESSION_KEY, v); } catch { /* memory only */ } };

export function useChat() {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const send = useCallback(async (question: string, guide?: GuideContext) => {
    setError(null);
    setLoading(true);
    setMessages((m) => [...m, { key: crypto.randomUUID(), role: "user", text: question }]);
    try {
      const r = await postChat({ session_id: readSession(), question, guide_context: guide });
      writeSession(r.session_id);
      setMessages((m) => [...m, { key: crypto.randomUUID(), role: "assistant", text: r.answer, status: r.status,
        sources: r.sources, masked: r.masked, messageId: r.message_id }]);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "");
    } finally {
      setLoading(false);
    }
  }, []);

  const rate = useCallback(async (key: string, messageId: number, nilai: 1 | -1) => {
    try {
      await postFeedback(messageId, nilai);
      setMessages((m) => m.map((x) => (x.key === key ? { ...x, feedback: nilai } : x)));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "");
    }
  }, []);

  return { messages, loading, error, clearError: () => setError(null), send, rate };
}
export type Chat = ReturnType<typeof useChat>;
