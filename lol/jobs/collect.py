import argparse
import random
import sys
import time
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from typing import Protocol

from lol.config import PATHS, RiotSettings
from lol.riot import SKIP_REASONS, RiotApiError, RiotClient, minute_ten, skip_reason
from lol.schemas import CollectReport
from lol.storage import known_match_ids, save_rows

SAVE_EVERY = 50
STORED = "stored"
ALREADY_STORED = "already stored"
FAILED = "api error"
OUTCOMES = (STORED, ALREADY_STORED, *SKIP_REASONS, FAILED)


class MatchSource(Protocol):
    def players(self, pages: int) -> list[str]: ...
    def match_ids(self, puuid: str, since: int) -> list[str]: ...
    def match(self, match_id: str) -> dict: ...
    def timeline(self, match_id: str) -> dict: ...


def collect(
    client: MatchSource,
    folder: str,
    since: datetime,
    limit: int,
    minutes: float,
    pages: int = 1,
    seed: int | None = None,
) -> CollectReport:
    started = datetime.now(UTC)
    deadline = time.monotonic() + minutes * 60
    seen = known_match_ids(folder)
    players = client.players(pages)
    random.Random(seed).shuffle(players)
    print(f"{len(players)} players, {len(seen)} matches already stored")

    counts: Counter[str] = Counter()
    rows: list[dict] = []
    for puuid in players:
        if counts[STORED] >= limit or time.monotonic() > deadline:
            break
        for match_id in client.match_ids(puuid, int(since.timestamp())):
            if counts[STORED] >= limit or time.monotonic() > deadline:
                break
            if match_id in seen:
                counts[ALREADY_STORED] += 1
                continue
            seen.add(match_id)
            outcome = fetch(client, match_id, rows)
            counts[outcome] += 1
            if len(rows) >= SAVE_EVERY:
                save_rows(rows, folder)
                rows = []
                print(f"stored {counts[STORED]} matches")
    save_rows(rows, folder)

    return CollectReport(
        started=started,
        since=since,
        minutes=round((datetime.now(UTC) - started).total_seconds() / 60, 1),
        players=len(players),
        outcomes={outcome: counts[outcome] for outcome in OUTCOMES},
    )


def fetch(client: MatchSource, match_id: str, rows: list[dict]) -> str:
    try:
        match = client.match(match_id)
        reason = skip_reason(match)
        if reason:
            return reason
        rows.append(minute_ten(match, client.timeline(match_id)))
        return STORED
    except (RiotApiError, KeyError, StopIteration) as error:
        print(f"skipped {match_id}: {error!r}")
        return FAILED


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="collect ranked games from Riot API")
    parser.add_argument("--since", type=date.fromisoformat, help="default: yesterday")
    parser.add_argument("--limit", type=int, default=1_000_000, help="max new matches")
    parser.add_argument("--minutes", type=float, default=13, help="time budget")
    parser.add_argument("--pages", type=int, default=1, help="pages per division")
    parser.add_argument("--out", default=PATHS.matches)
    parser.add_argument("--reports", default=PATHS.reports)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    api_key = RiotSettings().api_key
    if api_key is None:
        sys.exit("RIOT_API_KEY is not set, put it in .env")
    since = args.since or (datetime.now(UTC) - timedelta(days=1)).date()
    start = datetime(since.year, since.month, since.day, tzinfo=UTC)
    client = RiotClient(api_key.get_secret_value())
    report = collect(client, args.out, start, args.limit, args.minutes, args.pages)
    save_rows([report.row()], args.reports)
    for key, value in report.row().items():
        print(f"{key:>24}: {value}")


if __name__ == "__main__":
    main()
