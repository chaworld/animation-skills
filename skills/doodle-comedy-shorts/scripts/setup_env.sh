#!/usr/bin/env bash
# One-time setup: Python packages, the free local voice + speech recogniser, and a Traditional Chinese font.
# Tip: run it inside a virtual environment (python3 -m venv .venv && . .venv/bin/activate).
set -euo pipefail
CACHE="${ANIMATION_SKILLS_CACHE:-$HOME/.cache/animation-skills}"; mkdir -p "$CACHE"
PY="${PYTHON:-python3}"
for t in curl tar node npm ffmpeg; do command -v "$t" >/dev/null || echo "MISSING: $t (see references/environment.md)"; done
"$PY" -m pip install -q sherpa-onnx opencc-python-reimplemented soundfile numpy pillow requests fonttools

model() {  # folder name, release tag
  [ -f "$CACHE/$1/tokens.txt" ] && return
  echo "downloading $1 ..."
  curl -fsSL -o "$CACHE/$1.tar.bz2" "https://github.com/k2-fsa/sherpa-onnx/releases/download/$2/$1.tar.bz2"
  tar -C "$CACHE" -xjf "$CACHE/$1.tar.bz2" && rm "$CACHE/$1.tar.bz2"
}
model kokoro-int8-multi-lang-v1_1 tts-models
model sherpa-onnx-paraformer-zh-small-2024-03-09 asr-models

FONT="$CACHE/NotoSansTC-Medium.ttf"      # SIL Open Font License, from Google Fonts
if [ ! -f "$FONT" ]; then
  URL=$(curl -fsSL -A curl/8 "https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@500" | grep -o 'https://[^)]*\.ttf' | head -1 || true)
  if [ -n "$URL" ] && curl -fsSL -o "$FONT.part" "$URL"; then mv "$FONT.part" "$FONT"
  else echo "WARNING: font download failed; a system Chinese font is used if there is one, or set DOODLE_FONT"; fi
fi
echo "models and font in $CACHE"
