from datetime import datetime

from pydantic import BaseModel


class CollectReport(BaseModel):
    started: datetime
    since: datetime
    minutes: float
    players: int
    outcomes: dict[str, int]

    def row(self) -> dict:
        return self.model_dump(exclude={"outcomes"}) | self.outcomes
