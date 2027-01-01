#!/usr/bin/env bash
# What the actions of actions-tests.yml read in the jobs without real test tools.
# Usage: make-inputs.sh versions|signatures|tools|images
#
# It is made in the run and not kept in the repository: a history that never grows, and
# a lock file with a known hole, which scanners of this repository would report.
set -euo pipefail
cd "$(dirname "$0")/../.."
made=actions-tests/made
mkdir -p "$made"

case "${1:?versions, signatures, tools or images}" in
versions)
	# The checkout is shallow, and its history changes with every pull request. The
	# actions read the history of the workspace, so it gets one of its own: version
	# 1.2.0, then a fix and a feature.
	mv .git "${RUNNER_TEMP:?}/checkout.git"
	git init -q -b main
	git config user.name fixture
	git config user.email fixture@example.com
	git add README.md
	git commit -qm "chore(release): version 1.2.0"
	git tag v1.2.0
	base=$(git rev-parse HEAD)
	git add actions-tests/pyproject.toml
	git commit -qm "fix: round the area"
	git add actions-tests/shapes.py
	git commit -qm "feat: measure circles"
	printf '%s\n' "base=$base" "head=$(git rev-parse HEAD)" >>"${GITHUB_OUTPUT:?}"

	mkdir -p "$made/good" "$made/broken"
	printf '{\n  "name": "shapes",\n  "version": "1.3.0"\n}\n' >"$made/good/package.json"
	printf '{\n  "name": "shapes"\n}\n' >"$made/broken/package.json"
	cat >"$made/lighthouse.json" <<-'EOF'
		{"categories": {"performance": {"score": 0.95}, "accessibility": {"score": 1},
		"best-practices": {"score": 0.92}, "seo": {"score": 0.9}}}
	EOF
	;;
signatures)
	sed '1s/^./x/' actions-tests/signed/checksums.txt >"$made/changed.txt"
	curl -fsSL --retry 3 --retry-all-errors -o "$made/attested.rpm" \
		https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_linux_386.rpm
	mkdir -p "$made/vulnerable"
	# lodash 4.17.11: prototype pollution, GHSA-jf85-cpcp-j695.
	cat >"$made/vulnerable/package-lock.json" <<-'EOF'
		{"name": "vulnerable", "version": "1.0.0", "lockfileVersion": 3, "packages": {
		"": {"name": "vulnerable", "version": "1.0.0", "dependencies": {"lodash": "4.17.11"}},
		"node_modules/lodash": {"version": "4.17.11",
		"resolved": "https://registry.npmjs.org/lodash/-/lodash-4.17.11.tgz"}}}
	EOF
	;;
tools)
	mkdir -p "$made/gems" "$made/site"
	printf '%s\n' "source 'https://rubygems.org'" "gem 'rake', '13.2.1'" >"$made/gems/Gemfile"
	echo '<h1>A site that nobody publishes</h1>' >"$made/site/index.html"
	;;
images)
	mkdir -p "$made/image" "$made/broken-image" "$made/lint/good" "$made/lint/bad"
	printf '%s\n' 'FROM scratch' 'COPY hello.txt /' >"$made/image/Dockerfile"
	echo hello >"$made/image/hello.txt"
	printf '%s\n' 'FROM scratch' 'COPY no-such-file /' >"$made/broken-image/Dockerfile"
	echo 'print("fine")' >"$made/lint/good/fine.py"
	echo 'import os' >"$made/lint/bad/unused.py"
	;;
*)
	echo "unknown: $1" >&2
	exit 2
	;;
esac
