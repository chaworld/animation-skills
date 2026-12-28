# Setup

Needs **Python 3.10 to 3.13**, 8 GB of free memory for the small model (12 GB for the large one) and about 10 GB of disk. No account, no key, no graphics card. `ffmpeg` only for `--speed`.

Use an environment of its own; the model's package pins its own versions.

```bash
python3 -m venv .venv-voice && source .venv-voice/bin/activate     # Windows: .venv-voice\Scripts\activate
pip install -r $S/scripts/requirements.txt
python $S/scripts/say.py setup            # small model and recogniser, 2.6 GB
python $S/scripts/say.py setup 1.7b       # only if wanted: 4.6 GB
```

- **Linux without a graphics card:** pip fetches several GB of graphics libraries that are never used. This line first avoids them: `pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu`
- **Downloads** come from `huggingface.co` (also `*.hf.co`, `*.xethub.hf.co`), `github.com` and PyPI. After that everything works offline. An interrupted `setup` continues where it stopped.
- **Where models live:** `~/.cache/animation-skills`, or the folder named in `ANIMATION_SKILLS_CACHE`, shared with the other skills of this plugin.
- **Out of memory:** `--batch 2`.
- **Speed:** processors with AMX (many servers since 2023) are used in a mode that needs less than half the time. A graphics card is used if torch finds one.
- **Tested on** Ubuntu 24.04, Python 3.13, processor only. Graphics cards, macOS and Windows have not been tested.

`say.py text` also takes a JSON list. Only `id` and `text` are needed:

```json
[{"id": "a1", "text": "GPU 沒有壞", "tts": "G P U 沒有壞", "voice": "Uncle_Fu", "style": "慢一点，像在想事情"}]
```

Beside the WAV files (48 kHz, mono, equally loud) lies `times.json`: length, score and what the recogniser heard, for every line. The hidden folder `.takes` keeps the readings before their speed was changed.
