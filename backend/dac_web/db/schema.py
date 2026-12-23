"""Apply the consolidated dac_web SQL schema."""

from __future__ import annotations

from pathlib import Path

from asyncpg.connection import Connection

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def schema_sql() -> str:
    """Return the dac_web schema SQL bundled with this package."""
    return SCHEMA_PATH.read_text(encoding="utf-8")


async def ensure_schema(conn: Connection) -> None:
    """Apply ``schema.sql`` (idempotent).

    Raises on failure so downstream startup code can decide whether to abort.
    """
    await conn.execute(schema_sql())
