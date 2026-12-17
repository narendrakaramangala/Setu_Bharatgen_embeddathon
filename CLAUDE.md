# Setu — Kannada↔English maths word-problem bridge (BharatGen Embeddathon)

For Class 6 students moving from Kannada medium to English medium. The main direction is English → Kannada: the student
reads an English problem and sees the Kannada first. Kannada → English is the second mode, "Practise reading English".
Deadline: a working repo, submitted by 9 pm IST on 17 Dec 2026 (extended from 5 pm). The API stops at 6 pm IST on 17 Dec.

## HARD RULES

1. **The product uses ONE model: `param2-embedding`.**
   - Endpoint: `POST https://api-3cf4b59f.bharatgen.com/v1/embeddings`
   - Body: `{"model": "param2-embedding", "input": [...list of strings...]}`
   - Header: `Authorization: Bearer <PARAM_API_KEY>`. The key is read from `.env` with python-dotenv.
   - Response: OpenAI-style. `data[i].embedding` has 2048 dims. List input (batching) works.
2. **No other models, ever, not even for testing:** no LLMs, sentence-transformers, other embedding
   models or re-rankers, no torch, transformers or huggingface, and no local "fallback" model.
   Allowed libraries: numpy, pandas, scikit-learn (algorithms only), faiss-cpu, pymupdf, streamlit,
   python-dotenv, requests, pytest.
3. **The product never generates text.** It only retrieves and shows existing text.
4. **Every model call goes through `embed()` in `embed.py`**, so the README can list every call.
   There is no call limit (organisers, 16 Dec 2026: no rate limit for registered users). Calls go out in batches of 64 and
   are logged in `logs/api_calls.jsonl`; never delete that log. New text is only sent when `SETU_ALLOW_API=1` is set.
5. **Secrets:** never print, echo, log or commit `PARAM_API_KEY`. `.env` is git-ignored.
6. **Data:** never invent or machine-translate Kannada text (the one exception, approved by the user: the app's own labels and feedback sentences). KTBS PDFs are linked, not
   redistributed (`data/raw/` and `*.pdf` are git-ignored).
   English-medium PDFs are in `English medium textbooks - Classes 6 to 10/` (Classes 6 to 8 from NCERT, 9 and 10 from KTBS).
   The textbook PDFs live in the project root and its subfolders
   (`Kannada medium textbooks - Classes 5 to 10-*/...`). Read them **in place**; never move,
   rename or modify them.
7. The original text is always kept for display. Number masking applies only to the text that gets embedded.
8. Everything already embedded must rerun offline from `cache/`.

## Layout
- `books.py`: finds the textbook PDFs (Classes 5 to 10) and maps chapters to topics
- `get_textbooks.py`: downloads the 24 textbooks from KTBS and NCERT into `textbooks/`, checked by sha256 (PDFs stay git-ignored)
- `scale.py`: scaling measurements, written to `scale.md`
- `embed.py`: `embed(texts)`, which batches, retries, uses the disk cache (`cache/`) and logs calls (`logs/api_calls.jsonl`)
- `preprocess.py`: `mask_numbers(text, mode)`, where mode is `raw`, `words` or `mask`
- `language.py`: rule-based language detection for typed questions (no model)
- `sanity.py`: the STEP 3 sanity check on `data/sanity_pairs.csv`
- `extract.py`, `app.py`, `evaluate.py`: STEPs 4–6
- `feedback.py`: names a mistake by fixed rules; param2-embedding only ranks the sentences in `data/feedback_bank.csv` (`text_kn` drafted by Claude and approved by the user on 17 Dec 2026)
- `progress.py`: points, streaks and stars in `data/progress.db` (local, git-ignored, nicknames only)
- `data/ui_labels_kn.csv`: Kannada headings (key = the English text, kn drafted by Claude and approved by the user on 17 Dec 2026; change only with the user's go-ahead)
- `solver.py`: rule-based solvers, standard library only, no model; `check_answers.py` scores them against `data/solver_key.csv`

## Run
Use `/home/kuro/anaconda3/bin/python` (it has numpy, pandas, dotenv, requests and pytest).
Tests: `.venv/bin/python -m pytest -q` (the `.venv` adds streamlit on top of Anaconda). App: `.venv/bin/streamlit run app.py`.

Work in step order, commit after each step, keep the code small. Stop after STEP 3 for the user's go-ahead.
