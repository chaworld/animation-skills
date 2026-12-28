# Drawing shots: shots.py

Look at `gallery.jpg` first: bodies, hair, faces, poses, cats, places. `assets/example/shots.py` is a complete film of five shots; its shop shows how a place is built, its umbrella how a thing is made.

Metres. z is up. A person at `turn=0` looks towards −y, at `turn=90` towards +x; their **left hand is at +x**. A camera at `(0, -4, 1.2)` therefore sees somebody at `turn=0` from the front, and their left hand on the right side of the picture.

```python
from mangafilm import animals, sets
from mangafilm.people import cast, grip, sit, stand, walk
from mangafilm.shapes import T, V, cube, lathe, rot, tube
from mangafilm.stage import blink, held, keys, lerp, line, over, poly

CAST = {"Mei": cast("woman", hair="bob", top="#cf9a3c", glasses=True)}
PLACES = {"room": dict(build=sets.room, sun=(.5, -.75, -.6), paper=(.955, .915, .815))}

def s01(s):                                   # called for every frame; s.t = seconds into the shot, s.sec = its length
    reach = s.part(0.4, 1.1)                  # 0 before 0.4 s, 1 after 1.1 s, soft in between
    s.person("Mei", (0, 0, 0), 20, right_to=lerp((-.3, -.1, .85), (.1, -.45, 1.0), reach), look_at=(.1, -.5, .9), eye=.55 * blink(s.t, 1.6))
    s.camera((0, -3, 1.3), (0, 0, 1.1), 34)
```

## Working order

1. `make.py look my-film 03+0.5 03+2` — seconds, not minutes. Do this ten times per shot. Up to four moments are shown larger.
2. `make.py strip my-film 03` — six small pictures a second (lines look thicker than in the film): do the feet slide, does the head start before the body, does anything jump.
3. `make.py draw my-film 03`. Only shots that changed are drawn again (a change in `CAST`, in a place or in a helper function changes all shots).

A picture is 9:16: at 3 m distance and `fov` 34 it shows 1.8 m in height and only **1 m in width**. Two people fit if they stand 0.6–0.8 m apart. Think in height: tall doors, shelves, stairs, somebody tall beside somebody small.

## The stage, `s`

| Call | |
|---|---|
| `s.person(name, at, turn, pose=None, ...)` | any word of a pose may follow: `head=(20, 0, 0)`. `left_to`, `right_to`: a point in the world for the **wrist** (the middle of the closed hand is about 8 cm further). `look_at`: a point in the world for the face. `parts=("legs", "feet")` for shots that see only a piece. Returns points in the world: `["left"]`, `["right"]` (place, directions) for the fist, `["left_tip"]`, `["right_tip"]` between the finger tips, `["mouth"]`, `["eyes"]`, `["head"]`, `["chest"]` |
| `s.cat(at, turn, pose, coat, size=1)` | poses `animals.sit() stand() trot(cycles)`, `animals.mix(a, b, k)`; coats `calico ginger black white grey`. Returns `["mouth"]` (place, directions), so it can carry something |
| `s.put(name, shape, colour, at, turn, smooth=False)` | something that moves. The name must stay the same through the shot |
| `s.draw(line(points, .6), poly(points, "#c8413b"))` | strokes for this frame: drops, steam, a tear, writing |
| `s.rain(box, n, slant)` | falling strokes in a box `((x0,x1),(y0,y1),(z0,z1))`, splashes on its floor. Twice, near and far, looks deep |
| `s.camera(pos, look, fov=40, roll=0, focus=None, line=4.8)` | last line of every shot. `fov` 28–36 for people, 40–54 for places. `focus`: distance at which outlines have normal thickness |

Time: `s.part(a, b)` · `over(s.t, a, b)` swings a little past the end · `keys(s.t, [(0, 10), (1.2, 30)])` numbers or points · `blink(s.t, 0.9, 2.4)` multiply the eye with it · `lerp(a, b, k)`.

## People

`cast(body, ...)`: `woman man giant elder child`; `hair` bun ponytail bob long short none; `hair_colour`, `shine` (strokes on the hair), `skin`, `top`, `sleeves` long short, `over` (open jacket), `pants` or `skirt`, `shorts`, `apron`, `hat` (knitted), `glasses`, `freckles`, `beard`, `shoes` (None = bare or `socks`). Clothes are colours. Proportions such as `head`, `leg`, `shoulder` may be changed too.
Give each person one strong colour that nobody else has.

A pose starts from `stand(S)`, `walk(S, step)`, `sit(S, height)`, where `S = CAST["Mei"]`:

| | |
|---|---|
| `head=(nod, tilt, turn)` | degrees; nod > 0 down, turn > 0 to their own left |
| `lean`, `side`, `twist` | upper body, degrees |
| `left`, `right` | wrist in the person's own space; heights are in the table below. In front of the chest: `(±.1, -.35, shoulder − .15)`. At the mouth: `(±.03, -.18, mouth − .16)` |
| `grip_l`, `grip_r` | `grip(fingers, palm)`: two directions. Offering: `grip((0,-1,0), (0,0,1))`. Waving: `grip((0,0,1), (0,-1,0))`. Knocking: `grip((0,-.2,1), (1,0,0))` for the right hand. Without it the hand follows the arm. `(grip(...), k)` with k from 0 to 1 turns the hand on the way there; use it whenever a hand changes what it does |
| `curl_l`, `curl_r` | 0 flat, .35 relaxed, 1 fist; or four values from the little finger to the index finger: `(1, 1, 1, 0)` points |
| `eye` 0–1, `look=(x, y)` | .55 is calm, 1 is startled; look goes from −1 to 1, x > 0 to their left. Eyes go first, the head follows 0.1 s later |
| `brow`, `sad`, `mouth`, `open`, `blush` | brow up with the head nodding down looks angry: add `sad=.6`. mouth: `flat smile wobbly o talk`; talk with `open=.5+.5*math.sin(s.t*17)` |
| `foot_l`, `foot_r`, `toe_l`, `toe_r`, `pelvis`, `shrug`, `strand` | feet on the floor, bending of the foot, hips, shoulders up, a strand of hair in the wind |

Metres above the floor, standing:

| Body | Top of the hair | Eyes | Mouth | Shoulder | Wrist at rest | Arm to the wrist |
|---|---|---|---|---|---|---|
| woman | 1.66 | 1.48 | 1.41 | 1.26 | .81 | .48 |
| man | 1.81 | 1.63 | 1.57 | 1.40 | .89 | .55 |
| giant | 2.01 | 1.82 | 1.75 | 1.56 | .95 | .63 |
| elder | 1.28 | 1.10 | 1.03 | .92 | .58 | .37 |
| child | 1.17 | 1.00 | .93 | .83 | .52 | .32 |

**Hands that say something** (right hand, woman; for others move the heights):
offering `right=(-.10, -.42, 1.02), grip_r=grip((.2,-1,.05), (0,.1,1)), curl_r=.1` · waving `right=(-.24, -.26, 1.42), grip_r=grip((-.15,-.1,1), (0,-1,0)), curl_r=.1` ·
pointing `grip_r=grip(direction, (0,0,-1)), curl_r=(1,1,1,0)` · shh `right=(-.035, -.185, 1.255), grip_r=grip((.14,.14,1), (1,.2,0)), curl_r=(1,1,1,0)` ·
knocking `right=(-.06, -.40, 1.24), grip_r=grip((0,-.25,1), (1,0,0)), curl_r=1` · thinking `right=(0, -.24, 1.23), grip_r=grip((.3,.1,1), (.2,.9,.2)), curl_r=.7`.
A hand bent more than about 70° against its forearm looks broken: turn the elbow (`elbows`) or the whole person instead.

**Walking:** `walk(S, step)` with `step` counting cycles; move `at` by `stride / .6` metres per cycle times the size of the person (`(leg length) / .77`), or the feet slide. The example's last shot does it.

**Holding something:** `hand = s.person(...)["right"]`, then `p, m = held(hand)` gives the place and directions of the fist (x runs through it like a stick) for `s.put(..., at=p, m=m)`.
Something flat (a card, a biscuit) belongs between the finger tips: `curl` about .4 and the thing at `["right_tip"]`. Taking and putting down is one thing with two places: `at = lerp(shelf, hand_tip, taken)` with `taken` 0 or 1, changed in the frame in which the fingers touch it.
Fix the thing first and send both hands to it when two people or two hands share it. A note is printed when an arm is too short; move the person, not the arm.

## Places

`sets.room()` (desk at a window) · `sets.corridor()` with `sets.rail()`, `sets.rooftops()`, `sets.flat_inside()` · `sets.alley()` (a ledge on a house wall). For a film of your own build one or two places: 30 lines.

- `bx(centre, size, colour, turn=0)` a box · `obj(*T(shape, at, m), colour)` any shape. Shapes: `cube(x, y, z)` · `lathe([(radius, z), ...])` turned around z · `tube(points, radius)` · `grid(f, nu, nv)` a sheet, f gives x, y, z for u, v from 0 to 1 · `join([...])`.
- From `mangafilm.props` (at = place on the floor or the table; most take a `seed` that changes the details; `rng = R0(3)` makes a random generator):
  `shelf(at, width, height, depth, rows, seed, turn)` with books · `books_row(x0, x1, y, z, height, depth, rng)` · `stack(at, n, rng, (w, d))` of books, returns its top · `papers(at, n, rng, spread)` · `carton(at, (w, d, h), turn, open_=True)` ·
  `plant(at, size, seed, pot_colour, leaves, kind)` kind 0 broad, 1 blades · `lampdesk(at, turn, colour)` · `fan(at, turn)` · `coat(at, (w, h), colour, seed, turn)` hangs from `at` · `cable(points, radius)` · `obj(*T(mug_vf(r, h), at), colour)`.
- From `mangafilm.sets`: `cracks(n, rng, f)` f gives a point of the wall for u, v · `specks(n, rng, x0, x1, y0, y1)` on the floor · `door((x, y, 0), colour, open_degrees)` in a wall that faces +x · `rack(at, seed)` with shoes · `umb(at, colour, lean)` · `bike(at)`.
- Three depths: something near the camera at the edge, the people, something behind. Empty walls look unfinished: cables, cracks, a pipe, a poster, a plant.
- Ground against the sky without an outline: `mat(colour, idx=GROUND)`. A window with light: `idx=905` (no shadow, no line). Far houses: `idx=FAR`.
- **The same place from the other side** is a second place without the wall that would stand in the way: a camera inside a cupboard, behind a window, in the wall. Build both from one function: `def shelf_room(back=True)`.
- Two boxes that share a surface flicker in black dots: let one stand 2 cm out.
- `sun` is the direction the light travels; `paper` the sky; `shade` how dark the shadow is, default (.72, .73, .76).
- Wall #9db0a5, floor #b9ab8e, wood #94714f, paper #efe5cf work together; keep strong colours for the story.

## Movement that has weight

- Anticipate: 0.1–0.2 s the other way before a big movement. Settle: `over()` or a small second key after it.
- Not everything at once: eyes, head, shoulder, hand, each 0.05–0.15 s later.
- Hold still for half a second after a reaction. A still pose is not frozen: breathing (`lean=2+math.sin(s.t*1.8)`), one blink.
- Contact on a frame: when a hand meets a thing, the thing reacts at the same time and the sound sits there.

## An animal or creature of your own

`Body()` from `mangafilm.shapes` melts capsules (`cap(a, b, r1, r2)`) and ellipsoids (`ell(centre, radii)`) together, `op=1` cuts away; `s.dyn.put(name, *body.mesh(.006), mat(colour), True, 805)` shows it. `animals.py` is 175 lines and a good pattern: a dict of joints, one function that builds.
