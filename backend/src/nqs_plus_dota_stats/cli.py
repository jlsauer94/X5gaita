"""Explicit local seeding. Never mutates a production database."""

from .config import Settings
from .database import make_engine
from .repository import seed_demo


def main() -> None:
    settings = Settings()
    if not settings.demo_enabled:
        raise SystemExit("Seed recusado: configure APP_ENV=development e DEMO_MODE=true.")
    engine = make_engine(settings.database_url)
    try:
        inserted = seed_demo(engine)
        print(
            "Demo: 14 jogadores, 100 partidas e 1.000 participações."
            if inserted
            else "Demo já preparada; nenhum registro alterado."
        )
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
