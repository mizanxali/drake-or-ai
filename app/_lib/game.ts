import barsData from "@/public/bars.json";

export type Bar = { id: number; text: string; ai: boolean; song: string | null };
export type Result = { bar: Bar; guess: boolean; correct: boolean; points: number };

export const ALL_BARS = barsData as Bar[];
export const REAL_COUNT = ALL_BARS.filter((b) => !b.ai).length;
export const AI_COUNT = ALL_BARS.length - REAL_COUNT;

export const ROUND_SIZE = 10;
export const BASE_POINTS = 100;
export const MAX_MULTIPLIER = 5;
export const HIGH_SCORE_KEY = "drake-or-ai:high-score";
const SEEN_KEY = "drake-or-ai:seen";
const MIN_PER_SIDE = 4;

export function shuffle<T>(items: readonly T[]): T[] {
  const out = [...items];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

/** Ids of bars this browser has already answered. */
export function loadSeen(): Set<number> {
  try {
    const ids: unknown = JSON.parse(localStorage.getItem(SEEN_KEY) ?? "[]");
    return new Set(Array.isArray(ids) ? ids : []);
  } catch {
    return new Set();
  }
}

export function saveSeen(seen: Set<number>) {
  try {
    localStorage.setItem(SEEN_KEY, JSON.stringify([...seen]));
  } catch {
    // Storage blocked or full: bars may repeat after a reload, nothing worse.
  }
}

/** Takes n unseen bars from one side, starting that side over once it runs short. */
function draw(ai: boolean, n: number, seen: Set<number>): Bar[] {
  const side = ALL_BARS.filter((b) => b.ai === ai);
  const fresh = side.filter((b) => !seen.has(b.id));
  if (fresh.length >= n) return shuffle(fresh).slice(0, n);
  side.forEach((b) => seen.delete(b.id));
  const rest = side.filter((b) => !fresh.includes(b));
  return [...fresh, ...shuffle(rest).slice(0, n - fresh.length)];
}

/** A round of unseen bars, split anywhere from 4/6 to 6/4 so counting doesn't give it away. */
export function dealRound(seen: Set<number>): Bar[] {
  const spread = ROUND_SIZE - 2 * MIN_PER_SIDE + 1;
  const aiCount = MIN_PER_SIDE + Math.floor(Math.random() * spread);
  return shuffle([...draw(true, aiCount, seen), ...draw(false, ROUND_SIZE - aiCount, seen)]);
}

/** Combo scoring: each correct answer in a row is worth 100 more, up to 5x. */
export function multiplierFor(streak: number) {
  return Math.min(Math.max(streak, 1), MAX_MULTIPLIER);
}

export function bestStreak(results: Result[]) {
  let best = 0;
  let run = 0;
  for (const r of results) {
    run = r.correct ? run + 1 : 0;
    best = Math.max(best, run);
  }
  return best;
}

export type Rank = { title: string; blurb: string; color: string; emoji: string };

export function rankFor(correct: number, total: number): Rank {
  const share = total ? correct / total : 0;
  if (share === 1)
    return { title: "Certified Bar Detector", blurb: "Perfect round. The model never stood a chance.", color: "bg-lime", emoji: "👑" };
  if (share >= 0.8)
    return { title: "Started From The Bottom", blurb: "Now you're here. Sharp ears.", color: "bg-cyan", emoji: "🔥" };
  if (share >= 0.6)
    return { title: "Decent Ear", blurb: "Better than a coin. Not by a ton.", color: "bg-sun", emoji: "👂" };
  if (share >= 0.4)
    return { title: "Coin Flip Energy", blurb: "Statistically, you were guessing.", color: "bg-orange", emoji: "🪙" };
  return { title: "Turing Test: Failed", blurb: "The AI fooled you. Badly.", color: "bg-pink", emoji: "🤖" };
}

export function shareText(results: Result[], score: number) {
  const correct = results.filter((r) => r.correct).length;
  const grid = results.map((r) => (r.correct ? "🟩" : "🟥")).join("");
  return `Drake or AI? ${correct}/${results.length} · ${score.toLocaleString()} pts\n${grid}`;
}
