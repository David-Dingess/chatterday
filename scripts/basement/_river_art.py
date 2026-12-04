"""The lazy river's kit (scripts/basement/river.py): the ground, the water, and the props round it, and the sheets the page
animates. A file starting with _ is not a fit-out: the basement script skips it.

Each prop returns a canvas of its own (mc.Cv), drawn in the house style: lit from the top left, a lit edge and a shaded
one on every part, the outline put on when it is placed. Seen from above and a little in front, like the house."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

_s = _iu.spec_from_file_location('motel_art', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_motel_art.py'))
mo = _iu.module_from_spec(_s)
_s.loader.exec_module(mo)                       # (the motel's small lettering, lounger and umbrella: read, never changed)


def setup(m):
    global mc, rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise
    mc = m
    mo.setup(m)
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


def px(a, x, y, col):
    if 0 <= x < a.shape[1] and 0 <= y < a.shape[0]:
        a[y, x, :3] = col


def getp(a, x, y):
    return tuple(int(v) for v in a[y, x, :3])


# ═════════════════════════ the ground ═════════════════════════

def deck(x, y):
    """Cool-deck: the pale, salmon-sand spatter finish round a water park's pools, trowelled into little lumps that
    catch the light, cut into big squares with saw joints."""
    c = rgb('#e6cfb4')
    n = noise(x, y, 3, 60)
    c = rgb('#eed9c0') if n > 0.3 else rgb('#e2caae') if n > -0.25 else rgb('#d8bea2')
    lump = noise(x, y, 19, 61)
    c = tint(c, 0.05 * lump) if lump > 0 else shade(c, -0.07 * lump)
    h = hsh(x, y, 62) % 19
    if h == 0:
        c = rgb('#f8e8d4')
    elif h == 1:
        c = shade(c, 0.1)
    elif h == 2 and hsh(x, y, 63) % 2:
        c = rgb('#c8aa8c')
    jx, jy = (x - 4) % 40, (y - 2) % 34
    if jx == 0 or jy == 0:
        c = shade(c, 0.22)
    elif jx == 1 or jy == 1:
        c = tint(c, 0.12)
    return c


def mulch(x, y):
    """A planting bed: dark bark mulch, chips of it lit here and there."""
    c = rgb('#4a3424')
    h = hsh(x, y, 70) % 11
    if h == 0:
        c = rgb('#7a5638')
    elif h == 1:
        c = rgb('#3a281c')
    elif h == 2:
        c = rgb('#5e4430')
    elif h == 3 and hsh(x // 2, y, 71) % 2:
        c = rgb('#8a6444')
    return c


def sand(x, y):
    """Soft pale sand, dimpled with footprints, a shell or a pebble now and then."""
    c = rgb('#f0dcb0')
    n = noise(x, y, 6, 80) * 0.6 + noise(x, y, 2, 81) * 0.4
    c = tint(c, 0.12 * n) if n > 0 else shade(c, -0.12 * n)
    h = hsh(x, y, 82) % 29
    if h == 0:
        c = rgb('#d8bc88')
    elif h == 1:
        c = rgb('#fff4d8')
    elif h == 2:
        c = shade(c, 0.1)
    return c


def lawn(x, y):
    """A patch of lush lawn: blades in five greens, lit on their tips."""
    G = [rgb(v) for v in ('#2e6a2e', '#3a7e36', '#4a923e', '#5ca64a', '#78bc5a')]
    n = noise(x, y, 9, 90)
    k = 2 + (1 if n > 0.25 else -1 if n < -0.3 else 0)
    h = hsh(x, y, 91) % 7
    if h == 0:
        k = min(4, k + 1)
    elif h == 1:
        k = max(0, k - 1)
    if hsh(x, y // 2, 92) % 5 == 0 and y % 2 == 0:
        k = max(0, k - 2)                                                # (the shade under a blade)
    return G[k]


def draw_ground(mc, L, ctx, R):
    """The deck everywhere, then the planting beds, the island's lawn and sand, the beach's sand."""
    a = mc.base.a
    LAT = R['LAT']
    for y in range(0, R['WALK'][0]):
        for x in range(mc.W):
            a[y, x, :3] = deck(x, y)
    # the planting beds: along the top behind the river, down the two sides, and on the island round its edges
    for y in range(0, R['WALK'][0]):
        for x in range(mc.W):
            l = LAT[y, x]
            bed = False
            if y < 30 + 6 * math.sin(x / 23.0) + 3 * noise(x, y, 11, 93):
                bed = True                                              # the jungle along the top
            if bed:
                a[y, x, :3] = mulch(x, y)
    # the island's lawn in its middle
    for y in range(0, R['WALK'][0]):
        for x in range(mc.W):
            l = LAT[y, x]
            if -8 < l < -1.55 - 0.2 * (1 + noise(x, y, 9, 95)):
                a[y, x, :3] = lawn(x, y)


# ═════════════════════════ the water ═════════════════════════

WT = ('#0c4a74', '#14628c', '#1c7aa4', '#2a94ba', '#40aec8', '#66c8d8', '#a8e6ee', '#ffffff')


def draw_water(mc, L, ctx, R):
    """The channel: its painted blue bed seen through clear water (deepest down the middle), light netted across the
    floor, a sheen; the far wall's inner face under the water, the tiled band at the waterline above it; the coping of
    cream bullnose stones round both edges, lit where it faces the light."""
    a = mc.base.a
    LAT, SM, WATER = R['LAT'], R['SMAP'], R['WATER']
    W, H = mc.W, mc.H
    C = [rgb(v) for v in WT]
    tile = [rgb(v) for v in ('#2a5ac8', '#4a8ae8', '#f0f4f8', '#1a3a9a')]
    tile2 = [rgb(v) for v in ('#1a46a8', '#3a72c8', '#c8d8f0', '#14307a')]
    for y in range(H):
        for x in range(W):
            l = LAT[y, x]
            if abs(l) > 1.0:
                continue
            d = 1 - abs(l)
            k = 1 if d > 0.62 else 2 if d > 0.34 else 3 if d > 0.14 else 4
            col = C[k]
            c1 = abs(noise(x, y * 1.5, 7, 64) + noise(x, y * 1.5, 4, 65) * 0.5)
            if c1 < 0.06:
                col = mix(col, C[6], 0.5)
            elif c1 < 0.12:
                col = mix(col, C[5], 0.3)
            band = math.sin(x / 6.0 + noise(x, y, 6, 67) * 2.5 + y * 0.9)
            if band > 0.86 and d > 0.2:
                col = mix(col, C[6], 0.22)
            if hsh(x // 2, y, 68) % 271 == 0 and d > 0.15:
                col = C[7]
            a[y, x, :3] = col
    # the far wall's face (what we see of the bank across from us, under the water), and the tile band along its top
    for x in range(W):
        for y in range(1, H):
            if not WATER[y, x] or WATER[y - 1, x]:
                continue
            for k in range(7):
                yy = y + k
                if yy >= H or not WATER[yy, x]:
                    break
                if k < 2:
                    col = (tile if k == 0 else tile2)[(x // 2 + k) % 4]
                elif k < 5:
                    col = mix(rgb('#2a86a8'), rgb('#12506e'), (k - 2) / 3)
                else:
                    col = shade(getp(a, x, yy), 0.18 if k == 5 else 0.08)
                a[yy, x, :3] = col
    # the near edge: the coping's lip throws a thin shadow on the water under it
    for x in range(W):
        for y in range(H - 1):
            if WATER[y, x] and not WATER[y + 1, x]:
                a[y, x, :3] = shade(getp(a, x, y), 0.25)
                if y > 0 and WATER[y - 1, x]:
                    a[y - 1, x, :3] = shade(getp(a, x, y - 1), 0.1)
    # the coping: cream stones round both edges, a joint every so often along the loop
    for y in range(H):
        for x in range(W):
            l = LAT[y, x]
            if not (1.0 < abs(l) <= 1.0 + 4.5 / 17):
                continue
            blk = int(SM[y, x] / 7)
            col = rgb('#f2e6d2') if blk % 2 else rgb('#eadcc6')
            if int(SM[y, x]) % 7 == 0:
                col = rgb('#b8a88e')
            if hsh(x, y, 69) % 13 == 0:
                col = shade(col, 0.06)
            below = y + 1 < H and WATER[y + 1, x]
            above = y > 0 and WATER[y - 1, x]
            if below:
                col = rgb('#a8987e')                                    # the far coping's edge, in shade over the water
            if above:
                col = rgb('#fffaf0')                                    # the near coping's lit nosing
            a[y, x, :3] = col
    # the near coping's face: a row of shade under its nosing, where it meets the deck
    for y in range(1, H - 1):
        for x in range(W):
            l = LAT[y, x]
            if abs(l) > 1.0 + 4.5 / 17 and 1.0 < abs(LAT[y - 1, x]) <= 1.0 + 4.5 / 17:
                if abs(LAT[y - 1, x]) > abs(LAT[min(H - 1, y + 1), x]) or True:
                    a[y, x, :3] = shade(getp(a, x, y), 0.18)


# ═════════════════════════ the road ═════════════════════════

def asphalt(x, y):
    tar = [rgb(v) for v in ('#2c2c32', '#36363c', '#404046', '#4a4a50', '#5a5a60')]
    h = hsh(x, y, 41) % 100
    k = 2 if h < 55 else 1 if h < 75 else 3 if h < 92 else 0 if h < 96 else 4
    c = tar[k]
    if abs(noise(x, y, 23, 43)) < 0.018:
        c = shade(c, 0.35)
    return c


def draw_road(mc, L, ctx, R):
    """The pavement (pale slabs), the kerb, the road with its centre line and the bus stop's box."""
    a = mc.base.a
    WALK, KERB, ROAD = R['WALK'], R['KERB'], R['ROAD']
    for y in range(WALK[0], mc.H):
        for x in range(mc.W):
            if y <= WALK[1]:
                n = noise(x, y, 12, 50)
                col = rgb('#d8d2c6') if n > 0.2 else rgb('#ccc6ba') if n > -0.3 else rgb('#c0baae')
                h = hsh(x, y, 51) % 31
                if h == 0:
                    col = rgb('#aaa294')
                elif h == 1:
                    col = rgb('#ebe6dc')
                if x % 30 == 0 or y == WALK[0]:
                    col = shade(col, 0.22)
                elif x % 30 == 1 or y == WALK[0] + 1:
                    col = tint(col, 0.1)
                if y >= WALK[1] - 1:
                    col = shade(col, 0.12)
            elif y <= KERB[1]:
                kk = y - KERB[0]
                col = rgb(('#ece6da', '#a8a296', '#6a665e')[kk])
                if x % 44 == 0 and kk > 0:
                    col = shade(col, 0.2)
            else:
                col = asphalt(x, y)
                if y < ROAD[0] + 2:
                    col = shade(col, 0.25)
                if ROAD[0] + 14 <= y <= ROAD[0] + 15 and x % 30 < 16:
                    col = mix(col, rgb('#f0f0e8'), 0.7)
            a[y, x, :3] = col
    yel = rgb('#e8c43a')
    fx = R['EXIT']['foot']['x']
    sx0, sx1 = max(1, fx - 38), fx + 132
    for x in range(sx0, sx1 + 1):
        for y in (ROAD[0] + 4, ROAD[0] + 5):
            if hsh(x, y, 52) % 4:
                a[y, x, :3] = mix(getp(a, x, y), yel, 0.7)
    t = Cv(mc.W, mc.H)
    mc.sign(t, (sx0 + sx1) // 2 - 16, ROAD[0] + 18, 'BUS STOP', 1, yel)
    for y, x in zip(*np.nonzero(t.a[..., 3] > 0)):
        if hsh(x, y, 53) % 5:
            a[y, x, :3] = mix(getp(a, x, y), yel, 0.7)


# ═════════════════════════ plants ═════════════════════════

LEAF = ('#173f24', '#21562c', '#2e6e34', '#3f8a3c', '#5aa64a', '#86c464')


def leaf(c, x0, y0, ang, ln, wd, pal=LEAF, split=False, seed=0):
    """One broad tropical leaf (banana, monstera, elephant ear) seen from above: an oval along `ang` from its stalk at
    (x0, y0), each half lit or shaded by the way it faces, a pale midrib, veins off it, a ragged edge; `split`: torn
    into strips (a banana leaf)."""
    G = [rgb(v) for v in pal]
    ca, sa = math.cos(ang), math.sin(ang)
    r = int(ln + wd + 2)
    for y in range(int(y0 - r), int(y0 + r) + 1):
        for x in range(int(x0 - r), int(x0 + r) + 1):
            dx, dy = x - x0, y - y0
            u = dx * ca + dy * sa                     # along the leaf
            v = -dx * sa + dy * ca                    # across it
            if u < 0 or u > ln:
                continue
            t = u / ln
            half = wd * math.sin(math.pi * min(1.0, t * 1.05)) ** 0.8
            if abs(v) > half:
                continue
            if half - abs(v) < 0.9 and hsh(x, y, seed + 7) % 3 == 0:
                continue                                                 # the ragged edge
            if split and abs(v) > 1.2 and int(u * 0.7 + seed) % 3 == 0 and hsh(int(u), 1 if v > 0 else 2, seed) % 2:
                continue                                                 # torn
            side = (-1 if v < 0 else 1)
            nx, ny = -sa * side, ca * side                               # the way this half faces, on the picture
            light = -(nx * 0.6 + ny * 0.8)
            k = 3 + (1 if light > 0.2 else -1 if light < -0.3 else 0)
            if abs(v) < 0.7:
                k = 5                                                    # the midrib
            elif int(u + abs(v) * 1.3) % 4 == 0:
                k = max(0, k - 1)                                        # a vein
            if t > 0.85:
                k = max(0, k - 1)
            c.px(x, y, G[k])


def clump(w, h, seed=0, flowers=None, dark=0.0):
    """A clump of tropical planting: big leaves fanned up from the middle of its foot, layered back to front, and
    flowers (hibiscus, red ginger) tucked in among them. w x h; its foot the middle of its bottom row."""
    c = Cv(w, h)
    pal = tuple(mix(rgb(v), (16, 30, 30), dark) for v in LEAF)
    n = 5 + (w * h) // 160
    for k in range(n):
        x0 = w / 2 + (hsh(k, 1, seed) % 100 - 50) / 100 * w * 0.3
        y0 = h - 2 - (hsh(k, 2, seed) % 100) / 100 * h * 0.25
        ang = -math.pi / 2 + (hsh(k, 3, seed) % 100 - 50) / 100 * 2.6
        ln = h * (0.45 + 0.4 * (hsh(k, 4, seed) % 100) / 100)
        wd = max(2.5, w * (0.08 + 0.06 * (hsh(k, 5, seed) % 100) / 100))
        leaf(c, x0, y0, ang, min(ln, h - 2), wd, pal, split=hsh(k, 6, seed) % 3 == 0, seed=seed + k)
    if flowers:
        F = tones(flowers, 0.16)
        for k in range(max(2, w // 9)):
            fx = 3 + hsh(k, 7, seed) % max(1, w - 6)
            fy = 2 + hsh(k, 8, seed) % max(1, h - 8)
            if not c.get(fx, fy):
                continue
            for dx, dy, kk in ((0, -1, 3), (-1, 0, 2), (1, 0, 3), (0, 1, 1), (0, 0, 4), (-1, -1, 4), (1, 1, 1)):
                c.px(fx + dx, fy + dy, F[kk])
            c.px(fx, fy, rgb('#ffe070'))
    return c


def palm(h=70, lean=6, seed=0, nuts=True):
    """A coconut palm: a long trunk curving up from its foot, ringed with the scars of old fronds (lit down its left),
    and the crown seen from above and a little in front: a dozen fronds out from the top, each a midrib with its
    leaflets drooping off both sides, the near ones lit, the far ones in shade; a cluster of coconuts under them.
    76 wide and h + 30 tall; its foot the middle of its bottom row. Returns it and where the top of the trunk is."""
    W = 76
    c = Cv(W, h + 30)
    fx, fy = W // 2, h + 29
    tx, ty = fx + lean, fy - h                                          # the top of the trunk
    bark = [rgb(v) for v in ('#5a4632', '#7a6044', '#9a7c58', '#b89870', '#d4b88c')]
    for i in range(h + 1):
        t = i / h
        x = fx + lean * (t ** 1.8)
        y = fy - i
        wd = 3.6 - 1.4 * t
        for dx in range(-4, 5):
            if abs(dx) > wd:
                continue
            u = (dx + wd) / (2 * wd)
            k = 3 if u < 0.3 else 2 if u < 0.7 else 1
            if (i + int(2 * math.sin(i * 0.3))) % 4 == 0:
                k = max(0, k - 1)                                       # the rings
            elif (i % 4) == 1 and u < 0.5:
                k = min(4, k + 1)
            c.px(int(round(x + dx)), y, bark[k])
    G = [rgb(v) for v in ('#1a4a22', '#25602a', '#357a34', '#4a943e', '#68ae4e', '#8cc866')]
    nf = 13
    order = sorted(range(nf), key=lambda k: math.sin(2 * math.pi * k / nf + seed))   # far ones first
    for k in order:
        si = int(seed * 100)
        a = 2 * math.pi * k / nf + seed + (hsh(k, 1, si) % 30 - 15) / 100
        ca, sa = math.cos(a), math.sin(a)
        ln = 24 + hsh(k, 2, si) % 9
        near, far = sa > 0.2, sa < -0.3
        for i in range(ln):
            t = i / ln
            px_ = tx + ca * i * 1.15
            py_ = ty + sa * i * 0.62 + (t ** 2) * 10                    # out, and drooping
            for side in (-1, 1):                                        # leaflets off both sides, drooping
                ll = (1 - abs(t - 0.45) * 1.3) * 7
                if ll < 1:
                    continue
                for j in range(int(ll)):
                    lx = px_ + (-sa * side) * j * 0.9
                    ly = py_ + (ca * side) * j * 0.55 + j * 0.45
                    if hsh(int(lx), int(ly), k + si) % 5 == 0:
                        continue
                    kk = 3
                    if side * (-sa) < 0 or side * ca < 0:
                        kk = 4
                    if far:
                        kk -= 2
                    elif near:
                        kk += 1
                    if j > ll * 0.7:
                        kk -= 1
                    c.px(int(lx), int(ly), G[max(0, min(5, kk))])
            c.px(int(px_), int(py_), G[5] if not far else G[3])
    if nuts:
        for (dx, dy) in ((-3, 1), (1, 2), (3, 0), (-1, 3)):
            c.part(ellipse(tx + dx, ty + dy + 1, 1.8, 1.6), Mat('#6a8a2a', hi='#a0b84a', lo='#3a5018'), hi='tl', lo='rb')
    return c, (tx, ty)


def hibiscus_hedge(w, h=16, seed=0):
    """A low clipped hedge of hibiscus: a mound of small glossy leaves, lit along its top, flowers dotted on it."""
    c = Cv(w, h)
    G = [rgb(v) for v in ('#1a4a24', '#256030', '#33783a', '#479048', '#62a856')]
    for x in range(w):
        top = 2 + int(2 * math.sin(x / 4.0 + seed) + 1.5 * noise(x, 0, 5, seed))
        for y in range(max(0, top), h):
            u = (y - top) / max(1, h - top)
            k = 4 if u < 0.15 else 3 if u < 0.4 else 2 if u < 0.7 else 1
            if hsh(x, y, seed + 3) % 4 == 0:
                k = max(0, k - 1)
            elif hsh(x, y, seed + 4) % 6 == 0:
                k = min(4, k + 1)
            if y == h - 1:
                k = 0
            c.px(x, y, G[k])
    for k in range(w // 7):
        fx, fy = 2 + hsh(k, 1, seed) % max(1, w - 4), 3 + hsh(k, 2, seed) % max(1, h - 8)
        F = tones(('#e83a4a', '#ff7a5a', '#f4b8c8')[hsh(k, 3, seed) % 3], 0.16)
        for dx, dy, kk in ((0, -1, 3), (-1, 0, 2), (1, 0, 3), (0, 1, 1), (0, 0, 4)):
            c.px(fx + dx, fy + dy, F[kk])
        c.px(fx, fy, rgb('#ffe070'))
    return c


# ═════════════════════════ the tiki bar ═════════════════════════

def thatch(c, x0, y0, x1, y1, fringe=4, seed=0):
    """A thatched roof seen from above sloping toward us: straw in long strands running down it, tied in courses, lit
    along the ridge, a ragged fringe hanging off its front edge."""
    S = [rgb(v) for v in ('#7a5a2a', '#9a763a', '#b8924c', '#d4ae62', '#ead07e')]
    for x in range(x0, x1 + 1):
        bot = y1 + (hsh(x, 1, seed) % fringe)
        for y in range(y0, bot + 1):
            u = (y - y0) / max(1, y1 - y0)
            k = 3 if u < 0.2 else 2 if u < 0.75 else 1
            if (x + hsh(x // 2, y // 5, seed)) % 3 == 0:
                k = max(0, k - 1)                                       # the strands
            elif hsh(x, y, seed + 1) % 7 == 0:
                k = min(4, k + 1)
            if y > y1:
                k = 1 if (x % 2) else 0                                 # the fringe's ragged ends
            if (y - y0) % 9 == 8 and y <= y1:
                k = max(0, k - 2)                                       # a tied course of thatch
            c.px(x, y, S[k])
    for x in range(x0, x1 + 1):
        c.px(x, y0, S[4])


def bamboo(c, x, y0, y1, w=3, col='#c8a060'):
    """An upright bamboo pole, its nodes every few dots, lit down its left side."""
    B = tones(col, 0.18)
    for y in range(y0, y1 + 1):
        for dx in range(w):
            k = 3 if dx == 0 else 1 if dx == w - 1 else 2
            if (y - y0) % 8 == 0:
                k = 0 if dx else 1
            elif (y - y0) % 8 == 1:
                k = 4 if dx == 0 else 3
            c.px(x + dx, y, B[k])


def tiki_bar():
    """The tiki bar: a thatched roof on bamboo poles, seen from above and in front; under its fringe, the back bar
    (shelves of bottles in every colour, a ukulele, shells strung across, a brass stand on the top shelf for the
    champion duck), the counter (a polished top, a front of bamboo canes with a carved tiki face), a pineapple, a
    cocktail with a paper umbrella, a coconut cup, limes. 100 x 76, its foot the middle of the bottom row. Returns it
    and where the champion duck stands (its feet, from the top left)."""
    W, H = 100, 76
    c = Cv(W, H)
    wood = Mat('#8a5a32', hi='#b8824c', lo='#5a3a1e')
    for y in range(26, 50):                                             # the back bar: a woven panel
        for x in range(8, W - 8):
            col = rgb('#6a4a2a') if (x // 3 + y // 3) % 2 else rgb('#5a3e22')
            c.px(x, y, col)
    shelf_y = (37, 46)
    for sy in shelf_y:
        c.part(rows(10, sy, W - 11, sy + 1), wood, hi='t', lo='b')
    bott = ('#3a8a4a', '#c8a030', '#a83a2a', '#3a6ac8', '#e8e0c8', '#7a3a8a', '#d86a2a', '#2a5a3a')
    for k, x in enumerate(range(12, W - 12, 4)):
        col = tones(bott[hsh(k, 1, 5) % len(bott)], 0.2)
        h = 4 + hsh(k, 2, 5) % 3
        c.rect(x, shelf_y[0] - h, x + 2, shelf_y[0] - 1, col[2]); c.px(x, shelf_y[0] - h, col[4])
        c.rect(x + 2, shelf_y[0] - h + 1, x + 2, shelf_y[0] - 1, col[1]); c.px(x + 1, shelf_y[0] - h - 1, col[0])
    for k, x in enumerate(range(12, W - 12, 3)):
        col = tones(bott[hsh(k, 3, 6) % len(bott)], 0.2)
        h = 3 + hsh(k, 4, 6) % 3
        c.rect(x, shelf_y[1] - h, x + 1, shelf_y[1] - 1, col[2]); c.px(x, shelf_y[1] - h, col[4])
    duck = (52, 51)                                                     # (the champion duck: on the counter top, on a brass plate)
    c.part(ellipse(W - 17, 31, 3, 2.4), Mat('#c88a4a', hi='#e8aa6a', lo='#8a5a2a'), hi='tl', lo='rb')   # a ukulele
    c.rect(W - 17, 26, W - 17, 29, rgb('#6a4422'))
    # the counter top
    c.part(rows(4, 50, W - 5, 54), Mat('#a8703a', hi='#e0a868', lo='#6a4420'), hi='t', lo='b')
    for x in range(6, W - 6):
        if hsh(x, 51, 9) % 5 == 0:
            c.px(x, 52, rgb('#8a5a30'))
    c.rect(6, 50, W - 7, 50, rgb('#f8d098'))                            # its polished edge, lit
    c.part(rows(45, 50, 59, 52), Mat('#c8a040', hi='#f0d070', lo='#8a6a20'), hi='t', lo='b')   # the champion's brass plate
    B = tones('#c8a060', 0.18)                                          # the front: bamboo canes
    for x in range(5, W - 5):
        k = (x - 5) % 4
        for y in range(55, H - 2):
            col = B[3] if k == 0 else B[2] if k == 1 else B[1] if k == 2 else B[0]
            if (y - 55 + (x // 4) * 3) % 9 == 0:
                col = B[0] if k else B[1]
            c.px(x, y, col)
    c.rect(5, H - 2, W - 6, H - 1, rgb('#4a3220'))
    tk = Mat('#6a4428', hi='#9a6a40', lo='#3a2414')                     # the carved tiki face
    mx = W // 2
    c.part(rows(mx - 7, 56, mx + 7, H - 4), tk, hi='tl', lo='rb')
    for dx in (-4, 3):
        c.rect(mx + dx, 60, mx + dx + 1, 62, rgb('#1a0e08')); c.px(mx + dx, 60, rgb('#f0d070'))
    c.rect(mx - 4, 66, mx + 4, 68, rgb('#1a0e08'))
    for x in range(mx - 3, mx + 4, 2):
        c.px(x, 67, rgb('#f4e8d0'))
    c.rect(mx - 1, 62, mx + 1, 64, tk.lo)
    c.rect(mx - 7, 56, mx + 7, 56, rgb('#c8382a'))
    p = (16, 49)                                                        # a pineapple, a cocktail, a coconut cup, limes
    c.part(ellipse(p[0], p[1] - 3, 2.6, 3.4), Mat('#d8a030', hi='#f4cc5a', lo='#8a6018'), hi='tl', lo='rb')
    for k in range(5):
        c.px(p[0] - 2 + k, p[1] - 8 + abs(k - 2), rgb('#3a8a3a'))
    c.px(p[0], p[1] - 10, rgb('#5aaa4a'))
    c.rect(28, 46, 30, 49, rgb('#ff8a5a')); c.px(28, 46, rgb('#ffd0b0'))
    line(c, 30, 46, 33, 42, rgb('#e8e0d0'))
    for k in range(-2, 3):
        c.px(33 + k, 41 + abs(k) // 2, rgb('#e83a8a') if k % 2 else rgb('#ffd040'))
    c.part(ellipse(W - 22, 48, 3, 2.2), Mat('#7a4a2a', hi='#a8744a', lo='#4a2a14'), hi='tl', lo='rb')
    c.px(W - 21, 45, rgb('#e8e0c8'))
    for (dx, dy) in ((-2, 0), (0, -1), (2, 0), (1, 1)):
        c.part(ellipse(W - 34 + dx, 48 + dy, 1.4, 1.2), Mat('#6aba3a', hi='#a8e06a', lo='#3a7a1a'), hi='tl', lo='rb')
    for x in (2, W - 6):                                                # the poles, and the roof on them
        bamboo(c, x, 18, H - 2, 4)
    thatch(c, 0, 0, W - 1, 22, fringe=5, seed=11)
    for x in range(8, W - 8):                                           # the eaves' shadow on the back bar
        for y in range(26, 31):
            if c.get(x, y):
                c.px(x, y, shade(c.get(x, y), 0.35 - 0.06 * (y - 26)))
    sg = Mat('#5a3a1e', hi='#8a5a32', lo='#3a2410')                     # a carved sign hung under the fringe
    c.part(rows(mx - 18, 24, mx + 18, 31), sg, hi='tl', lo='rb')
    mo.tiny(c, mx - mo.tiny_w('TIKI BAR') // 2, 25, 'TIKI BAR', rgb('#f8d070'))
    return c, duck


def stool():
    """A bar stool of bamboo with a round woven seat, seen from above and in front. 12 x 20."""
    c = Cv(12, 20)
    B = tones('#c8a060', 0.18)
    for x in (2, 8):
        for y in range(7, 19):
            c.px(x, y, B[3]); c.px(x + 1, y, B[1])
    c.rect(2, 13, 9, 13, B[2])
    c.part(ellipse(5.5, 4.5, 5.5, 3.2), Mat('#c89858', hi='#ecc888', lo='#8a6030'), hi='t', lo='b')
    for y in range(3, 7):
        for x in range(1, 11):
            if (x + y) % 3 == 0 and c.get(x, y):
                c.px(x, y, rgb('#a87840'))
    c.rect(1, 7, 10, 8, rgb('#6a4a22'))
    return c


# ═════════════════════════ the bridges ═════════════════════════

def bridge(w, seed=0):
    """A wooden footbridge across the channel, seen from above and in front: a gently arched deck of planks laid
    across it (a line of shade between each), its fascia in shade, a rope rail on bamboo posts each side. Two pieces:
    the deck with its far rail (laid on the ground), and the near rail (in front of whoever is on it). w x 30; the
    deck is rows 9..20 at its ends, raised 2 in the middle."""
    far, near = Cv(w, 30), Cv(w, 30)
    P = tones('#b88a54', 0.16)
    lift = lambda x: round(2 * math.sin(math.pi * x / (w - 1)))
    for x in range(w):
        for y in range(9, 21):
            k = 3 if y == 9 else 2
            if x % 4 == 0:
                k = 0
            elif x % 4 == 1:
                k = 4 if y < 12 else 3
            elif hsh(x // 4, y, seed) % 6 == 0:
                k = 1
            if y == 20:
                k = 1
            far.px(x, y - lift(x), P[k])
        far.px(x, 21 - lift(x), rgb('#5a3e22')); far.px(x, 22 - lift(x), rgb('#3a2814'))
    rope = rgb('#d8c08a')
    gap = 11
    for cv, base_y in ((far, 9), (near, 21)):
        for x in list(range(0, w - 3, gap)) + [w - 3]:
            bamboo(cv, x, base_y - 9 - lift(x), base_y - lift(x), 3)
        for x in range(w):
            sag = round(1.5 * abs(math.sin(math.pi * x / gap)))
            cv.px(x, base_y - 7 - lift(x) + sag, rope)
            cv.px(x, base_y - 6 - lift(x) + sag, shade(rope, 0.3))
    return far, near


# ═════════════════════════ the tubes ═════════════════════════

TUBE_COLS = ('#e8343a', '#f2c230', '#2f7ad8', '#3aa84a', '#f06aa8', '#f08a2a', '#8a5ad8', '#20b8b0', '#f4f0e6', '#5a5a6a')


def tube_halves(col, w=28, h=14):
    """An inner tube seen from above and in front, glossy vinyl, lit on its top left with a glint, the hole in the
    middle where whoever floats in it sits. Two halves: the back (behind them) and the front (over their lap)."""
    back, front = Cv(w, h), Cv(w, h)
    cx, cy, R = (w - 1) / 2, (h - 1) / 2, (w - 1) / 2
    A = tones(col, 0.17)
    for y in range(h):
        for x in range(w):
            dx, dy = (x - cx) / R, (y - cy) / ((h - 1) / 2)
            d = math.hypot(dx, dy)
            if d > 1 or d < 0.46:
                continue
            tube = (d - 0.46) / 0.54
            v = -dx * 0.45 - dy * 0.6 + (0.5 - abs(tube - 0.4)) * 0.9
            k = 4 if v > 0.62 else 3 if v > 0.2 else 2 if v > -0.25 else 1 if v > -0.6 else 0
            col_ = A[k]
            if 0.35 < tube < 0.5 and -0.75 < dx < -0.2 and dy < 0:
                col_ = tint(A[4], 0.5)                                  # the glint
            (front if dy > 0.05 else back).px(x, y, col_)
    front.px(int(cx + R * 0.6), int(cy + 3), rgb('#2a2a30'))            # the valve
    return back, front


def tube_sheet():
    """Every tube's two halves, a column of them: tube k's back half at 28k, its front at 28k + 14 (each 28 x 14)."""
    c = Cv(28, 28 * len(TUBE_COLS))
    for k, col in enumerate(TUBE_COLS):
        b, f = tube_halves(col)
        c.paste(b, 0, 28 * k)
        c.paste(f, 0, 28 * k + 14)
    return c


def tube_rack():
    """The rack of inner tubes by the beach: a frame of weathered wood, tubes stood on edge in it in two tiers, every
    colour, their glossy tops catching the light. 50 x 42."""
    W, H = 50, 42
    c = Cv(W, H)
    wd = Mat('#8a6a48', hi='#b08e64', lo='#5a4228')
    for x in (1, W - 4):
        c.part(rows(x, 8, x + 2, H - 1), wd, hi='l', lo='r')
    for y in (23, H - 4):
        c.part(rows(1, y, W - 2, y + 2), wd, hi='t', lo='b')
    for tier, ty in enumerate((10, 26)):
        for k in range(5):
            A = tones(TUBE_COLS[(k + tier * 5) % len(TUBE_COLS)], 0.17)
            cx, cy = 8 + k * 9 + tier, ty + 6
            for y in range(cy - 7, cy + 7):
                for x in range(cx - 4, cx + 5):
                    dx, dy = (x - cx) / 4.5, (y - cy) / 7
                    d = math.hypot(dx, dy)
                    if d > 1 or d < 0.45:
                        continue
                    v = -dx * 0.6 - dy * 0.4
                    c.px(x, y, A[4 if v > 0.5 else 3 if v > 0.1 else 2 if v > -0.35 else 1])
    # (no TUBES sign over it: the word filled its board edge to edge and a post stands in front of it, 2026-11-24;
    # a rack of tubes says it)
    return c


# ═════════════════════════ rocks and the waterfall ═════════════════════════

ROCK = ('#4a4440', '#625a52', '#7e7468', '#9c9082', '#bcb0a0', '#d8ccba')


def boulder(c, cx, cy, rx, ry, seed=0, moss=0.35, pal=ROCK):
    """A boulder seen from above and in front: a lumpy round, lit on its top left, in shade round its foot, cracked,
    lichen and moss on its top."""
    P = [rgb(v) for v in pal]
    M = [rgb(v) for v in ('#2e5a2a', '#3e7234', '#5a8e40', '#7aa84e')]
    for y in range(int(cy - ry - 3), int(cy + ry + 3)):
        for x in range(int(cx - rx - 3), int(cx + rx + 3)):
            dx, dy = (x - cx) / rx, (y - cy) / ry
            d = math.hypot(dx, dy) + noise(x, y, 4, seed) * 0.14
            if d > 1:
                continue
            nz = math.sqrt(max(0.0, 1 - min(1.0, d) ** 2))
            v = -dx * 0.5 - dy * 0.7 + nz * 0.6
            k = 4 if v > 0.8 else 3 if v > 0.35 else 2 if v > -0.1 else 1 if v > -0.5 else 0
            if d > 0.9 and dy > 0:
                k = 0
            n = noise(x, y, 3, seed + 5)
            if n > 0.5:
                k = min(5, k + 1)
            elif n < -0.55:
                k = max(0, k - 1)
            col = P[k]
            if abs(noise(x, y, 9, seed + 9)) < 0.03 and d < 0.85:
                col = P[0]                                              # a crack
            if dy < -0.15 and noise(x, y, 5, seed + 3) > 1 - moss * 2 and d < 0.95:
                col = M[min(3, max(0, k - 1))]                          # moss on its top
            c.px(x, y, col)


def fern(c, x0, y0, ang, ln, seed=0):
    """A fern frond: a fine stem out from (x0, y0), little leaflets off both sides, the tip curling."""
    G = [rgb(v) for v in ('#24582a', '#357a34', '#4e9a40', '#76bc58')]
    for i in range(int(ln)):
        t = i / ln
        a = ang + t * 0.6
        x, y = x0 + math.cos(a) * i, y0 + math.sin(a) * i * 0.8
        c.px(int(x), int(y), G[1])
        if i % 2 == 0 and t < 0.92:
            l = (1 - t) * 3.5
            for side in (-1, 1):
                for j in range(1, int(l) + 1):
                    c.px(int(x - math.sin(a) * side * j), int(y + math.cos(a) * side * j * 0.8 + j * 0.3), G[3 if side < 0 else 2])


def rockpile(w, h, seed=0):
    """The waterfall's rocks: big boulders piled up behind the river, back ones first, moss and ferns in the cracks,
    a flat lip of stone at the front over which the water pours (the page pours it). Returns it and the lip (x0, x1,
    y, from its top left)."""
    c = Cv(w, h)
    stones = []
    for k in range(26):
        rx = 8 + hsh(k, 1, seed) % 9
        ry = rx * (0.7 + (hsh(k, 2, seed) % 20) / 100)
        cx = rx + (hsh(k, 3, seed) % 1000) / 1000 * (w - 2 * rx)
        top = h * 0.12 + (hsh(k, 4, seed) % 1000) / 1000 * (h * 0.62)
        mid = abs(cx - w / 2) / (w / 2)
        cy = top + mid * h * 0.12
        stones.append((cy, cx, rx, ry, k))
    for cy, cx, rx, ry, k in sorted(stones):
        boulder(c, cx, cy, rx, ry, seed + k * 13, moss=0.3 + (hsh(k, 5, seed) % 30) / 100)
    for k in range(12):                                                 # ferns sprouting from between them
        fx = 6 + hsh(k, 6, seed) % (w - 12)
        fy = 6 + hsh(k, 7, seed) % int(h * 0.7)
        if c.get(fx, fy):
            fern(c, fx, fy, -math.pi / 2 + (hsh(k, 8, seed) % 100 - 50) / 40, 7 + hsh(k, 9, seed) % 6, seed + k)
    # the lip: a long flat slab across the front middle, wet and dark along its edge
    lx0, lx1, ly = int(w * 0.28), int(w * 0.72), int(h * 0.62)
    slab = Mat('#7e7468', hi='#b4a898', lo='#4a4440')
    c.part(rows(lx0 - 3, ly - 4, lx1 + 3, ly), slab, hi='t', lo='b')
    for x in range(lx0, lx1 + 1):
        c.px(x, ly - 3, rgb('#5a7a8a') if x % 3 else rgb('#8ab0c0'))     # the water sliding over it
        c.px(x, ly - 2, rgb('#9ad0e0'))
        c.px(x, ly - 1, rgb('#cfeef4'))
    # the big front boulders either side of the fall, lower down
    boulder(c, lx0 - 10, h - 13, 13, 10, seed + 400, moss=0.2)
    boulder(c, lx1 + 10, h - 12, 12, 9, seed + 401, moss=0.2)
    return c, (lx0, lx1, ly)


# ═════════════════════════ the tipping bucket ═════════════════════════

def bucket_frames():
    """The big tipping bucket, in four frames side by side (32 x 30 each): upright and brimming, leaning, tipping, and
    over (pouring). Yellow plastic, a red rim, lit on its left; it hangs from its pivot at (16, 8) in every frame."""
    out = Cv(32 * 4, 30)
    Y = tones('#f2c230', 0.17)
    Rr = tones('#d8342a', 0.17)
    for f, ang in enumerate((0, 22, 70, 125)):
        a = math.radians(ang)
        ca, sa = math.cos(a), math.sin(a)
        for y in range(30):
            for x in range(32):
                dx, dy = x - 16, y - 8
                lx = dx * ca + dy * sa                                  # into the bucket's own frame
                ly = -dx * sa + dy * ca
                lyy = ly + 6                                            # (its rim 6 above the pivot)
                if lyy < 0 or lyy > 20:
                    continue
                hw = 11 - lyy * 0.18
                if abs(lx) > hw:
                    continue
                u = (lx + hw) / (2 * hw)
                if lyy < 2.2:
                    col = Rr[3] if lyy < 1 else Rr[1]                   # the rim
                    if ang < 40 and lyy < 1.2 and abs(lx) < hw - 1.5:
                        col = rgb('#6ad0e8') if f == 0 else rgb('#4ab0d0')   # water showing over the rim
                else:
                    k = 3 if u < 0.25 else 2 if u < 0.7 else 1
                    if lyy > 18.5:
                        k = 0
                    if int(lyy) in (8, 14):
                        k = max(0, k - 1)                               # moulded rings round it
                    col = Y[k]
                out.px(f * 32 + x, y, col)
        out.px(f * 32 + 16, 8, rgb('#3a3a40'))                          # the pivot pin
        out.px(f * 32 + 15, 8, rgb('#8a8a92'))
    return out


def bucket_tower(h, dx, dy):
    """The bucket's tower: a lattice mast of teal steel (two uprights, rungs, cross bracing) on a concrete pad, a
    warning sign on it, and from its top an arm reaching out over the channel (dx across, dy up, on the picture) to
    the pivot the bucket hangs from, a red pipe running up the mast to fill it. Its foot the middle of the mast's
    bottom row is at (mx, bottom). Returns it, the mast's x, and where the pivot is (from its top left)."""
    st = Mat('#2a9a9a', hi='#6ad0c8', lo='#146060')
    pipe = Mat('#d8342a', hi='#ff6a5a', lo='#901a18')
    Wc = 16 + abs(dx) + 8
    Hc = h + abs(dy) + 14
    c = Cv(Wc, Hc)
    mx = 8 if dx > 0 else Wc - 9                                        # the mast's middle
    fy = Hc - 1
    ty = fy - h
    c.part(rows(mx - 7, fy - 3, mx + 7, fy), Mat('#b8b2a8', hi='#dcd6cc', lo='#86807a'), hi='t', lo='b')
    for x in (mx - 5, mx + 3):
        c.part(rows(x, ty, x + 2, fy - 4), st, hi='l', lo='r')
    for y in range(ty + 6, fy - 4, 9):                                  # rungs and diagonal bracing
        c.rect(mx - 3, y, mx + 2, y, st.lo)
        line(c, mx - 3, y + 1, mx + 2, y + 8, st.base)
    px_, py_ = mx + dx, ty - dy                                         # the pivot
    n = max(abs(dx), abs(dy))
    for i in range(n + 1):                                              # the arm, a box beam
        t = i / n
        x = round(mx + dx * t)
        y = round(ty - dy * t)
        c.px(x, y - 2, st.hi); c.px(x, y - 1, st.base); c.px(x, y, st.base); c.px(x, y + 1, st.lo)
        if i % 6 == 0:
            c.px(x, y, st.lo)
    for i in range(13):                                                 # a strut from the mast up under the arm
        t = i / 12
        c.px(round(mx + dx * 0.45 * t), round(ty + 14 - (14 + dy * 0.45) * t), st.lo)
    for y in range(ty + 2, fy - 4):                                     # the red fill pipe up the mast
        c.px(mx + 5, y, pipe.base); c.px(mx + 6, y, pipe.lo)
    # (a row taller than it was, for a dot of plate clear over and under WET: it ran into its edges, 2026-11-24; and
    # over the fill pipe, which ran across its T)
    c.part(rows(mx - 7, fy - 31, mx + 7, fy - 23), Mat('#f2c230', hi='#ffe070', lo='#b08010'), hi='tl', lo='rb')
    mo.tiny(c, mx - 5, fy - 29, 'WET', rgb('#1a1a1e'))
    c.part(rows(mx - 3, ty - 3, mx + 3, ty + 1), st, hi='tl', lo='rb')    # the cap
    c.part(rows(px_ - 2, py_ - 2, px_ + 2, py_ + 2), Mat('#5a6068', hi='#9aa0a8', lo='#2a3038'), hi='tl', lo='rb')   # the pivot's housing
    return c, mx, (px_, py_ + 2)


# ═════════════════════════ the slide ═════════════════════════

def slide_tower(h=62):
    """The slide's tower: four blue steel legs, cross-braced, up to a platform with a railing all round and a striped
    canopy over it; a flight of steps up its front with a handrail. 48 x (h + 30); its foot the middle of the bottom
    row. Returns it, the platform's top (y from the top) and the steps' x (left, right)."""
    Wc, Hc = 48, h + 30
    c = Cv(Wc, Hc)
    leg = Mat('#2f62d8', hi='#6a96f6', lo='#1b3c94')
    ft = Hc - 1
    top = ft - h                                                        # the platform's floor
    for x in (4, Wc - 7):                                               # the back legs (further up), then the front
        c.part(rows(x, top - 6, x + 2, ft - 10), Mat('#244ca8', hi='#4a76d0', lo='#142c70'), hi='l', lo='r')
    for k in range(3):                                                  # cross braces at the back
        y0 = top + 6 + k * (h // 3)
        line(c, 6, y0, Wc - 7, y0 + h // 3 - 4, rgb('#3a5ab0'))
        line(c, Wc - 7, y0, 6, y0 + h // 3 - 4, rgb('#2a4a98'))
    for x in (2, Wc - 5):
        c.part(rows(x, top + 4, x + 2, ft), leg, hi='l', lo='r')
        c.rect(x - 1, ft - 1, x + 3, ft, rgb('#5a6068'))
    # the platform: its floor seen from above (non-slip grey), its edge
    c.part(rows(1, top - 8, Wc - 2, top + 2), Mat('#c8ccd2', hi='#eef0f3', lo='#8a8e96'), hi='t', lo='b')
    for y in range(top - 7, top + 2, 2):
        for x in range(3, Wc - 3, 2):
            c.px(x + (y // 2) % 2, y, rgb('#b0b4bc'))
    c.part(rows(1, top + 3, Wc - 2, top + 5), Mat('#2f62d8', hi='#6a96f6', lo='#1b3c94'), hi='t', lo='b')
    # the steps up the front, in the middle: treads stacked, each lit along its nosing
    sx0, sx1 = 16, 31
    for k, y in enumerate(range(top + 6, ft + 1, 5)):
        c.part(rows(sx0, y, sx1, y + 2), Mat('#d8dce2', hi='#ffffff', lo='#9a9ea6'), hi='t', lo='b')
        c.rect(sx0, y + 3, sx1, y + 4, rgb('#3a3e48'))
    for x in (sx0 - 2, sx1 + 1):                                        # the stringers and handrails
        c.part(rows(x, top + 4, x + 1, ft), Mat('#c3c7cc', hi='#eef0f3', lo='#7f848b'), hi='l', lo='r')
        for y in range(top - 6, ft - 8):
            c.px(x + (1 if x > sx0 else 0), y - 6, rgb('#dfe3e8') if y % 2 else rgb('#a8adb4'))
    # the railing round the platform
    for x in range(1, Wc - 1):
        c.px(x, top - 16, rgb('#e8ecef')); c.px(x, top - 15, rgb('#8a8e96'))
        if x % 6 == 1:
            c.rect(x, top - 15, x, top - 8, rgb('#c3c7cc'))
    # the canopy: red and white stripes, seen from above, scalloped front
    for y in range(0, top - 18):
        for x in range(0, Wc):
            if y < 2 and (x < 2 or x > Wc - 3):
                continue
            col = rgb('#e8343a') if (x // 6) % 2 else rgb('#f8f4ea')
            u = y / max(1, top - 18)
            col = tint(col, 0.15) if u < 0.3 else col if u < 0.75 else shade(col, 0.12)
            c.px(x, y, col)
    for x in range(0, Wc):
        if x % 6 != 5:
            c.px(x, top - 18, rgb('#c02a30') if (x // 6) % 2 else rgb('#d8d0c0'))
    for x in (1, Wc - 3):
        c.rect(x, top - 18, x + 1, top - 8, rgb('#c3c7cc'))
    # a sign on the front: SLIDE
    bw = mo.tiny_w('SLIDE') + 6
    c.part(rows(Wc // 2 - bw // 2, top - 27, Wc // 2 + bw // 2, top - 20), Mat('#2f62d8', hi='#6a96f6', lo='#1b3c94'), hi='tl', lo='rb')
    mo.tiny(c, Wc // 2 - mo.tiny_w('SLIDE') // 2, top - 26, 'SLIDE', rgb('#ffffff'))
    return c, top, (sx0, sx1)


FLUME = ((470, 51, 60), (458, 55, 56), (450, 64, 48), (452, 76, 40), (462, 86, 32), (462, 98, 24), (452, 108, 16),
         (440, 116, 9), (430, 122, 3), (424, 126, 0))          # the flume's path on the picture, (x, y, height above ground)


def flume_path(step=1.0):
    """The flume's centre on the picture, every `step` dots along it, with its height above the ground there."""
    pts = []
    for i in range(len(FLUME) - 1):
        (x0, y0, h0), (x1, y1, h1) = FLUME[i], FLUME[i + 1]
        p_prev = FLUME[i - 1] if i else FLUME[i]
        p_next = FLUME[i + 2] if i + 2 < len(FLUME) else FLUME[i + 1]
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / step))
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t                                  # (a Catmull-Rom through the points)
            f = [(-t3 + 2 * t2 - t) / 2, (3 * t3 - 5 * t2 + 2) / 2, (-3 * t3 + 4 * t2 + t) / 2, (t3 - t2) / 2]
            P = (p_prev, FLUME[i], FLUME[i + 1], p_next)
            pts.append(tuple(sum(f[j] * P[j][m] for j in range(4)) for m in range(3)))
    pts.append(FLUME[-1])
    return pts


def draw_flume(mc, ctx):
    """The flume on the ground layer: a soft shadow on the ground under its curve, its steel legs down to their feet,
    and the trough itself, a U-channel of yellow fibreglass seen from above and in front: the outer wall's face toward
    us in shade, its rims lit along the top, the inside darker and blue, a streak of water running down it, a seam
    between each section, and its lip out over the channel where it ends."""
    a = mc.base.a
    pts = flume_path(0.5)
    for (x, y, h) in pts:                                               # the shadow, soft, where the ground is under it
        gx, gy = x + h * 0.3, y + h
        for dy in range(-3, 4):
            for dx in range(-7, 8):
                d = (dx / 7.5) ** 2 + (dy / 3.2) ** 2
                xi, yi = int(gx + dx), int(gy + dy)
                if d < 1 and 0 <= xi < mc.W and 0 <= yi < mc.H and (d < 0.6 or (xi + yi) % 2):
                    a[yi, xi, :3] = shade(getp(a, xi, yi), 0.05)
    c = Cv(mc.W, mc.H)
    leg = Mat('#c3c7cc', hi='#eef0f3', lo='#7f848b')
    for i in range(0, len(pts), 26):                                     # the legs, with a cross brace
        x, y, h = pts[i]
        if h < 8:
            continue
        c.part(rows(int(x) - 1, int(y) + 4, int(x), int(y + h)), leg, hi='l', lo='r')
        c.rect(int(x) - 2, int(y + h), int(x) + 1, int(y + h), rgb('#5a6068'))
    Y = tones('#f2a830', 0.16)
    B = [rgb(v) for v in ('#1a5a90', '#2a72b0', '#4a9ad0', '#8ad0f0', '#e8faff')]
    run = 0.0
    prev = None
    for i, (x, y, h) in enumerate(pts):
        nxt = pts[min(i + 1, len(pts) - 1)]
        pv = pts[max(i - 1, 0)]
        tx, ty = nxt[0] - pv[0], nxt[1] - pv[1]
        ln = math.hypot(tx, ty) or 1
        tx, ty = tx / ln, ty / ln
        nx, ny = -ty, tx                                                # across the trough
        if prev:
            run += math.hypot(x - prev[0], y - prev[1])
        prev = (x, y)
        seam = int(run) % 14 == 0
        # its outer face toward us: the side whose across-vector points down the picture, a wall 3 deep
        for o in (-5, 5):
            ox, oy = x + nx * o, y + ny * o
            if ny * o > 0 or abs(ny) < 0.3:
                for k in range(1, 4):
                    c.px(int(round(ox)), int(round(oy)) + k, Y[1] if k < 3 else Y[0])
        for j in range(-50, 51):
            o = j / 10
            px_, py_ = int(round(x + nx * o)), int(round(y + ny * o))
            ao = abs(o)
            if ao > 4.4:
                lit = (nx * o < 0 and abs(nx) > 0.3) or ny * o < 0       # the rim on the far or left side catches the light
                col = Y[4] if lit else Y[2]
            elif ao > 3.2:
                col = Y[1] if (ny * o > 0 or nx * o > 0) else Y[3]      # the inner wall: lit facing us, shaded away
            else:
                k = 1 if ao > 2.2 else 2
                if ao < 0.9 and int(run + h) % 5 < 3:
                    k = 4                                               # the water streaking down it
                elif ao < 1.6:
                    k = 3
                col = B[k]
            if seam and ao > 3.2:
                col = shade(col, 0.25)
            c.px(px_, py_, col)
    # its lip over the river where it ends
    ex, ey, _ = pts[-1]
    c.part(ellipse(ex, ey + 1, 5.5, 2.4), Mat(Y[2], hi=Y[4], lo=Y[0]), hi='t', lo='b')
    c.part(ellipse(ex, ey + 0.5, 3.4, 1.4), Mat(B[3], hi=B[4], lo=B[2]), hi='t', lo='b')
    ctx['put'](lambda cv: cv.paste(c, 0, 0))


def fall_sheet(w, h, frames=4):
    """The waterfall's sheet of water, frames side by side: pixel streaks of white and pale blue running down, the
    lip broken white along its top where it curls over, a churn of white at its foot; each frame the streaks a quarter
    further down."""
    out = Cv(w * frames, h)
    for f in range(frames):
        for x in range(w):
            col_seed = hsh(x, 1, 900) % 7
            for y in range(h):
                yy = (y - f * 3 - col_seed * 2) % 12
                edge = min(x, w - 1 - x)
                if y == 0 and hsh(x, f, 901) % 3 == 0:
                    continue                                            # the broken lip
                if edge == 0 and hsh(x, y + f, 902) % 2:
                    continue
                if y < 2:
                    col = rgb('#ffffff') if hsh(x, y, 903) % 3 else rgb('#d8f4fa')
                elif yy < 3:
                    col = rgb('#ffffff')
                elif yy < 6:
                    col = rgb('#c8eef8')
                elif yy < 9:
                    col = rgb('#8ad4ea') if (x + f) % 3 else rgb('#a8e0f0')
                else:
                    col = rgb('#e8faff')
                if edge < 2:
                    col = mix(col, rgb('#ffffff'), 0.5)
                if y >= h - 3:
                    col = rgb('#ffffff') if hsh(x, y + f * 7, 904) % 3 else rgb('#d8f4fa')    # the churn at its foot
                out.px(f * w + x, y, col)
    return out


# ═════════════════════════ the snack shack ═════════════════════════

def snack_shack():
    """The snack shack: a little hut of turquoise boards under a red-and-white striped tin roof seen from above, a
    hatch open in its front with a striped awning propped over it, the counter (napkins, ketchup and mustard, a
    stack of cups), a popcorn machine glowing inside, a menu board, a giant soft-serve cone on the roof's peak, a
    surfboard leaning by the door. 76 x 66; its foot the middle of its bottom row."""
    W, H = 76, 66
    c = Cv(W, H)
    wall = Mat('#3ab0b0', hi='#7ad8d0', lo='#1a7878')
    for y in range(22, H - 1):                                          # the walls: boards, a line of shade between
        for x in range(2, W - 2):
            col = wall.base
            if (y - 22) % 4 == 3:
                col = wall.lo
            elif (y - 22) % 4 == 0:
                col = wall.hi
            if x in (2, 3):
                col = tint(col, 0.1)
            elif x >= W - 4:
                col = shade(col, 0.15)
            if hsh(x // 6, y // 4, 30) % 5 == 0 and (y - 22) % 4 in (1, 2):
                col = shade(col, 0.06)                                  # the paint, weathered
            c.px(x, y, col)
    c.rect(2, H - 3, W - 3, H - 1, shade(wall.lo, 0.3))
    # the hatch: dark inside, the popcorn machine and a menu inside, the counter in front
    hx0, hx1, hy0, hy1 = 10, 48, 30, 48
    c.rect(hx0, hy0, hx1, hy1, rgb('#2a1e1a'))
    c.part(rows(hx0 + 2, hy0 + 4, hx0 + 11, hy1 - 2), Mat('#e8343a', hi='#ff7a6a', lo='#a01a20'), hi='tl', lo='rb')
    c.rect(hx0 + 3, hy0 + 5, hx0 + 10, hy0 + 10, rgb('#fff4b8'))         # the popcorn in its glass, lit
    for k in range(8):
        c.px(hx0 + 3 + hsh(k, 1, 31) % 8, hy0 + 5 + hsh(k, 2, 31) % 6, rgb('#f0c860'))
    c.part(rows(hx0 + 15, hy0 + 2, hx1 - 3, hy0 + 11), Mat('#1a1a1e', hi='#3a3a40', lo='#0a0a0e'), hi='t', lo='b')   # the menu
    # (two short words, centred: NACHOS and the prices ran off the board and into each other, 2026-11-24)
    mx0, mx1 = hx0 + 15, hx1 - 3
    for k, (word, col) in enumerate((('DOGS', '#f8f4e8'), ('ICE', '#ffd040'))):
        mo.tiny(c, (mx0 + mx1 + 1) // 2 - mo.tiny_w(word) // 2, hy0 + 3 + k * 6, word, rgb(col))
    c.part(rows(hx0 - 3, hy1, hx1 + 3, hy1 + 4), Mat('#d8b080', hi='#f8d8a8', lo='#8a6a40'), hi='t', lo='b')    # the counter
    c.rect(hx0 + 4, hy1 - 3, hx0 + 6, hy1 - 1, rgb('#f4f4f0'))          # napkins, ketchup, mustard, cups
    c.rect(hx0 + 9, hy1 - 4, hx0 + 10, hy1 - 1, rgb('#d8342a')); c.px(hx0 + 9, hy1 - 5, rgb('#ffffff'))
    c.rect(hx0 + 12, hy1 - 4, hx0 + 13, hy1 - 1, rgb('#f2c230')); c.px(hx0 + 12, hy1 - 5, rgb('#ffffff'))
    for k in range(4):
        c.rect(hx1 - 8, hy1 - 1 - k, hx1 - 5, hy1 - 1 - k, rgb('#f8f4ec') if k % 2 else rgb('#d8d4cc'))
    # the awning over the hatch, propped out
    for y in range(hy0 - 7, hy0 + 1):
        for x in range(hx0 - 4, hx1 + 5):
            col = rgb('#f2c230') if ((x - hx0) // 5) % 2 else rgb('#fffaf0')
            if y == hy0:
                col = shade(col, 0.25) if x % 5 != 2 else shade(col, 0.4)
            elif y < hy0 - 5:
                col = tint(col, 0.1)
            c.px(x, y, col)
    for x in (hx0 - 3, hx1 + 3):
        c.rect(x, hy0, x, hy1 - 1, rgb('#8a8e96'))
    # the door at the right, a surfboard leaning beside it
    c.part(rows(W - 20, 34, W - 8, H - 3), Mat('#2a8888', hi='#4ab0a8', lo='#145858'), hi='tl', lo='rb')
    c.px(W - 10, 48, rgb('#f0d070'))
    c.part(ellipse(W - 14, 40, 3, 2.6), Mat('#9ad8e8', hi='#e8faff', lo='#4a8aa0'), hi='tl', lo='rb')
    sb = Mat('#f08a2a', hi='#ffb870', lo='#b05a10')
    c.part([(y, W - 6, W - 3) for y in range(30, H - 2)] + [(29, W - 5, W - 4)], sb, hi='tl', lo='rb')
    c.rect(W - 5, 34, W - 5, H - 6, rgb('#fff4e0'))
    # the roof: red and white stripes running down it, seen from above, its eaves in front
    for y in range(4, 24):
        for x in range(0, W):
            col = rgb('#d8342a') if (x // 7) % 2 else rgb('#f4efe4')
            u = (y - 4) / 20
            col = tint(col, 0.18) if u < 0.2 else col if u < 0.8 else shade(col, 0.12)
            if x % 7 == 6:
                col = shade(col, 0.12)                                  # the corrugations
            c.px(x, y, col)
    for x in range(0, W):
        c.px(x, 24, rgb('#5a2a20') if (x // 7) % 2 else rgb('#8a8278'))
    mo.tiny(c, W // 2 - mo.tiny_w('SNACK SHACK') // 2, 16, 'SNACK SHACK', rgb('#1a3a5a'))      # (under the cone's tip: it crossed the N)
    # the giant soft-serve cone on the peak
    cn = Mat('#d8a058', hi='#f4c880', lo='#9a6a30')
    cx = W // 2
    c.part([(y, cx - (14 - y) // 2, cx + (14 - y) // 2) for y in range(4, 14)][::-1], cn, hi='l', lo='r')
    for y in range(5, 13):
        for x in range(cx - 4, cx + 5):
            if (x + y) % 3 == 0 and c.get(x, y) == cn.base:
                c.px(x, y, cn.lo)
    for k, (yy, r) in enumerate(((3, 5), (0, 4), (-3, 2.6), (-5, 1.2))):
        c.part(ellipse(cx, yy + 1, r, 2.2), Mat('#f8f0e8', hi='#ffffff', lo='#d0c4b8'), hi='tl', lo='rb')
    return c


# ═════════════════════════ round the edges ═════════════════════════

def pool_fence(w, h=15, gaps=()):
    """The park's low fence: white-painted aluminium, a post every 12, a top and a bottom rail, pickets between; open
    where `gaps` say (x0, x1)."""
    c = Cv(w, h)
    P = tones('#eef0f0', 0.12)
    for x in range(w):
        if any(g0 <= x <= g1 for g0, g1 in gaps):
            continue
        if x % 12 == 0:
            c.rect(x, 0, x + 1, h - 1, P[4]); c.rect(x + 1, 1, x + 1, h - 1, P[2]); c.rect(x, 0, x + 1, 0, P[4])
        elif x % 3 == 0:
            c.rect(x, 3, x, h - 2, P[2])
        c.px(x, 2, P[4]); c.px(x, 3, P[1])
        c.px(x, h - 3, P[3]); c.px(x, h - 2, P[1])
    return c


def gate_arch(w):
    """The entrance: two thick bamboo poles with a carved board across the top, LAZY RIVER painted on it in turquoise
    with a wave under, thatch along the top, a hibiscus garland. w x 62; the poles' feet at the bottom corners."""
    c = Cv(w, 62)
    for x in (0, w - 6):
        bamboo(c, x, 10, 61, 6, '#b8904c')
    bd = Mat('#8a5a32', hi='#c08450', lo='#5a3a1e')
    c.part(rows(2, 10, w - 3, 26), bd, hi='tl', lo='rb')
    for y in range(12, 25):
        for x in range(4, w - 4):
            if hsh(x // 5, y, 40) % 4 == 0:
                c.px(x, y, shade(c.get(x, y), 0.08))                    # the grain
    # LAZY RIVER in the small letters, outlined (the big ones ran right across the board into its ends, 2026-11-24)
    tw, tx = mo.tiny_w('LAZY RIVER'), w // 2 - mo.tiny_w('LAZY RIVER') // 2
    for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
        mo.tiny(c, tx + ox, 15 + oy, 'LAZY RIVER', rgb('#2a1a0e'))
    mo.tiny(c, tx, 15, 'LAZY RIVER', rgb('#4ae0e0'))
    for x in range(tx, tx + tw):
        if c.get(x, 15) == rgb('#4ae0e0'):
            c.px(x, 15, rgb('#c8fff8'))                                 # (paint catching the light along the top)
    for x in range(8, w - 8):
        y = 23 + round(1.2 * math.sin(x / 3.0))
        c.px(x, y, rgb('#2a9ad8')); c.px(x, y + 1, rgb('#1a6aa0'))
    thatch(c, 0, 2, w - 1, 9, fringe=3, seed=41)
    for x in range(4, w - 4, 7):                                        # the garland of hibiscus along the board
        F = tones(('#e83a4a', '#ff8a4a', '#f4c8d8')[x % 3], 0.16)
        for dx, dy, kk in ((0, -1, 3), (-1, 0, 2), (1, 0, 3), (0, 1, 1), (0, 0, 4)):
            c.px(x + dx, 27 + dy, F[kk])
        c.px(x + 3, 27, rgb('#3a8a3a')); c.px(x + 4, 28, rgb('#2a6a2a'))
    return c


def duck_board():
    """The duck race's stand: a little painted A-board (DUCK RACE, a duck on it, the race's rules in small lines) and
    beside it a tub of rubber ducks. 34 x 34."""
    c = Cv(34, 34)
    wd = Mat('#f4efe2', hi='#ffffff', lo='#b8b0a0')
    c.part(rows(1, 2, 22, 26), wd, hi='tl', lo='rb')
    # (DUCK and RACE each a dot clear of their band and of the duck: they ran into both, 2026-11-24)
    c.rect(2, 3, 21, 9, rgb('#2f7ad8'))
    mo.tiny(c, 12 - mo.tiny_w('DUCK') // 2, 4, 'DUCK', rgb('#ffffff'))
    mo.tiny(c, 12 - mo.tiny_w('RACE') // 2, 11, 'RACE', rgb('#e8343a'))
    for y in (19, 22):
        c.rect(4, y, 13 - (y % 3), y, rgb('#8a8a92'))
    c.part(ellipse(17, 21, 2.4, 2), Mat('#f2c230', hi='#ffe070', lo='#b08010'), hi='tl', lo='rb')
    c.px(20, 21, rgb('#f08a2a')); c.px(17, 20, rgb('#1a1a1e'))
    for x in (3, 19):
        c.rect(x, 27, x + 1, 33, rgb('#8a8278'))
    tub = Mat('#3aa8d8', hi='#7ad0f0', lo='#1a6a98')
    c.part(rows(22, 22, 33, 33), tub, hi='tl', lo='rb')
    for k, (dx, dy) in enumerate(((24, 19), (28, 18), (31, 20), (26, 21), (30, 22))):
        c.part(ellipse(dx, dy, 2, 1.6), Mat('#f2c230', hi='#ffe070', lo='#b08010'), hi='tl', lo='rb')
        c.px(dx + 2, dy, rgb('#f08a2a'))
    return c


def towel_rail(cols, w=46):
    """A rail of towels hung to dry: two posts and a bar, beach towels draped over it in stripes, their ends hanging
    down to different lengths, fringed. w x 30; its feet at the bottom corners."""
    c = Cv(w, 30)
    wd = Mat('#a07a50', hi='#c89c6a', lo='#6a4a2a')
    for x in (0, w - 3):
        c.part(rows(x, 3, x + 2, 29), wd, hi='l', lo='r')
    c.part(rows(0, 3, w - 1, 5), wd, hi='t', lo='b')
    n = len(cols)
    tw = (w - 6) // n
    for k, col in enumerate(cols):
        A = tones(col, 0.15)
        B = tones('#f8f4ea', 0.1)
        x0 = 3 + k * tw
        ln = 16 + hsh(k, 1, 44) % 6
        for y in range(5, 5 + ln):
            for x in range(x0, x0 + tw - 1):
                stripe = ((y - 5) // 3) % 2
                T = A if stripe else B
                kk = 3 if x == x0 else 1 if x == x0 + tw - 2 else 2
                if y < 7:
                    kk = min(4, kk + 1)                                 # over the bar, lit
                c.px(x, y, T[kk])
        for x in range(x0, x0 + tw - 1, 2):
            c.px(x, 5 + ln, A[1])
    return c


def shower():
    """An outdoor shower: a steel post with its head arched over, a pull chain, a round grate in the deck under it.
    18 x 46; its foot the middle of its bottom row."""
    c = Cv(18, 46)
    st = Mat('#c3c7cc', hi='#eef0f3', lo='#7f848b')
    c.part(rows(4, 4, 6, 45), st, hi='l', lo='r')
    for x in range(4, 14):
        c.px(x, 3, st.hi); c.px(x, 4, st.lo)
    c.part(ellipse(13, 6, 3, 1.6), st, hi='t', lo='b')
    for y in range(9, 26):
        c.px(9, y, rgb('#8a8e96') if y % 2 else rgb('#c3c7cc'))
    c.part(rows(8, 26, 10, 28), Mat('#d8342a', hi='#ff6a5a', lo='#901a18'), hi='t', lo='b')
    c.rect(2, 44, 6, 45, rgb('#6a6e76'))
    return c


def nozzle():
    """A spray jet on the river's bank: a short blue pipe up out of the deck, its brass nozzle angled at the water.
    8 x 14."""
    c = Cv(8, 14)
    c.part(rows(2, 4, 4, 13), Mat('#2f62d8', hi='#6a96f6', lo='#1b3c94'), hi='l', lo='r')
    c.part(rows(1, 1, 5, 4), Mat('#c8a040', hi='#f0d070', lo='#8a6a20'), hi='tl', lo='rb')
    c.rect(2, 5, 4, 5, rgb('#1a2a5a'))
    return c


def picnic_table(cols=('#bc9c72', '#e2caa0', '#7a6248')):
    """A picnic table seen from above and in front: its top of planks, a bench along each side, a striped umbrella's
    pole through the middle. Three pieces: the far bench, the table (and the near bench's... no: the near bench is
    its own, it is in front of whoever sits on it facing away). 44 x 34, each on the same canvas size."""
    far, table, nearb = Cv(44, 34), Cv(44, 34), Cv(44, 34)
    wd = Mat(cols[0], hi=cols[1], lo=cols[2])
    far.part(rows(4, 2, 39, 5), wd, hi='t', lo='b')
    for x in (6, 36):
        far.rect(x, 6, x + 1, 9, rgb(cols[2]))
    table.part(rows(0, 9, 43, 21), wd, hi='t', lo='b')
    for y in range(12, 21, 3):
        table.rect(1, y, 42, y, shade(wd.base, 0.3))                   # the gaps between its planks
        table.rect(1, y + 1, 42, y + 1, tint(wd.base, 0.12))
    for x in range(2, 42):
        for y in range(10, 21):
            if hsh(x // 5, y, 77) % 7 == 0 and table.get(x, y) == wd.base:
                table.px(x, y, shade(wd.base, 0.1))                     # weathered grain
    table.px(30, 14, rgb('#d8342a')); table.px(31, 14, rgb('#f4f0e6'))   # a ketchup bottle, a napkin
    table.rect(12, 15, 14, 16, rgb('#f4f0e6'))
    table.rect(1, 22, 42, 23, shade(wd.lo, 0.2))
    for x in (4, 38):
        table.rect(x, 22, x + 1, 28, rgb(cols[2]))
    nearb.part(rows(4, 26, 39, 29), wd, hi='t', lo='b')
    for x in (6, 36):
        nearb.rect(x, 30, x + 1, 33, rgb(cols[2]))
    return far, table, nearb


def rules_sign():
    """The river's rules on a post: RIVER RULES and three lines (feet first, one per tube, no diving). 52 x 42."""
    c = Cv(52, 42)
    c.part(rows(25, 24, 27, 41), Mat('#c3c7cc', hi='#eef0f3', lo='#7f848b'), hi='l', lo='r')
    c.part(rows(0, 0, 51, 27), Mat('#f8f4ea', hi='#ffffff', lo='#b8b0a0'), hi='tl', lo='rb')
    c.rect(1, 1, 50, 7, rgb('#2f7ad8'))
    mo.tiny(c, 26 - mo.tiny_w('RIVER RULES') // 2, 2, 'RIVER RULES', rgb('#ffffff'))      # (a dot clear of the band's edge)
    for k, w in enumerate(('FEET FIRST', 'ONE PER TUBE', 'NO DIVING')):
        mo.tiny(c, 3, 9 + k * 6, w, rgb('#3a3a48'))
    return c


def duck_sheet():
    """The rubber ducks for the race, ten across (12 x 12 each, two rows: bobbing up, and down): yellow and glossy, an
    orange beak, a black eye, each with a scarf in its own colour."""
    cols = ('#e8343a', '#2f7ad8', '#3aa84a', '#f06aa8', '#8a5ad8', '#20b8b0', '#f08a2a', '#1a1a2a', '#f4f0e6', '#a07a50')
    c = Cv(12 * len(cols), 24)
    Y = tones('#f6cc30', 0.15)
    for k, sc in enumerate(cols):
        S = tones(sc, 0.15)
        for row in (0, 1):
            ox, oy = k * 12, row * 12 + row
            b = Cv(12, 12)
            b.part(ellipse(5.5, 8, 5, 3), Mat(Y[2], hi=Y[4], lo=Y[0]), hi='tl', lo='rb')          # the body
            b.part(ellipse(4, 4, 2.8, 2.6), Mat(Y[2], hi=Y[4], lo=Y[1]), hi='tl', lo='rb')       # the head
            b.rect(9, 7, 10, 7, Y[3]); b.px(10, 6, Y[3])                                       # the tail, up
            b.rect(0, 4, 1, 5, rgb('#f08a2a')); b.px(0, 5, rgb('#c05a10'))                     # the beak
            b.px(3, 3, rgb('#1a1a1e')); b.px(3, 2, rgb('#ffffff'))
            b.rect(3, 6, 6, 6, S[2]); b.px(6, 7, S[1]); b.px(3, 6, S[3])                     # the scarf
            for x in range(1, 11):
                if b.get(x, 11) or b.get(x, 10):
                    b.px(x, 11, rgb('#bfeaf2'))                                               # the water line
            if row:
                for x in range(12):
                    for y in range(9, 12):
                        if b.get(x, y):
                            b.px(x, y, mix(b.get(x, y), rgb('#5ac8e0'), 0.55))
            c.paste(b, ox, row * 12)
    return c


def draw_steps(mc, R, s0, side, rails=True):
    """Steps down into the river from its bank at s0 (side 1: the outer bank, -1: the island's): three broad treads
    under the water, pale and lit along their nosings, the coping cut back over them, and a chrome handrail each side
    curving from the bank down into the water."""
    a = mc.base.a
    LAT, SM = R['LAT'], R['SMAP']
    LEN = R['LEN']
    for y in range(mc.H):
        for x in range(mc.W):
            l = LAT[y, x] * side
            ds = (SM[y, x] - s0 + LEN / 2) % LEN - LEN / 2
            if abs(ds) > 7 or not (0.5 < l <= 1.0):
                continue
            k = int((l - 0.5) / 0.5 * 3)
            cur = getp(a, x, y)
            col = mix(cur, rgb('#d8f0f0'), 0.25 + 0.15 * k)
            if abs(((l - 0.5) / 0.5 * 3) - round((l - 0.5) / 0.5 * 3)) < 0.12:
                col = mix(cur, rgb('#ffffff'), 0.5)                     # a nosing
            if abs(ds) > 6:
                col = shade(cur, 0.15)
            a[y, x, :3] = col
    if rails:
        for d in (-8, 8):
            x0, y0 = R['at_s'](s0 + d, side * 1.45)
            x1, y1 = R['at_s'](s0 + d, side * 0.82)
            n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
            for i in range(n + 1):
                t = i / n
                x = x0 + (x1 - x0) * t
                y = y0 + (y1 - y0) * t - 5 * math.sin(math.pi * min(1, t * 1.4))
                xi, yi = int(round(x)), int(round(y))
                if 0 <= xi < mc.W - 1 and 0 <= yi < mc.H:
                    a[yi, xi, :3] = rgb('#f4f8fa'); a[yi + 1, xi, :3] = rgb('#7a8088')
            for (xx, yy) in ((x0, y0), (x1, y1)):
                xi, yi = int(round(xx)), int(round(yy))
                a[yi, xi, :3] = rgb('#5a6068'); a[yi, xi + 1, :3] = rgb('#9aa0a8')


def draw_lamp(mc, x, y):
    """An underwater lamp in the channel's far wall: a round lens in a steel ring (the page lights it after dark)."""
    a = mc.base.a
    for dy in range(-2, 3):
        for dx in range(-3, 4):
            d = (dx / 3.4) ** 2 + (dy / 2.4) ** 2
            if d < 1:
                a[y + dy, x + dx, :3] = rgb('#e8f6f6') if d < 0.35 else rgb('#a8d8e0') if d < 0.7 else rgb('#5a7a88')
