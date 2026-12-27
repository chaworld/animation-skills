# Visual style

Target: the "cheap on purpose" doodle explainer seen in comedy short-video channels, vertical 9:16.
It is a technique, not anyone's characters: draw your own people and props, never copy those of an existing channel.

## Look

- Logical stage 360×640, rendered ×3 to 1080×1920 with `imageRendering: pixelated`: lines stay jagged when the camera punches in.
- Thick black outlines (3 px logical) with slight wobble (`jit` in doodle_lib), flat fills, no gradients, no shadows.
- Small palette: yellow shirt for the narrator, blue for objects and diagrams, red for hints, stamps and numbers, greys for furniture.
- Backgrounds: plain off-white, a floor line, or blue grid paper for "blueprints" and plans.
- One narrator character (bowl hair, yellow shirt, staff badge) reused everywhere; other people get different hair and shirt colours.
- Faces carry the comedy: dot eyes and a flat mouth while chaos happens around them (deadpan). Change the face only on a reaction.
- Motion is limited: 2–3 frame boiling loops, pose swaps, pop-ins, camera moves. No tweened limbs.
- Leftover "edit app" bits are a gag of the style: a dashed selection box around an object, a stamp slightly rotated.

## On-screen text

- Subtitles: white words with a black outline, made by `timeline.py`, at y 533–586 (logical), with no band behind them. Keep everything important above y 520 and the area behind the words plain (a floor, a table), not a crowd.
- Hints (`hint()` in doodle_lib): short red or blue handwriting with an arrow or a circle pointing at the item.
  At most one or two words per hint, and never repeating the subtitle word for word: hints add the deadpan aside (「（全部都是我）」, 「家裡拿的」).
- Chapter cards (`card()`): a paper note with a big title and a small subtitle, e.g. 「發明 No.1 / 自動翻頁課本」.
- Stamps (`stamp()`): 成立 / 失敗 / 下架 / 結案, slightly rotated, popping in on the verdict line.
- Big numbers (`text(..., 64, RED)`) for 精確數字 jokes: the number alone, centred over the item.

## Composition

- One idea per shot. The key item sits at screen y ≈ 280 (use `F(..., sy=280)`).
- The punchline's object must be visible and large at the moment the word is said.
- Characters must never cover the key item; draw them first or move them aside.
- Labels and hints fully inside the frame after the camera move.

## Font

`setup_env.sh` downloads Noto Sans TC (SIL Open Font License); set `DOODLE_FONT` to use another. No font has every
symbol (✗ is missing here); run
`scripts/glyph_check.py` on all strings you draw, or avoid those symbols. Any CJK .ttf/.ttc works.
