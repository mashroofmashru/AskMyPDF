/** Mirrors the backend schemas in backend/app/models.py. */

export interface DocumentStatus {
  document_id: string;
  filename: string;
  status: "processing" | "ready" | "error";
  stage: string;
  progress: number;
  page_count: number | null;
  summary: string;
  starter_questions: string[];
  error_code: string | null;
  error_message: string | null;
}

export interface Source {
  chunk_id: string;
  page: number;
  text: string;
  score: number;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
  citationMap?: Record<string, string[]>;
  streaming?: boolean;
  error?: string;
}

/** The passage the PDF viewer should show and highlight. `nonce` forces a re-render on repeat clicks. */
export interface Highlight {
  page: number;
  text: string;
  nonce: number;
}
