# Characters and objects

Open `gallery.jpg` first: it shows every shape, hair, pose, face and object with its name.

Contents: [Cast](#cast) · [Figures in a scene](#figures-in-a-scene) · [Recipes](#recipes) · [Acting](#acting) · [Props](#props) · [An object of your own](#an-object-of-your-own)

## Cast

```json
"cast": {
  "it":  {"kind": "creature", "shape": "egg", "top": "sprout", "color": "cream", "badge": "第 1 天", "voice": "SMALL"},
  "you": {"kind": "person", "hair": "fluffy", "shirt": "amber", "glasses": true}
}
```

- `creature` (270 tall): `shape` egg round drop box · `top` sprout antenna leaf bulb ears none · `color`, `feet` · `badge` a name tag on the belly · `grow` 0–1 size of the sprout, or how bright the bulb is.
- `person` (540 tall): `hair` fluffy short bob long bun cap none · `hair_color`, `shirt`, `trousers`, `shoes`, `skin`, `cap_color` · `glasses`, `freckles` · `badge`.
- Both: `scale` (a child is a person with 0.75), `voice`.
- Colours everywhere: `ink cream paper white amber gold orange red pink green moss blue deep navy grey wood brown sky dusk`, or `"#rrggbb"`. Muted colours fit the paper.

Two characters should differ in outline, not only in colour: one creature and one person is the simplest good pair.

## Figures in a scene

```json
{"who": "it", "x": 300, "pose": "stand", "look": [0, 590],
 "do": [{"at": "L1.2", "pose": "point-up"}, {"at": "L1:往右", "hop": 60, "eyes": "wide", "mouth": "o"}, {"at": "L1.end", "x": -100}]}
```

The first set of values is how the figure starts; each entry in `do` changes some of them, from wherever they are at that moment.

| Field | Values |
|---|---|
| `x`, `up` | position of the feet. Without `for`, walking takes as long as the distance needs |
| `pose` | `stand wave cheer point-left point-right point-up` · `hold` (right hand out) `offer` (both to the right) `carry` (overhead) `hug` · `think hips type write shrug` · `cover` (hands over the eyes) `ears` (over the ears). Or your own hands `[[left x, up], [right x, up]]`, measured from the feet; when `seated`, from the table top (a person's hand on the table is at 20, at the mouth at 230) |
| `write_on` | the `id` of a card, paper or book: while its `write` runs, the hand follows the words with a pencil |
| `eyes` · `mouth` | `dot wide happy sleep flat dizzy` · `smile big o flat sad wavy none` |
| `brow` | persons only: `flat up angry worried doubt` |
| `look` | `auto` (whoever speaks, otherwise the viewer), `front up down left right`, a cast name, or a place `[x, up]` |
| `hop`, `times` | height of a jump, how many |
| `nod`, `shake` | how many times |
| `surprise` | `true`: a jump, wide eyes, open mouth |
| `sweat` | drops flying off |
| `droop` | 0–1: sinks and looks down |
| `tired` | 0–1: rings under the eyes, persons only |
| `grow`, `flower` | 0–1: a creature's sprout grows, then blossoms. Good for "it has learned something" |
| `badge` | a new text turns the name tag over |
| `lean`, `scale` | degrees (negative = left), size |
| `hold` | a prop in the hand: `{"t": "pencil", "scale": 0.8}`; both hands with `carry`, `hug`, `type`. `x`, `up`, `rot` shift and turn it. `"nothing"` puts it away |
| `enter`, `at` · `exit`, `out` | `cut` · `pop` grows with a bounce (0.4 s) · `drop` falls from above and lands 0.3 s after its cue · `rise` a little from below while fading in (0.5 s) · `left`, `right` from that side (0.7 s) · `fade` (0.5 s). They leave within 0.35 s |
| `seated` | `true`: drawn from the waist up, `up` is the height of the table top. A seated person reaches 410 above it, a seated creature 240 |
| `front` | `true` draws it in front of the others |

## Recipes

- **At a desk or table:** `{"t": "desk", "x": 0, "front": true}` and the figure with `"seated": true, "up": 160`. Things on the desk stand at `up` = 160 + half their height: a laptop at scale 1 at 253, a lamp at 265, a mug at 225. Give them `"front": true` too.
- **Writing a note while it is spoken:** `{"t": "card", "id": "n", "x": 240, "up": 470, "scale": 1.4, "text": "日期要|寫年份", "write": 0, "do": [{"at": "L1.2", "write": 1, "for": 1.6}]}` and
  `{"who": "you", "x": -120, "write_on": "n", "look": [240, 470]}`. The card stands beside the figure, its near edge 80–100 away, at the height of the chest or face; the arm reaches about 350 units. Works seated too.
- **Taking something from the table:** the thing on the table with `"out": "L1.2", "exit": "cut"`; the figure's hand goes there first (own `pose`, `for` 0.3) and gets the same prop in `hold` at the same cue. Then a second `pose` brings it to the mouth or to somebody else.
- **Putting something away:** move the card with `"x"`, `"up"`, `"scale": 0.2` towards a folder, crate or shelf within 0.6 s, then `"out"`.
- **The same thing again and again:** three small figures side by side (`scale` 0.6) with the same pose, arriving one after the other on `L1`, `L1.2`, `L1.3`.
- **Right and wrong:** the object, then `check` or `cross` over its corner with `"draw": 0` and a `do` to 1 on the word.
- **A thought:** `{"t": "cloud", "content": {"t": "clock"}}` above the head; `"tail": -1` puts the small bubbles on the right.
- **Time passes:** `window` with `sun` or `moon`, `clock` with `hour`, `calendar` with `text`.
- **Too much of something:** `stack` with `count` rising from 1 to 9 while the figure looks up.

## Acting

- **Look, then move, then react.** Change `look` 0.2 s before the pose; it is the cheapest way to make a figure seem to think.
- **The one who listens** is as important as the one who acts. Give both something in every shot.
- **Calm, not frozen.** One small thing every 1–2 seconds. Big jumps only where the film turns.
- **Fill the height.** One figure at scale 1 leaves the upper half empty: give a single figure `scale` 1.2–1.4, or put the thing it thinks about above it (centre at `up` 550–650).
- **Hands do not cross the face.** Use the hand on the side of the object, or walk to the other side.
- **A figure may be the same as last shot but must know more**: a badge, a bigger sprout, a note in its hand.

## Props

```json
{"t": "card", "x": 0, "up": 560, "text": "日期要|寫年份", "write": 0, "enter": "pop", "do": [{"at": "L1", "write": 1, "for": 1.2}, {"at": "L1.3", "x": 300, "rot": 8}]}
```

All have `x up scale rot alpha at out enter exit front do sound`; `up` is the height of the **centre**. Things marked ↧ rest on the floor when you leave `up` out, the others need it.
`id` is a name for `write_on`. In `do`, numbers glide (`for`, `how`: smooth, out, in, spring), words and lists switch. `swing` lets it swing, `hop` makes it jump. `|` in a text starts a new row; writing shrinks until it fits.

| Prop | Size | Its own values |
|---|---|---|
| `desk` ↧ | 900 × 170 | `width`, `fill` |
| `lamp` ↧ · `mug` ↧ · `lock` ↧ | 150 × 210 · 130 × 130 · 110 × 140 | `on` 0–1, `fill` · `steam`, `fill` · `open` 0–1 |
| `laptop` ↧ · `phone` ↧ | 320 × 186 · 180 × 330 | `on`, `text`, `content` |
| `window` | 320 × 320 | `sky` (`sky`, `dusk`), `sun` 0–1 rises, `moon` 0–1 |
| `shelf` ↧ | 420 × 520 | `rows`, `fill` 0–1, `lit` 0–1 a few shine, `dim` |
| `door` ↧ | 330 × 700, label above | `open` 0–1, `label`, `light` |
| `paper` ↧ | 260 × 330 | `title`, `text` rows or `lines` of scribble, `write` 0–1, `picture` 1 an empty picture box, or `content` a prop as picture, `fill`, `lit` |
| `card` ↧ | 300 × 180 | `text`, `write` 0–1, `lines` of scribble below (none when there is text), `bar` colour of the edge, `fill`, `lit` |
| `book` ↧ | 340 × 420 | `title`, `text` up to five entries, `write` 0–1, `fill` |
| `stack` ↧ | 240 × 250 | `count` up to 10 |
| `folder` ↧ · `crate` ↧ | 400 × 300 · 320 × 270 | `open` 0–1, `label`, `content` shows when open |
| `sign` ↧ | 300 × 380 | `text`, `fill`, `on_a_stick` 0 |
| `calendar` · `clock` | 280 × 300 · 320 × 320 | `text`, `title` · `hour` (7.05 = 7:03), `numbers` 1, `face` |
| `bell` | 140 × 200 | `ring` 0–1, `lit` |
| `pencil` ↧ · `magnifier` · `dice` ↧ | 170 × 60 · 200 × 200 · 100 × 100 | `tip` 1 writes · — · `value` |
| `plant` ↧ | 230 × 290 | `grow` 0–1, `flower` 0–1 |
| `cloud` | 440 × 300 | `text`, `content`, `tail` 1, −1 or 0 |
| `scales` ↧ | 420 × 330 | `left`, `right` words, `tilt` −1 left heavier … 1 right heavier |
| `bars` ↧ | 460 × 360 | `values`, `labels`, `key` which one is coloured, `k` 0–1 grows. Only with numbers you can source |
| `arrow` | from (`x`, `up`) | `dx`, `dy` to the tip, `belly` bow (negative = the other way), `draw` 0–1, `dash` 1, `fill`, `width` |
| `check` · `cross` · `ring` | 120 × 100 · 110 × 110 · 260 × 140 | `draw` 0–1; ring also `width`, `height` |
| `stamp` | 240 × 120 | `text`, `fill`; it comes down at its `at` |
| `burst` · `shine` · `zzz` | — | short strokes when something happens (`r`) · warm light, put it first in the list (`r`, `a`) · sleep |

`content` puts any prop inside a laptop, phone, cloud, folder, crate or paper; it has its own `do`.

## An object of your own

Write `my-film/props.py`; it is loaded by itself. The example's sundial is one.

```python
from inkfilm.pen import COLORS, CREAM, INK, box, curve, ell, glow, group, ink, line, lerp, clamp, smooth, wave
from inkfilm.props import prop
from inkfilm.words import text


@prop(240, 300, stands=True, fill=0.0)                        # width, height, rests on the floor, its values with defaults
def jar(c, p, t):
    """c is the canvas, (0, 0) the middle of the object, y grows downwards. p has the values at this moment, t is the time in seconds"""
    ink(c, box(-100, -110, 200, 260, 40), (222, 236, 232), 6.5, 700)                       # shape, colour, line width, seed
    h = 230 * p["fill"]
    ink(c, box(-86, 138 - h, 172, h, 16), COLORS["amber"], 4, 701, amp=1, shade=0)
    ink(c, box(-80, -150, 160, 46, 10), COLORS["wood"], 6, 702, amp=1.2)
```

Then `{"t": "jar", "x": 0, "do": [{"at": "L1", "fill": 1, "for": 1.5}]}`. Every number can change over time. `p["u"]` is the time since it appeared.

| Shapes: lists of points | |
|---|---|
| `box(x, y, w, h, r)` · `ell(x, y, rx, ry, a0, a1)` | from its top left corner · around its middle; `a0`, `a1` in radians for a part of it, 0 is right, clockwise |
| `curve([(x, y), ...], close=True)` | a soft line through every point; the way to draw anything that is not a box |
| `[(x, y), ...]` | straight edges |

| Drawing | |
|---|---|
| `ink(c, shape, colour, width=6.5, seed, amp=2.6, shade=0.1)` | the main one: colour a hair off the line, soft shadow, uneven ink line. `None` as colour draws only the line, `amp` is how much it trembles (small things need less) |
| `line(c, points, width, seed, col=None)` | one stroke; without a colour it is dark on paper and cream at night |
| `glow(c, x, y, r, strength)` | warm light |
| `text(c, "字", x, y, size, INK, face="kai", align=0.5)` | faces `kai` handwriting, `sans` captions, `serif` headline; y is the baseline; align 0 left, 0.5 centre, 1 right |
| `words(c, "一|二", w, size, INK, "sans", h=120)` | from `inkfilm.props`: centred rows that shrink until they fit into w and h |
| `c.drawPath(poly(points), brush(rgb(colour, alpha)))` | a flat shape without a line; `brush(..., blur=6)`, `brush(..., line=4)` |
| `mix(colour, colour, k)` · `rgb(colour, alpha)` | colours are (r, g, b) up to 255 or `COLORS["amber"]`; `ink` and `line` also take `a=` for transparency |
| `with group(c, x, y, degrees, scale, alpha):` | moves, turns, scales, fades everything inside |

- Give every stroke its own `seed`, otherwise they all tremble alike.
- Movement: `wave(t, beats_per_second)`, `smooth(t, start, duration)`, `lerp(a, b, k)`.
- Three to six shapes are enough. If it needs a label to be recognised, simplify it instead.
- Your prop makes no sound of its own when its values change; add one with `sfx`.
- An error in your prop is reported with its line. Words drawn in `props.py` are found and fetched with the font.
