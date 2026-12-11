import { Children, type ReactNode } from "react";
import ReactMarkdown, { type Components } from "react-markdown";
import rehypeSanitize from "rehype-sanitize";

/** [S1] markers become small badges (SRS §10.2). Only plain text nodes are touched. */
function withBadges(children: ReactNode): ReactNode {
  return Children.map(children, (c) =>
    typeof c !== "string" ? c : c.split(/(\[S\d+\])/g).map((part, i) => {
      const m = /^\[S(\d+)\]$/.exec(part);
      return m ? <span key={i} className="badge" aria-label={`Sumber ${m[1]}`}>S{m[1]}</span> : part;
    }));
}

const components: Components = {
  p: ({ children }) => <p>{withBadges(children)}</p>,
  li: ({ children }) => <li>{withBadges(children)}</li>,
  ol: ({ children }) => <ol className="steps">{children}</ol>,
  a: ({ href, children }) => <a href={href} target="_blank" rel="noopener noreferrer">{children}</a>,
};

export function Markdown({ text }: { text: string }) {
  return <div className="answer"><ReactMarkdown rehypePlugins={[rehypeSanitize]} components={components}>{text}</ReactMarkdown></div>;
}
