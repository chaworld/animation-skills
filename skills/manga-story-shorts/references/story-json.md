# story.json

```json
{
  "title": "最後一把傘", "seed": 21,
  "shots": [
    {"id": "01", "sec": 3.4, "what": "兩個人在遮雨棚下看雨", "draw": "s01", "place": "shop"},
    {"id": "02", "sec": 2.3, "what": "兩隻手同時伸向傘", "clip": "two_hands", "in": 0.4}
  ],
  "captions": [{"at": "01+0.5", "for": 2.4, "text": "雨沒有要停的意思", "sub": "The rain had other plans"}],
  "sfx": [{"at": "02+0.9", "s": "cloth"}],
  "ambience": [{"from": "01", "to": "end", "s": "rain"}],
  "music": [{"from": "01", "mood": "tender"}, {"from": "02", "mood": "sneak"}],
  "cover": {"at": "02+0.5", "text": "最後一把傘"}
}
```

**Times** hang on shots, so a shot can grow without breaking anything: `"02"` where shot 02 starts, `"02+0.8"`, `"02.end-0.5"`, `"end-1"`, or seconds of the film.
A film has 24 frames per second; every shot is cut to whole frames.

## Shots

| Field | |
|---|---|
| `id`, `sec` | name (letters, digits, `_`) and length in seconds |
| `what` | one sentence in the user's language. The draft shows it, the shot list shows it |
| `draw`, `place` | drawn here: the function in `shots.py`, and the place it happens in (`PLACES` in `shots.py`) |
| `clip`, `in`, `native`, `crop` | from a video model: how the file in `my-film/clips/` begins (case and punctuation do not matter); second of the clip to start at; level in dB for the clip's own sound, silent if left out; `[left, top, width]` as parts of the clip (0–1) to use only a 9:16 piece of it, for example `[.2, .3, .7]` |
| `still` | a picture file: used with a slow push in as long as there is no clip. Key images make a good draft |
| `image`, `motion` | English, for `make.py prompts`: what the first picture shows, what moves |

If a shot has both `clip` and `draw`, the clip is used as soon as the file is there.

## Words

`captions`: `at`, `for` (seconds), `text` and `sub` (second language, smaller), `|` breaks a line. Optional `x`, `y` (centre, top; default 540, 1380), `size` (60), `tone`: `light` with a dark edge or `dark` for paper.
Keep words between y 180 and 1560, x 40 to 1040: phone apps cover the rest; the cut tells you when they leave it.
A name called out belongs beside the head of whoever says it, not at the bottom. The title may simply be a large caption on the last shot.

The film ends with half a second into paper, and everything written goes with it. `"ending": "cut"` at the top of the file ends hard instead.
Nothing checks whether words cover a face: look at the sheets.

`cover`: `at` a moment, `text`, `sub`, `y`, `size`. Pick a moment with a face, and keep the words off it.

## Sound

- `sfx` — `s`: `step wet_step paw thump heavy cloth knock tap click door door_shut creak rattle breath gasp whoosh umbrella splash bell chime bird tick paper drip`; `gain` 1, `pan` −1 left to 1 right. Put it on the frame where the thing touches.
- `ambience` — `s`: `room outside corridor wind rain rain_roof sea traffic`, `from`, `to`, `gain`. Without it a film sounds dead.
- `music` — `mood`: `tender` piano and violin · `waltz` · `walk` guitar and clarinet · `sneak` plucked strings and bassoon · `wonder` harp and music box · `tense` · `still` one long chord · `none`.
  One tune returns in all of them; each part starts exactly on its `from`. Change the mood where the story turns, leave a gap (`to`) before a punch line. `seed` picks tune, chords and key: try three.
- `voice` — `{"at": "05+0.4", "file": "voice/mother.wav", "gain": 1}`: a recording or a file from the qwen-voice skill of this plugin. Music steps back under it. For one word through a door, not for a narrator.

## For the prompt sheet

`look`: one sentence on the drawing style that goes into every prompt. `cast`: `{"Nian": "Nian, a woman of about 28, chin-length ..."}`, a full description of everybody who is seen twice. `never`: what must not appear.
