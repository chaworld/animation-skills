# Setup

Needs **Python 3.10 or newer**, **ffmpeg**, about 800 MB of disk for the Python packages and models, and an internet
connection for the first run. No API key, no account, no browser, no graphics card.

`S` is the folder of this skill (the one with SKILL.md in it).

```bash
# in a folder of your own, not inside the skill
python3 -m venv .venv && source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -r $S/scripts/requirements.txt
python $S/scripts/make.py setup                            # voice and speech models, about 230 MB, once
```

| System | ffmpeg | Better music (optional) |
|---|---|---|
| Debian / Ubuntu | `sudo apt-get install ffmpeg` | `sudo apt-get install fluidsynth fluid-soundfont-gm` |
| macOS | `brew install ffmpeg` | `brew install fluid-synth`, and a General MIDI `.sf2` file named in `GLOW_SOUNDFONT` |
| Windows | `winget install ffmpeg` | FluidSynth on the PATH, and `GLOW_SOUNDFONT` |

`make.py doctor` says what is missing. The only required system program is ffmpeg.

- **`pyworld` fails to build** (no C++ compiler): remove that line and install the rest. All characters then keep Kokoro's
  own pitch; choose speakers that differ (`voices` in `film-json.md`).
- **No FluidSynth:** a built-in synthesiser plays the same score, with a thinner sound.
- **Tested on** Ubuntu 24.04 with Python 3.13. macOS and Windows have the packages but have not been tested.

| Variable | Use |
|---|---|
| `ANIMATION_SKILLS_CACHE` | where models are kept, default `~/.cache/animation-skills` (shared with the retro-tv-shopping skill) |
| `GLOW_SOUNDFONT` | path of a General MIDI `.sf2` |
| `GLOW_CRF` | picture quality, default 20; lower is better and bigger |

What the first run downloads: Kokoro v1.1-zh and a Paraformer recogniser from `github.com/k2-fsa/sherpa-onnx` releases, and
for every film just the glyphs it uses from Google Fonts. In a sandbox, allow `github.com`, `*.githubusercontent.com`,
`fonts.googleapis.com`, `fonts.gstatic.com` and `pypi.org`, `files.pythonhosted.org`.
