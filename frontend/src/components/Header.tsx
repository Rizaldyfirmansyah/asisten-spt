import { NavLink } from "react-router-dom";
import { copy } from "../copy";

const tab = ({ isActive }: { isActive: boolean }) =>
  `inline-flex min-h-11 items-center px-3 font-semibold hover:underline ${isActive ? "border-b-2 border-accent text-ink" : "text-muted"}`;

export function Header() {
  return (
    <header className="border-b border-line bg-surface">
      <div className="mx-auto flex max-w-3xl flex-wrap items-center justify-between gap-x-6 px-4">
        <p className="py-2 font-serif text-xl font-bold">{copy.ui.brand}</p>
        <nav aria-label={copy.ui.navLabel} className="flex">
          <NavLink to="/" end className={tab}>{copy.ui.tabChat}</NavLink>
          <NavLink to="/panduan" className={tab}>{copy.ui.tabGuide}</NavLink>
        </nav>
      </div>
    </header>
  );
}
