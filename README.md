# Web UI Test Automation Framework

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)
[![Release](../../actions/workflows/release.yml/badge.svg)](../../actions/workflows/release.yml)

**Software Testing - Project Phase 2** · Muhammad Mahad Bashir (23F-3011) · Abdul Wahab (23F-3043)

A Behaviour-Driven Development (BDD) framework for automating web user interfaces, built on
**Playwright**, **pytest-bdd** (Gherkin) and **Allure**. It ships with **QA Shop**, a small
e-commerce application used as the system under test, and **69 automated scenarios** covering
login, search, cart, checkout and form submission. Test data can come from **Excel, a relational
database (SQLite/PostgreSQL), Redis, JSON or CSV**, and every pull request and every merge is
tested on GitHub Actions across **Chromium, Firefox and WebKit**, on **Linux, Windows and macOS**
and on **emulated mobile devices**.

![Allure report overview](docs/images/allure-overview.png)

---

## Contents

1. [How the requirements are met](#how-the-requirements-are-met)
2. [Technology stack](#technology-stack)
3. [Quick start](#quick-start)
4. [Running tests](#running-tests)
5. [Project structure](#project-structure)
6. [Configuration](#configuration)
7. [Writing a test in 60 seconds](#writing-a-test-in-60-seconds)
8. [Test data sources](#test-data-sources)
9. [Reporting](#reporting)
10. [CI/CD on GitHub](#cicd-on-github)
11. [Documentation](#documentation)
12. [Team](#team)

---

## How the requirements are met

| Requirement | Implementation |
|---|---|
| **1. Framework** - multiple browsers and platforms, modular, scalable | Playwright via `pytest-playwright`: `--browser chromium/firefox/webkit`, `--device "iPhone 13"`, headed/headless, parallel runs with `pytest-xdist`. Layered packages (`config`, `core`, `data`, `pages`, `fixtures`, `utils`), plug-in registries and environment profiles. CI runs Linux, Windows and macOS. |
| **2. Gherkin and BDD** - Scenario Outline, data-driven tests | `pytest-bdd` executes `.feature` files. Includes Scenario Outlines with several (and tagged) `Examples` blocks, Background, data tables, and steps that loop over Excel rows. |
| **3. Reporting** | `allure-pytest-bdd` + framework hooks: Gherkin steps with nested page actions, screenshots (policy-driven), page HTML and URL on failure, browser console, logs, severity/story/epic labels, environment, categories, CI executor, trend history. Also a JUnit summary on every GitHub job. |
| **4. Data sources** - Excel, Database, Redis | One `DataProvider` interface with providers for **Excel** (openpyxl), **Database** (SQLAlchemy: SQLite by default, PostgreSQL in CI), **Redis**, **JSON** and **CSV**; automatic seeding; `${unique_email}`-style dynamic values. |
| **5. Design patterns** | **Page Object Model** (pages + reusable components) plus Facade (`ShopApp`), Registry/Factory (data providers), Strategy (screenshot policy) and Dependency Injection (pytest fixtures). See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). |
| **6. Example test cases** | Login, search/filter/sort, cart, end-to-end checkout, checkout validation, contact-form submission, UI-vs-database verification. Full list in [docs/TEST_CATALOGUE.md](docs/TEST_CATALOGUE.md). |
| **7. GitHub** - workflows, test on merge | CI on every PR and on every push to `develop`/`main` (i.e. after every merge), nightly regression (Linux browsers), auto-merge, release pipeline, PR labeler, Dependabot, issue/PR templates, CODEOWNERS, labels, milestone and task issues created by `scripts/github_setup.py`. |
| **8. Documentation** | This README and the [docs/](docs/) folder: setup, usage, architecture and design decisions, writing tests, data, reporting, CI/CD and GitHub collaboration guide. |

## Technology stack

| Concern | Tool |
|---|---|
| Language | Python 3.11+ |
| Browser automation | Playwright 1.65 (`pytest-playwright`) |
| BDD / Gherkin | pytest-bdd 9 |
| Test runner | pytest 9, pytest-xdist (parallel), pytest-rerunfailures (retries) |
| Reporting | Allure (allure-pytest-bdd), JUnit XML |
| Test data | openpyxl, SQLAlchemy + psycopg, redis-py, JSON, CSV |
| System under test | Flask (bundled QA Shop demo app) |
| Code quality | Ruff (lint + format), actionlint |
| CI/CD | GitHub Actions |

## Quick start

**Prerequisites:** Python 3.11+ and Git. Optional: Docker (Redis/PostgreSQL), Java 11+ (Allure CLI).

```bash
git clone https://github.com/mahadbashir1/web-ui-automation-framework.git
cd web-ui-automation-framework

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements-dev.txt
python -m playwright install chromium firefox webkit   # add --with-deps on Linux CI machines

pytest -m smoke                    # 11 smoke scenarios, well under a minute
```

That is all that is needed: the demo shop is started automatically on a free port, the SQLite
test database is created and seeded, and results are written to `reports/`.

**Optional - Redis and PostgreSQL** (Redis scenarios are *skipped* when Redis is not running):

```bash
docker compose up -d                                   # Redis on 6379, PostgreSQL on 5432
export DB_URL=postgresql+psycopg://qa:qa@localhost:5432/qa_test_data   # optional; SQLite otherwise
pytest                                                 # all 69 scenarios
```

**Optional - look at the demo shop yourself:** `python -m demo_app` then open
<http://127.0.0.1:5000> (users: `standard_user` / `Secret@123`, `premium_user` / `Premium@456`,
`locked_out_user`).

| ![Products](docs/images/app-products.png) | ![Checkout validation](docs/images/app-checkout-validation.png) |
|---|---|

## Running tests

| Goal | Command |
|---|---|
| Everything (default browser: Chromium, headless) | `pytest` |
| Smoke suite | `pytest -m smoke` |
| One feature | `pytest tests/test_checkout.py` or `pytest -m checkout` |
| Tag expressions | `pytest -m "regression and not redis"` |
| One scenario by name | `pytest -k "credit_card"` |
| Another browser | `pytest --browser firefox` / `--browser webkit` |
| Several browsers in one run | `pytest --browser chromium --browser firefox` |
| Installed Chrome / Edge | `pytest --browser-channel chrome` / `msedge` |
| Mobile emulation | `pytest --device "iPhone 13" --browser webkit` |
| Watch it run | `pytest --headed --slowmo 300` |
| Parallel | `pytest -n auto` |
| Retry flaky tests once | `pytest --reruns 1` |
| Other environment | `pytest --env staging` (or `TEST_ENV=staging`) |
| Screenshot after every step | `pytest --screenshot-policy every_step` |
| Default data source for steps without one | `pytest --data-source database` |

`make help` lists the same commands as short aliases (`make smoke`, `make parallel`, `make report`, ...).

## Project structure

```text
.
├── config/                     # YAML configuration
│   ├── default.yaml            #   all settings with defaults
│   └── environments/           #   local / ci / staging overrides
├── demo_app/                   # QA Shop - the system under test (Flask)
├── framework/                  # the reusable automation framework
│   ├── config/settings.py      #   layered config loader -> immutable Settings
│   ├── core/                   #   app server, scenario context
│   ├── data/                   #   DataProvider interface, registry, Excel/DB/Redis/JSON/CSV, seeding
│   ├── fixtures/               #   pytest plugins: core fixtures, data fixtures, Allure hooks
│   ├── pages/                  #   Page Object Model (base page, components, pages, ShopApp facade)
│   └── utils/                  #   logging, reporting helpers, parsing helpers
├── tests/
│   ├── features/               # Gherkin .feature files (the specification)
│   ├── step_defs/              # step definitions grouped by domain
│   └── test_*.py               # one module per feature binding it to pytest
├── test_data/                  # excel/, database/ (schema + seed SQL), redis/, json/, csv/
├── scripts/                    # seeding, Excel generator, catalogue, CI summary, GitHub setup
├── docs/                       # documentation + images
├── .github/                    # workflows, templates, CODEOWNERS, labels, task plan
├── conftest.py                 # registers framework plugins and step modules
├── pytest.ini                  # pytest + markers (every Gherkin tag is a registered marker)
├── pyproject.toml              # package metadata + Ruff configuration
├── requirements*.txt           # pinned dependencies
├── docker-compose.yml          # Redis + PostgreSQL for local runs
└── Makefile                    # shortcuts
```

## Configuration

Settings are resolved in three layers (later wins):

1. `config/default.yaml` - every option with its default
2. `config/environments/<env>.yaml` - chosen with `--env` or `TEST_ENV` (`local`, `ci`, `staging`)
3. Environment variables (or a local `.env` file, see `.env.example`)

| Variable | Purpose | Default |
|---|---|---|
| `TEST_ENV` | Environment profile | `local` |
| `BASE_URL` / `START_LOCAL_APP` | Test an already deployed site instead of the bundled app | `false` start = use bundled app |
| `SCREENSHOT_POLICY` | `on_failure`, `every_step`, `end_of_scenario`, `never` | `on_failure` |
| `DATA_SOURCE` | Default data source | `excel` |
| `DB_URL` | Any SQLAlchemy URL | SQLite file in `test_data/database/` |
| `REDIS_URL` | Redis connection | `redis://localhost:6379/0` |
| `REQUIRE_ALL_SOURCES` | Fail (instead of skip) when Redis is unreachable | `false` (`true` in CI) |
| `DEFAULT_TIMEOUT_MS`, `NAVIGATION_TIMEOUT_MS`, `EXPECT_TIMEOUT_MS` | Playwright timeouts | 10 s / 20 s / 7 s |

## Writing a test in 60 seconds

```gherkin
# tests/features/checkout.feature
@checkout @regression @data_driven
Scenario Outline: Place an order with the "<customer>" customer stored in <source>
  Given I am logged in as the "standard" user
  And the cart contains "Yoga Mat"
  When I proceed to checkout
  And I fill in the checkout form with the "<customer>" customer from "<source>"
  And I place the order
  Then I should see the order confirmation

  @excel
  Examples: Customers in the Excel workbook
    | source | customer     |
    | excel  | cod_customer |

  @database
  Examples: Customers in the database
    | source   | customer      |
    | database | card_customer |
```

```python
# tests/step_defs/checkout_steps.py
@when(parsers.parse('I fill in the checkout form with the "{customer_key}" customer from "{source}"'))
def fill_checkout_form(shop, test_data, ctx, customer_key, source):
    ctx.customer = test_data.get("checkout_customers", customer_key, source=source)
    shop.checkout_page.fill_customer_details(ctx.customer)
```

Steps talk to **page objects** (`shop.checkout_page`), never to raw selectors. The full guide,
including tag conventions and debugging tips, is in [docs/WRITING_TESTS.md](docs/WRITING_TESTS.md).

## Test data sources

| Source | Location | Entities |
|---|---|---|
| Excel | `test_data/excel/test_data.xlsx` (one sheet per entity) | users, invalid_logins, checkout_customers, invalid_checkout, search_terms |
| Database | `test_data/database/schema.sql` + `seed.sql` (SQLite / PostgreSQL) | users, checkout_customers, products_catalog |
| Redis | `test_data/redis/seed.json` -> hashes `qa:<entity>:<key>` | users, contact_messages, checkout_customers |
| JSON | `test_data/json/*.json` | ui_messages (expected texts) |
| CSV | `test_data/csv/*.csv` | categories |

```python
test_data.get("users", "premium", source="redis")  # one record
test_data.get_all("invalid_logins", source="excel")  # all rows
test_data.get_all("categories", source="csv", category="Books")  # filtered
```

Details, seeding and adding a new source: [docs/TEST_DATA.md](docs/TEST_DATA.md).

## Reporting

Every run writes Allure results to `reports/allure-results` and a JUnit file to `reports/junit.xml`.

```bash
allure serve reports/allure-results                          # build + open (needs Allure CLI + Java)
allure generate reports/allure-results --clean --single-file -o reports/allure-report   # one HTML file
```

No Allure CLI installed? Download the `allure-report` artifact from any GitHub Actions run.
An example report produced by this framework is in `docs/example-report/index.html`.

| ![Scenario detail](docs/images/allure-test-detail.png) | ![Screenshot attachment](docs/images/allure-attachment.png) |
|---|---|

More in [docs/REPORTING.md](docs/REPORTING.md).

## CI/CD on GitHub

| Workflow | Trigger | What it does |
|---|---|---|
| `ci.yml` | PR to `develop`/`main`, **push to `develop`/`main` (every merge)**, nightly, manual | Lint + format + workflow lint, full suite on Chromium/Firefox/WebKit with PostgreSQL + Redis services, smoke on Windows/macOS/mobile, merged Allure report artifact (+ optional GitHub Pages) |
| `auto-merge.yml` | PR labelled `automerge` | Turns on auto-merge; GitHub merges once checks and review pass |
| `release.yml` | Tag `v*.*.*` | Regression gate, builds the package, publishes a GitHub Release with the Allure report |
| `pr-labeler.yml` | PR opened/updated | Adds `area:` labels from changed paths |
| Dependabot | Weekly | Dependency update PRs into `develop` |

Branching model, PR rules, issue tracking and the one-command GitHub setup are described in
[docs/GITHUB_GUIDE.md](docs/GITHUB_GUIDE.md) and [docs/CI_CD.md](docs/CI_CD.md).

## Documentation

| Document | Contents |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Layers, execution flow, **design decisions and why**, how to extend |
| [docs/WRITING_TESTS.md](docs/WRITING_TESTS.md) | Gherkin conventions, tags, step definitions, page objects, debugging |
| [docs/TEST_DATA.md](docs/TEST_DATA.md) | Data sources, layout, seeding, dynamic data, new providers |
| [docs/REPORTING.md](docs/REPORTING.md) | Allure setup, what is captured, screenshot policies, CI reports |
| [docs/CI_CD.md](docs/CI_CD.md) | Every workflow, job, trigger, secret and variable |
| [docs/GITHUB_GUIDE.md](docs/GITHUB_GUIDE.md) | Branching, commits, pull requests, reviews, issues, labels, milestones |
| [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md) | Task breakdown and assignment between the two group members |
| [docs/TEST_CATALOGUE.md](docs/TEST_CATALOGUE.md) | Every automated scenario with its tags (generated) |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Short contributor checklist |
| [CHANGELOG.md](CHANGELOG.md) | Release notes |

## Team

| Member | Roll number | Responsibilities |
|---|---|---|
| Muhammad Mahad Bashir | 23F-3011 | Framework core, configuration, demo application, data providers, CI/CD |
| Abdul Wahab | 23F-3043 | Page objects, feature files and steps, Allure reporting, documentation |

See [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md) for the detailed breakdown.
