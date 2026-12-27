# Setup

Needs **Python 3.13** (the 3D package `bpy` 5.3 is built for exactly that version), **ffmpeg**, about 2 GB of disk
(1.4 GB for the Python packages, mostly Blender) and an internet connection for the first run. No API key and no account.

`S` is the folder of this skill (the one with SKILL.md in it).

```bash
# in a folder of your own, not inside the skill
python3.13 -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r $S/scripts/requirements.txt
python $S/scripts/make.py setup                            # voice and speech models, about 230 MB, once
```

| System | ffmpeg | Better music (optional) |
|---|---|---|
| Debian / Ubuntu | `sudo apt-get install ffmpeg` | `sudo apt-get install fluidsynth fluid-soundfont-gm` |
| macOS | `brew install ffmpeg` | `brew install fluid-synth`, and a General MIDI `.sf2` file named in `TVSHOP_SOUNDFONT` |
| Windows | `winget install ffmpeg` | FluidSynth on the PATH, and `TVSHOP_SOUNDFONT` |

`make.py doctor` says what is missing. The only required system program is ffmpeg.

- **No Python 3.13?** `uv venv --python 3.13` or `conda create -n tvshop python=3.13` gets one without touching the system.
- **`bpy` has no Intel Mac build.** Everything except the 3D step works there; render on another machine.
- **`pyworld` fails to build** (no C++ compiler): remove that line and install the rest. Voices keep Kokoro's own pitch and sound calmer.
- **No FluidSynth:** a built-in synthesiser plays the same score, with a thinner sound.
- **Tested on** Ubuntu 24.04 with Python 3.13. macOS and Windows have the packages but have not been tested.

| Variable | Use |
|---|---|
| `ANIMATION_SKILLS_CACHE` | where models are kept, default `~/.cache/animation-skills` |
| `TVSHOP_SOUNDFONT` | path of a General MIDI `.sf2` |
| `TVSHOP_SAMPLES`, `TVSHOP_SCALE` | 3D quality, default 5 and 0.88; try 16 and 1.0 for a final version (about three times slower) |

What the first run downloads: Kokoro v1.1-zh and a Paraformer recogniser from `github.com/k2-fsa/sherpa-onnx` releases, and
for every film just the glyphs it uses from Google Fonts. In a sandbox, allow `github.com`, `*.githubusercontent.com`,
`fonts.googleapis.com`, `fonts.gstatic.com` and `pypi.org`, `files.pythonhosted.org`.
