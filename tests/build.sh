#!/usr/bin/env bash
# Build the tomcat-ant image and run its unit tests.
#
# Usage:
#   ./tests/build.sh [-t TAG]
set -euo pipefail

TAG="${1:-9.0.123}"

echo "==> Building tomcat-ant image: aviumlabs/tomcat-ant:${TAG}-alpine"
docker build --pull --no-cache \
  -t aviumlabs/tomcat-ant:${TAG}-alpine \
  .

echo "==> Running unit tests"
python3 tests/run_tests.py

echo "==> Build complete"
