from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

from lol.stats import Level


class Scores(BaseModel):
    accuracy: float
    roc_auc: float


class TrainingReport(BaseModel):
    matches: int
    test_games: int
    patches: list[str]
    first_game: date
    last_game: date
    levels: dict[Level, Scores]
    models: dict[str, Scores]


class CollectReport(BaseModel):
    started: datetime
    since: datetime
    minutes: float
    players: int
    outcomes: dict[str, int]

    def row(self) -> dict:
        return self.model_dump(exclude={"outcomes"}) | self.outcomes


class JobEvent(BaseModel):
    job: Literal["collect", "train"]
