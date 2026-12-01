"""Versioned basic and advanced statistics for immutable published snapshots."""

import math
from collections import defaultdict
from itertools import combinations
from typing import Any

VERSION = "basic-1.0.0"
ADVANCED_VERSION = "dota-advanced-1.0.0"
GAMIFICATION_VERSION = "gamification-1.0.0"
ELO_VERSION = "elo-1.0.0"
BALANCE_VERSION = "balance-1.0.0"
ANALYSIS_VERSIONS = {
    "basic": VERSION,
    "advanced": ADVANCED_VERSION,
    "elo": ELO_VERSION,
    "gamification": GAMIFICATION_VERSION,
    "balance": BALANCE_VERSION,
}


def ratio(numerator: float, denominator: float) -> float | None:
    return numerator / denominator if denominator > 0 else None


def wilson(wins: int, count: int) -> list[float] | None:
    if not count:
        return None
    z = 1.959963984540054
    p = wins / count
    center = p + z * z / (2 * count)
    margin = z * math.sqrt(p * (1 - p) / count + z * z / (4 * count * count))
    scale = 1 + z * z / count
    return [(center - margin) / scale, (center + margin) / scale]


def calculate_combinations(matches: list[dict[str, Any]]) -> dict[str, Any]:
    groups: dict[tuple[str, ...], dict[str, int]] = defaultdict(lambda: {"matches": 0, "wins": 0})
    for match in matches:
        payload = match["payload"]
        winner = payload.get("winner")
        participants = payload["participants"]
        for side in ("radiant", "dire"):
            allies = sorted(p["player_id"] for p in participants if p["side"] == side)
            won = winner == side
            for size in range(2, 6):
                if len(allies) < size:
                    continue
                for group in combinations(allies, size):
                    key = tuple(group)
                    groups[key]["matches"] += 1
                    groups[key]["wins"] += int(won)
    rows = []
    for group, values in sorted(groups.items()):
        matches_count = values["matches"]
        wins = values["wins"]
        rows.append(
            {
                "player_ids": list(group),
                "size": len(group),
                "matches": matches_count,
                "wins": wins,
                "win_rate": 100 * wins / matches_count,
                "wilson_95": wilson(wins, matches_count),
            }
        )
    return {"formula_version": ADVANCED_VERSION, "combinations": rows}


def calculate_synergy_rivalry(matches: list[dict[str, Any]]) -> dict[str, Any]:
    pair: dict[tuple[str, str], dict[str, int]] = defaultdict(lambda: {"matches": 0, "wins": 0})
    directional: dict[tuple[str, str], dict[str, int]] = defaultdict(
        lambda: {"matches": 0, "wins": 0}
    )
    player_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for match in matches:
        payload = match["payload"]
        winner = payload.get("winner")
        participants = payload["participants"]
        for player in participants:
            teammates = {
                candidate["player_id"]
                for candidate in participants
                if candidate["side"] == player["side"]
                and candidate["player_id"] != player["player_id"]
            }
            player_rows[player["player_id"]].append(
                {
                    "won": winner == player["side"],
                    "match_id": match["id"],
                    "teammates": teammates,
                }
            )
        for side in ("radiant", "dire"):
            allies = sorted(p["player_id"] for p in participants if p["side"] == side)
            won = winner == side
            for first, second in combinations(allies, 2):
                key = (first, second)
                pair[key]["matches"] += 1
                pair[key]["wins"] += int(won)
        radiant = {p["player_id"] for p in participants if p["side"] == "radiant"}
        dire = {p["player_id"] for p in participants if p["side"] == "dire"}
        for first in radiant:
            for second in dire:
                directional[(first, second)]["matches"] += 1
                directional[(first, second)]["wins"] += int(winner == "radiant")
        for first in dire:
            for second in radiant:
                directional[(first, second)]["matches"] += 1
                directional[(first, second)]["wins"] += int(winner == "dire")

    allies = []
    for (first, second), values in sorted(pair.items()):
        first_rows = [row for row in player_rows[first] if second not in row["teammates"]]
        second_rows = [row for row in player_rows[second] if first not in row["teammates"]]
        first_rate = (
            100 * sum(int(row["won"]) for row in first_rows) / len(first_rows)
            if first_rows
            else None
        )
        first_wins = sum(int(row["won"]) for row in first_rows)
        second_rate = (
            100 * sum(int(row["won"]) for row in second_rows) / len(second_rows)
            if second_rows
            else None
        )
        second_wins = sum(int(row["won"]) for row in second_rows)
        baseline = (
            (first_rate + second_rate) / 2
            if first_rate is not None and second_rate is not None
            else None
        )
        count = values["matches"]
        observed = 100 * values["wins"] / count
        allies.append(
            {
                "player_ids": [first, second],
                "matches": count,
                "wins": values["wins"],
                "win_rate": observed,
                "baseline_win_rate": baseline,
                "gain": observed - baseline if baseline is not None else None,
                "first_without": {
                    "wins": first_wins,
                    "matches": len(first_rows),
                    "win_rate": first_rate,
                },
                "second_without": {
                    "wins": second_wins,
                    "matches": len(second_rows),
                    "win_rate": second_rate,
                },
                "wilson_95": wilson(values["wins"], count),
            }
        )

    rivalries = []
    for (first, second), values in sorted(directional.items()):
        count = values["matches"]
        rivalries.append(
            {
                "first_player_id": first,
                "second_player_id": second,
                "matches": count,
                "wins": values["wins"],
                "win_rate": 100 * values["wins"] / count,
            }
        )
    return {"formula_version": ADVANCED_VERSION, "allies": allies, "rivalries": rivalries}


def calculate_elo(matches: list[dict[str, Any]]) -> dict[str, Any]:
    ratings: dict[str, float] = defaultdict(lambda: 1500.0)
    history: list[dict[str, Any]] = []
    for match in matches:
        payload = match["payload"]
        winner = payload.get("winner")
        if winner not in ("radiant", "dire"):
            continue
        participants = payload["participants"]
        radiant = [p["player_id"] for p in participants if p["side"] == "radiant"]
        dire = [p["player_id"] for p in participants if p["side"] == "dire"]
        if len(radiant) != 5 or len(dire) != 5:
            continue
        radiant_before = sum(ratings[p] for p in radiant) / 5
        dire_before = sum(ratings[p] for p in dire) / 5
        radiant_expected = 1 / (1 + 10 ** ((dire_before - radiant_before) / 400))
        radiant_score = 1 if winner == "radiant" else 0
        for player_id in radiant:
            ratings[player_id] += 32 * (radiant_score - radiant_expected)
        for player_id in dire:
            ratings[player_id] += 32 * ((1 - radiant_score) - (1 - radiant_expected))
        radiant_delta = 32 * (radiant_score - radiant_expected)
        dire_delta = 32 * ((1 - radiant_score) - (1 - radiant_expected))
        history.append(
            {
                "match_id": match["id"],
                "chronology_order": match.get("chronology_order"),
                "radiant_before": radiant_before,
                "dire_before": dire_before,
                "radiant_expected": radiant_expected,
                "radiant_delta": radiant_delta,
                "dire_delta": dire_delta,
                "winner": winner,
            }
        )
    return {
        "formula_version": ELO_VERSION,
        "initial_rating": 1500,
        "k": 32,
        "scale": 400,
        "current": [
            {"player_id": player_id, "rating": rating}
            for player_id, rating in sorted(ratings.items())
        ],
        "history": history,
    }


def balance_teams(player_ids: list[str], elo: dict[str, Any]) -> dict[str, Any]:
    if len(player_ids) != 10 or len(set(player_ids)) != 10:
        return {
            "formula_version": BALANCE_VERSION,
            "eligible": False,
            "reason": "O balanceamento exige dez jogadores distintos.",
            "radiant": [],
            "dire": [],
        }
    ratings = {
        row["player_id"]: row["rating"] for row in elo["current"] if row["player_id"] in player_ids
    }
    unrated = sorted(player_id for player_id in player_ids if player_id not in ratings)
    ratings.update({player_id: 1500.0 for player_id in unrated})
    best: dict[str, Any] | None = None
    ordered_players = sorted(player_ids)
    for selected_radiant in combinations(ordered_players[1:], 4):
        radiant_players = (ordered_players[0], *selected_radiant)
        radiant_set = set(radiant_players)
        dire = sorted(set(player_ids) - radiant_set)
        radiant_rating = sum(ratings[p] for p in radiant_players) / 5
        dire_rating = sum(ratings[p] for p in dire) / 5
        difference = abs(radiant_rating - dire_rating)
        candidate = {
            "radiant": list(radiant_players),
            "dire": dire,
            "radiant_rating": radiant_rating,
            "dire_rating": dire_rating,
            "difference": difference,
        }
        if best is None or difference < best["difference"]:
            best = candidate
    assert best is not None
    return {
        "formula_version": BALANCE_VERSION,
        "eligible": True,
        "reason": None,
        "candidate_divisions": 126,
        "initial_rating": 1500,
        "unrated_player_ids": unrated,
        **best,
    }


def calculate_gamification(matches: list[dict[str, Any]]) -> dict[str, Any]:
    player_stats: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "matches": 0,
            "wins": 0,
            "losses": 0,
            "streak": 0,
            "best_streak": 0,
            "max_kills": 0,
        }
    )
    for match in matches:
        winner = match["payload"].get("winner")
        for participant in match["payload"]["participants"]:
            player = player_stats[participant["player_id"]]
            player["matches"] += 1
            won = winner == participant["side"]
            if won:
                player["wins"] += 1
                player["streak"] += 1
                player["best_streak"] = max(player["best_streak"], player["streak"])
            else:
                player["losses"] += 1
                player["streak"] = 0
            player["max_kills"] = max(player["max_kills"], participant.get("kills") or 0)
    records = [
        {"player_id": player_id, **values} for player_id, values in sorted(player_stats.items())
    ]
    return {"formula_version": GAMIFICATION_VERSION, "records": records}


def calculate(matches: list[dict[str, Any]]) -> dict[str, Any]:
    players: dict[str, list[dict[str, Any]]] = defaultdict(list)
    heroes: dict[str, dict[str, int]] = defaultdict(
        lambda: dict(picks=0, wins=0, bans=0, contests=0)
    )
    details = []
    ban_universe = sum(m["payload"]["bans_complete"] for m in matches)
    contest_universe = sum(
        m["payload"]["bans_complete"] and m["payload"]["draft"] is not None for m in matches
    )
    for match in matches:
        payload = match["payload"]
        participants = payload["participants"]
        team_totals = {
            side: {
                field: sum(p[field] for p in participants if p["side"] == side)
                for field in ("kills", "net_worth")
            }
            for side in ("radiant", "dire")
        }
        picks = {p["hero_id"] for p in participants}
        bans = {e["hero_id"] for e in payload["draft"] or [] if e["type"] == "BAN"}
        for hero in picks:
            heroes[hero]["picks"] += 1
        if payload["bans_complete"]:
            for hero in bans:
                heroes[hero]["bans"] += 1
            for hero in picks | bans:
                heroes[hero]["contests"] += 1
        rows = []
        for p in participants:
            team = team_totals[p["side"]]
            win = p["side"] == payload["winner"]
            heroes[p["hero_id"]]["wins"] += int(win)
            row = {
                **p,
                "won": win,
                "kda": (p["kills"] + p["assists"]) / max(p["deaths"], 1),
                "kill_participation": ratio(100 * (p["kills"] + p["assists"]), team["kills"]),
                "kill_share": ratio(100 * p["kills"], team["kills"]),
                "net_worth_share": ratio(100 * p["net_worth"], team["net_worth"]),
                "net_worth_per_minute": p["net_worth"] * 60 / payload["duration_seconds"],
            }
            players[p["player_id"]].append(row)
            rows.append(row)
        details.append({"match_id": match["id"], "participants": rows, "teams": team_totals})
    aggregates = []
    for player_id, rows in sorted(players.items()):
        n = len(rows)
        wins = sum(r["won"] for r in rows)
        totals = {
            field: sum(r[field] for r in rows)
            for field in ("kills", "deaths", "assists", "net_worth")
        }
        metrics = {}
        for field in (
            "kda",
            "kill_participation",
            "kill_share",
            "net_worth_share",
            "net_worth_per_minute",
            "gpm",
            "xpm",
            "last_hits",
            "denies",
            "hero_damage",
            "tower_damage",
            "hero_healing",
        ):
            observed = [r[field] for r in rows if r[field] is not None]
            metrics[field] = {
                "mean": ratio(sum(observed), len(observed)),
                "observations": len(observed),
                "eligible": n,
                "coverage": len(observed) / n,
            }
        aggregates.append(
            {
                "player_id": player_id,
                "matches": n,
                "wins": wins,
                "win_rate": 100 * wins / n,
                "wilson_95": wilson(wins, n),
                "totals": totals,
                "kda_aggregate": (totals["kills"] + totals["assists"]) / max(totals["deaths"], 1),
                "metrics": metrics,
            }
        )
    hero_stats = [
        {
            "hero_id": hero,
            **values,
            "pick_eligible": len(matches),
            "ban_eligible": ban_universe,
            "contest_eligible": contest_universe,
            "pick_rate": ratio(100 * values["picks"], len(matches)),
            "ban_rate": ratio(100 * values["bans"], ban_universe),
            "contest_rate": ratio(100 * values["contests"], contest_universe),
            "win_rate": ratio(100 * values["wins"], values["picks"]),
        }
        for hero, values in sorted(heroes.items())
    ]
    synergy = calculate_synergy_rivalry(matches)
    elo = calculate_elo(matches)
    return {
        "formula_version": VERSION,
        "analysis_versions": dict(ANALYSIS_VERSIONS),
        "matches": len(matches),
        "participations": 10 * len(matches),
        "players": aggregates,
        "heroes": hero_stats,
        "match_metrics": details,
        "combinations": calculate_combinations(matches)["combinations"],
        "synergy": synergy["allies"],
        "rivalries": synergy["rivalries"],
        "elo": elo,
        "gamification": calculate_gamification(matches),
        "coverage": {
            "picks": {"observations": len(matches), "eligible": len(matches)},
            "bans": {"observations": ban_universe, "eligible": len(matches)},
            "contest": {"observations": contest_universe, "eligible": len(matches)},
        },
    }
