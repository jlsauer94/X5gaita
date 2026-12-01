import copy
import hashlib
from io import BytesIO
from typing import Any
from uuid import uuid4

import pytest
from fastapi import HTTPException
from openpyxl import Workbook, load_workbook
from sqlalchemy import Engine, select, text
from sqlalchemy.orm import Session
from test_auth import headers, provision
from test_catalog import admin_client

from nqs_plus_dota_stats.excel_import import excel_records, read_excel, template_bytes
from nqs_plus_dota_stats.import_models import ImportedMatch

BASE = "/api/v1/admin/imports"


def setup_import(auth: Any, database: Engine) -> tuple[Any, dict[str, str], dict[str, Any]]:
    client, access = admin_client(auth, database)
    h = headers(access)
    participants = []
    for index in range(10):
        player = client.post(
            "/api/v1/admin/catalog",
            headers=h,
            json={"kind": "players", "display_name": f"Test Player {index}"},
        ).json()
        hero = client.post(
            "/api/v1/admin/catalog",
            headers=h,
            json={
                "kind": "heroes",
                "display_name": f"Test Hero {index}",
                "attribute": "Desconhecido",
            },
        ).json()
        participants.append(
            {
                "player_id": player["id"],
                "hero_id": hero["id"],
                "side": "radiant" if index < 5 else "dire",
                "kills": index,
                "deaths": 0,
                "assists": 1,
                "net_worth": 1000,
            }
        )
    raw = {
        "timezone": "America/Cuiaba",
        "matches": [
            {
                "external_id": "fixture-1",
                "started_at": "2026-11-30T20:00:00",
                "duration_seconds": 2400,
                "winner": "radiant",
                "participants": participants,
            }
        ],
    }
    return client, h, raw


def stage(client: Any, h: dict[str, str], raw: dict[str, Any]) -> dict[str, Any]:
    response = client.post(f"{BASE}/manual", headers=h, json=raw)
    assert response.status_code == 201, response.text
    return response.json()


def commit(client: Any, h: dict[str, str], batch: dict[str, Any], **extra: Any) -> Any:
    return client.post(
        f"{BASE}/{batch['id']}/confirm",
        headers=h,
        json={
            "expected_revision": batch["revision"],
            "report_digest": batch["report"]["digest"],
            **extra,
        },
    )


def test_manual_lifecycle_duplicates_rollback_original_and_audit(
    auth: Any, database: Engine
) -> None:
    client, h, raw = setup_import(auth, database)
    batch = stage(client, h, raw)
    assert not batch["report"]["errors"]
    record = batch["report"]["records"][0]
    assert record["payload"]["started_at"] == "2026-12-01T00:00:00Z"
    assert record["payload"]["participants"][0]["gpm"] is None
    assert record["coverage"]["bans"] is False
    original = client.get(f"{BASE}/{batch['id']}/original", headers=h)
    assert hashlib.sha256(original.content).hexdigest() == batch["source_sha256"]
    result = commit(client, h, batch)
    assert result.status_code == 200, result.text
    assert commit(client, h, batch).status_code == 409
    duplicate = stage(client, h, raw)
    assert "Duplicata" in str(duplicate["report"]["errors"])
    assert commit(client, h, duplicate).status_code == 422
    raw["matches"][0]["participants"][0]["kills"] += 1
    conflict = stage(client, h, raw)
    assert "Conflito" in str(conflict["report"]["errors"])
    rollback = client.post(
        f"{BASE}/{batch['id']}/rollback",
        headers=h,
        json={"expected_revision": 2, "reason": "Correção da origem de teste"},
    )
    assert rollback.status_code == 200 and rollback.json()["status"] == "ROLLED_BACK"
    assert client.get(f"{BASE}/{batch['id']}/original", headers=h).content == original.content
    with Session(database) as db:
        match = db.scalar(select(ImportedMatch))
        assert match is not None and match.active is False
    replacement = stage(client, h, raw)
    assert commit(client, h, replacement).status_code == 200
    audit = client.get("/api/v1/admin/audit", headers=h).json()
    assert {"IMPORT_PREVIEWED", "IMPORT_CONFIRMED", "IMPORT_ROLLED_BACK"} <= {
        r["action"] for r in audit
    }
    assert len(client.get(BASE, headers=h).json()) == 4


def test_stale_catalog_and_possible_duplicate_require_review(auth: Any, database: Engine) -> None:
    client, h, raw = setup_import(auth, database)
    batch = stage(client, h, raw)
    hero_id = raw["matches"][0]["participants"][0]["hero_id"]
    assert (
        client.patch(
            f"/api/v1/admin/catalog/{hero_id}",
            headers=h,
            json={
                "kind": "heroes",
                "display_name": "Renamed",
                "attribute": "Desconhecido",
                "expected_revision": 1,
            },
        ).status_code
        == 200
    )
    assert commit(client, h, batch).status_code == 409
    refreshed = client.post(
        f"{BASE}/{batch['id']}/revalidate", headers=h, json={"expected_revision": 1}
    ).json()
    assert refreshed["revision"] == 2
    assert commit(client, h, refreshed).status_code == 200
    raw["matches"][0]["external_id"] = "different-id"
    raw["matches"][0]["participants"][0]["kills"] += 1
    near = stage(client, h, raw)
    assert near["report"]["warnings"][0]["code"] == "POSSIBLE_DUPLICATE"
    assert commit(client, h, near).status_code == 422
    assert (
        commit(
            client,
            h,
            near,
            acknowledged=[0],
            reason="Confirmadas duas partidas distintas na origem",
        ).status_code
        == 200
    )


def test_invalid_stats_teams_dates_and_ambiguous_alias_are_blocked(
    auth: Any, database: Engine
) -> None:
    client, h, raw = setup_import(auth, database)
    mutations = [
        lambda m: m["participants"].pop(),
        lambda m: m["participants"][0].update(kills=-1),
        lambda m: m["participants"][0].update(kills=True),
        lambda m: m["participants"][0].update(side="dire"),
        lambda m: m.update(started_at="2026-11-30"),
        lambda m: m.update(participants="invalid"),
    ]
    for mutate in mutations:
        invalid = copy.deepcopy(raw)
        mutate(invalid["matches"][0])
        # Date-only cannot supply a valid match clock.
        report = stage(client, h, invalid)
        assert report["report"]["errors"], invalid
        assert commit(client, h, report).status_code == 422
    for p in raw["matches"][0]["participants"][:2]:
        assert (
            client.post(
                "/api/v1/admin/catalog",
                headers=h,
                json={
                    "kind": "aliases",
                    "display_name": "ambiguous",
                    "target_kind": "players",
                    "target_id": p["player_id"],
                },
            ).status_code
            == 201
        )
    raw["matches"][0]["participants"][0]["player_id"] = "ambiguous"
    assert "ambígua" in str(stage(client, h, raw)["report"]["errors"])


def test_import_permissions_and_upload_bounds(auth: Any, database: Engine) -> None:
    client, token, _, _ = auth
    assert client.get(BASE).status_code == 401
    access = token(str(uuid4()))
    provision(client, access)
    for endpoint in (BASE, f"{BASE}/template"):
        assert client.get(endpoint, headers=headers(access)).status_code == 403
    assert (
        client.post(f"{BASE}/inspect", headers=headers(access), content=b"bad").status_code == 403
    )
    client, access = admin_client(auth, database)
    h = headers(access)
    batch = stage(client, h, {"matches": [{}]})
    assert client.get(f"{BASE}/{batch['id']}", headers=h).status_code == 200
    assert client.post(f"{BASE}/inspect", headers=h, content=b"invalid").status_code == 422
    assert (
        client.post(f"{BASE}/manual", headers=h, content=b"x" * (2 * 1024 * 1024 + 1)).status_code
        == 413
    )
    if database.dialect.name == "postgresql":
        # Authenticated claims for a pending player must not read private originals directly.
        from nqs_plus_dota_stats.account_service import account_session
        from nqs_plus_dota_stats.config import Settings
        from nqs_plus_dota_stats.jwt_auth import Identity

        uid = str(uuid4())
        provision(client, token(uid))
        with account_session(
            database,
            Settings(app_env="test", database_request_role="nqs_request_test"),
            Identity(uid, str(uuid4()), "fixture@example.test"),
        ) as db:
            assert db.scalars(select(ImportedMatch)).all() == []
            assert db.execute(text("SELECT count(*) FROM app_import_batches")).scalar() == 0


def test_postgres_original_columns_cannot_be_overwritten(auth: Any, database: Engine) -> None:
    if database.dialect.name != "postgresql":
        pytest.skip("Column privileges require PostgreSQL.")
    from sqlalchemy.exc import DBAPIError

    from nqs_plus_dota_stats.account_service import account_session
    from nqs_plus_dota_stats.config import Settings
    from nqs_plus_dota_stats.jwt_auth import Identity

    client, h, raw = setup_import(auth, database)
    batch = stage(client, h, raw)
    assert commit(client, h, batch).status_code == 200
    uid = client.get("/api/v1/auth/me", headers=h).json()["user_id"]
    config = Settings(app_env="test", database_request_role="nqs_request_test")
    identity = Identity(uid, str(uuid4()), "fixture@example.test")
    for sql in (
        "UPDATE app_import_batches SET source_blob=source_blob",
        "UPDATE app_import_batches SET raw_payload=raw_payload",
        "UPDATE app_imported_matches SET payload=payload",
    ):
        with pytest.raises(DBAPIError), account_session(database, config, identity) as db:
            db.execute(text(sql))


def test_excel_template_mapping_and_formula_rejection() -> None:
    template = template_bytes()
    assert set(read_excel(template)) == {"PARTIDAS", "JOGADORES", "DRAFT"}
    book = load_workbook(BytesIO(template))
    book["PARTIDAS"].append(["1", "2026-11-30", "20:00", 40, "radiant"])
    book["JOGADORES"].append(["1", None, "Player", "radiant", "Hero", 0, 0, 1, 1000])
    output = BytesIO()
    book.save(output)
    book.close()
    records = excel_records(read_excel(output.getvalue()), {})
    assert records[0]["duration_seconds"] == 2400
    assert records[0]["participants"][0]["gpm"] is None
    single = Workbook()
    sheet = single.active
    sheet.append(
        [
            "match",
            "date",
            "clock",
            "duration",
            "winner",
            "nick",
            "side",
            "hero",
            "k",
            "d",
            "a",
            "nw",
        ]
    )
    sheet.append(
        ["1", "2026-11-30", "20:00", 40, "radiant", "Player", "radiant", "Hero", 0, 0, 1, 1000]
    )
    output = BytesIO()
    single.save(output)
    mapping = dict(
        zip(
            [
                "ID_PARTIDA",
                "DATA",
                "HORARIO",
                "DURACAO_MINUTOS",
                "TIME_VENCEDOR",
                "JOGADOR",
                "TIME",
                "HEROI",
                "K",
                "D",
                "A",
                "NETWORTH",
            ],
            [c.value for c in sheet[1]],
            strict=True,
        )
    )
    assert (
        excel_records(read_excel(output.getvalue()), mapping)[0]["participants"][0]["net_worth"]
        == 1000
    )
    sheet["A2"] = "=1+1"
    output = BytesIO()
    single.save(output)
    single.close()
    with pytest.raises(HTTPException) as exc:
        read_excel(output.getvalue())
    assert exc.value.status_code == 422


def test_excel_authenticated_preview_and_error_responses(auth: Any, database: Engine) -> None:
    client, h, raw = setup_import(auth, database)
    response = client.get(f"{BASE}/template", headers=h)
    assert response.status_code == 200
    book = load_workbook(BytesIO(response.content))
    book["PARTIDAS"].append(["1", "30/11/2026", "20:00:00", 40, "radiant"])
    for p in raw["matches"][0]["participants"]:
        book["JOGADORES"].append(
            ["1", None, p["player_id"], p["side"], p["hero_id"], 0, 0, 1, 1000]
        )
    stream = BytesIO()
    book.save(stream)
    original = stream.getvalue()
    inspection = client.post(f"{BASE}/inspect", headers=h, content=original)
    assert inspection.status_code == 200 and inspection.json()["sheets"][1]["rows"] == 10
    batch = client.post(f"{BASE}/excel", headers=h, content=original)
    assert batch.status_code == 201, batch.text
    assert batch.json()["report"]["errors"] == []
    assert commit(client, h, batch.json()).status_code == 200
    assert client.get(f"{BASE}/{batch.json()['id']}/original", headers=h).content == original
    for query in ("mapping=invalid", "mapping=[]", "timezone=Invalid/Timezone"):
        assert client.post(f"{BASE}/excel?{query}", headers=h, content=original).status_code == 422
    assert client.post(f"{BASE}/excel", headers=h, content=template_bytes()).status_code == 422
    book["JOGADORES"]["J2"] = "derrota"
    stream = BytesIO()
    book.save(stream)
    book.close()
    assert client.post(f"{BASE}/excel", headers=h, content=stream.getvalue()).status_code == 422


def test_draft_and_dst_validation_and_steam_resolution(auth: Any, database: Engine) -> None:
    client, h, raw = setup_import(auth, database)
    first = raw["matches"][0]["participants"][0]
    assert (
        client.post(
            "/api/v1/admin/catalog",
            headers=h,
            json={"kind": "steam-accounts", "player_id": first["player_id"], "account_id": "12345"},
        ).status_code
        == 201
    )
    first["steam_account_id"] = "12345"
    assert stage(client, h, raw)["report"]["errors"] == []
    first["steam_account_id"] = "12346"
    assert stage(client, h, raw)["report"]["errors"]
    first.pop("steam_account_id")
    raw["matches"][0]["draft"] = [{"type": "BAN", "hero_id": first["hero_id"]}]
    assert stage(client, h, raw)["report"]["errors"]
    raw["matches"][0]["draft"] = [{"type": "PICK", "hero_id": first["hero_id"], "side": "dire"}]
    assert stage(client, h, raw)["report"]["errors"]
    raw["matches"][0]["draft"] = [{"type": "PICK", "hero_id": first["hero_id"], "side": "radiant"}]
    assert not stage(client, h, raw)["report"]["errors"]
    raw["timezone"] = "America/New_York"
    for stamp in ("2026-03-08T02:30:00", "2026-11-01T01:30:00"):
        raw["matches"][0]["started_at"] = stamp
        assert stage(client, h, raw)["report"]["errors"]
    raw["matches"][0]["started_at"] = "2026-11-01T01:30:00-04:00"
    assert not stage(client, h, raw)["report"]["errors"]


def test_lock_protects_future_published_matches_and_batch_repetition(
    auth: Any, database: Engine
) -> None:
    client, h, raw = setup_import(auth, database)
    repeated = copy.deepcopy(raw)
    repeated["matches"].append(copy.deepcopy(repeated["matches"][0]))
    invalid = stage(client, h, repeated)
    assert "repetida" in str(invalid["report"]["errors"])
    assert commit(client, h, invalid).status_code == 422
    batch = stage(client, h, raw)
    assert commit(client, h, batch).status_code == 200
    with Session(database) as db:
        match = db.scalar(select(ImportedMatch))
        assert match is not None
        match.locked = True
        db.commit()
    result = client.post(
        f"{BASE}/{batch['id']}/rollback",
        headers=h,
        json={"expected_revision": 2, "reason": "Reversão da origem autorizada"},
    )
    assert result.status_code == 409
    assert client.get(f"{BASE}/{batch['id']}", headers=h).json()["status"] == "CONFIRMED"


def test_concurrent_confirmation_never_inserts_two_active_matches(
    auth: Any, database: Engine
) -> None:
    from concurrent.futures import ThreadPoolExecutor

    client, h, raw = setup_import(auth, database)
    one = stage(client, h, raw)
    two = stage(client, h, raw)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(commit, client, h, b) for b in (one, two)]
        statuses = sorted(f.result().status_code for f in futures)
    assert statuses == [200, 409]
    with Session(database) as db:
        assert (
            len(db.scalars(select(ImportedMatch).where(ImportedMatch.active.is_(True))).all()) == 1
        )


def test_zip_limits_external_links_and_bad_headers() -> None:
    from zipfile import ZipFile

    for filename, content in (
        ("xl/externalLinks/externalLink1.xml", b"x"),
        ("xl/vbaProject.bin", b"x"),
        ("oversized", b"x" * (20 * 1024 * 1024 + 1)),
    ):
        stream = BytesIO()
        with ZipFile(stream, "w", compression=8) as archive:
            archive.writestr(filename, content)
            archive.writestr("xl/workbook.xml", b"x")
        with pytest.raises(HTTPException) as error:
            read_excel(stream.getvalue())
        assert error.value.status_code == 422
    for row in (["A", "a"], ["A", None, "B"], ["A"] * 41):
        book = Workbook()
        book.active.append(row)
        stream = BytesIO()
        book.save(stream)
        book.close()
        with pytest.raises(HTTPException):
            read_excel(stream.getvalue())
