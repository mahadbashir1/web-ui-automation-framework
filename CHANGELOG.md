# Changelog

All notable changes to this project are documented here. Format based on
[Keep a Changelog](https://keepachangelog.com/); versions follow [SemVer](https://semver.org/).

## [1.0.0] - Phase 2 submission

### Added
- QA Shop demo application (login, catalogue with search/filter/sort, AJAX cart, checkout with
  validation, contact form) used as the system under test.
- Playwright-based framework on pytest-bdd with layered YAML configuration and environment profiles
  (`local`, `ci`, `staging`).
- Page Object Model: `BasePage`, header and toast components, seven pages and the `ShopApp` facade.
- Test-data layer with Excel, database (SQLite / PostgreSQL via SQLAlchemy), Redis, JSON and CSV
  providers, plug-in registry, automatic seeding and dynamic placeholders.
- 69 BDD scenario runs across six features, including Scenario Outlines, tagged Examples per data
  source, data tables and Excel-driven loops.
- Allure integration: nested page-action steps, severity/story/epic/suite labels, screenshot
  policies, failure screenshot + page source + URL, browser console, environment, categories and
  executor information.
- GitHub Actions: CI on pull requests and merges with a Chromium/Firefox/WebKit matrix and
  PostgreSQL/Redis services, Windows/macOS/mobile smoke, merged Allure report, nightly run,
  auto-merge, release workflow, PR labeler, Dependabot.
- Issue and PR templates, CODEOWNERS, labels, task plan and GitHub setup script.
- Documentation: README, architecture and design decisions, writing tests, test data, reporting,
  CI/CD, GitHub guide, project plan and generated test catalogue.
