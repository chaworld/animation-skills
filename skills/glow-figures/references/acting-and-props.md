# Figures and props

Open `gallery.jpg` first: it shows every pose, pair of eyes, brow, hair, body and prop with its name.

Contents: [Figures](#figures) · [Acting well](#acting-well) · [Props](#props) · [A prop of your own](#a-prop-of-your-own)

## Figures

```json
{"who": "B", "x": 300, "enter": "right", "pose": "stand", "look": "auto",
 "do": [{"at": "L1", "hop": 50}, {"at": "L2:箱子", "x": 120, "pose": "point-left", "look": "up"}, {"at": "L2.end", "eyes": "x", "droop": 0.6}]}
```

The first set of values is how the figure starts; each entry in `do` changes some of them, from wherever they are at that moment.

| Field | Values |
|---|---|
| `x`, `up` | position. Without `for`, walking takes as long as the distance needs. Feet, lean and the lag of hair and antenna come by themselves |
| `pose` | 19 names, or your own hand positions `[[left x, up], [right x, up]]`. `hold` and `aim` use the right hand, `aim-left` the left |
| `eyes` | `dot happy closed sad ok x squeeze wide flat` |
| `brow` | `flat up angry worried doubt` (persons, and blobs with `sad` eyes have their own) |
| `look` | `auto` (whoever speaks; the viewer when the narrator speaks), `front up down left right`, a cast name, or a place `[x, up]` |
| `hop` | height of a jump; `times` 3 for three |
| `nod`, `shake` | how many times |
| `surprise` | `true`: jump, wide eyes, raised brows |
| `sweat` | number of drops flying off |
| `droop` | 0–1: sinks, dims, looks down, antenna falls. Sadness, shame, tiredness |
| `lum` | brightness. A person who understands something goes from 0.42 to 0.8 |
| `lean` | degrees; negative is towards the left |
| `scale`, `power` | size; glow of the antenna tip |
| `face` | 0–1: a lamp shining on the face |
| `hold` | `"torch"`, `"nothing"`, or a prop such as `{"t": "mug", "scale": 0.7}`. In `carry`, `hug` and `type` it sits between the hands |
| `wear` | a prop on the body, usually one you made (`{"t": "scarf", "up": 210}`): it follows every step, hop and lean. `x`, `up` are measured from the feet (a person's neck is at 235, chest 150, top of the head 410). `null` in `do` takes it off |
| `torch`, `aim` | 0–1 switches a beam from the hand on; aim is a direction, a cast name, `[x, up]`, or degrees (0 right, −90 up) |
| `enter`, `at` · `exit`, `out` | how and when it comes and goes: `cut pop drop rise left right fade door` |
| `front` | `true` draws it in front of the others |
| `how` | movement of this change: `smooth` (default), `out` (fast start), `in` (fast end), `spring` (overshoots) |

In `do`, `for` counts for everything in that entry; use two entries at the same moment when a pose should be quicker than the walk.

**Places.** Everything happens in the same black room, so one object says where we are: a door, a bed, a table, a `sign` with a name. Tried and working:

- **Through a door:** `{"t": "door", "x": 250, "do": [{"at": 0.3, "open": 1}]}` and a figure with the same `x`, `"enter": "door", "at": 0.6`. It appears inside the frame, behind the open leaf, and steps out; then give it a new `x`.
  Leaving is `"exit": "door", "out": "L2.end"`, after walking to the door's `x`.
- **Sitting up in bed:** `{"t": "bed", "front": true, "blanket": 1, "scale": 1.25, "x": 0}` with the figure at `"x": -60, "up": 70`. **Asleep in it:** `"x": 140, "up": 200, "lean": -82, "pose": "hug", "eyes": "closed"`, plus `zzz`.
- **At a table:** `{"t": "table", "front": true}`, the figure behind it with pose `type`, and a `screen` at `"up": 330, "scale": 0.45, "front": true` to one side.
- **On the phone with somebody who is not there:** put that person in the cast but not in the scene. Their bubble appears without a tail; `"from": [x, up]` on the line makes it come out of the phone.

## Acting well

- **One thing at a time, and always something.** Every 1–1.5 s something should change: a look, a step, a pose, the camera. A scene of 4 s wants 4–8 entries over all figures. The engine adds breathing, blinking, swaying and small nods, but not intention.
- **Look, then move, then speak.** Change `look` 0.2–0.3 s before the pose. It is the cheapest way to make a figure seem to think.
- **Reactions are the film.** After every line ask what the *other* figure does. The one who listens is often the funnier one.
- **Prepare the big moment.** Before a jump of joy: `droop` 0.3 for 0.2 s, or a step back. Before a reveal: hold still for half a second.
- **Contrast.** Fast after slow, big after small, bright after dim. If both figures cheer all the time, nobody is happy.
- **Reach without crossing.** Hands are drawn over the body; a hand that goes to the other side of the face hides it. Use the pose of the near hand, or walk to the other side.
- **A phone or mug next to the face covers it** when the head turns that way. Look at a still, and use the other hand or `scale` 0.4.
- **Keep heads apart**: 300 units between two figures, more if one holds something towards the other.

## Props

```json
{"t": "box", "x": 0, "up": 560, "scale": 0.8, "at": 0.3, "enter": "drop", "label": "測試", "content": {"t": "counter", "value": 0, "label": "失敗"},
 "do": [{"at": "L1:測試", "open": 1, "light": 1}, {"at": "L2", "swing": 5}, {"at": "L2.end", "cross": 1, "open": 0}]}
```

All have `x up scale rot alpha lum at out enter exit front do`; `up` is the height of the centre. Things that stand (screen, bars, door, bed, table, mug, plant, book, siren) rest on the floor when you leave `up` out.
In `do`, numbers glide (`for`, `how`), words and lists switch. `swing` makes something on wires swing, `hop` makes it jump.

Sizes are width × height at scale 1. ↧ stands on the floor by itself.

| Prop | Size | Its own values |
|---|---|---|
| `box` | 420 × 420, label 100 above | `label`, `open` 0–1, `light` 0–1, `check` / `cross` 0–1 drawn on the doors (hidden while open), `text` or `content` inside, `wires` 0 to take it off the ceiling |
| `screen` · `phone` | 520 × 420 ↧ · 230 × 420 | `text`, `content`, `light`; phone also `badge` (red number), `buzz` 0–1 |
| `clock` | 270 × 270 | `hour` 0–24 with fractions; change it over time and the hands run |
| `counter` | 560 × 200 | `value`, `digits`, `before`, `after`, `label`, `key` 1 for the accent colour. Change `value` over time and it counts |
| `todo` | 600 wide, 70 + 104 a row, title 84 | `title`, `rows`, `done` (2.5 = two ticked, the third half drawn), `bad` (row numbers that get a cross) |
| `bars` | 620 × 440 ↧ | `values`, `names`, `grow` 0–1, `key` (which bar has the accent) |
| `calendar` | 300 × 320 | `big`, `small` |
| `door` | 300 × 560 ↧ | `open` 0–1, `light` |
| `bed` · `table` | 620 × 260 ↧ · 560 × 230 ↧ | bed: `blanket` 0–1 |
| `mug` | 150 × 170 ↧ | `steam` 0–1 |
| `plant` | 300 × 400 ↧ | `grow` 0–1, `wilt` 0–1, `flower` 0–1 |
| `letter` | 240 × 160 | `eyes` 1 gives it a face |
| `book` | 300 × 210 ↧ | `pages`: change it over time and leaves turn |
| `bulb` · `siren` | 170 × 300 · 200 × 190 ↧ | `on` 0–1, bulb also `wires` |
| `heart` | 200 × 180 | `beat` per second, `broken` 0–1 |
| `cloud` | 360 × 230 | `rain` 0–1 |
| `coin` | 150 × 150 | `text`, `spin` in turns |
| `sign` | 400 × 90 | `text`, `key`, `size` |
| `tick`, `wrong` | 200 × 200 | `draw` 0–1 |
| `zzz`, `burst`, `rain` | — | sleep, sparks (at the moment it appears), rain (`power`, `wind`) |

`content` puts any prop inside a box, screen or phone; it has its own `do`.

## A prop of your own

The object made for this one story is what people remember. Write `my-film/props.py`; it is loaded by itself.

```python
from glow.props import prop
from glow.draw import brush, group, halo, hot, linear, oval, poly, curve, rounded, skin, tube, union, white, rgb, lerp, clamp, smooth
from glow.words import text, tag


@prop(240, 300, stands=True, fill=0.0, lum=0.5)          # width, height, does it rest on the floor, its values with defaults
def jar(c, p, t):
    """c is the canvas, (0, 0) the middle of the object, y grows downwards. p has the values at this moment, t is the time in seconds"""
    glass = rounded(-100, -110, 200, 260, 40)
    skin(c, glass, p["lum"] * 0.5, p["at"], 0.5, 16)     # the glowing mesh: path, brightness, p["at"], mesh strength, rim width
    c.save()
    c.clipPath(glass)
    c.drawPath(rounded(-100, 150 - 250 * p["fill"], 200, 260, 0), brush(shader=hot(-100, 100, 150, -110)))
    c.restore()                                          # later drawings lie on top
    skin(c, rounded(-80, -150, 160, 46, 12), p["lum"], p["at"], 0.5, 12)
```

Then `{"t": "jar", "x": 0, "do": [{"at": "L1", "fill": 1, "for": 1.5}]}`. Every number can change over time. `p["u"]` is the time since it appeared.

What the drawing tools take (x, y in units, colours from `white` or `rgb`):

| Shapes | |
|---|---|
| `rounded(x, y, w, h, r)` | box from its top left corner with round corners |
| `oval(x, y, r, ry=None)` | around its middle |
| `poly((x, y), (x, y), ..., close=True)` | straight lines |
| `curve(start, step, step, ..., close=False)` | a step of 2 numbers is a straight line to (x, y), 4 numbers one bend (control x, y, end x, y), 6 numbers two |
| `tube(path, w)` | a path (`poly(..., close=False)` or `curve`) as a round-ended pipe: arms, sleeves, cables |
| `union(shape, shape, ...)` | melts shapes into one |

| Paint | |
|---|---|
| `skin(c, shape, lum, p["at"], mesh=0.5, rim=22)` | the glowing mesh body |
| `halo(c, shape, lum)` | glow around it, before `skin` |
| `c.drawPath(shape, brush(color, blur=0, line=0, shader=None))` | flat paint; `line=6` draws the outline only |
| `white(brightness, alpha=1)` · `rgb((r, g, b), alpha=1)` | colours |
| `hot(x0, x1, y0=0, y1=0)` · `linear(x0, y0, x1, y1, [colour, colour])` | gradients, given as `shader=` |
| `text(c, "字", x, y, size, color, face="han", align=0.5)` · `tag(c, "字", x, y, size)` | words (y is the baseline; `face="round"` is the bubble font) · a white label |
| `with group(c, x, y, rot, scale, alpha):` | moves, turns, scales everything drawn inside |

Movement: `math.sin(t * 6)`, and `smooth(t, start, duration)`, `lerp(a, b, k)`, `clamp(v)`. An error in your prop is reported with its line.

- Shapes are one union of simple forms (`rounded oval poly curve tube union`), painted once with `skin`. That gives the thin bright edge; many separate skins look like balloons.
- `white(brightness, alpha)` for inner lines, `hot(x0, x1, y0, y1)` for the orange-to-pink accent. One accent per object, on the part that matters.
- Dark shapes on a dark object disappear: a face or writing needs `lum` above 0.6, or white lines.
- Words drawn in `props.py` are found and fetched with the font.
