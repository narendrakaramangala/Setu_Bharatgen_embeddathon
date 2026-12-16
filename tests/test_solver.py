import ast
import json
import sys
from fractions import Fraction as F
from pathlib import Path

import pandas as pd
import pytest

import check_answers
from solver import TOPIC_CASE, Case, Result, route, solve
from topics import load_meta

RIGHT = [  # none of these is a textbook problem
    (Case.ARITH_BASIC, "en", "Ravi had 350 rupees and spent 125 rupees on books. How much money is left?", 225, "rs"),
    (Case.ARITH_BASIC, "en", "There are 12 rows with 15 chairs in each row. How many chairs are there?", 180, ""),
    (Case.ARITH_BASIC, "en", "Each van can carry 8 children. How many vans are needed for 50 children?", 7, ""),
    (Case.ARITH_BASIC, "kn", "ಶಾಲೆಯಲ್ಲಿ ೨೪೫ ಹುಡುಗರು ಮತ್ತು 268 ಹುಡುಗಿಯರು ಇದ್ದಾರೆ. ಒಟ್ಟು ಎಷ್ಟು ಮಕ್ಕಳಿದ್ದಾರೆ?", 513, ""),
    (Case.ARITH_BASIC, "kn", "24 ಮಾವಿನ ಹಣ್ಣುಗಳನ್ನು 6 ಮಕ್ಕಳಿಗೆ ಸಮವಾಗಿ ಹಂಚಿದರೆ ಪ್ರತಿಯೊಬ್ಬರಿಗೆ ಎಷ್ಟು ಸಿಗುತ್ತವೆ?", 4, ""),
    (Case.FRACTIONS, "en", "Meena ate 1/4 of a pizza and her brother ate 2/4. How much did they eat together?", F(3, 4), ""),
    (Case.FRACTIONS, "en", "3 1/2 - 1 1/4 = ?", F(9, 4), ""),
    (Case.FRACTIONS, "kn", "ಒಂದು ರೊಟ್ಟಿಯನ್ನು 8 ಸಮ ಭಾಗ ಮಾಡಿದರೆ, ಅದರ 3 ಭಾಗಗಳು ಎಷ್ಟು ಭಿನ್ನರಾಶಿ?", F(3, 8), ""),
    (Case.FACTORS, "en", "Find the LCM of 4 and 6.", 12, ""),
    (Case.FACTORS, "en", "Which numbers between 1 and 20 are prime numbers?", (2, 3, 5, 7, 11, 13, 17, 19), ""),
    (Case.FACTORS, "kn", "12 ಮತ್ತು 18 ರ ಸಾಮಾನ್ಯ ಅಪವರ್ತನಗಳು ಯಾವುವು?", (1, 2, 3, 6), ""),
    (Case.NEGATIVE, "en", "The temperature was 5 degrees and it dropped by 8 degrees. What is the new temperature?", -3, "deg"),
    (Case.NEGATIVE, "en", "(-4) + (-3) - (+2) = ?", -9, ""),
    (Case.NEGATIVE, "kn", "ಸಮುದ್ರ ಮಟ್ಟದಿಂದ 20 ಮೀಟರ್ ಕೆಳಗೆ ಇರುವುದನ್ನು ಋಣ ಸಂಖ್ಯೆಯಲ್ಲಿ ಹೇಗೆ ಬರೆಯುತ್ತಾರೆ?", -20, "m"),
    (Case.PATTERNS, "en", "What comes next in the pattern 2, 4, 8, 16?", 32, ""),
    (Case.PATTERNS, "en", "What comes next: 1, 1, 2, 3, 5, 8?", 13, ""),
    (Case.PATTERNS, "kn", "1, 3, 6, 10 ಈ ಸಂಖ್ಯಾ ಮಾದರಿಯಲ್ಲಿ ಮುಂದಿನ ಸಂಖ್ಯೆ ಯಾವುದು?", 15, ""),
    (Case.UNITS, "en", "3 kg of sugar costs ₹120. How much will 5 kg cost?", 200, "rs"),
    (Case.UNITS, "en", "A rope is 5 m 50 cm long. A piece of 75 cm is cut. How much rope is left?", 475, "cm"),
    (Case.UNITS, "kn", "3 ಕಿ.ಮೀ. ಎಂದರೆ ಎಷ್ಟು ಮೀಟರ್?", 3000, "m"),
    (Case.UNITS, "kn", "ಒಂದು ಬಕೆಟ್‌ನಲ್ಲಿ 10 ಲೀಟರ್ ನೀರಿದೆ. 500 ಮಿ.ಲೀ. ಲೋಟಗಳಿಂದ ಎಷ್ಟು ಲೋಟ ತುಂಬಬಹುದು?", 20, ""),
    (Case.PERIM_AREA, "en", "A rectangular field is 20 m long and 15 m wide. How much fencing is needed to go around it?", 70, "m"),
    (Case.PERIM_AREA, "en", "Find the area of a rectangular hall whose length is 12 m and breadth is 5 m.", 60, "m2"),
    (Case.PERIM_AREA, "en", "If the perimeter of a square is 20 cm, what is its side?", 5, "cm"),
    (Case.PERIM_AREA, "kn", "4 ಸೆಂ.ಮೀ. ಬಾಹುವಿರುವ ಚೌಕದ ವಿಸ್ತೀರ್ಣ ಎಷ್ಟು?", 16, "cm2"),
    (Case.PERIM_AREA, "kn", "ಚೌಕದ ಸುತ್ತಳತೆ 20 ಸೆಂ.ಮೀ. ಆದರೆ ಅದರ ಬಾಹುವಿನ ಉದ್ದ ಎಷ್ಟು?", 5, "cm"),
    (Case.TIME, "en", "The bus leaves at 9:45 am and reaches at 1:15 pm. How long is the journey?", 210, "min"),
    (Case.TIME, "en", "Ravi reached school at 9:10 am after walking for 25 minutes. At what time did he leave home?", "08:45", "clock"),
    (Case.TIME, "kn", "ಶಾಲೆ ಬೆಳಿಗ್ಗೆ 9 ಗಂಟೆಗೆ ಶುರುವಾಗಿ ಸಂಜೆ 4 ಗಂಟೆಗೆ ಮುಗಿಯುತ್ತದೆ. ಶಾಲೆ ಎಷ್ಟು ಗಂಟೆ ನಡೆಯುತ್ತದೆ?", 420, "min"),
    (Case.ANGLES, "en", "How many degrees are there in a right angle?", 90, "deg"),
    (Case.ANGLES, "kn", "ತ್ರಿಭುಜದ ಎರಡು ಕೋನಗಳು 50° ಮತ್ತು 60°. ಮೂರನೇ ಕೋನ ಎಷ್ಟು?", 70, "deg"),
    (Case.SHAPES, "en", "How many lines of symmetry does a square have?", 4, ""),
    (Case.SHAPES, "kn", "ಆಯತಕ್ಕೆ ಎಷ್ಟು ಸಮಮಿತಿ ರೇಖೆಗಳಿವೆ?", 2, ""),
]
REFUSED = [
    (Case.UNSOLVABLE, "en", "What is 2 + 2?"),
    (Case.ARITH_BASIC, "en", "8 workers build a wall in 6 days. How many days will 4 workers need?"),
    (Case.ARITH_BASIC, "en", "A pen costs ₹10. Ravi buys 5 pens and pays ₹100. How much money is left?"),
    (Case.ARITH_BASIC, "en", "A hall sells 125 plates of food for ₹6250. How many spoons are on each plate?"),
    (Case.ARITH_BASIC, "kn", "8 ಕಾರ್ಮಿಕರು ಒಂದು ಗೋಡೆಯನ್ನು 6 ದಿನಗಳಲ್ಲಿ ಕಟ್ಟುತ್ತಾರೆ. 4 ಕಾರ್ಮಿಕರು ಎಷ್ಟು ದಿನಗಳಲ್ಲಿ ಕಟ್ಟುತ್ತಾರೆ?"),
    (Case.FRACTIONS, "en", "Ravi ate 1/4 of a cake and Sita ate 1/2 of the rest. How much did they eat in total?"),
    (Case.FRACTIONS, "en", "1/0 + 1/2 = ?"),
    (Case.FRACTIONS, "kn", "ಭಿನ್ನರಾಶಿ ಎಂದರೇನು?"),
    (Case.FACTORS, "en", "What is the largest factor of 12?"),
    (Case.FACTORS, "kn", "1 ರಿಂದ 9 ರವರೆಗಿನ ಎಲ್ಲಾ ಸಂಖ್ಯೆಗಳ ಕನಿಷ್ಠ ಸಾಮಾನ್ಯ ಅಪವರ್ತ್ಯ ಯಾವುದು?"),
    (Case.NEGATIVE, "en", "The temperature fell from 5 degrees to 2 degrees. What is the temperature now?"),
    (Case.NEGATIVE, "kn", "ಋಣ ಸಂಖ್ಯೆ ಎಂದರೇನು?"),
    (Case.PATTERNS, "en", "What comes next: 2, 3, 5, 7, 11?"),
    (Case.PATTERNS, "kn", "1, 2 ಈ ಶ್ರೇಣಿಯ ಮುಂದಿನ ಸಂಖ್ಯೆ ಯಾವುದು?"),
    (Case.UNITS, "en", "Ravi has 3 kg of rice and 2 m of cloth. How much does he have in total?"),
    (Case.UNITS, "kn", "ಒಂದು ಚೀಲದಲ್ಲಿ 5 ಕೆ.ಜಿ ಅಕ್ಕಿ ಇದೆ. ಎಷ್ಟು ಅಕ್ಕಿ ಉಳಿದಿದೆ?"),
    (Case.PERIM_AREA, "en", "Fencing costs ₹40 for 1 m. What is the cost of fencing a square of side 5 m around its boundary?"),
    (Case.PERIM_AREA, "kn", "ಚೌಕದ ಸುತ್ತಳತೆ 20 ಸೆಂ.ಮೀ. ಅದರ ವಿಸ್ತೀರ್ಣ ಎಷ್ಟು?"),
    (Case.TIME, "en", "The train arrived at 6:00 pm, 40 minutes late. What time should it have arrived?"),
    (Case.TIME, "kn", "ರೈಲು 6:00 PM ಗೆ ಬಂದಿತು, 40 ನಿಮಿಷ ತಡವಾಗಿ. ಅದು ಎಷ್ಟು ಗಂಟೆಗೆ ಬರಬೇಕಿತ್ತು?"),
    (Case.ANGLES, "en", "Two angles of a triangle are 100° and 90°. Find the third angle."),
    (Case.ANGLES, "kn", "ಕೈವಾರ ಬಳಸಿ 60° ಕೋನವನ್ನು ಹೇಗೆ ರಚಿಸುವುದು?"),
    (Case.SHAPES, "en", "How many squares are in the picture?"),
    (Case.SHAPES, "kn", "ಚಿತ್ರದಲ್ಲಿ ಎಷ್ಟು ತ್ರಿಭುಜಗಳಿವೆ?"),
]


@pytest.mark.parametrize("case,lang,text,value,unit", RIGHT)
def test_solves(case, lang, text, value, unit):
    r = solve(text, lang, case)
    assert (r.value, r.unit) == (value, unit), str(r)
    assert solve(text, lang, case) == r


@pytest.mark.parametrize("case,lang,text", REFUSED)
def test_refuses_with_a_reason(case, lang, text):
    r = solve(text, lang, case)
    assert r.value is None and r.note, str(r)


def test_every_case_is_tested_in_both_languages():
    cases = {(c, l) for c in Case if c.value for l in ("en", "kn")}
    assert {x[:2] for x in RIGHT} == cases and {x[:2] for x in REFUSED} >= cases


def test_route_textbook_topics():
    assert set(TOPIC_CASE) <= set(load_meta()) and not {"Data", "Maps", "Trigonometry"} & set(TOPIC_CASE)
    assert route("Time") is Case.TIME and route("Maps") is Case.UNSOLVABLE and route("unknown") is Case.UNSOLVABLE


def test_route_needs_three_of_the_five_nearest():
    topics = ["Time", "Time", "Data", "Fractions", "Time", "Fractions", "Fractions"]
    assert route(scores=[.9, .8, .7, .6, .5, .4, .3], topics=topics) is Case.TIME
    assert route(scores=[.9, .8, .7, .6, .1, .5, .0], topics=topics) is Case.UNSOLVABLE  # 2, 2, 1


def test_solver_uses_only_the_standard_library():
    tree = ast.parse(Path(check_answers.ROOT, "solver.py").read_text())
    names = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert names <= set(sys.stdlib_module_names)


def test_agrees_compares_across_units():
    ok = check_answers.agrees
    assert ok(Result(F(8100), "m"), "8.1", "km") and not ok(Result(F(8100), "m"), "8.1", "kg")
    assert ok(Result((1, 2)), "1,2") and ok(Result(True), "yes") and not ok(Result(F(1)), "none")


def test_answers_jsonl_lists_disagreements(tmp_path):
    df = pd.DataFrame({"id": [1, 2], "lang": ["en", "en"], "topic": ["Fractions"] * 2, "text": ["1/2 + 1/4 = ?", "1/2 + 1/3 = ?"]})
    path = tmp_path / "answers.jsonl"
    assert "does not exist" in check_answers.check_jsonl(df, path)
    path.write_text("\n".join(json.dumps(x) for x in ({"id": 1, "solvable": True, "answer": "3/4"}, {"id": 2, "solvable": True, "answer": "2/5"})))
    report = check_answers.check_jsonl(df, path)
    assert "| 2 | FRACTIONS | 2/5 | 5/6 |" in report and "| 1 | FRACTIONS |" not in report
