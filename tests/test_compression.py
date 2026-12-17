import numpy as np
import pytest

from compression.codec import FORMATS, decode, encode, grid, nbytes


def vecs(n=5, d=2048, seed=0):
    v = np.random.default_rng(seed).normal(0, 0.02, (n, d)).astype(np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def test_grids():
    assert list(grid(2, 1)) == [0, 0.5, 1, 1.5, 2, 3, 4, 6]
    assert len(grid(4, 3)) == 128 and grid(4, 3)[-1] == 480


@pytest.mark.parametrize("fmt,per_vector", [("fp32", 8192), ("fp16", 4096), ("fp8", 2052), ("fp4", 1028), ("bit1", 256)])
def test_sizes(fmt, per_vector):
    assert nbytes(encode(vecs(), fmt)) == 5 * per_vector


@pytest.mark.parametrize("fmt,min_cos", [("fp16", 0.9999), ("fp8", 0.99), ("fp4", 0.9), ("bit1", 0.75)])
def test_round_trip_keeps_direction(fmt, min_cos):
    v = vecs()
    back = decode(encode(v, fmt), fmt)
    cos = (v * back).sum(1) / np.linalg.norm(back, axis=1)
    assert back.shape == v.shape and (cos > min_cos).all()


def test_fp4_values_are_on_the_grid_and_signs_kept():
    v = vecs(2)
    d = encode(v, "fp4")
    back = decode(d, "fp4") / d["scale"][:, None]
    assert set(np.abs(back).round(6).ravel()) <= set(grid(2, 1))
    assert (np.sign(back[back != 0]) == np.sign(v[back != 0])).all()


def test_bit1_is_the_sign():
    v = vecs(3)
    assert (decode(encode(v, "bit1"), "bit1") == np.where(v > 0, 1, -1)).all()


def test_formats_listed():
    assert set(FORMATS) == {"fp32", "fp16", "fp8", "fp4", "bit1"}
