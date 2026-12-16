# Topics

A topic is the textbook chapter a problem is printed in, grouped across the two classes. Topics are grouped into four meta-classes. Both are assigned by hand from the chapters, not by the model.

| Topic | Meta-class | Class 5 pairs | Class 6 problems (Kannada) | Chapters |
| --- | --- | --- | --- | --- |
| Multiplying and dividing | Arithmetic | 52 | 0 | The Dairy Farm (Class 5); Coconut Farm (Class 5) |
| Factors, multiples, primes | Arithmetic | 20 | 55 | Animal Jumps (Class 5); Prime Time (Class 6) |
| Length, weight, capacity | Measurement and data | 43 | 0 | Far and Near (Class 5); Weight and Capacity (Class 5) |
| Numbers and patterns | Algebra (patterns) | 14 | 42 | We the Travellers I (Class 5); Patterns in Mathematics (Class 6); Number Play (Class 6) |
| Angles and constructions | Geometry | 2 | 40 | Angles as Turns (Class 5); Lines and Angles (Class 6); Playing with Constructions (Class 6) |
| Adding and subtracting | Arithmetic | 18 | 0 | We the Travellers II (Class 5) |
| Shapes and symmetry | Geometry | 9 | 18 | Shapes and Patterns (Class 5); Symmetry (Class 6) |
| Perimeter and area | Measurement and data | 3 | 29 | Grandmother's Quilt (Class 5); Perimeter and Area (Class 6) |
| Negative numbers | Arithmetic | 0 | 27 | The Other Side of Zero (Class 6) |
| Fractions | Arithmetic | 2 | 19 | Fractions (Class 5); Fractions (Class 6) |
| Time | Measurement and data | 10 | 0 | Racing Seconds (Class 5) |
| Data | Measurement and data | 0 | 20 | Data Handling and Presentation (Class 6) |
| Maps | Geometry | 2 | 0 | Maps and Locations (Class 5) |

## Do the embeddings group by topic?

For each problem we look at its nearest neighbour by cosine similarity. Its own printed translation does not count.

| Test | Problems | Nearest has the same topic | By chance |
| --- | --- | --- | --- |
| Any problem → nearest of all problems | 600 | 70% | 11% |
| English → nearest Kannada | 175 | 60% | 10% |
| Class 5 Kannada → nearest English | 175 | 65% | 18% |
| Class 6 Kannada → nearest Class 5 English (different book) | 203 | 29% | 6% |

## Class 6 problems, by topic

| Topic | Class 6 problems | Nearest Class 5 English problem has the same topic |
| --- | --- | --- |
| Shapes and symmetry | 18 | 78% |
| Perimeter and area | 29 | 45% |
| Numbers and patterns | 42 | 40% |
| Factors, multiples, primes | 55 | 25% |
| Angles and constructions | 40 | 0% |
| Fractions | 19 | 0% |

t-SNE settings: cosine distance, perplexity 30, seed 0. Trustworthiness (10 neighbours): 0.94.
