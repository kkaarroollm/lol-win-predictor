from datetime import UTC, datetime
from pathlib import Path

import polars as pl


def load_rows(folder: str) -> pl.DataFrame:
    try:
        return pl.read_parquet(f"{folder}/**/*.parquet", hive_partitioning=True)
    except (FileNotFoundError, pl.exceptions.ComputeError):
        return pl.DataFrame()


def save_rows(rows: list[dict], folder: str) -> str | None:
    if not rows:
        return None
    now = datetime.now(UTC)
    target = f"{folder}/date={now:%Y-%m-%d}/part-{now:%H%M%S%f}.parquet"
    if not folder.startswith("s3://"):
        Path(target).parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(rows).write_parquet(target)
    return target


def known_match_ids(folder: str) -> set[str]:
    matches = load_rows(folder)
    return set(matches["matchId"]) if "matchId" in matches.columns else set()
