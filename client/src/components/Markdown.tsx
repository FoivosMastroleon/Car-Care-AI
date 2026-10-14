import ReactMarkdown from "react-markdown";

const Markdown = ({ children }: { children: string }) => (
  <ReactMarkdown
    components={{
      p: ({ children }) => <p className="mb-2 last:mb-0 leading-relaxed">{children}</p>,
      ul: ({ children }) => <ul className="mb-2 list-disc space-y-1 pl-5 marker:text-brand-400">{children}</ul>,
      ol: ({ children }) => <ol className="mb-2 list-decimal space-y-1 pl-5 marker:text-brand-400">{children}</ol>,
      strong: ({ children }) => <strong className="font-semibold text-fg">{children}</strong>,
      h1: ({ children }) => <p className="mb-2 font-semibold text-fg">{children}</p>,
      h2: ({ children }) => <p className="mb-2 font-semibold text-fg">{children}</p>,
      h3: ({ children }) => <p className="mb-2 font-semibold text-fg">{children}</p>,
      a: ({ children, href }) => (
        <a href={href} target="_blank" rel="noreferrer" className="link underline">
          {children}
        </a>
      ),
      code: ({ children }) => (
        <code className="rounded bg-surface-3 px-1 py-0.5 text-[0.9em] text-brand-300">{children}</code>
      ),
    }}
  >
    {children}
  </ReactMarkdown>
);

export default Markdown;
