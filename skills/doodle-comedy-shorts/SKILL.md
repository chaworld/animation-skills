---
name: doodle-comedy-shorts
description: Write and produce funny vertical (9:16) doodle-animation short videos with Remotion — a deadpan narrator treats a tiny everyday problem like a company or government agency (e.g. a one-person "Anti-Sleep R&D Department" the night before an exam). Covers the comedy script with joke-type rotation, per-line narration (free local Kokoro, or paid Gemini TTS with the user's own key), a timeline driven by the real voice durations, hand-drawn pixel doodle assets in Python, Remotion assembly, and automatic checks for framing, subtitles, pronunciation and audio sync. Use this whenever the user asks for a 塗鴉動畫, 搞笑短片, 短影音, 動畫短片, doodle explainer, Reels/Shorts/TikTok-style animated skit, "make another one like the last film", or wants a Remotion animation with narration and subtitles, even if they don't say "doodle".
---

# Doodle comedy shorts

Produces a 1080×1920, 30 fps MP4 (15 s to ~3 min) plus a readable script, built from four files you write per
film: `script.json`, `draw_assets.py`, `shots.py`, and the project made from the bundled Remotion template.
Everything else is the scripts in `scripts/`.

Funny comes first. The animation can be patched after rendering; a script that repeats one kind of joke cannot.
Read `references/script-writing.md` before writing a single line.

## Workflow

```
script.json ──joke_check──► tts.py ──check_av lines──► timeline.py ──► draw_assets.py ──► build_shots.py (checker) ──► render ──► check_av video + contact sheets
```

`S` is this skill's folder. Work in a folder of the user's own, never inside the skill; `film/` below is in that folder.

1. **Set up once.** In the user's folder: `python3 -m venv .venv && . .venv/bin/activate`, then `bash $S/scripts/setup_env.sh`
   (Python packages, voice model, font; about 300 MB of downloads). Activate the venv again in every new shell.
   Each new film: `bash $S/scripts/new_project.sh film` (Remotion and a browser, about 500 MB on disk).
   Blocked downloads in a sandbox: see `references/environment.md`.
2. **Write the script** → `film/script.json`, following `references/script-writing.md`.
   For a first try, offer a 15-second sample (one setup + 3–4 punchlines) before the full 3 minutes.
   Tag every punchline with its joke type, then run `python $S/scripts/joke_check.py film/script.json` and rewrite until it passes.
   If the user has liked or disliked earlier films, check which joke types and reveal patterns they used and rotate away from the tired ones.
3. **Voice** → `python $S/scripts/tts.py --script film/script.json --out film/voice --engine kokoro` (free).
   `--engine auto` uses Gemini when it finds a key, which spends the user's money: get a yes first unless they already
   supplied a key for this. Never print or package the key. See `references/tts.md`.
   Another voice: put `line00.wav`, `line01.wav` ... into `film/voice` (your own recording, or the qwen-voice skill of this
   plugin: `say.py film film`), then run the same command with `--engine files`.
   Then `python $S/scripts/check_av.py lines --script film/script.json --voice film/voice`, read what it heard,
   and redo wrong lines with `--only` or by rewording.
4. **Timeline** → `python $S/scripts/timeline.py --script film/script.json --voice film/voice --project film`.
   Writes `src/timeline.json`, subtitle images and the audio at phone loudness. Every visual change hangs off these frames.
5. **Draw** → write `film/draw_assets.py` with `scripts/doodle_lib.py` (`person`, `hint`, `card`, `stamp`, `bubble`,
   `bar`, `clock`, `grid`, `poly`, `ell`, `text`…; read the library, it is short) and run
   `DOODLE_SCRIPTS=$S/scripts python film/draw_assets.py film/public/img`.
   Look at `references/visual-style.md` for the look and the safe zones. `assets/example/draw_assets.py` shows the pattern
   (its first lines find the library); draw this film's own things instead of reusing its pictures.
6. **Shots** → write `film/shots.py` (`references/shot-spec.md`), then
   `python $S/scripts/build_shots.py --project film --shots film/shots.py`. It refuses (exit 1) while key items sit
   under subtitles, off-screen or behind characters, or hints are cut off. Fix until 0 issues.
7. **Render** → `cd film && npx remotion render Doodle out/video.mp4 --log=error`.
8. **Check** → `python $S/scripts/check_av.py video --script film/script.json --project film --video film/out/video.mp4`
   (onset error per line, aim ≤ 0.12 s) and `python $S/scripts/contact_sheet.py film/out/video.mp4 film/sheets --fps 2`;
   actually look at every sheet and fix what you see (`references/qa.md`). Re-render after fixes.
9. **Deliver** the MP4, a Markdown script with times from `src/timeline.json`, and if wanted a zip of the project
   made with `-x '*.env' '*/.env' '*/node_modules/*'`. Tell the user how the voice was made (engine, cost if any) and the QA numbers.

## Worked example

`assets/example/` is a complete 15-second film (8 lines). To run it end to end with the free voice:

```bash
S=<this skill>; bash $S/scripts/new_project.sh film && cp $S/assets/example/* film/ && cd film
python $S/scripts/joke_check.py script.json
python $S/scripts/tts.py --script script.json --out voice --engine kokoro
python $S/scripts/timeline.py --script script.json --voice voice --project .
DOODLE_SCRIPTS=$S/scripts python3 draw_assets.py public/img
python $S/scripts/build_shots.py --project . --shots shots.py
npx remotion render Doodle out/video.mp4
```

## Things that went wrong before (so you don't repeat them)

- Placing pictures on a fixed beat and squeezing the voice in: sync drifts. Always build from real durations.
- The same reveal template three times (「隔天早上，布丁不見了」): viewers saw the pattern after the first and stopped laughing.
- Key props hidden under the subtitle band or behind the narrator; labels cut by the frame after a punch-in.
- Empty frames (a phone with a blank screen) and swarms of small props covering the card that carries the joke.
- Symbols the font lacks (✗ for example) rendered as boxes: run `glyph_check.py`.
- Gemini audio starting late inside the file: the RMS trim in `tts.py` handles it; keep it on.
