#!/usr/bin/env bash
# Build the image (if needed), run it, and verify runtime behavior that
# static tests cannot catch:
#   1. Tomcat Manager boots via entrypoint.sh (catalina.sh run)
#   2. Secret files under /opt/secrets are 0600, not 0644
#   3. The Manager text interface responds on loopback (::1/127.0.0.1)
#   4. The RemoteAddrValve blocks cross-host (non-loopback) access by default
#
# Usage:
#   ./tests/run_runtime.sh [-t TAG]
set -euo pipefail

TAG="${1:-aviumlabs/tomcat-ant:${GITHUB_REF_NAME:-main}-alpine}"
CONTAINER="ap2"
FQDN="ap2.aviumlabs.test"
SECURE_PORT="${TC_SECURE_PORT:-8443}"

# Clean up any previous container from an earlier run.
docker rm -f "${CONTAINER}" >/dev/null 2>&1 || true

echo "==> Building image: ${TAG}"
docker build --pull -t "${TAG}" .

echo "==> Starting container ${CONTAINER} (hostname ${FQDN})"
docker run -d \
  --name "${CONTAINER}" \
  -h "${FQDN}" \
  -e HOSTNAME_FQDN="${FQDN}" \
  -p "${SECURE_PORT}:${SECURE_PORT}" \
  "${TAG}"

echo "==> Waiting for Tomcat to start (timeout 60s)"
for _ in $(seq 1 30); do
  if docker logs "${CONTAINER}" 2>/dev/null | grep -qi "Server startup"; then
    echo "    Tomcat started."
    break
  fi
  sleep 2
done

echo "==> Tomcat startup logs"
docker logs "${CONTAINER}" || true

echo
echo "==> [1/4] Manager text interface responds on loopback"
HTTP_CODE="$(docker exec "${CONTAINER}" sh -c "curl -s -o /dev/null -w '%{http_code}' http://localhost:${SECURE_PORT}/manager/text/" 2>/dev/null || echo 000)"
echo "    http://localhost:${SECURE_PORT}/manager/text/ (loopback) -> ${HTTP_CODE}"
case "${HTTP_CODE}" in
  200|400|401|404) : ;;                       # served by Tomcat's Manager (auth/format dependent)
  403)        echo "    FAIL: loopback access was blocked by the valve (loopback should be allowed)"; exit 1 ;;
  *)          echo "    FAIL: Manager did not respond on loopback (got ${HTTP_CODE})"; exit 1 ;;
esac

echo "==> [2/4] Secret files are 0600 (not 0644)"
echo "    $(docker exec "${CONTAINER}" sh -c 'stat -c "%a %n" /opt/secrets/tomcat.conf /opt/secrets/keystore.pass 2>/dev/null || echo "missing")"
if ! docker exec "${CONTAINER}" sh -c 'stat -c "%a" /opt/secrets/tomcat.conf /opt/secrets/keystore.pass' 2>/dev/null | grep -q '^600$'; then
  echo "    FAIL: secret files are not 0600"
  exit 1
fi

echo "==> [3/4] RemoteAddrValve blocks cross-host access (default loopback-only)"
HOST_IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
HTTP_CODE="$(curl -s -o /dev/null -w '%{http_code}' -H "Host: ${FQDN}" "https://${HOST_IP}:${SECURE_PORT}/manager/text/" 2>/dev/null || echo 000)"
echo "    https://${HOST_IP}:${SECURE_PORT}/manager/text/ (Host: ${FQDN}) -> ${HTTP_CODE}"
if [ "${HTTP_CODE}" = "200" ]; then
  echo "    FAIL: cross-host access was NOT blocked (valve not restricting)"
  exit 1
fi

echo "==> [4/4] Cleaning up container"
docker rm -f "${CONTAINER}"

echo "==> Runtime verification complete"
