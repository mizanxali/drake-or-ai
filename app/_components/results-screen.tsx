"use client";

import { useEffect, useRef, useState } from "react";
import { bestStreak, rankFor, shareText, type Result } from "../_lib/game";

function useCountUp(target: number, duration = 1100) {
  const [value, setValue] = useState(0);
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setValue(target);
      return;
    }
    let raf = 0;
    const start = performance.now();
    const tick = (now: number) => {
      const p = Math.min((now - start) / duration, 1);
      setValue(Math.round(target * (1 - Math.pow(1 - p, 3))));
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, duration]);
  return value;
}

export function ResultsScreen({
  results,
  score,
  newBest,
  onRestart,
  onHome,
}: {
  results: Result[];
  score: number;
  newBest: boolean;
  onRestart: () => void;
  onHome: () => void;
}) {
  const correct = results.filter((r) => r.correct).length;
  const rank = rankFor(correct, results.length);
  const shown = useCountUp(score);
  const [copied, setCopied] = useState(false);
  const [openId, setOpenId] = useState<number | null>(null);
  const playAgain = useRef<HTMLButtonElement>(null);

  // Not autoFocus: that scrolls phones down to the button, past the score.
  useEffect(() => {
    playAgain.current?.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }, []);

  async function share() {
    const text = shareText(results, score);
    const url = window.location.origin;
    // Share sheet on phones and tablets; on desktop, copying is quicker.
    if (navigator.share && window.matchMedia("(pointer: coarse)").matches) {
      try {
        await navigator.share({ text, url });
        return;
      } catch (e) {
        if (e instanceof DOMException && e.name === "AbortError") return; // they closed the sheet
      }
    }
    try {
      await navigator.clipboard.writeText(`${text}\n${url}`);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard can be blocked (insecure origin, permissions); nothing useful to do.
    }
  }

  return (
    <div className="flex flex-1 flex-col gap-6 py-6">
      <div className="relative flex animate-slam flex-col items-center gap-2 border-4 border-ink bg-white px-6 py-8 text-center shadow-brutal-lg">
        <p className="font-mono text-sm font-bold tracking-widest uppercase">Round over</p>
        <p className="text-hard font-display text-7xl text-sun tabular-nums text-outline sm:text-8xl">
          {shown.toLocaleString()}
        </p>
        <p className="font-mono text-sm font-bold uppercase">
          {correct}/{results.length} correct · best streak {bestStreak(results)}
        </p>
        {newBest && (
          <span
            className="absolute -top-5 -right-3 animate-pop rotate-6 border-[3px] border-ink bg-pink px-3 py-1 font-display text-sm uppercase shadow-brutal-sm sm:text-base"
            style={{ animationDelay: "1s" }}
          >
            <span className="inline-block animate-wiggle">New high score!</span>
          </span>
        )}
      </div>

      <div
        className={`flex animate-rise items-center gap-4 border-4 border-ink ${rank.color} px-5 py-4 shadow-brutal`}
        style={{ animationDelay: "0.25s" }}
      >
        <span className="animate-wiggle text-5xl">{rank.emoji}</span>
        <div>
          <p className="font-display text-2xl leading-tight uppercase sm:text-3xl">{rank.title}</p>
          <p className="font-medium">{rank.blurb}</p>
        </div>
      </div>

      <ol className="flex flex-col gap-2">
        {results.map((r, i) => {
          const open = openId === r.bar.id;
          return (
            <li key={r.bar.id} className="animate-rise" style={{ animationDelay: `${0.35 + i * 0.05}s` }}>
              <button
                onClick={() => setOpenId(open ? null : r.bar.id)}
                aria-expanded={open}
                className={`flex w-full cursor-pointer gap-3 border-[3px] border-ink px-3 py-2 text-left shadow-brutal-sm focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-ink focus-visible:outline-dashed ${
                  open ? "items-start" : "items-center"
                } ${r.correct ? "bg-good" : "bg-bad"}`}
              >
                <span className="grid size-8 shrink-0 place-items-center border-[3px] border-ink bg-white font-display text-sm">
                  {r.correct ? "✓" : "✗"}
                </span>
                <span className="min-w-0 flex-1">
                  <span className={`block font-medium ${open ? "whitespace-pre-line" : "truncate"}`}>
                    {open ? r.bar.text : r.bar.text.split("\n")[0]}
                  </span>
                  <span className={`block font-mono text-xs ${open ? "mt-1" : "truncate"}`}>
                    {r.bar.ai ? "AI generated" : `Drake · ${r.bar.song}`}
                  </span>
                </span>
                <span
                  className={`shrink-0 border-2 border-ink px-2 py-0.5 font-mono text-xs font-bold ${
                    r.bar.ai ? "bg-cyan" : "bg-sun"
                  }`}
                >
                  {r.bar.ai ? "AI" : "DRAKE"}
                </span>
                <span className="hidden w-12 shrink-0 text-right font-mono text-sm font-bold tabular-nums sm:block">
                  +{r.points}
                </span>
                <span aria-hidden className="w-4 shrink-0 text-center font-display">
                  {open ? "−" : "+"}
                </span>
              </button>
            </li>
          );
        })}
      </ol>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-[2fr_1fr_1fr]">
        <button ref={playAgain} onClick={onRestart} className="btn-brutal bg-lime py-4 font-display text-2xl uppercase">
          Play again ↻
        </button>
        <button onClick={share} className="btn-brutal bg-violet py-4 font-display text-lg text-white uppercase">
          {copied ? "Copied!" : "Share"}
        </button>
        <button onClick={onHome} className="btn-brutal bg-white py-4 font-display text-lg uppercase">
          Home
        </button>
      </div>
    </div>
  );
}
