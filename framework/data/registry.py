"""Plug-in registry for data providers.

Adding a new source (e.g. MongoDB, a REST API, Google Sheets) only requires a
new class decorated with ``@register_provider("name")`` - no other framework
code changes. This is the Open/Closed principle applied to test data.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from framework.data.base import DataProvider

if TYPE_CHECKING:
    from framework.config.settings import DataSettings

ProviderFactory = Callable[["DataSettings"], DataProvider]
_REGISTRY: dict[str, ProviderFactory] = {}


def register_provider(name: str) -> Callable[[type[DataProvider]], type[DataProvider]]:
    def decorator(cls: type[DataProvider]) -> type[DataProvider]:
        if name in _REGISTRY:
            raise ValueError(f"Data provider '{name}' is already registered")
        cls.name = name
        _REGISTRY[name] = cls.from_settings  # type: ignore[attr-defined]
        return cls

    return decorator


def create_provider(name: str, settings: DataSettings) -> DataProvider:
    try:
        factory = _REGISTRY[name]
    except KeyError:
        raise ValueError(f"Unknown data source '{name}'. Available: {', '.join(sorted(_REGISTRY))}") from None
    return factory(settings)


def available_providers() -> list[str]:
    return sorted(_REGISTRY)
