---
name: ink-explainer
description: Write and produce a slow, hand-drawn vertical (9:16) explainer film — trembling ink lines on beige paper by day and dark blue-green by night, two small characters, sticky notes and everyday objects, a serif headline, one caption phrase at a time, source footnotes, torn-paper transitions, a quiet original piano score. Turns an article, a concept, a tool, a bit of history or science into a 30-second to 3-minute MP4 that people can follow step by step, from one film.json, with a free local voice. Use this whenever the user asks for 手繪動畫, 手繪解說, 慢節奏解說, 紙條風格, 插畫風知識影片, 把文章做成動畫, 觀念解說短片, 知識型 Reels, hand-drawn or illustrated explainer, whiteboard-style or storybook-style explainer, or wants something calm and clear rather than fast and loud, even if they do not name the style. For a dark dramatic story use glow-figures; for parody commercials retro-tv-shopping; for slapstick doodle-comedy-shorts; for a wordless comic-strip story manga-story-shorts.
---

# Slow hand-drawn explainer

One file, `film.json`, holds the whole film: what is said, the headline, who does what when, the objects, the sources. The engine draws it
as a 1080×1920, 30 fps MP4 with voice, captions, music and soft sound effects, then checks it. No browser, no image model, no paid service.

This style is for subjects that need **a little patience**: how something works, why something is the way it is. It holds people with one clear picture per
sentence instead of speed. Every shot answers one question and raises the next.

## Workflow

`S` is this skill's folder. Work in a folder of the user's own, never inside the skill.

1. **Set up once.** `references/setup.md` has the install lines. `python $S/scripts/make.py doctor` lists what is missing.
2. **Understand the subject first.** Read the article, repository or documentation itself, not a summary of it. Keep a small table while reading: claim, where it stands,
   and one of three labels: *source* (their words), *found* (what you worked out from it), *my idea* (comparisons, examples). It decides what the footnotes say and it goes to the user at the end.
3. **Write the script.** Read `references/script-writing.md`: one everyday example that runs through the whole film, one question per chapter, one picture per sentence.
   Show it to the user if they are around; words are cheap to change now.
4. **Look at the pieces.** Open `references/gallery.jpg`: characters, poses, faces and objects with their names.
5. **Turn it into film.json.** `python $S/scripts/make.py new my-film` copies the worked example with one object of its own; rewrite all of it. Fields: `references/film-json.md`. Characters and objects: `references/actors-and-props.md`.
6. **Hear and time it.** `make.py plan my-film` speaks every line and prints when each one starts. Cues such as `"L1:影子"` (the moment that word is spoken) follow the voice, so rewording never breaks the timing.
   Lines listed under "check" were misheard: reword them or give a `tts` spelling.
7. **Look.** `make.py stills my-film` paints one picture for every spoken phrase in seconds, `stills my-film 3.2 9` those moments large: open them large before you judge hands and overlaps. `make.py check my-film` finds what runs under the headline, behind the caption or over a face; it knows boxes, not drawings. `make.py strip my-film 3 5.5` lays out every second frame of a movement.
8. **Make it.** `make.py all my-film` writes `my-film/out/final.mp4` and checks it. About 5 seconds of work per second of film on 4 cores.
9. **Watch it.** Open every `out/sheet_*.jpg` and really look. Cover the captions: does each picture still say something? Then fix and run `all` again; unchanged lines are not spoken again.
10. **Deliver** the MP4, the script with times (from `plan`), and the table of claims with their sources. Say what you could not check: you cannot hear the mix, the speech score is a recogniser's opinion.

## Rules of the style

- **One sentence, one picture.** A shot lasts 3–9 seconds. If a sentence has three parts, the picture changes three times, each time on the word.
- **An example, not an abstraction.** "Write the year in the date" on a sticky note carries a whole film about memory. The note is written, filed, found, corrected: always the same note.
- **Paper for what everybody sees, night for what goes on inside** (thinking, waiting, the problem). The change of light is the chapter break the eye understands; do not alternate mechanically.
- **The headline says the point, the caption says the words.** Headline: two rows, at most 9 characters each, a full thought. It is what remains when somebody pauses the film.
- **One marked word per phrase**, in `[brackets]`.
- **A source on the picture** whenever a fact is stated, short, in `source`. If a picture is only a comparison or an invented example, say so there too.
- **Slow does not mean still.** Something changes every 1–2 seconds: a note is written, a hand points, the character looks up. The engine adds breathing, blinking, trembling lines and a slow push in.
- **End where you began**, changed: same room, same example, one thing different. Then a question to the viewer rather than a summary.
- **Invent your own characters.** Combine shape, top, colours, hair, badge. Do not rebuild a character from somebody else's film or a brand's mascot.

## Beyond the built-in pieces

- **An object made for this film** is what people remember: `my-film/props.py`, 10–30 lines (end of `references/actors-and-props.md`; the example has a sundial).
- **Another voice:** put `my-film/voice/<scene>_<line>.wav` there (your own recording, or the qwen-voice skill of this plugin) and it is used instead of the built-in one; all timing follows it.
- **Wide shots, close shots:** `camera`. Use it to go into a detail and out again, not on every shot.

## What went wrong before

- Characters stood beside a wall of text. If the picture needs more than two labels to be understood, it is the wrong picture.
- A film about a tool listed its features. Nobody asked for them: start from what goes wrong without the tool.
- Two ideas were mixed as if they were one source's. Keep "what they say", "what I found" and "what I made up" apart in the footnotes.
- Captions of 25 characters in one piece: unreadable on a phone. Cut with `|` where one breathes.
- Dates, counts and private notes from the user's own files slipped into the film. Ask before anything from a private source appears on the picture.
