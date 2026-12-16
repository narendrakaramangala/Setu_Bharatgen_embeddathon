"""Number handling for the text that gets embedded. The original text is always kept for display.

mask_numbers(text, mode):
  "raw"   -> unchanged
  "words" -> numbers -> number words (English text -> English words, Kannada text -> Kannada words)
  "mask"  -> integers -> <N>, fractions (3/4, ¾, 2½) -> <FRAC>, decimals (2.5) -> <DEC>
Kannada digits (೦-೯) count as numbers. Units (kg, ₹, ಕೆ.ಜಿ, ರೂ., ...) are left untouched,
and a number stuck to a unit ("5kg", "₹50") is spaced so the unit survives as its own token.
"""
import re

MODES = ("raw", "words", "mask")

VULGAR = {"½": (1, 2), "⅓": (1, 3), "⅔": (2, 3), "¼": (1, 4), "¾": (3, 4), "⅕": (1, 5), "⅖": (2, 5),
          "⅗": (3, 5), "⅘": (4, 5), "⅙": (1, 6), "⅚": (5, 6), "⅛": (1, 8), "⅜": (3, 8), "⅝": (5, 8),
          "⅞": (7, 8)}
_V = "".join(VULGAR)
_INT = r"\d{1,3}(?:,\d{2,3})+(?!\d)|\d+"  # 1,25,000 / 12,500 / 42 (\d also matches ೦-೯)
NUM_RE = re.compile(
    rf"(?P<mixed>(?:{_INT})\s*[{_V}])"
    rf"|(?P<frac>(?:{_INT})\s*/\s*(?:{_INT})|[{_V}])"
    rf"|(?P<dec>(?:{_INT})\.\d+)"
    rf"|(?P<int>{_INT})"
)


def is_kannada(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    kn = sum("ಀ" <= c <= "೿" for c in letters)
    return bool(letters) and kn / len(letters) >= 0.3


def _to_int(s: str) -> int:
    return int(s.replace(",", "").replace(" ", ""))  # int() reads Kannada digits too


# ---------------- English ----------------
_EN_ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
            "fifteen sixteen seventeen eighteen nineteen").split()
_EN_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def en_words(n: int) -> str:
    if n < 20:
        return _EN_ONES[n]
    if n < 100:
        return _EN_TENS[n // 10] + ("" if n % 10 == 0 else "-" + _EN_ONES[n % 10])
    for size, name in ((10**7, "crore"), (10**5, "lakh"), (1000, "thousand"), (100, "hundred")):
        if n >= size:
            head, rest = divmod(n, size)
            out = en_words(head) + " " + name
            return out if rest == 0 else out + (" and " if size == 100 and rest < 100 else " ") + en_words(rest)


# ---------------- Kannada ----------------
_KN_ONES = ("ಸೊನ್ನೆ ಒಂದು ಎರಡು ಮೂರು ನಾಲ್ಕು ಐದು ಆರು ಏಳು ಎಂಟು ಒಂಬತ್ತು ಹತ್ತು ಹನ್ನೊಂದು ಹನ್ನೆರಡು "
            "ಹದಿಮೂರು ಹದಿನಾಲ್ಕು ಹದಿನೈದು ಹದಿನಾರು ಹದಿನೇಳು ಹದಿನೆಂಟು ಹತ್ತೊಂಬತ್ತು").split()
_KN_TENS = "_ _ ಇಪ್ಪತ್ತು ಮೂವತ್ತು ನಲವತ್ತು ಐವತ್ತು ಅರವತ್ತು ಎಪ್ಪತ್ತು ಎಂಬತ್ತು ತೊಂಬತ್ತು".split()
_KN_HUNDREDS = "_ ನೂರು ಇನ್ನೂರು ಮುನ್ನೂರು ನಾನೂರು ಐನೂರು ಆರುನೂರು ಏಳುನೂರು ಎಂಟುನೂರು ಒಂಬೈನೂರು".split()
_MATRA = {"ಅ": "", "ಆ": "ಾ", "ಇ": "ಿ", "ಈ": "ೀ", "ಉ": "ು", "ಎ": "ೆ", "ಏ": "ೇ", "ಐ": "ೈ", "ಒ": "ೊ", "ಓ": "ೋ"}


def _stem(word: str) -> str:
    """ಇಪ್ಪತ್ತು -> ಇಪ್ಪತ್ತ, ನೂರು -> ನೂರ (drop the final ು)."""
    return word[:-1] if word.endswith("ು") else word


def _join(stem: str, nxt: str) -> str:
    """Sandhi for tens+units: ಇಪ್ಪತ್ತ + ಒಂದು -> ಇಪ್ಪತ್ತೊಂದು, ಇಪ್ಪತ್ತ + ಮೂರು -> ಇಪ್ಪತ್ತಮೂರು."""
    return stem + _MATRA[nxt[0]] + nxt[1:] if nxt[0] in _MATRA else stem + nxt


def kn_words(n: int) -> str:
    if n < 20:
        return _KN_ONES[n]
    if n < 100:
        t, u = divmod(n, 10)
        return _KN_TENS[t] if u == 0 else _join(_stem(_KN_TENS[t]), _KN_ONES[u])
    if n < 1000:
        h, rest = divmod(n, 100)
        return _KN_HUNDREDS[h] if rest == 0 else _stem(_KN_HUNDREDS[h]) + " " + kn_words(rest)
    for size, name in ((10**7, "ಕೋಟಿ"), (10**5, "ಲಕ್ಷ"), (1000, "ಸಾವಿರ")):
        if n >= size:
            head, rest = divmod(n, size)
            out = kn_words(head) + " " + name
            return out if rest == 0 else out + "ದ " + kn_words(rest)  # ಸಾವಿರದ, ಲಕ್ಷದ, ಕೋಟಿದ->ಕೋಟಿಯ below
    raise ValueError(n)


def _kn_fix(s: str) -> str:
    return s.replace("ಕೋಟಿದ ", "ಕೋಟಿಯ ")


def _kn_locative(w: str) -> str:
    """ನಾಲ್ಕು -> ನಾಲ್ಕರಲ್ಲಿ (used to read 3/4 as ನಾಲ್ಕರಲ್ಲಿ ಮೂರು)."""
    return _stem(w) + "ರಲ್ಲಿ" if w.endswith("ು") else w + "ದಲ್ಲಿ"


def _words(m: re.Match, kn: bool) -> str:
    num = kn_words if kn else en_words
    g = m.lastgroup
    s = m.group(g)
    if g == "int":
        out = num(_to_int(s))
    elif g == "dec":
        whole, frac = s.split(".")
        digits = " ".join(num(int(d)) for d in frac)
        out = f"{num(_to_int(whole))} {'ದಶಮಾಂಶ' if kn else 'point'} {digits}"
    else:
        whole = None
        if g == "mixed":
            whole, s = s[:-1], s[-1]
        a, b = VULGAR[s] if s in VULGAR else map(_to_int, s.split("/"))
        frac = f"{_kn_locative(num(b))} {num(a)}" if kn else f"{num(a)} by {num(b)}"
        out = frac if whole is None else (f"{num(_to_int(whole))} {'ಪೂರ್ಣ' if kn else 'and'} {frac}")
    return f" {_kn_fix(out) if kn else out} "


def mask_numbers(text: str, mode: str = "raw") -> str:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    if mode == "raw":
        return text
    if mode == "mask":
        tags = {"mixed": "<FRAC>", "frac": "<FRAC>", "dec": "<DEC>", "int": "<N>"}
        out = NUM_RE.sub(lambda m: f" {tags[m.lastgroup]} ", text)
    else:
        kn = is_kannada(text)
        out = NUM_RE.sub(lambda m: _words(m, kn), text)
    # tidy spacing, but keep newlines
    out = re.sub(r"[ \t]+", " ", out)
    out = re.sub(r" ([.,?!;:)])", r"\1", out)
    return "\n".join(line.strip() for line in out.split("\n"))
