import { copy } from "./copy";
import type { AdminReport, ChatResponse, GuideContext, GuideDetail, GuideSummary } from "./types";

export class ApiError extends Error {
  constructor(message: string, readonly status = 0) {
    super(message);
  }
}

// Empty = same origin (Nginx proxies /api). Set when the frontend is hosted apart from the API, e.g. on cPanel.
const API_BASE: string = import.meta.env.VITE_API_URL ?? "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(API_BASE + path, { ...init, headers: { "Content-Type": "application/json", ...init?.headers } });
  } catch {
    throw new ApiError(copy.serviceError); // network down
  }
  if (!res.ok) {
    let message: string = copy.serviceError;
    try {
      message = (await res.json()).error.message ?? message; // backend messages are already the fixed PRD texts
    } catch { /* keep default */ }
    throw new ApiError(message, res.status);
  }
  return res.json() as Promise<T>;
}

export const postChat = (body: { session_id: string | null; question: string; guide_context?: GuideContext }) =>
  request<ChatResponse>("/api/chat", { method: "POST", body: JSON.stringify(body) });
export const getGuides = () => request<GuideSummary[]>("/api/guides");
export const getGuide = (id: string) => request<GuideDetail>(`/api/guides/${encodeURIComponent(id)}`);
export const postFeedback = (message_id: number, nilai: 1 | -1) =>
  request<{ ok: boolean }>("/api/feedback", { method: "POST", body: JSON.stringify({ message_id, nilai }) });

// Admin (F-11). The session token comes from POST /api/admin/login and is sent as a Bearer header.
const auth = (token: string) => ({ Authorization: `Bearer ${token}` });
const range = (from: string, to: string) => {
  const q = new URLSearchParams();
  if (from) q.set("from", from);
  if (to) q.set("to", to);
  return q.toString();
};
export const adminLogin = (password: string) =>
  request<{ token: string; expires_in: number }>("/api/admin/login", { method: "POST", body: JSON.stringify({ password }) });
export const adminReport = (token: string, from: string, to: string) =>
  request<AdminReport>(`/api/admin/report?${range(from, to)}`, { headers: auth(token) });
export async function adminCsv(token: string, from: string, to: string): Promise<Blob> {
  const res = await fetch(`${API_BASE}/api/admin/report?${range(from, to)}${from || to ? "&" : ""}format=csv`, { headers: auth(token) });
  if (!res.ok) throw new ApiError(copy.serviceError, res.status);
  return res.blob();
}
