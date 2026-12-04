"""The beach's kit (scripts/basement/beach.py): the props on the sand and the sheets the page animates. A file starting with
_ is not a fit-out: the basement script skips it.

Each function returns a canvas of its own (mc.Cv), drawn in the house style: lit from the top left, a lit edge and a
shaded one on every part, the outline put on when it is placed. Seen from above and a little in front, like the house."""
import math

import numpy as np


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


def mat(col, k=0.3):
    b = rgb(col) if isinstance(col, str) else col
    return Mat(b, hi=tint(b, k), lo=shade(b, k + 0.05))


# ───────────────────────── driftwood ─────────────────────────

DRIFT = ('#5e5246', '#82766a', '#a49886', '#c4b8a4', '#e2d8c6')     # silvered by the sea: darkest first


def drift_log(w, h=9, seed=0, knots=2):
    """A driftwood log lying along the ground, seen from above and in front: a rounded, silvered trunk, its top lit
    pale, its grain running along it in fine dark lines, a knot or two, a split, the near side in shade, and each end
    worn round and pale. w x (h + 3)."""
    c = Cv(w, h + 3)
    d = [rgb(x) for x in DRIFT]
    # the grain: a few long dark lines running along it, each wandering a little up and down
    grains = [(0.3 + 0.55 * (hsh(g, 1, seed) % 100) / 100, (hsh(g, 2, seed) % 628) / 100, 9 + hsh(g, 3, seed) % 9) for g in range(4)]
    for x in range(w):
        # it is not quite straight: a slow wave in its top and bottom edges
        top = 1 + round(0.8 * math.sin(x / (5.5 + seed % 3) + seed))
        bot = h - 1 + round(0.6 * math.sin(x / 7.0 + seed * 1.7))
        end = min(x, w - 1 - x)
        if end < 2:
            top += 2 - end
            bot -= 2 - end
        for y in range(top, bot + 1):
            u = (y - top) / max(1, bot - top)
            k = 4 if u < 0.16 else 3 if u < 0.4 else 2 if u < 0.68 else 1 if u < 0.88 else 0
            if end < 2:
                k = 3 if u < 0.5 else 2                                   # the worn round end, paler
            elif end > 2 and any(abs(u - (gu + 0.08 * math.sin(x / gl + gp))) < 0.06 for gu, gp, gl in grains):
                k = max(0, k - 2)                                         # the grain, running along it
            c.px(x, y, d[k])
    for j in range(knots):
        kx = 5 + hsh(j, 1, seed) % max(1, w - 10)
        ky = 2 + hsh(j, 2, seed) % max(1, h - 4)
        c.px(kx, ky, d[0]); c.px(kx + 1, ky, d[1]); c.px(kx, ky - 1, d[3])
    sx = 4 + hsh(9, 3, seed) % max(1, w - 12)                             # a split along its top
    for i in range(6):
        c.px(sx + i, 2 + (i // 3), d[0])
    for x in range(1, w - 1):                                           # its shade on the sand under it
        c.px(x, h + 1, rgb('#9c8458'))
        if 2 < x < w - 3:
            c.px(x, h + 2, rgb('#b39a6a'))
    return c


def drift_upright(h, w=10, seed=0):
    """A driftwood log lying up the picture, end on to us: the length of it running back from its near end, rounded,
    lit down its left and shaded down its right, the grain in long lines; its near end a worn round face with its rings
    and a crack; its far end tapering. (w + 2) x (h + 2)."""
    c = Cv(w + 2, h + 2)
    d = [rgb(x) for x in DRIFT]
    grains = [(0.25 + 0.5 * (hsh(g, 1, seed) % 100) / 100, (hsh(g, 2, seed) % 628) / 100) for g in range(3)]
    for y in range(h - 4):
        taper = 1 if y < 3 else 0
        sway = round(0.6 * math.sin(y / 6.0 + seed))
        for x in range(taper, w - taper):
            u = x / (w - 1)
            k = 4 if u < 0.15 else 3 if u < 0.38 else 2 if u < 0.66 else 1 if u < 0.86 else 0
            if any(abs(u - (gu + 0.07 * math.sin(y / 5.0 + gp))) < 0.06 for gu, gp in grains) and 0.1 < u < 0.9:
                k = max(0, k - 2)
            if y == 0:
                k = min(4, k + 1)
            c.px(x + 1 + sway, y, d[k])
    # the near end: a round worn face, its rings, a crack across it
    cx, cy = w / 2 + 0.5, h - 4
    for (yy, x0, x1) in ellipse(cx, cy, w / 2, 3.2):
        for x in range(x0, x1 + 1):
            r = math.hypot((x - cx) / (w / 2), (yy - cy) / 3.2)
            col = d[4] if r > 0.85 else d[3] if (r * 3) % 1 < 0.5 else d[2]
            if x + yy < cx + cy - 3 and r > 0.7:
                col = d[4]
            c.px(x, yy, col)
    c.px(round(cx), round(cy), d[1]); c.px(round(cx) + 1, round(cy) + 1, d[0]); c.px(round(cx) + 2, round(cy) + 2, d[0])
    for x in range(1, w + 1):
        c.px(x, h + 1, rgb('#9c8458'))
    return c


# ───────────────────────── the sand's furniture ─────────────────────────

def canopy(c, cx, apex, rim, R, RY, cols, k=0.85):
    """An umbrella's canopy as it really stands: a shallow cone from the finial out and down to its rim, the ribs bowing
    it into a dome so its edge droops (seen from a little above and in front, so the near half is what shows). Sixteen
    panels round it in two colours, each bellied out between its ribs; lit from the upper left, shaded down the right and
    toward the rim; a scalloped valance hanging from the rim, deepest in the middle of each panel; the finial on top."""
    a = [rgb(cols[0]), rgb(cols[1])]
    H = rim - apex
    N, M = 420, 90
    for i in range(N):
        th = math.pi * i / (N - 1)
        pf = th / (math.pi / 8)
        panel, within = int(min(pf, 7.999)), pf % 1
        for j in range(1, M + 1):
            s = j / M
            x = cx + s * R * math.cos(th)
            y = rim + s * RY * math.sin(th) - H * (1 - s) ** k
            col = a[panel % 2]
            light = -0.16 * math.cos(th) + 0.1 * (1 - s) - 0.06 * s * math.sin(th) + 0.07 * (1 - abs(within - 0.5) * 2) - 0.03
            col = tint(col, light) if light > 0 else shade(col, -light)
            if abs(within - 0.5) > 0.44 and s > 0.08:
                col = shade(col, 0.2)                                      # a rib
            c.px(round(x), round(y), col)
    for i in range(N):                                                     # the valance
        th = math.pi * i / (N - 1)
        pf = th / (math.pi / 8)
        panel, within = int(min(pf, 7.999)), pf % 1
        x, y = round(cx + R * math.cos(th)), round(rim + RY * math.sin(th))
        col = shade(a[panel % 2], 0.12 + 0.12 * max(0, math.cos(th)))
        drop = 1 + round(2.2 * math.sin(math.pi * within))
        for d in range(1, drop + 1):
            c.px(x, y + d, col if d < drop else shade(col, 0.25))
    c.rect(round(cx) - 1, apex - 2, round(cx), apex, rgb('#f4f1e6')); c.px(round(cx), apex - 3, rgb('#ffffff'))   # the finial


def umbrella(cols=('#e8343a', '#f4efe2'), pole=46):
    """A beach umbrella stuck in the sand: its canopy a shallow domed cone (canopy()), the pole down to the sand with
    its foot screwed in, a tilt joint. Returns the canvas (its foot the middle of its bottom row) and where the canopy's
    rim is in the middle."""
    R, RY = 30, 8
    w, h = 2 * R + 4, pole + 23
    c = Cv(w, h)
    cx, apex, rim = w // 2, 4, 20
    pm = Mat('#d8d4cc', hi='#ffffff', lo='#8a867e')
    c.part(rows(cx - 1, rim, cx, h - 1), pm, hi='l', lo='r')
    c.rect(cx - 1, rim + 11, cx, rim + 13, rgb('#8a867e'))                    # (in the canopy's shade)
    c.rect(cx - 2, rim + 20, cx + 1, rim + 22, rgb('#5a5e68')); c.px(cx - 2, rim + 20, rgb('#9aa0a8'))   # the tilt joint
    c.rect(cx - 2, h - 4, cx + 1, h - 1, rgb('#8a867e'))                    # the screw foot
    canopy(c, cx, apex, rim, R, RY, cols)
    return c, (cx, rim)


def towel(cols, w=18, h=30, seed=0):
    """A beach towel laid flat on the sand: stripes across it, a fringe at each end, a ruck where somebody sat."""
    c = Cv(w, h)
    cl = [rgb(x) for x in cols]
    for y in range(h):
        for x in range(w):
            if y in (0, h - 1):
                if x % 2 == 0:
                    c.px(x, y, tint(cl[0], 0.3))                    # the fringe
                continue
            col = cl[((y - 1) // 4) % len(cl)]
            if x == 0:
                col = tint(col, 0.12)
            elif x == w - 1:
                col = shade(col, 0.15)
            if noise(x, y, 5, seed) > 0.5:
                col = shade(col, 0.1)                                # a ruck in it
            elif noise(x, y, 5, seed) < -0.55:
                col = tint(col, 0.08)
            c.px(x, y, col)
    return c


def beach_bag(col='#2f9ad8'):
    """A canvas tote slumped on the sand, a towel poking out, rope handles."""
    c = Cv(16, 14)
    m = mat(col)
    c.part(rows(1, 5, 14, 12) + [(4, 2, 13)], m, hi='tl', lo='rb')
    for x in range(2, 14, 3):
        c.rect(x, 6, x, 11, shade(m.base, 0.08))
    c.rect(1, 9, 14, 9, rgb('#f4efe2'))
    c.part(rows(4, 1, 9, 3), Mat('#f2d060', hi='#fff0a0', lo='#b89a3a'), hi='t', lo='b')   # the towel poking out
    for x in (3, 12):
        c.px(x, 1, rgb('#d8c8a0')); c.px(x, 2, rgb('#d8c8a0')); c.px(x + 1, 0, rgb('#d8c8a0'))
    return c


def flipflops(col='#e8506a'):
    c = Cv(10, 8)
    for ox in (0, 5):
        c.part(ellipse(ox + 2, 4, 2, 3.4), mat(col), hi='tl', lo='rb')
        c.px(ox + 2, 2, rgb('#f4f4ee')); c.px(ox + 1, 3, rgb('#f4f4ee')); c.px(ox + 3, 3, rgb('#f4f4ee'))
    return c


def beach_ball():
    c = Cv(10, 10)
    cols = ['#e8343a', '#f4efe2', '#2f62d8', '#f4efe2', '#f2c230', '#f4efe2']
    for (y, x0, x1) in ellipse(4.5, 4.5, 4.5, 4.5):
        for x in range(x0, x1 + 1):
            ang = math.atan2(y - 4.5, x - 4.5)
            col = rgb(cols[int((ang + math.pi) / (2 * math.pi) * 6) % 6])
            d = math.hypot(x - 3, y - 3)
            col = tint(col, 0.25) if d < 1.6 else shade(col, 0.15) if d > 4.6 else col
            c.px(x, y, col)
    c.px(4, 4, rgb('#ffffff'))
    return c


def bucket_spade(col='#f2c230'):
    """A child's bucket (seen from above and in front: its rim, the sand inside, the handle) and a spade stuck in the
    sand beside it."""
    c = Cv(18, 16)
    m = mat(col)
    c.part(rows(2, 6, 11, 14), m, hi='l', lo='rb')
    c.part(ellipse(6.5, 5, 5, 2), Mat('#c8a46a', hi='#e0c088', lo='#a8865a'), hi='t', lo='b')   # the sand in it
    c.rect(1, 5, 12, 5, m.hi); c.px(1, 6, m.lo); c.px(12, 6, m.lo)
    for x in range(2, 12):
        c.px(x, 2 + int(abs(x - 6.5) // 2.2), rgb('#9aa0a8'))               # the handle
    c.rect(3, 10, 10, 10, shade(m.base, 0.12))
    sp = Mat('#2f9ad8', hi='#6ac0f0', lo='#1a5a8a')
    c.part(rows(14, 0, 15, 9), sp, hi='l', lo='r')                          # the spade's shaft
    c.part(rows(13, 10, 16, 14) + [(15, 13, 16)], sp, hi='tl', lo='rb')      # its blade, in the sand
    c.rect(13, 0, 16, 0, sp.hi)
    return c


def cooler():
    """The beach cooler, on the sand: as the campsite's, but red and white with a can on its lid."""
    import importlib.util as _iu, os as _os
    s = _iu.spec_from_file_location('camp_art_b', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_camp_art.py'))
    camp = _iu.module_from_spec(s); s.loader.exec_module(camp); camp.setup(mc)
    c0 = camp.cooler('#d8282e', 24)
    c = Cv(c0.w, c0.h + 4)
    c.paste(c0, 0, 4)
    can = Mat('#2f9ad8', hi='#7ac8f0', lo='#1a4a8a')
    c.part(rows(17, 1, 20, 6), can, hi='l', lo='r')
    c.rect(17, 0, 20, 0, rgb('#d8dce2')); c.px(18, 0, rgb('#8a8e96'))
    return c


def lifeguard_chair():
    """The lifeguard's high chair, seen from behind (it faces the sea): four white legs splayed out to the sand, cross
    braces, the rungs climbing up the back between the near legs, the seat on its platform, and its backrest toward us
    with LIFEGUARD in red and a red cross; a rescue can hung on the near rail, a whistle on a cord. 40 x 66, its foot the
    middle of the bottom row. Returns it and where the sitter's feet go (from its top-left corner)."""
    c = Cv(40, 66)
    wood = Mat('#f2efe6', hi='#ffffff', lo='#b5ac98')
    shadow_wood = Mat('#d8d0c0', hi='#ece6da', lo='#9a927e')
    # the far legs (in shade, behind), splaying out to the sand
    for (x0, x1) in ((13, 8), (26, 31)):
        for y in range(22, 60):
            x = round(x0 + (x1 - x0) * (y - 22) / 38)
            c.rect(x, y, x + 1, y, shadow_wood.base); c.px(x + 1, y, shadow_wood.lo)
    # the platform: a slatted top seen from above, its front edge
    c.part(rows(8, 20, 31, 26), wood, hi='t', lo='b')
    for x in range(10, 31, 4):
        c.rect(x, 21, x, 25, wood.lo)
    c.part(rows(8, 27, 31, 29), Mat('#c8c0ae', hi='#e8e2d4', lo='#8a8270'), hi='t', lo='b')
    # the rails each side of the seat (arm rests) and the seat itself
    c.part(rows(9, 13, 11, 20), wood, hi='l', lo='r'); c.part(rows(28, 13, 30, 20), wood, hi='l', lo='r')
    c.part(rows(8, 12, 12, 13), wood, hi='t', lo='b'); c.part(rows(27, 12, 31, 13), wood, hi='t', lo='b')
    # the near legs, splaying to the sand, and the braces between them
    for (x0, x1) in ((9, 3), (30, 36)):
        for y in range(27, 64):
            x = round(x0 + (x1 - x0) * (y - 27) / 37)
            c.rect(x, y, x + 2, y, wood.base); c.px(x, y, wood.hi); c.px(x + 2, y, wood.lo)
    for k, y in enumerate(range(34, 62, 6)):                            # the rungs up the back
        xl = round(9 + (3 - 9) * (y - 27) / 37) + 2
        xr = round(30 + (36 - 30) * (y - 27) / 37)
        c.rect(xl + 1, y, xr - 1, y, wood.base); c.rect(xl + 1, y + 1, xr - 1, y + 1, wood.lo)
        c.rect(xl + 1, y - 1, xr - 1, y - 1, wood.hi)
    line(c, 6, 52, 33, 40, shadow_wood.lo)                              # a brace, crossing behind the rungs
    # the backrest, toward us: a white board with LIFEGUARD in red, a red cross, its top rounded
    c.part([(0, 12, 27), (1, 11, 28)] + rows(10, 2, 29, 12), wood, hi='tl', lo='rb')
    c.rect(11, 1, 28, 1, rgb('#ffffff'))
    red = rgb('#d8282e')
    c.rect(11, 3, 28, 4, red); c.rect(11, 5, 28, 5, shade(red, 0.3))      # a red band across it
    c.rect(18, 6, 21, 11, red); c.rect(16, 8, 23, 9, red)                # and a red cross under it
    c.px(18, 6, tint(red, 0.3)); c.px(16, 8, tint(red, 0.3))
    c.rect(10, 12, 29, 12, wood.lo)
    # the rescue can: a red torpedo float hung on the near rail, its strap
    can = Mat('#e8343a', hi='#ff7a6a', lo='#9a1414')
    c.part(rows(33, 18, 35, 31) + [(17, 34, 34), (32, 34, 34)], can, hi='l', lo='r')
    c.rect(33, 23, 35, 23, rgb('#f4efe2')); c.rect(33, 27, 35, 27, rgb('#f4efe2'))
    line(c, 31, 14, 34, 17, rgb('#2a2a30'))
    # the whistle on its cord, hung on the left rail
    line(c, 9, 14, 7, 19, rgb('#f2c230'))
    c.rect(6, 19, 7, 20, rgb('#c8ccd2')); c.px(6, 19, rgb('#ffffff'))
    # where the sandbags hold its feet
    for fx in (3, 36):
        c.part(rows(fx - 2, 62, fx + 3, 65), Mat('#c8a46a', hi='#e0c088', lo='#8a6a40'), hi='t', lo='b')
    return c, (20, 13)


def flag_pole(cols=('#e8343a', '#f2c230'), h=42):
    """A lifeguard's flag on a pole: red over yellow, lifting in the breeze."""
    c = Cv(16, h)
    pm = Mat('#c8ccd2', hi='#f4f6f8', lo='#6a6e76')
    c.part(rows(1, 1, 2, h - 1), pm, hi='l', lo='r')
    c.rect(0, 0, 3, 0, rgb('#f2c230'))
    for y in range(2, 11):
        for x in range(3, 15):
            wave = round(math.sin(x / 2.6) * 0.8)
            yy = y + wave
            col = rgb(cols[0]) if y < 6 else rgb(cols[1])                 # red over yellow
            if x == 14 or yy == 10:
                col = shade(col, 0.2)
            elif yy == 2:
                col = tint(col, 0.25)
            c.px(x, yy, col)
    c.rect(0, h - 2, 3, h - 1, rgb('#8a6a40'))
    return c


def rowing_boat():
    """A clinker-built rowing boat pulled up on the sand, seen from above and in front, its bow to the left: a sharp bow
    and a square transom, the white gunwale all round, inside the varnished planking running its length (darker down the
    keel), two thwarts across and the stern seat, a pair of oars laid in it; below the near gunwale its side, blue planks
    lapping down into shade. Its painter runs out to a stake. 70 x 34."""
    c = Cv(70, 34)
    hull = [rgb(x) for x in ('#14305a', '#1f4a80', '#2a62a0', '#4a82c0')]
    inside = [rgb(x) for x in ('#5a3a20', '#7a5230', '#9a6a40', '#b88a58', '#d0a874')]
    gun = Mat('#f2efe6', hi='#ffffff', lo='#b5ac98')
    L0, L1, cy = 6, 66, 12

    def hw(x):                                          # the half-beam (in the picture, squashed) at x
        u = (x - L0) / (L1 - L0)
        return 9.0 * math.sin(min(1.0, u / 0.62) * math.pi / 2) ** 0.75 if u < 0.62 else 9.0 - 1.6 * ((u - 0.62) / 0.38) ** 2
    # the near side under the gunwale: lapped planks, darker as they go round under, the sand's shade at its foot
    for x in range(L0, L1 + 1):
        u = (x - L0) / (L1 - L0)
        yb = round(cy + hw(x))
        depth = round(1 + 8 * min(1, u / 0.55))
        for k in range(depth):
            band = min(3, k * 4 // max(1, depth))
            col = hull[3 - band]
            if (k + 1) % 3 == 0:
                col = shade(col, 0.22)                          # the laps
            c.px(x, yb + 1 + k, col)
        c.px(x, yb + 1 + depth, rgb('#a8865a'))
    for y in range(cy - 7, cy + 18):                            # the transom, end on
        c.px(L1 + 1, y, hull[0]); c.px(L1 + 2, y, hull[1])
    # the top: the gunwale round the rim (thick, white), the inside below it
    for x in range(L0, L1 + 1):
        h = hw(x)
        ya, yb = round(cy - h), round(cy + h)
        for y in range(ya, yb + 1):
            if y <= ya + 1 or y >= yb - 1 or x <= L0 + 1 or x >= L1:
                c.px(x, y, gun.hi if y == ya else gun.lo if y >= yb else gun.base)
            else:
                v = (y - ya) / max(1, yb - ya)                  # across it: lit under the far side, dark down the keel
                k = 4 if v < 0.2 else 3 if v < 0.38 else 1 if 0.45 < v < 0.6 else 2 if v < 0.85 else 3
                if abs(v - 0.3) < 0.04 or abs(v - 0.72) < 0.04:
                    k = max(0, k - 1)                            # the planks, running its length
                c.px(x, y, inside[k])
    for tx in (28, 46):                                         # two thwarts across it
        h = hw(tx)
        c.part(rows(tx, round(cy - h) + 2, tx + 3, round(cy + h) - 2), Mat('#d8b07a', hi='#f0d0a0', lo='#8a6a40'), hi='tl', lo='r')
    c.part(rows(L1 - 7, cy - 6, L1 - 2, cy + 6), Mat('#d8b07a', hi='#f0d0a0', lo='#8a6a40'), hi='tl', lo='r')   # the stern seat
    # the oars, laid in it along its length, their blades toward the bow
    ow = Mat('#e0b880', hi='#f8dcac', lo='#9a7448')
    line(c, 18, cy - 1, 60, cy + 1, ow.base)                  # (one oar laid along it; the other is out on the sand)
    line(c, 18, cy - 2, 60, cy, ow.hi)
    c.part(rows(10, cy - 3, 18, cy), ow, hi='t', lo='b')
    c.rect(L0 + 3, cy - 1, L0 + 4, cy + 1, rgb('#3a3a40'))         # the ring at the bow
    # the painter, out to a stake in the sand
    line(c, L0 + 3, cy, 1, cy + 11, rgb('#d8c8a0'))
    c.rect(0, cy + 8, 1, cy + 13, rgb('#6a4a2a')); c.px(0, cy + 8, rgb('#9a7448'))
    return c


def stump(w=16, h=10, seed=0):
    """A sawn round of a driftwood trunk stood on end for a seat: its top face pale with rings and a crack, its sides
    silvered and lined with the grain, lit on the left. w x (h + 2)."""
    c = Cv(w, h + 2)
    d = [rgb(x) for x in ('#4a3424', '#6a4c34', '#8a6a4c', '#d4b488', '#e8d0a4')]   # bark-brown sides, a pale sawn top
    ry = w * 0.22
    for y in range(round(ry), h):
        for x in range(w):
            u = x / (w - 1)
            k = 3 if u < 0.2 else 2 if u < 0.55 else 1 if u < 0.85 else 0
            if (x + hsh(x, y // 3, seed) % 2) % 3 == 0 and 0.1 < u < 0.9:
                k = max(0, k - 1)
            c.px(x, y, d[k])
    for x in range(w):                                          # its foot, rounded into the sand
        yy = h - 1 + round(ry * math.sqrt(max(0, 1 - ((x - (w - 1) / 2) / (w / 2)) ** 2)) * 0.5)
        c.px(x, min(h + 1, yy), d[0])
    cx, cy = (w - 1) / 2, ry
    for (yy, x0, x1) in ellipse(cx, cy, w / 2 - 0.5, ry):
        for x in range(x0, x1 + 1):
            r = math.hypot((x - cx) / (w / 2), (yy - cy) / ry)
            col = d[4] if (r * 4) % 1 < 0.55 else d[3]
            if r > 0.85:
                col = d[2] if yy > cy else d[3]
            c.px(x, yy, col)
    c.px(round(cx), round(cy), d[1])
    line(c, round(cx), round(cy), round(cx) + 4, round(cy) - 1, d[1])  # a crack
    return c


def surfboard(col='#f2c230', stripe='#e8343a', h=44):
    """A surfboard stuck nose down... no: tail down in the sand, standing up, its deck toward us: a long rounded board, a
    stripe down it, the wax shining, its leash coiled at its foot."""
    c = Cv(14, h)
    m = Mat(col, hi=tint(rgb(col), 0.35), lo=shade(rgb(col), 0.3))
    pts = []
    for y in range(h - 4):
        u = y / (h - 5)
        hw = 5.5 * math.sin(min(1, u * 1.6 + 0.12) * math.pi / 2) if u < 0.6 else 5.5 - (u - 0.6) * 4
        pts.append((y, round(6.5 - hw), round(6.5 + hw)))
    c.part(pts, m, hi='l', lo='r')
    for y in range(3, h - 5):
        c.px(6, y, rgb(stripe)); c.px(7, y, shade(rgb(stripe), 0.2))
    for y in range(10, h - 12, 3):
        c.px(3 + (y // 3) % 2, y, tint(rgb(col), 0.55))            # the wax
    c.rect(4, h - 4, 9, h - 4, rgb('#c8a46a'))                       # where it goes into the sand
    c.part(ellipse(6.5, h - 2, 6, 1.6), Mat('#d8b880', hi='#e8cc98', lo='#a8865a'), hi='t', lo='b')
    line(c, 9, h - 6, 12, h - 2, rgb('#1c1c22'))                     # its leash
    return c


def board_rack():
    """A rack of surfboards for hire, seen from the front: a wooden A-frame, three boards stood in it, a little sign."""
    c = Cv(50, 52)
    wood = Mat('#a37747', hi='#c79a66', lo='#6f4d2c')
    for (x, col, st) in ((6, '#f4efe2', '#2f9ad8'), (18, '#2f9ad8', '#f4efe2'), (30, '#e8506a', '#f2c230')):
        b = surfboard(col, st, 46)
        c.paste(b, x, 0)
    c.part(rows(1, 30, 48, 33), wood, hi='t', lo='b')                 # the rail the boards lean on
    for lx in (2, 45):
        c.part(rows(lx, 18, lx + 2, 51), wood, hi='l', lo='r')
    c.part(rows(1, 41, 48, 51), Mat('#f4efe2', hi='#ffffff', lo='#b5ac98'), hi='tl', lo='rb')   # the sign along its foot (a dot clear of its edge all round)
    tw = mc.sign_width('RENTALS')
    mc.sign(c, 1 + (48 - tw) // 2, 43, 'RENTALS', 1, rgb('#2f62d8'))
    return c


def pit_ring(c, cx, cy):
    """The bonfire pit dug in the sand: a hollow, its rim of sea-worn stones, ash and charcoal in the bottom."""
    for (y, x0, x1) in ellipse(cx, cy, 17, 9):
        for x in range(x0, x1 + 1):
            d = ((x - cx) / 17) ** 2 + ((y - cy) / 9) ** 2
            col = rgb('#8a7a62') if d > 0.75 else rgb('#5a5048') if d > 0.45 else rgb('#3a3430')
            if d < 0.5 and hsh(x, y, 77) % 4 == 0:
                col = rgb('#6a6058')                                    # ash
            if d < 0.4 and hsh(x, y, 78) % 7 == 0:
                col = rgb('#1c1a1a')                                    # charcoal
            if cy - y > 0 and d > 0.5:
                col = shade(col, 0.15)                                  # the far side of the hollow, in shade
            c.px(x, y, col)
    for k in range(16):
        a = k / 16 * 2 * math.pi
        sx, sy = cx + 18 * math.cos(a), cy + 10 * math.sin(a)
        r = 2.3 + (hsh(k, 1, 80) % 3) * 0.5
        st = tones(('#8a8278', '#a49a8c', '#7a8088', '#968a7a')[hsh(k, 2, 80) % 4], 0.14)
        for (y, x0, x1) in ellipse(sx, sy, r, r * 0.75):
            for x in range(x0, x1 + 1):
                dx, dy = x - sx, y - sy
                k2 = 4 if dx + dy < -r * 0.8 else 3 if dx + dy < 0 else 2 if dx + dy < r * 0.7 else 1
                c.px(x, y, st[k2])


# ───────────────────────── volleyball ─────────────────────────

def vb_post(h=34):
    """A volleyball post: a steel pole, its pad, a guy rope pegged out."""
    c = Cv(6, h)
    pm = Mat('#c8ccd2', hi='#f4f6f8', lo='#6a6e76')
    c.part(rows(2, 0, 3, h - 1), pm, hi='l', lo='r')
    c.part(rows(1, h - 16, 4, h - 4), Mat('#2f62d8', hi='#6a96f6', lo='#1b3c94'), hi='l', lo='r')   # its pad
    c.rect(1, 0, 4, 0, pm.hi)
    return c


# ───────────────────────── signs ─────────────────────────

def drift_sign(w=44, h=40):
    """A board of driftwood lashed to two driftwood sticks driven into the sand, for the sandcastle's records (the page
    writes on it): weathered planks, nail heads, rope at the lashings, a shell nailed in its corner. Returns it and the
    box to write in (from its top-left)."""
    c = Cv(w, h)
    d = [rgb(x) for x in DRIFT]
    for sx in (7, w - 10):                                      # the sticks, down into the sand
        for y in range(2, h):
            c.rect(sx, y, sx + 2, y, d[2]); c.px(sx, y, d[3]); c.px(sx + 2, y, d[1])
        c.rect(sx - 1, h - 2, sx + 3, h - 1, rgb('#c8a46a'))
    for y in range(0, 21):
        for x in range(1, w - 1):
            plank = y // 7
            col = d[4] if (y % 7) == 0 else d[3] if (y % 7) < 5 else d[2]
            if (x * 3 + hsh(x // 4, plank, 31) % 4) % 11 == 0 and y % 7 not in (0, 6):
                col = d[2]                                      # the grain
            if (y % 7) == 6:
                col = d[1]
            if x in (1, w - 2):
                col = shade(col, 0.12)
            c.px(x, y, col)
    for sx in (7, w - 10):                                      # rope lashings
        for y in (3, 4, 17, 18):
            c.rect(sx - 1, y, sx + 3, y, rgb('#d8c8a0') if y % 2 else rgb('#b0a070'))
    c.part(ellipse(w - 6, 15, 3, 2.4), Mat('#f4d8c8', hi='#fff0e8', lo='#c89a88'), hi='tl', lo='rb')   # a shell nailed on
    return c, (3, 1, w - 6, 19)


def notice_board():
    """The beach's notice board at the top of the boardwalk: two posts, a little pitched roof, a cork face with
    BEACH painted across its top and papers pinned to it (the page puts the records on it when clicked)."""
    c = Cv(48, 50)
    wood = Mat('#8a5a3a', hi='#b07a52', lo='#5a3a24')
    for px_ in (5, 40):
        c.part(rows(px_, 14, px_ + 2, 49), wood, hi='l', lo='r')
    roof = Mat('#3a6a8a', hi='#6a9aba', lo='#22405a')
    c.part([(0, 8, 39), (1, 5, 42), (2, 3, 44), (3, 1, 46), (4, 0, 47), (5, 0, 47)], roof, hi='t', lo='b')
    for x in range(2, 46, 4):
        c.px(x, 2 + (1 if x < 8 or x > 40 else 0), roof.lo)
    c.part(rows(3, 7, 44, 34), wood, hi='tl', lo='rb')
    cork = [rgb(x) for x in ('#b8885a', '#c8986a', '#d4a878')]
    for y in range(9, 33):
        for x in range(5, 43):
            c.px(x, y, cork[hsh(x, y, 41) % 3])
    mc.sign(c, 12, 10, 'BEACH', 1, rgb('#2a2a30'))
    for (px_, py_, pw, ph, col) in ((7, 18, 12, 13, '#f4efe2'), (21, 17, 10, 8, '#f2e08a'), (33, 18, 8, 12, '#c8e8f4'), (22, 27, 9, 5, '#f4efe2')):
        c.part(rows(px_, py_, px_ + pw - 1, py_ + ph - 1), Mat(col, hi=tint(rgb(col), 0.3), lo=shade(rgb(col), 0.2)), hi='tl', lo='rb')
        for yy in range(py_ + 2, py_ + ph - 1, 2):
            c.rect(px_ + 1, yy, px_ + pw - 3 - (yy % 3), yy, rgb('#8a8a92'))
        c.px(px_ + pw // 2, py_, rgb('#d8282e'))                        # its pin
    return c


def pier_lamp(h=34):
    """A lamp on a post, for the pier and the promenade: a dark green post, a lantern on top with its glass lit."""
    c = Cv(9, h)
    pm = Mat('#2a4a3a', hi='#4a7a5a', lo='#14261c')
    c.part(rows(3, 9, 5, h - 1), pm, hi='l', lo='r')
    c.part(rows(2, h - 3, 6, h - 1), pm, hi='t', lo='b')
    c.part([(0, 3, 5), (1, 2, 6)], pm, hi='t', lo='b')
    c.part(rows(2, 2, 6, 7), Mat('#fff0b0', hi='#ffffff', lo='#e8c060'), hi='tl', lo='rb')
    c.rect(4, 2, 4, 7, pm.lo)
    c.rect(1, 8, 7, 8, pm.base)
    return c


def life_ring():
    c = Cv(12, 12)
    for (y, x0, x1) in ellipse(5.5, 5.5, 5.5, 5.5):
        for x in range(x0, x1 + 1):
            d = math.hypot(x - 5.5, y - 5.5)
            if d < 2.6:
                continue
            ang = math.atan2(y - 5.5, x - 5.5)
            col = rgb('#e8343a') if int((ang + math.pi) / (math.pi / 2)) % 2 else rgb('#f4efe2')
            col = tint(col, 0.2) if x + y < 8 else shade(col, 0.15) if x + y > 14 else col
            c.px(x, y, col)
    return c


def marram(seed=0, tall=12, dark=0.0):
    """A tuft of marram grass: stiff blades fanning up and bending in the wind off the sea, pale green to straw."""
    c = Cv(14, tall + 2)
    greens = [rgb(x) for x in ('#5a7a3a', '#7a9a4a', '#9ab45a', '#c8c27a', '#dcd290')]
    n = 6 + hsh(seed, 1, 50) % 4
    for b in range(n):
        x0 = 7 + (b - n / 2) * 0.9
        lean = (b - n / 2) * 0.55 + 0.9
        ln = tall - (hsh(b, seed, 51) % 4)
        for j in range(ln):
            t = j / ln
            x = x0 + lean * t * (1 + t) * 2.2
            col = greens[min(4, int(t * 3.2) + (hsh(b, 3, seed) % 2))]
            if dark:
                col = shade(col, dark)
            c.px(round(x), tall + 1 - j, col)
            if j < ln * 0.4:
                c.px(round(x) + 1, tall + 1 - j, shade(col, 0.15))
    return c


def bench_back(w=26):
    """A slatted wooden bench seen from behind (its sitters face away, out to sea): the seat behind, the back toward us
    in three slats, iron ends."""
    c = Cv(w, 20)
    wd = Mat('#a37747', hi='#c79a66', lo='#6f4d2c')
    iron = Mat('#2a2e36', hi='#4a5060', lo='#14161c')
    c.part(rows(1, 0, w - 2, 4), Mat('#c79a66', hi='#e0b888', lo='#a37747'), hi='t', lo='b')   # the seat, beyond the back
    for k, y in enumerate((5, 9, 13)):
        c.part(rows(1, y, w - 2, y + 2), wd, hi='t', lo='b')
    for lx in (1, w - 4):
        c.part(rows(lx, 4, lx + 2, 19), iron, hi='l', lo='r')
    return c


# ───────────────────────── the sheets the page animates ─────────────────────────

CW, CH, CN = 64, 58, 16                       # one cell of castle.png, and how many stages
STAGES = ('nothing yet', 'a mound of sand', 'a big heap', 'a packed base', 'low walls', 'battlements', 'two towers',
          'four towers', 'a keep', 'a keep with windows', 'flags flying', 'a moat dug round it', 'a moat full of water',
          'shells all over it', 'a gate and banners', 'a grand castle with a spire')


def castle_sheet():
    """The sandcastle at each of its stages, in a row (cell n is stage n; cell 0 is the bare plot, a few scoops dug).
    Seen from above and in front: packed damp sand, every face lit from the top left (its top pale, its left lit, its
    right and front in shade), the bucket's ribs ringing each tower, crenellations, windows poked with a finger, flags on
    sticks, a moat of wet sand and then of water, shells pressed in, a driftwood bridge and seaweed banners. The foot of
    the castle is the middle of the bottom row, a little up."""
    sheet = Cv(CW * CN, CH)
    S = [rgb(x) for x in ('#8a6a42', '#a8865a', '#c4a06c', '#d8b880', '#e8cc98', '#f2dcae')]

    def blk(c, x0, x1, top, front_y, bottom):
        """A block of packed sand: its top face from `top` to `front_y` (lit), its front face down to `bottom`."""
        for y in range(top, bottom + 1):
            for x in range(x0, x1 + 1):
                if y < front_y:
                    k = 5 if y == top else 4
                    if (x - x0) % 7 in (0, 1) and y > top and hsh(x // 7, y, 3) % 3:
                        k = 3                                            # the spade's pats across the top
                    elif hsh(x, y, 4) % 11 == 0:
                        k = 5
                    if x == x1:
                        k = 3
                    elif x == x0:
                        k = 5
                else:
                    u = (x - x0) / max(1, x1 - x0)
                    k = 3 if x == x0 else 1 if x == x1 else (3 if u < 0.15 else 2)
                    if y == front_y:
                        k = 4                                            # the lip of the top, catching the light
                    elif y == bottom:
                        k = 1
                    elif (x * 5 + hsh(x, 0, 6) % 3) % 9 == 0:
                        k = max(1, k - 1)                                # streaks where it was smoothed down
                    elif hsh(x, y, 5) % 9 == 0:
                        k = max(0, k - 2)                                # pocks, a shell grit
                    elif hsh(x, y, 7) % 23 == 0:
                        k = 5
                c.px(x, y, S[k])
        for (dx, dy) in ((3, 2), (x1 - x0 - 5, 3)):                      # a finger-drawn mark on its front
            if front_y + dy < bottom:
                c.px(x0 + dx, front_y + dy, S[0]); c.px(x0 + dx + 1, front_y + dy + 1, S[0])

    def tower(c, cx, base, h, r=4, cren=True):
        """A bucket-shaped tower: wider at the foot, its ribs in rings, crenellated round its top."""
        top = base - h
        for y in range(top, base + 1):
            rr = r + (y - top) * 0.12
            for x in range(round(cx - rr), round(cx + rr) + 1):
                u = (x - (cx - rr)) / (2 * rr)
                k = 4 if u < 0.22 else 3 if u < 0.5 else 2 if u < 0.8 else 1
                if (y - top) % 4 == 3:
                    k = max(0, k - 1)                                   # the bucket's ribs
                c.px(x, y, S[k])
        for (y, x0, x1) in ellipse(cx, top, r, 1.6):
            for x in range(x0, x1 + 1):
                c.px(x, y, S[5] if x < cx else S[4])
        if cren:
            for x in range(round(cx - r), round(cx + r) + 1, 2):
                c.px(x, top - 2, S[4]); c.px(x, top - 1, S[3])

    def flag(c, x, y, col):
        line(c, x, y, x, y - 9, rgb('#6a4a2a'))
        for yy in range(3):
            for xx in range(1, 6 - yy):
                c.px(x + xx, y - 9 + yy + (1 if xx > 3 else 0), rgb(col) if yy < 2 else shade(rgb(col), 0.25))

    for n in range(CN):
        c = Cv(CW, CH)
        cx, fy = CW // 2, CH - 4                                        # its middle and its foot
        if n >= 11:                                                     # the moat: a ring dug round it
            for (y, x0, x1) in ellipse(cx, fy - 6, 29, 8):
                for x in range(x0, x1 + 1):
                    d = ((x - cx) / 29) ** 2 + ((y - fy + 6) / 8) ** 2
                    if d < 0.6:
                        continue
                    if n >= 12:
                        col = rgb('#3a8a9a') if d < 0.8 else rgb('#5ab0b8') if d < 0.92 else rgb('#8a6a42')
                        if (x + y) % 5 == 0 and d < 0.88:
                            col = rgb('#9ad8d8')                        # light on the water
                    else:
                        col = S[0] if d < 0.85 else S[1]
                    c.px(x, y, col)
        if n == 0:
            for (sx, sy) in ((cx - 8, fy - 2), (cx + 6, fy - 4)):        # a couple of scoops dug
                for (y, x0, x1) in ellipse(sx, sy, 3, 1.4):
                    for x in range(x0, x1 + 1):
                        c.px(x, y, S[1] if y > sy - 1 else S[0])
        elif n <= 2:                                                    # a mound, then a bigger heap
            rx, ry, h = (10, 4, 6) if n == 1 else (15, 6, 10)
            for (y, x0, x1) in ellipse(cx, fy - h // 2, rx, h // 2 + ry // 2):
                for x in range(x0, x1 + 1):
                    u = (x - x0) / max(1, x1 - x0)
                    v = (y - (fy - h)) / max(1, h)
                    k = 5 if v < 0.15 and u < 0.6 else 4 if u < 0.35 else 3 if u < 0.6 else 2 if u < 0.85 else 1
                    if hsh(x, y, n) % 9 == 0:
                        k = max(1, k - 1)
                    c.px(x, y, S[k])
            if n == 2:
                for (bx, by) in ((cx - 7, fy - 8), (cx + 5, fy - 9)):    # bucket-shaped lumps on it
                    tower(c, bx, by, 4, 3, cren=False)
        else:
            blk(c, cx - 20, cx + 20, fy - 14, fy - 6, fy)               # the packed base
            if n >= 4:                                                  # the curtain walls round the back and sides
                wh = 6 if n == 4 else 8
                blk(c, cx - 19, cx + 19, fy - 14 - wh, fy - 14 - wh + 3, fy - 13)
                blk(c, cx - 19, cx - 15, fy - 14 - wh, fy - 14 - wh + 2, fy - 6)
                blk(c, cx + 15, cx + 19, fy - 14 - wh, fy - 14 - wh + 2, fy - 6)
                if n >= 5:                                              # battlements
                    for x in range(cx - 19, cx + 20, 3):
                        c.rect(x, fy - 14 - wh - 2, x + 1, fy - 14 - wh - 1, S[4])
                        c.px(x + 1, fy - 14 - wh - 1, S[3])
            if n >= 8:                                                  # the keep, in the middle
                kh = 14 if n == 8 else 18
                blk(c, cx - 8, cx + 8, fy - 12 - kh, fy - 12 - kh + 4, fy - 9)
                for x in range(cx - 8, cx + 9, 3):
                    c.rect(x, fy - 12 - kh - 2, x + 1, fy - 12 - kh - 1, S[4])
                if n >= 9:                                              # windows poked with a finger
                    for wx in (cx - 4, cx + 3):
                        c.rect(wx, fy - 22, wx + 1, fy - 20, S[0])
                    c.rect(cx - 1, fy - 26, cx, fy - 24, S[0])
                if n >= 15:                                             # the grand spire on it
                    for y in range(fy - 12 - kh - 14, fy - 12 - kh - 1):
                        hw = (y - (fy - 12 - kh - 14)) * 0.3
                        for x in range(round(cx - hw), round(cx + hw) + 1):
                            c.px(x, y, S[4] if x < cx else S[2])
                    flag(c, cx, fy - 12 - kh - 14, '#e8343a')
            if n >= 6:                                                  # towers: two at the front corners, then four
                towers = [(cx - 18, fy - 6, 16), (cx + 18, fy - 6, 16)]
                if n >= 7:
                    towers = [(cx - 16, fy - 14, 18), (cx + 16, fy - 14, 18)] + towers
                for (tx, tb, th) in towers:
                    tower(c, tx, tb, th, 4)
                if n >= 10:                                             # flags on them
                    cols = ('#2f62d8', '#f2c230', '#e8343a', '#3f8a3c')
                    for k, (tx, tb, th) in enumerate(towers):
                        flag(c, tx, tb - th - 2, cols[k % 4])
            if n >= 12:                                                 # a driftwood bridge over the moat to the gate
                d = [rgb(x) for x in DRIFT]
                for y in range(fy - 1, fy + 3):
                    for x in range(cx - 4, cx + 5):
                        c.px(x, y, d[3] if y == fy - 1 else d[2] if (x - cx) % 3 else d[1])
            if n >= 14:                                                 # the gate arch, and seaweed banners
                for y in range(fy - 6, fy):
                    for x in range(cx - 3, cx + 4):
                        if (x - cx) ** 2 / 9 + ((y - fy) / 6) ** 2 <= 1.1:
                            c.px(x, y, rgb('#4a3420'))
                for bx in (cx - 12, cx + 11):
                    for y in range(fy - 13, fy - 6):
                        c.px(bx, y, rgb('#2a5a2a') if y % 2 else rgb('#4a7a3a'))
                        c.px(bx + 1, y + 1, rgb('#3a6a30'))
            if n >= 13:                                                 # shells pressed into it
                for k, (sx, sy) in enumerate(((cx - 14, fy - 4), (cx - 7, fy - 3), (cx + 6, fy - 4), (cx + 13, fy - 3),
                                              (cx - 17, fy - 18), (cx + 17, fy - 18), (cx, fy - 15), (cx - 10, fy - 17), (cx + 10, fy - 17))):
                    col = ('#f4e0d8', '#f8f0e4', '#e8b8a8', '#d8d0e8')[k % 4]
                    c.px(sx, sy, rgb(col)); c.px(sx + 1, sy, shade(rgb(col), 0.2)); c.px(sx, sy - 1, tint(rgb(col), 0.3))
        c.a = mc.outline(np.pad(c.a, ((1, 1), (1, 1), (0, 0))))[1:-1, 1:-1]
        sheet.paste(c, n * CW, 0)
    return sheet


FW, FH = 34, 44                               # one cell of fire.png


def fire_sheet():
    """The bonfire's flames: rows big, middling and small, four frames each, then a row of embers. As the campsite's
    fire (scripts/basement/outside.py fire_sheet), a little taller and with the blue-green flicker driftwood's salt
    gives it at its foot."""
    c = Cv(FW * 4, FH * 4)
    cols = [rgb(x) for x in ('#d83a1c', '#f2701e', '#ffb22e', '#ffe46a', '#fff6c8')]
    salt = rgb('#6ad8c8')
    for row, k in enumerate((1.5, 1.05, 0.62)):
        for f in range(4):
            ox, oy = f * FW + FW // 2, row * FH
            tongues = ((0, (24 + (f * 3) % 5) * k, 6.2 * min(1.25, k)), (-4 * k, (14 + (f * 5 + 2) % 6) * k, 3.8 * min(1.2, k)),
                       (4 * k, (15 + (f * 7 + 1) % 6) * k, 4.0 * min(1.2, k)))
            if k > 1:
                tongues += ((-8, 10 + f % 3 * 2, 2.6), (8, 9 + (f + 1) % 3 * 2, 2.6))
            depth = {}
            for dx, tall, wide in tongues:
                tall = min(tall, FH - 3)
                for j in range(int(tall)):
                    t = j / tall
                    half = wide * (1 - t ** 1.4)
                    sway = math.sin(j / 3.2 + f * 1.7 + dx) * (1.6 * t)
                    for i in range(int(round(-half * 2)), int(round(half * 2)) + 1):
                        x, y = dx + sway + i / 2, FH - 3 - j
                        inner = (1 - abs(i / 2) / max(0.6, half)) * (1 - t * 0.85)
                        key = (int(round(x)), y)
                        depth[key] = max(depth.get(key, 0), inner)
            for (x, y), v in depth.items():
                if 0 <= y < FH and abs(x) < FW // 2:
                    col = cols[4] if v > 0.82 else cols[3] if v > 0.62 else cols[2] if v > 0.4 else cols[1] if v > 0.18 else cols[0]
                    if y > FH - 7 and v < 0.3 and (x + f) % 3 == 0:
                        col = salt                                       # the salt's flicker at its foot
                    c.px(ox + x, oy + y, col)
            for s in range(2 + row % 2):                                # sparks
                c.px(ox - 6 + (f * 3 + s * 5) % 13, oy + 1 + int((f * 5 + s * 3) % 9 * (1 + (2 - row) * 0.6)), cols[2 + s % 2])
            for i in range(-int(7 * k), int(7 * k) + 1):                # the glowing bed
                c.px(ox + i, oy + FH - 2, cols[1] if (i + f) % 3 else cols[3])
                if abs(i) < 6 * k:
                    c.px(ox + i, oy + FH - 1, cols[0])
    for f in range(4):                                                  # embers
        ox, oy = f * FW + FW // 2, 3 * FH
        for i in range(-9, 10):
            for j in range(3):
                if abs(i) > 9 - j * 2:
                    continue
                h = hsh(i + 20, j, f + 400) % 10
                col = rgb('#2a2220') if h < 4 else rgb('#7a1e10') if h < 6 else rgb('#d8461c') if h < 8 else rgb('#ff9a3a')
                c.px(ox + i, oy + FH - 1 - j, col)
    return c


PW, PH = 40, 22                               # one cell of wood.png: the wood in the pit


def wood_sheet():
    """The driftwood in the pit: cell 0 cold (two charred ends in the ash), cell 1 laid ready (a tepee of silvered
    sticks), cell 2 burning down (blackened, glowing cracks)."""
    c = Cv(PW * 3, PH)
    d = [rgb(x) for x in DRIFT]
    ch = [rgb(x) for x in ('#1d1a18', '#2a2622', '#3a3632')]

    def stick(ox, x0, y0, x1, y1, pal, glow=False):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for s in range(n + 1):
            t = s / n
            x, y = round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t)
            for w in range(3):
                col = pal[min(len(pal) - 1, w)]
                if glow and w == 1 and hsh(s, x0, 9) % 4 == 0:
                    col = rgb('#ff8a2a')
                c.px(ox + x + (w if abs(x1 - x0) < abs(y1 - y0) else 0), y + (0 if abs(x1 - x0) < abs(y1 - y0) else w), col)
    stick(0, 10, 15, 18, 13, [ch[2], ch[1], ch[0]]); stick(0, 24, 16, 31, 14, [ch[2], ch[1], ch[0]])
    for (x0, y0, x1, y1) in ((8, 19, 19, 3), (32, 19, 21, 3), (14, 20, 21, 2), (27, 20, 19, 3), (20, 20, 20, 2)):
        stick(PW, x0, y0, x1, y1, [d[4], d[2], d[0]])
    for (x0, y0, x1, y1) in ((6, 16, 33, 12), (8, 11, 32, 17), (12, 18, 28, 9), (5, 13, 24, 17)):
        stick(PW * 2, x0, y0, x1, y1, [ch[2], ch[1], ch[0]], glow=True)
    c.a = mc.outline(np.pad(c.a, ((1, 1), (1, 1), (0, 0))))[1:-1, 1:-1]
    return c


BALL, BALL_N = 9, 4                           # one cell of ball.png (the volleyball, turning)


def ball_sheet():
    c = Cv(BALL * BALL_N, BALL)
    cols = (rgb('#f4f1e6'), rgb('#f2c230'), rgb('#2f62d8'))
    for f in range(BALL_N):
        for (y, x0, x1) in ellipse(4, 4, 4, 4):
            for x in range(x0, x1 + 1):
                ang = math.atan2(y - 4, x - 4) + f * math.pi / 6
                band = int((ang + math.pi) / (2 * math.pi / 3)) % 3
                col = cols[band]
                d = math.hypot(x - 3, y - 3)
                col = tint(col, 0.3) if d < 1.5 else shade(col, 0.22) if d > 4.4 else col
                c.px(f * BALL + x, y, col)
    return c


GULL_W, GULL_H, GULL_N = 18, 10, 4            # one cell of gull.png (wings up, level, down, level)


def gull_sheet():
    """A herring gull flying to the left, seen from above: white body, grey wings with black tips, a yellow bill; four
    frames of its wingbeat."""
    c = Cv(GULL_W * GULL_N, GULL_H)
    white, grey, dark, black = rgb('#f8f8f4'), rgb('#b8c0c8'), rgb('#8a929a'), rgb('#1c1c22')
    for f, lift in enumerate((-3, 0, 2, 0)):
        ox = f * GULL_W
        for x in range(5, 13):                                         # the body
            c.px(ox + x, 5, white); c.px(ox + x, 6, shade(white, 0.12))
        c.px(ox + 4, 5, white); c.px(ox + 3, 5, rgb('#f2c230')); c.px(ox + 13, 5, grey); c.px(ox + 14, 6, grey)
        for side in (-1, 1):                                           # the wings
            for i in range(8):
                y = 5 + side * (1 + i * 0.45) + (lift * (i / 7) if side < 0 else -lift * (i / 7) * 0.4)
                x = 8 + (1 if side > 0 else 0) + i * 0.15
                col = grey if i < 5 else dark if i < 7 else black
                c.px(ox + round(x), round(y), col)
                c.px(ox + round(x) + 1, round(y), shade(col, 0.1))
                if i < 4:
                    c.px(ox + round(x) - 1, round(y), tint(col, 0.2))
    return c
