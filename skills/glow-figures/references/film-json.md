# film.json

Contents: [Film](#film) · [Time](#time) · [Space](#space) · [Scene](#scene) · [Lines](#lines) · [Camera and light](#camera-and-light) · [Sounds](#sounds)
· Figures and props are in `acting-and-props.md`.

A misspelt field, pose or prop is reported with the scene it is in. Any key starting with `_`, and `note`, is ignored: use `note` for comments.

## Film

```json
{"title": "手機呢？", "bpm": 100, "seed": 7, "narrator": "NARRATOR", "cast": {}, "voices": {}, "scenes": []}
```

- `bpm` 90–115. Scenes are rounded up to whole beats, so cuts land on the music; `plan` prints how long each scene goes on after its last word. More than a second needs something to happen in it.
- `seed` changes the tune. Leave it out and it comes from the title.
- `cast`: every figure once, under a short name used everywhere else. `{"P": {"kind": "person", "hair": "bob", "glasses": true, "dress": true, "voice": "WOMAN"}, "B": {"kind": "blob", "shape": "egg", "top": "leaf", "label": "AI", "voice": "SMALL"}}`.
  Also `lum` (own brightness: person 0.42, blob 1.0) and `scale` (a child is a person with 0.75). `mouth`: persons have one, blobs only with `"mouth": true` (they bob while speaking instead). Looks: `gallery.jpg`.
- `voices`: ready are `NARRATOR` (calm man), `WOMAN`, `MAN`, `SMALL` (little creature), `KID`, `DEEP`. Your own:
  `{"BOSS": {"sid": 60, "speed": 1.0, "f0": 110, "range": 1.2, "formant": 0.95}}`. `sid` is a Kokoro v1.1-zh speaker: 3–57 women, 58–102 men.
  `f0` moves the pitch (Hz), `range` makes it livelier (1.3) or flatter (0.8), `formant` above 1 makes the body smaller. Without `f0` the voice stays natural, which is best for a narrator.

## Time

Everything is in **seconds**. A cue (`at`, `out`) is one of:

| Cue | Moment |
|---|---|
| `1.5` | 1.5 s after the scene starts |
| `"L2"` · `"L2.end"` | the scene's second line starts · ends |
| `"L2.3"` | its third phrase starts (phrases are split at punctuation) |
| `"L2:證據"` | the moment 證據 is spoken in it. The most useful one: things happen on the word |
| `"end"` | the scene ends |

All take `+0.3` or `-0.3`. A cue follows the voice when you reword or change speed. `for` is how long a change takes (0.4 s if you leave it out).
An action should start slightly before the word it belongs to (`"L2:箱子-0.15"`), because the eye needs a moment longer than the ear.

## Space

`x` 0 is the middle of the stage, `up` is height above the floor. The picture shows `1080 / zoom` units across, so at zoom 1.2 x goes from −450 to 450.
A blob is 256 wide and 340 tall plus its top, a person 210 wide and 420 tall. Two figures stand well at −180 and 180.
The floor is at screen y 1500. Something at `up` is on screen at `1500 − up × zoom`. Big words sit around screen y 440 (two rows: to 560),
so with zoom 1.2 keep hanging things below `up` ≈ 750 including their label (box centre at 560 with scale 0.8). `make.py check` tells you by how much something is too high.

## Scene

| Field | Meaning |
|---|---|
| `id` | short name used in all messages |
| `music` | see below |
| `head`, `tail` | seconds before the first and after the last line (0.35, 0.45). Raise `tail` to 0.8–1.5 after something that needs to sink in |
| `in` | `cut`, `whip` (the camera swings in from the scene before: same place, a moment later), `dark` (lights fade up) |
| `out` | `cut`, `iris` (the light closes on the figure named in `iris`; give `tail` 1.6), `dark` |
| `lines`, `figures`, `props`, `camera`, `light`, `alarm`, `notes`, `sfx` | lists, below |
| `text` | where the big words of this scene sit: `{"y": 440, "size": 104, "big": 150}` |
| `floor` | 0 removes the floor and its reflection |

`music`: `open` (one chord, then the groove sneaks in) · `pulse` (work is being done) · `sneak` (plucked, on tiptoe) · `tense` (low and close) ·
`low` (bad news falls three steps) · `quiet` (piano alone) · `warm` (it starts to work) · `lift` (everybody plays) · `end` (the tune once more, slowly) · `none` (only sounds and the air of the room; put a sound on everything that happens).
Change it nearly every scene; `quiet` or `none` before `lift` makes it land.

## Lines

```json
{"say": "出門前，手機不見了。", "show": "出門前|手機 [不見了]"}
{"who": "B", "say": "我幫你找。"}
{"who": "P", "say": "證據呢？", "show": "[證據呢？]", "hit": true}
```

- `who`: a cast name, or leave it out for the narrator. The figure's face moves with its voice, others look at it, and the ceiling light goes to it.
- Without `show`, a figure's line is a bubble and a narrator's line is big words. `show` gives the words to write: a space between word groups, `|` for a new row,
  `[accent colour]`. A row that is all accent is written bigger. Characters light up as they are spoken; words that are not spoken light up with their neighbour. `"show": false` writes nothing.
- A figure's line with `show` becomes big words; add `"bubble": true` to keep the bubble with the shorter text.
- `hit`: the words slam in with drums and the whole band. Once or twice in a film.
- `key: true` colours a bubble. `keep: true` leaves the words until the scene ends, so the next line goes underneath.
- `gap`: seconds of silence before it (0.25). `at`: a fixed second in the scene instead. `y`, `size`, `big`: this line only.
- `tts`: spelling for the voice when it reads something wrong. Phrases must be split the same way as in `say`.
- `voice`: another voice for one line, by name, or some values such as `{"speed": 0.9}`. `gain`: louder or softer (1.0).
- `from`: `[x, up]` where the bubble comes from when the speaker is not in the scene (a phone, a door).

`notes` are small extra words such as a time or a source: `{"text": "22:00", "at": 0.3, "out": "end", "y": 640, "size": 64, "lum": 0.9}`; `x` and `y` are screen pixels (540 is the middle), `"sound": false` leaves out the small pop.

## Camera and light

```json
"camera": [{"zoom": 1.5, "x": 0}, {"at": "L2", "zoom": 1.15, "x": 40, "for": 0.7}, {"at": "L2:掉", "shake": 14}]
"light":  [{"at": 1.0, "to": 0.3}, {"at": "L2", "on": "B"}]
"alarm":  [{"at": "L2:貼住", "to": 1}, {"at": "end-0.5", "to": 0}]
```

- The first camera entry without `at` is where the scene begins. `zoom` 1.0 the whole stage with three boxes · 1.2 two figures and an object · 1.5 one figure and words · 1.9 a face.
  `floor` moves the floor on screen (1500). Every shot creeps closer by itself, so a held shot is never frozen.
- `shake` 8–20 with something heavy.
- `light`: `to` is the brightness of the ceiling light (1), `on` a figure or an x to point it at. It follows the speaker if you say nothing.
- `alarm`: dark red glow and a siren, for the moment something turns out to be wrong. Two or three times in a film at most.

## Sounds

Steps, hops, landings, doors, ticks, crosses, switches, bubbles and cuts get their sounds by themselves (`"sound": false` on a prop silences it). Extra ones:
`"sfx": [{"name": "alarm", "at": "L2.end", "gain": 0.7}]` with `whoosh boom ding sparkle pop click tick buzzer slide steps torch paper creak alarm hum rise fall`.
