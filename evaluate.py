"""STEP 6: how well does param2-embedding find a problem in the other language?

English to Kannada leads, because the app is for a Kannada-medium student reading an English problem.

Ground truth: the English-Kannada pairs printed in the bilingual Class 5 books. Once English-medium books are added, the
pairs between editions (same exercise, question and numbers, see extract.py) are scored in a section of their own.
  en->kn: each English problem against every Kannada problem, Classes 5 to 10
  kn->en: each Kannada problem that has a twin against every English problem
The three number modes are compared on the first four books only (the bilingual Class 5 and the Class 6 ones), because
only the unchanged text of the other books is embedded.
Two baselines use no model: shared numbers, and TF-IDF over characters.
It also checks the embeddings against the hand-assigned meta-classes: nearest neighbours, and k-means clusters made
without seeing any labels. Results go to eval/results.md.
Everything is already in cache/, so this makes no API calls.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import adjusted_rand_score

from embed import embed
from extract import numbers
from preprocess import MODES, mask_numbers
from topics import META_CLASSES, analyse, md_table, with_topics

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


def evaluate(df: pd.DataFrame, modes=MODES, asked=None) -> tuple[pd.DataFrame, list[str]]:
    """Scores for the paired problems; `asked` limits the queries to some rows, but every problem stays a candidate."""
    asked = df["pair_id"].notna() if asked is None else asked & df["pair_id"].notna()
    methods = {"numbers only (no model)": number_overlap, "character TF-IDF (no model)": char_tfidf}
    methods |= {f"param2-embedding, {m}": model(m) for m in modes}
    rows, misses = [], []
    for src, dst in (("en", "kn"), ("kn", "en")):
        q = df[(df["lang"] == src) & asked]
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


def purity(clusters: np.ndarray, labels: np.ndarray) -> float:
    """Share of problems that carry the most common label of their cluster."""
    return pd.crosstab(clusters, labels).max(axis=1).sum() / len(labels)


def cluster_report(df: pd.DataFrame, vecs: np.ndarray, k: int = 4) -> str:
    labels = df["meta_class"].to_numpy()
    runs = [KMeans(k, n_init=10, random_state=s).fit_predict(vecs) for s in range(10)]
    pur, ari = [purity(r, labels) for r in runs], [adjusted_rand_score(labels, r) for r in runs]
    rng = np.random.default_rng(0)
    shuffled = np.mean([purity(runs[0], rng.permutation(labels)) for _ in range(200)])
    tab = pd.crosstab(runs[0], labels).reindex(columns=META_CLASSES, fill_value=0)
    rows = [[f"Cluster {i + 1}", *map(int, r), f"{(df['class'][runs[0] == i] == 6).mean():.0%}"]
            for i, r in zip(tab.index, tab.to_numpy())]
    return "\n\n".join([
        f"## K-means clusters (k={k}) against the meta-classes",
        "K-means ran on the cached vectors and saw no labels. Purity is the share of problems carrying their cluster's "
        "most common meta-class. The adjusted Rand index (ARI) is 0 for random grouping and 1 for a perfect match.",
        md_table(["Measure", "Seed 0", "Mean of 10 seeds", "Range", "Shuffled labels"],
                 [["Purity", f"{pur[0]:.3f}", f"{np.mean(pur):.3f}", f"{min(pur):.3f}–{max(pur):.3f}", f"{shuffled:.3f}"],
                  ["ARI", f"{ari[0]:.3f}", f"{np.mean(ari):.3f}", f"{min(ari):.3f}–{max(ari):.3f}", "0.000"]]),
        "Problems per cluster (seed 0):", md_table(["", *META_CLASSES, "From Class 6"], rows)])


def meta_report(df: pd.DataFrame, vecs: np.ndarray) -> str:
    topic, meta = analyse(df, vecs, "topic")[0], analyse(df, vecs, "meta_class")[0]
    rows = [[a[0], a[1], f"{a[2]:.0%}", f"{a[3]:.0%}", f"{b[2]:.0%}", f"{b[3]:.0%}"]
            for a, b in zip(topic.itertuples(index=False, name=None), meta.itertuples(index=False, name=None))]
    return "\n\n".join([
        "## Nearest problem: same topic, same meta-class",
        "Labels are assigned by hand from the textbook chapters, not by the model. A problem's own printed translation "
        "does not count as its nearest. Chance is worked out separately for each test and label.",
        md_table(["Test", "Problems", "Same topic", "By chance", "Same meta-class", "By chance"], rows)])


def report(title: str, table: pd.DataFrame, misses: list[str]) -> str:
    out = [title, "",
           "| " + " | ".join(table.columns) + " |", "|" + " --- |" * len(table.columns)]
    for row in table.itertuples(index=False):
        out.append("| " + " | ".join(f"{v:.3f}" if isinstance(v, float) else str(v) for v in row) + " |")
    out += ["", "Misses by param2-embedding:", ""] + [f"- {m}" for m in misses] + [""]
    return "\n".join(out)


def summary(sets: dict[str, pd.DataFrame]) -> str:
    """The top of the report: English to Kannada first, then the other direction in one line."""
    rows, back = [], []
    for name, t in sets.items():
        for r in t[t["direction"] == "en→kn"].to_dict("records"):
            rows.append([name, r["method"].removesuffix(", raw"), r["queries"], f"{r['top-1']:.1%}", f"{r['top-3']:.1%}"])
        best = t[(t["direction"] == "kn→en") & t["method"].str.startswith("param2")].iloc[0]
        back.append(f"{best['top-1']:.1%} ({name.lower()})")
    return "\n\n".join([
        "## Main result: English → Kannada",
        "The app is for a Kannada-medium student reading an English problem. Given the English problem, how often does its Kannada "
        "version come first, or in the first three, among all Kannada problems?",
        md_table(["Known pairs", "Method", "Problems", "Comes first", "In the first three"], rows),
        f"Kannada → English, the app's second mode: param2-embedding puts the right problem first for {' and '.join(back)}.",
        "Each query is the publisher's own text, so this does not measure questions in a student's own words: see own_words.md.", ""])


if __name__ == "__main__":
    problems = with_topics(pd.read_csv(ROOT / "data" / "problems.csv", dtype={"pair_id": "Int64"}))
    vectors = embed(problems["text"].tolist())
    first = problems[(problems["book"] == "bilingual") | (problems["book"] == "kannada") & (problems["class"] == 6)]
    first = first.assign(pair_id=first["pair_id"].where(first["book"] == "bilingual"))
    printed = problems["book"] == "bilingual"
    matched = problems["pair_id"].notna() & ~printed
    main_table, main_misses = evaluate(problems, ("raw",), printed)
    sets = {"Bilingual books, Class 5": main_table}
    if matched.any():
        sets["Separate editions, Classes 6 to 10"], edition_misses = evaluate(problems, ("raw",), matched)
    editions = [report("## Matching the English-medium and Kannada-medium editions, all books", sets["Separate editions, Classes 6 to 10"], edition_misses),
                "These pairs were chosen because their numbers agree, so the numbers-only method has an advantage here.", ""] if matched.any() else []
    text = "\n".join(["# Evaluation", "", summary(sets),
                      report("## Finding the same problem in the other language, all books", main_table, main_misses), *editions,
                      report("## The three number modes, first four books", *evaluate(first)), meta_report(problems, vectors), "", cluster_report(problems, vectors), ""])
    (ROOT / "eval").mkdir(exist_ok=True)
    (ROOT / "eval" / "results.md").write_text(text)
    print(text)
