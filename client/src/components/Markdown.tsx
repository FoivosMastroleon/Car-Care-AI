import ReactMarkdown from "react-markdown";

const Markdown = ({ children }: { children: string }) => (
  <ReactMarkdown
    components={{
      p: ({ children }) => <p className="mb-2 last:mb-0">{children}</p>,
      ul: ({ children }) => <ul className="list-disc pl-5 mb-2 space-y-1">{children}</ul>,
      ol: ({ children }) => <ol className="list-decimal pl-5 mb-2 space-y-1">{children}</ol>,
      strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
      h1: ({ children }) => <p className="font-semibold mb-2">{children}</p>,
      h2: ({ children }) => <p className="font-semibold mb-2">{children}</p>,
      h3: ({ children }) => <p className="font-semibold mb-2">{children}</p>,
      a: ({ children, href }) => (
        <a href={href} target="_blank" rel="noreferrer" className="text-brand-600 underline">
          {children}
        </a>
      ),
      code: ({ children }) => <code className="bg-slate-100 rounded px-1 text-[0.9em]">{children}</code>,
    }}
  >
    {children}
  </ReactMarkdown>
);

export default Markdown;
