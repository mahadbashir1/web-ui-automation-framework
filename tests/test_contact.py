"""Binds tests/features/contact.feature to pytest. Steps live in tests/step_defs/."""

from pytest_bdd import scenarios

scenarios("contact.feature")
