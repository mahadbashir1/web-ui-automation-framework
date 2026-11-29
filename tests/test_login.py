"""Binds tests/features/login.feature to pytest. Steps live in tests/step_defs/."""

from pytest_bdd import scenarios

scenarios("login.feature")
