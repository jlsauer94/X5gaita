import copy
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from uuid import uuid4

import pytest
from sqlalchemy import Engine, text
from test_auth import headers, provision
from test_imports import commit, setup_import, stage

from nqs_plus_dota_stats.publication_routes import csv_safe_text
from nqs_plus_dota_stats.statistics_engine import (
    ANALYSIS_VERSIONS,
    balance_teams,
    calculate,
    calculate_synergy_rivalry,
    wilson,
)


def test_formulas_and_coverage() -> None:
    participants = [
        {
            "player_id": str(i),
            "hero_id": str(i),
            "side": "radiant" if i < 5 else "dire",
            "kills": 0,
            "deaths": 0,
            "assists": 0,
            "net_worth": 0,
            **{
                f: None
                for f in (
                    "gpm",
                    "xpm",
                    "last_hits",
                    "denies",
                    "hero_damage",
                    "tower_damage",
                    "hero_healing",
                )
            },
        }
        for i in range(10)
    ]
    one = {
        "id": "1",
        "payload": {
            "participants": participants,
            "winner": "radiant",
            "duration_seconds": 60,
            "bans_complete": False,
            "draft": None,
        },
    }
    two = copy.deepcopy(one)
    two["id"] = "2"
    two["payload"].update(bans_complete=True, draft=[{"type": "BAN", "hero_id": "ban"}])
    two["payload"]["participants"][0].update(kills=4, deaths=2, assists=2, net_worth=100, gpm=100)
    result = calculate([one, two])
    player = result["players"][0]
    assert player["kda_aggregate"] == 3
    assert player["metrics"]["kda"]["mean"] == 1.5
    assert player["metrics"]["gpm"] == {
        "mean": 100,
        "coverage": 0.5,
        "observations": 1,
        "eligible": 2,
    }
    assert result["match_metrics"][0]["participants"][0]["kill_share"] is None
    assert result["match_metrics"][1]["participants"][0]["net_worth_per_minute"] == 100
    ban = next(h for h in result["heroes"] if h["hero_id"] == "ban")
    assert ban["ban_rate"] == 100 and ban["win_rate"] is None and ban["ban_eligible"] == 1
    assert wilson(0, 0) is None
    assert wilson(1, 1) == pytest.approx([0.20654931437723745, 1])
    assert calculate([])["matches"] == 0


def test_advanced_snapshot_features() -> None:
    matches = []
    for match_index in range(2):
        participants = []
        for side, offset in (("radiant", 0), ("dire", 5)):
            for slot in range(5):
                player_index = offset + slot
                participants.append(
                    {
                        "player_id": f"p{player_index}",
                        "hero_id": f"h{slot}",
                        "side": side,
                        "slot": slot,
                        "kills": match_index + slot,
                        "deaths": 1,
                        "assists": 2,
                        "net_worth": 1000,
                        "gpm": None,
                        "xpm": None,
                        "last_hits": None,
                        "denies": None,
                        "hero_damage": None,
                        "tower_damage": None,
                        "hero_healing": None,
                    }
                )
        matches.append(
            {
                "id": f"m{match_index}",
                "chronology_order": match_index,
                "payload": {
                    "participants": participants,
                    "winner": "radiant" if match_index == 0 else "dire",
                    "duration_seconds": 1800,
                    "bans_complete": False,
                    "draft": None,
                },
            }
        )
    result = calculate(matches)
    assert result["combinations"]
    assert len(result["combinations"]) >= 52
    assert result["synergy"]
    assert len(result["rivalries"]) == 50
    assert result["elo"]["formula_version"] == "elo-1.0.0"
    assert len(result["elo"]["history"]) == 2
    assert len(result["elo"]["current"]) == 10
    assert result["gamification"]["formula_version"] == "gamification-1.0.0"
    balance = balance_teams([f"p{i}" for i in range(10)], result["elo"])
    assert balance["eligible"] is True
    assert len(balance["radiant"]) == 5
    assert len(balance["dire"]) == 5
    assert balance["candidate_divisions"] == 126
    assert balance["initial_rating"] == 1500
    assert len(set(balance["radiant"]) & set(balance["dire"])) == 0
    assert balance_teams(["same"] * 10, result["elo"])["eligible"] is False
    assert csv_safe_text("=SUM(A1:A2)") == "'=SUM(A1:A2)"
    assert csv_safe_text("  =SUM(A1:A2)") == "'  =SUM(A1:A2)"
    assert csv_safe_text("Jogador") == "Jogador"


def test_synergy_compares_each_player_without_the_partner() -> None:
    def match(match_id: str, winner: str, radiant: list[str], dire: list[str]) -> dict[str, Any]:
        return {
            "id": match_id,
            "payload": {
                "winner": winner,
                "participants": [
                    *({"player_id": player, "side": "radiant"} for player in radiant),
                    *({"player_id": player, "side": "dire"} for player in dire),
                ],
            },
        }

    result = calculate_synergy_rivalry(
        [
            match(
                "together",
                "radiant",
                ["p0", "p1", "p4", "p5", "p6"],
                ["p2", "p3", "p7", "p8", "p9"],
            ),
            match("apart", "dire", ["p0", "p2", "p4", "p5", "p6"], ["p1", "p3", "p7", "p8", "p9"]),
        ]
    )
    pair = next(row for row in result["allies"] if row["player_ids"] == ["p0", "p1"])
    assert pair["matches"] == 1
    assert pair["win_rate"] == 100
    assert pair["first_without"] == {"wins": 0, "matches": 1, "win_rate": 0}
    assert pair["second_without"] == {"wins": 1, "matches": 1, "win_rate": 100}
    assert pair["gain"] == 50


def publish(client: Any, h: Any, run: Any, head: Any = None, restore: bool = False) -> Any:
    return client.post(
        "/api/v1/admin/publication" + ("/restore" if restore else ""),
        headers=h,
        json={
            "run_id": run["id"],
            "expected_publication_id": head,
            "reason": "Publicação controlada de teste",
        },
    )


def test_publication_snapshot_idempotency_staleness_restore_and_failure(
    auth: Any, database: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, h, raw = setup_import(auth, database)
    batch = stage(client, h, raw)
    assert commit(client, h, batch).status_code == 200
    run = client.post("/api/v1/admin/runs", headers=h).json()
    assert client.post("/api/v1/admin/runs", headers=h).json()["id"] == run["id"]
    first = publish(client, h, run)
    assert first.status_code == 200, first.text
    first_body = first.json()
    head = first_body["publication_id"]
    assert client.get("/api/v1/private/status", headers=h).json()["publication_id"] == head
    exported_csv = client.get("/api/v1/publications/current/export.csv", headers=h)
    assert exported_csv.status_code == 200
    assert "jogador,partidas,vitorias,win_rate,kda_agregado" in exported_csv.text
    player_ids = list(
        dict.fromkeys(
            participant["player_id"]
            for match in raw["matches"]
            for participant in match["participants"]
        )
    )
    if len(player_ids) == 10:
        balanced = client.post(
            "/api/v1/simulator/balance",
            headers=h,
            json={"player_ids": player_ids},
        )
        assert balanced.status_code == 200
        assert balanced.json()["eligible"] is True
        assert (
            client.post(
                "/api/v1/simulator/balance",
                headers=h,
                json={"player_ids": [player_ids[0]] * 10},
            ).status_code
            == 422
        )
        unknown = [*player_ids[:9], "unknown-player"]
        assert (
            client.post(
                "/api/v1/simulator/balance",
                headers=h,
                json={"player_ids": unknown},
            ).status_code
            == 422
        )
    player_id = raw["matches"][0]["participants"][0]["player_id"]
    assert (
        client.patch(
            f"/api/v1/admin/catalog/{player_id}",
            headers=h,
            json={"kind": "players", "display_name": "Nome novo", "expected_revision": 1},
        ).status_code
        == 200
    )
    assert publish(client, h, run, head).status_code == 409
    second_run = client.post("/api/v1/admin/runs", headers=h).json()
    second = publish(client, h, second_run, head)
    assert second.status_code == 200
    assert client.get(f"/api/v1/publications/{head}", headers=h).json() == first_body
    assert (
        client.post(
            f"/api/v1/admin/imports/{batch['id']}/rollback",
            headers=h,
            json={"expected_revision": 2, "reason": "Tentativa de reversão após publicação"},
        ).status_code
        == 409
    )
    restored = publish(client, h, run, second.json()["publication_id"], True)
    assert restored.status_code == 200 and restored.json()["snapshot"] == first_body["snapshot"]
    # A failed new calculation cannot replace the pointer or leave a partial run.
    client.patch(
        f"/api/v1/admin/catalog/{player_id}",
        headers=h,
        json={"kind": "players", "display_name": "Outra revisão", "expected_revision": 2},
    )

    def failure(_: Any) -> Any:
        raise RuntimeError("synthetic calculation failure")

    monkeypatch.setattr("nqs_plus_dota_stats.publication_routes.calculate", failure)
    with pytest.raises(RuntimeError, match="synthetic"):
        client.post("/api/v1/admin/runs", headers=h)
    assert client.get("/api/v1/publications/current", headers=h).json() == restored.json()
    assert len(client.get("/api/v1/admin/runs", headers=h).json()) == 2


def test_analysis_version_change_creates_a_new_run(
    auth: Any, database: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, h, _ = setup_import(auth, database)
    first = client.post("/api/v1/admin/runs", headers=h).json()
    monkeypatch.setitem(ANALYSIS_VERSIONS, "advanced", "dota-advanced-test")
    second = client.post("/api/v1/admin/runs", headers=h).json()
    assert first["id"] != second["id"]


def test_concurrent_publication_compare_and_swap(auth: Any, database: Engine) -> None:
    client, h, _ = setup_import(auth, database)
    run = client.post("/api/v1/admin/runs", headers=h).json()
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(publish, client, h, run) for _ in range(2)]
        assert sorted(f.result().status_code for f in futures) == [200, 409]


def test_publication_permissions_and_immutable_database(auth: Any, database: Engine) -> None:
    from sqlalchemy.exc import DBAPIError

    from nqs_plus_dota_stats.account_service import account_session
    from nqs_plus_dota_stats.config import Settings
    from nqs_plus_dota_stats.jwt_auth import Identity

    client, h, _ = setup_import(auth, database)
    run = client.post("/api/v1/admin/runs", headers=h).json()
    _, token, _, _ = auth
    uid = str(uuid4())
    access = token(uid)
    provision(client, access)
    player_headers = headers(access)
    assert client.get("/api/v1/publications/current").status_code == 401
    assert client.get("/api/v1/publications/current", headers=player_headers).status_code == 403
    assert client.post(f"/api/v1/admin/users/{uid}/approve", headers=h).status_code == 200
    assert client.get("/api/v1/admin/runs", headers=player_headers).status_code == 403
    assert client.post("/api/v1/admin/runs", headers=player_headers).status_code == 403
    config = Settings(app_env="test", database_request_role="nqs_request_test")
    if database.dialect.name == "postgresql":
        with account_session(
            database, config, Identity(uid, str(uuid4()), "fixture@example.test")
        ) as db:
            assert db.execute(text("SELECT count(*) FROM app_statistical_runs")).scalar() == 0
    publication = publish(client, h, run)
    assert (
        client.get("/api/v1/publications/current", headers=player_headers).json()
        == publication.json()
    )
    if database.dialect.name == "postgresql":
        admin = client.get("/api/v1/auth/me", headers=h).json()["user_id"]
        with (
            pytest.raises(DBAPIError),
            account_session(
                database, config, Identity(admin, str(uuid4()), "fixture@example.test")
            ) as db,
        ):
            db.execute(text("UPDATE app_statistical_runs SET snapshot=snapshot"))
        with account_session(
            database, config, Identity(uid, str(uuid4()), "fixture@example.test")
        ) as db:
            assert db.execute(text("SELECT count(*) FROM app_statistical_runs")).scalar() == 1
