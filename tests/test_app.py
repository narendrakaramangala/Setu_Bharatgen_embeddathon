"""App tests. They run with API calls off, so they can never spend any of the budget."""
import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

import app
import embed

pytestmark = pytest.mark.skipif(not app.DATA.exists(), reason="run extract.py first")


@pytest.fixture
def at(monkeypatch):
    monkeypatch.delenv("SETU_ALLOW_API", raising=False)
    monkeypatch.setattr(embed.requests, "post", lambda *a, **k: pytest.fail("the app called the API"))
    return AppTest.from_file("../app.py", default_timeout=60).run()


def page(at):
    return " ".join(m.value for m in at.markdown)


def test_opens_with_the_books_own_translation(at):
    assert not at.exception and "The same problem in English" in page(at)
    assert at.text_area[0].disabled


def test_english_to_kannada(at):
    at.sidebar.radio[0].set_value("en").run()
    assert not at.exception and "The same problem in Kannada" in page(at)


def test_class_6_is_never_called_a_translation(at):
    at.sidebar.radio[1].set_value(6).run()
    assert not at.exception
    assert "The closest problem in English" in page(at) and "The same problem" not in page(at)
    assert any("not a translation" in i.value for i in at.info)


def test_word_filter_without_hits(at):
    at.text_input[0].set_value("zzzz").run()
    assert not at.exception and "No problems" in at.warning[0].value


def test_every_pair_is_found_and_shown_first():
    df, vecs = app.load(app.DATA.stat().st_mtime)
    top1 = total = 0
    for i in df.index[df.pair_id.notna()]:
        pair = df.at[i, "pair_id"]
        hits = app.rank(vecs[i], df, vecs, app.OTHER[df.at[i, "lang"]], figures=True)
        top1 += hits.iloc[0]["pair_id"] == pair if hits.iloc[0]["pair_id"] is not app.pd.NA else 0
        total += 1
        assert (hits["pair_id"].head(3) == pair).any()
        shown, same = app.twin_first(hits, pair)
        assert same and shown.iloc[0]["pair_id"] == pair
    assert top1 / total > 0.99
