import pytest

from lol.riot import minute_ten, skip_reason

from .riot_samples import EVENTS, kill, sample_match, sample_timeline


def test_minute_ten_counts_only_the_first_ten_minutes():
    row = minute_ten(sample_match(), sample_timeline(EVENTS, blue_gold=3200))
    assert (row["blueKills"], row["redKills"]) == (1, 1)
    assert (row["blueAssists"], row["redAssists"]) == (1, 2)
    assert (row["blueFirstBlood"], row["redFirstBlood"]) == (0, 1)
    assert (row["blueDragons"], row["redDragons"]) == (1, 0)
    assert (row["blueVoidgrubs"], row["redVoidgrubs"]) == (0, 2)
    assert (row["blueTowersDestroyed"], row["redTowersDestroyed"]) == (1, 0)
    assert (row["blueWardsPlaced"], row["redWardsDestroyed"]) == (2, 1)
    assert (row["blueTotalGold"], row["redTotalGold"]) == (16000, 15000)
    assert row["blueAvgLevel"] == pytest.approx(7)
    assert row["patch"] == "16.24"
    assert row["blueWins"] == 1


def test_no_kill_before_ten_means_no_first_blood():
    row = minute_ten(sample_match(), sample_timeline([kill(12, 1, 6)]))
    assert row["blueFirstBlood"] == row["redFirstBlood"] == 0


REMAKE_PLAYERS = [
    {"participantId": 1, "teamId": 100, "gameEndedInEarlySurrender": True},
    {"participantId": 6, "teamId": 200, "gameEndedInEarlySurrender": True},
]


@pytest.mark.parametrize(
    ("info", "reason"),
    [
        ({"gameDuration": 200, "participants": REMAKE_PLAYERS}, "remake"),
        ({"gameDuration": 800}, "shorter than 15 minutes"),
        ({"queueId": 440}, "not ranked solo/duo"),
        ({"endOfGameResult": "Abort_Unexpected"}, "not finished"),
    ],
)
def test_skipped_matches_have_a_reason(info, reason):
    assert skip_reason(sample_match()) is None
    assert skip_reason(sample_match(**info)) == reason
