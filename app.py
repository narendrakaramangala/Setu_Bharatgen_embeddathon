"""STEP 5: Setu, a Kannada-English bridge for maths word problems.  Run: streamlit run app.py

Pick a textbook problem in one language and see the matching problem in the other. Matching is cosine similarity
of param2-embedding vectors, already in cache/, so browsing makes no API calls. The app only shows text that is
printed in the books. Typing a new question needs one API call and stays off unless SETU_ALLOW_API=1.
"""
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from embed import api_allowed, embed
from language import LABEL, detect
from topics import with_topics

DATA = Path(__file__).resolve().parent / "data" / "problems.csv"
NAMES = {"kn": "Kannada", "en": "English"}
OTHER = {"kn": "en", "en": "kn"}
# A same-topic match must be at least this similar. About 95% of Kannada-English pairs on different topics score lower.
SAME_TOPIC_MIN = 0.60
LEVEL_GAP = 1  # a problem that is not a translation must be at most this many classes away
TOPIC_NOTE = "This is the closest problem on the same topic, not a translation. The story and numbers can be different."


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


def source(r) -> str:
    book = ("bilingual book" if r["book"] == "bilingual" else "NCERT English book" if r["book"] == "english" and r["class"] <= 8
            else f"{r['book'].title()}-medium book")
    return f"Class {r['class']} maths, {book}, Part {r['part']}, PDF page {r['pdf_page']}"


def card(r, label: str):
    st.markdown(f'<div class="setu-card"><div class="setu-label">{escape(label)}</div>'
                f'<div class="setu-text" lang="{r["lang"]}">{escape(r["text"])}</div>'
                f'<div class="setu-source">{escape(source(r))}</div></div>', unsafe_allow_html=True)
    if r["needs_figure"]:
        st.caption("This problem uses a picture or table. Look at the page in the book.")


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


def show_practice(more: pd.DataFrame, df: pd.DataFrame, lang: str, title: str = "More like this"):
    st.subheader(f"{title} in {NAMES[lang]}")
    for _, r in more.iterrows():
        card(r, NAMES[lang])
        twin = df[(df["pair_id"] == r["pair_id"]) & (df["lang"] == OTHER[lang])] if pd.notna(r["pair_id"]) else []
        if len(twin):
            with st.expander(f"See it in {NAMES[OTHER[lang]]}"):
                card(twin.iloc[0], NAMES[OTHER[lang]])


def show_typed(query: np.ndarray, df: pd.DataFrame, vecs: np.ndarray, target: str, figures: bool = False):
    """Up to three matches for a typed question in the other language, then three in the student's own language.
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
            show_practice(c, df, lang, "The closest problems")
        else:
            st.info(f"We couldn't find a close problem in {NAMES[lang]}.")
    st.info("These are similar problems, not translations of yours. The story and numbers can be different.")


def main():
    st.set_page_config(page_title="Setu: Kannada to English maths", layout="wide")
    st.markdown("""<style>
    .setu-card {border: 1px solid rgba(128,128,128,.35); border-radius: 8px; padding: 1rem 1.2rem; margin-bottom: .75rem}
    .setu-label {font-weight: 600; margin-bottom: .4rem}
    .setu-text {font-size: 1.2rem; line-height: 1.75; overflow-wrap: anywhere}
    .setu-text[lang=kn] {font-family: "Noto Sans Kannada", "Nirmala UI", Tunga, sans-serif}
    .setu-source {font-size: .85rem; opacity: .75; margin-top: .6rem}
    </style>""", unsafe_allow_html=True)
    st.title("Setu")
    st.write("Read a maths problem in the language you know, then see it in the other one.")
    if not DATA.exists():
        st.error("The problem list is missing. Put the textbook PDFs in the project folder and run `python extract.py`.")
        st.stop()
    df, vecs = load(DATA.stat().st_mtime)

    with st.sidebar:
        lang = st.radio("I want to start in", ["kn", "en"], format_func=NAMES.get)
        classes = sorted(df.loc[df["lang"] == lang, "class"].unique())
        cls = st.selectbox("Class", classes, format_func=lambda c: f"Class {c}", key=f"class_{lang}")
        figures = st.checkbox("Include problems that need a picture")
        there = df.loc[df["lang"] == OTHER[lang], "class"]
        if not ((there - cls).abs() <= LEVEL_GAP).any():
            st.caption(f"Our books have no {NAMES[OTHER[lang]]} problems near Class {cls} yet.")
        elif cls not in set(there):
            st.caption(f"Our books have no {NAMES[OTHER[lang]]} problems for Class {cls}, so you may see one from a nearby class.")

    target = OTHER[lang]
    browse, ask = st.tabs(["Choose a problem", "Type your own"])
    with browse:
        pool = df[(df["lang"] == lang) & (df["class"] == cls) & (figures | ~df["needs_figure"])]
        words = st.text_input("Find problems with these words (optional)", key=f"words_{lang}")
        pool = filter_words(pool, words)
        if pool.empty:
            st.warning("No problems have all of those words. Try fewer words.")
        else:
            idx = st.selectbox(f"Problem ({len(pool)} to choose from)", pool.index,
                               format_func=lambda i: df.at[i, "text"][:110])
            row, hits = df.loc[idx], rank(vecs[idx], df, vecs, target, True)
            hits = hits[figures | ~hits["needs_figure"] | (hits["pair_id"] == row["pair_id"]).fillna(False).astype(bool)]
            left, right = st.columns(2)
            with left:
                card(row, f"Your problem in {NAMES[lang]}")
            with right:
                more = show_matches(hits, target, row)
            if len(more):
                show_practice(more, df, target)
    with ask:
        ready = api_allowed()
        if not ready:
            st.info("Typing your own problem is switched off for now. Please choose a problem from the book instead.")
        with st.form("ask"):
            text = st.text_area("Your question", disabled=not ready, max_chars=700,
                                help="Kannada, English, or Kannada in English letters.")
            go = st.form_submit_button("Find the closest problem", disabled=not ready)
        if go and text.strip():
            found = detect(text)
            st.caption(f"Detected language: {LABEL[found]}" if found else "We could not tell which language this is.")
            try:
                query = embed([text.strip()])[0]
            except RuntimeError:
                st.error("The search did not work. Please try again later, or choose a problem from the book.")
            else:
                show_typed(query, df, vecs, "kn" if found == "en" else "en", figures)


if __name__ == "__main__":
    main()
