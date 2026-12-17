# Setu: an English–Kannada bridge for maths word problems

Setu is for students in Karnataka who are moving from Kannada medium to English medium, starting with Class 6. They
often know the maths but not the English it is asked in. In Setu, a student picks or pastes an English problem and reads it
in Kannada first: the printed Kannada version if there is one, or else up to three similar Kannada problems, labelled as similar.
A second mode, "Practise reading English", goes from Kannada to English.

It holds 3,552 problems from 24 maths textbooks for Classes 5 to 10: 1,622 in Kannada and 1,930 in English.

Built for the BharatGen Embeddathon with one model, `param2-embedding`.

- Every problem it shows is printed in a textbook. It never translates or generates one.
- When it has no printed translation to show, it says so.

## Results

**Given an English problem, the model puts its Kannada version first, out of 1,622 Kannada problems, 100% of the time for the
bilingual books and 99.4% for the separate editions.** The best method without a model manages 67% and 65%.

There are two sets of known pairs:

- **Bilingual books:** 175 pairs printed side by side in the Class 5 books.
- **Separate editions:** 363 pairs from Classes 6 to 10, where the English and Kannada books have the same question number in the
  same exercise and the same numbers in the text. The model plays no part in choosing them.

| English → Kannada, right answer first | Bilingual books | Separate editions |
| --- | --- | --- |
| Shared numbers only (no model) | 66.9% | 65.3% |
| Character TF-IDF (no model) | 18.9% | 28.9% |
| **param2-embedding** | **100%** | **99.4%** |

The second mode, Kannada → English, searches 1,930 English problems:

| Kannada → English, right answer first | Bilingual books | Separate editions |
| --- | --- | --- |
| Shared numbers only (no model) | 65.7% | 62.8% |
| Character TF-IDF (no model) | 40.6% | 39.4% |
| **param2-embedding** | **99.4%** | **98.3%** |

Ties count as misses. The edition pairs favour the numbers-only method, because they were chosen for having equal numbers.
Full table and every miss: [eval/results.md](eval/results.md).

With the numbers hidden (tested on the first four books), the model still finds the right problem about 95% of the time, so it is matching
meaning and not just digits. Most of the misses in that mode are near-identical problems that differ only in their numbers.

**What this does not show.** Each query is the publisher's own version of a problem in the collection. Questions in a student's
own words are harder; see the next section. Claude read 58 of the 363 edition pairs, picked at random, and found no wrong one, but no
person has checked them.

### Questions in a student's own words

[data/own_words_eval.csv](data/own_words_eval.csv) has 44 short questions that are not from the textbooks: 38 on maths
topics and 6 that should match nothing. They are in English, Kannada script, and romanised or mixed Kannada. There is
no single right problem for these, so a match counts if it is on the question's hand-assigned topic.

| Searching all problems | Top match on topic | Topic in top 3 |
| --- | --- | --- |
| **param2-embedding** | **19 of 38 (50%)** | **29 of 38 (76%)** |
| English | 9 of 13 | 12 of 13 |
| Kannada script | 6 of 13 | 8 of 13 |
| Romanised or mixed | 4 of 12 | 9 of 12 |
| Character TF-IDF (no model) | 18 of 38 (47%) | 25 of 38 (66%) |
| By chance | 5% | |

Over all 38 the model is only slightly ahead of plain text matching. For the 13 English questions searched against Kannada problems
only, as in the app's main mode, the top match is on topic for 9 and one of the top three for 12. Kannada and romanised questions searched
against English do worse: 7 and 12 of 25.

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
| Any problem → nearest of all problems | 82% | 7% | 88% | 26% |
| English → nearest Kannada | 75% | 7% | 85% | 26% |
| Class 5 Kannada → nearest English | 38% | 3% | 60% | 26% |
| Class 6 Kannada → nearest English | 90% | 8% | 94% | 26% |
| Classes 6–10 Kannada → nearest English | 80% | 8% | 88% | 26% |

Class 5 scores lower partly because many of its topics, such as adding or weighing, also come up in other chapters of other classes.

K-means with four clusters, run on the same vectors without any labels, only partly recovers the meta-classes: purity
0.55 (0.33 with shuffled labels) and adjusted Rand index 0.26 (0 is random, 1 is perfect).

Open `eval/topic_map.html` in a browser for a t-SNE map coloured by meta-class, or read [eval/TSNE_REPORT.md](eval/TSNE_REPORT.md) for the map, the topic panels and what they show. The topic list is in
[eval/topics.md](eval/topics.md).

### Rule-based solvers

`solver.py` works out answers to simple problems in English and Kannada. **It is ordinary rule-based code, not a model**:
fixed patterns read the numbers, units and keywords, and arithmetic does the rest. It uses only the Python standard
library and always gives the same result for the same text. 

**In the app** the solver is used only to check an answer the student types, and to show the working, for an English problem it can solve. The app says the
answer comes from fixed rules and can be wrong. If the solver gets different answers from the English and the printed Kannada version,
the app shows no check. Few problems have one: 77 of the 175 English problems in Class 5 and 6 of the 1,755 in Classes 6 to 10.

`param2-embedding` has one job here, routing typed questions. If at least 3 of a question's 5 nearest textbook problems
share a topic, that topic's solver is tried; otherwise none is. Textbook problems use their chapter's topic. There are
ten cases: basic arithmetic, fractions, factors, negative numbers, patterns, units, perimeter and area, time, angles,
and shapes. The other topics, such as data, maps, algebra and trigonometry, have no solver. If a text does not have the shape a solver expects, it gives a reason and no answer.

| Checked on | Have an answer | Solver answered | Right |
| --- | --- | --- | --- |
| Class 5 bilingual books, 350 texts (seen while writing the rules) | 194 | 153 (79%) | 153 of 153 |
| Questions in a student's own words, 44 (also seen) | 30 | 12 (40%) | 12 of 12 |
| **Class 6, 250 texts, first run, not seen before** | not counted | 8 | **3 of 8** |

**The Class 6 row is the fair one.** The 100% rows show that the rules fit the texts they were written for, not how they
do on new ones. Those five problems are now refused, not solved. On the books added
later, the solvers gave 46 answers, of which Claude judged 37 right and 9 wrong. We then tightened the rules to refuse those 9 too, so
we have no unseen score for the rules as they are now. The reference answers in
[data/solver_key.csv](data/solver_key.csv) were worked out by Claude, not the solver, and no person has reviewed them.
Scores for each case are in [eval/answers_check.md](eval/answers_check.md).

### Mistake feedback and progress

**Mistakes are diagnosed by deterministic rules; Param 2 Embedding chooses the most context-appropriate pre-written feedback sentence. Progress is stored locally; no personal data.**

Under an English problem the solver can work out, the student can try an answer. A first wrong answer gets "check it once more" and, if
the rules recognise the mistake, a sentence about it. A second wrong answer adds a hint about the operation, and only then can the answer be opened.

- **Naming the mistake.** `feedback.py` compares the wrong answer with what the problem's two numbers give under each operation: added
  instead of multiplied, ten times too big, wrong unit, numbers swapped, and so on. Of the 83 solvable English problems, 45 have two numbers and one operation.
  For the others only place-value and unit mistakes can be named.
- **Choosing the sentence.** [data/feedback_bank.csv](data/feedback_bank.csv) has 38 pre-written sentences. Those that do not fit are left out
  first: a sentence about money needs money in the problem. The closest to the problem's embedding is shown, Kannada above English. On
  cosine alone, sentences about money were often picked for problems about litres or kilometres. With the filter, 18 of 114 simulated
  mistakes leave a choice of two, and the model picked the more specific one 17 times. A larger bank would give it more to choose from.
- **Points** are never taken away: reading a problem in Kannada 1, an attempt 2, right first time 5, right later 3, right straight after a
  recognised mistake 3 more, practising English 2. Reading counts once a day per problem, and the bonuses once per problem. Every 50 points is a
  level, and 5 different problems right in a topic earn a star.
- **Session summary** names the most frequent mistake and offers two problems with the same topic and operation, or the same operation from another topic if there are too few.
- **Take a test** gives 5 or 10 questions one at a time, from one chapter or spread over all of them, and says nothing about the answers until the end.
  Questions the student has not solved before come first. The summary shows the score, results by chapter, each question with its working, the
  mistakes, and two problems to practise. There are 66 suitable problems in Class 5 and 2 in Class 6, so a Class 6 test also uses Class 5 problems,
  and there is no test for Classes 7 to 10.
- **Teacher tab** lists each nickname's answers, accuracy, most frequent mistake, last test score and stars. Below that, a progress bar for each chapter adds up
  all sessions, for the whole group or one student: problems solved out of those the app can check. A chapter is flagged "Needs attention"
  when fewer than half of a student's last 5 answers are right, after at least 3. Only 12 chapters have checkable problems, 9 of them in Class 5; for the rest the
  table shows only how many problems were read. There is no login, so anyone using this copy of the app can open it.

Progress is in `data/progress.db` on the computer that runs the app, and git ignores it. It holds nicknames, times, problem numbers and results. It does not
hold typed questions or answers. The app asks students not to use their real name, but cannot check.

Each sentence is shown in Kannada with the English below it. To change the Kannada, edit `text_kn` in the bank, keeping placeholders
such as `{a}` as they are, and run `SETU_ALLOW_API=1 python feedback.py` (one call). Without that step the app still shows the new
Kannada, ranked by the English text.

## Scaling and feasibility

**Organiser clarifications:** `param2-embedding` through the cloud API is the only AI model allowed; deterministic code is fine; registered users have no rate limit; judging emphasises scalability and feasibility.

| Measure | Result |
| --- | --- |
| Problems indexed | 3,552 from 24 textbooks, Classes 5 to 10 |
| Embedding throughput, batches of 64 | 22.4 texts per second, one batch at a time |
| Typed question, API call and search | median 400 ms, p95 653 ms (20 questions) |
| Index size on disk | 29.1 MB of vectors and 1.5 MB of text |
| Adding one new book, PDF to searchable | 6.1 s (136 pages, 93 problems) |

- **A new book needs no code change.** A PDF with the usual file name is found, checked, read and embedded by itself.
  Only its new texts are sent. Listing its chapters, which gives its problems a topic, is done by hand and is not in the 6.1 s.
- **Search is not the slow part.** It takes about 10 ms of the 400; the rest is the API call, which does not grow with the collection.
- **Browsing is free.** It uses stored vectors and works without a network connection.
- **At 100,000 problems** the vectors would take about 820 MB and about 1.2 hours to embed at this speed. We would move to a
  FAISS index, split the stored vectors into shards, and send batches in parallel. None of that is built.

- **The API can be slow when busy.** In one spell on the evening of 16 December a batch of 64 took up to 101 s and 4 calls timed
  out. Finished batches are saved, so the run carried on from where it stopped.

All 24 textbooks used have readable text, so none was skipped. Some chapters of the two Kannada-medium Class 5 books use a second
old font that we do not convert, and those parts are left out. Pages and problems per book are in
[eval/books.csv](eval/books.csv). Details and method: [scale.md](scale.md).

## How it works

1. `extract.py` reads the textbook PDFs. The Kannada is stored in an old font encoding (Nudi), which `nudi.py` turns
   into Unicode with a fixed table. Fonts tell the two languages apart.
2. An English problem and the Kannada text right after it become a pair only if all their numbers agree. The other 15
   candidates are set aside for a person to check. Problems whose fractions or root signs lost their layout are dropped.
3. `embed.py` gets a 2048-number vector for each problem from `param2-embedding` and saves it in `cache/`.
4. For an English problem, `app.py` ranks the Kannada problems by cosine similarity and shows, in this order:
   - the Kannada, first and large: the same problem, as printed in the bilingual book or the Kannada edition. If there is none, the
     three closest, each labelled "Similar problem in Kannada, not a translation"
   - the English problem, smaller, beside it (below it on a phone)
   - an answer check, if the solver can work the problem out
   - more problems like it, in Kannada

   Everything shown must have a similarity of at least 0.60 (about 96% of Kannada–English pairs on different topics score lower), and
   similar problems must be within one class of the student's. If nothing fits, it says "No Kannada problem at this level yet".

In the second mode, Kannada to English, the app shows the same problem in English, or else the closest one on the same topic, or else the
closest in the same meta-class, with the same limits.

**Pairing the editions.** `extract.py` pairs an English-medium book with the Kannada edition by class, chapter, exercise and
question number, and only if the two texts contain the same numbers. Another 55 candidates were held back because their numbers differ,
often only because one book writes "two" and the other "2".

The collection has 538 pairs: 175 printed and 363 matched between editions. `books.py` finds the books and lists their chapters.

**Typed and pasted questions.** `language.py` works out whether the text is in English, Kannada or romanised Kannada, using the script and
a list of common words, not a model. An English question gets the same view as above. It is treated as a textbook problem only if it
has a similarity of at least 0.97 to one and exactly the same numbers; otherwise the Kannada shown is labelled as similar and comes from any
class. In a small test, 40 textbook problems were retyped without capitals or punctuation: 36 were recognised, and the other 4 had the right Kannada
problem first, labelled as similar. With their numbers changed, none of the 40 was recognised.

## Run it

You need Python 3.10 or newer.

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**Add the textbooks.** The books are marked "Not to be republished", so neither the PDFs nor the extracted text is in
this repository. Download them from their publishers with

```
.venv/bin/python get_textbooks.py    # about 0.5 GB, into textbooks/
```

It checks each file against the copy we used and warns if a publisher has changed one. To add them by hand instead, put
them in any folder in the project root with `textbooks` in its name, using these names:

| Books | Get them from | File name |
| --- | --- | --- |
| Bilingual, Class 5 | [Karnataka Textbook Society](https://textbooks.karnataka.gov.in/) | `Bilingual Kannada-English - Class 05 - Mathematics Part 1.pdf`, and Part 2 |
| Kannada medium, Classes 5 to 10 | the same site, 2026-27 edition | `Kannada medium - Class 05 - Mathematics Part 1.pdf`, and so on |
| English medium, Classes 9 and 10 | the same site, 2026-27 edition | `English medium - Class 09 - Mathematics Part 1.pdf`, and so on |
| English, Classes 6 to 8 | [NCERT](https://ncert.nic.in/textbook.php), "Ganita Prakash" | `English medium - Class 06 - Mathematics Part 1.pdf`, and so on |

NCERT has one PDF per chapter. Join them in order, for example
`pymupdf join -o "English medium - Class 07 - Mathematics Part 1.pdf" gegp101.pdf gegp102.pdf ...`. Class 6 is one book there: put
chapters 1 to 5 in Part 1 and 6 to 10 in Part 2, as in the Kannada edition. We use NCERT for these classes because the Karnataka
English PDFs store most of their text as drawn shapes, which cannot be read without a second AI model.

Then:

```
.venv/bin/python extract.py          # writes data/problems.csv and eval/books.csv
.venv/bin/streamlit run app.py       # the app
.venv/bin/python evaluate.py         # the results above
.venv/bin/python topics.py           # topic scores and the t-SNE map
.venv/bin/python class_map.py        # the same map by class
.venv/bin/python language_map.py     # the same map by language
.venv/bin/python own_words.py        # questions in a student's own words
.venv/bin/python scale.py            # scale.md, from the saved measurements
.venv/bin/python check_answers.py    # the rule-based solvers
.venv/bin/python -m pytest -q        # tests
```

None of these needs an API key or a network connection: every vector is already in `cache/`. This relies on the same
editions of the PDFs, because the cache is looked up by exact text.

**Kannada headings.** The app's headings and messages are in Kannada, from `data/ui_labels_kn.csv`: `key` is the English text and
`kn` its Kannada. To change one, edit `kn`, leave `key` as it is, and save the file as UTF-8; the app picks up changes when the page is
reloaded. An empty `kn` falls back to the English.

The Kannada of the app's own headings, messages and 38 feedback sentences was drafted by an AI assistant (Claude) and approved
by the author. It has not yet been reviewed line by line by a Kannada teacher. The textbook problems are not affected: they are always shown exactly as printed.

## Every model call

The only model is `param2-embedding`, at `POST https://api-3cf4b59f.bharatgen.com/v1/embeddings`. The only code that
calls it is `embed()` in `embed.py`. These files use `embed()`:

| File | What it embeds | Needs new calls? |
| --- | --- | --- |
| `app.py` | the 3,552 problem texts | no, cached |
| `app.py`, "Type your own" | one typed question | yes, one per new question |
| `evaluate.py` | the same texts; those of the first four books in three number modes | no, cached |
| `topics.py` | the 3,552 problem texts | no, cached |
| `own_words.py` | 44 questions in a student's own words, and the problem texts | no, cached |
| `check_answers.py` | the 44 questions and the problem texts, to route the questions | no, cached |
| `feedback.py`, used by `app.py` | the 38 feedback sentences | one call after the bank is edited |
| `scale.py` | 192 problem texts, 20 questions and one book, to time them | yes, about 25; none to rewrite the report |
| `sanity.py` | 24 of the pairs, in three number modes | no, cached |

We made 196 calls in total: 192 succeeded, sending 5,870 texts (the last 2 were questions typed while recording the demo), and 4 timed out and were sent again; repeats sent only to measure speed and the 80 texts of the retyping test are included. Every call is logged.
The vectors are stored by a hash of the text, so `cache/` does not contain any textbook wording.

New calls are off by default. To turn on "Type your own", copy `.env.example` to `.env`, fill in `PARAM_API_KEY` and start the app with
`SETU_ALLOW_API=1`. Calls go out in batches of 64 and failed ones are retried up to twice.

## Known limits

- **Not every problem has its twin.** Of the 1,755 English problems from Classes 6 to 10, 363 are shown with the same problem in Kannada,
  1,382 with similar ones, and 10 with "No Kannada problem at this level yet". All 175 from Class 5 have their Kannada version.
- Many entries from Classes 6 to 10 are discussion questions, worked examples or explanations and not word problems.
- English questions made up mostly of symbols are left out, so a few real twins are missing.
- A few entries carry a stray heading or sentence from the page around them.
- Problems that need a picture are hidden unless the student asks for them.
- The Kannada of the app's own headings and feedback was drafted by an AI assistant and approved by the author, but not yet
  reviewed by a Kannada teacher. Chapter names and units in answers (kg, km) stay in English.

## Next steps

- **Hindi next.** NCERT publishes Hindi-medium editions of the same Class 6 to 8 maths books. Their problems can be
  extracted, embedded and matched English → Hindi exactly as English → Kannada is now: real textbook Hindi, retrieved and
  never generated or translated. The language comparison ([eval/languages.md](eval/languages.md)) shows that
  param2-embedding groups problems by meaning, not by language, so the same method should carry over. After Hindi, the
  other state-board languages.
- A Kannada teacher's review of the app's own headings and feedback sentences.
- More classes and subjects, and an offline build for schools with poor internet (everything already embedded runs
  from `cache/`).

## Files

Where to find things, in the event's suggested layout: the code (src) is the `.py` files in the top folder, with `app.py`
as the front end; the evaluation is in `eval/` (start with `eval/results.md`, `eval/own_words.md` and `eval/TSNE_REPORT.md`);
`tests/` holds 246 tests; `.env.example` names the one variable, `PARAM_API_KEY`.

| File | Purpose |
| --- | --- |
| `embed.py` | the single gateway to the model: cache, batches, retries, log |
| `nudi.py` | Nudi font codes to Unicode Kannada |
| `preprocess.py` | the three number modes: unchanged, as words, hidden |
| `books.py` | finds the textbooks and lists their chapters and topics |
| `get_textbooks.py` | downloads the 24 textbooks from KTBS and NCERT and checks them |
| `scale.py`, `scale.md` | scaling measurements |
| `extract.py` | problems and pairs from the PDFs |
| `app.py` | the student app |
| `language.py` | detects the language of a typed question by fixed rules |
| `evaluate.py`, `sanity.py` | the full evaluation and the first small check |
| `topics.py`, `topic_map_template.html` | topic categories, topic scores and the t-SNE map |
| `class_map.py` | the same t-SNE map coloured by class, and the nearest-class scores |
| `language_map.py` | the same map coloured by language: do the vectors group by language or by meaning? |
| `own_words.py`, `data/own_words_eval.csv` | the evaluation with questions in a student's own words |
| `solver.py` | rule-based solvers and the topic routing; no model calls |
| `check_answers.py`, `data/solver_key.csv` | the solver check and its reference answers (ids and answers only) |
| `feedback.py`, `data/feedback_bank.csv` | names the mistake by rules, and picks the sentence |
| `progress.py` | points, streaks and stars in a local SQLite file |
| `data/ui_labels_kn.csv` | the app's headings and messages in Kannada |
| `data/meta_classes.csv` | hand-assigned mapping from topic to meta-class |
