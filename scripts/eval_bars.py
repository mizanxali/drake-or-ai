#!/usr/bin/env python3
"""How easy is it to tell real from AI in a bars.json? Lower is better; 50% is a coin flip.

Logistic regression on hashed character 2-4-grams plus surface statistics (line length,
punctuation, word length...), 5-fold cross-validated and repeated over shuffles. Deliberately
a different model and feature set from the naive Bayes build_bars.py selects with, so a
selected set can't score well just by fooling its own judge.

    .venv/bin/python scripts/eval_bars.py public/bars.json [other.json ...]
"""
import json
import random
import re
import sys
import zlib
from pathlib import Path

import numpy as np

DIM = 2 ** 16


def features(text):
    s = " " + text.lower() + " "
    idx = [zlib.crc32(s[i:i + n].encode()) % DIM for n in (2, 3, 4) for i in range(len(s) - n + 1)]
    lines = text.split("\n")
    words = re.findall(r"[A-Za-z']+", text)
    stats = [
        np.mean([len(l) for l in lines]) / 50, len(lines) / 4, len(words) / 30,
        np.mean([len(w) for w in words]) / 5 if words else 0,
        text.count(",") / 3, text.count("'") / 3, text.count("?"), text.count("!"),
        text.count('"') / 2, sum(c.isupper() for c in text) / 10,
    ]
    return idx, stats


def matrix(bars):
    X = np.zeros((len(bars), DIM + 10), dtype=np.float32)
    for r, b in enumerate(bars):
        idx, stats = features(b["text"])
        np.add.at(X[r], idx, 1.0)
        X[r, :DIM] /= max(1.0, np.linalg.norm(X[r, :DIM]))
        X[r, DIM:] = stats
    return X, np.array([b["ai"] for b in bars], dtype=np.float32)


def fit(X, y, l2=1e-3, steps=300, lr=2.0):
    w, b = np.zeros(X.shape[1], dtype=np.float32), 0.0
    for _ in range(steps):
        p = 1 / (1 + np.exp(-(X @ w + b)))
        w -= lr * (X.T @ (p - y) / len(y) + l2 * w)
        b -= lr * float(np.mean(p - y))
    return w, b


def auc(scores, y):
    order = np.argsort(scores)
    ranks = np.empty(len(scores))
    ranks[order] = np.arange(1, len(scores) + 1)
    pos = y == 1
    return (ranks[pos].sum() - pos.sum() * (pos.sum() + 1) / 2) / (pos.sum() * (~pos).sum())


def evaluate(bars, k=5, repeats=3):
    X, y = matrix(bars)
    accs, aucs = [], []
    for seed in range(repeats):
        order = list(range(len(bars)))
        random.Random(seed).shuffle(order)
        scores = np.zeros(len(bars))
        for f in range(k):
            test = np.array(order[f::k])
            train = np.array([i for j, i in enumerate(order) if j % k != f])
            w, b = fit(X[train], y[train])
            scores[test] = X[test] @ w + b
        accs.append(np.mean((scores > 0) == (y == 1)))
        aucs.append(auc(scores, y))
    return float(np.mean(accs)), float(np.mean(aucs))


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_bars import references
    refs = references()
    for path in sys.argv[1:] or ["public/bars.json"]:
        bars = json.load(open(path))
        acc, a = evaluate(bars)
        rate = {ai: np.mean([refs.count(b["text"]) > 0 for b in bars if b["ai"] == ai])
                for ai in (False, True)}
        print(f"{path}: {len(bars)} bars  detector accuracy {acc:.1%}  AUC {a:.3f}  "
              f"bars naming something: real {rate[False]:.0%} / AI {rate[True]:.0%}")


if __name__ == "__main__":
    main()
