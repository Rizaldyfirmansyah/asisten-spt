import { FormEvent, useCallback, useEffect, useState } from "react";
import { adminCsv, adminLogin, adminReport, ApiError } from "../api";
import { copy } from "../copy";
import type { AdminReport, Status } from "../types";

const t = copy.ui.admin;
const KEY = "admin_token"; // sessionStorage only: gone when the tab closes (no localStorage, SRS F-08)

const read = () => { try { return sessionStorage.getItem(KEY); } catch { return null; } };
const write = (v: string | null) => {
  try { v ? sessionStorage.setItem(KEY, v) : sessionStorage.removeItem(KEY); } catch { /* storage blocked: stay logged in for this page only */ }
};

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-card border border-line bg-surface p-4">
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="mt-1 text-2xl font-bold">{value}</dd>
    </div>
  );
}

function LoginForm({ onLoggedIn, notice }: { onLoggedIn: (token: string) => void; notice: string }) {
  const [password, setPassword] = useState("");
  const [error, setError] = useState(notice);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      onLoggedIn((await adminLogin(password)).token);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : copy.serviceError);
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="mx-auto max-w-sm space-y-3">
      <h1 className="text-2xl font-bold">{t.loginTitle}</h1>
      <div>
        <label htmlFor="admin-password" className="mb-1 block font-semibold">{t.password}</label>
        <input id="admin-password" type="password" autoComplete="current-password" required className="field" value={password}
               onChange={(e) => setPassword(e.target.value)} aria-describedby={error ? "admin-error" : undefined} />
      </div>
      {error && <p id="admin-error" role="alert" className="font-semibold"><span aria-hidden="true">⚠ </span>{error}</p>}
      <button type="submit" className="btn btn-primary" disabled={busy || !password}>{busy ? copy.ui.loading : t.login}</button>
    </form>
  );
}

function Report({ token, onExpired, onLogout }: { token: string; onExpired: () => void; onLogout: () => void }) {
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [report, setReport] = useState<AdminReport | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    setError("");
    adminReport(token, from, to).then(setReport).catch((e) => {
      if (e instanceof ApiError && e.status === 401) onExpired();
      else setError(e instanceof ApiError ? e.message : copy.serviceError);
    });
  }, [token, from, to, onExpired]);
  useEffect(load, []); // eslint-disable-line react-hooks/exhaustive-deps -- first load only; the filter has its own button

  async function download() {
    try {
      const url = URL.createObjectURL(await adminCsv(token, from, to));
      const a = document.createElement("a");
      a.href = url;
      a.download = "rekap-asisten-spt.csv";
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) onExpired();
      else setError(copy.serviceError);
    }
  }

  const statuses = report ? (Object.keys(t.status) as Status[]) : [];
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-2xl font-bold">{t.title}</h1>
        <button type="button" className="btn" onClick={onLogout}>{t.logout}</button>
      </div>

      <form className="flex flex-wrap items-end gap-3" onSubmit={(e) => { e.preventDefault(); load(); }}>
        <div>
          <label htmlFor="admin-from" className="mb-1 block font-semibold">{t.from}</label>
          <input id="admin-from" type="date" className="field" value={from} onChange={(e) => setFrom(e.target.value)} />
        </div>
        <div>
          <label htmlFor="admin-to" className="mb-1 block font-semibold">{t.to}</label>
          <input id="admin-to" type="date" className="field" value={to} onChange={(e) => setTo(e.target.value)} />
        </div>
        <button type="submit" className="btn btn-primary">{t.apply}</button>
        <button type="button" className="btn" onClick={download}>{t.csv}</button>
      </form>

      {error && <p role="alert" className="font-semibold"><span aria-hidden="true">⚠ </span>{error}</p>}
      {!report && !error && <p role="status">{copy.ui.loading}</p>}
      {report && report.jumlah_pertanyaan === 0 && <p>{t.empty}</p>}
      {report && report.jumlah_pertanyaan > 0 && (
        <>
          <dl className="grid gap-3 sm:grid-cols-3">
            <Stat label={t.total} value={report.jumlah_pertanyaan} />
            <Stat label={t.masked} value={report.masked_count} />
            <Stat label={`${t.feedback}: ${t.positive} / ${t.negative}`} value={`${report.umpan_balik.positif} / ${report.umpan_balik.negatif}`} />
          </dl>

          <section aria-labelledby="h-status">
            <h2 id="h-status" className="mb-2 text-xl font-bold">{t.byStatus}</h2>
            <table className="w-full border-collapse text-left">
              <thead><tr className="border-b border-line"><th scope="col" className="py-2">{t.statusCol}</th><th scope="col" className="py-2">{t.count}</th></tr></thead>
              <tbody>
                {statuses.map((s) => (
                  <tr key={s} className="border-b border-line"><th scope="row" className="py-2 font-normal">{t.status[s]}</th><td className="py-2">{report.per_status[s] ?? 0}</td></tr>
                ))}
              </tbody>
            </table>
          </section>

          <section aria-labelledby="h-lat">
            <h2 id="h-lat" className="mb-2 text-xl font-bold">{t.latency}</h2>
            <dl className="grid gap-3 sm:grid-cols-3">
              <Stat label={t.median} value={report.latensi_ms.median} />
              <Stat label={t.p90} value={report.latensi_ms.p90} />
              <Stat label={t.mean} value={report.latensi_ms.rata_rata} />
            </dl>
          </section>

          <section aria-labelledby="h-src">
            <h2 id="h-src" className="mb-2 text-xl font-bold">{t.sources}</h2>
            <table className="w-full border-collapse text-left">
              <thead><tr className="border-b border-line"><th scope="col" className="py-2">{t.source}</th><th scope="col" className="py-2">{t.count}</th></tr></thead>
              <tbody>
                {report.sumber_teratas.map((s) => (
                  <tr key={s.id} className="border-b border-line"><th scope="row" className="py-2 font-normal">{s.id}</th><td className="py-2">{s.jumlah}</td></tr>
                ))}
              </tbody>
            </table>
          </section>
        </>
      )}
    </div>
  );
}

export function AdminPage() {
  const [token, setToken] = useState<string | null>(read);
  const [notice, setNotice] = useState("");
  const logout = useCallback(() => { write(null); setToken(null); }, []);
  const expired = useCallback(() => { write(null); setToken(null); setNotice(t.expired); }, []);

  if (!token) return <LoginForm notice={notice} onLoggedIn={(tk) => { write(tk); setNotice(""); setToken(tk); }} />;
  return <Report token={token} onExpired={expired} onLogout={logout} />;
}
