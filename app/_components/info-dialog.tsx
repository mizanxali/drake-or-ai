import type { RefObject } from "react";
import { AI_COUNT, REAL_COUNT } from "../_lib/game";

const linkClass =
  "font-bold underline decoration-2 underline-offset-2 hover:bg-sun focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-ink focus-visible:outline-dashed";

const FACTS = [
  {
    label: "Model",
    value: (
      <>
        <a href="https://huggingface.co/Qwen/Qwen3.5-9B-Base" target="_blank" rel="noreferrer" className={linkClass}>
          Qwen3.5-9B-Base
        </a>
        , an open LLM, fine-tuned with QLoRA
      </>
    ),
  },
  { label: "Training data", value: "883 songs, about 451,000 words of lyrics" },
  { label: "Hardware", value: "A MacBook with an M3 Pro chip and 18GB of memory" },
];

/** Where the technical details live, so the rest of the game can just say "AI". */
export function InfoDialog({ ref }: { ref: RefObject<HTMLDialogElement | null> }) {
  return (
    <dialog
      ref={ref}
      aria-labelledby="info-title"
      // The content fills the dialog, so a click on the dialog itself is a click on the backdrop.
      onClick={(e) => e.target === e.currentTarget && e.currentTarget.close()}
      className="m-auto max-h-[85dvh] w-[calc(100%-2.5rem)] max-w-lg overflow-y-auto border-4 border-ink bg-white text-left text-ink shadow-brutal-lg backdrop:bg-ink/60 open:animate-pop"
    >
      <div className="flex flex-col gap-5 p-5 sm:p-7">
        <div className="flex items-center justify-between gap-4">
          <h2 id="info-title" className="font-display text-2xl leading-none uppercase sm:text-3xl">
            How it works
          </h2>
          <button
            onClick={(e) => e.currentTarget.closest("dialog")?.close()}
            aria-label="Close"
            className="grid size-11 shrink-0 cursor-pointer place-items-center border-[3px] border-ink bg-pink font-display text-lg shadow-brutal-sm focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-ink focus-visible:outline-dashed"
          >
            ✕
          </button>
        </div>

        <p className="leading-snug">
          The {REAL_COUNT} real bars come from Drake&apos;s songs. The {AI_COUNT} AI bars come from a model trained on
          his lyrics to write like him. Any AI bar that shares six words in a row with the lyrics it learned from gets
          thrown out.
        </p>

        <dl className="flex flex-col gap-3 border-[3px] border-ink bg-paper p-4">
          {FACTS.map(({ label, value }) => (
            <div key={label}>
              <dt className="font-mono text-xs font-bold tracking-widest uppercase">{label}</dt>
              <dd className="leading-snug">{value}</dd>
            </div>
          ))}
        </dl>

        <p className="border-t-4 border-ink pt-4 text-center font-medium">
          Made by{" "}
          <a href="https://x.com/Mizanxali" target="_blank" rel="noreferrer" className={linkClass}>
            @Mizanxali
          </a>
        </p>
      </div>
    </dialog>
  );
}
