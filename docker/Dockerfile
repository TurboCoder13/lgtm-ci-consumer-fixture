# Minimal image for the lgtm-ci multi-platform Docker fixture (lgtm-ci #1081).
FROM alpine:3.25@sha256:deacde40308b959536d03736c06b3d40e090189155a25fe244ec5c606cf9dc2e
RUN printf 'fixture-ok\n' > /ok
# Answers every connection with the file, for scripts/docker-health.sh.
CMD ["nc", "-lk", "-p", "8080", "-e", "cat", "/ok"]
