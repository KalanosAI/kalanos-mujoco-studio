#!/usr/bin/env bash
set -euo pipefail

# Test the installed entry point and a real local Studio startup with no browser.
port="${STUDIO_SMOKE_PORT:-18768}"
viewer="${KALANOS_STUDIO_BIN:-kalanos-studio}"
tmp="$(mktemp -d)"
pid=''
cleanup() {
  if [[ -n "$pid" ]]; then
    kill "$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
  fi
  rm -rf -- "$tmp"
}
trap cleanup EXIT

"$viewer" examples/quickstart --port "$port" >"$tmp/studio.log" 2>&1 &
pid=$!
for attempt in {1..40}; do
  if ! kill -0 "$pid" 2>/dev/null; then
    echo "Studio exited before startup" >&2
    cat "$tmp/studio.log" >&2
    exit 1
  fi
  if curl --noproxy '*' -fsS --max-time 1 "http://127.0.0.1:$port/" -o "$tmp/index.html" 2>/dev/null &&
      grep -Fqi "MuJoCo Web Viewer" "$tmp/index.html" &&
      curl --noproxy '*' -fsS --max-time 1 "http://127.0.0.1:$port/model" -o "$tmp/model" 2>/dev/null &&
      [[ -s "$tmp/model" ]]; then
    echo "Studio served the Web Viewer and loaded the portable model."
    exit 0
  fi
  sleep 0.5
done
echo "Studio did not finish startup" >&2
cat "$tmp/studio.log" >&2
exit 1
