from typing import Any
from uuid import uuid4

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError
from test_auth import headers, provision

from nqs_plus_dota_stats.account_admin import bootstrap_admin
from nqs_plus_dota_stats.account_service import account_session
from nqs_plus_dota_stats.config import Settings
from nqs_plus_dota_stats.jwt_auth import Identity


def admin_client(auth: Any, database: Engine) -> tuple[Any, str]:
    client, token, _, _ = auth
    uid = str(uuid4())
    access = token(uid)
    provision(client, access)
    bootstrap_admin(database, uid)
    return client, access


def test_catalog_crud_conflict_archive_and_audit(auth: Any, database: Engine) -> None:
    client, access = admin_client(auth, database)
    h = headers(access)
    created = client.post(
        "/api/v1/admin/catalog",
        headers=h,
        json={"kind": "players", "display_name": "Fixture Player"},
    )
    assert created.status_code == 201, created.text
    row = created.json()
    assert (
        client.get("/api/v1/admin/catalog/players?search=Fixture", headers=h).json()[0]["id"]
        == row["id"]
    )
    assert client.get("/api/v1/admin/catalog/players?search=%25", headers=h).json() == []
    edited = client.patch(
        f"/api/v1/admin/catalog/{row['id']}",
        headers=h,
        json={
            "kind": "players",
            "display_name": "Renamed fixture",
            "active": False,
            "expected_revision": 1,
        },
    )
    assert edited.status_code == 200 and edited.json()["revision"] == 2
    assert (
        client.patch(
            f"/api/v1/admin/catalog/{row['id']}",
            headers=h,
            json={
                "kind": "players",
                "display_name": "Stale",
                "expected_revision": 1,
            },
        ).status_code
        == 409
    )
    assert client.get("/api/v1/players", headers=h).json() == []
    audit_rows = client.get("/api/v1/admin/audit", headers=h).json()
    change = next(a for a in audit_rows if a["action"] == "CATALOG_UPDATED")
    assert change["before_values"]["display_name"] == "Fixture Player"
    assert change["after_values"]["active"] is False
    assert change["created_at"].endswith("+00:00")
    assert client.delete(f"/api/v1/admin/catalog/{row['id']}", headers=h).status_code == 405


def test_alias_normalization_foreign_keys_and_account_uniqueness(
    auth: Any, database: Engine
) -> None:
    client, access = admin_client(auth, database)
    h = headers(access)
    player = client.post(
        "/api/v1/admin/catalog",
        headers=h,
        json={"kind": "players", "display_name": "Alias fixture"},
    ).json()
    alias = {
        "kind": "aliases",
        "display_name": "  My   Alias ",
        "target_kind": "players",
        "target_id": player["id"],
    }
    assert client.post("/api/v1/admin/catalog", headers=h, json=alias).status_code == 201
    assert (
        client.post(
            "/api/v1/admin/catalog", headers=h, json={**alias, "display_name": "my alias"}
        ).status_code
        == 409
    )
    steam = {"kind": "steam-accounts", "account_id": "123456", "player_id": player["id"]}
    assert client.post("/api/v1/admin/catalog", headers=h, json=steam).status_code == 201
    assert client.post("/api/v1/admin/catalog", headers=h, json=steam).status_code == 409
    assert (
        client.post(
            "/api/v1/admin/catalog", headers=h, json={**steam, "account_id": "4294967296"}
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/admin/catalog", headers=h, json={**alias, "target_id": str(uuid4())}
        ).status_code
        == 409
    )


def test_heroes_and_private_match_metadata_do_not_publish(auth: Any, database: Engine) -> None:
    client, access = admin_client(auth, database)
    h = headers(access)
    assert (
        client.post(
            "/api/v1/admin/catalog",
            headers=h,
            json={
                "kind": "heroes",
                "display_name": "Hero fixture",
                "attribute": "Desconhecido",
                "external_id": None,
            },
        ).status_code
        == 201
    )
    draft = {
        "kind": "matches",
        "display_name": "Private draft",
        "started_at": None,
        "duration_seconds": None,
        "winner": None,
        "notes": "Metadata only",
    }
    assert client.post("/api/v1/admin/catalog", headers=h, json=draft).status_code == 201
    assert (
        client.post(
            "/api/v1/admin/catalog", headers=h, json={**draft, "started_at": "2026-12-01T12:00:00"}
        ).status_code
        == 422
    )
    assert client.get("/api/v1/private/status", headers=h).json()["publication_id"] is None


def test_player_cannot_read_or_mutate_administrative_catalogs(auth: Any, database: Engine) -> None:
    client, access = admin_client(auth, database)
    _, token, _, _ = auth
    uid = str(uuid4())
    player_token = token(uid)
    provision(client, player_token)
    client.post(f"/api/v1/admin/users/{uid}/approve", headers=headers(access))
    h = headers(player_token)
    assert client.get("/api/v1/admin/catalog/players", headers=h).status_code == 403
    assert (
        client.post(
            "/api/v1/admin/catalog",
            headers=h,
            json={"kind": "players", "display_name": "Blocked write"},
        ).status_code
        == 403
    )
    assert client.get("/api/v1/admin/audit", headers=h).status_code == 403
    if database.dialect.name == "postgresql":
        config = Settings(app_env="test", database_request_role="nqs_request_test")
        with pytest.raises(DBAPIError):
            with account_session(
                database, config, Identity(uid, str(uuid4()), "fixture@example.invalid")
            ) as session:
                session.execute(
                    text(
                        "INSERT INTO app_heroes (id,display_name,attribute,active,revision) "
                        "VALUES ('bad','bad','bad',true,1)"
                    )
                )
