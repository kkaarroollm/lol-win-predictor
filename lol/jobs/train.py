import sys
from pathlib import Path

from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import train_test_split

from lol import TARGET, Level, WinPredictor, build_features, load_rows, score
from lol.config import PATHS, TRAINING
from lol.schemas import TrainingReport

BASELINES = {
    "always one class": DummyClassifier(),
    "gradient boosting": HistGradientBoostingClassifier(
        max_iter=200, learning_rate=0.05
    ),
}


def is_not_worse(new: TrainingReport, old: TrainingReport) -> bool:
    new_auc = new.levels[Level.FULL].roc_auc
    return new_auc >= old.levels[Level.FULL].roc_auc - TRAINING.tolerance


def train(matches: str = PATHS.matches, output: Path = PATHS.models) -> TrainingReport:
    raw = load_rows(matches)
    if raw.height < TRAINING.min_matches:
        needed = TRAINING.min_matches
        raise ValueError(f"need at least {needed} matches, found {raw.height}")
    features, target = build_features(raw), raw[TARGET]
    x_train, x_test, y_train, y_test = train_test_split(
        features,
        target,
        test_size=TRAINING.test_share,
        stratify=target,
        random_state=TRAINING.seed,
    )
    output.mkdir(parents=True, exist_ok=True)

    levels = {}
    for level in Level:
        predictor = WinPredictor.create(level).fit(x_train, y_train)
        levels[level] = predictor.evaluate(x_test, y_test)
        predictor.save(output)

    models = {"logistic regression": levels[Level.FULL]}
    for name, model in BASELINES.items():
        model.fit(x_train.to_numpy(), y_train)
        models[name] = score(y_test, model.predict_proba(x_test.to_numpy())[:, 1])

    days = sorted(raw["gameStart"].dt.date().to_list())
    report = TrainingReport(
        matches=raw.height,
        test_games=x_test.height,
        patches=sorted(raw["patch"].unique().to_list()),
        first_game=days[0],
        last_game=days[-1],
        levels=levels,
        models=models,
    )
    (output / "metrics.json").write_text(report.model_dump_json(indent=2))
    return report


if __name__ == "__main__":
    try:
        print(train().model_dump_json(indent=2))
    except ValueError as error:
        sys.exit(str(error))
