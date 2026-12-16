# Setu: a Kannada–English bridge for maths word problems

Setu is for students in Karnataka who are moving from Kannada medium to English medium, starting with Class 6. They
often know the maths but not the English it is asked in. In Setu, a student picks a textbook problem in the language they
know and sees the same problem, or the closest one available, in the other language.

It holds 1,797 problems from the 14 Kannada-medium and bilingual maths textbooks we have, Classes 5 to 10. English
problems come from Class 5 only.

Built for the BharatGen Embeddathon with one model, `param2-embedding`.

- The app only shows text that is printed in the textbooks. It never translates or generates anything.
- When it has no printed translation to show, it says so.

## Results

Task: given a problem in one language, find the same problem in the other. The ground truth is the 175
English–Kannada pairs printed in the bilingual Class 5 books.

| Method | English → Kannada, right answer first | Kannada → English, right answer first |
| --- | --- | --- |
| Shared numbers only (no model) | 66.9% | 74.9% |
| Character TF-IDF (no model) | 18.9% | 60.0% |
| **param2-embedding** | **100%** | **99.4%** |

English queries search all 1,622 Kannada problems (Classes 5 to 10). Kannada queries search 175 English problems. Ties
count as misses. Going from 425 to 1,622 Kannada problems cost the model nothing, while TF-IDF fell from 40.6% to 18.9%.
Full table and every miss: [eval/results.md](eval/results.md).

With the numbers hidden (tested on the first four books), the model still finds the right problem about 95% of the time, so it is matching meaning
and not just digits. Most of the misses in that mode are near-identical problems that differ only in their numbers.

**What this does not show.** Each query is the publisher's own version of a problem in the collection, and both come
from the same books. Questions in a student's own words are harder; see the next section. Classes 6 to 10 have no printed
translations to check against, only the topic check below. Only 175 pairs were tested.

### Questions in a student's own words

[data/own_words_eval.csv](data/own_words_eval.csv) has 44 short questions that are not from the textbooks: 38 on maths
topics and 6 that should match nothing. They are in English, Kannada script, and romanised or mixed Kannada. There is
no single right problem for these, so a match counts if it is on the question's hand-assigned topic.

| Searching all problems | Top match on topic | Topic in top 3 |
| --- | --- | --- |
| **param2-embedding** | **20 of 38 (53%)** | **31 of 38 (82%)** |
| English | 9 of 13 | 12 of 13 |
| Kannada script | 6 of 13 | 10 of 13 |
| Romanised or mixed | 5 of 12 | 9 of 12 |
| Character TF-IDF (no model) | 16 of 38 (42%) | 23 of 38 (61%) |
| By chance | 5% | |

All 38 maths questions reach the app's 0.60 similarity threshold, but so do 3 of the 6 others. The set is
small, and its questions and labels have not yet been reviewed by a second person, so treat these as rough figures.
Every question is listed in [eval/own_words.md](eval/own_words.md).

### Topics and meta-classes

Problems are grouped into 23 topics, and the topics into four meta-classes: Arithmetic, Algebra (patterns), Geometry,
and Measurement and data. **These labels are assigned by hand from the textbook chapters, not by the model**, so they
can be used to check it. The mapping is in [data/meta_classes.csv](data/meta_classes.csv).

For each problem we look at its nearest neighbour, leaving out its own translation:

| Test | Same topic | By chance | Same meta-class | By chance |
| --- | --- | --- | --- | --- |
| Any problem → nearest of all problems | 65% | 7% | 77% | 27% |
| English → nearest Kannada | 52% | 5% | 71% | 28% |
| Class 5 Kannada → nearest English | 56% | 17% | 72% | 40% |
| Class 6 Kannada → nearest English (Class 5) | 29% | 6% | 66% | 28% |
| Classes 6–10 Kannada → nearest English (Class 5) | 27% | 6% | 50% | 21% |

The last two rows cover only the problems whose topic also appears in the English problems (203 and 493). The scores are
low partly because Class 5 has very few English problems on some topics, such as fractions and angles. Topics that start
later, such as algebra and trigonometry, have no English problem at all.

K-means with four clusters, run on the same vectors without any labels, only partly recovers the meta-classes: purity
0.53 (0.36 with shuffled labels) and adjusted Rand index 0.21 (0 is random, 1 is perfect).

Open `eval/topic_map.html` in a browser for a t-SNE map coloured by meta-class. The topic list is in
[eval/topics.md](eval/topics.md).

### Rule-based solvers

`solver.py` works out answers to simple problems in English and Kannada. **It is ordinary rule-based code, not a model**:
fixed patterns read the numbers, units and keywords, and arithmetic does the rest. It uses only the Python standard
library and always gives the same result for the same text. The app does not show these answers yet.

`param2-embedding` has one job here, routing typed questions. If at least 3 of a question's 5 nearest textbook problems
share a topic, that topic's solver is tried; otherwise none is. Textbook problems use their chapter's topic. There are
ten cases: basic arithmetic, fractions, factors, negative numbers, patterns, units, perimeter and area, time, angles,
and shapes. The other topics, such as data, maps, algebra and trigonometry, have no solver. If a text does not have the shape a solver expects, it gives a reason and no answer.

| Checked on | Have an answer | Solver answered | Right |
| --- | --- | --- | --- |
| Class 5 bilingual books, 350 texts (seen while writing the rules) | 194 | 154 (79%) | 154 of 154 |
| Questions in a student's own words, 44 (also seen) | 30 | 13 (43%) | 13 of 13 |
| **Class 6, 250 texts, first run, not seen before** | not counted | 8 | **3 of 8** |

**The Class 6 row is the fair one.** The 100% rows show that the rules fit the texts they were written for, not how they
do on new ones. Those five problems are now refused, not solved. The solvers have not been checked on the books added since. The reference answers in
[data/solver_key.csv](data/solver_key.csv) were worked out by Claude, not the solver, and no person has reviewed them.
Scores for each case are in [eval/answers_check.md](eval/answers_check.md).

## Scaling and feasibility

**Organiser clarifications:** `param2-embedding` through the cloud API is the only AI model allowed; deterministic code is fine; registered users have no rate limit; judging emphasises scalability and feasibility.

| Measure | Result |
| --- | --- |
| Problems indexed | 1,797 from 14 textbooks, Classes 5 to 10 |
| Embedding throughput, batches of 64 | 15.4 texts per second, one batch at a time |
| Typed question, API call and search | median 462 ms, p95 607 ms (20 questions) |
| Index size on disk | 14.7 MB of vectors and 1.0 MB of text |
| Adding one new book, PDF to searchable | 6.7 s (136 pages, 93 problems) |

- **A new book needs no code change.** A PDF with the usual file name is found, checked, read and embedded by itself.
  Only its new texts are sent. Listing its chapters, which gives its problems a topic, is done by hand and is not in the 6.7 s.
- **Search is not the slow part.** It takes about 7 ms of the 462; the rest is the API call, which does not grow with the collection.
- **Browsing is free.** It uses stored vectors and works without a network connection.
- **At 100,000 problems** the vectors would take about 820 MB and about 1.8 hours to embed at this speed. We would move to a
  FAISS index, split the stored vectors into shards, and send batches in parallel. None of that is built.

All 14 textbooks have readable text, so none was skipped. Some chapters of the two Kannada-medium Class 5 books use a second
old font that we do not convert, and those parts are left out. Pages and problems per book are in
[eval/books.csv](eval/books.csv). Details and method: [scale.md](scale.md).

## How it works

1. `extract.py` reads the textbook PDFs. The Kannada is stored in an old font encoding (Nudi), which `nudi.py` turns
   into Unicode with a fixed table. Fonts tell the two languages apart.
2. An English problem and the Kannada text right after it become a pair only if all their numbers agree. The other 15
   candidates are set aside for a person to check. Problems whose fractions or root signs lost their layout are dropped.
3. `embed.py` gets a 2048-number vector for each problem from `param2-embedding` and saves it in `cache/`.
4. `app.py` ranks problems in the other language by cosine similarity and shows the first of these that exists:
   - the same problem: the translation printed in the book, or the same question in the other edition
   - the closest problem on the same topic
   - the closest problem in the same meta-class, labelled "Related topic (same area), not a translation"
   - otherwise, "No English problem at this level yet"

   The second and third must be within one class of the student's problem, with a similarity of at least 0.60 (about 96% of
   Kannada–English pairs on different topics score lower).

**Adding English-medium books.** `extract.py` pairs an English-medium book with the Kannada edition by class, chapter, exercise
and question number, and only if all the numbers in the two texts agree. This uses the books' own numbering, not the model, so the
pairs can be used to test the model. No such book is in the collection yet.

The collection has 175 Class 5 pairs and 1,447 more problems in Kannada, from Classes 5 to 10. `books.py` finds the books and
lists their chapters.

For a typed question, `language.py` works out whether it is in Kannada, English or romanised Kannada, using the script and a
list of common words, not a model. The app shows the result, searches every class and gives up to three problems in each language with a similarity of at least
0.60, or says it found nothing close.

## Run it

You need Python 3.10 or newer.

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**Add the textbooks.** The books are marked "Not to be republished", so neither the PDFs nor the extracted text is in
this repository. Get them from Karnataka Textbook Society (KTBS) and put them in any subfolder of a
folder whose name starts with `Kannada medium textbooks`, in the project root, with these names:

```
Bilingual Kannada-English - Class 05 - Mathematics Part 1.pdf   (and Part 2)
Kannada medium - Class 05 - Mathematics Part 1.pdf              (and Part 2; the same for Classes 06 to 10)
```

Then:

```
.venv/bin/python extract.py          # writes data/problems.csv and eval/books.csv
.venv/bin/streamlit run app.py       # the app
.venv/bin/python evaluate.py         # the results above
.venv/bin/python topics.py           # topic scores and the t-SNE map
.venv/bin/python own_words.py        # questions in a student's own words
.venv/bin/python scale.py            # scale.md, from the saved measurements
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
| `app.py` | the 1,797 problem texts | no, cached |
| `app.py`, "Type your own" | one typed question | yes, one per new question |
| `evaluate.py` | the same texts; those of the first four books in three number modes | no, cached |
| `topics.py` | the 1,797 problem texts | no, cached |
| `own_words.py` | 44 questions in a student's own words, and the problem texts | no, cached |
| `check_answers.py` | the 44 questions and the problem texts, to route the questions | no, cached |
| `scale.py` | 192 problem texts, 20 questions and one book, to time them | yes, about 25; none to rewrite the report |
| `sanity.py` | 24 of the pairs, in three number modes | no, cached |

We made 106 calls in total, all successful, sending 3,343 texts; repeats sent only to measure speed are included. Every call is logged.
The vectors are stored by a hash of the text, so `cache/` does not contain any textbook wording.

New calls are off by default. To turn on "Type your own", put `PARAM_API_KEY=...` in `.env` and start the app with
`SETU_ALLOW_API=1`. Calls go out in batches of 64 and failed ones are retried up to twice.

## Known limits

- **Only Class 5 has English text.** There is no English book for Classes 6 to 10 in the collection, so the app
  shows an English problem for 203 of the 250 Class 6 problems and for none from Classes 7 to 10, where it says there is no
  English problem at this level yet. English editions of these books would fix this.
- Many entries from Classes 6 to 10 are discussion questions, worked examples or explanations and not word problems.
- A few entries carry a stray heading or sentence from the page around them.
- Problems that need a picture are hidden unless the student asks for them.
- The app's own labels are in English only.

## Files

| File | Purpose |
| --- | --- |
| `embed.py` | the single gateway to the model: cache, batches, retries, log |
| `nudi.py` | Nudi font codes to Unicode Kannada |
| `preprocess.py` | the three number modes: unchanged, as words, hidden |
| `books.py` | finds the textbooks and lists their chapters and topics |
| `scale.py`, `scale.md` | scaling measurements |
| `extract.py` | problems and pairs from the PDFs |
| `app.py` | the student app |
| `language.py` | detects the language of a typed question by fixed rules |
| `evaluate.py`, `sanity.py` | the full evaluation and the first small check |
| `topics.py`, `topic_map_template.html` | topic categories, topic scores and the t-SNE map |
| `own_words.py`, `data/own_words_eval.csv` | the evaluation with questions in a student's own words |
| `solver.py` | rule-based solvers and the topic routing; no model calls |
| `check_answers.py`, `data/solver_key.csv` | the solver check and its reference answers (ids and answers only) |
| `data/meta_classes.csv` | hand-assigned mapping from topic to meta-class |
