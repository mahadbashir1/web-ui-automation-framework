# Reporting

## 1. Outputs of every run

| Output | Location | Produced by |
|---|---|---|
| Allure results | `reports/allure-results/` | `allure-pytest-bdd` + framework hooks |
| JUnit XML | `reports/junit.xml` | pytest (`--junitxml`) |
| Playwright traces + screenshots of failed tests | `reports/playwright/<test>/` | pytest-playwright (`--tracing retain-on-failure`) |
| Run log | `reports/logs/test-run.log` | framework logger |

## 2. Viewing the Allure report

Install the [Allure CLI](https://allurereport.org/docs/install/) (needs Java 11+) or use
`npx allure-commandline`:

```bash
allure serve reports/allure-results                       # temporary server, opens the browser
allure generate reports/allure-results --clean -o reports/allure-report
allure open reports/allure-report
allure generate reports/allure-results --clean --single-file -o reports/allure-single   # one HTML file to share
```

Without installing anything: every GitHub Actions run publishes an **allure-report** artifact
(a merged report for all browsers and platforms, including a single-file version).
`docs/example-report/index.html` is a report produced by this framework (69 scenarios,
PostgreSQL + Redis, Chrome) - open it in any browser.

## 3. What is in the report

| Report element | Source |
|---|---|
| Feature → scenario → Gherkin steps | allure-pytest-bdd |
| Nested sub-steps for every page action (`Type 'Ayesha' into 'first_name' field`), passwords and card numbers masked | `BasePage.click/fill/select` |
| Step parameters (only the values parsed from the step text) | allure-pytest-bdd, filtered by `pytest_bdd_before_step_call` |
| Epic (project name), feature, **story** (`@story_*`), **severity** (`@severity_*`), tags | `apply_tags_as_labels` |
| Suites tab: `<browser> (<device>)` → feature | `pytest_bdd_before_scenario` |
| Parameters `browser`, `device`, `os` | keep results from different platforms apart when merged |
| Screenshots according to the policy | `pytest_bdd_after_step` / `after_scenario` |
| On failure: screenshot + URL + full page HTML attached **to the failing step** | `pytest_bdd_step_error` |
| Browser console messages and page errors | `configured_page` fixture + `after_scenario` |
| Scenario log (`log` attachment) | pytest log capture |
| Data-driven summaries, e.g. "Login attempts (Excel data)" table, "UI vs database catalogue" JSON | step definitions |
| Environment widget (browser, platform, Python, Playwright, data source, DB type, workers...) | `environment.properties` written at session end |
| Categories (timeouts, assertion failures, data issues, infrastructure, skipped) | `categories.json` |
| Executor (link back to the GitHub Actions run) | `executor.json` (CI only) |
| Retries | `pytest --reruns N` - each retry is visible in the *Retries* tab |
| Trend graphs | history carried between runs when GitHub Pages publishing is enabled |

![Scenario detail with steps and parameters](images/allure-test-detail.png)

![Behaviours view](images/allure-behaviors.png)

## 4. Screenshot policy

| Policy | Screenshots | Typical use |
|---|---|---|
| `on_failure` (default) | Only on the failing step | Local runs, fast and small reports |
| `end_of_scenario` | Final state of every scenario (+ failures) | CI - visual proof of each result |
| `every_step` | After every Gherkin step (+ failures) | Debugging, demos |
| `never` | None | Performance runs |

Set it with `--screenshot-policy`, `SCREENSHOT_POLICY` or `reporting.screenshot_policy`.

## 5. Reports in CI

1. Every test job uploads its `allure-results-<browser|platform>` artifact.
2. The **Allure report** job downloads them all, merges them into one report and uploads the
   **allure-report** artifact (full site + single file).
3. When the repository variable `PUBLISH_REPORT` is `true`, runs on `main` also publish the report
   to GitHub Pages (`gh-pages` branch) and restore the previous `history/` first, so the
   *Trend* graphs show results over time. (GitHub Pages on private repositories needs a paid or
   education plan; the artifact works everywhere.)
4. Each test job also writes a pass/fail table to the **job summary** page
   (`scripts/junit_summary.py`).

## 6. Reading a failure

1. *Overview → Categories* tells you the kind of failure (timeout, assertion, data, infrastructure).
2. Open the scenario: the red step shows the assertion message and has the **failure screenshot**,
   **page URL** and **page source** attached.
3. Check *Browser console* for JavaScript errors and *log* for the actions leading up to it.
4. Download `playwright-traces-<browser>` from the CI run and open the trace with
   `playwright show-trace trace.zip` to replay the test action by action.
