"""Single entry point for test data used by fixtures and step definitions."""

from __future__ import annotations

from framework.config.settings import DataSettings
from framework.data.base import DataProvider, Record
from framework.data.generators import resolve_record
from framework.data.registry import available_providers, create_provider
from framework.utils.logger import get_logger

log = get_logger("TestData")


class TestDataManager:
    """Lazily creates one provider per source and exposes a uniform lookup API.

    Example::

        user = test_data.get("users", "standard", source="redis")
        rows = test_data.get_all("invalid_logins", source="excel")
    """

    __test__ = False  # stop pytest from collecting this class as a test

    def __init__(self, settings: DataSettings) -> None:
        self.settings = settings
        self._providers: dict[str, DataProvider] = {}

    @property
    def sources(self) -> list[str]:
        return available_providers()

    def provider(self, source: str | None = None) -> DataProvider:
        source = (source or self.settings.default_source).lower()
        if source not in self._providers:
            self._providers[source] = create_provider(source, self.settings)
            log.debug("Created data provider %s", self._providers[source])
        return self._providers[source]

    def is_available(self, source: str) -> bool:
        return self.provider(source).is_available()

    def get(self, entity: str, key: str, source: str | None = None, *, resolve: bool = True) -> Record:
        record = self.provider(source).get(entity, key)
        log.info("Loaded %s/%s from %s", entity, key, source or self.settings.default_source)
        return resolve_record(record) if resolve else record

    def get_all(self, entity: str, source: str | None = None, **criteria: str) -> list[Record]:
        provider = self.provider(source)
        records = provider.find(entity, **criteria) if criteria else provider.get_all(entity)
        log.info("Loaded %d %s record(s) from %s", len(records), entity, provider.name)
        return [resolve_record(r) for r in records]

    def close(self) -> None:
        for provider in self._providers.values():
            provider.close()
        self._providers.clear()
