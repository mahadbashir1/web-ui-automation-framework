"""Root conftest: registers the framework plugins and every step-definition module.

Fixtures, hooks and steps are all regular pytest plugins, so new step modules
only need to be appended to ``pytest_plugins`` to become available to every
feature file.
"""

pytest_plugins = [
    # framework plugins
    "framework.fixtures.core",
    "framework.fixtures.data",
    "framework.fixtures.reporting",
    # step definitions (shared by all feature files)
    "tests.step_defs.common_steps",
    "tests.step_defs.login_steps",
    "tests.step_defs.search_steps",
    "tests.step_defs.cart_steps",
    "tests.step_defs.checkout_steps",
    "tests.step_defs.contact_steps",
]
