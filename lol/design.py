import base64
from dataclasses import dataclass

import streamlit as st

from lol.config import ASSETS
from lol.templates import data_uri, read, render


@dataclass(frozen=True)
class Box:
    x: int
    y: int
    title: str
    subtitle: str
    icon: str = ""


@dataclass(frozen=True)
class Arrow:
    start: tuple[int, int]
    end: tuple[int, int]
    label: str
    label_at: tuple[int, int]
    step: int | None = None
    dashed: bool = False


def aws(name: str) -> str:
    return data_uri(ASSETS / "aws" / f"{name}.svg")


SERVICES = [
    Box(110, 260, "EventBridge", "every day 03:00", aws("eventbridge")),
    Box(300, 260, "collect job", "Lambda", aws("lambda")),
    Box(490, 260, "S3", "games, reports, models", aws("s3")),
    Box(650, 260, "ECS Fargate", "this Streamlit app", aws("fargate")),
    Box(810, 260, "Load Balancer", "HTTPS, ACM certificate", aws("elb")),
    Box(110, 440, "CloudWatch", "logs and alarms", aws("cloudwatch")),
    Box(300, 440, "SSM Parameter Store", "Riot API key, encrypted", aws("ssm")),
    Box(490, 440, "train job", "Lambda, 03:30", aws("lambda")),
    Box(650, 440, "ECR", "app and jobs images", aws("ecr")),
]
OUTSIDE = [
    Box(300, 70, "Riot Games API", "League-V4, Match-V5"),
    Box(985, 260, "you", "browser, via Cloudflare"),
    Box(985, 440, "GitHub Actions", "tests, terraform, build"),
]
ARROWS = [
    Arrow((148, 260), (262, 260), "start", (205, 250), step=1),
    Arrow((300, 405), (300, 338), "API key", (345, 375), step=2),
    Arrow((300, 222), (300, 98), "games + timelines", (370, 160), step=3),
    Arrow((338, 260), (452, 260), "parquet", (395, 250), step=4),
    Arrow((475, 338), (475, 405), "games", (432, 375), step=5),
    Arrow((505, 405), (505, 338), "model", (547, 375), step=6),
    Arrow((528, 260), (612, 260), "hourly", (575, 250), step=7),
    Arrow((688, 260), (772, 260), "port 8501", (730, 250)),
    Arrow((848, 260), (923, 260), "prediction", (890, 250), step=8),
    Arrow((923, 440), (688, 440), "on push", (805, 430)),
    Arrow((650, 405), (650, 338), "image", (680, 375)),
    Arrow((612, 440), (528, 440), "image", (570, 430)),
    Arrow((255, 282), (140, 405), "logs", (178, 345), dashed=True),
]


def diagram() -> str:
    return render("design.svg", services=SERVICES, outside=OUTSIDE, arrows=ARROWS)


def system_design() -> None:
    svg = base64.b64encode(diagram().encode()).decode()
    st.html(f'<img src="data:image/svg+xml;base64,{svg}" alt="system design">')
    st.markdown(read("design.md"))
