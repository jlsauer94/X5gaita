"""Measure a synthetic 100-match XLSX preview in a disposable, migrated SQLite database."""

import json
import os
import platform
import subprocess
import sys
import time
import tracemalloc
from datetime import UTC, datetime, timedelta
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import NAMESPACE_URL, uuid5

from nqs_plus_dota_stats.auth_models import CompetitivePlayer
from nqs_plus_dota_stats.catalog_models import Hero
from nqs_plus_dota_stats.database import make_engine
from nqs_plus_dota_stats.excel_import import excel_records, read_excel, template_bytes
from nqs_plus_dota_stats.import_service import preview
from openpyxl import load_workbook
from sqlalchemy.orm import Session


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    temporary = root / ".tmp"
    temporary.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=temporary, prefix="import-benchmark-") as directory:
        url = f"sqlite:///{(Path(directory) / 'benchmark.sqlite3').as_posix()}"
        env = {
            **os.environ,
            "APP_ENV": "test",
            "DEMO_MODE": "false",
            "AUTH_ENABLED": "false",
            "DATABASE_URL": url,
            "MIGRATION_DATABASE_URL": "",
        }
        subprocess.run(
            [
                sys.executable,
                "-m",
                "alembic",
                "-c",
                "backend/alembic.ini",
                "upgrade",
                "head",
            ],
            cwd=root,
            env=env,
            check=True,
        )
        engine = make_engine(url)
        try:
            with Session(engine) as db:
                for i in range(10):
                    db.add(
                        CompetitivePlayer(
                            id=str(uuid5(NAMESPACE_URL, f"fixture-player-{i}")),
                            display_name=f"Fixture Player {i}",
                        )
                    )
                    db.add(
                        Hero(
                            id=str(uuid5(NAMESPACE_URL, f"fixture-hero-{i}")),
                            display_name=f"Fixture Hero {i}",
                            attribute="Desconhecido",
                        )
                    )
                db.commit()
            book = load_workbook(BytesIO(template_bytes()))
            for i in range(100):
                stamp = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(hours=i)
                book["PARTIDAS"].append(
                    [
                        str(i),
                        stamp.date().isoformat(),
                        stamp.time().isoformat(),
                        40,
                        "radiant",
                    ]
                )
                for p in range(10):
                    book["JOGADORES"].append(
                        [
                            str(i),
                            None,
                            f"Fixture Player {p}",
                            "radiant" if p < 5 else "dire",
                            f"Fixture Hero {p}",
                            1,
                            0,
                            1,
                            1000,
                        ]
                    )
            stream = BytesIO()
            book.save(stream)
            book.close()
            source = stream.getvalue()
            tracemalloc.start()
            start = time.perf_counter()
            records = excel_records(read_excel(source), {})
            parsed = time.perf_counter()
            with Session(engine) as db:
                report = preview(db, {"matches": records, "timezone": "UTC"})
            finished = time.perf_counter()
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            print(
                json.dumps(
                    {
                        "python": platform.python_version(),
                        "platform": platform.platform(),
                        "matches": len(report["records"]),
                        "errors": len(report["errors"]),
                        "xlsx_bytes": len(source),
                        "parse_seconds": round(parsed - start, 3),
                        "validation_seconds": round(finished - parsed, 3),
                        "total_seconds": round(finished - start, 3),
                        "python_peak_mib": round(peak / 1024**2, 2),
                    },
                    indent=2,
                )
            )
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
