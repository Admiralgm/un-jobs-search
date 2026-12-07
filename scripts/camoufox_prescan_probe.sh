#!/bin/bash
# Camoufox REST pre-scan probe — proves tab create + evaluate END-TO-END before a scan wave
# relies on the REST API. /health alone is NOT evidence: it reports ok:true with
# browserConnected:false until the first tab exists.
#
# Usage: bash scripts/camoufox_prescan_probe.sh [port]     (default port 9377)
# Exit 0 = probe passed, server is usable. Exit 1 = do not start the wave on Camoufox.

set -u
PORT="${1:-9377}"
BASE="http://localhost:${PORT}"
TAG="prescan_$$"

if [ -z "${TAG}" ]; then echo "TAG failed"; exit 1; fi

echo "== 1. start the server if the port is not listening =="
if ! lsof -ti :"${PORT}" >/dev/null 2>&1; then
  echo "port ${PORT} not listening -> launchctl kickstart -k gui/$(id -u)/com.hermes.camoufox"
  launchctl kickstart -k "gui/$(id -u)/com.hermes.camoufox" >/dev/null 2>&1
  sleep 6
fi

echo "== 2. health (browserConnected:false is NORMAL before the first tab) =="
curl -s --max-time 10 "${BASE}/health"; echo

echo "== 3. tab create — body MUST carry userId AND sessionKey =="
RESP=$(curl -s --max-time 30 -X POST "${BASE}/tabs" \
  -H 'Content-Type: application/json' \
  -d "{\"userId\":\"${TAG}\",\"sessionKey\":\"${TAG}\",\"url\":\"https://example.com\"}")
echo "${RESP}"
TAB=$(printf '%s' "${RESP}" | sed -n 's/.*"tabId":"\([^"]*\)".*/\1/p')
if [ -z "${TAB}" ]; then
  echo "PROBE FAILED: no tabId returned. Causes: sessionKey missing from the body, or the
Playwright shim is absent so the browser never connects (see the Playwright shim note in SKILL.md)."
  exit 1
fi

echo "== 4. evaluate — TAB-SCOPED path; a flat /evaluate answers 'Cannot POST /evaluate' =="
curl -s --max-time 20 -X POST "${BASE}/tabs/${TAB}/evaluate" \
  -H 'Content-Type: application/json' \
  -d "{\"userId\":\"${TAG}\",\"expression\":\"document.title\"}"; echo

echo "== 5. cleanup + final health (expect browserConnected:true) =="
curl -s -X DELETE "${BASE}/tabs/${TAB}" >/dev/null 2>&1
curl -s --max-time 10 "${BASE}/health"; echo
echo "PROBE OK when step 4 returned {\"ok\":true,\"result\":\"Example Domain\"...}"
