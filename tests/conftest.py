import os
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pytest

WORKDIR = Path(tempfile.mkdtemp(prefix="lol-tests-"))
os.environ["LOL_MATCHES"] = str(WORKDIR / "matches")
os.environ["LOL_MODELS"] = str(WORKDIR / "models")

from lol import STATS, save_rows  # noqa: E402

MEANS = {
    "TotalGold": (18700, 1500),
    "Kills": (8, 3),
    "Dragons": (0.4, 0.5),
    "Voidgrubs": (1.5, 1.0),
    "TowersDestroyed": (0.1, 0.3),
    "FirstBlood": (0, 0),
    "TotalExperience": (20500, 1200),
    "Assists": (8, 4),
    "TotalMinionsKilled": (245, 20),
    "TotalJungleMinionsKilled": (72, 10),
    "WardsPlaced": (22, 6),
    "WardsDestroyed": (2.5, 1.5),
}


def synthetic_matches(count: int = 800, seed: int = 0) -> list[dict]:
    rng = np.random.default_rng(seed)
    start = datetime(2026, 12, 5, tzinfo=UTC)
    rows = []
    for i in range(count):
        row: dict = {
            "matchId": f"EUW1_{i}",
            "patch": "16.24" if i % 2 else "16.23",
            "gameStart": start + timedelta(minutes=17 * i),
        }
        for stat in STATS:
            mean, spread = MEANS[stat.column]
            for team in ("blue", "red"):
                value = max(0.0, rng.normal(mean, spread))
                row[f"{team}{stat.column}"] = round(value)
        row["blueFirstBlood"] = int(rng.random() < 0.5)
        row["redFirstBlood"] = 1 - row["blueFirstBlood"]
        gold = row["blueTotalGold"] - row["redTotalGold"]
        chance = 1 / (1 + np.exp(-gold / 1500))
        row["blueWins"] = int(rng.random() < chance)
        rows.append(row)
    return rows


@pytest.fixture(scope="session", autouse=True)
def trained_models():
    from lol.jobs.train import train

    save_rows(synthetic_matches(), os.environ["LOL_MATCHES"])
    return train()
