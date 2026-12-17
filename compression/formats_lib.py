"""Shared set-up for the compression experiments: loads the cached vectors and labels and defines the formats tried. No API calls.
Imported by structure.py, tsne_maps.py, tsne_topics.py and run_length.py; run them from the repo root."""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path.cwd(); sys.path.insert(0, str(ROOT))
from embed import embed
from topics import with_topics

df = with_topics(pd.read_csv(ROOT / "data" / "problems.csv", dtype={"pair_id": "Int64"}))
V = np.asarray(embed(df["text"].tolist()), dtype=np.float32)          # cache only
lang, topic, meta = df["lang"].to_numpy(), df["topic"].to_numpy(), df["meta_class"].to_numpy()
pairs = df["pair_id"].fillna(-1).astype(int).to_numpy()
printed = (df["book"] == "bilingual").to_numpy()


def grid(E, M):
    """All non-negative values of a minifloat with E exponent and M mantissa bits (bias 2^(E-1)-1, subnormals, no inf/NaN)."""
    b = 2 ** (E - 1) - 1
    vals = [m / 2 ** M * 2.0 ** (1 - b) for m in range(2 ** M)]                       # exponent 0: zero and subnormals
    vals += [(1 + m / 2 ** M) * 2.0 ** (e - b) for e in range(1, 2 ** E) for m in range(2 ** M)]
    return np.unique(np.array(vals))


def minifloat(v, E, M, scaled=True, dec=None):
    g = grid(E, M)
    s = (np.abs(v).max(1, keepdims=True) / g[-1]) if scaled else 1.0            # per-vector scale: one fp32 per vector
    a = np.abs(v) / s
    i = np.clip(np.searchsorted(g, a), 1, len(g) - 1)
    q = np.where(a - g[i - 1] <= g[i] - a, g[i - 1], g[i]) * np.sign(v) * s
    return np.round(q, dec) if dec else q


def intq(v, bits):
    lv = 2 ** (bits - 1) - 1
    s = np.abs(v).max(1, keepdims=True) / lv
    return np.round(v / s) * s


FORMATS = {   # name: (bits per value, function)
    "fp32 (as received)": (32, lambda v: v),
    "fp16": (16, lambda v: v.astype(np.float16).astype(np.float32)),
    "round to 4 decimals only": (None, lambda v: np.round(v, 4)),
    "8-bit float E4M3, no scale": (8, lambda v: minifloat(v, 4, 3, scaled=False)),
    "8-bit float E4M3, scaled": (8, lambda v: minifloat(v, 4, 3)),
    "8-bit float E4M3, scaled, 4 decimals": (8, lambda v: minifloat(v, 4, 3, dec=4)),
    "8-bit integer": (8, lambda v: intq(v, 8)),
    "4-bit float E2M1, no scale": (4, lambda v: minifloat(v, 2, 1, scaled=False)),
    "4-bit float E2M1, scaled": (4, lambda v: minifloat(v, 2, 1)),
    "4-bit float E2M1, scaled, 4 decimals": (4, lambda v: minifloat(v, 2, 1, dec=4)),
    "4-bit float E3M0, scaled": (4, lambda v: minifloat(v, 3, 0)),
    "4-bit integer": (4, lambda v: intq(v, 4)),
    "1-bit sign only": (1, lambda v: np.sign(v)),
}


def unit(v):
    n = np.linalg.norm(v, axis=1, keepdims=True)
    return v / np.where(n == 0, 1, n)


