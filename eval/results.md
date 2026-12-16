# Evaluation: finding the same problem in the other language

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

## Misses by param2-embedding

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
| Any problem → nearest of all problems | 600 | 70% | 11% | 80% | 33% |
| English → nearest Kannada | 175 | 60% | 10% | 77% | 34% |
| Class 5 Kannada → nearest English | 175 | 65% | 18% | 74% | 39% |
| Class 6 Kannada → nearest Class 5 English (different book) | 203 | 29% | 6% | 66% | 28% |

## K-means clusters (k=4) against the meta-classes

K-means ran on the cached vectors and saw no labels. Purity is the share of problems carrying their cluster's most common meta-class. The adjusted Rand index (ARI) is 0 for random grouping and 1 for a perfect match.

| Measure | Seed 0 | Mean of 10 seeds | Range | Shuffled labels |
| --- | --- | --- | --- | --- |
| Purity | 0.592 | 0.595 | 0.592–0.597 | 0.475 |
| ARI | 0.211 | 0.215 | 0.211–0.219 | 0.000 |

Problems per cluster (seed 0):

|  | Arithmetic | Algebra (patterns) | Geometry | Measurement and data | From Class 6 |
| --- | --- | --- | --- | --- | --- |
| Cluster 1 | 67 | 20 | 10 | 60 | 31% |
| Cluster 2 | 76 | 3 | 0 | 71 | 7% |
| Cluster 3 | 4 | 6 | 74 | 30 | 75% |
| Cluster 4 | 138 | 41 | 0 | 0 | 58% |
