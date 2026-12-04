"""The diner's own kit, for scripts/basement/diner.py (a file starting with _ is not a fit-out: the basement script skips
it). Each function returns a canvas of its own (mc.Cv), drawn in the house style: lit from the top left, a lit edge and a
shaded one on every part, texture in the material; the outline is put on when it is placed.

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here."""
import math

mc = rgb = mix = shade = tint = Mat = Cv = rows = ellipse = hsh = noise = None


def setup(m):
    global mc, rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise
    mc = m
    rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise = m.rgb, m.mix, m.shade, m.tint, m.Mat, m.Cv, m.rows, m.ellipse, m.hsh, m.noise


# ── the diner's colours ──
CHROME = None


def mats():
    """The materials, made once setup() has given us Mat."""
    global CHROME
    if CHROME is None:
        CHROME = dict(
            chrome=Mat('#b8c0cc', hi='#f2f6fa', lo='#5c6674'),
            steel=Mat('#9aa2ac', hi='#cfd6de', lo='#5a626c'),
            red=Mat('#c8262e', hi='#f0545a', lo='#7a1018'),
            redd=Mat('#9a1a22', hi='#c8363e', lo='#5a0c12'),
            teal=Mat('#3cb4a8', hi='#7ae0d4', lo='#1e6e66'),
            cream=Mat('#f2e8d0', hi='#fffaf0', lo='#c8b896'),
            black=Mat('#26262c', hi='#4a4a54', lo='#121216'),
            wood=Mat('#8a5a34', hi='#b07a4a', lo='#56361c'),
        )
    return CHROME


def line(c, x0, y0, x1, y1, col, every=1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(0, int(n) + 1, every):
        c.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), col)


# a little three-by-five letter, for menus, labels and price cards (each letter checked at size: N has its diagonal)
TINY = {
    'A': '010 101 111 101 101', 'B': '110 101 110 101 110', 'C': '011 100 100 100 011', 'D': '110 101 101 101 110',
    'E': '111 100 110 100 111', 'F': '111 100 110 100 100', 'G': '011 100 101 101 011', 'H': '101 101 111 101 101',
    'I': '111 010 010 010 111', 'J': '001 001 001 101 010', 'K': '101 101 110 101 101', 'L': '100 100 100 100 111',
    'M': '101 111 111 101 101', 'N': '101 111 111 111 101', 'O': '010 101 101 101 010', 'P': '110 101 110 100 100',
    'Q': '010 101 101 110 011', 'R': '110 101 110 101 101', 'S': '011 100 010 001 110', 'T': '111 010 010 010 010',
    'U': '101 101 101 101 111', 'V': '101 101 101 101 010', 'W': '101 101 111 111 101', 'X': '101 101 010 101 101',
    'Y': '101 101 010 010 010', 'Z': '111 001 010 100 111',
    '0': '111 101 101 101 111', '1': '010 110 010 010 111', '2': '110 001 010 100 111', '3': '110 001 010 001 110',
    '4': '101 101 111 001 001', '5': '111 100 110 001 110', '6': '011 100 111 101 111', '7': '111 001 010 010 010',
    '8': '111 101 111 101 111', '9': '111 101 111 001 110', '$': '011 110 010 011 110', '.': '000 000 000 000 010',
    ' ': '000 000 000 000 000', '-': '000 000 111 000 000', '!': '010 010 010 000 010', '/': '001 001 010 100 100',
    "'": '010 010 000 000 000', '&': '010 101 010 101 011', ':': '000 010 000 010 000', '+': '000 010 111 010 000',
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


def ball(c, cx, cy, r, col, glint=True):
    """A shiny ball: lit from the top left, a glint, shade round its lower right."""
    col = rgb(col) if isinstance(col, str) else col
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            d = math.hypot(x - cx, y - cy)
            if d > r + 0.2:
                continue
            lit = -((x - cx) + (y - cy)) / (2 * r)
            c.px(x, y, tint(col, 0.35 * lit) if lit > 0.15 else shade(col, -0.45 * lit) if lit < -0.15 else col)
    if glint:
        c.px(int(round(cx - r / 2)), int(round(cy - r / 2)), rgb('#ffffff'))


# ══════════ seats ══════════

def stool(c, x, sy, cushion='#c8262e'):
    """A counter stool seen from behind its sitter (whose feet are at (x, sy)): a fat red vinyl cushion with a chrome band
    round it, a chrome column down to a chrome foot ring and a weighted foot. 12 across, the column 2."""
    m = mats()
    red = Mat(cushion, hi=tint(rgb(cushion), 0.3), lo=shade(rgb(cushion), 0.35))
    ch = m['chrome']
    for y, a, b in ((sy - 5, -4, 3), (sy - 4, -5, 4), (sy - 3, -6, 5), (sy - 2, -6, 5)):
        for xx in range(x + a, x + b + 1):
            col = red.hi if y == sy - 5 else red.base if y < sy - 2 else red.lo
            if xx in (x + a, x + b) and y > sy - 5:
                col = shade(col, 0.2)
            c.px(xx, y, col)
    c.rect(x - 4, sy - 4, x - 2, sy - 4, tint(red.hi, 0.3))                    # its sheen
    for xx in range(x - 3, x + 3, 2):
        c.px(xx, sy - 3, tint(red.base, 0.08))                               # the piping's stitches
    for y in (sy - 1, sy):                                                    # the chrome band round its side
        for xx in range(x - 6, x + 6):
            u = (xx - x + 6) / 11
            col = ch.hi if 0.15 < u < 0.35 else ch.lo if u > 0.8 else ch.base
            c.px(xx, y, shade(col, 0.15) if y == sy else col)
    c.rect(x - 4, sy + 1, x + 3, sy + 1, ch.lo)
    c.rect(x - 1, sy + 2, x - 1, sy + 10, ch.hi); c.rect(x, sy + 2, x, sy + 10, ch.lo)
    c.rect(x - 4, sy + 6, x + 3, sy + 6, ch.base); c.rect(x - 3, sy + 5, x + 2, sy + 5, ch.hi)    # the foot ring
    c.rect(x - 4, sy + 7, x + 3, sy + 7, ch.lo)
    c.rect(x - 3, sy + 11, x + 2, sy + 11, rgb('#3a3a42')); c.rect(x - 4, sy + 12, x + 3, sy + 12, rgb('#1e1e24'))
    c.px(x - 3, sy + 11, rgb('#6a6a74'))


# ══════════ props ══════════

def jukebox():
    """A bubbler jukebox standing on the floor, seen from the front and a little above: a walnut cabinet under a glowing
    arch of amber, orange and red, the record changer behind a dome of glass, the title strips and their buttons, a
    chrome-latticed grille, pilasters of coloured light with bubbles rising in them, on a plinth. 28 wide, 50 tall."""
    m = mats()
    ch = m['chrome']
    w, h = 28, 50
    c = Cv(w, h)
    cx, acy, ar = 13.5, 14, 13
    cab = Mat('#6a2c14', hi='#9a4a24', lo='#381408')
    tubes = [rgb('#ff3a1a'), rgb('#ff7a1a'), rgb('#ffb21a'), rgb('#ffe05a')]
    for y in range(0, h):
        for x in range(0, w):
            if y < acy:
                d = math.hypot(x - cx, y - acy)
                if d > ar + 0.4:
                    continue
                if d > ar - 1.2:
                    col = cab.hi if x < cx else cab.lo
                elif d > ar - 5.2:
                    col = tubes[min(3, int(ar - 1.2 - d))]
                    if (x + y) % 5 == 0:
                        col = tint(col, 0.4)
                    if x > cx + 5:
                        col = shade(col, 0.1)
                elif d > ar - 6.4:
                    col = ch.hi if y < acy - 4 else ch.base
                else:
                    col = rgb('#2a1430')
            elif x <= 4 or x >= w - 5:
                t = (y - acy) / (h - 8 - acy)
                if 1 <= x <= 3 or w - 4 <= x <= w - 2:
                    col = mix(rgb('#ffcf3a'), rgb('#e0301a'), t) if x < 14 else mix(rgb('#5ae8ff'), rgb('#3a60ff'), t)
                else:
                    col = cab.lo if x in (0, w - 1) else ch.base
                if y >= h - 7:
                    col = cab.base
            else:
                continue
            c.px(x, y, col)
    c.part(rows(5, acy, w - 6, h - 7), cab, hi='l', lo='r')
    # the record and its arm under the dome
    c.part(ellipse(cx, acy - 3, 6, 2), Mat('#101010', hi='#3a3a3a', lo='#050505'), hi='t', lo='b')
    c.px(13, acy - 3, rgb('#e03a2a')); c.px(14, acy - 3, rgb('#e03a2a'))
    c.rect(18, acy - 7, 18, acy - 4, ch.hi); c.px(17, acy - 4, ch.hi)
    c.px(9, acy - 8, rgb('#a08ac0')); c.px(10, acy - 9, rgb('#a08ac0'))
    # the title strips and the buttons
    c.rect(6, acy + 1, w - 7, acy + 10, ch.lo)
    c.rect(7, acy + 2, w - 8, acy + 9, rgb('#f6ecc8'))
    for k in range(4):
        y = acy + 3 + k * 2
        c.rect(8, y, 12, y, rgb('#c23b3b') if k % 2 else rgb('#3a5aa0'))
        c.rect(15, y, w - 9, y, rgb('#3a5aa0') if k % 2 else rgb('#c23b3b'))
    c.rect(13, acy + 2, 14, acy + 9, ch.lo)
    for x in range(7, w - 7, 2):
        c.px(x, acy + 12, ch.hi); c.px(x, acy + 13, ch.lo)
    c.px(8, acy + 12, rgb('#ff5a5a'))
    # the grille, with a gold crest
    sy0, sy1 = acy + 15, h - 9
    for y in range(sy0, sy1 + 1):
        for x in range(6, w - 6):
            lat = (x + y) % 4 == 0 or (x - y) % 4 == 0
            c.px(x, y, (ch.hi if (x + y) % 8 == 0 else ch.base) if lat else rgb('#2a0e14'))
    c.rect(6, sy0 - 1, w - 7, sy0 - 1, ch.hi); c.rect(6, sy1 + 1, w - 7, sy1 + 1, ch.lo)
    c.part(ellipse(cx, (sy0 + sy1) // 2, 3, 2.5), Mat('#d8b040', hi='#fff0a0', lo='#8a6a10'), hi='tl', lo='rb')
    for x in (2, w - 3):                                                       # bubbles in the pilasters
        for y in range(acy + 3 + (x % 3), h - 8, 5):
            c.px(x, y, rgb('#fffbe8'))
    c.part(rows(0, h - 6, w - 1, h - 2), Mat('#3a1a0a', hi='#5a2a14', lo='#1a0a04'), hi='t', lo='b')
    c.rect(3, h - 4, w - 4, h - 4, ch.hi); c.rect(3, h - 3, w - 4, h - 3, ch.lo)
    c.rect(1, h - 1, 3, h - 1, rgb('#1a0a04')); c.rect(w - 4, h - 1, w - 2, h - 1, rgb('#1a0a04'))
    return c


def gumball():
    """A gumball machine on its red stand: a glass globe heaped with coloured gumballs, a red cap, the coin mechanism with
    its chrome handle and the little door the gumball rolls out of, on a red column and a round foot. 14 wide, 34 tall.
    Returns it and where its chute's mouth is (for the page's gumball rolling out)."""
    m = mats()
    w, h = 16, 36
    c = Cv(w, h)
    red = Mat('#d02a30', hi='#f86a6a', lo='#801018')
    c.part(rows(5, 0, 10, 1), red, hi='t', lo='b')                             # the cap's knob
    c.part([(2, 3, 12), (3, 2, 13)], red, hi='t', lo='b')                       # the cap
    gx, gy, gr = 7.5, 10, 6.6
    cols = ['#f0484a', '#ffd23a', '#4ab0f0', '#5ad05a', '#f07ad0', '#ffffff', '#ff9a2a', '#9a6af0']
    for y in range(4, 17):
        for x in range(0, w):
            d = math.hypot(x - gx, y - gy)
            if d > gr + 0.3:
                continue
            if d > gr - 0.8:
                col = rgb('#cfe6f0') if x < gx else rgb('#7aa0b4')
            else:
                k = hsh(x // 2, (y + (x // 2) % 2) // 2, 61) % len(cols)
                col = rgb(cols[k])
                if (x + y) % 2 == 0 and ((x % 2) == 0):
                    col = shade(col, 0.2)
                if y < 7:
                    col = mix(col, rgb('#dff4ff'), 0.35)                       # (the globe's top, above the heap)
            c.px(x, y, col)
    c.px(4, 7, rgb('#ffffff')); c.px(4, 8, rgb('#ffffff')); c.px(5, 6, rgb('#ffffff'))   # the glint on the glass
    c.part(rows(2, 17, 13, 18), Mat('#b8c0cc', hi='#f2f6fa', lo='#5c6674'), hi='t', lo='b')   # the collar
    c.part(rows(3, 19, 12, 26), red, hi='tl', lo='rb')                           # the body with the mechanism
    c.part(ellipse(7.5, 21.5, 2.2, 2.2), m['chrome'], hi='tl', lo='rb')          # the coin wheel
    c.rect(7, 21, 8, 22, rgb('#3a3a42'))
    c.rect(10, 21, 12, 21, m['chrome'].hi)                                        # its handle
    c.rect(6, 24, 9, 26, rgb('#2a0a0e')); c.rect(6, 24, 9, 24, m['chrome'].lo)    # the little door
    c.part(rows(6, 27, 9, 32), red, hi='l', lo='r')                              # the column
    c.part([(33, 3, 12), (34, 2, 13), (35, 2, 13)], red, hi='t', lo='b')        # the round foot
    c.rect(4, 33, 11, 33, tint(red.hi, 0.2))
    return c, (8, 25)


def coat_stand():
    """A bentwood coat stand with a hat and a coat on it, an umbrella leaning on its foot. 18 wide, 54 tall."""
    w, h = 20, 56
    c = Cv(w, h)
    wood = Mat('#5a3420', hi='#8a5a34', lo='#2a1608')
    c.part(rows(9, 4, 10, h - 4), wood, hi='l', lo='r')                         # the pole
    c.part(ellipse(9.5, 3, 2, 2), wood, hi='tl', lo='rb')                        # the knob on top
    for (x0, y0, x1, y1) in ((9, 10, 3, 6), (10, 10, 16, 6), (9, 14, 4, 12), (10, 14, 15, 12)):
        line(c, x0, y0, x1, y1, wood.base)
        c.px(x1, y1 - 1, wood.hi)
    for (x0, x1) in ((2, 9), (10, 17)):                                           # the bentwood feet
        line(c, 9 if x0 == 2 else 10, h - 6, x0 if x0 == 2 else x1, h - 1, wood.base)
    c.rect(4, h - 1, 15, h - 1, wood.lo)
    # a trilby on the left hook
    hat = Mat('#4a4038', hi='#6a5e52', lo='#2a2420')
    c.part([(4, 2, 7), (5, 1, 8), (6, 0, 9), (7, 1, 8)], hat, hi='t', lo='b')
    c.rect(1, 6, 8, 6, rgb('#8a2a22'))                                            # its band
    # a coat on the right hook: a long red-checked mackinaw hanging down
    for y in range(7, 34):
        for x in range(11, 18 - (1 if y < 10 else 0)):
            k = ((x // 2) + (y // 2)) % 2
            col = rgb('#b8282c') if k else rgb('#2a1a1a')
            if x == 11:
                col = shade(col, 0.25)
            elif x >= 16:
                col = shade(col, 0.15)
            if y < 9:
                col = shade(col, 0.1)
            c.px(x, y, col)
    c.rect(11, 22, 17, 22, rgb('#1a1010'))                                        # its belt line
    # an umbrella leant on the foot, furled, its crook at the top
    um = Mat('#2a3a6a', hi='#4a5a9a', lo='#16203e')
    for y in range(32, h - 1):
        x = 15 + (y - 32) // 8
        c.px(x, y, um.base); c.px(x + 1, y, um.lo)
        if y % 5 == 0:
            c.px(x, y, um.hi)
    c.px(15, 31, rgb('#6a4a2a')); c.px(16, 30, rgb('#6a4a2a')); c.px(17, 31, rgb('#6a4a2a'))
    return c


def newsbox():
    """A newspaper box on the pavement, seen from the front and a little above: a blue steel box on legs, its top lit, its
    name across the top, a window onto the paper's front page and a coin slot. 18 wide, 27 tall."""
    w, h = 18, 27
    c = Cv(w, h)
    blue = Mat('#2a5aa8', hi='#5a8ade', lo='#163468')
    c.part(rows(0, 0, w - 1, 2), Mat('#3a6ab8', hi='#7aa6ea', lo='#2a5aa8'), hi='t', lo='b')
    c.part(rows(0, 3, w - 1, 20), blue, hi='tl', lo='rb')
    c.rect(2, 5, w - 3, 6, rgb('#f4f0e6')); c.rect(2, 6, w - 3, 6, rgb('#c8c4b8'))   # the paper's masthead band (no lettering: it ran to the box's edge)
    c.rect(2, 10, w - 3, 16, rgb('#1a2a44'))                                      # the window
    c.rect(3, 11, w - 4, 15, rgb('#ece6d4'))                                      # the front page behind it
    c.rect(4, 11, w - 5, 11, rgb('#2a2a30'))                                      # its headline
    c.rect(4, 13, 8, 15, rgb('#7a7a82'))                                          # a photograph
    for y in (13, 15):
        c.rect(10, y, w - 5, y, rgb('#9a968a'))
    c.px(3, 11, rgb('#ffffff'))
    c.rect(3, 18, 5, 19, rgb('#c8c8d0')); c.px(4, 18, rgb('#2a2a30'))             # the coin slot
    c.rect(11, 18, 14, 18, rgb('#c8c8d0'))                                        # the handle
    for x in (1, w - 2):
        c.rect(x, 21, x, h - 1, rgb('#22262e')); c.px(x, 21, rgb('#5a6070'))
    return c


def phone_booth():
    """A pay phone on its own stand outside: a steel hood over the phone (its handset in the cradle, the dial, the coin
    slot, a phone book on a chain), on a post. 16 wide, 48 tall."""
    m = mats()
    w, h = 22, 50
    c = Cv(w, h)
    inner = Cv(18, 50)
    c0 = c
    c = inner
    hood = Mat('#3a4a6a', hi='#6a7aa0', lo='#1e2840')
    c0.part([(0, 2, 19), (1, 1, 20), (2, 0, 21)], hood, hi='t', lo='b')         # the hood's roof
    c0.part(rows(0, 3, 21, 28), hood, hi='tl', lo='rb')                         # its back and sides
    c0.rect(2, 4, 19, 26, rgb('#16202e'))                                         # the inside of the hood
    c0.ascii(['.#######.', '##.....##', '#.......#', '#.......#'], {'#': rgb('#f2c230')}, ox=6, oy=6)   # a handset sign (PHONE ran onto the hood)
    c.part(rows(4, 12, 13, 24), m['steel'], hi='tl', lo='rb')                    # the phone
    c.part(rows(5, 12, 7, 22), Mat('#26262c', hi='#4a4a54', lo='#121216'), hi='l', lo='r')   # the handset, in its cradle
    c.rect(4, 12, 8, 12, rgb('#3a3a44')); c.rect(4, 22, 8, 22, rgb('#3a3a44'))
    c.part(ellipse(10.5, 16, 2.4, 2.4), Mat('#d8dce2', hi='#ffffff', lo='#8a909a'), hi='tl', lo='rb')   # the dial
    for a in range(0, 360, 45):
        c.px(round(10.5 + 1.7 * math.cos(math.radians(a))), round(16 + 1.7 * math.sin(math.radians(a))), rgb('#3a3a44'))
    c.rect(10, 20, 12, 20, rgb('#1a1a20'))                                       # the coin slot
    c.rect(10, 22, 12, 23, rgb('#5a6068'))                                       # the coin return
    line(c, 6, 23, 6, 27, rgb('#7a7a84'))                                         # the cord
    c.part(rows(3, 25, 14, 27), Mat('#c8a040', hi='#f0d070', lo='#8a6a20'), hi='t', lo='b')   # the phone book
    c.part(rows(7, 29, 10, h - 3), m['steel'], hi='l', lo='r')                  # the post
    c.part(rows(4, h - 2, 13, h - 1), Mat('#6a6e76', hi='#a8acb4', lo='#3a3e46'), hi='t', lo='b')
    c0.paste(inner, 2, 0)
    return c0


def pole_sign():
    """The diner's sign: a tall steel pole and, high on it, a box with DINER in red neon on a cream face with a chasing
    border of bulbs and a teal arrow pointing down at the door, and under that a smaller box saying OPEN ALL NIGHT.
    Returns it, where the neon's letters are (for the page's lit copy), the bulbs, and its pole's foot (from its
    top-left corner)."""
    m = mats()
    w, h = 64, 292
    c = Cv(w, h)
    steel = Mat('#7a828c', hi='#b8c0ca', lo='#3e464e')
    px0 = 30
    c.part(rows(px0, 60, px0 + 4, h - 4), steel, hi='l', lo='r')                 # the pole
    for y in range(70, h - 6, 24):
        c.rect(px0, y, px0 + 4, y, steel.lo); c.rect(px0, y + 1, px0 + 4, y + 1, steel.hi)   # its joints
    c.part(rows(px0 - 3, h - 4, px0 + 7, h - 1), Mat('#9c9890', hi='#c8c4ba', lo='#6a665e'), hi='t', lo='b')   # its concrete foot
    # the big box: DINER
    bx0, by0, bx1, by1 = 0, 0, w - 1, 34
    c.part(rows(bx0, by0, bx1, by1), Mat('#c8262e', hi='#f0545a', lo='#7a1018'), hi='tl', lo='rb')
    c.part(rows(bx0 + 3, by0 + 3, bx1 - 3, by1 - 3), Mat('#f4ead2', hi='#fffaf0', lo='#d0c2a0'), hi='tl', lo='rb')
    bulbs = []
    for x in range(bx0 + 3, bx1 - 1, 4):
        bulbs += [(x, by0 + 1), (x, by1 - 1)]
    for y in range(by0 + 5, by1 - 2, 4):
        bulbs += [(bx0 + 1, y), (bx1 - 1, y)]
    for (x, y) in bulbs:
        c.px(x, y, rgb('#fff0b0'))
    tx = (w - (5 * 10 + 4)) // 2                                                  # (five letters ten wide, a dot between)
    word = Cv(w, h)
    for i, ch in enumerate('DINER'):
        mc.sign(word, tx + i * 11, 9, ch, 2, rgb('#e8203a'), rgb('#ff9aa8'), rgb('#7a0a18'))
    c.paste(word, 0, 0)
    lit = Cv(w, h)
    for i, ch in enumerate('DINER'):
        mc.sign(lit, tx + i * 11, 9, ch, 2, rgb('#ff4a6a'), rgb('#fff0f4'), None)
    # an arrow under it, pointing down and left toward the door, outlined in teal tube
    ay = by1 + 2
    c.part(rows(6, ay, 52, ay + 8), Mat('#1e6e66', hi='#3cb4a8', lo='#0e3e3a'), hi='tl', lo='rb')
    c.part([(ay + 9, 4, 14), (ay + 10, 6, 12), (ay + 11, 8, 10)], Mat('#1e6e66', hi='#3cb4a8', lo='#0e3e3a'), hi='tl', lo='rb')
    tiny(c, 18, ay + 2, 'EAT', '#f4ead2')
    for x in range(8, 51, 3):
        c.px(x, ay + 1, rgb('#7ae0d4'))
        lit.px(x, ay + 1, rgb('#bafff4'))
    tiny(lit, 18, ay + 2, 'EAT', '#e0fffb')
    # the small box: OPEN ALL NIGHT
    sy0, sy1 = ay + 16, ay + 33
    c.part(rows(4, sy0, w - 5, sy1), Mat('#26262c', hi='#4a4a54', lo='#121216'), hi='tl', lo='rb')
    tiny(c, (w - tiny_w('OPEN')) // 2, sy0 + 3, 'OPEN', '#ffd23a')
    tiny(c, (w - tiny_w('ALL NIGHT')) // 2, sy0 + 10, 'ALL NIGHT', '#3cd8c8')
    tiny(lit, (w - tiny_w('OPEN')) // 2, sy0 + 3, 'OPEN', '#fff4b0')
    tiny(lit, (w - tiny_w('ALL NIGHT')) // 2, sy0 + 10, 'ALL NIGHT', '#c8fff8')
    for y in (by1 + 1, sy0 - 1):
        c.rect(px0, y, px0 + 4, y + (ay - by1 - 1 if y == by1 + 1 else 1), steel.base)
    return c, lit, bulbs, (px0 + 2, h - 1)


def plate_cell():
    return 18, 18


DISHES = ['burger', 'fries', 'shake', 'pancakes', 'pie', 'coffee', 'grilled', 'sundae']


def plates_sheet():
    """Every dish, as it comes and as it is eaten: a row each (DISHES), five across: whole, half eaten, done (an empty
    plate, cup or glass), and for the three off the grill, burnt whole and burnt half, then raw (pink, pale, the cheese not
    melted) whole and half. Each in an 18 x 18 cell, standing
    on the middle of its bottom row (the page puts that on the counter or the table in front of whoever ordered it)."""
    CW, CH = plate_cell()
    sheet = Cv(CW * 7, CH * len(DISHES))
    white = Mat('#f4f2ec', hi='#ffffff', lo='#bcb8ae')
    for r, dish in enumerate(DISHES):
        for k in range(7):
            if k >= 3 and dish not in ('burger', 'pancakes', 'grilled'):
                continue
            c = Cv(CW, CH)
            burnt = 'burnt' if k in (3, 4) else 'raw' if k in (5, 6) else ''
            eaten = 2 if k == 2 else 1 if k in (1, 4, 6) else 0
            _dish(c, dish, eaten, burnt, white)
            sheet.paste(c, k * CW, r * CH)
    return sheet


def _plate(c, white, cx=9, cy=14, rx=7.5, ry=3.2):
    c.part(ellipse(cx, cy, rx, ry), white, hi='t', lo='b')
    for y, x0, x1 in ellipse(cx, cy, rx - 2.2, ry - 1.1):                       # the plate's well, a little shaded
        for x in range(x0, x1 + 1):
            c.px(x, y, shade(white.base, 0.06))
    c.px(int(cx - rx + 2), int(cy - 1), rgb('#ffffff'))


def _crumbs(c, cx, cy, col, n=5, seed=1):
    for k in range(n):
        c.px(cx - 4 + hsh(k, 1, seed) % 9, cy - 1 + hsh(k, 2, seed) % 3, rgb(col))


def _dish(c, dish, eaten, burnt, white):
    m = mats()
    if dish == 'coffee':
        # a thick white diner mug on its saucer, steaming coffee in it (the page puts the steam on)
        _plate(c, white, 9, 15, 6.5, 2.4)
        mug = Mat('#f2f0ea', hi='#ffffff', lo='#b4b0a6')
        c.part(rows(4, 8, 12, 14), mug, hi='l', lo='r')
        c.part(ellipse(8, 7, 4.6, 2), mug, hi='t', lo='b')
        if eaten < 2:
            fill = Mat('#4a2814', hi='#8a5a34', lo='#2a140a')
            c.part(ellipse(8, 7.2, 3.4, 1.2), fill, hi='t', lo='')
            if eaten == 0:
                c.px(7, 7, rgb('#c89a6a'))                                           # the light on the coffee
        else:
            c.part(ellipse(8, 7.2, 3.4, 1.2), Mat('#cac2b0', hi='#e8e2d0', lo='#8a826e'), hi='', lo='b')
            c.px(8, 8, rgb('#6a4a2a'))
        c.rect(13, 9, 14, 9, mug.base); c.rect(14, 10, 14, 12, mug.lo); c.rect(13, 12, 13, 12, mug.base)   # its handle
        c.rect(6, 10, 11, 10, rgb('#c8262e'))                                     # a red band round it
        return
    if dish == 'shake':
        # a tall fluted glass of strawberry milkshake, whipped cream, a cherry, a red-striped straw; the steel can beside it
        glass = Mat('#e4f0f4', hi='#ffffff', lo='#9ab4c0')
        level = [0, 6, 11][eaten]
        for y in range(4, 17):
            half = 2.2 + (y - 4) * 0.2 if y < 14 else 1.2
            x0, x1 = round(7 - half), round(7 + half)
            for x in range(x0, x1 + 1):
                inside = x0 < x < x1 and y >= 5 + level and y < 14
                col = (rgb('#f4a0b8') if x < 7 else rgb('#e07a98')) if inside else (glass.hi if x == x0 else glass.lo if x == x1 else mix(glass.base, rgb('#f8d8e0'), 0.2))
                if not inside and x0 < x < x1:
                    col = mix(rgb('#ffffff'), rgb('#dfe8ec'), 0.5)
                c.px(x, y, col)
        c.part(rows(5, 16, 9, 17), glass, hi='t', lo='b')
        if eaten == 0:
            c.part(ellipse(7, 4, 3.4, 2), Mat('#fffaf4', hi='#ffffff', lo='#e0d6cc'), hi='t', lo='b')
            ball(c, 7, 1.6, 1.3, '#d01a2a')
        line(c, 9, 0 + level // 2, 11, 12, rgb('#ffffff'))
        line(c, 10, 0 + level // 2, 12, 12, rgb('#e83a4a'), 2)
        if eaten < 2:
            c.part(rows(12, 8, 16, 16), m['chrome'], hi='l', lo='r')             # the steel can, with the rest in it
            c.rect(13, 8, 15, 8, rgb('#f4a0b8'))
        return
    if dish == 'sundae':
        # a tulip sundae glass: scoops, hot fudge, whipped cream, nuts and a cherry; a long spoon
        glass = Mat('#e4f0f4', hi='#ffffff', lo='#9ab4c0')
        c.part(rows(8, 13, 9, 15), glass, hi='l', lo='r')
        c.part([(16, 5, 12), (17, 4, 13)], glass, hi='t', lo='b')
        for y in range(7, 13):
            half = 4.6 - (y - 7) * 0.5
            for x in range(round(8.5 - half), round(8.5 + half) + 1):
                c.px(x, y, glass.hi if x < 7 else glass.base if x < 11 else glass.lo)
        if eaten < 2:
            top = 7 if eaten == 0 else 9
            c.part(ellipse(6.5, top, 2.6, 2.2), Mat('#fff4e0', hi='#ffffff', lo='#e0cfa8'), hi='tl', lo='rb')      # vanilla
            c.part(ellipse(10.5, top, 2.6, 2.2), Mat('#f4a0b8', hi='#ffd0dc', lo='#c86a88'), hi='tl', lo='rb')     # strawberry
            if eaten == 0:
                c.part(ellipse(8.5, top - 2.5, 2.6, 2.2), Mat('#6a3a1a', hi='#9a6a3a', lo='#3a1a0a'), hi='tl', lo='rb')   # chocolate
                c.part(ellipse(8.5, top - 4.5, 2, 1.4), Mat('#fffaf4', hi='#ffffff', lo='#e0d6cc'), hi='t', lo='b')
                ball(c, 8.5, top - 6.2, 1.2, '#d01a2a')
                for k in range(4):
                    c.px(6 + k * 2, top - 1, rgb('#c8963a'))                       # nuts
            for k in range(3):
                c.px(6 + k * 2, top + 1, rgb('#3a1a0a'))                           # fudge running down
            line(c, 12, 2 if eaten == 0 else 4, 14, 12, rgb('#d8dce2'))             # the spoon
        else:
            c.rect(6, 10, 11, 11, rgb('#d8b8a0'))                                   # (a smear left in the bottom)
            line(c, 12, 4, 15, 15, rgb('#d8dce2'))
        return
    # everything else on a plate
    _plate(c, white)
    raw = burnt == 'raw'
    burnt = burnt == 'burnt'
    if dish == 'burger':
        bun = Mat('#d8902a', hi='#f4c060', lo='#8a5414') if not burnt else Mat('#5a3014', hi='#7a4a24', lo='#2a1406')
        if eaten == 2:
            _crumbs(c, 9, 14, '#c8862a', 4, 3); c.px(12, 13, rgb('#5aa83a')); return
        x1 = 12 if eaten == 0 else 9
        c.part(rows(3, 12, x1, 13), Mat('#e8b050', hi='#f8d080', lo='#a06a20'), hi='t', lo='b')        # the bottom bun
        c.part(rows(3, 10, x1 + 1, 11), Mat('#e0707a', hi='#f8a0a8', lo='#a04450') if raw else Mat('#5a2a14', hi='#7a4024', lo='#2a1206') if not burnt else Mat('#1a0e08', hi='#2a1a12', lo='#0a0604'), hi='t', lo='b')   # the patty (pink, if raw)
        c.rect(2, 9, x1 + 1, 9, rgb('#4ab43a')); c.rect(3, 9, x1, 9, rgb('#f2d23a') if not burnt else rgb('#8a7a3a'))    # lettuce, cheese
        c.part([(5, 5, x1 - 2), (6, 4, x1 - 1)] + rows(3, 7, x1, 8), bun, hi='tl', lo='rb')               # the top bun
        for k in range(3):
            c.px(5 + k * 2, 6 + k % 2, rgb('#fff4d0') if not burnt else rgb('#6a5a4a'))                  # sesame
        if eaten:
            c.rect(x1, 7, x1, 13, rgb('#f4e0b0'))                                                         # the bitten face
        c.part(rows(13, 11, 15, 13), Mat('#e8c040', hi='#fff080', lo='#a07a10'), hi='t', lo='b')           # a pickle spear
        return
    if dish == 'fries':
        n = [7, 4, 0][eaten]
        if eaten == 2:
            _crumbs(c, 9, 14, '#e8b040', 4, 5); c.rect(12, 13, 13, 13, rgb('#c8262e')); return
        boat = Mat('#c8262e', hi='#f0545a', lo='#7a1018')
        for k in range(n):
            x = 5 + k
            top = 4 + hsh(k, 1, 77) % 4
            c.rect(x, top, x, 11, rgb('#f2c240') if k % 2 else rgb('#e0a828'))
            c.px(x, top, rgb('#fff0a0'))
        c.part([(10, 3, 13), (11, 3, 13), (12, 4, 12)], boat, hi='t', lo='b')        # the paper boat
        for x in range(4, 13, 2):
            c.px(x, 11, rgb('#ffffff'))
        c.part(ellipse(14, 13.5, 1.8, 1), Mat('#c8262e', hi='#f0545a', lo='#7a1018'), hi='t', lo='')    # ketchup
        return
    if dish == 'pancakes':
        if eaten == 2:
            for x in range(5, 13):
                if x % 3:
                    c.px(x, 13, rgb('#c89040'))
            c.px(9, 12, rgb('#8a4a10')); return
        cake = Mat('#f4e2b0', hi='#fff4d4', lo='#c8b080') if raw else Mat('#e8a848', hi='#f8d080', lo='#a86818') if not burnt else Mat('#4a2a12', hi='#6a4024', lo='#221004')
        stack = 3 if eaten == 0 else 2
        for i in range(stack):
            y = 12 - i * 2
            c.part(ellipse(9, y, 5.5, 1.6), cake, hi='t', lo='b')
        ty = 12 - (stack - 1) * 2
        c.part(ellipse(9, ty - 0.6, 2, 0.7), Mat('#fff4b0', hi='#ffffff', lo='#e8d070'), hi='t', lo='')     # a pat of butter
        if not burnt:
            for (x, y) in ((6, ty + 1), (11, ty + 1), (12, ty + 2), (8, ty + 2)):
                c.px(x, y, rgb('#a85a10'))                                                                 # syrup running down
        if eaten:
            c.rect(12, ty - 1, 14, ty + 3, white.base)                                                   # (a wedge cut away)
        return
    if dish == 'pie':
        if eaten == 2:
            _crumbs(c, 9, 14, '#d8a050', 5, 9); c.px(10, 13, rgb('#8a1a2a')); return
        crust = Mat('#e0a050', hi='#f8d088', lo='#9a6020')
        x1 = 13 if eaten == 0 else 10
        c.part([(9, 4, 6), (10, 4, 8), (11, 4, 10), (12, 4, 12)] + rows(4, 13, x1, 13), crust, hi='t', lo='b')
        for y in range(10, 14):
            c.px(4, y, rgb('#a01a2a'))
        c.rect(5, 11, min(x1, 9), 12, rgb('#b81a30'))                                                    # cherries in the cut face
        c.px(6, 11, rgb('#e84a5a')); c.px(8, 12, rgb('#e84a5a'))
        c.part(ellipse(12, 9, 2, 1.3), Mat('#fffaf4', hi='#ffffff', lo='#e0d6cc'), hi='t', lo='b')        # a dollop of cream
        line(c, 13, 13, 15, 10, rgb('#d8dce2'))                                                           # the fork
        return
    if dish == 'grilled':
        if eaten == 2:
            _crumbs(c, 9, 14, '#d89030', 5, 11); return
        bread = Mat('#f2e4c0', hi='#fff8e0', lo='#c8b48a') if raw else Mat('#e0a040', hi='#f8d078', lo='#9a6018') if not burnt else Mat('#3a2210', hi='#5a3820', lo='#1a0e06')
        # two triangles, cut corner to corner, the cheese oozing
        c.part([(6, 4, 5), (7, 4, 6), (8, 4, 7), (9, 4, 8), (10, 4, 9), (11, 4, 10), (12, 4, 11)], bread, hi='tl', lo='rb')
        c.rect(4, 13, 11, 13, rgb('#f2c23a') if not burnt else rgb('#a08a3a'))
        if eaten == 0:
            c.part([(8, 13, 14), (9, 12, 14), (10, 11, 14), (11, 10, 14), (12, 9, 14)], bread, hi='tl', lo='rb')
            c.px(9, 13, rgb('#f8d040')); c.px(10, 12, rgb('#f8d040'))
        for (x, y) in ((5, 8), (6, 10), (7, 11)):
            c.px(x, y, shade(bread.base, 0.25))                                                            # grill marks
        c.rect(13, 12, 14, 13, rgb('#4ab43a'))                                                            # a pickle
        return


GRILL_KINDS = ['burger', 'pancakes', 'grilled']


def grill_sheet(scale=1):
    """What is on the flat-top, for the close-up: each kind (a row each: GRILL_KINDS) as it lies cooking, seen from above
    and in front, and its top: raw (the first side down), then once flipped the cooked side up as it was done (raw, just
    right, burnt). Four across, 32 x 20 each. The page tints its edges by how done the side underneath is."""
    CW, CH = 32, 20
    sheet = Cv(CW * 4, CH * len(GRILL_KINDS))
    for r, kind in enumerate(GRILL_KINDS):
        for k, top in enumerate(('raw', 'under', 'good', 'burnt')):
            c = Cv(CW, CH)
            _grill_item(c, kind, top)
            sheet.paste(c, k * CW, r * CH)
    return sheet


def _grill_item(c, kind, top):
    """One thing on the flat-top, centred in a 32 x 20 cell. top: 'raw' (side one cooking: raw on top), and once flipped,
    the side that was cooked: 'under' (flipped too soon: pale and raw), 'good' (seared brown) or 'burnt' (black)."""
    if kind == 'burger':
        cols = {'raw': ('#d8606a', '#f08a90', '#9a3a44'), 'under': ('#b8707a', '#d8949a', '#7a4048'),
                'good': ('#7a4020', '#a8643a', '#4a2410'), 'burnt': ('#2a1a14', '#3e2a20', '#120a06')}[top]
        mat = Mat(cols[0], hi=cols[1], lo=cols[2])
        c.part(ellipse(15.5, 10, 12, 6.5), mat, hi='tl', lo='rb')
        for k in range(26):                                                       # the ground meat's texture
            x, y = 5 + hsh(k, 1, 31) % 22, 5 + hsh(k, 2, 31) % 10
            if c.get(x, y) and c.get(x + 1, y):
                c.px(x, y, tint(mat.base, 0.18) if k % 2 else shade(mat.base, 0.18))
        if top == 'raw':
            for k in range(8):                                                    # flecks of white fat in raw mince
                x, y = 7 + hsh(k, 3, 33) % 18, 6 + hsh(k, 4, 33) % 8
                if c.get(x, y):
                    c.px(x, y, rgb('#f8d8d8'))
        if top in ('good', 'burnt'):
            for gx in range(8, 25, 5):                                            # grill lines seared across it
                line(c, gx, 5, gx - 4, 15, shade(mat.base, 0.4))
        if top == 'good':
            c.px(9, 6, rgb('#d8a070')); c.px(10, 6, rgb('#d8a070'))
        return
    if kind == 'pancakes':
        cols = {'raw': ('#f4e2b0', '#fff4d4', '#c8b080'), 'under': ('#ecd29a', '#f8e4b8', '#b89a60'),
                'good': ('#d8902a', '#f4b850', '#8a5414'), 'burnt': ('#3a2210', '#5a3820', '#1a0e06')}[top]
        mat = Mat(cols[0], hi=cols[1], lo=cols[2])
        c.part(ellipse(15.5, 10, 13, 7), mat, hi='tl', lo='rb')
        if top == 'raw':
            for k in range(12):                                                   # bubbles rising in the batter
                x, y = 6 + hsh(k, 1, 35) % 20, 5 + hsh(k, 2, 35) % 10
                if c.get(x, y) and c.get(x + 1, y + 1):
                    c.px(x, y, rgb('#e0c888')); c.px(x + 1, y + 1, rgb('#fffbe8'))
        elif top == 'good':
            for k in range(10):
                x, y = 6 + hsh(k, 1, 37) % 20, 5 + hsh(k, 2, 37) % 10
                if c.get(x, y):
                    c.px(x, y, rgb('#e8a840'))
            c.part(ellipse(12, 8, 5, 2), Mat('#e0a038', hi='#f4c060', lo='#c88828'), hi='', lo='')
        return
    if kind == 'grilled':
        cols = {'raw': ('#f2e4c0', '#fff8e0', '#c8b48a'), 'under': ('#eedcae', '#faecc8', '#bca274'),
                'good': ('#d89a3a', '#f4c060', '#8a5818'), 'burnt': ('#2e1c10', '#4a3020', '#160c06')}[top]
        mat = Mat(cols[0], hi=cols[1], lo=cols[2])
        # a slice of bread on the slant, its crust round it, cheese showing at its edge
        pts = [(y, 4 + (14 - y) // 3, 27 - (y - 3) // 4) for y in range(3, 17)]
        c.part(pts, Mat(shade(mat.base, 0.25), hi=mat.base, lo=shade(mat.lo, 0.3)), hi='tl', lo='rb')
        inner = [(y, x0 + 2, x1 - 2) for (y, x0, x1) in pts[2:-2]]
        c.part(inner, mat, hi='tl', lo='rb')
        for x in range(8, 26, 3):
            c.px(x, 17, rgb('#f8c830'))                                           # cheese melting out at its foot
        if top == 'raw':
            for k in range(14):
                x, y = 8 + hsh(k, 1, 39) % 16, 6 + hsh(k, 2, 39) % 8
                if c.get(x, y):
                    c.px(x, y, shade(mat.base, 0.08))                             # the crumb's holes
        if top in ('good', 'burnt'):
            for gx in range(10, 26, 5):
                line(c, gx, 6, gx - 3, 14, shade(mat.base, 0.35))
        return


def motorbike():
    """A motorbike parked in the lot, seen from behind and above: the fat rear tyre, its chrome mudguard and red tail
    light, the twin pipes, the black seat, the red tank, the handlebars with their mirrors and the front wheel beyond.
    18 wide, 40 tall."""
    m = mats()
    w, h = 20, 40
    c = Cv(w, h)
    ch = m['chrome']
    tyre = Mat('#26262c', hi='#4a4a54', lo='#101014')
    c.part(rows(8, 2, 11, 9), tyre, hi='l', lo='r')                                # the front wheel, far up
    c.part(rows(8, 1, 11, 2), ch, hi='t', lo='b')
    c.part(rows(1, 10, 18, 11), ch, hi='t', lo='b')                                # the handlebars
    for x in (1, 18):
        c.part(rows(x - 1, 7, x + 1, 9), Mat('#3a3a42', hi='#8a8a94', lo='#1a1a20'), hi='tl', lo='rb')   # mirrors
    c.part(rows(6, 12, 13, 19), m['red'], hi='tl', lo='rb')                        # the tank
    c.rect(7, 13, 8, 17, tint(m['red'].hi, 0.3))
    c.part(rows(6, 20, 13, 27), Mat('#1e1e24', hi='#3a3a44', lo='#0a0a0e'), hi='tl', lo='rb')    # the seat
    for x in (3, 15):                                                              # the pipes either side
        c.part(rows(x, 22, x + 2, 34), ch, hi='l', lo='r')
    c.part(rows(6, 28, 13, 31), ch, hi='t', lo='b')                                # the mudguard
    c.rect(8, 30, 11, 31, rgb('#e82a2a')); c.px(9, 30, rgb('#ffb0a0'))            # the tail light
    c.rect(7, 32, 12, 33, rgb('#f2e8c8')); tiny(c, 7, 32, '', '#000000')          # the plate
    c.part(rows(7, 34, 12, h - 1), tyre, hi='l', lo='r')                           # the rear tyre
    for y in range(35, h - 1, 2):
        c.px(9, y, tyre.hi)
    return c


def seat_sign():
    """A chrome stand by the door with a card on it: SEAT YOURSELF. 34 wide, 34 tall."""
    m = mats()
    w, h = 40, 36
    c = Cv(w, h)
    c.part(rows(0, 0, w - 1, 15), m['chrome'], hi='tl', lo='rb')
    c.part(rows(2, 2, w - 3, 13), Mat('#f4ead2', hi='#fffaf0', lo='#d0c2a0'), hi='tl', lo='rb')
    tiny(c, (w - tiny_w('SEAT')) // 2, 3, 'SEAT', '#c8262e')
    tiny(c, (w - tiny_w('YOURSELF')) // 2, 9, 'YOURSELF', '#2a2a30')
    c.part(rows(19, 16, 20, h - 3), m['chrome'], hi='l', lo='r')
    c.part([(h - 3, 14, 25), (h - 2, 13, 26), (h - 1, 13, 26)], m['chrome'], hi='t', lo='b')
    return c


def hydrant():
    """A red fire hydrant on the pavement, seen from the front and a little above: its domed cap, the chain-hung caps on
    its nozzles either side, its barrel lit down the left, its flange at the foot. 14 wide, 20 tall."""
    w, h = 14, 20
    c = Cv(w, h)
    red = Mat('#c8262e', hi='#f0645a', lo='#7a1018')
    c.part(ellipse(7, 3, 3.6, 2.6), red, hi='tl', lo='rb')                      # the dome
    c.part(rows(6, 0, 7, 1), Mat('#d8d0c0', hi='#ffffff', lo='#8a8270'), hi='t', lo='b')   # the nut on top
    c.part(rows(3, 5, 10, 16), red, hi='l', lo='r')                              # the barrel
    c.rect(3, 5, 10, 5, red.hi)
    for x0 in (0, 11):                                                            # the side nozzles and their caps
        c.part(rows(x0, 8, x0 + 2, 11), Mat('#d8d0c0', hi='#ffffff', lo='#8a8270'), hi='tl', lo='rb')
    c.part(ellipse(6.5, 10, 2, 2), Mat('#d8d0c0', hi='#ffffff', lo='#8a8270'), hi='tl', lo='rb')   # the front cap
    c.part(rows(2, 17, 11, 19), red, hi='t', lo='b')                             # the flange
    c.px(3, 18, rgb('#ffd0c0')); c.px(10, 18, rgb('#5a0a10'))
    return c


def soda_cooler():
    """A glass-door soda cooler standing on the floor, seen from the front and a little above: a red cabinet with COLD on
    its lit header, a chrome-framed glass door onto four shelves of bottles and cans (lit from inside), its handle, on
    short feet. 24 wide, 46 tall."""
    m = mats()
    w, h = 24, 46
    c = Cv(w, h)
    red = m['red']
    c.part(rows(0, 0, w - 1, 2), Mat('#e8444a', hi='#ff7a7a', lo='#a01a22'), hi='t', lo='b')       # its top
    c.part(rows(0, 3, w - 1, h - 3), red, hi='tl', lo='rb')                                         # the cabinet
    c.rect(2, 4, w - 3, 9, rgb('#fff4d8'))                                                          # the lit header
    tiny(c, (w - tiny_w('COLD')) // 2, 5, 'COLD', '#c8262e')
    c.part(rows(2, 11, w - 3, h - 5), m['chrome'], hi='tl', lo='rb')                                # the door's frame
    c.rect(3, 12, w - 4, h - 6, rgb('#cfe8f0'))                                                     # the glass, lit from inside
    cols = ['#c8262e', '#3a8aa8', '#f0c020', '#5ac890', '#f08a2a', '#8a3a6a', '#2a2a30']
    for k, sy in enumerate((19, 26, 33, 40)):
        c.rect(3, sy, w - 4, sy, rgb('#8a929c'))                                                    # a shelf
        for j in range(5):
            x = 4 + j * 3
            col = rgb(cols[(j + k * 2) % len(cols)])
            tall = 5 if (j + k) % 2 else 3
            c.rect(x, sy - tall, x + 1, sy - 1, col)
            c.px(x, sy - tall, tint(col, 0.5))
            if tall == 5:
                c.px(x, sy - tall - 1, rgb('#d8dce2'))                                              # a cap
    for y in range(12, h - 5):
        if (y * 2) % 13 < 2:
            c.px(4 + (y % 6), y, rgb('#ffffff'))                                                    # the glass's sheen
    c.rect(w - 6, 20, w - 6, 32, rgb('#eef2f6')); c.rect(w - 5, 20, w - 5, 32, rgb('#5a626c'))     # the handle
    c.rect(1, h - 2, 3, h - 1, rgb('#2a2a30')); c.rect(w - 4, h - 2, w - 2, h - 1, rgb('#2a2a30'))  # its feet
    return c
