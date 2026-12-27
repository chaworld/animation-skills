#!/usr/bin/env bash
# Create a Remotion project from the bundled template:  bash new_project.sh film/
# Sets up Chromium: Remotion's own download first; if that host is blocked, a headless Chromium from the npm registry.
set -euo pipefail
DEST="$1"; HERE="$(cd "$(dirname "$0")" && pwd)"; CACHE="${ANIMATION_SKILLS_CACHE:-$HOME/.cache/animation-skills}"; mkdir -p "$CACHE"
mkdir -p "$DEST" && cp -r "$HERE/../assets/remotion-template/." "$DEST/"
cd "$DEST" && npm install --silent
if [ -n "${REMOTION_CHROME:-}" ]; then
  echo "REMOTION_CHROME=$REMOTION_CHROME" > .remotion-chrome
else
  if ! NODE_USE_ENV_PROXY=1 npx remotion browser ensure >/dev/null 2>&1; then
    mkdir -p "$CACHE/chromium-pkg" && (cd "$CACHE/chromium-pkg" && [ -f package.json ] || npm init -y >/dev/null) && (cd "$CACHE/chromium-pkg" && npm i --silent @sparticuz/chromium)
    P=$(cd "$CACHE/chromium-pkg" && node -e "require('@sparticuz/chromium').default.executablePath().then(p=>console.log(p))")
    cp "$P" "$CACHE/chromium" && chmod +x "$CACHE/chromium"
    echo "REMOTION_CHROME=$CACHE/chromium" > .remotion-chrome
    echo "Remotion's browser download is blocked; using $CACHE/chromium (export REMOTION_CHROME=$CACHE/chromium)"
  fi
fi
echo "project ready in $DEST"
