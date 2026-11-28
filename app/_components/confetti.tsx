import type { CSSProperties } from "react";

const COLORS = ["#ffe14d", "#ff5fa8", "#45e3ff", "#b4ff4d", "#ff8c42", "#9b6bff"];

type Piece = { x: number; y: number; r: number; size: number; color: string; round: boolean; delay: number };
export type Burst = { id: number; pieces: Piece[] };

/** Randomness lives here, called from event handlers, so rendering stays pure. */
export function makeBurst(count = 36): Burst {
  const pieces = Array.from({ length: count }, () => {
    const angle = Math.random() * Math.PI * 2;
    const dist = 160 + Math.random() * 320;
    return {
      x: Math.cos(angle) * dist,
      y: Math.sin(angle) * dist * 0.7 - 120,
      r: (Math.random() - 0.5) * 720,
      size: 8 + Math.random() * 12,
      color: COLORS[Math.floor(Math.random() * COLORS.length)],
      round: Math.random() < 0.35,
      delay: Math.random() * 0.08,
    };
  });
  return { id: Date.now() + Math.random(), pieces };
}

export function Confetti({ burst }: { burst: Burst | null }) {
  if (!burst) return null;
  return (
    <div key={burst.id} aria-hidden className="pointer-events-none fixed inset-0 z-50 overflow-hidden">
      {burst.pieces.map((p, i) => (
        <span
          key={i}
          className="confetti-piece"
          style={
            {
              "--x": `${p.x}px`,
              "--y": `${p.y}px`,
              "--r": `${p.r}deg`,
              "--delay": `${p.delay}s`,
              width: p.size,
              height: p.round ? p.size : p.size * 0.6,
              background: p.color,
              borderRadius: p.round ? "9999px" : "2px",
            } as CSSProperties
          }
        />
      ))}
    </div>
  );
}
