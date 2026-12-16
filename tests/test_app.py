"""App tests. They run with API calls off, so they never send anything."""
import pandas as pd
import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

import app
import embed

pytestmark = pytest.mark.skipif(not app.DATA.exists(), reason="run extract.py first")


@pytest.fixture
def at(monkeypatch):
    monkeypatch.delenv("SETU_ALLOW_API", raising=False)
    monkeypatch.setattr(embed.requests, "post", lambda *a, **k: pytest.fail("the app called the API"))
    return AppTest.from_file("../app.py", default_timeout=60).run()


def page(at):
    return " ".join(m.value for m in at.markdown)


def test_opens_with_the_books_own_translation(at):
    assert not at.exception and "The same problem in English" in page(at)
    assert at.text_area[0].disabled


def test_english_to_kannada(at):
    at.sidebar.radio[0].set_value("en").run()
    assert not at.exception and "The same problem in Kannada" in page(at)


def test_every_class_can_be_chosen(at):
    assert at.sidebar.selectbox[0].options == [f"Class {c}" for c in range(5, 11)]
    for c in range(5, 11):
        at.sidebar.selectbox[0].set_value(c).run()
        assert not at.exception and f"Class {c} maths" in page(at)


@pytest.mark.parametrize("cls", [6, 7, 8, 9, 10])
def test_level_guard(at, cls):
    """Anything that is not the same problem is within one class and similar enough; otherwise the app says so."""
    at.sidebar.selectbox[0].set_value(cls).run()
    df, vecs = app.load(app.DATA.stat().st_mtime)
    seen = {}
    for i in df.index[(df["class"] == cls) & (df["lang"] == "kn") & ~df.needs_figure]:
        best, kind = app.choose(app.rank(vecs[i], df, vecs, "en"), df.loc[i])
        assert kind in ("same", "none") or abs(best["class"] - cls) <= 1 and best["score"] >= app.SAME_TOPIC_MIN
        seen.setdefault(kind, i)
    for kind, i in seen.items():
        at.main.selectbox[0].set_value(i).run()
        assert not at.exception and ("The same problem" in page(at)) == (kind == "same")
        assert ("Related topic (same area), not a translation" in page(at)) == (kind == "meta")
        assert any("No English problem at this level yet" in n.value for n in at.info) == (kind == "none")
        assert kind != "none" or not at.subheader


def test_choose_order():
    hits = pd.DataFrame({"pair_id": pd.array([1, 2, 3], "Int64"), "topic": ["Time", "Data", "Fractions"], "class": [5, 5, 5],
                         "meta_class": ["M", "M", "A"], "score": [0.9, 0.58, 0.5]})
    row = lambda pair, topic, meta, cls=6: pd.Series({"pair_id": pair, "topic": topic, "meta_class": meta, "class": cls})
    pick = lambda *a: (lambda best, kind: (None if best is None else best.name, kind))(*app.choose(hits, row(*a)))
    assert pick(3, "Time", "M", 9) == (2, "same")  # the same problem wins even when it ranks last
    assert pick(pd.NA, "Time", "M") == (0, "topic")
    assert pick(pd.NA, "Data", "M") == (0, "meta")  # same topic exists but is not similar enough
    assert pick(pd.NA, "Time", "M", 7) == (None, "none")  # two classes away
    assert pick(pd.NA, "Fractions", "A") == (None, "none")  # not similar enough
    assert pick(pd.NA, "Maps", "G") == (None, "none")


def test_word_filter_without_hits(at):
    at.text_input[0].set_value("zzzz").run()
    assert not at.exception and "No problems" in at.warning[0].value


def test_every_pair_is_found_and_shown_first():
    df, vecs = app.load(app.DATA.stat().st_mtime)
    top1 = top3 = total = 0
    for i in df.index[df.pair_id.notna()]:
        pair = df.at[i, "pair_id"]
        hits = app.rank(vecs[i], df, vecs, app.OTHER[df.at[i, "lang"]], figures=True)
        top1 += hits.iloc[0]["pair_id"] == pair if hits.iloc[0]["pair_id"] is not app.pd.NA else 0
        total += 1
        top3 += (hits["pair_id"].head(3) == pair).fillna(False).any()
        best, kind = app.choose(hits, df.loc[i])
        assert kind == "same" and best["pair_id"] == pair
    assert top1 / total > 0.99 and top3 / total > 0.995


def ask(monkeypatch, at, qid):
    """Type one of the evaluation questions: they are already embedded, so this needs no API call."""
    from own_words import load_questions
    q = load_questions().set_index("qid").loc[qid]
    monkeypatch.setenv("SETU_ALLOW_API", "1")
    at.run()
    at.text_area[0].set_value(q["query"])
    at.button[0].click().run()
    assert not at.exception
    return at


def test_typed_question_shows_close_problems(at, monkeypatch):
    ask(monkeypatch, at, "q01")
    assert any("The closest problems in Kannada" in h.value for h in at.subheader)
    assert any("not translations of yours" in i.value for i in at.info)


@pytest.mark.parametrize("qid, label, first", [("q01", "English", "Kannada"), ("q02", "Kannada", "English"),
                                               ("q03", "Romanised Kannada", "English")])
def test_typed_question_language_is_detected(at, monkeypatch, qid, label, first):
    ask(monkeypatch, at, qid)  # the sidebar is set to Kannada throughout
    assert at.text_area[0].label == "Your question"
    assert any(c.value == f"Detected language: {label}" for c in at.caption)
    assert first in next(h.value for h in at.subheader if "The closest problems" in h.value)


def test_typed_search_covers_all_classes():
    df, vecs = app.load(app.DATA.stat().st_mtime)
    for c in range(5, 11):
        i = df.index[(df["class"] == c) & (df["book"] == "kannada") & ~df.needs_figure][0]
        assert app.rank(vecs[i], df, vecs, "kn").index[0] == i


def test_typed_question_with_nothing_close(at, monkeypatch):
    ask(monkeypatch, at, "n01")
    assert any("couldn't find a close problem" in w.value for w in at.warning)
    assert not any("The closest problems" in h.value for h in at.subheader)
