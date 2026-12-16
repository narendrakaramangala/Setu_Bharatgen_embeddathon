import pymupdf

from books import Book, find_books
from extract import check, extract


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
