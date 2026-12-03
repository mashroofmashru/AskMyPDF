import { pdfjs } from "react-pdf";

// The worker ships with pdfjs-dist. Vite bundles it as an asset, so no CDN is needed at runtime.
pdfjs.GlobalWorkerOptions.workerSrc = new URL("pdfjs-dist/build/pdf.worker.min.mjs", import.meta.url).toString();

export { pdfjs };
