"""Run-length coding of the 1-bit (sign) vectors. Lossless, so retrieval is unchanged; this only measures size.
Cached vectors only, no API calls."""
import runpy, zlib, lzma, heapq
from pathlib import Path
from collections import Counter
import numpy as np

HERE = Path(__file__).parent
q = runpy.run_path(str(HERE / "formats_lib.py"))
V = q["V"]
B = (V > 0).astype(np.uint8)                     # 3552 x 2048 bits; 1 = positive
N, D = B.shape
RAW = D                                          # 2048 bits = 256 bytes per vector


def runs(row):
    """Lengths of the runs in one bit row, plus its first bit."""
    edges = np.flatnonzero(np.diff(row)) + 1
    return row[0], np.diff(np.r_[0, edges, len(row)])


def gamma_bits(n):             # Elias gamma code length for n >= 1
    return 2 * int(np.floor(np.log2(n))) + 1


def rice_bits(n, k):           # Golomb-Rice, n >= 1 coded as n-1
    return ((n - 1) >> k) + 1 + k


def fixed_bits(n, k):          # k-bit lengths; a run longer than 2^k-1 is split by a zero-length run of the other symbol
    cap = 2 ** k - 1
    pieces = -(-n // cap)
    return k * (2 * pieces - 1)


def huffman_lengths(freq):
    h = [[f, i, {s: 0}] for i, (s, f) in enumerate(freq.items())]
    heapq.heapify(h)
    if len(h) == 1:
        return {s: 1 for s in freq}
    c = len(h)
    while len(h) > 1:
        a, b = heapq.heappop(h), heapq.heappop(h)
        heapq.heappush(h, [a[0] + b[0], c, {s: l + 1 for s, l in {**a[2], **b[2]}.items()}]); c += 1
    return h[0][2]


def report(title, bits):
    all_runs = [runs(r)[1] for r in bits]
    L = np.concatenate(all_runs)
    per = lambda f: np.mean([1 + sum(f(n) for n in r) for r in all_runs])   # +1 bit for the first symbol
    freq = Counter(L.tolist())
    hl = huffman_lengths(freq)
    p = np.array(list(freq.values())) / len(L)
    ent_runs = -(p * np.log2(p)).sum() * len(L) / len(bits)                   # ideal code for the run lengths
    pj = bits.mean(0).clip(1e-9, 1 - 1e-9)
    ent_bits = (-(pj * np.log2(pj) + (1 - pj) * np.log2(1 - pj))).sum()       # bound if each dimension coded on its own
    packed = [np.packbits(r).tobytes() for r in bits]
    res = {
        "runs per vector": len(L) / len(bits), "mean run": L.mean(), "longest run": int(L.max()),
        "RLE, fixed 2-bit lengths": per(lambda n: fixed_bits(n, 2)),
        "RLE, fixed 3-bit lengths": per(lambda n: fixed_bits(n, 3)),
        "RLE, fixed 4-bit lengths": per(lambda n: fixed_bits(n, 4)),
        "RLE, Elias gamma": per(gamma_bits),
        **{f"RLE, Golomb-Rice k={k}": per(lambda n, k=k: rice_bits(n, k)) for k in (0, 1, 2)},
        "RLE, Huffman (table shared by all)": 1 + sum(freq[s] * hl[s] for s in freq) / len(bits),
        "RLE, ideal entropy coder": 1 + ent_runs,
        "zlib, best (per vector)": np.mean([len(zlib.compress(b, 9)) * 8 for b in packed]),
        "lzma (per vector)": np.mean([len(lzma.compress(b, format=lzma.FORMAT_RAW,
                                                       filters=[{"id": lzma.FILTER_LZMA2, "preset": 9}])) * 8 for b in packed]),
        "bound: each dimension's own bias (no RLE)": ent_bits,
    }
    print(f"\n== {title}")
    print(f"   raw: {RAW} bits = {RAW // 8} bytes per vector")
    for k, v in res.items():
        if k in ("runs per vector", "mean run", "longest run"):
            print(f"   {k:42s} {v:8.1f}")
        else:
            print(f"   {k:42s} {v:8.0f} bits = {v / 8:6.1f} bytes   ({v / RAW:6.1%} of raw)")
    return res


print(f"{N} vectors, {D} dimensions. Share of 1s overall: {B.mean():.3f}")
pj = B.mean(0)
print(f"Per-dimension share of 1s: min {pj.min():.3f}, max {pj.max():.3f}; dims with share <0.2 or >0.8: {((pj < .2) | (pj > .8)).sum()}")

report("1. Signs as they are", B)
typical = (pj > 0.5).astype(np.uint8)                                # each dimension's usual sign
X = B ^ typical                                                      # 0 = usual sign, 1 = unusual
report("2. XOR with each dimension's usual sign", X)
order = np.argsort(np.minimum(pj, 1 - pj))                           # most predictable dimensions first
report("3. XOR, then most predictable dimensions first", X[:, order])
