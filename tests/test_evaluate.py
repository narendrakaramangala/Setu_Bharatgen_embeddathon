import numpy as np

from evaluate import number_overlap, purity, ranks


def test_ranks_count_ties_against_us():
    sim = np.array([[0.9, 0.1, 0.2], [0.5, 0.5, 0.1], [0.3, 0.9, 0.2]])
    assert ranks(sim, np.array([0, 0, 2])).tolist() == [1, 2, 3]


def test_number_overlap():
    s = number_overlap(["5 boxes of 12"], ["5 ಪೆಟ್ಟಿಗೆ 12", "5 ಪೆಟ್ಟಿಗೆ 7", "ಸಂಖ್ಯೆ 99"])
    assert s[0, 0] == 1 and 0 < s[0, 1] < 1 and s[0, 2] == 0


def test_purity():
    assert purity(np.array([0, 0, 0, 1]), np.array(["a", "a", "b", "b"])) == 0.75
