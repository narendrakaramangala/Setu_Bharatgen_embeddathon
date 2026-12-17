"""How far can param2-embedding vectors be compressed? Experiment on the cached vectors only (no API calls).
Run from the repo root: .venv/bin/python compression/structure.py"""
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


twin = (pairs[:, None] == pairs[None, :]) & (pairs[:, None] >= 0)
np.fill_diagonal(twin, False)
S0 = V @ V.T; np.fill_diagonal(S0, -np.inf)
nn10_0 = np.argsort(-S0, 1)[:, :10]


def top1(S, src, dst, asked):
    q = np.flatnonzero((lang == src) & asked & (pairs >= 0)); c = np.flatnonzero(lang == dst)
    s = S[np.ix_(q, c)]
    tgt = np.array([np.flatnonzero(pairs[c] == pairs[i])[0] for i in q])
    right = s[np.arange(len(q)), tgt][:, None]
    return ((s >= right - 1e-9).sum(1) == 1).mean()      # ties count as misses


rows = []
for name, (bits, f) in FORMATS.items():
    Q = unit(f(V.copy()).astype(np.float32))
    zero = (np.linalg.norm(f(V.copy()), axis=1) == 0).sum()
    S = Q @ Q.T; np.fill_diagonal(S, -np.inf)
    iu = np.triu_indices(len(V), 1)
    err = np.abs(S[iu] - S0[iu])
    nn10 = np.argsort(-S, 1)[:, :10]
    overlap = np.mean([len(set(a) & set(b)) / 10 for a, b in zip(nn10, nn10_0)])
    no_twin = np.where(twin, -np.inf, S)
    near, near_any = no_twin.argmax(1), S.argmax(1)
    paired = pairs >= 0
    distinct = len(np.unique(f(V[:200].copy())))
    rows.append({"format": name, "bits/value": bits, "KB/vector": None if bits is None else bits * 2048 / 8 / 1024,
                 "distinct values (200 vecs)": distinct, "all-zero vectors": int(zero),
                 "en→kn bilingual": top1(S, "en", "kn", printed), "en→kn editions": top1(S, "en", "kn", ~printed),
                 "kn→en bilingual": top1(S, "kn", "en", printed), "kn→en editions": top1(S, "kn", "en", ~printed),
                 "10-NN same as fp32": overlap, "cosine error mean": err.mean(), "cosine error max": err.max(),
                 "NN same topic": (topic[near] == topic).mean(), "NN same meta": (meta[near] == meta).mean(),
                 "NN is own translation": twin[np.flatnonzero(paired), near_any[paired]].mean(),
                 "NN same language (no twin)": (lang[near] == lang).mean()})
    print(f"{name:40s} done", flush=True)

out = pd.DataFrame(rows)
out.to_csv(Path(__file__).with_name("structure.csv"), index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(out.round(4).to_string(index=False))
