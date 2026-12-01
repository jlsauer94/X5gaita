"""Run tests against real, locally embedded PostgreSQL and stop it afterward."""

import os
import subprocess
import sys
from pathlib import Path

import embedded_postgres


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    directory = root / ".tmp" / "phase03-postgres"
    directory.parent.mkdir(exist_ok=True)
    with embedded_postgres.get_server(directory, cleanup_mode="stop") as pg:
        env = os.environ.copy()
        env["TEST_POSTGRES_URL"] = pg.get_uri().replace(
            "postgresql://", "postgresql+psycopg://", 1
        )
        # Never inherit a migration override pointing at a real database in a test run.
        env.pop("MIGRATION_DATABASE_URL", None)
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-c",
                "backend/pyproject.toml",
                "backend/tests",
                *sys.argv[1:],
            ],
            cwd=root,
            env=env,
            check=False,
        )
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
