import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import Engine, inspect, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from nqs_plus_dota_stats.config import Settings
from nqs_plus_dota_stats.demo import DATASET_ID
from nqs_plus_dota_stats.main import create_app
from nqs_plus_dota_stats.models import DemoDataset, DemoParticipation
from nqs_plus_dota_stats.repository import read_dataset, seed_demo


def test_seed_and_api_round_trip_are_idempotent(database: Engine) -> None:
    assert seed_demo(database) is True
    first = read_dataset(database)
    assert seed_demo(database) is False
    assert read_dataset(database) == first
    assert first and first.overview.participations == 1000
    with TestClient(create_app(Settings(app_env="test", demo_mode=True), database)) as client:
        response = client.get("/api/v1/demo/dataset")
        assert response.status_code == 200
        assert response.json()["is_synthetic"] is True
        assert response.json()["dataset_id"] == DATASET_ID
        assert len(response.json()["matches"]) == 100
        assert response.headers["cache-control"] == "no-store"
        assert response.headers["x-content-type-options"] == "nosniff"
        assert client.post("/api/v1/demo/dataset").status_code == 405
        assert client.get("/api/v1/players").status_code == 503
        assert client.get("/api/v1/admin/imports").status_code == 503
        for private in ("/api/v1/matches",):
            assert client.get(private).status_code == 404


@pytest.mark.parametrize("environment", ["development", "test", "production"])
def test_demo_is_disabled_by_default(database: Engine, environment: str) -> None:
    settings = Settings(app_env=environment, demo_mode=False)  # type: ignore[arg-type]
    with TestClient(create_app(settings, database)) as client:
        assert client.get("/api/v1/demo/dataset").status_code == 404
        assert client.get("/api/v1/health").json() == {"status": "ok"}
        assert client.get("/api/v1/version").json()["demo_available"] is False


def test_production_cannot_enable_demo() -> None:
    with pytest.raises(ValidationError, match="produção"):
        Settings(app_env="production", demo_mode=True)


def test_missing_seed_and_missing_schema_have_actionable_sanitized_errors(database: Engine) -> None:
    settings = Settings(app_env="test", demo_mode=True)
    with TestClient(create_app(settings, database)) as client:
        assert client.get("/api/v1/demo/dataset").status_code == 404
    from nqs_plus_dota_stats.database import make_engine

    empty = make_engine("sqlite://")
    try:
        with TestClient(create_app(settings, empty)) as client:
            response = client.get("/api/v1/demo/dataset")
            assert response.status_code == 503
            assert "SELECT" not in response.text and "sqlite" not in response.text
    finally:
        empty.dispose()


def test_database_rejects_invalid_slots_stats_duplicates_and_foreign_keys(database: Engine) -> None:
    seed_demo(database)
    for changes in ({"kills": -1}, {"slot": 7}, {"side": "invalid"}, {"player_id": "missing"}):
        with Session(database) as session:
            row = session.scalar(select(DemoParticipation))
            assert row
            with pytest.raises(IntegrityError):
                session.execute(
                    update(DemoParticipation)
                    .where(DemoParticipation.id == row.id)
                    .values(**changes)
                )
                session.flush()
            session.rollback()
    with Session(database) as session:
        rows = list(
            session.scalars(
                select(DemoParticipation).where(DemoParticipation.match_id == "demo-m001")
            )
        )
        with pytest.raises(IntegrityError):
            session.execute(
                update(DemoParticipation)
                .where(DemoParticipation.id == rows[1].id)
                .values(player_id=rows[0].player_id)
            )
        session.rollback()


def test_demo_marker_and_existing_conflicts_are_not_overwritten(database: Engine) -> None:
    seed_demo(database)
    with Session(database) as session:
        with pytest.raises(IntegrityError):
            session.execute(update(DemoDataset).values(is_synthetic=False))
        session.rollback()
        session.execute(update(DemoDataset).values(digest="conflict"))
        session.commit()
    with pytest.raises(ValueError, match="diverge"):
        seed_demo(database)


def test_migration_separates_demo_and_accounts(database: Engine) -> None:
    assert set(inspect(database).get_table_names()) == {
        "alembic_version",
        "demo_datasets",
        "demo_players",
        "demo_heroes",
        "demo_matches",
        "demo_participations",
        "app_profiles",
        "app_user_roles",
        "app_players",
        "app_account_links",
        "app_link_requests",
        "app_revoked_sessions",
        "app_audit_logs",
        "app_heroes",
        "app_aliases",
        "app_steam_accounts",
        "app_match_drafts",
        "app_import_batches",
        "app_imported_matches",
        "app_import_guard",
        "app_statistical_runs",
        "app_publications",
        "app_publication_head",
    }


def test_cors_does_not_trust_arbitrary_origins(database: Engine) -> None:
    with TestClient(create_app(Settings(app_env="test", demo_mode=False), database)) as client:
        denied = client.options(
            "/api/v1/health",
            headers={
                "Origin": "https://untrusted.example",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert denied.status_code == 400
        allowed = client.options(
            "/api/v1/health",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
