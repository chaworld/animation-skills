"""Start Blender (the bpy package) in its own process for everything that has not been rendered yet."""
import json
import os
import subprocess
import sys
import tempfile
import time


def jobs(film):
    o = {}
    for _, y in film.layers("headline", "prop"):
        o[y["_sprite"]] = y["_job"]
        if "_open" in y:
            o[y["_open"]] = y["_open_job"]
    return o


def make(film, workers=2):
    root = os.path.join(film.build, "sprites")
    os.makedirs(root, exist_ok=True)
    todo = {k: j for k, j in jobs(film).items() if not os.path.exists(os.path.join(root, k, "meta.json"))}
    print(f"  {len(todo)} to render, {len(jobs(film)) - len(todo)} already done", flush=True)
    if not todo:
        return
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    workers = min(workers, len(todo))
    env = {**os.environ, "PYTHONPATH": here, "BT": os.environ.get("BT", str(max(1, (os.cpu_count() or 4) // workers)))}
    items, running, start = list(todo.items()), [], time.time()
    for n in range(workers):
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf8")
        json.dump(dict(items[n::workers]), tmp, ensure_ascii=False)
        tmp.close()
        log = open(os.path.join(film.build, f"blender{n}.log"), "w", encoding="utf8")
        running.append((subprocess.Popen([sys.executable, "-m", "tvshop.blender.jobs", film.dir, tmp.name], env=env, stdout=log, stderr=log), log, tmp.name))
    bad, told, n = [], [0] * len(running), 0
    while True:                                                 # tell each finished picture set as it happens
        over = all(p.poll() is not None for p, _, _ in running)
        for i, (_, log, _) in enumerate(running):
            for line in [r for r in open(log.name, encoding="utf8", errors="replace").read().splitlines() if r.startswith("SPRITE")][told[i]:]:
                told[i], n = told[i] + 1, n + 1
                print(f"   {n}/{len(todo)} {line[7:]}", flush=True)
        if over:
            break
        time.sleep(1)
    for p, log, name in running:
        code = p.wait()
        log.close()
        os.unlink(name)
        text = open(log.name, encoding="utf8", errors="replace").read()
        if code:
            bad.append("\n".join([r for r in text.splitlines() if "| Saved:" not in r and not r.startswith("SPRITE")][-12:]))
    if bad:
        raise SystemExit("Blender stopped:\n" + "\n".join(bad) + f"\n(full logs: {film.build}/blender*.log)")
    print(f"  {time.time() - start:.0f} s")
