"""Second evaluation: questions in a student's own words (data/own_words_eval.csv) instead of textbook wording.

38 questions have a hand-assigned topic; 6 should not match anything. There is no single right problem to find, so a
match is right if it is on the question's topic. Two searches are scored:
  all problems    every problem in both languages
  as in the app   English questions search Kannada problems; Kannada, romanised and mixed ones search English problems
Writes eval/own_words.md. Embedding the questions takes one API call the first time; after that it runs from cache.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from app import SAME_TOPIC_MIN
from embed import embed
from evaluate import char_tfidf
from topics import md_table, with_topics

ROOT = Path(__file__).resolve().parent
GROUPS = {"en": "English", "kn": "Kannada script", "kn-latn": "Romanised or mixed", "mixed": "Romanised or mixed"}


def load_questions() -> pd.DataFrame:
    q = pd.read_csv(ROOT / "data" / "own_words_eval.csv", keep_default_na=False)
    return q.assign(group=q["lang"].map(GROUPS))


def score(sim: np.ndarray, q: pd.DataFrame, df: pd.DataFrame, allowed: np.ndarray) -> pd.DataFrame:
    """Per question: is the top match on topic, is any of the top 3, is the top match in the same meta-class,
    the chance of a random candidate being on topic, and the top similarity."""
    topics, metas, rows = df["topic"].to_numpy(), df["meta_class"].to_numpy(), []
    for i, r in enumerate(q.itertuples()):
        c = np.flatnonzero(allowed[i])
        top = c[np.argsort(-sim[i, c], kind="stable")[:3]]
        rows.append({"qid": r.qid, "group": r.group, "topic": r.topic, "covered": bool((topics[c] == r.topic).any()),
                     "top1": topics[top[0]] == r.topic, "top3": bool((topics[top] == r.topic).any()),
                     "meta": metas[top[0]] == r.meta_class, "chance": (topics[c] == r.topic).mean(),
                     "meta_chance": (metas[c] == r.meta_class).mean(), "score": sim[i, top[0]], "got": topics[top[0]],
                     "alt": bool(r.alt_topics) and topics[top[0]] == r.alt_topics})
    return pd.DataFrame(rows)


def line(name: str, s: pd.DataFrame) -> list:
    n = len(s)
    part = lambda c: f"{int(s[c].sum())}/{n} ({s[c].mean():.0%})"
    return [name, part("top1"), part("top3"), f"{s['chance'].mean():.0%}", part("meta"), f"{s['meta_chance'].mean():.0%}"]


def build_report(q: pd.DataFrame, df: pd.DataFrame, sim: np.ndarray, tfidf: np.ndarray) -> str:
    yes = (q["expect_match"] == "yes").to_numpy()
    every = np.ones(sim.shape, bool)
    target = np.where(q["lang"] == "en", "kn", "en")
    other = target[:, None] == df["lang"].to_numpy()
    full, app = score(sim, q, df, every), score(sim, q, df, other)
    base = score(tfidf, q, df, every)
    head = ["", "Top match on topic", "Topic in top 3", "Topic by chance", "Top match in meta-class", "Meta-class by chance"]
    covered = app[yes & app["covered"].to_numpy()]
    missing = sorted(set(app.loc[yes & ~app["covered"].to_numpy(), "topic"]))
    out = ["# Questions in a student's own words",
           f"{yes.sum()} maths questions and {(~yes).sum()} that should not match. Topics were assigned by hand, not by the model. "
           f"{(q['reviewed'] == 'yes').sum()} of {len(q)} questions are marked as reviewed.",
           "## Searching all problems", md_table(head, [line("param2-embedding", full[yes])]
               + [line(f"  {g}", full[yes & (full["group"] == g).to_numpy()]) for g in dict.fromkeys(GROUPS.values())]
               + [line("Character TF-IDF (no model)", base[yes])]),
           "## Searching the other language, as in the app",
           f"Only questions whose topic exists in the language searched are scored ({len(covered)} of {yes.sum()}). "
           f"Left out: {', '.join(missing) or 'none'}.",
           md_table(head, [line("param2-embedding", covered)]
               + [line(f"  {g}", covered[covered["group"] == g]) for g in dict.fromkeys(GROUPS.values())])]
    pos, neg = full.loc[yes, "score"].to_numpy(), full.loc[~yes, "score"].to_numpy()
    apos, aneg = app.loc[yes, "score"].to_numpy(), app.loc[~yes, "score"].to_numpy()
    auc = lambda p, n: (p[:, None] > n).mean()
    out += ["## Can similarity tell maths questions from the rest?",
            f"The app's threshold of {SAME_TOPIC_MIN:.2f} was set before these questions were used.",
            md_table(["Search", "Maths questions at or above it", "Other questions at or above it", "Median, maths", "Median, other",
                      "Chance a maths question scores higher"],
                     [[n, f"{(p >= SAME_TOPIC_MIN).sum()}/{len(p)}", f"{(m >= SAME_TOPIC_MIN).sum()}/{len(m)}",
                       f"{np.median(p):.2f}", f"{np.median(m):.2f}", f"{auc(p, m):.0%}"]
                      for n, p, m in (("All problems", pos, neg), ("As in the app", apos, aneg))]),
            "## Every question (all problems)",
            md_table(["Question", "Language", "Expected topic", "Top match's topic", "Similarity", "Result"],
                     [[r.qid, r.group, r.topic or "no match", r.got, f"{r.score:.2f}",
                       ("right" if r.top1 else "acceptable alternative" if r.alt else "right area only" if r.meta else "wrong") if r.topic
                       else ("rejected" if r.score < SAME_TOPIC_MIN else "wrongly accepted")] for r in full.itertuples()])]
    return "\n\n".join(out) + "\n"


def main():
    q = load_questions()
    df = with_topics(pd.read_csv(ROOT / "data" / "problems.csv", dtype={"pair_id": "Int64"}))
    vecs = embed(df["text"].tolist())  # cached
    sim = embed(q["query"].tolist(), single_call=True) @ vecs.T
    text = build_report(q, df, sim, char_tfidf(q["query"].tolist(), df["text"].tolist()))
    (ROOT / "eval" / "own_words.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
