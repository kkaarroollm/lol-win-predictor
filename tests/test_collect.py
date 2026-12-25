from datetime import UTC, datetime

from lol.jobs.collect import collect
from lol.storage import known_match_ids, load_rows

from .riot_samples import EVENTS, sample_match, sample_timeline


class FakeRiot:
    def __init__(self):
        self.timelines = 0

    def players(self, pages):
        return ["a", "b"]

    def match_ids(self, puuid, since):
        return ["EUW1_1", "EUW1_2", "EUW1_3"] if puuid == "a" else ["EUW1_3", "EUW1_4"]

    def match(self, match_id):
        if match_id == "EUW1_2":
            return sample_match(match_id, gameDuration=120)
        return sample_match(match_id)

    def timeline(self, match_id):
        self.timelines += 1
        return sample_timeline(EVENTS)


def test_collect_saves_new_usable_matches_once(tmp_path):
    folder = str(tmp_path / "matches")
    since = datetime(2026, 12, 20, tzinfo=UTC)
    riot = FakeRiot()
    first = collect(riot, folder, since, limit=100, minutes=1)
    assert (first.outcomes["stored"], first.outcomes["shorter than 15 minutes"]) == (
        3,
        1,
    )
    assert first.outcomes["already stored"] == 1
    assert known_match_ids(folder) == {"EUW1_1", "EUW1_3", "EUW1_4"}
    second = collect(riot, folder, since, limit=100, minutes=1)
    assert (second.outcomes["stored"], second.outcomes["already stored"]) == (0, 4)
    assert riot.timelines == 3
    assert load_rows(folder).height == 3


def test_collect_stops_at_the_limit(tmp_path):
    folder = str(tmp_path / "matches")
    since = datetime(2026, 12, 20, tzinfo=UTC)
    assert (
        collect(FakeRiot(), folder, since, limit=1, minutes=1).outcomes["stored"] == 1
    )
