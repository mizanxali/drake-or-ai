#!/usr/bin/env python3
"""data/drake_combined.json -> data/finetune/{train,valid}.jsonl for `mlx_lm lora`.

Each example is "Drake lyrics\\n\\n" + a run of stanzas of at most MAX_CHARS. The
header gives generation a fixed prompt to start from without naming a real song
(a title would steer the model into reciting that song). Repeated choruses are cut
after their first appearance in a song: every repeat is another epoch on the hook,
and memorised hooks are exactly what the leakage filter then throws away.
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "drake_combined.json"
OUT = ROOT / "data" / "finetune"
HEADER = "Drake lyrics\n\n"
MAX_CHARS = 1400   # ~400 Qwen tokens of lyrics; keep under --max-seq-length
VALID_SHARE = 0.05


def canon(line):
    return re.sub(r"[^a-z ]", "", line.lower()).strip()


def dedupe_repeats(lyrics):
    """Drop a line when it and the next line already appeared together earlier in the song."""
    lines = lyrics.split("\n")
    seen, out = set(), []
    for i, line in enumerate(lines):
        if not line:
            if out and out[-1]:
                out.append("")
            continue
        nxt = next((l for l in lines[i + 1:] if l), "")
        pair = (canon(line), canon(nxt))
        if pair in seen:
            continue
        seen.add(pair)
        out.append(line)
    return "\n".join(out).strip()


def chunks(lyrics):
    stanzas = [s for s in lyrics.split("\n\n") if s.strip()]
    units = []  # stanzas, with oversized ones (HF songs have no breaks) split by line
    for stanza in stanzas:
        if len(stanza) <= MAX_CHARS:
            units.append(stanza)
            continue
        cur = []
        for line in stanza.split("\n"):
            if cur and len("\n".join(cur + [line])) > MAX_CHARS:
                units.append("\n".join(cur))
                cur = []
            cur.append(line)
        if cur:
            units.append("\n".join(cur))

    cur = []
    for unit in units:
        if cur and len("\n\n".join(cur + [unit])) > MAX_CHARS:
            yield "\n\n".join(cur)
            cur = []
        cur.append(unit)
    if cur:
        yield "\n\n".join(cur)


def is_valid(song):
    h = hashlib.sha1(f"{song['source']}:{song['title']}".encode()).digest()
    return h[0] / 256 < VALID_SHARE  # split by song, so no verse sits in both sets


def main():
    songs = json.loads(SRC.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    splits = {"train": [], "valid": []}
    for song in songs:
        lyrics = dedupe_repeats(song["lyrics"])
        split = "valid" if is_valid(song) else "train"
        for chunk in chunks(lyrics):
            if len(chunk.split()) >= 20:
                splits[split].append({"text": HEADER + chunk})
    for name, rows in splits.items():
        with open(OUT / f"{name}.jsonl", "w") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        chars = sum(len(r["text"]) for r in rows)
        print(f"{name}: {len(rows)} examples, {chars:,} chars (~{chars // 3.6:,.0f} tokens)")


if __name__ == "__main__":
    main()
