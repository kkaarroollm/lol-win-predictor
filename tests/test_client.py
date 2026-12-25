import pytest
import requests

from lol.riot import RateLimiter, RiotApiError, RiotClient


def test_rate_limiter_waits_when_the_window_is_full():
    now = [0.0]
    slept = []

    def sleep(seconds):
        slept.append(seconds)
        now[0] += seconds

    limiter = RateLimiter(((2, 1.0),), clock=lambda: now[0], sleep=sleep)
    for _ in range(3):
        limiter.wait()
    assert len(slept) == 1 and slept[0] == pytest.approx(1.05)


class FakeResponse:
    def __init__(self, status, body=None, headers=None):
        self.status_code, self.body, self.headers = status, body, headers or {}

    def json(self):
        return self.body


class FakeSession(requests.Session):
    def __init__(self, responses):
        super().__init__()
        self.responses = list(responses)

    def get(self, url, params=None, timeout=None, **kwargs):  # noqa: ARG002
        return self.responses.pop(0)


def test_client_retries_after_rate_limit():
    session = FakeSession(
        [FakeResponse(429, headers={"Retry-After": "1"}), FakeResponse(200, ["id"])]
    )
    client = RiotClient("key", session=session, sleep=lambda s: None)
    assert client.get("https://example") == ["id"]
    assert session.headers["X-Riot-Token"] == "key"


def test_client_raises_on_missing_match():
    client = RiotClient("key", session=FakeSession([FakeResponse(404)]))
    with pytest.raises(RiotApiError):
        client.match("EUW1_404")
