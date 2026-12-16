import numpy as np
import pandas as pd

from own_words import build_report, load_questions, score
from topics import load_meta


def test_question_labels_match_the_project_mapping():
    q, meta = load_questions(), load_meta()
    assert q["query"].is_unique and set(q["expect_match"]) == {"yes", "no"}
    yes = q[q["expect_match"] == "yes"]
    assert (yes["topic"].map(meta) == yes["meta_class"]).all()
    assert set(q["alt_topics"]) - {""} <= set(meta)


def test_score():
    df = pd.DataFrame({"topic": ["Time", "Data", "Maps"], "meta_class": ["M", "M", "G"]})
    q = pd.DataFrame({"qid": ["a"], "group": ["English"], "topic": ["Time"], "meta_class": ["M"], "alt_topics": ["Data"]})
    r = score(np.array([[.5, .9, .1]]), q, df, np.ones((1, 3), bool)).iloc[0]
    assert not r.top1 and r.top3 and r.meta and r.alt and r.got == "Data"
    assert score(np.array([[.5, .9, .1]]), q, df, np.array([[True, False, True]])).iloc[0].top1


def test_report_runs_on_random_vectors():
    q, meta = load_questions(), load_meta()
    df = pd.DataFrame({"topic": list(meta) * 2, "lang": ["en"] * len(meta) + ["kn"] * len(meta)})
    df["meta_class"] = df["topic"].map(meta)
    sim = np.random.default_rng(0).random((len(q), len(df)))
    assert "| q01 |" in build_report(q, df, sim, sim)
