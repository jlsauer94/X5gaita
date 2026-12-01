"""Prepare and serve the local-only demonstration. Run from an isolated venv."""

import argparse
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
    parser = argparse.ArgumentParser(description="Demonstração NQS+ local")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        raise SystemExit("Porta local inválida.")
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    load_dotenv(root / ".env", override=False)
    os.environ.setdefault("APP_ENV", "development")
    os.environ.setdefault("DEMO_MODE", "true")
    settings = Settings()
    if not settings.demo_enabled:
        raise SystemExit(
            "Este comando prepara somente demonstração em desenvolvimento."
        )
    command.upgrade(Config(str(root / "backend" / "alembic.ini")), "head")
    engine = make_engine(settings.database_url)
    try:
        seed_demo(engine)
    finally:
        engine.dispose()
    uvicorn.run("nqs_plus_dota_stats.main:app", host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
