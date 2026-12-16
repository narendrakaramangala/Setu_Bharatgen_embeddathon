"""Which language is a typed question in? Fixed rules, no model: the script first, then common words.

"kn" Kannada script, "kn-latn" Kannada in English letters (also when mixed with English words), "en" English.
"""
import re

LABEL = {"kn": "Kannada", "en": "English", "kn-latn": "Romanised Kannada"}
ENGLISH = set("""a an the is are was were be been do does did has have had of to in on at by for from with and or if then than that this
these those it its he she they his her their we you i what which who whom when where why how many much each every all some any
left more less total find solve calculate make draw write give gives there between after before one two three not will would can
could should my your me""".split())
KANNADA = set("""eshtu yeshtu estu ide idhe ive ge ra na alli illi mattu matthu andre andare enu yenu yaava yava yaavuvu yavudu yaavudu
yaaru yaru yaake yake hege hegey ella ondu eradu mooru muru naalku naku aidu aaru elu entu hattu nooru jana obba obbaru obbrige
avanu avalu avaru nanna nanage nimma nanu naanu kodi kottru kottaru kotta illa beku beda saaku maadi madi maadu hannu hannugalu
kaayi mane dina gante nimisha haalu mattondu ulida uliyitu ulidide sari thappu bele kandu hidiyiri hudugaru makkalu shaale""".split())
KANNADA_ENDING = re.compile(r"(?:annu|galu|galalli|alli|inda|idre|idare|utte|uttade|utthave|uttave|beku|aytu|ayitu|iddare|rige|vaagi|yodu)$")


def detect(text: str) -> str | None:
    """The language of a question, or None if it has no Kannada or English letters."""
    kn, latin = len(re.findall(r"[ಀ-೿]", text)), len(re.findall(r"[A-Za-z]", text))
    if not kn and not latin:
        return None
    if kn >= latin * 0.5:
        return "kn"
    words = re.findall(r"[a-z]+", text.lower())
    kannada = sum(w in KANNADA or (w not in ENGLISH and bool(KANNADA_ENDING.search(w))) for w in words)
    return "kn-latn" if kn or kannada > 0 and kannada >= sum(w in ENGLISH for w in words) else "en"
