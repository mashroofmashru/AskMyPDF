interface Props {
  onStart: () => void;
}

const FEATURES = [
  {
    title: "Answers with page citations",
    body: "Every answer names the page it came from, such as [p. 4], so you can check it yourself.",
  },
  {
    title: "Click a citation to see the source",
    body: "The PDF jumps to that page and highlights the exact passage the answer was based on.",
  },
  {
    title: "Answers as they're written",
    body: "Responses stream in token by token. Follow-up questions understand the conversation so far.",
  },
  {
    title: "Works with scanned PDFs",
    body: "Pages without a text layer are read with OCR, so scanned documents can be searched too.",
  },
];

const STEPS = [
  { n: "1", title: "Upload", body: "Drop in a PDF of up to 50 MB." },
  { n: "2", title: "Ask", body: "Start with a suggested question or type your own." },
  { n: "3", title: "Verify", body: "Click any page chip to see where the answer came from." },
];

export function Landing({ onStart }: Props) {
  return (
    <div className="min-h-full bg-gradient-to-b from-indigo-50 via-white to-white text-slate-900">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
        <span className="text-lg font-bold tracking-tight">Chat with your PDF</span>
        <button
          onClick={onStart}
          className="rounded-lg px-3 py-1.5 text-sm font-medium text-indigo-700 hover:bg-indigo-50"
        >
          Open the app
        </button>
      </header>

      <section className="mx-auto max-w-4xl px-6 pb-16 pt-12 text-center sm:pt-20">
        <p className="mb-4 inline-block rounded-full bg-indigo-100 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-indigo-700">
          Document Q&amp;A with sources
        </p>
        <h1 className="text-4xl font-extrabold tracking-tight sm:text-6xl">
          Ask your PDF anything.
          <span className="block text-indigo-600">Check every answer.</span>
        </h1>
        <p className="mx-auto mt-6 max-w-2xl text-lg text-slate-600">
          Upload a report, contract or paper. Get clear answers that cite the page they came from, then jump straight
          to the passage in the document.
        </p>
        <div className="mt-10 flex flex-col items-center justify-center gap-3 sm:flex-row">
          <button
            onClick={onStart}
            className="rounded-xl bg-indigo-600 px-6 py-3 text-base font-semibold text-white shadow-sm hover:bg-indigo-700"
          >
            Upload a PDF
          </button>
          <button
            onClick={() => document.getElementById("how-it-works")?.scrollIntoView({ behavior: "smooth" })}
            className="rounded-xl border border-slate-300 bg-white px-6 py-3 text-base font-semibold text-slate-700 hover:border-indigo-400"
          >
            See how it works ↓
          </button>
        </div>
        <p className="mt-4 text-sm text-slate-500">Your PDF is deleted automatically after 24 hours.</p>
      </section>

      <section id="how-it-works" className="mx-auto max-w-5xl px-6 py-12">
        <h2 className="text-center text-2xl font-bold">How it works</h2>
        <div className="mt-8 grid gap-6 sm:grid-cols-3">
          {STEPS.map((step) => (
            <div key={step.n} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-indigo-600 text-sm font-bold text-white">
                {step.n}
              </div>
              <h3 className="mt-4 text-lg font-semibold">{step.title}</h3>
              <p className="mt-1 text-slate-600">{step.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-5xl px-6 py-12">
        <h2 className="text-center text-2xl font-bold">Built for checking, not just reading</h2>
        <div className="mt-8 grid gap-6 sm:grid-cols-2">
          {FEATURES.map((feature) => (
            <div key={feature.title} className="rounded-2xl bg-white p-6 ring-1 ring-slate-200">
              <h3 className="font-semibold">{feature.title}</h3>
              <p className="mt-1 text-slate-600">{feature.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-3xl px-6 py-16 text-center">
        <h2 className="text-2xl font-bold">Ready when you are</h2>
        <p className="mt-2 text-slate-600">Upload a PDF and ask your first question in under a minute.</p>
        <button
          onClick={onStart}
          className="mt-6 rounded-xl bg-indigo-600 px-6 py-3 text-base font-semibold text-white shadow-sm hover:bg-indigo-700"
        >
          Get started
        </button>
      </section>

      <footer className="border-t border-slate-200 px-6 py-6 text-center text-sm text-slate-500">
        Chat with your PDF. Answers come from the uploaded document only.
      </footer>
    </div>
  );
}
