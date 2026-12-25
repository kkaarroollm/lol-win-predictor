import time
from collections import deque
from collections.abc import Callable

import requests

PLATFORM = "https://euw1.api.riotgames.com"
REGION = "https://europe.api.riotgames.com"
QUEUE = "RANKED_SOLO_5x5"
RANKED_SOLO = 420
DIVISIONS = ("I", "II", "III", "IV")


class RiotApiError(Exception):
    pass


class RateLimiter:
    def __init__(
        self,
        limits: tuple[tuple[int, float], ...] = ((20, 1.0), (100, 120.0)),
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.limits = limits
        self.clock = clock
        self.sleep = sleep
        self.calls: deque[float] = deque()

    def wait(self) -> None:
        for count, window in self.limits:
            recent = [t for t in self.calls if self.clock() - t < window]
            if len(recent) >= count:
                self.sleep(window - (self.clock() - recent[-count]) + 0.05)
        self.calls.append(self.clock())
        longest = max(window for _, window in self.limits)
        while self.calls and self.clock() - self.calls[0] > longest:
            self.calls.popleft()


class RiotClient:
    def __init__(
        self,
        api_key: str,
        session: requests.Session | None = None,
        limiter: RateLimiter | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.session = session or requests.Session()
        self.session.headers["X-Riot-Token"] = api_key
        self.limiter = limiter or RateLimiter()
        self.sleep = sleep

    def get(self, url: str, params: dict | None = None):
        for attempt in range(5):
            self.limiter.wait()
            response = self.session.get(url, params=params, timeout=15)
            if response.status_code == 429:
                self.sleep(float(response.headers.get("Retry-After", 10)))
                continue
            if response.status_code >= 500:
                self.sleep(2**attempt)
                continue
            if response.status_code != 200:
                raise RiotApiError(f"{response.status_code} for {url}")
            return response.json()
        raise RiotApiError(f"gave up on {url}")

    def players(self, pages: int = 1) -> list[str]:
        url = f"{PLATFORM}/lol/league/v4/masterleagues/by-queue/{QUEUE}"
        players = [e["puuid"] for e in self.get(url)["entries"] if e.get("puuid")]
        for division in DIVISIONS:
            for page in range(1, pages + 1):
                url = f"{PLATFORM}/lol/league/v4/entries/{QUEUE}/DIAMOND/{division}"
                entries = self.get(url, {"page": page})
                players += [e["puuid"] for e in entries if e.get("puuid")]
        return players

    def match_ids(self, puuid: str, since: int, count: int = 100) -> list[str]:
        url = f"{REGION}/lol/match/v5/matches/by-puuid/{puuid}/ids"
        params = {"queue": RANKED_SOLO, "startTime": since, "count": count}
        return self.get(url, params)

    def match(self, match_id: str) -> dict:
        return self.get(f"{REGION}/lol/match/v5/matches/{match_id}")

    def timeline(self, match_id: str) -> dict:
        return self.get(f"{REGION}/lol/match/v5/matches/{match_id}/timeline")
