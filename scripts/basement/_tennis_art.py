"""The tennis court's own kit, for scripts/basement/tennis.py (a file starting with _ is not a fit-out: the basement
script skips it). Each function returns a canvas of its own (mc.Cv) drawn in the house style, lit from the top left,
a lit edge and a shaded one on every part, the outline put on when it is placed; the ball, the rackets and the ball
machine are sheets for the page.

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here."""
import math

import numpy as np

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


TINY = {'A': '010 101 111 101 101', 'B': '110 101 110 101 110', 'C': '011 100 100 100 011', 'D': '110 101 101 101 110',
        'E': '111 100 110 100 111', 'F': '111 100 110 100 100', 'G': '011 100 101 101 011', 'H': '101 101 111 101 101',
        'I': '111 010 010 010 111', 'K': '101 101 110 101 101', 'L': '100 100 100 100 111', 'M': '101 111 111 101 101',
        'N': '110 101 101 101 101', 'O': '010 101 101 101 010', 'P': '110 101 110 100 100', 'R': '110 101 110 101 101',
        'S': '011 100 010 001 110', 'T': '111 010 010 010 010', 'U': '101 101 101 101 111', 'W': '101 101 111 111 101',
        'Y': '101 101 010 010 010', 'V': '101 101 101 101 010', '0': '111 101 101 101 111', '1': '010 110 010 010 111',
        '2': '110 001 010 100 111', '3': '110 001 010 001 110', '4': '101 101 111 001 001', '5': '111 100 110 001 110',
        '6': '011 100 111 101 111', '7': '111 001 010 010 010', '8': '111 101 111 101 111', '9': '111 101 111 001 110',
        '$': '011 110 010 011 110', '.': '000 000 000 000 010', ' ': '000 000 000 000 000', '-': '000 000 111 000 000',
        '/': '001 001 010 100 100', ':': '000 010 000 010 000'}


def tiny(c, x, y, text, col):
    """The 3 x 5 small print."""
    col = rgb(col) if isinstance(col, str) else col
    for ch in text:
        for r, ln in enumerate(TINY[ch].split()):
            for i, b in enumerate(ln):
                if b == '1':
                    c.px(x + i, y + r, col)
        x += 4


def tiny_w(text):
    return len(text) * 4 - 1


GREEN = ('#2e6a44', '#5a9a6e', '#163a26')         # the club's paint: dark green, lit, shaded


def umpire_chair():
    """The umpire's high chair, at the net, facing the court (to the right): four splayed legs of green-painted steel
    braced across, a ladder up the back, a platform at about a person's height with a footrest, the seat with its tall
    back and arms, and a canvas sunshade on a pole over it. 32 wide, 66 tall; its foot is the middle of its bottom row."""
    c = Cv(32, 66)
    g = Mat(GREEN[0], hi=GREEN[1], lo=GREEN[2])
    white = Mat('#e8ecf0', hi='#ffffff', lo='#a8b0ba')
    for (x0, x1) in ((9, 11), (23, 21)):                                           # the back legs (further off: darker)
        line(c, x0, 61, x1, 33, rgb(GREEN[2])); line(c, x0 + 1, 61, x1 + 1, 33, rgb('#24503a'))
    for (x0, x1) in ((3, 8), (27, 23)):                                            # the front legs, splayed
        for y in range(33, 66):
            u = (y - 33) / 32
            x = round(x1 + (x0 - x1) * u)
            c.px(x, y, g.hi); c.px(x + 1, y, g.base); c.px(x + 2, y, g.lo)
        c.rect(x0 - 1, 64, x0 + 3, 65, rgb('#3a3d46')); c.rect(x0 - 1, 64, x0 + 3, 64, rgb('#6a6e78'))
    for y in (44, 54):                                                             # braces across, and a cross between
        c.rect(7, y, 26, y, g.base); c.rect(7, y + 1, 26, y + 1, g.lo)
    line(c, 8, 46, 25, 53, g.lo); line(c, 25, 46, 8, 53, g.lo)
    c.rect(0, 34, 0, 64, rgb('#6a6e76')); c.rect(5, 34, 5, 62, rgb('#6a6e76'))     # the ladder, up the back (left)
    for y in range(37, 64, 5):
        c.rect(0, y, 5, y, rgb('#9aa0a8')); c.px(0, y, rgb('#d6dae0'))
    c.part(rows(3, 28, 30, 31), Mat('#7a6048', hi='#a8845e', lo='#4a3624'), hi='t', lo='b')     # the platform's boards
    for x in range(6, 29, 4):
        c.rect(x, 29, x, 30, rgb('#5a4430'))
    c.part(rows(2, 32, 31, 33), g, hi='t', lo='b')
    c.part(rows(25, 34, 31, 36), white, hi='t', lo='b')                            # the footrest, out front
    c.part(rows(6, 8, 10, 27), g, hi='tl', lo='rb')                                # the seat's tall back
    c.part(rows(7, 10, 9, 24), white, hi='l', lo='r')
    c.part(rows(10, 21, 23, 27), Mat('#c8282c', hi='#f05a4a', lo='#7a1414'), hi='t', lo='rb')    # its cushion
    c.rect(11, 22, 18, 22, rgb('#ff8a7a'))
    c.part(rows(9, 17, 24, 19), g, hi='t', lo='b')                                 # the arm
    c.rect(22, 20, 23, 27, g.lo)
    c.rect(8, 0, 8, 8, rgb('#9aa0a8'))                                             # the sunshade's pole
    can = [rgb(x) for x in ('#e8ecf0', '#2e6a44')]
    for y in range(0, 6):                                                          # its canvas, seen from a little above
        for x in range(1 + (5 - y) // 2, 31 - (5 - y) // 2):
            col = can[(x // 4) % 2]
            col = tint(col, 0.2) if y < 2 else shade(col, 0.15 * (y - 2)) if y > 3 else col
            c.px(x, y + 1, col)
    for x in range(3, 30, 4):                                                      # its scalloped hem
        c.px(x, 7, can[(x // 4) % 2]); c.px(x + 1, 7, can[(x // 4) % 2])
    return c


def ball_hopper():
    """A ball hopper: a wire basket on folding legs, heaped with yellow balls, its handles up. 14 wide, 21 tall."""
    c = Cv(14, 21)
    wire = rgb('#3a3d46')
    for y in range(7, 16):                                                         # the basket's wire walls
        for x in range(1, 13):
            if x in (1, 12) or y in (7, 15) or (x % 3 == 0 and y % 2 == 0):
                c.px(x, y, wire)
    for k in range(20):                                                            # the balls heaped in it, over its rim
        bx = 2 + (k * 5) % 10
        by = 5 + (k * 3) % 8 - (2 if 3 < bx < 9 else 0)
        c.px(bx, by, rgb('#eef68a')); c.px(bx + 1, by, rgb('#cede4a'))
        c.px(bx, by + 1, rgb('#aabc3a')); c.px(bx + 1, by + 1, rgb('#8a9a2e'))
    c.px(5, 3, rgb('#fbffb0'))
    for x in (1, 12):                                                              # the handles, up
        c.rect(x, 0, x, 6, wire)
    c.rect(1, 0, 3, 0, wire); c.rect(10, 0, 12, 0, wire)
    for (x0, x1) in ((2, 1), (11, 12)):                                            # the legs
        line(c, x0, 16, x1, 20, rgb('#5a5e68'))
    return c


def bag(colour, flip=False):
    """A racket bag lying on its side: a long padded tube, a zip along it, a racket's grip poking out. 26 x 9."""
    c = Cv(26, 9)
    t = tones(colour, 0.18)
    c.part([(1, 3, 22), (2, 2, 23)] + rows(1, 3, 24, 6) + [(7, 2, 23), (8, 3, 22)], Mat(t[2], hi=t[4], lo=t[0]), hi='t', lo='b')
    c.rect(3, 3, 22, 3, t[3])
    for x in range(4, 22, 2):                                                      # the zip
        c.px(x, 4, rgb('#1c1c22'))
    c.rect(9, 5, 15, 6, rgb('#f4f4ee')); c.rect(10, 5, 14, 5, rgb('#ffffff'))     # a logo patch
    c.rect(23, 3, 25, 4, rgb('#1c1c22')); c.px(25, 3, rgb('#4a4a52'))             # a grip poking out
    for x in range(5, 21, 3):
        c.px(x, 1, t[1])
    return c.flipped() if flip else c


def towel(colour):
    """A folded towel: its fold, a white stripe across one end. 10 x 6."""
    c = Cv(10, 6)
    t = tones(colour, 0.12)
    c.part(rows(0, 0, 9, 5), Mat(t[3], hi=t[4], lo=t[1]), hi='t', lo='b')
    c.rect(0, 2, 9, 2, t[1])
    c.rect(1, 4, 8, 4, rgb('#f4f4ee'))
    return c


def water_cooler():
    """The water: an orange drinks cooler (the round kind) on a folding table, its white lid and tap, a tube of paper cups
    on a post beside it, a few cups on the table. 34 wide, 34 tall."""
    c = Cv(34, 34)
    leg = Mat('#5a5e68', hi='#9aa0a8', lo='#3a3d46')
    for (x0, x1) in ((3, 6), (30, 27)):                                            # the table's folding legs
        line(c, x0, 33, x1, 20, leg.lo); line(c, x0 + 1, 33, x1 + 1, 20, leg.base)
    line(c, 6, 24, 27, 24, leg.lo)
    c.part(rows(0, 17, 33, 20), Mat('#e8e4d8', hi='#ffffff', lo='#b8b4a6'), hi='t', lo='b')     # the table's top
    c.rect(1, 21, 32, 21, rgb('#8a8678'))
    o = tones('#f07a1e', 0.16)
    for y in range(4, 17):                                                         # the cooler: an orange drum
        for x in range(4, 19):
            u = (x - 4) / 14
            k = 4 if u < 0.12 else 3 if u < 0.35 else 2 if u < 0.72 else 1 if u < 0.9 else 0
            c.px(x, y, o[k])
    c.rect(4, 10, 18, 10, o[1]); c.rect(4, 11, 18, 11, o[3])                       # the band round it
    c.part([(0, 6, 16)] + rows(5, 1, 17, 3), Mat('#f4f4ee', hi='#ffffff', lo='#c8c8c0'), hi='t', lo='b')   # the lid
    c.rect(9, 0, 13, 0, rgb('#d8d8d0'))
    c.part(rows(10, 13, 12, 15), Mat('#2a2c32', hi='#5a5e68', lo='#141418'), hi='t', lo='b')       # the tap
    c.px(11, 16, rgb('#8ac8f0'))
    c.rect(6, 6, 9, 7, rgb('#f4f4ee')); c.px(7, 6, o[0])                          # its label
    c.part(rows(24, 2, 28, 15), Mat('#d8e0e8', hi='#ffffff', lo='#9aa6b2'), hi='l', lo='r')   # the cups, in a tube
    c.rect(25, 16, 27, 16, rgb('#8a96a2'))
    for y in range(3, 15, 2):
        c.px(26, y, rgb('#b8c4d0'))
    for (cx, cy) in ((20, 15), (30, 15)):
        c.rect(cx, cy, cx + 2, cy + 1, rgb('#f4f8fc')); c.px(cx + 2, cy + 1, rgb('#b8c4d0'))
    return c


SCORE_W, SCORE_H = 96, 84


def scoreboard():
    """The scoreboard: a deep green board in a white frame on two posts, TENNIS across its head, and two rows of flip
    cards (a name plate and the points for each end, a serve lamp between), the match's longest rally on a strip under
    them. A hood with a lamp over it. Returns it, where the page writes the two rows ([name x, y, w, h, points x, y, w,
    h, lamp x, y], from its top-left) and the strip."""
    w, h = SCORE_W, SCORE_H
    c = Cv(w, h)
    steel = Mat('#9aa0a8', hi='#d6dae0', lo='#5a5e68')
    for lx in (14, w - 17):
        c.part(rows(lx, 56, lx + 2, h - 1), steel, hi='l', lo='r')
        c.part(rows(lx - 2, h - 3, lx + 4, h - 1), Mat('#a8a59c', hi='#cfccc3', lo='#77746c'), hi='t', lo='rb')
    for yy in range(62, h - 4, 6):                                                 # a ladder up the left post
        c.rect(18, yy, 20, yy, steel.lo)
    c.rect(20, 58, 20, h - 4, steel.lo)
    c.part(rows(0, 6, w - 1, 58), Mat('#f2efe6', hi='#ffffff', lo='#b8b4a8'), hi='tl', lo='rb')
    c.part(rows(2, 8, w - 3, 56), Mat('#1e5a36', hi='#3a8a56', lo='#0e3a20'), hi='tl', lo='rb')
    tw = mc.sign_width('TENNIS')
    mc.sign(c, (w - tw) // 2 + 1, 11, 'TENNIS', 1, rgb('#0e3a20'))
    mc.sign(c, (w - tw) // 2, 10, 'TENNIS', 1, rgb('#ffd84a'))
    for x in (8, w - 14):                                                          # a ball painted each side of it
        c.part(ellipse(x + 2.5, 13.5, 2.6, 2.6), Mat('#d8ea4a', hi='#f4ff9a', lo='#9aaa2a'), hi='tl', lo='rb')
        c.px(x + 1, 12, rgb('#ffffff'))
        c.px(x + 3, 14, rgb('#f4f4ee')); c.px(x + 4, 13, rgb('#f4f4ee'))
    rows_ = []
    dark = Mat('#101214', hi='#2a2e34', lo='#060708')
    for k, y in enumerate((21, 33)):
        c.part(rows(4, y, 62, y + 9), dark, hi='tl', lo='rb')                      # the name plate
        c.part(rows(70, y, 90, y + 9), dark, hi='tl', lo='rb')                     # the points: two flip cards
        c.rect(80, y + 1, 80, y + 8, rgb('#1e5a36'))
        c.part(ellipse(66.5, y + 4.5, 1.8, 1.8), Mat('#3a2a1a', hi='#5a4a3a', lo='#1a120a'), hi='tl', lo='rb')   # the serve lamp, unlit
        rows_.append([5, y + 1, 57, 8, 71, y + 1, 19, 8, 66, y + 4])
    c.part(rows(4, 45, w - 5, 53), dark, hi='tl', lo='rb')                         # the strip under
    c.part(rows(4, 0, w - 5, 4), Mat('#3a3d46', hi='#6a6e78', lo='#1a1c22'), hi='t', lo='b')        # the hood and its lamp
    c.part(rows(w // 2 - 4, 3, w // 2 + 3, 6), Mat('#2a2c32', hi='#5a5e68', lo='#141418'), hi='t', lo='b')
    c.rect(w // 2 - 3, 6, w // 2 + 2, 6, rgb('#fff6d8'))
    return c, rows_, [5, 46, w - 10, 7]


def racket_rack():
    """A rack of rackets to borrow, by the gate: a little wooden stand, five rackets in it (strung, their frames in
    colours, grips taped). 32 wide, 32 tall."""
    c = Cv(32, 32)
    wood = Mat('#a37747', hi='#c79a66', lo='#6f4d2c')
    for lx in (1, 28):
        c.part(rows(lx, 6, lx + 2, 31), wood, hi='l', lo='r')
    for k, col in enumerate(('#d8282e', '#2f62d8', '#f2c230', '#1c1c22', '#e8ecf0')):
        x = 5 + k * 5
        t = tones(col, 0.18)
        for y in range(7, 17):                                                     # the strings
            for xx in range(x, x + 3):
                if (xx + y) % 2 == 0:
                    c.px(xx, y, rgb('#e8e8dc'))
        for (y, x0, x1) in ellipse(x + 1, 11.5, 2.4, 5):                           # the frame round them
            c.px(x0, y, t[3]); c.px(x1, y, t[1])
        c.px(x + 1, 6, t[4])
        c.rect(x + 1, 17, x + 1, 27, t[2]); c.rect(x + 1, 22, x + 1, 27, rgb('#2a2a30'))
    c.part(rows(0, 20, 31, 22), wood, hi='t', lo='b')                              # the rails
    c.part(rows(0, 28, 31, 30), wood, hi='t', lo='b')
    # (no tin sign: BORROW ran off its edge, 2026-11-24; a rack of rackets by the gate says it)
    return c


HUT_W, HUT_H = 80, 72


def hut():
    """The booking hut: a little clapboard hut in the club's green, seen from the front and a little above: the top of
    its shingled roof, the fascia with COURT HIRE on it, a window with a counter and a bell (lit by the page at night),
    the door, a board of court times, a lamp over the door. Returns it, its window and its lamp (from its top-left)."""
    w, h = HUT_W, HUT_H
    c = Cv(w, h)
    board = Mat('#2e6a44', hi='#4e8a64', lo='#1a4228')
    for y in range(25, h):                                                         # the clapboards
        for x in range(4, w - 4):
            k = (y - 25) % 5
            col = board.hi if k == 0 else board.lo if k == 4 else board.base
            if x == 4:
                col = board.hi
            elif x == w - 5:
                col = board.lo
            if hsh(x // 9, (y - 25) // 5, 700) % 6 == 0 and k in (1, 2):
                col = shade(col, 0.06)
            c.px(x, y, col)
    c.rect(4, h - 2, w - 5, h - 1, shade(board.lo, 0.3))
    roof = tones('#7a4030', 0.14)                                                  # the roof: shingles, seen from above
    for y in range(0, 22):
        for x in range(max(0, 4 - y), w - max(0, 4 - y)):
            r = y // 3
            off = 3 if r % 2 else 0
            col = roof[2] if (x + off) % 6 else roof[1]
            if y % 3 == 2:
                col = roof[0]
            elif y % 3 == 0 and (x + off) % 6:
                col = roof[3]
            if hsh((x + off) // 6, r, 701) % 7 == 0:
                col = mix(col, rgb('#4a5a3a'), 0.4)                                # a little moss
            if y < 2:
                col = tint(col, 0.15)
            c.px(x, y, col)
    # the fascia board, deep enough for a dot clear over and under its letters (they ran into its edges, 2026-11-24)
    c.part(rows(0, 19, w - 1, 27), Mat('#e8ecf0', hi='#ffffff', lo='#a8b0ba'), hi='t', lo='b')
    tiny(c, w // 2 - tiny_w('COURT HIRE') // 2, 21, 'COURT HIRE', '#1e5a36')
    win = (9, 32, 30, 19)
    c.part(rows(win[0] - 2, win[1] - 2, win[0] + win[2] + 1, win[1] + win[3] + 1), Mat('#e8ecf0', hi='#ffffff', lo='#a8b0ba'), hi='tl', lo='rb')
    for y in range(win[1], win[1] + win[3]):
        for x in range(win[0], win[0] + win[2]):
            c.px(x, y, rgb('#2a3a4a') if (x - y) % 13 > 2 else rgb('#4a6a82'))
    for x in range(win[0] + 3, win[0] + win[2] - 3):                              # a shelf of ball tubes inside
        c.px(x, win[1] + 7, rgb('#1a242e'))
        if x % 4 == 0:
            c.rect(x, win[1] + 3, x + 1, win[1] + 6, rgb('#c8ccd2')); c.px(x, win[1] + 3, rgb('#d8ea4a'))
    c.rect(win[0] + win[2] // 2, win[1], win[0] + win[2] // 2, win[1] + win[3] - 1, rgb('#d8dee6'))
    c.part(rows(win[0] - 3, win[1] + win[3], win[0] + win[2] + 2, win[1] + win[3] + 2), Mat('#a37747', hi='#c79a66', lo='#6f4d2c'), hi='t', lo='b')
    c.rect(win[0] + 3, win[1] + win[3] - 2, win[0] + 5, win[1] + win[3] - 1, rgb('#d8b048'))   # the bell on the counter
    c.px(win[0] + 4, win[1] + win[3] - 3, rgb('#5a4a20'))
    dx0 = 46
    c.part(rows(dx0, 31, dx0 + 15, h - 2), Mat('#e8ecf0', hi='#ffffff', lo='#a8b0ba'), hi='tl', lo='rb')    # the door
    c.part(rows(dx0 + 2, 33, dx0 + 13, h - 3), Mat('#7a5034', hi='#a07050', lo='#4a301c'), hi='tl', lo='rb')
    for y in (40, 52, 62):
        c.rect(dx0 + 4, y, dx0 + 11, y, rgb('#5a3a22'))
    c.px(dx0 + 11, 52, rgb('#d8b048'))
    c.part(rows(64, 35, 72, 52), Mat('#f4f1e6', hi='#ffffff', lo='#bdb9ab'), hi='tl', lo='rb')    # the court times
    for y in range(37, 51, 3):
        c.rect(65, y, 70, y, rgb('#8a8a92'))
    c.px(66, 37, rgb('#c23b3b')); c.px(69, 43, rgb('#3f8a3c'))
    c.part(rows(dx0 + 5, 26, dx0 + 10, 29), Mat('#2a2c32', hi='#5a5e68', lo='#141418'), hi='t', lo='b')   # the lamp
    c.rect(dx0 + 6, 29, dx0 + 9, 29, rgb('#fff6d8'))
    return c, win, (dx0 + 8, 30)


# ───────────────────────── the page's sheets ─────────────────────────

BALL_CELL, BALL_N = 6, 4


def ball_sheet():
    """The ball: a fuzzy yellow-green ball, 4 dots across, lit at the top left, its white seam turning (four frames), on a
    cell of 6 with a dark rim so it stands out against blue, green and white alike."""
    sheet = Cv(BALL_CELL * BALL_N, BALL_CELL)
    body = [rgb(x) for x in ('#7a8a1e', '#b8cc32', '#dcee4a', '#f4ff9a')]
    seams = (((1, 1), (2, 2), (3, 2)), ((1, 2), (2, 2), (2, 3)), ((2, 1), (2, 2), (1, 3)), ((3, 1), (2, 2), (1, 2)))
    for k in range(BALL_N):
        ox = k * BALL_CELL
        for y in range(1, 5):
            for x in range(1, 5):
                if (x, y) in ((1, 1), (4, 1), (1, 4), (4, 4)):
                    continue
                lit = (2.5 - x) + (2.5 - y)
                col = body[3] if lit > 1.4 else body[2] if lit > -0.4 else body[1] if lit > -1.6 else body[0]
                sheet.px(ox + x, y, col)
        for (x, y) in seams[k]:
            if (x, y) not in ((1, 1), (4, 1), (1, 4), (4, 4)):
                sheet.px(ox + x, y, rgb('#f8fbe6'))
    return sheet


RACKET_CELL, RACKET_N = 26, 16


RACKETS = ('#d8282e', '#2f62d8', '#f2c230', '#2e9a48', '#1c1c22')      # (client/src/basement/tennis-logic.ts RACKETS: the same order)


def racket_sheet():
    """A racket at sixteen angles (the first pointing straight up, then round clockwise), a row for each of the rack's
    colours, for the page to put in a player's hand: an oval head with its strings, a throat, a handle wrapped dark. Its
    handle's end is in the middle of its cell."""
    sheet = Cv(RACKET_CELL * RACKET_N, RACKET_CELL * len(RACKETS))
    for row, frame in enumerate(RACKETS):
        _rackets(sheet, row, frame)
    return sheet


def _rackets(sheet, row, frame):
    fr = tones(frame, 0.18) if frame != '#1c1c22' else [rgb(x) for x in ('#0a0a0e', '#1c1c22', '#2e2e36', '#4a4a56', '#6a6a78')]
    for k in range(RACKET_N):
        ang = k * 2 * math.pi / RACKET_N
        s, co = math.sin(ang), -math.cos(ang)                                      # the way the racket points
        ox, oy = k * RACKET_CELL + RACKET_CELL // 2, row * RACKET_CELL + RACKET_CELL // 2
        px, py = -co, s                                                            # across it
        dots = {}
        for t in range(0, 5):                                                      # the handle
            dots[(round(ox + s * t), round(oy + co * t))] = rgb('#26262c') if t < 3 else rgb('#4a4a52')
        for t in (5, 6):                                                           # the throat
            for w in (-1, 1):
                dots[(round(ox + s * t + px * w * 0.8), round(oy + co * t + py * w * 0.8))] = fr[2]
        cx, cy = ox + s * 9, oy + co * 9
        for i in range(36):                                                        # the head: strings, then the frame
            a = i * 2 * math.pi / 36
            for r in (0.3, 0.6):
                u, v = math.cos(a) * 2.6 * r * 1.6, math.sin(a) * 3.6 * r * 1.4
                dots.setdefault((round(cx + px * u + s * v), round(cy + py * u + co * v)), rgb('#e8e8dc'))
        for dx in range(-3, 4):
            for dy in range(-4, 5):
                if (dx / 2.6) ** 2 + (dy / 3.4) ** 2 < 0.8:
                    dots[(round(cx + px * dx + s * dy), round(cy + py * dx + co * dy))] = rgb('#e8e8dc') if (dx + dy) % 2 == 0 else rgb('#9aa0a0')
        for i in range(48):
            a = i * 2 * math.pi / 48
            u, v = math.cos(a) * 2.8, math.sin(a) * 3.9
            lit = -(px * math.cos(a) + s * math.sin(a)) - (py * math.cos(a) + co * math.sin(a))
            dots[(round(cx + px * u + s * v), round(cy + py * u + co * v))] = fr[4] if lit > 0.6 else fr[2] if lit > -0.6 else fr[0]
        for (x, y), col in dots.items():
            sheet.px(x, y, col)


MACH_W, MACH_H = 30, 30


def machine_sheet():
    """The ball machine, two frames (idle, and firing: a puff from its mouth): a squat grey box on two wheels, a clear
    hopper of balls on top seen from above, the mouth on its front (toward us; the page flips it to face up the court),
    a handle at the back, a dial. Its foot is the middle of the bottom row of each frame."""
    sheet = Cv(MACH_W * 2, MACH_H)
    body = Mat('#5a6068', hi='#9aa2ac', lo='#30343c')
    for f in range(2):
        c = Cv(MACH_W, MACH_H)
        c.part(rows(7, 14, 22, 25), body, hi='tl', lo='rb')                        # the box
        c.rect(8, 15, 21, 15, rgb('#b8c0ca'))
        c.part(rows(10, 18, 13, 21), Mat('#1c1e24', hi='#3a3d46', lo='#0c0c10'), hi='tl', lo='rb')  # the dial
        c.px(11, 19, rgb('#ff6a4a')); c.px(12, 20, rgb('#7aff8a'))
        c.part(rows(16, 20, 21, 25), Mat('#2a2c32', hi='#4a4e58', lo='#141418'), hi='t', lo='b')     # the mouth, low on its front
        c.part(ellipse(18.5, 23, 2, 1.6), Mat('#0a0a0e', hi='#1a1a20', lo='#000000'), hi='t', lo='b')
        for (y, x0, x1) in ellipse(15, 9, 8.5, 6):                                 # the hopper: clear, full of balls
            for x in range(x0, x1 + 1):
                c.px(x, y, rgb('#a8c8d8') if (x - y) % 7 else rgb('#d8eef8'))
        for k in range(14):
            bx, by = 9 + (k * 5) % 12, 5 + (k * 3) % 7
            c.px(bx, by, rgb('#eef68a')); c.px(bx + 1, by, rgb('#c8da48')); c.px(bx, by + 1, rgb('#a8ba38'))
        c.rect(8, 13, 22, 13, rgb('#7a8aa0'))
        for (wx, wy) in ((6, 23), (23, 23)):                                       # the wheels
            c.part(ellipse(wx, wy, 2.5, 3.5), Mat('#26262c', hi='#4e4e58', lo='#101014'), hi='tl', lo='rb')
            c.px(wx, wy, rgb('#9aa0a8'))
        c.rect(14, 26, 16, 28, rgb('#3a3d46'))                                     # the foot it rests on
        c.rect(2, 10, 3, 18, rgb('#3a3d46')); c.rect(2, 10, 7, 10, rgb('#3a3d46'))   # the handle at the back
        if f == 1:
            for (x, y, col) in ((18, 27, '#f4f4f0'), (19, 28, '#e8e8e4'), (17, 28, '#d8d8d4'), (18, 29, '#c8c8c4'), (20, 29, '#d8d8d4')):
                c.px(x, y, rgb(col))
        t = np.pad(c.a, ((1, 1), (1, 1), (0, 0)))
        t = mc.outline(t)[1:-1, 1:-1]
        sheet.a[:, f * MACH_W:(f + 1) * MACH_W] = t
    return sheet
