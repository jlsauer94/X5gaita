from collections import Counter

from nqs_plus_dota_stats.demo import generate_demo, summarize
from nqs_plus_dota_stats.schemas import Match


def test_reproducible_valid_5x5_and_known_edge_cases() -> None:
    raw = generate_demo()
    assert raw == generate_demo()
    assert len(raw["players"]) == 14
    assert len(raw["matches"]) == 100
    assert sum(len(m["participants"]) for m in raw["matches"]) == 1000
    known_heroes = {h["id"] for h in raw["heroes"]}
    for match in raw["matches"]:
        parsed = Match.model_validate(match)
        players = parsed.participants
        assert Counter(p.side for p in players) == {"radiant": 5, "dire": 5}
        assert len({p.player_id for p in players}) == 10
        assert len({p.hero_id for p in players}) == 10
        assert all(p.hero_id in known_heroes for p in players)
        assert match["started_at"].endswith("Z")
        if parsed.bans is not None:
            assert not set(parsed.bans) & {p.hero_id for p in players}
            assert len(set(parsed.bans)) == 4
        for side in ("radiant", "dire"):
            allies = [p for p in players if p.side == side]
            opponents = [p for p in players if p.side != side]
            assert sum(p.kills for p in allies) == sum(p.deaths for p in opponents)
        for p in players:
            assert p.net_worth_series[-1].elapsed_seconds == parsed.duration_seconds
            assert p.net_worth_series[-1].value == p.net_worth
            assert all(
                0 <= s.elapsed_seconds <= parsed.duration_seconds for s in p.net_worth_series
            )
    assert raw["matches"][0]["participants"][0]["deaths"] == 0
    assert any(m["bans"] is None for m in raw["matches"])
    assert any(p["alias"] for p in raw["players"])


def test_basic_summary_conserves_totals_and_weekly_sessions() -> None:
    raw = generate_demo()
    overview, players, heroes = summarize(
        [Match.model_validate(m) for m in raw["matches"]],
        [p["id"] for p in raw["players"]],
        [h["id"] for h in raw["heroes"]],
    )
    assert overview.participations == sum(p.matches for p in players) == 1000
    assert sum(p.wins for p in players) == sum(p.losses for p in players) == 500
    assert sum(h.picks for h in heroes) == 1000
    assert overview.radiant_wins + overview.dire_wins == 100
    assert len(overview.activity) == 50
    assert all(w.matches == 2 for w in overview.activity)


def test_empty_history_and_zero_deaths_are_defined() -> None:
    overview, players, heroes = summarize([], ["new-player"], ["new-hero"])
    assert overview.matches == 0
    assert overview.average_duration_seconds is None
    assert players[0].win_rate is None and players[0].kda is None
    assert heroes[0].win_rate is None
    match = Match.model_validate(generate_demo()["matches"][0])
    target = match.participants[0]
    _, summaries, _ = summarize([match], [target.player_id], [])
    assert summaries[0].kda == target.kills + target.assists
