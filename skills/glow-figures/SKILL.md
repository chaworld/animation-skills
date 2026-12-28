---
name: glow-figures
description: Write and produce a vertical (9:16) story short with small glowing figures on a black stage — mesh-textured characters with a bright edge, a reflecting floor, one ceiling lamp, slanted Chinese words that light up exactly as they are spoken, orange-to-pink keywords, soft motion blur, an original score. Turns any idea (a habit, a concept, how a tool works, a lesson, a small everyday moment) into a 15–75 second MP4 with a plot, from one film.json, with free local voices. Use this whenever the user asks for 黑底發光小人, 發光角色動畫, 說故事短片, 觀念解說動畫, 知識型 Reels, 極簡黑底動畫, 流暢的角色動畫, an explainer or story Reel/Short with characters, minimal dark-mode animation, glowing dot-grid characters, or "把這個觀念做成短影音", even if they do not name the style exactly. For loud parody commercials use retro-tv-shopping; for hand-drawn slapstick use doodle-comedy-shorts.
---

# Glowing figures on black

One file, `film.json`, holds the whole film: what is said, who does what when, objects, camera. The engine turns it into
a 1080×1920, 30 fps MP4 with voices, music, sound effects and motion blur, then checks it. No browser, no 3D program, no paid service.

Black takes everything away except two figures and one object, so viewers look at faces and at what happens. That is the strength
and the demand of this style: **a list of points looks empty here, a small story looks expensive.**

## Workflow

`S` is this skill's folder. Work in a folder of the user's own, never inside the skill.

1. **Set up once.** `references/setup.md` has the install lines. `python $S/scripts/make.py doctor` lists what is missing.
2. **Find the story.** Read `references/script-writing.md`. Write one sentence (who wants what, does what, finds out what), choose
   the one object that shows the idea, then write the scenes in plain text: picture, words, how it ends. Show it to the user if they are around;
   words are cheap to change now. Facts about the real world need a source.
3. **Look at the pieces.** Open `references/gallery.jpg`: every pose, face, body and prop with its name.
4. **Turn it into film.json.** `python $S/scripts/make.py new my-film` copies the worked example; rewrite all of it.
   Time, camera, lines: `references/film-json.md`. Figures and objects: `references/acting-and-props.md`.
5. **Hear and time it.** `python $S/scripts/make.py plan my-film` speaks every line and prints when each one starts. Cues such as `"L2:證據"` (the moment
   that word is spoken) follow the voice, so rewording never breaks the timing. Lines listed under "check" were misheard: reword them or give a `tts` spelling.
   A line of one or two characters is often misheard by the checker although it is fine.
6. **Look.** `make.py stills my-film` paints three pictures per scene in seconds. `make.py check my-film` finds words that are cut off, over a face or over an object, and says by how much to move it.
   Then judge movement: `make.py strip my-film 3 5.5` lays out every second frame between two moments (up to 4 s). Does something change every second? Does the listener react?
7. **Make it.** `make.py all my-film` writes `my-film/out/final.mp4` and checks it. About 7 seconds of work per second of film on 4 cores.
8. **Watch it.** Read the check results, then open every `out/sheet_*.jpg` and really look: can you follow the story with the words covered? Which second would you swipe away? Fix and run `all` again.
9. **Deliver** the MP4, the script with times (from `plan`), and which numbers in it are invented. Say what you could not check
   (you cannot hear the mix; the speech score is a recogniser's opinion).

## Rules of the style

- **One object, one idea, two figures.** A third figure or object needs a reason. Empty black is not wasted space.
- **Bright and dim mean something.** Who knows, who is right, who is sure of themselves is bright; who doubts or is ashamed is dim. When somebody understands, raise their `lum`.
- **The lamp tells people where to look.** One thing is lit at a time.
- **Colour is a signal.** Everything is white and grey. Orange-to-pink marks the one word or part that matters; the red `alarm` only comes when something turns out to be wrong.
- **Words are part of the picture**, not subtitles: at most two rows, 2–8 characters each. Bubbles belong to figures, big slanted words to the narrator.
- **Move between scenes with a reason:** `whip` when time goes on in the same place, a plain cut on the beat otherwise, `iris` only at the end.
- **Close and far take turns.** Zoom 1.8 on a face after a wide 1.0 makes both stronger.
- **Give it one quiet scene.** Piano, one figure, few words. It makes the rest matter.
- **Invent your own.** Take the genre, not somebody's film: do not rebuild a character, shot or line from a reference the user shows you, and use no real brand's mascot.

## Beyond the built-in pieces

- **A new object** made for this story: `my-film/props.py` (end of `references/acting-and-props.md`). It is what people remember, and usually 10–25 lines.
- **Own hand positions**: `"pose": [[-150, 300], [60, 330]]`.
- **Another body**: combine `shape`, `top`, `hair`, `scale`, `label`; two figures should differ in outline, not only in brightness.
- **Another voice:** put `my-film/voice/<scene>_<line>.wav` there (your own recording, or the qwen-voice skill of this plugin) and it is used instead of the built-in one; all timing follows it.

## What went wrong before

- Everything explained by the narrator, figures only standing: a radio play. Give each line one action that would be understood without it.
- Three rows of words over a box over two heads. Two figures and one hanging object need zoom 1.0–1.2; with zoom 1.5 there is room for one figure and words.
- Actions timed by guessed seconds: they drift when a line changes. Use word cues.
- A light beam pointed at a face hides it. Point it at the object, and at a face only when that is the joke.
- Every scene `pulse`: the music becomes wallpaper. Change it, and use `none` once.
