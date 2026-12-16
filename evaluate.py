"""STEP 6: how well does param2-embedding find a problem in the other language?

Ground truth: the English-Kannada pairs printed in the bilingual Class 5 books.
  en->kn: each English problem against every Kannada problem (Class 5 and Class 6)
  kn->en: each Kannada problem that has a twin against every English problem
Two baselines use no model: shared numbers, and TF-IDF over characters. Results go to eval/results.md.
Everything is already in cache/, so this makes no API calls.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from embed import embed
from extract import numbers
from preprocess import MODES, mask_numbers

ROOT = Path(__file__).resolve().parent


def ranks(sim: np.ndarray, target: np.ndarray) -> np.ndarray:
    """Rank of the right answer per query. Ties count against us: the right answer goes last among equals."""
    right = sim[np.arange(len(target)), target][:, None]
    return (sim >= right - 1e-9).sum(axis=1)


def number_overlap(a: list[str], b: list[str]) -> np.ndarray:
    """Jaccard overlap of the numbers in two problems."""
    A, B = [numbers(t) for t in a], [numbers(t) for t in b]
    return np.array([[sum((x & y).values()) / max(1, sum((x | y).values())) for y in B] for x in A])


def char_tfidf(a: list[str], b: list[str]) -> np.ndarray:
    v = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)).fit(a + b)
    return (v.transform(a) @ v.transform(b).T).toarray()


def model(mode: str):
    def sim(a, b):
        return embed([mask_numbers(t, mode) for t in a]) @ embed([mask_numbers(t, mode) for t in b]).T
    return sim


def evaluate(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    methods = {"numbers only (no model)": number_overlap, "character TF-IDF (no model)": char_tfidf}
    methods |= {f"param2-embedding, {m}": model(m) for m in MODES}
    rows, misses = [], []
    for src, dst in (("en", "kn"), ("kn", "en")):
        q = df[(df["lang"] == src) & df["pair_id"].notna()]
        c = df[df["lang"] == dst].reset_index(drop=True)
        where = {p: i for i, p in c["pair_id"].items() if pd.notna(p)}
        target = np.array([where[p] for p in q["pair_id"]])
        for name, fn in methods.items():
            r = ranks(fn(q["text"].tolist(), c["text"].tolist()), target)
            rows.append({"direction": f"{src}→{dst}", "method": name, "queries": len(q), "candidates": len(c),
                         "top-1": (r == 1).mean(), "top-3": (r <= 3).mean(), "MRR": (1 / r).mean()})
            if name.startswith("param2"):
                misses += [f"{src}→{dst}, {name.split(', ')[1]}: pair {p}, right answer at rank {k}"
                           for p, k in zip(q["pair_id"], r) if k > 1]
    return pd.DataFrame(rows), misses


def report(table: pd.DataFrame, misses: list[str]) -> str:
    out = ["# Evaluation: finding the same problem in the other language", "",
           "| " + " | ".join(table.columns) + " |", "|" + " --- |" * len(table.columns)]
    for row in table.itertuples(index=False):
        out.append("| " + " | ".join(f"{v:.3f}" if isinstance(v, float) else str(v) for v in row) + " |")
    out += ["", "## Misses by param2-embedding", ""] + [f"- {m}" for m in misses] + [""]
    return "\n".join(out)


if __name__ == "__main__":
    text = report(*evaluate(pd.read_csv(ROOT / "data" / "problems.csv", dtype={"pair_id": "Int64"})))
    (ROOT / "eval").mkdir(exist_ok=True)
    (ROOT / "eval" / "results.md").write_text(text)
    print(text)
