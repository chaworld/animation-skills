---
name: manga-story-shorts
description: Write and produce a short manga-style story film (9:16, 15-90 seconds) told in pictures — ink outlines, flat matte colours, people and a cat who act, subtitles instead of a narrator, an original score cut to the picture. Each shot is either drawn on the user's own computer from 3D figures (free, no account) or made by a video model such as Google Flow (Omni, Veo), Kling or Wan with the user's own account and credits; this skill writes storyboard, character sheet and prompts, checks the clips and cuts them. Use this whenever the user asks for 漫畫風動畫, 日系動畫短片, 劇情短片, 故事短片, 分鏡, 墨線動畫, 用 AI 影片做短片, Google Flow / Veo / Omni / Kling 短片, 把 AI 影片剪成一支片, anime-style or comic-style short film, storyboard for AI video, or has a folder of AI clips to turn into a film, even if they do not name the style. To explain something use ink-explainer; for a spoken true story glow-figures; for parody commercials retro-tv-shopping; for slapstick doodles doodle-comedy-shorts.
---

# Manga-style story shorts

`story.json` holds the film: the shots in order, the few words, the sounds, the music. Every shot gets its picture from one of two places, and one film may use both:

| | Drawn here | From a video model |
|---|---|---|
| What it is | 3D figures you direct in Python, turned into ink and flat colour | the shot is described, a model on the web generates it |
| Needs | Python 3.13, about 2 GB of packages | **the user's own account and credits** at Google Flow, Kling or a similar service; this skill has none and cannot press the button for free |
| Good at | the same face in every shot, exact timing, things that must not vanish, no costs, changing one detail later | cloth, hair, weight, crowded backgrounds, natural acting |
| Bad at | cloth and hair stay simple; every movement has to be written | things melt or vanish, faces drift between shots, every try costs credits |
| Read | `references/drawing-shots.md` | `references/video-model-shots.md` |

If the user has not said which, ask once, naming the credits. Without an account, or when a try is refused, draw. **Never spend credits, sign in or accept a service's terms for the user without their word for exactly that.**

## Workflow

`S` is this skill's folder. Work in a folder of the user's own, never inside the skill.

1. **Set up.** `references/setup.md`. `python $S/scripts/make.py doctor` says what works: cutting clips needs only small packages, drawing shots needs Blender's Python package.
2. **Find the story.** Read `references/storytelling.md`. One small want, one thing in the way, one turn that the picture shows without words. Write it in five sentences and show it to the user if they are around.
3. **Storyboard.** `make.py new my-film` (drawn) or `make.py new my-film --clips`. Rewrite `story.json`: fields in `references/story-json.md`. One shot does one thing.
4. **Watch the draft before making a single picture.** `make.py cut my-film` works at once: shots without a picture show their description. With words, sounds and music in place you already feel which shot is too long, and nothing has cost anything.
5. **Make the pictures**, by `references/drawing-shots.md` or `references/video-model-shots.md`.
   - Drawn: write the shot in `shots.py`, `make.py look my-film 03+0.5 03+2` until the poses read, `make.py strip my-film 03` for the movement, then `make.py draw my-film`.
   - Clips: `make.py prompts my-film` writes the sheet to work through; put the results into `my-film/clips/`; `make.py clips my-film` lays each one out so that vanishing things can be seen.
6. **Cut.** `make.py all my-film` draws what is missing or changed, mixes, cuts, checks and writes `out/final.mp4`, a small copy if the file is over 18 MB, and `out/cover.jpg`.
7. **Watch it.** Open every `out/sheet_*.jpg`. Read it without the words: is the story still there? Does any word cover a face? Then check the acting: who looks at whom, does every hand reach what it reaches for.
8. **Deliver** the film, the cover, the shot list with times (`make.py plan`). Say what you could not check (you cannot hear the mix). If a video model made some shots, say so in the text for the post too: several services ask for it.

## Rules of the style

- **Pictures tell it, words only tease it.** At most one short line per shot, many shots with none. If a caption explains what we see, delete it.
- **One shot, one action, one camera movement** or none. 2–5 seconds. Cut on the movement, not after it.
- **The camera has an opinion:** near the ground for the cat, over the shoulder for a secret, wide when somebody is alone. Change size between neighbours: wide, close, medium.
- **Two or three strong colours**, everything else dusty. The strong ones belong to the things the story is about.
- **Faces do little.** A blink, eyes that move before the head does, a mouth that opens a crack. The pause before a reaction is the joke.
- **Let the sound carry what is off screen:** a knock, a door, rain that stops.
- **Invent your own people.** Do not rebuild a known character, and do not ask a model for "in the style of" a living artist or a studio.

## What went wrong before

- The first version was correct and stiff: everybody moved at the same speed. Give weight: a small dip before standing up, a stop that swings back a little, hands that arrive before the body.
- A line that was drawn anew every frame flickered so much that people noticed the lines and not the story. Lines are held for three frames and calmed; keep it that way.
- In clips a cup disappeared, a paper floated by itself, a background had a seam, a second figure shone through after 2.2 seconds. Nobody sees it at full speed the first time; everybody does the second time. Look at the sheets from `make.py clips`, use only the good part (`in`, `sec`), or generate again.
- The sound of generated clips had voices in no language. It stays silent unless you let it in with `native`; never on a shot where a mouth opens.
