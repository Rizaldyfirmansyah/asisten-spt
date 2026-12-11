import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getGuides } from "../api";
import { copy } from "../copy";
import type { GuideSummary } from "../types";

export function GuideListPage() {
  const [guides, setGuides] = useState<GuideSummary[] | null>(null);
  const [failed, setFailed] = useState(false);
  const load = useCallback(() => {
    setFailed(false);
    getGuides().then(setGuides).catch(() => setFailed(true));
  }, []);
  useEffect(load, [load]);

  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">{copy.ui.tabGuide}</h1>
      {failed ? (
        <div role="alert"><p>{copy.ui.guideError}</p><button type="button" className="btn mt-2" onClick={load}>{copy.ui.retry}</button></div>
      ) : guides === null ? <p role="status">{copy.ui.loading}</p>
      : guides.length === 0 ? <p>{copy.ui.guideEmpty}</p>
      : (
        <ul className="space-y-3">
          {guides.map((g) => (
            <li key={g.id}>
              <Link to={`/panduan/${g.id}`} className="block rounded-card border border-line bg-surface p-4 hover:border-accent hover:underline">
                <h2 className="text-xl font-bold">{g.judul}</h2>
                <p className="mt-1 text-muted no-underline">{g.deskripsi}</p>
                <p className="mt-2 text-sm font-semibold">{copy.ui.stepsCount(g.jumlah_langkah)}</p>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
