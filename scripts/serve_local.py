"""Local launcher for demo OR configured accounts; never mixes their data."""

import os
from pathlib import Path

import uvicorn
from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from nqs_plus_dota_stats.config import Settings
from nqs_plus_dota_stats.database import make_engine
from nqs_plus_dota_stats.repository import seed_demo


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    load_dotenv(root / ".env", override=False)
    os.environ.setdefault("APP_ENV", "development")
    auth = os.environ.get("AUTH_ENABLED", "false").lower() in {"1", "true"}
    os.environ.setdefault("DEMO_MODE", "false" if auth else "true")
    config = Settings()
    if config.app_env != "development":
        raise SystemExit("Use este lançador somente para desenvolvimento local.")
    command.upgrade(Config(str(root / "backend/alembic.ini")), "head")
    if config.demo_enabled:
        engine = make_engine(config.database_url)
        try:
            seed_demo(engine)
        finally:
            engine.dispose()
    uvicorn.run("nqs_plus_dota_stats.main:app", host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
