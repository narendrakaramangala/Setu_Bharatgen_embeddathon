"""Points, streaks and stars, kept in a local SQLite file (data/progress.db). Nicknames only, no personal data.

Every event is one row and is never changed. Points are the sum over the rows, so they can only go up.
"""
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

DB = Path(__file__).resolve().parent / "data" / "progress.db"
POINTS = {"view_kn": 1, "attempt": 2, "first_try_correct": 5, "correct_after_hint": 3, "fixed_slip_bonus": 3, "practise_english": 2}
DAILY = {"view_kn", "practise_english"}  # earned once a day for each problem
ONCE = {"first_try_correct", "correct_after_hint", "fixed_slip_bonus"}  # earned once for each problem
STAR, LEVEL = 5, 50
RECENT, MIN_ANSWERS = 5, 3  # a chapter needs attention if fewer than half of the last 5 answers are right, given at least 3
COLUMNS = ["nickname", "ts", "problem_id", "topic", "action", "correct", "attempt_no", "slip_code"]


def connect() -> sqlite3.Connection:
    db = sqlite3.connect(DB, timeout=10)
    db.execute("CREATE TABLE IF NOT EXISTS players (nickname TEXT PRIMARY KEY)")
    db.execute("CREATE TABLE IF NOT EXISTS events (nickname TEXT, ts TEXT, problem_id TEXT, topic TEXT, action TEXT, "
               "correct INTEGER, attempt_no INTEGER, slip_code TEXT)")
    return db


def clean_nickname(name: str) -> str:
    return " ".join(name.split())[:20]


def add_player(name: str) -> str:
    """Add a nickname and return it as stored. One that is there already is kept."""
    name = clean_nickname(name)
    if name:
        with closing(connect()) as db, db:
            db.execute("INSERT OR IGNORE INTO players VALUES (?)", (name,))
    return name


def players() -> list[str]:
    if not DB.exists():
        return []
    with closing(connect()) as db:
        return [r[0] for r in db.execute("SELECT nickname FROM players ORDER BY nickname COLLATE NOCASE")]


def events(name: str | None = None) -> pd.DataFrame:
    if not DB.exists():
        return pd.DataFrame(columns=COLUMNS)
    with closing(connect()) as db:
        where, args = ("WHERE nickname = ?", (name,)) if name else ("", ())
        return pd.DataFrame(db.execute(f"SELECT {', '.join(COLUMNS)} FROM events {where} ORDER BY rowid", args).fetchall(), columns=COLUMNS)


def record(name: str, problem_id: str, topic: str, action: str, correct: bool | None = None, attempt_no: int | None = None,
           slip_code: str | None = None, now: datetime | None = None, score: int | None = None) -> bool:
    """Store one event; for a finished test, `score` goes in the `correct` column. False if this one was already earned, so reloading or repeating a problem gives nothing."""
    now = now or datetime.now()
    with closing(connect()) as db, db:
        if action in DAILY | ONCE:
            day = now.date().isoformat() + "%" if action in DAILY else "%"
            if db.execute("SELECT 1 FROM events WHERE nickname = ? AND problem_id = ? AND action = ? AND ts LIKE ?",
                          (name, problem_id, action, day)).fetchone():
                return False
        db.execute("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                   (name, now.isoformat(timespec="seconds"), problem_id, topic, action, score if correct is None else int(correct), attempt_no, slip_code))
    return True


def record_attempt(name: str, problem_id: str, topic: str, correct: bool, attempt_no: int, slip: str | None = None,
                   slip_before: str | None = None, now: datetime | None = None):
    """An attempt, and what a right answer earns. `slip_before` is the slip in the attempt just before this one."""
    record(name, problem_id, topic, "attempt", correct, attempt_no, slip, now)
    solved = events(name)
    if correct and not ((solved["problem_id"] == problem_id) & solved["action"].isin(["first_try_correct", "correct_after_hint"])).any():
        record(name, problem_id, topic, "first_try_correct" if attempt_no == 1 else "correct_after_hint", now=now)
        if attempt_no > 1 and slip_before and slip_before != "UNKNOWN":
            record(name, problem_id, topic, "fixed_slip_bonus", now=now)


def record_test(name: str, right: int, total: int, now: datetime | None = None):
    """A finished test. It earns nothing itself: its answers were recorded one by one."""
    record(name, "", "", "test", attempt_no=total, slip_code=None, now=now, score=right)


def points(ev: pd.DataFrame) -> int:
    return int(ev["action"].map(POINTS).fillna(0).sum())


def level(total: int) -> int:
    return total // LEVEL + 1


def streak(ev: pd.DataFrame, today: date | None = None) -> int:
    """Days in a row with any activity, up to today. Today may still be empty without breaking it."""
    today = today or date.today()
    days = {date.fromisoformat(t[:10]) for t in ev["ts"]}
    day = today if today in days else today - timedelta(days=1)
    n = 0
    while day in days:
        n, day = n + 1, day - timedelta(days=1)
    return n


def stars(ev: pd.DataFrame) -> dict[str, int]:
    """One star for every 5 different problems answered correctly in a topic."""
    right = ev[(ev["action"] == "attempt") & (ev["correct"] == 1) & ev["topic"].fillna("").ne("")]
    return {t: int(n) // STAR for t, n in right.groupby("topic")["problem_id"].nunique().items() if n >= STAR}


def top_slip(codes) -> str | None:
    """The most frequent slip. UNKNOWN counts only if nothing else was seen; ties go to the latest."""
    codes = [c for c in codes if isinstance(c, str) and c]
    known = [c for c in codes if c != "UNKNOWN"] or codes
    count = Counter(known)
    return max(reversed(known), key=count.get) if known else None


def class_table(ev: pd.DataFrame, names: list[str]) -> list[dict]:
    out = []
    for n in names:
        mine = ev[ev["nickname"] == n]
        tries, tests = mine[mine["action"] == "attempt"], mine[mine["action"] == "test"]
        out.append({"nickname": n, "last_test": f"{int(tests['correct'].iloc[-1])} / {int(tests['attempt_no'].iloc[-1])}" if len(tests) else "", "attempts": len(tries), "accuracy": float(tries["correct"].mean()) if len(tries) else None,
                    "slip": top_slip(tries["slip_code"]), "stars": stars(mine)})
    return out


def status(right: list, read: int = 0) -> str:
    """How a chapter is going, from the latest answers only, so that a student who improves is no longer flagged."""
    last = right[-RECENT:]
    if not last:
        return "Read only" if read else "Not started"
    if len(last) < MIN_ANSWERS:
        return "Just started"
    return "Needs attention" if sum(last) / len(last) < 0.5 else "Going well"


def chapter_table(ev: pd.DataFrame, where: dict, checkable: dict) -> list[dict]:
    """One student's progress in each chapter, over all sessions. `where` maps a problem id to (class, chapter) and
    `checkable` maps (class, chapter), in book order, to the number of problems whose answer the app can check.
    Chapters not started are listed for the classes the student has used."""
    ev = ev.assign(place=ev["problem_id"].map(where))
    ev = ev[ev["place"].notna()]
    used, out = set(ev["place"]), []
    for place, total in checkable.items():
        if place not in used and not (total and place[0] in {p[0] for p in used}):
            continue
        mine = ev[ev["place"] == place]
        tries = mine[mine["action"] == "attempt"]
        right = tries["correct"].astype(int).tolist()
        read = mine["problem_id"].nunique()
        out.append({"class": place[0], "chapter": place[1], "read": read, "solved": int(tries.loc[tries["correct"] == 1, "problem_id"].nunique()),
                    "total": total, "answers": len(right), "right": sum(right), "slip": top_slip(tries["slip_code"]), "status": status(right, read)})
    return out
