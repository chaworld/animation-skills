# Shots: layers, camera, and the framing checker

`shots.py` holds one function, `spec(shot, h)`, called once per block (consecutive script lines with the
same `shot`). It returns `(layers, camera_keys)`. `build_shots.py` writes `src/shots.json` and runs the checker.
See `assets/example/shots.py` for a full small film.

## The block handle `h`

| | |
|---|---|
| `h.fr`, `h.to` | first / last frame of the block (the block owns the screen until the next block starts) |
| `h.n`, `h.i0` | number of lines in the block, index of its first line |
| `h.st(j)`, `h.en(j)` | start / end frame of line j inside the block |
| `h.cm(j)` | frame of the pause at the comma in line j (or its midpoint): the usual place for the punch-in |
| `h.mid(j, r)` | a fraction `r` of the way through line j |

Always time things off these, never off fixed frame numbers: they come from the real voice durations.

## Layers

Every PNG is a full 360×640 layer drawn where it sits in the world, so layers stack with no offsets.
Order in the list = drawing order (later is on top).

```python
Ly(name, role="bg", **opts)        # a layer that is there for the whole block
P(name, frame, role="hint", **opts) # pops in at `frame` (0.4 → 1.18 → 0.95 → 1 over 3 frames)
```

- `name` may be a list of PNG names: a loop, switching every `every` frames (2–3 for a hand-drawn "boil").
- `role`: `key` (the thing this moment is about), `hint` (text cue / arrow / circle), `char` (a person), `bg`.
- `frm=`, `to=`: show only between these frames.
- `x=`, `y=`: offset; `move={"f0","f1","x0","y0","x1","y1"}`: eased slide (the checker ignores moving layers).
- `ox=`, `oy=`: the point a pop-in scales around; put it on the item so it pops in place.
- `box=[x0,y0,x1,y1]`: the part that matters, when the PNG's opaque area is larger (e.g. a full-frame card).
- `kf0=`, `kf1=`: only check this key between these frames (e.g. after the camera has arrived).

## Camera

```python
K(frame, scale, world_x, world_y, snap=False)   # world point shown at the centre of the screen
F(frame, scale, kx, ky, snap=False, sy=280)     # world point (kx, ky) shown at screen (180, sy)
```

The camera is kept inside the drawing automatically, because beyond its edge there is only white; `free=True` turns that off for one key.

Use `F` for anything that matters: `sy=280` keeps it above the subtitles. Between keys the camera eases;
`snap=True` on a key is the punch-in: the camera holds still until at most 3 frames before that key, then jumps to it.

Patterns that worked:

- **Punch-in on the joke word:** `F(h.cm(0), 1.2, …), F(h.cm(0)+1, 1.8, …, True), F(h.to, 1.85, …)`: hold wide,
  snap in on the comma, then creep in slowly so the shot never freezes.
- **Slow drift** on setup lines (scale 1.0 → 1.15) so nothing is static.
- **Pose swap** on a line start (sit → fist) instead of animating limbs.
- **Hint after the words:** pop the text cue a few frames after the narrator says it, not before.
- **Reveal by cut:** the next block simply starts on the result; don't animate the failure, show its aftermath.
- Between blocks the camera cuts. That is fine; it is the style.

## What the checker flags (every 3rd frame)

- `key in subtitle band`: the key item overlaps screen y 522–590 while a subtitle is on.
- `key mostly off-screen`: under 60% of its box is visible.
- `key covered by <char>`: a character layer drawn above it covers over 30% of it.
- `hint cut off` / `hint in subtitle band`: hints must be wholly on screen and above the subtitles.
  Hints entirely off-screen (camera moved away) are ignored.

It skips the 3 frames of a snap move and of a pop-in. Exit code 1 means fix before rendering.
Usual fixes: lower `sy` or move the item up in the drawing; draw the character first; give a big card a `box`;
set `kf0` when the key only matters after the camera arrives; zoom out a little.

The checker cannot judge taste. After rendering, look at the contact sheets (see qa.md) for empty frames,
props hiding the joke, labels cut by the frame edge, and characters standing on nothing.
