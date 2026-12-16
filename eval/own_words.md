# Questions in a student's own words

38 maths questions and 6 that should not match. Topics were assigned by hand, not by the model. 0 of 44 questions are marked as reviewed.

## Searching all problems

|  | Top match on topic | Topic in top 3 | Topic by chance | Top match in meta-class | Meta-class by chance |
| --- | --- | --- | --- | --- | --- |
| param2-embedding | 22/38 (58%) | 29/38 (76%) | 8% | 27/38 (71%) | 31% |
|   English | 9/13 (69%) | 11/13 (85%) | 8% | 10/13 (77%) | 31% |
|   Kannada script | 8/13 (62%) | 10/13 (77%) | 8% | 10/13 (77%) | 31% |
|   Romanised or mixed | 5/12 (42%) | 8/12 (67%) | 8% | 7/12 (58%) | 32% |
| Character TF-IDF (no model) | 15/38 (39%) | 23/38 (61%) | 8% | 20/38 (53%) | 31% |

## Searching the other language, as in the app

Only questions whose topic exists in the language searched are scored (34 of 38). Left out: Data, Negative numbers.

|  | Top match on topic | Topic in top 3 | Topic by chance | Top match in meta-class | Meta-class by chance |
| --- | --- | --- | --- | --- | --- |
| param2-embedding | 19/34 (56%) | 25/34 (74%) | 9% | 24/34 (71%) | 31% |
|   English | 9/13 (69%) | 11/13 (85%) | 8% | 10/13 (77%) | 30% |
|   Kannada script | 6/11 (55%) | 7/11 (64%) | 9% | 9/11 (82%) | 31% |
|   Romanised or mixed | 4/10 (40%) | 7/10 (70%) | 10% | 5/10 (50%) | 33% |

## Can similarity tell maths questions from the rest?

The app's threshold of 0.60 was set before these questions were used.

| Search | Maths questions at or above it | Other questions at or above it | Median, maths | Median, other | Chance a maths question scores higher |
| --- | --- | --- | --- | --- | --- |
| All problems | 38/38 | 2/6 | 0.72 | 0.55 | 96% |
| As in the app | 37/38 | 2/6 | 0.68 | 0.51 | 91% |

## Every question (all problems)

| Question | Language | Expected topic | Top match's topic | Similarity | Result |
| --- | --- | --- | --- | --- | --- |
| q01 | English | Multiplying and dividing | Multiplying and dividing | 0.80 | right |
| q02 | Kannada script | Multiplying and dividing | Multiplying and dividing | 0.80 | right |
| q03 | Romanised or mixed | Multiplying and dividing | Multiplying and dividing | 0.67 | right |
| q04 | English | Adding and subtracting | Multiplying and dividing | 0.72 | right area only |
| q05 | Kannada script | Adding and subtracting | Data | 0.78 | wrong |
| q06 | Romanised or mixed | Adding and subtracting | Negative numbers | 0.71 | right area only |
| q07 | English | Factors, multiples, primes | Factors, multiples, primes | 0.71 | right |
| q08 | Kannada script | Factors, multiples, primes | Factors, multiples, primes | 0.80 | right |
| q09 | Romanised or mixed | Factors, multiples, primes | Factors, multiples, primes | 0.73 | right |
| q10 | English | Numbers and patterns | Factors, multiples, primes | 0.73 | wrong |
| q11 | Kannada script | Numbers and patterns | Factors, multiples, primes | 0.78 | wrong |
| q12 | Romanised or mixed | Numbers and patterns | Numbers and patterns | 0.73 | right |
| q13 | English | Fractions | Fractions | 0.74 | right |
| q14 | Kannada script | Fractions | Fractions | 0.77 | right |
| q15 | Romanised or mixed | Fractions | Adding and subtracting | 0.69 | right area only |
| q16 | English | Negative numbers | Negative numbers | 0.65 | right |
| q17 | Kannada script | Negative numbers | Negative numbers | 0.67 | right |
| q18 | Romanised or mixed | Negative numbers | Negative numbers | 0.76 | right |
| q19 | English | Length, weight, capacity | Length, weight, capacity | 0.65 | right |
| q20 | Kannada script | Length, weight, capacity | Length, weight, capacity | 0.80 | right |
| q21 | Romanised or mixed | Length, weight, capacity | Multiplying and dividing | 0.63 | wrong |
| q22 | English | Perimeter and area | Perimeter and area | 0.73 | right |
| q23 | Kannada script | Perimeter and area | Perimeter and area | 0.80 | right |
| q24 | Romanised or mixed | Perimeter and area | Perimeter and area | 0.70 | right |
| q25 | English | Time | Numbers and patterns | 0.69 | wrong |
| q26 | Kannada script | Time | Time | 0.74 | right |
| q27 | Romanised or mixed | Time | Angles and constructions | 0.70 | wrong |
| q28 | English | Data | Numbers and patterns | 0.69 | wrong |
| q29 | Kannada script | Data | Length, weight, capacity | 0.66 | right area only |
| q30 | Romanised or mixed | Data | Numbers and patterns | 0.66 | wrong |
| q31 | English | Angles and constructions | Angles and constructions | 0.72 | right |
| q32 | Kannada script | Angles and constructions | Shapes and symmetry | 0.75 | right area only |
| q33 | Romanised or mixed | Angles and constructions | Factors, multiples, primes | 0.66 | wrong |
| q34 | English | Shapes and symmetry | Shapes and symmetry | 0.69 | right |
| q35 | Kannada script | Shapes and symmetry | Shapes and symmetry | 0.77 | right |
| q36 | Romanised or mixed | Shapes and symmetry | Perimeter and area | 0.76 | wrong |
| q37 | English | Maps | Maps | 0.60 | right |
| q38 | Kannada script | Maps | Negative numbers | 0.73 | wrong |
| n01 | English | no match | Adding and subtracting | 0.50 | rejected |
| n02 | Kannada script | no match | Negative numbers | 0.55 | rejected |
| n03 | English | no match | Factors, multiples, primes | 0.68 | wrongly accepted |
| n04 | Kannada script | no match | Angles and constructions | 0.55 | rejected |
| n05 | Romanised or mixed | no match | Adding and subtracting | 0.62 | wrongly accepted |
| n06 | English | no match | Maps | 0.52 | rejected |
