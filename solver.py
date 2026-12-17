"""Rule-based solvers for simple textbook problems, in English and Kannada. Standard library only.

There is no model here: fixed patterns read the numbers, units and keywords, and ordinary arithmetic does the rest, so
the same text always gives the same result. param2-embedding is used in one place only, and not by this file: route()
takes the similarity scores of a typed question and lets its five nearest textbook problems vote on the topic.

  route(...)               -> Case      which solver to use
  solve(text, lang, case)  -> Result    value and unit, or value None and the reason

A solver answers only if the text has exactly the shape it expects and every number in it is accounted for.
"""
import math
import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from fractions import Fraction


class Case(Enum):
    UNSOLVABLE = 0
    ARITH_BASIC = 1
    FRACTIONS = 2
    FACTORS = 3
    NEGATIVE = 4
    PATTERNS = 5
    UNITS = 6
    PERIM_AREA = 7
    TIME = 8
    ANGLES = 9
    SHAPES = 10


TOPIC_CASE = {"Adding and subtracting": Case.ARITH_BASIC, "Multiplying and dividing": Case.ARITH_BASIC,
              "Fractions": Case.FRACTIONS, "Factors, multiples, primes": Case.FACTORS, "Negative numbers": Case.NEGATIVE,
              "Numbers and patterns": Case.PATTERNS, "Length, weight, capacity": Case.UNITS,
              "Perimeter and area": Case.PERIM_AREA, "Time": Case.TIME, "Angles and constructions": Case.ANGLES,
              "Shapes and symmetry": Case.SHAPES}  # Data and Maps have no solver
VOTERS, MIN_VOTES = 5, 3
MAX_SENTENCES = 8


def route(topic: str | None = None, scores=None, topics=None) -> Case:
    """Textbook problem: pass its chapter `topic`. Typed question: pass its similarity `scores` to the textbook
    problems and their `topics`; at least 3 of the 5 nearest must share a topic."""
    if topic is None:
        nearest = sorted(range(len(scores)), key=lambda i: (-scores[i], i))[:VOTERS]
        (topic, votes), = Counter(topics[i] for i in nearest).most_common(1)
        if votes < MIN_VOTES:
            return Case.UNSOLVABLE
    return TOPIC_CASE.get(topic, Case.UNSOLVABLE)


@dataclass(frozen=True)
class Result:
    value: object = None  # Fraction, tuple of ints, bool, "HH:MM" or None
    unit: str = ""        # a key of UNITS, "clock" or "" for a plain number
    note: str = ""        # the rule that was used, or the reason there is no answer

    def __str__(self) -> str:
        v = self.value
        if v is None:
            return "no answer: " + self.note
        if isinstance(v, bool):
            return "yes" if v else "no"
        if isinstance(v, tuple):
            return ", ".join(map(str, v))
        return f"{v} {self.unit}".removesuffix(" clock").strip()


class Refuse(Exception):
    """The text does not have the shape a solver expects."""


# ---------------- reading the text ----------------
# unit: (kind, size in the kind's base unit)
UNITS = {"km": ("length", 1000), "m": ("length", 1), "cm": ("length", Fraction(1, 100)), "mm": ("length", Fraction(1, 1000)),
         "kg": ("mass", 1000), "g": ("mass", 1), "mg": ("mass", Fraction(1, 1000)),
         "l": ("volume", 1000), "ml": ("volume", 1), "rs": ("money", 1),
         "h": ("time", 60), "min": ("time", 1), "s": ("time", Fraction(1, 60)), "deg": ("angle", 1),
         "m2": ("area", 1), "cm2": ("area", Fraction(1, 10000)), "km2": ("area", 1000000)}
_NAMES = [  # longer names first. Latin names must not be followed by another letter.
    ("km2", r"sq(?:uare|\.)?\s*(?:km|kilomet(?:er|re)s?)", r"ಚದರ\s*(?:ಕಿ\.?\s*ಮೀ|ಕಿಲೋಮೀಟರ್)"),
    ("cm2", r"sq(?:uare|\.)?\s*(?:cm|centimet(?:er|re)s?)|cm²", r"ಚದರ\s*(?:ಸೆಂ\.?\s*ಮೀ|ಸೆಂಟಿಮೀಟರ್)"),
    ("m2", r"sq(?:uare|\.)?\s*(?:m|met(?:er|re)s?)|m²", r"ಚದರ\s*ಮೀ(?:ಟರ್)?"),
    ("km", r"km|kilomet(?:er|re)s?", r"ಕಿ\.?\s*ಮೀ|ಕಿಲೋಮೀಟರ್"), ("cm", r"cm|centimet(?:er|re)s?", r"ಸೆಂ\.?\s*ಮೀ|ಸೆಂಟಿಮೀಟರ್"),
    ("mm", r"mm|millimet(?:er|re)s?", r"ಮಿ\.?\s*ಮೀ|ಮಿಲಿಮೀಟರ್"),
    ("kg", r"kg|kilograms?|kilos?", r"ಕೆ\.?\s*ಜಿ|ಕಿ\.?\s*ಗ್ರಾಂ|ಕಿಲೋ\s*ಗ್ರಾಂ"), ("mg", r"mg|milligrams?", r"ಮಿ\.?\s*ಗ್ರಾಂ|ಮಿಲಿ\s*ಗ್ರಾಂ"),
    ("ml", r"ml|millilit(?:er|re)s?", r"ಮಿ\.?\s*ಲೀ|ಮಿಲಿ\s*ಲೀಟರ್"), ("min", r"min|mins|minutes?", r"ನಿಮಿಷ"),
    ("h", r"h|hrs?|hours?", r"ಗಂಟೆ"), ("s", r"sec|seconds?", r"ಸೆಕೆಂಡು?"), ("deg", r"degrees?|°", r"ಡಿಗ್ರಿ"),
    ("rs", r"rupees?|rs", r"ರೂಪಾಯಿ|ರುಪಾಯಿ|ರೂ"),
    ("g", r"g|grams?", r"ಗ್ರಾಂ"), ("l", r"l|lit(?:er|re)s?", r"ಲೀಟರ್|ಲೀ"), ("m", r"m|met(?:er|re)s?", r"ಮೀಟರ್|ಮೀ")]
_UNIT = "|".join(f"(?P<{u}>(?<![a-z])(?:{en})(?![a-z])|(?:{kn}))" for u, en, kn in _NAMES)
UNIT_RE = re.compile(_UNIT)
_NUM = r"\d+(?:\.\d+)?"
QTY_RE = re.compile(rf"(?P<rupee>₹\s*)?(?P<num>{_NUM})(?![\d/])\s*(?:{_UNIT})?")
_VULGAR = {"½": "1/2", "⅓": "1/3", "⅔": "2/3", "¼": "1/4", "¾": "3/4", "⅕": "1/5", "⅛": "1/8", "⅜": "3/8", "⅝": "5/8", "⅞": "7/8"}
_EN_WORDS = {w: i for i, w in enumerate("two three four five six seven eight nine ten eleven twelve".split(), 2)}
_KN_WORDS = {"ಎರಡು": 2, "ಇಬ್ಬರು": 2, "ಮೂರು": 3, "ಮೂವರು": 3, "ನಾಲ್ಕು": 4, "ನಾಲ್ವರು": 4, "ಐದು": 5, "ಆರು": 6, "ಏಳು": 7, "ಎಂಟು": 8,
             "ಒಂಬತ್ತು": 9, "ಹತ್ತು": 10}


def clean(text: str) -> str:
    """Lower case, plain digits, no thousands commas, no invisible joiners, and one kind of minus sign."""
    t = re.sub("[\u200b-\u200d\ufeff]", "", text)
    # "18 km. ಇದೆ": a full stop after a unit ends a sentence only before a capital letter
    t = re.sub(rf"(?i:(\d\s*(?:{re.sub('[?]P<[a-z0-9]+>', '?:', _UNIT)})))\.(?=\s+[^A-Z\s])", r"\1 ", t).lower()
    t = "".join(str(int(c)) if c.isdigit() and not c.isascii() and c not in "²³" else c for c in t)
    t = re.sub("[−–—]", "-", t).replace("’", "'")
    t = re.sub(r"(\d)\s*([" + "".join(_VULGAR) + "])", r"\1 \2", t)
    t = re.sub("[" + "".join(_VULGAR) + "]", lambda m: _VULGAR[m[0]], t)
    t = re.sub(r"(?<![\d,])\d{1,3}(?:,\d{2,3})+(?![\d,])", lambda m: m[0].replace(",", ""), t)
    return re.sub(r"\s+", " ", t).strip()


@dataclass
class Qty:
    value: Fraction  # in the kind's base unit
    kind: str        # "length", "money", ... or "count"
    noun: str        # for a count, the word after it
    start: int
    end: int


def like(a: str, b: str) -> bool:
    """Same noun with a different ending: cow/cows, ಚೀಲ/ಚೀಲಗಳನ್ನು."""
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]:
        n += 1
    return n >= 3 and (n >= min(4, len(a), len(b)) or not a.isascii())  # Kannada stems are short: ಜನರು/ಜನರಿಗೆ


def same(a: Qty, b: Qty) -> bool:
    return a.kind == b.kind and (a.kind != "count" or like(a.noun, b.noun))


def quantities(t: str) -> list[Qty]:
    """Numbers with their units. "3 km 450 m" is one quantity. Years, ages and ordinals are left out."""
    out: list[Qty] = []
    for m in QTY_RE.finditer(t):
        after, before = t[m.end():], t[:m.start()]
        unit = "rs" if m["rupee"] else next((u for u in UNITS if m.groupdict().get(u)), None)
        if unit is None and (re.match(r"(?:st|nd|rd|th)\b|\s*ನೇ", after) or re.match(r"\s*-?\s*(?:years?|ವರ್ಷ)", after)):
            continue
        if unit is None and re.fullmatch(r"(?:19|20)\d\d", m["num"]) and (re.search(r"\bin $", before) or re.match("ರಲ್ಲಿ", after)):
            continue
        kind, size = UNITS.get(unit, ("count", 1))
        value = Fraction(m["num"]) * size
        prev = out[-1] if out else None
        gap = t[prev.end:m.start()].strip() if prev else ""
        joined = not gap or kind == "time" and re.fullmatch(r"(?:ಗಳು|ಗಳ)?\s*(?:and|ಮತ್ತು)?", gap)
        if prev and kind == prev.kind != "count" and kind != "money" and joined and size < prev_size:
            prev.value, prev.end = prev.value + value, m.end()
        else:
            # the next word, or the one after a Kannada possessive: 36 ಪುಸ್ತಕದ ಪೆಟ್ಟಿಗೆ is 36 boxes
            noun = re.match(r"\s*(?:[^\s\d.,?!;:()₹]+ದ )?([^\s\d.,?!;:()₹]*)", after)[1] if kind == "count" else ""
            out.append(Qty(value, kind, noun, m.start(), m.end()))
        prev_size = size
    return out


def number_words(t: str) -> list[int]:
    words = re.split(r"[\s.,?!;:()\"“”]+", t)
    return [n for w in words for n in (_EN_WORDS.get(w) or _KN_WORDS.get(w),) if n]


ASK = {"en": r"how (?:much|many|long|far)|what (?:is|was|will|are|should|mark|time|comes|type|kind|angle|fraction)|which|find |calculate|at what time|in which year|^convert ",
       "kn": r"ಎಷ್ಟು|ಎಷ್ಟ |ಎಷ್ಟಾ|ಕಂಡು ?ಹಿಡಿ|ಯಾವ|ಏನು|ಲೆಕ್ಕ"}
KW = {
    "total": {"en": r"\btotal|altogether|in all(?=[?.,]|$)|\bsum\b|whole day|together|combined", "kn": r"ಒಟ್ಟು|ಇಡೀ|ಮೊತ್ತ"},
    "diff": {"en": r"\bleft\b|remain|how (?:much|many) (?:more|less|fewer|longer|taller|heavier|extra)|difference|removed|was used|change will",
             "kn": r"ಉಳಿ(?!ಸಿ)|ಇನ್ನೂ ಎಷ್ಟು|ಹೋಲಿಸಿದರೆ|ವ್ಯತ್ಯಾಸ|ಎಷ್ಟು ಹೆಚ್ಚು|ಎಷ್ಟು ಕಡಿಮೆ|ತೆಗೆದ|ಬಳಸಲಾಗಿದೆ|ಬಾಕಿ"},
    "left": {"en": r"\bleft\b|remain", "kn": r"ಉಳಿ(?!ಸಿ)|ಬಾಕಿ"},
    "each": {"en": r"\beach\b|\bevery|\bper\b|\bsuch\b", "kn": r"ಪ್ರತಿ|ಪ್ರತೀ|ತಲಾ|ಅಂತಹ"},
    "one": {"en": r"\beach\b|\bevery|\bper\b|\bone\b", "kn": r"ಪ್ರತಿ|ಪ್ರತೀ|ತಲಾ|ಒಂದು|ಒಬ್ಬ"},
    "share": {"en": r"\bequally|\bequal (?:lengths?|amounts?|shares?|numbers?)|\bshare(?! your)|\bsame amount|distribut",
              "kn": r"ಸಮವಾಗಿ|ಸಮಾನ|ಸಮನಾ|ಹಂಚ(?!ಿಕೊಳ್ಳಿ)"},
    "money": {"en": r"money|rupee|₹|\bcosts?\b|price|\bpay\b|\bearn|spend", "kn": r"ಹಣ(?!್)|ಬೆಲೆ|ರೂಪಾಯಿ|ರುಪಾಯಿ|₹|(?:ಎಷ್ಟು|ಒಟ್ಟು) ಗಳಿಸ|ಪಾವತಿ|ಖರ್ಚು|ವೆಚ್ಚ"},
    "need": {"en": r"need|require|arrange", "kn": r"ಬೇಕು|ಬೇಕಾಗ|ಅಗತ್ಯ"},
    "spend": {"en": r"spen[dt]|\bbuys?\b|bought|\bpa(?:id|ys?)\b|\bused?\b|\blost\b|\bgot off\b", "kn": r"ಖರ್ಚು|ಖರೀದಿ|ಪಾವತಿ|ಬಳಸ"},
    "loss": {"en": r"\blost\b|\bgave\b|\bbroken?\b|\bsold\b|\bgot off\b|removed", "kn": r"ಕಳೆದು|ಕೊಟ್ಟ|ಮಾರಿದ|ಒಡೆ|ಇಳಿದ|ತೆಗೆದ"},
    "get": {"en": r"\bgifts?\b|\bgot (?!off)|\bearn|receive|\bfound\b", "kn": r"ಉಡುಗೊರೆ|ಗಳಿಸ|ಪಡೆ|ಸಿಕ್ಕ"},
}


class Problem:
    def __init__(self, text: str, lang: str):
        self.t, self.lang = clean(text), lang
        self.q = quantities(self.t)
        self.words = number_words(self.t)
        self.unit_asked = False  # set when the question names the unit, so tidy() leaves it alone
        # the sentence that asks
        self.parts = [s.strip() for s in re.split(r"(?<=[?!])|(?<=[^\d])\.(?=\s|$)|(?<=\d)\. ", self.t) if s and s.strip()]
        asks = [s for s in self.parts if re.search(ASK[lang], s)]
        marked = [s for s in asks if s.endswith("?")]
        self.asks = [s for s in (marked or asks) if not re.match(r"how (?:would|do|can) ", s)]

    def has(self, key: str, where: str | None = None) -> bool:
        return bool(re.search(KW[key][self.lang], self.t if where is None else where))

    def find(self, en: str, kn: str, where: str | None = None) -> bool:
        return bool(re.search(en if self.lang == "en" else kn, self.t if where is None else where))

    def question(self) -> str:
        if not self.asks and self.parts and self.parts[-1].endswith("?") and len(self.q) == 3:
            return self.parts[-1]  # "16 kg of newspaper, if he paid ₹8 for every 1 kg?"
        if len(self.asks) != 1:
            raise Refuse(f"expected one question, found {len(self.asks)}")
        return self.asks[0]


def number(v, unit="", note="") -> Result:
    return Result(Fraction(v), unit, note)


BASE = {"length": "m", "mass": "g", "volume": "ml", "money": "rs", "time": "min", "angle": "deg", "area": "m2", "count": ""}


# ---------------- arithmetic expressions ----------------
_OPS = {"+": lambda a, b: a + b, "-": lambda a, b: a - b, "×": lambda a, b: a * b, "÷": lambda a, b: a / b}
_TERM = r"(?:\d+ \d+/\d+|\(\s*[+-]?\s*\d+(?:/\d+)?\s*\)|(?<![\d\w)])[+-]?\d+(?:/\d+)?|\d+(?:/\d+)?)"
EXPR_RE = re.compile(rf"{_TERM}(?:\s*[×÷*+-]\s*{_TERM})+")


def to_fraction(s: str) -> Fraction:
    s = re.sub(r"[()]", "", s).strip()
    if re.fullmatch(r"\d+ \d+/\d+", s):
        whole, part = s.split(" ")
        return int(whole) + Fraction(part)
    return Fraction(s.replace(" ", ""))


def expression(t: str, kind: str = "int") -> Result | None:
    """The value of the one written-out sum in the text, such as 4800 ÷ 4 or (-3) + 7, if every number is in it."""
    found = [m for m in EXPR_RE.finditer(t) if kind != "int" or re.search(r"\d\s*(?:[×÷*+]|\s-)\s*\(?[+-]?\d", m[0])]
    if len(found) != 1:
        return None
    text = found[0][0]
    if re.match(r"\s*=\s*\(?\s*[+-]?\s*\d", t[found[0].end():]):
        return None  # the result is printed: a worked example, not a question
    if re.search(r"[+-]\s+$", t[:found[0].start()]):
        return None  # a sign set apart from the first number: "- 3 - (+ 5)"
    inside = [x.lstrip("0") for x in re.findall(r"\d+", text)]
    if any(x.lstrip("0") not in inside and x != "1" for x in re.findall(r"\d+", t.replace(text, " ", 1))):
        return None
    terms, ops, pos = [], [], 0
    while True:
        m = re.compile(rf"\s*({_TERM})").match(text, pos)
        if not m:
            return None
        terms.append(to_fraction(m[1]))
        pos = m.end()
        op = re.compile(r"\s*([×÷*+-])").match(text, pos)
        if not op:
            break
        ops.append(op[1].replace("*", "×"))
        pos = op.end()
    if any(o == "÷" and b == 0 for o, b in zip(ops, terms[1:])):
        raise Refuse("division by zero")
    for level in ("×÷", "+-"):
        i = 0
        while i < len(ops):
            if ops[i] in level:
                terms[i:i + 2] = [_OPS[ops[i]](terms[i], terms[i + 1])]
                ops.pop(i)
            else:
                i += 1
    return number(terms[0], note="worked out the written sum")


# ---------------- 1 and 6: adding, subtracting, multiplying, dividing, with or without units ----------------
def unique(p: Problem) -> tuple[list[Qty], bool]:
    """Drop a quantity repeated in a later sentence, and a count that only says how many amounts are listed."""
    out, repeated = [], False
    for q in p.q:
        if any(q.value == o.value and same(q, o) and re.search(r"[?]|\. ", p.t[o.end:q.start]) for o in out):
            repeated = repeated or q.kind != "count"
        else:
            out.append(q)
    for q in out:
        others = [o for o in out if o is not q]
        if q.kind == "count" and q.value == len(others) >= 2 and len({o.kind for o in others}) == 1 and others[0].kind != "count":
            return others, repeated
    return out, repeated


def clause(p: Problem, pos: int) -> str:
    cuts = [0] + [m.end() for m in re.finditer(r"[.,;?] ", p.t)] + [len(p.t)]
    return next(p.t[a:b] for a, b in zip(cuts, cuts[1:]) if a <= pos < b)


def ratio(p: Problem, q: list[Qty]) -> tuple[Fraction, str]:
    """"5 kg cost ₹73. How much will 10 kg cost?" """
    if p.find(r"\bworkers?\b|\blabourers?\b|\bspeed\b|\bpipes?\b", "ಕೆಲಸಗಾರ|ಕಾರ್ಮಿಕ|ಕೂಲಿ|ವೇಗ"):
        raise Refuse("more of one may mean less of the other")
    for x in q:
        a, b = [o for o in q if o is not x]
        if same(a, b) and not same(a, x):
            break
    else:
        raise Refuse("three numbers that do not form a proportion")
    with_x = [o for o in (a, b) if clause(p, o.start) == clause(p, x.start)]
    known = with_x[0] if len(with_x) == 1 else a  # all in one clause: the quantity asked about comes last
    asked = b if known is a else a
    if known.value == 0:
        raise Refuse("division by zero")
    return x.value * asked.value / known.value, x.kind


def compared(p: Problem, ask: str, q: list[Qty]) -> Fraction | None:
    """"A has 5 more than B." Works out whichever of the two is asked for."""
    m = re.search(r"(more|less|fewer)\b[^.?]*? than (\w+)", p.t) if p.lang == "en" else re.search(r"(\S+)ಗಿಂತ [^.?]*?(ಹೆಚ್ಚು|ಕಡಿಮೆ)", p.t)
    if not m or not re.search(r"\d", m[0] if p.lang == "kn" else p.t[max(0, m.start() - 25):m.start()] + m[0]):
        return None
    more, other = (m[1] == "more", m[2]) if p.lang == "en" else (m[2] == "ಹೆಚ್ಚು", m[1])
    change = [x for x in q if (m.start() - 25 if p.lang == "en" else m.start()) <= x.start < m.end()]
    if len(change) != 1:
        raise Refuse("cannot tell the difference from the amount")
    start = next(x for x in q if x is not change[0])
    asks_other = any(like(other, w) for w in re.split(r"[\s?.,]+", ask))
    return start.value + change[0].value * (1 if more != asks_other else -1)


def arithmetic(p: Problem) -> Result:
    done = expression(p.t)
    if done and p.asks or done and p.t.rstrip(" ?").endswith("="):
        return done
    ask = p.question()
    q, repeated = unique(p)
    if any(f in p.t for f in ("/", "%")) or p.find(r"\bhalf\b|quarter", r"ಅರ್ಧ|ಕಾಲು ಭಾಗ"):
        raise Refuse("has a fraction or percentage")
    born = re.search(r"(?<!\d)((?:19|20)\d\d)(?!\d)", p.t) if p.find(r"which year was \w+ born", r"ಯಾವ ವರ್ಷದಲ್ಲಿ ಜನಿಸಿ") else None
    age = re.search(r"\b(\d{1,2}) (?:years? old|ವರ್ಷ)", p.t)
    if born and age and not q:
        return number(int(born[1]) - int(age[1]), note="year minus age")

    target = None  # the unit asked for
    m = re.search(r"\bin (?:the )?(?:terms of )?([a-z]+)|how many ([a-z]+)|^convert .* to ([a-z]+)", ask) if p.lang == "en" else re.search(r"ಎಷ್ಟು (\S+)|(\S+?)(?:ಗಳಲ್ಲಿ| ನಲ್ಲಿ)", ask)
    for w in (m.groups() if m else ()):
        u = UNIT_RE.match(w or "")
        target = target or (u.lastgroup if u else None)

    def finish(value, kind, note) -> Result:
        if (kind == "count" and value.denominator != 1 and all(x.value.denominator == 1 for x in q)) or kind == "money" and (value * 100).denominator != 1:
            raise Refuse("the result is not a whole number of things or paise")
        if (kind == "money") != p.has("money", ask) and not (kind == "money" and not re.search(r"how many|ಎಷ್ಟು \S+ಗಳಿ", ask)):
            raise Refuse("the question does not ask for what the numbers give")
        if target and kind != "count" and UNITS[target][0] not in (kind, "time"):
            raise Refuse("the question asks for a different unit")
        if target and UNITS[target][0] == kind:
            p.unit_asked = True
            return number(value / UNITS[target][1], target, note)
        return number(value, BASE[kind], note)

    n, kinds = len(q), {x.kind for x in q}
    if n == 0:
        raise Refuse("no numbers to work with")
    if n == 1:
        if q[0].kind not in ("count", "money") and not p.words:
            t2 = target
            if not t2:  # "They thought of it in grams. How much is it?"
                names = [m.lastgroup for m in UNIT_RE.finditer(re.sub(r"\d+\s*\S+", " ", p.t)) if p.find(r"\bin\b|\bonly\b", "ಲ್ಲಿ")]
                names = [u for u in names if UNITS[u][0] == q[0].kind]
                t2 = names[0] if len(set(names)) == 1 else None
            if t2 and UNITS[t2][0] == q[0].kind:
                p.unit_asked = True
                return number(q[0].value / UNITS[t2][1], t2, "changed the unit")
        raise Refuse("only one number")
    each = any(p.has("each", s) and re.search(r"\d", s) for s in re.split(r"(?<=[.,?]) ", p.t) if s != ask and not re.search(ASK[p.lang], s))
    each = each or p.find(r"\bsuch\b", "ಅಂತಹ")
    share = p.has("share")
    if re.search(r"(?:\beach\b|\bevery\b|ಪ್ರತಿ|ತಲಾ)[^?]*\d", ask) and re.search(r"\d[^?]*(?:\beach\b|\bevery\b|ಪ್ರತಿ|ತಲಾ)", p.t) and p.has("total", ask):
        raise Refuse("the amount for each is already given")

    if n == 2 and kinds == {"money"} and p.find(r"notes? of", "ನೋಟು", ask):
        big, small = sorted((x.value for x in q), reverse=True)
        if big % small:
            raise Refuse("does not divide exactly")
        return number(big / small, note="amount ÷ value of one note")
    if n == 2 and share and not p.words:
        a, b = q
        if same(a, b) or a.kind != "count" and b.kind != "count":
            raise Refuse("cannot tell what is shared")
        whole, parts = (a, b) if a.kind != "count" else (b, a) if b.kind != "count" else sorted(q, key=lambda x: -x.value)
        return finish_division(whole, parts, finish)
    if share and len(kinds) == 1 and kinds != {"count"} and len(p.words) == 1:
        if p.has("left"):
            raise Refuse("sharing with some left over")
        return finish(sum(x.value for x in q) / p.words[0], q[0].kind, "total ÷ number of shares")
    if share:
        raise Refuse("sharing, but not one amount and one number of shares")
    if p.words and not all(w == n for w in p.words):
        raise Refuse("has a number written as a word that is not used")
    if n == 2 and not same(*q) and not (kinds == {"count"} and p.has("total", ask) and not each):
        if each:
            return finish(q[0].value * q[1].value, next((x.kind for x in q if x.kind != "count"), "count"), "number × amount for each") \
                if "count" in kinds else _refuse("two measured amounts")
        if p.has("one", ask) and not p.has("left") and "count" in kinds and len(kinds) == 2 and p.has("total"):
            return finish_division(*sorted(q, key=lambda x: x.kind == "count"), finish)
        raise Refuse("two numbers, but no sign of multiplying or dividing")
    if n == 3 and len({x.kind for x in q}) <= 2 and not p.has("diff", ask):
        pairs = [(a, b) for i, a in enumerate(q) for b in q[i + 1:] if same(a, b)]
        if len(pairs) == 1:
            return finish(*ratio(p, q), "proportion")
    if not (len(kinds) == 1):
        raise Refuse("numbers of different kinds")
    kind = q[0].kind
    if n == 2 and p.find(r"how many", r"ಎಷ್ಟು \S+(?:ಗಳು|ಗಳನ್ನು| ತುಂಬ)", ask) and not p.find("between", "ನಡುವೆ", ask) and (each or kind not in ("count", "money")) and not target \
            and not p.has("diff", ask) and not p.has("total", ask):
        big, small = sorted((x.value for x in q), reverse=True)
        if big % small and not p.has("need", ask):
            raise Refuse("does not divide exactly")
        return number(math.ceil(big / small), note="total ÷ size of one, rounded up")
    if each:
        raise Refuse("an amount for each, but not a shape this solver knows")
    if n == 2:
        v = compared(p, ask, q)
        if v is not None and not p.has("diff", ask):
            return finish(v, kind, "comparison")
    if p.has("left", ask) and n > 2:
        value = q[0].value
        for x in q[1:]:
            c = clause(p, x.start)
            if p.has("spend", c) == p.has("get", c):
                raise Refuse("cannot tell whether an amount is added or taken away")
            value += x.value if p.has("get", c) else -x.value
        return finish(value, kind, "start, then add and take away in order")
    if p.has("total", ask) and not p.has("left", ask):
        if repeated or p.has("loss") or (kind == "count" and re.search(r"\b(?:with|of|containing)\b", p.t[q[0].end:q[-1].start])):
            raise Refuse("cannot tell which numbers to add")
        return finish(sum(x.value for x in q), kind, "added")
    if p.has("diff", ask) and n == 2:
        return finish(abs(q[0].value - q[1].value), kind, "subtracted")
    raise Refuse("no word that says which operation to use")


def _refuse(why):
    raise Refuse(why)


def finish_division(whole: Qty, parts: Qty, finish) -> Result:
    if parts.value == 0:
        raise Refuse("division by zero")
    v = whole.value / parts.value
    if whole.kind == "count" and v.denominator != 1:
        return finish(v.numerator // v.denominator, "count", f"shared equally, {whole.value % parts.value} left over")
    return finish(v, whole.kind, "shared equally")


def units(p: Problem) -> Result:
    r = arithmetic(p)
    if not any(x.kind in ("length", "mass", "volume") for x in p.q) and "written sum" not in r.note:
        raise Refuse("no length, weight or capacity")
    return r


# ---------------- 2: fractions ----------------
FRAC_RE = re.compile(r"(?<![\d/])(?:(\d+) )?(\d+)\s*/\s*(\d+)(?![\d/])")


def fractions_(p: Problem) -> Result:
    if any(int(m[3]) == 0 for m in FRAC_RE.finditer(p.t)):
        raise Refuse("zero denominator")
    if p.asks or re.search(r"=\s*\??\s*$", p.t):
        done = expression(p.t, "fraction")
        if done and FRAC_RE.search(p.t):
            return done
    ask = p.question()
    fr = [int(m[1] or 0) + Fraction(int(m[2]), int(m[3])) for m in FRAC_RE.finditer(p.t)]
    rest = [int(x) for x in re.findall(r"\d+", FRAC_RE.sub(" ", p.t))]
    if p.words:
        raise Refuse("has a number written as a word that is not used")
    if p.find(r"\bof (?:the|it|them|what)\b[^.?]*(?:rest|remain|left)|\brest\b|\bremaining\b", "ಉಳಿದ(?!ಿ)"):
        raise Refuse("a fraction of what is left")
    if len(fr) == 2 and not rest:
        if p.find(r"greater|larger|bigger", "ದೊಡ್ಡ", ask) and not p.find("smaller", "ಚಿಕ್ಕ", ask) and fr[0] != fr[1]:
            return number(max(fr), note="compared")
        if p.find("smaller", "ಚಿಕ್ಕ", ask) and fr[0] != fr[1]:
            return number(min(fr), note="compared")
        if p.has("diff", ask) and not p.find(r"\btotal|altogether|together", "ಒಟ್ಟು", ask):
            return number(abs(fr[0] - fr[1]), note="subtracted")
        if p.has("total", ask):
            return number(sum(fr), note="added")
    if len(fr) == 1 and not rest:
        if p.find("simplest|lowest terms|simplify", "ಸರಳ ರೂಪ|ಸಂಕ್ಷಿಪ್ತ") and fr[0] < 1:
            return number(fr[0], note="simplest form")
        if p.has("left", ask) and fr[0] < 1:
            return number(1 - fr[0], note="whole minus the part")
    if len(fr) == 1 and len(rest) == 1 and p.find(r"\d+/\d+ of (?:a |the |₹ ?)?\d+", r"\d+ ?(?:ರ|ರಲ್ಲಿ|ದ) \d+/\d+") and not p.has("left", ask):
        return number(fr[0] * rest[0], note="fraction of a number")
    if not fr and len(rest) == 2 and p.find("equal (?:parts|pieces|slices)", "ಸಮ ?(?:ಭಾಗ|ನಾದ ಭಾಗ)") and p.find("fraction", "ಭಿನ್ನರಾಶಿ", ask) and 0 < rest[1] <= rest[0]:
        part = number(Fraction(rest[1], rest[0]), note="parts out of equal parts")
        return number(1 - part.value, note="parts left") if p.has("left", ask) else part
    people = [x for x in p.q if like(x.noun, "children") or re.match("people|friends|persons|ಮಕ್ಕಳ|ಜನ|ಸ್ನೇಹಿತ", x.noun)]
    if not fr and len(p.q) == 2 == len(rest) and {x.kind for x in p.q} == {"count"} and len(people) == 1 and p.has("share") and not p.has("total", ask) \
            and not p.has("left", ask) and people[0].value:
        other = next(x for x in p.q if x is not people[0])
        return number(other.value / people[0].value, note="shared equally")
    raise Refuse("not two fractions with one operation, or a fraction of a number")


# ---------------- 3: factors, multiples, primes ----------------
def divisors(n: int) -> tuple[int, ...]:
    return tuple(d for d in range(1, n + 1) if n % d == 0)


def is_prime(n: int) -> bool:
    return n > 1 and all(n % d for d in range(2, math.isqrt(n) + 1))


def factors(p: Problem) -> Result:
    nums = [int(x) for x in re.findall(r"(?<![\d.])\d+(?![\d.]*\d)", p.t)]
    n = list(dict.fromkeys(nums))
    if not n or min(n) < 1 or max(n) > 10**6:
        raise Refuse("needs whole numbers from 1 to 10 lakh")
    f, m = p.find("factor|divisor", "ಅಪವರ್ತನ"), p.find("multiple", "ಅಪವರ್ತ್ಯ|ಗುಣಕ")
    lcm, hcf = p.find(r"\blcm\b|\bl\.c\.m", r"ಲ\.? ?ಸಾ\.? ?ಅ"), p.find(r"\bhcf\b|\bgcd\b|\bh\.c\.f", r"ಮ\.? ?ಸಾ\.? ?ಅ")
    common = p.find("common", "ಸಾಮಾನ್ಯ")
    if re.search(r"(?:\bhcf|\blcm)\s*=", p.t) or p.find("using prime factori", "ಅವಿಭಾಜ್ಯ ಅಪವರ್ತನ\\S* (?:ಬಳಸಿ|ಉಪಯೋಗಿಸಿ)") and not (lcm or hcf):
        raise Refuse("a worked example, or asks for a method and not only a result")
    prime = p.find(r"(?<!co-)\bprimes?\b", "(?<!ಸಹ )(?<!ಸಹ-)(?<!ಸಹ)ಅವಿಭಾಜ್ಯ")
    if p.words or p.find("example|some |smallest number|discuss", "ಉದಾಹರಣೆ|ಕೆಲವು|ಚರ್ಚಿಸಿ"):
        raise Refuse("open-ended, or has a number that is not used")
    picky = p.find("how many|largest|greatest|smallest|\\bodd\\b|\\beven\\b|\\bsum\\b|product|except|other than", "ಎಷ್ಟು|ದೊಡ್ಡ|ಚಿಕ್ಕ|ಬೆಸ|ಸಮ ಸಂಖ್ಯೆ|ಮೊತ್ತ|ಗುಣಲಬ್ಧ|ಹೊರತು")
    if lcm != hcf and not common and not prime and len(n) in (2, 3) and len(nums) == len(n) and not f and not m:
        return number(math.lcm(*n) if lcm else math.gcd(*n), note="lowest common multiple" if lcm else "highest common factor")
    if len(n) == 2 and p.find("co-?prime", "ಸಹ[ -]?ಅವಿಭಾಜ್ಯ"):
        return Result(math.gcd(*n) == 1, note="no common factor except 1")
    if common and f and not m:
        if len(n) == 3 and p.find(r"is/is not|\bis \d+ a common factor", "ಅಪವರ್ತನವಲ್ಲ|ಅಪವರ್ತನವೇ"):
            return Result(n[1] % n[0] == 0 == n[2] % n[0], note="divides both")
        if len(n) in (2, 3) and len(nums) == len(n):
            if p.find("highest|greatest|largest|hcf|gcd", "ಗರಿಷ್ಠ|ಮಹತ್ತಮ|ದೊಡ್ಡ"):
                return number(math.gcd(*n), note="highest common factor")
            if p.asks or p.find("list|write", "ಬರೆ|ಪಟ್ಟಿ"):
                return Result(divisors(math.gcd(*n)), note="common factors")
    if p.find("except|exclud|all (?:the )?numbers|from \\d+ to", "ಹೊರತುಪಡಿಸಿ|ಎಲ್ಲಾ? ಸಂಖ್ಯೆಗಳ|ವರೆಗ") and (common or m):
        raise Refuse("about a range of numbers")
    if len(n) in (2, 3) and (common and m and not f and p.find("lowest|least|smallest|first|lcm", "ಕನಿಷ್ಠ|ಲಘುತ್ತಮ|ಚಿಕ್ಕ|ಮೊದಲ")
                             or len(re.findall("every|ಪ್ರತಿ", p.t)) == len(n) == 2 and p.find("together|same day", "ಒಟ್ಟಿಗೆ") and not (f or m or prime)):
        return number(math.lcm(*n), note="lowest common multiple")
    span = len(n) == 2 and p.find(r"from \d+ to \d+|between \d+ and \d+", r"\d+ ?ರಿಂದ \d+ ?(?:ರ ?)?ವರೆಗ|\d+ ಮತ್ತು \d+ ?ರ ನಡುವ")
    if not common and not m:
        if prime and f and len(n) == 1 and n[0] > 1 and not picky:
            left, out = n[0], []
            while left > 1:
                out.append(next(d for d in range(2, left + 1) if left % d == 0))
                left //= out[-1]
            return Result(tuple(out), note="prime factors")
        if f and not prime and len(n) == 1 and not picky and p.find("all|what|list|find|write", "ಎಲ್ಲಾ|ಎಲ್ಲ|ಯಾವು|ಪಟ್ಟಿ|ಬರೆ|ಕಂಡು"):
            return Result(divisors(n[0]), note="factors")
        if prime and not f and span and not picky and not p.find("twin", "ಅವಳಿ"):
            lo, hi = sorted(n)
            return Result(tuple(x for x in range(lo, hi + 1) if is_prime(x)), note="primes in the range")
        if prime and not f and len(n) == 1 and p.find(r"^is \d+ (?:a )?prime", "ಅವಿಭಾಜ್ಯ ಸಂಖ್ಯೆಯೇ"):
            return Result(is_prime(n[0]), note="prime test")
        if len(n) == 2 and not f and p.find(r"is \d+ divisible by \d+", r"\d+ ?(?:ಸಂಖ್ಯೆಯು|ಸಂಖ್ಯೆ|ಯು|ು)? ?\d+ ?ರಿಂದ (?:ನಿಶ್ಶೇಷವಾಗಿ )?ಭಾಗವಾಗುತ್ತದೆಯೇ"):
            return Result(n[0] % n[1] == 0, note="divisibility")
    raise Refuse("not a question about the factors, multiples or primes of given numbers")


# ---------------- 4: negative numbers ----------------
def negative(p: Problem) -> Result:
    if (p.asks or re.search(r"(?:=\s*\??|\?)\s*$", p.t)) and len(p.parts) <= 4 and not re.search(r"\S.*(?:\bexample|ಉದಾಹರಣೆ) ?\d", p.t):
        done = expression(p.t, "signed")
        if done:
            return done
    vals = [int(x.replace(" ", "")) for x in re.findall(r"(?<![\d\w])-?\d+(?![\d.]*\d)", p.t)]
    unit = next((UNIT_RE.match(p.t[m.end():].lstrip()) for m in re.finditer(r"\d+", p.t)), None)
    unit = unit.lastgroup if unit else ""
    if p.words:
        raise Refuse("has a number written as a word that is not used")
    if len(vals) == 1 and vals[0] > 0 and p.find("below (?:sea|the ground|ground|zero)", "ಕೆಳಗೆ|ಕೆಳಗಿನ") and p.find("negative|integer|written|write|represent", "ಋಣ|ಪೂರ್ಣಾಂಕ|ಬರೆಯ"):
        return number(-vals[0], unit, "below zero is negative")
    ask = p.question()
    down, up = p.find(r"dropp|\bfell|\bfalls?\b|decreas|goes down", "ಇಳಿ|ಕಡಿಮೆಯಾ|ಕುಸಿ"), p.find(r"\brose\b|\brises?\b|increas|goes up", "ಏರಿ|ಹೆಚ್ಚಾ")
    if len(vals) == 2 and vals[1] > 0 and down != up and p.find("temperature", "ತಾಪಮಾನ|ಉಷ್ಣಾಂಶ") and not p.has("diff", ask) \
            and not p.find(r"dropp\w* to|fell to|rose to|from -?\d+[^.?]* to ", "(?:ಗೆ|ಕ್ಕೆ) (?:ಇಳಿ|ಏರಿ|ಕುಸಿ)"):
        return number(vals[0] + vals[1] * (1 if up else -1), unit, "start plus or minus the change")
    if len(vals) == 2 and vals[0] != vals[1] and min(vals) < 0:
        big, small = p.find("greater|larger|bigger|warmer", "ದೊಡ್ಡ", ask), p.find("smaller|less|colder", "ಚಿಕ್ಕ", ask)
        if big != small:
            return number(max(vals) if big else min(vals), unit, "compared")
    raise Refuse("not a signed sum, a temperature change, a level below zero or a comparison")


# ---------------- 5: number patterns ----------------
def patterns(p: Problem) -> Result:
    ask = p.question()
    runs = re.findall(r"(?<![\d.])\d+(?:\s*,\s*\d+){2,}", p.t)
    if len(runs) != 1 or not p.find("next|continue|comes after", "ಮುಂದಿನ|ಮುಂದುವರ", ask):
        raise Refuse("not one number sequence with a question about the next number")
    seq = [int(x) for x in re.findall(r"\d+", runs[0])]
    if len(seq) < 4 or re.search(r"\d", p.t.replace(runs[0], "", 1)):
        raise Refuse("needs at least four terms and no other numbers")
    if len(p.words) > 1 or p.words and p.words[0] > 5:
        raise Refuse("has a number that is not used")
    count = p.words[0] if p.words else 1
    if not p.words and p.find("next numbers|next terms|next few", "ಮುಂದಿನ ಸಂಖ್ಯೆಗಳ"):
        raise Refuse("does not say how many terms")

    def extend(step):
        s = list(seq)
        for _ in range(count):
            s.append(step(s))
        return tuple(s[len(seq):])
    d = [b - a for a, b in zip(seq, seq[1:])]
    found = set()
    if len({b - a for a, b in zip(d, d[1:])}) == 1:  # equal steps, or steps that grow equally (squares, triangular numbers)
        found.add(extend(lambda s: 3 * s[-1] - 3 * s[-2] + s[-3]))
    if 0 not in seq and all(seq[1] * a == seq[0] * b for a, b in zip(seq, seq[1:])):
        r = Fraction(seq[1], seq[0])
        found.add(extend(lambda s: s[-1] * r))
    if all(a + b == c for a, b, c in zip(seq, seq[1:], seq[2:])):
        found.add(extend(lambda s: s[-1] + s[-2]))
    if len(found) != 1:
        raise Refuse("no single simple rule fits")
    nxt = found.pop()
    if any(Fraction(x).denominator != 1 for x in nxt):
        raise Refuse("the next term is not a whole number")
    return number(nxt[0], note="next term") if count == 1 else Result(tuple(int(x) for x in nxt), note="next terms")


# ---------------- 7: perimeter and area ----------------
SHAPES = {  # sides, lines of symmetry, English, Kannada
    "square": (4, 4, r"\bsquares?\b", r"ಚೌಕ|ವರ್ಗ(?!ೀ)"), "rectangle": (4, 2, r"rectang", r"ಆಯತ"),
    "equilateral triangle": (3, 3, r"equilateral triangle", r"ಸಮಬಾಹು ತ್ರಿಭುಜ"),
    "isosceles triangle": (3, 1, r"isosceles triangle", r"ಸಮದ್ವಿಬಾಹು ತ್ರಿಭುಜ"),
    "rhombus": (4, 2, r"rhombus", r"ವಜ್ರಾಕೃತಿ"), "regular pentagon": (5, 5, r"regular pentagon", r"ನಿಯಮಿತ ಪಂಚಭುಜ"),
    "regular hexagon": (6, 6, r"regular hexagon", r"ನಿಯಮಿತ ಷಡ್ಭುಜ"), "regular octagon": (8, 8, r"regular octagon", r"ನಿಯಮಿತ ಅಷ್ಟಭುಜ"),
    "triangle": (3, None, r"triangle", r"ತ್ರಿಭುಜ"), "quadrilateral": (4, None, r"quadrilateral", r"ಚತುರ್ಭುಜ"),
    "pentagon": (5, None, r"pentagon", r"ಪಂಚಭುಜ"), "hexagon": (6, None, r"hexagon", r"ಷಡ್ಭುಜ"),
    "octagon": (8, None, r"octagon", r"ಅಷ್ಟಭುಜ")}


def shape_in(p: Problem) -> str:
    t, found = re.sub(r"\bsq(?:uare)? (?:k|c)?m\w*|ಚದರ", " ", p.t), []
    for name, (_, _, en, kn) in SHAPES.items():
        t, n = re.subn(en if p.lang == "en" else kn, " ", t)
        if n:
            found.append(name)
    if len(found) != 1:
        raise Refuse("needs exactly one known shape")
    return found[0]


def perim_area(p: Problem) -> Result:
    ask, shape = p.question(), shape_in(p)
    sides, regular, *_ = SHAPES[shape]
    q, _ = unique(p)
    length = [x.value for x in q if x.kind == "length"]
    area = [x.value for x in q if x.kind == "area"]
    third = p.find("third side", "ಮೂರನೇ ಬಾಹು|ಮೂರನೆಯ ಬಾಹು", ask) and p.words in ([], [2])  # "two sides are ... find the third side"
    if len(length) + len(area) != len(q) or p.words and not third or p.find(r"\bcost|₹|tile|\bpath\b|times|half", "ವೆಚ್ಚ|₹|ಹೆಂಚು|ಟೈಲ್|ಸುತ್ತು|ಅರ್ಧ|ಪಟ್ಟು"):
        raise Refuse("has numbers that are not lengths or areas")
    if p.find(r"\bdraw\b|which (?:has|is|one)|greater|parallelogram", "ಎಳೆಯಿರಿ|ಸಮಾಂತರ ಚತುರ್ಭುಜ|ಯಾವುದು ಹೆಚ್ಚು"):
        raise Refuse("a drawing or a comparison")
    if min(length + area, default=0) <= 0:
        raise Refuse("needs lengths greater than zero")
    P, A = (r"perimeter|fenc|boundary|around", "ಸುತ್ತಳತೆ|ಬೇಲಿ|ಪರಿಧಿ"), (r"\barea\b", "ವಿಸ್ತೀರ್ಣ|ಕ್ಷೇತ್ರಫಲ")
    says_p, says_a = p.find(*P), p.find(*A)
    side = p.find(r"\bside|breadth|width|\blength|how (?:wide|long)", "ಬಾಹು|ಅಗಲ|ಉದ್ದ", ask)
    if says_p == says_a:
        raise Refuse("must be about either perimeter or area")
    # "the perimeter is 20 cm" / "ಸುತ್ತಳತೆ 20 ಸೆಂ.ಮೀ.": the perimeter or area is given, so a side must be asked for
    given = p.find(rf"(?:{(P if says_p else A)[0]})(?:(?!length|breadth|width|side)[^?.\d])* (?:is|=) \d", rf"(?:{(P if says_p else A)[1]})\S* \d")
    if given and not side:
        raise Refuse("gives the perimeter or area and asks for something else")
    find_side = side and (given or not p.find(*(P if says_p else A), ask))
    if not find_side and not length:
        raise Refuse("no side lengths")
    equal = shape == "square" or shape.startswith(("equilateral", "regular"))
    if says_p and not area:
        if equal and len(length) == 1:
            return number(length[0] / sides if find_side else length[0] * sides, "m", "equal sides")
        if shape == "rectangle" and len(length) == 2:
            if not find_side:
                return number(2 * sum(length), "m", "2 × (length + breadth)")
            if max(length) / 2 > min(length):
                return number(max(length) / 2 - min(length), "m", "half the perimeter minus the other side")
        if third and shape == "triangle" and len(length) == 3 and sum(length) > max(length) * Fraction(3, 2):
            return number(2 * max(length) - sum(length), "m", "perimeter minus the other two sides")
        if shape in ("triangle", "isosceles triangle") and len(length) == 3 and not third and not find_side and 2 * max(length) < sum(length):
            return number(sum(length), "m", "sum of the sides")
    if says_a:
        if not find_side and not area:
            if shape == "square" and len(length) == 1:
                return number(length[0] ** 2, "m2", "side × side")
            if shape == "rectangle" and len(length) == 2:
                return number(length[0] * length[1], "m2", "length × breadth")
        if find_side and shape == "rectangle" and len(area) == len(length) == 1:
            return number(area[0] / length[0], "m", "area ÷ the other side")
    raise Refuse("the sides given do not fit the shape")


# ---------------- 8: time ----------------
CLOCK_RE = re.compile(r"(?P<part>ಬೆಳಿಗ್ಗೆ|ಬೆಳಗ್ಗೆ|ಮುಂಜಾನೆ|ಮಧ್ಯಾಹ್ನ|ಸಂಜೆ|ರಾತ್ರಿ)?\s*(?P<h>\d{1,2})(?:[:.](?P<m>\d\d))?\s*(?:(?P<ap>[ap])\.?m\b\.?|(?P<oclock>ಗಂಟೆ(?:ಗೆ|ಯಿಂದ)))?")


def time_(p: Problem) -> Result:
    clocks, t = [], p.t
    for m in reversed(list(CLOCK_RE.finditer(p.t))):
        h, mins, half = int(m["h"]), int(m["m"] or 0), m["ap"]
        if m["part"] and (m["oclock"] or m["m"]) and not half:
            if m["part"] == "ರಾತ್ರಿ" and (h == 12 or h < 6):
                raise Refuse("cannot tell whether it is before or after midnight")
            half = "a" if m["part"] in ("ಬೆಳಿಗ್ಗೆ", "ಬೆಳಗ್ಗೆ", "ಮುಂಜಾನೆ") else "p"
            if m["part"] == "ಮಧ್ಯಾಹ್ನ" and h == 11:
                half = "a"
        if not (m["m"] and not m["part"] or half):
            continue
        if mins > 59 or (half and not 1 <= h <= 12) or h > 23:
            raise Refuse("not a clock time")
        if not half and h < 13:
            raise Refuse("a clock time without am or pm")
        clocks.insert(0, datetime(2000, 1, 1, h % 12 + (12 if half == "p" else 0) if half else h, mins))
        t = t[:m.start()] + " " + t[m.end():]
    ask = p.question()
    spans = quantities(t)
    if p.words or any(x.kind != "time" for x in spans):
        raise Refuse("has a number that is not a time")
    if p.find(r"\blate\b|\bearly\b|\bbefore\b|\bearlier\b|\bago\b|\bslow\b|\bfast\b", "ತಡ|ಮುಂಚೆ|ಮೊದಲು|ಮುನ್ನ|ಹಿಂದೆ"):
        raise Refuse("early, late or before: cannot tell which way to go")
    if len(clocks) == 1 and len(spans) == 1 and p.find("what time|when", "ಎಷ್ಟು ಗಂಟೆ|ಸಮಯ ಎಷ್ಟು|ಎಷ್ಟು ಸಮಯ|ಯಾವ ಸಮಯ", ask):
        start_words = (r"\bstart|\bbeg[iau]n|\bleave|\bleft\b", "ಪ್ರಾರಂಭ|ಶುರು|ಹೊರಟ")
        back = p.find(*start_words, ask) and p.find("finish|\bend|reach|arriv|complet", "ಮುಗಿ|ತಲುಪ|ಕೊನೆಗೊ") \
            and not p.find("finish|\\bend|reach|arriv", "ಮುಗಿ|ತಲುಪ|ಕೊನೆಗೊ", ask)
        gap = timedelta(minutes=float(spans[0].value))
        return Result((clocks[0] - gap if back else clocks[0] + gap).strftime("%H:%M"), "clock", "went back" if back else "went forward")
    if len(clocks) == 2 and not spans and p.find("how long|how much time|how many (?:hours|minutes)", "ಎಷ್ಟು (?:ಗಂಟೆ|ಸಮಯ|ಹೊತ್ತು|ನಿಮಿಷ)", ask):
        gap = clocks[1] - clocks[0]
        return number((gap if gap > timedelta(0) else gap + timedelta(days=1)).seconds // 60, "min", "from one time to the other")
    if not clocks and len(spans) == 1:
        m = re.search(r"how many (hour|minute|second)s?", ask) if p.lang == "en" else re.search(r"ಎಷ್ಟು (ಗಂಟೆ|ನಿಮಿಷ|ಸೆಕೆಂಡ್)", ask)
        if m and p.find(r"how many \w+ (?:are|is|make|do|in)|convert", "ಎಂದರೆ|ಅಂದರೆ|ಸಮ|ಗಳಿವೆ|ಇವೆ|ಆಗುತ್ತ", ask):
            unit = {"h": "h", "m": "min", "s": "s", "ಗ": "h", "ನ": "min", "ಸ": "s"}[m[1][0]]
            return number(spans[0].value / UNITS[unit][1], unit, "changed the unit")
    raise Refuse("not a start time and a duration, two times, or a change of unit")


# ---------------- 9: angles ----------------
def angles(p: Problem) -> Result:
    vals = [x.value for x in p.q if x.kind == "angle"]
    other = [x.value for x in p.q if x.kind != "angle"]
    if p.words and not p.find("two angles|three angles|other two", "ಎರಡು ಕೋನ|ಮೂರು ಕೋನ"):
        raise Refuse("has a number written as a word that is not used")
    turns = re.search(r"(\d+) quarter turns?", p.t) if p.lang == "en" else re.search(r"(\d+) ಕಾಲು (?:ಭಾಗ )?ತಿರುವು", p.t)
    if turns and not vals and len(other) == 1 and p.find("what happens|how many degrees|what angle", "ಏನಾಗು|ಎಷ್ಟು ಡಿಗ್ರಿ|ಯಾವ ಕೋನ"):
        return number(int(turns[1]) * 90, "deg", "quarter turns of 90°")
    ask = p.question()
    known = [(r"right angle", "ಲಂಬ ?ಕೋನ", 90), (r"straight angle", "ಸರಳ ?ಕೋನ", 180), (r"complete (?:angle|turn)|full turn", "ಪೂರ್ಣ ?(?:ಕೋನ|ತಿರುವು)", 360)]
    named = [v for en, kn, v in known if p.find(en, kn)]
    if not p.q and len(named) == 1 and p.find(r"how many degrees|what is the measure", "ಎಷ್ಟು ಡಿಗ್ರಿ|ಅಳತೆ ಎಷ್ಟು", ask):
        return number(named[0], "deg", "size of a named angle")
    hour = re.search(r"(?<!\d)(\d{1,2})(?::00)? ?(?:o'?clock|ಗಂಟೆ)", p.t)
    if hour and 1 <= int(hour[1]) <= 12 and not vals and len(re.findall(r"\d+", p.t.replace(":00", ""))) == 1 and p.find("hands|clock", "ಮುಳ್ಳು|ಗಡಿಯಾರ") and p.find("angle", "ಕೋನ", ask):
        a = int(hour[1]) % 12 * 30
        return number(min(a, 360 - a), "deg", "30° for each hour")
    if vals and not other:
        if len(vals) == 1 and 0 < vals[0] < 360 and p.find("what (?:type|kind) of angle|acute|obtuse", "ಯಾವ (?:ವಿಧದ|ರೀತಿಯ|ಬಗೆಯ) ಕೋನ"):
            v = vals[0]
            return Result("acute" if v < 90 else "right" if v == 90 else "obtuse" if v < 180 else "straight" if v == 180 else "reflex", note="type of angle")
        whole = 180 if p.find("supplement|linear pair|straight line", "ಪರಿಪೂರಕ|ಸರಳ ?ರೇಖೆ|ಸರಳಯುಗ್ಮ") else 90 if p.find(r"complementary|complement of", "(?<!ಪರಿ)ಪೂರಕ") else None
        if whole and len(vals) == 1 and 0 < vals[0] < whole:
            return number(whole - vals[0], "deg", f"the two make {whole}°")
        if not whole and p.find("triangle", "ತ್ರಿಭುಜ") and len(vals) == 2 and sum(vals) < 180 and p.find("third", "ಮೂರನೇ|ಮೂರನೆಯ", ask):
            return number(180 - sum(vals), "deg", "angles of a triangle make 180°")
    raise Refuse("not a named angle, turns, a clock at a full hour, or a missing angle")


# ---------------- 10: shapes ----------------
def shapes(p: Problem) -> Result:
    ask = p.question()
    if re.search(r"\d", re.sub(r"\(.*?\)", "", p.t)) or p.words:
        raise Refuse("has a number that is not used")
    name = shape_in(p)
    sides, lines, *_ = SHAPES[name]
    if p.find("(?:lines?|ax[ei]s) of symmetry", "ಸಮಮಿತಿ ?(?:ಯ )?(?:ರೇಖೆ|ಅಕ್ಷ)|ಸಮಮಿತೀಯ ರೇಖೆ", ask) and p.find("how many", "ಎಷ್ಟು", ask):
        if lines is None:
            raise Refuse("depends on the shape's sides")
        return number(lines, note=f"lines of symmetry of a {name}")
    if p.find(r"how many (?:sides|corners|vertices|angles)\b", "ಎಷ್ಟು (?:ಬಾಹು|ಮೂಲೆ|ಶೃಂಗ|ಕೋನ)", ask):
        return number(sides, note=f"sides of a {name}")
    raise Refuse("not a question about lines of symmetry or the number of sides")


def tidy(r: Result, p: Problem) -> Result:
    """Give a length, weight, capacity or area in a unit the problem uses: the largest that makes a whole number."""
    kind = UNITS.get(r.unit, ("",))[0]
    if p.unit_asked or r.unit != BASE.get(kind) or kind not in ("length", "mass", "volume", "area") or not isinstance(r.value, Fraction):
        return r
    used = {m.lastgroup for m in UNIT_RE.finditer(p.t)}
    used |= {u + "2" for u in used if u + "2" in UNITS}
    sizes = sorted((u for u in used if UNITS[u][0] == kind), key=lambda u: -UNITS[u][1])
    best = next((u for u in sizes if (r.value / UNITS[u][1]).denominator == 1), sizes[-1] if sizes else r.unit)
    return Result(r.value / UNITS[best][1], best, r.note)


def solve(text: str, lang: str, case: Case) -> Result:
    """Never raises for odd text: a Result with value None says why there is no answer."""
    if lang not in ASK:
        return Result(note="only English and Kannada script are supported")
    if case is Case.UNSOLVABLE:
        return Result(note="no solver for this topic")
    p = Problem(text, lang)
    if len(p.parts) > MAX_SENTENCES:
        return Result(note="too long: a passage, not one problem")
    try:
        return tidy(_solve(p, case), p)
    except Refuse as e:
        return Result(note=str(e))


def _solve(p: Problem, case: Case) -> Result:
    match case:
        case Case.ARITH_BASIC:
            return arithmetic(p)
        case Case.FRACTIONS:
            return fractions_(p)
        case Case.FACTORS:
            return factors(p)
        case Case.NEGATIVE:
            return negative(p)
        case Case.PATTERNS:
            return patterns(p)
        case Case.UNITS:
            return units(p)
        case Case.PERIM_AREA:
            return perim_area(p)
        case Case.TIME:
            return time_(p)
        case Case.ANGLES:
            return angles(p)
        case Case.SHAPES:
            return shapes(p)


# ---------------- checking a student's answer ----------------
SHOWN = {"rs": "₹{}", "deg": "{}°", "m2": "{} sq m", "cm2": "{} sq cm", "km2": "{} sq km"}
_NUMBER = r"[+-]?\s*(?:\d+ \d+/\d+|\d+/\d+|\d+(?:\.\d+)?)"


def pretty(r: Result) -> str:
    """The answer as a student would write it: 20.25 kg, not 81/4 kg. Other fractions stay fractions."""
    v = r.value
    if isinstance(v, Fraction):
        n = v.denominator
        for prime in (2, 5):
            while n % prime == 0:
                n //= prime
        v = f"{float(v):.10g}" if n == 1 and r.unit else v
        return SHOWN.get(r.unit, "{} " + r.unit).format(v).strip()
    return str(Result(v, r.unit))


def parse_answer(typed: str) -> Result | None:
    """The number and unit in a typed answer: Kannada digits, 2 1/4, 8 kg 250 g, ₹16. None if there is not exactly one amount."""
    t = clean(typed)
    parts = [(m[0], UNIT_RE.match(t[m.end():].lstrip(" ,/-"))) for m in re.finditer(_NUMBER, t)]
    try:
        values = [to_fraction(x) for x, _ in parts]
    except ZeroDivisionError:
        return None
    units = [u.lastgroup if u else "" for _, u in parts]
    if not parts or len(parts) > 1 and ("" in units or len({UNITS[u][0] for u in units}) > 1):
        return None
    first = units[0] or ("rs" if "₹" in t else "")
    return Result(sum(v * UNITS[u][1] for v, u in zip(values, units)) / UNITS[first][1] if len(parts) > 1 else values[0], first)


def check(r: Result, typed: str) -> bool | None:
    """Does a typed answer agree with the worked-out one? None if it cannot be read, or needs a unit."""
    t = clean(typed)
    if isinstance(r.value, bool):
        yes, no = bool(re.search(r"\byes\b|\btrue\b|ಹೌದು", t)), bool(re.search(r"\bno\b|\bfalse\b|ಇಲ್ಲ|ಅಲ್ಲ", t))
        return None if yes == no else yes == r.value
    if isinstance(r.value, tuple):
        found = [int(x) for x in re.findall(r"-?\d+", t)]
        return sorted(found) == sorted(r.value) if found else None
    if r.unit == "clock":
        m = re.search(r"(\d{1,2})(?:\s*[:.]\s*(\d\d))?\s*(?:([ap])\.?\s*m)?", t)
        if not m:
            return None
        h, minute = map(int, r.value.split(":"))
        same_half = not m[3] or (m[3] == "p") == (h >= 12)
        return int(m[1]) % 12 == h % 12 and int(m[2] or 0) == minute and same_half
    got = parse_answer(typed)
    if got is None:
        return None
    kind, size = UNITS.get(r.unit, ("", 1))
    if got.unit and kind:
        own_kind, own_size = UNITS[got.unit]
        return own_kind == kind and got.value * own_size == r.value * size
    # no unit: right if it fits the worked-out unit. 8.25 for 8250 g may be right in kg, so ask for the unit.
    if got.value == r.value:
        return True
    return None if any(k == kind and got.value * s == r.value * size for k, s in UNITS.values()) else False
