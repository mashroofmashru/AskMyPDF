import ReactMarkdown from "react-markdown";
import type { ChatMessage } from "../types";

interface Props {
  message: ChatMessage;
  onCite: (page: number) => void;
}

/** Turns [p. N] into a link that the markdown renderer can map to a clickable chip. */
function withCitationLinks(content: string): string {
  return content.replace(/\[p\.\s*(\d+)\]/g, (_match, page: string) => `[p. ${page}](#cite-${page})`);
}

export function MessageBubble({ message, onCite }: Props) {
  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[80%] rounded-xl rounded-br-sm bg-ink px-4 py-2.5 text-sm leading-relaxed text-white">
          {message.content}
        </div>
      </div>
    );
  }

  return (
    <div className="flex justify-start">
      <div className="max-w-[90%] rounded-xl rounded-bl-sm border border-line bg-white px-4 py-3 text-sm leading-relaxed text-ink">
        {message.error ? (
          <p className="text-red-700">{message.error}</p>
        ) : message.content ? (
          <div className="prose prose-sm prose-neutral max-w-none prose-p:my-2 prose-ul:my-2 prose-li:my-0.5">
            <ReactMarkdown
              components={{
                a: ({ href, children }) => {
                  const match = href?.match(/^#cite-(\d+)$/);
                  if (!match) {
                    return (
                      <a href={href} target="_blank" rel="noreferrer" className="text-accent underline underline-offset-2">
                        {children}
                      </a>
                    );
                  }
                  const page = Number(match[1]);
                  return (
                    <button
                      type="button"
                      onClick={() => onCite(page)}
                      className="mx-0.5 inline-flex items-center rounded-md bg-accent-soft px-1.5 py-px font-mono text-[11px] font-medium text-accent ring-1 ring-accent/20 transition hover:bg-indigo-100"
                      title={`Show page ${page} in the PDF`}
                    >
                      p. {page}
                    </button>
                  );
                },
              }}
            >
              {withCitationLinks(message.content)}
            </ReactMarkdown>
          </div>
        ) : (
          <p className="text-ink-subtle">Thinking…</p>
        )}
        {message.streaming && message.content && <span className="ml-0.5 animate-pulse text-accent">▍</span>}
      </div>
    </div>
  );
}
