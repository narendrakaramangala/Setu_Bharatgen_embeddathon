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
import progress
from feedback import operands, operation
from solver import Case, Result, check

pytestmark = pytest.mark.skipif(not app.DATA.exists(), reason="run extract.py first")


@pytest.fixture
def at(monkeypatch, tmp_path):
    monkeypatch.setattr(progress, "DB", tmp_path / "progress.db")
    monkeypatch.setenv("SETU_LABELS", str(tmp_path / "none.csv"))  # English headings, whatever has been filled in
    monkeypatch.setattr(app, "LABELS", tmp_path / "none.csv")
    monkeypatch.delenv("SETU_ALLOW_API", raising=False)
    monkeypatch.setattr(embed.requests, "post", lambda *a, **k: pytest.fail("the app called the API"))
    return AppTest.from_file("../app.py", default_timeout=60).run()


def page(at):
    return " ".join(m.value for m in [*at.markdown, *at.caption])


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
    at.sidebar.selectbox[1].set_value(6).run()
    at.main.selectbox[0].set_value(i).run()
    assert page(at).count("Similar problem in Kannada, not a translation") == len(first)
    assert "The same problem" not in page(at)


def test_every_printed_kannada_version_is_shown():
    df, vecs = app.load(app.DATA.stat().st_mtime)
    for i in df.index[df.pair_id.notna() & (df.lang == "en")]:
        first, same, _ = app.kannada_for(app.rank(vecs[i], df, vecs, "kn", True), df.loc[i])
        assert same and list(first["pair_id"]) == [df.at[i, "pair_id"]]


def find(at, op):
    """A Class 5 problem that needs this operation, chosen in the app: its answer and two numbers."""
    df, _ = app.load(app.DATA.stat().st_mtime)
    for i, t in df[(df["class"] == 5) & (df.lang == "en") & ~df.needs_figure].iterrows():
        r = app.worked_answer(t["text"], case := app.route(t["topic"]))
        numbers = operands(t["text"], case, r) if r else None
        if numbers and operation(*numbers, r.value, r.note) == op and r.unit in ("", "rs"):
            at.main.selectbox[0].set_value(i).run()
            return r, numbers
    pytest.fail(f"no problem for {op}")


def answer(at, text):
    next(x for x in at.text_input if x.label == app.ui("Your answer")).set_value(str(text))
    next(b for b in at.button if b.label == app.ui("Check")).click().run()
    assert not at.exception


def show_button(at):
    return next((b for b in at.button if b.label == app.ui("Show the answer")), None)


def join(at, name="fox"):
    next(x for x in at.text_input if x.label == app.ui("New nickname")).set_value(name)
    next(b for b in at.button if b.label == app.ui("Add")).click().run()
    assert not at.exception and at.sidebar.selectbox[0].value == name


def test_wrong_wrong_then_the_answer(at):
    r, (a, b) = find(at, "MUL")
    assert show_button(at).disabled
    answer(at, a + b)
    assert at.warning[0].value == app.ui("Check it once more") and "You added" in page(at) and show_button(at).disabled
    assert not any(i.value == app.ui(app.HINTS["MUL"]) for i in at.info)
    answer(at, a + b)  # the same answer again is not a second try
    assert show_button(at).disabled
    answer(at, r.value * 10)
    assert "ten times" in page(at) and any(i.value == app.ui(app.HINTS["MUL"]) for i in at.info) and not show_button(at).disabled
    assert f"= {app.pretty(r)}" not in page(at)
    show_button(at).click().run()
    assert f"= {app.pretty(r)}" in page(at) and show_button(at) is None
    assert not any(x.label == app.ui("Your answer") for x in at.text_input) and at.text[0].value.endswith(app.pretty(app.Result(r.value * 10)))


def test_right_after_a_slip_earns_the_bonus(at):
    join(at)
    r, (a, b) = find(at, "ADD")
    before = progress.points(progress.events("fox"))
    answer(at, "no idea")
    assert progress.points(progress.events("fox")) == before  # not an answer
    answer(at, abs(a - b))
    answer(at, r.value)
    assert at.success[0].value == app.ui("✓ Correct!") and f"= {app.pretty(r)}" in page(at)
    ev = progress.events("fox")
    assert progress.points(ev) == before + 2 + 2 + 3 + 3 and list(ev["slip_code"].dropna()) == ["SUB_FOR_ADD"]
    assert at.metric[0].value == str(progress.points(ev))
    assert any(x.value == app.ui("Practise these next") for x in at.subheader)
    at.run()
    assert progress.points(progress.events("fox")) == progress.points(ev)  # reloading gives nothing


def test_without_a_nickname_nothing_is_stored(at):
    r, _ = find(at, "ADD")
    answer(at, r.value)
    assert at.success and not progress.DB.exists()


def test_changing_the_player_starts_a_new_session(at):
    join(at)
    r, _ = find(at, "ADD")
    answer(at, r.value)
    join(at, "owl")
    assert not any(x.value == app.ui("✓ Correct!") for x in at.success) and progress.players() == ["fox", "owl"]
    assert progress.points(progress.events("owl")) <= 1


def test_no_box_when_the_problem_cannot_be_solved(at):
    df, _ = app.load(app.DATA.stat().st_mtime)
    ok = app.solvable(app.DATA.stat().st_mtime)
    i = df.index[(df["class"] == 5) & (df.lang == "en") & ~df.needs_figure & ~df.index.isin(ok.index)][0]
    at.main.selectbox[0].set_value(i).run()
    assert not any(x.label == app.ui("Your answer") for x in at.text_input)


def test_practice_matches_topic_and_operation():
    df, vecs = app.load(app.DATA.stat().st_mtime)
    ops = app.solvable(app.DATA.stat().st_mtime)
    i = ops.index[(ops == "MUL") & (df.loc[ops.index, "topic"] == "Multiplying and dividing")][0]
    pid = f"book:{df.at[i, 'id']}"
    got = app.to_practise(df, vecs, ops, {"op": "MUL", "topic": df.at[i, "topic"], "class": 5}, vecs[i], {pid})
    assert len(got) == 2 and i not in got.index and (ops[got.index] == "MUL").all() and (got["topic"] == df.at[i, "topic"]).all()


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
    used = {app.TOPIC_NOTE, "Points", "Level", "Streak", "Correct", "Wrong", "Skipped", "Going well", "Just started", "Read only", "Not started", *app.HINTS.values(), *app.SLIP_NAMES.values(), *app.LABEL.values(), *app.load(app.DATA.stat().st_mtime)[0]["topic"]}
    used |= {a or b for a, b in re.findall(r"""ui\((?:"([^"]+)"|'([^']+)')\)""", open(app.__file__, encoding="utf-8").read())}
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
    assert at.sidebar.selectbox[1].options == [str(c) for c in range(5, 11)]
    for c in range(5, 11):
        at.sidebar.selectbox[1].set_value(c).run()
        assert not at.exception and f"Class {c} maths" in page(at)


@pytest.mark.parametrize("cls", [6, 7, 8, 9, 10])
def test_level_guard(practise, cls):
    """Anything that is not the same problem is within one class and similar enough; otherwise the app says so."""
    at = practise
    at.sidebar.selectbox[1].set_value(cls).run()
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


def test_teacher_sees_chapters(at):
    df, _ = app.load(app.DATA.stat().st_mtime)
    i = app.solvable(app.DATA.stat().st_mtime).index[0]
    for name in ("fox", "owl"):
        progress.add_player(name)
    for n in (1, 2, 3):
        progress.record_attempt("fox", f"book:{df.at[i, 'id']}", df.at[i, "topic"], False, n, "ADD_FOR_MUL")
    at.run()
    assert not at.exception and any(f"{df.at[i, 'chapter']}: fox" in w.value for w in at.warning)
    top = at.dataframe[1].value.iloc[0]
    assert top[app.ui("Chapter")] == df.at[i, "chapter"] and top[app.ui("Needs attention")] == "⚠️ 1"
    at.selectbox(key="teacher_student").set_value("fox").run()
    assert not at.exception and "Added" in at.dataframe[1].value.iloc[0][app.ui("Most frequent mistake")]
    at.selectbox(key="teacher_student").set_value("owl").run()
    assert not at.exception and any(x.value == app.ui("No chapters started yet.") for x in at.info)


def press(at, label):
    next(b for b in at.button if b.label == app.ui(label)).click().run()
    assert not at.exception


def test_pick_test_spreads_chapters_and_prefers_new_problems():
    df, _ = app.load(app.DATA.stat().st_mtime)
    pool = app.test_pool(df, 5)
    assert len(pool) >= 60 and not pool["id"].isin(app.NOT_ALONE).any() and not pool["needs_figure"].any() and pool["pair_id"].notna().all()
    got = pool.loc[app.pick_test(pool, 5, set(), seed=1)]
    assert got["chapter"].nunique() == 5 and (got["class"] == 5).all()
    assert (got["op"] == "").is_monotonic_increasing  # one step first
    done = {f"book:{i}" for i in pool["id"][:-5]}
    own = pool[pool["class"] == 5]
    again = set(app.pick_test(own, 3, {f"book:{i}" for i in own["id"][:-5]}, seed=1))
    assert again <= set(own.index[-5:]) and done
    six = app.test_pool(df, 6)
    first = six.loc[app.pick_test(six, 5, set(), seed=1)]
    assert len(first) == 5 and (first["class"] == 6).sum() == (six["class"] == 6).sum()


def test_take_a_test(at):
    """One right, one wrong, one skipped, one unreadable then right, one wrong: nothing is said until the end."""
    df, _ = app.load(app.DATA.stat().st_mtime)
    join(at)
    press(at, "Start the test")
    items = at.session_state["test"]["items"]
    assert len(items) == 5
    def reply(text):
        next(x for x in at.text_input if str(x.key).startswith("answer_test")).set_value(text)
        press(at, "Next")
    right = [app.pretty(app.worked_answer(df.at[i, "text"], app.route(df.at[i, "topic"]))) for i in items]
    reply(right[0])
    assert not at.success and len(at.session_state["test"]["log"]) == 1 and progress.events("fox")["action"].ne("attempt").all()
    reply("987654321")
    assert not at.warning and len(at.session_state["test"]["log"]) == 2
    press(at, "Skip this question")
    reply("no idea")
    assert len(at.session_state["test"]["log"]) == 3 and any("Write your answer" in i.value for i in at.info)
    reply(right[3])
    reply("987654321")
    assert [m.value for m in at.metric if m.label in map(app.ui, ("Correct", "Wrong", "Skipped"))] == ["2 / 5", "2", "1"]
    assert any(h.value == app.ui("What to work on") for h in at.subheader)
    assert all(at.session_state["tries"][f"book:{df.at[i, 'id']}"]["shown"] for i in items)
    ev = progress.events("fox")
    assert (ev["action"] == "attempt").sum() == 4 and (ev["action"] == "test").sum() == 1
    at.run()
    assert (progress.events("fox")["action"] == "test").sum() == 1
    press(at, "Take another test")
    assert any(b.label == app.ui("Start the test") for b in at.button)


def test_stopping_keeps_the_answers_but_gives_no_score(at):
    join(at)
    press(at, "Start the test")
    next(x for x in at.text_input if str(x.key).startswith("answer_test")).set_value("987654321")
    press(at, "Next")
    press(at, "Stop the test")
    assert "test" not in at.session_state and list(progress.events("fox")["action"]).count("attempt") == 1
    assert progress.class_table(progress.events(), ["fox"])[0]["last_test"] == ""


def test_no_test_for_classes_without_checkable_problems(at):
    at.sidebar.selectbox[1].set_value(9).run()
    assert not at.exception and not any(b.label == app.ui("Start the test") for b in at.button)
