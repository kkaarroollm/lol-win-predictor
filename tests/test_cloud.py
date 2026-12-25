from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from lol import cloud
from lol.jobs import aws
from lol.jobs.train import is_not_worse
from lol.schemas import Scores, TrainingReport
from lol.stats import Level


class FakeS3:
    def __init__(self):
        self.objects: dict[tuple[str, str], bytes] = {}

    def list_objects_v2(self, Bucket, Prefix):  # noqa: N803
        keys = [key for bucket, key in self.objects if bucket == Bucket]
        return {"Contents": [{"Key": key} for key in keys if key.startswith(Prefix)]}

    def download_file(self, bucket, key, filename):
        Path(filename).write_bytes(self.objects[bucket, key])

    def upload_file(self, filename, bucket, key):
        self.objects[bucket, key] = Path(filename).read_bytes()


class FakeSsm:
    def get_parameter(self, Name, WithDecryption):  # noqa: N803
        assert WithDecryption
        return {"Parameter": {"Value": f"value of {Name}"}}


def report(auc):
    full = Scores(accuracy=0.7, roc_auc=auc)
    return TrainingReport(
        matches=800,
        test_games=160,
        patches=["16.24"],
        first_game=date(2026, 12, 5),
        last_game=date(2026, 12, 25),
        levels={Level.FULL: full},
        models={},
    )


def test_split_reads_bucket_and_prefix():
    assert cloud.split("s3://lol-data/models/latest/") == ("lol-data", "models/latest")


def test_models_go_to_s3_and_back(tmp_path):
    s3 = FakeS3()
    source, target = tmp_path / "source", tmp_path / "target"
    source.mkdir()
    (source / "metrics.json").write_text("{}")
    cloud.upload(source, "s3://lol-data/models/latest", s3)
    assert ("lol-data", "models/latest/metrics.json") in s3.objects
    assert cloud.download("s3://lol-data/models/latest", target, s3)
    assert (target / "metrics.json").read_text() == "{}"
    assert not cloud.download("s3://lol-data/models/none", target, s3)


def test_secret_is_read_decrypted():
    assert cloud.secret("/lol/key", FakeSsm()) == "value of /lol/key"


def test_new_model_replaces_old_only_if_not_worse():
    assert is_not_worse(report(0.80), report(0.80))
    assert is_not_worse(report(0.795), report(0.80))
    assert not is_not_worse(report(0.70), report(0.80))


def test_handler_runs_the_named_job(monkeypatch):
    monkeypatch.setitem(aws.JOBS, "train", lambda: {"promoted": True})
    assert aws.handler({"job": "train"}) == {"promoted": True}


def test_handler_rejects_unknown_jobs():
    with pytest.raises(ValidationError):
        aws.handler({"job": "deploy"})
