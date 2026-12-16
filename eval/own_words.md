# Questions in a student's own words

38 maths questions and 6 that should not match. Topics were assigned by hand, not by the model. 0 of 44 questions are marked as reviewed.

## Searching all problems

|  | Top match on topic | Topic in top 3 | Topic by chance | Top match in meta-class | Meta-class by chance |
| --- | --- | --- | --- | --- | --- |
| param2-embedding | 20/38 (53%) | 31/38 (82%) | 5% | 23/38 (61%) | 27% |
|   English | 9/13 (69%) | 12/13 (92%) | 5% | 10/13 (77%) | 26% |
|   Kannada script | 6/13 (46%) | 10/13 (77%) | 5% | 8/13 (62%) | 26% |
|   Romanised or mixed | 5/12 (42%) | 9/12 (75%) | 5% | 5/12 (42%) | 27% |
| Character TF-IDF (no model) | 16/38 (42%) | 23/38 (61%) | 5% | 21/38 (55%) | 27% |

## Searching the other language, as in the app

Only questions whose topic exists in the language searched are scored (34 of 38). Left out: Data, Negative numbers.

|  | Top match on topic | Topic in top 3 | Topic by chance | Top match in meta-class | Meta-class by chance |
| --- | --- | --- | --- | --- | --- |
| param2-embedding | 19/34 (56%) | 26/34 (76%) | 8% | 24/34 (71%) | 29% |
|   English | 9/13 (69%) | 12/13 (92%) | 5% | 10/13 (77%) | 26% |
|   Kannada script | 6/11 (55%) | 7/11 (64%) | 9% | 9/11 (82%) | 31% |
|   Romanised or mixed | 4/10 (40%) | 7/10 (70%) | 10% | 5/10 (50%) | 33% |

## Can similarity tell maths questions from the rest?

The app's threshold of 0.60 was set before these questions were used.

| Search | Maths questions at or above it | Other questions at or above it | Median, maths | Median, other | Chance a maths question scores higher |
| --- | --- | --- | --- | --- | --- |
| All problems | 38/38 | 3/6 | 0.74 | 0.60 | 93% |
| As in the app | 37/38 | 2/6 | 0.68 | 0.53 | 87% |

## Every question (all problems)

| Question | Language | Expected topic | Top match's topic | Similarity | Result |
| --- | --- | --- | --- | --- | --- |
| q01 | English | Multiplying and dividing | Multiplying and dividing | 0.80 | right |
| q02 | Kannada script | Multiplying and dividing | Multiplying and dividing | 0.80 | right |
| q03 | Romanised or mixed | Multiplying and dividing | Expressions and equations | 0.74 | wrong |
| q04 | English | Adding and subtracting | Adding and subtracting | 0.74 | right |
| q05 | Kannada script | Adding and subtracting | Data | 0.78 | wrong |
| q06 | Romanised or mixed | Adding and subtracting | Expressions and equations | 0.72 | wrong |
| q07 | English | Factors, multiples, primes | Factors, multiples, primes | 0.71 | right |
| q08 | Kannada script | Factors, multiples, primes | Factors, multiples, primes | 0.80 | right |
| q09 | Romanised or mixed | Factors, multiples, primes | Expressions and equations | 0.76 | wrong |
| q10 | English | Numbers and patterns | Factors, multiples, primes | 0.73 | wrong |
| q11 | Kannada script | Numbers and patterns | Numbers and patterns | 0.80 | right |
| q12 | Romanised or mixed | Numbers and patterns | Numbers and patterns | 0.73 | right |
| q13 | English | Fractions | Fractions | 0.74 | right |
| q14 | Kannada script | Fractions | Multiplying and dividing | 0.79 | right area only |
| q15 | Romanised or mixed | Fractions | Fractions | 0.72 | right |
| q16 | English | Negative numbers | Negative numbers | 0.65 | right |
| q17 | Kannada script | Negative numbers | Numbers and patterns | 0.70 | wrong |
| q18 | Romanised or mixed | Negative numbers | Numbers and patterns | 0.82 | wrong |
| q19 | English | Length, weight, capacity | Length, weight, capacity | 0.68 | right |
| q20 | Kannada script | Length, weight, capacity | Length, weight, capacity | 0.82 | right |
| q21 | Romanised or mixed | Length, weight, capacity | Length, weight, capacity | 0.75 | right |
| q22 | English | Perimeter and area | Perimeter and area | 0.73 | right |
| q23 | Kannada script | Perimeter and area | Decimals | 0.85 | wrong |
| q24 | Romanised or mixed | Perimeter and area | Perimeter and area | 0.70 | right |
| q25 | English | Time | Decimals | 0.75 | wrong |
| q26 | Kannada script | Time | Data | 0.79 | right area only |
| q27 | Romanised or mixed | Time | Time | 0.82 | right |
| q28 | English | Data | Data | 0.78 | right |
| q29 | Kannada script | Data | Decimals | 0.70 | wrong |
| q30 | Romanised or mixed | Data | Powers, roots, real numbers | 0.66 | wrong |
| q31 | English | Angles and constructions | Triangles, quadrilaterals, circles | 0.74 | right area only |
| q32 | Kannada script | Angles and constructions | Angles and constructions | 0.82 | right |
| q33 | Romanised or mixed | Angles and constructions | Time | 0.69 | acceptable alternative |
| q34 | English | Shapes and symmetry | Shapes and symmetry | 0.70 | right |
| q35 | Kannada script | Shapes and symmetry | Shapes and symmetry | 0.77 | right |
| q36 | Romanised or mixed | Shapes and symmetry | Ratio and percentage | 0.77 | wrong |
| q37 | English | Maps | Data | 0.61 | wrong |
| q38 | Kannada script | Maps | Length, weight, capacity | 0.79 | acceptable alternative |
| n01 | English | no match | Data | 0.54 | rejected |
| n02 | Kannada script | no match | Proofs and modelling | 0.65 | wrongly accepted |
| n03 | English | no match | Expressions and equations | 0.73 | wrongly accepted |
| n04 | Kannada script | no match | Numbers and patterns | 0.58 | rejected |
| n05 | Romanised or mixed | no match | Adding and subtracting | 0.62 | wrongly accepted |
| n06 | English | no match | Maps | 0.52 | rejected |
