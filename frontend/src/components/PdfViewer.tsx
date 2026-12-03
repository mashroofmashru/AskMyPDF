import { useCallback, useEffect, useRef, useState } from "react";
import { Document, Page } from "react-pdf";
import "react-pdf/dist/Page/TextLayer.css";
import "react-pdf/dist/Page/AnnotationLayer.css";
import "../lib/pdf";
import { normalizeForMatch } from "../lib/messages";
import type { Highlight } from "../types";

interface Props {
  url: string;
  highlight: Highlight | null;
  onClearHighlight: () => void;
}

const MIN_MATCH_CHARS = 8;

function escapeHtml(text: string): string {
  return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

/**
 * Renders every page and highlights the cited passage. Each text-layer item that appears inside the
 * passage is wrapped in <mark>. Matching is per item, so an item must be long enough to be meaningful.
 */
export function PdfViewer({ url, highlight, onClearHighlight }: Props) {
  const [numPages, setNumPages] = useState(0);
  const [width, setWidth] = useState(600);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const element = containerRef.current;
    if (!element) return;
    const update = () => setWidth(Math.max(280, element.clientWidth - 32));
    update();
    const observer = new ResizeObserver(update);
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    if (!highlight) return;
    document.getElementById(`pdf-page-${highlight.page}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [highlight]);

  const passageNeedle = highlight ? normalizeForMatch(highlight.text) : "";

  const makeRenderer = useCallback(
    (page: number) => {
      if (!highlight || highlight.page !== page || !passageNeedle) return undefined;
      return ({ str }: { str: string }) => {
        const item = normalizeForMatch(str);
        const matches = item.length >= MIN_MATCH_CHARS && passageNeedle.includes(item);
        return matches ? `<mark class="rounded-sm bg-amber-200/80 px-0.5">${escapeHtml(str)}</mark>` : escapeHtml(str);
      };
    },
    [highlight, passageNeedle],
  );

  return (
    <div className="flex h-full min-h-0 flex-col">
      {highlight && (
        <div className="border-b border-line bg-accent-soft px-5 py-3 text-sm text-ink">
          <div className="mb-1.5 flex items-center justify-between">
            <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-accent">Source · p. {highlight.page}</span>
            <button onClick={onClearHighlight} className="text-ink-subtle hover:text-ink" aria-label="Close source">
              ✕
            </button>
          </div>
          {highlight.text ? (
            <p className="line-clamp-4 whitespace-pre-line">{highlight.text}</p>
          ) : (
            <p className="text-ink-subtle">Showing the cited page.</p>
          )}
        </div>
      )}

      <div ref={containerRef} className="min-h-0 flex-1 overflow-y-auto bg-neutral-100 px-4 py-5">
        <Document
          file={url}
          onLoadSuccess={({ numPages: count }) => setNumPages(count)}
          loading={<p className="p-6 text-center text-ink-subtle">Loading PDF…</p>}
          error={<p className="p-6 text-center text-red-700">The PDF could not be displayed.</p>}
        >
          {Array.from({ length: numPages }, (_, index) => index + 1).map((page) => (
            <div id={`pdf-page-${page}`} key={page} className="mb-5 flex justify-center">
              <Page
                key={highlight?.page === page ? `hl-${highlight.nonce}` : `pg-${page}`}
                pageNumber={page}
                width={width}
                className="overflow-hidden rounded-sm shadow-[0_1px_2px_rgba(0,0,0,0.06),0_4px_16px_rgba(0,0,0,0.06)]"
                customTextRenderer={makeRenderer(page)}
              />
            </div>
          ))}
        </Document>
      </div>
    </div>
  );
}
