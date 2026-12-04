import { useRef } from "react";
import { AI_COUNT, REAL_COUNT, ROUND_SIZE } from "../_lib/game";
import { KeyCap } from "./decor";
import { InfoDialog } from "./info-dialog";

export function TitleScreen({ highScore, onStart }: { highScore: number; onStart: () => void }) {
  const info = useRef<HTMLDialogElement>(null);

  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-10 py-8 text-center">
      <h1 className="relative flex flex-col items-center font-display leading-[0.85] uppercase">
        <span className="animate-slam -rotate-3 border-4 border-ink bg-sun px-5 pt-3 pb-1 text-7xl shadow-brutal-lg sm:text-9xl">
          Drake
        </span>
        <span
          className="z-10 -my-4 grid size-20 animate-slam place-items-center rounded-full border-4 border-ink bg-pink text-3xl shadow-brutal sm:-my-6 sm:size-24 sm:text-4xl"
          style={{ animationDelay: "0.12s" }}
        >
          <span className="animate-wiggle">or</span>
        </span>
        <span
          className="animate-slam rotate-2 border-4 border-ink bg-cyan px-5 pt-3 pb-1 text-7xl shadow-brutal-lg sm:text-9xl"
          style={{ animationDelay: "0.24s" }}
        >
          AI?
        </span>
        <span
          className="absolute -top-7 -right-3 animate-pop rotate-12 border-[3px] border-ink bg-lime px-2 py-1 font-mono text-xs font-bold shadow-brutal-sm sm:-top-6 sm:-right-16 sm:text-sm"
          style={{ animationDelay: "0.5s" }}
        >
          {REAL_COUNT + AI_COUNT} BARS!
        </span>
      </h1>

      <p
        className="max-w-md animate-rise border-4 border-ink bg-white px-5 py-4 text-lg leading-snug font-medium text-balance shadow-brutal"
        style={{ animationDelay: "0.35s" }}
      >
        {REAL_COUNT} real Drake bars. {AI_COUNT} written by <span className="bg-sun px-1 font-bold">AI</span> trained on
        800+ Drake songs. {ROUND_SIZE} per round. Streaks stack your multiplier. <span className="font-bold">Can you tell?</span>
      </p>

      <button
        onClick={onStart}
        autoFocus
        className="btn-brutal animate-rise bg-lime px-12 py-5 font-display text-3xl uppercase sm:text-4xl"
        style={{ animationDelay: "0.45s" }}
      >
        <span className="inline-block animate-wiggle">Play ▶</span>
      </button>

      <div
        className="flex animate-rise flex-wrap items-center justify-center gap-3 font-mono text-sm font-bold uppercase"
        style={{ animationDelay: "0.55s" }}
      >
        <span className="-rotate-2 border-[3px] border-ink bg-orange px-3 py-1 shadow-brutal-sm">
          Best: {highScore.toLocaleString()}
        </span>
        <span className="hidden rotate-1 items-center gap-2 border-[3px] border-ink bg-white px-3 py-1 shadow-brutal-sm sm:flex">
          <KeyCap>D</KeyCap> Drake <KeyCap>A</KeyCap> AI <KeyCap>↵</KeyCap> Next
        </span>
        <button
          onClick={() => info.current?.showModal()}
          className="relative -rotate-1 cursor-pointer border-[3px] border-ink bg-cyan px-3 py-1 uppercase shadow-brutal-sm after:absolute after:-inset-2 hover:bg-sun focus-visible:outline-3 focus-visible:outline-offset-4 focus-visible:outline-ink focus-visible:outline-dashed"
        >
          How it works
        </button>
      </div>

      <InfoDialog ref={info} />
    </div>
  );
}
