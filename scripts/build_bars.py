#!/usr/bin/env python3
"""Build public/bars.json — real Drake bars from drake_data.json, AI bars from the
Qwen3.5-9B-Base LoRA fine-tune (see README).

The model was trained on these same lyrics, so it sometimes reproduces real ones. Every
generation is filtered against both source datasets before it can be labelled "AI".
Run with --check to assert the output file is sane.
"""
import argparse
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "drake_data.json"
HF_RAW = ROOT / "data" / "raw" / "hf_drake.json"  # fetched by scripts/build_dataset.py
OUT = ROOT / "public" / "bars.json"
POOL = ROOT / "data" / "ai_pool.json"  # oversampled AI bars, for re-running the selection

MODEL = ROOT / "models" / "qwen3.5-9b-base-4bit"
ADAPTER = ROOT / "adapters" / "best"
NGRAM = 6                    # shared n-gram of this length => treat as memorised
MIN_LINE, MAX_LINE = 15, 90  # chars
MIN_LINES, MAX_LINES = 2, 4

SECTION_RE = re.compile(r"^\[(.+?)\]\s*$")
# Genius spells contractions with apostrophes; a "dont" or "Im" (common in the HF scrape
# the model partly learned from) would let a player spot an AI bar without reading it.
NO_APOSTROPHE = frozenset("""dont cant wont aint isnt arent wasnt werent doesnt didnt couldnt
wouldnt shouldnt havent hasnt hadnt youre theyre theres whats thats youve theyve weve
im ive youll theyll wouldve couldve shouldve yall gon its""".split())
WORD_RE = re.compile(r"[a-z']+")
LAUGH_RE = re.compile(r"\b(?:h[ae]){2,}h?\b|\blol\b|\blmao\b", re.I)
# A bar ending on one of these was cut off mid-thought: "patience to get across with the"
DANGLING = frozenset("the a an my your his her their our and of from".split())


def norm(text):
    for a, b in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'), ("​", "")):
        text = text.replace(a, b)
    return text


def load_songs():
    return [s for s in json.loads(DATA.read_text()) if s.get("lyrics")]


def reference_corpus(songs):
    """Every lyric the generator could have memorised: the raw text of both datasets it was
    trained on (the HF scrape has apostrophes stripped; ngrams() ignores them)."""
    if not HF_RAW.exists():
        sys.exit(f"{HF_RAW.relative_to(ROOT)} missing: run scripts/build_dataset.py first")
    hf = json.loads(HF_RAW.read_text())["train"]
    return "\n".join([norm(s["lyrics"]) for s in songs] + [norm(t) for t in hf])


def drake_blocks(lyrics):
    """Contiguous line-blocks from sections credited to Drake (or credited to nobody)."""
    block, keep = [], True
    for raw in lyrics.split("\n"):
        line = norm(raw).strip()
        header = SECTION_RE.match(line)
        if header:
            if block and keep:
                yield block
            block = []
            tag = header.group(1)
            keep = "drake" in tag.lower() if ":" in tag else True
        elif line:
            block.append(line)
        else:
            if block and keep:
                yield block
            block = []
    if block and keep:
        yield block


def windows(lines, lo=MIN_LINES, hi=MAX_LINES):
    for n in range(lo, hi + 1):
        for i in range(len(lines) - n + 1):
            yield lines[i:i + n]


def ok_chunk(lines):
    """Applied identically to real and AI bars so neither class has a structural tell."""
    if not MIN_LINES <= len(lines) <= MAX_LINES:
        return False
    for line in lines:
        if not MIN_LINE <= len(line) <= MAX_LINE:
            return False
        if "[" in line or "]" in line:
            return False
        if not line[0].isupper():
            return False
        if not re.search(r"[a-zA-Z]", line):
            return False
        if "\ufffd" in line:
            return False  # broken byte from the tokenizer
        if NO_APOSTROPHE & set(WORD_RE.findall(line.lower())):
            return False
        if line.lower().startswith("lyrics from"):
            return False
        # Genius page furniture the model memorised: "...uh-uhEmbedAll I Need Lyrics"
        if re.search(r"embed|contributor|you might also like", line, re.I):
            return False
        if LAUGH_RE.search(line):
            return False  # "Hahaha, goodnight"
        words = WORD_RE.findall(line.lower())
        if len(words) < 3 or len(set(words)) <= len(words) // 3:
            return False  # "Yeah, yeah, yeah, yeah"
    text = "\n".join(lines)
    if text.count('"') % 2:
        return False  # unbalanced quote: 'from "Ayy's home in Calabasas'
    last = WORD_RE.findall(lines[-1].lower())
    if last and last[-1] in DANGLING:
        return False
    flat = [re.sub(r"[^a-z ]", "", l.lower()) for l in lines]
    return len(set(flat)) == len(flat)  # no repeated line inside a bar


def shape_of(text):
    """The surface features a player could learn to spot without reading the words:
    how many lines, and whether it uses apostrophes. Both are matched exactly between
    the real and AI sets."""
    return text.count("\n") + 1, "'" in text


def ngrams(text, n=NGRAM):
    # Apostrophes dropped so "dont" in the HF scrape matches "don't" in a generated bar.
    words = re.findall(r"[a-z]+", text.lower().replace("'", ""))
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def real_windows(songs):
    """Every eligible real bar: (album, bar), including overlapping windows of one verse."""
    seen = set()  # global: some tracks appear on two albums (So Far Gone / the EP)
    for song in songs:
        title = re.sub(r"\s*Lyrics$", "", norm(song["lyrics_title"])).strip("* ")
        for block in drake_blocks(song["lyrics"]):
            for chunk in windows(block):
                text = "\n".join(chunk)
                if text in seen or not ok_chunk(chunk):
                    continue
                seen.add(text)
                yield song["album"], {"text": text, "ai": False, "song": title}


def real_bars(songs, want, rng):
    by_album = defaultdict(list)
    for album, bar in real_windows(songs):
        by_album[album].append(bar)

    for pool in by_album.values():
        rng.shuffle(pool)
    picked, taken, albums = [], set(), sorted(by_album)  # round-robin: no album dominates
    while len(picked) < want:
        progressed = False
        for album in albums:
            pool = by_album[album]
            while pool and len(picked) < want:
                bar = pool.pop()
                grams = ngrams(bar["text"])
                if grams & taken:
                    continue  # overlapping window of a verse already used
                taken |= grams
                picked.append(bar)
                progressed = True
                break
        if not progressed:
            break
    return picked


# ---------------------------------------------------------------- specific references
# Drake name-drops constantly — "the 6", "40", "Weston Road", "Alyx", "Billboard" — and the
# fine-tune does it about a third as often, which reads as generic. These helpers count
# references so generation can be primed with them and selection can match them.

REF_TOKEN_RE = re.compile(r"[A-Za-z0-9][\w'.&-]*")
NOT_REFS = frozenset("i i'm i'll i've i'd i'ma i'mma ok god lord aye ayy".split())


class References:
    """A capitalised word mid-line is a reference if the corpus (almost) never writes it in
    lower case mid-line: keeps Houston, OVO, Benz; drops Yeah, Money, What, which Genius
    capitalises after commas. Words the corpus never uses count too (a model-invented
    name is still a name). Numbers always count. Adjacent tokens are one reference."""

    def __init__(self, songs):
        self.upper, self.lower = Counter(), Counter()
        for song in songs:
            for line in norm(song["lyrics"]).split("\n"):
                if line.startswith("["):
                    continue
                for w in REF_TOKEN_RE.findall(line)[1:]:
                    (self.upper if w[0].isupper() else self.lower)[w.lower()] += 1

    def is_ref(self, word):
        if any(c.isdigit() for c in word):
            return True
        w = word.lower()
        return (word[0].isupper() and w not in NOT_REFS
                and self.lower[w] <= 0.2 * self.upper[w])

    def spans(self, text):
        out = []
        for line in text.split("\n"):
            run = []
            for w in REF_TOKEN_RE.findall(line)[1:]:  # line-initial capitals are just style
                if self.is_ref(w):
                    run.append(w)
                elif run:
                    out.append(" ".join(run))
                    run = []
            if run:
                out.append(" ".join(run))
        return out

    def count(self, text):
        return len(self.spans(text))


_REFS = None


def references():
    global _REFS
    if _REFS is None:
        _REFS = References(load_songs())
    return _REFS


def primers(songs, refs):
    """Real stanzas dense with references, shown to the model before each opener so it
    continues in that register. Only the opener and continuation are kept, never these."""
    out = []
    for song in songs:
        for block in drake_blocks(song["lyrics"]):
            for i in range(0, len(block) - 3, 4):  # 4-line chunks; Genius sections run 8-16
                chunk = block[i:i + 4]
                if (all(MIN_LINE <= len(l) <= MAX_LINE for l in chunk)  # lyrics, not skits
                        and refs.count("\n".join(chunk)) >= 2):
                    out.append("\n".join(chunk))
    return out


FINETUNE_HEADER = "Drake lyrics\n\n"  # must match scripts/prepare_finetune.py


def make_generator(model, adapter, seed, primer_pool=None):
    """Returns gen(prompts) -> prompt + continuation for each prompt, from the MLX model
    prompted with the header it was fine-tuned on (plus a random primer stanza, if given:
    training examples are runs of stanzas, so "header, stanza, blank line, opener" is
    exactly the shape it learned to continue)."""
    import mlx.core as mx
    from mlx_lm import batch_generate, load
    from mlx_lm.sample_utils import make_logits_processors, make_sampler

    print(f"loading {model}" + (f" + {adapter}" if adapter else "") + " ...", flush=True)
    mx.random.seed(seed)
    lm, tok = load(str(model), adapter_path=str(adapter) if adapter else None)
    # min-p instead of top-k/top-p: top-k 50 clipped exactly the rare tokens names are made
    # of, while min-p still cuts the junk tail relative to the top candidate.
    sampler = make_sampler(temp=1.0, min_p=0.05)
    procs = make_logits_processors(repetition_penalty=1.1)
    pick = random.Random(seed)

    def gen(prompts):
        ctx = [FINETUNE_HEADER + (pick.choice(primer_pool) + "\n\n" if primer_pool else "")
               for _ in prompts]
        ids = [tok.encode(c + p) for c, p in zip(ctx, prompts)]
        out = batch_generate(lm, tok, ids, max_tokens=80, sampler=sampler,
                             logits_processors=procs)
        return [p + t for p, t in zip(prompts, out.texts)]
    return gen


def ai_bars(n_raw, rng, seed, songs, shapes, model=MODEL, adapter=ADAPTER):
    corpus = reference_corpus(songs)
    corpus_ngrams = ngrams(corpus)
    corpus_lines = {re.sub(r"[^a-z ]", "", l.lower()).strip()
                    for l in corpus.split("\n") if l.strip()}

    kaggle = "\n".join(norm(s["lyrics"]) for s in songs)  # HF lines would prompt "Im ..."
    openers = sorted({" ".join(l.split()[:rng.choice([2, 3])])
                      for l in kaggle.split("\n")
                      if not l.startswith("[") and len(l.split()) > 6})
    prompts = [rng.choice(openers) for _ in range(n_raw)]

    gen = make_generator(model, adapter, seed, primers(songs, references()))

    # Fill a quota per line-count instead of sampling: longer bars fail the filters more
    # often, so sampling quietly skews the AI set short — which is a tell on its own.
    quota = Counter(shapes)
    bars, taken_ngrams, seen = [], set(), set()
    batch = 16
    for start in range(0, len(prompts), batch):
        if not any(v > 0 for v in quota.values()):
            break
        for text in gen(prompts[start:start + batch]):
            text = norm(text)
            text = re.sub(r"\[.*?\]", "", text)           # section tags are an instant tell
            lines = [l.strip() for l in text.split("\n") if l.strip() and "[" not in l]
            lines = lines[:-1]                            # last line is cut off mid-thought
            short = [k for k, v in quota.items() if v > 0]
            if not short:
                break
            want_shape = rng.choices(short, weights=[quota[k] for k in short])[0]
            n = want_shape[0]
            for chunk in windows(lines, n, n):
                body = "\n".join(chunk)
                if body in seen or shape_of(body) != want_shape or not ok_chunk(chunk):
                    continue
                grams = ngrams(body)
                if grams & corpus_ngrams or grams & taken_ngrams:
                    continue                              # memorised, or repeats an earlier bar
                if any(re.sub(r"[^a-z ]", "", l.lower()).strip() in corpus_lines for l in chunk):
                    continue                              # short verbatim line the n-grams miss
                seen.add(body)
                taken_ngrams |= grams
                bars.append({"text": body, "ai": True, "song": None})
                quota[want_shape] -= 1
                break
        print(f"  {start + batch}/{len(prompts)} prompts -> {len(bars)} bars "
              f"(still want {dict(sorted((k, v) for k, v in quota.items() if v > 0))})", flush=True)
    return bars


# ---------------------------------------------------------------- adversarial selection
# Generate several AI bars per slot, then keep the ones a real-vs-AI classifier finds most
# Drake-like. The classifier is naive Bayes over words, word pairs and character n-grams;
# scripts/eval_bars.py judges the result with a different model so the score isn't
# self-graded.

def nb_features(text):
    w = re.findall(r"[a-z']+", text.lower())
    f = w + [a + " " + b for a, b in zip(w, w[1:])]
    s = " " + text.lower() + " "
    return f + [s[i:i + n] for n in (3, 4, 5) for i in range(len(s) - n + 1)]


class NaiveBayes:
    def __init__(self, real_texts, ai_texts):
        self.counts = {}
        for label, texts in ((False, real_texts), (True, ai_texts)):
            c = Counter()
            for t in texts:
                c.update(set(nb_features(t)))
            self.counts[label] = c
        self.vocab = len(set(self.counts[False]) | set(self.counts[True]))
        self.total = {k: sum(c.values()) for k, c in self.counts.items()}

    def realness(self, text):
        """Mean per-feature log-odds of real over AI (length-normalised, higher = more real)."""
        feats = set(nb_features(text))
        lo = sum(math.log((self.counts[False][f] + 1) / (self.total[False] + self.vocab))
                 - math.log((self.counts[True][f] + 1) / (self.total[True] + self.vocab))
                 for f in feats)
        return lo / max(1, len(feats))


STYLE_WEIGHT = 1.0


def style(text):
    """Surface habits that separate Drake from the model even when the words pass: he uses
    longer words, more specific references (names, places, brands, numbers), more commas
    and quotes. Scaled so each dimension's typical spread is ~1."""
    words = re.findall(r"[A-Za-z']+", text)
    return (sum(map(len, words)) / max(1, len(words)) / 0.6, text.count(",") / 1.2,
            sum(c.isupper() for c in text) / 2.5, text.count('"') / 0.5, len(words) / 8,
            references().count(text) / 0.2)  # weighted ~3x: one missing name is a big tell


def adversarial_pick(real, pool, songs, rng, folds=5):
    """For each real bar, the unused AI bar of the same line count and similar length that
    looks most real and most like that bar's style. Every pool bar is scored by a model
    that never trained on it."""
    reference = [b["text"] for _, b in real_windows(songs)]
    pool = pool[:]
    rng.shuffle(pool)
    for k in range(folds):
        held = pool[k::folds]
        nb = NaiveBayes(reference, [b["text"] for i, b in enumerate(pool) if i % folds != k])
        for bar in held:
            bar["_score"] = nb.realness(bar["text"])

    mean = sum(b["_score"] for b in pool) / len(pool)
    spread = math.sqrt(sum((b["_score"] - mean) ** 2 for b in pool) / len(pool)) or 1.0
    by_shape = defaultdict(list)
    for bar in pool:
        by_shape[shape_of(bar["text"])].append(bar)
    picked = []
    for bar in sorted(real, key=lambda b: rng.random()):
        cands = by_shape[shape_of(bar["text"])]
        if not cands:
            continue
        n = len(bar["text"])
        near = [c for c in cands if abs(len(c["text"]) - n) <= max(8, 0.15 * n)]
        if not near:
            near = sorted(cands, key=lambda c: abs(len(c["text"]) - n))[:5]
        target = style(bar["text"])
        best = max(near, key=lambda c: c["_score"] / spread
                   - STYLE_WEIGHT * math.dist(style(c["text"]), target))
        cands.remove(best)
        picked.append(best)
    for bar in pool:
        bar.pop("_score", None)
    return picked


def balance(real, fake):
    """Trim both sets so every shape is equally represented in each."""
    def by_shape(bars):
        out = defaultdict(list)
        for bar in bars:
            out[shape_of(bar["text"])].append(bar)
        return out

    r, f = by_shape(real), by_shape(fake)
    kept_r, kept_f = [], []
    for n in sorted(set(r) | set(f)):
        take = min(len(r[n]), len(f[n]))
        kept_r += r[n][:take]
        kept_f += f[n][:take]
    return kept_r, kept_f


def check():
    bars = json.loads(OUT.read_text())
    real = [b for b in bars if not b["ai"]]
    fake = [b for b in bars if b["ai"]]
    assert real and fake, "need both classes"
    assert len({b["text"] for b in bars}) == len(bars), "duplicate bars"
    assert all(b["id"] == i for i, b in enumerate(bars)), "ids not sequential"
    assert all(not b["ai"] or b["song"] is None for b in bars), "AI bar has a song title"
    assert all(b["ai"] or b["song"] for b in bars), "real bar missing song title"
    assert not any("[" in b["text"] or "]" in b["text"] for b in bars), "section tag leaked"
    assert not any("’" in b["text"] for b in bars), "curly apostrophe (punctuation tell)"

    corpus_ngrams = ngrams(reference_corpus(load_songs()))
    for bar in fake:
        assert not ngrams(bar["text"]) & corpus_ngrams, f"memorised real lyric:\n{bar['text']}"

    def shape(group):
        lines = [l for b in group for l in b["text"].split("\n")]
        return (sum(len(b["text"].split("\n")) for b in group) / len(group),
                sum(len(l) for l in lines) / len(lines))
    (rl, rc), (fl, fc) = shape(real), shape(fake)
    assert abs(rl - fl) < 0.3, f"line-count tell: real {rl:.2f} vs ai {fl:.2f}"
    assert abs(rc - fc) < 8, f"line-length tell: real {rc:.1f} vs ai {fc:.1f}"

    def apos(group):
        return sum("'" in b["text"] for b in group) / len(group)
    ra, fa = apos(real), apos(fake)
    assert abs(ra - fa) < 0.25, f"apostrophe tell: real {ra:.2f} vs ai {fa:.2f}"
    print(f"ok: {len(real)} real / {len(fake)} ai, lines {rl:.2f}/{fl:.2f}, "
          f"chars {rc:.1f}/{fc:.1f}, apostrophes {ra:.2f}/{fa:.2f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="validate an existing bars.json")
    ap.add_argument("-n", type=int, default=300, help="bars per class")
    ap.add_argument("--raw", type=int, default=5000, help="generation prompts to try (at most)")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--model", type=Path, default=MODEL, help="4-bit MLX base model directory")
    ap.add_argument("--adapter", type=Path, default=ADAPTER, help="LoRA adapter directory")
    ap.add_argument("--oversample", type=int, default=3,
                    help="generate this many AI bars per slot and keep the most real-looking")
    ap.add_argument("--reuse-pool", action="store_true",
                    help=f"skip generation and select from {POOL.relative_to(ROOT)}")
    args = ap.parse_args()

    if args.check:
        return check()

    rng = random.Random(args.seed)
    songs = load_songs()
    real = real_bars(songs, args.n, rng)
    shapes = [shape_of(b["text"]) for b in real]
    if args.reuse_pool:
        fake = json.loads(POOL.read_text())
    else:
        fake = ai_bars(args.raw, rng, args.seed, songs, shapes * args.oversample,
                       model=args.model, adapter=args.adapter)
    if args.oversample > 1 or args.reuse_pool:
        POOL.parent.mkdir(exist_ok=True)
        POOL.write_text(json.dumps(fake, indent=1))
        print(f"AI pool: {len(fake)} bars ({POOL.relative_to(ROOT)}); selecting {len(real)}")
        fake = adversarial_pick(real, fake, songs, rng)
    if len(fake) < args.n:
        print(f"warning: only {len(fake)} AI bars, raise --raw", file=sys.stderr)
    real, fake = balance(real, fake)  # equal counts, identical line-count spread

    bars = real + fake
    rng.shuffle(bars)
    for i, bar in enumerate(bars):
        bar["id"] = i
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(bars, indent=1))
    print(f"wrote {OUT} ({len(real)} real, {len(fake)} ai)")
    check()


if __name__ == "__main__":
    main()
