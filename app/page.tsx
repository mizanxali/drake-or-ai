"use client";

import { useEffect, useState } from "react";
import barsData from "@/public/bars.json";

type Bar = { id: number; text: string; ai: boolean; song: string | null };

function shuffled(): Bar[] {
  const deck = [...(barsData as Bar[])];
  for (let i = deck.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [deck[i], deck[j]] = [deck[j], deck[i]];
  }
  return deck;
}

export default function Home() {
  // Shuffled on mount rather than at render, so the server and client agree.
  const [deck, setDeck] = useState<Bar[] | null>(null);
  const [index, setIndex] = useState(0);
  const [guess, setGuess] = useState<boolean | null>(null);
  const [score, setScore] = useState(0);
  const [asked, setAsked] = useState(0);

  useEffect(() => setDeck(shuffled()), []);

  const bar = deck?.[index];
  const answered = guess !== null;
  const correct = guess === bar?.ai;

  function answer(isAI: boolean) {
    if (answered) return;
    setGuess(isAI);
    setAsked(asked + 1);
    if (isAI === bar!.ai) setScore(score + 1);
  }

  function next() {
    if (index + 1 >= deck!.length) {
      setDeck(shuffled());
      setIndex(0);
    } else {
      setIndex(index + 1);
    }
    setGuess(null);
  }

  return (
    <main className="mx-auto flex w-full max-w-xl flex-1 flex-col gap-8 px-5 py-10">
      <header className="flex items-baseline justify-between">
        <h1 className="text-lg font-semibold tracking-tight">Drake or AI</h1>
        <p className="font-mono text-sm text-zinc-500">
          {score} / {asked}
        </p>
      </header>

      <section className="flex flex-1 flex-col justify-center">
        <blockquote
          className={`rounded-2xl border p-7 text-xl leading-relaxed whitespace-pre-line transition-colors sm:text-2xl ${
            !answered
              ? "border-zinc-800 bg-zinc-900/50"
              : correct
                ? "border-emerald-600/60 bg-emerald-950/30"
                : "border-rose-600/60 bg-rose-950/30"
          }`}
        >
          {bar?.text ?? " "}
        </blockquote>

        <p className="mt-4 min-h-12 text-sm text-zinc-400">
          {answered && (
            <>
              <span
                className={`font-semibold ${correct ? "text-emerald-400" : "text-rose-400"}`}
              >
                {correct ? "Correct." : "Nope."}
              </span>{" "}
              {bar!.ai ? (
                "That one was generated."
              ) : (
                <>
                  Real Drake — <cite className="not-italic">{bar!.song}</cite>
                </>
              )}
            </>
          )}
        </p>
      </section>

      {answered ? (
        <button
          onClick={next}
          autoFocus
          className="rounded-xl bg-zinc-100 py-4 text-base font-semibold text-zinc-900 transition hover:bg-white"
        >
          Next bar
        </button>
      ) : (
        <div className="grid grid-cols-2 gap-3">
          <button
            onClick={() => answer(false)}
            disabled={!bar}
            className="rounded-xl border border-zinc-700 py-4 text-base font-semibold transition hover:border-zinc-400 hover:bg-zinc-800 disabled:opacity-40"
          >
            Drake
          </button>
          <button
            onClick={() => answer(true)}
            disabled={!bar}
            className="rounded-xl border border-zinc-700 py-4 text-base font-semibold transition hover:border-zinc-400 hover:bg-zinc-800 disabled:opacity-40"
          >
            AI
          </button>
        </div>
      )}
    </main>
  );
}
