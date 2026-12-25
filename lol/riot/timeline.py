from collections import Counter
from datetime import UTC, datetime

MINUTE_TEN = 600_000
MIN_DURATION = 15 * 60
TEAMS = {100: "blue", 200: "red"}
OTHER = {"blue": "red", "red": "blue"}
MONSTERS = {"DRAGON": "Dragons", "RIFTHERALD": "Heralds", "HORDE": "Voidgrubs"}
COUNTED = (
    "Kills",
    "Deaths",
    "Assists",
    "Dragons",
    "Heralds",
    "Voidgrubs",
    "TowersDestroyed",
    "FirstBlood",
    "WardsPlaced",
    "WardsDestroyed",
)


REMAKE = "remake"
SHORT = "shorter than 15 minutes"
OTHER_QUEUE = "not ranked solo/duo"
NOT_FINISHED = "not finished"
SKIP_REASONS = (REMAKE, SHORT, OTHER_QUEUE, NOT_FINISHED)


def skip_reason(match: dict) -> str | None:
    info = match["info"]
    if info.get("queueId") != 420:
        return OTHER_QUEUE
    if info.get("endOfGameResult", "GameComplete") != "GameComplete":
        return NOT_FINISHED
    if any(p.get("gameEndedInEarlySurrender") for p in info["participants"]):
        return REMAKE
    if info.get("gameDuration", 0) < MIN_DURATION:
        return SHORT
    return None


def minute_ten(match: dict, timeline: dict) -> dict:
    info = match["info"]
    team_of = {p["participantId"]: TEAMS[p["teamId"]] for p in info["participants"]}
    blue_won = next(t["win"] for t in info["teams"] if t["teamId"] == 100)

    row: dict = {
        "matchId": match["metadata"]["matchId"],
        "patch": ".".join(info["gameVersion"].split(".")[:2]),
        "gameStart": datetime.fromtimestamp(info["gameStartTimestamp"] / 1000, UTC),
        "blueWins": int(blue_won),
    }
    row |= _frame_stats(timeline, team_of)
    row |= _event_stats(timeline, team_of)
    return row


def _frame_stats(timeline: dict, team_of: dict[int, str]) -> dict:
    frames = timeline["info"]["frames"]
    frame = next(f for f in frames if f["timestamp"] >= MINUTE_TEN)
    sums: Counter[str] = Counter()
    for participant in frame["participantFrames"].values():
        team = team_of[participant["participantId"]]
        sums[f"{team}TotalGold"] += participant["totalGold"]
        sums[f"{team}TotalExperience"] += participant["xp"]
        sums[f"{team}AvgLevel"] += participant["level"] / 5
        sums[f"{team}TotalMinionsKilled"] += participant["minionsKilled"]
        sums[f"{team}TotalJungleMinionsKilled"] += participant["jungleMinionsKilled"]
    return dict(sums)


def _event_stats(timeline: dict, team_of: dict[int, str]) -> dict:
    counts: Counter[str] = Counter({f"{t}{c}": 0 for t in OTHER for c in COUNTED})
    events = [
        event
        for frame in timeline["info"]["frames"]
        for event in frame["events"]
        if event["timestamp"] <= MINUTE_TEN
    ]
    first_blood = True
    for event in sorted(events, key=lambda e: e["timestamp"]):
        kind = event["type"]
        if kind == "CHAMPION_KILL":
            victim = team_of[event["victimId"]]
            killer = OTHER[victim]
            counts[f"{killer}Kills"] += 1
            counts[f"{victim}Deaths"] += 1
            counts[f"{killer}Assists"] += len(event.get("assistingParticipantIds", []))
            if first_blood:
                counts[f"{killer}FirstBlood"] = 1
                first_blood = False
        elif kind == "ELITE_MONSTER_KILL" and event["monsterType"] in MONSTERS:
            team = TEAMS.get(event.get("killerTeamId", 0))
            if team:
                counts[f"{team}{MONSTERS[event['monsterType']]}"] += 1
        elif kind == "BUILDING_KILL" and event.get("buildingType") == "TOWER_BUILDING":
            counts[f"{OTHER[TEAMS[event['teamId']]]}TowersDestroyed"] += 1
        elif kind == "WARD_PLACED" and event.get("creatorId", 0) in team_of:
            counts[f"{team_of[event['creatorId']]}WardsPlaced"] += 1
        elif kind == "WARD_KILL" and event.get("killerId", 0) in team_of:
            counts[f"{team_of[event['killerId']]}WardsDestroyed"] += 1
    return dict(counts)
