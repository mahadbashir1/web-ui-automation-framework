"""Common contract for every test-data source.

A *data source* (Excel workbook, database, Redis, ...) exposes named *entities*
(a sheet, a table, a Redis key-space). Each entity contains *records* - flat
dictionaries of strings - identified by a unique ``key`` column.
Steps therefore never care where data physically lives:

    users = provider.get("users", "standard")   # same call for every source
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

Record = dict[str, str]
KEY_FIELD = "key"


class DataSourceError(RuntimeError):
    """The data source could not be reached or read."""


class DataNotFoundError(LookupError):
    """The requested entity or record does not exist in the data source."""


def normalise(record: dict[str, Any]) -> Record:
    """Convert every value to ``str`` (``None`` -> ``""``) so all sources behave the same."""
    normalised: Record = {}
    for field, value in record.items():
        if value is None:
            normalised[str(field)] = ""
        elif isinstance(value, float) and value.is_integer():
            normalised[str(field)] = str(int(value))  # Excel stores 54000 as 54000.0
        else:
            normalised[str(field)] = str(value)
    return normalised


class DataProvider(ABC):
    """Base class for all data providers. Subclasses implement :meth:`get_all`."""

    name: str = "base"

    @abstractmethod
    def get_all(self, entity: str) -> list[Record]:
        """Return every record of ``entity``."""

    def get(self, entity: str, key: str) -> Record:
        """Return the record whose ``key`` field equals ``key``."""
        for record in self.get_all(entity):
            if record.get(KEY_FIELD) == key:
                return dict(record)
        raise DataNotFoundError(f"[{self.name}] No record with key '{key}' in '{entity}'")

    def find(self, entity: str, **criteria: str) -> list[Record]:
        """Return records whose fields match all ``criteria`` (string comparison)."""
        return [
            dict(r)
            for r in self.get_all(entity)
            if all(r.get(field) == str(value) for field, value in criteria.items())
        ]

    def is_available(self) -> bool:
        """Whether the underlying source can currently be reached."""
        return True

    def close(self) -> None:  # noqa: B027 - optional hook, most providers hold no resources
        """Release connections / file handles."""

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} name={self.name!r}>"
