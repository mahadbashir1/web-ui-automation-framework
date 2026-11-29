"""Per-scenario state shared between Given/When/Then steps."""

from __future__ import annotations

from typing import Any


class ScenarioContext(dict):
    """A dict with attribute access: ``context.user`` == ``context["user"]``.

    A fresh instance is created for every scenario (function-scoped fixture),
    so no state can leak from one test into another.
    """

    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError:
            raise AttributeError(f"Scenario context has no '{name}'. Was the step that sets it executed?") from None

    def __setattr__(self, name: str, value: Any) -> None:
        self[name] = value

    def __repr__(self) -> str:
        # Never print values: the context can hold credentials loaded from test data.
        return f"ScenarioContext(keys={sorted(self)})"
