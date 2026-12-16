"""Nudi/KGP legacy font codes -> Unicode Kannada. A fixed glyph table: no model, no translation, no rewording.

KTBS PDFs set Kannada in Nudi fonts, so text extraction yields codes like "PÀ£ÀßqÀ" for ಕನ್ನಡ.
Only pass Kannada runs: plain English letters are also valid Nudi codes.
"""
import re

_VOWELS = dict(zip("CDEFGHJKLMNO", "ಅಆಇಈಉಊಎಏಐಒಓಔ")) | {"A": "ಂ", "B": "ಃ"}
# code -> (consonant, vowel sign already drawn into the glyph)
_BASE = {c: (k, "") for c, k in zip("PSUWZbemoquvxz£¥¨ªg¯±µ¸º¼", "ಕಖಗಘಚಛಜಟಠಡಣತಥದನಪಬವರಲಶಷಸಹಳ")}
_BASE |= {c: (k, "") for c, k in zip("RYdklt§®", "ಖಙಜಞಟಣಬಲ")}
_BASE |= {c: (k, "ಿ") for c, k in zip("QTVXacfnprwy¢¤¦©«j°²¶¹»½", "ಕಖಗಘಚಛಜಟಠಡತಥದನಪಬವರಲಶಷಸಹಳ")}
_VATTU = dict(zip("ÌÍÎÏÑÒÓÔÕÖ×ØÙÚÛÜÝÞßàáâãäåæçèéêëìíî", "ಕಖಗಘಚಛಜಝಞಟಠಡಢಣತಥದಧನಪಫಬಭಮಯರರಲವಶಷಸಹಳ"))
_ASPIRATE = {"ದ": "ಧ", "ಡ": "ಢ", "ಪ": "ಫ", "ಬ": "ಭ"}
_LONG = {"ಿ": "ೀ", "ೆ": "ೇ", "ೊ": "ೋ"}
_HALANT, _ZWNJ = "್", "‌"

# Multi-code letters, longest first: (pattern, consonant, vowel sign)
_MULTI = [("AiÀÄ", "ಯ", ""), ("AiÀi", "ಯ", ""), ("AiÉÄ", "ಯ", "ೆ"), ("AiÉÆ", "ಯ", "ೊ"), ("¬Ä", "ಯ", "ಿ"),
          ("gÀhÄ", "ಝ", ""), ("gÀhi", "ಝ", ""), ("jhÄ", "ಝ", "ಿ"),
          ("ªÀÄ", "ಮ", ""), ("ªÀi", "ಮ", ""), ("ªÉÄ", "ಮ", "ೆ"), ("ªÉÆ", "ಮ", "ೊ"), ("«Ä", "ಮ", "ಿ")]


def _letter(s, i):
    for pat, cons, vow in _MULTI:
        if s.startswith(pat, i):
            return cons, vow, i + len(pat)
    if s[i] in _BASE:
        return *_BASE[s[i]], i + 1
    return None


_UNIT = re.compile(r"(?<![^\d\s(])(km|kg|cm|mm|ml|m|g|l)(?=[\s.,?)]|$)")


def to_unicode(s: str) -> str:
    """Convert a Kannada run. Units set in Latin type (5 km, 500 g) are kept as they are."""
    s = s.replace("\u03bc", "\u00b5").replace("IÄ", "ಋ")  # some PDFs use Greek mu for the micro sign
    parts = _UNIT.split(s)  # odd positions are units
    return "".join(p if n % 2 else _convert(p) for n, p in enumerate(parts))


def _convert(s: str) -> str:
    out, i = [], 0
    while i < len(s):
        hit = _letter(s, i)
        if hit is None:
            out.append(_VOWELS.get(s[i], s[i]))
            i += 1
            continue
        cons, vow, i = hit
        vattu, reph = "", False
        while i < len(s):  # signs may come before or after the subscript consonants
            c = s[i]
            if c in _VATTU:
                vattu += _HALANT + _VATTU[c]
            elif c in "sü" and cons in _ASPIRATE:
                cons = _ASPIRATE[cons]
            elif c == "ð":
                reph = True
            elif c in "Àö":  # drawing strokes with no sound of their own
                pass
            elif c == "Á":
                vow = "ಾ"
            elif c == "Â":
                vow = "ಿ"
            elif c == "É":
                vow = "ೆ"
            elif c in "ÄÅ":
                vow = "ು"
            elif c in "ÆÇ":
                vow = "ೊ" if vow == "ೆ" else "ೂ"
            elif c == "È":
                vow = "ೃ"
            elif c == "Ê":
                vow = "ೈ"
            elif c == "Ë":
                vow = "ೌ"
            elif c == "Ã":
                vow = _LONG.get(vow, vow)
            elif c == "ï":
                vow = _HALANT
            else:
                break
            i += 1
        out.append(("ರ" + _HALANT if reph else "") + cons + vattu + vow)
        if vow == _HALANT and i < len(s) and _letter(s, i):
            out.append(_ZWNJ)  # keep the visible halant: ಏಪ್ರಿಲ್‌ನಲ್ಲಿ
    return "".join(out)


def is_nudi(line: str) -> bool:
    """True if a line looks like Nudi codes rather than English."""
    return len(re.findall(r"[À-ÿ]", line)) > 0.12 * max(1, len(line.replace(" ", "")))
