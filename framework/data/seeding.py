"""Seed the database and Redis from version-controlled files in ``test_data/``.

Seeding is idempotent: tables are dropped/re-created and Redis entities are
cleared before loading, so every run starts from the same known state.
"""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import text

from framework.config.settings import DataSettings
from framework.data.database_provider import DatabaseDataProvider
from framework.data.redis_provider import RedisDataProvider
from framework.utils.logger import get_logger

log = get_logger("Seeder")


def _sql_statements(path: Path) -> list[str]:
    content = "\n".join(
        line for line in path.read_text(encoding="utf-8").splitlines() if not line.strip().startswith("--")
    )
    return [stmt.strip() for stmt in content.split(";") if stmt.strip()]


def seed_database(settings: DataSettings) -> int:
    """Create the schema and load seed rows. Returns the number of statements executed."""
    if settings.database_url.startswith("sqlite:///"):
        Path(settings.database_url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    provider = DatabaseDataProvider(settings.database_url)
    statements = _sql_statements(settings.database_schema) + _sql_statements(settings.database_seed)
    try:
        with provider.engine.begin() as conn:
            for statement in statements:
                conn.execute(text(statement))
    finally:
        provider.close()
    log.info("Seeded database (%s) with %d statements", provider.url.split("@")[-1], len(statements))
    return len(statements)


def seed_redis(settings: DataSettings) -> int:
    """Load ``redis/seed.json`` ({entity: [records]}) into Redis. Returns record count."""
    data: dict[str, list[dict[str, str]]] = json.loads(settings.redis_seed.read_text(encoding="utf-8"))
    provider = RedisDataProvider(settings.redis_url, settings.redis_prefix)
    count = 0
    try:
        for entity, records in data.items():
            provider.clear_entity(entity)
            for record in records:
                provider.put(entity, record)
                count += 1
    finally:
        provider.close()
    log.info("Seeded Redis (%s) with %d records", settings.redis_url, count)
    return count
