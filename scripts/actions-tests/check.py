#!/usr/bin/env python3
"""Compare what the actions that are used directly did with what they should do.

The jobs are those of actions-tests.yml, and `writes` of recover.yml.

Usage:
    check.py steps <job>            reads the variable STEPS, toJSON(steps)
    check.py messages <job> <file>  reads the annotations of the job, from the API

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

#: The commit of the run, and its repository.
SHA = os.environ.get("GITHUB_SHA", "")
REPOSITORY = os.environ.get("GITHUB_REPOSITORY", "")

#: Outcome and exact outputs of each step, by its job and its id.
EXPECTED: dict[str, dict[str, tuple[str, dict[str, str]]]] = {
    "actions": {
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
    },
    "versions": {
        "made": (GREEN, {}),
        "version": (
            GREEN,
            {
                "current-version": "1.2.0",
                "next-version": "1.3.0",
                "bump-type": "minor",
                "release-needed": "true",
            },
        ),
        "version-capped": (GREEN, {"next-version": "1.2.1", "bump-type": "patch"}),
        "changelog": (GREEN, {}),
        "tag": (
            GREEN,
            {"tag-name": "v1.3.0", "version": "1.3.0", "already-released": "false"},
        ),
        "tag-red": (RED, {"tag-sha": ""}),
        "changes": (
            GREEN,
            {"changes": '{"these":true,"nothing":false}', "any-changed": "true"},
        ),
        "changes-red": (RED, {"changes": ""}),
        "checkout": (GREEN, {"commit": SHA}),
        "env": (GREEN, {"platform": "linux-x86_64", "os": "linux", "arch": "x86_64"}),
        "package": (GREEN, {"valid": "true", "name": "shapes", "version": "1.3.0"}),
        "package-red": (RED, {"valid": "false"}),
        "wait": (GREEN, {"available": "true", "elapsed": "0"}),
        "wait-red": (RED, {"available": "false"}),
        "lighthouse": (
            GREEN,
            {
                "passed": "true",
                "performance-score": "95",
                "accessibility-score": "100",
                "best-practices-score": "92",
                "seo-score": "90",
            },
        ),
        "lighthouse-low": (GREEN, {"passed": "false", "performance-score": "95"}),
        "lighthouse-red": (RED, {"passed": "false", "performance-score": ""}),
        # Nothing was sent, and that is what a trial says.
        "slack": (GREEN, {"delivered": "false"}),
        "slack-red": (RED, {"delivered": ""}),
        "discord": (GREEN, {"delivered": "false"}),
        "discord-red": (RED, {"delivered": ""}),
        "egress": (GREEN, {"violations-detected": "false"}),
    },
    "signatures": {
        "made": (GREEN, {}),
        "signature": (GREEN, {"verified": "true"}),
        "signature-red": (RED, {"verified": "false"}),
        "attestation": (
            GREEN,
            {
                "verified": "true",
                "signer-identity": "https://github.com/cli/cli/.github/workflows/"
                "deployment.yml@refs/heads/trunk",
            },
        ),
        "attestation-red": (RED, {"verified": "false", "signer-identity": ""}),
        "sbom": (GREEN, {"sbom-format": "cyclonedx-json"}),
        "sbom-red": (RED, {"sbom-file": "actions-tests/made/no-sbom.json"}),
        "scan": (GREEN, {"vulnerabilities-found": "true"}),
        "scan-red": (RED, {"vulnerabilities-found": ""}),
    },
    "tools": {
        "made": (GREEN, {}),
        "ruby": (GREEN, {"cache-hit": "false"}),
        "ruby-red": (RED, {"ruby-version": ""}),
        "browsers": (GREEN, {"cache-hit": ""}),
        "browser-starts": (GREEN, {}),
        "browsers-red": (RED, {"deps-fell-back": ""}),
        "pypi": (
            GREEN,
            {
                "dist-path": "actions-tests/made/upload/dist",
                "validated": "true",
                "package-name": "fixture-py",
                "attestations-verified": "",
            },
        ),
        "pypi-red": (RED, {"validated": "", "package-name": ""}),
        "bundle": (GREEN, {"bundles-applied": "1", "bundle-warnings": "0"}),
        "bundle-red": (RED, {"bundles-applied": ""}),
        "pages": (GREEN, {}),
        "pages-red": (RED, {"artifact-id": "", "file-count": ""}),
    },
    "images": {
        "made": (GREEN, {}),
        "image": (GREEN, {"digest": ""}),
        "image-red": (RED, {"digest": ""}),
        "lint": (GREEN, {"exit-code": "0", "status": "passed"}),
        "lint-red": (RED, {"exit-code": "1", "status": "failed"}),
    },
    "writes": {
        "made": (GREEN, {}),
        "commit": (GREEN, {}),
        "commit-next": (GREEN, {}),
        "commit-red": (RED, {"commit-sha": ""}),
        "commit-seen": (GREEN, {}),
        "release": (GREEN, {}),
        "release-seen": (GREEN, {}),
        "release-red": (RED, {"release-url": ""}),
        "homebrew": (GREEN, {"dispatched": "true", "tap-repository": REPOSITORY}),
        "homebrew-red": (RED, {"dispatched": "false"}),
        "attest-red": (RED, {"attestation-id": ""}),
    },
}
#: A part of a longer output, and of a file that an output names.
PARTS = {
    ("coverage-comment", "comment-body"): "75.00%",
    ("coverage-comment-red", "comment-body"): "could not be read",
    ("playwright-comment", "comment-body"): "All tests passed",
    ("playwright-comment-failed", "comment-body"): "wrong on purpose",
    ("playwright-comment-unreadable", "comment-body"): "could not be read",
    ("changelog", "changelog"): "measure circles",
    ("image", "tags"): "ghcr.io/example/actions-tests:sha-",
    ("ruby", "ruby-version"): "3.3.",
    ("commit", "commit-url"): "/commit/",
    ("release", "release-url"): "/releases/tag/vfixture.",
    ("lighthouse", "comment-body"): "95",
    ("lighthouse-red", "comment-body"): "No Lighthouse results found",
}
FILES = {
    ("pytest-results", "results-json"): '"passed"',
    ("pytest-results-red", "results-json"): "is older than this run",
    ("badge", "badge-file"): "<svg",
    ("merge", "merged-path"): "shard file b adds",
    ("egress", "egress-log"): "",
    ("sbom", "sbom-file"): "lodash",
}
#: Numbers that may be higher: new holes are found in an old package.
AT_LEAST = {
    ("scan", "high-count"): 1,
    ("bundle", "files-bundled"): 1,
    # The page, the bundled files and .nojekyll.
    ("pages", "file-count"): 3,
    ("pages", "artifact-id"): 1,
}
#: Title and a part of the message of every error. An action that says why only in its
#: log has none; its outputs tell.
MESSAGES = {
    "actions": [
        ("tests", "1 test failed"),
        ("tests", "There is no test report"),
        ("coverage file missing", "coverage-files entry .coverage.gone"),
        ("coverage", "Line coverage 75.00% is below the threshold of 75.01%"),
        ("tests", "the coverage report could not be read"),
        ("coverage", UNREADABLE),
        ("Playwright merge", "playwright-actions-green-2"),
    ],
    "versions": [("", "Lighthouse results not found")],
    # Both are the words of Anchore's actions, which ours use.
    "signatures": [
        ("", "/syft' failed with exit code 1"),
        ("", "Failed minimum severity level"),
    ],
    "tools": [
        ("", "Unknown version 0.0.1 for ruby"),
        ("Playwright launcher", "shell metacharacters"),
    ],
    "images": [],
}
#: What the runner itself says of every command that fails.
RUNNER = "Process completed with exit code"


def steps(job: str, found: dict[str, Any]) -> list[str]:
    """Return what is wrong with the steps of a job."""
    expected = EXPECTED[job]
    wrong = [f"{name}: no such step" for name in expected if name not in found]
    wrong += [
        f"{name}: nothing expects this step" for name in found if name not in expected
    ]
    for name, (outcome, outputs) in expected.items():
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
        for (own, key), least in AT_LEAST.items():
            value = got.get(key, "")
            if own == name and not (value.isdigit() and int(value) >= least):
                wrong.append(f"{name}: {key} is {value!r}, not {least} or more")
    return wrong


def messages(job: str, found: list[dict[str, Any]]) -> list[str]:
    """Return which errors are missing, and which nobody expects."""
    left = [
        (str(one.get("title") or ""), str(one.get("message") or ""))
        for one in found
        if one.get("annotation_level") == "failure"
    ]
    left = [(title, text) for title, text in left if not text.startswith(RUNNER)]
    wrong = []
    for title, part in MESSAGES[job]:
        hit = next((one for one in left if one[0] == title and part in one[1]), None)
        if hit:
            left.remove(hit)
        else:
            wrong.append(f"no error '{title}' says {part!r}")
    return wrong + [f"unexpected error '{title}': {text}" for title, text in left]


def main(arguments: list[str]) -> int:
    """Print the verdict; an error for each thing that is not as it should be."""
    what, job, *rest = [*arguments, "", ""][: max(2, len(arguments))]
    if what == "steps" and job in EXPECTED and not rest:
        wrong = steps(job, json.loads(os.environ["STEPS"]))
        count = len(EXPECTED[job])
    elif what == "messages" and job in MESSAGES and len(rest) == 1:
        wrong = messages(job, json.loads(Path(rest[0]).read_text("utf-8")))
        count = len(MESSAGES[job])
    else:
        print(__doc__, file=sys.stderr)
        return 2
    for line in wrong:
        clean = line.replace("%", "%25").replace("\r", " ").replace("\n", " ")
        print(f"::error title=actions-tests::{clean}")
    if not wrong:
        print(f"{job}: all {count} {what} are as they should be")
    return int(bool(wrong))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
