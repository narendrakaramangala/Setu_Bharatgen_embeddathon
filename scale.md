# Scaling and feasibility

Measured on 2026-12-16 on one computer, calling the API one batch at a time. Rerun with `SETU_ALLOW_API=1 python scale.py`.

| Measure | Result |
| --- | --- |
| Problems indexed | 1,797 from 14 textbooks, Classes 5 to 10 |
| Embedding throughput, batches of 64 | 15.4 texts/s (192 texts in 12.5 s) |
| The same, during the real indexing run | 16.8 texts/s (1,152 texts, API time only) |
| Typed question, median | 462 ms |
| Typed question, p95 | 607 ms |
| Index size on disk | 14.7 MB of vectors and 1.0 MB of text |
| Adding one new book, PDF to searchable | 6.7 s (136 pages, 93 problems) |

## Problems by class

| Class | Kannada | English |
| --- | --- | --- |
| 5 | 317 | 175 |
| 6 | 250 | 0 |
| 7 | 463 | 0 |
| 8 | 310 | 0 |
| 9 | 94 | 0 |
| 10 | 188 | 0 |

## Each book

| Book | Pages | Problems found | Problems embedded | Skipped |
| --- | --- | --- | --- | --- |
| Class 5 Part 1, bilingual | 168 | 160 | 160 | no |
| Class 5 Part 2, bilingual | 136 | 190 | 190 | no |
| Class 6 Part 1, Kannada medium | 140 | 138 | 138 | no |
| Class 6 Part 2, Kannada medium | 152 | 112 | 112 | no |
| Class 5 Part 1, Kannada medium | 160 | 55 | 55 | no |
| Class 5 Part 2, Kannada medium | 136 | 87 | 87 | no |
| Class 7 Part 1, Kannada medium | 240 | 245 | 245 | no |
| Class 7 Part 2, Kannada medium | 216 | 218 | 218 | no |
| Class 8 Part 1, Kannada medium | 208 | 141 | 141 | no |
| Class 8 Part 2, Kannada medium | 208 | 169 | 169 | no |
| Class 9 Part 1, Kannada medium | 128 | 45 | 45 | no |
| Class 9 Part 2, Kannada medium | 112 | 49 | 49 | no |
| Class 10 Part 1, Kannada medium | 168 | 95 | 95 | no |
| Class 10 Part 2, Kannada medium | 136 | 93 | 93 | no |

## Query latency

20 typed questions, sent one at a time: one API call each, then a search of both languages. With 20 questions, p95 is close to the slowest one, so read it as a rough figure.

| Step | Median | p95 | Slowest |
| --- | --- | --- | --- |
| API call | 453 ms | 600 ms | 730 ms |
| Search | 7 ms | 10 ms | 11 ms |
| Both | 462 ms | 607 ms | 738 ms |

Sending the same question again gave practically the same vector (lowest cosine 0.99997).

## Adding a book

Measured with Class 10 Part 2, Kannada medium, taken out of the index and added again.

| Step | Time |
| --- | --- |
| Read the PDF and find the problems | 1.5 s |
| Embed them | 5.1 s |
| Save, reload the index and search it | 47 ms |
| **Total** | **6.7 s** |

A book with the usual file name is picked up without any code change. Its problems are then searchable but have the topic "Unsorted" until a person lists its chapters in `books.py`. That step is not in the time above. A book in a new font needs a new conversion table; one such font already costs us some chapters of the Kannada-medium Class 5 books.

## At 100,000 problems

Nothing in this section is built or measured. It is worked out from the figures above.

| Part | Now (1,797) | At 100,000 | What would change |
| --- | --- | --- | --- |
| Embedding everything once | 1.9 min | 1.8 h | Send several batches at once. Only new texts are ever sent. |
| Vectors | 15 MB | 819 MB | Half precision would halve it. Keep it out of git. |
| Search | Exact, in NumPy | FAISS | Start with an exact `IndexFlatIP`; move to `IndexHNSWFlat` or `IndexIVFFlat` if it is too slow, and check recall against the exact index. |
| Saving the cache | Rewrites the whole file after each batch | Too slow: about 820 MB per batch | Append to shards of about 10,000 vectors and write only the last one. |
| Sharding | None | By language | Each search is in one language, so it reads only that shard. Split further by class only if one shard gets too big. |
| Problem list | One CSV in memory | SQLite or Parquet | Load only the rows that are shown. |

The API call takes most of the waiting time for a typed question, and that does not grow with the number of problems. Browsing textbook problems makes no API call at all.
