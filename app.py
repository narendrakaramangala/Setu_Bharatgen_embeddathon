"""STEP 5: Setu, an English-Kannada bridge for maths word problems.  Run: streamlit run app.py

Made for a Kannada-medium student reading an English problem: the Kannada version comes first and large, the English
beside it. Kannada to English is the second mode, "Practise reading English". Matching is cosine similarity of
param2-embedding vectors, already in cache/, so browsing makes no API calls. The app only shows problems that are
printed in the books. Typing a new question needs one API call and stays off unless SETU_ALLOW_API=1.
Headings come from data/ui_labels_kn.csv where a Kannada text has been filled in, and are in English otherwise.
"""
import re
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from embed import api_allowed, embed
from extract import numbers
from language import LABEL, detect
from solver import UNITS, Result, check, clean, number_words, pretty, route, solve
from topics import with_topics

DATA = Path(__file__).resolve().parent / "data" / "problems.csv"
LABELS = DATA.with_name("ui_labels_kn.csv")
NAMES = {"kn": "Kannada", "en": "English"}
OTHER = {"kn": "en", "en": "kn"}
# A same-topic match must be at least this similar. About 95% of Kannada-English pairs on different topics score lower.
SAME_TOPIC_MIN = 0.60
# A pasted question is taken to be a printed one only if it is this close and has the same numbers. Different questions
# in the books with the same numbers reach 0.969.
SAME_TEXT_MIN = 0.97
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
    book = ("bilingual book" if r["book"] == "bilingual" else "NCERT English book" if r["book"] == "english" and r["class"] <= 8
            else f"{r['book'].title()}-medium book")
    return f"Class {r['class']} maths, {book}, Part {r['part']}, PDF page {r['pdf_page']}"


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


def show_check(r: Result, key: str):
    st.subheader(ui("Check your answer"))
    with st.form(f"check_{key}"):
        typed = st.text_input(ui("Your answer"), key=f"answer_{key}", max_chars=60)
        st.form_submit_button(ui("Check"))
    if typed.strip():
        ok = check(r, typed)
        if ok:
            st.success(ui("Your answer matches ours."))
        else:
            if ok is None:
                st.info(ui("Write your answer as a number. Add the unit if there is one."))
            else:
                st.warning(ui("Your answer is different from ours. Read the problem again."))
            with st.expander(ui("Show our answer")):
                st.write(pretty(r))
    st.caption(ui("Our answer is worked out by fixed rules, not taken from the book. It can be wrong, so ask your teacher if you are not sure."))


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
    case = route(row["topic"]) if row is not None else route(scores=(vecs @ query).tolist(), topics=df["topic"].tolist())
    answer = worked_answer(text, case, first.iloc[0] if same else None)
    if answer:
        show_check(answer, f"{key}_{abs(hash(text))}")
    if len(more):
        show_practice(more, df, "kn", ui("More problems like this, in Kannada"))


def show_matches(hits: pd.DataFrame, lang: str, row) -> pd.DataFrame:
    """Show the chosen match and return up to three more problems that are similar enough and at the same level."""
    best, kind = choose(hits, row)
    if best is None:
        st.info(f"No {NAMES[lang]} problem at this level yet")
        return hits.head(0)
    card(best, {"same": f"The same problem in {NAMES[lang]}",
                "meta": "Related topic (same area), not a translation"}.get(kind, f"The closest problem in {NAMES[lang]}"))
    if kind == "topic":
        st.info(TOPIC_NOTE)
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
        st.warning("We couldn't find a close problem in our books. Try adding more detail, or choose a problem from the book.")
        return
    for lang, c in close.items():
        if len(c):
            show_practice(c, df, lang, f"The closest problems in {NAMES[lang]}")
        else:
            st.info(f"We couldn't find a close problem in {NAMES[lang]}.")
    st.info("These are similar problems, not translations of yours. The story and numbers can be different.")


def tidy_paste(text: str) -> str:
    """Join the lines of pasted text and drop a question number in front of it."""
    return re.sub(r"^(?:Q\.?\s*)?\d{1,2}\s*[.)]\s+(?=\S)", "", " ".join(text.split()))


def show_asked(asked: str, df: pd.DataFrame, vecs: np.ndarray, figures: bool):
    """Results for a typed question. The language is detected, so the order follows the question, not the sidebar."""
    found, text = detect(asked), tidy_paste(asked)
    st.caption(f"{ui('Detected language:')} {LABEL[found]}" if found else ui("We could not tell which language this is."))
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
    browse, ask = st.tabs([ui("Choose a problem"), ui("Type your own")])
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
                    card(row, f"Your problem in {NAMES[lang]}")
                with right:
                    more = show_matches(hits, target, row)
                if len(more):
                    show_practice(more, df, target, f"More like this in {NAMES[target]}")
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


if __name__ == "__main__":
    main()
