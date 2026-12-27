#!/usr/bin/env python3
"""Joke-type rotation check (see references/script-writing.md).

Tag every punchline in script.json with "joke": "<type>" (and "callback": true when it pays off an earlier joke).
  python3 joke_check.py script.json
Flags: a type used more than --max times, the same type on two punchlines in a row,
too few distinct types, and repeated reveal templates (the same sentence shape revealing failure).
"""
import argparse, collections, json, re, sys
ap = argparse.ArgumentParser(); ap.add_argument("script"); ap.add_argument("--max", type=int, default=2); ap.add_argument("--min-types", type=int, default=None, help="default: 6, or fewer for a short sample (punchlines - 1)")
a = ap.parse_args(); L = json.load(open(a.script, encoding="utf8"))["lines"]
jokes = [(i, l["joke"], l.get("callback", False)) for i, l in enumerate(L) if l.get("joke")]
cnt = collections.Counter(t for _, t, cb in jokes if not cb); issues = []
for t, c in cnt.items():
    if c > a.max: issues.append(f"type '{t}' used {c} times (max {a.max}): lines {[i for i, tt, cb in jokes if tt == t and not cb]}")
for (i, t, _), (j, u, cb) in zip(jokes, jokes[1:]):
    if t == u and not cb: issues.append(f"lines {i} and {j}: same type '{t}' back to back")
need = a.min_types if a.min_types is not None else min(6, max(2, len(jokes) - 1))
if len(cnt) < need: issues.append(f"only {len(cnt)} distinct joke types (want >= {need})")
# repeated reveal templates: the same short line again and again
shapes = collections.defaultdict(list)
for i, l in enumerate(L):
    core = re.sub(r"[，。：？！、\s]", "", l["tts"])
    if len(core) <= 8: shapes[core].append(i)
for s, idx in shapes.items():
    if len(idx) > 2: issues.append(f"short line '{s}' repeated {len(idx)} times: {idx} - a reused beat reads as the same joke")
print(f"{len(jokes)} punchlines, types: {dict(cnt)}")
for x in issues: print("ISSUE:", x)
sys.exit(1 if issues else 0)
