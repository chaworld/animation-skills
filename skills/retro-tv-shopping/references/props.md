# 3D props

Rendered with Blender's Python package into transparent pictures, once per combination of name and `args`; changing
position, size, motion or timing costs nothing.

```json
{"t": "prop", "name": "host", "args": {"pose": "point"}, "x": 770, "y": 1130, "w": 620,
 "at": "L2-0.6", "enter": "right", "move": "hop", "talk": 2, "face": "wink"}
```

| Field | Values |
|---|---|
| `enter` | cut (default), drop, up, left, right, pop |
| `exit` with `out` | pop (default), left, right |
| `move` | sway (default), hop, run, walk-left, walk-right, still. `bounce` height, `rate` speed, `phase` to make a crowd uneven, `pace` walking speed |
| `talk` | number of the line (or `[1, 3]`) this character speaks: moves the mouth of `host`, `cat`, and any prop of your own whose function has a `mouth` argument (0 closed, 0.9 open) |
| `play`, `wait`, `loop` | for objects that do something: beats the action takes, beats before it starts, back and forth |
| `screen` | words or a number in a window: `"02:00"`, `"連線成功\n127.0.0.1"`, or `{"text": "{n}", "count": [0, 12345, 6]}`. `screen_color` |
| `tint` | shadow (a dark silhouette before the reveal), gray |
| `flip`, `alpha`, `shadow` | mirror, opacity, floor shadow 0–1. Use `"shadow": 0` for things in the sky |

Usual widths: main character 780–900, second character 560–680, small object 400–560, podium 1040 at y 1320 (stand things on it at y about 940).

## Built in

| `name` | `args` | |
|---|---|---|
| `host` | `pose` tada point thumb clap, `shell`, `trim`, `accent` colours, `antenna` | The show's host, an old television. `face`: happy wink down star heart stern think wow off. `glow` colour of the face |
| `person` | `ex` happy joy flat shock, `pose` cheer cheek type point shrug, `hood` colour, `skin` 0–3, `hair` 0–4, `style` mop bob pony bun short cap, `glasses` | Customers |
| `shopper` | same as `person` | Seen from behind |
| `cat` | | Testimonials |
| `podium` | `color` | Blinking stage |
| `giftbox` | `inside` a time (`"07:00"`) or a word (`"自由"`) | `play` 4 |
| `button` | | A cat paw presses the red button. `play` 3. Draw a headline after it to hide the end of the arm |
| `papers` | `flag` one character | Buried in work. `play` 2, `loop` |
| `bag` | `label` one character, `color` | Lucky bag |
| `box` | `title`, `words` (one or two short ones), `color`, `stripe` | Product box |
| `meter` | `color` | Taxi meter with a `screen` |
| `laptop` | `color` | With a `screen` |
| `medal` | `kind` gold silver | |
| `plug` | | On a cable from above; `enter: "drop"` |
| `remote` | `label_text` | Finger on the power button. `play` 1 |

## Your own

Write `my-film/props.py`. The film's subject deserves its own character; the props above are the supporting cast.

```python
from tvshop.blender.kit import *
from tvshop.blender.props import prop

@prop(size=(900, 900), frames=8, amp=10, tilt=5, lens=88, ty=0.0, z=0.9)      # sway: built once, rocked left and right
def umbrella(color="#2f6bf0", mouth=0.0):
    r = empty("umbrella")                                                    # everything hangs on this
    cloth, wood = mat("cloth", hexc(color), rough=0.35, coat=0.4), mat("wood", hexc("#a86a38"), rough=0.4, coat=0.3)
    black = mat("eye", (0.012, 0.012, 0.02), rough=0.08, coat=1)
    blob([((0, 0, 0.35), (1.35, 1.35, 0.75)), ((0, 0, 0.05), (1.45, 1.45, 0.25))], cloth, r, voxel=0.05)
    tube([(0, 0, 0.2), (0, 0, -1.2), (0.15, 0, -1.45), (0.4, 0, -1.4), (0.42, 0, -1.2)], 0.07, wood, r)
    for s in (-1, 1):
        ball(0.13, black, r, loc=(0.34 * s, -1.28, 0.42), scale=(1, 0.5, 1.2))
        tube([(1.2 * s, -0.2, 0.0), (1.6 * s, -0.3, -0.2), (1.75 * s, -0.4, 0.35)], 0.06, wood, r)
        g = glove(r, mat("glove", (0.93, 0.93, 0.96), rough=0.55), "open", s, 1.0)
        g.location = (1.75 * s, -0.4, 0.35)
    ball(0.12, black, r, loc=(0, -1.45, 0.12), scale=(1.1, 0.4, 0.25 + mouth))       # opens when the film says "talk"
    return r
```

- The camera looks along +Y from the front, so faces go on the **−Y** side. X is right, Z is up. Keep objects about 3 units wide and high; `ty` is the height the camera aims at, a larger `lens` comes closer.
- Shapes: `ball` `rbox` (rounded box) `cyl` `tube` (bent rod) `blob` (ellipsoids melted together: soft toy bodies) `caps` (a capsule for `blob`) `glove(kind="open|point|thumb|fist")` `solid` (flat outline made thick) `star` `circle` `label` (printed words) `text` (bevelled words).
- Common arguments: `ball(r, m, par, loc, scale, rot)`, `rbox((w, d, h), r, m, par, loc, rot)`, `cyl(r, h, m, par, loc, rot, r2=)`,
  `tube([points], r, m, par, radii=)`, `blob([(centre, radii), …], m, par, voxel=)`, `label("字", par, m, w, loc)`, `solid(outlines, depth, bevel, m)`.
  Anything else: `mesh("name", lambda b: …, m, par)` hands you an empty `bmesh` to fill.
- `mat(name, colour, rough, coat, metal, emit)`: vinyl toy = rough 0.3 coat 0.5; metal = metal 1 rough 0.2; lamp = emit 2.
- `mode="play"` rebuilds for every frame with `u` from 0 to 1, for a lid or a lever. `mode="still"` for one picture. `window=plane(None, [four corners])` (import `plane` from the same place) makes a live screen.
- Look at `build/sprites/p_<name>_*/00.webp` first. Typical first mistakes: face on the wrong side, object cut off (raise `size` or lower `lens`), too thin to read on a phone.
- What makes a character likeable: big glossy black eyes low on the face, short limbs, white gloves, one bright colour, one odd detail that comes from the subject.
