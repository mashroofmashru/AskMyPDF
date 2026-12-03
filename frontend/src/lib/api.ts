import type { DocumentStatus } from "../types";

export const API_BASE = "/api";

export const MAX_UPLOAD_BYTES = 50 * 1024 * 1024;

export class ApiError extends Error {
  readonly status: number | undefined;

  constructor(message: string, status?: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function readDetail(body: unknown, fallback: string): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
  }
  return fallback;
}

function parseJson(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

/**
 * Upload a PDF with XHR, because fetch does not report upload progress.
 * `onProgress` receives a fraction from 0 to 1.
 */
export function uploadPdf(
  file: File,
  onProgress: (fraction: number) => void,
): Promise<{ document_id: string; status: string }> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE}/upload`);
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress(event.loaded / event.total);
    };
    xhr.onload = () => {
      const body = parseJson(xhr.responseText);
      if (xhr.status === 202 && body && typeof body === "object") {
        resolve(body as { document_id: string; status: string });
      } else {
        reject(new ApiError(readDetail(body, "Upload failed. Please try again."), xhr.status));
      }
    };
    xhr.onerror = () => reject(new ApiError("Network error while uploading. Is the server running?"));
    const form = new FormData();
    form.append("file", file);
    xhr.send(form);
  });
}

export async function getStatus(documentId: string): Promise<DocumentStatus> {
  const response = await fetch(`${API_BASE}/documents/${documentId}/status`);
  const body = parseJson(await response.text());
  if (!response.ok) throw new ApiError(readDetail(body, "Could not read document status."), response.status);
  return body as DocumentStatus;
}

export async function deleteDocument(documentId: string): Promise<void> {
  const response = await fetch(`${API_BASE}/documents/${documentId}`, { method: "DELETE" });
  if (!response.ok && response.status !== 404) {
    throw new ApiError("Could not delete the document.", response.status);
  }
}

export function pdfUrl(documentId: string): string {
  return `${API_BASE}/documents/${documentId}/file`;
}
