# lol win predictor

Predicts which team wins a League of Legends ranked game from the state of the game at minute 10. New games are collected from the Riot Games API every day and the model is retrained on them.

## Data

Ranked solo/duo games from Diamond IV to Master on EUW. League-V4 gives the players, Match-V5 their games and timelines. Each game is one row of per-team stats at 10:00
- gold
- experience
- minions
- kills
- assists
- first blood
- dragons
- void grubs
- towers and wards

Remakes, games under 15 minutes and other queues are skipped.
Games are saved as parquet in `data/matches/date=YYYY-MM-DD/`, locally and in S3, with a report of every collection run in `data/reports/`.

## Model

Features are blue minus red for every stat (`lol/features.py`, shared by training and the app). The app has three levels, each with its own logistic regression:
- quick (gold only)
- standard (6 stats)
- full (12 stats)

The weights cannot be negative (`lol/regression.py`), so a bigger lead never lowers the chance of the team that has it. Without that, kills and towers got small negative weights, because gold already counts them.

Training holds out 20% of games and compares the models with a constant baseline and gradient boosting.

## Running locally

```bash
uv sync
uv run python -m lol.jobs.collect --since 2026-12-05 --minutes 60
uv run python -m lol.jobs.train
uv run streamlit run app.py
```

Checks: `uv run ruff check .`, `uv run ty check`, `uv run pytest`.

## Legal

Not endorsed by Riot Games. League of Legends and all related images are trademarks of Riot Games, Inc.
