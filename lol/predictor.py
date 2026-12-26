from dataclasses import dataclass
from pathlib import Path
from typing import Self

import joblib
import numpy as np
import polars as pl
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

from lol.config import PATHS
from lol.regression import NonNegativeLogisticRegression
from lol.schemas import Scores, TrainingReport
from lol.stats import LEVELS, Level, Stat


def score(target: pl.Series, blue_chance: np.ndarray) -> Scores:
    return Scores(
        accuracy=round(float(accuracy_score(target, blue_chance > 0.5)), 4),
        roc_auc=round(float(roc_auc_score(target, blue_chance)), 4),
    )


def load_report(folder: Path = PATHS.models) -> TrainingReport:
    return TrainingReport.model_validate_json((folder / "metrics.json").read_text())


@dataclass(frozen=True)
class WinPredictor:
    level: Level
    pipeline: Pipeline

    @classmethod
    def create(cls, level: Level) -> Self:
        model = make_pipeline(StandardScaler(), NonNegativeLogisticRegression())
        return cls(level, model)

    @classmethod
    def load(cls, level: Level, folder: Path = PATHS.models) -> Self:
        return cls(level, joblib.load(folder / f"{level}.joblib"))

    @property
    def stats(self) -> tuple[Stat, ...]:
        return LEVELS[self.level]

    def save(self, folder: Path = PATHS.models) -> None:
        joblib.dump(self.pipeline, folder / f"{self.level}.joblib")

    def fit(self, features: pl.DataFrame, target: pl.Series) -> Self:
        self.pipeline.fit(self._matrix(features), target)
        return self

    def evaluate(self, features: pl.DataFrame, target: pl.Series) -> Scores:
        return score(target, self.pipeline.predict_proba(self._matrix(features))[:, 1])

    def blue_chance(self, values: dict[str, float]) -> float:
        return float(self.pipeline.predict_proba(self._row(values))[0, 1])

    def effects(self, values: dict[str, float]) -> dict[str, float]:
        scaler, regression = self.pipeline[0], self.pipeline[-1]
        pushes = regression.coef_[0] * scaler.transform(self._row(values))[0]
        return {
            stat.label: float(p) for stat, p in zip(self.stats, pushes, strict=True)
        }

    def _matrix(self, features: pl.DataFrame) -> np.ndarray:
        return features.select(stat.name for stat in self.stats).to_numpy()

    def _row(self, values: dict[str, float]) -> np.ndarray:
        return np.array([[values[stat.name] for stat in self.stats]])
