"""Binds tests/features/data_sources.feature to pytest. Steps live in tests/step_defs/."""

from pytest_bdd import scenarios

scenarios("data_sources.feature")
