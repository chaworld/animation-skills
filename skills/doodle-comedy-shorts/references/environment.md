# Environment and setup

```bash
bash scripts/setup_env.sh            # pip deps + Kokoro TTS + paraformer ASR + a Chinese font (once)
bash scripts/new_project.sh film/    # Remotion 4 project from assets/remotion-template, npm install, Chromium
```

Environment variables (all optional):

| Variable | Default | |
|---|---|---|
| `ANIMATION_SKILLS_CACHE` | `~/.cache/animation-skills` | where setup puts models and the font (shared with the other skill of this repo) |
| `KOKORO_DIR` | `<cache>/kokoro-int8-multi-lang-v1_1` | local TTS model |
| `ASR_DIR` | `<cache>/sherpa-onnx-paraformer-zh-small-2024-03-09` | local ASR model |
| `DOODLE_FONT` | `<cache>/NotoSansTC-Medium.ttf`, else a Chinese font of the system | font for drawings and subtitles |
| `DOODLE_SCRIPTS` | | path to this skill's `scripts/`, for a copied draw script to import `doodle_lib` |
| `REMOTION_CHROME` | | Chromium binary for rendering (new_project.sh writes `.remotion-chrome` with it) |
| `GEMINI_API_KEY` / `DOODLE_ENV_FILE` | | see tts.md |

Tools needed: Python 3.10+, Node 20.19+ / 22.13+ / 24+, ffmpeg, curl, tar. About 1.5 GB free disk, most of it
`node_modules`, the browser and the voice model.

The two setup scripts are bash: macOS, Linux and WSL run them as they are; on Windows use WSL. Everything was
tested on Linux only. On a Python that refuses global installs ("externally-managed-environment"), make a virtual
environment first: `python3 -m venv .venv && . .venv/bin/activate`. A fresh Linux may lack libraries Chromium
needs; Remotion's page "Linux dependencies" lists them.

## Sandboxes with blocked hosts

Seen in a cloud sandbox and solved:

- `remotion.media` blocked (Remotion's browser download): `new_project.sh` falls back to `@sparticuz/chromium`
  from the npm registry and points Remotion at it. `setChromiumOpenGlRenderer("swangle")` is set in the config.
- Microsoft edge-tts blocked: use Kokoro (GitHub release) or Gemini.
- Model downloads come from GitHub releases (`k2-fsa/sherpa-onnx`).

## Remotion

**Licence:** Remotion is not covered by this repo's licence. It is free for individuals, non-profits and companies of up
to three people; larger companies need a company licence (remotion.dev/license). Tell the user if that may be them.

The template is a generic renderer: `src/timeline.json` (from `timeline.py`) + `src/shots.json` (from
`build_shots.py`) + PNGs in `public/img` + WAVs in `public/voice`. You normally don't edit TSX. For Remotion
questions (fonts, rendering flags, captions, Studio preview), the `remotion-best-practices` and
`remotion-render` skills help if installed.

```bash
cd film && npx remotion render Doodle out/video.mp4      # or: npm run render
npx remotion studio                                       # preview, if a display/browser is available
```
