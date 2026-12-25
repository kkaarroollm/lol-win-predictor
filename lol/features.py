import polars as pl

from lol.stats import STATS

TARGET = "blueWins"


def build_features(raw: pl.DataFrame) -> pl.DataFrame:
    return raw.select(
        (pl.col(f"blue{stat.column}") - pl.col(f"red{stat.column}")).alias(stat.name)
        for stat in STATS
    ).cast(pl.Float64)
