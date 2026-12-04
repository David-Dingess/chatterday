"""The library's kit, for scripts/basement/library.py (a file starting with _ is not a fit-out: the basement script skips
it): the bookshelves and their books, and the sheets the page animates (the fire in the grate, the globe turning, the
rolling ladder, the leaded window's lights, the secret nook behind the shelving).

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here."""
import math

import numpy as np

mc = rgb = mix = shade = tint = Mat = Cv = rows = ellipse = hsh = noise = None
OAK = DARK_OAK = BRASS = IRON = LEATHER = None


def setup(m):
    global mc, rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise
    global OAK, DARK_OAK, BRASS, IRON, LEATHER
    mc = m
    rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise = m.rgb, m.mix, m.shade, m.tint, m.Mat, m.Cv, m.rows, m.ellipse, m.hsh, m.noise
    OAK = Mat('#6a4226', hi='#8e5e36', lo='#432814')
    DARK_OAK = Mat('#4a2c18', hi='#6c4426', lo='#2c180c')
    BRASS = Mat('#c9a13a', hi='#f4d886', lo='#7a5a12')
    IRON = Mat('#2e2c30', hi='#5a5860', lo='#141216')
    LEATHER = Mat('#6a1e1a', hi='#9a3a2a', lo='#3e0e0c')


def line(c, x0, y0, x1, y1, col):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(int(n) + 1):
        c.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), col)


# ══════════ books ══════════

SPINES = ['#7a1e1e', '#9a2c22', '#5a1626', '#1e3a2a', '#2c5a3a', '#1c2a4c', '#2c4a6c', '#5a3a1e', '#7a5228', '#a8844c',
          '#2a2220', '#4a2a4a', '#cbbb92', '#8a6a3a', '#3a4a26', '#6a2a1a', '#24363a', '#b8562a', '#e0d4b0', '#5e4a6e']
GOLD = '#e8c060'


def spine(c, x, w, top, bot, col, seed, lean=0):
    """One book standing on a shelf, seen end on: its spine lit down the left, rounded into shade on the right, the top
    of its pages catching the light; gold bands and a label on the better bound ones. lean > 0: leaning to the right,
    that many dots over at the top."""
    col = rgb(col)
    lo, hi = shade(col, 0.3), tint(col, 0.2)
    h = bot - top
    band = hsh(seed, 1, 71) % 3 == 0 and w >= 3
    label = hsh(seed, 2, 71) % 4 == 0 and w >= 3 and h >= 8
    dots = hsh(seed, 3, 71) % 3 == 0 and w >= 4 and h >= 7
    for y in range(top, bot + 1):
        k = 0 if lean == 0 else round(lean * (bot - y) / max(1, h))
        for i in range(w):
            xx = x + i + k
            cc = hi if i == 0 else lo if i == w - 1 else col
            if w >= 4 and i == w - 2:
                cc = mix(col, lo, 0.5)
            if y == top:
                cc = tint(cc, 0.18) if i < w - 1 else cc
            if band and (y == top + 1 or y == bot - 1):
                cc = rgb(GOLD) if 0 < i < w - 1 else shade(rgb(GOLD), 0.3)
            if label and top + 3 <= y <= top + 4 and 0 < i < w - 1:
                cc = shade(col, 0.45) if hsh(seed, 4, 71) % 2 else rgb('#d8c8a0')
            if dots and y == (top + bot) // 2 + 1 and i == w // 2:
                cc = rgb(GOLD)
            c.px(xx, y, cc)


def lying(c, x, w, y, col, seed):
    """A book lying flat on a stack: two dots thick, its spine to us, the page edges pale at one end."""
    col = rgb(col)
    for i in range(w):
        c.px(x + i, y, tint(col, 0.18) if i < w - 1 else col)
        c.px(x + i, y + 1, shade(col, 0.22))
    if hsh(seed, 5, 72) % 2:
        c.px(x + w - 1, y, rgb('#e8dcc0')); c.px(x + w - 1, y + 1, rgb('#c8b890'))
    if w > 6 and hsh(seed, 6, 72) % 3 == 0:
        c.px(x + w // 2, y, rgb(GOLD))


def fill_books(c, x0, x1, top, bot, seed, keep=()):
    """Fills one shelf, x0..x1 between `top` (the underside of the shelf over it) and `bot` (the shelf it stands on):
    spines of every colour and thickness, the odd gap, a book leaning into one, now and then a stack lying flat. Spans
    in `keep` are left empty (an ornament goes there)."""
    x = x0
    n = 0
    while x <= x1:
        for k0, k1 in keep:
            if k0 <= x <= k1:
                x = k1 + 1
                break
        if x > x1:
            break
        r = hsh(x, top, seed)
        n += 1
        room = bot - top
        if r % 23 == 0 and x1 - x > 12:                                  # a stack lying flat
            k = 2 + r % 3
            w0 = 8 + r % 4
            for j in range(k):
                ww = w0 - (hsh(j, x, seed) % 3)
                lying(c, x + (hsh(j, x, seed + 1) % 2), ww, bot - 1 - 2 * j, SPINES[hsh(j, x, seed + 2) % len(SPINES)], x * 7 + j)
            x += w0 + 2
            continue
        if r % 13 == 0:                                                  # a gap, the shelf's dark back showing
            g = 2 + r % 4
            if r % 2 and x + g + 4 <= x1:                                # and a book leaning into it
                w = 2 + r % 2
                h = room - 2 - r % 3
                spine(c, x, w, bot - h, bot, SPINES[(r >> 3) % len(SPINES)], x * 13 + top, lean=g + 1)
                x += g + w + 1
            else:
                x += g
            continue
        w = 2 + (r >> 2) % 4 if r % 5 else 2
        if r % 17 == 0:
            w = 5
        h = room - (r >> 5) % 5
        h = max(5, min(room, h))
        if x + w - 1 > x1:
            w = x1 - x + 1
            if w < 2:
                break
        spine(c, x, w, bot - h + 1, bot, SPINES[(r >> 7) % len(SPINES)], x * 31 + top + seed)
        x += w


# ══════════ ornaments on the shelves ══════════

def bust(c, cx, bot):
    """A small marble bust on a plinth: a stern head, a toga's folds over the shoulders."""
    m = Mat('#e4e0d6', hi='#ffffff', lo='#a8a296')
    c.part(rows(cx - 3, bot - 1, cx + 3, bot), Mat('#5a4a3a', hi='#7a6a5a', lo='#3a2e22'), hi='t', lo='rb')     # plinth
    c.part([(bot - 4, cx - 4, cx + 4), (bot - 3, cx - 5, cx + 5), (bot - 2, cx - 5, cx + 5)], m, hi='tl', lo='rb')   # shoulders
    c.part(rows(cx - 1, bot - 6, cx + 1, bot - 5), m, hi='l', lo='r')                                     # neck
    c.part(ellipse(cx, bot - 9, 2.6, 3.2), m, hi='tl', lo='rb')                                          # the head
    c.px(cx - 1, bot - 9, rgb('#8a8478')); c.px(cx + 1, bot - 9, rgb('#8a8478'))                          # eyes
    c.px(cx - 2, bot - 11, rgb('#c8c4b8')); c.px(cx, bot - 12, rgb('#c8c4b8'))                           # curls
    c.px(cx + 2, bot - 3, m.lo); c.px(cx - 2, bot - 3, m.hi)


def skull(c, cx, bot):
    bone = Mat('#e8dcc0', hi='#fff8e8', lo='#a89a78')
    c.part(ellipse(cx, bot - 4, 3.2, 3), bone, hi='tl', lo='rb')
    c.part(rows(cx - 2, bot - 1, cx + 2, bot), bone, hi='t', lo='rb')
    c.px(cx - 1, bot - 4, rgb('#2a1e14')); c.px(cx - 2, bot - 4, rgb('#2a1e14')); c.px(cx + 1, bot - 4, rgb('#2a1e14')); c.px(cx + 2, bot - 4, rgb('#3a2a1c'))
    c.px(cx, bot - 2, rgb('#4a3a28'))
    for x in (cx - 1, cx + 1):
        c.px(x, bot, rgb('#6a5a40'))


def ship_bottle(c, x0, bot):
    """A ship in a bottle, lying on its stand: the green glass with a glint, a little three-master inside."""
    glass = rgb('#5a8a6a')
    for x in range(x0, x0 + 14):
        for y in range(bot - 5, bot):
            cc = mix(glass, rgb('#1a2a20'), 0.35) if y in (bot - 5, bot - 1) else mix(glass, rgb('#0e1a14'), 0.55)
            if x >= x0 + 11:                                            # the neck
                if y in (bot - 5, bot - 1):
                    continue
                cc = mix(glass, rgb('#0e1a14'), 0.3)
            c.px(x, y, cc)
    c.px(x0 + 14, bot - 3, rgb('#8a5a32')); c.px(x0 + 14, bot - 4, rgb('#8a5a32'))                     # the cork
    for x in range(x0 + 2, x0 + 10):
        c.px(x, bot - 2, rgb('#6a3a1a'))                                                                # the hull
    for x in (x0 + 4, x0 + 6, x0 + 8):
        c.px(x, bot - 3, rgb('#f2ead8')); c.px(x, bot - 4, rgb('#e2dac8'))                               # sails
    c.px(x0 + 3, bot - 2, rgb('#2a4a6a'))
    for x in range(x0 + 1, x0 + 9):
        c.px(x, bot - 5, tint(glass, 0.35)) if x % 3 else None                                          # the glint along its top
    c.rect(x0 + 2, bot, x0 + 3, bot, rgb('#3a2414')); c.rect(x0 + 9, bot, x0 + 10, bot, rgb('#3a2414'))  # its stand


def hourglass(c, cx, bot):
    wood = DARK_OAK
    c.rect(cx - 3, bot, cx + 3, bot, wood.base); c.rect(cx - 3, bot - 8, cx + 3, bot - 8, wood.hi)
    c.px(cx - 3, bot - 7, wood.lo); c.px(cx + 3, bot - 7, wood.lo); c.rect(cx - 3, bot - 7, cx - 3, bot - 1, wood.lo); c.rect(cx + 3, bot - 7, cx + 3, bot - 1, wood.lo)
    sand = rgb('#e8c880')
    for y, half in ((bot - 7, 2), (bot - 6, 1), (bot - 5, 0), (bot - 4, 0), (bot - 3, 1), (bot - 2, 2), (bot - 1, 2)):
        for x in range(cx - half, cx + half + 1):
            c.px(x, y, sand if y >= bot - 2 or (y == bot - 7 and x == cx) else rgb('#c8dce0'))


def candlestick(c, cx, bot, tall=9):
    BR = BRASS
    c.part(rows(cx - 2, bot - 1, cx + 2, bot), BR, hi='t', lo='rb')
    c.rect(cx, bot - tall + 2, cx, bot - 2, BR.base); c.px(cx - 1, bot - tall + 2, BR.hi); c.px(cx + 1, bot - tall + 2, BR.lo)
    c.rect(cx, bot - tall - 3, cx, bot - tall + 1, rgb('#f2ead0')); c.px(cx, bot - tall - 4, rgb('#3a2a1a'))


def owl(c, cx, bot):
    """A little stuffed owl on a perch."""
    f = Mat('#8a6a46', hi='#b8946a', lo='#5a4028')
    c.part(ellipse(cx, bot - 5, 3.2, 4.4), f, hi='tl', lo='rb')
    c.px(cx - 1, bot - 7, rgb('#f2c040')); c.px(cx + 1, bot - 7, rgb('#f2c040'))
    c.px(cx, bot - 6, rgb('#3a2a1a'))
    c.px(cx - 2, bot - 9, f.lo); c.px(cx + 2, bot - 9, f.lo)
    for y in (bot - 4, bot - 2):
        c.px(cx, y, f.hi)
    c.rect(cx - 3, bot, cx + 3, bot, rgb('#3a2414'))


def small_globe(c, cx, bot):
    c.part(ellipse(cx, bot - 5, 3, 3), Mat('#5a8a7a', hi='#8ab8a0', lo='#2a4a40'), hi='tl', lo='rb')
    c.px(cx - 1, bot - 6, rgb('#d8c890')); c.px(cx, bot - 5, rgb('#d8c890')); c.px(cx + 1, bot - 4, rgb('#c8b878'))
    c.rect(cx, bot - 1, cx, bot - 1, BRASS.lo); c.rect(cx - 2, bot, cx + 2, bot, BRASS.base)


def vase(c, cx, bot):
    m = Mat('#3a5a8a', hi='#7aa0d0', lo='#1e2e4a')
    c.part([(bot - 8, cx - 1, cx + 1), (bot - 7, cx - 1, cx + 1), (bot - 6, cx - 2, cx + 2)] + rows(cx - 3, bot - 5, cx + 3, bot - 1) + [(bot, cx - 2, cx + 2)], m, hi='tl', lo='rb')
    c.px(cx - 1, bot - 3, rgb('#f2ead8')); c.px(cx + 1, bot - 4, rgb('#f2ead8'))


# ══════════ the sheets the page animates ══════════

# The fire in the grate: frames that cover the whole opening (soot, firebrick, the basket grate, logs, flames), so the
# page's frames stand in for the still one drawn in the picture. The opening's arch is cut by `inside(x, y)`.
FIRE_FRAMES = 6


def fire_frame(c, ox, oy, fw, fh, inside, f, still=False):
    """One frame of the fire, its top-left at (ox, oy) on canvas c; f the frame (0..5)."""
    brick = Mat('#7a3220', hi='#9a4a30', lo='#4a1a10')
    flame_cols = [rgb(x) for x in ('#b8281a', '#ee6a1c', '#ffae2c', '#ffe06a', '#fff6cc')]
    cx = fw // 2
    bed = fh - 7                                                      # the top of the grate's basket
    # soot and firebrick, lit from below by the fire, flickering a little frame to frame
    for y in range(fh):
        for x in range(fw):
            if not inside(x, y):
                continue
            # the back: herringbone firebrick, darkening up into soot
            u, v = (x + y) % 8, (x - y) % 8
            mortar = (u == 0 and (y // 4) % 2 == 0) or (v == 0 and (y // 4) % 2 == 1) or y % 4 == 0
            col = rgb('#2a120c') if mortar else (brick.base if hsh(x // 4, y // 4, 91) % 3 else brick.lo)
            up = y / fh
            col = mix(col, rgb('#0c0806'), max(0.0, 0.92 - up * 1.05))  # soot towards the top
            d = math.hypot((x - cx) / (fw * 0.55), (y - bed) / (fh * 0.7))
            glow = max(0.0, 1 - d) * (0.55 + 0.12 * math.sin(f * 1.9 + x * 0.2))
            col = mix(col, rgb('#ff8a3a'), glow * 0.55)
            if x < 3 or x > fw - 4:
                col = shade(col, 0.35)                                 # the cheeks of the opening, in shadow
            c.px(ox + x, oy + y, col)
    # flames: tongues rising off the logs, swaying from frame to frame
    depth = {}
    k = 1.0
    tongues = [(0, 15 + (f * 3) % 4, 5.6), (-7, 10 + (f * 5 + 2) % 4, 3.6), (7, 11 + (f * 7 + 1) % 4, 3.8),
               (-12, 6 + f % 3, 2.4), (12, 6 + (f + 1) % 3, 2.4), (-3, 18 + (f % 2) * 3, 2.4), (4, 16 + ((f + 1) % 2) * 3, 2.2)]
    if still:
        tongues = tongues[:5]
    for dx, tall, wide in tongues:
        tall = min(tall, bed - 2)
        for j in range(int(tall)):
            t = j / tall
            half = wide * (1 - t ** 1.3)
            sway = math.sin(j / 2.6 + f * 1.05 + dx) * (1.6 * t)
            for i in range(int(round(-half * 2)), int(round(half * 2)) + 1):
                x, y = cx + dx + sway + i / 2, bed + 1 - j
                inner = (1 - abs(i / 2) / max(0.6, half)) * (1 - t * 0.85)
                key = (int(round(x)), y)
                depth[key] = max(depth.get(key, 0), inner)
    for (x, y), v in depth.items():
        if 0 <= x < fw and 0 <= y < fh and inside(x, y):
            c.px(ox + x, oy + y, flame_cols[4] if v > 0.8 else flame_cols[3] if v > 0.6 else flame_cols[2] if v > 0.38 else flame_cols[1] if v > 0.16 else flame_cols[0])
    # two logs across the grate, charred, glowing where they burn
    for (lx0, lx1, ly) in ((cx - 13, cx + 9, bed + 1), (cx - 8, cx + 14, bed - 1)):
        for x in range(lx0, lx1 + 1):
            for y in (ly, ly + 1, ly + 2):
                if not (0 <= x < fw and inside(x, y)):
                    continue
                col = rgb('#3a2418') if y == ly else rgb('#24160e') if y == ly + 1 else rgb('#140c08')
                if hsh(x, y + f, 92) % 5 == 0:
                    col = rgb('#ff7a2a') if y > ly else rgb('#c84a1a')    # embers in the char
                c.px(ox + x, oy + y, col)
        c.px(ox + lx1, oy + ly, rgb('#c8a070')); c.px(ox + lx1, oy + ly + 1, rgb('#a87a50'))   # the cut end
    # the grate: an iron basket on short legs, the coals glowing through its bars
    for x in range(cx - 15, cx + 16):
        for y in range(bed + 3, bed + 6):
            if not inside(x, y):
                continue
            if y == bed + 3:
                col = IRON.hi if x % 3 else IRON.base
            elif x % 3 == 0:
                col = IRON.base
            else:
                col = rgb('#ffb040') if hsh(x, y + f, 93) % 3 else rgb('#e05a1a')
            c.px(ox + x, oy + y, col)
    for lx in (cx - 14, cx + 13):
        c.rect(ox + lx, oy + bed + 6, ox + lx + 1, oy + fh - 1, IRON.lo)
    # ash on the hearth floor of the opening
    for x in range(3, fw - 3):
        if inside(x, fh - 1):
            c.px(ox + x, oy + fh - 1, rgb('#5a4a40') if hsh(x, 0, 94) % 3 else rgb('#8a7a6a'))


# The globe: the ball turning (a frame for each step round), and its brass meridian, on a sheet the page steps through.
GW, GH, GFRAMES = 25, 25, 16


def globe_frame(c, ox, oy, f):
    """The globe at turn f of GFRAMES: an antique map (sea the colour of old green ink, land like parchment, faint lines
    of latitude and longitude), lit from the top left, in its brass meridian ring."""
    R = 9.5
    cx, cy = ox + 12, oy + 12
    sea, land = rgb('#4e7a6c'), rgb('#d8c48e')
    for y in range(oy, oy + GH):
        for x in range(ox, ox + GW):
            dx, dy = (x - cx + 0.5) / R, (y - cy + 0.5) / R
            r2 = dx * dx + dy * dy
            if r2 > 1:
                continue
            z = math.sqrt(1 - r2)
            # tilt the axis a little, then turn it
            lat = math.asin(max(-1, min(1, dy * 0.95 - z * 0.3 * dy)))
            lon = math.atan2(dx, z) + f * (2 * math.pi / GFRAMES)
            u = (lon / (2 * math.pi)) % 1
            n = noise(u * 64, lat * 18 + 40, 9, 95) + 0.5 * noise(u * 64 + 7, lat * 18 + 40, 4, 96) - 0.1 * abs(lat)
            if abs(lat) > 1.25:
                col = rgb('#f2ead8')                                  # the ice caps
            elif n > 0.18:
                col = land if n < 0.55 else mix(land, rgb('#8a9a5a'), 0.5)
                if 0.18 < n < 0.23:
                    col = shade(land, 0.3)                            # the coastline, inked
            else:
                col = sea if n < 0.05 else tint(sea, 0.12)
            if abs((lat * 180 / math.pi) % 30) < 2.2 or abs(((lon * 180 / math.pi) % 30)) < 2.0:
                col = mix(col, rgb('#2a3a30'), 0.25)                  # the graticule
            # the light: from the top left, a glint, the far side falling into shade
            light = 0.55 + 0.45 * (-dx * 0.55 - dy * 0.6 + z * 0.6)
            col = tint(col, min(0.35, (light - 0.85) * 0.9)) if light > 0.85 else shade(col, min(0.6, (0.85 - light) * 0.75))
            if (dx + 0.42) ** 2 + (dy + 0.45) ** 2 < 0.03:
                col = tint(col, 0.55)
            c.px(x, y, col)
    # the meridian ring: a brass half-circle round it, from the north pole over to the south
    for a in range(-100, 101):
        t = a / 100 * math.pi * 0.62
        rx, ry = cx + (R + 1.4) * math.sin(t + 0.25), cy - (R + 1.4) * math.cos(t + 0.25)
        x, y = int(round(rx)), int(round(ry))
        c.px(x, y, BRASS.hi if a < -20 else BRASS.base if a < 50 else BRASS.lo)
    c.px(cx + 2, oy + 1, BRASS.hi); c.px(cx - 1, oy + GH - 2, BRASS.lo)


def globe_sheet():
    c = Cv(GW * GFRAMES, GH)
    for f in range(GFRAMES):
        globe_frame(c, f * GW, 0, f)
    return c.a


# The rolling ladder: oak stiles and rungs, brass hooks over the rail at the top and brass wheels at its foot.
LW, LH = 18, 78


def ladder():
    c = Cv(LW, LH)
    oak = Mat('#7a4e2c', hi='#a8743e', lo='#4a2c16')
    for y in range(3, LH - 3):
        t = (y - 3) / (LH - 7)
        l = round(3 - 2 * t)                                          # the foot spread a little wider than the top
        r = round(LW - 4 + 2 * t)
        c.px(l, y, oak.hi); c.px(l + 1, y, oak.base); c.px(l + 2, y, oak.lo)
        c.px(r - 2, y, oak.hi); c.px(r - 1, y, oak.base); c.px(r, y, oak.lo)
        if (y - 6) % 8 == 0 and y < LH - 6:                            # a rung, its top worn pale
            for x in range(l + 3, r - 2):
                c.px(x, y, tint(oak.hi, 0.15)); c.px(x, y + 1, oak.base); c.px(x, y + 2, oak.lo)
    for hx in (2, LW - 4):                                            # the hooks over the rail
        c.rect(hx, 0, hx + 1, 3, BRASS.base); c.px(hx, 0, BRASS.hi); c.px(hx + 2, 1, BRASS.lo); c.px(hx + 2, 2, BRASS.lo)
    for wx in (0, LW - 3):                                            # the wheels
        c.part(rows(wx, LH - 3, wx + 2, LH - 1), BRASS, hi='tl', lo='rb')
    return mc.outline(np.pad(c.a, ((1, 1), (1, 1), (0, 0))))[1:-1, 1:-1]


# The chessmen small, for the board on the table: three dots by five, White's then Black's, p n b r q k.
MW, MH = 3, 5
MEN = {'p': ['...', '...', '.#.', '.#.', '###'], 'n': ['...', '##.', '.##', '.#.', '###'], 'b': ['...', '.#.', '#.#', '.#.', '###'],
       'r': ['...', '#.#', '###', '.#.', '###'], 'q': ['#.#', '.#.', '###', '.#.', '###'], 'k': ['.#.', '###', '.#.', '###', '###']}


def men_sheet():
    c = Cv(MW * 12, MH)
    for side in (0, 1):
        for j, k in enumerate('pnbrqk'):
            ox = (side * 6 + j) * MW
            for y, row in enumerate(MEN[k]):
                for x, ch in enumerate(row):
                    if ch != '#':
                        continue
                    if side == 0:
                        col = rgb('#fbf4e0') if x < 2 else rgb('#b8a684')
                        if y == MH - 1:
                            col = rgb('#c8b690')
                    else:
                        col = rgb('#6a4a30') if x == 0 else rgb('#24160c')
                        if y == MH - 1:
                            col = rgb('#140a04')
                    c.px(ox + x, y, col)
    return c.a


# The board close up, for the game's own view: sixteen dots a square (the size of the house's chessmen), maple and
# walnut with their grain, a walnut frame with a satinwood stringing and brass corners.
BSQ, BFR = 16, 8
BW = BSQ * 8 + BFR * 2


def big_board():
    c = Cv(BW, BW)
    wal = Mat('#4a2814', hi='#7a4a26', lo='#2a140a')
    c.part(rows(0, 0, BW - 1, BW - 1), wal, hi='tl', lo='rb')
    for y in range(1, BW - 1):
        for x in range(1, BW - 1):
            if hsh(x // 5, y, 140) % 4 == 0:
                c.px(x, y, shade(wal.base, 0.12))
    c.rect(BFR - 3, BFR - 3, BW - BFR + 2, BFR - 3, rgb('#e8d098')); c.rect(BFR - 3, BW - BFR + 2, BW - BFR + 2, BW - BFR + 2, rgb('#c8a868'))
    c.rect(BFR - 3, BFR - 3, BFR - 3, BW - BFR + 2, rgb('#e8d098')); c.rect(BW - BFR + 2, BFR - 3, BW - BFR + 2, BW - BFR + 2, rgb('#c8a868'))
    c.rect(BFR - 1, BFR - 1, BW - BFR, BW - BFR, rgb('#1e0e04'))
    for (cx, cy) in ((1, 1), (BW - 6, 1), (1, BW - 6), (BW - 6, BW - 6)):
        c.part(rows(cx, cy, cx + 4, cy + 4), BRASS, hi='tl', lo='rb')
        c.px(cx + 2, cy + 2, BRASS.lo)
    for r in range(8):
        for f in range(8):
            light = (r + f) % 2 == 0
            base = rgb('#e2c48c') if light else rgb('#7a4626')
            x0, y0 = BFR + f * BSQ, BFR + r * BSQ
            for y in range(BSQ):
                for x in range(BSQ):
                    col = base
                    # the grain runs across alternate squares, as an inlaid board's does
                    u, v = (x, y) if (r + f) % 2 == 0 else (y, x)
                    w = math.sin(u / 3.1 + (r * 8 + f) * 1.7) * 1.3 + v
                    if int(w) % 4 == 0:
                        col = shade(col, 0.07 if light else 0.12)
                    elif hsh(x + f * 16, y + r * 16, 141) % 9 == 0:
                        col = tint(col, 0.05)
                    if x == 0 or y == 0:
                        col = tint(col, 0.08)
                    elif x == BSQ - 1 or y == BSQ - 1:
                        col = shade(col, 0.08)
                    c.px(x0 + x, y0 + y, col)
    return c.a
