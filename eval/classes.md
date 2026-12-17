# Classes

The same t-SNE map as the topic map, coloured by class. See class_map.html.

| Class | Kannada problems | English problems |
| --- | --- | --- |
| Class 5 | 317 | 175 |
| Class 6 | 250 | 413 |
| Class 7 | 463 | 542 |
| Class 8 | 310 | 460 |
| Class 9 | 94 | 117 |
| Class 10 | 188 | 223 |

## Is the nearest problem from the same class?

Nearest neighbour by cosine similarity on the full vectors. A problem's own printed translation does not count.

| Test | Problems | Same class | By chance |
| --- | --- | --- | --- |
| Any problem → nearest of all problems | 3552 | 82% | 20% |
| English → nearest Kannada | 1930 | 74% | 19% |
| Kannada → nearest English | 1622 | 72% | 19% |

## Which class is the nearest English problem from?

Each row: the Kannada problems of one class, and the class of their nearest English problem.

| Kannada problems | Problems | Class 5 | Class 6 | Class 7 | Class 8 | Class 9 | Class 10 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Class 5 | 317 | 43% | 15% | 23% | 13% | 2% | 3% |
| Class 6 | 250 | 3% | 89% | 3% | 4% | 1% | 0% |
| Class 7 | 463 | 5% | 6% | 78% | 8% | 1% | 2% |
| Class 8 | 310 | 3% | 3% | 7% | 84% | 2% | 2% |
| Class 9 | 94 | 2% | 7% | 4% | 11% | 70% | 5% |
| Class 10 | 188 | 3% | 11% | 11% | 8% | 5% | 62% |
