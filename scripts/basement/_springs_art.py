"""The hot springs' kit, for scripts/basement/springs.py (a file starting with _ is not a fit-out: the basement script
skips it). Each function returns a canvas of its own (mc.Cv), drawn in the house style: lit from the top left, a lit edge
and a shaded one on every part, texture in the material, the outline put on when it is placed. Everything here is in
snow: it is always winter at the springs.

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here."""
import math

mc = rgb = mix = shade = tint = Mat = Cv = rows = ellipse = hsh = noise = None


def setup(m):
    global mc, rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise
    mc = m
    rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise = m.rgb, m.mix, m.shade, m.tint, m.Mat, m.Cv, m.rows, m.ellipse, m.hsh, m.noise
    global CEDAR, DECK, TIMBER, STONE
    CEDAR = Mat('#a8643a', hi='#cc8a58', lo='#6e3c20')
    DECK = Mat('#8a6a4e', hi='#ae8c6c', lo='#5a4230')
    TIMBER = Mat('#4e3626', hi='#6e5038', lo='#2e1e14')
    STONE = Mat('#8c8c88', hi='#b8b6ae', lo='#5c5c5a')


def line(c, x0, y0, x1, y1, col, every=1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(0, int(n) + 1, every):
        c.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), col)


def tones(base, k=0.16):
    """Five tones of one colour, darkest first."""
    b = rgb(base) if isinstance(base, str) else base
    return [shade(b, 2.4 * k), shade(b, k), b, tint(b, k), tint(b, 2.2 * k)]


# the snow, darkest (deep in shade) to lightest (catching the light)
SNOW = ('#7d8ea8', '#9aabc2', '#b8c6d8', '#d2dcea', '#e6edf6', '#f4f7fc', '#ffffff')
GRANITE = ('#3e4048', '#555860', '#6e7178', '#888b92', '#a3a6ac', '#c0c2c6')
WATER = ('#25707c', '#348a96', '#4aa2a8', '#62b8b6', '#82ccc4', '#a8dfd6', '#d4f2ea')
CEDAR = DECK = TIMBER = STONE = None


def snow(i):
    return rgb(SNOW[max(0, min(6, i))])


# A small lettering, three dots by five, for chalk and little signs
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
    """Snow lying along the top of something (y_of(x): the first row of it in column x), `depth` dots deep at most,
    rounded at the ends, lit along its top and its left, in blue shade on its right and along its underside."""
    w = max(1, x1 - x0)
    for x in range(x0, x1 + 1):
        u = (x - x0) / w
        d = depth * min(1.0, 4 * u, 4 * (1 - u)) + noise(x, 0, 5, seed) * 0.9
        d = int(round(max(1, d)))
        top = y_of(x) - (1 if 0.1 < u < 0.9 and depth > 2 else 0)
        for k in range(d + 1):
            y = top + k
            if k == 0:
                col = snow(6) if u < 0.6 else snow(5)
            elif k == d:
                col = snow(2) if u > 0.5 else snow(3)
            else:
                col = snow(5) if u < 0.55 else snow(4)
                if u > 0.8:
                    col = snow(3)
            c.px(x, y, col)


def icicles(c, x0, x1, y, seed=0, longest=6):
    """A fringe of icicles hanging from row y, each a pale tapering drip with a glint."""
    for x in range(x0, x1 + 1):
        h = hsh(x, 3, seed)
        if h % 3:
            continue
        n = 1 + h % max(2, longest)
        for k in range(n):
            col = rgb('#eef8ff') if k == 0 else rgb('#c8e2f4') if k < n - 1 else rgb('#9ec4e0')
            c.px(x, y + k, col)
        if n > 3:
            c.px(x + 1, y, rgb('#d8ecf8'))


def boulder(w, h, seed=0, cap=0.45, wet=False):
    """A granite boulder, lit from the top left, flecked and cracked, with snow lying over its top (`cap`: how far down
    it comes, as a part of its height). `wet`: a pool's rim stone, its snow melted off on the water side and dark and
    glistening where the steam keeps it wet."""
    c = Cv(w, h)
    gr = [rgb(x) for x in GRANITE]
    cx, cy = (w - 1) / 2, (h - 1) / 2
    for y in range(h):
        for x in range(w):
            dx, dy = (x - cx) / (w / 2), (y - cy) / (h / 2)
            d = dx * dx + dy * dy + noise(x, y, 3, seed) * 0.14
            if d > 1:
                continue
            side = dx * 0.55 + dy * 0.8
            k = 4 if side < -0.55 else 3 if side < -0.1 else 2 if side < 0.35 else 1 if side < 0.75 else 0
            if d > 0.84 and side > 0.3:
                k = 0
            col = gr[k]
            n = hsh(x, y, seed + 380) % 15
            if n == 0:
                col = gr[min(5, k + 1)]
            elif n == 1:
                col = gr[max(0, k - 1)]
            if wet:
                col = mix(col, rgb('#2a3440'), 0.35)
                if (x + y * 2) % 7 == 0 and side < 0.2:
                    col = tint(col, 0.35)                                   # a glint where it is wet
            # the snow over its top: deeper on the lit side, its edge ragged
            line_ = -1 + cap * 2 + noise(x, y, 4, seed + 7) * 0.22 - dx * 0.15
            if dy < line_ and not (wet and dy > -0.35):
                v = -dx * 0.5 - (dy - line_) * 0.6
                col = snow(6) if v > 0.9 else snow(5) if v > 0.35 else snow(4) if v > -0.1 else snow(3)
                if abs(dy - line_) < 0.12:
                    col = snow(2)                                           # its lip, in shade
            c.px(x, y, col)
    for k in range(1 + seed % 2):                                         # a crack below the snow
        x, y = int(cx + (hsh(k, 1, seed) % 5) - 2), int(h * 0.55)
        for i in range(int(h * 0.35)):
            if c.get(x, y) and c.get(x, y)[2] < 190:
                c.px(x, y, gr[0])
            y += 1
            x += (hsh(k, i, seed + 1) % 3) - 1
    return c


def snow_pine(var=0, scale=1.0):
    """A pine weighed down with snow: tiers of boughs, each wider than the one above, the snow lying thick along the top
    of each (white on the lit side, blue in the shade) with dark needles showing under it and poking through, and
    drifts of it at the tips. Returns it and the box of its lowest boughs (a click there knocks the snow off)."""
    W, H = int(60 * scale), int(104 * scale)
    c = Cv(W, H)
    cx = W // 2
    trunk_top = int(H * 0.8)
    for y in range(trunk_top, H):
        for x in range(cx - 3, cx + 3):
            u = (x - cx + 3) / 5
            c.px(x, y, rgb('#8a6644') if u < 0.25 else rgb('#3a2418') if u > 0.7 else rgb('#5a3c28'))
    green = [rgb(x) for x in ('#0e2a24', '#143a2e', '#1c4c38', '#245c42', '#2f6e4c')]
    tiers = 6
    step = (H * 0.8 - 6) / tiers
    for tier in range(tiers):
        top = int(3 + tier * step * 0.98)
        tall = int(step * 1.85)
        wide = (7 + tier * 3.9) * scale
        for j in range(tall):
            half = 1 + wide * (j / (tall - 1)) ** 0.85
            sag = 0
            for x in range(int(round(cx - half)) - 1, int(round(cx + half)) + 2):
                u = (x - cx) / max(1, half)
                if abs(u) > 1.02:
                    continue
                y = top + j + int(round(abs(u) ** 2 * 2))                  # (the bough's ends droop)
                if j >= tall - 2 and (x + tier + var) % 4 < 2:
                    continue                                                # ragged ends
                v = -u * 0.8 - (j / tall) * 0.9 + 0.5 + ((hsh(x // 2, y // 2, 120 + tier + var * 7) & 7) - 3.5) / 9
                col = green[0] if j >= tall - 3 else green[4] if v > 1.0 else green[3] if v > 0.55 else green[2] if v > 0.05 else green[1] if v > -0.5 else green[0]
                # the snow along the top of the tier
                line_ = tall * (0.42 + 0.16 * (1 - abs(u))) + noise(x, tier * 31, 3, var + 9) * 2.2
                if j < line_:
                    s = -u * 0.9 + (0.4 if j < line_ - 3 else -0.4)
                    col = snow(6) if s > 0.7 else snow(5) if s > 0.05 else snow(4) if s > -0.6 else snow(3)
                    if j > line_ - 1.5:
                        col = snow(2) if u > -0.2 else snow(3)              # the lip of the snow, in its own shadow
                    if hsh(x, y, var + 77) % 23 == 0 and j > 3:
                        col = green[1]                                      # needles poking through
                c.px(x, y, col)
        # a drift of snow at each tip, hanging over
        for sx in (-1, 1):
            tx = int(round(cx + sx * (wide + 0.5)))
            ty = top + tall - 4 + 2
            for k in range(3):
                c.px(tx - sx * k, ty - 1, snow(5 if sx < 0 else 3))
            c.px(tx, ty, snow(4 if sx < 0 else 2))
    # the very top: a cap of snow
    for k in range(4):
        c.px(cx - 1 + (k % 2), 1 + k // 2, snow(6))
    low = int(3 + (tiers - 1) * step * 0.98)
    lw = (7 + (tiers - 1) * 3.9) * scale
    return c, (int(cx - lw), low, int(2 * lw), int(step * 1.85))


def stone_lantern():
    """A stone lantern (a kasuga): a broad foot, a post, a platform, the fire box with its window lit, a wide roof with
    upturned corners under a cushion of snow, and the jewel on top. Returns it and where the light is."""
    c = Cv(19, 33)
    st = STONE
    moss = rgb('#6a7a4a')
    c.part(rows(3, 29, 15, 32), st, hi='tl', lo='rb')                       # the foot
    c.rect(4, 30, 14, 30, shade(st.base, 0.1))
    c.part(rows(7, 20, 11, 28), st, hi='l', lo='r')                         # the post
    c.rect(7, 23, 11, 23, st.lo); c.rect(7, 24, 11, 24, st.hi)              # a ring cut round it
    c.part(rows(4, 17, 14, 19), st, hi='t', lo='b')                         # the platform
    c.part(rows(5, 10, 13, 16), st, hi='tl', lo='rb')                       # the fire box
    c.rect(7, 11, 11, 15, rgb('#3a2a18'))                                   # its window, and the flame's light in it
    c.rect(8, 12, 10, 15, rgb('#ffc860')); c.rect(8, 12, 10, 12, rgb('#ffe9a8')); c.px(9, 13, rgb('#fff6d0'))
    # the roof: wide, its corners turned up, the snow on it
    c.part([(9, 1, 17), (8, 2, 16), (7, 3, 15)], st, hi='t', lo='b')
    c.px(0, 7, st.base); c.px(18, 7, st.lo); c.px(1, 8, st.base); c.px(17, 8, st.lo)
    c.rect(2, 9, 16, 9, st.lo)
    snow_cap(c, 1, 17, lambda x: 7 - (2 if 4 < x < 14 else 1 if 2 < x < 16 else 0), 3, seed=3)
    c.rect(8, 2, 10, 3, st.base); c.px(8, 2, st.hi)                         # the jewel, and snow on it
    c.px(8, 1, snow(6)); c.px(9, 1, snow(5)); c.px(10, 2, snow(4))
    for (x, y) in ((4, 31), (13, 30), (7, 27), (11, 21), (5, 18)):
        c.px(x, y, moss)                                                    # moss in the joints
    snow_cap(c, 3, 15, lambda x: 29, 1, seed=4)
    snow_cap(c, 4, 14, lambda x: 17, 1, seed=5)
    return c, (9, 13)


BARREL_W, BARREL_H = 42, 42
BARREL_TOP = (20.5, 7.5, 19, 6.5)                 # the rim's ellipse: middle x, y, half across, half down
BARREL_IN = (20.5, 8.0, 16, 4.6)                  # the water inside it


def barrel():
    """The cold plunge: a cedar barrel stood on end, seen from above and in front: its staves bulging a little (each a
    little different, the grain in them) bound with three black iron hoops, its open top showing the dark, icy water
    inside with a skin of ice broken into plates, frost on its rim, and its lip lit. BARREL_W x BARREL_H."""
    c = Cv(BARREL_W, BARREL_H)
    cx, ty, rx, ry = BARREL_TOP
    bot = BARREL_H - 2
    for y in range(int(ty), BARREL_H):
        t = (y - ty) / (bot - ty)
        half = rx - 1.5 + 1.6 * math.sin(math.pi * min(1, t))
        bottom_arc = ry * 0.7 * math.sqrt(max(0, 1 - 0))
        for x in range(int(cx - half - 0.5), int(cx + half + 0.5) + 1):
            u = (x - (cx - half)) / (2 * half)
            # the foot is round too: the staves end on an arc
            if y > bot - ry * 0.7 * math.sqrt(max(0, 1 - ((x - cx) / half) ** 2)) + ry * 0.7 - 1 and y > bot - 4:
                pass
            if y > bot + 1 - (1 - ((x - cx) / half) ** 2) * 0 and y >= bot:
                if abs(x - cx) > half * 0.92:
                    continue
            stave = int(u * 10)
            base_ = mix(CEDAR.base, CEDAR.hi, 0.25) if stave % 3 == 0 else mix(CEDAR.base, CEDAR.lo, 0.15) if stave % 3 == 1 else CEDAR.base
            col = mix(base_, CEDAR.hi, (0.42 - u) * 1.3) if u < 0.42 else mix(base_, CEDAR.lo, (u - 0.42) * 1.25)
            if abs(u * 10 - round(u * 10)) < 0.06 and 0 < u < 1:
                col = shade(col, 0.22)                                      # the joint between staves
            elif hsh(x, y // 3, 51) % 6 == 0:
                col = shade(col, 0.1)                                       # the grain
            if y > bot - 3:
                col = shade(col, 0.28)
            c.px(x, y, col)
    for hy in (14, 25, 36):                                                 # the hoops, following the bulge
        t = (hy - ty) / (bot - ty)
        half = rx - 1.5 + 1.6 * math.sin(math.pi * t)
        for x in range(int(cx - half - 0.5), int(cx + half + 0.5) + 1):
            u = (x - (cx - half)) / (2 * half)
            yy = hy + int(round(1.2 * (1 - ((x - cx) / half) ** 2)))        # (curving round the front)
            c.px(x, yy, rgb('#6a6a74') if u < 0.3 else rgb('#3a3a42') if u < 0.7 else rgb('#22222a'))
            c.px(x, yy + 1, rgb('#141418'))
            if x % 11 == 5:
                c.px(x, yy, rgb('#a8a8b4'))                                 # a rivet
    # the open top: the rim, the water inside
    for y, x0, x1 in ellipse(cx, ty, rx, ry):
        for x in range(x0, x1 + 1):
            c.px(x, y, CEDAR.hi if y <= ty else mix(CEDAR.base, CEDAR.hi, 0.3))
    icx, icy, irx, iry = BARREL_IN
    for y, x0, x1 in ellipse(icx, icy, irx, iry):
        for x in range(x0, x1 + 1):
            col = rgb('#16323e') if y < icy - 1 else rgb('#20485a')
            if hsh(x // 3, y, 52) % 4 == 0:
                col = rgb('#c8dcea') if (x + y) % 2 else rgb('#a8c4d8')       # plates of ice
            c.px(x, y, col)
    for y, x0, x1 in ellipse(icx, icy, irx, iry):
        c.px(x0, y, rgb('#0e2028')); c.px(x1, y, rgb('#3a6a78'))
    for x in range(int(cx - rx) + 1, int(cx + rx)):                         # its lip, lit; frost on it
        y = int(ty - ry * math.sqrt(max(0, 1 - ((x - cx) / rx) ** 2)))
        c.px(x, y, tint(CEDAR.hi, 0.35))
        if hsh(x, 1, 53) % 3 == 0:
            c.px(x, y, rgb('#eef6fc'))
    snow_cap(c, 4, 15, lambda x: int(ty - ry * math.sqrt(max(0, 1 - ((x - cx) / rx) ** 2))) - 1, 1, seed=6)
    return c


def ladder():
    """The little ladder up the side of the barrel: two rails and four rungs, cedar, lit along their tops."""
    c = Cv(11, 34)
    for k, x in enumerate((1, 8)):
        for y in range(0, 34):
            c.px(x, y, CEDAR.hi if k == 0 else CEDAR.base); c.px(x + 1, y, CEDAR.lo)
    for y in (4, 11, 18, 25):
        c.rect(2, y, 7, y, CEDAR.hi); c.rect(2, y + 1, 7, y + 1, CEDAR.lo)
    snow_cap(c, 2, 7, lambda x: 4, 1, seed=7)
    return c


def red_bench(w):
    """A tea house bench: a low wooden platform on short legs, laid with red felt that hangs over its front edge, snow
    swept off it but lying at its ends. w wide, 14 tall."""
    c = Cv(w, 14)
    wood = Mat('#7a5232', hi='#9e7048', lo='#4e321c')
    felt = Mat('#c8323a', hi='#e65a5a', lo='#8a1e26')
    c.part(rows(0, 3, w - 1, 6), wood, hi='t', lo='b')
    c.part(rows(1, 2, w - 2, 8), felt, hi='t', lo='b')
    for x in range(2, w - 2):
        if hsh(x, 1, 60) % 5 == 0:
            c.px(x, 4, shade(felt.base, 0.12))                              # the nap of the felt
    c.rect(1, 9, w - 2, 9, shade(felt.lo, 0.2))
    for lx in (2, w - 4):
        c.rect(lx, 9, lx + 1, 13, wood.lo); c.px(lx, 9, wood.base)
    snow_cap(c, 0, 3, lambda x: 2, 1, seed=8)
    snow_cap(c, w - 4, w - 1, lambda x: 2, 1, seed=9)
    return c


def parasol():
    """A big red paper parasol (the tea house's), its canopy seen from above and a little in front: ribs radiating, the
    paper lit on the left, snow lying on its top, the bamboo pole down to the ground. 54 wide, 64 tall."""
    c = Cv(54, 64)
    cx, cy = 26.5, 14
    red = [rgb(x) for x in ('#7a1a20', '#9a2228', '#b82e32', '#d2443e', '#e86450')]
    for y, x0, x1 in ellipse(cx, cy, 26, 11):
        for x in range(x0, x1 + 1):
            dx, dy = (x - cx) / 26, (y - cy) / 11
            a = math.atan2(dy, dx)
            rib = abs(((a + math.pi) / (2 * math.pi) * 24) % 1 - 0.5) > 0.44
            v = -dx * 0.6 - dy * 0.5
            k = 4 if v > 0.5 else 3 if v > 0.1 else 2 if v > -0.3 else 1
            if dy > 0.55:
                k = max(0, k - 1)
            col = red[k]
            if rib:
                col = shade(col, 0.25)
            r = math.hypot(dx, dy)
            # snow on the canopy: lying thick across its top half
            if dy < 0.1 - 0.25 * abs(dx) + noise(x, y, 4, 61) * 0.18 and r < 0.92:
                col = snow(6) if v > 0.4 else snow(5) if v > -0.1 else snow(4)
                if rib and r > 0.3:
                    col = snow(4)
            c.px(x, y, col)
    for x in range(1, 53):                                                  # its edge, the paper's fringe
        y = int(cy + 11 * math.sqrt(max(0, 1 - ((x - cx) / 26) ** 2)))
        c.px(x, y, red[0]); c.px(x, y + 1, rgb('#4a1014') if x % 3 else red[1])
    c.rect(25, 1, 27, 3, rgb('#5a3a24')); c.px(25, 1, rgb('#8a6a44'))       # the cap
    for y in range(26, 64):                                                 # the pole
        c.px(26, y, rgb('#c8b070')); c.px(27, y, rgb('#8a7a44'))
        if y % 9 == 0:
            c.px(26, y, rgb('#7a6a3a')); c.px(27, y, rgb('#5a4a2a'))        # the bamboo's nodes
    return c


def brazier():
    """A cast-iron brazier on three short legs with the coals glowing in it, and the black iron kettle on its trivet,
    lid and handle, its spout to the right. Returns it and the spout's tip (the steam's)."""
    c = Cv(22, 26)
    iron = Mat('#3a3a40', hi='#6a6a74', lo='#1a1a20')
    c.part(rows(2, 16, 19, 21), iron, hi='tl', lo='rb')                     # the bowl
    for y, x0, x1 in ellipse(10.5, 16, 8.5, 2.2):
        for x in range(x0, x1 + 1):
            h = hsh(x, y, 70) % 6
            c.px(x, y, rgb('#ffb040') if h == 0 else rgb('#e05a1c') if h < 3 else rgb('#7a2010'))
    for lx in (3, 10, 17):
        c.rect(lx, 22, lx + 1, 25, iron.lo); c.px(lx, 22, iron.base)
    c.rect(2, 18, 19, 18, rgb('#5a2a18'))                                   # the glow on its rim
    # the kettle: a squat round pot, its lid and knob, a bail handle, a spout
    kettle = Mat('#2a2a30', hi='#5a5a66', lo='#121216')
    c.part(ellipse(10.5, 10.5, 6.5, 4.8), kettle, hi='tl', lo='rb')
    for x in range(5, 16, 2):
        c.px(x, 9, rgb('#3e3e48'))                                          # the bumps cast in its iron (arare)
        c.px(x + 1, 12, rgb('#3e3e48'))
    c.rect(8, 5, 13, 6, kettle.base); c.rect(8, 5, 13, 5, kettle.hi); c.px(10, 4, kettle.hi); c.px(11, 4, kettle.base)
    for k in range(9):                                                      # the handle, arching over
        a = math.pi * k / 8
        c.px(round(10.5 - 6 * math.cos(a)), round(7 - 5 * math.sin(a)), rgb('#4a4a54'))
    c.rect(17, 8, 18, 9, kettle.base); c.px(19, 7, kettle.base); c.px(20, 6, kettle.hi)
    return c, (20, 5)


def bath_baskets():
    """Woven bamboo baskets on a low shelf, for clothes: three in a row, a folded towel in two of them."""
    c = Cv(34, 16)
    shelf = Mat('#7a5232', hi='#9e7048', lo='#4e321c')
    c.part(rows(0, 10, 33, 12), shelf, hi='t', lo='b')
    for lx in (1, 31):
        c.rect(lx, 13, lx + 1, 15, shelf.lo)
    weave = Mat('#c8a86a', hi='#e6c88c', lo='#8a6a3a')
    for k, x0 in enumerate((1, 12, 23)):
        c.part(rows(x0, 3, x0 + 9, 9), weave, hi='t', lo='rb')
        for y in range(4, 10):
            for x in range(x0 + 1, x0 + 9):
                if (x + y) % 3 == 0:
                    c.px(x, y, shade(weave.base, 0.18))
        c.rect(x0, 3, x0 + 9, 3, weave.lo)
        if k != 1:
            col = Mat('#f4f2ea', hi='#ffffff', lo='#b8b6ae') if k == 0 else Mat('#3a5a9a', hi='#5a7aba', lo='#22386a')
            c.part(rows(x0 + 1, 0, x0 + 8, 3), col, hi='t', lo='b')
            c.rect(x0 + 1, 2, x0 + 8, 2, col.lo)
    return c


def towel_rail():
    """A bamboo rail on two posts with towels hung over it: white, indigo, and one striped."""
    c = Cv(30, 26)
    for x in (1, 27):
        c.rect(x, 2, x + 1, 25, rgb('#b8a060')); c.px(x + 1, 2, rgb('#8a7a44'))
    c.rect(0, 3, 29, 3, rgb('#d8c080')); c.rect(0, 4, 29, 4, rgb('#8a7a44'))
    for k, (x0, col, stripe) in enumerate(((3, '#f4f2ea', None), (11, '#2e4a86', '#f4f2ea'), (19, '#f4f2ea', '#c8323a'))):
        m = Mat(col, hi=tint(rgb(col), 0.3), lo=shade(rgb(col), 0.3))
        c.part(rows(x0, 3, x0 + 6, 16 + k % 2 * 2), m, hi='tl', lo='rb')
        if stripe:
            c.rect(x0 + 1, 12, x0 + 5, 12, rgb(stripe)); c.rect(x0 + 1, 14, x0 + 5, 14, rgb(stripe))
        c.rect(x0 + 3, 5, x0 + 3, 15, m.lo)                                 # the fold
    return c


def bell():
    """The bathhouse's little bronze bell, hung from a bracket on its cord, its rope dangling. 9 wide, 16 tall."""
    c = Cv(9, 16)
    bronze = Mat('#a8803a', hi='#e0b860', lo='#6a4a1c')
    c.rect(4, 0, 4, 2, rgb('#3a2a1a'))
    c.part([(3, 3, 5), (4, 2, 6)] + rows(1, 5, 7, 9) + [(10, 0, 8)], bronze, hi='tl', lo='rb')
    c.rect(2, 7, 6, 7, bronze.lo); c.px(2, 5, bronze.hi)
    c.px(4, 11, rgb('#5a3a1a'))
    for y in range(11, 16):                                                 # the rope
        c.px(4, y, rgb('#e8d8b0') if y % 2 else rgb('#b8a070'))
    c.px(3, 15, rgb('#c8323a')); c.px(5, 15, rgb('#c8323a'))
    return c


def orange_basket():
    """A shallow basket of oranges (for the monkeys) on a flat stone. 18 wide, 12 tall."""
    c = Cv(18, 12)
    weave = Mat('#c8a86a', hi='#e6c88c', lo='#8a6a3a')
    c.part(ellipse(8.5, 8, 8.5, 3.5), weave, hi='t', lo='b')
    for y in range(6, 12):
        for x in range(1, 17):
            if c.get(x, y) and (x + y) % 3 == 0:
                c.px(x, y, shade(weave.base, 0.2))
    orange = Mat('#f08a1e', hi='#ffc060', lo='#b85a10')
    for (ox, oy) in ((4, 5), (8, 4), (12, 5), (6, 2), (10, 2)):
        c.part(ellipse(ox, oy, 2.2, 2), orange, hi='tl', lo='rb')
        c.px(ox, oy - 2, rgb('#3a6a2a'))
    return c


def sign_board(w, h, words, ink='#3a2414'):
    """A wooden board on two posts, its face planed pale, lettered in the small hand; snow along its top. Returns it."""
    h = max(h, 6 * len(words) + 4)
    hf = max(h, 6 * len(words) + 5)                  # the face: a row of board under the last line (the posts a row shorter)
    c = Cv(w, h + 14)
    post = Mat('#5a3c28', hi='#7a5a3c', lo='#3a2418')
    for x in (3, w - 5):
        c.part(rows(x, h - 2, x + 1, h + 13), post, hi='l', lo='r')
    face = Mat('#c8a070', hi='#e0bc8c', lo='#8a6840')
    c.part(rows(0, 0, w - 1, hf - 1), face, hi='t', lo='rb')
    for y in range(2, hf - 1, 3):
        for x in range(1, w - 1):
            if hsh(x // 4, y, 90) % 3 == 0:
                c.px(x, y, shade(face.base, 0.08))
    y = 4
    for s in words:
        tiny(c, (w - tiny_w(s)) // 2, y, s, rgb(ink))
        y += 6
    snow_cap(c, 0, w - 1, lambda x: 0, 2, seed=w)
    return c


def thermometer(col='#c8323a'):
    """A thermometer on a little post by a pool: a white face, a glass tube with its red line, a brass cap."""
    c = Cv(5, 18)
    c.rect(2, 9, 2, 17, rgb('#5a3c28')); c.px(3, 9, rgb('#3a2418'))
    c.part(rows(0, 0, 4, 9), Mat('#eef0f0', hi='#ffffff', lo='#a8acb0'), hi='tl', lo='rb')
    c.rect(2, 2, 2, 7, rgb('#d8e8f0')); c.rect(2, 4, 2, 8, rgb(col)); c.px(2, 8, rgb(col))
    c.px(1, 3, rgb('#5a5a64')); c.px(1, 5, rgb('#5a5a64')); c.px(1, 7, rgb('#5a5a64'))
    c.px(2, 0, rgb('#c8a050'))
    return c


def bucket():
    """A wooden bath bucket (an oke) with its two copper hoops, and a ladle in it."""
    c = Cv(12, 11)
    wood = Mat('#c8a070', hi='#e6c08c', lo='#8a6a40')
    c.part(rows(1, 3, 10, 10), wood, hi='l', lo='rb')
    c.part(ellipse(5.5, 3, 5, 1.6), Mat('#7a5a3a', hi='#9a7a50', lo='#5a3a22'), hi='b', lo='t')
    for y in (5, 9):
        c.rect(1, y, 10, y, rgb('#b8743c')); c.px(2, y, rgb('#f2c08a'))
    c.rect(8, 0, 8, 3, rgb('#8a6a40')); c.rect(7, 0, 9, 0, rgb('#c8a070'))
    return c


# ── pictures for the page ──

SM_W, SM_H, SM_STAGES = 26, 34, 10


def snowman_sheet():
    """The snowman somebody started, in SM_STAGES cells side by side (SM_W x SM_H, its foot the middle of the bottom
    row): 0 a lump of rolled snow, 1 the big ball, 2 the middle, 3 the head, 4 coal eyes and a smile, 5 the carrot,
    6 stick arms, 7 coal buttons, 8 a red scarf, 9 a hat. Each cell is the snowman as far as it has got."""
    c = Cv(SM_W * SM_STAGES, SM_H)
    sn = Mat('#f4f8fc', hi='#ffffff', lo='#a8b8cc')
    coal, carrot, stick = rgb('#16141c'), rgb('#f08a2e'), rgb('#5a3a26')
    for s in range(SM_STAGES):
        o = s * SM_W
        cx = o + 12.5

        def ball(y, r, ry=None):
            ry = ry or r * 0.92
            pts = c.part(ellipse(cx, y, r, ry), sn, hi='t', lo='rb')
            for (x, yy) in pts:
                dx, dy = (x - cx) / r, (yy - y) / ry
                if dx * 0.6 + dy * 0.7 > 0.45 and c.get(x, yy) == sn.base:
                    c.px(x, yy, rgb('#d2dcea'))
                elif hsh(x, yy, 95) % 13 == 0:
                    c.px(x, yy, rgb('#e2eaf4'))
        if s == 0:
            ball(SM_H - 5, 6.5, 4.2)
            for x in range(o + 4, o + 21):
                c.px(x, SM_H - 1, rgb('#9aabc2'))
            continue
        ball(SM_H - 8, 8.5)
        if s >= 2:
            ball(SM_H - 20, 6.2)
        if s >= 3:
            ball(SM_H - 29, 4.6)
        hy = SM_H - 29
        if s >= 4:
            c.px(int(cx) - 2, hy - 1, coal); c.px(int(cx) + 2, hy - 1, coal)
            for dx in (-2, -1, 0, 1, 2):
                c.px(int(cx) + dx, hy + 2 + (0 if abs(dx) == 2 else 1), coal if dx % 2 == 0 else rgb('#3a3a44'))
        if s >= 5:
            c.rect(int(cx), hy, int(cx) + 3, hy, carrot); c.px(int(cx) + 4, hy, rgb('#c8641c')); c.px(int(cx), hy + 1, rgb('#c8641c'))
        if s >= 6:
            for k in range(6):
                c.px(int(cx) - 7 - k, SM_H - 21 - k // 2, stick); c.px(int(cx) + 7 + k, SM_H - 21 - k // 2, stick)
            c.px(int(cx) - 11, SM_H - 25, stick); c.px(int(cx) + 12, SM_H - 25, stick); c.px(int(cx) - 13, SM_H - 23, stick)
        if s >= 7:
            for y in (SM_H - 22, SM_H - 18, SM_H - 11, SM_H - 6):
                c.px(int(cx), y, coal)
        if s >= 8:
            scarf = Mat('#d83a3a', hi='#f06a5a', lo='#9a2026')
            c.part(rows(int(cx) - 5, hy + 4, int(cx) + 5, hy + 6), scarf, hi='t', lo='b')
            c.part(rows(int(cx) + 2, hy + 6, int(cx) + 4, hy + 12), scarf, hi='l', lo='rb')
            for x in range(int(cx) - 4, int(cx) + 5, 2):
                c.px(x, hy + 5, rgb('#f4f2ea'))
        if s >= 9:
            hat = Mat('#22232d', hi='#4a4c5a', lo='#101016')
            c.part(rows(int(cx) - 6, hy - 4, int(cx) + 6, hy - 3), hat, hi='t', lo='b')
            c.part(rows(int(cx) - 3, hy - 11, int(cx) + 3, hy - 5), hat, hi='tl', lo='rb')
            c.rect(int(cx) - 3, hy - 6, int(cx) + 3, hy - 6, rgb('#b9443c'))
            snow_cap(c, int(cx) - 3, int(cx) + 3, lambda x: hy - 11, 1, seed=11)
    return c


MK_W, MK_H, MK_FRAMES = 20, 17, 6


def monkey_sheet():
    """The snow monkeys, sat in the water to their shoulders: a row each for the big male, the female and the baby
    (smaller), and in each row six frames: 0 sat, eyes open; 1 blinking; 2 scratching (an arm up to its head); 3 arms
    up, catching; 4 eating (the orange at its mouth); 5 its head turned, looking round. Shaggy grey-brown fur frosted
    with snow on its crown, a bare red face, the water line across the bottom. MK_W x MK_H a cell."""
    c = Cv(MK_W * MK_FRAMES, MK_H * 3)
    furs = [('#8a7a6a', '#b8a894', '#5a4c40'), ('#9a8a78', '#c4b4a0', '#665848'), ('#a89a88', '#d2c4b0', '#746656')]
    face, face_lo, eye = rgb('#e0786a'), rgb('#b8504a'), rgb('#1a1218')
    for row in range(3):
        fur = Mat(*furs[row])
        small = row == 2
        for f in range(MK_FRAMES):
            ox, oy = f * MK_W, row * MK_H
            cx = ox + 9.5 + (1 if f == 5 else 0)
            hr = 4.4 if small else 5.6                                     # the head
            hy = oy + (9.5 if small else 7.0)
            by = oy + MK_H - 1                                              # the water line
            # the shoulders, under the head, to the water
            sw = 5.5 if small else 8
            for y in range(int(hy + hr * 0.4), by):
                half = sw * min(1, (y - hy) / (hr * 1.6) + 0.45)
                for x in range(int(cx - half), int(cx + half) + 1):
                    col = fur.hi if x < cx - half * 0.4 else fur.lo if x > cx + half * 0.5 else fur.base
                    if hsh(x, y, 97 + row) % 4 == 0:
                        col = shade(col, 0.12)
                    c.px(x, y, col)
            pts = c.part(ellipse(cx, hy, hr, hr * 0.95), fur, hi='tl', lo='rb')
            for (x, y) in pts:
                if hsh(x, y, 98 + row) % 3 == 0:
                    c.px(x, y, fur.hi if x < cx else fur.lo)              # shaggy
            # snow frosting the crown
            for x in range(int(cx - hr * 0.6), int(cx + hr * 0.5) + 1):
                c.px(x, int(hy - hr * 0.85), rgb('#f4f8fc'))
            c.px(int(cx - 1), int(hy - hr * 0.85) + 1, rgb('#dae4f0'))
            # the face: red, a heart shape, eyes and a nose
            fx = cx + (2 if f == 5 else 0)
            fy = hy + 0.8
            for y, x0, x1 in ellipse(fx, fy, hr * 0.55, hr * 0.6):
                for x in range(x0, x1 + 1):
                    c.px(x, y, face if x < fx + 1 else face_lo)
            if f == 1:
                c.rect(int(fx) - 2, int(fy) - 1, int(fx) - 1, int(fy) - 1, face_lo); c.rect(int(fx) + 1, int(fy) - 1, int(fx) + 2, int(fy) - 1, face_lo)
            else:
                c.px(int(fx) - 1, int(fy) - 1, eye); c.px(int(fx) + 1, int(fy) - 1, eye)
            c.px(int(fx), int(fy) + 1, face_lo)
            if f == 2:                                                      # an arm up, scratching the head
                for k in range(5):
                    c.px(int(cx + sw - 1 - k * 0.3), by - 2 - k, fur.base)
                c.rect(int(cx + hr - 1), int(hy - 2), int(cx + hr), int(hy - 1), fur.hi)
            if f == 3:                                                      # both arms up
                for sx in (-1, 1):
                    for k in range(6):
                        c.px(int(cx + sx * (sw - 1 + k * 0.2)), by - 3 - k, fur.base if sx < 0 else fur.lo)
                    c.px(int(cx + sx * (sw + 0.5)), by - 9, face)
            if f == 4:                                                      # the orange at its mouth
                c.part(ellipse(fx + 0.5, fy + 2.5, 1.8, 1.6), Mat('#f08a1e', hi='#ffc060', lo='#b85a10'), hi='tl', lo='rb')
                c.px(int(fx - 2), int(fy + 3), fur.base); c.px(int(fx + 3), int(fy + 3), fur.lo)
            # the water lapping across the bottom
            for x in range(ox, ox + MK_W):
                if c.get(x, by - 1):
                    c.px(x, by - 1, rgb('#9ad8d0') if (x + f) % 3 else rgb('#d4f2ea'))
                if c.get(x, by):
                    c.px(x, by, rgb('#62b8b6'))
    return c


def orange():
    """One orange, for the page to throw (5 by 5)."""
    c = Cv(5, 5)
    c.part(ellipse(2, 2.2, 2.2, 2.1), Mat('#f08a1e', hi='#ffc060', lo='#b85a10'), hi='tl', lo='rb')
    c.px(2, 0, rgb('#3a6a2a'))
    return c


def snow_shrub(w, h, seed=0, kind='ever'):
    """A shrub buried in snow: a rounded mound, lit on its left, blue in the shade on its right, with the shrub showing
    through low down: dark evergreen needles (kind 'ever'), or bare red-brown twigs poking out ('twig')."""
    c = Cv(w, h)
    cx, cy = (w - 1) / 2, h * 0.55
    green = [rgb(x) for x in ('#0e2a24', '#1c4c38', '#2f6e4c')]
    for y in range(h):
        for x in range(w):
            dx, dy = (x - cx) / (w / 2), (y - cy) / (h * 0.55)
            d = dx * dx + (dy * dy if dy > 0 else dy * dy * 0.8) + noise(x, y, 3, seed) * 0.18
            if d > 1:
                continue
            side = dx * 0.6 + dy * 0.7
            col = snow(6) if side < -0.45 else snow(5) if side < 0.05 else snow(4) if side < 0.5 else snow(3)
            if dy > 0.15 and kind == 'ever' and (hsh(x, y, seed + 3) % 3 == 0 or (dy > 0.5 and hsh(x, y, seed + 5) % 2)):
                col = green[hsh(x, y, seed + 4) % 3]
            if d > 0.86 and side > 0.4:
                col = snow(2)
            c.px(x, y, col)
    if kind == 'twig':
        for k in range(5):
            x = int(2 + hsh(k, 1, seed) % max(1, w - 4))
            y = int(h * 0.3 + hsh(k, 2, seed) % max(1, int(h * 0.4)))
            for j in range(3 + hsh(k, 3, seed) % 3):
                c.px(x + (j if k % 2 else -j) // 2, y - j, rgb('#7a3a2a') if j % 2 else rgb('#5a2a20'))
    return c


def woodpile():
    """Split firewood for the bath's boiler, stacked between two posts against the bathhouse: the cut ends pale with
    their rings, bark dark between them, a thick cap of snow over the top. 26 wide, 24 tall."""
    c = Cv(26, 24)
    post = Mat('#5a3c28', hi='#7a5a3c', lo='#3a2418')
    for x in (0, 23):
        c.part(rows(x, 3, x + 2, 23), post, hi='l', lo='r')
    end = Mat('#d9b98a', hi='#ecd3a8', lo='#a8885a')
    for r in range(4):
        for k in range(4 if r % 2 == 0 else 3):
            ox = 4 + k * 5 + (2 if r % 2 else 0)
            oy = 20 - r * 4
            c.rect(ox - 1, oy - 2, ox + 3, oy + 2, rgb('#3a2418'))
            c.part(ellipse(ox + 1, oy, 2.2, 2), end, hi='tl', lo='rb')
            c.px(ox + 1, oy, rgb('#a8885a'))
    snow_cap(c, 0, 25, lambda x: 4, 3, seed=31)
    return c


def oke_stack():
    """Wooden bath buckets stacked upside down in a little pyramid, three and one on top, snow on them."""
    c = Cv(30, 18)
    wood = Mat('#c8a070', hi='#e6c08c', lo='#8a6a40')
    for (ox, oy) in ((1, 9), (10, 9), (19, 9), (5, 1), (14, 1)):
        c.part(rows(ox, oy, ox + 8, oy + 7), wood, hi='tl', lo='rb')
        c.rect(ox, oy + 2, ox + 8, oy + 2, rgb('#b8743c')); c.rect(ox, oy + 5, ox + 8, oy + 5, rgb('#b8743c'))
        c.px(ox + 1, oy + 2, rgb('#f2c08a'))
        for x in range(ox + 1, ox + 8):
            c.px(x, oy, snow(6) if x < ox + 5 else snow(4))
    return c


def signpost(words):
    """A cedar signpost with arrow boards: each (word, 'l' or 'r'), the arrow's point to that side."""
    n = len(words)
    w = max(tiny_w(s) for s, _ in words) + 12
    c = Cv(w + 2, 10 + n * 8 + 14)
    post = Mat('#5a3c28', hi='#7a5a3c', lo='#3a2418')
    px_ = w // 2
    c.part(rows(px_, 2, px_ + 2, c.h - 1), post, hi='l', lo='r')
    face = Mat('#c8a070', hi='#e0bc8c', lo='#8a6840')
    for k, (word, side) in enumerate(words):
        y0 = 4 + k * 8
        x0, x1 = 1, w
        spans = []
        for y in range(y0, y0 + 7):
            m = 3 - abs(y - y0 - 3)
            if side == 'l':
                spans.append((y, x0 + 3 - m, x1))
            else:
                spans.append((y, x0, x1 - 3 + m))
        c.part(spans, face, hi='t', lo='rb')
        snow_cap(c, x0 + 2, x1 - 2, lambda x, y0=y0: y0 - 1, 1, seed=40 + k)
        tiny(c, (w - tiny_w(word)) // 2 + (1 if side == 'l' else -1), y0 + 1, word, rgb('#3a2414'))   # (after the snow, which hid its top)
    c.px(px_ + 1, 1, snow(6)); c.px(px_, 1, snow(5)); c.px(px_ + 2, 1, snow(4))
    return c


def shovel():
    """A snow shovel stuck upright in a bank: its wooden shaft and D-grip, the blade buried."""
    c = Cv(8, 26)
    c.rect(3, 0, 5, 0, rgb('#2a2a30')); c.rect(3, 1, 3, 3, rgb('#2a2a30')); c.rect(5, 1, 5, 3, rgb('#2a2a30'))
    c.rect(3, 3, 5, 3, rgb('#2a2a30'))
    for y in range(4, 19):
        c.px(4, y, rgb('#c8a070')); c.px(5, y, rgb('#8a6a40'))
    c.part(rows(0, 19, 7, 25), Mat('#2e62c8', hi='#5a8ae8', lo='#1a3a8a'), hi='tl', lo='rb')
    for x in range(0, 8):
        c.px(x, 23, snow(6 if x < 5 else 4)); c.px(x, 24, snow(5)); c.px(x, 25, snow(4))
    return c


def sled():
    """A wooden sled leant against a bank: slats on two red runners curling up at the front, a rope."""
    c = Cv(14, 22)
    run = Mat('#c8323a', hi='#e65a5a', lo='#8a1e26')
    for x in (1, 11):
        c.part(rows(x, 3, x + 1, 21), run, hi='l', lo='r')
        c.px(x, 2, run.hi); c.px(x + 1, 1, run.base)
    wood = Mat('#c8a070', hi='#e6c08c', lo='#8a6a40')
    for y in range(5, 20, 4):
        c.part(rows(2, y, 11, y + 2), wood, hi='t', lo='b')
    for k in range(6):
        c.px(4 + k, 3 + (k % 2), rgb('#e8d8b0'))
    snow_cap(c, 2, 11, lambda x: 5, 1, seed=44)
    return c
