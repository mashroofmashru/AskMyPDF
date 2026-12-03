import { useEffect, useMemo, useRef, useState } from "react";
import { ApiError } from "../lib/api";
import { messageForErrorCode } from "../lib/messages";
import { streamChat, type ChatHistoryTurn } from "../lib/sse";
import type { ChatMessage, Source } from "../types";
import { MessageBubble } from "./MessageBubble";

const HISTORY_TURNS = 5;
const FALLBACK_STARTERS = ["Summarise this document", "What are the key findings?"];

interface Props {
  documentId: string;
  summary: string;
  starters: string[];
  onCite: (page: number, source: Source | undefined) => void;
}

function newId(): string {
  return Math.random().toString(36).slice(2) + Date.now().toString(36);
}

export function ChatPanel({ documentId, summary, starters, onCite }: Props) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => () => abortRef.current?.abort(), []);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const suggestions = useMemo(() => (starters.length > 0 ? starters : FALLBACK_STARTERS), [starters]);

  function patchAssistant(id: string, patch: (message: ChatMessage) => ChatMessage) {
    setMessages((current) => current.map((m) => (m.id === id ? patch(m) : m)));
  }

  async function ask(question: string) {
    const trimmed = question.trim();
    if (!trimmed || busy) return;

    // Build history from completed turns only, taken before this question is added.
    const history: ChatHistoryTurn[] = messages
      .filter((m) => !m.error && !m.streaming && m.content)
      .slice(-HISTORY_TURNS * 2)
      .map((m) => ({ role: m.role, content: m.content }));

    const assistantId = newId();
    setMessages((current) => [
      ...current,
      { id: newId(), role: "user", content: trimmed },
      { id: assistantId, role: "assistant", content: "", streaming: true },
    ]);
    setInput("");
    setBusy(true);

    const controller = new AbortController();
    abortRef.current = controller;
    try {
      await streamChat(
        { document_id: documentId, question: trimmed, history },
        {
          onSources: ({ sources }) => patchAssistant(assistantId, (m) => ({ ...m, sources })),
          onToken: (text) => patchAssistant(assistantId, (m) => ({ ...m, content: m.content + text })),
          onDone: ({ citation_map }) =>
            patchAssistant(assistantId, (m) => ({ ...m, citationMap: citation_map, streaming: false })),
          onError: (message) => patchAssistant(assistantId, (m) => ({ ...m, error: message, streaming: false })),
        },
        controller.signal,
      );
    } catch (error) {
      if (!controller.signal.aborted) {
        const message = error instanceof ApiError ? error.message : messageForErrorCode("api_failure");
        patchAssistant(assistantId, (m) => ({ ...m, error: message, streaming: false }));
      }
    } finally {
      patchAssistant(assistantId, (m) => ({ ...m, streaming: false }));
      setBusy(false);
      abortRef.current = null;
    }
  }

  function handleCite(message: ChatMessage, page: number) {
    // Prefer the exact chunk from the citation map. Fall back to any retrieved chunk on that page,
    // which covers clicks during streaming (before `done`) and pages missing from the map.
    const chunkId = message.citationMap?.[String(page)]?.[0];
    const source =
      message.sources?.find((s) => s.chunk_id === chunkId) ?? message.sources?.find((s) => s.page === page);
    onCite(page, source);
  }

  return (
    <div className="flex h-full min-h-0 flex-col bg-canvas">
      <div ref={scrollRef} className="min-h-0 flex-1 space-y-5 overflow-y-auto px-5 py-5">
        {summary && messages.length === 0 && (
          <div className="rounded-xl border border-line bg-white p-5 text-sm leading-relaxed text-ink-muted">
            <p className="mb-2 font-mono text-[11px] uppercase tracking-[0.14em] text-ink-subtle">About this document</p>
            <p>{summary}</p>
          </div>
        )}

        {messages.length === 0 && (
          <div className="space-y-2">
            <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-ink-subtle">Try asking</p>
            <div className="flex flex-wrap gap-2">
              {suggestions.map((question) => (
                <button
                  key={question}
                  onClick={() => void ask(question)}
                  disabled={busy}
                  className="rounded-lg border border-line bg-white px-3 py-2 text-left text-sm text-ink-muted transition hover:border-neutral-300 hover:text-ink disabled:opacity-50"
                >
                  {question}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((message) => (
          <MessageBubble key={message.id} message={message} onCite={(page) => handleCite(message, page)} />
        ))}
      </div>

      <form
        className="flex items-end gap-2 border-t border-line bg-white p-3"
        onSubmit={(event) => {
          event.preventDefault();
          void ask(input);
        }}
      >
        <textarea
          value={input}
          onChange={(event) => setInput(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              void ask(input);
            }
          }}
          rows={1}
          maxLength={2000}
          placeholder="Ask a question about this document…"
          className="max-h-32 min-h-[2.75rem] flex-1 resize-none rounded-lg border border-line bg-white px-3.5 py-2.5 text-sm text-ink placeholder:text-ink-subtle focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20"
          aria-label="Your question"
        />
        <button
          type="submit"
          disabled={busy || !input.trim()}
          className="h-[2.75rem] rounded-lg bg-ink px-4 text-sm font-medium text-white transition hover:bg-neutral-800 disabled:opacity-40"
        >
          {busy ? "…" : "Ask"}
        </button>
      </form>
    </div>
  );
}
