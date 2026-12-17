import books
import get_textbooks as g


def test_every_book_has_a_name_books_py_reads_and_a_checksum():
    names = list(g.DIRECT) + [f"English medium - Class {c:02d} - Mathematics Part {p}.pdf" for c, p in g.JOINED]
    assert len(set(names)) == 24 and all(books.NAME.fullmatch(n) for n in names)
    assert all(len(sha) == 64 for _, sha in g.DIRECT.values())
    assert all(f"{code}{c:02d}" in g.CHAPTERS for code, chapters, _ in g.JOINED.values() for c in chapters)
