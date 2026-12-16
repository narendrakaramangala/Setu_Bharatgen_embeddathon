"""Offline tests for embed.py: the HTTP layer is faked, no network and no key needed."""
import json

import numpy as np
import pytest
import requests

import embed


class FakeResp:
    def __init__(self, status, n=0):
        self.status_code = status
        self._n = n

    def json(self):
        rng = np.random.default_rng(self._n)
        return {"data": [{"index": i, "embedding": (rng.normal(size=2048) * 3).tolist()}
                         for i in reversed(range(self._n))]}


@pytest.fixture
def fake(tmp_path, monkeypatch):
    monkeypatch.setattr(embed, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(embed, "LOG_FILE", tmp_path / "logs" / "calls.jsonl")
    monkeypatch.setattr(embed, "_cache", None)
    monkeypatch.setattr(embed.time, "sleep", lambda s: None)
    monkeypatch.setenv("PARAM_API_KEY", "test-key-not-real")
    monkeypatch.setenv("SETU_ALLOW_API", "1")
    calls = []

    def post(url, headers, json, timeout):
        calls.append(len(json["input"]))
        return FakeResp(200, len(json["input"]))

    monkeypatch.setattr(embed.requests, "post", post)
    return calls, tmp_path


def test_shape_norm_batching_and_cache(fake):
    calls, tmp = fake
    texts = [f"problem {i}" for i in range(70)]
    v = embed.embed(texts)
    assert v.shape == (70, 2048) and v.dtype == np.float32
    assert np.allclose(np.linalg.norm(v, axis=1), 1, atol=1e-5)
    assert calls == [32, 32, 6]
    v2 = embed.embed(texts[:5] + ["new one", "new one"])  # repeats are not re-sent
    assert calls == [32, 32, 6, 1]
    assert np.allclose(v2[:5], v[:5])
    # reload from disk: still served without calls
    embed._cache = None
    embed.embed(texts)
    assert calls == [32, 32, 6, 1]
    log = (tmp / "logs" / "calls.jsonl").read_text()
    assert "test-key-not-real" not in log and len(log.splitlines()) == 4


def test_retries_then_succeeds(fake, monkeypatch):
    seq = [FakeResp(429), requests.Timeout(), FakeResp(200, 1)]

    def post(url, headers, json, timeout):
        r = seq.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(embed.requests, "post", post)
    assert embed.embed(["x"]).shape == (1, 2048)
    statuses = [json.loads(l)["status"] for l in (fake[1] / "logs" / "calls.jsonl").read_text().splitlines()]
    assert statuses == [429, "Timeout", 200]


def test_gives_up_after_3_and_no_retry_on_4xx(fake, monkeypatch):
    n = []
    monkeypatch.setattr(embed.requests, "post", lambda *a, **k: n.append(1) or FakeResp(500))
    with pytest.raises(RuntimeError):
        embed.embed(["y"])
    assert len(n) == 3
    n.clear()
    monkeypatch.setattr(embed.requests, "post", lambda *a, **k: n.append(1) or FakeResp(401))
    with pytest.raises(RuntimeError):
        embed.embed(["z"])
    assert len(n) == 1


def test_budget_refuses_before_sending_and_cache_still_works(fake, monkeypatch):
    calls, _ = fake
    monkeypatch.setattr(embed, "CALL_BUDGET", 2)
    embed.embed(["a"])
    with pytest.raises(RuntimeError, match="only 1 are left"):
        embed.embed([f"t{i}" for i in range(33)])  # needs 2 calls
    assert calls == [1]
    embed.embed(["b"])
    with pytest.raises(RuntimeError):
        embed.embed(["c"])
    assert calls == [1, 1] and embed.embed(["a", "b"]).shape == (2, 2048)


def test_offline_by_default(fake, monkeypatch):
    calls, _ = fake
    embed.embed(["seen"])
    monkeypatch.delenv("SETU_ALLOW_API")
    assert embed.embed(["seen"]).shape == (1, 2048)
    with pytest.raises(RuntimeError, match="API calls are off"):
        embed.embed(["unseen"])
    assert calls == [1]


def test_single_call_is_one_request_and_never_retried(fake, monkeypatch):
    calls, _ = fake
    assert embed.embed([f"q{i}" for i in range(44)], single_call=True).shape == (44, 2048)
    assert calls == [44]
    n = []
    monkeypatch.setattr(embed.requests, "post", lambda *a, **k: n.append(1) or FakeResp(500))
    with pytest.raises(RuntimeError):
        embed.embed(["fails"], single_call=True)
    assert len(n) == 1
