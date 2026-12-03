# Drake or AI

Guess whether a bar is a real Drake lyric or written by a LoRA fine-tune of
[Qwen3.5-9B-Base](https://huggingface.co/Qwen/Qwen3.5-9B-Base).

```bash
npm install
npm run dev            # play at localhost:3000
```

The game reads `public/bars.json`: 300 real bars and 300 AI bars, built offline by the
pipeline below. Everything after this point is only needed to rebuild that file.

## Pipeline

Runs on Apple silicon with [mlx-lm](https://github.com/ml-explore/mlx-lm) (trained on an
18GB M3 Pro).

```bash
python3.14 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

### 1. Lyrics corpus

`scripts/build_dataset.py` merges two Genius scrapes into `data/drake_combined.json`
(883 songs, ~451k words):

- `drake_data.json`, from [Kaggle juicobowley/drake-lyrics](https://www.kaggle.com/datasets/juicobowley/drake-lyrics):
  288 album and mixtape tracks with section tags, so only Drake-credited sections are kept.
- [huggingartists/drake](https://huggingface.co/datasets/huggingartists/drake) on Hugging Face:
  singles, features, leaks and freestyles. Songs are kept whole, collaborations included,
  after stripping Genius page junk, tracklists, interviews and fan uploads, and restoring
  the apostrophes that scrape lost, using Kaggle's spelling as the reference.

Kaggle's version wins every duplicate.

```bash
.venv/bin/python scripts/build_dataset.py   # downloads the HF file to data/raw/ on first run
```

### 2. Fine-tune

QLoRA on the 4-bit base model, all 32 layers, rank 16. `scripts/prepare_finetune.py`
splits the corpus into ~400-token examples (repeated choruses cut, 5% of songs held out
for validation). Validation loss bottoms out just past one epoch (3.145 for the base
model, 2.941 at iteration 2000) and rises after that as the model starts memorising, so
use that checkpoint rather than the last one.

```bash
.venv/bin/python -m mlx_lm convert --hf-path Qwen/Qwen3.5-9B-Base -q --q-bits 4 \
    --q-group-size 64 --mlx-path models/qwen3.5-9b-base-4bit   # ~19GB download, 5GB result
.venv/bin/python scripts/prepare_finetune.py                    # data/finetune/{train,valid}.jsonl
caffeinate -i .venv/bin/python -m mlx_lm lora -c scripts/lora.yaml   # ~28 tok/s, checkpoint every 400 iters
mkdir -p adapters/best
cp adapters/qwen3.5-9b-drake/adapter_config.json adapters/best/
cp adapters/qwen3.5-9b-drake/0002000_adapters.safetensors adapters/best/adapters.safetensors
```

If macOS kills the run with a GPU-hang error, `scripts/lora_resume.yaml` continues it
from a checkpoint.

### 3. Bars

```bash
.venv/bin/python scripts/build_bars.py               # ~60 min, rewrites public/bars.json
.venv/bin/python scripts/build_bars.py --reuse-pool  # re-select from data/ai_pool.json, no generation
.venv/bin/python scripts/build_bars.py --check       # assert no leakage or formatting tells
.venv/bin/python scripts/eval_bars.py                # how separable real vs AI is
```

Real bars are 2–4 line windows of Drake-credited verses, spread across albums. AI bars
are generated from 2–3 word openers of real lines and must pass the same formatting
filters as the real ones. Each prompt is primed with a random real 4-line chunk that
names at least two things (places, people, brands, numbers), and sampling uses min-p
rather than top-k so rare tokens like names survive: unprimed, the model name-drops
about a third as often as Drake, which made AI bars read as generic. Any AI bar that shares a 6-word run with either source dataset
is thrown out as memorised.

The model writes three AI bars per slot (`data/ai_pool.json`). For each real bar,
`build_bars.py` keeps the candidate with the same line count and a similar length that
a cross-fitted naive Bayes finds most Drake-like and whose surface style (word length,
capitals, commas, quotes, and especially how many specific references it makes) is closest. Line counts and apostrophe use then match exactly
between the two sets.

`eval_bars.py` judges the result with a different model (logistic regression on
character n-grams plus surface stats, 5-fold cross-validation). On it, 50% means real
and AI can't be told apart:

| AI bars | detector accuracy | AUC | bars naming something (real / AI) |
|---|---|---|---|
| fine-tuned model, no selection | 64.3% | 0.789 | |
| + selection | 55.4% | 0.669 | 30% / 9% |
| + priming, min-p, reference matching (`public/bars.json`) | 56.3% | 0.655 | 30% / 28% |
