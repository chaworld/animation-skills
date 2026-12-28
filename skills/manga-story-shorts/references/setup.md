# Setup

`S` is the folder of this skill (the one with SKILL.md in it).

```bash
# in a folder of your own, not inside the skill
python3.13 -m venv .venv && source .venv/bin/activate      # Windows: py -3.13 -m venv .venv, then .venv\Scripts\activate
pip install -r $S/scripts/requirements-draw.txt            # everything: cutting and drawing, about 2 GB on disk
python $S/scripts/make.py doctor
```

Only cutting clips from a video model? Any Python from 3.10 on and `requirements.txt` are enough (about 200 MB).

| System | ffmpeg | Better music (optional) |
|---|---|---|
| Debian / Ubuntu | `sudo apt-get install ffmpeg` | `sudo apt-get install fluidsynth fluid-soundfont-gm` |
| macOS | `brew install ffmpeg` | `brew install fluid-synth`, and a General MIDI `.sf2` file named in `MANGA_SOUNDFONT` |
| Windows | `winget install ffmpeg` | FluidSynth on the PATH, and `MANGA_SOUNDFONT` |

- **Why 3.13:** the 3D package `bpy` 5.3 is built for exactly that Python. There is no build for Intel Macs; cut there, draw elsewhere.
- **Linux without a screen** may miss a few system libraries for `bpy`: `sudo apt-get install libxrender1 libxi6 libxkbcommon0 libsm6 libgl1`.
- **No graphics card needed.** Drawing takes about 4–7 seconds per frame and processor core; 15 seconds of film take 10 to 25 minutes on 4 cores. Finished frames survive an interruption.
- **Internet** is needed once per film for the letters it uses (`fonts.googleapis.com`, `fonts.gstatic.com`).
- **Tested on** Ubuntu 24.04 with Python 3.13. macOS and Windows have the packages but have not been tested with this version.

| Variable | Use |
|---|---|
| `MANGA_JOBS` | how many drawing processes run side by side; each needs about 1 GB of memory. Default: all cores |
| `MANGA_SOUNDFONT` | path of a General MIDI `.sf2` |
| `ANIMATION_SKILLS_CACHE` | where models and compiled code are kept, default `~/.cache/animation-skills` |
