# Project plan and task breakdown

The project was split into small, independently reviewable tasks. Each task is a GitHub issue
(created from `.github/project-tasks.json` by `scripts/github_setup.py`) in the milestone
**Phase 2 - Web UI Test Automation Framework**, assigned to one member and delivered through its
own branch and pull request.

## Responsibilities

| Member | Focus |
|---|---|
| **Muhammad Mahad Bashir** (23F-3011) | Framework foundation: configuration, demo application, test-data layer, CI/CD |
| **Abdul Wahab** (23F-3043) | Test layer: page objects, Gherkin features and steps, Allure reporting, documentation |

Both members review each other's pull requests.

## Tasks

| # | Task | Owner | Branch | Depends on | Deliverables |
|---|---|---|---|---|---|
| 1 | Repository, scaffold and configuration loader | Muhammad Mahad Bashir | `feature/project-scaffold`, `feature/framework-core` | - | `pyproject.toml`, `pytest.ini`, `config/`, `framework/config`, logging |
| 2 | QA Shop demo application | Muhammad Mahad Bashir | `feature/demo-app` | 1 | `demo_app/` with `data-testid` hooks |
| 3 | Test-data providers + seeding | Muhammad Mahad Bashir | `feature/data-providers` | 1 | `framework/data/`, `test_data/`, seeding scripts |
| 4 | GitHub Actions workflows | Muhammad Mahad Bashir | `ci/github-workflows` | 6-8 | `.github/workflows/`, templates, labels, setup script |
| 5 | Page Object Model | Abdul Wahab | `feature/page-objects` | 2 | `framework/pages/` |
| 6 | Login, search and data-source features | Abdul Wahab | `test/bdd-scenarios` | 3, 5 | features + step definitions |
| 7 | Cart, checkout and contact features | Abdul Wahab | `test/bdd-scenarios` | 3, 5 | features + step definitions |
| 8 | Allure reporting integration | Abdul Wahab | `feature/allure-reporting` | 5 | `framework/fixtures/reporting.py`, attachments, labels |
| 9 | Documentation | Abdul Wahab | `docs/documentation` | all | `README.md`, `docs/` |
| 10 | Cross-reviews | both | - | - | approved PRs |

## Milestones within the phase

| Week | Goal | Tasks |
|---|---|---|
| 1 | Foundation: app under test, config, data layer | 1, 2, 3 |
| 2 | Page objects and first green scenarios | 5, 6 |
| 3 | Full scenario coverage, reporting, CI | 7, 8, 4 |
| 4 | Documentation, hardening, release `v1.0.0` | 9, 10 |

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Public demo sites change or go down and break tests | Bundled demo app (deterministic, offline) |
| Flaky timing in UI tests | Playwright auto-waiting, `expect()` retries, no sleeps, `--reruns 1` in CI with retries visible in Allure |
| Data-source infrastructure missing on a laptop | SQLite default, Redis scenarios skipped locally, Docker Compose provided; CI fails instead of skipping |
| Merge conflicts between members | Clear ownership (CODEOWNERS), small PRs, `develop` integration branch |
| Browser differences | Matrix of Chromium, Firefox, WebKit + mobile emulation on every PR |
