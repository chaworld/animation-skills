---
name: retro-tv-shopping
description: Write and produce a vertical (9:16) parody commercial in the style of 1990s Taiwanese late-night TV shopping — shouting announcers, bevelled gold 3D Chinese headlines that crash in on the beat, sunburst backgrounds, price stars, running ticker, vinyl-toy 3D props, original disco music and a worn VHS look. Turns any subject (an app, a club, an open-source repo, a habit, an event, a product) into a funny 20–70 second MP4 from one film.json, with free local narration. Use this whenever the user asks for 復古電視購物風, 購物台, 電視購物, 廣告惡搞, 迷因廣告, 復古廣告, VHS 風, retro infomercial, a parody ad, a loud promo Reel/Short, or "把這個做成購物台影片", even if they do not name the style exactly. For quiet hand-drawn comedy use doodle-comedy-shorts, for a story with glowing characters on black use glow-figures instead.
---

# Retro TV-shopping shorts

One file, `film.json`, holds the whole film: narration, on-screen words, props, timing. The engine turns it into a
1080×1920, 30 fps MP4 with voice, music, sound effects and tape wear, then checks it. No browser, no paid service.

The joke is the mismatch: a studio shouting as if it were the deal of the century about something small, honest or
free. The look makes people stop; the script makes them stay. So most of the effort goes into the script.

## Workflow

`S` is this skill's folder. Work in a folder of the user's own, never inside the skill.

1. **Set up once.** `references/setup.md` has the install lines. `python $S/scripts/make.py doctor` lists what is missing.
2. **Know the subject.** Collect facts from what the user gave you and its source pages. Every price, number, name and
   condition in the film needs a source, because viewers cannot tell a parody price from a real one. Keep a small table
   (claim → source) to hand over with the film. Ask only what changes the film: who it is for and what viewers should do.
3. **Write the script** as a shot list in plain text first. Read `references/script-writing.md`: story shapes, line
   length, joke types, and the test each line must pass. Show it to the user if they are around; words are cheap to change now.
4. **Turn it into film.json.** `python $S/scripts/make.py new my-film` copies the worked example; rewrite all of it.
   Fields and layers: `references/film-json.md`. Objects: `references/props.md`.
5. **Hear and time it.** `python $S/scripts/make.py plan my-film` speaks every line and prints on which beat each phrase starts. Cues such as
   `"L1.2"` (second phrase of the first line) follow the voice, so words land when they are said even after you reword.
   Short words without an audible pause (「而且，」) can be split in the wrong place: compare the printed beats, and use `"L1+0.8"` there.
   Lines listed under "check" were misheard: reword them or give a `tts` spelling.
6. **Look before rendering 3D.** `make.py stills my-film` paints three pictures per shot; 3D objects that are not rendered
   yet appear as labelled boxes and flat words. `make.py check my-film` finds words that are cut off or covered. It
   does not know faces: look yourself that no bubble or headline covers one. Fix the layout here, where a try takes seconds.
7. **Make it.** `make.py all my-film` renders missing 3D (on 4 cores about 20–60 s per headline, 5–45 s per prop,
   up to 75 s for one that moves with `play`; unchanged ones are kept), mixes, paints, and writes `my-film/out/final.mp4`. A 30 s film takes about 6–10 minutes the first time and 2–3 after that.
8. **Watch it.** Read the check results, then open every `out/sheet_*.jpg` and really look: is each picture clear without
   sound, does anything important hide behind the ticker or a prop, is there a dead second? Fix and run `all` again.
9. **Deliver** the MP4, the script with times (from `plan`), and the claim → source table. Say what you could not check
   (you cannot hear the mix; the speech score is a recogniser's opinion).

## Rules of the style

- **One idea per shot, 2–5 seconds.** Every shot has one thing that lands: a headline, a price, a face. Two headlines in one shot take turns (`out`).
- **Cut on the beat.** Shots last whole beats (0.4 s at 150 bpm). Leave the length to the lines, and add `beats` only to hold a joke.
- **Open quiet, then explode.** A black-and-white problem shot (`"look": "mono"`, `"cut_out": "static"`) makes the first colour shot hit harder.
- **Change colour with every shot**, and use `then` to change it at the moment something is revealed.
- **Vary the rhythm.** Three loud shots, then a `tension`, `lounge` or `stop` shot. Constant shouting stops being funny after ten seconds.
- **Say it and show it, but not twice in the same words.** Headlines have 2–5 characters; the voice carries the sentence.
- **Keep important words between y 200 and y 1420** and away from the right edge below y 1180, where phone apps put their buttons.
- **Say that it is a parody.** End with a `strip` such as 「惡搞短片，不是官方廣告」. Conditions that matter (paid plan, age, expiry) appear on screen in the shot that makes the claim.
- **Use invented things.** Do not imitate a real channel's logo, a real host, or a company's mascot, and do not copy shots from a film the user shows you as a reference: take the genre, write your own story and design.

## Beyond the built-in pieces

- **A new 3D object:** write `my-film/props.py` (`references/props.md`). An original main character made for the subject is
  what lifts a film from template to memorable: give the subject itself a face, hands and one habit.
- **A drawing the layers do not cover:** a function in `my-film/shots.py`, used as `{"t": "custom", "name": "..."}` (end of `references/film-json.md`).
- **Another voice:** put `my-film/voice/<scene>_<line>.wav` there (your own recording, or the qwen-voice skill of this plugin) and it is used instead of the built-in one; all timing follows it.

## What went wrong before

- Fitting speech into a fixed timeline: voice and picture drift apart. Here the voice comes first and shots grow around it.
- Six-character headlines: unreadable once bevelled. Two to four characters are best; put the rest in the voice.
- The voice said something the screen contradicted (free / paid). Read the finished script once only for facts.
- Too many white flashes: `all` counts them; more than three a second can hurt people with photosensitive epilepsy. Set `"hit": false` on some layers.
- Words behind the ticker, or a tall prop covering the price: run `check` after every layout change.
- Music louder than speech: the mix ducks it, but a very short line on top of a landing headline can still drown. Start the headline half a beat after the line.
- An arm or cable that ends in mid-air: `button`, `plug` and `remote` run out of their picture. Hide the cut behind a headline drawn after them, or at the frame edge.
