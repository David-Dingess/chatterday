"""The ski lodge's kit, for scripts/basement/lodge.py (a file starting with _ is not a fit-out: the basement script skips
it). Each function returns a canvas of its own (mc.Cv), drawn in the house style: lit from the top left, a lit edge and
a shaded one on every part, texture in the material, the outline put on when it is placed.

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here."""
import math

import numpy as np

mc = rgb = mix = shade = tint = Mat = Cv = rows = ellipse = hsh = noise = None
PINE = OAK = WALNUT = LEATHER = BRASS = COPPER = IRON = None


def setup(m):
    global mc, rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise
    global PINE, OAK, WALNUT, LEATHER, BRASS, COPPER, IRON
    mc = m
    rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise = m.rgb, m.mix, m.shade, m.tint, m.Mat, m.Cv, m.rows, m.ellipse, m.hsh, m.noise
    PINE = Mat('#b07a42', hi='#d8a464', lo='#744c26')
    OAK = Mat('#8a5a32', hi='#b07a4c', lo='#5a3a1e')
    WALNUT = Mat('#5a3a24', hi='#7e5636', lo='#382214')
    LEATHER = Mat('#7a3e22', hi='#a8603a', lo='#4c2414')
    BRASS = Mat('#c9a13a', hi='#f0d27a', lo='#7a5a12')
    COPPER = Mat('#c06a36', hi='#f0a070', lo='#7a3a1a')
    IRON = Mat('#3a3a42', hi='#6a6a76', lo='#1e1e24')


def line(c, x0, y0, x1, y1, col, every=1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(0, int(n) + 1, every):
        c.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), col)


SNOW = ('#7d8ea8', '#9aabc2', '#b8c6d8', '#d2dcea', '#e6edf6', '#f4f7fc', '#ffffff')


def snow(i):
    return rgb(SNOW[max(0, min(6, i))])


TINY = {
    'A': '010 101 111 101 101', 'B': '110 101 110 101 110', 'C': '011 100 100 100 011', 'D': '110 101 101 101 110',
    'E': '111 100 110 100 111', 'F': '111 100 110 100 100', 'G': '011 100 101 101 011', 'H': '101 101 111 101 101',
    'I': '111 010 010 010 111', 'J': '001 001 001 101 010', 'K': '101 110 100 110 101', 'L': '100 100 100 100 111',
    'M': '101 111 111 101 101', 'N': '101 111 111 111 101', 'O': '010 101 101 101 010', 'P': '110 101 110 100 100',
    'Q': '010 101 101 110 011', 'R': '110 101 110 101 101', 'S': '011 100 010 001 110', 'T': '111 010 010 010 010',
    'U': '101 101 101 101 111', 'V': '101 101 101 101 010', 'W': '101 101 111 111 101', 'X': '101 101 010 101 101',
    'Y': '101 101 010 010 010', 'Z': '111 001 010 100 111', '0': '111 101 101 101 111', '1': '010 110 010 010 111',
    '2': '110 001 010 100 111', '3': '110 001 010 001 110', '4': '101 101 111 001 001', '5': '111 100 110 001 110',
    '6': '011 100 111 101 111', '7': '111 001 010 010 010', '8': '111 101 111 101 111', '9': '111 101 111 001 110',
    '.': '0 0 0 0 1', ' ': '00 00 00 00 00', '-': '000 000 111 000 000', ':': '0 1 0 1 0', "'": '1 1 0 0 0',
}


def tiny_w(s):
    return sum(len(TINY[ch].split()[0]) + 1 for ch in s) - 1


def tiny(c, x, y, s, col):
    for ch in s:
        g = TINY[ch].split()
        for r, ln in enumerate(g):
            for k, bit in enumerate(ln):
                if bit == '1':
                    c.px(x + k, y + r, col)
        x += len(g[0]) + 1


def snow_cap(c, x0, x1, y_of, depth, seed=0):
    """Snow lying along the top of something (y_of(x): the first row of it in column x), rounded at the ends, lit along
    its top, blue in shade on its right and underside."""
    w = max(1, x1 - x0)
    for x in range(x0, x1 + 1):
        u = (x - x0) / w
        d = depth * min(1.0, 4 * u, 4 * (1 - u)) + noise(x, 0, 5, seed) * 0.9
        d = int(round(max(1, d)))
        top = y_of(x) - (1 if 0.1 < u < 0.9 and depth > 2 else 0)
        for k in range(d + 1):
            col = (snow(6) if u < 0.6 else snow(5)) if k == 0 else (snow(2) if u > 0.5 else snow(3)) if k == d else (snow(5) if u < 0.55 else snow(4))
            c.px(x, top + k, col)


# ══════════ the fire (the page draws it: fire.png) ══════════

FW, FH = 52, 60


def fire_sheet():
    """The great fire's flames: rows flaring (a log just thrown on), big, middling and small, four frames each; each cell
    FW x FH, its bed on the bottom row in the middle. Tongues of flame, red at their edge, orange, yellow, near white at
    the heart, swaying from frame to frame, sparks over them, the glowing bed under."""
    c = Cv(FW * 4, FH * 4)
    cols = [rgb(x) for x in ('#c8301a', '#f2701e', '#ffb22e', '#ffe46a', '#fff6c8')]
    for row, k in enumerate((1.75, 1.4, 1.0, 0.62)):
        for f in range(4):
            ox, oy = f * FW + FW // 2, row * FH
            tongues = [(0, (22 + (f * 3) % 5) * k, 6.4 * min(1.3, k)), (-6 * k, (14 + (f * 5 + 2) % 6) * k, 3.8 * min(1.25, k)),
                       (6 * k, (15 + (f * 7 + 1) % 6) * k, 4.0 * min(1.25, k))]
            if k > 0.9:
                tongues += [(-11 * k, (9 + f % 3 * 2) * k, 2.8), (11 * k, (8 + (f + 1) % 3 * 2) * k, 2.8)]
            if k > 1.5:
                tongues += [(-3, 30 + f % 2 * 3, 3.0), (4, 27 + (f + 1) % 2 * 4, 2.6)]
            depth = {}
            for dx, tall, wide in tongues:
                tall = min(tall, FH - 4)
                for j in range(int(tall)):
                    t = j / tall
                    half = wide * (1 - t ** 1.4)
                    sway = math.sin(j / 3.2 + f * 1.7 + dx) * (1.8 * t)
                    for i in range(int(round(-half * 2)), int(round(half * 2)) + 1):
                        x, y = dx + sway + i / 2, FH - 3 - j
                        inner = (1 - abs(i / 2) / max(0.6, half)) * (1 - t * 0.85)
                        key = (int(round(x)), y)
                        depth[key] = max(depth.get(key, 0), inner)
            for (x, y), v in depth.items():
                if 0 <= y < FH and abs(x) < FW // 2:
                    c.px(ox + x, oy + y, cols[4] if v > 0.82 else cols[3] if v > 0.62 else cols[2] if v > 0.4 else cols[1] if v > 0.18 else cols[0])
            for s in range(3 + (row == 0) * 4):                                    # sparks
                c.px(ox - 9 + (f * 3 + s * 5) % 19, oy + 1 + int((f * 5 + s * 7) % 13 * (1 + (3 - row) * 0.3)), cols[2 + s % 3])
            for i in range(-int(9 * k), int(9 * k) + 1):                           # the glowing bed
                if abs(i) < FW // 2:
                    c.px(ox + i, oy + FH - 2, cols[1] if (i + f) % 3 else cols[3])
                if abs(i) < 8 * k and abs(i) < FW // 2:
                    c.px(ox + i, oy + FH - 1, cols[0])
    return c.a


TW, TH = 18, 10


def toss_log():
    """A split log, for the page to throw from the basket onto the fire."""
    c = Cv(TW, TH)
    bark = Mat('#6a4a30', hi='#9a7448', lo='#3a2418')
    c.part(rows(1, 2, 13, 7) + [(1, 2, 12), (8, 2, 12)], bark, hi='t', lo='b')
    for x in range(2, 13):
        if hsh(x, 1, 500) % 3 == 0:
            c.px(x, 5, bark.lo)
        if hsh(x, 2, 500) % 4 == 0:
            c.px(x, 3, rgb('#7d5c3c'))
    c.part(ellipse(14.5, 4.5, 2.6, 3.4), Mat('#d9b98a', hi='#ecd3a8', lo='#b08e5e'), hi='tl', lo='rb')
    c.px(14, 4, rgb('#9a7a50')); c.px(14, 2, rgb('#c4a070')); c.px(13, 6, rgb('#c4a070'))
    return mc.outline(np.pad(c.a, ((1, 1), (1, 1), (0, 0))))[1:-1, 1:-1]


# ══════════ the St Bernard's tail (the page wags it: tail.png) ══════════

DW, DH, DF = 16, 12, 4


def tail_sheet():
    """The dog's tail, lying on the rug, in DF frames: down, lifting, up and over, thumping back down. Each DW x DH, its
    root at (1, DH - 4)."""
    c = Cv(DW * DF, DH)
    fur = Mat('#c8823e', hi='#e8b070', lo='#8a5222')
    tip = rgb('#f4ece0')
    angles = (-0.15, 0.35, 0.8, 0.3)
    for f, a in enumerate(angles):
        ox = f * DW
        pts = []
        for i in range(13):
            t = i / 12
            ang = a * t * 1.4 - 0.05
            x = 1 + i * math.cos(ang)
            y = DH - 4 - i * math.sin(ang) + t * t * 2
            pts.append((x, y))
        for i, (x, y) in enumerate(pts):
            r = 2.2 - i * 0.11
            for dy in range(-int(r + 0.5), int(r + 0.5) + 1):
                for dx in range(-1, 2):
                    if dx * dx + dy * dy <= r * r + 0.5:
                        col = fur.hi if dy < -r * 0.4 else fur.lo if dy > r * 0.4 else fur.base
                        if i > 9:
                            col = tip if dy <= 0 else rgb('#d8ccbc')
                        c.px(ox + int(round(x + dx)), int(round(y + dy)), col)
    a = c.a
    out = np.zeros_like(a)
    for f in range(DF):
        cell = a[:, f * DW:(f + 1) * DW]
        out[:, f * DW:(f + 1) * DW] = mc.outline(np.pad(cell, ((1, 1), (1, 1), (0, 0))))[1:-1, 1:-1]
    return out


# ══════════ the photographs, close up (photos.png: the page shows one large when it is clicked) ══════════

PW, PH = 120, 84
PHOTOS = ['The lodge, the winter it opened (1952)', 'The first chairlift on Hollis Peak (1961)', 'Bernie the First, lodge dog (1974)']


def photos_sheet():
    """Three old photographs in sepia, side by side, PW x PH each: the lodge new-built under deep snow with a round-
    fendered car out front; the first chairlift, two skiers in its chair over the pines; the first lodge St Bernard with
    his little barrel at his collar, sat in the snow. Each has a white border, foxing, and grain."""
    c = Cv(PW * 3, PH)
    sep = [rgb(x) for x in ('#2a1e14', '#4a3624', '#6e5438', '#94784e', '#b89c6e', '#d4bc8e', '#ece0c0', '#f8f0dc')]

    def S(i):
        return sep[max(0, min(7, int(i)))]

    for k in range(3):
        o = k * PW
        img = np.zeros((PH, PW), np.float32)
        ys, xs = np.mgrid[0:PH, 0:PW]
        if k == 0:
            # sky, mountains, the lodge with a steep snowy roof, pines, a car
            img[:] = 5.6 - ys / PH * 0.8
            ridge = 30 + 10 * np.sin(xs / 17.0) + 6 * np.sin(xs / 7.0 + 1)
            img[ys > ridge] = 4.6
            img[(ys > ridge) & (ys < ridge + 3)] = 6.2
            img[ys > 54] = 6.6                                                       # snow on the ground
            for x in range(26, 94):                                                  # the lodge
                roof = 30 + abs(x - 60) * 0.55
                for y in range(int(roof), 62):
                    if y < roof + 3:
                        img[y, x] = 6.8
                    elif y < 40 + abs(x - 60) * 0.0 and y < roof + 9:
                        img[y, x] = 2.2
                    else:
                        img[y, x] = 2.8 if (y // 4) % 2 else 2.4                    # its logs
            for wx in (34, 48, 68, 80):                                              # lit windows
                img[46:53, wx:wx + 6] = 6.0
                img[46:53, wx + 2] = 3
            img[48:62, 57:63] = 1.4                                                  # the door
            for tx in (8, 18, 102, 112):                                             # pines
                for y in range(22, 60):
                    hw = (y - 22) * 0.28
                    img[y, max(0, int(tx - hw)):int(tx + hw) + 1] = 1.6 if (y % 5) > 1 else 6
            for x in range(70, 100):                                                  # the round-fendered car
                for y in range(62, 74):
                    d = ((x - 85) / 15) ** 2 + ((y - 68) / 7) ** 2
                    if d < 1 and y < 72:
                        img[y, x] = 1.8 if y > 65 else 3.2
            img[64:67, 76:94] = 5.4
            for wx in (75, 95):
                img[70:75, wx - 2:wx + 3] = 0.8
        elif k == 1:
            img[:] = 5.8 - ys / PH * 1.2
            slope = 20 + xs * 0.5
            img[ys > slope] = 6.4
            for x in range(PW):                                                       # pines on the slope
                if hsh(x, 0, 81) % 4 == 0:
                    top = int(20 + x * 0.5) + 4 + hsh(x, 1, 81) % 18
                    for y in range(top, min(PH, top + 12)):
                        hw = (y - top) * 0.3
                        img[y, max(0, int(x - hw)):int(x + hw) + 1] = 1.8
            for i in range(PW):                                                       # the cable
                y = int(14 + i * 0.42 + (i - 60) ** 2 * 0.002)
                img[y, i] = 0.6
            for tx in (20, 96):                                                       # towers
                ty = int(14 + tx * 0.42 + (tx - 60) ** 2 * 0.002)
                img[ty:ty + 40, tx:tx + 2] = 1.0
                img[ty:ty + 2, tx - 4:tx + 6] = 1.0
            cx, cy = 58, int(14 + 58 * 0.42)                                          # the chair and two skiers
            img[cy:cy + 14, cx] = 0.8
            img[cy + 14:cy + 16, cx - 9:cx + 10] = 1.2
            for px_ in (cx - 6, cx + 3):
                img[cy + 6:cy + 14, px_:px_ + 5] = 1.6                                # bodies
                img[cy + 3:cy + 6, px_ + 1:px_ + 4] = 4.4                             # faces
                img[cy + 2, px_ + 1:px_ + 4] = 1.0                                    # caps
                img[cy + 16:cy + 22, px_ + 1] = 0.9
                for j in range(14):
                    img[min(PH - 1, cy + 20 + j // 4), px_ - 4 + j] = 1.2              # skis
        else:
            # Bernie the First, sat in the snow by the porch steps: a St Bernard facing us, his head a little on one
            # side, the white blaze and muzzle, the dark mask round his eyes, his ears down, white chest and paws,
            # the little cask on his collar; pines and the porch rail behind him
            img[:] = 5.8 - ys / PH * 0.5
            img[ys > 54 + np.sin(xs / 9) * 2] = 6.6
            for tx in (10, 24, 100, 112):
                for y in range(8, 56):
                    hw = (y - 8) * 0.3
                    img[y, max(0, int(tx - hw)):int(tx + hw) + 1] = 1.7 if (y % 5) > 1 else 5.6
            img[40:42, 70:118] = 2.6                                                   # the porch rail behind
            for px_ in range(74, 118, 8):
                img[40:56, px_:px_ + 2] = 2.6

            def blob(cx, cy, rx, ry, v, test=None):
                for y in range(max(0, int(cy - ry)), min(PH, int(cy + ry) + 1)):
                    for x in range(max(0, int(cx - rx)), min(PW, int(cx + rx) + 1)):
                        d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                        if d < 1 and (test is None or test(x, y, d)):
                            img[y, x] = v(x, y, d) if callable(v) else v
            fur = lambda x, y, d: 2.0 + (0.5 if (x + y // 2) % 6 < 2 else 0) + (0.6 if d < 0.3 and x < 56 else 0) - (0.5 if d > 0.75 and x > 60 else 0)
            blob(84, 60, 10, 5, 1.6)                                                   # the tail, curled round
            blob(58, 60, 21, 19, fur)                                                  # the body, sat
            blob(55, 58, 9, 14, lambda x, y, d: 6.2 if x < 58 else 5.4)               # white chest
            for lx in (47, 59):                                                        # the front legs, white
                img[60:76, lx:lx + 6] = 6.0
                img[60:76, lx + 5] = 5.0
                blob(lx + 3, 76, 4.5, 2.2, 6.2)
                img[77, lx:lx + 7] = 4.6
            blob(55, 46, 7, 4, lambda x, y, d: 3.6 if d < 0.5 else 3.0)               # the cask
            img[45, 49:62] = 1.2; img[47, 49:62] = 1.2
            img[41:43, 46:65] = 1.0                                                    # his collar
            blob(55, 28, 15, 13, fur)                                                  # the head
            blob(41, 31, 5, 9, lambda x, y, d: 1.2 if d > 0.3 else 1.6)              # ears, down
            blob(69, 31, 5, 9, lambda x, y, d: 1.0 if d > 0.3 else 1.4)
            img[15:30, 53:58] = 6.2                                                    # the blaze
            img[15:30, 57] = 5.4
            blob(55, 35, 9, 6, lambda x, y, d: 6.4 if x < 57 else 5.6)                # muzzle
            for ex in (49, 61):                                                        # the mask, the eyes
                blob(ex, 27, 4, 3.2, 1.0)
                img[26:28, ex - 1:ex + 1] = 0.2
                img[26, ex - 1] = 5.0
            blob(55, 32, 2.6, 1.6, 0.3)                                                # nose
            img[35, 52:59] = 2.0; img[36, 51] = 2.0; img[36, 59] = 2.0                  # mouth
            blob(55, 38, 2.4, 1.4, 3.0)                                                # tongue (well, a pink one, in sepia)
        # grain, a vignette, a scratch, foxing, then the border
        for y in range(PH):
            for x in range(PW):
                v = img[y, x] + (hsh(x, y, 90 + k) % 7 - 3) * 0.12
                d = ((x - PW / 2) / (PW / 2)) ** 2 + ((y - PH / 2) / (PH / 2)) ** 2
                v -= max(0, d - 0.5) * 1.6
                if hsh(x // 3, y // 3, 93 + k) % 97 == 0:
                    v -= 1.2                                                           # foxing
                if (x * 3 + y + k * 11) % 131 == 0 and y < PH - 10:
                    v += 0.8                                                           # a scratch
                col = S(v)
                if x < 4 or y < 4 or x >= PW - 4 or y >= PH - 10:
                    col = rgb('#efe6d0') if (x + y) % 9 else rgb('#e2d6bc')            # the white border, its broad foot
                    if x in (0, PW - 1) or y in (0, PH - 1):
                        col = rgb('#c8b898')
                c.px(o + x, y, col)
    return c.a


# ══════════ furniture and things ══════════

def upright_piano():
    """An upright piano against the wall, seen from in front and a little above: walnut case, its top (a lamp, music
    and a metronome on it), the music desk, the fallboard open on the keys (the page lays its own over them while
    somebody plays), carved front legs, pedals. 44 x 50; the foot is the middle of the bottom row."""
    w, h = 44, 50
    c = Cv(w, h)
    case = Mat('#4a2c1a', hi='#7a4c30', lo='#2a160c', pat=lambda x, y, col, m: shade(col, 0.08) if (x * 3 + y // 5) % 7 == 0 else col)
    c.part(rows(1, 4, w - 2, 9), Mat('#6a402a', hi='#94623e', lo='#3e2214'), hi='t', lo='b')              # the lid, seen from above
    c.rect(2, 4, w - 3, 4, rgb('#a87a52'))
    c.part(rows(1, 10, w - 2, 30), case, hi='tl', lo='rb', anchor=(0, 0))                                  # the upper case
    c.part(rows(5, 13, w - 6, 26), Mat('#3a2012', hi='#5a3420', lo='#24120a'), hi='b', lo='t')            # its panel, sunk
    for x in range(8, w - 8, 6):                                                                           # fretwork in it
        c.px(x, 18, rgb('#6a4028')); c.px(x + 1, 19, rgb('#6a4028')); c.px(x, 20, rgb('#6a4028'))
    c.part(rows(12, 22, w - 13, 27), Mat('#e8dcc0', hi='#fffaf0', lo='#b8a888'), hi='tl', lo='rb')       # sheet music on the desk
    for y in (23, 25):
        c.rect(14, y, w - 15, y, rgb('#8a7a60'))
    c.part(rows(0, 30, w - 1, 33), Mat('#5a341e', hi='#8a5634', lo='#2e180c'), hi='t', lo='b')            # the key slip
    for x in range(2, w - 2):                                                                              # the keys
        k = (x - 2) % 3
        c.px(x, 34, rgb('#f4efe2') if k else rgb('#b8b0a0')); c.px(x, 35, rgb('#e4dccc') if k else rgb('#a8a090'))
    for x in range(3, w - 3, 3):
        if (x // 3) % 7 not in (2, 6):
            c.px(x, 34, rgb('#1a1418'))
    c.part(rows(0, 36, w - 1, 38), Mat('#5a341e', hi='#8a5634', lo='#2e180c'), hi='t', lo='b')
    c.part(rows(2, 39, w - 3, 47), case, hi='t', lo='rb', anchor=(0, 0))                                   # the lower case
    c.part(rows(6, 40, w - 7, 46), Mat('#3a2012', hi='#5a3420', lo='#24120a'), hi='b', lo='t')
    for lx in (1, w - 5):                                                                                  # the legs
        c.part(rows(lx, 38, lx + 3, 49), Mat('#5a341e', hi='#8a5634', lo='#2e180c'), hi='l', lo='r')
        c.px(lx + 1, 44, rgb('#a87a52'))
    for px_ in (17, 21, 25):                                                                               # pedals
        c.rect(px_, 47, px_ + 2, 48, BRASS.base); c.px(px_, 47, BRASS.hi)
    # on top: a little brass lamp, a stack of music, a metronome
    c.part(rows(30, 0, 38, 3), Mat('#2e6a3e', hi='#5aa06a', lo='#1a3e24'), hi='t', lo='b')
    c.rect(33, 4, 35, 5, BRASS.base); c.px(33, 4, BRASS.hi)
    c.part(rows(5, 2, 14, 5), Mat('#d8ccb0', hi='#f4ead2', lo='#a89a7c'), hi='t', lo='b')
    c.rect(5, 4, 14, 4, rgb('#9a3a2a'))
    c.part([(0, 21, 21), (1, 20, 22), (2, 20, 22), (3, 19, 23), (4, 19, 23), (5, 18, 24)], WALNUT, hi='l', lo='r')
    c.px(21, 1, BRASS.hi); c.px(22, 2, BRASS.base)
    return c


def piano_bench():
    c = Cv(28, 12)
    top = Mat('#5a341e', hi='#8a5634', lo='#2e180c')
    c.part(rows(0, 0, 27, 4), Mat('#7a2a24', hi='#a84a3a', lo='#4a1612', pat=mc.weave(4, 0.06)), hi='t', lo='b', anchor=(0, 0))
    c.part(rows(0, 5, 27, 6), top, hi='t', lo='b')
    for lx in (1, 24):
        c.part(rows(lx, 7, lx + 2, 11), top, hi='l', lo='r')
    return c


def moose_head():
    """A moose's head mounted on a shield of walnut: the long nose and drooping muzzle toward us, the dewlap, two great
    palmate antlers spread either side with their tines, the ears. The eyes are white here; the page puts the pupils in.
    56 x 50. Returns it and where its eyes are (left, right) from its top-left."""
    w, h = 56, 50
    c = Cv(w, h)
    c.part(ellipse(28, 26, 11, 13), WALNUT, hi='tl', lo='rb')                                              # the shield
    c.part(ellipse(28, 26, 8, 10), Mat('#7e5636', hi='#a07448', lo='#5a3a24'), hi='b', lo='t')
    fur = Mat('#5a3a22', hi='#8a5c38', lo='#34200f',
              pat=lambda x, y, col, m: shade(col, 0.1) if hsh(x, y, 7) % 4 == 0 else tint(col, 0.06) if hsh(x, y, 8) % 6 == 0 else col)
    antler = Mat('#c8b48a', hi='#ece0c0', lo='#8a7650')
    for sx in (-1, 1):                                                                                     # the antlers: palms and tines
        pts = []
        for y in range(2, 22):
            for x in range(0, 24):
                u, v = x / 24, (y - 2) / 20
                inside = v > 0.15 + 0.5 * (1 - u) ** 2 and v < 0.95 - 0.25 * u and u > 0.05
                tine = (x % 5 in (0, 1)) and v < 0.35 + 0.3 * (1 - u) and v > 0.0 and u > 0.25
                if inside or tine:
                    pts.append((y, 28 + sx * (7 + x), 28 + sx * (7 + x)))
        c.part(pts, antler, hi='t', lo='b')
        for x in range(4, 22, 3):
            c.px(28 + sx * (7 + x), 14 + x // 6, antler.lo)
        c.part(rows(min(28 + sx * 4, 28 + sx * 9), 18, max(28 + sx * 4, 28 + sx * 9), 21), antler, hi='t', lo='b')   # the beam
    c.part([(14, 24, 32), (15, 22, 34)] + rows(21, 16, 35, 27) + rows(22, 28, 34, 36) + rows(23, 37, 33, 43) + [(44, 24, 32), (45, 25, 31)],
           fur, hi='tl', lo='rb', anchor=(0, 0))                                                           # the head and long nose
    c.part(rows(25, 42, 31, 46), Mat('#3e2816', hi='#6a4a30', lo='#24140a'), hi='t', lo='b')               # the muzzle, drooping
    c.px(26, 44, rgb('#140c08')); c.px(30, 44, rgb('#140c08'))                                              # nostrils
    c.part(rows(27, 47, 30, 49), fur, hi='l', lo='r', anchor=(0, 0))                                        # the dewlap
    for sx in (-1, 1):                                                                                     # ears
        ex = 28 + sx * 9
        c.part([(16, ex - 1, ex + 1), (17, ex - 2, ex + 2), (18, ex - 2, ex + 2), (19, ex - 1, ex + 1)], fur, hi='t', lo='b', anchor=(0, 0))
    eyes = ((23, 25), (33, 25))
    for (ex, ey) in eyes:                                                                                  # eye whites (pupils: the page)
        c.rect(ex - 1, ey - 1, ex + 1, ey, rgb('#e8e0d0')); c.px(ex - 1, ey - 1, rgb('#fff8ec'))
        c.rect(ex - 2, ey - 2, ex + 2, ey - 2, rgb('#2a1a0e'))
    return c, eyes


def antler_chandelier():
    """An antler chandelier hanging on its chain: a ring of shed antlers, tines up and out, iron hoop, a ring of candle
    bulbs on top, lit. 64 x 72 (the chain from the top)."""
    w, h = 64, 72
    c = Cv(w, h)
    for y in range(0, 44):                                                                                 # the chain
        c.px(32, y, IRON.hi if y % 3 == 0 else IRON.lo)
        if y % 3 == 1:
            c.px(31, y, IRON.base); c.px(33, y, IRON.lo)
    for k in (-1, 1):                                                                                      # the drop chains
        line(c, 32, 44, 32 + k * 22, 54, IRON.base, 1)
    line(c, 32, 44, 32, 54, IRON.base)
    antler = Mat('#d4c09a', hi='#f2e6c8', lo='#8e7a54')
    # the ring of antlers: an ellipse seen from a little above, each antler a curved beam with tines
    for i in range(9):
        a = i / 9 * math.tau
        x0, y0 = 32 + math.cos(a) * 26, 58 + math.sin(a) * 6
        back = math.sin(a) < 0
        mat = Mat(shade(antler.base, 0.25), hi=shade(antler.hi, 0.2), lo=shade(antler.lo, 0.2)) if back else antler
        pts = []
        for j in range(12):
            t = j / 11
            x = x0 + math.cos(a + 0.6) * t * 9
            y = y0 - t * 12 + t * t * 4
            for dx in (0, 1):
                pts.append((int(round(y)), int(round(x + dx)), int(round(x + dx))))
            if j in (4, 8):
                for q in range(4):
                    pts.append((int(round(y - q)), int(round(x - q * 0.5)), int(round(x - q * 0.5))))
        c.part(pts, mat, hi='t', lo='b')
    c.part([(55, 10, 53), (56, 8, 55), (57, 7, 56), (58, 7, 56), (59, 7, 56), (60, 8, 55), (61, 10, 53)], IRON, hi='t', lo='b')   # the hoop
    for y in range(56, 61):
        for x in range(14, 50):
            if ((x - 32) / 21) ** 2 + ((y - 58) / 2.2) ** 2 < 1:
                c.px(x, y, rgb('#2a2228'))
    for i in range(8):                                                                                     # the candle bulbs
        a = i / 8 * math.tau + 0.2
        x, y = int(round(32 + math.cos(a) * 22)), int(round(55 + math.sin(a) * 4))
        c.rect(x, y - 4, x + 1, y, rgb('#f2ead8')); c.px(x + 1, y - 3, rgb('#c8bca0'))
        c.px(x, y - 6, rgb('#fff6c8')); c.px(x + 1, y - 6, rgb('#ffe08a')); c.px(x, y - 7, rgb('#ffb84a'))
    for i in range(3):                                                                                     # hanging drops
        c.px(32 + (i - 1) * 8, 63 + i % 2, antler.lo)
    return c


def skis(col, w=6, h=50, seed=0):
    """A pair of skis stood on their tails, seen from in front: two narrow boards side by side, their tips bent back
    toward the wall, a graphic down each, bindings, the brake."""
    c = Cv(w + 1, h)
    m = Mat(col, hi=tint(rgb(col), 0.35), lo=shade(rgb(col), 0.3))
    for k in (0, w // 2):
        c.part(rows(k, 3, k + w // 2 - 1, h - 1) + [(2, k + 1, k + w // 2 - 2)], m, hi='tl', lo='rb')
        c.px(k + 1, 1, m.hi)
        for y in range(8, h - 6, 5 + seed % 3):
            c.px(k + 1, y, rgb('#f4f4f0') if (y + seed) % 2 else shade(m.base, 0.3))
        c.rect(k, h - 20, k + w // 2 - 1, h - 17, rgb('#2a2a32')); c.px(k, h - 20, rgb('#8a8a96'))         # binding
    return c


def snowboard(col, w=9, h=48, seed=0):
    c = Cv(w, h)
    m = Mat(col, hi=tint(rgb(col), 0.35), lo=shade(rgb(col), 0.3))
    c.part([(0, 2, w - 3), (1, 1, w - 2)] + rows(0, 2, w - 1, h - 3) + [(h - 2, 1, w - 2), (h - 1, 2, w - 3)], m, hi='tl', lo='rb')
    for y in range(6, h - 6):
        if (y // 4 + seed) % 3 == 0:
            c.px(w // 2, y, rgb('#f4e44a'))
        if (y + seed) % 9 < 2:
            c.px(2, y, tint(m.base, 0.5))
    for by in (h // 3, 2 * h // 3):
        c.part(rows(1, by, w - 2, by + 3), Mat('#2a2a32', hi='#5a5a66', lo='#141418'), hi='t', lo='b')
    return c


def ski_boot(col):
    c = Cv(8, 10)
    m = Mat(col, hi=tint(rgb(col), 0.3), lo=shade(rgb(col), 0.3))
    c.part(rows(1, 0, 6, 6) + rows(0, 7, 7, 9), m, hi='tl', lo='rb')
    for y in (2, 5):
        c.rect(1, y, 6, y, rgb('#c0c4cc')); c.px(6, y, rgb('#8a8e96'))
    c.rect(0, 9, 7, 9, rgb('#2a2a30'))
    return c


def copper_urn():
    """The cocoa urn: a tall copper cylinder on a stand, its domed lid and knob, two handles, a brass spigot near its
    foot over a drip tray, a hand-chalked COCOA tag on a string. 24 x 34."""
    c = Cv(24, 34)
    mc.cyl(c, 4, 7, 19, 26, COPPER)
    for y in (10, 18, 25):                                                                                 # bands
        for x in range(4, 20):
            c.px(x, y, COPPER.lo if x > 14 else shade(COPPER.base, 0.2))
    c.part([(2, 9, 14), (3, 7, 16), (4, 5, 18), (5, 4, 19), (6, 4, 19)], COPPER, hi='t', lo='b')         # the domed lid
    c.part(rows(10, 0, 13, 1), BRASS, hi='t', lo='b')
    for hx in (2, 20):                                                                                     # handles
        c.rect(hx, 11, hx + 1, 11, BRASS.base); c.rect(hx, 12, hx, 15, BRASS.lo); c.rect(hx, 16, hx + 1, 16, BRASS.base)
    c.rect(9, 27, 14, 28, IRON.base); c.rect(5, 29, 7, 33, IRON.lo); c.rect(16, 29, 18, 33, IRON.lo)        # the stand
    c.rect(10, 22, 12, 23, BRASS.base); c.rect(11, 24, 11, 25, BRASS.lo); c.px(10, 22, BRASS.hi)            # spigot
    c.rect(8, 31, 14, 32, rgb('#8a8e96')); c.rect(8, 31, 14, 31, rgb('#c3c7cc'))                            # drip tray
    c.part(rows(15, 13, 22, 18), Mat('#2a2e2a', hi='#4a524a', lo='#161a16'), hi='tl', lo='rb')             # the tag
    tiny(c, 16, 14, 'C', rgb('#e8e8dc'))
    c.px(21, 15, rgb('#e8e8dc'))
    return c


def mug(col):
    c = Cv(6, 6)
    m = Mat(col, hi=tint(rgb(col), 0.35), lo=shade(rgb(col), 0.3))
    c.part(rows(0, 1, 4, 5), m, hi='tl', lo='rb')
    c.rect(1, 1, 3, 1, rgb('#4a2a1a'))
    c.px(5, 2, m.lo); c.px(5, 3, m.lo)
    return c


def bar_stool():
    """A bar stool: a round seat in leather seen from a little above, on a turned pine leg with a foot ring. 14 x 22."""
    c = Cv(14, 22)
    c.part(ellipse(7, 3, 6.5, 3), LEATHER, hi='t', lo='b')
    c.rect(4, 2, 7, 2, LEATHER.hi)
    c.part(rows(5, 6, 8, 21), PINE, hi='l', lo='r')
    c.part(rows(2, 14, 11, 15), PINE, hi='t', lo='b')
    c.part(rows(3, 20, 10, 21), PINE, hi='t', lo='b')
    return c


def coat_stand():
    """A coat tree by the door: a pine post on splayed feet, its pegs hung with a red parka, a striped scarf and a bobble
    hat. 22 x 52."""
    c = Cv(22, 52)
    c.part(rows(10, 2, 12, 47), PINE, hi='l', lo='r')
    c.part(rows(9, 0, 13, 2), PINE, hi='t', lo='b')
    for x0, x1 in ((2, 10), (12, 20)):
        line(c, x0, 51, x1, 46, PINE.lo)
    line(c, 3, 51, 19, 51, PINE.lo)
    parka = Mat('#c83a32', hi='#ee6a58', lo='#8a2020')
    c.part([(5, 8, 15), (6, 6, 17)] + rows(5, 7, 18, 30) + rows(6, 31, 17, 33), parka, hi='tl', lo='rb')
    for y in range(9, 31, 3):
        c.rect(6, y, 17, y, shade(parka.base, 0.12))                                                        # quilted
    c.rect(11, 7, 12, 33, rgb('#3a3a42'))                                                                   # its zip
    c.part(rows(4, 8, 5, 26), parka, hi='l', lo='r'); c.part(rows(18, 8, 19, 26), parka, hi='l', lo='r')   # sleeves
    c.part(ellipse(11, 4, 4, 3), Mat('#e8e0d0', hi='#ffffff', lo='#b0a890'), hi='t', lo='b')               # the fur hood's trim
    sc = [rgb('#2a5a9a'), rgb('#f4f0e6')]
    for y in range(10, 30):                                                                                 # a striped scarf
        c.px(19, y, sc[(y // 2) % 2]); c.px(20, y, shade(sc[(y // 2) % 2], 0.2))
    c.part(ellipse(4, 37, 3.5, 3), Mat('#3a7a4a', hi='#6aaa7a', lo='#1e4a2a'), hi='t', lo='b')             # a bobble hat
    c.px(4, 33, rgb('#f4f0e6')); c.px(3, 34, rgb('#e8e0d0'))
    return c


def log_basket():
    """A wrought-iron log carrier heaped with split logs, their cut ends pale. 22 x 16."""
    c = Cv(22, 16)
    c.part(rows(1, 9, 20, 15), IRON, hi='t', lo='b')
    for x in range(2, 20, 3):
        c.px(x, 11, IRON.hi); c.px(x + 1, 13, IRON.lo)
    for (x, y) in ((4, 7), (9, 6), (14, 7), (6, 3), (12, 2), (17, 4), (9, 0)):
        c.part(ellipse(x + 2, y + 2, 2.6, 2.4), Mat('#d9b98a', hi='#ecd3a8', lo='#8a6644'), hi='tl', lo='rb')
        c.px(x + 2, y + 2, rgb('#b08e5e'))
        c.px(x + 4, y + 3, rgb('#5a3a24'))
    for hx in (0, 21):
        c.rect(hx, 4, hx, 15, IRON.lo)
    line(c, 0, 4, 4, 0, IRON.base); line(c, 21, 4, 17, 0, IRON.base); line(c, 4, 0, 17, 0, IRON.hi)
    return c


def st_bernard():
    """The lodge's St Bernard asleep on the rug, curled on his side: a great russet-and-white body, his big head down on
    his paws, the white blaze up his face, a dark mask round his shut eyes, a jowl, the little cask on his collar. No
    tail: the page draws it (tail.png), its root at the returned point. 44 x 22."""
    w, h = 44, 22
    c = Cv(w, h)
    russet = Mat('#b06a32', hi='#d8965a', lo='#6e3e1a',
                 pat=lambda x, y, col, m: shade(col, 0.08) if hsh(x, y, 31) % 5 == 0 else tint(col, 0.05) if (x + y * 2) % 7 == 0 else col)
    white = Mat('#f0e8dc', hi='#ffffff', lo='#c4b8a6')
    body = c.part(ellipse(26, 12, 16, 8.5), russet, hi='tl', lo='rb', anchor=(0, 0))
    for (x, y) in body:                                                                                     # white belly and chest
        if (y > 14 and x < 30) or ((x - 14) ** 2 / 30 + (y - 12) ** 2 / 40 < 1):
            c.px(x, y, white.lo if y > 18 else white.base)
    c.part(rows(30, 17, 37, 20), white, hi='t', lo='b')                                                     # a back paw
    c.part(ellipse(11, 12, 9, 7), russet, hi='tl', lo='rb', anchor=(0, 0))                                 # the head
    for y in range(6, 19):                                                                                  # the blaze
        for x in range(9, 14):
            if abs(x - 11) <= (1 if y < 10 else 2):
                c.px(x, y, white.base if x < 12 else white.lo)
    c.part(ellipse(8, 16, 5, 3.4), white, hi='t', lo='b')                                                   # the muzzle and jowl
    c.px(4, 15, rgb('#1a120c')); c.px(5, 15, rgb('#2a1a10'))                                                 # nose
    for ex in (8, 14):                                                                                      # shut eyes, the mask
        c.rect(ex - 1, 10, ex + 1, 11, rgb('#4a2a14')); c.rect(ex - 1, 11, ex + 1, 11, rgb('#1a100a'))
    c.part(ellipse(17, 9, 3.2, 4.5), Mat('#7a4220', hi='#a8643a', lo='#4a2410'), hi='t', lo='b')            # the ear, flopped
    c.part(rows(2, 18, 13, 20), white, hi='t', lo='b')                                                      # the front paws, under his chin
    for x in (5, 8, 11):
        c.px(x, 20, white.lo)
    c.part(rows(16, 15, 18, 16), Mat('#c22a2a', hi='#e85a4a', lo='#7a1414'), hi='t', lo='b')               # the collar
    c.part(ellipse(18, 18, 2.6, 2), Mat('#9a6a3a', hi='#c8985a', lo='#5a3a1a'), hi='tl', lo='rb')           # the cask
    c.px(17, 18, BRASS.base); c.px(19, 18, BRASS.base)
    return c, (41, 13)


def snowshoes():
    """A pair of old wooden snowshoes, crossed: bent ash frames laced with rawhide in a mesh, the tails meeting. 30 x 40."""
    c = Cv(30, 40)
    ash = Mat('#b88e5a', hi='#e0b880', lo='#7a5a32')
    for k, (cx, ang) in enumerate(((11, -0.35), (19, 0.35))):
        pts = set()
        for i in range(360):
            a = math.radians(i)
            r = 1.0
            x = math.cos(a) * 6.5
            y = math.sin(a) * 15 * r
            if y > 4:
                x *= max(0.15, 1 - (y - 4) / 13)
            rx = x * math.cos(ang) - y * math.sin(ang)
            ry = x * math.sin(ang) + y * math.cos(ang)
            pts.add((int(round(cx + rx)), int(round(19 + ry))))
        for (x, y) in pts:
            c.px(x, y, ash.hi if x < cx else ash.lo)
        for gy in range(8, 32, 3):                                                                         # the lacing
            for gx in range(cx - 6, cx + 7, 2):
                dx, dy = gx - cx, gy - 19
                ux = dx * math.cos(-ang) - dy * math.sin(-ang)
                uy = dx * math.sin(-ang) + dy * math.cos(-ang)
                if (ux / 5.5) ** 2 + (uy / 13) ** 2 < 0.8 and c.get(gx, gy) is None:
                    c.px(gx, gy, rgb('#d8c49a') if (gx + gy) % 4 else rgb('#9a8460'))
    return c


def trail_map():
    """The mountain's trail map, pinned on the wall: a white poster with the peak drawn on it, the runs in their colours
    (green, blue, black), the lifts in red, a title bar. 60 x 34."""
    c = Cv(60, 34)
    c.part(rows(0, 0, 59, 33), Mat('#f2eee2', hi='#ffffff', lo='#c8c2b0'), hi='tl', lo='rb')
    c.rect(1, 1, 58, 7, rgb('#2a4a7a'))                                                    # the title bar, the name inside it
    tiny(c, (60 - tiny_w('HOLLIS PEAK')) // 2, 2, 'HOLLIS PEAK', rgb('#f4f0e6'))
    for y in range(7, 32):
        for x in range(2, 58):
            ridge = 10 + abs(x - 30) * 0.45 + math.sin(x / 4) * 1.5
            if y > ridge:
                c.px(x, y, rgb('#dce6f0') if (x + y) % 5 else rgb('#c4d0e0'))
                if hsh(x, y, 61) % 5 == 0 and y > ridge + 4:
                    c.px(x, y, rgb('#4a7a5a'))
    for (pts, col) in ((((30, 11), (20, 20), (14, 30)), '#3a9a4a'), (((30, 11), (32, 22), (28, 31)), '#2a5ad8'), (((31, 11), (44, 20), (48, 30)), '#1a1a22')):
        for (a, b) in zip(pts, pts[1:]):
            line(c, a[0], a[1], b[0], b[1], rgb(col))
    line(c, 8, 31, 29, 12, rgb('#d83a3a'))
    line(c, 50, 31, 36, 14, rgb('#d83a3a'))
    for (x, y) in ((1, 1), (58, 1), (1, 32), (58, 32)):
        c.px(x, y, rgb('#c23b3b'))
    return c


def picture_frame(w, h, seed, kind):
    """A small framed photograph on the wall: a dark wood frame, a cream mount, a sepia picture in it (a skier, a
    mountain, a group, a dog: `kind`)."""
    c = Cv(w, h)
    c.part(rows(0, 0, w - 1, h - 1), WALNUT, hi='tl', lo='rb')
    c.rect(2, 2, w - 3, h - 3, rgb('#e8dcc0'))
    sep = [rgb(x) for x in ('#3a2a1c', '#6e5438', '#94784e', '#b89c6e', '#d4bc8e')]
    for y in range(4, h - 4):
        for x in range(4, w - 4):
            u, v = (x - 4) / max(1, w - 9), (y - 4) / max(1, h - 9)
            i = 3
            if kind == 'peak':
                i = 4 if v < 0.4 + abs(u - 0.5) * 0.6 else 2 if v < 0.75 else 3
            elif kind == 'skier':
                i = 4 if v < 0.5 else 3
                if abs(u - 0.5) < 0.12 and 0.2 < v < 0.75:
                    i = 0
                if abs(v - 0.8 + (u - 0.5) * 0.3) < 0.06 and 0.2 < u < 0.8:
                    i = 1
            elif kind == 'group':
                i = 4 if v < 0.35 else 3
                if v > 0.35 and (int(u * 5) % 2 == 0) and v < 0.85:
                    i = 1 if v > 0.5 else 2
            elif kind == 'dog':
                i = 4 if v < 0.45 else 3
                if ((u - 0.5) / 0.35) ** 2 + ((v - 0.65) / 0.3) ** 2 < 1:
                    i = 1 if u > 0.4 else 2
            if hsh(x, y, seed) % 6 == 0:
                i = max(0, i - 1)
            c.px(x, y, sep[i])
    return c


def trophy(col, h=10):
    c = Cv(8, h)
    m = Mat(col, hi=tint(rgb(col), 0.45), lo=shade(rgb(col), 0.35))
    c.part([(0, 1, 6), (1, 1, 6), (2, 2, 5), (3, 2, 5), (4, 3, 4)], m, hi='tl', lo='rb')
    c.px(0, 2, m.lo); c.px(7, 2, m.lo); c.px(0, 1, m.base); c.px(7, 1, m.base)
    c.part(rows(3, 5, 4, h - 4), m, hi='l', lo='r')
    c.part(rows(1, h - 3, 6, h - 1), WALNUT, hi='t', lo='b')
    return c


def outdoor_ski_rack():
    """An A-frame ski rack on the porch with four pairs leaning in it and a pair of poles: 46 x 34."""
    c = Cv(46, 34)
    wood = Mat('#6a4a30', hi='#9a7448', lo='#3a2418')
    cols = ('#d83a3a', '#2a6ad8', '#f2c230', '#2a2a32', '#3aa05a')
    for k, col in enumerate(cols):
        x = 3 + k * 9
        s = skis(col, 6, 30, seed=k)
        c.paste(s, x, 1 + (k % 2) * 2)
    c.part(rows(0, 18, 45, 20), wood, hi='t', lo='b')
    c.part(rows(0, 30, 45, 33), wood, hi='t', lo='b')
    for lx in (1, 43):
        c.part(rows(lx, 16, lx + 1, 33), wood, hi='l', lo='r')
    return c


def porch_lamp():
    """A lantern on a timber post, its glass lit: 12 x 46."""
    c = Cv(12, 46)
    post = Mat('#5a3e28', hi='#86603e', lo='#33200f')
    c.part(rows(4, 14, 7, 45), post, hi='l', lo='r')
    c.part(rows(3, 42, 8, 45), post, hi='t', lo='b')
    c.part([(0, 5, 6), (1, 3, 8), (2, 2, 9)], IRON, hi='t', lo='b')
    c.part(rows(2, 3, 9, 11), IRON, hi='tl', lo='rb')
    c.rect(3, 4, 8, 10, rgb('#ffe6a0')); c.rect(4, 5, 7, 9, rgb('#fff6d8')); c.px(5, 6, rgb('#ffffff'))
    c.rect(5, 4, 6, 10, rgb('#ffc860'))
    c.rect(2, 12, 9, 13, IRON.lo)
    snow_cap(c, 2, 9, lambda x: 1 if 3 <= x <= 8 else 2, 1, seed=5)
    return c


def sled():
    c = Cv(30, 12)
    wood = Mat('#b0442a', hi='#d86a48', lo='#7a2a18')
    for k in range(4):
        c.part(rows(2, 1 + k * 2, 25, 1 + k * 2), wood, hi='t', lo='b')
    c.rect(2, 9, 24, 9, IRON.lo)
    line(c, 24, 9, 28, 5, IRON.base)
    line(c, 1, 9, 24, 9, IRON.hi)
    for x in (5, 13, 21):
        c.rect(x, 2, x, 9, IRON.lo)
    return c


def lamp_table():
    """A side table with a lamp: a little log-slab table on three legs, a lamp with a parchment shade, a book. 18 x 34."""
    c = Cv(18, 34)
    c.part(ellipse(9, 20, 8.5, 3), PINE, hi='t', lo='b')
    for y in range(19, 22):
        for x in range(3, 16):
            if ((x - 9) / 6.5) ** 2 + ((y - 20) / 1.8) ** 2 < 1 and (x + y) % 3 == 0:
                c.px(x, y, PINE.lo)
    for lx in (3, 9, 14):
        c.part(rows(lx, 23, lx + 1, 33), WALNUT, hi='l', lo='r')
    c.part(rows(7, 11, 10, 18), Mat('#3a5a3a', hi='#5a8a5a', lo='#1e3a22'), hi='l', lo='r')                 # the lamp's base
    c.part([(1, 6, 11), (2, 5, 12), (3, 5, 12), (4, 4, 13), (5, 4, 13), (6, 3, 14), (7, 3, 14), (8, 2, 15), (9, 2, 15)],
           Mat('#f2d8a0', hi='#fff2cc', lo='#c8a468'), hi='tl', lo='rb')
    c.rect(3, 9, 14, 9, rgb('#ffe6a8'))
    c.part(rows(11, 17, 16, 18), Mat('#2a4a8a', hi='#4a6aaa', lo='#1a2a5a'), hi='t', lo='b')
    return c
