"""Binds tests/features/cart.feature to pytest. Steps live in tests/step_defs/."""

from pytest_bdd import scenarios

scenarios("cart.feature")
