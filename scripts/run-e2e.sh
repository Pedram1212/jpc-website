#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BASE_URL=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --base-url)
      BASE_URL="$2"
      shift 2
      ;;
    --base-url=*)
      BASE_URL="${1#*=}"
      shift
      ;;
    *)
      echo "Unknown argument: $1" >&2
      echo "Usage: $0 [--base-url https://jpciran.com]" >&2
      exit 2
      ;;
  esac
done

SERVER_PID=""
cleanup() {
  if [[ -n "$SERVER_PID" ]]; then
    kill "$SERVER_PID" 2>/dev/null || true
    wait "$SERVER_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT

if [[ -z "$BASE_URL" ]]; then
  FREE_PORT="$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1]); s.close()')"
  BASE_URL="http://127.0.0.1:${FREE_PORT}"
  python3 -m http.server "$FREE_PORT" --bind 127.0.0.1 --directory "$ROOT_DIR" >/dev/null 2>&1 &
  SERVER_PID=$!

  for _ in $(seq 1 30); do
    if python3 -c "import urllib.request; urllib.request.urlopen('${BASE_URL}/', timeout=1)" >/dev/null 2>&1; then
      break
    fi
    sleep 0.2
  done
fi

echo "[run-e2e] Running Playwright E2E suite against ${BASE_URL}"
PYTHONDONTWRITEBYTECODE=1 python3 "${ROOT_DIR}/tests/e2e/test_rfq_and_equivalence.py" --base-url "${BASE_URL}"
