"""One-time GitHub setup for the project, using the GitHub CLI (``gh``).

    python scripts/github_setup.py --repo <owner>/<repo> \
        --member1 <github-username> --member2 <github-username>

What it does (each step is idempotent and can be skipped with a flag):
    1. creates the PRIVATE repository (if it does not exist) and pushes main, develop and tags
    2. invites the second group member as a collaborator
    3. makes member 2 the code owner of his paths in CODEOWNERS
    4. creates the labels from .github/labels.json
    5. creates the milestone and one issue per task in .github/project-tasks.json,
       assigned to the responsible member
    6. enables auto-merge + delete-branch-on-merge and protects main/develop
       (branch protection on private repos needs GitHub Pro/Team/Education)

Requirements: ``gh auth login`` done beforehand.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GITHUB_DIR = ROOT / ".github"
REQUIRED_CHECKS = ["Lint & static checks", "UI tests (chromium)", "UI tests (firefox)", "UI tests (webkit)"]


def gh(*args: str, input_text: str | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(["gh", *args], input=input_text, text=True, capture_output=True, check=False)
    if check and result.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args)} failed:\n{result.stderr.strip()}")
    return result


def git(*args: str) -> None:
    subprocess.run(["git", *args], cwd=ROOT, check=True)


def create_repo(repo: str) -> None:
    if gh("repo", "view", repo, check=False).returncode == 0:
        print(f"• Repository {repo} already exists")
    else:
        gh(
            "repo",
            "create",
            repo,
            "--private",
            "--description",
            "BDD Web UI test automation framework (Playwright, pytest-bdd, Allure)",
        )
        print(f"• Created private repository {repo}")
    remotes = subprocess.run(["git", "remote"], cwd=ROOT, text=True, capture_output=True, check=True).stdout.split()
    if "origin" not in remotes:
        git("remote", "add", "origin", f"https://github.com/{repo}.git")
    git("push", "-u", "origin", "main")
    git("push", "origin", "develop")
    git("push", "origin", "--tags")
    print("• Pushed main, develop and tags")


def invite(repo: str, username: str) -> None:
    gh("api", "-X", "PUT", f"repos/{repo}/collaborators/{username}", "-f", "permission=push")
    print(f"• Invited {username} as collaborator")


def update_codeowners(member1: str, member2: str) -> None:
    """Make member 2 the owner of the paths listed under his section (after the first blank-line block)."""
    path = GITHUB_DIR / "CODEOWNERS"
    text = path.read_text(encoding="utf-8")
    head, sep, tail = text.rpartition("\n\n")
    tail = "\n".join(
        line.replace(f"@{member1}", f"@{member2}") if line.startswith("/") else line for line in tail.splitlines()
    )
    everyone = f"*                         @{member1}\n"
    updated = head.replace(everyone, everyone[:-1] + f" @{member2}\n") + sep + tail + "\n"
    if updated != text:
        path.write_text(updated, encoding="utf-8")
        print("• Updated .github/CODEOWNERS - commit and push this change in a pull request")


def create_labels(repo: str) -> None:
    for label in json.loads((GITHUB_DIR / "labels.json").read_text(encoding="utf-8")):
        gh(
            "label",
            "create",
            label["name"],
            "--repo",
            repo,
            "--color",
            label["color"],
            "--description",
            label["description"],
            "--force",
        )
    print("• Labels created/updated")


def create_issues(repo: str, members: dict[str, str]) -> None:
    plan = json.loads((GITHUB_DIR / "project-tasks.json").read_text(encoding="utf-8"))
    milestone = plan["milestone"]["title"]
    existing = gh("api", f"repos/{repo}/milestones?state=all", "--jq", ".[].title").stdout.splitlines()
    if milestone not in existing:
        gh(
            "api",
            f"repos/{repo}/milestones",
            "-f",
            f"title={milestone}",
            "-f",
            f"description={plan['milestone']['description']}",
        )
    open_titles = set(
        gh(
            "issue", "list", "--repo", repo, "--state", "all", "--limit", "200", "--json", "title", "--jq", ".[].title"
        ).stdout.splitlines()
    )
    for task in plan["tasks"]:
        if task["title"] in open_titles:
            continue
        args = [
            "issue",
            "create",
            "--repo",
            repo,
            "--title",
            task["title"],
            "--body",
            task["body"],
            "--milestone",
            milestone,
            "--assignee",
            members[task["assignee"]],
        ]
        for label in task["labels"]:
            args += ["--label", label]
        gh(*args)
        print(f"  - issue: {task['title']} -> {members[task['assignee']]}")
    print("• Milestone and task issues created")


def configure_repo(repo: str) -> None:
    gh("repo", "edit", repo, "--enable-auto-merge", "--delete-branch-on-merge", "--enable-issues")
    protection = {
        "required_status_checks": {"strict": True, "contexts": REQUIRED_CHECKS},
        "enforce_admins": False,
        "required_pull_request_reviews": {"required_approving_review_count": 1},
        "restrictions": None,
    }
    for branch in ("main", "develop"):
        result = gh(
            "api",
            "-X",
            "PUT",
            f"repos/{repo}/branches/{branch}/protection",
            "--input",
            "-",
            input_text=json.dumps(protection),
            check=False,
        )
        if result.returncode == 0:
            print(f"• Protected branch '{branch}' (PR + review + green CI required)")
        else:
            print(
                f"! Could not protect '{branch}' (private repos need GitHub Pro/Team/Education): "
                f"{result.stderr.strip()[:120]}"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", required=True, help="owner/name of the repository")
    parser.add_argument("--member1", required=True, help="GitHub username of group member 1 (repo owner)")
    parser.add_argument("--member2", required=True, help="GitHub username of group member 2")
    parser.add_argument("--skip-create", action="store_true", help="repository already exists and is pushed")
    parser.add_argument("--skip-issues", action="store_true", help="do not create milestone/issues")
    args = parser.parse_args()

    members = {"member1": args.member1, "member2": args.member2}
    try:
        if not args.skip_create:
            create_repo(args.repo)
        invite(args.repo, args.member2)
        update_codeowners(args.member1, args.member2)
        create_labels(args.repo)
        if not args.skip_issues:
            create_issues(args.repo, members)
        configure_repo(args.repo)
    except (RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print("\nDone. Next: enable GitHub Pages (Settings > Pages > Source: gh-pages) if you want the hosted report.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
