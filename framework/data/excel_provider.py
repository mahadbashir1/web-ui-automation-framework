"""Excel (.xlsx) data provider - each worksheet is an entity, row 1 holds the headers."""

from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from framework.data.base import DataNotFoundError, DataProvider, DataSourceError, Record, normalise
from framework.data.registry import register_provider


@register_provider("excel")
class ExcelDataProvider(DataProvider):
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self._cache: dict[str, list[Record]] = {}

    @classmethod
    def from_settings(cls, settings) -> ExcelDataProvider:
        return cls(settings.excel_path)

    def is_available(self) -> bool:
        return self.path.exists()

    def sheets(self) -> list[str]:
        workbook = self._open()
        try:
            return list(workbook.sheetnames)
        finally:
            workbook.close()

    def _open(self):
        if not self.path.exists():
            raise DataSourceError(f"Excel file not found: {self.path}")
        return load_workbook(self.path, read_only=True, data_only=True)

    def get_all(self, entity: str) -> list[Record]:
        if entity in self._cache:
            return [dict(r) for r in self._cache[entity]]
        workbook = self._open()
        try:
            if entity not in workbook.sheetnames:
                raise DataNotFoundError(f"[excel] Sheet '{entity}' not found in {self.path.name}")
            rows = workbook[entity].iter_rows(values_only=True)
            headers = [str(h).strip() for h in next(rows, ()) if h is not None]
            records = [
                normalise(dict(zip(headers, row, strict=False)))
                for row in rows
                if row and any(cell not in (None, "") for cell in row)
            ]
        finally:
            workbook.close()
        self._cache[entity] = records
        return [dict(r) for r in records]
