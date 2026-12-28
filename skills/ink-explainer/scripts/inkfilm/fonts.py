"""Fetch only the glyphs a film uses. The fonts are on Google Fonts under the SIL Open Font License."""
import json
import os
import re
import urllib.parse
import urllib.request

from fontTools.merge import Merger
from fontTools.ttLib import TTFont

FONTS = {"serif": ("Noto Serif TC:wght@900", "NotoSerifTC.ttf"), "sans": ("Noto Sans TC:wght@800", "NotoSansTC.ttf"), "kai": ("LXGW WenKai TC:wght@700", "LXGWWenKaiTC.ttf")}
ALWAYS = "0123456789:.,%!?！？：，。、；「」『』（）～…≠=+-×/→$@_#& ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8"}), timeout=60).read()


def fetch(film):
    d = os.path.join(film.build, "fonts")
    os.makedirs(d, exist_ok=True)
    stamp = os.path.join(d, "glyphs.json")
    from .props import EXTRA                                     # words drawn inside the built-in props
    want = set(film.all_text() + ALWAYS + EXTRA) - set("\n\r\t")
    have = set(json.load(open(stamp, encoding="utf8"))) if os.path.exists(stamp) else set()
    if not (want <= have and all(os.path.exists(os.path.join(d, f)) for _, f in FONTS.values())):
        want = "".join(sorted(want | have))
        for family, name in FONTS.values():
            parts = []
            for i in range(0, len(want), 300):                   # long requests are refused, so ask in parts and merge
                css = get("https://fonts.googleapis.com/css2?family=" + family.replace(" ", "+") + "&text=" + urllib.parse.quote(want[i:i + 300])).decode()
                url = re.search(r"url\((.*?)\)", css)
                if url:
                    p = os.path.join(d, f".{i}_{name}")
                    with open(p, "wb") as f:
                        f.write(get(url[1]))
                    parts.append(p)
            if len(parts) > 1:
                Merger().merge(parts).save(os.path.join(d, name))
                for p in parts:
                    os.unlink(p)
            else:
                os.replace(parts[0], os.path.join(d, name))
        with open(stamp, "w", encoding="utf8") as f:
            json.dump(want, f)
    maps = [TTFont(os.path.join(d, f)).getBestCmap() for _, f in FONTS.values()]
    lost = "".join(sorted({c for c in film.all_text() if c.strip() and not all(ord(c) in m for m in maps)}))
    if lost:
        print(f"  note: the fonts cannot draw {lost!r}: use another word or draw it as a prop")
    return lost
