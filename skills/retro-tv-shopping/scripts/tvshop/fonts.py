"""Fetch only the glyphs a film uses. Every font is on Google Fonts under the SIL Open Font License."""
import json
import os
import re
import urllib.parse
import urllib.request

from fontTools.merge import Merger
from fontTools.ttLib import TTFont

FONTS = {                              # role: (Google Fonts family, file name)
    "han": ("Chiron Hei HK:wght@900", "ChironHeiHK.ttf"),
    "round": ("Baloo 2:wght@800", "Baloo2.ttf"),
    "serif": ("Noto Serif TC:wght@900", "NotoSerifTC.ttf"),
    "digital": ("WDXL Lubrifont TC", "WDXLLubrifontTC.ttf"),
}
ALWAYS = "0123456789:.,%!?！？：，。、；「」『』（）～…※×+-/→$ ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8"}), timeout=60).read()


def fetch(film):
    d = os.path.join(film.build, "fonts")
    os.makedirs(d, exist_ok=True)
    stamp = os.path.join(d, "glyphs.json")
    from .blender.labels import EXTRA                      # characters printed on 3D props
    want = "".join(sorted(set(film.all_text() + ALWAYS + EXTRA) - set("\n\r\t")))
    have = json.load(open(stamp)) if os.path.exists(stamp) else ""
    if set(want) <= set(have) and all(os.path.exists(os.path.join(d, f)) for _, f in FONTS.values()):
        return missing(film)
    want = "".join(sorted(set(want) | set(have)))
    for role, (family, name) in FONTS.items():
        text = "".join(c for c in want if ord(c) < 0x250) if role == "round" else want
        parts = []
        for i in range(0, len(text), 300):                 # long requests are refused, so ask in parts and merge
            css = get("https://fonts.googleapis.com/css2?family=" + family.replace(" ", "+") + "&text="
                      + urllib.parse.quote(text[i:i + 300])).decode()
            url = re.search(r"url\((.*?)\)", css)
            if url:
                p = os.path.join(d, f".{i}_{name}")
                open(p, "wb").write(get(url[1]))
                parts.append(p)
        if len(parts) > 1:
            Merger().merge(parts).save(os.path.join(d, name))
        else:
            os.replace(parts[0], os.path.join(d, name))
        for p in parts:
            if os.path.exists(p):
                os.unlink(p)
    json.dump(want, open(stamp, "w"))
    return missing(film)


def missing(film):
    """characters on screen that none of the fonts can draw"""
    d = os.path.join(film.build, "fonts")
    maps = [TTFont(os.path.join(d, f)).getBestCmap() for _, f in FONTS.values()]
    lost = "".join(sorted({c for c in film.all_text() if c.strip() and not any(ord(c) in m for m in maps[:2])}))
    if lost:
        print(f"  note: no glyph for {lost!r}: reword, or use a particle or a card instead of the symbol")
    return lost
