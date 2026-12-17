# Checking the rule-based solvers

The solvers in `solver.py` are fixed rules, with no model. The answers in `data/solver_key.csv` were worked out from the problem texts by Claude: for Class 5 and the own-words questions before the solvers were written, for Class 6 after the first run. 0 of 405 have been reviewed by a person.

A solver should stay silent when the text has no single answer. The last column counts the times it did not.

## Class 5 bilingual books, both languages (the rules were written with these in view)

| Case | Problems | With an answer | Solver answered | Right | Answered when there is no answer |
| --- | --- | --- | --- | --- | --- |
| UNSOLVABLE | 4 | 0 | 0 | - | 0 of 4 |
| ARITH_BASIC | 140 | 72 | 59 (82%) | 59 of 59 | 0 of 68 |
| FRACTIONS | 4 | 0 | 0 | - | 0 of 4 |
| FACTORS | 40 | 16 | 10 (62%) | 10 of 10 | 0 of 24 |
| PATTERNS | 28 | 8 | 0 (0%) | - | 0 of 20 |
| UNITS | 86 | 68 | 62 (91%) | 62 of 62 | 0 of 18 |
| PERIM_AREA | 6 | 4 | 4 (100%) | 4 of 4 | 0 of 2 |
| TIME | 20 | 16 | 14 (88%) | 14 of 14 | 0 of 4 |
| ANGLES | 4 | 4 | 4 (100%) | 4 of 4 | 0 of 0 |
| SHAPES | 18 | 6 | 0 (0%) | - | 0 of 12 |
| **All** | 350 | 194 | 153 (79%) | 153 of 153 | 0 of 156 |

By language:

| Language | Problems | With an answer | Solver answered | Right | Answered when there is no answer |
| --- | --- | --- | --- | --- | --- |
| English | 175 | 97 | 77 (79%) | 77 of 77 | 0 of 78 |
| Kannada | 175 | 97 | 76 (78%) | 76 of 76 | 0 of 78 |

Wrong answers:

None.

## Class 6 (not looked at until the rules were frozen)

On the first run the solvers answered 8 of 250 problems and got **3 of 8 right**. This is the fairest estimate here of how they do on new text, though it is a small sample. Many Class 6 entries are discussions, not problems.

| Problem | Solver | Right answer |
| --- | --- | --- |
| 355 | 9 | none: a discussion |
| 448 | 70 | 360 |
| 449 | 10 | 2520 |
| 454 | a list of primes | none: a history passage |
| 505 | 12 m | 12 m |
| 514 | 20 m | 20 m |
| 582 | 3 | 1 |
| 592 | -8 | -8 |

The rules were then corrected. They now answer 6 and get 6 right, but those problems are no longer unseen.

On 17 December 2026 the rules were run on the books added later. Of 46 answers, Claude judged 37 right and 9 wrong. The rules were then tightened to refuse those, so there is no unseen score for the rules as they are now.

## Questions in a student's own words, routed by param2-embedding

A question goes to a solver if at least 3 of its 5 nearest textbook problems share a topic. Of the 38 maths questions, 23 got the right case, 14 were left without a solver, and 1 went to the wrong one. Of the 6 other questions, 1 were sent to a solver. The rules read English and Kannada script, not romanised Kannada.

| Case | Problems | With an answer | Solver answered | Right | Answered when there is no answer |
| --- | --- | --- | --- | --- | --- |
| UNSOLVABLE | 24 | 13 | 0 (0%) | - | 0 of 11 |
| ARITH_BASIC | 2 | 2 | 2 (100%) | 2 of 2 | 0 of 0 |
| FRACTIONS | 1 | 1 | 1 (100%) | 1 of 1 | 0 of 0 |
| FACTORS | 3 | 3 | 2 (67%) | 2 of 2 | 0 of 0 |
| PATTERNS | 4 | 2 | 1 (50%) | 1 of 1 | 0 of 2 |
| UNITS | 3 | 3 | 1 (33%) | 1 of 1 | 0 of 0 |
| PERIM_AREA | 2 | 2 | 2 (100%) | 2 of 2 | 0 of 0 |
| TIME | 1 | 1 | 0 (0%) | - | 0 of 0 |
| ANGLES | 2 | 1 | 1 (100%) | 1 of 1 | 0 of 1 |
| SHAPES | 2 | 2 | 2 (100%) | 2 of 2 | 0 of 0 |
| **All** | 44 | 30 | 12 (40%) | 12 of 12 | 0 of 14 |

Wrong answers:

None.

## Cross-check with `data/answers.jsonl`

**Not run: `data/answers.jsonl` does not exist.** Add it and run this script again.
