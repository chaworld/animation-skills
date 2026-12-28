# film.json

Contents: [Film](#film) · [Time](#time) · [Space](#space) · [Scene](#scene) · [Lines and captions](#lines-and-captions) · [Labels and bubbles](#labels-and-bubbles)
· [Camera](#camera) · [Music and sounds](#music-and-sounds) · Figures and props are in `actors-and-props.md`.

A misspelt field, pose, colour or prop is reported with the scene it is in. `note` and any key starting with `_` are ignored: use `note` for comments.

## Film

```json
{"title": "指針為什麼往右轉", "brand": "小事", "seed": 7, "cast": {}, "voices": {}, "scenes": []}
```

- `brand`: name of the channel, top left with its first character in a small square. Leave it out for none.
- `seed` changes chords and tune. Without it they come from the title.
- `cast`: every character once, under a short name (`actors-and-props.md`).
- `narrator`: who tells the story, `"NARRATOR"` if you say nothing. Ready voices: `NARRATOR` (unhurried man, sid 58, speed 1.05), `WOMAN` (11, 1.12), `MAN` (60, 1.05), `SMALL` (little creature), `KID`, `DEEP`.
- `voices` changes one of them or adds your own: `{"NARRATOR": {"speed": 1.15}, "TEACHER": {"sid": 11, "speed": 1.0}}`. `sid` is a Kokoro v1.1-zh speaker: 3–57 women, 58–102 men. `f0` (Hz), `range` and `formant` reshape a voice for a character; leave them out for a narrator.

## Time

Everything is in **seconds**. A cue (`at`, `out`) is one of:

| Cue | Moment |
|---|---|
| `1.5` | 1.5 s after the scene starts |
| `"L2"` · `"L2.end"` | the scene's second line starts · ends |
| `"L1.3"` | its third phrase starts. Phrases are cut at the punctuation of `say`, not at the `|` of `sub`; `plan` prints each with its number and second |
| `"L1:影子"` | the moment 影子 is spoken in it. The most useful one: the picture changes on the word |
| `"end"` | the scene ends |

All take `+0.3` or `-0.3`. `for` is how long a change takes (0.4 s if you leave it out). Start an action slightly before its word (`"L1:影子-0.2"`): the eye needs a moment longer than the ear.
The next scene slides in during the last 0.14 s and the first 0.4 s of a scene, so nothing important belongs there.

## Space

`x` 0 is the middle, `up` is height above the floor. At zoom 1 the picture goes from x −540 to 540. The headline ends at about `up` 860 and the caption begins at about `up` −50,
so **everything happens between `up` 0 and 860**. A creature is 270 tall plus its sprout, a person 540. Two figures stand well at −290 and 290 with an object between and above them.
The part below the caption stays empty on purpose: phone apps put their buttons and the description there.

## Scene

| Field | Meaning |
|---|---|
| `id` | short name used in all messages |
| `chapter` | name of a new chapter, top right; the progress bar gets one piece for each. Give it only to the first scene of a chapter. 30–60 s: 3–4 chapters, 3 min: 8–9 |
| `title` | headline, one or two rows: `["第一行", "第二行"]` or `"第一行|第二行"`. The second row gets the marker stroke. Without it the last headline stays |
| `night` | `true` for the dark picture |
| `source` | one or two small rows at the lower left: where a fact comes from, or "示意圖", "舉例". `source_at`: a cue, if it belongs only to a later sentence (0.5 s) |
| `music` | see below |
| `head`, `tail` | seconds before the first and after the last line (0.35, 0.45). Raise `tail` to 0.8–1.5 where something needs to sink in |
| `in` | how the scene arrives: `auto` (sideways like the next sheet; a torn edge when day and night change), `slide`, `tear`, `cut` |
| `closing` | last card, night scenes only: `{"text": "留言告訴我", "small": ["第二行", "第三行"], "at": "L1.end+0.4"}`. Give the scene `tail` 2–3. It covers `up` 550–800, so clear that space |
| `lines`, `figures`, `props`, `labels`, `bubbles`, `camera`, `sfx` | lists, below |

## Lines and captions

```json
{"say": "還沒有時鐘以前，人們在地上立一根棍子，看它的影子指到哪裡。",
 "sub": "還沒有時鐘以前，|人們在地上立[一根棍子]，|看它的[影子]指到哪裡。"}
```

- `say` is spoken. The caption shows one phrase at a time, exactly while it is spoken.
- `sub` is the same sentence for the eye: `|` cuts it into phrases, `[…]` marks the key word. Without `sub` the cuts are at the punctuation. Phrases of 5–13 characters read best; above 15 they shrink or take two rows. `"sub": false` shows none.
- `who`: a cast name when a character speaks (its mouth moves, others look at it). Without it the narrator speaks, which is normal here.
- `gap`: seconds of silence before the line (0.30). `at`: a fixed second in the scene instead.
- `tts`: spelling for the voice when it reads something wrong, such as English names. `voice`, `gain`: another voice or loudness for one line.

## Labels and bubbles

```json
"labels":  [{"text": "影子", "x": -390, "up": 330, "to": [-105, 600], "at": "L1:影子", "fill": "amber"}]
"bubbles": [{"who": "it", "text": "你好，|我是新來的！", "at": "L1.2", "out": "L1.3"}]
```

- A label is a small sign, `to` is the point its line runs to. `size` 46. At most two on the picture at once.
- A bubble sits above the head of a figure in the scene and is not spoken. `|` starts a new row, `x` moves it sideways, `x` and `up` together put it somewhere else.
- Both take `at` and `out`.

## Camera

```json
"camera": [{"zoom": 1.0}, {"at": "L1.2", "zoom": 1.6, "x": 200, "up": 200, "for": 1.2}]
```

`x`, `up` is the point that moves to the middle of the floor line; the picture grows from there. Every shot creeps closer by itself. Labels and bubbles follow the camera, headline and caption do not.

## Music and sounds

`music` per scene: `calm` (piano, bass, light pizzicato; the default by day) · `night` (half as many notes, warm pad, celesta; the default at night) · `curious` (clarinet and plucked strings) · `worry` (minor, clarinet holds a note)
· `quiet` (almost nothing) · `full` (strings and harp, for the moment it works; once or twice) · `none`. The bars run on through the cuts, only the arrangement changes.

Writing, ticks, stamps, bells, footsteps, labels and page turns get their sounds by themselves (`"sound": false` on a prop silences it). Extra ones:
`"sfx": [{"name": "birds", "at": 0.4, "x": 400, "gain": 0.12}]` with `whoosh sheet rustle thud pop bell tick step scratch slide fall birds crickets buzz`.
