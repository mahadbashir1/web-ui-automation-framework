"""Binds tests/features/search.feature to pytest. Steps live in tests/step_defs/."""

from pytest_bdd import scenarios

scenarios("search.feature")
