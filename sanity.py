"""STEP 3 sanity check: can param2-embedding match an English maths word problem to its Kannada-medium version?

Input: 24 pairs picked from data/problems.csv (made by extract.py), verbatim from the KTBS bilingual Class 5 books.
A CSV with columns id, en, kn can be given instead.
Output: top-1 and MRR for en->kn and kn->en under raw / words / mask, plus the similarity matrix
for the best mode. Printed and written to eval/sanity.md.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from embed import embed
from preprocess import MODES, mask_numbers

ROOT = Path(__file__).resolve().parent
PAIR_IDS = [20, 23, 26, 35, 36, 45, 47, 55, 56, 57, 58, 59, 60, 62, 64, 65, 85, 87, 88, 90, 110, 112, 113, 136]


def load_pairs(csv_path: Path | None) -> pd.DataFrame:
    if csv_path:
        return pd.read_csv(csv_path, dtype=str).dropna(subset=["en", "kn"])
    df = pd.read_csv(ROOT / "data" / "problems.csv", dtype={"pair_id": "Int64"})
    df = df[df["pair_id"].notna()].pivot(index="pair_id", columns="lang", values="text")
    return df.loc[PAIR_IDS].reset_index(drop=True).assign(id=range(1, len(PAIR_IDS) + 1))


def rank_metrics(sim: np.ndarray) -> tuple[float, float]:
    """sim[i, j] = similarity of query i to candidate j; the right answer for query i is candidate i."""
    correct = np.diag(sim)[:, None]
    ranks = 1 + (sim > correct).sum(axis=1)
    return float((ranks == 1).mean()), float((1 / ranks).mean())


def to_md(df: pd.DataFrame) -> str:
    """Markdown table with 3 decimals (pandas' own to_markdown needs an extra library)."""
    lines = [[df.index.name or "", *df.columns], ["---"] * (df.shape[1] + 1)]
    lines += [[str(i), *(f"{v:.3f}" for v in row)] for i, row in zip(df.index, df.to_numpy())]
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)


def run(csv_path: Path | None = None) -> str:
    df = load_pairs(csv_path)
    rows, sims = [], {}
    for mode in MODES:
        en = embed([mask_numbers(t, mode) for t in df.en])
        kn = embed([mask_numbers(t, mode) for t in df.kn])
        sim = en @ kn.T  # rows: English, columns: Kannada
        sims[mode] = sim
        e2k, e2k_mrr = rank_metrics(sim)
        k2e, k2e_mrr = rank_metrics(sim.T)
        rows.append({"mode": mode, "en→kn top-1": e2k, "en→kn MRR": e2k_mrr,
                     "kn→en top-1": k2e, "kn→en MRR": k2e_mrr,
                     "mean MRR": (e2k_mrr + k2e_mrr) / 2})
    table = pd.DataFrame(rows).set_index("mode")
    best = table["mean MRR"].idxmax()
    mat = pd.DataFrame(sims[best], index=[f"en:{i}" for i in df.id], columns=[f"kn:{i}" for i in df.id])
    diag = np.diag(sims[best])
    off = sims[best][~np.eye(len(df), dtype=bool)]
    out = (f"# Sanity check: {len(df)} EN↔KN pairs\n\n"
           f"{to_md(table)}\n\n"
           f"Best mode: **{best}**. Mean similarity of matched pairs {diag.mean():.3f} "
           f"vs. mismatched pairs {off.mean():.3f} (gap {diag.mean() - off.mean():.3f}).\n\n"
           f"## Similarity matrix ({best}), rows = English, columns = Kannada\n\n"
           f"{to_md(mat)}\n")
    (ROOT / "eval").mkdir(exist_ok=True)
    (ROOT / "eval" / "sanity.md").write_text(out)
    return out


if __name__ == "__main__":
    print(run(Path(sys.argv[1]) if len(sys.argv) > 1 else None))
