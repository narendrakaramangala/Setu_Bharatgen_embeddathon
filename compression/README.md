# Compressing the vectors

An experiment on the `compressed-cache` branch, made after the Embeddathon submission (main is unchanged). It asks how
few bits each of param2-embedding's 2048 numbers needs before matching across Kannada and English breaks. No model
other than param2-embedding is used, and no API calls are made: everything works on the vectors already in `cache/`.

**Result: 4 bits per number (an eighth of the size) keeps every result; even 1 bit (a 32nd) keeps the matching.**
Full tables: [RESULTS.md](RESULTS.md).

| Format | Per problem | Whole cache (4,874 vectors) | English → Kannada first (bilingual / editions) | Own-words questions, top match on topic |
| --- | --- | --- | --- | --- |
| fp32, as received | 8 KB | 39.9 MB | 100% / 99.4% | 50% |
| fp16 | 4 KB | 20.0 MB | 100% / 99.4% | 50% |
| 8-bit float + scale | 2 KB | 10.0 MB | 100% / 99.4% | 50% |
| **4-bit float + scale** | **1 KB** | **5.0 MB** | **100% / 99.2%** | **50%** |
| 1-bit sign | 0.25 KB | 1.2 MB | 100% / 99.4% | 58% |

## How the formats work

- **4-bit float (E2M1):** 1 sign bit, 2 exponent bits, 1 mantissa bit, so each number is one of ±{0, 0.5, 1, 1.5, 2, 3,
  4, 6}. The numbers are tiny (about 0.017), smaller than the smallest non-zero value, so each vector is first scaled so
  its largest number becomes 6. That scale is kept as one extra float per vector. **Without it every vector rounds to
  zero and matching drops to 0%.** Rounding to 4 decimal places on top adds nothing.
- **8-bit float (E4M3):** the same idea with 4 exponent and 3 mantissa bits.
- **1-bit:** only the sign of each number. Similarity can then be computed with XOR and a bit count.

## What changes, and what does not

- **Matching across languages:** unchanged at every size (one problem out of 363 at 4 bits).
- **Topics and language:** the nearest problem is on the same topic 82% of the time in every format; 85% of paired
  problems still have their own translation as nearest neighbour; Kannada and English stay mixed on the map
  ([structure.csv](structure.csv), [topics.csv](topics.csv)).
- **t-SNE maps:** the 4-bit map has the same layout as the fp32 one (trustworthiness 0.96 against 0.95).

![t-SNE at three sizes](img/tsne_by_format.png)

Each topic at three sizes: [1](img/tsne_topics_1.png), [2](img/tsne_topics_2.png), [3](img/tsne_topics_3.png).

- **The app's threshold must be reset for 1 bit.** Similarities between sign vectors are smaller, so the app's 0.60
  cut-off passes only 6 of 38 maths questions. The ordering is still right (a maths question outscores an unrelated one
  94% of the time), so a new threshold would fix it. Up to 4 bits the threshold works unchanged.
- **Own-words results rest on 38 questions;** a difference of one question is 3 points, so the 1-bit gain is noise.

## Run-length coding the 1-bit vectors

It does not help: the signs are half positive and half negative, the average run is 2 bits, and most run-length codes
make the 256 bytes larger. Flipping each bit against its dimension's usual sign and putting the most predictable
dimensions first brings the best code (Huffman over run lengths) to 220 bytes, 14% smaller. A code using each
dimension's bias could at best reach 191 bytes. Not worth losing the XOR-and-count search. Details:
[run_length.txt](run_length.txt).

## Files

| File | What it does |
| --- | --- |
| `codec.py` | encodes and decodes each format (tested in `tests/test_compression.py`) |
| `accuracy.py` | writes each format to `cache_<format>.npz`, reads it back, reruns both evaluations, writes RESULTS.md |
| `cache_fp4.npz`, `cache_bit1.npz` | the whole cache at 4 bits (5.0 MB) and 1 bit (1.2 MB), in the order of `cache/keys.json` |
| `structure.py`, `tsne_maps.py`, `tsne_topics.py`, `run_length.py` | the structure, map and run-length experiments |

```
.venv/bin/python -m compression.accuracy     # RESULTS.md
.venv/bin/python compression/structure.py   # structure.csv
.venv/bin/python compression/tsne_topics.py # topics.csv and img/tsne_topics_*.png
```
