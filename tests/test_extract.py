from extract import MARKER, _row_text, is_problem, numbers


def test_numbers_ignore_commas_and_clock_style():
    assert numbers("₹1,17,500 and 2.5 kg") == numbers("2.5 kg ₹117500")
    assert numbers("at 06:15 PM") == numbers("6.15 PM ಗೆ")
    assert numbers("7 people") != numbers("6 ಜನರು")


def test_row_text_merges_split_nudi_letters_and_keeps_latin():
    spans = [{"font": "Nudi01e", "text": "JµÀ"}, {"font": "Nudi01eBold", "text": "ÄÖ "},
             {"font": "Rupee", "text": "`"}, {"font": "Bookman", "text": "500 g"}]
    assert _row_text(spans) == "ಎಷ್ಟು ₹500 g"


def test_is_problem():
    assert is_problem("A school has 36 boxes with 48 books in each. How many books are there?")
    assert not is_problem("Discuss your thoughts about the number 7 in class with your friends.")
    assert not is_problem("5 + 3 = ? 8 + 9 = ? 12 × 4 = ? 256 ÷ 4 = ? 1212 ÷ 6 = ?")


def test_marker():
    assert MARKER.sub("", "(a) Rahul") == MARKER.sub("", "3. Rahul") == "Rahul"
