"""STEP 5: Setu, an English-Kannada bridge for maths word problems.  Run: streamlit run app.py

Made for a Kannada-medium student reading an English problem: the Kannada version comes first and large, the English
beside it. Kannada to English is the second mode, "Practise reading English". Matching is cosine similarity of
param2-embedding vectors, already in cache/, so browsing makes no API calls. The app only shows problems that are
printed in the books. Typing a new question needs one API call and stays off unless SETU_ALLOW_API=1.
Under an English problem that the rule-based solver can work out, the student can try an answer: feedback.py names the
mistake by fixed rules, and param2-embedding picks the pre-written sentence. progress.py keeps points and stars locally.
Headings come from data/ui_labels_kn.csv where a Kannada text has been filled in, and are in English otherwise.
"""
import hashlib
import os
import random
import re
from collections import Counter
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

import progress
from embed import api_allowed, embed
from extract import numbers
from feedback import BANK, bank_vectors, contexts, detect_slip, load_bank, operands, operation, pick, values_for, working
from language import LABEL, detect
from solver import MIN_VOTES, UNITS, VOTERS, Case, Result, check, clean, number_words, parse_answer, pretty, route, solve
from topics import with_topics

DATA = Path(__file__).resolve().parent / "data" / "problems.csv"
LABELS = Path(os.environ.get("SETU_LABELS") or DATA.with_name("ui_labels_kn.csv"))
NAMES = {"kn": "Kannada", "en": "English"}
OTHER = {"kn": "en", "en": "kn"}
# A same-topic match must be at least this similar. About 95% of Kannada-English pairs on different topics score lower.
SAME_TOPIC_MIN = 0.60
# A pasted question is taken to be a printed one only if it is this close and has the same numbers. Different questions
# in the books with the same numbers reach 0.969.
SAME_TEXT_MIN = 0.97
HINTS = {"ADD": "Hint: add. Put the two amounts together.", "SUB": "Hint: subtract. Find what is left, or how many more.",
         "MUL": "Hint: multiply. The same amount is repeated.", "DIV": "Hint: divide. Split the whole into equal parts.",
         None: "Hint: read the problem once more. Underline each number and what is asked."}
SLIP_NAMES = {"ADD_FOR_MUL": "Added instead of multiplying", "MUL_FOR_ADD": "Multiplied instead of adding",
              "SUB_FOR_ADD": "Subtracted instead of adding", "ADD_FOR_SUB": "Added instead of subtracting",
              "MUL_FOR_DIV": "Multiplied instead of dividing", "DIV_FOR_MUL": "Divided instead of multiplying",
              "PLACE_VALUE": "Ten times too big or too small", "UNIT_MISS": "Wrong or missing unit",
              "ORDER_SWAP": "Numbers in the wrong order", "UNKNOWN": "Other mistakes"}
# Solvable, but not a fair test question: these lean on the text around them in the book, or have more than one answer.
NOT_ALONE = {33, 35, 183, 191, 193, 195, 249, 331, 333, 335, 343}
MIN_TEST = 3
LEVEL_GAP = 1  # a problem that is not a translation must be at most this many classes away
TOPIC_NOTE = "This is the closest problem on the same topic, not a translation. The story and numbers can be different."


@st.cache_data
def labels(mtime: float) -> dict[str, str]:
    rows = pd.read_csv(LABELS, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    return {k: v.strip() for k, v in zip(rows["key"], rows["kn"]) if v.strip()}


def ui(text: str) -> str:
    """The Kannada text for a heading or message, or the English one if it has not been filled in."""
    return labels(LABELS.stat().st_mtime).get(text, text) if LABELS.exists() else text


@st.cache_data
def load(mtime: float) -> tuple[pd.DataFrame, np.ndarray]:
    df = with_topics(pd.read_csv(DATA, dtype={"pair_id": "Int64"}))
    return df, embed(df["text"].tolist())


def rank(query: np.ndarray, df: pd.DataFrame, vecs: np.ndarray, lang: str, figures: bool = False) -> pd.DataFrame:
    """Problems in `lang`, most similar to the query vector first."""
    keep = (df["lang"] == lang) & (figures | ~df["needs_figure"])
    hits = df[keep].assign(score=vecs[keep.to_numpy()] @ query)
    return hits.sort_values("score", ascending=False)


def filter_words(df: pd.DataFrame, words: str) -> pd.DataFrame:
    """Plain text filter: every typed word must appear. No model involved."""
    for w in words.split():
        df = df[df["text"].str.contains(w, case=False, regex=False)]
    return df


def clean_view(text: str) -> str:
    """Leave out control and private-use characters, which some PDFs contain and browsers draw as empty boxes."""
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\ue000-\uf8ff]", "", text)


def source(r) -> str:
    book = (ui("bilingual book") if r["book"] == "bilingual" else ui("NCERT English book") if r["book"] == "english" and r["class"] <= 8
            else ui("English-medium book") if r["book"] == "english" else ui("Kannada-medium book"))
    return f"{ui('Class')} {r['class']} {ui('maths')}, {book}, {ui('Part')} {r['part']}, {ui('PDF page')} {r['pdf_page']}"


def card(r, label: str, size: str = ""):
    st.markdown(f'<div class="setu-card {size}"><div class="setu-label">{escape(label)}</div>'
                f'<div class="setu-text" lang="{r["lang"]}">{escape(clean_view(r["text"]))}</div>'
                f'<div class="setu-source">{escape(source(r))}</div></div>', unsafe_allow_html=True)
    if r["needs_figure"]:
        st.caption(ui("This problem uses a picture or table. Look at the page in the book."))


def near_level(hits: pd.DataFrame, row) -> pd.DataFrame:
    """Only the problems that are similar enough and within one class of the source problem."""
    return hits[((hits["class"] - row["class"]).abs() <= LEVEL_GAP) & (hits["score"] >= SAME_TOPIC_MIN)]


def choose(hits: pd.DataFrame, row) -> tuple[pd.Series | None, str]:
    """Pick the match to show from ranked hits, and say what kind it is:
    "same"  the same problem in the other language: the printed translation, or the same question in the other edition
    "topic" the closest problem on the same topic
    "meta"  otherwise the closest problem in the same meta-class
    "none"  nothing suitable. "topic" and "meta" must be similar enough and within one class."""
    if pd.notna(row["pair_id"]):
        twin = hits[(hits["pair_id"] == row["pair_id"]).fillna(False).astype(bool)]
        if len(twin):
            return twin.iloc[0], "same"
    near = near_level(hits, row)
    for kind, column in (("topic", "topic"), ("meta", "meta_class")):
        found = near[near[column] == row[column]]
        if len(found):
            return found.iloc[0], kind
    return None, "none"


def printed_match(text: str, query: np.ndarray, df: pd.DataFrame, vecs: np.ndarray) -> pd.Series | None:
    """The English textbook problem that a pasted question was copied from, if there is one."""
    hits = rank(query, df, vecs, "en", True)
    hits = hits[hits["score"] >= SAME_TEXT_MIN]
    key = lambda t: (set(numbers(t)), sorted(set(number_words(clean(t)))))
    hits = hits[[key(t) == key(text) for t in hits["text"]]] if len(hits) else hits
    if hits.empty:
        return None
    paired = hits[hits["pair_id"].notna()]  # some problems are printed twice
    return (paired if len(paired) else hits).iloc[0]


def kannada_for(hits: pd.DataFrame, row) -> tuple[pd.DataFrame, bool, pd.DataFrame]:
    """The Kannada problems to show first, whether they are the same problem, and up to three more.
    `row` is the English textbook problem, or None for a question that is not in the books."""
    near = hits[hits["score"] >= SAME_TOPIC_MIN]
    first = near.head(0)
    if row is not None:
        if pd.notna(row["pair_id"]):
            first = near[(near["pair_id"] == row["pair_id"]).fillna(False).astype(bool)].head(1)
        near = near_level(near, row)
    same = len(first) > 0
    first = first if same else near.head(3)
    return first, same, near.drop(index=first.index, errors="ignore").head(3)


def worked_answer(text: str, case, twin=None) -> Result | None:
    """The rule-based answer, or None. If the Kannada version gives another answer, neither is trusted."""
    r = solve(text, "en", case)
    if r.value is None:
        return None
    if twin is not None:
        k = solve(twin["text"], "kn", case)
        size = lambda x: x.value * UNITS[x.unit][1] if x.unit in UNITS else x.value
        if k.value is not None and size(k) != size(r):
            return None
    return r


@st.cache_data
def bank(mtime: float, online: bool) -> tuple[pd.DataFrame, np.ndarray]:
    rows = load_bank(BANK)
    return rows, bank_vectors(rows)


def sentence(slip: str, kind: str, query: np.ndarray, values: dict, fits: set[str]):
    """Show the best pre-written sentence for a slip: Kannada first, English below."""
    best = pick(*bank(BANK.stat().st_mtime, api_allowed()), slip, kind, query, values, fits)
    if best and best["kn"]:
        st.write(best["kn"])
        st.caption(best["en"])
    elif best:
        st.write(best["en"])


def tries(pid: str) -> dict:
    """What has happened with this problem in this session."""
    return st.session_state.setdefault("tries", {}).setdefault(pid, {"wrong": 0, "slip": None, "last": None, "solved": False, "shown": False,
                                                                    "unread": False, "child": None})


def judge(typed: str, r: Result, numbers) -> tuple[bool, str | None, Result | None] | None:
    """Whether a typed answer is right, which slip it shows, and how it was read. None if it is not an answer."""
    child, ok = parse_answer(typed), check(r, typed)
    if ok is None and (child is None or not hasattr(r.value, "denominator") or isinstance(r.value, bool)):
        return None
    return bool(ok), None if ok else detect_slip(numbers, r, child) if child else "UNKNOWN", child


def submit(box: str, pid: str, r: Result, numbers, about: dict):
    """Judge one answer: runs when the student presses Check."""
    t, typed = tries(pid), st.session_state.get(box, "").strip()
    if not typed or t["solved"] or t["shown"] or typed == t["last"]:
        return
    judged, before = judge(typed, r, numbers), t["slip"]
    if judged is None:
        t["unread"] = True  # not an answer, so it does not count
        return
    ok, slip, child = judged
    t.update(unread=False, last=typed, slip=slip, solved=ok, wrong=t["wrong"] + (not ok), child=child)
    n = t["count"] = t.get("count", 0) + 1
    st.session_state.setdefault("session", []).append(about | {"pid": pid, "slip": slip, "values": values_for(numbers, r, child)})
    if player := st.session_state.get("player"):
        progress.record_attempt(player, pid, about["topic"], ok, n, slip, before)


def show_answer_box(text: str, query: np.ndarray, r: Result, case: Case, pid: str, topic: str, cls, key: str):
    """The answer box with feedback: check again, then a hint, then the answer."""
    numbers = operands(text, case, r)
    op = operation(*numbers, r.value, r.note) if numbers else None
    about = {"topic": topic, "op": op, "class": cls, "query": query, "contexts": contexts(text)}
    t, box = tries(pid), f"answer_{key}_{pid}"
    done = t["solved"] or t["shown"]
    if not done:
        with st.form(f"check_{key}_{pid}"):
            st.text_input(ui("Your answer"), key=box, max_chars=60)
            st.form_submit_button(ui("Check"), on_click=submit, args=(box, pid, r, numbers, about))
    elif t["last"]:
        st.text(f"{ui('Your answer')}: {t['last']}")
    if t["solved"]:
        st.success(ui("✓ Correct!"))
    elif t["unread"]:
        st.info(ui("Write your answer as a number. Add the unit if there is one."))
    if t["wrong"] and not done:
        st.warning(ui("Check it once more"))
        if t["slip"] != "UNKNOWN":
            sentence(t["slip"], "attempt", query, values_for(numbers, r, t["child"]), about["contexts"])
        if t["wrong"] >= 2:
            st.info(ui(HINTS[op]))
    if not done:
        st.button(ui("Show the answer"), key=f"show_{key}_{pid}", disabled=t["wrong"] < 2, on_click=lambda: t.update(shown=True))
    else:
        st.markdown(f"**{working(numbers, r) or pretty(r)}**")
        if not op:
            st.write(ui(r.note))
        st.caption(ui("Our answer is worked out by fixed rules, not taken from the book. It can be wrong, so ask your teacher if you are not sure."))


def voted_topic(scores: np.ndarray, topics: pd.Series) -> str:
    """The topic of a typed question: the one at least 3 of its 5 nearest problems share, as in solver.route()."""
    (topic, votes), = Counter(topics.iloc[np.argsort(-scores, kind="stable")[:VOTERS]]).most_common(1)
    return topic if votes >= MIN_VOTES else ""


def seen(pid: str, topic: str, action: str):
    """Points for reading a problem, if a nickname is chosen."""
    player, done = st.session_state.get("player"), st.session_state.setdefault("seen", set())
    if player and (pid, action) not in done:
        progress.record(player, pid, topic, action)
        done.add((pid, action))


def show_english(text: str, query: np.ndarray, df: pd.DataFrame, vecs: np.ndarray, row, figures: bool, key: str):
    """The main view: Kannada first and large, the English beside it, the answer check, then more in Kannada."""
    hits = rank(query, df, vecs, "kn", True)
    pair = row["pair_id"] if row is not None else pd.NA
    if not figures:
        hits = hits[~hits["needs_figure"] | (pd.notna(pair) & (hits["pair_id"] == pair).fillna(False).astype(bool))]
    first, same, more = kannada_for(hits, row)
    left, right = st.columns([3, 2])
    with left:
        if first.empty:
            st.info(ui("No Kannada problem at this level yet") if row is not None else
                    ui("We couldn't find a close problem in our books. Try adding more detail, or choose a problem from the book."))
        for _, r in first.iterrows():
            card(r, ui("The same problem in Kannada") if same else ui("Similar problem in Kannada, not a translation"), "setu-big")
    with right:
        if key == "book":
            card(row, ui("Your problem in English"), "setu-small")
        else:
            st.markdown(f'<div class="setu-card setu-small"><div class="setu-label">{escape(ui("Your problem in English"))}</div>'
                        f'<div class="setu-text" lang="en">{escape(clean_view(text))}</div></div>', unsafe_allow_html=True)
            if row is not None:
                st.caption(f"{ui('We found your problem in the book:')} {source(row)}")
    if row is not None:
        pid, topic, case = f"book:{row['id']}", row["topic"], route(row["topic"])
    else:
        pid, topic = "typed:" + hashlib.sha256(text.encode()).hexdigest()[:12], voted_topic(vecs @ query, df["topic"])
        case = route(topic) if topic else Case.UNSOLVABLE
    answer = worked_answer(text, case, first.iloc[0] if same else None)
    if answer:
        with left if same else right:  # under the problem it belongs to, not under three similar ones
            show_answer_box(text, query, answer, case, pid, topic, None if row is None else int(row["class"]), key)
    if len(first):
        seen(pid, topic, "view_kn")
    if len(more):
        show_practice(more, df, "kn", ui("More problems like this, in Kannada"))


def show_matches(hits: pd.DataFrame, lang: str, row) -> pd.DataFrame:
    """Show the chosen match and return up to three more problems that are similar enough and at the same level."""
    best, kind = choose(hits, row)
    if best is None:
        st.info(ui(f"No {NAMES[lang]} problem at this level yet"))
        return hits.head(0)
    card(best, ui({"same": f"The same problem in {NAMES[lang]}",
                "meta": "Related topic (same area), not a translation"}.get(kind, f"The closest problem in {NAMES[lang]}")))
    if kind == "topic":
        st.info(ui(TOPIC_NOTE))
    return near_level(hits, row).drop(index=best.name, errors="ignore").head(3)


def show_practice(more: pd.DataFrame, df: pd.DataFrame, lang: str, title: str):
    st.subheader(title)
    for _, r in more.iterrows():
        card(r, ui(NAMES[lang]))
        twin = df[(df["pair_id"] == r["pair_id"]) & (df["lang"] == OTHER[lang])] if pd.notna(r["pair_id"]) else []
        if len(twin):
            with st.expander(ui(f"See it in {NAMES[OTHER[lang]]}")):
                card(twin.iloc[0], ui(NAMES[OTHER[lang]]))


def show_typed(query: np.ndarray, df: pd.DataFrame, vecs: np.ndarray, target: str, figures: bool = False):
    """For a typed Kannada question: up to three matches in the other language, then three in the student's own language.
    Both searches cover every class: a typed question has no class of its own."""
    close = {}
    for lang in (target, OTHER[target]):
        hits = rank(query, df, vecs, lang, figures)
        close[lang] = hits[hits["score"] >= SAME_TOPIC_MIN].head(3)
    if all(c.empty for c in close.values()):
        st.warning(ui("We couldn't find a close problem in our books. Try adding more detail, or choose a problem from the book."))
        return
    for lang, c in close.items():
        if len(c):
            show_practice(c, df, lang, ui(f"The closest problems in {NAMES[lang]}"))
        else:
            st.info(ui(f"We couldn't find a close problem in {NAMES[lang]}."))
    st.info(ui("These are similar problems, not translations of yours. The story and numbers can be different."))


@st.cache_data
def solvable(mtime: float) -> pd.Series:
    """For each English problem the solver can work out: its one operation, or "" if it has more than one step."""
    df, out = load(mtime)[0], {}
    for i, r in df[(df["lang"] == "en")].iterrows():
        case = route(r["topic"])
        if case is not Case.UNSOLVABLE and (a := worked_answer(r["text"], case)):
            numbers = operands(r["text"], case, a)
            out[i] = operation(*numbers, a.value, a.note) if numbers else ""
    return pd.Series(out, dtype=object)


def to_practise(df: pd.DataFrame, vecs: np.ndarray, ops: pd.Series, last: dict, mean: np.ndarray, skip: set, n: int = 2) -> pd.DataFrame:
    """Problems with the same topic and operation as `last`, closest to the session first. If there are too few, the
    same operation from another topic fills the gap. Only problems with a Kannada version are used."""
    pool = df.loc[ops.index[ops == (last["op"] or "")]]
    pool = pool[pool["pair_id"].notna() & ~pool["needs_figure"] & ~("book:" + pool["id"].astype(str)).isin(skip)]
    if last["class"]:
        pool = pool[(pool["class"] - last["class"]).abs() <= LEVEL_GAP]
    if not last["op"]:
        pool = pool[pool["topic"] == last["topic"]]
    pool = pool.assign(other=pool["topic"] != last["topic"], score=vecs[pool.index] @ mean)
    return pool.sort_values(["other", "score"], ascending=[True, False]).head(n)


def show_summary(df: pd.DataFrame, vecs: np.ndarray):
    session = st.session_state.get("session", [])
    if not session:
        st.info(ui("Answer a problem first. Your summary will appear here."))
        return
    slips = [x["slip"] for x in session if x["slip"]]
    st.write(f"{ui('Answers')}: {len(session)} · {ui('Correct')}: {len(session) - len(slips)}")
    if slips:
        show_mistakes(session, df, vecs)
    else:
        st.success(ui("No mistakes in this session."))


def show_mistakes(session: list[dict], df: pd.DataFrame, vecs: np.ndarray):
    """Counts of each mistake, advice on the most frequent one, and two problems to practise."""
    slips = [x["slip"] for x in session if x["slip"]]
    st.table(pd.DataFrame([{ui("Mistake"): ui(SLIP_NAMES[s]), ui("Times"): n} for s, n in Counter(slips).most_common()]).set_index(ui("Mistake")))
    top = progress.top_slip(slips)
    last = [x for x in session if x["slip"] == top][-1]
    mean = np.mean(list({x["pid"]: x["query"] for x in session}.values()), axis=0)
    mean = mean / np.linalg.norm(mean)
    sentence(top, "summary", mean, last["values"], set().union(*(x["contexts"] for x in session if x["slip"] == top)))
    found = to_practise(df, vecs, solvable(DATA.stat().st_mtime), last, mean, {x["pid"] for x in session})
    if len(found):
        twins = [df.index[(df["pair_id"] == p) & (df["lang"] == "kn")][0] for p in found["pair_id"]]
        show_practice(df.loc[twins], df, "kn", ui("Practise these next"))


def test_pool(df: pd.DataFrame, cls: int) -> pd.DataFrame:
    """Problems that can be used in a test: the app can check the answer, there is a printed Kannada version, no picture
    is needed, and the class is the student's or one next to it."""
    ops = solvable(DATA.stat().st_mtime)
    pool = df.loc[ops.index].assign(op=ops, gap=(df.loc[ops.index, "class"] - cls).abs())
    return pool[pool["pair_id"].notna() & ~pool["needs_figure"] & ~pool["id"].isin(NOT_ALONE) & (pool["gap"] <= LEVEL_GAP)]


def pick_test(pool: pd.DataFrame, n: int, done: set[str], seed=None) -> list[int]:
    """n problems: own class first, then ones not solved before, spread over the chapters. One-step problems come first."""
    pool = pool.sample(frac=1, random_state=seed)
    pool = pool.assign(done=("book:" + pool["id"].astype(str)).isin(done))
    pool["turn"] = pool.groupby(["gap", "done", "chapter"]).cumcount()
    chosen = pool.sort_values(["gap", "done", "turn"], kind="stable").head(n)
    return chosen.assign(steps=chosen["op"] == "").sort_values("steps", kind="stable").index.tolist()


def start_test(pool: pd.DataFrame, n: int):
    done = {pid for pid, t in st.session_state.get("tries", {}).items() if t["solved"] or t["shown"]}
    if player := st.session_state.get("player"):
        ev = progress.events(player)
        done |= set(ev.loc[(ev["action"] == "attempt") & (ev["correct"] == 1), "problem_id"])
    st.session_state["test"] = {"items": pick_test(pool, n, done), "log": [], "unread": False, "id": random.randrange(10**9)}


def answer_test(df: pd.DataFrame, vecs: np.ndarray, box: str, skip: bool = False):
    """Store the answer to the current test question and move on. Nothing is said about it until the end."""
    test = st.session_state["test"]
    i = test["items"][len(test["log"])]
    row, typed = df.loc[i], st.session_state.get(box, "").strip()
    case = route(row["topic"])
    r = worked_answer(row["text"], case)
    numbers = operands(row["text"], case, r)
    judged = None if skip else judge(typed, r, numbers)
    test["unread"] = judged is None and not skip
    if test["unread"]:
        return
    ok, slip, child = judged or (False, None, None)
    pid = f"book:{row['id']}"
    entry = {"row": i, "pid": pid, "typed": "" if skip else typed, "ok": ok, "slip": slip, "topic": row["topic"], "class": int(row["class"]),
             "op": operation(*numbers, r.value, r.note) if numbers else None, "query": vecs[i], "contexts": contexts(row["text"]),
             "working": working(numbers, r) or pretty(r), "values": values_for(numbers, r, child)}
    test["log"].append(entry)
    if len(test["log"]) == len(test["items"]):
        count_test()
        for x in test["log"]:
            tries(x["pid"])["shown"] = True  # skipped ones too: the summary shows their answers
        if player := st.session_state.get("player"):
            progress.record_test(player, sum(x["ok"] for x in test["log"]), len(test["log"]))


def count_test():
    """Add the test's answers to the session and the points. Done once, at the end: the points would give each result away."""
    for x in st.session_state["test"]["log"]:
        if x["typed"]:
            st.session_state.setdefault("session", []).append(x)
            if player := st.session_state.get("player"):
                progress.record_attempt(player, x["pid"], x["topic"], x["ok"], 1, x["slip"])
            tries(x["pid"])["shown"] = True  # already answered, so the answer box for this problem is closed


def stop_test():
    """Leave before the end. The answers given so far still count, but there is no test score."""
    count_test()
    end_test()


def end_test():
    st.session_state.pop("test", None)


def show_test(df: pd.DataFrame, vecs: np.ndarray, cls: int):
    test = st.session_state.get("test")
    if not test:
        pool = test_pool(df, cls)
        if len(pool) < MIN_TEST:
            st.info(ui("There are not enough problems with answers we can check for this class. Choose Class 5 or 6 for a test."))
            return
        st.write(ui("Answer the questions one by one. You will see your result and the answers at the end."))
        chapter = st.selectbox(ui("Chapter"), ["", *sorted(pool["chapter"].unique())], format_func=lambda c: c or ui("All chapters"), key=f"test_chapter_{cls}")
        pool = pool[pool["chapter"] == chapter] if chapter else pool
        n = st.radio(ui("Number of questions"), [5, 10], horizontal=True, key="test_size")
        if len(pool) < n:
            st.caption(f"{ui('Questions available:')} {len(pool)}")
        if (pool["gap"] > 0).any() and (pool["gap"] == 0).sum() < n:
            st.caption(ui("Some questions come from the class next to yours."))
        st.button(ui("Start the test"), type="primary", on_click=start_test, args=(pool, n))
    elif len(test["log"]) < len(test["items"]):
        at, total = len(test["log"]), len(test["items"])
        row = df.loc[test["items"][at]]
        st.progress(at / total, text=f"{ui('Question')} {at + 1} / {total}")
        left, right = st.columns([3, 2])
        with left:
            card(kannada_of(row, df), ui("The same problem in Kannada"), "setu-big")
            box = f"answer_test_{test['id']}_{at}"
            with st.form(f"test_{test['id']}_{at}"):
                st.text_input(ui("Your answer"), key=box, max_chars=60)
                st.form_submit_button(ui("Next"), type="primary", on_click=answer_test, args=(df, vecs, box))
            if test["unread"]:
                st.info(ui("Write your answer as a number. Add the unit if there is one."))
            st.button(ui("Skip this question"), on_click=answer_test, args=(df, vecs, box, True))
        with right:
            card(row, ui("Your problem in English"), "setu-small")
        st.button(ui("Stop the test"), on_click=stop_test)
    else:
        show_test_result(test["log"], df, vecs)


def kannada_of(row, df: pd.DataFrame) -> pd.Series:
    return df[(df["pair_id"] == row["pair_id"]) & (df["lang"] == "kn")].iloc[0]


def show_test_result(log: list[dict], df: pd.DataFrame, vecs: np.ndarray):
    right, total = sum(x["ok"] for x in log), len(log)
    st.subheader(ui("Test summary"))
    for spot, name, value in zip(st.columns(3), ("Correct", "Wrong", "Skipped"),
                                 (f"{right} / {total}", sum(bool(x["slip"]) for x in log), sum(not x["typed"] for x in log))):
        spot.metric(ui(name), value)
    st.progress(right / total)
    chapters = pd.DataFrame([{"c": df.at[x["row"], "chapter"], "ok": x["ok"]} for x in log]).groupby("c", sort=False)["ok"].agg(["sum", "size"])
    st.table(pd.DataFrame({ui("Chapter"): chapters.index, ui("Correct"): [f"{a} / {b}" for a, b in chapters.to_numpy()]}).set_index(ui("Chapter")))
    st.subheader(ui("Your answers"))
    for n, x in enumerate(log, 1):
        row = df.loc[x["row"]]
        mark = "✅" if x["ok"] else "❌" if x["typed"] else "➖"
        with st.expander(f"{mark} {ui('Question')} {n}: {x['working'] if x['ok'] else ui(SLIP_NAMES[x['slip']]) if x['slip'] else ui('Skipped')}"):
            card(kannada_of(row, df), ui("Kannada"))
            card(row, ui("English"), "setu-small")
            if x["typed"]:
                st.text(f"{ui('Your answer')}: {x['typed']}")
            st.markdown(f"**{x['working']}**")
            if x["slip"] and x["slip"] != "UNKNOWN":
                sentence(x["slip"], "attempt", x["query"], x["values"], x["contexts"])
    st.caption(ui("Our answer is worked out by fixed rules, not taken from the book. It can be wrong, so ask your teacher if you are not sure."))
    if any(x["slip"] for x in log):
        st.subheader(ui("What to work on"))
        show_mistakes([x for x in log if x["typed"]], df, vecs)
    st.button(ui("Take another test"), type="primary", on_click=end_test)


def show_teacher(df: pd.DataFrame):
    names = progress.players()
    if not names:
        st.info(ui("No nicknames yet."))
        return
    rows = progress.class_table(progress.events(), names)
    topics = sorted({t for r in rows for t in r["stars"]})
    st.dataframe(pd.DataFrame([{ui("Nickname"): r["nickname"], ui("Answers"): r["attempts"],
                                ui("Accuracy"): "" if r["accuracy"] is None else f"{r['accuracy']:.0%}",
                                ui("Most frequent mistake"): ui(SLIP_NAMES[r["slip"]]) if r["slip"] else "",
                                ui("Last test"): r["last_test"],
                                **{f"⭐ {ui(t)}": r["stars"].get(t, 0) for t in topics}} for r in rows]), hide_index=True)
    st.caption(ui("Accuracy is the share of all answers that were right, including second tries."))
    show_chapters(df, names)


def show_chapters(df: pd.DataFrame, names: list[str]):
    """Progress in each chapter over all sessions: the whole group, or one student."""
    st.subheader(ui("Progress by chapter"))
    who = st.selectbox(ui("Student"), ["", *names], format_func=lambda n: n or ui("All students"), key="teacher_student")
    ev, places = progress.events(), list(zip(df["class"].astype(int), df["chapter"]))
    where = {f"book:{i}": p for i, p in zip(df["id"], places)}
    count = Counter(places[i] for i in solvable(DATA.stat().st_mtime).index)
    checkable = {p: count[p] for p in sorted(dict.fromkeys(places), key=lambda p: p[0])}  # book order within a class
    tables = {n: progress.chapter_table(ev[ev["nickname"] == n], where, checkable) for n in ([who] if who else names)}
    rows = {}
    for n, table in tables.items():
        for c in table:
            rows.setdefault((c["class"], c["chapter"]), []).append(c | {"nickname": n})
    rows = {p: rows[p] for p in checkable if p in rows}
    if not rows:
        st.info(ui("No chapters started yet."))
        return
    weak = {p: [c["nickname"] for c in cs if c["status"] == "Needs attention"] for p, cs in rows.items()}
    out = []
    for p, cs in sorted(rows.items(), key=lambda x: -len(weak[x[0]])):  # chapters that need attention first
        solved, total, answers = (sum(c[k] for c in cs) for k in ("solved", "total", "answers"))
        line = {ui("Class"): p[0], ui("Chapter"): p[1], ui("Progress"): 100 * solved / total if total else None,
                ui("Solved"): f"{solved} / {total}" if total else "", ui("Problems read"): sum(c["read"] for c in cs),
                ui("Right answers"): f"{sum(c['right'] for c in cs)} / {answers}" if answers else ""}
        if who:
            c = cs[0]
            line |= {ui("Status"): ("⚠️ " if weak[p] else "") + ui(c["status"]), ui("Most frequent mistake"): ui(SLIP_NAMES[c["slip"]]) if c["slip"] else ""}
        else:
            line[ui("Needs attention")] = f"⚠️ {len(weak[p])}" if weak[p] else ""
        for name in ("Solved", "Right answers", "Problems read") if who else ():  # one student: status and mistake before the counts
            line[ui(name)] = line.pop(ui(name))
        out.append(line)
    flagged = [f"- {p[1]}" + ("" if who else f": {', '.join(weak[p])}") for p in rows if weak[p]]
    if flagged:
        st.warning("\n".join([f"**{ui('Needs attention')}**", "", *flagged]))
    st.dataframe(pd.DataFrame(out), hide_index=True, column_config={
        ui("Progress"): st.column_config.ProgressColumn(ui("Progress"), min_value=0, max_value=100, format="%.0f%%")})
    if not who:
        st.caption(ui("For all students, the numbers of everyone who used that class are added together."))
    st.caption(ui("Counts every session so far. The bar shows the problems solved out of those whose answers the app can check; it is empty for a chapter with none. "
                  "A chapter needs attention when fewer than half of a student's last 5 answers are right, after at least 3 answers."))


def new_player():
    if name := progress.add_player(st.session_state.get("new_nickname", "")):
        st.session_state["player"] = name
        new_session()
    st.session_state["new_nickname"] = ""


def new_session():
    for k in ("tries", "session", "seen", "test"):
        st.session_state.pop(k, None)
    for k in [k for k in st.session_state if str(k).startswith("answer_")]:
        del st.session_state[k]


def show_player():
    st.selectbox(ui("Nickname"), ["", *progress.players()], key="player", on_change=new_session, format_func=lambda n: n or ui("No nickname"))
    with st.expander(ui("Add a nickname")):
        st.text_input(ui("New nickname"), key="new_nickname", max_chars=20, help=ui("Make one up. Do not use your real name."))
        st.button(ui("Add"), on_click=new_player)


def show_progress(player: str):
    ev = progress.events(player)
    total, shelf = progress.points(ev), progress.stars(ev)
    for spot, name, value in zip(st.columns(3), ("Points", "Level", "Streak"), (total, progress.level(total), progress.streak(ev))):
        spot.metric(ui(name), value)
    st.progress(total % progress.LEVEL / progress.LEVEL)
    st.markdown(f"**{ui('Star shelf')}**")
    for topic, n in shelf.items():
        st.write(f"{'⭐' * min(n, 5)}{f' × {n}' if n > 5 else ''} {ui(topic)}")
    if not shelf:
        st.caption(ui("Five right answers in a topic earn a star."))


def tidy_paste(text: str) -> str:
    """Join the lines of pasted text and drop a question number in front of it."""
    return re.sub(r"^(?:Q\.?\s*)?\d{1,2}\s*[.)]\s+(?=\S)", "", " ".join(text.split()))


def show_asked(asked: str, df: pd.DataFrame, vecs: np.ndarray, figures: bool):
    """Results for a typed question. The language is detected, so the order follows the question, not the sidebar."""
    found, text = detect(asked), tidy_paste(asked)
    st.caption(f"{ui('Detected language:')} {ui(LABEL[found])}" if found else ui("We could not tell which language this is."))
    try:
        query = embed([text])[0]
    except RuntimeError:
        st.error(ui("The search did not work. Please try again later, or choose a problem from the book."))
        return
    if found == "en":
        show_english(text, query, df, vecs, printed_match(text, query, df, vecs), figures, "typed")
    else:
        show_typed(query, df, vecs, "en", figures)


def main():
    st.set_page_config(page_title="Setu: English maths problems in Kannada", layout="wide")
    st.markdown("""<style>
    .setu-card {border: 1px solid rgba(128,128,128,.35); border-radius: 8px; padding: 1rem 1.2rem; margin-bottom: .75rem}
    .setu-label {font-weight: 600; margin-bottom: .4rem}
    .setu-text {font-size: 1.2rem; line-height: 1.75; overflow-wrap: anywhere}
    .setu-text[lang=kn] {font-family: "Noto Sans Kannada", "Nirmala UI", Tunga, sans-serif}
    .setu-big .setu-text {font-size: 1.6rem; line-height: 1.7}
    .setu-small .setu-text {font-size: 1rem; line-height: 1.6}
    .setu-source {font-size: .85rem; opacity: .75; margin-top: .6rem}
    </style>""", unsafe_allow_html=True)
    st.title("Setu")
    if not DATA.exists():
        st.error("The problem list is missing. Put the textbook PDFs in the project folder and run `python extract.py`.")
        st.stop()
    df, vecs = load(DATA.stat().st_mtime)

    with st.sidebar:
        show_player()
        shelf = st.container()  # filled at the end, so that it counts what happens in this run
        lang = st.radio(ui("My problem is in"), ["en", "kn"], format_func=lambda x: ui(NAMES[x]),
                        captions=["", ui("Practise reading English")])
        classes = sorted(df.loc[df["lang"] == lang, "class"].unique())
        cls = st.selectbox(ui("Class"), classes, key=f"class_{lang}")
        figures = st.checkbox(ui("Include problems that need a picture"))

    target = OTHER[lang]
    if lang == "en":
        st.write(ui("Choose or paste an English maths problem, and read it in Kannada first."))
    else:
        st.header(ui("Practise reading English"))
        st.write(ui("Read a problem in Kannada, then see it in English."))
    browse, ask, exam, summary, teacher = st.tabs([ui("Choose a problem"), ui("Type your own"), ui("Take a test"), ui("Session summary"), ui("Teacher")])
    with browse:
        pool = df[(df["lang"] == lang) & (df["class"] == cls) & (figures | ~df["needs_figure"])]
        words = st.text_input(ui("Find problems with these words (optional)"), key=f"words_{lang}")
        pool = filter_words(pool, words)
        if pool.empty:
            st.warning(ui("No problems have all of those words. Try fewer words."))
        else:
            idx = st.selectbox(f"{ui('Problem')} ({len(pool)})", pool.index, format_func=lambda i: clean_view(df.at[i, "text"])[:110])
            row = df.loc[idx]
            if lang == "en":
                show_english(row["text"], vecs[idx], df, vecs, row, figures, "book")
            else:
                hits = rank(vecs[idx], df, vecs, target, True)
                hits = hits[figures | ~hits["needs_figure"] | (hits["pair_id"] == row["pair_id"]).fillna(False).astype(bool)]
                left, right = st.columns(2)
                with left:
                    card(row, ui(f"Your problem in {NAMES[lang]}"))
                seen(f"book:{row['id']}", row["topic"], "practise_english")
                with right:
                    more = show_matches(hits, target, row)
                if len(more):
                    show_practice(more, df, target, ui(f"More like this in {NAMES[target]}"))
    with ask:
        ready = api_allowed()
        if not ready:
            st.info(ui("Typing your own problem is switched off for now. Please choose a problem from the book instead."))
        with st.form("ask"):
            text = st.text_area(ui("Your question"), disabled=not ready, max_chars=700,
                                placeholder=ui("Paste the English problem from your book or homework") if lang == "en"
                                else ui("Type or paste your Kannada problem"))
            if st.form_submit_button(ui("Find it in Kannada") if lang == "en" else ui("Find the closest problem"), disabled=not ready):
                st.session_state["asked"] = text  # kept, so that checking an answer does not clear the result
        asked = st.session_state.get("asked", "")
        if ready and asked.strip():
            show_asked(asked, df, vecs, figures)
    with exam:
        show_test(df, vecs, cls)
    with summary:
        show_summary(df, vecs)
    with teacher:
        show_teacher(df)
    if player := st.session_state.get("player"):
        with shelf:
            show_progress(player)


if __name__ == "__main__":
    main()
