# Checking the film

Run all of these; each caught real problems in earlier films.

| When | Command | Catches |
|---|---|---|
| Script | `joke_check.py script.json` | Same joke type overused or back to back, repeated reveal sentences |
| Script, drawings | `glyph_check.py script.json draw_assets.py` | Characters the font draws as boxes |
| After TTS | `check_av.py lines --script script.json --voice voice/` | Mispronounced or garbled lines (ASR similarity < 0.6) |
| Before render | `build_shots.py` (runs automatically) | Key items under subtitles, off-screen, covered; hints cut off |
| After render | `check_av.py video --script script.json --project film/ --video film/out/video.mp4` | Speech onset vs plan per line (aim ≤ 0.12 s), garbled audio in the mix, loudness (aim −14 to −16 LUFS) |
| After render | `contact_sheet.py film/out/video.mp4 sheets/` then look at every sheet | Everything the checker can't judge |

## Reading ASR flags

The recogniser (paraformer-zh-small) mishears onomatopoeia (嗡嗡嗡, 啪啪) and homophones; those flags are fine.
Regenerate only when the transcript is clearly a different word, then listen to that file.

`check_av.py lines` prints what it heard for every line. Read the punchline words yourself: a short line can pass with
its one important word wrong.

## What to look for on the contact sheets

One frame per second is enough for minutes-long films; for 15–30 s use `--fps 2`. The thumbnails are small, so also open a
few full-size frames (`ffmpeg -ss 7.5 -i video.mp4 -frames:v 1 f.png`), above all at the punchlines.


- The joke's object is visible and big when the punchline lands.
- No empty frames (a phone with a blank screen, a board with nothing on it).
- Nothing important cut by the frame edge after a punch-in; labels fully inside.
- Props or extra characters not covering the item (e.g. mosquitoes flying over a card).
- No shot held so long it looks frozen; every ~3 s something changes (cut, punch, pop, pose).

Fix, rebuild shots, re-render, re-check. A 3-minute film took about 6–8 minutes to render on 4 CPUs.

## Measured results to compare against

- Two 3-minute films with Kokoro: 99 and 83 lines, worst onset 0.09 s and 0.08 s.
- A 3-minute film with Gemini: 88 lines, worst 0.11 s after the RMS trim (0.27 s before it).
- Bundled 15 s example (Kokoro): 8 lines, worst 0.05 s, 0 framing issues.
