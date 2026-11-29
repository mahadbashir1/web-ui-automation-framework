"""Lightweight file-based providers: JSON and CSV (one file per entity)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from framework.data.base import KEY_FIELD, DataNotFoundError, DataProvider, Record, normalise
from framework.data.registry import register_provider


@register_provider("json")
class JsonDataProvider(DataProvider):
    """``<json_dir>/<entity>.json`` containing a list of records or a ``{key: record}`` map."""

    def __init__(self, directory: Path) -> None:
        self.directory = Path(directory)

    @classmethod
    def from_settings(cls, settings) -> JsonDataProvider:
        return cls(settings.json_dir)

    def is_available(self) -> bool:
        return self.directory.is_dir()

    def get_all(self, entity: str) -> list[Record]:
        path = self.directory / f"{entity}.json"
        if not path.exists():
            raise DataNotFoundError(f"[json] File not found: {path.name}")
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = [{KEY_FIELD: key, **value} for key, value in data.items()]
        return [normalise(r) for r in data]


@register_provider("csv")
class CsvDataProvider(DataProvider):
    """``<csv_dir>/<entity>.csv`` with a header row."""

    def __init__(self, directory: Path) -> None:
        self.directory = Path(directory)

    @classmethod
    def from_settings(cls, settings) -> CsvDataProvider:
        return cls(settings.csv_dir)

    def is_available(self) -> bool:
        return self.directory.is_dir()

    def get_all(self, entity: str) -> list[Record]:
        path = self.directory / f"{entity}.csv"
        if not path.exists():
            raise DataNotFoundError(f"[csv] File not found: {path.name}")
        with open(path, newline="", encoding="utf-8") as fh:
            return [normalise(row) for row in csv.DictReader(fh)]
