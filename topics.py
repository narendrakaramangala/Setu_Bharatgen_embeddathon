"""Topic categories and a t-SNE map of the param2-embedding vectors. Uses cached vectors only: no API calls.

A problem's topic comes from the textbook chapter it is printed in, not from the model, so the topics can be used to
check the model. Chapters are grouped into shared topics by hand in books.py, and topics into four meta-classes by hand
in data/meta_classes.csv.
Writes eval/topics.md (category list and scores) and eval/topic_map.html (the map). Neither contains textbook problems.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from books import CHAPTERS, SKIP, UNSORTED, chapter
from embed import embed

ROOT = Path(__file__).resolve().parent
META_CLASSES = ["Arithmetic", "Algebra (patterns)", "Geometry", "Measurement and data"]


def load_meta() -> dict[str, str]:
    meta = pd.read_csv(ROOT / "data" / "meta_classes.csv").set_index("topic")["meta_class"].to_dict()
    topics = {t for chapters in CHAPTERS.values() for _, _, t in chapters} - {SKIP}
    if set(meta) != topics or not set(meta.values()) <= set(META_CLASSES):
        raise ValueError("data/meta_classes.csv must give every topic exactly one of: " + ", ".join(META_CLASSES))
    return meta | {UNSORTED: UNSORTED}


def with_topics(df: pd.DataFrame) -> pd.DataFrame:
    """Add the hand-assigned chapter, topic and meta_class columns."""
    found = [chapter(*k) for k in zip(df["book"], df["class"], df["part"], df["pdf_page"])]
    df = df.assign(chapter=[c for c, _ in found], topic=[t for _, t in found])
    return df.assign(meta_class=df["topic"].map(load_meta()))


def nearest_topic(sim: np.ndarray, queries, candidates, topics: np.ndarray, pairs: np.ndarray) -> tuple[float, float, np.ndarray]:
    """Share of queries whose nearest candidate has the same label (topic or meta-class), and the same by chance.
    The query itself and its printed translation never count as the nearest."""
    q, c = np.flatnonzero(queries), np.flatnonzero(candidates)
    s = sim[np.ix_(q, c)].copy()
    blocked = (q[:, None] == c) | ((pairs[q][:, None] == pairs[c]) & (pairs[q][:, None] >= 0))
    s[blocked] = -np.inf
    same = topics[q][:, None] == topics[c]
    hit = same[np.arange(len(q)), s.argmax(1)]
    chance = ((same & ~blocked).sum(1) / (~blocked).sum(1)).mean()
    return float(hit.mean()), float(chance), hit


def analyse(df: pd.DataFrame, vecs: np.ndarray, label: str = "topic"):
    """The four nearest-neighbour tests, scored on the `label` column."""
    sim, labels = vecs @ vecs.T, df[label].to_numpy()
    pairs = df["pair_id"].fillna(-1).astype(int).to_numpy()
    en, kn, c5, c6 = df["lang"] == "en", df["lang"] == "kn", df["class"] == 5, df["class"] == 6
    shared = df["topic"].isin(set(df.loc[c5 & en, "topic"]))  # topics that exist in the Class 5 English problems
    older = df["class"] > 5
    tests = [("Any problem → nearest of all problems", en | kn, en | kn),
             ("English → nearest Kannada", en, kn), ("Class 5 Kannada → nearest English", kn & c5, en),
             ("Class 6 Kannada → nearest English (Class 5)", c6 & shared, en),
             ("Classes 6–10 Kannada → nearest English (Class 5)", older & shared, en)]
    rows, hits = [], None
    for name, q, c in tests:
        score, chance, hits = nearest_topic(sim, q, c, labels, pairs)
        rows.append({"test": name, "problems": int(q.sum()), f"same {label}": score, "by chance": chance})
    up = df[older & shared].assign(hit=hits)
    return pd.DataFrame(rows), up.groupby("topic")["hit"].agg(["size", "mean"])


def md_table(header: list[str], rows) -> str:
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(str(x) for x in r) + " |" for r in lines)


def main():
    from sklearn.manifold import TSNE, trustworthiness  # slow to import, and the app does not need it

    df = with_topics(pd.read_csv(ROOT / "data" / "problems.csv", dtype={"pair_id": "Int64"}))
    meta = load_meta()
    vecs = embed(df["text"].tolist())
    xy = TSNE(metric="cosine", perplexity=30, init="pca", random_state=0).fit_transform(vecs)
    trust = trustworthiness(vecs, xy, n_neighbors=10, metric="cosine")
    tests, by_topic = analyse(df, vecs)

    order = df["topic"].value_counts().index.tolist()
    cats = []
    for t in order:
        d = df[df["topic"] == t]
        chapters = "; ".join(f"{c} (Class {k})" for k, c in d[["class", "chapter"]].drop_duplicates().itertuples(index=False))
        cats.append([t, meta[t], int((d["lang"] == "en").sum()), *(int(((d["class"] == k) & (d["lang"] == "kn")).sum()) for k in range(5, 11)), chapters])
    cat_head = ["Topic", "Meta-class", "English (Class 5)", *(f"Kannada, Class {k}" for k in range(5, 11)), "Chapters"]
    pct = lambda v: f"{v:.0%}"
    test_rows = [[a, b, pct(c), pct(d)] for a, b, c, d in tests.itertuples(index=False, name=None)]
    test_head = ["Test", "Problems", "Nearest has the same topic", "By chance"]
    six = [[t, int(n), pct(m)] for t, (n, m) in by_topic.sort_values("mean", ascending=False).iterrows()]
    six_head = ["Topic", "Classes 6–10 problems", "Nearest English (Class 5) problem has the same topic"]
    (ROOT / "eval").mkdir(exist_ok=True)
    (ROOT / "eval" / "topics.md").write_text("\n\n".join([
        "# Topics", "A topic is the textbook chapter a problem is printed in, grouped across the classes. "
        "Topics are grouped into four meta-classes. Both are assigned by hand from the chapters, not by the model.", md_table(cat_head, cats),
        "## Do the embeddings group by topic?", "For each problem we look at its nearest neighbour by cosine similarity. "
        "Its own printed translation does not count.", md_table(test_head, test_rows),
        "## Classes 6 to 10, by topic", "Only topics that also exist in the English problems are listed.", md_table(six_head, six),
        f"t-SNE settings: cosine distance, perplexity 30, seed 0. Trustworthiness (10 neighbours): {trust:.2f}."]) + "\n")

    span = xy.max(0) - xy.min(0)
    pos = (xy - xy.min(0)) / span.max()
    points = [{"x": round(float(x), 4), "y": round(float(y), 4), "l": l, "t": order.index(t), "c": c, "k": int(k),
               "p": int(p), "g": int(g), "i": int(i) if pd.notna(i) else 0}
              for (x, y), l, t, c, k, p, g, i in zip(pos, df["lang"], df["topic"], df["chapter"], df["class"], df["part"],
                                                     df["pdf_page"], df["pair_id"])]
    html = (ROOT / "topic_map_template.html").read_text()
    data = {"points": points, "topics": order, "metas": META_CLASSES, "metaOf": [META_CLASSES.index(meta[t]) for t in order], "height": float(span[1] / span.max()), "cats": [cat_head, *cats],
            "tests": [test_head, *test_rows], "six": [six_head, *six]}
    (ROOT / "eval" / "topic_map.html").write_text(html.replace("/*DATA*/", json.dumps(data, ensure_ascii=False)))
    print((ROOT / "eval" / "topics.md").read_text())


if __name__ == "__main__":
    main()
