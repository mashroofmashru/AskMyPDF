interface Props {
  onStart: () => void;
}

const FEATURES = [
  {
    icon: "M7 8h10M7 12h6m-6 4h8M5 4h14a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1Z",
    title: "Answers with page citations",
    body: "Every answer names the page it came from, so you can check it against the source.",
  },
  {
    icon: "M15 15l5 5M10 17a7 7 0 1 1 0-14 7 7 0 0 1 0 14Z",
    title: "Click a citation to see the source",
    body: "The PDF jumps to that page and highlights the exact passage the answer used.",
  },
  {
    icon: "M4 12h4l3-7 4 14 3-7h2",
    title: "Answers as they're written",
    body: "Responses stream in token by token, and follow-up questions keep the conversation context.",
  },
  {
    icon: "M4 7V5a1 1 0 0 1 1-1h2m10 0h2a1 1 0 0 1 1 1v2m0 10v2a1 1 0 0 1-1 1h-2M7 20H5a1 1 0 0 1-1-1v-2m3-5h10",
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
  "inline-flex items-center justify-center gap-2 rounded-lg bg-ink px-5 py-2.5 text-sm font-medium text-white transition hover:bg-neutral-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2";
const buttonSecondary =
  "inline-flex items-center justify-center rounded-lg border border-line bg-white px-5 py-2.5 text-sm font-medium text-ink transition hover:border-neutral-300 hover:bg-neutral-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2";

function Icon({ d, className = "h-5 w-5" }: { d: string; className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75} strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden>
      <path d={d} />
    </svg>
  );
}

/** Text placeholder line for the mock PDF page. */
function Line({ w }: { w: string }) {
  return <div className={`h-1.5 rounded-full bg-neutral-200 ${w}`} />;
}

/** A static, decorative mock of the app: PDF on the left, chat on the right. */
function AppPreview() {
  return (
    <div aria-hidden className="relative">
      <div className="absolute -inset-x-8 -inset-y-10 -z-10 rounded-[2rem] bg-gradient-to-br from-accent-soft via-white to-transparent blur-2xl" />
      <div className="overflow-hidden rounded-2xl border border-line bg-white shadow-[0_24px_60px_-20px_rgba(23,23,23,0.25)]">
        {/* Window chrome */}
        <div className="flex items-center gap-3 border-b border-line bg-neutral-50 px-4 py-2.5">
          <div className="flex gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-neutral-300" />
            <span className="h-2.5 w-2.5 rounded-full bg-neutral-300" />
            <span className="h-2.5 w-2.5 rounded-full bg-neutral-300" />
          </div>
          <div className="mx-auto flex items-center gap-2 rounded-md border border-line bg-white px-3 py-1 font-mono text-[10px] text-ink-subtle">
            annual-report-2025.pdf
          </div>
          <div className="w-10" />
        </div>

        <div className="grid grid-cols-5">
          {/* PDF pane */}
          <div className="col-span-2 hidden border-r border-line bg-neutral-100 p-4 sm:block">
            <div className="mb-2 flex items-center justify-between font-mono text-[10px] text-ink-subtle">
              <span>Page 14</span>
              <span>14 / 62</span>
            </div>
            <div className="space-y-2 rounded-md bg-white p-4 shadow-sm">
              <div className="mb-3 h-2.5 w-2/3 rounded-full bg-neutral-300" />
              <Line w="w-full" />
              <Line w="w-11/12" />
              <Line w="w-full" />
              <Line w="w-4/5" />
              <div className="-mx-1.5 space-y-2 rounded bg-amber-100/80 px-1.5 py-1.5 ring-1 ring-amber-300/70">
                <div className="h-1.5 w-full rounded-full bg-amber-400/60" />
                <div className="h-1.5 w-10/12 rounded-full bg-amber-400/60" />
                <div className="h-1.5 w-7/12 rounded-full bg-amber-400/60" />
              </div>
              <Line w="w-full" />
              <Line w="w-9/12" />
              <Line w="w-11/12" />
              <Line w="w-full" />
              <Line w="w-2/3" />
            </div>
          </div>

          {/* Chat pane */}
          <div className="col-span-5 flex flex-col gap-3 p-4 text-left sm:col-span-3">
            <div className="ml-auto max-w-[85%] rounded-2xl rounded-br-md bg-ink px-3.5 py-2 text-[13px] leading-snug text-white">
              What drove the revenue increase last year?
            </div>
            <div className="max-w-[92%] rounded-2xl rounded-bl-md border border-line bg-white px-3.5 py-2.5 text-[13px] leading-relaxed text-ink">
              Revenue rose 18%, driven mainly by subscription renewals in the enterprise segment and a price change in
              Q3
              <span className="ml-0.5 inline-block h-3.5 w-1.5 translate-y-0.5 animate-pulse bg-accent/70" />
              <div className="mt-2.5 flex flex-wrap gap-1.5">
                <span className="rounded-md bg-accent px-2 py-0.5 font-mono text-[10px] text-white ring-2 ring-accent/20">
                  p. 14
                </span>
                <span className="rounded-md bg-accent-soft px-2 py-0.5 font-mono text-[10px] text-accent">p. 21</span>
              </div>
            </div>
            <div className="mt-auto flex items-center gap-2 rounded-xl border border-line bg-neutral-50 px-3 py-2 text-[12px] text-ink-subtle">
              Ask a follow-up…
              <span className="ml-auto flex h-6 w-6 items-center justify-center rounded-md bg-ink text-white">
                <Icon d="M5 12h14m-6-6 6 6-6 6" className="h-3.5 w-3.5" />
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Floating callout tying the citation to the highlight */}
      <div className="absolute -bottom-5 left-6 hidden items-center gap-2 rounded-full border border-line bg-white px-3 py-1.5 text-xs text-ink-muted shadow-md sm:flex">
        <span className="h-2 w-2 rounded-full bg-amber-400" />
        Clicked <span className="font-mono text-accent">p. 14</span>: passage highlighted
      </div>
    </div>
  );
}

export function Landing({ onStart }: Props) {
  return (
    <div className="min-h-full bg-canvas font-sans text-ink">
      <header className="sticky top-0 z-20 border-b border-line/70 bg-canvas/80 backdrop-blur">
        <nav className="mx-auto flex w-full max-w-7xl items-center justify-between px-6 py-4 md:px-10">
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
            <a href="#features" className="hidden px-3 py-2 text-sm text-ink-muted hover:text-ink sm:block">
              Features
            </a>
            <button onClick={onStart} className={buttonPrimary}>
              Open the app
            </button>
          </div>
        </nav>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden">
        <div
          aria-hidden
          className="absolute inset-0 -z-10 bg-[linear-gradient(to_right,#e5e5e5_1px,transparent_1px),linear-gradient(to_bottom,#e5e5e5_1px,transparent_1px)] bg-[size:48px_48px] opacity-40 [mask-image:radial-gradient(ellipse_at_top,black_30%,transparent_70%)]"
        />
        <div className="mx-auto grid w-full max-w-7xl items-center gap-14 px-6 pb-20 pt-14 sm:pt-20 md:px-10 lg:grid-cols-[1fr_1.15fr] lg:gap-16">
          <div className="text-center lg:text-left">
            <p className="inline-flex items-center gap-2 rounded-full border border-line bg-white px-3 py-1 font-mono text-[11px] uppercase tracking-[0.16em] text-accent">
              <span className="h-1.5 w-1.5 rounded-full bg-accent" />
              Document Q&amp;A with sources
            </p>
            <h1 className="mt-6 text-balance text-5xl font-semibold leading-[1.04] tracking-[-0.035em] sm:text-6xl">
              Ask your PDF anything.
              <span className="block text-ink-subtle">Check every answer.</span>
            </h1>
            <p className="mx-auto mt-6 max-w-xl text-pretty text-lg leading-relaxed text-ink-muted lg:mx-0">
              Upload a report, contract or paper. Get answers that cite their page, then jump straight to the passage
              in the document.
            </p>
            <div className="mt-9 flex flex-col items-center gap-3 sm:flex-row sm:justify-center lg:justify-start">
              <button onClick={onStart} className={buttonPrimary}>
                Upload a PDF
                <Icon d="M5 12h14m-6-6 6 6-6 6" className="h-4 w-4" />
              </button>
              <button
                onClick={() => document.getElementById("how-it-works")?.scrollIntoView({ behavior: "smooth" })}
                className={buttonSecondary}
              >
                See how it works
              </button>
            </div>
            <p className="mt-5 flex items-center justify-center gap-1.5 text-sm text-ink-subtle lg:justify-start">
              <Icon d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6l7-3Z" className="h-4 w-4" />
              Uploaded PDFs are deleted automatically after 24 hours.
            </p>
          </div>

          <AppPreview />
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="scroll-mt-20 border-t border-line bg-white">
        <div className="mx-auto w-full max-w-7xl px-6 py-20 md:px-10">
          <div className="max-w-2xl">
            <p className="font-mono text-xs uppercase tracking-[0.18em] text-ink-subtle">How it works</p>
            <h2 className="mt-3 text-3xl font-semibold tracking-[-0.02em] sm:text-4xl">
              Three steps from file to verified answer
            </h2>
          </div>
          <div className="relative mt-12">
          <div aria-hidden className="absolute left-0 right-0 top-4 hidden h-px bg-line sm:block" />
          <ol className="relative grid gap-10 sm:grid-cols-3 sm:gap-6">
            {STEPS.map((step) => (
              <li key={step.n} className="relative">
                <span className="relative flex h-8 w-8 items-center justify-center rounded-full border border-line bg-white font-mono text-[11px] text-accent">
                  {step.n}
                </span>
                <h3 className="mt-5 text-lg font-semibold tracking-tight">{step.title}</h3>
                <p className="mt-2 max-w-xs leading-relaxed text-ink-muted">{step.body}</p>
              </li>
            ))}
          </ol>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="scroll-mt-20 border-t border-line">
        <div className="mx-auto w-full max-w-7xl px-6 py-20 md:px-10">
          <div className="max-w-2xl">
            <p className="font-mono text-xs uppercase tracking-[0.18em] text-ink-subtle">Features</p>
            <h2 className="mt-3 text-3xl font-semibold tracking-[-0.02em] sm:text-4xl">Built for checking, not just reading</h2>
          </div>
          <div className="mt-12 grid gap-4 sm:grid-cols-2">
            {FEATURES.map((feature) => (
              <div
                key={feature.title}
                className="group rounded-2xl border border-line bg-white p-6 transition hover:-translate-y-0.5 hover:border-neutral-300 hover:shadow-sm"
              >
                <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-accent-soft text-accent transition group-hover:bg-accent group-hover:text-white">
                  <Icon d={feature.icon} />
                </span>
                <h3 className="mt-5 font-semibold tracking-tight">{feature.title}</h3>
                <p className="mt-2 leading-relaxed text-ink-muted">{feature.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="px-6 pb-20 md:px-10">
        <div className="relative mx-auto max-w-7xl overflow-hidden rounded-3xl bg-ink px-6 py-16 text-center text-white">
          <div aria-hidden className="absolute -top-24 left-1/2 h-64 w-[40rem] -translate-x-1/2 rounded-full bg-accent/40 blur-3xl" />
          <h2 className="relative text-3xl font-semibold tracking-[-0.02em] sm:text-4xl">Ready when you are</h2>
          <p className="relative mt-3 text-neutral-400">Upload a PDF and ask your first question in under a minute.</p>
          <button
            onClick={onStart}
            className="relative mt-8 inline-flex items-center gap-2 rounded-lg bg-white px-5 py-2.5 text-sm font-medium text-ink transition hover:bg-neutral-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-ink"
          >
            Get started
            <Icon d="M5 12h14m-6-6 6 6-6 6" className="h-4 w-4" />
          </button>
        </div>
      </section>

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-2 px-6 py-8 text-sm text-ink-subtle sm:flex-row md:px-10">
          <span className="font-medium text-ink">AskMyPDF</span>
          <span>Answers come only from the uploaded document.</span>
        </div>
      </footer>
    </div>
  );
}
