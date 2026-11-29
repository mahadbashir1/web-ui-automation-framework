"""Test-data fixtures, seeding and data-source availability checks."""

from __future__ import annotations

import pytest

from framework.data import TestDataManager
from framework.data.seeding import seed_database, seed_redis
from framework.fixtures.core import get_settings
from framework.utils.logger import get_logger

log = get_logger("DataFixtures")

#: Gherkin tags that declare a dependency on an external data source
SOURCE_TAGS = ("redis", "database")
AVAILABILITY_KEY = pytest.StashKey[dict]()


def _is_controller(config: pytest.Config) -> bool:
    """True in a normal run and in the xdist controller, False inside xdist workers."""
    return not hasattr(config, "workerinput")


@pytest.hookimpl(tryfirst=True)
def pytest_sessionstart(session: pytest.Session) -> None:
    """Seed the database and Redis once per run (before xdist workers start)."""
    config = session.config
    settings = get_settings(config).data
    manager = TestDataManager(settings)
    availability: dict[str, bool] = {}
    try:
        for source in SOURCE_TAGS:
            availability[source] = manager.is_available(source)
        if _is_controller(config) and settings.auto_seed and not config.option.collectonly:
            if availability["database"]:
                seed_database(settings)
            if availability["redis"]:
                seed_redis(settings)
            else:
                log.warning(
                    "Redis not reachable at %s - @redis scenarios will be %s",
                    settings.redis_url,
                    "FAILED" if settings.require_all_sources else "skipped",
                )
    finally:
        manager.close()
    config.stash[AVAILABILITY_KEY] = availability


def pytest_runtest_setup(item: pytest.Item) -> None:
    """Skip (or fail in CI) scenarios whose data source is not reachable."""
    availability = item.config.stash.get(AVAILABILITY_KEY, {})
    require_all = get_settings(item.config).data.require_all_sources
    for source in SOURCE_TAGS:
        if item.get_closest_marker(source) and not availability.get(source, True):
            message = f"Data source '{source}' is not reachable"
            if require_all:
                pytest.fail(message + " (require_all_sources=true)", pytrace=False)
            pytest.skip(message)


@pytest.fixture(scope="session")
def test_data(pytestconfig: pytest.Config):
    """Session-wide :class:`TestDataManager` (lazy providers, closed at the end)."""
    manager = TestDataManager(get_settings(pytestconfig).data)
    yield manager
    manager.close()
