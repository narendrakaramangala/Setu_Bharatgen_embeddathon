import pymupdf

from books import Book, find_books
import pandas as pd

from extract import check, extract, heading, number_questions, pair_editions


def test_finds_only_textbook_names(tmp_path):
    d = tmp_path / "Kannada medium textbooks X" / "Class 4"
    d.mkdir(parents=True)
    for n in ("Kannada medium - Class 04 - Mathematics Part 2.pdf", "notes.pdf", "Bilingual Kannada-English - Class 05 - Mathematics Part 1.pdf"):
        (d / n).write_bytes(b"")
    assert [b.key for b in find_books(tmp_path)] == [("bilingual", 5, 1), ("kannada", 4, 2)]


def make(path, text):
    doc = pymupdf.open()
    for _ in range(3):
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    doc.save(path)


def test_scanned_unreadable_and_damaged_books_are_reported(tmp_path):
    make(tmp_path / "scan.pdf", "")
    assert "scanned" in check(pymupdf.open(tmp_path / "scan.pdf"))["skipped"]
    make(tmp_path / "latin.pdf", "No Kannada on this page")
    assert "Unicode" in check(pymupdf.open(tmp_path / "latin.pdf"))["skipped"]
    (tmp_path / "bad.pdf").write_bytes(b"not a pdf")
    books = [b for b in find_books() if b.key == ("bilingual", 5, 1)] or [Book(tmp_path / "scan.pdf", "kannada", 5, 1)]
    report = extract([Book(tmp_path / "bad.pdf", "kannada", 5, 1), *books[:1]])[2] if books[0].medium == "bilingual" else None
    assert report is None or ("cannot be opened" in report["skipped"][0] and not report["skipped"][1])


def rows(*items):
    """Blocks as page_blocks makes them, from (heading row or None, question marker)."""
    out = []
    for text, marker in items:
        h = heading({"text": text, "size": 14, "lang": "en"}) if text else None
        out.append({"heads": [(0, h)] if h else [], "marker": marker})
    number_questions(out)
    return [b["ref"] for b in out]


def test_both_editions_get_the_same_refs():
    en = rows(("1.2 Patterns in Products", ""), ("Figure it Out", ""), (None, "1."), (None, "(a)"), (None, "2."),
              ("48.2 kg", ""), ("Figure it Out", ""), (None, "1."), ("EXERCISE 10.2", ""), (None, "4."), ("Example 3 : Find", ""), (None, "1."))
    kn = rows(("1.2 ಗುಣಲಬ್ಧಗಳಲ್ಲಿ ವಿನ್ಯಾಸಗಳು", ""), ("? ಕಂಡುಹಿಡಿಯಿರಿ", ""), (None, "1."), (None, "(a)"), (None, "2."),
              ("48.2 kg", ""), ("ಲೆಕ್ಕಾಚಾರ ಮಾಡಿ", ""), (None, "1."), ("ಅಭ್ಯಾಸ 10.2", ""), (None, "4."), ("ಉದಾಹರಣೆ 3 :", ""), (None, "1."))
    assert en == kn == [None, None, "1.2/set 1/q1", "1.2/set 1/q1(a)", "1.2/set 1/q2", None, None, "1.2/set 2/q1",
                        None, "ex 10.2/q4", "10/example 3", None]


def test_pairing_needs_same_class_ref_and_numbers():
    rows = [("kannada", 7, 1, "1.1/set 1/q1", "A 5"), ("kannada", 7, 2, "1.1/set 1/q1", "B 6"), ("kannada", 9, 1, "ex 1.1/q1", "C 7"),
            ("kannada", 9, 1, "ex 1.1/q2", "D 8"), ("kannada", 9, 1, "ex 1.1/q3", "E 9"), ("kannada", 9, 1, "ex 1.1/q3", "E2 9"),
            ("english", 7, 2, "1.1/set 1/q1", "b 6"), ("english", 9, 1, "ex 1.1/q1", "c 7"), ("english", 9, 1, "ex 1.1/q2", "d 80"),
            ("english", 9, 1, "ex 1.1/q3", "e 9"), ("english", 8, 1, "ex 1.1/q1", "f 7"), ("english", 9, 1, None, "g 7")]
    df = pd.DataFrame(rows, columns=["book", "class", "part", "ref", "text"]).assign(pdf_page=1, pair_id=pd.array([pd.NA] * len(rows), "Int64"))
    out, bad = pair_editions(df)
    assert sorted(g["text"].tolist() for _, g in out.groupby("pair_id")) == [["B 6", "b 6"], ["C 7", "c 7"]]
    assert [b["en"] for b in bad] == ["d 80"]  # same question, different numbers: for a person to check


def test_an_english_medium_book_is_read_and_found(tmp_path):
    folder = tmp_path / "English medium textbooks"
    folder.mkdir()
    doc = pymupdf.open()
    page = doc.new_page()
    for y, size, text in ((80, 16, "EXERCISE 1.1"), (120, 12, "1. Find the HCF of the numbers 96 and 404 and then their LCM."),
                          (160, 12, "2. The sum of two numbers is 27 and the product is 182. Find them.")):
        page.insert_text((72, y), text, fontsize=size)
    doc.save(folder / "English medium - Class 04 - Mathematics.pdf")
    books = find_books(tmp_path)
    assert [b.key for b in books] == [("english", 4, 1)]
    df, _, report = extract(books)
    assert not report["skipped"][0] and df["ref"].tolist() == ["ex 1.1/q1", "ex 1.1/q2"] and set(df["lang"]) == {"en"}
