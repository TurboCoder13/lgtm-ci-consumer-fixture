#!/usr/bin/env python3
"""Compare what the actions in actions-tests.yml did with what they should do.

Usage:
    check.py steps                  reads the variable STEPS, toJSON(steps)
    check.py messages <file>        reads the annotations of the job, from the API

A composite action keeps the outputs of a failed run (runner v2.339.1,
CompositeActionHandler.RunAsync calls ProcessOutputs after every step), so a red
action is judged by its outputs too. Its error message is an annotation, which the
API has once the job is over.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

GREEN, RED = "success", "failure"
UNREADABLE = "The coverage report could not be read"

#: Outcome and exact outputs of each step, by its id.
EXPECTED: dict[str, tuple[str, dict[str, str]]] = {
    "python": (GREEN, {}),
    "node": (GREEN, {}),
    "run-tests": (
        GREEN,
        {
            "runner": "pytest",
            "exit-code": "0",
            "passed": "true",
            "tests-passed": "2",
            "tests-failed": "0",
            "tests-total": "2",
            "coverage-file": "coverage.json",
        },
    ),
    "run-tests-red": (
        RED,
        {
            "exit-code": "1",
            "passed": "false",
            "tests-passed": "2",
            "tests-failed": "1",
            "tests-total": "3",
        },
    ),
    "pytest-results": (
        GREEN,
        {
            "status": "passed",
            "tests-passed": "2",
            "tests-failed": "0",
            "tests-total": "2",
            "coverage-percent": "75",
        },
    ),
    "pytest-results-failed": (
        GREEN,
        {"status": "failed", "tests-passed": "0", "tests-failed": "1"},
    ),
    "pytest-results-red": (RED, {"status": "error", "tests-total": "0"}),
    "collect-coverage": (
        GREEN,
        {
            "merged-coverage-file": "merged.json",
            "merged-format": "json",
            "coverage-percent": "75",
            "lines-coverage": "75",
        },
    ),
    "collect-coverage-red": (RED, {"coverage-percent": ""}),
    "threshold": (GREEN, {"passed": "true"}),
    "threshold-red": (
        RED,
        {
            "passed": "false",
            "message": "Line coverage 75.00% is below the threshold of 75.01%",
        },
    ),
    "coverage-comment": (GREEN, {"passed": "true", "lines-coverage": "75"}),
    "coverage-comment-red": (RED, {"passed": "false", "lines-coverage": "n/a"}),
    "badge": (GREEN, {"coverage-percent": "75", "badge-color": "yellow"}),
    "badge-red": (RED, {"badge-file": ""}),
    "playwright-comment": (
        GREEN,
        {"success": "true", "total-tests": "1", "passed-tests": "1"},
    ),
    "playwright-comment-failed": (
        GREEN,
        {"success": "false", "total-tests": "1", "failed-tests": "1"},
    ),
    # This action never fails its job: the comment and `success` say it.
    "playwright-comment-unreadable": (
        GREEN,
        {"success": "false", "total-tests": "0"},
    ),
    "merge": (
        GREEN,
        {
            "report-count": "2",
            "total-passed": "2",
            "total-failed": "0",
            "merged-path": "playwright/reports/merged/merged-results.json",
        },
    ),
    "merge-red": (RED, {"report-count": "1", "merged-path": ""}),
}
#: A part of a longer output, and of a file that an output names.
PARTS = {
    ("coverage-comment", "comment-body"): "75.00%",
    ("coverage-comment-red", "comment-body"): "could not be read",
    ("playwright-comment", "comment-body"): "All tests passed",
    ("playwright-comment-failed", "comment-body"): "wrong on purpose",
    ("playwright-comment-unreadable", "comment-body"): "could not be read",
}
FILES = {
    ("pytest-results", "results-json"): '"passed"',
    ("pytest-results-red", "results-json"): "is older than this run",
    ("badge", "badge-file"): "<svg",
    ("merge", "merged-path"): "shard file b adds",
}
#: Title and a part of the message of every error, one for each red action.
MESSAGES = [
    ("tests", "1 test failed"),
    ("tests", "There is no test report"),
    ("coverage file missing", "coverage-files entry .coverage.gone"),
    ("coverage", "Line coverage 75.00% is below the threshold of 75.01%"),
    ("tests", "the coverage report could not be read"),
    ("coverage", UNREADABLE),
    ("Playwright merge", "playwright-actions-green-2"),
]
#: What the runner itself says of every command that fails.
RUNNER = "Process completed with exit code"


def steps(found: dict[str, Any]) -> list[str]:
    """Return what is wrong with the steps of the job."""
    wrong = [f"{name}: no such step" for name in EXPECTED if name not in found]
    wrong += [
        f"{name}: nothing expects this step" for name in found if name not in EXPECTED
    ]
    for name, (outcome, outputs) in EXPECTED.items():
        step = found.get(name)
        if not step:
            continue
        got = step.get("outputs") or {}
        if step.get("outcome") != outcome:
            # Its outputs follow from that; one line is easier to read than ten.
            wrong.append(f"{name}: {step.get('outcome')} instead of {outcome}")
            continue
        for key, value in outputs.items():
            if got.get(key, "") != value:
                wrong.append(f"{name}: {key} is {got.get(key, '')!r}, not {value!r}")
        for (own, key), part in PARTS.items():
            if own == name and part not in got.get(key, ""):
                wrong.append(f"{name}: {key} does not say {part!r}")
        for (own, key), part in FILES.items():
            path = Path(got.get(key) or "missing")
            if own == name and not (path.is_file() and part in path.read_text("utf-8")):
                wrong.append(f"{name}: the file of {key} does not say {part!r}")
    return wrong


def messages(found: list[dict[str, Any]]) -> list[str]:
    """Return which errors are missing, and which nobody expects."""
    left = [
        (str(one.get("title") or ""), str(one.get("message") or ""))
        for one in found
        if one.get("annotation_level") == "failure"
    ]
    left = [(title, text) for title, text in left if not text.startswith(RUNNER)]
    wrong = []
    for title, part in MESSAGES:
        hit = next((one for one in left if one[0] == title and part in one[1]), None)
        if hit:
            left.remove(hit)
        else:
            wrong.append(f"no error '{title}' says {part!r}")
    return wrong + [f"unexpected error '{title}': {text}" for title, text in left]


def main(arguments: list[str]) -> int:
    """Print the verdict; an error for each thing that is not as it should be."""
    if arguments == ["steps"]:
        wrong, count = steps(json.loads(os.environ["STEPS"])), len(EXPECTED)
    elif len(arguments) == 2 and arguments[0] == "messages":
        wrong = messages(json.loads(Path(arguments[1]).read_text("utf-8")))
        count = len(MESSAGES)
    else:
        print(__doc__, file=sys.stderr)
        return 2
    for line in wrong:
        clean = line.replace("%", "%25").replace("\r", " ").replace("\n", " ")
        print(f"::error title=actions-tests::{clean}")
    if not wrong:
        print(f"All {count} {arguments[0]} are as they should be")
    return int(bool(wrong))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
