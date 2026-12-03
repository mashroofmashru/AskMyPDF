import { API_BASE, ApiError } from "./api";
import type { Source } from "../types";

export interface ChatHistoryTurn {
  role: "user" | "assistant";
  content: string;
}

export interface ChatHandlers {
  onSources: (data: { standalone_question: string; sources: Source[] }) => void;
  onToken: (text: string) => void;
  onDone: (data: { citation_map: Record<string, string[]> }) => void;
  onError: (message: string) => void;
}

/**
 * POST /chat and parse the Server-Sent Events stream. `fetch` is used because `EventSource` only supports GET.
 * Resolves when the stream ends. Rejects on HTTP errors or aborts.
 */
export async function streamChat(
  payload: { document_id: string; question: string; history: ChatHistoryTurn[] },
  handlers: ChatHandlers,
  signal: AbortSignal,
): Promise<void> {
  const response = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
  if (!response.ok || !response.body) {
    const text = await response.text().catch(() => "");
    let detail = `Request failed (${response.status}).`;
    try {
      const parsed = JSON.parse(text) as { detail?: unknown };
      if (typeof parsed.detail === "string") detail = parsed.detail;
    } catch {
      /* not JSON; keep the generic message */
    }
    throw new ApiError(detail, response.status);
  }

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    let boundary = buffer.indexOf("\n\n");
    while (boundary !== -1) {
      dispatchEvent(buffer.slice(0, boundary), handlers);
      buffer = buffer.slice(boundary + 2);
      boundary = buffer.indexOf("\n\n");
    }
  }
  if (buffer.trim()) dispatchEvent(buffer, handlers);
}

function dispatchEvent(block: string, handlers: ChatHandlers): void {
  let eventName = "message";
  const dataLines: string[] = [];
  for (const line of block.split("\n")) {
    if (line.startsWith("event:")) eventName = line.slice(6).trim();
    else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
  }
  if (dataLines.length === 0) return;

  const data = JSON.parse(dataLines.join("\n")) as Record<string, unknown>;
  switch (eventName) {
    case "sources":
      handlers.onSources(data as unknown as { standalone_question: string; sources: Source[] });
      break;
    case "token":
      handlers.onToken(String(data.text ?? ""));
      break;
    case "done":
      handlers.onDone(data as unknown as { citation_map: Record<string, string[]> });
      break;
    case "error":
      handlers.onError(String(data.message ?? "The answer could not be generated."));
      break;
  }
}
