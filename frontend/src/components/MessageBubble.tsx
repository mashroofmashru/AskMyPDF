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
        <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-indigo-600 px-4 py-2 text-white">{message.content}</div>
      </div>
    );
  }

  return (
    <div className="flex justify-start">
      <div className="max-w-[90%] rounded-2xl rounded-bl-sm border border-slate-200 bg-white px-4 py-3 text-slate-800 shadow-sm">
        {message.error ? (
          <p className="text-red-700">{message.error}</p>
        ) : message.content ? (
          <div className="prose prose-sm max-w-none prose-p:my-2 prose-ul:my-2">
            <ReactMarkdown
              components={{
                a: ({ href, children }) => {
                  const match = href?.match(/^#cite-(\d+)$/);
                  if (!match) {
                    return (
                      <a href={href} target="_blank" rel="noreferrer" className="text-indigo-700 underline">
                        {children}
                      </a>
                    );
                  }
                  const page = Number(match[1]);
                  return (
                    <button
                      type="button"
                      onClick={() => onCite(page)}
                      className="mx-0.5 inline-flex items-center rounded-md bg-indigo-50 px-1.5 py-0.5 text-xs font-medium text-indigo-700 ring-1 ring-indigo-200 hover:bg-indigo-100"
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
          <p className="text-slate-400">Thinking…</p>
        )}
        {message.streaming && message.content && <span className="ml-0.5 animate-pulse text-indigo-500">▍</span>}
      </div>
    </div>
  );
}
