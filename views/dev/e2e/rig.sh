#!/bin/sh
set -e
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
HOST="$ROOT/.tools/basic-host"

build() {
  if [ ! -d "$ROOT/.tools/ext-apps" ]; then
    git clone -q --depth 1 --branch v1.7.5 https://github.com/modelcontextprotocol/ext-apps.git "$ROOT/.tools/ext-apps"
  fi
  rm -rf "$HOST"
  cp -r "$ROOT/.tools/ext-apps/examples/basic-host" "$HOST"
  cd "$HOST"
  npm install --no-audit --no-fund
  INPUT=index.html npx vite build
  INPUT=sandbox.html npx vite build
}

start() {
  [ -f "$HOST/dist/index.html" ] || build
  docker rm -f vas-e2e-host vas-shots >/dev/null 2>&1 || true
  docker run -d --rm --name vas-shots --network vas_default -p 127.0.0.1:9223:9222 \
    -v "$ROOT/views/dist:/work/dist:ro" chromedp/headless-shell:stable \
    --force-device-scale-factor=2 --window-size=1000,1400 >/dev/null
  docker run -d --rm --name vas-e2e-host --network container:vas-shots \
    -v "$HOST:/host:ro" -v "$ROOT/views/dev/e2e:/rig:ro" -w /host node:26-bookworm-slim \
    sh -c "node /rig/proxy.mjs & exec node serve.ts" >/dev/null
  echo "started: the browser on port 9223, the reference host and the pass-through beside it"
}

stop() {
  docker rm -f vas-e2e-host vas-shots >/dev/null 2>&1 || true
  echo "stopped"
}

"${1:-start}"
