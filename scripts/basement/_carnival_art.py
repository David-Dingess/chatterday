"""The carnival midway's own kit, for scripts/basement/carnival.py (a file starting with _ is not a fit-out: the basement
script skips it). Each function returns a canvas of its own (mc.Cv) drawn in the house style: lit from the top left, a lit
edge and a shaded one on every part, the outline put on when it is placed. The sheets at the bottom (the Ferris wheel's
rim, its gondolas, the high striker's puck and mallet, the balloons) are pictures for the page
(client/src/basement/carnival.tsx), which moves them.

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


def thick(c, x0, y0, x1, y1, w, mat):
    """A beam w dots thick from one point to another, lit along its upper-left side, shaded along the other."""
    n = max(abs(x1 - x0), abs(y1 - y0), 1) * 2
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    if nx + ny > 0:
        nx, ny = -nx, -ny                                       # (the normal pointing up and left)
    for i in range(int(n) + 1):
        t = i / n
        x, y = x0 + dx * t, y0 + dy * t
        for j in range(w):
            o = j - (w - 1) / 2
            col = mat.hi if j == 0 else mat.lo if j == w - 1 else mat.base
            c.px(round(x + nx * -o), round(y + ny * -o), col)


def tones(base, k=0.16):
    """Five tones of one colour, darkest first."""
    b = rgb(base) if isinstance(base, str) else base
    return [shade(b, 2.4 * k), shade(b, k), b, tint(b, k), tint(b, 2.2 * k)]


def mat(col, k=0.3):
    b = rgb(col) if isinstance(col, str) else col
    return Mat(b, hi=tint(b, k), lo=shade(b, k + 0.05))


def word(c, x, y, text, col, k=1, edge=None):
    mc.sign(c, x, y, text, k, rgb(col) if isinstance(col, str) else col, edge=edge)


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
    "'": '010 010 000 000 000', '?': '110 001 010 000 010', '&': '010 101 010 101 011',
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


def bulb(c, x, y, lit=False):
    """A carnival bulb in its socket, 3 dots across: by day a pale glass, its socket dark."""
    c.px(x, y - 1, rgb('#3a3a40'))
    if lit:
        c.px(x, y, rgb('#fff6c8')); c.px(x - 1, y + 1, rgb('#ffd870')); c.px(x, y + 1, rgb('#ffffff')); c.px(x + 1, y + 1, rgb('#ffd870'))
    else:
        c.px(x, y, rgb('#f6ecc8')); c.px(x - 1, y + 1, rgb('#d8c890')); c.px(x, y + 1, rgb('#fffbe8')); c.px(x + 1, y + 1, rgb('#b8a870'))
    c.px(x, y + 2, rgb('#c8b478'))


def stripes(c, x0, y0, x1, y1, cols, w=6, dark_top=0.25, seam=True):
    """A striped canvas roof seen from above, stripes running back from its front edge: darker toward the back, a seam
    between the stripes, a sag in the middle of each."""
    for y in range(y0, y1 + 1):
        v = (y - y0) / max(1, y1 - y0)
        for x in range(x0, x1 + 1):
            s = (x - x0) // w
            col = rgb(cols[s % len(cols)])
            u = ((x - x0) % w) / max(1, w - 1)
            col = shade(col, dark_top * (1 - v))
            if seam and (x - x0) % w == 0:
                col = shade(col, 0.16)
            elif 0.3 < u < 0.7:
                col = tint(col, 0.06)                                    # the sag catches the light
            if hsh(x, y, 901) % 37 == 0:
                col = shade(col, 0.06)
            c.px(x, y, col)


def valance(c, x0, x1, y, cols, w=6, drop=4, bulbs=True):
    """The scalloped edge of an awning hanging from its front: one scallop a stripe, a bulb between each pair."""
    for x in range(x0, x1 + 1):
        s = (x - x0) // w
        u = ((x - x0) % w + 0.5) / w
        h = drop - round(2.2 * (2 * u - 1) ** 2)
        col = rgb(cols[s % len(cols)])
        for yy in range(y, y + h):
            k = 0.0 if yy == y else 0.08 if yy < y + h - 1 else 0.24
            c.px(x, yy, shade(col, k))
        c.px(x, y, tint(col, 0.25))
    c.rect(x0, y - 1, x1, y - 1, rgb('#d8b040'))                         # a gilt trim along the front edge
    if bulbs:
        for x in range(x0 + w, x1, w):
            bulb(c, x, y + drop - 1)


def post(c, x, y0, y1, col='#e8dcc0', w=3):
    m = mat(col, 0.25)
    c.part(rows(x, y0, x + w - 1, y1), m, hi='l', lo='r')


def boards(c, x0, y0, x1, y1, col, every=4, seed=0):
    """Painted boards, running across, a dark line between each, the paint worn here and there."""
    m = mat(col, 0.22)
    c.part(rows(x0, y0, x1, y1), m, hi='tl', lo='rb')
    for y in range(y0 + every, y1, every):
        c.rect(x0 + 1, y, x1 - 1, y, shade(m.base, 0.2))
        c.rect(x0 + 1, y + 1, x1 - 1, y + 1, tint(m.base, 0.08))
    for x in range(x0 + 1, x1):
        for y in range(y0 + 1, y1):
            if hsh(x, y, 910 + seed) % 41 == 0:
                c.px(x, y, mix(c.get(x, y) or m.base, rgb('#e8dcc0'), 0.45))      # paint worn to the wood


def stars(c, x0, y0, x1, y1, col, every=9, seed=0):
    for k in range(((x1 - x0) * (y1 - y0)) // (every * every)):
        x, y = x0 + 1 + hsh(k, 1, 920 + seed) % max(1, x1 - x0 - 2), y0 + 1 + hsh(k, 2, 920 + seed) % max(1, y1 - y0 - 2)
        c.px(x, y, rgb(col)); c.px(x - 1, y, shade(rgb(col), 0.2)); c.px(x + 1, y, shade(rgb(col), 0.2)); c.px(x, y - 1, tint(rgb(col), 0.2))


# ══════════ the booths ══════════

def booth(w, h, roof, front, name, name_col='#ffd84a', inside='#2a1e26'):
    """A game booth seen from above and in front: its striped awning roof, the scalloped valance with bulbs, the open
    front with the dark back wall inside it between two painted posts, and the counter across the front with the game's
    name painted on it. Returns the canvas and the inside's box (x, y, w, h: where the game is), the counter's top row."""
    c = Cv(w, h)
    rt = 16                                                              # the roof's depth
    stripes(c, 2, 0, w - 3, rt - 1, roof, w=6)
    for x in range(2, w - 2):                                            # the ridge at the back
        c.px(x, 0, shade(rgb(roof[0]), 0.35))
    valance(c, 1, w - 2, rt, roof, w=6, drop=5)
    cy = h - 19                                                          # the counter's top
    # inside: the back wall, dark, lit from the front at the top by the bulbs
    iy0 = rt + 4
    for y in range(iy0, cy):
        for x in range(5, w - 5):
            col = mix(rgb(inside), rgb('#5a4048'), max(0, 0.5 - (y - iy0) / 30))
            if (x - 5) % 9 == 0:
                col = shade(col, 0.2)                                    # the back wall's planks
            c.px(x, y, col)
    # the posts at the corners
    post(c, 2, rt + 3, h - 2, '#f2efe6', 3)
    post(c, w - 5, rt + 3, h - 2, '#f2efe6', 3)
    for y in range(rt + 4, h - 2, 4):                                    # barber-pole paint up them
        for px_ in (2, w - 5):
            c.px(px_ + (y // 4) % 3, y, rgb(front)); c.px(px_ + (y // 4) % 3, y + 1, shade(rgb(front), 0.2))
    # the counter: its top ledge (lit), then its front panel with the name, and a kick board
    c.part(rows(1, cy, w - 2, cy + 2), Mat('#c89a5a', hi='#ecc890', lo='#8a6434'), hi='t', lo='b')
    c.rect(2, cy, w - 3, cy, rgb('#f4dca8'))
    boards(c, 3, cy + 3, w - 4, h - 4, front, every=4, seed=w)
    c.rect(3, h - 3, w - 4, h - 1, shade(rgb(front), 0.45)); c.rect(3, h - 3, w - 4, h - 3, shade(rgb(front), 0.3))
    tw = mc.sign_width(name, 1)
    word(c, (w - tw) // 2, cy + 6, name, name_col, 1, edge=shade(rgb(front), 0.5))
    stars(c, 4, cy + 3, w - 5, h - 4, '#fff0b0', every=10, seed=w)
    return c, (6, iy0, w - 12, cy - iy0), cy


BOOTH_DARTS = (80, 84)


def darts_booth():
    """Balloon darts: a cork board on the back wall (the balloons are the page's), darts in a cup on the counter, prizes
    hung in the top corners, a hand-painted price card."""
    w, h = BOOTH_DARTS
    c, inside, cy = booth(w, h, ('#d8282e', '#f4efe2'), '#1f4aa8', 'DARTS')
    ix, iy, iw, ih = inside
    # the cork board
    bx0, by0, bx1, by1 = ix + 6, iy + 6, ix + iw - 7, cy - 3
    c.part(rows(bx0 - 2, by0 - 2, bx1 + 2, by1 + 1), Mat('#6a4428', hi='#8a5c38', lo='#3a2414'), hi='tl', lo='rb')   # its frame
    for y in range(by0, by1):
        for x in range(bx0, bx1 + 1):
            h_ = hsh(x, y, 930) % 100
            col = rgb('#b88a52') if h_ < 55 else rgb('#a87a46') if h_ < 80 else rgb('#c89a62') if h_ < 95 else rgb('#7a5430')
            c.px(x, y, col)
    for k in range(14):                                                  # old dart holes
        c.px(bx0 + 2 + hsh(k, 1, 931) % (bx1 - bx0 - 3), by0 + 1 + hsh(k, 2, 931) % (by1 - by0 - 2), rgb('#4a3018'))
    # prizes hung in the corners above the board: a small bear and a monkey
    for k, (px_, col) in enumerate(((ix + 2, '#c8884a'), (ix + iw - 8, '#f0c84a'))):
        m = mat(col, 0.3)
        c.part(ellipse(px_ + 3, iy + 2, 2.4, 2.2), m, hi='tl', lo='rb')
        c.part(ellipse(px_ + 3, iy + 6, 3, 2.6), m, hi='tl', lo='rb')
        c.px(px_ + 2, iy + 2, rgb('#1a1418')); c.px(px_ + 4, iy + 2, rgb('#1a1418'))
        c.px(px_ + 1, iy, m.base); c.px(px_ + 5, iy, m.base)
    # darts in a tin cup on the counter, a price card
    c.part(rows(w - 20, cy - 5, w - 15, cy - 1), Mat('#9aa0a8', hi='#dfe3e8', lo='#5a5e68'), hi='l', lo='r')
    for k, col in enumerate(('#d8282e', '#ffd84a', '#2eb85a')):
        x = w - 19 + k * 2
        c.rect(x, cy - 9, x, cy - 6, rgb('#c8ccd4'))
        c.px(x, cy - 10, rgb(col)); c.px(x - 1, cy - 10, rgb(col)); c.px(x + 1, cy - 10, shade(rgb(col), 0.3))
    # (no price card: it was clipped, and the booth's name says what it is)
    return c, (bx0, by0, bx1 - bx0 + 1, by1 - by0), cy


BOOTH_RINGS = (80, 84)


def rings_booth():
    """The ring toss: a sloped table of milk bottles in rows inside (the rings are the page's), the gold-capped bottle at
    the back in the middle, a peg of rings on the post, a sign."""
    w, h = BOOTH_RINGS
    c, inside, cy = booth(w, h, ('#2e7a48', '#f4efe2'), '#c8282c', 'RING TOSS')
    ix, iy, iw, ih = inside
    # the table: green baize, the far end higher (we look down at it), a lip
    tx0, tx1, ty0, ty1 = ix + 3, ix + iw - 4, iy + 8, cy - 1
    for y in range(ty0, ty1 + 1):
        for x in range(tx0, tx1 + 1):
            col = rgb('#2a6a3a') if hsh(x, y, 940) % 5 else rgb('#24603a')
            if y == ty0:
                col = rgb('#4a9a5a')
            c.px(x, y, col)
    # the bottles: four rows of five, the back row smallest and highest; white milk-glass, a red band, the neck
    spots = []
    for r in range(4):
        z = 3 - r                                                        # (row 3 at the back: drawn first)
        yb = ty1 - 2 - z * 6                                             # the foot of the bottles in this row
        sp = 10 - z * 0.7
        x0 = (tx0 + tx1) / 2 - sp * 2 + sp * (0.25 if z % 2 else -0.25)  # (each row half a bottle off the one in front)
        for k in range(5):
            bx = round(x0 + sp * k)
            gold = (z == 3 and k == 2)
            body = Mat('#f2f0ea', hi='#ffffff', lo='#a8b0b8')
            c.part(rows(bx - 1, yb - 3, bx + 1, yb) + [(yb - 4, bx, bx)], body, hi='l', lo='r')
            band = ('#e8a810', '#ffd84a', '#a87a00') if gold else ('#d8282e', '#e84a4a', '#a81e1e')
            c.px(bx - 1, yb - 2, rgb(band[0])); c.px(bx, yb - 2, rgb(band[1])); c.px(bx + 1, yb - 2, rgb(band[2]))
            c.px(bx, yb - 5, rgb('#ffd84a') if gold else rgb('#c8ccd4'))
            c.px(bx + 1, yb + 1, rgb('#1e4a2a'))                          # its shadow on the baize
            spots.append((bx, yb - 4))
    # the peg of rings on the left post, the sign card
    for k, col in enumerate(('#ffd84a', '#ff6a8a', '#6ad0ff')):
        yy = iy + 4 + k * 3
        c.rect(ix - 1, yy, ix + 3, yy, rgb(col)); c.px(ix - 1, yy + 1, shade(rgb(col), 0.3)); c.px(ix + 3, yy + 1, shade(rgb(col), 0.3))
    # (no price card: it was clipped, and the booth's name says what it is)
    return c, (tx0, ty0, tx1 - tx0 + 1, ty1 - ty0 + 1), cy, spots


PRIZE_W, PRIZE_H = 104, 92


def prize_stall():
    """The prize stall: a deep purple-and-gold awning, shelves of prizes inside from the paper fans at the bottom to the
    unicorn and the banana monkey hung high, the giant bear sat on the counter's end, PRIZES painted along the counter.
    Returns it and where each prize's tag hangs (from its top-left), by prize id, and the counter's top."""
    w, h = PRIZE_W, PRIZE_H
    c, inside, cy = booth(w, h, ('#6a2a9a', '#f2c230'), '#6a2a9a', 'PRIZES', name_col='#ffe070', inside='#3a1e3e')
    ix, iy, iw, ih = inside
    tags = {}
    # three shelves
    for k, sy in enumerate((iy + 16, iy + 30, cy - 1)):
        if k < 2:
            c.part(rows(ix + 1, sy, ix + iw - 2, sy + 1), Mat('#a87a46', hi='#d8a870', lo='#6a4a28'), hi='t', lo='b')
    # the top: the unicorn and the banana monkey hung from the valance, a snake draped between
    def plush(cx_, cy_, col, r=3.4):
        m = mat(col, 0.3)
        c.part(ellipse(cx_, cy_ + r * 1.2, r * 1.1, r), m, hi='tl', lo='rb')            # body
        c.part(ellipse(cx_, cy_, r * 0.85, r * 0.8), m, hi='tl', lo='rb')               # head
        c.px(round(cx_ - 1), round(cy_), rgb('#1a1418')); c.px(round(cx_ + 1), round(cy_), rgb('#1a1418'))
        return m
    m = plush(ix + 12, iy + 6, '#f4f0f8')                                                # the unicorn
    c.px(ix + 12, iy + 2, rgb('#ffd84a')); c.px(ix + 12, iy + 1, rgb('#ffe890')); c.px(ix + 13, iy + 3, rgb('#ff8ac8'))
    c.px(ix + 9, iy + 5, rgb('#ff8ac8')); c.px(ix + 9, iy + 6, rgb('#8ac8ff'))
    tags['unicorn'] = (ix + 12, iy + 13)
    plush(ix + iw - 14, iy + 6, '#f0c84a')                                              # the banana monkey
    c.px(ix + iw - 17, iy + 5, rgb('#8a5a2a')); c.px(ix + iw - 11, iy + 5, rgb('#8a5a2a'))
    tags['monkey'] = (ix + iw - 14, iy + 13)
    for x in range(ix + 18, ix + iw - 20):                                                # the plush snake, draped
        y = iy + 3 + round(2.5 * math.sin((x - ix) / 4.0))
        col = rgb('#3ac85a') if (x // 3) % 2 else rgb('#f2c230')
        c.px(x, y, col); c.px(x, y + 1, shade(col, 0.25))
    c.px(ix + iw - 21, iy + 2 + round(2.5 * math.sin((iw - 21) / 4.0)), rgb('#1a1418'))
    tags['snake'] = (ix + iw // 2, iy + 9)
    # the middle shelf: rubber ducks, goldfish in bags, star shades
    sy = iy + 16
    for k in range(3):
        dx = ix + 8 + k * 7                                                             # ducks
        c.part(ellipse(dx, sy - 2, 2.6, 1.8), Mat('#ffd84a', hi='#fff0a0', lo='#c8a020'), hi='tl', lo='rb')
        c.part(ellipse(dx + 1, sy - 5, 1.6, 1.5), Mat('#ffd84a', hi='#fff0a0', lo='#c8a020'), hi='tl', lo='rb')
        c.px(dx + 3, sy - 5, rgb('#f08a2a')); c.px(dx + 1, sy - 6, rgb('#1a1418'))
    tags['duck'] = (ix + 15, sy + 2)
    for k in range(3):
        fx = ix + iw // 2 - 6 + k * 7                                                    # goldfish in bags
        for y in range(sy - 9, sy):
            for x in range(fx - 2, fx + 3):
                if (x - fx) ** 2 / 6.5 + (y - sy + 4) ** 2 / 16 < 1:
                    c.px(x, y, rgb('#b8e0f4') if (x + y) % 3 else rgb('#e4f4fc'))
        c.px(fx, sy - 10, rgb('#e8343a')); c.px(fx, sy - 11, rgb('#f4f4f4'))
        c.px(fx - 1, sy - 4, rgb('#f08a2a')); c.px(fx, sy - 4, rgb('#ffa83a')); c.px(fx + 1, sy - 5, rgb('#f08a2a'))
    tags['fish'] = (ix + iw // 2 + 1, sy + 2)
    for k in range(2):
        gx = ix + iw - 22 + k * 10                                                       # star shades
        for dx in (0, 5):
            c.px(gx + dx, sy - 4, rgb('#ff5aa8')); c.px(gx + dx - 1, sy - 3, rgb('#ff5aa8')); c.px(gx + dx + 1, sy - 3, rgb('#ff5aa8'))
            c.px(gx + dx, sy - 3, rgb('#2a1a3a')); c.px(gx + dx, sy - 2, rgb('#ff5aa8'))
        c.rect(gx + 1, sy - 3, gx + 4, sy - 3, rgb('#ff5aa8'))
    tags['shades'] = (ix + iw - 16, sy + 2)
    # the bottom shelf: kazoos and paper fans
    sy = iy + 30
    for k in range(4):
        kx = ix + 6 + k * 5
        c.rect(kx, sy - 3, kx + 3, sy - 2, rgb(('#e8343a', '#2f7ae0', '#2eb85a', '#d84ab8')[k]))
        c.px(kx + 1, sy - 4, rgb('#c8ccd4'))
    tags['kazoo'] = (ix + 13, sy + 2)
    for k in range(3):
        fx = ix + iw - 26 + k * 8
        for a in range(-3, 4):
            line(c, fx, sy - 1, fx + a * 1.2, sy - 6, rgb(('#ff8ac8', '#8ac8ff', '#ffe070')[k]) if a % 2 else rgb('#f4f4f4'))
        c.px(fx, sy - 1, rgb('#8a5a2a'))
    tags['fan'] = (ix + iw - 18, sy + 2)
    # the giant bear sat on the counter's right end, its arm over the edge
    bxc, byc = w - 16, cy - 2
    bm = Mat('#b87a42', hi='#e0a870', lo='#7a4a22')
    c.part(ellipse(bxc, byc - 9, 9, 8), bm, hi='tl', lo='rb')                             # body
    c.part(ellipse(bxc, byc - 21, 7, 6), bm, hi='tl', lo='rb')                            # head
    for ex in (-5, 5):
        c.part(ellipse(bxc + ex, byc - 27, 2.4, 2.2), bm, hi='tl', lo='rb')               # ears
    c.part(ellipse(bxc, byc - 9, 5, 5), Mat('#f0d0a0', hi='#fff0d0', lo='#c8a070'), hi='tl', lo='rb')   # its tummy
    c.part(ellipse(bxc, byc - 19, 3, 2), Mat('#f0d0a0', hi='#fff0d0', lo='#c8a070'), hi='t', lo='b')     # its muzzle
    c.px(bxc - 3, byc - 23, rgb('#1a1418')); c.px(bxc + 3, byc - 23, rgb('#1a1418')); c.px(bxc, byc - 20, rgb('#3a2418'))
    c.rect(bxc - 4, byc - 15, bxc + 4, byc - 15, rgb('#d8282e')); c.px(bxc, byc - 14, rgb('#ff5a5a'))    # a bow
    c.part(ellipse(bxc - 9, byc - 6, 2.5, 4), bm, hi='tl', lo='rb')                       # an arm
    tags['bear'] = (bxc, byc - 33)
    # (no price card: it was clipped, and the booth's name says what it is)
    return c, tags, cy


TICKET_W, TICKET_H = 44, 60


def ticket_booth():
    """The ticket booth: a little round-fronted kiosk with a domed red roof and a gold ball on top, TICKETS round its
    crown, a window with nobody in it (rolls of tickets on a rod, a shelf with a cash box and a price card), a slot under
    the window, a roll of tickets. Returns it, the window and the window's middle near its top (from its top-left)."""
    w, h = TICKET_W, TICKET_H
    c = Cv(w, h)
    # the dome: its top seen from above, red and white segments
    for y in range(4, 17):
        for x in range(2, w - 2):
            dx = (x - w / 2) / (w / 2 - 2)
            if dx * dx + ((y - 16) / 13) ** 2 > 1:
                continue
            seg = int((math.atan2(x - w / 2, 16 - y + 4) + 2) * 3) % 2
            col = rgb('#d8282e') if seg else rgb('#f4efe2')
            col = shade(col, 0.25 * (1 - (y - 4) / 12)) if dx > -0.2 else tint(col, 0.08)
            c.px(x, y, col)
    c.part(ellipse(w / 2 - 0.5, 3, 2.2, 2.2), Mat('#f2c230', hi='#fff0a0', lo='#a8801a'), hi='tl', lo='rb')
    c.rect(1, 16, w - 2, 22, rgb('#1f4aa8')); c.rect(1, 16, w - 2, 16, rgb('#4a76d8')); c.rect(1, 22, w - 2, 22, rgb('#102a6a'))
    tiny(c, (w - tiny_w('TICKETS')) // 2, 17, 'TICKETS', '#ffd84a')        # (a row clear above and below it on the band)
    for x in range(3, w - 2, 5):
        bulb(c, x, 24)
    # the body: cream boards with gold trim
    c.part(rows(3, 25, w - 4, h - 1), Mat('#e8dcc0', hi='#fff4dc', lo='#a89878'), hi='l', lo='rb')
    for x in range(6, w - 4, 5):
        c.rect(x, 26, x, h - 4, rgb('#d0c4a4'))
    # the window and the clerk
    wx0, wy0, wx1, wy1 = 9, 28, w - 10, 44
    c.part(rows(wx0 - 2, wy0 - 2, wx1 + 2, wy1 + 2), Mat('#c8a040', hi='#f0d070', lo='#8a6a20'), hi='tl', lo='rb')
    for y in range(wy0, wy1 + 1):
        for x in range(wx0, wx1 + 1):
            c.px(x, y, mix(rgb('#4a3428'), rgb('#7a5a40'), (y - wy0) / 16))
    hx, hy = (wx0 + wx1) // 2, wy0 + 6
    # nobody in it (2026-11-24): the back wall's shelf with rolls of tickets on a rod, a price card, a cash box
    c.rect(wx0, hy - 2, wx1, hy - 2, rgb('#2a1a14'))                                                             # the rod
    for k, x in enumerate(range(wx0 + 2, wx1 - 2, 5)):
        tc = Mat(('#e8343a', '#f2c230', '#2f7ae0', '#e8343a')[k % 4], hi='#ffffff', lo='#3a1a14')
        c.part(ellipse(x + 1.5, hy - 2, 2.2, 2.6), tc, hi='tl', lo='rb')                                          # a roll of tickets
        c.px(x + 1, hy - 2, rgb('#2a1a14'))
        c.rect(x + 1, hy + 1, x + 2, hy + 2 + k % 3, tc.base)                                                    # its tail hanging
    c.part(rows(wx0 + 1, wy1 - 4, wx1 - 1, wy1 - 3), Mat('#8a6434', hi='#b08454', lo='#5a3a1c'), hi='t', lo='b')  # the shelf
    c.part(rows(hx + 2, wy1 - 8, hx + 7, wy1 - 5), Mat('#3a6a4a', hi='#5a9a6a', lo='#1a3a24'), hi='tl', lo='rb')  # a cash box
    c.px(hx + 4, wy1 - 8, rgb('#d8b040'))
    c.part(rows(hx - 7, wy1 - 9, hx - 2, wy1 - 5), Mat('#f4efe2', hi='#ffffff', lo='#b8b4a8'), hi='tl', lo='rb')  # a price card
    c.rect(hx - 6, wy1 - 8, hx - 3, wy1 - 8, rgb('#c8282c')); c.rect(hx - 6, wy1 - 6, hx - 4, wy1 - 6, rgb('#5a5a62'))
    c.rect(wx0, wy0, wx1, wy0, rgb('#c8d8e8'))                                                                  # the glass's top catching light
    c.px(wx0 + 1, wy0 + 1, rgb('#ffffff')); c.px(wx0 + 2, wy0 + 1, rgb('#e0ecf4'))
    # the ledge and the slot, the ticket roll
    c.part(rows(wx0 - 4, wy1 + 3, wx1 + 4, wy1 + 5), Mat('#c89a5a', hi='#ecc890', lo='#8a6434'), hi='t', lo='b')
    c.rect(hx - 4, wy1 + 4, hx + 4, wy1 + 4, rgb('#2a1a14'))
    c.part(ellipse(wx1 + 1, wy1 + 1, 2.4, 2), Mat('#e8343a', hi='#ff8a8a', lo='#8a1a14'), hi='tl', lo='rb')
    c.rect(wx1 + 3, wy1 + 1, wx1 + 6, wy1 + 2, rgb('#ff8a8a'))
    # the skirt: a gilt band, red panel, a little door handle
    c.rect(3, h - 12, w - 4, h - 11, rgb('#d8b040'))
    c.part(rows(4, h - 10, w - 5, h - 2), Mat('#c8282c', hi='#ff5a4a', lo='#7a1414'), hi='t', lo='rb')
    stars(c, 5, h - 10, w - 6, h - 2, '#ffe070', every=6, seed=7)
    return c, (wx0, wy0, wx1 - wx0 + 1, wy1 - wy0 + 1), (hx, hy)


STRIKER_W, STRIKER_H = 40, 134


def striker():
    """The high striker: a tall painted board on a stand, the scale up it in bands from blue at the foot to red at the
    top with a white rail down its middle for the puck, the brass bell in a gilt crown at the top under a bulb, the
    lever's pad at the foot on its base, a mallet leant against it, TEST YOUR STRENGTH up the side. Its foot's middle is
    the middle of its bottom row. Returns it, the rail (x, foot y, top y), the bell's middle, the pad (from its
    top-left)."""
    w, h = STRIKER_W, STRIKER_H
    c = Cv(w, h)
    cx = w // 2
    # the base: a low wooden platform seen from above and in front
    c.part(rows(2, h - 14, w - 3, h - 9), Mat('#a87a46', hi='#d8a870', lo='#6a4a28'), hi='t', lo='b')
    for x in range(6, w - 3, 6):
        c.rect(x, h - 14, x, h - 10, rgb('#8a6434'))
    c.part(rows(2, h - 8, w - 3, h - 1), Mat('#8a1e1e', hi='#c84a3a', lo='#4a0e0e'), hi='t', lo='rb')
    stars(c, 3, h - 8, w - 4, h - 2, '#ffd84a', every=6, seed=3)
    # the pad the mallet comes down on: a red rubber pad on the lever's end, on its block
    c.part(rows(cx - 8, h - 19, cx + 2, h - 15), Mat('#3a3a42', hi='#6a6a72', lo='#1a1a20'), hi='t', lo='rb')
    c.part(rows(cx - 7, h - 22, cx + 1, h - 20), Mat('#d8282e', hi='#ff6a5a', lo='#8a1a14'), hi='t', lo='b')
    pad = (cx - 3, h - 21)
    # the board: from the base to the crown, bands of colour, the rail
    top, foot = 20, h - 15
    bands = ['#2f62d8', '#2f9ad8', '#2eb85a', '#a8c83a', '#f2c230', '#f08a2a', '#e8503a', '#d8282e']
    for y in range(top, foot):
        v = (foot - y) / (foot - top)
        b = bands[min(len(bands) - 1, int(v * len(bands)))]
        for x in range(cx - 6, cx + 7):
            col = rgb(b)
            if x == cx - 6:
                col = tint(col, 0.3)
            elif x == cx + 6:
                col = shade(col, 0.35)
            elif x in (cx - 1, cx, cx + 1):
                col = rgb('#f4f4ee') if x != cx + 1 else rgb('#b8b8b0')            # the rail
            c.px(x, y, col)
        if int(v * len(bands) * 1.0) != int((foot - y - 1) / (foot - top) * len(bands)):
            for x in range(cx - 6, cx + 7):
                c.px(x, y, rgb('#1a1424'))                                         # a rung's line
    for y in range(top + 3, foot, 4):                                              # ticks either side of the rail
        c.px(cx - 3, y, rgb('#f4f4ee')); c.px(cx + 3, y, rgb('#1a1424'))
    # the side posts holding it up
    for px_ in (cx - 9, cx + 8):
        c.part(rows(px_, top + 8, px_ + 1, foot), Mat('#e8dcc0', hi='#fff4dc', lo='#a89878'), hi='l', lo='r')
    for y in range(top + 20, foot - 4, 22):
        line(c, cx - 8, y, cx - 7, y + 3, rgb('#a89878')); line(c, cx + 8, y, cx + 7, y + 3, rgb('#a89878'))
    # the crown and the bell
    c.part([(top - 2, cx - 9, cx + 9), (top - 1, cx - 9, cx + 9), (top, cx - 8, cx + 8), (top + 1, cx - 8, cx + 8)], Mat('#d8b040', hi='#fff0a0', lo='#8a6a20'), hi='t', lo='b')
    for k, x in enumerate(range(cx - 8, cx + 9, 4)):
        c.part([(top - 5, x, x), (top - 4, x - 1, x + 1), (top - 3, x - 1, x + 1)], Mat('#d8b040', hi='#fff0a0', lo='#8a6a20'), hi='tl', lo='r')
    bell_c = (cx, top - 11)
    c.part([(top - 16, cx - 1, cx + 1), (top - 15, cx - 3, cx + 3), (top - 14, cx - 4, cx + 4)] + rows(cx - 4, top - 13, cx + 4, top - 9) + [(top - 8, cx - 6, cx + 6), (top - 7, cx - 6, cx + 6)],
           Mat('#e8c040', hi='#fff4b0', lo='#a07a18'), hi='tl', lo='rb')
    c.px(cx - 2, top - 13, rgb('#ffffff')); c.px(cx - 2, top - 12, rgb('#fff4b0'))
    c.rect(cx - 1, top - 6, cx + 1, top - 6, rgb('#5a4a20'))                    # the clapper
    c.rect(cx, top - 19, cx, top - 17, rgb('#3a3a40'))                         # the bulb over it
    bulb(c, cx, top - 20)
    # TEST YOUR STRENGTH, in tiny letters up a placard on the left post
    c.part(rows(0, top + 6, 6, top + 57), Mat('#f4efe2', hi='#ffffff', lo='#b8b4a8'), hi='tl', lo='rb')
    for k, ch in enumerate('STRENGTH'):
        tiny(c, 2, top + 8 + k * 6, ch, '#c8282c')
    # the mallet leant against the base
    for k in range(18):
        x, y = w - 8 + k * 0.28, h - 12 - k
        c.px(round(x), round(y), rgb('#c89a5a')); c.px(round(x) + 1, round(y), rgb('#8a6434'))
    c.part(rows(w - 6, h - 34, w - 1, h - 29), Mat('#7a4a2a', hi='#a8744a', lo='#4a2a14'), hi='tl', lo='rb')
    c.rect(w - 6, h - 32, w - 1, h - 32, rgb('#c8ccd4'))
    return c, (cx, foot - 2, top + 2), bell_c, pad


FORTUNE_W, FORTUNE_H = 26, 50


def fortune():
    """The fortune teller's cabinet: a carved dark-wood case, a glass front with ZOLTAN inside (a turban with a jewel,
    a moustache, a crystal ball under his hands, lit purple), his name on a gilt board over it, a card slot, a coin slot.
    Returns it, the glass (from its top-left) and his eyes."""
    w, h = FORTUNE_W, FORTUNE_H
    c = Cv(w, h)
    wood = Mat('#5a2a1e', hi='#8a4a32', lo='#2a120c')
    c.part([(0, 4, w - 5), (1, 2, w - 3), (2, 1, w - 2)] + rows(0, 3, w - 1, 8), Mat('#d8b040', hi='#fff0a0', lo='#8a6a20'), hi='t', lo='b')   # the crest
    c.part(rows(1, 9, w - 2, h - 1), wood, hi='l', lo='rb')
    c.rect(2, 4, w - 3, 7, rgb('#2a120c'))
    c.part(ellipse(w / 2 - 0.5, 5.5, 1.6, 1.6), Mat('#c84ae8', hi='#f0b0ff', lo='#5a1a7a'), hi='tl', lo='rb')   # a jewel (no name: it was crammed)
    for dx in (-6, -4, 4, 6):
        c.px(round(w / 2 - 0.5 + dx), 5, rgb('#d8b040'))
    gx0, gy0, gx1, gy1 = 4, 11, w - 5, 32
    for y in range(gy0, gy1 + 1):
        for x in range(gx0, gx1 + 1):
            c.px(x, y, mix(rgb('#3a1a5a'), rgb('#7a3aa8'), 1 - abs(x - (gx0 + gx1) / 2) / 12))
    hx, hy = (gx0 + gx1) // 2, gy0 + 7
    c.part(ellipse(hx, hy - 3, 4.6, 3), Mat('#f4efe2', hi='#ffffff', lo='#b8b4a8'), hi='tl', lo='rb')     # turban
    c.px(hx, hy - 4, rgb('#e8343a')); c.px(hx, hy - 3, rgb('#ff8a8a'))
    c.part(ellipse(hx, hy + 1, 3.2, 3.2), Mat('#c88a5a', hi='#e8aa7a', lo='#8a5a3a'), hi='tl', lo='rb')     # face
    c.px(hx - 1, hy, rgb('#1a0e0a')); c.px(hx + 1, hy, rgb('#1a0e0a'))
    c.rect(hx - 2, hy + 2, hx + 2, hy + 2, rgb('#1a0e0a')); c.px(hx - 3, hy + 3, rgb('#1a0e0a')); c.px(hx + 3, hy + 3, rgb('#1a0e0a'))
    c.part(rows(hx - 6, hy + 5, hx + 6, gy1), Mat('#2a6a4a', hi='#4a9a6a', lo='#143a28'), hi='t', lo='')
    c.part(ellipse(hx, gy1 - 3, 3.4, 3), Mat('#8ad0ff', hi='#ffffff', lo='#3a7ab8'), hi='tl', lo='rb')    # the crystal ball
    for x in (hx - 5, hx + 4):
        c.rect(x, gy1 - 4, x + 1, gy1 - 3, rgb('#c88a5a'))
    c.rect(gx0, gy0, gx1, gy0, rgb('#c8b8e8'))
    c.px(gx0 + 1, gy0 + 1, rgb('#ffffff')); c.px(gx0 + 2, gy0 + 2, rgb('#e8e0f8'))
    c.part(rows(gx0 - 1, gy1 + 1, gx1 + 1, gy1 + 2), Mat('#d8b040', hi='#fff0a0', lo='#8a6a20'), hi='t', lo='b')
    # the card slot, the coin slot, a gilt scroll
    c.rect(6, gy1 + 6, w - 7, gy1 + 6, rgb('#0a0606')); c.rect(6, gy1 + 5, w - 7, gy1 + 5, rgb('#8a4a32'))
    c.part(rows(w // 2 - 2, gy1 + 9, w // 2 + 1, gy1 + 12), Mat('#c8ccd4', hi='#ffffff', lo='#7f848b'), hi='tl', lo='rb')
    c.rect(w // 2 - 1, gy1 + 10, w // 2, gy1 + 10, rgb('#1a1a20'))
    c.rect(3, h - 3, w - 4, h - 3, rgb('#d8b040'))
    for x in range(3, w - 3, 4):
        c.px(x, h - 2, rgb('#2a120c'))
    return c, (gx0, gy0, gx1 - gx0 + 1, gy1 - gy0 + 1), (hx, hy)


CART_W, CART_H = 50, 52


def popcorn_cart():
    """The popcorn and candy-floss cart: a red cart on two spoked wheels, a striped canopy on poles, the popcorn case
    (glass, heaped with popcorn, the kettle in it), the candy-floss drum beside it with a pink cloud on a stick, POPCORN on
    the front, a cooler of sodas slung under it. Returns it and its lamp (from its top-left)."""
    w, h = CART_W, CART_H
    c = Cv(w, h)
    stripes(c, 3, 0, w - 4, 8, ('#e8343a', '#f4efe2'), w=5, dark_top=0.2)
    valance(c, 2, w - 3, 9, ('#e8343a', '#f4efe2'), w=5, drop=3, bulbs=False)
    for px_ in (4, w - 6):
        post(c, px_, 12, 30, '#e8dcc0', 2)
    # the popcorn case: a glass box heaped with popcorn, the kettle hung inside
    gx0, gy0, gx1, gy1 = 7, 15, 27, 30
    c.part(rows(gx0 - 1, gy0 - 1, gx1 + 1, gy1 + 1), Mat('#d8282e', hi='#ff6a5a', lo='#8a1a14'), hi='tl', lo='rb')
    for y in range(gy0, gy1 + 1):
        for x in range(gx0, gx1 + 1):
            c.px(x, y, rgb('#fff2c0') if y > gy0 + 6 else rgb('#d8e8f0'))
            if y > gy0 + 6 and hsh(x, y, 950) % 3 == 0:
                c.px(x, y, rgb('#ffffff') if hsh(x, y, 951) % 2 else rgb('#f0c860'))
    c.part(rows(gx0 + 5, gy0 + 1, gx0 + 12, gy0 + 5), Mat('#9aa0a8', hi='#dfe3e8', lo='#5a5e68'), hi='tl', lo='rb')    # the kettle
    for k in range(10):
        c.px(gx0 + 2 + hsh(k, 1, 952) % 17, gy0 + 6 + hsh(k, 2, 952) % 3, rgb('#ffffff'))
    c.rect(gx0, gy0, gx1, gy0, rgb('#f4ffff'))
    # the candy-floss drum and a pink cloud on its stick
    c.part(rows(31, 24, 44, 30), Mat('#c8ccd4', hi='#ffffff', lo='#7f848b'), hi='tl', lo='rb')
    c.part(ellipse(37.5, 24, 6.5, 2), Mat('#9aa0a8', hi='#dfe3e8', lo='#5a5e68'), hi='t', lo='b')
    c.part(ellipse(38, 17, 4.5, 4), Mat('#ff9ad0', hi='#ffd0ec', lo='#d860a8'), hi='tl', lo='rb')
    c.px(36, 15, rgb('#ffe8f4')); c.px(37, 16, rgb('#ffe8f4'))
    c.rect(38, 21, 38, 23, rgb('#f4efe2'))
    c.part(ellipse(44, 14, 3, 2.6), Mat('#8ad0ff', hi='#d8f0ff', lo='#3a8ad8'), hi='tl', lo='rb')            # a blue one in a holder
    c.rect(44, 17, 44, 22, rgb('#f4efe2'))
    # the cart body with POPCORN on it, the wheels, the handle
    c.part(rows(2, 31, w - 3, 43), Mat('#c8282c', hi='#ff5a4a', lo='#7a1414'), hi='t', lo='rb')
    c.rect(2, 31, w - 3, 32, rgb('#d8b040'))
    word(c, 4, 34, 'POPCORN', '#ffe070', 1, edge=rgb('#5a0a0a'))
    stars(c, 3, 41, w - 4, 43, '#ffe070', every=4, seed=11)
    for wx in (10, w - 11):
        for y in range(40, 52):
            for x in range(wx - 6, wx + 7):
                d = math.hypot(x - wx, (y - 46) * 1.1)
                if 4.6 < d <= 6:
                    c.px(x, y, rgb('#2a2a30') if d > 5.4 else rgb('#6a6a72'))
                elif d <= 4.6 and (abs(x - wx) <= 0 or abs(y - 46) <= 0 or abs(abs(x - wx) - abs(y - 46)) == 0):
                    c.px(x, y, rgb('#d8b040'))
        c.px(wx, 46, rgb('#fff0a0'))
    return c, (16, 6)


GEN_W, GEN_H = 40, 30


def generator():
    """A trailer generator: a yellow box on a little trailer, louvres down its side, a stubby exhaust stack, the control
    panel with dials, HIGH VOLTAGE on a sign, a fuel can beside it."""
    w, h = GEN_W, GEN_H
    c = Cv(w, h)
    y0 = 6
    c.part(rows(3, y0, w - 6, y0 + 4), Mat('#f2c230', hi='#fff0a0', lo='#a8801a'), hi='t', lo='b')          # its top
    c.part(rows(3, y0 + 5, w - 6, h - 7), Mat('#e8b020', hi='#ffd860', lo='#8a6410'), hi='l', lo='rb')
    for x in range(6, 20, 2):                                                                             # louvres
        c.rect(x, y0 + 8, x, h - 10, rgb('#8a6410'))
    c.part(rows(22, y0 + 7, w - 9, h - 10), Mat('#3a3d46', hi='#6a6e78', lo='#1a1c22'), hi='tl', lo='rb')    # panel
    c.px(24, y0 + 9, rgb('#ff5a3a')); c.px(27, y0 + 9, rgb('#3aff6a')); c.rect(24, y0 + 11, 29, y0 + 11, rgb('#c8ccd4'))
    c.part(rows(w - 13, 0, w - 11, y0), Mat('#5a5e68', hi='#9aa0a8', lo='#2a2e36'), hi='l', lo='r')        # exhaust
    c.rect(w - 13, 0, w - 11, 0, rgb('#1a1a20'))
    c.part(rows(1, h - 6, w - 4, h - 5), Mat('#3a3d46', hi='#6a6e78', lo='#1a1c22'), hi='t', lo='b')        # the trailer bed
    for wx in (8, w - 12):
        c.part(ellipse(wx, h - 3, 3, 2.6), Mat('#2a2a30', hi='#5a5a62', lo='#101014'), hi='tl', lo='rb')
        c.px(wx, h - 3, rgb('#9aa0a8'))
    c.rect(w - 4, h - 6, w - 1, h - 6, rgb('#3a3d46'))                                                  # its hitch
    c.part(rows(5, y0 + 10, 13, y0 + 15), Mat('#f4f4ee', hi='#ffffff', lo='#b8b8b0'), hi='tl', lo='rb')    # a warning sign
    c.part([(y0 + 11, 9, 9), (y0 + 12, 8, 10), (y0 + 13, 7, 11)], Mat('#1a1a20'), hi='', lo='')
    c.px(9, y0 + 12, rgb('#f2c230'))
    return c


ARCH_W, ARCH_H = 76, 74


def entrance_arch():
    """The way in: two tall striped posts topped with gilt balls, and between them an arched sign board, CARNIVAL in
    big letters on red with bulbs all round its edge, pennants hanging under it. Its foot's middle is the middle of its
    bottom row. Returns it and where its bulbs are (from its top-left)."""
    w, h = ARCH_W, ARCH_H
    c = Cv(w, h)
    bulbs_ = []
    for px_ in (2, w - 7):
        c.part(rows(px_, 14, px_ + 4, h - 1), Mat('#f4efe2', hi='#ffffff', lo='#b8b4a8'), hi='l', lo='r')
        for y in range(14, h - 1):
            if (y + px_) % 8 < 3:
                for x in range(px_, px_ + 5):
                    c.px(x, y, shade(rgb('#d8282e'), 0.25 if x == px_ + 4 else 0) if x > px_ else rgb('#ff6a5a'))
        c.part(ellipse(px_ + 2, 11, 3, 3), Mat('#f2c230', hi='#fff0a0', lo='#a8801a'), hi='tl', lo='rb')
        c.rect(px_ - 1, h - 3, px_ + 5, h - 1, rgb('#3a3a40'))
    # the sign board: an arch over the top
    def inside(x, y):
        top = 6 + 8 * ((x - w / 2) / (w / 2 - 6)) ** 2
        return 7 <= x <= w - 8 and top <= y <= 30
    pts = [(x, y) for y in range(0, 32) for x in range(w) if inside(x, y)]
    for x, y in pts:
        edge = not inside(x, y - 1) or not inside(x - 1, y)
        low = not inside(x, y + 1) or not inside(x + 1, y)
        c.px(x, y, rgb('#ffe070') if edge else rgb('#7a1414') if low else rgb('#c8282c'))
    for x, y in pts:
        if (not inside(x, y - 1)) and x % 4 == 1:
            bulb(c, x, y - 1); bulbs_.append((x, y + 1))
    for x in range(9, w - 9, 4):
        bulb(c, x, 29); bulbs_.append((x, 31))
    tw = mc.sign_width('CARNIVAL')
    word(c, (w - tw) // 2, 15, 'CARNIVAL', '#fff4c0', 1, edge=rgb('#5a0a0a'))
    stars(c, 9, 9, w - 10, 13, '#ffe070', every=4, seed=5)
    # pennants hanging under the board
    for k, x in enumerate(range(10, w - 9, 5)):
        col = rgb(('#2f7ae0', '#f2c230', '#2eb85a', '#e8343a')[k % 4])
        for j in range(4):
            c.rect(x + j // 2, 33 + j, x + 3 - j // 2, 33 + j, col if j < 3 else shade(col, 0.3))
    return c, bulbs_


BW_W, BW_H = 60, 84


def boardwalk_arch():
    """The way on to the boardwalk arcade: a weathered blue-and-white painted archway, two plank posts, BOARDWALK on its
    top board and ARCADE on a hanging board under it with an arrow, a lifebuoy on one post, bulbs along the top.
    Returns it and where its bulbs are."""
    w, h = BW_W, BW_H
    c = Cv(w, h)
    bulbs_ = []
    wood = Mat('#e8e4d8', hi='#ffffff', lo='#a8a498')
    for px_ in (1, w - 7):
        c.part(rows(px_, 18, px_ + 5, h - 1), wood, hi='l', lo='r')
        for y in range(20, h - 2, 7):
            c.rect(px_ + 1, y, px_ + 4, y, rgb('#c8c4b8'))
        c.rect(px_, h - 4, px_ + 5, h - 1, rgb('#6a6a62'))
    c.part(rows(0, 6, w - 1, 17), Mat('#2a6ab0', hi='#5a9ae0', lo='#143a6a'), hi='tl', lo='rb')
    c.part([(2, 6, w - 7), (3, 3, w - 4), (4, 1, w - 2), (5, 0, w - 1)], Mat('#e8e4d8', hi='#ffffff', lo='#a8a498'), hi='t', lo='b')
    word(c, (w - mc.sign_width('BOARDWALK')) // 2, 8, 'BOARDWALK', '#ffffff', 1, edge=rgb('#0a2a4a'))
    for x in range(4, w - 3, 5):
        bulb(c, x, 3); bulbs_.append((x, 5))
    # the hanging board under it on two chains
    for x in (14, w - 15):
        for y in range(18, 23):
            c.px(x, y, rgb('#9aa0a8') if y % 2 else rgb('#5a5e68'))
    c.part(rows(8, 23, w - 9, 33), Mat('#f2c230', hi='#fff0a0', lo='#a8801a'), hi='tl', lo='rb')
    word(c, (w - mc.sign_width('ARCADE')) // 2, 25, 'ARCADE', '#c8282c', 1)   # (centred, no arrow: it ran into the board's edge)
    # a lifebuoy on the left post
    for y in range(36, 48):
        for x in range(0, 12):
            d = math.hypot(x - 5.5, y - 41.5)
            if 2.6 < d <= 5.4:
                ang = math.atan2(y - 41.5, x - 5.5)
                col = rgb('#e8343a') if int((ang + math.pi) / (math.pi / 2)) % 2 else rgb('#f4f4ee')
                if d > 4.6:
                    col = shade(col, 0.2)
                c.px(x, y, col)
    return c, bulbs_


def light_pole(h=60, flag='#e8343a'):
    """A timber pole for the strings of bulbs: lit down its left, a gilt cap, a pennant flying from the top. 11 wide.
    Returns it and the eye where the strings are tied (from its top-left)."""
    c = Cv(11, h)
    wood = Mat('#8a6440', hi='#b08454', lo='#5f4026')
    c.part(rows(4, 6, 6, h - 1), wood, hi='l', lo='r')
    for y in range(9, h - 2):
        if hsh(y, 3, 960) % 5 == 0:
            c.px(5, y, wood.lo)
    c.part(ellipse(5, 5, 1.8, 1.8), Mat('#f2c230', hi='#fff0a0', lo='#a8801a'), hi='tl', lo='rb')
    for j in range(5):
        c.rect(7, 1 + j // 2 + 1, 7 + 4 - j, 1 + j // 2 + 1, rgb(flag) if j < 4 else shade(rgb(flag), 0.3))
    c.rect(6, 0, 6, 5, rgb('#3a3a40'))
    c.rect(4, h - 3, 6, h - 1, shade(wood.base, 0.35))
    return c, (5, 9)


def crate(w=14, h=12, col='#b88a52', label=None):
    """A wooden crate seen from above and in front: the top boards lit, the front's slats and corner battens."""
    c = Cv(w, h)
    m = mat(col, 0.25)
    c.part(rows(0, 0, w - 1, 3), Mat(m.hi, hi=tint(m.hi, 0.2), lo=m.base), hi='t', lo='b')
    for x in range(3, w - 1, 4):
        c.rect(x, 0, x, 3, m.base)
    c.part(rows(0, 4, w - 1, h - 1), m, hi='l', lo='rb')
    for y in range(7, h - 1, 3):
        c.rect(1, y, w - 2, y, m.lo)
    c.rect(1, 4, 2, h - 2, m.hi); c.rect(w - 3, 4, w - 2, h - 2, m.lo)
    if label:
        tiny(c, 3, 6, label, '#3a2414')
    return c


def bale(w=24):
    """A big straw bale to sit on, seen from above and in front: its top in straw (lit), the cut face, two twines."""
    c = Cv(w, 15)
    straw = tones('#d8b25a', 0.14)
    for y in range(15):
        for x in range(w):
            top = y < 6
            i = (4 if y == 0 else 3) if top else 2
            if x == 0:
                i = min(4, i + 1)
            elif x == w - 1:
                i = 1
            if y == 14:
                i = 0
            if not top and hsh(x, y, 970) % 4 == 0:
                i = max(0, i - 1)
            if top and hsh(x // 2, y, 971) % 5 == 0:
                i = 2
            if top and hsh(x, y, 972) % 23 == 0:
                i = 4
            c.px(x, y, straw[i])
    for tx in (w // 3, w - 1 - w // 3):
        for y in range(15):
            c.px(tx, y, rgb('#3a6a9a') if y > 5 else rgb('#5a8aba'))
    for k in range(5):                                                   # loose straws on top
        x = 2 + hsh(k, 1, 973) % (w - 4)
        c.px(x, 1 + hsh(k, 2, 973) % 4, straw[4]); c.px(x + 1, 1 + hsh(k, 2, 973) % 4, straw[3])
    return c


BOARD_W, BOARD_H = 70, 62


def champs_board():
    """The midway's board of the best: a painted signboard on two legs, MIDWAY CHAMPS across its top on a red band, a
    dark panel under it ruled into four lines (the page writes each game's best on it), bulbs round the top. Returns it
    and the panel (from its top-left)."""
    w, h = BOARD_W, BOARD_H
    c = Cv(w, h)
    for lx in (8, w - 11):
        c.part(rows(lx, 30, lx + 2, h - 1), Mat('#8a6440', hi='#b08454', lo='#5f4026'), hi='l', lo='r')
    c.part(rows(0, 0, w - 1, 42), Mat('#d8b040', hi='#fff0a0', lo='#8a6a20'), hi='tl', lo='rb')
    c.part(rows(2, 2, w - 3, 10), Mat('#c8282c', hi='#ff5a4a', lo='#7a1414'), hi='t', lo='b')
    word(c, (w - mc.sign_width('CHAMPS')) // 2, 3, 'CHAMPS', '#fff4c0', 1)
    panel = (3, 12, w - 6, 28)
    c.part(rows(panel[0], panel[1], panel[0] + panel[2] - 1, panel[1] + panel[3] - 1), Mat('#1a2a22', hi='#2a3e32', lo='#0a140e'), hi='tl', lo='rb')
    for k in range(1, 4):
        c.rect(panel[0] + 1, panel[1] + k * 7, panel[0] + panel[2] - 2, panel[1] + k * 7, rgb('#2e4438'))
    return c, panel


# ══════════ the Ferris wheel: the frame and hub (in the picture), the rim and gondolas (the page's) ══════════

WHEEL_R = 62
HUB_R = 9


def wheel_frame(R=WHEEL_R, legs=58, foot=106):
    """The wheel's frame, seen from the front: two A-frame legs of red lattice from the ground to the hub, braced across,
    the hub a great gilt boss with its bolts and a star, the axle's end. The hub is at (W/2, HUB_Y) of the canvas; its feet
    `foot` below the hub, `legs` either side. Returns it and the hub (from its top-left)."""
    w = legs * 2 + 16
    hub_y = 12
    h = hub_y + foot + 2
    c = Cv(w, h)
    cx = w // 2
    red = Mat('#c8282c', hi='#ff6a5a', lo='#6a1414')
    for sgn in (-1, 1):
        fx = cx + sgn * legs
        thick(c, cx + sgn * 3, hub_y + 4, fx, hub_y + foot, 4, red)
        thick(c, cx + sgn * 9, hub_y + 6, fx - sgn * 10, hub_y + foot, 3, Mat('#a81e22', hi='#e84a3a', lo='#5a1010'))
        # lattice between the two members of each leg
        for k in range(1, 10):
            t0, t1 = k / 10, (k + 0.5) / 10
            ax_, ay_ = cx + sgn * 3 + (fx - cx - sgn * 3) * t0, hub_y + 4 + foot * t0
            bx_, by_ = cx + sgn * 9 + (fx - sgn * 10 - cx - sgn * 9) * t1, hub_y + 6 + (foot - 2) * t1
            line(c, round(ax_), round(ay_), round(bx_), round(by_), rgb('#f2c230') if k % 2 else rgb('#d8a020'))
        # its foot: a concrete pad
        c.part(rows(fx - 8, hub_y + foot - 1, fx + 8, hub_y + foot + 1), Mat('#a8a498', hi='#d6d3ca', lo='#6a675f'), hi='t', lo='b')
    # a cross brace between the legs, half way down
    yb = hub_y + foot * 0.62
    thick(c, cx - legs * 0.62 + 2, round(yb), cx + legs * 0.62 - 2, round(yb), 3, Mat('#a81e22', hi='#e84a3a', lo='#5a1010'))
    # the hub: a big boss, gilt, bolts round it, a star in its middle
    c.part(ellipse(cx, hub_y, HUB_R, HUB_R), Mat('#d8b040', hi='#fff0a0', lo='#8a6a20'), hi='tl', lo='rb')
    c.part(ellipse(cx, hub_y, HUB_R - 3, HUB_R - 3), Mat('#c8282c', hi='#ff6a5a', lo='#6a1414'), hi='tl', lo='rb')
    for k in range(8):
        a = k * math.pi / 4
        c.px(round(cx + math.cos(a) * (HUB_R - 1.5)), round(hub_y + math.sin(a) * (HUB_R - 1.5)), rgb('#5a4010'))
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        line(c, cx, hub_y, round(cx + math.cos(a) * 4), round(hub_y + math.sin(a) * 4), rgb('#fff4c0'))
    c.px(cx, hub_y, rgb('#ffffff'))
    return c, (cx, hub_y)


def rim_frame(R=WHEEL_R, rot=0.0, cell=None):
    """The wheel's turning part at one angle: the double rim (outer and inner hoops with a zigzag truss between them),
    sixteen spokes in pairs out from the hub, the bulbs round the rim and the eight hangers. Drawn on a canvas `cell`
    square with the hub at its middle; `rot` turns it (radians, the way the wheel goes)."""
    S = cell or (2 * R + 8)
    c = Cv(S, S)
    o = S / 2 - 0.5
    red = rgb('#d8282e')
    hi, lo = rgb('#ff7a6a'), rgb('#7a1414')
    gold, gold_lo = rgb('#f2c230'), rgb('#a8801a')
    # spokes: in pairs, from the hub to the inner rim, silver
    for k in range(GONDOLAS_N):
        for off in (-0.07, 0.07):
            a = rot + k * 2 * math.pi / GONDOLAS_N + off + math.pi / GONDOLAS_N
            for r in np.arange(HUB_R + 1, R - 5, 0.5):
                x, y = o - math.sin(a) * r, o + math.cos(a) * r
                c.px(round(x), round(y), rgb('#d6dae0') if (math.cos(a) - math.sin(a)) > 0 else rgb('#9aa0a8'))
    for k in range(GONDOLAS_N):                                          # the hanger spokes, heavier, to each gondola
        a = rot + k * 2 * math.pi / GONDOLAS_N
        for r in np.arange(HUB_R + 1, R, 0.5):
            x, y = o - math.sin(a) * r, o + math.cos(a) * r
            c.px(round(x), round(y), gold if (math.cos(a) - math.sin(a)) > 0 else gold_lo)
    # the rims
    for rr, col in ((R, None), (R - 5, None)):
        n = int(2 * math.pi * rr * 2.2)
        for i in range(n):
            a = i / n * 2 * math.pi
            x, y = o + math.cos(a) * rr, o + math.sin(a) * rr
            lit = -(math.cos(a) + math.sin(a))                           # (lit on its top-left)
            for d in (0, -1):
                xx, yy = o + math.cos(a) * (rr + d), o + math.sin(a) * (rr + d)
                c.px(round(xx), round(yy), hi if (lit > 0.5 and d == 0) else lo if lit < -0.6 else red)
    # the truss between the rims: a zigzag
    n = 48
    for i in range(n):
        a0 = rot + i / n * 2 * math.pi
        a1 = rot + (i + 1) / n * 2 * math.pi
        r0, r1 = (R - 1, R - 4) if i % 2 else (R - 4, R - 1)
        line(c, round(o + math.cos(a0) * r0), round(o + math.sin(a0) * r0), round(o + math.cos(a1) * r1), round(o + math.sin(a1) * r1), rgb('#f4efe2'))
    # bulbs round the rim (unlit: the page lights them at night)
    for i in range(32):
        a = rot + (i + 0.5) / 32 * 2 * math.pi
        x, y = round(o + math.cos(a) * (R + 1.5)), round(o + math.sin(a) * (R + 1.5))
        c.px(x, y, rgb('#fff4d0'))
    # the hangers: a gilt pin at the rim for each gondola
    for k in range(GONDOLAS_N):
        a = rot + k * 2 * math.pi / GONDOLAS_N
        x, y = o - math.sin(a) * R, o + math.cos(a) * R
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            c.px(round(x - 0.5) + dx, round(y - 0.5) + dy, gold if dx + dy == 0 else gold_lo)
    return c


GONDOLAS_N = 8
RIM_FRAMES = 24                                                          # over one gondola's step (an eighth of a turn)
RIM_COLS = 6


def rim_sheet(R=WHEEL_R):
    S = 2 * R + 8
    n_rows = (RIM_FRAMES + RIM_COLS - 1) // RIM_COLS
    sheet = Cv(S * RIM_COLS, S * n_rows)
    for k in range(RIM_FRAMES):
        f = rim_frame(R, k / RIM_FRAMES * 2 * math.pi / GONDOLAS_N, S)
        ox, oy = (k % RIM_COLS) * S, (k // RIM_COLS) * S
        a = f.a
        m = a[..., 3] > 0
        ys, xs = np.nonzero(m)
        for y, x in zip(ys, xs):
            sheet.px(ox + x, oy + y, tuple(int(v) for v in a[y, x, :3]))
    return sheet, S


GON_W, GON_H = 32, 42
GON_PIVOT = (16, 0)                                                     # where it hangs from, in its cell
GON_FEET = 34                                                           # the riders' feet, below the pivot
GON_COLOURS = ['#e8343a', '#2f7ae0', '#f2c230', '#2eb85a', '#d84ab8', '#f08a2a', '#3ac8c8', '#8a5ae8']


def gondola_sheet():
    """The gondolas, one cell each colour, two rows: the back (the hanger, the canopy with its scalloped edge, the
    seat's back) drawn behind the riders, and the front (the car's front panel and floor, a star on it) drawn in front
    of them. GON_W x GON_H cells, hung from GON_PIVOT."""
    n = len(GON_COLOURS)
    sheet = Cv(GON_W * n, GON_H * 2)
    for k, col in enumerate(GON_COLOURS):
        ox = k * GON_W
        b = Cv(GON_W, GON_H)
        f = Cv(GON_W, GON_H)
        m = mat(col, 0.3)
        # the back: the hanger bar, the canopy (its top seen from above, striped), the seat back
        b.rect(15, 0, 16, 5, rgb('#9aa0a8')); b.rect(16, 0, 16, 5, rgb('#5a5e68'))
        b.part([(5, 9, 22), (6, 6, 25)] + rows(4, 7, 27, 9), m, hi='t', lo='b')
        for x in range(4, 28):
            if (x // 4) % 2:
                for y in range(7, 10):
                    b.px(x, y, rgb('#f4efe2') if y < 9 else rgb('#c8c4b8'))
        for x in range(4, 28):
            if x % 4 in (1, 2):
                b.px(x, 10, m.lo)
        for px_ in (5, 26):
            b.rect(px_, 10, px_, 30, rgb('#d6dae0')); b.rect(px_ + 1, 10, px_ + 1, 30, rgb('#7f848b'))
        b.part(rows(6, 18, 25, 29), Mat(shade(m.base, 0.35), hi=shade(m.base, 0.2), lo=shade(m.base, 0.5)), hi='t', lo='')
        for x in range(7, 25, 3):
            b.rect(x, 19, x, 28, shade(m.base, 0.45))
        # the front: the car's tub, rounded at the bottom, its rim lit, a gold star on it
        spans = [(GON_FEET - 9, 3, 28)] + rows(3, GON_FEET - 8, 28, GON_FEET + 2) + [(GON_FEET + 3, 4, 27), (GON_FEET + 4, 6, 25), (GON_FEET + 5, 9, 22)]
        f.part(spans, m, hi='tl', lo='rb')
        f.rect(3, GON_FEET - 9, 28, GON_FEET - 9, rgb('#f4efe2')); f.rect(3, GON_FEET - 8, 28, GON_FEET - 8, rgb('#c8c4b8'))
        f.rect(4, GON_FEET - 6, 5, GON_FEET + 1, tint(m.base, 0.2))
        cx_, cy_ = 16, GON_FEET - 2
        for dy, (a_, b_) in enumerate(((0, 0), (-1, 1), (-3, 3), (-1, 1), (-2, -1), (1, 2))):
            for x in range(cx_ + a_, cx_ + b_ + 1):
                f.px(x, cy_ - 2 + dy, rgb('#ffd84a'))
        for x in range(6, 27, 5):
            f.px(x, GON_FEET - 7, rgb('#fff4d0'))                       # rivets
        for src, oy in ((b, 0), (f, GON_H)):
            a = mc.outline(np.pad(src.a, ((1, 1), (1, 1), (0, 0))))[1:-1, 1:-1]
            ys, xs = np.nonzero(a[..., 3] > 0)
            for y, x in zip(ys, xs):
                sheet.px(ox + x, oy + y, tuple(int(v) for v in a[y, x, :3]))
    return sheet


PUCK_CELL = 8


def puck_sheet():
    """The high striker's puck: a brass slider with a red stripe (frame 0), and lit up, ringing (frame 1)."""
    sheet = Cv(PUCK_CELL * 2, PUCK_CELL)
    for k in range(2):
        ox = k * PUCK_CELL
        m = Mat('#e8c040', hi='#fff4b0', lo='#a07a18') if k == 0 else Mat('#fff4b0', hi='#ffffff', lo='#e8c040')
        c = Cv(PUCK_CELL, PUCK_CELL)
        c.part(rows(1, 1, 6, 6), m, hi='tl', lo='rb')
        c.rect(1, 3, 6, 4, rgb('#d8282e') if k == 0 else rgb('#ff8a6a'))
        c.rect(2, 3, 5, 3, rgb('#ff6a5a') if k == 0 else rgb('#ffd0b0'))
        a = mc.outline(c.a)
        ys, xs = np.nonzero(a[..., 3] > 0)
        for y, x in zip(ys, xs):
            sheet.px(ox + x, y, tuple(int(v) for v in a[y, x, :3]))
    return sheet


MALLET_N, MALLET_CELL, MALLET_LEN = 16, 34, 15


def mallet_sheet():
    """The mallet, MALLET_N ways round (frame k points k / MALLET_N of a turn clockwise from straight up), each
    MALLET_CELL square with the grip's end at its middle: a pale wooden handle, a big red-banded wooden head across its
    end, a dark edge all round."""
    sheet = Cv(MALLET_CELL * MALLET_N, MALLET_CELL)
    ink = rgb('#1a1424')
    for k in range(MALLET_N):
        a = 2 * math.pi * k / MALLET_N
        dx, dy = math.sin(a), -math.cos(a)
        nx, ny = -dy, dx
        cell = Cv(MALLET_CELL, MALLET_CELL)
        o = MALLET_CELL // 2
        for i in range(0, MALLET_LEN * 3):
            u = i / 3
            x, y = o + dx * u, o + dy * u
            for j in (-0.5, 0, 0.5):
                cell.px(round(x + nx * j), round(y + ny * j), rgb('#d8b070') if j <= 0 else rgb('#a07a40'))
        hx, hy = o + dx * (MALLET_LEN + 2), o + dy * (MALLET_LEN + 2)
        for s in np.arange(-4.5, 4.6, 0.5):
            for t in np.arange(-2.5, 2.6, 0.5):
                x, y = hx + nx * s + dx * t, hy + ny * s + dy * t
                lit = -(nx * s + ny * s) * 0.3 - t * 0.2
                col = rgb('#c8282c') if abs(s) > 3 else rgb('#8a5a32') if lit < -0.4 else rgb('#c8945a') if lit > 0.4 else rgb('#a87444')
                cell.px(round(x), round(y), col)
        a2 = cell.a
        solid = a2[..., 3] > 0
        for yy in range(MALLET_CELL):
            for xx in range(MALLET_CELL):
                if solid[yy, xx]:
                    sheet.px(k * MALLET_CELL + xx, yy, tuple(int(v) for v in a2[yy, xx, :3]))
                elif any(0 <= yy + ddy < MALLET_CELL and 0 <= xx + ddx < MALLET_CELL and solid[yy + ddy, xx + ddx] for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    sheet.px(k * MALLET_CELL + xx, yy, ink)
    return sheet


BAL_W, BAL_H = 7, 10


def balloon_sheet():
    """The balloons on the dart board: one cell each colour of carnival.BALLOON_COLOURS, then gold, then a popped one
    (rags of rubber round the pin). Each round, lit at its top left with a bright spot, the knot at the bottom."""
    cols = ['#e8343a', '#2f7ae0', '#3ac8c8', '#2eb85a', '#d84ab8', '#d8502a', '#ffd23a']
    sheet = Cv(BAL_W * (len(cols) + 1), BAL_H)
    for k, col in enumerate(cols):
        ox = k * BAL_W
        t = tones(col, 0.18)
        for y in range(8):
            for x in range(BAL_W):
                d = ((x - 3) / 3.2) ** 2 + ((y - 3.6) / 3.9) ** 2
                if d > 1:
                    continue
                lit = (3 - x) * 0.4 + (3.6 - y) * 0.4
                sheet.px(ox + x, y, t[4] if lit > 1.6 else t[3] if lit > 0.4 else t[2] if lit > -1.2 else t[1])
        sheet.px(ox + 2, 1, rgb('#ffffff')); sheet.px(ox + 1, 2, tint(t[4], 0.4))
        sheet.px(ox + 3, 8, t[0]); sheet.px(ox + 3, 9, rgb('#3a3a40'))
        if col == '#ffd23a':                                         # gold foil: glints, and a star
            sheet.px(ox + 4, 2, rgb('#ffffff')); sheet.px(ox + 5, 4, rgb('#fff4b0')); sheet.px(ox + 2, 5, rgb('#fff4b0'))
            sheet.px(ox + 3, 4, rgb('#fffbe0')); sheet.px(ox + 3, 3, rgb('#c87a00')); sheet.px(ox + 3, 5, rgb('#c87a00'))
            for y in range(8):                                       # a bright foil rim all round
                for x in range(BAL_W):
                    d = ((x - 3) / 3.2) ** 2 + ((y - 3.6) / 3.9) ** 2
                    if 0.62 < d <= 1 and (x + y) % 2 == 0:
                        sheet.px(ox + x, y, rgb('#fff6c0'))
    ox = len(cols) * BAL_W
    for (x, y, c_) in ((1, 3, '#a81e22'), (2, 4, '#e8343a'), (4, 3, '#a81e22'), (5, 5, '#e8343a'), (3, 6, '#a81e22'), (2, 7, '#e8343a'), (4, 7, '#a81e22')):
        sheet.px(ox + x, y, rgb(c_))
    sheet.px(ox + 3, 4, rgb('#c8ccd4')); sheet.px(ox + 3, 5, rgb('#5a5e68'))
    return sheet


def balloon_bunch(seed=0):
    """A balloon seller's bunch tied to a stake: a dozen balloons in a cloud, their strings gathered down to the stake,
    a couple of foil stars among them. Its foot is the middle of its bottom row."""
    c = Cv(26, 50)
    cols = ['#e8343a', '#2f7ae0', '#f2c230', '#2eb85a', '#d84ab8', '#f08a2a', '#3ac8c8']
    spots = [(13, 8), (7, 11), (19, 10), (10, 4), (16, 3), (4, 5), (22, 5), (13, 14), (8, 17), (18, 16), (3, 13), (23, 13)]
    for k, (x, y) in sorted(enumerate(spots), key=lambda q: q[1][1]):
        for j in range(30 - y):
            t = j / max(1, 30 - y)
            c.px(round(x + (13 - x) * t), y + 4 + j, rgb('#d8d4ca') if k % 2 else rgb('#b8b4aa'))
    for k, (x, y) in enumerate(spots):
        t = tones(cols[(k + seed) % len(cols)], 0.18)
        for yy in range(y - 3, y + 4):
            for xx in range(x - 3, x + 4):
                d = ((xx - x) / 3.1) ** 2 + ((yy - y) / 3.6) ** 2
                if d <= 1:
                    lit = (x - xx) * 0.5 + (y - yy) * 0.5
                    c.px(xx, yy, t[4] if lit > 1.5 else t[3] if lit > 0.3 else t[2] if lit > -1.2 else t[1])
        c.px(x - 1, y - 2, rgb('#ffffff'))
        c.px(x, y + 4, t[0])
    c.part(rows(12, 32, 14, 49), Mat('#8a6440', hi='#b08454', lo='#5f4026'), hi='l', lo='r')
    c.rect(11, 33, 15, 34, rgb('#e8e4d8'))
    return c


def barrel_planter(flower='#e8343a'):
    """A half barrel full of flowers: staves and two iron hoops, a mound of leaves, flowers on it."""
    c = Cv(18, 18)
    c.part(rows(1, 8, 16, 17), Mat('#8a5a32', hi='#b8844a', lo='#5a3a1e'), hi='l', lo='rb')
    for x in range(3, 16, 3):
        c.rect(x, 9, x, 16, rgb('#6a4424'))
    for y in (10, 15):
        c.rect(1, y, 16, y, rgb('#3a3a40'))
    for k in range(40):
        x, y = 2 + hsh(k, 1, 980) % 14, 1 + hsh(k, 2, 980) % 8
        if ((x - 8.5) / 8) ** 2 + ((y - 7) / 6.5) ** 2 < 1:
            c.px(x, y, rgb(('#2f7a3a', '#3f8a3c', '#5dae4f')[hsh(k, 3, 980) % 3]))
    for k in range(9):
        x, y = 3 + hsh(k, 4, 980) % 12, 2 + hsh(k, 5, 980) % 6
        c.px(x, y, rgb(flower)); c.px(x + 1, y, tint(rgb(flower), 0.3)); c.px(x, y + 1, shade(rgb(flower), 0.3))
    return c


def a_sign(lines, bg='#f4efe2', fg='#c8282c'):
    """A folding A-board sign: a painted board on a wooden frame, a few words in small letters, an arrow."""
    w = max(tiny_w(t) for t in lines) + 6
    h = len(lines) * 6 + 12
    c = Cv(w, h)
    c.part(rows(0, 0, w - 1, h - 6), Mat(bg, hi='#ffffff', lo='#a8a498'), hi='tl', lo='rb')
    c.rect(0, 0, w - 1, 0, rgb('#8a6440'))
    for k, t in enumerate(lines):
        tiny(c, (w - tiny_w(t)) // 2, 3 + k * 6, t, fg)
    for lx in (1, w - 3):
        c.part(rows(lx, h - 6, lx + 1, h - 1), Mat('#8a6440', hi='#b08454', lo='#5f4026'), hi='l', lo='r')
    return c


def stake_pile():
    """The big top's spares: a coil of rope, a few iron stakes and a mallet lying in the grass."""
    c = Cv(26, 10)
    for k in range(4):
        y = 2 + k * 2
        c.rect(2 + k, y, 16 + k, y, rgb('#7f848b')); c.px(2 + k, y, rgb('#c8ccd4')); c.px(17 + k, y, rgb('#4a4e56'))
    for y in range(2, 10):
        for x in range(16, 26):
            d = math.hypot(x - 21, (y - 5.5) * 1.4)
            if 1.5 < d < 4.6 and int(d * 2) % 2 == 0:
                c.px(x, y, rgb('#d8c08a'))
            elif 1.5 < d < 4.6:
                c.px(x, y, rgb('#a8905a'))
    return c
