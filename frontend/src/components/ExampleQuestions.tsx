import { copy } from "../copy";

export function ExampleQuestions({ onPick, disabled }: { onPick: (q: string) => void; disabled: boolean }) {
  return (
    <ul className="grid gap-2 sm:grid-cols-2">
      {copy.examples.map((q) => (
        <li key={q}>
          <button type="button" disabled={disabled} onClick={() => onPick(q)}
            className="btn h-full w-full !px-3 !py-2 text-left font-normal">{q}</button>
        </li>
      ))}
    </ul>
  );
}
