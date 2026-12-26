import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from lol import LEVELS, Level

APP = str(Path(__file__).parents[1] / "app.py")


def run_app() -> AppTest:
    return AppTest.from_file(APP, default_timeout=30).run()


def blue_chance(app: AppTest) -> int:
    bar = next(h.proto.body for h in app.get("html") if "% red" in h.proto.body)
    found = re.search(r"blue (\d+)%", bar)
    assert found
    return int(found.group(1))


def test_app_starts_with_an_even_game():
    app = run_app()
    assert not app.exception
    assert 35 <= blue_chance(app) <= 65


def test_gold_lead_moves_the_bar():
    app = run_app()
    app.slider(key="gold").set_value(5000).run()
    assert blue_chance(app) > 80


@pytest.mark.parametrize("level", list(Level))
def test_every_level_renders(level):
    app = run_app()
    app.session_state["level"] = level
    app.run()
    assert not app.exception
    sliders = [stat for stat in LEVELS[level] if not stat.objective]
    assert len(app.slider) == len(sliders)


def test_real_game_can_be_loaded():
    app = run_app()
    app.button[0].click().run()
    assert not app.exception
    assert any("in the real game" in m.value for m in app.markdown)


def test_how_it_works_shows_the_diagram():
    app = run_app()
    assert any("system design" in h.proto.body for h in app.get("html"))


def test_app_waits_for_a_model(monkeypatch, tmp_path):
    monkeypatch.setattr("lol.config.PATHS.models", tmp_path)
    app = run_app()
    assert not app.exception
    assert "not trained yet" in app.info[0].value
