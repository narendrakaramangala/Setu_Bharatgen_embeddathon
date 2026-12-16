"""The ONLY gateway to the model. Every call to param2-embedding goes through embed().

- Batches of 32, retries on 429/5xx/timeouts (exponential backoff with jitter, at most 3 tries).
- Offline by default: new text is only sent when SETU_ALLOW_API=1 is set. Cached text always works.
- Hard budget of CALL_BUDGET requests in total, retries included, counted from the log. A job that does not fit
  in what is left is refused before anything is sent.
- Persistent disk cache keyed by the sha256 of the exact input string (cache/vectors.npy + cache/keys.json),
  so a text is never sent twice and everything already embedded works offline.
- Every API call is logged to logs/api_calls.jsonl (time, batch size, latency, status). The key is never logged.
"""
import hashlib
import json
import os
import random
import time
from pathlib import Path

import numpy as np
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
URL = "https://api-3cf4b59f.bharatgen.com/v1/embeddings"
MODEL = "param2-embedding"
DIM = 2048
BATCH = 32
MAX_TRIES = 3
CALL_BUDGET = 100
TIMEOUT = 60
CACHE_DIR = ROOT / "cache"
LOG_FILE = ROOT / "logs" / "api_calls.jsonl"

_cache = None  # {"keys": list[str], "index": dict[str, int], "vecs": np.ndarray}


def _key(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _normalise(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=np.float32)
    n = np.linalg.norm(v, axis=1, keepdims=True)
    return v / np.maximum(n, 1e-12)


def _load_cache():
    global _cache
    if _cache is not None:
        return _cache
    keys, vecs = [], np.zeros((0, DIM), np.float32)
    kf, vf = CACHE_DIR / "keys.json", CACHE_DIR / "vectors.npy"
    if kf.exists() and vf.exists():
        keys = json.loads(kf.read_text())
        vecs = np.load(vf)
        n = min(len(keys), len(vecs))  # tolerate a half-finished write
        keys, vecs = keys[:n], vecs[:n]
    _cache = {"keys": keys, "index": {k: i for i, k in enumerate(keys)}, "vecs": vecs}
    return _cache


def _append_cache(new_keys, new_vecs):
    """Append and write atomically (temp file + os.replace). Vectors are written before keys,
    so after a crash keys.json never points past the end of vectors.npy."""
    c = _load_cache()
    c["vecs"] = np.vstack([c["vecs"], new_vecs.astype(np.float32)])
    for k in new_keys:
        c["index"][k] = len(c["keys"])
        c["keys"].append(k)
    CACHE_DIR.mkdir(exist_ok=True)
    tmp_v = CACHE_DIR / "vectors.tmp.npy"
    np.save(tmp_v, c["vecs"])
    os.replace(tmp_v, CACHE_DIR / "vectors.npy")
    tmp_k = CACHE_DIR / "keys.tmp.json"
    tmp_k.write_text(json.dumps(c["keys"]))
    os.replace(tmp_k, CACHE_DIR / "keys.json")


def _log(batch_size, latency, status, attempt):
    LOG_FILE.parent.mkdir(exist_ok=True)
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "model": MODEL, "batch_size": batch_size,
           "latency_s": round(latency, 3), "status": status, "attempt": attempt}
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(rec) + "\n")


def api_allowed() -> bool:
    return os.environ.get("SETU_ALLOW_API") == "1"


def calls_left() -> int:
    used = len(LOG_FILE.read_text().splitlines()) if LOG_FILE.exists() else 0
    return max(0, CALL_BUDGET - used)


def _call_api(batch: list[str], max_tries: int | None = None) -> np.ndarray:
    max_tries = max_tries or MAX_TRIES
    load_dotenv(ROOT / ".env")
    key = os.environ.get("PARAM_API_KEY", "").strip().strip('"').strip("'")
    if not key:
        raise RuntimeError("PARAM_API_KEY missing in .env, and these texts are not cached.")
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    for attempt in range(1, max_tries + 1):
        if calls_left() == 0:
            raise RuntimeError(f"API call budget of {CALL_BUDGET} is used up.")
        t0 = time.time()
        try:
            r = requests.post(URL, headers=headers, json={"model": MODEL, "input": batch}, timeout=TIMEOUT)
            status = r.status_code
        except (requests.Timeout, requests.ConnectionError) as e:
            r, status = None, type(e).__name__
        _log(len(batch), time.time() - t0, status, attempt)
        if r is not None and status == 200:
            data = sorted(r.json()["data"], key=lambda d: d["index"])
            vecs = np.array([d["embedding"] for d in data], dtype=np.float32)
            assert vecs.shape == (len(batch), DIM), vecs.shape
            return vecs
        retryable = r is None or status == 429 or status >= 500
        if not retryable or attempt == max_tries:
            raise RuntimeError(f"Embedding API failed: status={status} after {attempt} tries")
        time.sleep(min(30, 2 ** attempt) * (0.5 + random.random()))


def embed(texts: list[str], single_call: bool = False) -> np.ndarray:
    """Return an (n, 2048) float32, L2-normalised array for texts. Uncached texts go to param2-embedding.
    With single_call they all go in one request that is never retried."""
    c = _load_cache()
    missing = list(dict.fromkeys(t for t in texts if _key(t) not in c["index"]))
    if missing and not api_allowed():
        raise RuntimeError(f"{len(missing)} texts are not cached and API calls are off (set SETU_ALLOW_API=1).")
    size = max(1, len(missing)) if single_call else BATCH
    need = -(-len(missing) // size)
    if need > calls_left():
        raise RuntimeError(f"{len(missing)} uncached texts need {need} API calls, but only {calls_left()} are left.")
    for i in range(0, len(missing), size):
        batch = missing[i:i + size]
        vecs = _normalise(_call_api(batch, 1 if single_call else None))
        _append_cache([_key(t) for t in batch], vecs)
    if not texts:
        return np.zeros((0, DIM), np.float32)
    return _normalise(c["vecs"][[c["index"][_key(t)] for t in texts]])


def is_cached(text: str) -> bool:
    return _key(text) in _load_cache()["index"]
