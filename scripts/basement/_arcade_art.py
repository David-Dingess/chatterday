"""The boardwalk arcade's own kit, for scripts/basement/arcade.py (a file starting with _ is not a fit-out: the basement
script skips it). Each function returns a canvas of its own (mc.Cv) drawn in the house style: lit from the top left, a
lit edge and a shaded one on every part, the outline put on when it is placed. The sheets at the bottom (the gulls, the
sailing boat) are pictures for the page (client/src/basement/arcade.tsx), which moves them.

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here."""
import math

mc = rgb = mix = shade = tint = Mat = Cv = rows = ellipse = hsh = noise = None


def setup(m):
    global mc, rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise
    mc = m
    rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise = m.rgb, m.mix, m.shade, m.tint, m.Mat, m.Cv, m.rows, m.ellipse, m.hsh, m.noise


def mat(col, k=0.3):
    b = rgb(col) if isinstance(col, str) else col
    return Mat(b, hi=tint(b, k), lo=shade(b, k + 0.05))


TINY = {
    'A': '010 101 111 101 101', 'B': '110 101 110 101 110', 'C': '011 100 100 100 011', 'D': '110 101 101 101 110',
    'E': '111 100 110 100 111', 'F': '111 100 110 100 100', 'G': '011 100 101 101 011', 'H': '101 101 111 101 101',
    'I': '111 010 010 010 111', 'K': '101 101 110 101 101', 'L': '100 100 100 100 111', 'M': '101 111 111 101 101',
    'N': '110 101 101 101 101', 'O': '010 101 101 101 010', 'P': '110 101 110 100 100', 'R': '110 101 110 101 101',
    'S': '011 100 010 001 110', 'T': '111 010 010 010 010', 'U': '101 101 101 101 111', 'W': '101 101 111 111 101',
    'Y': '101 101 010 010 010', 'Z': '111 001 010 100 111', 'J': '001 001 001 101 010', 'V': '101 101 101 101 010',
    'Q': '010 101 101 110 011', 'X': '101 101 010 101 101',
    '0': '111 101 101 101 111', '1': '010 110 010 010 111', '2': '110 001 010 100 111', '3': '110 001 010 001 110',
    '4': '101 101 111 001 001', '5': '111 100 110 001 110', '6': '011 100 111 101 111', '7': '111 001 010 010 010',
    '8': '111 101 111 101 111', '9': '111 101 111 001 110', '$': '011 110 010 011 110', '.': '000 000 000 000 010',
    ' ': '000 000 000 000 000', '-': '000 000 111 000 000', '!': '010 010 010 000 010', '/': '001 001 010 100 100',
    "'": '010 010 000 000 000', '?': '110 001 010 000 010', '&': '010 101 010 101 011', '<': '001 010 100 010 001',
    '>': '100 010 001 010 100', '+': '000 010 111 010 000', ':': '000 010 000 010 000', '*': '000 101 010 101 000',
}


def tiny(c, x, y, text, col):
    col = rgb(col) if isinstance(col, str) else col
    for ch in text:
        for r, ln in enumerate(TINY[ch].split()):
            for i, b in enumerate(ln):
                if b == '1':
                    c.px(x + i, y + r, col)
        x += 4


def tiny_w(text):
    return len(text) * 4 - 1


def word(c, x, y, text, col, k=1, core=None, edge=None):
    mc.sign(c, x, y, text, k, rgb(col) if isinstance(col, str) else col, core=rgb(core) if isinstance(core, str) else core,
            edge=rgb(edge) if isinstance(edge, str) else edge)


def bulb(c, x, y, warm=True):
    """A marquee bulb, 3 dots across in a dark socket: by day pale glass."""
    c.px(x, y - 1, rgb('#2a2a30'))
    c.px(x - 1, y, rgb('#d8c890') if warm else rgb('#b8d0e0')); c.px(x, y, rgb('#fffbe8')); c.px(x + 1, y, rgb('#b8a870') if warm else rgb('#90a8c0'))
    c.px(x, y + 1, rgb('#e0c880') if warm else rgb('#a8c0d8'))


def neon(c, pts, col, core='#ffffff'):
    """A neon tube along the given dots (a list of (x, y)): its colour, a white-hot core every other dot."""
    col, core = rgb(col), rgb(core)
    for i, (x, y) in enumerate(pts):
        c.px(x, y, col if i % 3 else mix(col, core, 0.6))


def plush(c, x, y, k, s=1.0, face=True):
    """A little plush toy sitting, seen from above and in front, its middle at (x, y): one of the claw machine's prizes
    (index into the PLUSH list in client/src/basement/arcade-logic.ts), lit from the top left."""
    cols = [('#b87a44', '#7a4a22', '#f0d8b0'), ('#f2a8c8', '#c86a92', '#ffffff'), ('#5ac84a', '#2e8a2a', '#f4f4ee'),
            ('#ffd84a', '#d8a020', '#f08a2a'), ('#4a8ae0', '#2a5aa8', '#d8ecff'), ('#8ae86a', '#4aa83a', '#1c1c22'),
            ('#a86ae0', '#6a3aa8', '#ffd8f0'), ('#2a2a3a', '#14141e', '#6ad0ff'), ('#fff6fa', '#d8c0e0', '#ff6ab0'),
            ('#ffcc22', '#b88a10', '#fff4b0')][k % 10]
    body, dark, det = rgb(cols[0]), rgb(cols[1]), rgb(cols[2])
    r = 2.6 * s
    m = Mat(body, hi=tint(body, 0.3), lo=dark)
    c.part(ellipse(x, y + 0.8 * s, r + 0.6, r * 0.85), m, hi='tl', lo='rb')                     # the body
    c.part(ellipse(x, y - r * 0.75, r * 0.85, r * 0.75), m, hi='tl', lo='rb')                   # the head
    hy = round(y - r * 0.75)
    if k in (1,):                                                                               # the bunny's ears
        c.rect(round(x - 1.5 * s), hy - round(3.5 * s), round(x - 1.5 * s), hy - 1, body); c.rect(round(x + 1.5 * s), hy - round(3.5 * s), round(x + 1.5 * s), hy - 1, dark)
    elif k in (0, 7):                                                                           # round ears; the cat's pointed
        c.px(round(x - 1.8 * s), hy - round(1.6 * s), dark); c.px(round(x + 1.8 * s), hy - round(1.6 * s), dark)
        if k == 7:
            c.px(round(x - 1.8 * s), hy - round(2.4 * s), dark); c.px(round(x + 1.8 * s), hy - round(2.4 * s), dark)
    elif k == 8:                                                                                # the unicorn's horn
        c.px(round(x), hy - round(2 * s), rgb('#ffd84a')); c.px(round(x), hy - round(3 * s), rgb('#fff4b0'))
    elif k in (3, 9):                                                                           # a duck's beak
        c.px(round(x + 1.5 * s), hy + 1, det); c.px(round(x + 2.3 * s), hy + 1, det)
    elif k == 5:                                                                                # the alien's antennae
        c.px(round(x - 1.4 * s), hy - round(2.2 * s), det); c.px(round(x + 1.4 * s), hy - round(2.2 * s), det)
    elif k == 6:                                                                                # the octopus's legs
        for dx in (-2, -1, 0, 1, 2):
            c.px(round(x + dx * s * 1.1), round(y + r * 1.4), dark)
    if face and s >= 0.9:
        c.px(round(x - 0.9 * s), hy, rgb('#1c1c22') if k != 7 else det); c.px(round(x + 0.9 * s), hy, rgb('#1c1c22') if k != 7 else det)
    if k == 2 or k == 4:
        c.px(round(x), round(y + 0.6 * s), det)                                                 # a pale belly
    if k == 9:
        c.px(round(x - r * 0.4), round(y - r * 0.2), rgb('#ffffff'))                            # gold's glint


# ══════════ the sea's things ══════════

def lamp_post(h=58):
    """An old boardwalk lamp: a fluted cast-iron post on a stepped foot, a scrolled bracket, a white globe on top
    (lit at night by the page). Returns the canvas and where the globe's middle is."""
    w = 13
    c = Cv(w, h)
    iron = Mat('#2a4a48', hi='#4a7a74', lo='#142824')
    cx = w // 2
    c.part(rows(cx - 4, h - 4, cx + 4, h - 1), iron, hi='tl', lo='rb')                         # the foot, stepped
    c.part(rows(cx - 3, h - 8, cx + 3, h - 5), iron, hi='tl', lo='rb')
    c.part(rows(cx - 1, 13, cx + 1, h - 9), iron, hi='l', lo='r')                               # the post
    for y in range(16, h - 9, 3):
        c.px(cx, y, iron.lo)                                                                    # fluting
    c.part(rows(cx - 3, 10, cx + 3, 12), iron, hi='t', lo='b')                                  # the collar under the globe
    c.px(cx - 4, 12, iron.base); c.px(cx + 4, 12, iron.base)
    c.part(ellipse(cx, 5.5, 4.5, 5.2), Mat('#f4f1e6', hi='#ffffff', lo='#b8b4a6'), hi='tl', lo='rb')   # the globe
    c.px(cx - 2, 3, rgb('#ffffff')); c.px(cx - 2, 4, rgb('#ffffff'))
    c.rect(cx - 1, 0, cx + 1, 0, iron.base)                                                     # its finial
    for y, k in ((h - 20, 1), (h - 30, -1)):                                                    # a ring of flags' hooks
        c.px(cx + 2 * k, y, iron.hi)
    return c, (cx, 5)


def binoculars():
    """Coin-operated binoculars on a post at the rail: a stout grey-green pillar, the coin box with its slot, the head
    with two eyepieces turned to the sea."""
    c = Cv(16, 34)
    body = Mat('#5a8a6a', hi='#86b894', lo='#2e5a3e')
    c.part(rows(3, 30, 12, 33), Mat('#4a4a52', hi='#6a6a74', lo='#2a2a30'), hi='t', lo='b')      # the plate bolted to the boards
    c.part(rows(6, 16, 9, 29), body, hi='l', lo='r')                                            # the pillar
    c.part(rows(4, 12, 11, 17), body, hi='tl', lo='rb')                                         # the coin box
    c.rect(7, 14, 8, 14, rgb('#14141a')); c.px(9, 15, rgb('#e8c84a'))                          # the slot, a brass label
    c.part(rows(1, 3, 14, 10), body, hi='tl', lo='rb')                                          # the head
    c.rect(2, 4, 13, 4, tint(body.hi, 0.2))
    for ex in (3, 10):                                                                          # the eyepieces, black rubber
        c.part(rows(ex, 0, ex + 2, 3), Mat('#1c1c22', hi='#3a3a44', lo='#0a0a0e'), hi='t', lo='b')
    c.rect(5, 7, 10, 8, rgb('#2a2e34')); c.px(5, 7, rgb('#6ad0ff'))                            # the lenses' glint
    return c


def railing_post(c, x, y0, y1):
    m = Mat('#f4f1e6', hi='#ffffff', lo='#b4ae9e')
    c.part(rows(x, y0, x + 2, y1), m, hi='l', lo='r')
    c.rect(x - 1, y0 - 1, x + 3, y0, rgb('#ffffff'))                                            # its cap
    c.px(x + 3, y0, rgb('#c8c2b4'))


def gull_sheet():
    """The gulls on the rail, for the page: 16 x 12 a frame. 0 perched, 1 head turned, 2 wings up, 3 wings down
    (flying), 4 perched with its beak open (crying)."""
    W_, H_, N = 16, 12, 5
    c = Cv(W_ * N, H_)
    white, grey, dark = rgb('#f8f8f4'), rgb('#b8c0c8'), rgb('#4a5058')
    beak, leg = rgb('#f2c230'), rgb('#e8a060')
    for f in range(N):
        ox = f * W_
        if f in (0, 1, 4):
            c.part(ellipse(ox + 8, 7, 4.5, 2.6), Mat(white, hi='#ffffff', lo='#c8ccd0'), hi='t', lo='b')      # the body
            c.rect(ox + 5, 5, ox + 10, 6, grey); c.rect(ox + 9, 5, ox + 12, 5, dark)                         # the wing, its dark tip
            c.rect(ox + 12, 6, ox + 13, 6, dark)                                                             # the tail
            hx = ox + (4 if f != 1 else 6)
            c.part(ellipse(hx, 4, 2, 1.8), Mat(white, hi='#ffffff', lo='#c8ccd0'), hi='t', lo='b')          # the head
            c.px(hx - (0 if f == 1 else 1), 3, rgb('#1c1c22'))
            if f == 1:
                c.px(hx, 5, beak)
            else:
                c.px(hx - 2, 4, beak); c.px(hx - 3, 4, beak)
                if f == 4:
                    c.px(hx - 3, 5, beak); c.px(hx - 2, 5, rgb('#c84a2a'))
            c.px(ox + 7, 10, leg); c.px(ox + 9, 10, leg); c.px(ox + 7, 11, leg); c.px(ox + 9, 11, leg)
        else:
            # flying, seen from above: the wings spread out either side of the body, swept back, grey on top with
            # black tips; frame 2 the downstroke's start (spread wide), frame 3 the wings drawn in and down
            wide = f == 2
            span = 5 if wide else 3
            for side in (-1, 1):
                for j in range(span + 1):
                    t = j / span
                    wx = ox + 8 + round(t * (3 if wide else 2))                      # swept back toward the tail
                    wy = 6 + side * (j + 1)
                    col = dark if j >= span - 1 else grey
                    c.px(wx, wy, col)
                    if j < span - 1:
                        c.px(wx - 1, wy, white if side < 0 else grey)                  # the wing's leading edge, lit
                        if j < 2:
                            c.px(wx + 1, wy, grey)
            c.part(ellipse(ox + 8, 6, 3.6, 1.4), Mat(white, hi='#ffffff', lo='#c8ccd0'), hi='t', lo='b')   # the body
            c.part(ellipse(ox + 4, 6, 1.5, 1.3), Mat(white, hi='#ffffff', lo='#c8ccd0'), hi='t', lo='b')   # the head
            c.px(ox + 4, 5, rgb('#1c1c22')); c.px(ox + 2, 6, beak); c.px(ox + 1, 6, beak)
            c.rect(ox + 11, 6, ox + 12, 6, dark); c.px(ox + 12, 5, grey); c.px(ox + 12, 7, grey)            # the tail
    return c, (W_, H_, N)


def boat():
    """A little sailing boat far out, for the page to sail across: a white hull seen from above and the side, a sail
    with a red stripe, its reflection left to the water. 22 x 16."""
    c = Cv(22, 16)
    hull = Mat('#f4f1e6', hi='#ffffff', lo='#a8a49a')
    c.part([(12, 3, 19), (13, 4, 18), (14, 6, 16)], hull, hi='t', lo='b')
    c.rect(4, 13, 18, 13, rgb('#2a4a8a'))
    c.rect(11, 1, 11, 12, rgb('#5a4a3a'))                                                       # the mast
    for y in range(2, 11):                                                                      # the mainsail
        for x in range(12, 12 + (y - 1) // 1 if y < 10 else 19):
            if x - 12 <= (y - 1) * 0.8:
                c.px(x, y, rgb('#fffbf0') if x > 12 else rgb('#e8e4d8'))
    for y in range(4, 11):                                                                      # the jib
        for x in range(11 - int((y - 3) * 0.8), 11):
            c.px(x, y, rgb('#f0ece0'))
    for x in range(13, 19):
        c.px(x, 8, rgb('#e8343a'))
    return c


def pier():
    """The far pier across the top: a long deck on piles going off the left edge, a pavilion at its end with a domed
    roof and flags, its lamps (lit at night by the page). Returns the canvas and where each lamp is."""
    w, h = 200, 24
    c = Cv(w, h)
    deck = Mat('#c8b498', hi='#e8d8bc', lo='#8a7a60')
    lamps = []
    for x in range(0, 152, 9):                                                                  # the piles under it
        c.rect(x + 2, 14, x + 3, 19, rgb('#4a3e34')); c.px(x + 2, 14, rgb('#6a5a4a'))
        c.px(x + 2, 20, rgb('#cfe4ec')); c.px(x + 3, 20, rgb('#a8c8d8'))                       # foam round each
    c.part(rows(0, 10, 150, 13), deck, hi='t', lo='b')
    for x in range(0, 150, 3):
        c.px(x, 11, shade(deck.base, 0.15))
    for x in range(0, 150, 2):                                                                  # its rail
        c.px(x, 9, rgb('#e8e4d8') if x % 6 else rgb('#f8f6f0'))
    for x in range(6, 148, 18):                                                                 # its lamps
        c.px(x, 7, rgb('#3a3a40')); c.px(x, 8, rgb('#3a3a40')); c.px(x, 6, rgb('#fff6d0'))
        lamps.append((x, 6))
    # the pavilion at the end: white walls, a teal dome, little flags
    c.part(rows(150, 4, 190, 16), Mat('#f4f1e6', hi='#ffffff', lo='#c0bab0'), hi='tl', lo='rb')
    for x in range(153, 189, 5):
        c.rect(x, 8, x + 2, 13, rgb('#3a5a7a')); c.px(x, 8, rgb('#7ab0d8'))                    # its windows
    c.part(ellipse(170, 4, 16, 5), Mat('#3ab0a0', hi='#7ad8c8', lo='#1a7a6a'), hi='tl', lo='rb')
    c.rect(169, 0, 170, 0, rgb('#f2c230'))
    for x in (152, 188):
        c.rect(x, 0, x, 3, rgb('#5a5a62')); c.px(x + 1, 0, rgb('#e8343a')); c.px(x + 2, 0, rgb('#e8343a'))
    for x in range(152, 190, 6):
        lamps.append((x, 15))
    for x in range(150, 192):                                                                   # its piles and foam
        if x % 6 == 0:
            c.rect(x, 17, x + 1, 20, rgb('#4a3e34'))
        if x % 2 == 0:
            c.px(x, 21, rgb('#cfe4ec'))
    return c, lamps


# ══════════ the arcade hall's machines ══════════

def big_sign():
    """The big sign fixed to the front of the hall's parapet, standing up over its roof: FUNLAND over ARCADE in
    bulb-lit red, white and gold, a border of marquee bulbs. Returns the canvas, the bulbs, and the box of each word (for the page's glow)."""
    w, h = 132, 28
    c = Cv(w, h)
    red = Mat('#c8202a', hi='#f04a4a', lo='#7a1014')
    c.part(rows(0, 0, w - 1, 27), red, hi='tl', lo='rb')
    c.part(rows(4, 3, w - 5, 24), Mat('#a01820', hi='#c8282e', lo='#600c10'), hi='b', lo='t')
    bulbs = []
    for x in range(3, w - 2, 5):                                                                # the border of bulbs
        for y in (1, 26):
            bulb(c, x, y); bulbs.append((x, y))
    for y in range(6, 24, 5):
        for x in (1, w - 2):
            bulb(c, x, y); bulbs.append((x, y))
    t1 = 'FUNLAND'
    w1 = mc.sign_width(t1, 1)
    word(c, (w - w1) // 2, 5, t1, '#ffe070', 1, core='#fffbe0', edge='#5a0a0e')
    t2 = 'ARCADE'
    w2 = mc.sign_width(t2, 2)
    word(c, (w - w2) // 2, 13, t2, '#ffffff', 2, core='#ffffff', edge='#4a080c')
    for x in range(10, (w - w2) // 2 - 4, 3):                                                   # stars either side
        c.px(x, 18, rgb('#ffe070'))
    for x in range((w + w2) // 2 + 5, w - 9, 3):
        c.px(x, 18, rgb('#ffe070'))
    return c, bulbs, [((w - w1) // 2, 5, w1, 7), ((w - w2) // 2, 13, w2, 14)]


SKEE_W = 24                                                                     # one lane's cabinet, across


def skee_bank(n=3):
    """A row of n skee-ball lanes seen from the front and above, the targets standing at the back: for each, a marquee
    with its score window at the top, the target (the rings 10 to 40 round the hole in the middle, the 50 above, the
    two small 100s in the top corners, inside a wire cage), the lane of pale maple sloping down to us with its hump in
    front of the target, the side rails, and the ball tray at our end with its slot. Returns the canvas and, for each
    lane: the score window, the target's box, the lane's box (where the ball rolls), the tray's middle."""
    lw = SKEE_W
    w, h = lw * n + 2, 106
    c = Cv(w, h)
    TOP, TGT, LANE, FOOT = 0, 14, 48, 92                                        # the marquee, the target, the lane, the tray
    out = []
    body = Mat('#2a4ab8', hi='#5a7ae8', lo='#14246a')
    for k in range(n):
        x0 = 1 + k * lw
        x1 = x0 + lw - 1
        cx = (x0 + x1) / 2
        # the marquee: a lit box with SKEE-BALL, the score window under it
        c.part(rows(x0, TOP, x1, TGT - 1), Mat('#f2c230', hi='#fff0a0', lo='#b88a10'), hi='tl', lo='rb')
        tiny(c, x0 + 3, TOP + 1, 'SKEE', '#c8202a')
        c.rect(x0 + 3, TOP + 7, x1 - 3, TOP + 12, rgb('#14100a'))                               # the score window (the page writes in it)
        c.rect(x0 + 3, TOP + 7, x1 - 3, TOP + 7, rgb('#2a2014'))
        # the target: dark blue, the rings in yellow, a cage of wire over the top
        c.part(rows(x0, TGT, x1, LANE - 1), body, hi='l', lo='r')
        tx, ty = cx, TGT + 19
        for r, col in ((10, '#e8c84a'), (7.5, '#f0a030'), (5, '#e86a2a'), (2.6, '#e8343a')):
            c.part(ellipse(tx, ty, r, r * 0.9), Mat(col, hi=tint(rgb(col), 0.3), lo=shade(rgb(col), 0.35)), hi='tl', lo='rb')
            c.part(ellipse(tx + 0.3, ty + 0.5, r - 1.2, r * 0.9 - 1.1), Mat('#1a2a7a', lo='#0c1440'), hi='', lo='rb')
        c.part(ellipse(tx, ty + 0.4, 1.3, 1.3), Mat('#050510'), hi='', lo='')
        c.part(ellipse(tx, TGT + 6, 2.2, 2), Mat('#e8343a', hi='#ff8a8a', lo='#8a1a14'), hi='tl', lo='rb')     # the 50
        c.px(round(tx), TGT + 6, rgb('#050510'))
        for hx in (x0 + 3, x1 - 3):                                                             # the 100s
            c.part(ellipse(hx, TGT + 3, 1.6, 1.5), Mat('#ffe070', hi='#ffffff', lo='#b88a10'), hi='tl', lo='rb')
            c.px(hx, TGT + 3, rgb('#050510'))
        for x in range(x0 + 1, x1, 3):                                                          # the cage's wires, seen through
            for y in range(TGT, TGT + 11):
                if (x + y) % 3 == 0:
                    c.px(x, y, mix(c.get(x, y) or body.base, rgb('#c8ccd4'), 0.35))
        for y in range(TGT + 31, LANE):                                                         # the target's lip, a chrome trough
            c.rect(x0 + 2, y, x1 - 2, y, rgb('#c8ccd4') if y == TGT + 31 else rgb('#8a8e98'))
        # the lane: maple, the grain running up it, darker toward the target (sloping away), the hump
        for y in range(LANE, FOOT):
            v = (y - LANE) / (FOOT - LANE)
            for x in range(x0 + 3, x1 - 2):
                col = rgb('#e8c890') if (x - x0) % 4 else rgb('#d8b478')
                col = shade(col, 0.22 * (1 - v))
                if hsh(x, y, 70) % 13 == 0:
                    col = shade(col, 0.07)
                if y in (LANE + 4, LANE + 5):
                    col = tint(col, 0.2) if y == LANE + 4 else shade(col, 0.2)                  # the hump, lit on top
                c.px(x, y, col)
            for x in (x0, x0 + 1, x0 + 2, x1 - 2, x1 - 1, x1):                                  # the side rails: blue, a chrome top
                cc = body.hi if x == x0 else body.base if x < x0 + 2 else body.lo if x == x1 else body.base
                if x in (x0 + 2, x1 - 2):
                    cc = rgb('#c8ccd4')
                c.px(x, y, cc)
            if (y - LANE) % 7 == 3:
                c.px(x0 + 1, y, rgb('#ffe070'))                                                 # chase lights up the rails
                c.px(x1 - 1, y, rgb('#ffe070'))
        # the tray at our end: a wooden ledge with the balls gathering in it, the coin door below
        c.part(rows(x0, FOOT, x1, FOOT + 5), Mat('#c89a5a', hi='#ecc890', lo='#8a6434'), hi='t', lo='b')
        c.rect(x0 + 3, FOOT + 1, x1 - 3, FOOT + 3, rgb('#3a2a1a'))
        for j in range(4):                                                                      # the balls in it
            bx = x0 + 5 + j * 4
            c.part(ellipse(bx, FOOT + 2, 1.6, 1.3), Mat('#d8d0c0', hi='#ffffff', lo='#8a8478'), hi='tl', lo='rb')
        c.part(rows(x0, FOOT + 6, x1, h - 1), body, hi='l', lo='rb')
        c.rect(x0 + 8, FOOT + 8, x1 - 8, FOOT + 11, rgb('#14246a')); c.px(x0 + 9, FOOT + 9, rgb('#e8c84a'))
        out.append(dict(score=[x0 + 3, TOP + 7, lw - 6, 6], target=[x0 + 1, TGT, lw - 2, LANE - TGT], lane=[x0 + 3, LANE, lw - 6, FOOT - LANE],
                        tray=[int(cx), FOOT + 2]))
    for x in (0, w - 1):                                                                        # the bank's ends
        c.part(rows(x, TOP, x, h - 1), body, hi='l', lo='r')
    return c, out


def claw_machine():
    """The claw machine: a tall box of glass on a cabinet, seen from the front and above, its marquee lit pink, the
    gantry rails along the top of the glass, the plush heaped inside (drawn by the page, since they are won), the chute
    in the front left corner, the control panel jutting out with its stick and its button. Returns the canvas, the
    glass's box (the inside of it, where the page draws), and the chute's box."""
    w, h = 32, 72
    c = Cv(w, h)
    pink = Mat('#e8489a', hi='#ff8ac8', lo='#8a1a5a')
    # the marquee
    c.part(rows(0, 0, w - 1, 9), pink, hi='tl', lo='rb')
    c.rect(2, 1, w - 3, 1, rgb('#ffc8e8'))
    word(c, (w - mc.sign_width('CLAW', 1)) // 2, 1, 'CLAW', '#ffffff', 1, edge='#8a1a5a')
    for x in range(2, w - 2, 4):
        c.px(x, 8, rgb('#fff0b0'))
    # the glass: dark inside, a pale floor, the gantry rails at the top, reflections on the glass
    gx0, gy0, gx1, gy1 = 2, 10, w - 3, 46
    c.part(rows(0, 10, 1, 46), pink, hi='l', lo='r'); c.part(rows(w - 2, 10, w - 1, 46), pink, hi='l', lo='r')
    for y in range(gy0, gy1 + 1):
        for x in range(gx0, gx1 + 1):
            v = (y - gy0) / (gy1 - gy0)
            col = mix(rgb('#1a1430'), rgb('#3a3060'), v * 0.5)
            if y > gy1 - 14:
                col = mix(rgb('#c8b8e0'), rgb('#8a78b0'), (gy1 - y) / 14)                       # the floor of the box (the prizes lie on it)
            c.px(x, y, col)
    c.rect(gx0, gy0, gx1, gy0 + 1, rgb('#9aa0aa')); c.rect(gx0, gy0 + 2, gx1, gy0 + 2, rgb('#5a5e68'))      # the gantry rails
    # the chute: a clear box in the front left corner
    c.rect(gx0, gy1 - 12, gx0 + 7, gy1, rgb('#a8d8f0'))
    c.rect(gx0 + 1, gy1 - 11, gx0 + 6, gy1 - 1, rgb('#4a6a8a'))
    c.rect(gx0, gy1 - 12, gx0 + 7, gy1 - 12, rgb('#ffffff'))
    for k in range(9):                                                                          # reflections on the glass
        x, y = gx1 - 4 - k, gy0 + 4 + k * 2
        if gy0 < y < gy1 - 12:
            c.px(x, y, mix(c.get(x, y), rgb('#ffffff'), 0.35))
    # the cabinet below: pink and chrome, the panel, the prize door
    c.part(rows(0, 47, w - 1, 52), Mat('#c8ccd4', hi='#ffffff', lo='#7a7e88'), hi='t', lo='b')  # the control panel's top
    c.rect(8, 48, 9, 50, rgb('#c8ccd4')); c.part(ellipse(8.5, 47.5, 1.6, 1.4), Mat('#e8343a', hi='#ff8a8a', lo='#8a1a14'), hi='tl', lo='rb')   # the stick
    c.part(ellipse(21, 49.5, 2.6, 1.6), Mat('#ffd84a', hi='#fff4b0', lo='#b88a10'), hi='tl', lo='rb')                                     # the button
    c.part(rows(1, 53, w - 2, h - 1), pink, hi='l', lo='rb')
    c.part(rows(4, 56, 12, 66), Mat('#2a1030', hi='#4a2050', lo='#140818'), hi='b', lo='t')    # the prize door, a flap
    c.rect(5, 57, 11, 57, rgb('#6a4a70'))
    for y in range(56, 68, 3):
        c.px(w - 6, y, rgb('#ffc8e8'))
    c.rect(18, 59, 26, 63, rgb('#1c1c22')); c.rect(19, 61, 25, 61, rgb('#ffd84a'))     # (a lit strip: WIN ran off its plate)
    c.rect(1, h - 1, w - 2, h - 1, shade(pink.lo, 0.3))
    return c, (gx0, gy0 + 3, gx1 - gx0 + 1, gy1 - gy0 - 3), (gx0, gy1 - 12, 8, 13)


def upright(screen_col, art, stripe):
    """An upright video game cabinet seen from the front and a little above: its marquee lit, the screen in its bezel
    leaning back, the control panel with a stick and buttons, the coin door; painted sides. Returns the canvas and
    the screen's box (the page makes it glow)."""
    w, h = 20, 46
    c = Cv(w, h)
    side = Mat('#1c1c2a', hi='#3a3a54', lo='#0c0c14')
    c.part(rows(0, 0, w - 1, h - 1), side, hi='tl', lo='rb')
    c.part(rows(2, 1, w - 3, 7), Mat(stripe, hi=tint(rgb(stripe), 0.4), lo=shade(rgb(stripe), 0.4)), hi='t', lo='b')   # the marquee
    tiny(c, (w - tiny_w(art)) // 2, 2, art, '#ffffff')
    c.rect(2, 8, w - 3, 9, rgb('#0a0a10'))
    c.rect(3, 10, w - 4, 24, rgb('#2a2a3a'))                                                    # the bezel
    c.rect(4, 11, w - 5, 23, rgb(screen_col))                                                   # the screen
    c.rect(4, 11, w - 5, 11, tint(rgb(screen_col), 0.4))
    c.part(rows(1, 25, w - 2, 29), Mat('#3a3a54', hi='#5a5a7a', lo='#1c1c2a'), hi='t', lo='b')  # the control panel
    c.rect(5, 25, 5, 26, rgb('#c8ccd4')); c.px(5, 24, rgb('#e8343a')); c.px(4, 24, rgb('#e8343a'))   # the stick
    for bx, col in ((10, '#e8343a'), (13, '#2f7ae0'), (16, '#ffd84a')):
        c.px(bx, 27, rgb(col)); c.px(bx, 26, tint(rgb(col), 0.4))
    c.rect(7, 33, 12, 38, rgb('#2a2a3a')); c.rect(8, 34, 9, 35, rgb('#e84a2a')); c.rect(10, 34, 11, 35, rgb('#e84a2a'))     # the coin door
    for y in range(30, h - 1):                                                                  # a stripe down each side
        c.px(1, y, rgb(stripe)); c.px(w - 2, y, shade(rgb(stripe), 0.3))
    return c, (4, 11, w - 8, 13)


def change_machine():
    """A change machine on the wall: a steel box, a lit panel that says CHANGE, the bill slot, the coin cup."""
    w, h = 16, 34
    c = Cv(w, h)
    steel = Mat('#a8acb4', hi='#d8dce2', lo='#6a6e78')
    c.part(rows(0, 0, w - 1, h - 1), steel, hi='tl', lo='rb')
    c.rect(2, 2, w - 3, 8, rgb('#1c1c22')); c.rect(4, 5, w - 5, 5, rgb('#6aff8a'))       # (its lit strip: $$$ was crammed)
    c.rect(3, 12, 12, 13, rgb('#1c1c22')); c.rect(4, 12, 11, 12, rgb('#3a3a44'))               # the bill slot
    c.rect(4, 16, 11, 18, rgb('#4a8a5a')); c.rect(6, 17, 9, 17, rgb('#8ac89a'))
    c.part(rows(4, 25, 11, 30), Mat('#6a6e78', hi='#9aa0aa', lo='#3a3e46'), hi='b', lo='t')     # the coin cup
    c.rect(6, 27, 9, 28, rgb('#c8a040')); c.px(7, 27, rgb('#ffe070'))
    for y in range(4, h - 2, 6):                                                                # its bolts
        c.px(1, y, steel.lo); c.px(w - 2, y, steel.lo)
    return c


def prize_wall(w, h):
    """The prize shelves on the back wall behind the counter: three shelves of glass and chrome crowded with prizes,
    big plush hung across the top, a TICKETS banner. Returns the canvas."""
    c = Cv(w, h)
    back = Mat('#3a1a4a', hi='#5a2a6a', lo='#200c2a')
    c.part(rows(0, 0, w - 1, h - 1), back, hi='tl', lo='rb')
    for x in range(2, w - 2, 6):                                                                # pegboard
        for y in range(3, h - 2, 5):
            c.px(x, y, shade(back.base, 0.3))
    c.part(rows(4, 1, w - 5, 7), Mat('#f2c230', hi='#fff0a0', lo='#b88a10'), hi='tl', lo='rb')
    t = 'PRIZES'
    tiny(c, (w - tiny_w(t)) // 2, 2, t, '#c8202a')
    shelves = (20, 31, 42)
    for sy in shelves:
        c.part(rows(1, sy, w - 2, sy + 1), Mat('#c8ccd4', hi='#ffffff', lo='#7a7e88'), hi='t', lo='b')
    k = 0
    for row, sy in enumerate(shelves):                                                          # small prizes on each shelf
        x = 4 + row * 2
        while x < w - 5:
            kind = hsh(x, sy, 77) % 6
            if kind < 3:
                plush(c, x + 2, sy - 3, (k * 3 + row) % 10, 0.8, face=False)
                x += 7
            elif kind == 3:                                                                     # a boxed toy
                col = ('#2f7ae0', '#e8343a', '#2eb85a')[k % 3]
                c.part(rows(x, sy - 7, x + 4, sy - 1), Mat(col, hi=tint(rgb(col), 0.35), lo=shade(rgb(col), 0.35)), hi='tl', lo='rb')
                c.rect(x + 1, sy - 5, x + 3, sy - 4, rgb('#f4f4ee'))
                x += 7
            elif kind == 4:                                                                     # a jar of sweets
                c.part(rows(x, sy - 6, x + 3, sy - 1), Mat('#d8ecf4', hi='#ffffff', lo='#8aa8b8'), hi='tl', lo='rb')
                for j in range(4):
                    c.px(x + j % 3 + 1 - (j // 3), sy - 4 + j // 2, rgb(('#e8343a', '#ffd84a', '#2eb85a', '#e8489a')[j]))
                c.rect(x, sy - 7, x + 3, sy - 7, rgb('#e8343a'))
                x += 6
            else:                                                                               # a toy car, a yo-yo
                c.part(rows(x, sy - 3, x + 5, sy - 1), Mat('#e8343a', hi='#ff8a8a', lo='#8a1a14'), hi='t', lo='b')
                c.px(x + 1, sy - 1, rgb('#1c1c22')); c.px(x + 4, sy - 1, rgb('#1c1c22'))
                x += 8
            k += 1
    for j, x in enumerate(range(6, w - 8, 14)):                                                 # big plush hung along the top
        plush(c, x + 4, 13, (j * 4 + 1) % 10, 1.6)
    return c


def counter(w):
    """The prize counter: a glass case on a chrome-edged base, small prizes in rows inside it (rings, whistles,
    sweets), a till at one end and a bell. Returns the canvas (w x 22) and where the bell is."""
    h = 22
    c = Cv(w, h)
    c.part(rows(0, 0, w - 1, 2), Mat('#d8ecf4', hi='#ffffff', lo='#9ab8c8'), hi='t', lo='b')    # the glass top
    for y in range(3, 12):                                                                      # the case, seen through its front
        for x in range(1, w - 1):
            col = mix(rgb('#2a2a40'), rgb('#4a4a6a'), (y - 3) / 9)
            c.px(x, y, col)
    for x in range(3, w - 3, 3):                                                                # little prizes in it
        col = rgb(('#ffd84a', '#e8343a', '#2f7ae0', '#2eb85a', '#e8489a', '#f4f4ee')[hsh(x, 1, 78) % 6])
        c.px(x, 6, col); c.px(x + 1, 6, shade(col, 0.3))
        col2 = rgb(('#f08a2a', '#6ad0ff', '#a86ae0', '#ffd84a')[hsh(x, 2, 78) % 4])
        c.px(x, 9, col2)
    for y in range(3, 12):
        c.px(w - 3 - (y - 3), y, mix(c.get(w - 3 - (y - 3), y), rgb('#ffffff'), 0.3))         # a gleam on the glass
    c.rect(0, 12, w - 1, 13, rgb('#c8ccd4')); c.rect(0, 12, w - 1, 12, rgb('#ffffff'))
    c.part(rows(0, 14, w - 1, h - 1), Mat('#7a2a8a', hi='#a84ab8', lo='#3a0c44'), hi='tl', lo='rb')
    for x in range(3, w - 3, 5):
        c.px(x, 17, rgb('#ffd84a'))                                                             # stars along its front
    # the till and the bell on top
    c.part(rows(w - 14, -0, w - 4, 2), Mat('#5a5e68', hi='#8a8e98', lo='#2a2e34'), hi='t', lo='b')
    c.rect(w - 12, 0, w - 6, 0, rgb('#6aff8a'))
    c.part(ellipse(8, 1, 2, 1.2), Mat('#e8c84a', hi='#fff4b0', lo='#8a6a14'), hi='tl', lo='rb')
    return c, (8, 0)


def clerk():
    """The clerk behind the counter, from the waist up: a striped referee-ish arcade shirt, a visor, a friendly face."""
    c = Cv(14, 22)
    skin = Mat('#e8b890', hi='#f8d8b8', lo='#b8845a')
    shirt = Mat('#f4f4ee', hi='#ffffff', lo='#b8b4a8')
    c.part(rows(1, 12, 12, 21), shirt, hi='tl', lo='rb')                                        # shoulders and chest
    for x in range(2, 12, 3):
        c.rect(x, 12, x, 21, rgb('#e8343a'))                                                    # its stripes
    c.part(rows(0, 13, 1, 19), skin, hi='l', lo='r'); c.part(rows(12, 13, 13, 19), skin, hi='l', lo='r')     # arms
    c.part(rows(4, 3, 9, 10), skin, hi='tl', lo='rb')                                           # the face
    c.rect(5, 6, 5, 6, rgb('#1c1c22')); c.rect(8, 6, 8, 6, rgb('#1c1c22'))
    c.rect(6, 8, 7, 8, rgb('#c85a4a'))
    c.part(rows(3, 1, 10, 3), Mat('#2a7a3a', hi='#4aaa5a', lo='#14401c'), hi='t', lo='b')       # the visor's band
    c.rect(2, 4, 11, 4, rgb('#3a9a4a')); c.rect(3, 0, 9, 0, rgb('#5a3a20'))                     # its peak; hair
    c.rect(6, 11, 7, 11, skin.lo)
    return c


def hockey_table():
    """The air hockey table seen from above and in front: a white playing surface pricked with air holes, the red
    centre line and the blue lines, a circle in the middle, the goal slots in each end, a padded rail all round, the
    scoreboard over the far rail, the legs. Returns the canvas, the playing surface's box (where the page puts the puck
    and mallets), and the score windows."""
    w, h = 82, 50
    c = Cv(w, h)
    rail = Mat('#2a2a3a', hi='#5a5a7a', lo='#0c0c14')
    # the scoreboard over the far rail, on two posts
    c.part(rows(28, 0, 53, 8), Mat('#1c1c2a', hi='#3a3a54', lo='#0a0a10'), hi='tl', lo='rb')
    c.rect(30, 2, 37, 6, rgb('#1a0a0a')); c.rect(44, 2, 51, 6, rgb('#0a0a1a'))
    c.rect(40, 4, 41, 4, rgb('#ffffff'))
    for px_ in (31, 50):
        c.rect(px_, 9, px_ + 1, 12, rgb('#5a5e68'))
    # the table: the rail, then the surface
    tx0, ty0, tx1, ty1 = 2, 12, w - 3, 38
    c.part(rows(0, 11, w - 1, 40), rail, hi='tl', lo='rb')
    for y in range(ty0 + 1, ty1):
        for x in range(tx0 + 1, tx1):
            col = rgb('#f4f6f8')
            if (x + y * 2) % 4 == 0 and (y - ty0) % 2 == 0:
                col = rgb('#c8d0d8')                                                            # air holes
            c.px(x, y, col)
    mid = w // 2
    for y in range(ty0 + 1, ty1):
        c.px(mid, y, rgb('#e8343a')); c.px(mid - 1, y, rgb('#f08080'))                          # the centre line
        c.px(mid - 18, y, rgb('#4a7ae0')); c.px(mid + 18, y, rgb('#4a7ae0'))                     # the blue lines
    for a in range(0, 360, 6):                                                                  # the centre circle
        x = mid + math.cos(math.radians(a)) * 6
        y = (ty0 + ty1) / 2 + math.sin(math.radians(a)) * 4.4
        c.px(round(x), round(y), rgb('#e8343a'))
    for gx in (tx0, tx1):                                                                       # the goal slots
        gy = (ty0 + ty1) // 2
        c.rect(gx - 1, gy - 4, gx, gy + 4, rgb('#0a0a10'))
        for y in (gy - 5, gy + 5):
            c.px(gx, y, rgb('#e8c84a'))
    for x in range(1, w - 1):                                                                   # the rail's front edge, lit pink
        c.px(x, 40, rgb('#e8489a') if x % 2 else rgb('#ff8ac8'))
    # the apron below the rail and the legs
    c.part(rows(1, 41, w - 2, 44), Mat('#3a3a54', hi='#5a5a7a', lo='#1c1c2a'), hi='t', lo='b')
    for lx in (3, w - 7):
        c.part(rows(lx, 45, lx + 3, h - 1), Mat('#5a5e68', hi='#9aa0aa', lo='#2a2e34'), hi='l', lo='r')
    for lx in (14, w - 18):
        c.part(rows(lx, 45, lx + 2, h - 2), Mat('#4a4e58', hi='#7a7e88', lo='#2a2e34'), hi='l', lo='r')
    return c, (tx0 + 1, ty0 + 1, tx1 - tx0 - 1, ty1 - ty0 - 1), [(30, 2, 8, 5), (44, 2, 8, 5)]


def pinball():
    """A pinball table seen from its front end and above: the backbox standing at the far end with its lit art, the
    playfield sloping toward us under its glass (bumpers, lanes, the flippers at our end), the lockdown bar and the
    flipper buttons, chrome legs. Returns the canvas and the backbox's art box, the playfield's box."""
    w, h = 28, 62
    c = Cv(w, h)
    cab = Mat('#c8202a', hi='#f04a4a', lo='#7a1014')
    # the backbox
    c.part(rows(1, 0, w - 2, 19), cab, hi='tl', lo='rb')
    c.rect(3, 2, w - 4, 16, rgb('#2a1a3a'))
    for y in range(3, 16):                                                                      # its art: a starburst and a rocket
        for x in range(4, w - 4):
            a = math.atan2(y - 9.5, x - w / 2)
            if int((a + math.pi) * 4) % 2 == 0:
                c.px(x, y, rgb('#4a2a6a'))
    tiny(c, 4, 4, 'SPACE', '#ffe070')
    c.rect(w // 2 - 1, 10, w // 2 + 1, 14, rgb('#f4f4ee')); c.px(w // 2, 9, rgb('#e8343a')); c.rect(w // 2 - 1, 15, w // 2 + 1, 15, rgb('#f08a2a'))
    c.rect(4, 17, w - 5, 18, rgb('#0a0a10'))                                                    # the score display
    c.part(rows(1, 20, w - 2, 21), Mat('#c8ccd4', hi='#ffffff', lo='#7a7e88'), hi='t', lo='b')
    # the playfield
    px0, py0, px1, py1 = 3, 22, w - 4, 50
    c.part(rows(0, 22, w - 1, 53), cab, hi='l', lo='rb')
    for y in range(py0, py1 + 1):
        for x in range(px0, px1 + 1):
            v = (y - py0) / (py1 - py0)
            c.px(x, y, mix(rgb('#1a3a8a'), rgb('#2a5ab8'), v))
    for (bx, by, col) in ((9, 28, '#e8343a'), (18, 28, '#ffd84a'), (13, 33, '#2eb85a')):       # the bumpers
        c.part(ellipse(bx, by, 2.4, 1.8), Mat(col, hi=tint(rgb(col), 0.4), lo=shade(rgb(col), 0.4)), hi='tl', lo='rb')
        c.px(bx, by, rgb('#ffffff'))
    for x in (6, 21):                                                                           # the lanes' guides
        c.rect(x, py0 + 14, x, py0 + 22, rgb('#c8ccd4'))
    for k, x in enumerate((8, 15)):                                                             # the flippers
        for j in range(5):
            c.px(x + (j if k == 0 else -j + 4), py1 - 4 + (j // 2 if k == 0 else (4 - j) // 2), rgb('#f4f4ee'))
    c.px(w - 6, py0 + 6, rgb('#c8ccd4'))                                                        # the ball, waiting in its lane
    for y in range(py0, py1, 2):
        c.px(px0 + (y - py0) // 3 + 2, y, mix(c.get(px0 + (y - py0) // 3 + 2, y), rgb('#ffffff'), 0.25))
    c.part(rows(0, 51, w - 1, 53), Mat('#c8ccd4', hi='#ffffff', lo='#7a7e88'), hi='t', lo='b')  # the lockdown bar
    c.px(0, 48, rgb('#ffd84a')); c.px(w - 1, 48, rgb('#ffd84a'))
    for lx in (1, w - 4):
        c.part(rows(lx, 54, lx + 2, h - 1), Mat('#c8ccd4', hi='#ffffff', lo='#7a7e88'), hi='l', lo='r')
    return c, (3, 2, w - 6, 15), (px0, py0, px1 - px0 + 1, py1 - py0 + 1)


def kiosk():
    """The ice-cream and lemonade kiosk: a little hut with a striped awning in mint and white, a big cone on its roof,
    the serving window with the tubs of ice cream under the glass, a lemonade dispenser with its yellow jug, menus
    either side, a tip jar. Returns the canvas, the window's box, the roof sign's box."""
    w, h = 70, 66
    c = Cv(w, h)
    wall = Mat('#f4ecd8', hi='#ffffff', lo='#c8bca0')
    # the cone on the roof
    cx = w // 2
    for y in range(9, 21):
        half = (21 - y) * 0.42
        for x in range(round(cx - half), round(cx + half) + 1):
            c.px(x, y, rgb('#d8a050') if (x + y) % 3 else rgb('#a87028'))
    c.part(ellipse(cx, 7, 6, 4.5), Mat('#ffb8d8', hi='#ffe0f0', lo='#c86a92'), hi='tl', lo='rb')
    c.part(ellipse(cx - 1, 3, 4, 3), Mat('#fff4e0', hi='#ffffff', lo='#d8c8a8'), hi='tl', lo='rb')
    c.px(cx, 0, rgb('#e8343a')); c.px(cx + 1, 1, rgb('#e8343a'))
    # the roof, the awning
    c.part(rows(0, 20, w - 1, 25), Mat('#3ab0a0', hi='#7ad8c8', lo='#1a6a5a'), hi='tl', lo='rb')
    for x in range(1, w - 1):                                                                   # the awning: mint and white
        s = (x // 6) % 2
        for y in range(26, 33):
            col = rgb('#7ad8b8') if s else rgb('#fbfbf4')
            if y >= 31:
                col = shade(col, 0.15)
            c.px(x, y, col)
        u = ((x % 6) + 0.5) / 6
        drop = 33 + round(1.8 * (1 - (2 * u - 1) ** 2))
        for y in range(33, drop):
            c.px(x, y, rgb('#7ad8b8') if s else rgb('#e8e8e0'))
    # (no ICE CREAM on the roof: it sat on the roof's edge, and the cone on top says it)
    # the walls and the window
    c.part(rows(1, 35, w - 2, h - 1), wall, hi='l', lo='rb')
    for y in range(37, h - 1, 4):
        c.rect(2, y, w - 3, y, shade(wall.base, 0.08))                                          # its clapboard
    wx0, wy0, wx1, wy1 = 12, 36, w - 13, 50
    c.rect(wx0, wy0, wx1, wy1, rgb('#3a2a24'))
    c.rect(wx0 + 1, wy0 + 1, wx1 - 1, wy1 - 6, rgb('#5a4038'))                                  # inside, a shelf of cones
    for x in range(wx0 + 3, wx1 - 2, 3):
        c.px(x, wy0 + 3, rgb('#d8a050')); c.px(x, wy0 + 4, rgb('#a87028'))
    # the counter, the tubs under glass
    c.part(rows(wx0 - 2, wy1 - 5, wx1 + 2, wy1 - 3), Mat('#c8ccd4', hi='#ffffff', lo='#7a7e88'), hi='t', lo='b')
    for k, col in enumerate(('#ffb8d8', '#fff4e0', '#8a5a3a', '#a8e8b0', '#ffd84a', '#c8a0f0')):
        x = wx0 + 2 + k * 6
        if x + 4 < wx1:
            c.rect(x, wy1 - 2, x + 4, wy1, rgb(col)); c.px(x, wy1 - 2, tint(rgb(col), 0.4))
    # the lemonade dispenser on the counter: a clear jug of yellow
    lx = wx1 - 9
    c.part(rows(lx, wy0 + 2, lx + 6, wy1 - 6), Mat('#ffe870', hi='#fff8c0', lo='#d8b830'), hi='tl', lo='rb')
    c.rect(lx, wy0 + 2, lx + 6, wy0 + 2, rgb('#e8f4f8')); c.px(lx + 2, wy0 + 5, rgb('#fffbe0'))
    c.px(lx + 3, wy0 + 8, rgb('#f0e040')); c.rect(lx + 2, wy1 - 6, lx + 4, wy1 - 6, rgb('#5a5e68'))
    # menus either side: ice cream and LEMONADE
    c.part(rows(3, 38, 10, 56), Mat('#2a4a3a', hi='#4a6a5a', lo='#142a1e'), hi='tl', lo='rb')
    for y in range(40, 55, 3):
        c.rect(4, y, 8, y, rgb('#e8e8e0')); c.px(9, y, rgb('#ffd84a'))
    c.part(rows(w - 11, 38, w - 4, 56), Mat('#ffd84a', hi='#fff4b0', lo='#b88a10'), hi='tl', lo='rb')
    c.part(ellipse(w - 7.5, 43, 2.8, 2.2), Mat('#ffe040', hi='#fff8b0', lo='#c8a010'), hi='tl', lo='rb')          # a lemon
    c.px(w - 11, 43, rgb('#c8a010')); c.px(w - 4, 42, rgb('#5aa83a'))
    c.part(rows(w - 9, 47, w - 6, 53), Mat('#ffe870', hi='#fff8c0', lo='#d8b830'), hi='tl', lo='rb')            # a glass of lemonade
    c.rect(w - 9, 47, w - 6, 47, rgb('#f4f8fa')); c.px(w - 7, 45, rgb('#e8343a')); c.px(w - 7, 46, rgb('#e8343a'))   # its straw
    # the counter's front below the window, a tip jar, the door
    c.part(rows(wx0 - 2, wy1 + 1, wx1 + 2, h - 2), Mat('#3ab0a0', hi='#7ad8c8', lo='#1a6a5a'), hi='tl', lo='rb')
    for x in range(wx0, wx1, 4):
        c.rect(x, wy1 + 3, x + 1, h - 4, rgb('#2a9a8a'))
    c.part(rows(wx0, wy1 - 9, wx0 + 3, wy1 - 6), Mat('#d8ecf4', hi='#ffffff', lo='#8aa8b8'), hi='tl', lo='rb')
    c.px(wx0 + 1, wy1 - 7, rgb('#4a8a5a'))
    return c, (wx0, wy0, wx1 - wx0 + 1, wy1 - wy0 + 1), (cx - 7, 0, 14, 21)


def bistro_table():
    """A little round café table, white-painted iron, a striped parasol's pole through it. Returns the canvas."""
    c = Cv(20, 24)
    top = Mat('#f4f1e6', hi='#ffffff', lo='#b8b4a6')
    c.part(ellipse(10, 12, 9, 4), top, hi='tl', lo='rb')
    c.part(ellipse(10, 12, 6, 2.5), Mat('#e8e4d8', hi='#f8f6f0', lo='#c8c4b8'), hi='', lo='')
    c.rect(9, 0, 10, 11, rgb('#c8c4b8'))                                                       # the pole
    c.px(9, 0, rgb('#ffffff'))
    c.rect(9, 16, 10, 21, rgb('#3a3e46'))
    c.part(rows(5, 21, 14, 23), Mat('#3a3e46', hi='#5a5e68', lo='#1c1e22'), hi='t', lo='b')
    c.part(ellipse(14, 11, 1.5, 2), Mat('#ffe870', hi='#fff8c0', lo='#d8b830'), hi='tl', lo='rb')   # a glass of lemonade
    c.px(14, 9, rgb('#e8f4f8'))
    c.part(ellipse(6, 11.5, 1.6, 1.2), Mat('#ffb8d8', hi='#ffe0f0', lo='#c86a92'), hi='tl', lo='rb')   # a scoop in a cup
    return c


def parasol():
    """The parasol over the café table, seen from above: red and white segments, a fringe. Returns the canvas."""
    c = Cv(40, 22)
    cx, cy = 20, 10
    for y in range(22):
        for x in range(40):
            d = ((x - cx) / 19) ** 2 + ((y - cy) / 9.5) ** 2
            if d <= 1:
                a = math.atan2(y - cy, x - cx)
                seg = int((a + math.pi) / (math.pi / 4)) % 2
                col = rgb('#e8343a') if seg else rgb('#fbf8f0')
                if a < -1.6 or a > 2.6:
                    col = tint(col, 0.12)
                elif 0.3 < a < 2:
                    col = shade(col, 0.15)
                if d > 0.86:
                    col = shade(col, 0.1)
                c.px(x, y, col)
    for x in range(2, 38, 2):                                                                   # the fringe along the front
        yy = cy + round(9.5 * math.sqrt(max(0, 1 - ((x - cx) / 19) ** 2)))
        c.px(x, yy + 1, rgb('#c8202a') if (x // 2) % 2 else rgb('#e8e4d8'))
    c.part(ellipse(cx, cy - 1, 1.6, 1.2), Mat('#f4f1e6', hi='#ffffff', lo='#b8b4a6'), hi='tl', lo='rb')
    return c


def scoreboard():
    """The board of high scores outside the hall: a black board in a red frame with chaser bulbs, HIGH SCORES along its
    head, three panels below (the page writes the names), on two posts. Returns the canvas and the panel box."""
    w, h = 64, 56
    c = Cv(w, h)
    for lx in (8, w - 11):
        c.part(rows(lx, 38, lx + 2, h - 1), Mat('#6a6e78', hi='#9aa0aa', lo='#3a3e46'), hi='l', lo='r')
    c.part(rows(0, 0, w - 1, 39), Mat('#c8202a', hi='#f04a4a', lo='#7a1014'), hi='tl', lo='rb')
    c.rect(3, 2, w - 4, 8, rgb('#ffd84a'))
    tiny(c, (w - tiny_w('HIGH SCORES')) // 2, 3, 'HIGH SCORES', '#7a1014')
    c.rect(3, 10, w - 4, 36, rgb('#0e0e18'))
    for x in range(2, w - 1, 4):
        bulb(c, x, 38)
    return c, (4, 10, w - 8, 27)


def bench_back(w):
    """A boardwalk bench seen from behind (its sitters face away from us): painted white slats on green iron ends.
    Two canvases: the seat (behind its sitters) and the back (in front of them). y 0 is the seat's front edge."""
    seat, back = Cv(w, 16), Cv(w, 30)
    wood = Mat('#f0ece0', hi='#ffffff', lo='#b8b2a0')
    iron = Mat('#2a5a4a', hi='#4a8a74', lo='#123024')
    for sy in (2, 5, 8):
        seat.part(rows(3, sy, w - 4, sy + 1), wood, hi='t', lo='b')
    for ex in (0, w - 3):
        seat.part(rows(ex, 1, ex + 2, 10), iron, hi='l', lo='r')
    for ry in (4, 8, 12):
        back.part(rows(2, ry, w - 3, ry + 2), wood, hi='t', lo='b')
        for x in range(4, w - 4):
            if hsh(x, ry, 501) % 17 == 0:
                back.px(x, ry + 1, shade(wood.base, 0.12))
    for ex in (0, w - 3):
        back.part(rows(ex, 2, ex + 2, 26), iron, hi='l', lo='r')
        back.part(rows(ex - 1, 1, ex + 3, 3), iron, hi='t', lo='b')
        back.part(rows(ex - 1, 25, ex + 3, 27), iron, hi='t', lo='b')
    back.part(rows(w // 2 - 1, 15, w // 2, 26), iron, hi='l', lo='r')
    return seat, back


def bench_front(w):
    """A padded bench seen from in front (sitters face us), for the hall: a red vinyl seat, chrome legs."""
    c = Cv(w, 18)
    vinyl = Mat('#c8202a', hi='#f04a4a', lo='#7a1014')
    c.part(rows(0, 0, w - 1, 6), Mat('#a01820', hi='#c8282e', lo='#600c10'), hi='t', lo='b')   # its back
    for x in range(4, w - 3, 6):
        c.px(x, 3, shade(vinyl.lo, 0.2))                                                        # buttons
    c.part(rows(0, 7, w - 1, 11), vinyl, hi='t', lo='b')
    c.rect(2, 8, w - 3, 8, tint(vinyl.hi, 0.25))
    for lx in (2, w - 4):
        c.part(rows(lx, 12, lx + 1, 17), Mat('#c8ccd4', hi='#ffffff', lo='#7a7e88'), hi='l', lo='r')
    return c


def trash_can(col='#2a6a5a'):
    """A boardwalk bin: slatted wood in a painted frame, a domed lid with its flap."""
    c = Cv(14, 20)
    m = Mat(col, hi=tint(rgb(col), 0.3), lo=shade(rgb(col), 0.4))
    c.part(ellipse(7, 3, 6.5, 3), m, hi='tl', lo='rb')
    c.rect(4, 3, 9, 4, rgb('#14141a'))
    c.part(rows(1, 5, 12, 19), Mat('#b88a52', hi='#d8aa70', lo='#7a5a30'), hi='l', lo='rb')
    for x in range(3, 12, 3):
        c.rect(x, 6, x, 18, rgb('#8a6438'))
    c.rect(1, 8, 12, 8, m.base); c.rect(1, 16, 12, 16, m.base)
    return c


def planter():
    """A half barrel of sea oats and pink beach roses."""
    c = Cv(18, 22)
    c.part(rows(2, 12, 15, 21), Mat('#a87a46', hi='#c89a62', lo='#6a4a24'), hi='l', lo='rb')
    for y in (14, 19):
        c.rect(2, y, 15, y, rgb('#4a4a52'))
    for k in range(9):                                                                          # sea oats: tall stems, seed heads
        x = 3 + k * 1.5
        for y in range(2 + (k * 3) % 5, 13):
            c.px(round(x + (12 - y) * 0.15 * (1 if k % 2 else -1)), y, rgb('#8ab04a') if y > 6 else rgb('#d8c890'))
    for (fx, fy) in ((4, 10), (13, 9), (9, 11)):
        c.px(fx, fy, rgb('#ff6a9a')); c.px(fx + 1, fy, rgb('#e8487a')); c.px(fx, fy - 1, rgb('#ffb8d0'))
    return c


def sign_post(lines, arrow_left=True):
    """A wooden finger-post: boards pointing the way, white paint on blue."""
    w = 34
    c = Cv(w, 40)
    c.part(rows(15, 8, 17, 39), Mat('#8a6440', hi='#b08454', lo='#5f4026'), hi='l', lo='r')
    for k, text in enumerate(lines):
        y = 2 + k * 9
        pts = [(y + j, (2 if arrow_left else 0) - (0 if j in (0, 6) else 2 if j in (2, 3, 4) else 1) * (1 if arrow_left else 0), w - 3) for j in range(7)]
        c.part([(yy, max(0, x0), x1) for yy, x0, x1 in pts], Mat('#2a4a8a', hi='#4a6ab8', lo='#142a5a'), hi='tl', lo='rb')
        tiny(c, 5, y + 1, text, '#ffffff')
    return c


def bucket():
    """A child's sand bucket and spade, left on the boards."""
    c = Cv(12, 10)
    c.part([(2, 2, 9), (3, 2, 9), (4, 3, 8), (5, 3, 8), (6, 3, 8), (7, 4, 7)] + [(8, 4, 7)], Mat('#e8343a', hi='#ff8a8a', lo='#8a1a14'), hi='tl', lo='rb')
    c.rect(2, 2, 9, 2, rgb('#ff8a8a'))
    c.px(2, 1, rgb('#5a5e68')); c.px(9, 1, rgb('#5a5e68'))
    c.rect(3, 0, 8, 0, rgb('#5a5e68'))
    c.rect(9, 6, 11, 6, rgb('#2f7ae0')); c.rect(10, 7, 11, 9, rgb('#2f7ae0'))
    return c


FACE_W, FACE_H = 74, 64                                                          # the board, posts and all
FACE_HOLE = (8, 9)                                                               # each hole's half width and half height


def face_board():
    """A painted face-in-the-hole board for photos, people-sized (2026-11-24: the first was a toy): a strongman in
    a striped leotard lifting a barbell, and a mermaid on a rock, each with a hole the size of a head where their face
    goes, at the height of a standing person's face; a red-and-white scalloped top with bulbs (no lettering: the
    pictures say what it is), two stout posts. Whoever stands behind shows their face through a hole and the painting
    covers the rest of them. Returns the canvas and the holes' middles (from its top-left)."""
    w, h = FACE_W, FACE_H
    c = Cv(w, h)
    pw, ph = w, h - 4                                                            # the painted panel (the posts under it)
    for lx in (10, w - 13):
        c.part(rows(lx, ph - 6, lx + 3, h - 1), Mat('#8a6440', hi='#b08454', lo='#5f4026'), hi='l', lo='r')
    # the panel: a sky, a sea along its foot, a sandy strip
    c.part(rows(0, 6, pw - 1, ph - 1), Mat('#6ac8e8', hi='#a8e8ff', lo='#2a7aa8'), hi='tl', lo='rb')
    for y in range(8, ph - 1):
        for x in range(1, pw - 1):
            if y < 30:
                col = rgb('#7ad0ee') if y < 18 else rgb('#6ac8e8')
                if hsh(x, y, 870) % 23 == 0:
                    col = rgb('#a8e8ff')
            elif y < ph - 9:
                col = rgb('#2a8ac8') if (x + y * 2) % 7 < 3 else rgb('#4aa8e0')
                if y == 30:
                    col = rgb('#d8f4ff')
            else:
                col = rgb('#e8d098') if (x + y) % 5 else rgb('#d0b478')
            c.px(x, y, col)
    for cx_, cy_ in ((10, 14), (60, 11)):                                        # painted clouds and a sun
        c.part(ellipse(cx_, cy_, 5, 2), Mat('#ffffff', hi='#ffffff', lo='#c8e8f4'), hi='t', lo='b')
    c.part(ellipse(pw - 8, 15, 3, 3), Mat('#ffe070', hi='#fff6c0', lo='#e8a830'), hi='tl', lo='rb')
    skin = Mat('#e8b890', hi='#f8d8b8', lo='#b8845a')
    # the strongman (left): the barbell over his head, arms up, a striped leotard, a belt, boots
    sx = 18
    c.rect(sx - 15, 9, sx + 15, 10, rgb('#3a3a40')); c.rect(sx - 15, 9, sx + 15, 9, rgb('#6a6a72'))
    for bx in (sx - 16, sx + 12):
        c.part(rows(bx, 4, bx + 4, 15), Mat('#2a2a30', hi='#5a5a62', lo='#0a0a0e'), hi='tl', lo='rb')
    for ax in (sx - 12, sx + 9):
        c.part(rows(ax, 11, ax + 3, 22), skin, hi='l', lo='r')                   # arms up to the bar
    c.part(rows(sx - 4, 24, sx + 3, 28), skin, hi='t', lo='b')                   # the neck and shoulders' middle
    c.part(rows(sx - 10, 26, sx + 9, 46), Mat('#e8343a', hi='#ff6a6a', lo='#8a1a14'), hi='tl', lo='rb')
    for y in range(28, 46, 3):
        c.rect(sx - 9, y, sx + 8, y, rgb('#f4f4ee'))
    c.part(rows(sx - 10, 40, sx + 9, 42), Mat('#2a2a30', hi='#5a5a62', lo='#0a0a0e'), hi='t', lo='b')   # a belt
    c.rect(sx - 2, 40, sx + 1, 42, rgb('#e8c84a'))
    for lx in (sx - 8, sx + 3):
        c.part(rows(lx, 47, lx + 4, ph - 4), skin, hi='l', lo='r')
        c.part(rows(lx - 1, ph - 4, lx + 5, ph - 2), Mat('#3a2010', hi='#5a3a20', lo='#1a0a04'), hi='t', lo='b')
    # the mermaid (right): long orange hair round the hole, a shell top, the green tail curled on a rock
    mx = pw - 19
    for y in range(9, 34):
        for x in (mx - 11, mx - 10, mx + 9, mx + 10):
            c.px(x, y, rgb('#e8743a') if (x + y) % 3 else rgb('#f8a050'))
    c.part(rows(mx - 10, 7, mx + 10, 9), Mat('#f08a3a', hi='#f8b060', lo='#b85a20'), hi='t', lo='b')
    c.part(rows(mx - 8, 25, mx + 7, 36), skin, hi='tl', lo='rb')
    for k, bx in enumerate((mx - 6, mx + 1)):
        c.part(ellipse(bx + 2, 30, 3, 2.4), Mat('#e86aa8', hi='#ffb0d8', lo='#a83a78'), hi='tl', lo='rb')
    c.part(rows(mx - 14, ph - 14, mx + 14, ph - 3), Mat('#8a8478', hi='#aaa498', lo='#5a564e'), hi='tl', lo='rb')
    c.part([(y, mx - 8 + (y - 36) // 3, mx + 8) for y in range(36, ph - 13)], Mat('#2eb87a', hi='#6ae8a8', lo='#14704a'), hi='tl', lo='rb')
    for y in range(37, ph - 14, 2):
        for x in range(mx - 6 + (y - 36) // 3, mx + 7, 3):
            c.px(x, y, rgb('#14704a'))                                           # scales
    c.part([(ph - 15, mx + 8, mx + 15), (ph - 16, mx + 11, mx + 16), (ph - 17, mx + 13, mx + 17)], Mat('#2eb87a', hi='#6ae8a8', lo='#14704a'), hi='t', lo='b')
    # the top: red and white scallops with bulbs along them
    for x in range(0, pw):
        seg = (x // 6) % 2
        top = 2 if 1 <= x % 6 <= 4 else 3
        for y in range(top, 8):
            col = rgb('#d8282e') if seg else rgb('#f4efe2')
            if y == top:
                col = tint(col, 0.2)
            elif y == 7:
                col = shade(col, 0.3)
            c.px(x, y, col)
    for x in range(3, pw - 2, 6):
        bulb(c, x, 1)
    holes = [(sx, 18), (mx, 18)]
    rx, ry = FACE_HOLE
    for hx, hy in holes:                                                         # the holes, cut right through
        for y in range(hy - ry - 1, hy + ry + 2):
            for x in range(hx - rx - 1, hx + rx + 2):
                d = ((x - hx) / (rx + 0.5)) ** 2 + ((y - hy) / (ry + 0.5)) ** 2
                if d <= 1:
                    c.a[y + c.up, x, 3] = 0
                elif d <= 1.35 and c.a[y + c.up, x, 3]:
                    c.px(x, y, shade(c.get(x, y), 0.35))                         # the cut edge, in shadow
    return c, holes


def lifebuoy():
    """A lifebuoy hung on the railing: red and white quarters, its rope."""
    c = Cv(12, 12)
    for y in range(12):
        for x in range(12):
            d = math.hypot(x - 5.5, y - 5.5)
            if 2.4 <= d <= 5.6:
                q = (int(math.atan2(y - 5.5, x - 5.5) / (math.pi / 2) + 4)) % 2
                col = rgb('#e8343a') if q else rgb('#f8f8f4')
                if d > 4.8:
                    col = shade(col, 0.2)
                elif d < 3.2:
                    col = tint(col, 0.15) if y < 6 else shade(col, 0.1)
                c.px(x, y, col)
    return c


def a_board(lines, bg='#ffd84a', fg='#c8202a'):
    """A pavement A-board: two painted panels on a hinge, seen from in front."""
    w = max(tiny_w(t) for t in lines) + 6
    h = 8 * len(lines) + 8
    c = Cv(w, h)
    c.part(rows(0, 0, w - 1, h - 5), Mat(bg, hi=tint(rgb(bg), 0.4), lo=shade(rgb(bg), 0.35)), hi='tl', lo='rb')
    for k, t in enumerate(lines):
        tiny(c, (w - tiny_w(t)) // 2, 3 + k * 8, t, fg)
    for lx in (1, w - 3):
        c.rect(lx, h - 4, lx + 1, h - 1, rgb('#5a4a3a'))
    return c


def neon_star(c, cx, cy, r, col):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n):
            out.append((round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)))
    neon(c, out, col)


def clock():
    c = Cv(11, 11)
    c.part(ellipse(5, 5, 5, 5), Mat('#f4f4ee', hi='#ffffff', lo='#a8a49a'), hi='tl', lo='rb')
    c.rect(5, 2, 5, 5, rgb('#1c1c22')); c.rect(5, 5, 7, 5, rgb('#1c1c22'))
    for (x, y) in ((5, 1), (9, 5), (5, 9), (1, 5)):
        c.px(x, y, rgb('#5a5a62'))
    return c


def rod_rack():
    """A rack of hired fishing rods by the rail: a wooden frame, four rods standing in it, a bait cooler at its foot."""
    c = Cv(22, 40)
    wood = Mat('#8a6440', hi='#b08454', lo='#5f4026')
    c.part(rows(1, 26, 20, 28), wood, hi='t', lo='b')
    c.part(rows(1, 34, 20, 36), wood, hi='t', lo='b')
    for x in (1, 19):
        c.part(rows(x, 24, x + 1, 39), wood, hi='l', lo='r')
    for k, x in enumerate((4, 8, 12, 16)):
        for y in range(1 + k % 2 * 2, 38):
            c.px(x + (0 if y > 20 else (20 - y) // 9), y, rgb('#3a3a40') if y < 24 else rgb('#2a2a30'))
        c.rect(x, 30, x + 1, 33, rgb(('#e8343a', '#2f7ae0', '#f2c230', '#2eb85a')[k]))      # the reels' colours
        c.px(x + 2, 31, rgb('#c8ccd4'))
    # (no RODS: it ran into the rods; the rods say it)
    return c


def buoy_stand():
    """A white post with a lifebuoy hung on it and a coil of line, a small sign above: IN EMERGENCY."""
    c = Cv(16, 40)
    c.part(rows(7, 6, 9, 39), Mat('#f4f1e6', hi='#ffffff', lo='#b4ae9e'), hi='l', lo='r')
    c.part(rows(1, 0, 14, 6), Mat('#c8202a', hi='#f04a4a', lo='#7a1014'), hi='tl', lo='rb')
    tiny(c, 2, 1, 'SOS', '#ffffff')
    c.paste(lifebuoy(), 2, 12)
    for k in range(5):
        c.px(4 + k, 30 + (k % 2), rgb('#d8c8a0')); c.px(5 + k, 32, rgb('#a89870'))
    return c
