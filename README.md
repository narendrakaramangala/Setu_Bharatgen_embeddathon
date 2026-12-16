# Setu: a Kannada–English bridge for maths word problems

Setu is for Class 6 students in Karnataka who are moving from Kannada medium to English medium. They often know the
maths but not the English it is asked in. In Setu, a student picks a textbook problem in the language they know and
sees the same problem, or the closest one available, in the other language.

Built for the BharatGen Embeddathon with one model, `param2-embedding`.

- The app only shows text that is printed in the textbooks. It never translates or generates anything.
- When it has no printed translation to show, it says so.

## Results

Task: given a problem in one language, find the same problem in the other. The ground truth is the 175
English–Kannada pairs printed in the bilingual Class 5 books.

| Method | English → Kannada, right answer first | Kannada → English, right answer first |
| --- | --- | --- |
| Shared numbers only (no model) | 69.7% | 74.9% |
| Character TF-IDF (no model) | 40.6% | 60.0% |
| **param2-embedding, text unchanged** | **100%** | **99.4%** |
| param2-embedding, numbers written as words | 98.9% | 100% |
| param2-embedding, numbers hidden | 94.9% | 94.3% |

English queries search 425 Kannada problems (Class 5 and 6). Kannada queries search 175 English problems. Ties count
as misses. Full table and every miss: [eval/results.md](eval/results.md).

With the numbers hidden, the model still finds the right problem about 95% of the time, so it is matching meaning
and not just digits. Most of the misses in that mode are near-identical problems that differ only in their numbers.

**What this does not show.** Each query is the publisher's own version of a problem in the collection, and both come
from the same books. Questions in a student's own words are harder; see the next section. Class 6 has no printed
translations to check against, only the topic check below. Only 175 pairs were tested.

### Questions in a student's own words

[data/own_words_eval.csv](data/own_words_eval.csv) has 44 short questions that are not from the textbooks: 38 on maths
topics and 6 that should match nothing. They are in English, Kannada script, and romanised or mixed Kannada. There is
no single right problem for these, so a match counts if it is on the question's hand-assigned topic.

| Searching all problems | Top match on topic | Topic in top 3 |
| --- | --- | --- |
| **param2-embedding** | **22 of 38 (58%)** | **29 of 38 (76%)** |
| English | 9 of 13 | 11 of 13 |
| Kannada script | 8 of 13 | 10 of 13 |
| Romanised or mixed | 5 of 12 | 8 of 12 |
| Character TF-IDF (no model) | 15 of 38 (39%) | 23 of 38 (61%) |
| By chance | 8% | |

All 38 maths questions reach the app's 0.60 similarity threshold, and 4 of the 6 others fall below it. The set is
small, and its questions and labels have not yet been reviewed by a second person, so treat these as rough figures.
Every question is listed in [eval/own_words.md](eval/own_words.md).

### Topics and meta-classes

Problems are grouped into 13 topics, and the topics into four meta-classes: Arithmetic, Algebra (patterns), Geometry,
and Measurement and data. **These labels are assigned by hand from the textbook chapters, not by the model**, so they
can be used to check it. The mapping is in [data/meta_classes.csv](data/meta_classes.csv).

For each problem we look at its nearest neighbour, leaving out its own translation:

| Test | Same topic | By chance | Same meta-class | By chance |
| --- | --- | --- | --- | --- |
| Any problem → nearest of all problems | 70% | 11% | 80% | 33% |
| English → nearest Kannada | 60% | 10% | 77% | 34% |
| Class 5 Kannada → nearest English | 65% | 18% | 74% | 39% |
| Class 6 Kannada → nearest Class 5 English | 29% | 6% | 66% | 28% |

The Class 6 row covers the 203 problems whose topic also appears in the Class 5 English problems. Its topic score is
low partly because Class 5 has very few problems on some of those topics, such as fractions and angles.

K-means with four clusters, run on the same vectors without any labels, only partly recovers the meta-classes: purity
0.59 (0.48 with shuffled labels) and adjusted Rand index 0.21 (0 is random, 1 is perfect). Most geometry falls in
one cluster, while arithmetic is mixed with measurement and with patterns.

Open `eval/topic_map.html` in a browser for a t-SNE map coloured by meta-class. The topic list is in
[eval/topics.md](eval/topics.md).

### Rule-based solvers

`solver.py` works out answers to simple problems in English and Kannada. **It is ordinary rule-based code, not a model**:
fixed patterns read the numbers, units and keywords, and arithmetic does the rest. It uses only the Python standard
library and always gives the same result for the same text. The app does not show these answers yet.

`param2-embedding` has one job here, routing typed questions. If at least 3 of a question's 5 nearest textbook problems
share a topic, that topic's solver is tried; otherwise none is. Textbook problems use their chapter's topic. There are
ten cases: basic arithmetic, fractions, factors, negative numbers, patterns, units, perimeter and area, time, angles,
and shapes. Data and Maps have no solver. If a text does not have the shape a solver expects, it gives a reason and no answer.

| Checked on | Have an answer | Solver answered | Right |
| --- | --- | --- | --- |
| Class 5, both languages, 350 texts (seen while writing the rules) | 194 | 154 (79%) | 154 of 154 |
| Questions in a student's own words, 44 (also seen) | 30 | 17 (57%) | 17 of 17 |
| **Class 6, 250 texts, first run, not seen before** | not counted | 8 | **3 of 8** |

**The Class 6 row is the fair one.** The 100% rows show that the rules fit the texts they were written for, not how they
do on new ones. Those five problems are now refused, not solved, and no unseen set is left. The reference answers in
[data/solver_key.csv](data/solver_key.csv) were worked out by Claude, not the solver, and no person has reviewed them.
Scores for each case are in [eval/answers_check.md](eval/answers_check.md).

## How it works

1. `extract.py` reads the textbook PDFs. The Kannada is stored in an old font encoding (Nudi), which `nudi.py` turns
   into Unicode with a fixed table. Fonts tell the two languages apart.
2. An English problem and the Kannada text right after it become a pair only if all their numbers agree. The other 15
   candidates are set aside for a person to check. Problems whose fractions lost their layout are dropped.
3. `embed.py` gets a 2048-number vector for each problem from `param2-embedding` and saves it in `cache/`.
4. `app.py` ranks problems in the other language by cosine similarity and shows the first of these that exists:
   - the translation printed in the book
   - the closest problem on the same topic, if its similarity is at least 0.60 (about 95% of Kannada–English pairs on
     different topics score lower)
   - the closest problem in the same meta-class, labelled "Related topic (same area), not a translation"

The collection has 175 Class 5 pairs and 250 Class 6 problems in Kannada.

For a typed question, it shows up to three problems with a similarity of at least 0.60, or says it found nothing close.

## Run it

You need Python 3.10 or newer.

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**Add the textbooks.** The books are marked "Not to be republished", so neither the PDFs nor the extracted text is in
this repository. Get them from Karnataka Textbook Society (KTBS) and put these four files in any subfolder of a
folder whose name starts with `Kannada medium textbooks`, in the project root:

```
Bilingual Kannada-English - Class 05 - Mathematics Part 1.pdf
Bilingual Kannada-English - Class 05 - Mathematics Part 2.pdf
Kannada medium - Class 06 - Mathematics Part 1.pdf
Kannada medium - Class 06 - Mathematics Part 2.pdf
```

Then:

```
.venv/bin/python extract.py          # writes data/problems.csv
.venv/bin/streamlit run app.py       # the app
.venv/bin/python evaluate.py         # the results above
.venv/bin/python topics.py           # topic scores and the t-SNE map
.venv/bin/python own_words.py        # questions in a student's own words
.venv/bin/python check_answers.py    # the rule-based solvers
.venv/bin/python -m pytest -q        # tests
```

None of these needs an API key or a network connection: every vector is already in `cache/`. This relies on the same
editions of the PDFs, because the cache is looked up by exact text.

## Every model call

The only model is `param2-embedding`, at `POST https://api-3cf4b59f.bharatgen.com/v1/embeddings`. The only code that
calls it is `embed()` in `embed.py`. These files use `embed()`:

| File | What it embeds | Needs new calls? |
| --- | --- | --- |
| `app.py` | the 600 problem texts | no, cached |
| `app.py`, "Type your own" | one typed question | yes, one per new question |
| `evaluate.py` | the same texts, in three number modes | no, cached |
| `topics.py` | the 600 problem texts | no, cached |
| `own_words.py` | 44 questions in a student's own words, and the problem texts | no, cached |
| `check_answers.py` | the 44 questions and the problem texts, to route the questions | no, cached |
| `sanity.py` | 24 of the pairs, in three number modes | no, cached |

We made 62 calls in total, all successful, embedding 1,841 texts. The vectors are stored by a hash of the text, so
`cache/` does not contain any textbook wording.

New calls are off by default. To turn on "Type your own", put `PARAM_API_KEY=...` in `.env` and start the app with
`SETU_ALLOW_API=1`. `embed.py` stops at 100 calls in total, retries included. It has been
tested on screen with questions that were already embedded, but not yet with a new one typed live.

## Known limits

- There is no English Class 6 book in the collection, so Class 6 problems show a Class 5 English problem. About
  half (128 of 250) have one on the same topic that is similar enough; the rest show a related topic.
- Some Class 6 entries are discussion questions or game instructions and not word problems.
- A few entries carry a stray heading or sentence from the page around them.
- Problems that need a picture are hidden unless the student asks for them.
- The app's own labels are in English only.

## Files

| File | Purpose |
| --- | --- |
| `embed.py` | the single gateway to the model: cache, retries, call limit, log |
| `nudi.py` | Nudi font codes to Unicode Kannada |
| `preprocess.py` | the three number modes: unchanged, as words, hidden |
| `extract.py` | problems and pairs from the PDFs |
| `app.py` | the student app |
| `evaluate.py`, `sanity.py` | the full evaluation and the first small check |
| `topics.py`, `topic_map_template.html` | topic categories, topic scores and the t-SNE map |
| `own_words.py`, `data/own_words_eval.csv` | the evaluation with questions in a student's own words |
| `solver.py` | rule-based solvers and the topic routing; no model calls |
| `check_answers.py`, `data/solver_key.csv` | the solver check and its reference answers (ids and answers only) |
| `data/meta_classes.csv` | hand-assigned mapping from topic to meta-class |
