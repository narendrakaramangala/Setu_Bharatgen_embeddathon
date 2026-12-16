import numpy as np
import pytest

from topics import CHAPTERS, META_CLASSES, chapter, load_meta, nearest_topic


def test_chapter_boundaries():
    assert chapter(5, 1, 38)[0] == "We the Travellers I" and chapter(5, 1, 39)[0] == "Fractions"
    with pytest.raises(ValueError):
        chapter(6, 1, 3)
    assert all([c[0] for c in v] == sorted(c[0] for c in v) for v in CHAPTERS.values())


def test_nearest_skips_self_and_translation():
    sim = np.array([[1, .9, .8, .1], [.9, 1, .1, .2], [.8, .1, 1, .3], [.1, .2, .3, 1]])
    topics, pairs = np.array(["a", "a", "b", "a"]), np.array([1, 1, -1, -1])
    every = np.ones(4, bool)
    score, _, hit = nearest_topic(sim, every, every, topics, pairs)
    assert hit.tolist() == [False, True, False, False] and score == 0.25


def test_every_topic_has_one_meta_class():
    assert set(load_meta().values()) == set(META_CLASSES)
