import { MAX_MULTIPLIER, multiplierFor, type Bar, type Result } from "../_lib/game";
import { KeyCap } from "./decor";

export type Popup = { id: number; points: number };

export function PlayScreen({
  bar,
  index,
  total,
  results,
  score,
  streak,
  guess,
  popup,
  onGuess,
  onNext,
  onHome,
}: {
  bar: Bar;
  index: number;
  total: number;
  results: Result[];
  score: number;
  streak: number;
  guess: boolean | null;
  popup: Popup | null;
  onGuess: (isAI: boolean) => void;
  onNext: () => void;
  onHome: () => void;
}) {
  const answered = guess !== null;
  const correct = answered && guess === bar.ai;
  const last = index + 1 >= total;
  const onFire = streak >= 2;

  return (
    <div className="flex flex-1 flex-col gap-5 py-5">
      {/* HUD */}
      <div className="flex items-stretch gap-3">
        <button
          onClick={onHome}
          className="btn-brutal -rotate-2 bg-sun px-3 font-display text-lg leading-none uppercase"
          aria-label="Back to title"
        >
          D<span className="text-pink">/</span>AI
        </button>
        <div className="relative flex flex-1 flex-col justify-center border-4 border-ink bg-white px-3 py-1.5 shadow-brutal">
          <span className="font-mono text-[10px] font-bold tracking-widest uppercase">Score</span>
          <span key={score} className="animate-pop font-display text-2xl leading-none tabular-nums">
            {score.toLocaleString()}
          </span>
          {popup && (
            <span
              key={popup.id}
              className={`absolute top-0 right-3 animate-float-up font-display text-xl ${
                popup.points ? "text-ink" : "text-tomato"
              }`}
            >
              +{popup.points}
            </span>
          )}
        </div>
        <div
          className={`flex flex-col justify-center border-4 border-ink px-3 py-1.5 shadow-brutal transition-colors ${
            onFire ? "bg-orange" : "bg-white"
          }`}
        >
          <span className="font-mono text-[10px] font-bold tracking-widest uppercase">Combo</span>
          <span key={streak} className="flex animate-pop items-center gap-1 font-display text-2xl leading-none">
            {onFire && <span className="inline-block animate-flame">🔥</span>}x{multiplierFor(streak + (answered ? 0 : 1))}
          </span>
        </div>
      </div>

      {/* Progress */}
      <div className="flex gap-1.5" aria-label={`Bar ${index + 1} of ${total}`}>
        {Array.from({ length: total }, (_, i) => {
          const r = results[i];
          const color = r ? (r.correct ? "bg-lime" : "bg-tomato") : i === index ? "bg-sun animate-pulse" : "bg-white";
          return <span key={i} className={`h-4 flex-1 border-[3px] border-ink transition-colors ${color}`} />;
        })}
      </div>

      {/* Card */}
      <section className="relative flex flex-1 flex-col justify-center">
        <figure
          key={bar.id}
          className={`relative flex min-h-64 flex-col justify-center border-4 border-ink px-6 pt-12 pb-10 shadow-brutal-lg transition-colors sm:min-h-72 sm:px-10 ${
            !answered ? "animate-slam bg-white" : correct ? "animate-pop bg-good" : "animate-shake bg-bad"
          }`}
        >
          <span className="absolute -top-4 left-4 -rotate-3 border-[3px] border-ink bg-pink px-3 py-1 font-display text-sm uppercase shadow-brutal-sm">
            Bar {String(index + 1).padStart(2, "0")}/{total}
          </span>
          <span aria-hidden className="absolute top-1 left-3 font-display text-7xl leading-none text-ink/10 select-none sm:text-8xl">
            “
          </span>
          <blockquote className="relative text-xl leading-snug font-semibold text-pretty whitespace-pre-line sm:text-2xl md:text-[1.7rem]">
            {bar.text}
          </blockquote>

          {answered && (
            <span
              className={`absolute -right-3 -bottom-5 animate-stamp border-4 border-ink px-4 py-1.5 font-display text-xl uppercase shadow-brutal sm:-right-5 sm:text-2xl ${
                bar.ai ? "bg-cyan" : "bg-sun"
              }`}
            >
              {bar.ai ? "🤖 AI" : "🎤 Real Drake"}
            </span>
          )}
        </figure>
      </section>

      {/* Verdict */}
      <div className="min-h-16" aria-live="polite">
        {answered && (
          <div
            className={`flex animate-pop flex-wrap items-center gap-x-3 gap-y-1 border-4 border-ink px-4 py-2.5 shadow-brutal ${
              correct ? "bg-lime" : "bg-tomato"
            }`}
          >
            <span className="font-display text-2xl uppercase">{correct ? "Correct!" : "Nope!"}</span>
            <span className="font-medium">
              {bar.ai ? (
                "The model wrote that one."
              ) : (
                <>
                  From <cite className="font-bold not-italic">{bar.song}</cite>
                </>
              )}
            </span>
            {correct && streak >= 2 && (
              <span className="ml-auto border-2 border-ink bg-white px-2 font-mono text-sm font-bold">
                {streak} in a row{streak >= MAX_MULTIPLIER ? " · MAX" : ""}
              </span>
            )}
          </div>
        )}
      </div>

      {/* Controls */}
      {answered ? (
        <button onClick={onNext} autoFocus className="btn-brutal bg-ink py-5 font-display text-2xl text-sun uppercase">
          {last ? "See results ★" : "Next bar →"}
        </button>
      ) : (
        <div className="grid grid-cols-2 gap-4">
          <button
            onClick={() => onGuess(false)}
            className="btn-brutal flex flex-col items-center gap-1 bg-sun py-5 font-display text-2xl uppercase sm:text-3xl"
          >
            <span className="text-3xl">🎤</span>
            Drake
          </button>
          <button
            onClick={() => onGuess(true)}
            className="btn-brutal flex flex-col items-center gap-1 bg-cyan py-5 font-display text-2xl uppercase sm:text-3xl"
          >
            <span className="text-3xl">🤖</span>
            AI
          </button>
        </div>
      )}

      <p className="hidden items-center justify-center gap-2 font-mono text-xs font-bold uppercase sm:flex">
        {answered ? (
          <>
            <KeyCap>↵</KeyCap> next
          </>
        ) : (
          <>
            <KeyCap>D</KeyCap> / <KeyCap>←</KeyCap> Drake · <KeyCap>A</KeyCap> / <KeyCap>→</KeyCap> AI
          </>
        )}
      </p>
    </div>
  );
}
