from pathlib import Path
from typing import Any

import boto3


def split(uri: str) -> tuple[str, str]:
    bucket, _, prefix = uri.removeprefix("s3://").partition("/")
    return bucket, prefix.strip("/")


def download(uri: str, folder: Path, s3: Any = None) -> bool:
    s3 = s3 or boto3.client("s3")
    bucket, prefix = split(uri)
    listing = s3.list_objects_v2(Bucket=bucket, Prefix=f"{prefix}/")
    keys = [item["Key"] for item in listing.get("Contents", [])]
    folder.mkdir(parents=True, exist_ok=True)
    for key in keys:
        s3.download_file(bucket, key, str(folder / Path(key).name))
    return bool(keys)


def upload(folder: Path, uri: str, s3: Any = None) -> None:
    s3 = s3 or boto3.client("s3")
    bucket, prefix = split(uri)
    for path in sorted(folder.iterdir()):
        s3.upload_file(str(path), bucket, f"{prefix}/{path.name}")


def secret(name: str, ssm: Any = None) -> str:
    ssm = ssm or boto3.client("ssm")
    return ssm.get_parameter(Name=name, WithDecryption=True)["Parameter"]["Value"]
