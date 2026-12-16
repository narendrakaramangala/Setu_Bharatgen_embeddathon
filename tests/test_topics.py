import numpy as np

from books import CHAPTERS, UNSORTED, chapter
from topics import META_CLASSES, load_meta, nearest_topic


def test_chapter_boundaries():
    assert chapter("bilingual", 5, 1, 38)[0] == "We the Travellers I" and chapter("bilingual", 5, 1, 39)[0] == "Fractions"
    assert chapter("kannada", 6, 1, 3) is None  # front matter
    assert chapter("kannada", 10, 1, 160) is None  # answers
    assert all([c[0] for c in v] == sorted(c[0] for c in v) for v in CHAPTERS.values())


def test_a_new_book_needs_no_chapter_list():
    assert chapter("kannada", 4, 1, 20) == (UNSORTED, UNSORTED) and load_meta()[UNSORTED] == UNSORTED


def test_nearest_skips_self_and_translation():
    sim = np.array([[1, .9, .8, .1], [.9, 1, .1, .2], [.8, .1, 1, .3], [.1, .2, .3, 1]])
    topics, pairs = np.array(["a", "a", "b", "a"]), np.array([1, 1, -1, -1])
    every = np.ones(4, bool)
    score, _, hit = nearest_topic(sim, every, every, topics, pairs)
    assert hit.tolist() == [False, True, False, False] and score == 0.25


def test_every_topic_has_one_meta_class():
    assert set(load_meta().values()) - {UNSORTED} == set(META_CLASSES)
