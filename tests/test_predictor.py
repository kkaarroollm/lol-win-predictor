import pytest

from lol import PATHS, STATS, Level, WinPredictor, load_report
from lol.jobs.train import train


def test_every_level_beats_a_coin_flip():
    report = load_report()
    for level in Level:
        assert report.levels[level].accuracy > 0.6, level
    assert report.models["always one class"].accuracy < 0.6


def test_report_describes_the_data():
    report = load_report()
    assert report.matches == 800
    assert report.patches == ["16.23", "16.24"]


def test_even_game_is_close_to_fifty_fifty():
    predictor = WinPredictor.load(Level.FULL, PATHS.models)
    even = {stat.name: 0.0 for stat in STATS}
    assert 0.35 < predictor.blue_chance(even) < 0.65


def test_gold_lead_helps_blue():
    predictor = WinPredictor.load(Level.QUICK)
    assert predictor.blue_chance({"gold": 5000}) > 0.8
    assert predictor.blue_chance({"gold": -5000}) < 0.2


def test_no_lead_lowers_the_chance_of_blue():
    for level in Level:
        weights = WinPredictor.load(level).pipeline[-1].coef_[0]
        assert (weights >= 0).all(), level


def test_effects_name_every_stat_of_the_level():
    predictor = WinPredictor.load(Level.STANDARD)
    values = {stat.name: 1.0 for stat in predictor.stats}
    assert list(predictor.effects(values)) == [s.label for s in predictor.stats]


def test_training_refuses_too_little_data(tmp_path):
    with pytest.raises(ValueError, match="at least"):
        train(matches=str(tmp_path / "empty"), output=tmp_path / "models")
