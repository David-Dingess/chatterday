"""The soccer field's own kit, for scripts/basement/soccer.py (a file starting with _ is not a fit-out: the basement
script skips it). Each function returns a canvas of its own (mc.Cv) drawn in the house style, lit from the top left,
a lit edge and a shaded one on every part, the outline put on when it is placed; the ball is a sheet for the page.

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here."""
import math

mc = rgb = mix = shade = tint = Mat = Cv = rows = ellipse = hsh = noise = None


def setup(m):
    global mc, rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise
    mc = m
    rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise = m.rgb, m.mix, m.shade, m.tint, m.Mat, m.Cv, m.rows, m.ellipse, m.hsh, m.noise


def line(c, x0, y0, x1, y1, col, every=1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(0, int(n) + 1, every):
        c.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), col)


def tones(base, k=0.16):
    """Five tones of one colour, darkest first."""
    b = rgb(base) if isinstance(base, str) else base
    return [shade(b, 2.4 * k), shade(b, k), b, tint(b, k), tint(b, 2.2 * k)]


RED, BLUE = '#d8302c', '#2f62d8'                  # the two sides (client/src/basement/soccer-logic.ts TEAM_COLOURS)


# ══════════ the goals (drawn by soccer.py itself: they are planes and lines on the scene) ══════════


# ══════════ the clubhouse (changing rooms) ══════════

def pavilion(w=112, h=62):
    """The clubhouse: a single storey of red brick under a slate roof whose slope we see, a white fascia with the club's
    name, a green door (CHANGING), two windows with their blinds half down, a clock in the gable, a hose reel and a
    drain pipe. Its foot is the bottom row. Returns it, the windows ([x, y, w, h] each) and the lamp by the door."""
    c = Cv(w, h)
    roof_h = 22
    slate = tones('#4a5466', 0.14)
    for y in range(0, roof_h):
        t = y / roof_h
        inset = round(10 * (1 - t))
        for x in range(inset, w - inset):
            k = 2
            if (y // 3) % 2 == 0 and (x + (y // 3) * 5) % 9 == 0:
                k = 1                                                       # the joints between slates
            elif y % 3 == 0:
                k = 1
            elif y % 3 == 1:
                k = 3
            if x < inset + 2:
                k = min(4, k + 1)
            if x > w - inset - 3:
                k = 0
            if hsh(x // 9, y // 3, 701) % 11 == 0 and y % 3 == 2:
                k = max(0, k - 1)                                           # an odd slate a shade darker
            c.px(x, y, slate[k])
    c.rect(10, 0, w - 11, 0, slate[4])                                      # the ridge, lit
    # a clock in a little gable over the door
    cx = w // 2
    c.part(ellipse(cx, 9, 5.5, 5.5), Mat('#f4f1e6', hi='#ffffff', lo='#b8b4a6'), hi='tl', lo='rb')
    c.rect(cx, 5, cx, 9, rgb('#22222a')); c.rect(cx, 9, cx + 3, 9, rgb('#22222a'))
    for a in range(12):
        c.px(round(cx + 4.3 * math.cos(a * math.pi / 6)), round(9 + 4.3 * math.sin(a * math.pi / 6)), rgb('#6a6e78'))
    # the fascia board with the club's name
    c.part(rows(0, roof_h, w - 1, roof_h + 7), Mat('#f2efe6', hi='#ffffff', lo='#b8b4a8'), hi='t', lo='b')
    # (its own G, open-mouthed with its bar showing: the house font's closed G reads as a 6 at this size)
    name = 'CITY FC'
    nw = mc.sign_width(name)
    G = '01111 10000 10000 10011 10001 10001 01110'.split()

    def letters(x0, y0, col):
        x = x0
        for ch in name:
            if ch == 'G':
                for r, line_ in enumerate(G):
                    for i, b in enumerate(line_):
                        if b == '1':
                            c.px(x + i, y0 + r, col)
                x += 6
            else:
                mc.sign(c, x, y0, ch, 1, col)
                x += mc.sign_width(ch) + 1
    letters((w - nw) // 2 + 1, roof_h + 1, rgb('#9a1e1a'))
    letters((w - nw) // 2, roof_h + 0, rgb('#d8302c'))
    # the brick wall
    brick = tones('#a4503a', 0.12)
    for y in range(roof_h + 8, h):
        r = (y - roof_h - 8) // 4
        for x in range(0, w):
            off = 4 if r % 2 else 0
            bxx, byy = (x + off) % 9, (y - roof_h - 8) % 4
            if byy == 3 or bxx == 8:
                col = rgb('#c8b8a0') if byy == 3 else rgb('#b8a890')
            else:
                col = brick[2 + (hsh((x + off) // 9, r, 702) % 3 - 1)]
                if byy == 0:
                    col = tint(col, 0.08)
            if y < roof_h + 11:
                col = shade(col, 0.3 - 0.08 * (y - roof_h - 8))              # under the eaves
            if x < 2:
                col = tint(col, 0.1)
            elif x > w - 3:
                col = shade(col, 0.2)
            c.px(x, y, col)
    # the door, in the middle: green, with a push plate and a sign over it
    dx0, dx1, dy0 = cx - 9, cx + 9, h - 26
    c.part(rows(dx0 - 2, dy0 - 2, dx1 + 2, h - 1), Mat('#e8e4d8', hi='#ffffff', lo='#9a968a'), hi='tl', lo='rb')
    door = Mat('#2e6a44', hi='#4a9a64', lo='#163a26')
    c.part(rows(dx0, dy0, dx1, h - 1), door, hi='tl', lo='rb')
    c.rect(cx, dy0, cx, h - 1, door.lo)
    for (x0, x1) in ((dx0 + 2, cx - 2), (cx + 2, dx1 - 2)):
        c.rect(x0, dy0 + 3, x1, dy0 + 8, shade(door.base, 0.15)); c.rect(x0, dy0 + 3, x1, dy0 + 3, door.lo)
        c.rect(x0, dy0 + 12, x1, h - 4, shade(door.base, 0.15)); c.rect(x0, dy0 + 12, x1, dy0 + 12, door.lo)
    c.rect(cx - 4, dy0 + 10, cx - 2, dy0 + 11, rgb('#d8d8d0')); c.rect(cx + 2, dy0 + 10, cx + 4, dy0 + 11, rgb('#d8d8d0'))
    # windows each side: white frames, four panes, blinds half down, a sill
    wins = []
    for wx in (8, w - 34):
        wy = h - 30
        c.part(rows(wx - 1, wy - 1, wx + 26, wy + 15), Mat('#f2efe6', hi='#ffffff', lo='#b8b4a8'), hi='tl', lo='rb')
        for y in range(wy, wy + 15):
            for x in range(wx, wx + 26):
                t = (x - wx + (y - wy)) / 40
                col = mix(rgb('#9ec8dc'), rgb('#4a7088'), t)
                if y < wy + 6:
                    col = rgb('#e8dcb8') if (y - wy) % 2 else rgb('#d6c8a0')    # the blind
                if (x - wx) % 13 == 12 or (y - wy) == 7:
                    col = rgb('#f2efe6')
                c.px(x, y, col)
        c.px(wx + 3, wy + 9, rgb('#ffffff')); c.px(wx + 4, wy + 8, rgb('#ffffff'))
        c.part(rows(wx - 2, wy + 15, wx + 27, wy + 16), Mat('#d6d2c6', hi='#f4f2ea', lo='#8a867a'), hi='t', lo='b')
        wins.append([wx, wy, 26, 15])
    # a lamp over the door, a drain pipe down the right, a hose reel on the left wall
    c.part(rows(cx - 2, dy0 - 6, cx + 2, dy0 - 3), Mat('#2a2c32', hi='#5a5e68', lo='#141418'), hi='t', lo='b')
    c.rect(cx - 1, dy0 - 3, cx + 1, dy0 - 3, rgb('#fff2c0'))
    pipe = Mat('#5a5e68', hi='#8a8e96', lo='#2a2c32')
    c.part(rows(w - 6, roof_h + 4, w - 5, h - 2), pipe, hi='l', lo='r')
    c.rect(w - 8, h - 2, w - 4, h - 1, pipe.lo)
    hose = Mat('#2e8a3a', hi='#5aba5a', lo='#1a5022')
    c.part(ellipse(40, h - 9, 4.5, 4.5), hose, hi='tl', lo='rb')
    c.part(ellipse(40, h - 9, 1.5, 1.5), Mat('#d8d8d0'), hi='', lo='')
    return c, wins, (cx, dy0 - 3)


# ══════════ the stand ══════════

def bucket_seat(col):
    """A moulded plastic seat bolted to the terrace, seen from in front and a little above: its rounded back, lit along
    the rim and down its left, a rib across it, the pan in front catching the light, the steel bracket under. 12 wide,
    14 tall; its foot (the bracket on the tread) is the bottom row."""
    c = Cv(12, 14)
    b = tones(col, 0.16)
    m = Mat(b[2], hi=b[4], lo=b[0])
    c.part([(0, 3, 8), (1, 1, 10)] + rows(1, 2, 10, 7) + [(8, 2, 9)], m, hi='tl', lo='rb')      # the back
    c.rect(3, 4, 8, 4, b[1]); c.rect(3, 5, 8, 5, b[3])                                         # a rib across it
    c.part(rows(0, 8, 11, 10), Mat(b[3], hi=tint(b[4], 0.2), lo=b[1]), hi='t', lo='b')         # the pan
    c.rect(1, 11, 10, 11, shade(b[0], 0.3))
    c.part(rows(5, 12, 6, 13), Mat('#8a8e96', hi='#c8ccd2', lo='#4a4e56'), hi='l', lo='r')    # the bracket
    return c


# ══════════ the scoreboard ══════════

SCORE_W, SCORE_H = 118, 64


def scoreboard():
    """The scoreboard on two legs: a black board in a white frame under a little hood with its lamp, the club's crest
    in the middle of its head, HOME over a red plate and AWAY over a blue one (the page writes the two scores in their
    panels), and a strip under them for the clock. Returns it, the panels for the two scores and the clock ([x, y, w,
    h], from its top-left), and the hood's lamp."""
    w, h = SCORE_W, SCORE_H
    c = Cv(w, h)
    steel = Mat('#9aa0a8', hi='#d6dae0', lo='#5a5e68')
    for lx in (16, w - 19):
        c.part(rows(lx, 44, lx + 2, h - 2), steel, hi='l', lo='r')
        c.part(rows(lx - 2, h - 3, lx + 4, h - 1), Mat('#a8a59c', hi='#cfccc3', lo='#77746c'), hi='t', lo='rb')
    for yy in range(48, h - 4, 5):                                                  # a ladder up the left leg
        c.rect(20, yy, 22, yy, steel.lo)
    c.rect(22, 46, 22, h - 4, steel.lo)
    c.part(rows(0, 5, w - 1, 46), Mat('#f2efe6', hi='#ffffff', lo='#b8b4a8'), hi='tl', lo='rb')
    dark = Mat('#16181e', hi='#2e323c', lo='#08090c')
    c.part(rows(2, 7, w - 3, 44), dark, hi='tl', lo='rb')
    # HOME and AWAY
    for (txt, x0, col) in (('HOME', 6, RED), ('AWAY', w - 6 - mc.sign_width('AWAY'), BLUE)):
        mc.sign(c, x0, 10, txt, 1, rgb('#f4f1e6'))
        c.rect(x0, 18, x0 + mc.sign_width(txt) - 1, 18, rgb(col))
    # the crest in the middle: a shield in red and blue halves, a ball on it
    sx = w // 2
    for y in range(9, 20):
        half = 6 if y < 16 else 6 - (y - 15) * 1.4
        for x in range(round(sx - half), round(sx + half) + 1):
            col = rgb(RED) if x < sx else rgb(BLUE)
            if y == 9:
                col = tint(col, 0.3)
            c.px(x, y, col)
    c.part(ellipse(sx, 13.5, 2.6, 2.6), Mat('#f4f4ee', hi='#ffffff', lo='#a8a8a0'), hi='tl', lo='rb')
    c.px(sx, 13, rgb('#22222a')); c.px(sx + 1, 14, rgb('#22222a'))
    # the score panels and the clock strip (the page writes in them)
    panels = []
    for x0 in (6, w - 42):
        c.part(rows(x0, 21, x0 + 35, 35), Mat('#050608', hi='#1a1c22', lo='#000000'), hi='tl', lo='rb')
        panels.append([x0 + 1, 22, 34, 13])
    c.part(rows(sx - 14, 23, sx + 13, 33), Mat('#050608', hi='#1a1c22', lo='#000000'), hi='tl', lo='rb')
    c.part(rows(6, 37, w - 7, 42), Mat('#050608', hi='#1a1c22', lo='#000000'), hi='tl', lo='rb')
    clock = [sx - 13, 24, 26, 9]
    strip = [7, 37, w - 14, 5]
    # the hood, and its lamp
    c.part(rows(4, 0, w - 5, 4), Mat('#3a3d46', hi='#6a6e78', lo='#1a1c22'), hi='t', lo='b')
    c.part(rows(w // 2 - 5, 3, w // 2 + 4, 6), Mat('#2a2c32', hi='#5a5e68', lo='#141418'), hi='t', lo='b')
    c.rect(w // 2 - 4, 6, w // 2 + 3, 6, rgb('#fff6d8'))
    return c, panels, clock, strip, (w // 2, 6)


# ══════════ by the touchline ══════════

def bib_crate(col):
    """A plastic crate of training bibs in one side's colour: a mesh crate seen from above and in front, the bibs
    folded in it, one hung over its side. 22 wide, 16 tall."""
    c = Cv(22, 16)
    crate = Mat('#3a3d46', hi='#6a6e78', lo='#1a1c22')
    b = tones(col, 0.16)
    c.part(rows(0, 3, 21, 15), crate, hi='tl', lo='rb')
    for x in range(2, 20, 3):                                                       # the crate's slots
        c.rect(x, 9, x, 13, rgb('#14161a'))
    c.rect(1, 3, 20, 3, crate.hi)
    for k, (x0, y0) in enumerate(((2, 0), (8, 1), (13, 0), (4, 4), (10, 4))):        # folded bibs heaped in it
        c.part(rows(x0, y0, x0 + 6, y0 + 3), Mat(b[2], hi=b[4], lo=b[1]), hi='tl', lo='rb')
        c.rect(x0 + 1, y0 + 1, x0 + 5, y0 + 1, b[3])
    c.part(rows(15, 4, 19, 12), Mat(b[2], hi=b[4], lo=b[0]), hi='tl', lo='rb')      # one over the side
    c.rect(16, 10, 18, 10, b[1])
    return c


def ball_bag():
    """A net bag of spare balls, slumped on the grass: five balls in a string mesh, the drawstring tied off. 20 by 15."""
    c = Cv(20, 15)
    for (bx, by) in ((4, 9), (10, 10), (15, 9), (7, 5), (12, 5)):
        ball_px(c, bx, by, 3.2, (bx * 7 + by) % 5)
    for y in range(1, 15):
        for x in range(0, 20):
            if c.get(x, y) and ((x + y) % 4 == 0 or (x - y) % 4 == 0):
                c.px(x, y, rgb('#2a2c32'))
    line(c, 10, 0, 9, 3, rgb('#e8e2c0')); line(c, 10, 0, 12, 2, rgb('#e8e2c0'))
    return c


def cone(col='#f07a1e'):
    """A training cone: a low flat disc cone, seen from above and in front. 9 by 5."""
    c = Cv(9, 5)
    o = tones(col, 0.16)
    c.part([(0, 3, 5), (1, 2, 6), (2, 1, 7), (3, 0, 8), (4, 0, 8)], Mat(o[2], hi=o[4], lo=o[0]), hi='tl', lo='b')
    c.rect(3, 1, 5, 1, rgb('#1a1c22'))
    return c


def kit_bag(col):
    """A holdall on the ground by the bench, in one side's colour, a white stripe and a strap. 20 by 9."""
    c = Cv(20, 9)
    b = tones(col, 0.16)
    c.part([(0, 3, 16), (1, 1, 18)] + rows(0, 2, 19, 8), Mat(b[2], hi=b[4], lo=b[0]), hi='tl', lo='rb')
    c.rect(1, 5, 18, 5, rgb('#f4f4ee'))
    line(c, 5, 1, 9, -1, b[1]); line(c, 9, -1, 14, 1, b[1])
    c.rect(18, 3, 19, 6, b[1])
    return c


def bottles(col):
    """A carrier of six squeeze bottles in one side's colour. 14 by 13."""
    c = Cv(14, 13)
    crate = Mat('#2a2c32', hi='#5a5e68', lo='#141418')
    b = tones(col, 0.16)
    for k in range(3):
        x = 1 + k * 4
        c.part(rows(x, 1, x + 2, 9), Mat(b[2], hi=b[4], lo=b[0]), hi='l', lo='r')
        c.rect(x + 1, 0, x + 1, 0, rgb('#f4f4ee'))
    c.part(rows(0, 7, 13, 12), crate, hi='t', lo='rb')
    return c


def orange_table(bare=False):
    """Half-time: a folding table with a tray of orange quarters and a stack of cups, beside the water cooler (bare: in
    winter, the tray put away, the cups left). 30 by 20."""
    c = Cv(30, 20)
    leg = Mat('#5a5e68', hi='#9aa0a8', lo='#3a3d46')
    for (x0, x1) in ((3, 6), (26, 23)):
        line(c, x0, 19, x1, 8, leg.lo); line(c, x0 + 1, 19, x1 + 1, 8, leg.base)
    c.part(rows(0, 5, 29, 8), Mat('#e8e4d8', hi='#ffffff', lo='#b8b4a6'), hi='t', lo='b')
    c.rect(1, 9, 28, 9, rgb('#8a8678'))
    if not bare:
        c.part(rows(3, 2, 18, 5), Mat('#d6d2c6', hi='#f4f2ea', lo='#8a867a'), hi='t', lo='b')    # the tray
        o = tones('#f28a1e', 0.16)
        for k in range(6):
            x, y = 4 + k * 2 + (k % 2), 1 + (k % 2)
            c.px(x, y, o[3]); c.px(x + 1, y, o[2]); c.px(x, y + 1, o[1]); c.px(x + 1, y + 1, rgb('#f6e8c8'))
    for k in range(3):                                                              # the cups, stacked
        c.part(rows(22 + k * 2 - k, 0 - k + 2, 24 + k * 2 - k, 4), Mat('#f4f8fc', hi='#ffffff', lo='#a8b4c0'), hi='l', lo='r')
    return c


def flask_table():
    """Winter's drinks: the folding table with a tall red flask of something hot on it, its cup for a lid, a stack of
    paper cups and a box of tea bags. 34 wide, 34 tall."""
    c = Cv(34, 34)
    leg = Mat('#5a5e68', hi='#9aa0a8', lo='#3a3d46')
    for (x0, x1) in ((3, 6), (30, 27)):
        line(c, x0, 33, x1, 20, leg.lo); line(c, x0 + 1, 33, x1 + 1, 20, leg.base)
    line(c, 6, 24, 27, 24, leg.lo)
    c.part(rows(0, 17, 33, 20), Mat('#e8e4d8', hi='#ffffff', lo='#b8b4a6'), hi='t', lo='b')
    c.rect(1, 21, 32, 21, rgb('#8a8678'))
    f = tones('#c8302c', 0.16)
    for y in range(4, 17):                                                         # the flask: a tall red tube
        for x in range(6, 14):
            u = (x - 6) / 7
            c.px(x, y, f[4 if u < 0.15 else 3 if u < 0.4 else 2 if u < 0.75 else 1])
    c.rect(6, 12, 13, 12, rgb('#e8e4d8'))                                          # a band round it
    c.part(rows(7, 0, 12, 3), Mat('#3a3d46', hi='#6a6e78', lo='#1a1c22'), hi='t', lo='b')   # the cup on top
    c.part(rows(20, 6, 24, 16), Mat('#f4f8fc', hi='#ffffff', lo='#a8b4c0'), hi='l', lo='r')  # the paper cups
    for y in range(8, 16, 2):
        c.px(22, y, rgb('#c8d0da'))
    c.part(rows(26, 11, 31, 16), Mat('#2e7a4a', hi='#58a872', lo='#174a2a'), hi='tl', lo='rb')   # the tea bags
    c.rect(27, 13, 30, 13, rgb('#f4f1e6'))
    return c


def whistle_post():
    """The referee's post at the halfway line: a short white stake with a whistle on a red lanyard hung off it and a
    clipboard. 12 wide, 30 tall; its foot is the middle of its bottom row. Returns it and the whistle's middle."""
    c = Cv(12, 30)
    post = Mat('#f2efe6', hi='#ffffff', lo='#a8a49a')
    c.part(rows(5, 2, 7, 29), post, hi='l', lo='r')
    c.part(rows(4, 0, 8, 2), post, hi='t', lo='b')
    line(c, 6, 4, 3, 12, rgb('#d8302c')); line(c, 7, 4, 9, 11, rgb('#d8302c'))
    met = Mat('#c8ccd4', hi='#ffffff', lo='#6a6e78')
    c.part(rows(2, 12, 7, 15), met, hi='tl', lo='rb')
    c.rect(8, 13, 9, 14, met.lo)
    c.part(rows(1, 18, 10, 26), Mat('#8a6a46', hi='#b89a6a', lo='#5a4028'), hi='tl', lo='rb')   # the clipboard
    c.rect(2, 19, 9, 25, rgb('#f4f1e6'))
    for y in range(21, 25):
        c.rect(3, y, 7 - (y % 2), y, rgb('#8a8a92'))
    c.rect(4, 17, 7, 18, rgb('#9aa0a8'))
    return c, (5, 13)


def corner_pole():
    """A corner flag's pole, in its socket: a white-and-red striped stake (the flag on it is the page's, flying). 3 by
    16; its foot is the middle of its bottom row."""
    c = Cv(3, 16)
    for y in range(16):
        col = rgb('#f4f4ee') if (y // 3) % 2 == 0 else rgb('#d8302c')
        c.px(0, y, tint(col, 0.2)); c.px(1, y, col); c.px(2, y, shade(col, 0.3))
    return c


# ══════════ the ball (the page's) ══════════

def ball_px(c, cx, cy, r, spin=0):
    """A ball at (cx, cy), radius r: white leather lit from the top left, its black patches turned `spin` fifths round."""
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            dx, dy = x - cx, y - cy
            d = (dx * dx + dy * dy) / (r * r)
            if d > 1:
                continue
            lit = -(dx + dy) / (r * 1.6)
            col = rgb('#f6f6f2')
            if lit < -0.25:
                col = rgb('#c4c6cc')
            elif lit < 0.05:
                col = rgb('#e2e3e6')
            if d > 0.72 and lit < 0:
                col = rgb('#a2a6ae')
            # the patches: five spots round a middle one, turning as it rolls
            a = math.atan2(dy, dx) + spin * math.pi * 2 / 10
            rr = math.sqrt(d)
            if rr < 0.32 and spin % 2 == 0:
                col = shade(rgb('#2a2c34'), 0.1 if lit < 0 else -0.1)
            elif 0.58 < rr < 0.95 and math.cos(a * 5) > 0.55:
                col = rgb('#2a2c34') if lit < 0.1 else rgb('#4a4e58')
            c.px(x, y, col)
    if r >= 3:
        c.px(round(cx - r * 0.45), round(cy - r * 0.45), rgb('#ffffff'))


BALL_CELL = 11
BALL_FRAMES = 8


def ball_sheet():
    """The ball as the page draws it: one row of BALL_FRAMES frames of it rolling (each BALL_CELL square, the ball in
    the middle, outlined); the page steps through them as it rolls and lifts the frame off the ground when it flies."""
    c = Cv(BALL_CELL * BALL_FRAMES, BALL_CELL)
    for k in range(BALL_FRAMES):
        t = Cv(BALL_CELL, BALL_CELL)
        ball_px(t, BALL_CELL / 2 - 0.5, BALL_CELL / 2 - 0.5, 3.9, k)
        o = mc.outline(t.a)
        c.a[:, k * BALL_CELL:(k + 1) * BALL_CELL] = o
    return c.a
