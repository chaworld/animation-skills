#!/usr/bin/env python3
"""List characters your font cannot draw (they render as boxes). Pass any text files: script.json, draw_assets.py ...
  python3 glyph_check.py script.json draw_assets.py"""
import os, sys
from fontTools.ttLib import TTCollection, TTFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import font as find_font
font = find_font()
f = TTCollection(font)[0] if font.endswith(".ttc") else TTFont(font); cm = f.getBestCmap()
txt = "".join(open(p, encoding="utf-8").read() for p in sys.argv[1:])
miss = sorted({c for c in txt if ord(c) > 127 and ord(c) not in cm})
print("missing glyphs:", miss if miss else "none")
sys.exit(1 if miss else 0)
