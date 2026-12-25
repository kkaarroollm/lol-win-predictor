from dataclasses import dataclass
from enum import StrEnum


class Team(StrEnum):
    BLUE = "blue"
    RED = "red"


class Level(StrEnum):
    QUICK = "quick"
    STANDARD = "standard"
    FULL = "full"


@dataclass(frozen=True)
class Stat:
    name: str
    column: str
    label: str
    limit: int = 1
    step: int = 1
    objective: bool = False


STATS = (
    Stat("gold", "TotalGold", "gold lead", limit=12000, step=100),
    Stat("kills", "Kills", "kill lead", limit=25),
    Stat("dragons", "Dragons", "dragon lead", limit=2),
    Stat("voidgrubs", "Voidgrubs", "void grub lead", limit=6),
    Stat("towers", "TowersDestroyed", "towers destroyed lead", limit=3),
    Stat("first_blood", "FirstBlood", "first blood", objective=True),
    Stat("experience", "TotalExperience", "experience lead", limit=10000, step=100),
    Stat("assists", "Assists", "assist lead", limit=40),
    Stat("minions", "TotalMinionsKilled", "lane minions lead", limit=150),
    Stat(
        "jungle_minions", "TotalJungleMinionsKilled", "jungle monsters lead", limit=80
    ),
    Stat("wards_placed", "WardsPlaced", "wards placed lead", limit=60),
    Stat("wards_destroyed", "WardsDestroyed", "wards destroyed lead", limit=20),
)

BY_NAME = {stat.name: stat for stat in STATS}

LEVELS: dict[Level, tuple[Stat, ...]] = {
    Level.QUICK: (BY_NAME["gold"],),
    Level.STANDARD: tuple(
        BY_NAME[name]
        for name in ("gold", "kills", "dragons", "voidgrubs", "towers", "first_blood")
    ),
    Level.FULL: STATS,
}
