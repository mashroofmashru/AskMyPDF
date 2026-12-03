import { useRef, useState } from "react";

interface Props {
  onFile: (file: File) => void;
  disabled?: boolean;
}

/** Drag-and-drop or click-to-pick target for a single PDF. Validation here is a hint only; the server checks again. */
export function UploadDropzone({ onFile, disabled = false }: Props) {
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  function pick(files: FileList | null) {
    const file = files?.[0];
    if (file && !disabled) onFile(file);
  }

  const open = () => {
    if (!disabled) inputRef.current?.click();
  };

  return (
    <div
      role="button"
      tabIndex={0}
      aria-disabled={disabled}
      onClick={open}
      onKeyDown={(event) => {
        if (event.key === "Enter" || event.key === " ") open();
      }}
      onDragOver={(event) => {
        event.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragging(false);
        pick(event.dataTransfer.files);
      }}
      className={[
        "flex w-full cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed px-8 py-12 text-center transition",
        dragging ? "border-accent bg-accent-soft" : "border-neutral-300 bg-white hover:border-neutral-400",
        disabled ? "cursor-not-allowed opacity-60" : "",
      ].join(" ")}
    >
      <input
        ref={inputRef}
        type="file"
        accept="application/pdf,.pdf"
        className="hidden"
        onChange={(event) => {
          pick(event.target.files);
          event.target.value = "";
        }}
      />
      <p className="text-base font-semibold tracking-tight text-ink">Drop a PDF here, or click to choose</p>
      <p className="mt-1.5 text-sm text-ink-subtle">Up to 50 MB. Text-based or scanned PDFs both work.</p>
    </div>
  );
}
