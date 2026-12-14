"""Bring the database to Alembic head before the API starts (container entrypoint).

Decides from the *actual* schema, never from guesses:

* ``alembic_version`` has a revision  -> ``alembic upgrade head``
* no application tables (fresh/empty) -> ``alembic upgrade head`` from base
* exactly the legacy ``sql/init.sql`` table set, unversioned
                                       -> ``alembic stamp <baseline>`` then upgrade
* anything else (partial/unknown)     -> refuse to start, list what was found

Exit status is non-zero on any failure so the container does not start an API
against an unknown schema.
"""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
import time

import asyncpg  # type: ignore[import-untyped]

# Revision whose schema `sql/init.sql` reproduces (plus objects that the later
# migrations create idempotently).
BASELINE_REVISION = "daa1bdfee09a"
BASELINE_TABLES = frozenset(
    {
        "hospitals",
        "simulation_runs",
        "simulation_results",
        "transfer_events",
        "distance_matrix",
    }
)
# Created by the PostGIS extension, not by the application.
EXTENSION_TABLES = frozenset({"spatial_ref_sys"})
CONNECT_TIMEOUT_S = 60


def log(msg: str) -> None:
    print(f"[db-bootstrap] {msg}", flush=True)


async def inspect(dsn: str) -> tuple[set[str], str | None]:
    deadline = time.monotonic() + CONNECT_TIMEOUT_S
    while True:
        try:
            conn = await asyncpg.connect(dsn)
            break
        except (OSError, asyncpg.PostgresError) as e:
            if time.monotonic() > deadline:
                raise RuntimeError(
                    f"database not reachable after {CONNECT_TIMEOUT_S}s: {e}"
                ) from e
            await asyncio.sleep(2)
    try:
        rows = await conn.fetch(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_type = 'BASE TABLE'"
        )
        tables = {r["table_name"] for r in rows} - EXTENSION_TABLES
        version = None
        if "alembic_version" in tables:
            version = await conn.fetchval(
                "SELECT version_num FROM alembic_version LIMIT 1"
            )
        return tables - {"alembic_version"}, version
    finally:
        await conn.close()


def alembic(*args: str) -> None:
    log("alembic " + " ".join(args))
    subprocess.run(["alembic", *args], check=True)


def main() -> int:
    url = os.environ.get("DATABASE_URL")
    if not url:
        log("DATABASE_URL is not set")
        return 1
    dsn = url.replace("+asyncpg", "")
    try:
        tables, version = asyncio.run(inspect(dsn))
    except RuntimeError as e:
        log(str(e))
        return 1

    try:
        if version:
            log(f"schema at revision {version}")
        elif not tables:
            log("empty database: building schema from migrations")
        elif tables == BASELINE_TABLES:
            log(
                f"unversioned legacy init.sql schema: stamping baseline {BASELINE_REVISION}"
            )
            alembic("stamp", BASELINE_REVISION)
        else:
            log(
                "refusing to start: unversioned schema does not match a known state "
                f"(found: {sorted(tables)}; expected none or {sorted(BASELINE_TABLES)})"
            )
            return 1
        alembic("upgrade", "head")
    except subprocess.CalledProcessError as e:
        log(f"migration failed: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
