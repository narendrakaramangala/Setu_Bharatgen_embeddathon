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
