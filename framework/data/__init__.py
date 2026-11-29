"""Test-data layer. Importing this package registers every built-in provider."""

from framework.data import database_provider, excel_provider, file_providers, redis_provider  # noqa: F401
from framework.data.base import DataNotFoundError, DataProvider, DataSourceError, Record
from framework.data.manager import TestDataManager
from framework.data.registry import available_providers, create_provider, register_provider

__all__ = [
    "DataNotFoundError",
    "DataProvider",
    "DataSourceError",
    "Record",
    "TestDataManager",
    "available_providers",
    "create_provider",
    "register_provider",
]
