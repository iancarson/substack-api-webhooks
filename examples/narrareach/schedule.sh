#!/bin/sh
# Local demo only. Ignore .curlrc and proxy settings, and never follow redirects.
set -eu
case ${1:-} in
  ''|*[!0-9]*) echo 'Expected a local port number' >&2; exit 1 ;;
esac
cd "$(dirname "$0")"
result=$(curl --disable --write-out "%{http_code}" --noproxy '*' --max-time 5 --fail --silent --show-error \
  --header 'Authorization: Bearer demo-only' \
  --header 'Content-Type: application/json' \
  --header 'Idempotency-Key: newsletter-question-001' \
  --data-binary @note.json \
  "http://127.0.0.1:$1/api/v1/notes")
case "$result" in
  *202|*200) printf '%s\n' "${result%???}" ;;
  *) echo "Unexpected HTTP response" >&2; exit 1 ;;
esac
