# film.json

Contents: [film](#film) · [shots](#shots) · [cues](#cues) · [layers](#layers) · [looks and music](#looks-and-music) · [drawing your own layer](#drawing-your-own-layer)

The picture is 1080 wide and 1920 high; `x`, `y` are the centre of a layer. Times are **beats** (0.4 s at 150 bpm).
Unknown names stop with a message that says which shot and what is allowed; fields nobody reads are listed as a note.

## Film

```json
{
  "title": "早睡購物台",
  "bpm": 150,
  "seed": 7,
  "ticker": {"tag": "本台提醒", "items": ["早睡不用排隊", "晚安不加價"], "from": "show", "to": "cat"},
  "voices": {"BOSS": {"sid": 60, "speed": 1.1, "f0": 120, "range": 1.0}},
  "shots": []
}
```

- `bpm`: 100, 120, 150 or 180. `seed`: another number composes another tune (by default it comes from the title).
- `ticker`: runs from shot `from` to shot `to`, normally everything between the opening and the ending. Three to six short items; a good place for quiet jokes and conditions.
- `voices`: ready-made ones are `M F LOW KID GUEST FINE`. A new one needs a Kokoro speaker (`sid` 0–102; 3–57 female, 58–102 male), `speed`, target pitch `f0` in Hz, melody width `range`, and optionally `formant` (above 1 = smaller body).

## Shots

```json
{"id": "price", "look": "red", "music": "build",
 "then": [{"at": "L2.2", "look": "orange"}],
 "lines": [{"v": "M", "say": "原價，熬夜三天！"}, {"v": "M", "say": "現在，只要放下手機！"}],
 "beats": 13, "layers": []}
```

| Field | Meaning |
|---|---|
| `lines` | spoken in order. `v` voice, `say` text, `tts` other spelling for the voice, `at` start beat (default: right after the line before; moved back if that line is still speaking), `gap` beats after it, `gain`, `voice` overrides such as `{"speed": 1.0}` |
| `beats` | minimum length. The shot is always long enough for its lines |
| `look`, `then` | background, and changes of background at a cue |
| `music` | see below |
| `cut_out: "static"` | ends with a channel change that hides the last beat: leave about 2 beats after the last word (`beats`) |
| `off: "end-1.6"` | the television is switched off at this cue. Only for the last shot |
| `cut: "none"` | no flash at the start |
| `floor` | y of the floor line, default 1330; 0 removes it |
| `bokeh: true` | drifting lights |
| `sfx` | extra sounds: `[{"at": 3, "name": "cash"}]`. whoosh boom ding sparkle pop click tick static buzzer crowd cash slide steps clunk printer. Layers already bring their own; `"sound": false` on a layer silences it |

## Cues

`at`, `out`, `strike` and `off` take a number (beats from the start of the shot) or words:

`"L1"` first line starts · `"L1.2"` its second phrase (phrases are split at punctuation, and at spaces between Chinese characters) · `"L2-0.5"` half a beat earlier · `"end-1"` one beat before the cut

`make.py plan` prints the beat of every phrase.

## Layers

Later layers are drawn on top. All take `t`, `at`, `out`, `x`, `y`, and most take `rot` (degrees).

| `t` | Fields (defaults) | Notes |
|---|---|---|
| `headline` | `text`, `style` (gold), `w` (980), `font` han / round, `spin`, `from` (4.2), `ring`, `hit` | Bevelled 3D words; lands exactly on `at`. 2–5 characters. `spin` for single characters in a title. `font: "round"` for Latin and digits (`"NT$160"`) |
| `text` | `text`, `size` (110), `color`, `align`, `strike`, `count`, `font` sans serif, `stroke`, `enter: "slam"` | Flat outlined caption, `\n` breaks lines. `strike`: crossed out at that cue. `count: [0, 7301, 4]` runs a number in 4 beats where the text says `{n}` |
| `ribbon` | `text`, `color` red yellow blue green purple, `side`, `w` | Whips in from the side. `w: 1080` for full width |
| `strip` | `text`, `color` dark light red, `size` (50) | Conditions and notes. y 1385–1405 sits just above the ticker, so let characters stand with their feet at 1330 or higher |
| `bubble` | `text`, `tail` left right, `up`, `size` (66) | Speech. `tail` is the side of the bubble the tail hangs from, so a bubble on the right of a head takes `left` |
| `seal` | `text`, `sub`, `size` (360), `color` red purple blue green, `count` | Rotating price star |
| `card` | `kind` table receipt screen page, `title`, `rows`, `note`, `mark`, `step` (0.5), `w` (940), `size` (62) | `rows`: `["left", "right"]` or `"one text"`, appearing one by one. `mark: 3` highlights row 3 |
| `prop` | `name`, `args`, `w` (720), `enter`, `exit`, `move`, `talk`, `play` … | See `props.md` |
| `confetti` | `n` (100), `y` (1250) | With applause |
| `cross`, `circle` | `size`; `w`, `h` | Big red X; hand-drawn ring around a mistake |
| `particles` | `kind` hearts notes sweat steam zzz bang | Small emotions near a character |
| `streaks`, `ring`, `flare` | `color`, `size` | Speed lines, shock wave, lens flare |
| `custom` | `name` | Your own function |

Headline styles: gold red chrome blue green pink mint cream orange. Contrast matters more than matching: gold or red on green and
purple, chrome or gold on blue and night, red or blue on yellow, mint or cream on red.

`make.py check` warns when words are covered. Add `"ok": true` to a layer when the overlap is on purpose.

## Looks and music

`look`: green red gold orange blue sky purple pink teal cream gray night, plus **mono** (black-and-white studio with a
spotlight, serif captions), **title** (dark room with a glowing floor grid, for the title before it explodes into colour) and
**curtain** (red stage curtain, for a reveal). An object overrides single values: `{"a": "#1b998b", "b": "#147a6f", "floor": ["#0f5a52", "#062b27"]}`.

| `music` | Sounds like | Use for |
|---|---|---|
| `groove` | full band | most shots |
| `lead` | band and melody | the product, the good news |
| `break` | drums and bass | lists, question and answer |
| `build` | snare roll, explodes on the shot's first headline | reveals, prices |
| `tension` | plucked bass, off-beat hats | a doubt |
| `lounge` | waiting-room | testimonials, boasting, waiting |
| `stop` | silence and one hit | the turn |
| `hum` | mains hum | black-and-white opening (default for `mono`) |
| `final` | melody and three closing chords | last shot |

## Drawing your own layer

`my-film/shots.py`, called with `{"t": "custom", "name": "treadmill", "at": 0}`:

```python
import skia
from tvshop.paint import fill, pen, group, outlined, ramp

def treadmill(c, u, t, f, y, shot, p):
    """c canvas · u frames since `at` · t frames since the shot began · y this layer's fields · p painter (p.type measures words)"""
    c.drawRoundRect(skia.Rect.MakeXYWH(60, 1330, 620, 90), 45, 45, fill("#2a3444"))
    for i in range(9):
        c.drawCircle(100 + (i * 70 - u * 12) % 560, 1375, 14, fill("yellow"))
    with group(c, 370, 600, rot=-4, scale=ramp(u, 0, 7, 0, 1)):
        outlined(p.type, c, "跑測試", 0, 0, 120)
```

Any extra field you put on the layer arrives in `y`, so one function can serve several shots. Also in `tvshop.paint`:
`linear` and `radial` (gradient paints for `fill(…)`), `star`, `shadow`, `col(colour, alpha)`, and `rnd("rain", i)`, a random number
0–1 that is the same in every frame, which rain, crowds and stars need so they do not flicker.
