# Architecture and design decisions

This document explains how the framework is put together, how a scenario flows through it,
and **why** each design choice was made. The last section shows how to extend it.

## 1. Layers

```mermaid
flowchart TB
    subgraph Spec["Specification layer"]
        F[".feature files<br/>(Gherkin)"]
    end
    subgraph Glue["Glue layer"]
        S["Step definitions<br/>tests/step_defs/*_steps.py"]
    end
    subgraph FW["Framework layer (framework/)"]
        P["Page objects + components<br/>pages/"]
        D["TestDataManager<br/>data/"]
        X["Fixtures & hooks<br/>fixtures/"]
        C["Settings<br/>config/"]
        R["Reporting helpers<br/>utils/reporting.py"]
    end
    subgraph Ext["External tools"]
        PW["Playwright<br/>(pytest-playwright)"]
        AL["Allure"]
        DS[("Excel · SQLite/PostgreSQL<br/>Redis · JSON · CSV")]
    end
    SUT["QA Shop demo app<br/>demo_app/"]

    F --> S
    S --> P
    S --> D
    X --> C
    X --> PW
    X --> R
    P --> PW
    P --> R
    D --> DS
    R --> AL
    PW --> SUT
```

| Layer | Knows about | Must not know about |
|---|---|---|
| Feature files | Business language only | Selectors, URLs, data storage |
| Step definitions | Page-object methods, `TestDataManager`, scenario context | CSS/test-id selectors, SQL, Redis keys |
| Page objects | Playwright locators for *their* page, logging, Allure sub-steps | Gherkin, test data sources |
| Data providers | One storage technology each | UI, Playwright |
| Fixtures/hooks | Wiring and lifecycle | Business rules |

Each layer can change without touching the others: a redesigned checkout page changes one page
object; moving users from Excel to Redis changes the word `"excel"` in a feature file.

## 2. Package map

| Package | Responsibility | Key types |
|---|---|---|
| `framework.config` | Load and validate configuration | `Settings`, `DataSettings`, `load_settings()` |
| `framework.core` | Run-time services | `LocalAppServer`, `ScenarioContext` |
| `framework.data` | Test-data access | `DataProvider`, `register_provider`, `TestDataManager`, providers, seeding |
| `framework.pages` | Page Object Model | `BasePage`, `HeaderComponent`, `ToastComponent`, seven pages, `ShopApp` |
| `framework.fixtures` | pytest plugins | `core.py` (settings, app, browser), `data.py` (seeding, availability), `reporting.py` (Allure hooks) |
| `framework.utils` | Cross-cutting helpers | logging, Allure attach helpers, money/int parsing |
| `demo_app` | System under test | Flask app factory `create_app()` |

## 3. What happens when a scenario runs

```mermaid
sequenceDiagram
    autonumber
    participant T as pytest
    participant F as Framework plugins
    participant B as pytest-bdd
    participant S as Steps + pages
    participant P as Playwright
    T->>F: configure: settings, logging
    T->>F: session start: seed DB + Redis
    F->>P: start demo app + browser
    T->>F: test setup: check data sources
    F->>P: new context + page
    B->>F: before scenario: Allure labels
    loop each Gherkin step
        B->>S: call step function
        S->>P: page action (Allure sub-step)
        B->>F: after step / error: screenshots
    end
    B->>F: after scenario: console log
    T->>F: session end: environment info
```

| # | Where | What happens |
|---|---|---|
| 1 | `fixtures/core.py` `pytest_configure` | Settings are loaded, logging configured, Playwright `expect` timeout set |
| 2 | `fixtures/data.py` `pytest_sessionstart` | Database and Redis availability checked and seeded once (xdist controller) |
| 3 | `fixtures/core.py` session fixtures | Demo app started on a free port; pytest-playwright launches the browser |
| 4 | `fixtures/data.py` `pytest_runtest_setup` | `@redis`/`@database` scenarios skipped (local) or failed (CI) if the source is down |
| 5 | function fixtures | Fresh browser context + page, `ShopApp`, `ctx` for every scenario |
| 6 | `fixtures/reporting.py` | Epic/severity/story/suite labels and browser/device/os parameters |
| 7-9 | steps → page objects → Playwright | Each page action becomes a nested Allure step; screenshots per policy, failure evidence on errors |
| 10-11 | `fixtures/reporting.py` | Final screenshot, browser console, `environment.properties`, `categories.json`, `executor.json` |

## 4. Design decisions

### 4.1 Page Object Model (required pattern)

* **Why:** locators are the most volatile part of UI tests. Keeping them in one class per page
  means a UI change is fixed in one place, and steps read like user intent
  (`shop.cart_page.proceed_to_checkout()`).
* **How:** `BasePage` holds everything common - URL building, `open()`, `wait_until_loaded()`
  (each page declares a `root_test_id`), and logged/Allure-reported `click`, `fill`, `select`.
  Pages only add locators and intention-revealing methods. Shared UI (header, toast) are
  **components** composed into every page instead of being inherited or duplicated.
* **Queries return data, not locators**, e.g. `CartPage.lines()` returns `CartLine` dataclasses
  and `ProductsPage.product_prices()` returns `Decimal`s, so assertions are simple and exact.
* **Facade:** `ShopApp` creates pages lazily and caches them per scenario, so a step needs only
  one fixture (`shop`) and pages can resolve Gherkin names (`shop.page_by_name("order confirmation")`).

### 4.2 `data-testid` locators

The demo app exposes a `data-testid` attribute on every element a test touches, and pages use
Playwright's `get_by_test_id()`. Test ids do not change when styling or copy changes, unlike CSS
classes or text, which keeps the suite stable. Assertions on visible text are still done where the
*text is the requirement* (error messages, confirmation headings).

### 4.3 pytest-bdd as the BDD engine

* Gherkin features are executed as ordinary pytest tests, so the framework gets the whole pytest
  ecosystem for free: fixtures (dependency injection), markers (tags), `-k`/`-m` selection,
  `pytest-xdist` parallelism, `pytest-rerunfailures`, JUnit XML and the official
  `pytest-playwright` plugin.
* Every Gherkin tag becomes a pytest marker; markers are registered in `pytest.ini` and
  `--strict-markers` turns a misspelled tag into an error instead of a silently unselected test.
* One small test module per feature (`tests/test_checkout.py`) keeps node ids readable and lets
  `--dist loadfile` keep a feature on one worker.

### 4.4 Browser management delegated to `pytest-playwright`

Launching browsers, one isolated browser context per test, `--browser`, `--device`, `--headed`,
`--slowmo`, tracing, video and failure screenshots are all provided by the official plugin. The
framework only *configures* it (`browser_context_args`: base URL, viewport, locale, timezone) and
wraps `page` with timeouts and console capture. This avoids re-implementing a browser factory and
keeps all of Playwright's documented CLI options working.

### 4.5 Test-data layer: one interface, pluggable providers

* `DataProvider` defines `get(entity, key)`, `get_all(entity)`, `find(entity, **criteria)`,
  `is_available()` and `close()`. Every value is normalised to `str` so Excel numbers, database
  types and Redis strings behave the same way.
* Providers register themselves with `@register_provider("name")` (Registry + Factory). Adding
  MongoDB or a REST API means adding one class; `TestDataManager`, steps and features stay as
  they are (Open/Closed principle).
* The source is chosen **in the feature file** (`from "redis"`), so the same scenario can be
  driven by several sources through tagged `Examples` blocks.
* The database provider uses SQLAlchemy, so *any* SQL database works by changing `DB_URL`.
  Table names are validated against the schema before use, which rules out SQL injection from
  step text.
* Seeding is idempotent (drop/create tables, clear Redis entities) and runs **once** per run in
  the xdist controller, before workers start, so parallel workers never race.

### 4.6 Skip locally, fail in CI

Scenarios that need Redis are tagged `@redis` (the database is always available because SQLite
is the default). When Redis is unreachable they are **skipped** on a developer machine, so a new
contributor can run the suite with nothing installed, but in CI (`require_all_sources: true`)
they **fail**, so a broken service container can never hide missing coverage.

### 4.7 Bundled system under test

The tests target QA Shop, which lives in the repository and is started by a session fixture on a
**random free port**. Reasons:

* **Determinism** - no third-party outages, rate limits, A/B tests or data changes.
* **Parallel safety** - each xdist worker gets its own server and in-memory state.
* **Realism where it matters** - server-side sessions, redirects, validation, a 300 ms AJAX call
  with a toast (exercising Playwright auto-waiting), business rules (shipping threshold, premium
  discount) to assert on.
* The framework is not tied to it: `--env staging`, `BASE_URL=...` or `--base-url` run the same
  suite against any deployed instance.

### 4.8 Layered, immutable configuration

`default.yaml → environments/<env>.yaml → environment variables` gives sensible defaults, named
profiles (local/ci/staging) and per-run overrides without editing files. The result is a frozen
dataclass, so nothing can change configuration half-way through a run.

### 4.9 Waiting strategy

There are no `sleep()` calls in the framework. Playwright actions auto-wait for elements to be
actionable, `expect()` assertions retry until their timeout, pages confirm they are loaded through
`root_test_id`, and asynchronous actions wait for their visible outcome (the "added to cart" toast).
Timeouts are configurable per environment.

### 4.10 Reporting as hooks, not as test code

Steps never call Allure. Labels, screenshots, page source, console logs and environment data are
produced by hooks in `framework/fixtures/reporting.py`, and page objects wrap their actions in
`allure.step` through `BasePage`. Every scenario therefore gets the same rich report and test code
stays focused on behaviour. Screenshot frequency is a configurable **policy** (`on_failure`,
`every_step`, `end_of_scenario`, `never`). Fixture objects and credentials are removed from step
parameters before they reach the report.

### 4.11 Scenario context instead of globals

State shared between steps (the logged-in user, the cart total before checkout, the selected
customer) lives in `ctx`, a fresh `ScenarioContext` per scenario. There are no module-level
variables, so scenarios cannot leak state into each other and can run in any order or in parallel.
Its `repr` never prints values, so credentials cannot end up in logs.

### 4.12 Fixture scopes

| Fixture | Scope | Why |
|---|---|---|
| `settings`, `app_url`, `test_data`, browser | session | Expensive, read-only or stateless |
| browser context, `page`, `shop`, `ctx` | function | Full isolation: fresh cookies, cart and context per scenario |

## 5. Extending the framework

| To add... | Do this |
|---|---|
| A scenario | Add it to a `.feature` file; reuse existing steps (see `docs/WRITING_TESTS.md`) |
| A feature | `tests/features/x.feature` + `tests/test_x.py` (`scenarios("x.feature")`) + register new tags in `pytest.ini` |
| Steps | Add to the matching `tests/step_defs/*_steps.py`, or a new module listed in `conftest.py` |
| A page | Subclass `BasePage`, set `path` and `root_test_id`, add a `cached_property` to `ShopApp` |
| A data source | Subclass `DataProvider`, decorate with `@register_provider("mongo")`, import it in `framework/data/__init__.py` |
| An environment | Create `config/environments/<name>.yaml`; run with `--env <name>` |
| A browser/device | Nothing to code: `--browser`, `--browser-channel`, `--device`; add it to the CI matrix |
| A report label | Use a tag convention handled in `framework/utils/reporting.py::apply_tags_as_labels` |
