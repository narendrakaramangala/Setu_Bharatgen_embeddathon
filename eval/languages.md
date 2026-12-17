# Languages

Do the vectors group by language or by meaning? 1,622 Kannada and 1,930 English problems, cached vectors, cosine similarity. See language_map.html for the map.

## Neighbours

| Test | Result | By chance |
| --- | --- | --- |
| Nearest neighbour is in the same language (own translation not counted) | 63% | 50% |
| Of the 10 nearest, share in the same language (own translation not counted) | 67% | 50% |
| Nearest neighbour is in the same language (translations allowed) | 44% | 50% |
| Paired problems (1,076): nearest neighbour is the problem's own translation | 85% | – |

## Mean cosine similarity

| Pairs of problems | Same language | Across languages |
| --- | --- | --- |
| Translation pairs | – | 0.894 |
| Same topic | 0.537 | 0.531 |
| Different topic | 0.478 | 0.474 |

## Clusters found without labels

Adjusted Rand index: 0 is no agreement, 1 is a perfect match.

| Clustering | Agreement with language | Agreement with area of maths |
| --- | --- | --- |
| K-means, k = 2 | -0.002 | 0.245 |
| K-means, k = 4 | 0.003 | 0.257 |

A logistic regression tells the language from the vector 98.4% of the time (5-fold cross-validation), and the cosine between the Kannada and English centres is 0.983. Language is stored in the vectors, but in a small direction that does not decide which problems are neighbours.
