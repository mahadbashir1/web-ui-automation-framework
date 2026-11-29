"""Turn a JUnit XML file into a Markdown summary for the GitHub Actions job page.

python scripts/junit_summary.py reports/junit.xml "UI tests (chromium)" >> "$GITHUB_STEP_SUMMARY"
"""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def summarise(path: Path, title: str) -> str:
    if not path.exists():
        return f"### {title}\n\nNo JUnit report found at `{path}` - the test run did not complete.\n"
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    total = sum(int(s.get("tests", 0)) for s in suites)
    failures = sum(int(s.get("failures", 0)) for s in suites)
    errors = sum(int(s.get("errors", 0)) for s in suites)
    skipped = sum(int(s.get("skipped", 0)) for s in suites)
    passed = total - failures - errors - skipped
    duration = sum(float(s.get("time", 0)) for s in suites)
    icon = "✅" if failures + errors == 0 else "❌"

    lines = [
        f"### {icon} {title}",
        "",
        "| Total | Passed | Failed | Broken | Skipped | Duration |",
        "|------:|-------:|-------:|-------:|--------:|---------:|",
        f"| {total} | {passed} | {failures} | {errors} | {skipped} | {duration:.1f}s |",
        "",
    ]
    failed_cases = [
        case for case in root.iter("testcase") if case.find("failure") is not None or case.find("error") is not None
    ]
    if failed_cases:
        lines += ["<details><summary>Failed scenarios</summary>", ""]
        for case in failed_cases:
            node = case.find("failure") if case.find("failure") is not None else case.find("error")
            message = (node.get("message") or "").splitlines()[0][:200] if node is not None else ""
            lines.append(f"- `{case.get('classname')}::{case.get('name')}` - {message}")
        lines += ["", "</details>", ""]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    report = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("reports/junit.xml")
    heading = sys.argv[2] if len(sys.argv) > 2 else "Test results"
    # GITHUB_STEP_SUMMARY is UTF-8; Windows runners default stdout to cp1252, which cannot encode emoji
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(summarise(report, heading))
