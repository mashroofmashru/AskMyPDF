interface Props {
  onStart: () => void;
}

const FEATURES = [
  {
    title: "Answers with page citations",
    body: "Every answer names the page it came from, so you can check it against the source.",
  },
  {
    title: "Click a citation to see the source",
    body: "The PDF jumps to that page and highlights the exact passage the answer used.",
  },
  {
    title: "Answers as they're written",
    body: "Responses stream in token by token, and follow-up questions keep the conversation context.",
  },
  {
    title: "Scanned PDFs included",
    body: "Pages without a text layer are read with OCR, so scanned documents are searchable too.",
  },
];

const STEPS = [
  { n: "01", title: "Upload", body: "Drop in a PDF of up to 50 MB." },
  { n: "02", title: "Ask", body: "Start with a suggested question or type your own." },
  { n: "03", title: "Verify", body: "Click a page chip to see exactly where the answer came from." },
];

const buttonPrimary =
  "inline-flex items-center justify-center rounded-lg bg-ink px-5 py-2.5 text-sm font-medium text-white transition hover:bg-neutral-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2";
const buttonSecondary =
  "inline-flex items-center justify-center rounded-lg border border-line bg-white px-5 py-2.5 text-sm font-medium text-ink transition hover:border-neutral-300 hover:bg-neutral-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2";

export function Landing({ onStart }: Props) {
  return (
    <div className="min-h-full bg-canvas font-sans text-ink">
      <header className="sticky top-0 z-10 border-b border-line/70 bg-canvas/80 backdrop-blur">
        <nav className="flex w-full items-center justify-between px-6 py-4 md:px-12 xl:px-20">
          <span className="flex items-center gap-2 text-sm font-semibold tracking-tight">
            <span className="flex h-6 w-6 items-center justify-center rounded-md bg-ink font-mono text-[11px] text-white">
              PDF
            </span>
            AskMyPDF
          </span>
          <div className="flex items-center gap-2">
            <a href="#how-it-works" className="hidden px-3 py-2 text-sm text-ink-muted hover:text-ink sm:block">
              How it works
            </a>
            <button onClick={onStart} className={buttonPrimary}>
              Open the app
            </button>
          </div>
        </nav>
      </header>

      <section className="w-full px-6 pb-12 pt-14 text-center sm:pt-20 md:px-12 xl:px-20">
        <p className="mb-6 font-mono text-xs uppercase tracking-[0.18em] text-accent">Document Q&amp;A with sources</p>
        <h1 className="text-balance text-5xl font-semibold leading-[1.05] tracking-[-0.03em] sm:text-6xl">
          Ask your PDF anything.
          <span className="block text-ink-subtle">Check every answer.</span>
        </h1>
        <p className="mx-auto mt-6 max-w-xl text-pretty text-lg leading-relaxed text-ink-muted">
          Upload a report, contract or paper. Get answers that cite their page, then jump straight to the passage in
          the document.
        </p>
        <div className="mt-10 flex flex-col items-center justify-center gap-3 sm:flex-row">
          <button onClick={onStart} className={buttonPrimary}>
            Upload a PDF
          </button>
          <button
            onClick={() => document.getElementById("how-it-works")?.scrollIntoView({ behavior: "smooth" })}
            className={buttonSecondary}
          >
            See how it works
          </button>
        </div>
        <p className="mt-5 text-sm text-ink-subtle">Uploaded PDFs are deleted automatically after 24 hours.</p>
      </section>

      <section id="how-it-works" className="scroll-mt-20 border-t border-line bg-white">
        <div className="w-full px-6 py-14 md:px-12 xl:px-20">
          <p className="font-mono text-xs uppercase tracking-[0.18em] text-ink-subtle">How it works</p>
          <h2 className="mt-3 text-3xl font-semibold tracking-[-0.02em]">Three steps from file to verified answer</h2>
          <div className="mt-8 grid gap-px overflow-hidden rounded-xl border border-line bg-line sm:grid-cols-3">
            {STEPS.map((step) => (
              <div key={step.n} className="bg-white p-6">
                <span className="font-mono text-xs text-accent">{step.n}</span>
                <h3 className="mt-6 text-lg font-semibold tracking-tight">{step.title}</h3>
                <p className="mt-2 leading-relaxed text-ink-muted">{step.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="w-full px-6 py-14 md:px-12 xl:px-20">
        <p className="font-mono text-xs uppercase tracking-[0.18em] text-ink-subtle">Features</p>
        <h2 className="mt-3 text-3xl font-semibold tracking-[-0.02em]">Built for checking, not just reading</h2>
        <div className="mt-8 grid gap-4 sm:grid-cols-2">
          {FEATURES.map((feature) => (
            <div key={feature.title} className="rounded-xl border border-line bg-white p-6 transition hover:border-neutral-300">
              <h3 className="font-semibold tracking-tight">{feature.title}</h3>
              <p className="mt-2 leading-relaxed text-ink-muted">{feature.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="border-t border-line bg-white">
        <div className="w-full px-6 py-16 text-center md:px-12 xl:px-20">
          <h2 className="text-3xl font-semibold tracking-[-0.02em]">Ready when you are</h2>
          <p className="mt-3 text-ink-muted">Upload a PDF and ask your first question in under a minute.</p>
          <button onClick={onStart} className={`${buttonPrimary} mt-8`}>
            Get started
          </button>
        </div>
      </section>

      <footer className="border-t border-line px-6 py-8 text-center text-sm text-ink-subtle">
        AskMyPDF. Answers come only from the uploaded document.
      </footer>
    </div>
  );
}
