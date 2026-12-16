from language import detect
from own_words import load_questions


def test_the_44_questions():
    q = load_questions()
    wrong = [r.qid for r in q.itertuples() if detect(r.query) != {"mixed": "kn-latn"}.get(r.lang, r.lang)]
    assert not wrong


def test_edge_cases():
    assert detect("12 + 5 = ?") is None
    assert detect("25% of 80") == "en"
    assert detect("ΔABC ಯಲ್ಲಿ AB = 5 cm ಆದರೆ BC ಎಷ್ಟು?") == "kn"
    assert detect("What is the average page size of a large book?") == "en"
