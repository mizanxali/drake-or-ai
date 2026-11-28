import type { CSSProperties } from "react";

const TICKER = [
  "Real bars",
  "Fake bars",
  "Can you tell?",
  "300 Drake",
  "300 AI",
  "Qwen3.5-9B fine-tune",
  "No skips",
  "Trust your ears",
];

export function Marquee() {
  const items = [...TICKER, ...TICKER];
  return (
    <div
      aria-hidden
      className="relative z-10 overflow-hidden border-b-4 border-ink bg-ink py-2 font-display text-sm tracking-wider text-sun uppercase select-none"
    >
      <div className="flex w-max animate-marquee gap-6 whitespace-nowrap">
        {items.map((t, i) => (
          <span key={i} className="flex items-center gap-6">
            {t}
            <span className={i % 3 === 0 ? "text-pink" : i % 3 === 1 ? "text-cyan" : "text-lime"}>
              ✦
            </span>
          </span>
        ))}
      </div>
    </div>
  );
}

function Star({ className, style }: { className?: string; style?: CSSProperties }) {
  return (
    <svg viewBox="0 0 100 100" className={className} style={style}>
      <path
        d="M50 2 L61 36 L97 36 L68 57 L79 92 L50 71 L21 92 L32 57 L3 36 L39 36 Z"
        stroke="#0b0b0f"
        strokeWidth="5"
        strokeLinejoin="round"
        fill="currentColor"
      />
    </svg>
  );
}

function Burst({ className, style }: { className?: string; style?: CSSProperties }) {
  const points = Array.from({ length: 24 }, (_, i) => {
    const a = (i / 24) * Math.PI * 2;
    const r = i % 2 ? 34 : 48;
    return `${50 + Math.cos(a) * r},${50 + Math.sin(a) * r}`;
  }).join(" ");
  return (
    <svg viewBox="0 0 100 100" className={className} style={style}>
      <polygon points={points} stroke="#0b0b0f" strokeWidth="4" strokeLinejoin="round" fill="currentColor" />
    </svg>
  );
}

/** Loud shapes drifting behind the game. Purely decorative. */
export function Backdrop() {
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 z-0 overflow-hidden">
      <Star className="absolute top-24 left-[4%] hidden w-28 animate-spin-slow text-sun md:block" />
      <Burst className="absolute right-[3%] bottom-[12%] hidden w-36 animate-spin-slow text-pink md:block" />
      <div
        className="absolute top-[38%] right-[6%] hidden size-16 animate-bob rounded-full border-4 border-ink bg-cyan shadow-brutal lg:block"
        style={{ "--tilt": "0deg" } as CSSProperties}
      />
      <div
        className="absolute bottom-[20%] left-[7%] hidden size-14 animate-bob border-4 border-ink bg-lime shadow-brutal lg:block"
        style={{ "--tilt": "12deg", animationDelay: "-1.2s" } as CSSProperties}
      />
      <Star
        className="absolute top-[62%] left-[2%] hidden w-10 animate-bob text-violet md:block"
        style={{ "--tilt": "-10deg", animationDelay: "-2s" } as CSSProperties}
      />
      <div
        className="absolute top-[18%] right-[14%] hidden h-6 w-28 animate-bob rounded-full border-4 border-ink bg-orange md:block"
        style={{ "--tilt": "-18deg", animationDelay: "-0.6s" } as CSSProperties}
      />
    </div>
  );
}

export function KeyCap({ children }: { children: React.ReactNode }) {
  return (
    <kbd className="inline-flex min-w-7 items-center justify-center rounded-md border-2 border-ink bg-white px-1.5 py-0.5 font-mono text-xs font-bold shadow-brutal-sm">
      {children}
    </kbd>
  );
}
