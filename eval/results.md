# Evaluation

## Main result: English → Kannada

The app is for a Kannada-medium student reading an English problem. Given the English problem, how often does its Kannada version come first, or in the first three, among all Kannada problems?

| Known pairs | Method | Problems | Comes first | In the first three |
| --- | --- | --- | --- | --- |
| Bilingual books, Class 5 | numbers only (no model) | 175 | 66.9% | 73.7% |
| Bilingual books, Class 5 | character TF-IDF (no model) | 175 | 18.9% | 33.7% |
| Bilingual books, Class 5 | param2-embedding | 175 | 100.0% | 100.0% |
| Separate editions, Classes 6 to 10 | numbers only (no model) | 363 | 65.3% | 75.5% |
| Separate editions, Classes 6 to 10 | character TF-IDF (no model) | 363 | 28.9% | 40.5% |
| Separate editions, Classes 6 to 10 | param2-embedding | 363 | 99.4% | 100.0% |

Kannada → English, the app's second mode: param2-embedding puts the right problem first for 99.4% (bilingual books, class 5) and 98.3% (separate editions, classes 6 to 10).

Each query is the publisher's own text, so this does not measure questions in a student's own words: see own_words.md.


## Finding the same problem in the other language, all books

| direction | method | queries | candidates | top-1 | top-3 | MRR |
| --- | --- | --- | --- | --- | --- | --- |
| en→kn | numbers only (no model) | 175 | 1622 | 0.669 | 0.737 | 0.717 |
| en→kn | character TF-IDF (no model) | 175 | 1622 | 0.189 | 0.337 | 0.288 |
| en→kn | param2-embedding, raw | 175 | 1622 | 1.000 | 1.000 | 1.000 |
| kn→en | numbers only (no model) | 175 | 1930 | 0.657 | 0.726 | 0.707 |
| kn→en | character TF-IDF (no model) | 175 | 1930 | 0.406 | 0.566 | 0.514 |
| kn→en | param2-embedding, raw | 175 | 1930 | 0.994 | 1.000 | 0.997 |

Misses by param2-embedding:

- kn→en, raw: pair 10, right answer at rank 2

## Matching the English-medium and Kannada-medium editions, all books

| direction | method | queries | candidates | top-1 | top-3 | MRR |
| --- | --- | --- | --- | --- | --- | --- |
| en→kn | numbers only (no model) | 363 | 1622 | 0.653 | 0.755 | 0.726 |
| en→kn | character TF-IDF (no model) | 363 | 1622 | 0.289 | 0.405 | 0.372 |
| en→kn | param2-embedding, raw | 363 | 1622 | 0.994 | 1.000 | 0.997 |
| kn→en | numbers only (no model) | 363 | 1930 | 0.628 | 0.741 | 0.708 |
| kn→en | character TF-IDF (no model) | 363 | 1930 | 0.394 | 0.534 | 0.495 |
| kn→en | param2-embedding, raw | 363 | 1930 | 0.983 | 0.997 | 0.991 |

Misses by param2-embedding:

- en→kn, raw: pair 179, right answer at rank 2
- en→kn, raw: pair 397, right answer at rank 2
- kn→en, raw: pair 184, right answer at rank 2
- kn→en, raw: pair 196, right answer at rank 2
- kn→en, raw: pair 197, right answer at rank 2
- kn→en, raw: pair 245, right answer at rank 2
- kn→en, raw: pair 254, right answer at rank 2
- kn→en, raw: pair 397, right answer at rank 6

These pairs were chosen because their numbers agree, so the numbers-only method has an advantage here.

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
| Any problem → nearest of all problems | 3552 | 82% | 7% | 88% | 26% |
| English → nearest Kannada | 1930 | 75% | 7% | 85% | 26% |
| Class 5 Kannada → nearest English | 317 | 38% | 3% | 60% | 26% |
| Class 6 Kannada → nearest English | 250 | 90% | 8% | 94% | 26% |
| Classes 6–10 Kannada → nearest English | 1305 | 80% | 8% | 88% | 26% |

## K-means clusters (k=4) against the meta-classes

K-means ran on the cached vectors and saw no labels. Purity is the share of problems carrying their cluster's most common meta-class. The adjusted Rand index (ARI) is 0 for random grouping and 1 for a perfect match.

| Measure | Seed 0 | Mean of 10 seeds | Range | Shuffled labels |
| --- | --- | --- | --- | --- |
| Purity | 0.548 | 0.547 | 0.546–0.548 | 0.326 |
| ARI | 0.257 | 0.257 | 0.256–0.258 | 0.000 |

Problems per cluster (seed 0):

|  | Arithmetic | Algebra (patterns) | Geometry | Measurement and data | From Class 6 |
| --- | --- | --- | --- | --- | --- |
| Cluster 1 | 518 | 686 | 38 | 45 | 21% |
| Cluster 2 | 28 | 32 | 646 | 165 | 24% |
| Cluster 3 | 314 | 187 | 41 | 315 | 17% |
| Cluster 4 | 298 | 102 | 0 | 137 | 6% |
