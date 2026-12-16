import pytest

from preprocess import en_words, is_kannada, kn_words, mask_numbers


def test_raw_is_unchanged():
    s = "Ravi bought 2.5 kg rice for ₹120."
    assert mask_numbers(s, "raw") == s


def test_bad_mode():
    with pytest.raises(ValueError):
        mask_numbers("x", "nope")


# ---- mask ----
@pytest.mark.parametrize("src,want", [
    ("Ravi bought 2.5 kg rice for ₹120.", "Ravi bought <DEC> kg rice for ₹ <N>."),
    ("She ate 3/4 of a pizza and ¾ of a cake.", "She ate <FRAC> of a pizza and <FRAC> of a cake."),
    ("A rope of 12m is cut into 2½ m pieces.", "A rope of <N> m is cut into <FRAC> m pieces."),
    ("The village has 1,25,000 people.", "The village has <N> people."),
    ("Rs.50 for 2 hours 30 minutes", "Rs. <N> for <N> hours <N> minutes"),
    ("ರವಿ 5 ಕೆ.ಜಿ ಅಕ್ಕಿಯನ್ನು ರೂ.40 ರಂತೆ ಕೊಂಡನು.", "ರವಿ <N> ಕೆ.ಜಿ ಅಕ್ಕಿಯನ್ನು ರೂ. <N> ರಂತೆ ಕೊಂಡನು."),
    ("ಒಂದು ಹಗ್ಗದ ಉದ್ದ ೧೨ ಮೀ ಮತ್ತು ೩/೪ ಭಾಗ, ೨.೫ ಸೆಂ.ಮೀ",
     "ಒಂದು ಹಗ್ಗದ ಉದ್ದ <N> ಮೀ ಮತ್ತು <FRAC> ಭಾಗ, <DEC> ಸೆಂ.ಮೀ"),
])
def test_mask(src, want):
    assert mask_numbers(src, "mask") == want


# ---- words ----
@pytest.mark.parametrize("n,want", [
    (0, "zero"), (7, "seven"), (15, "fifteen"), (40, "forty"), (42, "forty-two"),
    (105, "one hundred and five"), (250, "two hundred and fifty"), (1250, "one thousand two hundred and fifty"),
    (125000, "one lakh twenty-five thousand"),
])
def test_en_words(n, want):
    assert en_words(n) == want


@pytest.mark.parametrize("n,want", [
    (0, "ಸೊನ್ನೆ"), (9, "ಒಂಬತ್ತು"), (12, "ಹನ್ನೆರಡು"), (19, "ಹತ್ತೊಂಬತ್ತು"), (20, "ಇಪ್ಪತ್ತು"),
    (21, "ಇಪ್ಪತ್ತೊಂದು"), (23, "ಇಪ್ಪತ್ತಮೂರು"), (25, "ಇಪ್ಪತ್ತೈದು"), (36, "ಮೂವತ್ತಾರು"),
    (47, "ನಲವತ್ತೇಳು"), (58, "ಐವತ್ತೆಂಟು"), (100, "ನೂರು"), (125, "ನೂರ ಇಪ್ಪತ್ತೈದು"),
    (300, "ಮುನ್ನೂರು"), (1000, "ಒಂದು ಸಾವಿರ"), (2500, "ಎರಡು ಸಾವಿರದ ಐನೂರು"),
])
def test_kn_words(n, want):
    assert kn_words(n) == want


def test_words_english_sentence():
    assert (mask_numbers("Ravi bought 2.5 kg rice for ₹120.", "words")
            == "Ravi bought two point five kg rice for ₹ one hundred and twenty.")
    assert mask_numbers("She ate 3/4 of a pizza.", "words") == "She ate three by four of a pizza."
    assert mask_numbers("2½ m", "words") == "two and one by two m"


def test_words_kannada_sentence_and_kannada_digits():
    assert (mask_numbers("ರವಿ 5 ಕೆ.ಜಿ ಅಕ್ಕಿಯನ್ನು ರೂ.40 ರಂತೆ ಕೊಂಡನು.", "words")
            == "ರವಿ ಐದು ಕೆ.ಜಿ ಅಕ್ಕಿಯನ್ನು ರೂ. ನಲವತ್ತು ರಂತೆ ಕೊಂಡನು.")
    assert mask_numbers("ಉದ್ದ ೧೨ ಮೀ", "words") == "ಉದ್ದ ಹನ್ನೆರಡು ಮೀ"
    assert mask_numbers("ಅವನು ೩/೪ ಭಾಗ ತಿಂದನು", "words") == "ಅವನು ನಾಲ್ಕರಲ್ಲಿ ಮೂರು ಭಾಗ ತಿಂದನು"
    assert mask_numbers("೨.೫ ಸೆಂ.ಮೀ", "words") == "ಎರಡು ದಶಮಾಂಶ ಐದು ಸೆಂ.ಮೀ"


def test_language_detection():
    assert is_kannada("ರವಿ 5 ಕೆ.ಜಿ ಅಕ್ಕಿ ಕೊಂಡನು")
    assert not is_kannada("Ravi bought 5 kg rice")


def test_units_survive_every_mode():
    s = "5kg 3 g 4cm 2 km ₹10 6 litres 250 ml ಕೆ.ಜಿ ರೂ. ಮೀ ಸೆಂ.ಮೀ rupees"
    for mode in ("words", "mask"):
        out = mask_numbers(s, mode)
        for unit in ("kg", " g ", "cm", "km", "₹", "litres", "ml", "ಕೆ.ಜಿ", "ರೂ.", "ಮೀ", "ಸೆಂ.ಮೀ", "rupees"):
            assert unit in out, (mode, unit, out)
