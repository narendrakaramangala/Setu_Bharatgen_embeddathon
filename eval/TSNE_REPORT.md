# Setu: t-SNE and topic results

How `param2-embedding` arranges 3,552 maths word problems from 24 Karnataka and NCERT textbooks (Classes 5 to 10,
1,622 in Kannada and 1,930 in English). Every number here comes from the cached vectors: making this report needed no API calls.

The interactive version of the map, with a tooltip for every dot, is [topic_map.html](topic_map.html). The numbers are in
[topics.md](topics.md) and [results.md](results.md). The images below are screenshots of that page.

![The t-SNE map in motion: all problems by area of maths, then each of the 23 topics in turn, then the map by class and each class from 5 to 10](img/tsne_carousel.gif)

*The map in motion (31 frames, about 45 seconds a loop): all problems by area of maths, each topic in turn, then the
same map by class, and each class in turn. Drawn from the same t-SNE positions as `topic_map.html`.*

## In short

- **Translations land on the same spot.** A Kannada problem and its printed English translation sit almost on top of
  each other on the map. That is why the main task works: given an English problem, its Kannada version comes first
  for **100%** of 175 bilingual pairs and **99.4%** of 363 pairs from separate editions.
- **The map is organised by maths, not by language.** Kannada dots and English rings mix inside each area instead of
  forming two separate halves.
- **Topics form clusters.** A problem's nearest neighbour has the same topic **82%** of the time, against **7%** by
  chance, and the same area of maths **88%** of the time, against 26%. Neither the topics nor the areas were shown to the model.
- **Language barely matters.** Two problems in the same language are only 0.005 more similar than two in different
  languages; k-means clusters show no agreement with language (section 6).
- **Problems also group by class.** For a Class 6 Kannada problem, the nearest English problem is from Class 6 89% of
  the time (section 5).
- **Geometry separates best; arithmetic topics overlap the most.** Arithmetic topics such as decimals, fractions and adding share a lot of their wording.

## 1. The whole map, coloured by area of maths

![t-SNE map of all 3,552 problems, coloured by area of maths](img/tsne_all_problems_by_area.png)

Each dot is one textbook problem. **Filled dots are Kannada, rings are English.** Colours are the four areas of maths
(meta-classes), assigned by hand from the chapters:

| Area | Topics |
| --- | --- |
| Arithmetic (blue) | Adding and subtracting, Multiplying and dividing, Fractions, Decimals, Negative numbers, Factors/multiples/primes, Ratio and percentage, Powers/roots/real numbers |
| Algebra and patterns (orange) | Numbers and patterns, Expressions and equations, Proofs and modelling |
| Geometry (green) | Angles and constructions, Triangles/quadrilaterals/circles, Shapes and symmetry, Coordinate geometry, Trigonometry, Maps |
| Measurement and data (purple) | Length/weight/capacity, Perimeter and area, Surface area and volume, Data, Time, Probability |

What the map shows:

- **A ring around a dot** is a problem and its printed translation, placed at almost the same point. The map has
  very few lines (a thin grey line joins a pair that lands far apart), which matches the 99–100% retrieval result.
- **Geometry** (green) forms its own large region on the right, with separate islands for trigonometry and coordinate geometry.
- **Measurement and data** (purple) splits into tight islands: probability, data, time, and surface area and volume.
- **Arithmetic and algebra** (blue and orange) share the upper-left half. Number stories, expressions and patterns use much of the same wording,
  so this is where the topics overlap most.

t-SNE settings: cosine distance, perplexity 30, PCA initialisation, seed 0. Trustworthiness with 10 neighbours is
**0.95** (1.0 would mean every point's local neighbourhood is kept exactly), so the neighbourhoods on the map are faithful.
As with any t-SNE map, which dots are neighbours is meaningful. The axes, the distance between far-apart groups and the size of a group are not.

## 2. One panel per topic

The same map 23 times, each with one topic in its area's colour and everything else in grey. A tight cluster means
the model keeps that topic together, in both languages.

![Topic panels 1 to 8](img/tsne_topic_panels_1.png)

![Topic panels 9 to 16](img/tsne_topic_panels_2.png)

![Topic panels 17 to 23](img/tsne_topic_panels_3.png)

- **Very tight:** Probability, Time, Surface area and volume, Perimeter and area, Data, Triangles/quadrilaterals/circles,
  Angles and constructions, Length/weight/capacity, Shapes and symmetry.
- **Two clusters:** Trigonometry. The large lower cluster is the "Applications of Trigonometry" chapter (heights and
  distances, 40 problems); the small one on the right is mostly "Introduction to Trigonometry" (12 problems).
- **One main cluster plus scattered problems:** Factors/multiples/primes, Negative numbers, Multiplying and dividing.
- **Spread out:** Numbers and patterns, Expressions and equations, Decimals, Ratio and percentage, Powers and roots,
  Adding and subtracting. These chapters contain many kinds of problems, and their stories (money, shopping, measuring)
  look like those of neighbouring topics.
- **In every panel the rings sit on the dots:** a topic's English problems land where its Kannada problems are.

## 3. Does the nearest problem have the same topic?

This is measured on the full 2048-dimensional vectors, not on the map. For each problem we take its nearest neighbour by
cosine similarity, not counting its own printed translation.

| Test | Problems | Same topic | By chance | Same area | By chance |
| --- | --- | --- | --- | --- | --- |
| Any problem → nearest of all problems | 3,552 | **82%** | 7% | **88%** | 26% |
| English → nearest Kannada | 1,930 | **75%** | 7% | **85%** | 26% |
| Class 5 Kannada → nearest English | 317 | 38% | 3% | 60% | 26% |
| Class 6 Kannada → nearest English | 250 | **90%** | 8% | **94%** | 26% |
| Classes 6–10 Kannada → nearest English | 1,305 | **80%** | 8% | **88%** | 26% |

Class 6 is the class Setu is built for, and it scores highest: 90%. Class 5 is lowest. Its chapters are short stories about
money, lengths and quantities that appear under several topics, and the English books have few problems on Class 5 topics
(for example 18 on adding and subtracting). So the nearest English problem is often a similar story filed under a
neighbouring topic, and only the area agrees (60%).

### Classes 6 to 10, topic by topic

Kannada problems from Classes 6 to 10, and how often their nearest English problem has the same topic:

| Topic | Kannada problems | Same topic |
| --- | --- | --- |
| Probability | 23 | 96% |
| Angles and constructions | 93 | 92% |
| Numbers and patterns | 204 | 89% |
| Negative numbers | 65 | 86% |
| Shapes and symmetry | 28 | 86% |
| Coordinate geometry | 25 | 84% |
| Data | 102 | 83% |
| Perimeter and area | 59 | 83% |
| Ratio and percentage | 105 | 83% |
| Surface area and volume | 31 | 81% |
| Factors, multiples, primes | 81 | 80% |
| Triangles, quadrilaterals, circles | 121 | 78% |
| Expressions and equations | 189 | 74% |
| Fractions | 28 | 71% |
| Trigonometry | 28 | 71% |
| Powers, roots, real numbers | 33 | 70% |
| Decimals | 74 | 55% |
| Proofs and modelling | 16 | 38% |

## 4. Clusters found without labels (k-means, k = 4)

K-means ran on the vectors with four clusters and never saw a label. We then checked how well the clusters line up with the four areas.

| Measure | Seed 0 | Mean of 10 seeds | Range | Shuffled labels |
| --- | --- | --- | --- | --- |
| Purity | 0.548 | 0.547 | 0.546–0.548 | 0.326 |
| Adjusted Rand index | 0.257 | 0.257 | 0.256–0.258 | 0.000 |

| Cluster (seed 0) | Arithmetic | Algebra (patterns) | Geometry | Measurement and data |
| --- | --- | --- | --- | --- |
| 1 | 518 | **686** | 38 | 45 |
| 2 | 28 | 32 | **646** | 165 |
| 3 | 314 | 187 | 41 | **315** |
| 4 | **298** | 102 | 0 | 137 |

Without labels, the model finds a clean geometry cluster (cluster 2), but arithmetic, algebra and measurement are
partly mixed. The clusters are well above the shuffled baseline but far from a perfect match: the vectors follow the
kind of problem more than the chapter it was printed in. This matches the map, where geometry has its own region and
the other three areas share space.

## 5. The same map, by class (5 to 10)

The same t-SNE layout as above, coloured by class instead of topic: darker blue is a higher class. The full map
mostly shows that classes mix in every region. Neighbouring shades are hard to tell apart there, so the panels below are the view to read.

![t-SNE map coloured by class](img/tsne_all_problems_by_class.png)

![One panel per class](img/tsne_class_panels.png)

- **Class 5** (light blue) sits mostly in the lower left, among the short arithmetic and measurement stories.
- **Class 6**, the class Setu is for, spreads over all four areas in small tight groups: one per chapter.
- **Classes 7 and 8** are the largest and cover most of the map.
- **Classes 9 and 10** form a few very tight islands, such as trigonometry, probability, surface area and arithmetic
  progressions. These are topics that appear only in the higher classes.

### Is the nearest problem from the same class?

Measured on the full vectors, not counting a problem's own printed translation.

| Test | Problems | Same class | By chance |
| --- | --- | --- | --- |
| Any problem → nearest of all problems | 3,552 | **82%** | 20% |
| English → nearest Kannada | 1,930 | **74%** | 19% |
| Kannada → nearest English | 1,622 | **72%** | 19% |

For the Kannada problems of each class, the class their nearest English problem comes from:

| Kannada problems | Problems | Class 5 | Class 6 | Class 7 | Class 8 | Class 9 | Class 10 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Class 5 | 317 | **43%** | 15% | 23% | 13% | 2% | 3% |
| Class 6 | 250 | 3% | **89%** | 3% | 4% | 1% | 0% |
| Class 7 | 463 | 5% | 6% | **78%** | 8% | 1% | 2% |
| Class 8 | 310 | 3% | 3% | 7% | **84%** | 2% | 2% |
| Class 9 | 94 | 2% | 7% | 4% | 11% | **70%** | 5% |
| Class 10 | 188 | 3% | 11% | 11% | 8% | 5% | **62%** |

For a Class 6 student, 89% of the nearest English problems are also from Class 6, so the "similar problem" the app
offers is usually at the right level. Class 5 is the exception: the English books have only 175 Class 5 problems, all from the
bilingual book, so many Class 5 Kannada problems find their nearest English problem in Classes 6 to 8. This is why
the app keeps a level guard and shows the class with every result.

Two cautions. Each class has its own chapters, so part of this grouping is the topic grouping again. And an English
problem whose Kannada twin was not matched as a pair (for example, because its numbers differ) still counts as a
neighbour, which raises the same-class score a little.

## 6. Language against meaning

Does the model group problems by language, or by what they mean? If it grouped by language, the map would split into
a Kannada half and an English half. It does not: both languages cover the whole map, and every English ring sits on
or next to a Kannada dot.

![t-SNE map coloured by language](img/tsne_all_problems_by_language.png)

![Each language alone](img/tsne_language_panels.png)

**Mean cosine similarity** between pairs of problems:

| Pairs of problems | Same language | Across languages |
| --- | --- | --- |
| Translation pairs | – | **0.894** |
| Same topic | 0.537 | 0.531 |
| Different topic | 0.478 | 0.474 |

Being in the same language adds only **0.004–0.006** to the similarity. Being on the same topic adds about 0.06, and
being a translation of the same problem adds about 0.36. Meaning outweighs language by a wide margin.

**Neighbours**

| Test | Result | By chance |
| --- | --- | --- |
| Nearest neighbour in the same language (own translation not counted) | 63% | 50% |
| Of the 10 nearest, share in the same language (own translation not counted) | 67% | 50% |
| Nearest neighbour in the same language (translations allowed) | 44% | 50% |
| Paired problems (1,076): nearest of all 3,551 others is the problem’s own translation | **85%** | – |

There is a mild pull towards the same language once a problem’s translation is taken away (63% against 50%). With
translations allowed, the nearest problem is more often in the other language than in the same one.

**Clusters and a linear probe**

| Clustering | Agreement with language (ARI) | Agreement with area of maths (ARI) |
| --- | --- | --- |
| K-means, k = 2 | −0.002 | 0.245 |
| K-means, k = 4 | 0.003 | 0.257 |

Unsupervised clusters ignore language completely and follow the area of maths. Yet a logistic regression can tell the
language from a vector 98.4% of the time, and the Kannada and English centres have a cosine of 0.983. So language is
recorded in the vectors, but in a small direction that does not decide which problems are neighbours. That is what
cross-lingual retrieval needs, and why English → Kannada matching reaches 99–100%.

## 7. Caveats

- **Topics and areas were assigned by hand from the chapters.** They are reasonable, but another teacher might group
  some chapters differently (for example, ratio under arithmetic).
- **Some entries from Classes 6 to 10 are not word problems.** Some are discussion questions, worked examples or explanations, which spread some topics out.
- **The map depends on its settings.** Another seed or perplexity gives a different-looking map with the same
  neighbourhoods. Rerunning on another computer changed trustworthiness and the k-means figures by at most 0.01.
- **The nearest-topic scores measure grouping, not translation.** Retrieval of the same problem across languages is
  the main result in [results.md](results.md), at 99.4–100%.

## Reproduce

```
.venv/bin/python topics.py      # eval/topics.md and eval/topic_map.html, from cached vectors
.venv/bin/python evaluate.py    # eval/results.md, including the k-means table
.venv/bin/python class_map.py   # eval/classes.md and eval/class_map.html, the map by class (run topics.py first)
.venv/bin/python language_map.py  # eval/languages.md and eval/language_map.html, language against meaning
```

The images were taken from `eval/topic_map.html`, `eval/class_map.html` and `eval/language_map.html` in a headless browser, at 1.5× resolution in light mode.
