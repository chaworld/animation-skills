"""Everything people read: the two-line headline, the running caption, tags with a pointer, speech bubbles, footnotes, the progress bar."""
import difflib
import os
import re

import skia

from .pen import COLORS, CREAM, INK, NIGHT, PAPER, W, box, brush, clamp, curve, group, ink, lerp, line, out, poly, rgb, smooth

FACES = {}


def load(folder):
    from .fonts import FONTS
    for k, (_, name) in FONTS.items():
        FACES[k] = skia.Typeface.MakeFromFile(os.path.join(folder, name))


def width(s, size, face="kai"):
    f = skia.Font(FACES[face], size)
    return sum(f.getWidths(f.textToGlyphs(s)))


def text(c, s, x, y, size, col=INK, face="kai", align=0.5, a=1.0, blur=0):
    """align 0 left, .5 centre, 1 right; y is the baseline. Faces: serif headline, sans captions and tags, kai handwriting"""
    f = skia.Font(FACES[face], size)
    f.setSubpixel(True)
    w = sum(f.getWidths(f.textToGlyphs(s)))
    c.drawString(s, x - w * align, y, f, brush(rgb(col, a), blur=blur))
    return w


def write(c, s, x, y, size, k, col=INK, face="kai", align=0.0, a=1.0):
    """as if written by hand: one letter after the other while k goes from 0 to 1"""
    if k <= 0:
        return
    f = skia.Font(FACES[face], size)
    f.setSubpixel(True)
    ws = f.getWidths(f.textToGlyphs(s))
    n, q = len(s) * clamp(k), x - sum(ws) * align
    for j, (ch, cw) in enumerate(zip(s, ws)):
        seen = clamp(n - j)
        if seen > 0.02:
            c.drawString(ch, q, y + (1 - seen) * 6, f, brush(rgb(col, a * seen)))
        q += cw


def when(show, say, on):
    """the second at which each character of the written line is spoken, matched to the spoken characters"""
    a, b = [c.lower() for c in show], [c.lower() for c in say]
    at = [None] * len(a)
    for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(m.size):
            at[m.a + k] = on[min(m.b + k, len(on) - 1)]
    for i in range(len(at) - 2, -1, -1):                         # letters that are not spoken appear with the next one that is
        at[i] = at[i + 1] if at[i] is None else at[i]
    last = on[0]
    for i in range(len(at)):
        at[i] = last = last if at[i] is None else at[i]
    return at


END = re.compile(r"[，。：；、,;:.]+$")


def phrases(l):
    """[(phrase with [key] marks, start, end)] of one line, for the caption"""
    sub = l.get("sub") or l["say"]
    parts = [q.strip() for q in sub.split("|")] if "|" in sub else [q for q in re.findall(r"(?:\[[^\]]*\]|[^，。！？；：!?;\[])+[，。！？；：!?;」』”]*", sub)]
    parts = [q for q in parts if any(ch.isalnum() for ch in q)]
    flat = lambda s: [ch for ch in s if ch.isalnum()]
    times, i, got = when(flat("".join(parts)), flat(l["say"]), l["_on"]), 0, []
    for q in parts:
        got.append([END.sub("", q.replace("，]", "]").replace("。]", "]")), times[min(i, len(times) - 1)]])
        i += len(flat(q))
    return [(q, a, got[k + 1][1] if k + 1 < len(got) else l["_z"]) for k, (q, a) in enumerate(got)]


def pieces(s):
    return [(m[1], True) if m[1] else (m[2], False) for m in re.finditer(r"\[(.+?)\]|([^\[\]]+)", s)]


def balance(s):
    """a phrase too long for one row, cut near the middle"""
    marks, plain = [], ""
    for q, key in pieces(s):
        marks += [key] * len(q)
        plain += q
    mid = min(range(1, len(plain)), key=lambda i: abs(i - len(plain) / 2) + (6 if plain[i - 1].isascii() and plain[i].isascii() and plain[i] != " " else 0) + (4 if marks[i - 1] and marks[i] else 0))
    rows = []
    for a, z in ((0, mid), (mid, len(plain))):
        r = ""
        for i in range(a, z):
            if marks[i] and (i == a or not marks[i - 1]):
                r += "["
            r += plain[i]
            if marks[i] and (i == z - 1 or not marks[i + 1]):
                r += "]"
        rows.append(r.strip())
    return rows


def caption(c, s, t, start, night, y=1412, size=62):
    """one phrase at a time, key words in gold. Returns its box"""
    measure = lambda q, z: sum(width(w, z, "sans") for w, _ in pieces(q))
    rows, z = [s], min(size, size * 900 / max(1, measure(s, size)))
    if z < 48:
        rows = balance(s)
        z = min(56, *(56 * 900 / max(1, measure(r, 56)) for r in rows))
    k, h = out(t, start - 0.06, 0.18), z * 1.3 * len(rows)
    w = max(measure(r, z) for r in rows)
    with group(c, W / 2, y, 0, 0.94 + 0.06 * k, k):
        if not night:
            ink(c, box(-w / 2 - 28, -h / 2 - 10, w + 56, h + 20, 14), (40, 58, 64), 0, 60, amp=1.4, shade=0, off=(0, 0))
        for i, r in enumerate(rows):
            x, yy = -measure(r, z) / 2, z * 0.36 + (i - (len(rows) - 1) / 2) * z * 1.28
            for q, key in pieces(r):
                if night:
                    text(c, q, x, yy + 3, z, (0, 0, 0), "sans", 0, 0.55, 6)
                x += text(c, q, x, yy, z, COLORS["gold"] if key else CREAM, "sans", 0)
    return (W / 2 - w / 2 - 28, y - h / 2 - 10, W / 2 + w / 2 + 28, y + h / 2 + 10)


def headline(c, rows, t, a, night, still=False):
    """two big serif rows; the second one carries the weight. Returns their box"""
    z = min(78, *(78 * 940 / max(1, width(r, 78, "serif")) for r in rows))
    col, at, y = CREAM if night else INK, a + 0.10, 300
    for i, r in enumerate(rows):
        d = 0.034 * len(r) + 0.12
        k = 1.0 if still else clamp((t - at) / d)
        if i == len(rows) - 1:                                   # a marker stroke on paper, a gold underline at night
            q, w = 1.0 if still else smooth(t, at + 0.2, 0.5), width(r, z, "serif")
            if q > 0.01 and night:
                line(c, [(70, y + z * 0.30), (70 + w * q, y + z * 0.30)], 5, 77, col=COLORS["gold"], a=0.9)
            elif q > 0.01:
                c.drawPath(poly([(62, y - z * 0.30), (70 + (w + 14) * q, y - z * 0.33), (70 + (w + 14) * q, y + z * 0.12), (64, y + z * 0.14)]), brush(rgb((240, 186, 116), 0.62)))
        write(c, r, 70, y, z, k, COLORS["gold"] if night and i == len(rows) - 1 and i else col, "serif")
        at, y = at + 0.034 * len(r), y + z * 1.32
    return (70, 300 - z, 70 + max(width(r, z, "serif") for r in rows), y - z)


def header(c, t, brand, chapters, current, night):
    """name, chapter and a progress bar cut into chapters: viewers see how much is left"""
    col, back = (CREAM, NIGHT) if night else (INK, PAPER)
    x = 70
    if brand:
        c.drawRoundRect(skia.Rect.MakeXYWH(x, 127, 46, 46), 12, 12, brush(rgb(col)))
        text(c, brand[0], x + 23, 163, 34, back, "serif")
        text(c, brand, x + 60, 163, 38, col, "sans", 0)
    text(c, current, 1010, 162, 34, col, "sans", 1)
    n, g = len(chapters), 10
    w = (940 - g * (n - 1)) / n
    for i, (a, z) in enumerate(chapters):
        x0, k = x + i * (w + g), clamp((t - a) / (z - a))
        c.drawRoundRect(skia.Rect.MakeXYWH(x0, 200, w, 7), 3.5, 3.5, brush(rgb(col, 0.20)))
        if k > 0:
            c.drawRoundRect(skia.Rect.MakeXYWH(x0, 200, max(7, w * k), 7), 3.5, 3.5, brush(rgb(COLORS["gold"] if night else COLORS["orange"])))


def footnote(c, rows, t, a, night):
    """where a fact comes from, small at the lower left"""
    k = smooth(t, a, 0.5)
    if k < 0.01:
        return None
    col, h = CREAM if night else INK, len(rows) * 42 + 18
    z = min(28, *(28 * 880 / max(1, width(r, 28, "sans")) for r in rows))
    c.drawRect(skia.Rect.MakeXYWH(70, 1500, 5, h), brush(rgb(COLORS["gold"] if night else COLORS["orange"], k)))
    for i, s in enumerate(rows):
        text(c, s, 92, 1535 + i * 42, z, col, "sans", 0, k * (0.86 if i == 0 else 0.74))
    return (70, 1500, 92 + max(width(r, z, "sans") for r in rows), 1500 + h)


def tag(c, s, x, y, k=1.0, size=46, fill=CREAM, to=None, seed=5):
    """a small sign; "to" is the point its line runs to. Returns its box"""
    if k <= 0.01:
        return None
    rows = s.split("|")
    tw, h = max(width(r, size, "sans") for r in rows) + 44, size * (1.25 * len(rows) - 0.25) + 34
    col = CREAM if sum(fill) < 380 else INK
    if to:
        q = clamp(k * 1.6 - 0.3)
        ex, ey = lerp(x, to[0], q), lerp(y, to[1], q)
        line(c, [(x, y), (ex, ey)], 5, seed + 3)
        from .pen import bare
        c.drawCircle(ex, ey, 8, brush(rgb(bare())))
    with group(c, x, y, 0, k):
        ink(c, box(-tw / 2, -h / 2, tw, h, 14), fill, 5, seed, amp=1.6, shade=0, off=(0, 0))
        for i, r in enumerate(rows):
            text(c, r, 0, size * 0.36 + (i - (len(rows) - 1) / 2) * size * 1.25, size, col, "sans")
    return (x - tw / 2, y - h / 2, x + tw / 2, y + h / 2)


def bubble(c, s, x, y, k, tip, size=48, seed=9):
    """a speech bubble centred on (x, y) whose tail ends at tip (screen position). Returns its box"""
    if k <= 0.01:
        return None
    rows = s.split("|")
    tw, h = max(width(r, size, "kai") for r in rows) + 68, len(rows) * size * 1.28 + 52
    tx, ty = tip[0] - x, max(h / 2 + 24, min(tip[1] - y, h / 2 + 74))
    ax, e = clamp(tx / tw, -0.36, 0.36) * tw, h / 2
    with group(c, x, y, 0, k):
        tail = poly(curve([(ax - 20, e - 8), (ax + 4, e + 20), (clamp(tx, ax - 46, ax + 46), ty), (ax + 22, e + 6), (ax + 26, e - 8)], False))
        u = skia.Op(poly(box(-tw / 2, -h / 2, tw, h, min(46, h / 2))), tail, skia.PathOp.kUnion_PathOp)
        m = skia.PathMeasure(u, False)
        n = int(m.getLength() / 9)
        q = [m.getPosTan(m.getLength() * i / n)[0] for i in range(n)]
        ink(c, [(v.x(), v.y()) for v in q], CREAM, 5.5, seed, amp=1.2, shade=0, off=(2, 2))
        for i, r in enumerate(rows):
            text(c, r, 0, -h / 2 + 26 + size * (0.92 + i * 1.28), size, INK, "kai")
    return (x - tw / 2, y - h / 2, x + tw / 2, y + h / 2)


def closing(c, big, small, t, a):
    """the last card: one big line and up to two small ones"""
    k = smooth(t, a, 0.7)
    if k < 0.01:
        return None
    z = min(100, 100 * 900 / max(1, width(big, 100, "serif")))
    text(c, big, W / 2, 610, z, CREAM, "serif", 0.5, k)
    line(c, [(W / 2 - 100 * k, 650), (W / 2 + 100 * k, 650)], 4, 78, col=COLORS["gold"], a=k)
    for i, s in enumerate(small):
        text(c, s, W / 2, 716 + i * 56, min(42, 42 * 900 / max(1, width(s, 42, "sans"))), COLORS["gold"] if i == 0 else CREAM, "sans", 0.5, k * (1 if i == 0 else 0.85))
    return (90, 520, 990, 716 + 56 * len(small))


