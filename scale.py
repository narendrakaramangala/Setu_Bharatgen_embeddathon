"""Measure how the system scales, and write scale.md. Run with SETU_ALLOW_API=1: it makes about 25 real API calls.
Without it, scale.md is written again from the last measurements in eval/scale.json.

Everything is timed against a temporary copy of the cache, so texts are really sent and the project's cache stays as it is.
The typed queries are 20 of the questions in data/own_words_eval.csv.
"""
import json
import shutil
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pymupdf

import embed as gateway
from app import DATA, SAME_TOPIC_MIN, rank
from books import find_books
from extract import check, extract_book
from topics import md_table, with_topics

ROOT = Path(__file__).resolve().parent
NEW_BOOK = ("kannada", 10, 2)
N_QUERIES = 20


def use_cache(folder: Path | None):
    """Point the gateway at another cache folder; None empties only the copy in memory."""
    if folder:
        gateway.CACHE_DIR = folder
    gateway._cache = None


def throughput(texts: list[str], batches: int = 3) -> tuple[int, float]:
    part = texts[:batches * gateway.BATCH]
    t = time.perf_counter()
    gateway.embed(part)
    return len(part), time.perf_counter() - t


def query_times(queries: list[str], df: pd.DataFrame, vecs: np.ndarray) -> pd.DataFrame:
    """Per typed question: the API call, then both searches the app makes (the other language and the student's own)."""
    rows = []
    for q in queries:
        a = time.perf_counter()
        v = gateway.embed([q])[0]
        b = time.perf_counter()
        for lang in ("en", "kn"):
            hits = rank(v, df, vecs, lang)
            hits[hits["score"] >= SAME_TOPIC_MIN].head(3)
        c = time.perf_counter()
        rows.append({"api": b - a, "search": c - b, "total": c - a})
    return pd.DataFrame(rows)


def add_book(book, folder: Path, others: pd.DataFrame) -> dict:
    """PDF to searchable: read, embed and save the problems of one book, reload the whole index, and find one of them."""
    t = [time.perf_counter()]
    doc = pymupdf.open(book.path)
    assert not check(doc)["skipped"]
    new = pd.DataFrame(extract_book(book, doc)[0]).drop_duplicates("text")
    t.append(time.perf_counter())
    gateway.embed(new["text"].tolist())
    t.append(time.perf_counter())
    pd.DataFrame(others.to_dict("records") + new.to_dict("records")).to_csv(folder / "problems.csv", index=False)
    use_cache(None)  # reload from disk, as a restarted app would
    df = with_topics(pd.read_csv(folder / "problems.csv", dtype={"pair_id": "Int64"}))
    vecs = gateway.embed(df["text"].tolist())
    assert rank(vecs[-1], df, vecs, "kn", True).iloc[0]["text"] == new["text"].iloc[-1]
    t.append(time.perf_counter())
    return {"pages": len(doc), "problems": len(new), "read": t[1] - t[0], "embed": t[2] - t[1], "index": t[3] - t[2], "total": t[3] - t[0]}


def without(texts: set[str], src: Path, dst: Path):
    """Copy the cache without some texts, so that they have to be sent again."""
    dst.mkdir()
    keys, vecs = json.loads((src / "keys.json").read_text()), np.load(src / "vectors.npy")
    drop = {gateway._key(t) for t in texts}
    keep = [i for i, k in enumerate(keys) if k not in drop]
    (dst / "keys.json").write_text(json.dumps([keys[i] for i in keep]))
    np.save(dst / "vectors.npy", vecs[keep])


def measure() -> dict:
    df = with_topics(pd.read_csv(DATA, dtype={"pair_id": "Int64"}))
    vecs, home = gateway.embed(df["text"].tolist()), gateway.CACHE_DIR
    own = pd.read_csv(ROOT / "data" / "own_words_eval.csv")
    queries = own[own["expect_match"] == "yes"]["query"].tolist()[:N_QUERIES]
    cached = gateway.embed(queries)
    book = next(b for b in find_books() if b.key == NEW_BOOK)
    is_new = (df["book"] == book.medium) & (df["class"] == book.cls) & (df["part"] == book.part)
    tmp = Path(tempfile.mkdtemp())
    try:
        use_cache(tmp / "empty")
        n, seconds = throughput(df["text"].drop_duplicates().sample(frac=1, random_state=0).tolist())
        use_cache(tmp / "queries")
        times = query_times(queries, df, vecs)
        same = float((gateway.embed(queries) * cached).sum(1).min())
        without(set(df.loc[is_new, "text"]), home, tmp / "book")
        use_cache(tmp / "book")
        added = add_book(book, tmp, df.loc[~is_new, ["id", "lang", "class", "book", "part", "pdf_page", "pair_id", "needs_figure", "text"]])
    finally:
        use_cache(home)
        shutil.rmtree(tmp)
    q = lambda c, p: float(np.percentile(times[c], p))
    size = lambda p: p.stat().st_size / 1e6
    return {"date": time.strftime("%Y-%m-%d"), "problems": len(df), "books": len(find_books()), "by_class": df.groupby(["class", "lang"]).size().unstack(fill_value=0).to_dict("index"),
            "batch": gateway.BATCH, "bulk_texts": n, "bulk_seconds": seconds,
            "latency": {c: {"median": q(c, 50), "p95": q(c, 95), "max": float(times[c].max())} for c in times}, "repeat_cosine": same,
            "index_mb": len(df) * gateway.DIM * 4 / 1e6, "csv_mb": size(DATA), "cache_mb": size(home / "vectors.npy") + size(home / "keys.json"),
            "cache_vectors": len(np.load(home / "vectors.npy", mmap_mode="r")), "new_book": str(book), "added": added}


def full_run() -> tuple[int, float] | None:
    """Throughput of the real indexing run, from the call log: the longest run of full batches."""
    if not gateway.LOG_FILE.exists():
        return None
    log = [json.loads(x) for x in gateway.LOG_FILE.read_text().splitlines()]
    best, cur = [], []
    for r in log:
        cur = cur + [r] if r["batch_size"] == gateway.BATCH and r["status"] == 200 else []
        best = max(best, cur, key=len)
    return (len(best), sum(r["latency_s"] for r in best)) if best else None


def by_book() -> str:
    """Pages, problems found and problems embedded for each textbook, and any book that was skipped."""
    books, df = pd.read_csv(ROOT / "eval" / "books.csv").fillna({"skipped": ""}), pd.read_csv(DATA)
    done = df[df["text"].map(gateway.is_cached)].groupby(["book", "class", "part"]).size()
    rows = [[b.book, b.pages, b.problems, done.get((b.medium, b[3], b.part), 0), b.skipped or "no"] for b in books.itertuples()]
    return md_table(["Book", "Pages", "Problems found", "Problems embedded", "Skipped"], rows)


def busy_spell() -> tuple[float, int] | None:
    """(slowest full batch in seconds, timeouts) over all calls in the log: the API is not always this fast."""
    if not gateway.LOG_FILE.exists():
        return None
    full = [r for r in map(json.loads, gateway.LOG_FILE.read_text().splitlines()) if r["batch_size"] == gateway.BATCH]
    return max(r["latency_s"] for r in full if r["status"] == 200), sum(r["status"] != 200 for r in full)


def report(m: dict) -> str:
    a, L = m["added"], m["latency"]
    rate = m["bulk_texts"] / m["bulk_seconds"]
    ms = lambda s: f"{s * 1000:.0f} ms" if s < 1 else f"{s:.2f} s"
    run = m.get("full_run")
    vec_mb = lambda n: n * gateway.DIM * 4 / 1e6
    lines = ["# Scaling and feasibility", f"Measured on {m['date']} on one computer, calling the API one batch at a time. Rerun with `SETU_ALLOW_API=1 python scale.py`.",
             md_table(["Measure", "Result"], [
                 ["Problems indexed", f"{m['problems']:,} from {m['books']} textbooks, Classes 5 to 10"],
                 ["Embedding throughput, batches of " + str(m["batch"]), f"{rate:.1f} texts/s ({m['bulk_texts']} texts in {m['bulk_seconds']:.1f} s)"],
                 *([["The same, over the longest run of full batches", f"{run[0] * m['batch'] / run[1]:.1f} texts/s ({run[0] * m['batch']:,} texts, API time only)"]] if run else []),
                 ["Typed question, median", ms(L["total"]["median"])], ["Typed question, p95", ms(L["total"]["p95"])],
                 ["Index size on disk", f"{m['index_mb']:.1f} MB of vectors and {m['csv_mb']:.1f} MB of text"],
                 ["Adding one new book, PDF to searchable", f"{a['total']:.1f} s ({a['pages']} pages, {a['problems']} problems)"]]),
             *([f"The API is not always this fast. In one busy spell on the evening of 16 December 2026, a batch of 64 took up to "
                f"{m['busy'][0]:.0f} s and {m['busy'][1]} calls timed out. Finished batches are saved and failed ones are retried, so no work was lost."] if m.get("busy") else []),
             "## Problems by class", md_table(["Class", "Kannada", "English"], [[c, v.get("kn", 0), v.get("en", 0)] for c, v in m["by_class"].items()]),
             "## Each book", by_book(),
             "## Query latency", f"{N_QUERIES} typed questions, sent one at a time: one API call each, then a search of both languages. With {N_QUERIES} "
             "questions, p95 is close to the slowest one, so read it as a rough figure.",
             md_table(["Step", "Median", "p95", "Slowest"], [[n, ms(L[k]["median"]), ms(L[k]["p95"]), ms(L[k]["max"])]
                                                            for n, k in (("API call", "api"), ("Search", "search"), ("Both", "total"))]),
             f"Sending the same question again gave practically the same vector (lowest cosine {m['repeat_cosine']:.5f}).",
             "## Adding a book", f"Measured with {m['new_book']}, taken out of the index and added again.",
             md_table(["Step", "Time"], [["Read the PDF and find the problems", f"{a['read']:.1f} s"], ["Embed them", f"{a['embed']:.1f} s"],
                                         ["Save, reload the index and search it", ms(a["index"])], ["**Total**", f"**{a['total']:.1f} s**"]]),
             "A book with the usual file name is picked up without any code change. Its problems are then searchable but have the topic "
             "\"Unsorted\" until a person lists its chapters in `books.py`. That step is not in the time above. A book in a new font needs a new "
             "conversion table; one such font already costs us some chapters of the Kannada-medium Class 5 books.",
             "## At 100,000 problems", "Nothing in this section is built or measured. It is worked out from the figures above.",
             md_table(["Part", f"Now ({m['problems']:,})", "At 100,000", "What would change"], [
                 ["Embedding everything once", f"{m['problems'] / rate / 60:.1f} min", f"{1e5 / rate / 3600:.1f} h", "Send several batches at once. Only new texts are ever sent."],
                 ["Vectors", f"{m['index_mb']:.0f} MB", f"{vec_mb(1e5):.0f} MB", "Half precision would halve it. Keep it out of git."],
                 ["Search", "Exact, in NumPy", "FAISS", "Start with an exact `IndexFlatIP`; move to `IndexHNSWFlat` or `IndexIVFFlat` if it is too slow, and check recall against the exact index."],
                 ["Saving the cache", "Rewrites the whole file after each batch", "Too slow: about 820 MB per batch", "Append to shards of about 10,000 vectors and write only the last one."],
                 ["Sharding", "None", "By language", "Each search is in one language, so it reads only that shard. Split further by class only if one shard gets too big."],
                 ["Problem list", "One CSV in memory", "SQLite or Parquet", "Load only the rows that are shown."]]),
             "The API call takes most of the waiting time for a typed question, and that does not grow with the number of problems. "
             "Browsing textbook problems makes no API call at all."]
    return "\n\n".join(lines) + "\n"


if __name__ == "__main__":
    saved = ROOT / "eval" / "scale.json"
    if gateway.api_allowed():
        saved.write_text(json.dumps(measure() | {"full_run": full_run(), "busy": busy_spell()}, indent=1))
    result = json.loads(saved.read_text())
    (ROOT / "scale.md").write_text(report(result))
    print((ROOT / "scale.md").read_text())
