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
from topics import with_topics

DATA = Path(__file__).resolve().parent / "data" / "problems.csv"
NAMES = {"kn": "Kannada", "en": "English"}
OTHER = {"kn": "en", "en": "kn"}
# A same-topic match must be at least this similar. About 95% of Kannada-English pairs on different topics score lower.
SAME_TOPIC_MIN = 0.60
NOTES = {"topic": "This is the closest problem on the same topic, not a translation. The story and numbers can be different.",
         "any": "This is the closest match in our books, not a translation. It may be about something different."}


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
    book = "bilingual book" if r["book"] == "bilingual" else "Kannada-medium book"
    return f"Class {r['class']} maths, {book}, Part {r['part']}, PDF page {r['pdf_page']}"


def card(r, label: str):
    st.markdown(f'<div class="setu-card"><div class="setu-label">{escape(label)}</div>'
                f'<div class="setu-text" lang="{r["lang"]}">{escape(r["text"])}</div>'
                f'<div class="setu-source">{escape(source(r))}</div></div>', unsafe_allow_html=True)
    if r["needs_figure"]:
        st.caption("This problem uses a picture or table. Look at the page in the book.")


def choose(hits: pd.DataFrame, row=None) -> tuple[pd.Series, str]:
    """Pick the match to show from ranked hits, and say what kind it is:
    "same"  the book's own translation, whatever the similarity says
    "topic" the closest problem on the same topic, if it is similar enough
    "meta"  otherwise the closest problem in the same meta-class
    "any"   the closest problem of all: for typed questions, which have no topic, or if the meta-class is empty"""
    if row is not None:
        if pd.notna(row["pair_id"]):
            twin = hits[(hits["pair_id"] == row["pair_id"]).fillna(False).astype(bool)]
            if len(twin):
                return twin.iloc[0], "same"
        topic = hits[(hits["topic"] == row["topic"]) & (hits["score"] >= SAME_TOPIC_MIN)]
        if len(topic):
            return topic.iloc[0], "topic"
        meta = hits[hits["meta_class"] == row["meta_class"]]
        if len(meta):
            return meta.iloc[0], "meta"
    return hits.iloc[0], "any"


def show_matches(hits: pd.DataFrame, lang: str, row=None) -> pd.DataFrame:
    """Show the chosen match and return the next three most similar problems."""
    best, kind = choose(hits, row)
    card(best, {"same": f"The same problem in {NAMES[lang]}",
                "meta": "Related topic (same area), not a translation"}.get(kind, f"The closest problem in {NAMES[lang]}"))
    if kind in NOTES:
        st.info(NOTES[kind])
    return hits.drop(index=best.name).head(3)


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
    Both searches cover every class. Only Class 5 has English problems, so an older student's closest problem is
    often a Kannada one."""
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
        if cls > 5:
            st.caption(f"Class {cls} problems are only available in Kannada, so you will see a similar or related "
                       "English problem from Class 5.")
        elif lang == "en":
            st.caption("Our books have English problems for Class 5 only. Start in Kannada to see Classes 5 to 10.")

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
            show_practice(more, df, target)
    with ask:
        ready = api_allowed()
        if not ready:
            st.info("Typing your own problem is switched off for now. Please choose a problem from the book instead.")
        with st.form("ask"):
            text = st.text_area(f"Your problem in {NAMES[lang]}", disabled=not ready, max_chars=700)
            go = st.form_submit_button("Find the closest problem", disabled=not ready)
        if go and text.strip():
            try:
                query = embed([text.strip()])[0]
            except RuntimeError:
                st.error("The search did not work. Please try again later, or choose a problem from the book.")
            else:
                show_typed(query, df, vecs, target, figures)


if __name__ == "__main__":
    main()
