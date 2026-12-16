# Evaluation

## Finding the same problem in the other language, all books

| direction | method | queries | candidates | top-1 | top-3 | MRR |
| --- | --- | --- | --- | --- | --- | --- |
| en→kn | numbers only (no model) | 175 | 1622 | 0.669 | 0.737 | 0.717 |
| en→kn | character TF-IDF (no model) | 175 | 1622 | 0.189 | 0.337 | 0.288 |
| en→kn | param2-embedding, raw | 175 | 1622 | 1.000 | 1.000 | 1.000 |
| kn→en | numbers only (no model) | 175 | 175 | 0.749 | 0.817 | 0.817 |
| kn→en | character TF-IDF (no model) | 175 | 175 | 0.600 | 0.783 | 0.709 |
| kn→en | param2-embedding, raw | 175 | 175 | 0.994 | 1.000 | 0.997 |

Misses by param2-embedding:

- kn→en, raw: pair 10, right answer at rank 2

## The three number modes, first four books

| direction | method | queries | candidates | top-1 | top-3 | MRR |
| --- | --- | --- | --- | --- | --- | --- |
| en→kn | numbers only (no model) | 175 | 425 | 0.697 | 0.794 | 0.766 |
| en→kn | character TF-IDF (no model) | 175 | 425 | 0.406 | 0.554 | 0.514 |
| en→kn | param2-embedding, raw | 175 | 425 | 1.000 | 1.000 | 1.000 |
| en→kn | param2-embedding, words | 175 | 425 | 0.989 | 1.000 | 0.993 |
| en→kn | param2-embedding, mask | 175 | 425 | 0.949 | 1.000 | 0.973 |
| kn→en | numbers only (no model) | 175 | 175 | 0.749 | 0.817 | 0.817 |
| kn→en | character TF-IDF (no model) | 175 | 175 | 0.600 | 0.783 | 0.709 |
| kn→en | param2-embedding, raw | 175 | 175 | 0.994 | 1.000 | 0.997 |
| kn→en | param2-embedding, words | 175 | 175 | 1.000 | 1.000 | 1.000 |
| kn→en | param2-embedding, mask | 175 | 175 | 0.943 | 0.994 | 0.967 |

Misses by param2-embedding:

- en→kn, words: pair 126, right answer at rank 3
- en→kn, words: pair 169, right answer at rank 2
- en→kn, mask: pair 17, right answer at rank 2
- en→kn, mask: pair 29, right answer at rank 2
- en→kn, mask: pair 30, right answer at rank 2
- en→kn, mask: pair 158, right answer at rank 2
- en→kn, mask: pair 164, right answer at rank 2
- en→kn, mask: pair 165, right answer at rank 2
- en→kn, mask: pair 166, right answer at rank 3
- en→kn, mask: pair 167, right answer at rank 2
- en→kn, mask: pair 168, right answer at rank 2
- kn→en, raw: pair 10, right answer at rank 2
- kn→en, mask: pair 10, right answer at rank 4
- kn→en, mask: pair 17, right answer at rank 2
- kn→en, mask: pair 18, right answer at rank 2
- kn→en, mask: pair 29, right answer at rank 2
- kn→en, mask: pair 30, right answer at rank 2
- kn→en, mask: pair 164, right answer at rank 2
- kn→en, mask: pair 165, right answer at rank 2
- kn→en, mask: pair 166, right answer at rank 3
- kn→en, mask: pair 167, right answer at rank 3
- kn→en, mask: pair 168, right answer at rank 3

## Nearest problem: same topic, same meta-class

Labels are assigned by hand from the textbook chapters, not by the model. A problem's own printed translation does not count as its nearest. Chance is worked out separately for each test and label.

| Test | Problems | Same topic | By chance | Same meta-class | By chance |
| --- | --- | --- | --- | --- | --- |
| Any problem → nearest of all problems | 1797 | 65% | 7% | 77% | 27% |
| English → nearest Kannada | 175 | 52% | 5% | 71% | 28% |
| Class 5 Kannada → nearest English | 317 | 56% | 17% | 72% | 40% |
| Class 6 Kannada → nearest English (Class 5) | 203 | 29% | 6% | 66% | 28% |
| Classes 6–10 Kannada → nearest English (Class 5) | 493 | 27% | 6% | 50% | 21% |

## K-means clusters (k=4) against the meta-classes

K-means ran on the cached vectors and saw no labels. Purity is the share of problems carrying their cluster's most common meta-class. The adjusted Rand index (ARI) is 0 for random grouping and 1 for a perfect match.

| Measure | Seed 0 | Mean of 10 seeds | Range | Shuffled labels |
| --- | --- | --- | --- | --- |
| Purity | 0.525 | 0.524 | 0.523–0.525 | 0.363 |
| ARI | 0.213 | 0.213 | 0.210–0.215 | 0.000 |

Problems per cluster (seed 0):

|  | Arithmetic | Algebra (patterns) | Geometry | Measurement and data | From Class 6 |
| --- | --- | --- | --- | --- | --- |
| Cluster 1 | 183 | 87 | 25 | 159 | 13% |
| Cluster 2 | 17 | 16 | 285 | 80 | 18% |
| Cluster 3 | 181 | 44 | 0 | 111 | 3% |
| Cluster 4 | 272 | 294 | 19 | 24 | 18% |
