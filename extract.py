"""STEP 4: pull word problems out of the KTBS maths PDFs into data/problems.csv.

Sources, read in place: every maths textbook PDF that books.py finds (Classes 5 to 10). Scanned, damaged or unreadable
books are skipped and listed in eval/books.csv.
Text is copied as printed: Nudi font codes become Unicode, and nothing is translated or reworded.
The font of each span says which language it is. In the bilingual books an English problem and the Kannada
block right after it share a pair_id, but only if all their numbers agree; disagreements go to
data/pair_mismatches.csv for a person to look at.
An English-medium book is paired with the Kannada edition by numbering: same class, chapter, exercise and question
(see number_questions), and again only if all the numbers agree.
"""
import re
from collections import Counter
from pathlib import Path

import pandas as pd
import pymupdf

from books import CHAPTER_OFFSET, Book, chapter, find_books
from nudi import to_unicode

ROOT = Path(__file__).resolve().parent
NO_IMAGES = pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES  # decoding pictures is most of the parsing time
MARKER = re.compile(r"^\s*(\d{1,2}\s*[.)]|\(\s*(?:\d{1,2}|[a-zA-Z]|[ivx]+)\s*\)|[a-hA-H]\s*[.)])\s+")
ASKS = re.compile(r"\?|ಕಂಡುಹಿಡಿಯಿರಿ|ಕಂಡು ಹಿಡಿಯಿರಿ|ಲೆಕ್ಕ ?ಹಾಕಿ|\b(?:Find|Calculate)\b")
ASKS_EN = re.compile(r"\?|\b(?:find|calculate)\b", re.I)  # English-medium books often ask mid-sentence: "..., find the LCM"
NUMBER = re.compile(r"\d+(?:,\d+)*(?:\.\d+)?")
MIN_UNICODE = 0.7  # a book is skipped if less of its Kannada than this becomes Unicode
KN, EN = re.compile(r"[ಀ-೿]"), re.compile(r"[A-Za-z]")


CLOCK = re.compile(r"(\d{1,2})[.:](\d\d)(?=\s*[AP]M)")
FIGURE = re.compile(r"ಚಿತ್ರ|ಕೋಷ್ಟಕ|ಗ್ರಿಡ್|\b(?:figure|picture|image|table|grid|shown|given below)s?\b", re.I)
LEFTOVER = re.compile(r"[À-ÖØ-öø-ÿµ\ufffd]")  # font codes that did not convert


# Headings that place a question. "Set" is the unnumbered exercise heading of Classes 6 to 8, "Figure it Out" in English.
SECTION = re.compile(r"(\d{1,2})\.(\d{1,2})\s+\D")
EXERCISE = re.compile(r"(?:ಅಭ್ಯಾಸ|exercise)\s*(A?)\s*(\d{1,2}\.\d{1,2})\b.{0,15}", re.I)
EXAMPLE = re.compile(r"(?:\?\s*)?(?:ಉದಾಹರಣೆ|example)\s*(\d{1,2})\b", re.I)
SET = re.compile(r"(?:\?\s*)?(?:ಲೆಕ್ಕಾಚಾರ ಮಾಡಿ|ಕಂಡು ?ಹಿಡಿಯಿರಿ|figure it out)\s*[.:]?", re.I)
HEADING_SIZE = 13.6  # points; body text is 11 to 13


def heading(row: dict) -> tuple[str, str] | None:
    """What a row tells us about where we are in the book: ("section" | "small section" | "exercise" |
    "example" | "set", number). A small section is in body-size type, so it may just be a measurement."""
    t, big = row["text"], row["size"] >= HEADING_SIZE
    if m := EXERCISE.fullmatch(t):
        return "exercise", m[1].upper() + m[2]
    if m := EXAMPLE.match(t):
        return "example", m[1]
    if SET.fullmatch(t) and (big or row["lang"] == "en"):
        return "set", ""
    if len(t) < 90 and (m := SECTION.match(t)):
        return "section" if big else "small section", f"{m[1]}.{m[2]}"
    return None


def number_questions(blocks: list[dict], offset: int = 0) -> None:
    """Give each block its "ref", the same in both editions: "ex 1.2/q3", "1.5/set 2/q4(a)" or "1/example 3". None if unknown.
    Only headings and question numbers are read, never the wording, and no model is used."""
    chap, sec, sets, box, q = 0, 0, 0, None, None

    def move(kind, n):
        nonlocal chap, sec, sets, box, q
        if "section" in kind:
            c, s = map(int, n.split("."))
            c += offset
            follows = ((c, s) == (chap, sec + 1) or s == 1 and (c == chap + 1 or chap == 0 < c) if kind == "small section" else
                       c == chap and s > sec or (chap == 0 or 0 < c - chap <= 2) and s <= 3)
            if not follows:
                return  # a measurement, not the next section
            chap, sec, sets, box = c, s, 0, None
        elif kind == "exercise":
            box = f"ex {n}"
            if n[0] != "A" and int(n.split(".")[0]) != chap:
                chap, sec = int(n.split(".")[0]), 0
        elif kind == "set":
            sets += 1
            box = f"{chap}.{sec}/set {sets}"
        else:
            box = None
        q = None

    for b in blocks:
        b["ref"] = None
        for kind, n in (h for i, h in b["heads"] if i == 0):
            move(kind, n)
            if kind == "example" and chap:
                b["ref"] = f"{chap}/example {n}"
        mark = re.sub(r"\W", "", b["marker"]).lower()
        if box and mark.isdigit() and int(mark) > (q or 0):
            q = int(mark)
            b["ref"] = f"{box}/q{q}"
        elif box and q and mark and not mark.isdigit():
            b["ref"] = f"{box}/q{q}({mark})"
        for kind, n in (h for i, h in b["heads"] if i > 0):
            move(kind, n)


def pair_editions(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """Pair English-medium problems with the Kannada edition by (class, ref). Returns the problems with new pair ids,
    and the pairs whose numbers disagree. A ref that is used twice in a book is ambiguous and is left out."""
    df = df.copy()
    chap = df["ref"].str.extract(r"(\d+)")[0]
    parts = df[df["book"] == "kannada"].assign(chap=chap).groupby(["class", "chap"])["part"].nunique()
    restart = {c for (c, _), n in parts.items() if n > 1}  # classes whose Part 2 starts again at chapter 1
    key = [(c, p if c in restart else 0, r) for c, p, r in zip(df["class"], df["part"], df["ref"])]
    sides = {}
    for book in ("kannada", "english"):
        s = pd.Series(df.index, index=pd.MultiIndex.from_tuples(key))[((df["book"] == book) & df["ref"].notna()).to_numpy()]
        sides[book] = s[~s.index.duplicated(keep=False)]
    nxt, bad = int(df["pair_id"].max()) + 1 if df["pair_id"].notna().any() else 1, []
    for k in sides["english"].index.intersection(sides["kannada"].index):
        e, n = sides["english"][k], sides["kannada"][k]
        if set(numbers(df.at[e, "text"])) == set(numbers(df.at[n, "text"])):  # one edition may repeat a number
            df.loc[[e, n], "pair_id"] = nxt
            nxt += 1
        else:
            bad.append({"part": df.at[e, "part"], "pdf_page": df.at[e, "pdf_page"], "en": df.at[e, "text"], "kn": df.at[n, "text"]})
    return df, bad


def numbers(text: str) -> Counter:
    text = CLOCK.sub(lambda m: f"{int(m[1])} {m[2]}", text)  # 06:15 PM and 6.15 PM are the same time
    return Counter(n.replace(",", "") for n in NUMBER.findall(text))


def _row_text(spans) -> str:
    """Join spans left to right. Neighbouring Nudi spans are merged first: a letter can be split across them."""
    runs = []
    for s in spans:
        kind = "nudi" if "Nudi" in s["font"] else "rupee" if "Rupee" in s["font"] else "latin"
        if runs and runs[-1][0] == kind:
            runs[-1][1] += s["text"]
        else:
            runs.append([kind, s["text"]])
    conv = {"nudi": to_unicode, "rupee": lambda t: t.replace("`", "₹"), "latin": lambda t: t}
    text = "".join(conv[k](t) for k, t in runs)
    return re.sub(r"\s+", " ", re.sub(r"[\ue000-\uf8ff]", " ", text)).strip()


def drawn_maths(page) -> list[tuple[float, float, float]]:
    """(x, top, bottom) of root signs and fraction bars, which the books draw as line art: the text alone would read √3 as 3."""
    out = []
    for d in page.get_drawings():
        r, lines = d["rect"], [i for i in d["items"] if i[0] == "l"]
        if len(lines) != len(d["items"]) or not lines or r.width > 80:
            continue
        a, b = lines[0][1:]
        flat = abs(a.y - b.y) < 0.2
        if flat and len(lines) >= 5 and 8 < r.height < 30 and abs(a.y - r.y0) < 1 and abs(lines[1][2].y - r.y1) < 4:
            out.append((r.x0, r.y0, r.y1))
        elif flat and len(lines) == 1 and 4 < r.width < 25:
            out.append((r.x0, r.y0, r.y1))
    return out


def page_rows(page) -> list[dict]:
    """Visual rows of a page in reading order, without the rotated watermark and the page number."""
    rows = []
    for block in page.get_text("dict", flags=NO_IMAGES)["blocks"]:
        for line in block.get("lines", []):
            spans = [s for s in line["spans"] if s["text"]]
            if not spans or abs(line["dir"][1]) > 0.01 or not "".join(s["text"] for s in spans).strip():
                continue
            x0, y0, x1, y1 = line["bbox"]
            base = max(spans, key=lambda s: len(s["text"]))["origin"][1]
            if y0 > page.rect.height * 0.93:
                continue
            prev = rows[-1] if rows else None
            if prev and abs(prev["base"] - base) < 3 and x0 >= prev["x1"] - 3 and x0 - prev["x1"] < 60:
                prev["spans"] += [{"font": "gap", "text": " "}] + spans
                prev["x1"] = x1
            else:
                prev = {"x0": x0, "x1": x1, "base": base, "spans": spans, "raised": False}
                rows.append(prev)
            # digits above or below the line are a fraction or a power; as flat text 1/3 would read "31"
            prev["raised"] |= any(re.search(r"\d", s["text"]) and abs(s["origin"][1] - base) > 1.5 for s in spans)
    out = []
    for r in rows:
        text = _row_text(r["spans"])
        kn, en = len(KN.findall(text)), len(EN.findall(text))
        r.update(text=text, size=max(s.get("size", 0) for s in r["spans"]), lang="kn" if kn > en else "en" if en else None,
                 broken=r["raised"] or any("SHREE" in s["font"] for s in r["spans"]) or bool(LEFTOVER.search(text)))
        if text:
            out.append(r)
    return out


def page_blocks(page) -> list[dict]:
    """Group rows into paragraphs: a new one starts at a question marker, a language change or a wide gap."""
    blocks, cur = [], None
    for r in page_rows(page):
        if r["lang"] is None and not MARKER.match(r["text"] + " "):
            # Bare digits: a stacked fraction or a table cell. The paragraph around it may have lost a number.
            if cur and -25 < r["base"] - cur["base"] < 25:
                cur["broken"] = True
            continue
        marker = MARKER.match(r["text"] + " ")
        gap = r["base"] - cur["base"] if cur else 0
        new = (cur is None or marker or (r["lang"] and cur["lang"] and r["lang"] != cur["lang"])
               or not 0 < gap < 24 or r["x0"] > cur["x1"])
        if new:
            cur = {"lang": r["lang"], "text": r["text"], "broken": False, "x1": 0, "rows": [],
                   "marker": marker[1] if marker else "", "heads": []}
            blocks.append(cur)
        else:
            cur["text"] += " " + r["text"]
            cur["lang"] = cur["lang"] or r["lang"]
        if h := heading(r):
            cur["heads"].append((len(cur["rows"]), h))
        cur["rows"].append((r["x0"], r["x1"], r["base"]))
        cur["base"], cur["x1"] = r["base"], max(cur["x1"], r["x1"])
        cur["broken"] |= r["broken"]
    for b in blocks:
        b["text"] = MARKER.sub("", b["text"] + " ").strip()
    # line art is slow to read, so look only on pages with a possible problem
    if any(not b["broken"] and is_problem(b["text"], ASKS_EN if b["lang"] == "en" else ASKS) for b in blocks):
        for x, top, bottom in drawn_maths(page):
            for b in blocks:
                b["broken"] |= any(x0 - 8 <= x <= x1 + 2 and top < base and bottom > base - 8 for x0, x1, base in b["rows"])
    return [b for b in blocks if b["text"]]


def is_problem(text: str, asks: re.Pattern = ASKS) -> bool:
    """A word problem: has a number, asks something, and is mostly words."""
    letters = len(KN.findall(text)) + len(EN.findall(text))
    return (bool(numbers(text)) and bool(asks.search(text)) and 45 <= len(text) <= 700
            and letters > 0.55 * len(text.replace(" ", "")) and "___" not in text and "□" not in text)


def check(doc, medium: str = "kannada") -> dict:
    """Can this book be read? Counts pages with text, and the share of its Kannada that becomes Unicode Kannada.
    An English book has no Kannada to check, so there we look for the commonest English words instead."""
    if medium == "english":
        texts = [page.get_text() for page in doc]
        with_text, words = sum(bool(t.strip()) for t in texts), re.findall(r"[a-z]+", " ".join(texts).lower())
        why = ("scanned: too few pages have text" if with_text < 0.5 * len(doc) else "its English text is not readable"
               if sum(w in ("the", "of", "and", "is", "a", "to", "in") for w in words) < 0.08 * len(words) else "")
        return {"pages": len(doc), "pages_with_text": with_text, "skipped": why}
    with_text = good = bad = 0
    for page in doc:
        rows = page_rows(page)
        with_text += bool(rows)
        for r in rows:
            for s in r["spans"]:
                if "SHREE" in s["font"]:  # a second legacy font, which nudi.py does not cover
                    bad += len(s["text"].replace(" ", ""))
                elif "Nudi" in s["font"]:
                    t = to_unicode(s["text"])
                    good, bad = good + len(KN.findall(t)), bad + len(LEFTOVER.findall(t))
                else:
                    good += len(KN.findall(s["text"]))
    share = good / max(1, good + bad)
    why = ("scanned: too few pages have text" if with_text < 0.5 * len(doc) else
           "its Kannada does not convert to Unicode" if share < MIN_UNICODE else "")
    return {"pages": len(doc), "pages_with_text": with_text, "unicode_share": share, "skipped": why}


def extract_book(book: Book, doc, first_pair: int = 1) -> tuple[list[dict], list[dict]]:
    """(problems, pairs whose numbers disagree) of one book. Bilingual books give pairs, the others single problems."""
    rows, bad, blocks, pair = [], [], [], first_pair - 1
    for n, page in enumerate(doc, start=1):
        if chapter(*book.key, n):
            blocks += [b | {"page": n} for b in page_blocks(page)]
    number_questions(blocks, CHAPTER_OFFSET.get(book.key, 0))

    def add(b, pair_id=None):
        rows.append({"lang": b["lang"], "class": book.cls, "book": book.medium, "part": book.part, "pdf_page": b["page"],
                     "pair_id": pair_id, "needs_figure": bool(FIGURE.search(b["text"])), "text": b["text"], "ref": b["ref"]})

    if book.medium != "bilingual":
        for b in blocks:
            if b["lang"] == ("kn" if book.medium == "kannada" else "en") and not b["broken"] and is_problem(
                    b["text"], ASKS_EN if book.medium == "english" else ASKS):
                add(b)
        return rows, bad
    for e, k in zip(blocks, blocks[1:]):
        if not (e["lang"] == "en" and k["lang"] == "kn" and k["page"] - e["page"] <= 1
                and is_problem(e["text"]) and not e["broken"] and not k["broken"]):
            continue
        if numbers(e["text"]) == numbers(k["text"]):
            pair += 1
            add(e, pair)
            add(k, pair)
        else:
            bad.append({"part": book.part, "pdf_page": e["page"], "en": e["text"], "kn": k["text"]})
    return rows, bad


def extract(books: list[Book] | None = None) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(problems, number mismatches, one line per book)."""
    rows, bad, report = [], [], []
    for book in books or find_books():
        line = {"book": str(book), "medium": book.medium, "class": book.cls, "part": book.part}
        try:
            doc = pymupdf.open(book.path)
            line |= check(doc, book.medium)
        except Exception as e:  # a damaged file must not stop the others
            report.append(line | {"pages": 0, "skipped": f"cannot be opened: {type(e).__name__}"})
            continue
        report.append(line)
        if not line["skipped"]:
            r, b = extract_book(book, doc, 1 + max((x["pair_id"] or 0 for x in rows), default=0))
            rows, bad = rows + r, bad + b
    df = pd.DataFrame(rows).drop_duplicates(["lang", "text"])
    both = df.groupby("pair_id")["lang"].transform("nunique")
    df = df[df.pair_id.isna() | (both == 2)].reset_index(drop=True)
    df["pair_id"] = df["pair_id"].astype("Int64")
    df, more = pair_editions(df)
    bad += more
    df.insert(0, "id", range(1, len(df) + 1))
    return df, pd.DataFrame(bad), pd.DataFrame(report)


if __name__ == "__main__":
    problems, mismatches, report = extract()
    (ROOT / "data").mkdir(exist_ok=True)
    problems.to_csv(ROOT / "data" / "problems.csv", index=False)
    mismatches.to_csv(ROOT / "data" / "pair_mismatches.csv", index=False)
    found = problems.groupby(["book", "class", "part"]).size()
    report["problems"] = [int(found.get(k, 0)) for k in zip(report["medium"], report["class"], report["part"])]
    report.to_csv(ROOT / "eval" / "books.csv", index=False)
    print(report.drop(columns=["medium", "class", "part"]).to_string(index=False))
    print(f"{len(problems)} problems, {problems.pair_id.nunique()} pairs, "
          f"{problems.loc[problems.book == 'english', 'pair_id'].nunique()} of them between editions; {len(mismatches)} held back because their numbers disagree")
