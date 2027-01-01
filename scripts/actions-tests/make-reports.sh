#!/usr/bin/env bash
# Run the small tests of actions-tests.yml and leave the reports its actions read.
# The tools are real, so a new version of one that writes another report shows here.
set -euo pipefail
cd "$(dirname "$0")/../.."

# A command that has to fail with one exit code; anything else is a broken sample.
fails_with() {
	local wanted=$1 code=0
	shift
	"$@" || code=$?
	((code == wanted)) || {
		echo "::error::'$*' ended with exit code $code, expected $wanted"
		exit 1
	}
}

echo "::group::pytest: a green and a red report, and coverage"
cd actions-tests
mkdir -p reports
pytest --json-report --json-report-file=reports/green.json \
	--cov --cov-report=json:reports/coverage.json
fails_with 1 pytest red --json-report --json-report-file=reports/red.json
# One data file for each test file, as two jobs would leave them.
for part in area perimeter; do
	coverage run --data-file="reports/.coverage.$part" -m pytest -q "tests/test_$part.py"
done
cd ..
echo "::endgroup::"

echo "::group::Playwright: two shards and a red report, without a browser"
cd playwright
for shard in 1 2; do
	folder="reports/shards/playwright-actions-green-$shard"
	mkdir -p "$folder"
	PLAYWRIGHT_JSON_OUTPUT_NAME="$folder/playwright-results.json" \
		bunx playwright test -c actions.config.js --project=green \
		--shard="$shard/2" --reporter=json
done
mkdir -p reports/lost-shard
cp -R reports/shards/playwright-actions-green-1 reports/lost-shard/
PLAYWRIGHT_JSON_OUTPUT_NAME=reports/red.json fails_with 1 \
	bunx playwright test -c actions.config.js --project=red --reporter=json
echo "::endgroup::"
