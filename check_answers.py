"""Check solver.py against answers worked out separately from it. Writes eval/answers_check.md. No API calls.

  data/solver_key.csv   answers for every bilingual Class 5 problem (both languages) and the 44 own-words questions;
                        "none" means there is no single answer in the text, so any answer is wrong
  data/answers.jsonl    optional: one object per line with id, solvable (true/false), answer and, if needed, unit
Only ids and answers are written out, never textbook text.
"""
import json
from fractions import Fraction
from pathlib import Path

import pandas as pd

from embed import embed
from own_words import load_questions
from solver import TOPIC_CASE, UNITS, Case, Result, route, solve
from topics import md_table, with_topics

ROOT = Path(__file__).resolve().parent
KEY, ANSWERS = ROOT / "data" / "solver_key.csv", ROOT / "data" / "answers.jsonl"


def agrees(r: Result, answer, unit: str = "") -> bool:
    """Same value, whatever the unit it is written in. A missing unit in the key counts as the solver's base unit."""
    a = str(answer).strip().lower()
    if r.value is None:
        return a == "none"
    if isinstance(r.value, (bool, str)):
        return a == str(r) or a == r.value
    if isinstance(r.value, tuple):
        return [x.strip() for x in a.split(",")] == [str(x) for x in r.value]
    try:
        value = Fraction(a)
    except ValueError:
        return False
    kind, size = UNITS.get(unit, (None, 1))
    own_kind, own_size = UNITS.get(r.unit, (None, 1))
    return (kind == own_kind or None in (kind, own_kind)) and r.value * own_size == value * (size if kind else own_size if own_kind else 1)


def tally(rows: pd.DataFrame) -> list:
    """Solvable problems, answered, right; and answers given where there is none."""
    has = rows[rows["answer"] != "none"]
    given = has[has["given"]]
    n, k, ok = len(has), len(given), int(given["ok"].sum())
    traps = rows[rows["answer"] == "none"]
    return [len(rows), n, f"{k} ({k / n:.0%})" if n else "0", f"{ok} of {k}" if k else "-", f"{int(traps['given'].sum())} of {len(traps)}"]


HEAD = ["Case", "Problems", "With an answer", "Solver answered", "Right", "Answered when there is no answer"]


def table(rows: pd.DataFrame) -> str:
    return md_table(HEAD, [[c.name, *tally(rows[rows["case"] == c])] for c in Case if (rows["case"] == c).any()] + [["**All**", *tally(rows)]])


def run(items) -> pd.DataFrame:
    out = []
    for id_, text, lang, case, answer, unit in items:
        r = solve(text, lang, case)
        out.append({"id": id_, "lang": lang, "case": case, "answer": answer, "unit": unit, "result": r,
                    "given": r.value is not None, "ok": agrees(r, answer, unit)})
    return pd.DataFrame(out)


def wrong_table(rows: pd.DataFrame) -> str:
    bad = rows[rows["given"] & ~rows["ok"]]
    return md_table(["Problem", "Case", "Key", "Solver", "Rule"], [[r.id, r.case.name, f"{r.answer} {r.unit}".strip(), r.result, r.result.note]
                                                                  for r in bad.itertuples()]) if len(bad) else "None."


def load():
    df = with_topics(pd.read_csv(ROOT / "data" / "problems.csv", dtype={"pair_id": "Int64"}))
    key = pd.read_csv(KEY, keep_default_na=False, dtype=str).set_index("id")
    return df, key


def class5(df, key) -> pd.DataFrame:
    return run((r.id, r.text, r.lang, route(r.topic), *key.loc[str(r.id), ["answer", "unit"]]) for r in df[df["book"] == "bilingual"].itertuples())


def own_words(df, key) -> tuple[pd.DataFrame, pd.DataFrame]:
    q = load_questions()
    scores, topics = embed(q["query"].tolist()) @ embed(df["text"].tolist()).T, df["topic"].tolist()
    routes = [route(scores=s.tolist(), topics=topics) for s in scores]
    langs = [{"en": "en", "kn": "kn"}.get(x, "other") for x in q["lang"]]
    rows = run((r.qid, r.query, lang, c, *key.loc[r.qid, ["answer", "unit"]]) for r, lang, c in zip(q.itertuples(), langs, routes))
    return rows, q.assign(case=routes, right=[TOPIC_CASE.get(t, Case.UNSOLVABLE) for t in q["topic"]])


# The first run on the Class 6 problems, before any rule was written or changed with them in view.
# Every answer it gave was then checked by hand: (problem, solver's answer, right answer).
FIRST_RUN = [(355, "9", "none: a discussion"), (448, "70", "360"), (449, "10", "2520"), (454, "a list of primes", "none: a history passage"),
             (505, "12 m", "12 m"), (514, "20 m", "20 m"), (582, "3", "1"), (592, "-8", "-8")]


def check_jsonl(df: pd.DataFrame, path: Path) -> str:
    if not path.exists():
        return "**Not run: `data/answers.jsonl` does not exist.** Add it and run this script again."
    entries = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
    rows = df.set_index(df["id"].astype(str))
    items = [(e["id"], rows.at[str(e["id"]), "text"], rows.at[str(e["id"]), "lang"], route(rows.at[str(e["id"]), "topic"]), e["answer"], e.get("unit", ""))
             for e in entries if e.get("solvable")]
    if not items:
        return f"{len(entries)} entries, none of them solvable."
    res = run(items)
    return f"{len(entries)} entries, {len(items)} solvable.\n\n{table(res)}\n\nDisagreements:\n\n{wrong_table(res)}"


def main():
    df, key = load()
    five = class5(df, key)
    own, q = own_words(df, key)
    six = df[(df["class"] == 6) & (df["book"] == "kannada")]
    now = run((r.id, r.text, r.lang, route(r.topic), *(key.loc[str(r.id), ["answer", "unit"]] if str(r.id) in key.index else ("not checked", "")))
              for r in six.itertuples())
    now = now[now["given"]]
    yes = q[q["expect_match"] == "yes"]
    no = q[q["expect_match"] == "no"]
    unsure = yes["case"] == Case.UNSOLVABLE
    first_right = sum(a == b for _, a, b in FIRST_RUN)
    out = ["# Checking the rule-based solvers",
           "The solvers in `solver.py` are fixed rules, with no model. The answers in `data/solver_key.csv` were worked out from the problem "
           f"texts by Claude: for Class 5 and the own-words questions before the solvers were written, for Class 6 after the first run. {int((key['reviewed'] == 'yes').sum())} of {len(key)} have been reviewed by a person.",
           "A solver should stay silent when the text has no single answer. The last column counts the times it did not.",
           "## Class 5 bilingual books, both languages (the rules were written with these in view)", table(five),
           "By language:", md_table(["Language"] + HEAD[1:], [[n, *tally(five[five["lang"] == l])] for l, n in (("en", "English"), ("kn", "Kannada"))]),
           "Wrong answers:", wrong_table(five),
           "## Class 6 (not looked at until the rules were frozen)",
           f"On the first run the solvers answered {len(FIRST_RUN)} of {len(six)} problems and got **{first_right} of {len(FIRST_RUN)} right**. "
           "This is the fairest estimate here of how they do on new text, though it is a small sample. Many Class 6 entries are discussions, not problems.",
           md_table(["Problem", "Solver", "Right answer"], FIRST_RUN),
           f"The rules were then corrected. They now answer {len(now)} and get {int(now['ok'].sum())} right, but those problems are no longer unseen.",
           "On 17 December 2026 the rules were run on the books added later. Of 46 answers, Claude judged 37 right and 9 wrong. The rules were then "
           "tightened to refuse those, so there is no unseen score for the rules as they are now.",
           "## Questions in a student's own words, routed by param2-embedding",
           f"A question goes to a solver if at least 3 of its 5 nearest textbook problems share a topic. Of the {len(yes)} maths questions, "
           f"{int((yes['case'] == yes['right']).sum())} got the right case, {int((unsure & (yes['right'] != Case.UNSOLVABLE)).sum())} were left without a solver, and "
           f"{int(((yes['case'] != yes['right']) & ~unsure).sum())} went to the wrong one. Of the {len(no)} other questions, "
           f"{int((no['case'] != Case.UNSOLVABLE).sum())} were sent to a solver. The rules read English and Kannada script, not romanised Kannada.",
           table(own), "Wrong answers:", wrong_table(own),
           "## Cross-check with `data/answers.jsonl`", check_jsonl(df, ANSWERS)]
    path = ROOT / "eval" / "answers_check.md"
    path.write_text("\n\n".join(out) + "\n")
    print(path.read_text())


if __name__ == "__main__":
    main()
