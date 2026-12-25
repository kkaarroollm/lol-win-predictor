import base64
from functools import cache
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

FOLDER = Path(__file__).parent
ENVIRONMENT = Environment(
    loader=FileSystemLoader(FOLDER), autoescape=select_autoescape(["html", "svg"])
)
TYPES = {".jpg": "image/jpeg", ".png": "image/png", ".svg": "image/svg+xml"}


def render(name: str, **context: object) -> str:
    return ENVIRONMENT.get_template(name).render(**context)


def read(name: str) -> str:
    return (FOLDER / name).read_text()


@cache
def data_uri(path: Path) -> str:
    data = base64.b64encode(path.read_bytes()).decode()
    return f"data:{TYPES[path.suffix]};base64,{data}"
