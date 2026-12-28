"""Objects that only this film needs. Same rules as the built-in ones: draw around (0, 0), w and h are the size, defaults can change over time."""
import math

from inkfilm.pen import COLORS, CREAM, INK, brush, clamp, ell, glow, ink, line, mix, poly, rgb, wave
from inkfilm.props import prop
from inkfilm.words import text


@prop(760, 760, stands=False, hour=6.0, sun=1.0, numbers=0.0)
def sundial(c, p, t):
    """seen from above, north at the top. The sun goes east, south, west; the shadow of the stick points the other way"""
    a = (p["hour"] - 6) / 12 * math.pi
    ink(c, ell(0, 0, 232), COLORS["wood"], 8, 700, amp=2.4)
    ink(c, ell(0, 0, 196), CREAM, 5, 701, amp=1.4, shade=0.04)
    for i in range(13):
        b = math.pi + i / 12 * math.pi
        line(c, [(math.cos(b) * 166, math.sin(b) * 166), (math.cos(b) * 188, math.sin(b) * 188)], 5, 702 + i, col=INK)
    r, sx, sy = 120 + 46 * abs(math.cos(a)), -math.cos(a), -math.sin(a)       # long shadow in the morning and evening
    w = 13
    c.drawPath(poly([(-sy * w, sx * w), (sx * r - sy * 5, sy * r + sx * 5), (sx * r + sy * 5, sy * r - sx * 5), (sy * w, -sx * w)]), brush(rgb(COLORS["deep"], 0.85)))
    ink(c, ell(0, 0, 17), COLORS["orange"], 5.5, 720, amp=0.6)
    if p["numbers"] > 0:                                         # the shadow's path becomes a clock face
        for s, x, y in (("12", 0, -128), ("3", 136, 18), ("6", 0, 156), ("9", -136, 18)):
            text(c, s, x, y, 50, mix(CREAM, INK, clamp(p["numbers"])), "sans")
    if p["sun"] > 0:
        x, y = math.cos(a) * 320, math.sin(a) * 320
        glow(c, x, y, 150, 0.8 * p["sun"])
        ink(c, ell(x, y, 44), COLORS["amber"], 6, 730, amp=1, a=p["sun"])
        for i in range(8):
            b = i / 8 * math.tau + wave(t, 0.05)
            line(c, [(x + math.cos(b) * 58, y + math.sin(b) * 58), (x + math.cos(b) * 74, y + math.sin(b) * 74)], 6, 731 + i, col=COLORS["orange"], a=p["sun"])
