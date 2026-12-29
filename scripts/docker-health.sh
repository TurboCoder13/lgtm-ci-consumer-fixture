#!/usr/bin/env bash
# Health check of docker-publish.yml, run by lgtm-ci on the runner against each
# staging image (lgtm-ci #1572): this repository's commit is checked out, and
# the container answers on the published port.
set -euo pipefail

head="$(git rev-parse HEAD)"
if [[ "$head" != "${GITHUB_SHA:?}" ]]; then
	echo "::error title=docker-publish::health check runs at $head, not $GITHUB_SHA"
	exit 1
fi

# Docker opens the port before the server listens, so an early read is empty.
for _ in {1..10}; do
	line=""
	if { exec 3<>/dev/tcp/127.0.0.1/8080; } 2>/dev/null; then
		read -r -t 1 line <&3 || true
		exec 3>&-
	fi
	if [[ "$line" == fixture-ok ]]; then
		echo "health check: fixture-ok from $head"
		exit 0
	fi
	sleep 1
done
echo "::error title=docker-publish::the container did not answer fixture-ok on port 8080"
exit 1
