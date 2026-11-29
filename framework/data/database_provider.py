"""Relational database provider built on SQLAlchemy.

Any database SQLAlchemy supports works by changing ``DB_URL``:
    sqlite:///test_data/database/test_data.db                 (default, zero setup)
    postgresql+psycopg://qa:qa@localhost:5432/qa_test_data     (used in CI)
    mysql+pymysql://user:pass@host/db                          (install PyMySQL)
Each table is an entity; table names are validated against the schema to
prevent SQL injection through step text.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import MetaData, Table, create_engine, inspect, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from framework.data.base import DataNotFoundError, DataProvider, DataSourceError, Record, normalise
from framework.data.registry import register_provider


@register_provider("database")
class DatabaseDataProvider(DataProvider):
    def __init__(self, url: str) -> None:
        self.url = url
        self._engine: Engine | None = None

    @classmethod
    def from_settings(cls, settings) -> DatabaseDataProvider:
        return cls(settings.database_url)

    @property
    def engine(self) -> Engine:
        if self._engine is None:
            self._engine = create_engine(self.url, future=True, pool_pre_ping=True)
        return self._engine

    @property
    def dialect(self) -> str:
        return self.engine.dialect.name

    def is_available(self) -> bool:
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True
        except SQLAlchemyError:
            return False

    def tables(self) -> list[str]:
        return inspect(self.engine).get_table_names()

    def _table(self, entity: str) -> Table:
        if entity not in self.tables():
            raise DataNotFoundError(f"[database] Table '{entity}' does not exist")
        return Table(entity, MetaData(), autoload_with=self.engine)

    def get_all(self, entity: str) -> list[Record]:
        try:
            table = self._table(entity)
            with self.engine.connect() as conn:
                rows = conn.execute(select(table)).mappings().all()
        except SQLAlchemyError as exc:
            raise DataSourceError(f"[database] Failed to read '{entity}': {exc}") from exc
        return [normalise(dict(row)) for row in rows]

    def get(self, entity: str, key: str) -> Record:
        try:
            table = self._table(entity)
            with self.engine.connect() as conn:
                row = conn.execute(select(table).where(table.c.key == key)).mappings().first()
        except SQLAlchemyError as exc:
            raise DataSourceError(f"[database] Failed to read '{entity}': {exc}") from exc
        if row is None:
            raise DataNotFoundError(f"[database] No record with key '{key}' in '{entity}'")
        return normalise(dict(row))

    def query(self, sql: str, **params: Any) -> list[Record]:
        """Run a parameterised read-only query, e.g. ``query("... WHERE tier = :t", t="premium")``."""
        with self.engine.connect() as conn:
            rows = conn.execute(text(sql), params).mappings().all()
        return [normalise(dict(row)) for row in rows]

    def close(self) -> None:
        if self._engine is not None:
            self._engine.dispose()
            self._engine = None
