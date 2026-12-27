"""Assets for the example film. Run: python3 draw_assets.py <project>/public/img
Pattern: one PNG per layer, full 360x640 frame, drawn where it sits in the world."""
import math, random, sys, os
# doodle_lib lives in the skill's scripts/ folder: set DOODLE_SCRIPTS=<skill>/scripts when this file is copied elsewhere.
sys.path.insert(0, os.environ.get("DOODLE_SCRIPTS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from doodle_lib import *
set_outdir(sys.argv[1])

# room (night) with desk, books, lamp
im, d = canvas(WH); d.rectangle([0, 0, W, 470], fill=(246, 246, 246, 255)); line(d, [(0, 470), (W, 470)], seed=70)
rect(d, 228, 80, 318, 170, NAVY, seed=71); ell(d, 292, 108, 14, 14, YEL, w=0, seed=72); ell(d, 299, 103, 12, 12, NAVY, w=0, seed=73)
line(d, [(273, 80), (273, 170)], seed=74); line(d, [(228, 125), (318, 125)], seed=75); clock(d, 70, 120, 11, 58)
save(im, "room")
im, d = canvas()
poly(d, [(20, 420), (340, 420), (340, 436), (20, 436)], LG, seed=80); rect(d, 34, 436, 48, 560, GRY, seed=81); rect(d, 312, 436, 326, 560, GRY, seed=82)
y = 420
for i, c in enumerate([RED, BLU, GRN, YEL, ORG, BLU, RED]):
    rect(d, 228, y - 14, 290, y, c, w=2, seed=90 + i); y -= 14
line(d, [(70, 420), (70, 410)], w=6, seed=100); line(d, [(70, 410), (52, 350), (84, 318)], w=LW + 1, seed=101); poly(d, [(72, 312), (104, 300), (116, 330), (92, 336)], ORG, seed=102)
save(im, "desk")
person("me_sit", pose="sit"); person("me_fist", pose="fist"); person("me_stand", pose="stand", x=250); person("me_front", pose="front", mouth="o")
# sign + stamp
im, d = canvas(); poly(d, [(92, 190), (212, 186), (214, 232), (90, 236)], WH, seed=120); text(d, (152, 211), "防睡研發部", 20); save(im, "sign")
stamp("stamp_found", "成立", 180, 150, size=24, rot=-14)
# employee card
im, d = canvas((236, 236, 236, 255)); poly(d, [(60, 200), (300, 200), (300, 370), (60, 370)], WH, seed=140)
d.rectangle([62, 202, 298, 232], fill=BLU); text(d, (180, 217), "防睡研發部　員工證", 16, fill=WH)
rect(d, 76, 246, 146, 330, (255, 245, 215, 255), w=2, seed=141); im.alpha_composite(portrait(person(pose="front"), 60), (81, 258))
text(d, (160, 256), "姓名：我", 15, anchor="lm"); text(d, (160, 284), "工號：001", 15, anchor="lm"); text(d, (160, 312), "職稱：全部", 15, anchor="lm")
save(im, "card")
hint("h_all", "(全部都是我)", 210, 352, 16, RED, circle=(210, 312, 56, 15))
# wallet + moth + $0
im, d = canvas(WH)
for x0 in (40, 182):
    poly(d, [(x0, 280), (x0 + 138, 280), (x0 + 138, 450), (x0, 450)], BRN, seed=170 + x0)
    for i in range(3): poly(d, [(x0 + 14, 300 + i * 34), (x0 + 124, 300 + i * 34), (x0 + 124, 326 + i * 34), (x0 + 14, 326 + i * 34)], (110, 68, 32, 255), w=2, seed=175 + x0 + i)
line(d, [(180, 276), (180, 454)], w=4, seed=179); save(im, "wallet")
for k in range(2):
    im, d = canvas(); x, y = 200, 190
    wing = [(x, y), (x - 34, y - 26), (x - 30, y + 6)] if k == 0 else [(x, y), (x - 32, y + 18), (x - 8, y + 22)]
    poly(d, wing, LG, seed=180); poly(d, [(2 * x - px, py) for px, py in wing], LG, seed=181); ell(d, x, y + 4, 6, 12, GRY, seed=184)
    save(im, f"moth{k}")
hint("h_zero", "$0", 180, 400, 64, RED)
# blueprint: fan + book
def fan(d, x, y, blade=0):
    rect(d, x - 6, y + 30, x + 6, y + 100, GRY, seed=200); poly(d, [(x - 34, y + 100), (x + 34, y + 100), (x + 40, y + 114), (x - 40, y + 114)], BLU, seed=201)
    ell(d, x, y, 44, 44, (230, 240, 255, 255), seed=202)
    for i in range(3):
        a = math.radians(i * 120 + blade); poly(d, [(x, y), (x + 38 * math.cos(a - .35), y + 38 * math.sin(a - .35)), (x + 40 * math.cos(a + .15), y + 40 * math.sin(a + .15))], BLU, w=2, seed=203 + i)
    ell(d, x, y, 7, 7, WH, w=2, seed=207)
def book(d, x, y, flip=0):
    poly(d, [(x - 70, y), (x, y + 10), (x + 70, y), (x + 70, y + 60), (x, y + 70), (x - 70, y + 60)], WH, seed=220); line(d, [(x, y + 10), (x, y + 70)], seed=221)
    if flip: poly(d, [(x, y + 10), (x + 20, y - 30 - flip * 6), (x + 60, y - 34 - flip * 6), (x + 40, y + 6)], WH, w=2, seed=230 + flip)
im, d = canvas(WH); grid(d); poly(d, [(10, 430), (350, 430), (350, 444), (10, 444)], LG, seed=230); save(im, "bp")
im, d = canvas(); fan(d, 95, 320); save(im, "fan")
for k in range(3):
    im, d = canvas(); fan(d, 95, 320, blade=k * 40)
    for j in range(3): line(d, [(150 + (k * 7 + j * 5) % 14, 300 + j * 24), (175 + (k * 7 + j * 5) % 14, 296 + j * 24), (200 + (k * 7 + j * 5) % 14, 300 + j * 24)], w=2, seed=250 + j)
    save(im, f"fan_on{k}")
im, d = canvas(); book(d, 250, 362); save(im, "book")
for k in range(3): im, d = canvas(); book(d, 250, 362, flip=k + 1); save(im, f"book_flip{k}")
im, d = canvas()
for xx in range(45, 150, 8): d.rectangle([xx, 264, xx + 3, 265], fill=(80, 80, 80, 255)); d.rectangle([xx, 440, xx + 3, 441], fill=(80, 80, 80, 255))
for yy in range(264, 440, 8): d.rectangle([45, yy, 46, yy + 3], fill=(80, 80, 80, 255)); d.rectangle([148, yy, 149, yy + 3], fill=(80, 80, 80, 255))
save(im, "select")   # leftover edit-app selection box: a cheap-look gag
card("title_inv", "發明 No.1", "自動翻頁課本")
hint("h_fan", "電風扇（家裡拿的）", 150, 236, 15, BLU, arrow=(120, 246, 100, 276))
hint("h_book", "課本", 290, 300, 17, BLU, arrow=(286, 312, 266, 344))
for k in range(3):
    im, d = canvas(); r = random.Random(300 + k)
    for j in range(8):
        px, py = r.uniform(30, 320), r.uniform(80, 400)
        poly(d, [(px - 18, py - 24), (px + 18, py - 26), (px + 20, py + 22), (px - 16, py + 24)], WH, w=2, seed=310 + j + k * 10)
    save(im, f"pages{k}")
hint("h_fast", "比我讀得還快", 250, 210, 18, RED)
for i, (qx, qy, sz) in enumerate([(110, 250, 48), (255, 240, 56), (215, 180, 40)]): hint(f"q{i}", "?", qx, qy, sz, RED)
print("assets ok")
