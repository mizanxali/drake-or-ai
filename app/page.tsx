"use client";

import { useEffect, useRef, useState } from "react";
import { Confetti, makeBurst, type Burst } from "./_components/confetti";
import { Backdrop, Marquee } from "./_components/decor";
import { PlayScreen, type Popup } from "./_components/play-screen";
import { ResultsScreen } from "./_components/results-screen";
import { TitleScreen } from "./_components/title-screen";
import {
  BASE_POINTS,
  HIGH_SCORE_KEY,
  dealRound,
  loadSeen,
  multiplierFor,
  saveSeen,
  type Bar,
  type Result,
} from "./_lib/game";

type Phase = "title" | "playing" | "results";

export default function Home() {
  const [phase, setPhase] = useState<Phase>("title");
  const [round, setRound] = useState<Bar[]>([]);
  const [index, setIndex] = useState(0);
  const [guess, setGuess] = useState<boolean | null>(null);
  const [results, setResults] = useState<Result[]>([]);
  const [streak, setStreak] = useState(0);
  const [popup, setPopup] = useState<Popup | null>(null);
  const [burst, setBurst] = useState<Burst | null>(null);
  const [highScore, setHighScore] = useState(0);
  const [newBest, setNewBest] = useState(false);

  // Answered bars are remembered across reloads so they don't repeat until they run out.
  // Dealing happens on Play, never during render, so server and client agree.
  const seen = useRef<Set<number>>(new Set());

  useEffect(() => {
    seen.current = loadSeen();
    setHighScore(Number(localStorage.getItem(HIGH_SCORE_KEY)) || 0);
  }, []);

  const score = results.reduce((sum, r) => sum + r.points, 0);
  const bar = round[index];

  function start() {
    setRound(dealRound(seen.current));
    setIndex(0);
    setGuess(null);
    setResults([]);
    setStreak(0);
    setPopup(null);
    setNewBest(false);
    setPhase("playing");
  }

  function answer(isAI: boolean) {
    if (phase !== "playing" || guess !== null || !bar) return;
    const correct = isAI === bar.ai;
    const nextStreak = correct ? streak + 1 : 0;
    const points = correct ? BASE_POINTS * multiplierFor(nextStreak) : 0;
    seen.current.add(bar.id);
    saveSeen(seen.current);
    setGuess(isAI);
    setStreak(nextStreak);
    setResults([...results, { bar, guess: isAI, correct, points }]);
    setPopup({ id: Date.now(), points });
    if (correct) setBurst(makeBurst(nextStreak >= 3 ? 60 : 36));
  }

  function next() {
    if (guess === null) return;
    if (index + 1 < round.length) {
      setIndex(index + 1);
      setGuess(null);
      return;
    }
    if (score > highScore) {
      setHighScore(score);
      setNewBest(true);
      localStorage.setItem(HIGH_SCORE_KEY, String(score));
      setBurst(makeBurst(90));
    }
    setPhase("results");
  }

  function home() {
    setPhase("title");
  }

  // Keyboard controls. Enter/Space on a focused button is left to the button
  // itself, otherwise it would fire twice.
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.repeat || e.metaKey || e.ctrlKey || e.altKey) return;
      if (document.querySelector("dialog[open]")) return; // reading the info, not playing
      const key = e.key.toLowerCase();
      const confirm = key === "enter" || key === " ";
      if (confirm && (e.target as HTMLElement | null)?.closest("button")) return;

      if (phase !== "playing") {
        if (confirm) {
          e.preventDefault();
          start();
        }
        return;
      }
      if (guess === null) {
        if (key === "d" || key === "arrowleft") answer(false);
        else if (key === "a" || key === "arrowright") answer(true);
      } else if (confirm) {
        e.preventDefault();
        next();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  return (
    <>
      <Marquee />
      <Backdrop />
      <Confetti burst={burst} />
      <main className="relative z-10 mx-auto flex w-full max-w-2xl flex-1 flex-col px-5">
        {phase === "title" && <TitleScreen highScore={highScore} onStart={start} />}
        {phase === "playing" && bar && (
          <PlayScreen
            bar={bar}
            index={index}
            total={round.length}
            results={results}
            score={score}
            streak={streak}
            guess={guess}
            popup={popup}
            onGuess={answer}
            onNext={next}
            onHome={home}
          />
        )}
        {phase === "results" && (
          <ResultsScreen results={results} score={score} newBest={newBest} onRestart={start} onHome={home} />
        )}
      </main>
    </>
  );
}
