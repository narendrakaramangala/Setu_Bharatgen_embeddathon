# Smaller vectors: does retrieval still work?

Every vector in cache/ (4,874) was stored in each format, written to a file, read back and decoded; the evaluations were then rerun on the decoded vectors only. No API calls. Ties count as misses.

## The other language, known pairs (as in eval/results.md)

Right problem first, out of all 1,622 Kannada (or 1,930 English) problems.

| Format | Per vector | Whole cache | En → Kn, bilingual (175) | En → Kn, editions (363) | Kn → En, bilingual (175) | Kn → En, editions (363) |
| --- | --- | --- | --- | --- | --- | --- |
| fp32, as received | 8,192 B | 39.9 MB | 100.0% | 99.4% | 99.4% | 98.3% |
| fp16 | 4,096 B | 20.0 MB | 100.0% | 99.4% | 99.4% | 98.3% |
| 8-bit float (E4M3) + scale | 2,052 B | 10.0 MB | 100.0% | 99.4% | 99.4% | 98.3% |
| 4-bit float (E2M1) + scale | 1,028 B | 5.0 MB | 100.0% | 99.2% | 99.4% | 98.1% |
| 1-bit sign | 256 B | 1.2 MB | 100.0% | 99.4% | 99.4% | 98.3% |

## Questions in a student's own words (as in eval/own_words.md)

38 maths questions and 6 that should not match. Threshold 0.60 as in the app.

| Format | Top match on topic | Topic in top 3 | As in the app, on topic | Maths questions passing the threshold | Other questions rejected | Maths scores higher than other |
| --- | --- | --- | --- | --- | --- | --- |
| fp32, as received | 50% | 76% | 42% | 38/38 | 3/6 | 92% |
| fp16 | 50% | 76% | 42% | 38/38 | 3/6 | 92% |
| 8-bit float (E4M3) + scale | 50% | 79% | 42% | 38/38 | 3/6 | 92% |
| 4-bit float (E2M1) + scale | 50% | 82% | 42% | 38/38 | 3/6 | 92% |
| 1-bit sign | 58% | 87% | 47% | 6/38 | 6/6 | 94% |

Per vector counts the stored arrays only; the whole-cache size is the .npz file (a few hundred bytes of header).
