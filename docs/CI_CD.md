# CI/CD with GitHub Actions

All workflows live in `.github/workflows/`. They are validated with
[actionlint](https://github.com/rhysd/actionlint) in the lint job of every run.

## 1. Overview

```mermaid
flowchart TB
    A[feature branch] -->|pull request| B{CI}
    B --> L[Lint & static checks]
    L --> T1[UI tests chromium]
    L --> T2[UI tests firefox]
    L --> T3[UI tests webkit]
    L --> X[Smoke: Windows / macOS / Pixel 7 / iPhone 13]
    T1 & T2 & T3 & X --> R[Allure report artifact]
    B -->|green + 1 approval| M[merge into develop]
    M -->|push event| B2{CI on develop}
    B2 --> REL[release PR develop → main]
    REL -->|merge| B3{CI on main} --> P[GitHub Pages report]
    B3 -->|tag v1.x.y| RL[Release workflow → GitHub Release]
```

## 2. `ci.yml` - the main pipeline

**Triggers**

| Event | Why |
|---|---|
| `pull_request` → `develop`, `main` | Nothing is merged without passing lint and the full suite |
| `push` → `develop`, `main` | Merging a PR *is* a push to the base branch, so **the suite runs again on every merge**, on the merged code |
| `schedule` (21:00 UTC = 02:00 PKT) | Nightly regression catches problems caused by browser or dependency updates (Linux browsers only; the Windows/macOS/mobile smoke job is skipped to save private-repo minutes) |
| `workflow_dispatch` | Manual run, optionally with a marker expression (e.g. `smoke`, `checkout and not redis`) |

PR runs of the same branch cancel each other (`concurrency`), pushes to `develop`/`main` never do.

**Jobs**

| Job | Runs on | Details |
|---|---|---|
| Lint & static checks | ubuntu | `ruff check`, `ruff format --check`, `actionlint`, `pytest --collect-only` (all features parse and bind) |
| UI tests (chromium / firefox / webkit) | ubuntu, matrix | PostgreSQL 16 + Redis 7 **service containers**, browser cache, seeding, `pytest -n auto --dist loadfile --reruns 1`, job summary table, uploads Allure results and (on failure) Playwright traces |
| Smoke (windows-chromium / macos-webkit / mobile-pixel-7 / mobile-iphone-13) | windows, macos, ubuntu | `pytest -m "smoke and not redis"` with SQLite; proves platform and device independence |
| Allure report | ubuntu | Merges every results artifact into one report (site + single file), optional GitHub Pages publish with history |

`TEST_ENV=ci` sets `require_all_sources: true`, so a missing Redis or database fails the run
instead of skipping scenarios.

## 3. `auto-merge.yml` - automated merging

When a pull request has the **`automerge`** label, the workflow runs
`gh pr merge --auto --merge`. GitHub then merges the PR **by itself as soon as** the required
status checks are green and the required review is approved. Because the merge is a push to the
base branch, `ci.yml` runs again on the merged result.

Setup (once):

1. *Settings → General → Allow auto-merge* (done by `scripts/github_setup.py`).
2. Branch protection with required checks (also done by the script, where the plan allows it).
3. Merges made with the default `GITHUB_TOKEN` do not start new workflow runs. Create a
   fine-grained personal access token (Contents + Pull requests: read/write on this repo) and save
   it as the repository secret **`AUTOMERGE_TOKEN`** so the post-merge CI run is triggered.

## 4. `release.yml` - deployment

Pushing a tag such as `v1.1.0`:

1. runs the regression suite against PostgreSQL and Redis (release gate),
2. generates a single-file Allure report and zips it,
3. builds the Python package (`python -m build` → wheel + sdist containing `framework` and `demo_app`),
4. creates a GitHub Release with generated release notes and the package + report attached.

```bash
git checkout main && git pull
git tag v1.1.0 && git push origin v1.1.0
```

The tag can also be created from the browser: **Releases → Draft a new release → Choose a tag →
`v1.1.0` (create on publish), target `main` → Generate release notes → Publish**. Publishing creates
the tag, the workflow runs the release gate and attaches the package and the Allure report to that
existing release instead of creating a second one.

## 5. `pr-labeler.yml` and Dependabot

* The labeler adds `area: …` / `type: …` labels from the changed paths (`.github/labeler.yml`), so
  reviewers see at a glance what a PR touches.
* Dependabot (`.github/dependabot.yml`) opens weekly PRs for Python packages and monthly PRs for
  actions, targeting `develop`; they go through the same CI.

## 6. Secrets and variables

| Name | Type | Required | Purpose |
|---|---|---|---|
| `GITHUB_TOKEN` | built-in | yes | Artifacts, Pages, releases |
| `AUTOMERGE_TOKEN` | secret | recommended | Lets auto-merged PRs trigger CI on the target branch |
| `PUBLISH_REPORT` | variable (`true`) | optional | Publish the Allure report of `main` to GitHub Pages |

## 7. Artifacts of a run

| Artifact | Contents | Kept |
|---|---|---|
| `allure-results-<browser/platform>` | raw Allure results per job | 14 days |
| `playwright-traces-<browser>` | traces + screenshots of failed tests | 7 days |
| `allure-report` | merged HTML report (`allure-report/`) and `allure-single-file/index.html` | 30 days |

## 8. Running the CI checks locally

```bash
ruff check . && ruff format --check .
actionlint                     # installed by requirements-dev.txt (actionlint-py)
docker compose up -d
TEST_ENV=ci DB_URL=postgresql+psycopg://qa:qa@localhost:5432/qa_test_data pytest -n auto
```
