"""One migration authority for local PostgreSQL, Supabase and demo SQLite."""

from alembic import context

from nqs_plus_dota_stats import (
    auth_models,  # noqa: F401
    catalog_models,  # noqa: F401
    import_models,  # noqa: F401
    publication_models,  # noqa: F401
)
from nqs_plus_dota_stats.config import Settings
from nqs_plus_dota_stats.database import make_engine
from nqs_plus_dota_stats.models import Base

target_metadata = Base.metadata


def run() -> None:
    settings = Settings()
    url = settings.migration_database_url or settings.database_url
    if context.is_offline_mode():
        context.configure(
            url=url,
            target_metadata=target_metadata,
            literal_binds=True,
            dialect_opts={"paramstyle": "named"},
        )
        with context.begin_transaction():
            context.run_migrations()
        return
    engine = make_engine(url)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run()
