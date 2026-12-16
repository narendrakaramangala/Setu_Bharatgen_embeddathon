import pytest

from nudi import is_nudi, to_unicode


@pytest.mark.parametrize("codes, kannada", [
    ("PÀ£ÀßqÀ", "ಕನ್ನಡ"),
    ("¸ÀªÀÄ¸ÉåUÀ¼À£ÀÄß", "ಸಮಸ್ಯೆಗಳನ್ನು"),      # ma, subscripts, vowel after subscript
    ("C¢üð¹", "ಅರ್ಧಿಸಿ"),                    # aspirate + reph
    ("K¦æ¯ï£À°è", "ಏಪ್ರಿಲ್‌ನಲ್ಲಿ"),          # visible halant kept
    ("ºÉÃ¼ÀÄvÁÛ¼É", "ಹೇಳುತ್ತಾಳೆ"),
    ("DAiÉÄÌ", "ಆಯ್ಕೆ"),
    ("qÉæöÊªï", "ಡ್ರೈವ್"),
    ("JμÀÄÖ", "ಎಷ್ಟು"),                      # Greek mu variant
    ("IÄt", "ಋಣ"),
    ("12 km 600 m GzÀÝzÀ", "12 km 600 m ಉದ್ದದ"),  # units survive
])
def test_to_unicode(codes, kannada):
    assert to_unicode(codes) == kannada


def test_is_nudi():
    assert is_nudi("¤ÃªÀÅ PÀAqÀÄPÉÆAqÀ") and not is_nudi("How many books are there?")
