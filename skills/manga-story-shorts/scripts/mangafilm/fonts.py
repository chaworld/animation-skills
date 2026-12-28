"""Fetch only the glyphs a film uses. The fonts are on Google Fonts under the SIL Open Font License."""
import json
import os
import re
import urllib.parse
import urllib.request

FONTS = {"text": ("Noto Serif TC:wght@800", "NotoSerifTC.ttf"), "sub": ("EB Garamond:wght@600", "EBGaramond.ttf")}
ALWAYS = "0123456789:.,%!?！？：，。、；「」『』（）～…—–-+'’“”\"&·/ ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8"}), timeout=60).read()


def fetch(story):
    from fontTools.merge import Merger
    from fontTools.ttLib import TTFont
    d = os.path.join(story.build, "fonts")
    os.makedirs(d, exist_ok=True)
    note, want = os.path.join(d, "glyphs.json"), set(story.texts() + ALWAYS) - set("\n\r\t")
    have = set(json.load(open(note, encoding="utf8"))) if os.path.exists(note) else set()
    if not (want <= have and all(os.path.exists(os.path.join(d, f)) for _, f in FONTS.values())):
        want = "".join(sorted(want | have))
        for key, (family, name) in FONTS.items():
            ask, parts = want if key == "text" else "".join(c for c in want if ord(c) < 0x2100), []
            for i in range(0, len(ask), 300):                    # long requests are refused, so ask in parts and merge
                css = get("https://fonts.googleapis.com/css2?family=" + family.replace(" ", "+") + "&text=" + urllib.parse.quote(ask[i:i + 300])).decode()
                url = re.search(r"url\((.*?)\)", css)
                if url:
                    parts.append(os.path.join(d, f".{i}_{name}"))
                    with open(parts[-1], "wb") as f:
                        f.write(get(url[1]))
            if len(parts) > 1:
                Merger().merge(parts).save(os.path.join(d, name))
                for p in parts:
                    os.unlink(p)
            else:
                os.replace(parts[0], os.path.join(d, name))
        with open(note, "w", encoding="utf8") as f:
            json.dump(want, f)
    drawn = TTFont(os.path.join(d, FONTS["text"][1])).getBestCmap()
    lost = "".join(sorted({c for c in story.texts() if c.strip() and ord(c) not in drawn}))
    if lost:
        print(f"  note: the font cannot draw {lost!r}: use another word")
    return lost


def path(story, key):
    return os.path.join(story.build, "fonts", FONTS[key][1])
