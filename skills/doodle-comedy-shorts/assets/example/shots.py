"""Shot specs for the example film. Each shot: (layers, camera keys).
Roles: 'key' = the item this moment is about (kept in focus, away from subtitles/characters),
'hint' = on-screen text cue (must stay fully on screen, out of the subtitle band), 'char', 'bg'."""
MOTH = ["moth0", "moth1"]

def spec(shot, h):
    st, en, cm, mid, fr, to = h.st, h.en, h.cm, h.mid, h.fr, h.to
    if shot == "room":
        return [Ly("room"), Ly("me_sit", "char"), Ly("desk")], [F(fr, 1.0, 180, 330), F(to, 1.15, 180, 320)]
    if shot == "found":   # pose swap at line start, sign pops on the key words, stamp lands at the end
        return [Ly("room"), Ly("me_fist", "char"), Ly("desk"), P("sign", cm(0), "key", ox=152, oy=211), P("stamp_found", en(0) - 4, ox=180, oy=150)], \
               [F(fr, 1.15, 180, 320), F(cm(0), 1.2, 170, 290), F(cm(0) + 1, 1.6, 155, 205, True), F(to, 1.65, 155, 205)]
    if shot == "card":    # punch-in on the joke word ('就是我' lands on 職稱：全部)
        return [Ly("card", "key", box=[60, 200, 300, 370]), P("h_all", cm(0))], \
               [F(fr, 1.3, 180, 285), F(cm(0), 1.35, 185, 290), F(cm(0) + 1, 1.6, 185, 300, True), F(to, 1.65, 185, 300)]
    if shot == "wallet":
        return [Ly("wallet", "key", box=[40, 276, 320, 454]), Ly(MOTH, every=3), P("h_zero", cm(0))], \
               [F(fr, 1.0, 180, 340), F(cm(0), 1.1, 180, 350), F(cm(0) + 1, 1.6, 180, 395, True), F(to, 1.65, 180, 395)]
    if shot == "bp":
        return [Ly("bp"), Ly("fan", "key"), Ly("book"), Ly("select"), P("title_inv", st(0) + 2, to=cm(0)), P("h_fan", cm(0) + 2), P("h_book", cm(0) + 8)], \
               [F(fr, 1.0, 180, 260), F(cm(0), 1.0, 180, 260), F(cm(0) + 1, 1.25, 180, 330, True), F(to, 1.3, 180, 330)]
    if shot == "test":
        return [Ly("bp"), Ly(["fan_on0", "fan_on1", "fan_on2"], "key", every=2), Ly(["book_flip0", "book_flip1", "book_flip2"], every=3)], \
               [F(fr, 1.3, 170, 340), F(to, 1.4, 170, 340)]
    if shot == "pages":   # same blank face while chaos happens; punch on the last word
        p = en(0) - 10
        return [Ly("bp"), Ly(["fan_on0", "fan_on1", "fan_on2"], every=2), Ly("me_stand", "char"), Ly(["pages0", "pages1", "pages2"], every=3), P("h_fast", p, "key")], \
               [F(fr, 1.1, 200, 320), F(p, 1.15, 205, 320), F(p + 1, 1.8, 245, 290, True), F(to, 1.85, 245, 290)]
    if shot == "ask":
        return [Ly("room"), Ly("me_front", "char"), P("q0", cm(0) + 4, "key"), P("q1", cm(0) + 10), P("q2", en(0) - 4)], \
               [F(fr, 1.5, 180, 300), F(to, 1.2, 180, 310)]
    raise ValueError(shot)
