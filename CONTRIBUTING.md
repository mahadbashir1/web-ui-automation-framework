# Contributing

1. Pick or create an issue (use a template) and assign yourself.
2. `git checkout develop && git pull && git checkout -b test/<issue>-<topic>`
3. Write the Gherkin first, then reuse or add steps, then page-object methods
   ([docs/WRITING_TESTS.md](docs/WRITING_TESTS.md)).
4. Run locally:
   ```bash
   ruff format . && ruff check .
   pytest -m "<your tag>" --browser chromium
   python scripts/generate_test_catalogue.py   # if scenarios changed
   ```
5. Commit with a Conventional Commit message, push, open a PR into `develop` and complete the
   checklist.
6. Address review comments; merge when CI is green and the PR is approved (or label it `automerge`).

Full process: [docs/GITHUB_GUIDE.md](docs/GITHUB_GUIDE.md).
