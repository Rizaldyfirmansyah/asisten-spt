import { copy } from "../copy";

// Always visible on every route, not dismissible (SRS §10.2).
export function DisclaimerBanner() {
  return <p role="note" className="bg-tint px-4 py-2 text-sm text-ink">{copy.disclaimer}</p>;
}
