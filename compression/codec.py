"""Smaller storage for param2-embedding vectors: fp16, 8-bit and 4-bit floats with one scale per vector, and 1-bit signs.

No model is involved: this only changes how the vectors in cache/ are stored. Each format turns an (n, 2048) float32
array into a dict of numpy arrays (what goes in the file) and back.

Minifloats: E exponent bits, M mantissa bits, bias 2^(E-1)-1, subnormals, no inf or NaN. The values are tiny (about
0.017), below the smallest non-zero 4-bit float (0.5), so each vector is first scaled so its largest value maps to the
format's largest one; the scale is kept as one float32 per vector. Without it every 4-bit vector would round to zero.
"""
import numpy as np


def grid(E: int, M: int) -> np.ndarray:
    """All non-negative values of the format, sorted. Its length is 2^(E+M)."""
    b = 2 ** (E - 1) - 1
    vals = [m / 2 ** M * 2.0 ** (1 - b) for m in range(2 ** M)]
    vals += [(1 + m / 2 ** M) * 2.0 ** (e - b) for e in range(1, 2 ** E) for m in range(2 ** M)]
    return np.array(vals)


def _mf_encode(v: np.ndarray, E: int, M: int):
    g = grid(E, M)
    scale = (np.abs(v).max(1, keepdims=True) / g[-1]).astype(np.float32)
    a = np.abs(v) / np.where(scale == 0, 1, scale)
    i = np.clip(np.searchsorted(g, a), 1, len(g) - 1)
    idx = np.where(a - g[i - 1] <= g[i] - a, i - 1, i)
    code = (idx | ((v < 0) << (E + M))).astype(np.uint8)           # top bit is the sign
    return code, scale[:, 0]


def _mf_decode(code: np.ndarray, scale: np.ndarray, E: int, M: int) -> np.ndarray:
    g = grid(E, M).astype(np.float32)
    mag = g[code & (2 ** (E + M) - 1)]
    return np.where(code >> (E + M), -mag, mag) * scale[:, None]


def encode(v: np.ndarray, fmt: str) -> dict:
    v = np.asarray(v, np.float32)
    if fmt == "fp32":
        return {"v": v}
    if fmt == "fp16":
        return {"v": v.astype(np.float16)}
    if fmt == "fp8":                                              # E4M3: 1 + 4 + 3 bits
        code, scale = _mf_encode(v, 4, 3)
        return {"code": code, "scale": scale}
    if fmt == "fp4":                                              # E2M1: 1 + 2 + 1 bits, two per byte
        code, scale = _mf_encode(v, 2, 1)
        return {"code": (code[:, 0::2] << 4) | code[:, 1::2], "scale": scale}
    if fmt == "bit1":                                             # sign only, eight per byte
        return {"bits": np.packbits(v > 0, axis=1)}
    raise ValueError(fmt)


def decode(d: dict, fmt: str) -> np.ndarray:
    if fmt in ("fp32", "fp16"):
        return d["v"].astype(np.float32)
    if fmt == "fp8":
        return _mf_decode(d["code"], d["scale"], 4, 3)
    if fmt == "fp4":
        c = d["code"]
        code = np.empty((len(c), c.shape[1] * 2), np.uint8)
        code[:, 0::2], code[:, 1::2] = c >> 4, c & 15
        return _mf_decode(code, d["scale"], 2, 1)
    if fmt == "bit1":
        return np.unpackbits(d["bits"], axis=1).astype(np.float32) * 2 - 1
    raise ValueError(fmt)


def nbytes(d: dict) -> int:
    return sum(a.nbytes for a in d.values())


FORMATS = {"fp32": "fp32, as received", "fp16": "fp16", "fp8": "8-bit float (E4M3) + scale",
           "fp4": "4-bit float (E2M1) + scale", "bit1": "1-bit sign"}
