# Checking the rule-based solvers

The solvers in `solver.py` are fixed rules, with no model. The answers in `data/solver_key.csv` were worked out from the problem texts by Claude: for Class 5 and the own-words questions before the solvers were written, for Class 6 after the first run. 0 of 405 have been reviewed by a person.

A solver should stay silent when the text has no single answer. The last column counts the times it did not.

## Class 5, both languages (the rules were written with these in view)

| Case | Problems | With an answer | Solver answered | Right | Answered when there is no answer |
| --- | --- | --- | --- | --- | --- |
| UNSOLVABLE | 4 | 0 | 0 | - | 0 of 4 |
| ARITH_BASIC | 140 | 72 | 60 (83%) | 60 of 60 | 0 of 68 |
| FRACTIONS | 4 | 0 | 0 | - | 0 of 4 |
| FACTORS | 40 | 16 | 10 (62%) | 10 of 10 | 0 of 24 |
| PATTERNS | 28 | 8 | 0 (0%) | - | 0 of 20 |
| UNITS | 86 | 68 | 62 (91%) | 62 of 62 | 0 of 18 |
| PERIM_AREA | 6 | 4 | 4 (100%) | 4 of 4 | 0 of 2 |
| TIME | 20 | 16 | 14 (88%) | 14 of 14 | 0 of 4 |
| ANGLES | 4 | 4 | 4 (100%) | 4 of 4 | 0 of 0 |
| SHAPES | 18 | 6 | 0 (0%) | - | 0 of 12 |
| **All** | 350 | 194 | 154 (79%) | 154 of 154 | 0 of 156 |

By language:

| Language | Problems | With an answer | Solver answered | Right | Answered when there is no answer |
| --- | --- | --- | --- | --- | --- |
| English | 175 | 97 | 77 (79%) | 77 of 77 | 0 of 78 |
| Kannada | 175 | 97 | 77 (79%) | 77 of 77 | 0 of 78 |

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

## Questions in a student's own words, routed by param2-embedding

A question goes to a solver if at least 3 of its 5 nearest textbook problems share a topic. Of the 38 maths questions, 27 got the right case, 5 were left without a solver, and 6 went to the wrong one. Of the 6 other questions, 3 were sent to a solver. The rules read English and Kannada script, not romanised Kannada.

| Case | Problems | With an answer | Solver answered | Right | Answered when there is no answer |
| --- | --- | --- | --- | --- | --- |
| UNSOLVABLE | 12 | 6 | 0 (0%) | - | 0 of 6 |
| ARITH_BASIC | 7 | 6 | 4 (67%) | 4 of 4 | 0 of 1 |
| FRACTIONS | 2 | 2 | 2 (100%) | 2 of 2 | 0 of 0 |
| FACTORS | 4 | 4 | 2 (50%) | 2 of 2 | 0 of 0 |
| NEGATIVE | 2 | 2 | 2 (100%) | 2 of 2 | 0 of 0 |
| PATTERNS | 3 | 1 | 1 (100%) | 1 of 1 | 0 of 2 |
| UNITS | 4 | 3 | 1 (33%) | 1 of 1 | 0 of 1 |
| PERIM_AREA | 4 | 2 | 2 (100%) | 2 of 2 | 0 of 2 |
| TIME | 1 | 1 | 0 (0%) | - | 0 of 0 |
| ANGLES | 1 | 1 | 1 (100%) | 1 of 1 | 0 of 0 |
| SHAPES | 4 | 2 | 2 (100%) | 2 of 2 | 0 of 2 |
| **All** | 44 | 30 | 17 (57%) | 17 of 17 | 0 of 14 |

Wrong answers:

None.

## Cross-check with `data/answers.jsonl`

**Not run: `data/answers.jsonl` does not exist.** Add it and run this script again.
