# Shots from a video model

This way needs **the user's own account** at a service that makes video from a picture. This skill writes what goes in, checks what comes out and cuts it. It does not talk to any service.
Costs, limits and rules belong to the service and change: read the button before pressing it, and ask the user before credits are spent.

What one film of 76 seconds taught (16 shots, Google Flow, December 2026, a paid account; one account and one week, not a price list):

| Model | Shown price | Seen |
|---|---|---|
| Omni 1.2 Flash | about 3 credits a second; 5 s = 15 | best movement and line of the three; the film was made with it: 315 credits |
| Veo 3.1 Lite | 10 credits for 8 s | good, softer on fast movement |
| Wan 2.2 (open model, public demo) | free, a few clips a day | movement even and a little heavy, 832×480; usable as a stopgap |
| Pictures (Nano Banana 3, inside Flow) | 0 credits | character sheets and first images |

Plan twice the credits of the first count: about every second shot needs a second try.

## The order that saves credits

1. **Draft.** `make.py cut` with descriptions until the rhythm is right. Lengths change now for free.
2. **Prompt sheet.** `make.py prompts my-film` writes `prompts.md`: cast, first image and movement for each shot, seconds to choose, file names. Fill `cast`, `image` and `motion` in `story.json` first; English works best.
3. **Cast.** One character sheet per person: front, side, face, plain background. Generate until it is right, then never change it. Every later image gets it as a reference.
4. **First images, all of them,** in 9:16. Put them into `my-film/stills/`, name them in `still`, run `make.py cut`: the film with pictures, no movement, no credits. Compare faces, clothes, props and light across shots here, where it is cheap.
5. **Movement**, image to video, from each approved image. Start with the hardest shot: if that one fails three times, change the shot, not the prompt.
6. **Collect.** Download in the original size into `my-film/clips/`, names as in the sheet. Do it the same day; services delete.
7. **Look.** `make.py clips my-film`, then open every `out/clip_*.jpg`: five pictures a second with their times, the part in use framed in orange.
8. **Cut.** Set `in` and `sec` to the good part of each clip.

## Prompts that worked

- The first image already contains everything; the movement prompt says only **what changes, in what order, and what the camera does**. "She slowly raises her head, blinks once, then her eyes widen. Fixed camera."
- One action. Two actions in five seconds blur into one.
- Say what stays: "The pencil stays in its mouth the whole time." "Hands and glasses keep their shape."
- The style sentence is word for word the same in every prompt (`look`).
- Weight wants words: "body stretches in the air and compresses on landing", "loose strands of hair settle after the movement".
- Never name an artist, a studio, a film or a known character. It is not yours, and services refuse it.

## What to look for on the sheets

| Seen | Do |
|---|---|
| words, a logo or another film's subtitle in the picture | another part of the clip, or `crop`; nobody may remove a service's mark that its terms want there |
| something small vanishes or appears (cup, button, finger) | use the part before it, or generate again and name the thing in the prompt |
| a second, transparent figure; double edges | usually late in the clip: cut before it |
| a seam or a jump in the background | fixed camera, or a shorter piece |
| things move by themselves (a paper floats) | generate again: "nothing else moves" |
| the face is a different one after a turn of the head | reference image, smaller turn, shorter shot |
| the first frames stand still, the last ones freeze | `in` 0.2–0.4, and take 0.5 s more than you need |
| line and colour differ from the neighbours | the first image was off: fix that, not the clip |

## Sound of the clips

Silent by default. For steps, water or a door it can be better than anything built: give that shot `native` (−3 to 8 dB, then listen). Leave it out wherever a mouth moves; models add voices that say nothing.

## Being open about it

Generated pictures often carry an invisible mark (Google's is SynthID), and several services want to be named. Tell the user, and put one line into the text for the post: which shots, which model.
If a film mixes drawn and generated shots, generate from drawn stills: `make.py look my-film 04+0 --full` is a first image in the right style.
