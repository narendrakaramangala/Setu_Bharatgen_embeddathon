"""Mistake feedback. Which mistake was made is decided by fixed rules; param2-embedding only picks the sentence.

detect_slip() compares a wrong answer with what the problem's two numbers give under each operation.
pick() takes the pre-written sentences for that slip from data/feedback_bank.csv, leaves out those about something the
problem does not contain (a money sentence for a problem about litres), and returns the one whose embedding is closest
to the problem's. Nothing is generated: only the placeholders {a} {b} {child} {correct} {unit} are filled.

Run `SETU_ALLOW_API=1 python feedback.py` after editing the bank, to embed the new wording in one call.
"""
import math
import re
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd

from embed import embed, is_cached
from solver import FRAC_RE, QTY_RE, UNITS, Case, Problem, Result, pretty, unique

BANK = Path(__file__).resolve().parent / "data" / "feedback_bank.csv"
SLIPS = ["ADD_FOR_MUL", "MUL_FOR_ADD", "SUB_FOR_ADD", "ADD_FOR_SUB", "MUL_FOR_DIV", "DIV_FOR_MUL", "PLACE_VALUE", "UNIT_MISS",
         "ORDER_SWAP", "UNKNOWN"]  # X_FOR_Y: the child did X where the problem needs Y
SIGN = {"ADD": "+", "SUB": "−", "MUL": "×", "DIV": "÷"}
RULE = [("added", "ADD"), ("subtracted", "SUB"), ("number × amount", "MUL"), ("length × breadth", "MUL"), ("fraction of a number", "MUL"),
        ("shared equally", "DIV"), ("total ÷", "DIV"), ("amount ÷", "DIV"), ("area ÷", "DIV")]


def operation(a, b, correct, note: str = "") -> str | None:
    """Which one operation on a and b gives the right answer. The solver's note settles ties such as 2 + 2 = 2 × 2."""
    fits = {"ADD": a + b == correct, "SUB": abs(a - b) == correct, "MUL": a * b == correct, "DIV": False}
    if a and b:
        big, small = max(a, b), min(a, b)
        fits["DIV"] = correct in (Fraction(a) / b, Fraction(b) / a) or small > 0 and correct in (math.ceil(Fraction(big) / small), big // small)
    said = next((op for start, op in RULE if note.startswith(start)), None)
    if said:
        return said if fits[said] else None
    found = [op for op, ok in fits.items() if ok]
    return found[0] if len(found) == 1 else None


def operands(text: str, case: Case, r: Result) -> tuple[Fraction, Fraction] | None:
    """The problem's two numbers, in units that match the answer (230 cm, not 2.3 m, if the answer is in cm).
    None if the problem does not come down to one operation on two numbers."""
    if case not in (Case.ARITH_BASIC, Case.UNITS, Case.PERIM_AREA, Case.FRACTIONS) or not isinstance(r.value, Fraction):
        return None
    p = Problem(text, "en")
    fracs = [int(m[1] or 0) + Fraction(int(m[2]), int(m[3])) for m in FRAC_RE.finditer(p.t) if int(m[3])]
    if case is Case.FRACTIONS and fracs:
        pair = fracs + [Fraction(x) for x in re.findall(r"\d+", FRAC_RE.sub(" ", p.t))]
    else:
        q, _ = unique(p)
        used = {k: [u for u in _units_in(p) if UNITS[u][0] == k] for k in {x.kind for x in q}}
        kind, size = UNITS.get(r.unit, ("", 1))
        pair = []
        for x in q:
            if x.kind == kind:
                step = size
            elif kind == "area" and x.kind == "length" and r.unit[:-1] in UNITS:
                step = UNITS[r.unit[:-1]][1]
            else:
                step = min((UNITS[u][1] for u in used[x.kind]), default=1)
            pair.append(Fraction(x.value) / step)
    if len(pair) != 2 or operation(*pair, r.value, r.note) is None:
        return None
    return pair[0], pair[1]


def _units_in(p: Problem) -> list[str]:
    return [u for m in QTY_RE.finditer(p.t) for u in UNITS if m.groupdict().get(u)]


def detect_slip(numbers, correct, child, note: str = "") -> str:
    """Name the mistake behind a wrong answer. `numbers` is the problem's two numbers or None; `correct` and `child` are
    numbers, or Results with a unit. UNKNOWN if no rule fits."""
    right, got = (x if isinstance(x, Result) else Result(Fraction(x)) for x in (correct, child))
    if not isinstance(right.value, Fraction) or not isinstance(got.value, Fraction):
        return "UNKNOWN"
    kind, size = UNITS.get(right.unit, ("", 1))
    own_kind, own_size = UNITS.get(got.unit, ("", 1))
    value = got.value * own_size / size if kind and own_kind == kind else got.value
    if kind and got.value == right.value and got.unit and got.unit != right.unit:
        return "UNIT_MISS"  # 12 cm for 12 m
    if kind and not got.unit and any(k == kind and got.value * s == right.value * size and (s / Fraction(size) >= 100 or Fraction(size) / s >= 100)
                                     for k, s in UNITS.values()):
        return "UNIT_MISS"  # 8.25 for 8250 g. A factor of 10 (cm and mm) is read as a place-value slip
    if value == right.value:
        return "UNKNOWN"  # it is right
    if numbers:
        a, b = map(Fraction, numbers)
        op = operation(a, b, right.value, note or right.note)
        swaps = {"ADD": [("SUB_FOR_ADD", [abs(a - b), -abs(a - b)]), ("MUL_FOR_ADD", [a * b])],
                 "SUB": [("ADD_FOR_SUB", [a + b]), ("ORDER_SWAP", [-right.value])],
                 "MUL": [("ADD_FOR_MUL", [a + b]), ("DIV_FOR_MUL", [a / b, b / a] if a and b else [])],
                 "DIV": [("MUL_FOR_DIV", [a * b]), ("ORDER_SWAP", [a / b, b / a] if a and b else [])]}
        for slip, values in swaps.get(op, []):
            if value in values:
                return slip
    if right.value and value in (right.value * 10, right.value / 10):
        return "PLACE_VALUE"
    return "UNKNOWN"


def working(numbers, r: Result) -> str:
    """"12 × 16 = ₹192", or "" if the problem is not one operation on two numbers."""
    op = operation(*numbers, r.value, r.note) if numbers else None
    if not op:
        return ""
    a, b = numbers
    exact = {"ADD": a + b, "SUB": abs(a - b), "MUL": a * b}.get(op)
    if op == "SUB":
        a, b = max(a, b), min(a, b)
    elif op == "DIV":
        if Fraction(a) / b != r.value and (Fraction(b) / a == r.value or b > a):
            a, b = b, a
        exact = Fraction(a) / b
    if exact == r.value:
        return f"{plain(a)} {SIGN[op]} {plain(b)} = {pretty(r)}"
    return f"{plain(a)} = {plain(b)} × {a // b} + {plain(a % b)} → {pretty(r)}"  # with a remainder: 50 = 8 × 6 + 2 → 7


def plain(x) -> str:
    """A number without its unit, as a decimal where that is exact."""
    return pretty(Result(Fraction(x), "m")).removesuffix(" m")


# ---------------- the bank ----------------
def load_bank(path: Path = BANK) -> pd.DataFrame:
    bank = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    return bank.assign(**{c: bank[c].str.strip() for c in bank.columns})


def bank_vectors(bank: pd.DataFrame) -> np.ndarray:
    """One vector per row, from its English and Kannada text. New wording goes out in one batched call; if it cannot be
    sent, the row uses the vector of its English text, or a zero vector (ranked last) if that is new too."""
    full = [f"{e}\n{k}".strip() for e, k in zip(bank["text_en"], bank["text_kn"])]
    try:
        return embed(full)
    except RuntimeError:
        use = [f if is_cached(f) else e if is_cached(e) else None for f, e in zip(full, bank["text_en"])]
        known = [t for t in use if t is not None]
        out = np.zeros((len(use), 2048), np.float32)
        if known:
            out[[i for i, t in enumerate(use) if t is not None]] = embed(known)
        return out


def fill(text: str, values: dict) -> str | None:
    """Put the values into {a} {b} {child} {correct} {unit}. None if the sentence needs something we do not have."""
    names = re.findall(r"\{(\w*)\}", text)
    if any(values.get(n) is None for n in names):
        return None
    return re.sub(r"\{(\w*)\}", lambda m: str(values[m[1]]), text)


def contexts(text: str) -> set[str]:
    """Which contexts a problem belongs to, from its units and words. "general" always fits."""
    p = Problem(text, "en")
    name = {"money": "money", "length": "length", "area": "length", "mass": "weight", "volume": "weight", "time": "time"}
    found = {name[UNITS[u][0]] for u in _units_in(p) if UNITS[u][0] in name} | {"general"}
    return found | ({"money"} if "₹" in p.t else set()) | ({"sharing"} if p.has("share") else set())


def pick(bank: pd.DataFrame, vecs: np.ndarray, slip: str, kind: str, query: np.ndarray, values: dict, fits: set[str]) -> dict | None:
    """The sentence for this slip and these contexts that is closest to the problem, filled in: {"id", "kn", "en"}.
    Once some of the sentences have Kannada, only those are used."""
    rows = []
    for i in np.flatnonzero((bank["slip_code"] == slip) & (bank["kind"] == kind) & bank["context"].isin(fits)):
        r = bank.iloc[i]
        kn, en = fill(r["text_kn"], values), fill(r["text_en"], values)
        if kn or en:
            rows.append((bool(kn), float(vecs[i] @ query), {"id": r["id"], "kn": kn or "", "en": en or ""}))
    return max(rows, key=lambda x: x[:2])[2] if rows else None


def values_for(numbers, correct: Result, child: Result | None) -> dict:
    a, b = map(plain, numbers) if numbers else (None, None)
    unit = {"rs": "₹", "deg": "°", "m2": "sq m", "cm2": "sq cm", "km2": "sq km"}.get(correct.unit, correct.unit)
    return {"a": a, "b": b, "child": pretty(child) if child else None, "correct": pretty(correct), "unit": unit or None}


if __name__ == "__main__":
    rows = load_bank()
    embed([f"{e}\n{k}".strip() for e, k in zip(rows["text_en"], rows["text_kn"])])
    print(f"{len(rows)} sentences embedded, {(rows['text_kn'] != '').sum()} with Kannada.")
