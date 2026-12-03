import { useEffect, useState } from "react";
import { ApiError, deleteDocument, getStatus, MAX_UPLOAD_BYTES, uploadPdf } from "./lib/api";
import { messageForErrorCode } from "./lib/messages";
import { ProgressBar } from "./components/ProgressBar";
import { UploadDropzone } from "./components/UploadDropzone";
import type { DocumentStatus } from "./types";

type Phase = "empty" | "uploading" | "indexing" | "ready" | "error";

const POLL_MS = 800;

export default function App() {
  const [phase, setPhase] = useState<Phase>("empty");
  const [documentId, setDocumentId] = useState<string | null>(null);
  const [status, setStatus] = useState<DocumentStatus | null>(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [errorText, setErrorText] = useState<string | null>(null);

  // Poll indexing progress until the document is ready or has failed.
  useEffect(() => {
    if (phase !== "indexing" || !documentId) return;
    let cancelled = false;

    const tick = async () => {
      try {
        const next = await getStatus(documentId);
        if (cancelled) return;
        setStatus(next);
        if (next.status === "ready") {
          setPhase("ready");
        } else if (next.status === "error") {
          setErrorText(messageForErrorCode(next.error_code, next.error_message));
          setPhase("error");
        }
      } catch (error) {
        if (cancelled) return;
        setErrorText(error instanceof ApiError ? error.message : "Lost connection while indexing.");
        setPhase("error");
      }
    };

    void tick();
    const timer = window.setInterval(tick, POLL_MS);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [phase, documentId]);

  async function handleFile(file: File) {
    setErrorText(null);
    if (file.size > MAX_UPLOAD_BYTES) {
      setErrorText(messageForErrorCode("too_large"));
      setPhase("error");
      return;
    }
    if (file.type && file.type !== "application/pdf") {
      setErrorText("Only PDF files are accepted.");
      setPhase("error");
      return;
    }

    setPhase("uploading");
    setUploadProgress(0);
    setDocumentId(null);
    try {
      const response = await uploadPdf(file, setUploadProgress);
      setDocumentId(response.document_id);
      setStatus(null);
      setPhase("indexing");
    } catch (error) {
      setErrorText(error instanceof ApiError ? error.message : "Upload failed. Please try again.");
      setPhase("error");
    }
  }

  async function reset() {
    const previous = documentId;
    setDocumentId(null);
    setStatus(null);
    setErrorText(null);
    setPhase("empty");
    if (previous) {
      await deleteDocument(previous).catch(() => undefined);
    }
  }

  return (
    <div className="flex h-full flex-col bg-slate-100 text-slate-900">
      <header className="flex items-center justify-between border-b border-slate-200 bg-white px-5 py-3">
        <div>
          <h1 className="text-lg font-bold">Chat with your PDF</h1>
          {status && phase === "ready" && <p className="text-xs text-slate-500">{status.filename}</p>}
        </div>
        {phase !== "empty" && phase !== "uploading" && (
          <button
            onClick={() => void reset()}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-50"
          >
            New document
          </button>
        )}
      </header>

      <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col justify-center gap-6 px-6">
        {phase === "uploading" && (
          <div className="rounded-2xl bg-white p-6 shadow-sm">
            <ProgressBar value={uploadProgress} label="Uploading" />
          </div>
        )}

        {phase === "indexing" && (
          <div className="rounded-2xl bg-white p-6 shadow-sm">
            <p className="mb-3 font-semibold">Indexing {status?.filename ?? "your PDF"}…</p>
            <ProgressBar value={status?.progress ?? 0} label={status?.stage ?? "Starting"} />
            {status?.page_count != null && <p className="mt-2 text-sm text-slate-500">{status.page_count} pages found</p>}
          </div>
        )}

        {phase === "ready" && status && (
          <div className="rounded-2xl bg-white p-6 shadow-sm">
            <p className="font-semibold">{status.filename} is ready</p>
            <p className="mt-1 text-sm text-slate-500">{status.page_count} pages indexed. The viewer and chat arrive in the next feature.</p>
          </div>
        )}

        {(phase === "empty" || phase === "error") && <UploadDropzone onFile={(file) => void handleFile(file)} />}

        {phase === "error" && errorText && (
          <div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
            {errorText}
          </div>
        )}
      </main>
    </div>
  );
}
