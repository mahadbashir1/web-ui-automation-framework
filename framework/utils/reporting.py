"""Thin helpers around the Allure API so page objects and hooks never import allure directly."""

from __future__ import annotations

import json
import os
import platform
from pathlib import Path
from typing import Any

import allure
from allure_commons.types import AttachmentType

SEVERITY_TAGS = {
    "severity_blocker": allure.severity_level.BLOCKER,
    "severity_critical": allure.severity_level.CRITICAL,
    "severity_normal": allure.severity_level.NORMAL,
    "severity_minor": allure.severity_level.MINOR,
    "severity_trivial": allure.severity_level.TRIVIAL,
}

# Allure "categories" group failures by root cause on the report's Categories tab.
ALLURE_CATEGORIES: list[dict[str, Any]] = [
    {
        "name": "Element not found / timeout",
        "matchedStatuses": ["broken", "failed"],
        "messageRegex": ".*(Timeout|TimeoutError|waiting for).*",
    },
    {
        "name": "Assertion failures (product defects)",
        "matchedStatuses": ["failed"],
        "messageRegex": ".*(AssertionError|Locator expected|expected).*",
    },
    {
        "name": "Test data issues",
        "matchedStatuses": ["broken", "failed"],
        "messageRegex": ".*(DataNotFoundError|DataSourceError).*",
    },
    {
        "name": "Infrastructure problems",
        "matchedStatuses": ["broken"],
        "messageRegex": ".*(ConnectionError|ECONNREFUSED|net::ERR).*",
    },
    {"name": "Skipped (data source unavailable)", "matchedStatuses": ["skipped"]},
]


def attach_png(data: bytes, name: str = "Screenshot") -> None:
    allure.attach(data, name=name, attachment_type=AttachmentType.PNG)


def attach_text(text: str, name: str) -> None:
    allure.attach(text, name=name, attachment_type=AttachmentType.TEXT)


def attach_html(html: str, name: str) -> None:
    allure.attach(html, name=name, attachment_type=AttachmentType.HTML)


def attach_json(data: Any, name: str) -> None:
    allure.attach(json.dumps(data, indent=2, default=str), name=name, attachment_type=AttachmentType.JSON)


def step(title: str):
    """Context manager that renders as a nested step in the Allure report."""
    return allure.step(title)


def apply_tags_as_labels(tags: set[str], epic: str) -> None:
    """Translate Gherkin tags into Allure labels (epic, severity, story, tag)."""
    allure.dynamic.epic(epic)
    for tag in tags:
        if tag in SEVERITY_TAGS:
            allure.dynamic.severity(SEVERITY_TAGS[tag])
        elif tag.startswith("story_"):
            allure.dynamic.story(tag.removeprefix("story_").replace("_", " ").title())


def write_environment_file(results_dir: Path, values: dict[str, str]) -> None:
    results_dir.mkdir(parents=True, exist_ok=True)
    lines = [f"{key}={value}" for key, value in values.items()]
    (results_dir / "environment.properties").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_categories_file(results_dir: Path) -> None:
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / "categories.json").write_text(json.dumps(ALLURE_CATEGORIES, indent=2), encoding="utf-8")


def write_executor_file(results_dir: Path) -> None:
    """Describe the CI run (GitHub Actions) so the report links back to the workflow run."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    run_id = os.environ.get("GITHUB_RUN_ID", "")
    executor = {
        "name": "GitHub Actions",
        "type": "github",
        "buildName": f"{os.environ.get('GITHUB_WORKFLOW', 'CI')} #{os.environ.get('GITHUB_RUN_NUMBER', '')}",
        "buildOrder": int(os.environ.get("GITHUB_RUN_NUMBER", "0") or 0),
        "buildUrl": f"{server}/{repo}/actions/runs/{run_id}",
        "reportName": "QA Shop UI Test Report",
    }
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / "executor.json").write_text(json.dumps(executor, indent=2), encoding="utf-8")


def platform_summary() -> str:
    return f"{platform.system()} {platform.release()} ({platform.machine()})"
