# Setu: a Kannada–English bridge for maths word problems

Setu is for Class 6 students in Karnataka who are moving from Kannada medium to English medium. They often know the
maths but not the English it is asked in. In Setu, a student picks a textbook problem in the language they know and
sees the same problem, or the closest one available, in the other language.

Built for the BharatGen Embeddathon with one model, `param2-embedding`.

- Setu only shows text that is printed in the textbooks. It never translates or generates anything.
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
from the same books. We have not measured questions that students type in their own words. Class 6 has no printed
translations to check against, only the topic check below. Only 175 pairs were tested.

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
| `sanity.py` | 24 of the pairs, in three number modes | no, cached |

We made 61 calls in total, all successful, embedding 1,797 texts. The vectors are stored by a hash of the text, so
`cache/` does not contain any textbook wording.

New calls are off by default. To turn on "Type your own", put `PARAM_API_KEY=...` in `.env` and start the app with
`SETU_ALLOW_API=1`. `embed.py` stops at 100 calls in total, retries included. This feature has been built but not
tested against the live API.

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
| `data/meta_classes.csv` | hand-assigned mapping from topic to meta-class |
