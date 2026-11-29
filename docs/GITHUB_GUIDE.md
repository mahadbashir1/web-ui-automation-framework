# GitHub collaboration guide

How the two-person team manages code, tasks and reviews in this repository.

## 1. One-time repository setup

```bash
gh auth login                                   # GitHub CLI
python scripts/github_setup.py --repo mahadbashir1/web-ui-automation-framework --member1 mahadbashir1 --member2 <abdul-wahab-username>
```

`github_setup.py` creates the **private** repository and pushes `main`, `develop` and tags,
invites the second member, fills in `CODEOWNERS`, creates the labels, the milestone and one
**issue per task** assigned to its owner, enables auto-merge and delete-branch-on-merge, and
protects `main` and `develop` (pull request + 1 approval + green CI required).

Then, in the web UI:

* **Projects → New project → Board**, add the milestone's issues; columns *Todo / In progress /
  In review / Done* (built-in workflows move cards when PRs open/merge).
* Optional: add the `AUTOMERGE_TOKEN` secret and the `PUBLISH_REPORT=true` variable
  (see [CI_CD.md](CI_CD.md)).

## 2. Branching model

```mermaid
gitGraph
    commit id: "init"
    branch develop
    checkout develop
    branch feature/data-providers
    checkout feature/data-providers
    commit id: "excel + db"
    commit id: "redis"
    checkout develop
    merge feature/data-providers
    branch test/checkout-scenarios
    checkout test/checkout-scenarios
    commit id: "checkout.feature"
    checkout develop
    merge test/checkout-scenarios
    checkout main
    merge develop tag: "v1.0.0"
```

| Branch | Purpose | Merges into | Protected |
|---|---|---|---|
| `main` | Released, always green | - | yes |
| `develop` | Integration of finished work | `main` (release PR) | yes |
| `feature/<issue>-<topic>` | Framework features | `develop` | no |
| `test/<issue>-<topic>` | New/changed scenarios | `develop` | no |
| `fix/<issue>-<topic>` | Bug fixes | `develop` | no |
| `docs/…`, `ci/…`, `chore/…` | Docs, pipeline, maintenance | `develop` | no |

Examples: `feature/3-redis-provider`, `test/7-checkout-validation`, `fix/12-flaky-toast-wait`.

## 3. Commit messages

[Conventional Commits](https://www.conventionalcommits.org/):

```text
<type>(<scope>): <summary in imperative mood>

<optional body: what and why>

Refs #<issue>
```

Types: `feat`, `fix`, `test`, `docs`, `ci`, `refactor`, `chore`. Scopes: `framework`, `pages`,
`data`, `reporting`, `features`, `demo-app`, `ci`.

```text
feat(data): add Redis data provider with hash-per-record layout
test(checkout): drive checkout validation from the invalid_checkout sheet
fix(pages): wait for the cart toast instead of the network response
```

## 4. Pull requests

1. Create the branch from an up-to-date `develop`; link the issue (`Closes #7` in the PR body).
2. Fill in the **PR template** checklist (tests run, tags added, no selectors in steps, docs).
3. CI must be green: lint, all three browsers, cross-platform smoke.
4. The other member reviews (CODEOWNERS requests them automatically). Review focus:
   readability of Gherkin, step reuse, locators only in page objects, data in data files,
   no `sleep()`.
5. Resolve conversations, then **merge commit** into `develop` (keeps feature history visible),
   or add the `automerge` label to let GitHub merge once everything passes.
6. The branch is deleted automatically; CI runs again on `develop` after the merge.

Releases: open a PR `develop → main` titled `Release vX.Y.Z`, merge it, then tag `main`.

## 5. Issue tracking

| Template | Use for | Default label |
|---|---|---|
| Bug report | Failing test, framework or app bug (asks for scenario, command, run link, flakiness) | `type: bug` |
| New test scenario | Requesting automation of a scenario (Gherkin draft, data source, tags, acceptance criteria) | `type: test-case` |
| Framework improvement | New capability (data source, reporting, CI) | `type: feature` |

Blank issues are disabled so every issue has the information needed to act on it.

**Labels** (`.github/labels.json`): `type: …` (bug, feature, test-case, documentation, ci,
refactor, flaky), `area: …` (framework, pages, data, reporting, features, demo-app),
`priority: high/medium/low`, `automerge`, `dependencies`.

**Milestone:** *Phase 2 - Web UI Test Automation Framework* groups every task issue; its progress
bar shows how much of the phase is complete.

**Flaky tests:** label `type: flaky`, link the CI run, and quarantine the scenario with `@wip`
until fixed (CI excludes `@wip`).

## 6. Definition of done

* Scenario/feature merged into `develop` through a reviewed PR
* Green on chromium, firefox and webkit in CI
* Tagged correctly (suite, area, severity, data source)
* Documentation and `docs/TEST_CATALOGUE.md` updated (`python scripts/generate_test_catalogue.py`)
* Linked issue closed automatically by the PR
