from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from lol import cloud
from lol.config import AWS, PATHS
from lol.jobs.collect import collect
from lol.jobs.train import is_not_worse, train
from lol.predictor import load_report
from lol.riot import RiotClient
from lol.schemas import JobEvent
from lol.storage import save_rows

WORK = Path("/tmp")


def run_collect() -> dict:
    yesterday = datetime.now(UTC) - timedelta(days=1)
    since = datetime(yesterday.year, yesterday.month, yesterday.day, tzinfo=UTC)
    client = RiotClient(cloud.secret(AWS.riot_key_parameter))
    report = collect(
        client, PATHS.matches, since, limit=1_000_000, minutes=AWS.collect_minutes
    )
    save_rows([report.row()], PATHS.reports)
    return report.model_dump(mode="json")


def run_train() -> dict:
    current, candidate = WORK / "current", WORK / "candidate"
    has_model = cloud.download(f"{AWS.models_uri}/latest", current)
    report = train(PATHS.matches, candidate)
    cloud.upload(candidate, f"{AWS.models_uri}/{date.today()}")
    promoted = not has_model or is_not_worse(report, load_report(current))
    if promoted:
        cloud.upload(candidate, f"{AWS.models_uri}/latest")
    return report.model_dump(mode="json") | {"promoted": promoted}


JOBS = {"collect": run_collect, "train": run_train}


def handler(event: dict, context: object = None) -> dict:  # noqa: ARG001
    return JOBS[JobEvent.model_validate(event).job]()
