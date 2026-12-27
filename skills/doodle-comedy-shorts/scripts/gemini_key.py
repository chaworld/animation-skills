"""Find GEMINI_API_KEY without ever printing it.
Order: environment variable -> --env-file / DOODLE_ENV_FILE -> ./.env -> project .env.
Only the key's presence is ever reported, never its value."""
import os, re

def _from_file(p):
    try:
        with open(p, "rb") as f: data = f.read(200_000)
    except OSError:
        return ""
    m = re.search(rb"GEMINI_API_KEY\s*=\s*['\"]?([A-Za-z0-9_\-\.]+)", data)
    return m.group(1).decode() if m else ""

def load_key(extra_files=()):
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    if k: return k
    cands = list(extra_files)
    if os.environ.get("DOODLE_ENV_FILE"): cands.append(os.environ["DOODLE_ENV_FILE"])
    cands += [".env"]
    for p in cands:
        k = _from_file(p)
        if k: return k
    return ""

def redact(s, key):
    return s.replace(key, "***") if key else s
