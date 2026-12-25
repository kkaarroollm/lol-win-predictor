import polars as pl

from lol import LEVELS, PATHS, STATS, Level, build_features, load_rows


def test_features_are_blue_minus_red():
    raw = pl.DataFrame(
        {f"blue{s.column}": [10] for s in STATS}
        | {f"red{s.column}": [4] for s in STATS}
    )
    row = build_features(raw).row(0, named=True)
    assert all(row[stat.name] == 6 for stat in STATS)


def test_features_from_stored_matches_have_every_stat():
    features = build_features(load_rows(PATHS.matches))
    assert features.columns == [stat.name for stat in STATS]
    assert features.null_count().sum_horizontal().item() == 0


def test_levels_grow_from_few_to_all_stats():
    sizes = [len(LEVELS[level]) for level in Level]
    assert sizes == sorted(sizes)
    assert LEVELS[Level.FULL] == STATS
