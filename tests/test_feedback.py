from fractions import Fraction as F

import numpy as np
import pandas as pd
import pytest

import feedback
from feedback import SLIPS, contexts, detect_slip, fill, load_bank, operands, operation, pick, values_for, working
from solver import Case, Result, parse_answer, solve


@pytest.mark.parametrize("numbers, correct, child, slip", [
    ((3, 2), 6, 5, "ADD_FOR_MUL"), ((7, 5), 12, 35, "MUL_FOR_ADD"), ((7, 5), 12, 2, "SUB_FOR_ADD"),
    ((350, 125), 225, 475, "ADD_FOR_SUB"), ((24, 6), 4, 144, "MUL_FOR_DIV"), ((24, 6), 144, 4, "DIV_FOR_MUL"),
    ((12, 15), 180, 1800, "PLACE_VALUE"), ((12, 15), 180, 18, "PLACE_VALUE"), (None, 180, 18, "PLACE_VALUE"),
    ((350, 125), 225, -225, "ORDER_SWAP"), ((2, 5), F(2, 5), F(5, 2), "ORDER_SWAP"),
    ((3, 2), 6, 7, "UNKNOWN"), ((3, 2), 6, 6, "UNKNOWN"), (None, 6, 5, "UNKNOWN"),
    ((2, 2), 4, 0, "UNKNOWN")])  # 2 + 2 or 2 × 2: cannot tell
def test_detect_slip(numbers, correct, child, slip):
    assert detect_slip(numbers, correct, child) == slip


@pytest.mark.parametrize("correct, typed, slip", [
    (Result(F(12), "m"), "12 cm", "UNIT_MISS"), (Result(F(8250), "g"), "8.25", "UNIT_MISS"), (Result(F(47), "kg"), "47 ml", "UNIT_MISS"),
    (Result(F(12), "cm"), "120", "PLACE_VALUE"), (Result(F(12), "m"), "೧೨೦ ಮೀಟರ್", "PLACE_VALUE"), (Result(F(8250), "g"), "9 kg", "UNKNOWN")])
def test_detect_slip_with_units(correct, typed, slip):
    assert detect_slip(None, correct, parse_answer(typed)) == slip


def test_note_settles_a_tie():
    assert operation(2, 2, 4) is None and operation(2, 2, 4, "added") == "ADD"
    assert detect_slip((2, 2), Result(F(4), "", "number × amount for each"), 1) == "DIV_FOR_MUL"


@pytest.mark.parametrize("typed, value, unit", [("₹ ೧೬", 16, "rs"), ("2 1/4", F(9, 4), ""), ("8 kg 250 g", F(33, 4), "kg"), ("-3", -3, "")])
def test_parse_answer(typed, value, unit):
    got = parse_answer(typed)
    assert (got.value, got.unit) == (value, unit)


@pytest.mark.parametrize("typed", ["", "no idea", "1/0", "3 or 4"])
def test_parse_answer_refuses(typed):
    assert parse_answer(typed) is None


@pytest.mark.parametrize("text, case, child, slip, shown", [
    ("There are 12 rows with 15 chairs in each row. How many chairs are there?", Case.ARITH_BASIC, "27", "ADD_FOR_MUL", "12 × 15 = 180"),
    ("A rope is 5 m 50 cm long. A piece of 75 cm is cut. How much rope is left?", Case.UNITS, "625 cm", "ADD_FOR_SUB", "550 − 75 = 475 cm"),
    ("Each van can carry 8 children. How many vans are needed for 50 children?", Case.ARITH_BASIC, "400", "MUL_FOR_DIV", "50 = 8 × 6 + 2 → 7"),
    ("Find the area of a rectangular hall whose length is 12 m and breadth is 5 m.", Case.PERIM_AREA, "17", "ADD_FOR_MUL", "12 × 5 = 60 sq m")])
def test_from_problem_to_slip(text, case, child, slip, shown):
    r = solve(text, "en", case)
    numbers = operands(text, case, r)
    assert detect_slip(numbers, r, parse_answer(child)) == slip and working(numbers, r) == shown


def test_bank_is_complete():
    bank = load_bank()
    assert bank["id"].is_unique and set(bank["slip_code"]) == set(SLIPS) and set(bank["kind"]) == {"attempt", "summary"}
    assert set(bank["context"]) <= {"money", "length", "weight", "time", "sharing", "general"}
    every = values_for((1, 2), Result(F(3), "m"), Result(F(4)))
    for r in bank.to_dict("records"):
        assert r["text_en"] and fill(r["text_en"], every) and fill(r["text_kn"], every) is not None, r["id"]
        assert r["kind"] == "summary" or "{correct}" not in r["text_en"] + r["text_kn"], "would give the answer away"
    for slip in SLIPS:
        for kind in ("summary",) if slip == "UNKNOWN" else ("attempt", "summary"):
            assert ((bank["slip_code"] == slip) & (bank["kind"] == kind)).sum() >= 2


def test_fill():
    v = values_for((F(12), F(5, 2)), Result(F(30), "rs"), Result(F(29, 2)))
    assert fill("{a} {b} {child} {correct} {unit}", v) == "12 2.5 29/2 ₹30 ₹"
    assert fill("no placeholders", {}) == "no placeholders"
    assert fill("{a}", values_for(None, Result(F(3)), None)) is None and fill("{what}", v) is None


def test_pick_ranks_by_cosine_and_prefers_kannada():
    bank = pd.DataFrame([["1", "X", "attempt", "general", "", "far"], ["2", "X", "attempt", "general", "", "near {a}"],
                         ["3", "X", "summary", "general", "", "other kind"], ["4", "Y", "attempt", "general", "", "other slip"],
                         ["5", "X", "attempt", "money", "", "rupees"]], columns=["id", "slip_code", "kind", "context", "text_kn", "text_en"])
    vecs, q = np.array([[0.1, 0], [0.9, 0], [1, 0], [1, 0], [1, 0]]), np.array([1, 0])
    fits = {"general"}
    assert pick(bank, vecs, "X", "attempt", q, {"a": "7"}, fits) == {"id": "2", "kn": "", "en": "near 7"}
    assert pick(bank, vecs, "X", "attempt", q, {}, fits)["id"] == "1"  # {a} is not known
    assert pick(bank, vecs, "X", "attempt", q, {}, fits | {"money"})["id"] == "5"
    bank.loc[0, "text_kn"] = "ಕನ್ನಡ"
    assert pick(bank, vecs, "X", "attempt", q, {"a": "7"}, fits)["id"] == "1"
    assert pick(bank, vecs, "Z", "attempt", q, {}, fits) is None


def test_new_kannada_falls_back_to_the_english_vector(monkeypatch):
    monkeypatch.delenv("SETU_ALLOW_API", raising=False)
    bank = load_bank()
    bank["text_kn"] = ""
    before = feedback.bank_vectors(bank)
    bank.loc[0, "text_kn"] = "ಕನ್ನಡ ಹೊಸದು"
    assert np.allclose(feedback.bank_vectors(bank), before) and np.abs(before).sum(axis=1).all()


@pytest.mark.parametrize("text, also", [("A pen costs ₹16. How much do 12 pens cost?", {"money"}), ("A rope is 5 m long.", {"length"}),
                                        ("8 l of oil is equally poured into 4 cans.", {"weight", "sharing"}), ("There are 12 rows.", set())])
def test_contexts(text, also):
    assert contexts(text) == also | {"general"}
