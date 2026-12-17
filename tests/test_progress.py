from datetime import date, datetime, timedelta

import pytest

import progress as pg

DAY = datetime(2026, 12, 17, 10)


@pytest.fixture(autouse=True)
def db(monkeypatch, tmp_path):
    monkeypatch.setattr(pg, "DB", tmp_path / "p.db")


def earned():
    return pg.points(pg.events("fox"))


def test_points_first_try():
    pg.record("fox", "1", "Time", "view_kn", now=DAY)
    assert earned() == 1
    pg.record_attempt("fox", "1", "Time", True, 1, now=DAY)
    assert earned() == 1 + 2 + 5


def test_points_after_a_known_slip():
    pg.record_attempt("fox", "1", "Time", False, 1, "ADD_FOR_MUL", now=DAY)
    assert earned() == 2
    pg.record_attempt("fox", "1", "Time", True, 2, slip_before="ADD_FOR_MUL", now=DAY)
    assert earned() == 2 + 2 + 3 + 3


def test_no_slip_bonus_after_an_unknown_mistake():
    pg.record_attempt("fox", "1", "Time", False, 1, "UNKNOWN", now=DAY)
    pg.record_attempt("fox", "1", "Time", True, 2, slip_before="UNKNOWN", now=DAY)
    assert earned() == 2 + 2 + 3


def test_nothing_is_earned_twice():
    for action, worth in (("view_kn", 1), ("practise_english", 2)):
        before = earned()
        assert pg.record("fox", "1", "Time", action, now=DAY) and not pg.record("fox", "1", "Time", action, now=DAY)
        assert earned() == before + worth
        assert pg.record("fox", "1", "Time", action, now=DAY + timedelta(days=1))
    before = earned()
    for _ in range(3):  # solving the same problem again earns the attempt only
        pg.record_attempt("fox", "1", "Time", True, 1, now=DAY)
    assert earned() == before + 3 * 2 + 5


def test_points_never_go_down():
    last = 0
    for i, ok in enumerate([False, False, True, False, True]):
        pg.record_attempt("fox", str(i), "Time", ok, 1, None if ok else "UNKNOWN", now=DAY)
        assert earned() > last
        last = earned()


def test_players_are_separate():
    assert pg.players() == [] and pg.add_player("  red   fox ") == "red fox" and pg.add_player("red fox") and pg.add_player("  ") == ""
    pg.record("red fox", "1", "Time", "view_kn")
    pg.add_player("owl")
    assert pg.players() == ["owl", "red fox"] and pg.points(pg.events("owl")) == 0


def test_streak_across_days():
    today = date(2026, 12, 17)
    for back in (1, 2, 4):
        pg.record("fox", "1", "Time", "view_kn", now=DAY - timedelta(days=back))
    assert pg.streak(pg.events("fox"), today) == 2  # today is still open
    pg.record("fox", "2", "Time", "view_kn", now=DAY)
    assert pg.streak(pg.events("fox"), today) == 3  # day 4 is cut off by the gap on day 3
    assert pg.streak(pg.events("fox"), today + timedelta(days=2)) == 0 and pg.streak(pg.events("owl"), today) == 0


def test_stars():
    for i in range(4):
        pg.record_attempt("fox", str(i), "Time", True, 1, now=DAY)
    pg.record_attempt("fox", "0", "Time", True, 1, now=DAY)  # the same problem again
    pg.record_attempt("fox", "9", "Fractions", True, 1, now=DAY)
    assert pg.stars(pg.events("fox")) == {}
    pg.record_attempt("fox", "4", "Time", False, 1, "UNKNOWN", now=DAY)
    assert pg.stars(pg.events("fox")) == {}
    pg.record_attempt("fox", "4", "Time", True, 2, now=DAY)
    assert pg.stars(pg.events("fox")) == {"Time": 1}
    for i in range(5, 10):
        pg.record_attempt("fox", str(i), "Time", True, 1, now=DAY)
    assert pg.stars(pg.events("fox")) == {"Time": 2}


@pytest.mark.parametrize("total, level", [(0, 1), (49, 1), (50, 2), (149, 3)])
def test_level(total, level):
    assert pg.level(total) == level


def test_top_slip_and_class_table():
    assert pg.top_slip([]) is None and pg.top_slip(["UNKNOWN", "UNKNOWN", "PLACE_VALUE", None]) == "PLACE_VALUE"
    assert pg.top_slip(["UNKNOWN"]) == "UNKNOWN"
    pg.add_player("fox"), pg.add_player("owl")
    pg.record_attempt("fox", "1", "Time", False, 1, "UNIT_MISS")
    pg.record_attempt("fox", "1", "Time", True, 2)
    fox, owl = pg.class_table(pg.events(), pg.players())
    assert (fox["attempts"], fox["accuracy"], fox["slip"]) == (2, 0.5, "UNIT_MISS") and (owl["attempts"], owl["accuracy"]) == (0, None)


def test_chapters_add_up_over_sessions_and_the_flag_clears():
    where = {"1": (5, "A"), "2": (5, "A"), "3": (5, "B"), "4": (6, "C")}
    checkable = {(5, "A"): 4, (5, "B"): 0, (5, "D"): 2, (6, "C"): 1, (7, "E"): 3}
    table = lambda: {c["chapter"]: c for c in pg.chapter_table(pg.events("fox"), where, checkable)}
    assert table() == {}
    for n in (1, 2, 3):
        pg.record_attempt("fox", "1", "T", False, n, "ADD_FOR_MUL", now=DAY - timedelta(days=3))
    pg.record("fox", "3", "T", "view_kn", now=DAY)
    pg.record("fox", "typed:abc", "T", "view_kn", now=DAY)  # in no chapter
    got = table()
    assert list(got) == ["A", "B", "D"] and (got["A"]["status"], got["A"]["slip"]) == ("Needs attention", "ADD_FOR_MUL")
    assert (got["B"]["status"], got["D"]["status"]) == ("Read only", "Not started")
    for p in ("1", "2", "2"):  # a later session; the same problem counts once
        pg.record_attempt("fox", p, "T", True, 1, now=DAY)
    a = table()["A"]
    assert (a["solved"], a["total"], a["answers"], a["right"], a["status"]) == (2, 4, 6, 3, "Going well")


@pytest.mark.parametrize("right, status", [([], "Not started"), ([0, 0], "Just started"), ([0, 0, 1], "Needs attention"), ([1, 0, 1], "Going well"),
                                           ([0, 0, 0, 1, 1, 1], "Going well"), ([1, 1, 1, 0, 0, 0], "Needs attention")])
def test_status(right, status):
    assert pg.status(right) == status


def test_a_finished_test_is_stored_but_earns_nothing():
    pg.add_player("fox")
    pg.record_attempt("fox", "1", "Time", True, 1, now=DAY)
    before = earned()
    pg.record_test("fox", 3, 5, now=DAY)
    row = pg.class_table(pg.events(), ["fox"])[0]
    assert earned() == before and row["last_test"] == "3 / 5" and row["attempts"] == 1 and row["accuracy"] == 1
