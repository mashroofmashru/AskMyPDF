/** User-facing text for each backend error code. */
const ERROR_MESSAGES: Record<string, string> = {
  corrupted: "This PDF appears to be corrupted or unreadable. Try exporting it again.",
  scanned_no_text:
    "No text could be extracted, even with OCR. Use a text-based PDF, or install Tesseract on the server for scanned files.",
  too_large: "This file is larger than 50 MB.",
  api_failure: "The AI service failed. Check your API keys and quota, then try again.",
  internal: "Something went wrong while processing this file. Please try another one.",
};

export function messageForErrorCode(code: string | null | undefined, fallback?: string | null): string {
  if (code && ERROR_MESSAGES[code]) return ERROR_MESSAGES[code];
  return fallback || "Something went wrong. Please try again.";
}

/** Lower-case, letters and digits only, separated by single spaces. Used to match PDF text to chunks. */
export function normalizeForMatch(text: string): string {
  return text
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
}
