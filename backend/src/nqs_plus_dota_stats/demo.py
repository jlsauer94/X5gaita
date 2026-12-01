"""Deterministic synthetic fixtures. Never import real matches through this module."""

import hashlib
import json
import random
from collections import Counter
from datetime import UTC, datetime, timedelta
from typing import Any

from .schemas import HeroSummary, Match, Overview, PlayerSummary, WeekActivity

SEED = 424242
GENERATOR_VERSION = "1.0.0"
DATASET_ID = f"demo-v{GENERATOR_VERSION}-seed-{SEED}"
NAMES = [
    "VoidFox",
    "Nebula",
    "IronWolf",
    "Nyx",
    "Kairo",
    "Raven",
    "Orion",
    "Blaze",
    "Echo",
    "Frost",
    "Vortex",
    "LunaByte",
    "Atlas",
    "Pixel",
]
HEROES = [
    ("Axe", "Força", "#dc4242"),
    ("Earthshaker", "Força", "#bc7b45"),
    ("Juggernaut", "Agilidade", "#d58b63"),
    ("Phantom Assassin", "Agilidade", "#50b8ae"),
    ("Crystal Maiden", "Inteligência", "#73bbeb"),
    ("Invoker", "Inteligência", "#c2a0ec"),
    ("Pudge", "Força", "#a6b86a"),
    ("Lina", "Inteligência", "#ed7855"),
    ("Lion", "Inteligência", "#b679cf"),
    ("Anti-Mage", "Agilidade", "#a78bfa"),
    ("Drow Ranger", "Agilidade", "#739fcc"),
    ("Sven", "Força", "#688fca"),
    ("Witch Doctor", "Inteligência", "#af83bd"),
    ("Slark", "Agilidade", "#55b6c5"),
    ("Shadow Fiend", "Agilidade", "#c25c65"),
    ("Zeus", "Inteligência", "#93bcec"),
    ("Faceless Void", "Agilidade", "#9683d2"),
    ("Tidehunter", "Força", "#5fa992"),
    ("Ogre Magi", "Força", "#699fe0"),
    ("Lich", "Inteligência", "#80c1e1"),
    ("Rubick", "Inteligência", "#91ba70"),
    ("Ursa", "Agilidade", "#c49a6a"),
    ("Storm Spirit", "Inteligência", "#65b9cf"),
    ("Sniper", "Agilidade", "#c5a48b"),
]


def distribute(rng: random.Random, total: int, count: int = 5) -> list[int]:
    values = [0] * count
    for _ in range(total):
        values[rng.randrange(count)] += 1
    return values


def generate_demo() -> dict[str, Any]:
    """100 completed 5x5 matches; missing bans remain unknown, not empty."""
    rng = random.Random(SEED)
    players = [
        {
            "id": f"demo-p{i:02}",
            "nickname": name,
            "color": HEROES[i][2],
            "alias": "Void Fox" if i == 0 else None,
        }
        for i, name in enumerate(NAMES)
    ]
    heroes = [
        {"id": f"demo-h{i:02}", "name": name, "attribute": attribute, "color": color}
        for i, (name, attribute, color) in enumerate(HEROES)
    ]
    matches: list[dict[str, Any]] = []
    for i in range(100):
        selected = rng.sample(players, 10)
        picks = rng.sample(heroes, 14)
        duration = rng.randint(25 * 60, 58 * 60)
        kills = [distribute(rng, rng.randint(15, 52)) for _ in range(2)]
        deaths = [distribute(rng, sum(kills[1])), distribute(rng, sum(kills[0]))]
        if i == 0:
            deaths[0][1] += deaths[0][0]
            deaths[0][0] = 0
        participants = []
        for j, player in enumerate(selected):
            team, slot = divmod(j, 5)
            worth = round(duration / 60 * rng.randint(240, 670))
            times = [*range(0, duration, 300), duration]
            series = [{"elapsed_seconds": t, "value": round(worth * t / duration)} for t in times]
            participants.append(
                {
                    "player_id": player["id"],
                    "hero_id": picks[j]["id"],
                    "side": "radiant" if team == 0 else "dire",
                    "slot": slot,
                    "kills": kills[team][slot],
                    "deaths": deaths[team][slot],
                    "assists": rng.randint(0, sum(kills[team]) - kills[team][slot]),
                    "net_worth": worth,
                    "net_worth_series": series,
                }
            )
        started = datetime(2026, 1, 3, 23, tzinfo=UTC) + timedelta(weeks=i // 2, hours=i % 2)
        matches.append(
            {
                "id": f"demo-m{i + 1:03}",
                "started_at": started.isoformat().replace("+00:00", "Z"),
                "duration_seconds": duration,
                "winner": rng.choice(["radiant", "dire"]),
                "bans": None if i % 13 == 0 else [h["id"] for h in picks[10:]],
                "draft_complete": i % 13 != 0,
                "participants": participants,
            }
        )
    raw = {"players": players, "heroes": heroes, "matches": matches}
    digest = hashlib.sha256(
        json.dumps(raw, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {**raw, "digest": digest}


def summarize(
    matches: list[Match], player_ids: list[str], hero_ids: list[str]
) -> tuple[Overview, list[PlayerSummary], list[HeroSummary]]:
    """Foundation-only preview metrics. Official versioned engine is phase 06."""
    player_summaries = []
    chronological = sorted(matches, key=lambda match: (match.started_at, match.id))
    for player_id in player_ids:
        rows = [(m, p) for m in chronological for p in m.participants if p.player_id == player_id]
        wins = sum(p.side == m.winner for m, p in rows)
        picks = Counter(p.hero_id for _, p in rows)
        player_summaries.append(
            PlayerSummary(
                player_id=player_id,
                matches=len(rows),
                wins=wins,
                losses=len(rows) - wins,
                win_rate=wins / len(rows) * 100 if rows else None,
                kda=(
                    sum(p.kills + p.assists for _, p in rows)
                    / max(sum(p.deaths for _, p in rows), 1)
                )
                if rows
                else None,
                net_worth_average=sum(p.net_worth for _, p in rows) / len(rows) if rows else None,
                favorite_hero_id=min(picks, key=lambda h: (-picks[h], h)) if picks else None,
                recent_results=[p.side == m.winner for m, p in rows[-5:]],
            )
        )
    hero_summaries = []
    for hero_id in hero_ids:
        uses = [(m, p) for m in matches for p in m.participants if p.hero_id == hero_id]
        wins = sum(m.winner == p.side for m, p in uses)
        hero_summaries.append(
            HeroSummary(
                hero_id=hero_id,
                picks=len(uses),
                wins=wins,
                win_rate=wins / len(uses) * 100 if uses else None,
            )
        )
    weeks: Counter[str] = Counter()
    for match in matches:
        day = datetime.fromisoformat(match.started_at).date()
        weeks[(day - timedelta(days=day.weekday())).isoformat()] += 1
    activity = [WeekActivity(week=week, matches=count) for week, count in sorted(weeks.items())]
    overview = Overview(
        matches=len(matches),
        players=len(player_ids),
        participations=sum(len(m.participants) for m in matches),
        heroes=len({p.hero_id for m in matches for p in m.participants}),
        kills=sum(p.kills for m in matches for p in m.participants),
        average_duration_seconds=sum(m.duration_seconds for m in matches) / len(matches)
        if matches
        else None,
        radiant_wins=sum(m.winner == "radiant" for m in matches),
        dire_wins=sum(m.winner == "dire" for m in matches),
        activity=activity,
    )
    return overview, player_summaries, hero_summaries
