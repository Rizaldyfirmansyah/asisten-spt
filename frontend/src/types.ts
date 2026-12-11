export type Status = "answered" | "not_found" | "warning";
export interface Source { label: string; id: string; title: string; url: string; accessed: string }
export interface ChatResponse {
  session_id: string; message_id: number; status: Status; answer: string; sources: Source[];
  masked: boolean; top_score: number; latency_ms: number;
}
export interface GuideSummary { id: number; judul: string; deskripsi: string; jumlah_langkah: number }
export interface GuideStep { urutan: number; judul: string; isi: string; sumber: { id: string; title: string; url: string; accessed: string } }
export interface GuideDetail { id: number; judul: string; deskripsi: string; langkah: GuideStep[]; ringkasan: string[] }
export interface GuideContext { guide_id: number; step: number }
export interface AdminReport {
  periode: { from: string | null; to: string | null };
  jumlah_pertanyaan: number;
  per_status: Partial<Record<Status, number>>;
  latensi_ms: { median: number; p90: number; rata_rata: number };
  sumber_teratas: { id: string; jumlah: number }[];
  umpan_balik: { positif: number; negatif: number };
  masked_count: number;
}
