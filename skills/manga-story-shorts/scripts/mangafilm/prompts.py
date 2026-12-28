"""Writes the sheet a person works through on a video model's page: who looks how, one picture and one movement per shot, what each will cost there."""
import math
import os

from .story import tell

LOOK = "2D hand-inked manga animation, flat matte colours, uneven black ink outlines, one flat shadow tone, aged paper texture, muted palette, no gradients, no photo look"
NEVER = "3D render, photo, gradients, extra fingers, extra limbs, text, subtitles, logo, watermark, flicker, objects appearing or disappearing"
KEEP = "Drawing style, colours, line weight, faces and clothes stay exactly as in the first image. Nothing appears or disappears. One continuous shot, no cut."
LENGTHS = (4, 5, 6, 8, 10)


def write(story, per_second=3.0):
    look, never, cast, rows, total = story.d.get("look", LOOK), story.d.get("never", NEVER), story.d.get("cast", {}), [], 0
    out = [f"# {story.title or 'Shots'}", "", "Work from top to bottom. Pictures first, all of them; look at them side by side; only then the movements, because those cost credits.", "",
           "## 1. The cast", "", "One picture each, plain background. Use it as a reference image in every shot this person is in.", ""]
    for k, who in cast.items():
        out += [f"**{k}**", "```", f"Character sheet, one person shown three times on plain paper: front view, side view, and the face large. {who} {look}.", "```", ""]
    if not cast:
        out += ["(story.json has no \"cast\": describe every person who appears in more than one shot, or they will look different each time)", ""]
    out += ["## 2. The shots", ""]
    for s in story.shots:
        if s.get("draw") and not s.get("clip"):
            continue
        need = s["sec"] + 0.8                                    # the first and last frames of a clip are rarely good
        long = next((x for x in LENGTHS if x >= need), LENGTHS[-1])
        cost = math.ceil(long * per_second)
        total += cost
        rows.append(s["id"])
        who = [k for k in cast if k.lower() in (s.get("image", "") + s.get("motion", "") + s.get("what", "")).lower()]
        missing = [w for w in ("image", "motion") if not s.get(w)]
        out += [f"### {s['id']} · {s.get('what', '')}", ""]
        if missing:
            out += [f"(story.json says nothing under {' and '.join(missing)} for this shot)", ""]
        out += [f"First image, 9:16{', with the reference of ' + ' and '.join(who) if who else ''}:", "```", f"{s.get('image', s.get('what', ''))}. {look}.", "```",
                f"Movement, from that image, 9:16, {long} seconds (the film uses {s['sec']:g}), about {cost} credits:", "```", f"{look}. {s.get('motion', s.get('what', ''))}. {KEEP}", "```",
                f"Save as `clips/{s.get('clip', s['id'])}.mp4`" + ("" if s.get("clip") else f", and add `\"clip\": \"{s['id']}\"` to the shot") + ".", ""]
    out += ["## 3. If the page has a field for what must not appear", "", "```", never, "```", ""]
    path = os.path.join(story.dir, "prompts.md")
    with open(path, "w", encoding="utf8") as f:
        f.write("\n".join(out))
    tell(f"  {path}: {len(rows)} shots, about {total} credits if every first try is good; plan for twice that")
    tell(f"  counted with {per_second:g} credits per second; the price on the button is the one that counts")
