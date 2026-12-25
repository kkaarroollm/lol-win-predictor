def participant_frame(pid: int, gold: int = 3000) -> dict:
    return {
        "participantId": pid,
        "totalGold": gold,
        "xp": 3500,
        "level": 7,
        "minionsKilled": 60,
        "jungleMinionsKilled": 8,
    }


def sample_match(match_id: str = "EUW1_1", blue_won: bool = True, **info) -> dict:
    return {
        "metadata": {"matchId": match_id},
        "info": {
            "queueId": 420,
            "gameDuration": 1800,
            "endOfGameResult": "GameComplete",
            "gameVersion": "16.24.712.3456",
            "gameStartTimestamp": 1_766_620_800_000,
            "participants": [
                {"participantId": pid, "teamId": 100 if pid <= 5 else 200}
                for pid in range(1, 11)
            ],
            "teams": [
                {"teamId": 100, "win": blue_won},
                {"teamId": 200, "win": not blue_won},
            ],
        }
        | info,
    }


def sample_timeline(events: list[dict], blue_gold: int = 3000) -> dict:
    def frame(minute: int) -> dict:
        return {
            "timestamp": minute * 60_000 + 25,
            "participantFrames": {
                str(pid): participant_frame(pid, blue_gold if pid <= 5 else 3000)
                for pid in range(1, 11)
            },
            "events": [
                e
                for e in events
                if (minute - 1) * 60_000 < e["timestamp"] <= minute * 60_000 + 25
            ],
        }

    return {"info": {"frameInterval": 60_000, "frames": [frame(m) for m in range(16)]}}


def kill(at: float, killer: int, victim: int, assists: list[int] | None = None) -> dict:
    return {
        "type": "CHAMPION_KILL",
        "timestamp": int(at * 60_000),
        "killerId": killer,
        "victimId": victim,
        "assistingParticipantIds": assists or [],
    }


def monster(at: float, kind: str, team: int) -> dict:
    return {
        "type": "ELITE_MONSTER_KILL",
        "timestamp": int(at * 60_000),
        "monsterType": kind,
        "killerTeamId": team,
    }


def tower(at: float, owner: int) -> dict:
    return {
        "type": "BUILDING_KILL",
        "timestamp": int(at * 60_000),
        "buildingType": "TOWER_BUILDING",
        "teamId": owner,
    }


def ward(at: float, kind: str, pid: int) -> dict:
    key = "creatorId" if kind == "WARD_PLACED" else "killerId"
    return {"type": kind, "timestamp": int(at * 60_000), key: pid}


EVENTS = [
    kill(3.2, killer=7, victim=2, assists=[8, 9]),
    kill(4.0, killer=1, victim=6, assists=[3]),
    monster(6.5, "DRAGON", 100),
    monster(5.5, "HORDE", 200),
    monster(6.0, "HORDE", 200),
    tower(9.0, owner=200),
    ward(1.0, "WARD_PLACED", 4),
    ward(2.0, "WARD_PLACED", 4),
    ward(2.5, "WARD_KILL", 9),
    kill(11.0, killer=1, victim=7),
    monster(12.0, "DRAGON", 200),
]
