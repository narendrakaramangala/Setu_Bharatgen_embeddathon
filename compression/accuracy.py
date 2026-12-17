"""Does retrieval still work when the cache is stored in fewer bits? No API calls: every vector comes from cache/.

For each format the whole cache is encoded, written to compression/cache_<fmt>.npz, read back from that file and decoded,
and the evaluations are rerun on the decoded vectors only:
  1. English -> Kannada and Kannada -> English, the known pairs (same test as evaluate.py)
  2. questions in a student's own words (same test as own_words.py)
Writes compression/RESULTS.md. Run: .venv/bin/python -m compression.accuracy
"""
import json, os
from pathlib import Path

import numpy as np
import pandas as pd

import embed as E
from compression.codec import FORMATS, decode, encode, nbytes
from evaluate import ranks
from own_words import load_questions, score
from app import SAME_TOPIC_MIN
from topics import md_table, with_topics

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "compression"


def load_compressed(fmt: str):
    """Encode cache/vectors.npy, write it, read it back, decode. Returns the decoded vectors and the file size."""
    vecs = np.load(ROOT / "cache" / "vectors.npy")
    path = HERE / f"cache_{fmt}.npz"
    np.savez(path, **encode(vecs, fmt))
    with np.load(path) as f:
        d = {k: f[k] for k in f.files}
    return decode(d, fmt), path.stat().st_size, nbytes(d) / len(vecs)


def use(vecs: np.ndarray):
    """Point embed() at the decoded vectors (cache only; any uncached text raises, as API calls stay off)."""
    keys = json.loads((ROOT / "cache" / "keys.json").read_text())
    E._cache = {"keys": keys, "index": {k: i for i, k in enumerate(keys)}, "vecs": vecs}


def pairs_scores(df):
    vec = E.embed(df["text"].tolist())
    printed = (df["book"] == "bilingual").to_numpy()
    out = {}
    for name, asked in (("bilingual", printed), ("editions", ~printed & df["pair_id"].notna().to_numpy())):
        for src, dst in (("en", "kn"), ("kn", "en")):
            q = np.flatnonzero((df["lang"] == src).to_numpy() & asked & df["pair_id"].notna().to_numpy())
            c = np.flatnonzero((df["lang"] == dst).to_numpy())
            where = {p: i for i, p in enumerate(df["pair_id"].to_numpy()[c]) if pd.notna(p)}
            target = np.array([where[p] for p in df["pair_id"].to_numpy()[q]])
            r = ranks(vec[q] @ vec[c].T, target)
            out[f"{src}→{dst} {name}"] = ((r == 1).mean(), (r <= 3).mean(), len(q))
    return out


def own_words_scores(df, q):
    vec = E.embed(df["text"].tolist())
    sim = E.embed(q["query"].tolist()) @ vec.T
    yes = (q["expect_match"] == "yes").to_numpy()
    full = score(sim, q, df, np.ones(sim.shape, bool))
    target = np.where(q["lang"] == "en", "kn", "en")
    app = score(sim, q, df, target[:, None] == df["lang"].to_numpy())
    covered = app[yes & app["covered"].to_numpy()]
    p, n = full.loc[yes, "score"].to_numpy(), full.loc[~yes, "score"].to_numpy()
    return {"top1": full[yes]["top1"].mean(), "top3": full[yes]["top3"].mean(), "app": covered["top1"].mean(),
            "auc": (p[:, None] > n).mean(), "n": int(yes.sum()), "ncov": len(covered),
            "pass": f"{(p >= SAME_TOPIC_MIN).sum()}/{len(p)}", "reject": f"{(n < SAME_TOPIC_MIN).sum()}/{len(n)}"}


def main():
    os.environ.pop("SETU_ALLOW_API", None)
    df = with_topics(pd.read_csv(ROOT / "data" / "problems.csv", dtype={"pair_id": "Int64"}))
    q = load_questions()
    calls = sum(1 for _ in open(ROOT / "logs" / "api_calls.jsonl"))
    rows, own = [], []
    for fmt, label in FORMATS.items():
        vecs, size, per = load_compressed(fmt)
        use(vecs)
        ps, ow = pairs_scores(df), own_words_scores(df, q)
        pct = lambda k: f"{ps[k][0]:.1%}"
        rows.append([label, f"{per:,.0f} B", f"{size / 1e6:.1f} MB", pct("en→kn bilingual"), pct("en→kn editions"),
                     pct("kn→en bilingual"), pct("kn→en editions")])
        own.append([label, f"{ow['top1']:.0%}", f"{ow['top3']:.0%}", f"{ow['app']:.0%}", ow["pass"], ow["reject"], f"{ow['auc']:.0%}"])
        print(label, "done", flush=True)
    E._cache = None
    assert sum(1 for _ in open(ROOT / "logs" / "api_calls.jsonl")) == calls, "an API call was made"
    n_vec = len(np.load(ROOT / "cache" / "vectors.npy", mmap_mode="r"))
    text = "\n\n".join([
        "# Smaller vectors: does retrieval still work?",
        f"Every vector in cache/ ({n_vec:,}) was stored in each format, written to a file, read back and decoded; the "
        "evaluations were then rerun on the decoded vectors only. No API calls. Ties count as misses.",
        "## The other language, known pairs (as in eval/results.md)",
        "Right problem first, out of all 1,622 Kannada (or 1,930 English) problems.",
        md_table(["Format", "Per vector", "Whole cache", "En → Kn, bilingual (175)", "En → Kn, editions (363)",
                  "Kn → En, bilingual (175)", "Kn → En, editions (363)"], rows),
        "## Questions in a student's own words (as in eval/own_words.md)",
        f"{own and own_words_n(q)} maths questions and {int((q['expect_match'] != 'yes').sum())} that should not match. "
        f"Threshold {SAME_TOPIC_MIN:.2f} as in the app.",
        md_table(["Format", "Top match on topic", "Topic in top 3", "As in the app, on topic",
                  "Maths questions passing the threshold", "Other questions rejected", "Maths scores higher than other"], own),
        "Per vector counts the stored arrays only; the whole-cache size is the .npz file (a few hundred bytes of header)."]) + "\n"
    (HERE / "RESULTS.md").write_text(text)
    print(text)


def own_words_n(q):
    return int((q["expect_match"] == "yes").sum())


if __name__ == "__main__":
    main()
