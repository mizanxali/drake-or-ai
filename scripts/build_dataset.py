#!/usr/bin/env python3
"""Build data/drake_combined.json — one cleaned, deduplicated Drake corpus from

  * juicobowley/drake-lyrics (Kaggle, = drake_data.json): 288 album/mixtape tracks with
    Genius section tags, so verses credited to other artists can be dropped.
  * huggingartists/drake (Hugging Face): ~1.3k entries incl. singles, features, leaks and
    freestyles, but scraped with apostrophes, quotes, section tags and stanza breaks stripped.

Kaggle wins every duplicate. HF-only songs are kept whole (collaborations included, by
choice), after removing page furniture, restoring apostrophes from Kaggle's spelling, and
honouring the few inline "Verse 2: Future" style headers the HF scrape kept.
"""
import json
import math
import re
import sys
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_bars import drake_blocks, norm  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
KAGGLE = ROOT / "drake_data.json"
HF_RAW = ROOT / "data" / "raw" / "hf_drake.json"
HF_URL = "https://huggingface.co/datasets/huggingartists/drake/resolve/main/datasets.json"
OUT = ROOT / "data" / "drake_combined.json"

SHINGLE = 8        # words per shingle for duplicate detection
DUP_OVERLAP = 0.5  # a song whose shingles are this much already seen is a duplicate
MIN_WORDS = 40

TOKEN_RE = re.compile(r"'?[A-Za-z]+(?:'[A-Za-z]+)*'?")
KEY_RE = re.compile(r"[a-z]+")
HEADER_RE = re.compile(
    r"\[?(intro|outro|verse|chorus|hook|bridge|pre-chorus|post-chorus|refrain|interlude)"
    r"(?:\s*\d+)?\]?\s*(?::\s*(?P<who>[^:]{0,40}))?\]?", re.I)
EMBED_RE = re.compile(r"\d*(?:\.\d+)?K?Embed$")
JUNK_LINE_RE = re.compile(r"related songs|you might also like|lyrics from snippets?( \d+)?", re.I)
ANNOTATION_RE = re.compile(r"\[[^\]]*(\]|$)|\(x\d+\)")  # [Andreena harmonizes], [?], (x2)
NOT_A_SONG_RE = re.compile(
    r"interview|statement|letter|thank you note|tweets?\b|notepad|track ?list|history of rap"
    r"|voice ?mail|\bcover\b|mashup|audition|medley|\[note\]|conference call|speaks$|response$"
    r"|comments on|apology|award intro|new album titled", re.I)
# User-submitted pages on Genius that aren't Drake (fan "remixes", other people's raps).
FAN_UPLOADS = {
    "motto remix", "own it remix", "nacho's freestyle", "samer versace remix", "versace remix",
    "dick so big money so big remix", "jumpman freestyle", "she will freestyle", "no game",
    "true story", "freestyle 1", "im over here", "your love cant separated me from you",
    "lube land", "sidelinedreams", "why i curse", "p power",
    "wu tang freestyle i made dis shit like 2 seconds ago & i aint mix it so whatever",
}
PROSE_LINE, PROSE_SHARE = 100, 0.25  # transcripts and run-on fan uploads, not verse


def key(token):
    return token.lower().replace("'", "")


def words(text):
    return KEY_RE.findall(text.lower().replace("'", ""))


def shingles(text):
    w = words(text)
    return {tuple(w[i:i + SHINGLE]) for i in range(len(w) - SHINGLE + 1)}


# ---------------------------------------------------------------- apostrophe restoration

class Apostrophes:
    """Naive Bayes over Kaggle's spelling: P(form) * P(prev word | form) * P(next | form).

    "dont" is always "don't"; "were"/"we're" and "well"/"we'll" are decided by neighbours.
    """

    def __init__(self, texts):
        self.forms = defaultdict(Counter)
        self.left, self.right = Counter(), Counter()
        self.vocab = set()
        for text in texts:
            for line in text.split("\n"):
                toks = [t.lower() for t in TOKEN_RE.findall(line)]
                keys = ["<s>"] + [key(t) for t in toks] + ["</s>"]
                for i, tok in enumerate(toks):
                    self.forms[key(tok)][tok] += 1
                    self.left[keys[i], tok] += 1
                    self.right[tok, keys[i + 2]] += 1
                self.vocab.update(keys)

    def choose(self, k, prev, nxt):
        forms = self.forms.get(k)
        if not forms:
            # g-dropping Kaggle never saw spelt out: "skrrtin" -> "skrrtin'"
            if len(k) >= 5 and k.endswith("in") and k + "g" in self.vocab:
                return k + "'"
            return None
        if len(forms) == 1:
            return next(iter(forms))
        v = len(self.vocab)
        total = sum(forms.values())

        def score(f):
            n = forms[f]
            return (math.log(n / total)
                    + math.log((self.left[prev, f] + 1) / (n + v))
                    + math.log((self.right[f, nxt] + 1) / (n + v)))
        return max(forms, key=score)

    def restore(self, line):
        toks = list(TOKEN_RE.finditer(line))
        keys = ["<s>"] + [key(t.group()) for t in toks] + ["</s>"]
        out, pos = [], 0
        for i, m in enumerate(toks):
            tok = m.group()
            out.append(line[pos:m.start()])
            pos = m.end()
            form = None if "'" in tok else self.choose(keys[i + 1], keys[i], keys[i + 2])
            out.append(tok if not form or "'" not in form else recase(tok, form))
        out.append(line[pos:])
        return "".join(out)


def recase(original, form):
    """Insert form's apostrophes into original, keeping original's casing: Im -> I'm."""
    letters = iter(original)
    s = "".join("'" if c == "'" else next(letters) for c in form)
    return "I" + s[1:] if form.startswith("i'") else s


# ---------------------------------------------------------------- sources

def clean_line(line):
    return re.sub(r"\s{2,}", " ", ANNOTATION_RE.sub("", line)).strip()


def is_song(title, lyrics):
    if NOT_A_SONG_RE.search(title) or title.lower() in FAN_UPLOADS:
        return False
    lines = [l for l in lyrics.split("\n") if l]
    return bool(lines) and sum(len(l) > PROSE_LINE for l in lines) / len(lines) < PROSE_SHARE


def load_kaggle():
    songs = []
    for s in json.loads(KAGGLE.read_text()):
        if not s.get("lyrics"):
            continue
        blocks = [[c for c in map(clean_line, b) if c and not c.lower().startswith("lyrics from")]
                  for b in drake_blocks(s["lyrics"])]
        songs.append({
            "title": re.sub(r"\s*Lyrics$", "", norm(s["lyrics_title"])).strip("* "),
            "album": s["album"],
            "source": "kaggle",
            "url": s["lyrics_url"],
            "lyrics": "\n\n".join("\n".join(b) for b in blocks if b),
            "_raw": norm(s["lyrics"]),  # every artist's verses, for duplicate detection
        })
    return songs


def fetch_hf():
    if not HF_RAW.exists():
        HF_RAW.parent.mkdir(parents=True, exist_ok=True)
        print(f"downloading {HF_URL}", flush=True)
        urllib.request.urlretrieve(HF_URL, HF_RAW)
    return json.loads(HF_RAW.read_text())["train"]


def clean_hf(text, apos):
    """Returns (title, lyrics) or None for entries that aren't usable song lyrics."""
    text = norm(text).replace(" ", " ")
    first, _, body = text.partition("\n")
    m = re.match(r"(.*?)\s*Lyrics(.*)$", first)
    if not m or not m.group(1).strip():
        return None
    title, tail = m.group(1).strip(), m.group(2).strip()
    if title.lower() == "drake" or "tracklist" in title.lower() or re.search(r"\b(set|mix)$", tail, re.I):
        return None  # discography page / OVO Sound Radio tracklists
    lines = body.split("\n")
    if tail and not re.match(r"(lyrics from snippets?|\d*embed)$", tail, re.I):
        lines.insert(0, tail)  # the scrape glued the first lyric line onto the title

    out, keep = [], True
    for line in lines:
        line = EMBED_RE.sub("", line.strip()).strip()
        if not line or JUNK_LINE_RE.fullmatch(line):
            continue
        header = HEADER_RE.fullmatch(line)
        if header and (":" in line or line.startswith("[")):
            who = header.group("who")
            keep = not who or "drake" in who.lower()
            if out and out[-1]:
                out.append("")  # headers are the only stanza breaks this scrape kept
            continue
        line = clean_line(line)
        if keep and line:
            out.append(apos.restore(line))
    lyrics = "\n".join(out).strip()
    letters = [c for c in lyrics if c.isalpha()]
    if not letters or sum(ord(c) > 127 for c in letters) / len(letters) > 0.05:
        return None  # translations
    return title, lyrics


# ---------------------------------------------------------------- build

def main():
    kaggle = load_kaggle()
    apos = Apostrophes(s["_raw"] for s in kaggle)
    hf_raw = fetch_hf()

    stats = Counter(hf_entries=len(hf_raw))
    hf = []
    for text in hf_raw:
        cleaned = clean_hf(text, apos) if text.strip() else None
        if not cleaned:
            stats["hf_unusable"] += 1
            continue
        title, lyrics = cleaned
        hf.append({"title": title, "album": None, "source": "hf", "url": None,
                   "lyrics": lyrics, "_raw": lyrics})
    hf.sort(key=lambda s: -len(words(s["lyrics"])))  # full versions before snippets

    seen, kept = set(), []
    for song in kaggle + hf:
        if not is_song(song["title"], song["lyrics"]):
            stats[f"{song['source']}_not_a_song"] += 1
            continue
        if len(words(song["lyrics"])) < MIN_WORDS:
            stats[f"{song['source']}_too_short"] += 1
            continue
        sh = shingles(song["_raw"])
        if sh and len(sh & seen) / len(sh) >= DUP_OVERLAP:
            stats[f"{song['source']}_duplicate"] += 1
            continue
        seen |= sh
        kept.append({k: v for k, v in song.items() if k != "_raw"})

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(kept, indent=1, ensure_ascii=False))

    by_src = Counter(s["source"] for s in kept)
    n_words = Counter()
    for s in kept:
        n_words[s["source"]] += len(words(s["lyrics"]))
    print(f"wrote {OUT.relative_to(ROOT)}: {len(kept)} songs, {sum(n_words.values()):,} words")
    for src in ("kaggle", "hf"):
        print(f"  {src:6} {by_src[src]:4} songs  {n_words[src]:7,} words")
    print("  dropped:", dict(sorted((k, v) for k, v in stats.items() if k != "hf_entries")))
    all_text = "\n".join(s["lyrics"] for s in kept if s["source"] == "hf")
    per_k = 1000 * all_text.count("'") / max(1, len(all_text.split()))
    print(f"  hf apostrophes per 1k words: {per_k:.0f} (kaggle ~81, raw hf ~6)")


if __name__ == "__main__":
    main()
