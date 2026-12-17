"""App tests. They run with API calls off, so they never send anything."""
import csv
import re
from fractions import Fraction

import pandas as pd
import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

import app
import embed
from solver import Case, Result, check

pytestmark = pytest.mark.skipif(not app.DATA.exists(), reason="run extract.py first")


@pytest.fixture
def at(monkeypatch):
    monkeypatch.delenv("SETU_ALLOW_API", raising=False)
    monkeypatch.setattr(embed.requests, "post", lambda *a, **k: pytest.fail("the app called the API"))
    return AppTest.from_file("../app.py", default_timeout=60).run()


def page(at):
    return " ".join(m.value for m in at.markdown)


@pytest.fixture
def practise(at):
    """The second mode, Kannada to English."""
    return at.sidebar.radio[0].set_value("kn").run()


def test_opens_in_english_with_the_kannada_version_first(at):
    assert not at.exception and at.sidebar.radio[0].label == "My problem is in" and at.sidebar.radio[0].value == "en"
    text = page(at)
    assert text.index("The same problem in Kannada") < text.index("Your problem in English")
    assert text.index("setu-card setu-big") < text.index("setu-card setu-small")
    assert at.text_area[0].disabled and at.text_area[0].placeholder == "Paste the English problem from your book or homework"


def test_practise_mode(practise):
    assert not practise.exception and "The same problem in English" in page(practise)
    assert practise.header[0].value == "Practise reading English"


def test_similar_kannada_problems_are_labelled(at):
    """Without a printed Kannada version: up to three similar ones, each labelled, all near the same level."""
    df, vecs = app.load(app.DATA.stat().st_mtime)
    i = df.index[(df["class"] == 6) & (df.lang == "en") & df.pair_id.isna() & ~df.needs_figure][0]
    first, same, more = app.kannada_for(app.rank(vecs[i], df, vecs, "kn"), df.loc[i])
    assert not same and 0 < len(first) <= 3 and not set(first.index) & set(more.index)
    for hits in (first, more):
        assert (hits.score >= app.SAME_TOPIC_MIN).all() and ((hits["class"] - 6).abs() <= 1).all()
    at.sidebar.selectbox[0].set_value(6).run()
    at.main.selectbox[0].set_value(i).run()
    assert page(at).count("Similar problem in Kannada, not a translation") == len(first)
    assert "The same problem" not in page(at)


def test_every_printed_kannada_version_is_shown():
    df, vecs = app.load(app.DATA.stat().st_mtime)
    for i in df.index[df.pair_id.notna() & (df.lang == "en")]:
        first, same, _ = app.kannada_for(app.rank(vecs[i], df, vecs, "kn", True), df.loc[i])
        assert same and list(first["pair_id"]) == [df.at[i, "pair_id"]]


def test_answer_check(at):
    df, vecs = app.load(app.DATA.stat().st_mtime)
    pool = df[(df["class"] == 5) & (df.lang == "en") & ~df.needs_figure]
    i, r = next((i, r) for i, t in pool.iterrows() if (r := app.worked_answer(t["text"], app.route(t["topic"]))) and isinstance(r.value, Fraction))
    at.main.selectbox[0].set_value(i).run()
    def answer(text):
        next(x for x in at.text_input if x.label == "Your answer").set_value(text)
        next(b for b in at.button if b.label == "Check").click().run()
    answer(app.pretty(r))
    assert any("matches ours" in x.value for x in at.success)
    answer("987654")
    assert any("different from ours" in x.value for x in at.warning) and not at.success


def test_no_answer_when_the_two_languages_disagree():
    en = "There are 12 rows with 15 chairs in each row. How many chairs are there?"
    assert app.worked_answer(en, Case.ARITH_BASIC).value == 180
    kn = {"text": "24 ಮಾವಿನ ಹಣ್ಣುಗಳನ್ನು 6 ಮಕ್ಕಳಿಗೆ ಸಮವಾಗಿ ಹಂಚಿದರೆ ಪ್ರತಿಯೊಬ್ಬರಿಗೆ ಎಷ್ಟು ಸಿಗುತ್ತವೆ?"}
    assert app.worked_answer(en, Case.ARITH_BASIC, kn) is None


@pytest.mark.parametrize("value, unit, typed, ok", [
    (8250, "g", "8.25 kg", True), (8250, "g", "8 kg 250 g", True), (8250, "g", "8.25", None), (8250, "g", "8 kg", False),
    (225, "rs", "₹ 225", True), (Fraction(9, 4), "", "2 1/4", True), (-8, "", "– 8", True), (-8, "", "8", False),
    (12, "m", "12 cm", False), (12, "m", "೧೨ ಮೀಟರ್", True), (3, "", "no idea", None), (3, "", "1/0", None)])
def test_check_reads_answers(value, unit, typed, ok):
    assert check(Result(Fraction(value), unit), typed) is ok


def test_labels_file_has_every_heading(monkeypatch, tmp_path):
    with open(app.LABELS, encoding="utf-8-sig") as f:
        keys = [r["key"] for r in csv.DictReader(f)]
    used = {a or b for a, b in re.findall(r"""ui\((?:"([^"]+)"|'([^']+)')\)""", open(app.__file__, encoding="utf-8").read())}
    assert len(keys) == len(set(keys)) and used <= set(keys)
    filled = tmp_path / "labels.csv"
    filled.write_text("key,kn\nCheck,ಕನ್ನಡ\nClass,\n", encoding="utf-8-sig")
    monkeypatch.setattr(app, "LABELS", filled)
    app.labels.clear()
    assert app.ui("Check") == "ಕನ್ನಡ" and app.ui("Class") == "Class"
    monkeypatch.setattr(app, "LABELS", tmp_path / "none.csv")
    assert app.ui("Check") == "Check"
    app.labels.clear()


def test_every_class_can_be_chosen(at):
    assert at.sidebar.selectbox[0].options == [str(c) for c in range(5, 11)]
    for c in range(5, 11):
        at.sidebar.selectbox[0].set_value(c).run()
        assert not at.exception and f"Class {c} maths" in page(at)


@pytest.mark.parametrize("cls", [6, 7, 8, 9, 10])
def test_level_guard(practise, cls):
    """Anything that is not the same problem is within one class and similar enough; otherwise the app says so."""
    at = practise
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
    next(b for b in at.button if b.label == "Find it in Kannada").click().run()
    assert not at.exception
    return at


def test_typed_question_shows_close_problems(at, monkeypatch):
    ask(monkeypatch, at, "q01")
    text = page(at)
    assert text.rindex("Similar problem in Kannada, not a translation") < text.rindex("Your problem in English")


def test_pasted_book_problem_is_recognised(at, monkeypatch):
    """Line breaks and a question number do not matter; different numbers do."""
    df, vecs = app.load(app.DATA.stat().st_mtime)
    i = df.index[(df["class"] == 6) & (df.lang == "en") & df.pair_id.notna() & df.text.str.contains(r"\d{2}") & ~df.needs_figure][0]
    text = df.at[i, "text"]
    assert app.printed_match(re.sub(r"\d{2}", "77", text), vecs[i], df, vecs) is None
    monkeypatch.setenv("SETU_ALLOW_API", "1")
    at.run()
    at.text_area[0].set_value("3. " + text.replace(" ", "\n", 3))
    next(b for b in at.button if b.label == "Find it in Kannada").click().run()
    assert not at.exception and any("We found your problem in the book" in c.value for c in at.caption)
    assert page(at).count("The same problem in Kannada") == 2  # this one and the one in the first tab


@pytest.mark.parametrize("qid, label", [("q02", "Kannada"), ("q03", "Romanised Kannada")])
def test_typed_question_language_is_detected(at, monkeypatch, qid, label):
    ask(monkeypatch, at, qid)  # the sidebar is set to English throughout
    assert at.text_area[0].label == "Your question"
    assert any(c.value == f"Detected language: {label}" for c in at.caption)
    assert "English" in next(h.value for h in at.subheader if "The closest problems" in h.value)


def test_typed_search_covers_all_classes():
    df, vecs = app.load(app.DATA.stat().st_mtime)
    for c in range(5, 11):
        i = df.index[(df["class"] == c) & (df["book"] == "kannada") & ~df.needs_figure][0]
        assert app.rank(vecs[i], df, vecs, "kn").index[0] == i


def test_typed_question_with_nothing_close(at, monkeypatch):
    ask(monkeypatch, at, "n01")
    assert any("couldn't find a close problem" in w.value for w in at.info)
    assert not any("The closest problems" in h.value for h in at.subheader)


def test_junk_characters_are_hidden_but_joiners_kept():
    assert app.clean_view("\x07The area\uf0b7 \u0c95\u0ccd\u200c") == "The area \u0c95\u0ccd\u200c"
