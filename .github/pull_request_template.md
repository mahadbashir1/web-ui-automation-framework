## Summary

<!-- What does this PR change and why? -->

Closes #<!-- issue number -->

## Type of change

- [ ] New / changed test scenario
- [ ] Framework feature
- [ ] Bug fix
- [ ] Refactoring (no behaviour change)
- [ ] CI / tooling
- [ ] Documentation

## How was it tested?

<!-- e.g. pytest -m "checkout" --browser chromium -->

```bash

```

## Checklist

- [ ] Branch is created from `develop` and named `feature/…`, `fix/…`, `test/…`, `docs/…` or `ci/…`
- [ ] New steps are reusable and placed in the right `tests/step_defs/*_steps.py` module
- [ ] Locators live in page objects only (no selectors in step definitions)
- [ ] Scenarios are tagged (`@smoke`/`@regression`, feature tag, `@severity_*`, data-source tag)
- [ ] `ruff check .` and `ruff format --check .` pass
- [ ] All scenarios pass locally
- [ ] Documentation updated where needed
