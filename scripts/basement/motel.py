"""The desert motel pool: out on the bus, a roadside motel in the desert. Along the top, a huge sky over low desert
hills and mesas, saguaros on them and a far highway (the page colours the sky by the real hour, with a moon and stars
after dark). An L of rooms round two sides: a long wing across the top (rooms 1 to 8) and a second wing that comes
forward on the right (9 and 10), each room with its faded turquoise door and brass number, a window with its own
curtains and an air conditioner hung under it, a porch lamp; a concrete walkway along them with a pipe railing; the
office at the left end with its RING BELL sign in the window, and between them an alcove with the ice machine and the
soda machine. In the middle, the pool: a kidney of turquoise water, tiled at the waterline, its coping round it, the
diving board at the deep end, a ladder, lamps under the water; loungers and umbrellas round it, a little table with a
radio, three plastic flamingos. Gravel, cacti and rocks, palms in pots, a pink '59 parked
nose-in, a bug zapper on its hook; the tall neon sign by the road (SAGUARO MOTEL, an arrow of bulbs, NO VACANCY: the
page lights and buzzes it); and the bus stop on the sidewalk, the road along the bottom.

Walk into the pool and you sink to your shoulders; sit in a ring and drift; sit on the edge with your feet in. The page
is client/src/basement/motel.tsx, the server server/basement/motel.ts, the numbers both use motel-logic.ts.
SHELL = False: no basement, its own ground. No seasons (the desert)."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'The motel pool'
BLURB = 'Neon, a night swim, a float in a ring'
ORDER = 1230
SHELL = False
VIGNETTE = 0.12
GROUND = (6, 104, 522, 300)                      # where feet may go: the walkways, the lot, the deck and pool, the sidewalk
EXTRA = {}


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


bus = _load('bus_art')
art = _load('motel_art')

# ── where everything is ──
SKY_H = 52                                       # the sky band (rows 0..51): the page lays the hour's sky over it
ROOF = 50                                        # the parapet's top
WALL = (58, 100)                                 # the rooms' front wall, top and foot
WALKWAY = (101, 116)                             # the walkway along the long wing; its railing stands at its front edge
OFFICE = (6, 98)
ALCOVE = (98, 138)
ROOMS_X = 138                                    # the long wing's rooms: eight, 36 wide, from here
ROOM_W = 36
WING = (426, 522, 124, 166)                      # the forward wing: x0, x1, its wall's top and foot
WING_WALK = (167, 178)
DECK = (92, 126, 420, 266)                      # the pool deck: x0, y0, x1, y1
POOL_C = (258, 198, 122, 42)                     # the pool: a wide oval...
BITE_C = (268, 256, 58, 28)                      # ...with a bite out of its near side (the kidney)
WALK = (270, 300)                                # the sidewalk along the bottom (riders wait on it)
KERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333
STOP = (24, 296)                                 # the foot of the bus stop's pole
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (40, 298): the bus stands over x 0..146
BOARD = (108, 190)                               # the diving board's canvas's top left (its tip at x 169)
SIGN = (500, 292)                                # the foot of the neon sign's post
CAR = (444, 248)                                 # the foot of the parked car
DRIVE = (424, 472)                               # the driveway in off the road, x0, x1


def kidney_d(x, y):
    """How far out from the pool's middle a dot is (under 1: in the water): a wide oval with a bite out of its near side,
    the bite's corners rounded (a smooth maximum)."""
    cx, cy, rx, ry = POOL_C
    a = math.hypot((x - cx) / rx, (y - cy) / ry)
    bx, by, brx, bry = BITE_C
    b = 2 - math.hypot((x - bx) / brx, (y - by) / bry)             # under 1 outside the bite
    k = 0.35
    h = max(k - abs(a - b), 0) / k
    return max(a, b) + h * h * k / 4


def in_pool(x, y):
    return kidney_d(x, y) < 1


def pool_top(x):
    """The row of the pool's far edge in column x (or None)."""
    for y in range(POOL_C[1] - POOL_C[3] - 2, POOL_C[1] + 1):
        if in_pool(x, y):
            return y
    return None


def pool_bottom(x):
    for y in range(POOL_C[1] + POOL_C[3] + 2, POOL_C[1] - 1, -1):
        if in_pool(x, y):
            return y
    return None


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    art.setup(mc)
    T = L['things']

    def put(draw_, over=None, shadow=False, edge=True):
        """mc.put / mc.put_over for a scene with no walls (outlined on a canvas one dot bigger all round)."""
        t = Cv(W, H)
        draw_(t)
        a = np.pad(t.a, ((1, 1), (1, 1), (0, 0)))
        a = (mc.outline(a) if edge else a)[1:-1, 1:-1]
        m = a[..., 3] > 0
        if not m.any():
            return None
        if shadow:
            mc.foot_shadow(m)
        ys, xs = np.nonzero(m)
        x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
        if over is None:
            base.a[m] = a[m]
            return (x0, y0, x1, y1)
        for c0 in range(x0, x1 + 1, 200):                       # (in strips: the sheet they are packed on is 256 wide)
            c1 = min(x1, c0 + 199)
            if (a[y0:y1 + 1, c0:c1 + 1, 3] > 0).any():
                mc.occluders.append((a[y0:y1 + 1, c0:c1 + 1].copy(), dict(x=c0, y=y0, w=c1 - c0 + 1, h=y1 - y0 + 1, z=over)))
        return (x0, y0, x1, y1)

    def at(cv, x, y):
        return lambda c: c.paste(cv, x - cv.w // 2, y - cv.h + 1)

    def at_tl(cv, x, y):
        return lambda c: c.paste(cv, x, y)

    def shadow(cx, cy, rx, ry, k=0.3, seed=1):
        """A shadow on the ground: warm and violet in the desert light, soft at its edge."""
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + noise(x, y, 9, seed) * 0.2
                if d <= 1 and (d < 0.74 or (x + y) % 2 == 0) and 0 <= x < W and 0 <= y < H:
                    base.px(x, y, mix(base.get(x, y) or (0, 0, 0), (54, 30, 66), k))

    ctx = dict(put=put, at=at, at_tl=at_tl, shadow=shadow)
    base.a[..., 3] = 255
    sky = draw_sky(mc, L)
    draw_ground(mc, L, ctx)
    draw_road(mc, L, ctx)
    draw_pool(mc, L, ctx)
    draw_building(mc, L, ctx)
    draw_wing(mc, L, ctx)
    draw_office(mc, L, ctx)
    draw_poolside(mc, L, ctx)
    draw_lot(mc, L, ctx)
    draw_extras(mc, L, ctx)
    draw_sign(mc, L, ctx)
    draw_stop(mc, L, ctx)
    T['busLane'] = BUS_LANE
    T['status'] = 'At the motel pool'
    T['bg'] = 'var(--motel-bg, #d8b890)'
    T['sky'] = [0, 0, W, SKY_H]
    T['pool'] = dict(c=list(POOL_C), bite=list(BITE_C))
    # the sky's mask (where the page's sky shows) and the land's (everything else: the night lies over it)
    sm = mc.Cv(W, SKY_H)
    lm = mc.Cv(W, H)
    lm.a[..., :3] = 0
    lm.a[..., 3] = 255
    for y in range(SKY_H):
        for x in range(W):
            if sky[y, x]:
                sm.px(x, y, (255, 255, 255))
                lm.a[y, x, 3] = 0
    EXTRA['skymask'] = sm.a
    EXTRA['landmask'] = lm.a
    # the water's shape (the page lights it from under after dark, and ripples light across it)
    pm = mc.Cv(W, H)
    cx, cy, rx, ry = POOL_C
    for y in range(cy - ry - 2, cy + ry + 3):
        for x in range(cx - rx - 2, cx + rx + 3):
            if in_pool(x, y):
                pm.px(x, y, (255, 255, 255))
    # (but not under the diving board: it is drawn over the water, and so over the light the page puts on it)
    bd, (bx, by) = art.diving_board(), BOARD
    for yy in range(bd.h):
        for xx in range(bd.w):
            if bd.a[yy, xx, 3]:
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if 0 <= by + yy + dy < H and 0 <= bx + xx + dx < W:
                            pm.a[by + yy + dy, bx + xx + dx, 3] = 0
    EXTRA['poolmask'] = pm.a
    L['stands'] += [dict(x=60, y=150, face='down'), dict(x=90, y=230, face='right'), dict(x=150, y=144, face='down'),
                    dict(x=380, y=150, face='left'), dict(x=420, y=200, face='left'), dict(x=230, y=110, face='down'),
                    dict(x=390, y=230, face='left'), dict(x=120, y=246, face='right'), dict(x=300, y=282, face='up'),
                    dict(x=200, y=282, face='up'), dict(x=460, y=176, face='down')]


def vignette_k(mc):
    """How much make-basement's vignette will darken each dot (so a picture cut from the base before it matches)."""
    H, W = mc.H, mc.W
    ys, xs = np.mgrid[0:H, 0:W]
    dx = np.minimum(xs - 6, 521 - xs) / 90.0
    dy = np.minimum(ys - 4, mc.FLOOR_END - ys) / 70.0
    d = np.clip(np.minimum(dx, dy), 0, 1)
    return (1 - d) ** 2 * VIGNETTE


# ══════════ the sky and the desert beyond ══════════

def draw_sky(mc, L):
    """A daytime sky (the page lays the hour's over it), then the land under it, farthest first: a line of violet mesas,
    rose-tan hills, a nearer ridge of tan with creosote and small saguaros on it, and the highway across the flat in front
    of them with its telephone poles. Returns where the sky shows."""
    rgb, mix, shade, tint, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.noise, mc.hsh
    a = mc.base.a
    W = mc.W
    skym = np.zeros((SKY_H, W), bool)
    for y in range(SKY_H):
        t = y / (SKY_H - 1)
        col = mix(rgb('#5a9ee0'), rgb('#f4dcbc'), t ** 1.4)
        for x in range(W):
            a[y, x, :3] = col
            skym[y, x] = True

    def ridge(top_of, cols, seed, lit=0.5):
        """Fills from each column's top down to the horizon with land, lit on its slopes facing the left."""
        for x in range(W):
            t0 = top_of(x)
            slope = top_of(x + 1) - top_of(x - 1)
            for y in range(max(0, int(t0)), SKY_H):
                d = y - t0
                k = 2
                if slope > 0.4:
                    k = 3                                                         # facing the sun (the left)
                elif slope < -0.4:
                    k = 1
                if d < 1:
                    k = min(4, k + 1)
                n = noise(x, y, 5, seed)
                if n > 0.45:
                    k = min(4, k + 1)
                elif n < -0.5:
                    k = max(0, k - 1)
                if (x * 3 + y * 7) % 11 == 0 and d > 2:
                    k = max(0, k - 1)                                             # strata
                a[y, x, :3] = cols[k]
                skym[y, x] = False

    # the mesas: flat tops, sheer sides
    mesa = [rgb(x) for x in ('#7a6488', '#8e7698', '#a28aa8', '#b8a0b8', '#ccb8c8')]

    def mesa_top(x):
        best = 60
        for (x0, x1, top) in ((20, 92, 24), (70, 120, 30), (300, 390, 22), (380, 410, 28), (470, 540, 26)):
            if x0 <= x <= x1:
                edge = min(x - x0, x1 - x)
                best = min(best, top + max(0, 4 - edge) * 3 + noise(x, 0, 6, 3) * 1.2)
        best = min(best, 40 + 3 * math.sin(x / 29.0) + noise(x, 0, 14, 4) * 3)
        return best
    ridge(mesa_top, mesa, 11)
    # rose-tan hills, rolling
    hill = [rgb(x) for x in ('#a8705a', '#bc8268', '#d09a7a', '#e0b08c', '#ecc6a2')]
    ridge(lambda x: 42 + 4 * math.sin(x / 37.0 + 1) + 2 * math.sin(x / 13.0) + noise(x, 1, 10, 5) * 2, hill, 12)
    # the near ridge, tan, with scrub
    near = [rgb(x) for x in ('#b48a5a', '#c89c68', '#d8b07a', '#e6c48e', '#f0d4a4')]
    ridge(lambda x: 46 + 2 * math.sin(x / 23.0 + 2) + noise(x, 2, 8, 6) * 1.5, near, 13)
    for x in range(4, W, 7):                                                     # creosote, dark dots of it
        y = 47 + hsh(x, 1, 14) % 5
        if y < SKY_H and hsh(x, 2, 14) % 3:
            a[y, x, :3] = rgb('#6a7a44'); a[y, x + 1, :3] = rgb('#4e5e34')
    # small far saguaros on the ridges
    for (x, y, h) in ((44, 44, 6), (130, 42, 5), (176, 45, 7), (248, 43, 5), (352, 44, 6), (420, 42, 5), (502, 45, 6)):
        for k in range(h):
            a[y - k, x, :3] = rgb('#4e6a3e'); skym[y - k, x] = False
            if 0 < y - k:
                a[y - k, x + 1, :3] = rgb('#3a5230'); skym[y - k, x + 1] = False
        ay = y - h // 2
        a[ay, x - 1, :3] = rgb('#4e6a3e'); a[ay - 1, x - 1, :3] = rgb('#4e6a3e'); skym[ay, x - 1] = skym[ay - 1, x - 1] = False
        a[ay + 1, x + 2, :3] = rgb('#3a5230'); a[ay, x + 2, :3] = rgb('#3a5230'); skym[ay + 1, x + 2] = skym[ay, x + 2] = False
    # the far highway across the flat, and its poles
    for x in range(W):
        a[49, x, :3] = rgb('#5a5458'); a[50, x, :3] = rgb('#6e686a')
        if (x // 5) % 3 == 0:
            a[50, x, :3] = rgb('#d8c070')
        a[51, x, :3] = rgb('#c8a478')
        skym[49:52, x] = False
    for x in range(10, W, 46):
        for y in range(40, 49):
            a[y, x, :3] = rgb('#5a4a3a'); skym[y, x] = False
        a[41, x - 1, :3] = rgb('#5a4a3a'); a[41, x + 1, :3] = rgb('#5a4a3a'); skym[41, x - 1] = skym[41, x + 1] = False
    for y in range(41, 44):                                                       # the wires, sagging
        pass
    for x in range(10, W - 46, 46):
        for i in range(46):
            sag = int(round(2 * math.sin(math.pi * i / 46)))
            yy = 41 + sag
            if not skym[yy, x + i]:
                continue
            a[yy, x + i, :3] = mix(tuple(int(v) for v in a[yy, x + i, :3]), rgb('#3a3036'), 0.5)
    L['things']['highway'] = 50
    return skym


# ══════════ the ground ══════════

def gravel(mc, x, y):
    """Decomposed granite, raked: warm tan with grit of every colour in it, slow lumps of light and shade."""
    rgb, mix, shade, tint, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.noise, mc.hsh
    c = rgb('#cba57a')
    n = noise(x, y, 16, 31) * 0.6 + noise(x, y, 5, 32) * 0.4
    c = tint(c, 0.12 * n) if n > 0 else shade(c, -0.12 * n)
    h = hsh(x, y, 33) % 23
    if h == 0:
        c = rgb('#8a6a4a')
    elif h == 1:
        c = rgb('#f0dcb8')
    elif h == 2:
        c = rgb('#a87a5a')
    elif h == 3 and hsh(x, y, 34) % 3 == 0:
        c = rgb('#c8b8a8')
    elif h == 4:
        c = shade(c, 0.12)
    # pebbles: a lit dot with its shadow under it
    if hsh(x // 3, y // 3, 35) % 41 == 0 and x % 3 == 1 and y % 3 == 1:
        c = rgb('#e8d4b4')
    if hsh(x // 3, (y - 1) // 3, 35) % 41 == 0 and x % 3 == 1 and (y - 1) % 3 == 1:
        c = shade(c, 0.25)
    return c


def asphalt(mc, x, y, faded=True):
    rgb, mix, shade, tint, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.noise, mc.hsh
    tar = [rgb(v) for v in ('#4a4a50', '#58585e', '#66666c', '#74747a', '#86868a')] if faded else \
        [rgb(v) for v in ('#2c2c32', '#36363c', '#404046', '#4a4a50', '#5a5a60')]
    h = hsh(x, y, 41) % 100
    k = 2 if h < 55 else 1 if h < 75 else 3 if h < 92 else 0 if h < 96 else 4
    c = tar[k]
    n = noise(x, y, 18, 42)
    if n > 0.3:
        c = mix(c, rgb('#b89a78'), 0.18 * (n - 0.3) / 0.7 + 0.05)                  # sand blown over it
    # cracks, wandering
    if abs(noise(x, y, 23, 43)) < 0.018:
        c = shade(c, 0.35)
    return c


def draw_ground(mc, L, ctx):
    """Gravel over the whole lot, asphalt on the parking side, sidewalk and the deck drawn later over it; a raked path to
    the office; the odd tyre track."""
    a = mc.base.a
    rgb, mix, shade, noise = mc.rgb, mc.mix, mc.shade, mc.noise
    for y in range(SKY_H, WALK[0]):
        for x in range(mc.W):
            if x >= DECK[2] and y >= WING_WALK[1] + 1:
                a[y, x, :3] = asphalt(mc, x, y)
            else:
                a[y, x, :3] = gravel(mc, x, y)
    # parking lines on the asphalt (faded white), and the oil stain in the empty stall
    for xl in (DECK[2] + 1, DECK[2] + 49):
        for y in range(WING_WALK[1] + 6, 252):
            if mc.hsh(xl, y, 44) % 5:
                a[y, xl, :3] = mix(tuple(int(v) for v in a[y, xl, :3]), rgb('#e8e4d8'), 0.7)
                a[y, xl + 1, :3] = mix(tuple(int(v) for v in a[y, xl + 1, :3]), rgb('#e8e4d8'), 0.45)
    for y in range(232, 250):
        for x in range(482, 502):
            d = ((x - 492) / 10) ** 2 + ((y - 241) / 9) ** 2 + noise(x, y, 4, 45) * 0.3
            if d < 1:
                a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), rgb('#1a1a22'), 0.45 if d < 0.5 else 0.25)
    # the edge where gravel meets asphalt: a lip of sand
    for y in range(WING_WALK[1] + 1, WALK[0]):
        for x in range(DECK[2] - 2, DECK[2] + 3):
            a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), rgb('#c8a478'), 0.5)
    # tyre tracks into the gravel by the office, curving
    for k in range(-1, 2, 2):
        for i in range(0, 120):
            t = i / 119
            x = int(20 + 70 * t + k * 5)
            y = int(266 - 120 * t + 18 * math.sin(t * 3))
            if 0 <= y < mc.H and mc.hsh(x, y, 46) % 3:
                a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.12)


def draw_road(mc, L, ctx):
    """The sidewalk (concrete slabs, sand in their joints), the kerb, and the road: sun-bleached asphalt, sand drifted at
    its edges, a faded yellow centre line, the bus stop's box painted at the stop, and the driveway in."""
    rgb, mix, shade, tint, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.noise, mc.hsh
    a = mc.base.a
    # the strip of landscaping between the deck/lot and the sidewalk: river rock along a little curb
    for y in range(WALK[0] - 4, WALK[0]):
        for x in range(mc.W):
            if DRIVE[0] <= x <= DRIVE[1]:
                continue
            a[y, x, :3] = rgb('#b8b0a4') if y == WALK[0] - 4 else rgb('#9a9286') if y == WALK[0] - 1 else rgb('#cac2b6')
    for y in range(WALK[0], mc.H):
        for x in range(mc.W):
            if y <= WALK[1]:
                n = noise(x, y, 12, 50)
                col = rgb('#d4ccbe') if n > 0.2 else rgb('#c8c0b2') if n > -0.3 else rgb('#bcb4a6')
                h = hsh(x, y, 51) % 31
                if h == 0:
                    col = rgb('#a89c8a')
                elif h == 1:
                    col = rgb('#e6dfd2')
                if (x % 30 == 0) or y == WALK[0]:
                    col = shade(col, 0.22)                              # the slabs' joints
                elif x % 30 == 1 or y == WALK[0] + 1:
                    col = tint(col, 0.1)
                if y >= WALK[1] - 1:
                    col = shade(col, 0.12)
                if DRIVE[0] <= x <= DRIVE[1]:
                    col = shade(col, 0.06)                              # (the drive's apron, a little darker)
            elif y <= KERB[1]:
                kk = y - KERB[0]
                col = rgb(('#ece6da', '#c8c0b2', '#8e887c', '#5e5a54')[kk])
                if DRIVE[0] <= x <= DRIVE[1]:
                    col = rgb(('#c8c0b2', '#bcb4a6', '#aaa294', '#8e887c')[kk])   # the dropped kerb
                if x % 44 == 0 and kk > 0:
                    col = shade(col, 0.2)
            else:
                col = asphalt(mc, x, y, faded=False)
                if y < ROAD[0] + 3:
                    col = mix(col, rgb('#c8a478'), 0.55 - 0.15 * (y - ROAD[0]))   # sand along the gutter
                if ROAD[0] + 13 <= y <= ROAD[0] + 14 and x % 30 < 16:
                    col = mix(col, rgb('#e0c040'), 0.55)               # the centre line, faded
            a[y, x, :3] = col
    # the bus stop's box on the road, and its paving where riders wait
    yel = rgb('#e8c43a')
    fx = EXIT['foot']['x']
    sx0, sx1 = max(1, fx - 38), fx + 132
    for x in range(sx0, sx1 + 1):
        for y in (ROAD[0] + 4, ROAD[0] + 5):
            if hsh(x, y, 52) % 4:
                a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), yel, 0.7)
    t = mc.Cv(mc.W, mc.H)
    mc.sign(t, (sx0 + sx1) // 2 - 16, ROAD[0] + 17, 'BUS STOP', 1, yel)
    for y, x in zip(*np.nonzero(t.a[..., 3] > 0)):
        if hsh(x, y, 53) % 5:
            a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), yel, 0.7)
    for y in range(WALK[1] - 4, WALK[1] + 1):
        for x in range(fx - 12, fx + 13):
            a[y, x, :3] = rgb('#c09a5a') if (x + y) % 2 else rgb('#a8844a')
            if x in (fx - 12, fx + 12):
                a[y, x, :3] = rgb('#6e6c66')


# ══════════ the pool ══════════

WATER = ('#0e5a78', '#16728e', '#1f8aa4', '#2ea4ba', '#46bccc', '#72d4dc', '#b4ecf0', '#ffffff')


def draw_pool(mc, L, ctx):
    """The deck (pale, broom-finished, its joints in a grid, wet round the edge), the coping round the pool (cream stones,
    lit on their far edge), a band of blue mosaic tile at the waterline on the far wall, and the water: deepest at the
    board's end, light netted across its floor, the sky's sheen on its near half, the drain and the depth marks."""
    rgb, mix, shade, tint, Mat, Cv, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.noise, mc.hsh
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    a = mc.base.a
    WT = [rgb(x) for x in WATER]
    dx0, dy0, dx1, dy1 = DECK
    # the deck: salmon-cream cool-deck, its splatter texture lit
    for y in range(dy0, dy1 + 1):
        for x in range(dx0, dx1 + 1):
            # rounded corners
            cx_ = min(x - dx0, dx1 - x)
            cy_ = min(y - dy0, dy1 - y)
            if cx_ < 6 and cy_ < 6 and (6 - cx_) ** 2 + (6 - cy_) ** 2 > 36:
                continue
            n = noise(x, y, 3, 60)
            col = rgb('#ecd8c4') if n > 0.25 else rgb('#e2ccb6') if n > -0.25 else rgb('#d6bea8')
            if hsh(x, y, 61) % 17 == 0:
                col = rgb('#f6e8d8')
            if (x - dx0) % 32 == 0 or (y - dy0) % 34 == 0:
                col = rgb('#b8a08a')                                    # the saw-cut joints
            elif (x - dx0) % 32 == 1 or (y - dy0) % 34 == 1:
                col = rgb('#f2e2d0')
            if cx_ < 1 or cy_ < 1:
                col = rgb('#f8ecdc') if (x == dx0 or y == dy0) else rgb('#a8907a')
            a[y, x, :3] = col
    for x in range(dx0, dx1 + 1):                                       # the deck's edge, a step down to the gravel
        for k in range(2):
            if DECK[3] + 1 + k < mc.H:
                a[dy1 + 1 + k, x, :3] = mix(tuple(int(v) for v in a[dy1 + 1 + k, x, :3]), (54, 30, 66), 0.3 - 0.12 * k)
    # wet round the pool: darker, splashed, footprints toward the board and the ladder
    for y in range(dy0, dy1 + 1):
        for x in range(dx0, dx1 + 1):
            d = kidney_d(x, y)
            if 1.0 <= d < 1.25 + noise(x, y, 6, 62) * 0.12 and hsh(x, y, 63) % 3:
                a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.12)
    for (x0, y0, x1, y1) in ((112, 244, 136, 196), (330, 150, 300, 162), (200, 258, 220, 232)):
        n = 7
        for i in range(n):
            t = i / (n - 1)
            px, py = int(x0 + (x1 - x0) * t + (2 if i % 2 else -2)), int(y0 + (y1 - y0) * t)
            for (fx, fy) in ((0, 0), (1, 0), (0, 1), (1, 1), (0, -1)):
                a[py + fy, px + fx, :3] = shade(tuple(int(v) for v in a[py + fy, px + fx, :3]), 0.2)
    # the water
    cx, cy, rx, ry = POOL_C
    for y in range(cy - ry - 4, cy + ry + 5):
        for x in range(cx - rx - 4, cx + rx + 5):
            d = kidney_d(x, y)
            if d >= 1:
                continue
            u = (x - (cx - rx)) / (2 * rx)                              # 0 at the deep end (the board's), 1 at the shallow
            deep = (1 - d) * 0.7 + (1 - u) * 0.6
            i = 1 if deep > 0.95 else 2 if deep > 0.6 else 3 if deep > 0.3 else 4
            if d > 0.93:
                i = 4                                                   # (the floor rising to the wall)
            # the far wall's inner face (seen over the near rim), in shadow, its tile at the top
            up = max(0.0, (cy - y) / ry)
            col = WT[i]
            # light netted across the floor
            c1 = abs(noise(x, y * 1.6, 7, 64) + noise(x, y * 1.6, 4, 65) * 0.5)
            if c1 < 0.07:
                col = mix(col, WT[6], 0.55)
            elif c1 < 0.13:
                col = mix(col, WT[5], 0.35)
            # the sky's sheen across the near half
            ramp = max(0.0, min(1.0, (y - cy) / ry / 0.6 + noise(x, y, 5, 66) * 0.3))
            band = math.sin(x / 7.0 + noise(x, y, 6, 67) * 2.5 + y * 0.8)
            if ramp > 0 and band > 1 - 0.5 * ramp and d < 0.9:
                col = mix(col, WT[6], 0.35 * ramp)
            if hsh(x // 2, y, 68) % 233 == 0 and d < 0.85:
                col = WT[7]
            a[y, x, :3] = col
    # the far wall: its inner face showing as a band just inside the far edge, tile at the top, shadow under
    for x in range(cx - rx, cx + rx + 1):
        top = pool_top(x)
        if top is None:
            continue
        span = (x - (cx - rx)) / (2 * rx)
        hgt = int(round(5 * math.sqrt(max(0.0, 1 - (2 * span - 1) ** 2))))       # tallest straight across from us
        for k in range(hgt + 2):
            y = top + k
            if not in_pool(x, y):
                continue
            if k < 2:
                # the tile band: a mosaic of blues and white, lit on top
                tile = (x // 2 + k) % 4
                col = rgb(('#2a5ac8', '#4a8ae8', '#f0f4f8', '#1a3a9a')[tile]) if k == 0 else rgb(('#1a46a8', '#3a72c8', '#c8d8f0', '#14307a')[tile])
            elif k < hgt:
                col = mix(rgb('#2e8aa8'), rgb('#164e6a'), (k - 2) / max(1, hgt))    # the wall's face, under the water
            else:
                col = shade(tuple(int(v) for v in a[y, x, :3]), 0.2)                # its shadow on the floor
            a[y, x, :3] = col
    # the coping: cream stones round the edge, each its own block, lit on the side away from the water
    for y in range(cy - ry - 6, cy + ry + 7):
        for x in range(cx - rx - 6, cx + rx + 7):
            d = kidney_d(x, y)
            if not (1.0 <= d < 1.0 + 4.0 / (ry * 0.9 + (rx - ry) * 0.15 * abs(x - cx) / rx)):
                continue
            ang = math.atan2((y - cy) / ry, (x - cx) / rx)
            blk = int((ang + math.pi) / (2 * math.pi) * 64)
            col = rgb('#f4ead8') if blk % 2 else rgb('#ece0cc')
            if int((ang + math.pi) / (2 * math.pi) * 64 * 4) % 4 == 0:
                col = rgb('#b8a88e')                                    # the joint between two stones
            # its lip toward the water in shade; on the near rim the stone's face toward us shows
            if kidney_d(x, y + 1) < 1 or kidney_d(x + 1, y) < 1 or kidney_d(x - 1, y) < 1:
                col = rgb('#a8987e') if y < cy else rgb('#fffaf0')
            if kidney_d(x, y - 1) < 1 and y > cy:
                col = rgb('#fffaf0')                                    # the near rim's lit top edge
            a[y, x, :3] = col
    # the near rim's face (the coping's edge toward us, over the water's line)
    for x in range(cx - rx, cx + rx + 1):
        yb = pool_bottom(x)
        if yb is None:
            continue
        for k in (1, 2):
            if not in_pool(x, yb + k):
                pass
    # depth marks on the coping: 9 FT at the deep end, 3 FT at the shallow
    t = Cv(mc.W, mc.H)
    for (tx, tt) in ((156, '9FT'), (344, '3FT')):                          # (clear of the pool's edge and the ladder)
        art.tiny(t, tx - 5, min(pool_top(x) for x in range(tx - 6, tx + 7)) - 9, tt, rgb('#1a3a8a'))
    for y, x in zip(*np.nonzero(t.a[..., 3] > 0)):
        a[y, x, :3] = t.a[y, x, :3]
    # the drain, under the deep end, and the lamps in the far wall (lit by the page after dark)
    for (dx, dy) in ((0, 0), (1, 0), (2, 0), (0, 1), (2, 1), (0, 2), (1, 2), (2, 2)):
        a[200 + dy, 172 + dx, :3] = rgb('#0a3a54')
    a[201, 173, :3] = rgb('#3a7a94')
    L['things']['lamps'] = []
    for lx in (200, 316):
        ly = pool_top(lx) + 3
        for y in range(ly - 2, ly + 3):
            for x in range(lx - 3, lx + 4):
                d = ((x - lx) / 3.5) ** 2 + ((y - ly) / 2.5) ** 2
                if d < 1:
                    a[y, x, :3] = rgb('#e8f4f4') if d < 0.4 else rgb('#9ac8d0')
        L['things']['lamps'].append([lx, ly])
        mc.light(lx, ly + 20, 70, 32, '#6ae8ff', 0.3)
    mc.light(cx, cy, rx + 10, ry + 8, '#4ad0f0', 0.22)


# ══════════ the long wing ══════════

def stucco(mc, x, y, seed=0):
    rgb, mix, shade, tint, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.noise, mc.hsh
    c = rgb('#ecd8b6')
    n = noise(x, y, 4, 70 + seed)
    if n > 0.4:
        c = rgb('#f6e6c8')
    elif n < -0.45:
        c = rgb('#dcc49e')
    h = hsh(x, y, 71 + seed) % 9
    if h == 0:
        c = shade(c, 0.08)
    elif h == 1:
        c = tint(c, 0.12)
    return c


def roof_strip(mc, x0, x1, y0, y1):
    """A flat roof seen from above: its parapet's coping (terracotta, lit along its top), the tar and gravel inside it."""
    rgb, shade, tint, hsh, noise = mc.rgb, mc.shade, mc.tint, mc.hsh, mc.noise
    a = mc.base.a
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            edge = min(x - x0, x1 - x, y - y0, y1 - y)
            if edge < 2:
                col = rgb('#d4784a') if (y - y0 < 1 or x - x0 < 1) else rgb('#b45a34') if edge == 1 else rgb('#8a3e22')
                if y1 - y < 2:
                    col = rgb('#e88a58') if y1 - y == 1 else rgb('#a04a2a')   # the front coping, its top lit
            else:
                n = hsh(x, y, 72) % 6
                col = rgb('#a8a096') if n < 2 else rgb('#8e867c') if n < 4 else rgb('#bab2a6') if n < 5 else rgb('#6e675e')
                if noise(x, y, 9, 73) > 0.5:
                    col = shade(col, 0.1)
                if edge == 2:
                    col = shade(col, 0.25)                                    # in the parapet's shadow
            a[y, x, :3] = col


def room_front(mc, ctx, rx, wall, n, lamp=True, curtain=None):
    """One room's frontage on a wall: its door, its window with curtains, the air conditioner under it, the porch lamp at
    its left, its number. rx is the room's left edge; wall = (top, foot)."""
    put, at_tl = ctx['put'], ctx['at_tl']
    rgb = mc.rgb
    top, foot = wall
    d = art.door(n, wear=(n * 37) % 3)
    put(at_tl(d, rx + 4, foot - 27))
    w = art.window(curtain or art.CURTAINS[(n - 1) % len(art.CURTAINS)], open_=0.2 + ((n * 7) % 5) * 0.12, seed=n)
    put(at_tl(w, rx + 20, foot - 34))
    ac = art.ac_unit(seed=n)
    put(at_tl(ac, rx + 20, foot - 18))
    # the drip line down the wall from it, and a damp patch under it on the walkway
    a = mc.base.a
    for y in range(foot - 8, foot + 1):
        a[y, rx + 26, :3] = mc.shade(tuple(int(v) for v in a[y, rx + 26, :3]), 0.18)
    if lamp:
        lp = art.wall_lamp()
        put(at_tl(lp, rx, top + 8))
        mc.light(rx + 2, foot + 4, 22, 14, '#ffd890', 0.24)
    return dict(door=[rx + 4, foot - 27, 14, 28], window=[rx + 21, foot - 33, 14, 11], n=n)


def draw_building(mc, L, ctx):
    """The long wing across the top: its roof (a strip of it, seen from above), the stucco wall with a teal band at its
    foot, eight rooms in a row, the concrete walkway along them with doormats and a few things left out, and its pipe
    railing (in front of whoever is on the walkway), with two gaps where steps come down to the lot."""
    rgb, mix, shade, tint, Mat, Cv, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.noise, mc.hsh
    put, at, at_tl, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['shadow']
    a = mc.base.a
    T = L['things']
    x0, x1 = OFFICE[0], WING[0] - 1
    roof_strip(mc, x0, x1, ROOF, WALL[0] - 1)
    for y in range(WALL[0], WALL[1] + 1):
        for x in range(x0, x1 + 1):
            col = stucco(mc, x, y)
            k = y - WALL[0]
            if k < 3:
                col = shade(col, 0.32 - 0.1 * k)                       # under the coping, in its shadow
            if WALL[1] - y < 4:
                col = rgb('#3a8a84') if WALL[1] - y > 1 else rgb('#2a6662') if WALL[1] - y == 1 else rgb('#1e4a48')  # the teal band
                if WALL[1] - y == 3:
                    col = rgb('#5ab0a6')
            a[y, x, :3] = col
    # the alcove: set back into the wall, in shade, its own darker floor
    for y in range(WALL[0] + 4, WALL[1] + 1):
        for x in range(ALCOVE[0] + 2, ALCOVE[1] - 1):
            col = shade(stucco(mc, x, y, 3), 0.3 + (0.12 if x < ALCOVE[0] + 5 else 0))
            if y > WALL[1] - 3:
                col = shade(rgb('#b8ae9e'), 0.3)
            a[y, x, :3] = col
    for y in range(WALL[0] + 4, WALL[1] + 1):
        a[y, ALCOVE[0] + 1, :3] = rgb('#fff2d8')                       # its lit jamb
        a[y, ALCOVE[1] - 1, :3] = rgb('#8a7458')
    for x in range(ALCOVE[0] + 1, ALCOVE[1]):
        a[WALL[0] + 3, x, :3] = rgb('#7a6448')
    # the walkway
    w0, w1 = WALKWAY
    for y in range(w0, w1 + 3):
        for x in range(x0, x1 + 1):
            n = noise(x, y, 8, 74)
            col = rgb('#d8d0c2') if n > 0.2 else rgb('#cec6b6') if n > -0.3 else rgb('#c4bcac')
            if hsh(x, y, 75) % 19 == 0:
                col = rgb('#b4ac9c')
            if y < w0 + 3:
                col = shade(col, 0.22 - 0.07 * (y - w0))               # the wall's foot, in its shadow
            if (x - ROOMS_X) % ROOM_W == 0 and x >= ROOMS_X:
                col = shade(col, 0.2)                                   # a joint at each room
            if y >= w1 + 1:
                col = rgb('#b0a898') if y == w1 + 1 else rgb('#8a8274')     # its edge, a step down to the lot
            a[y, x, :3] = col
    # the rooms
    T['rooms'] = []
    for k in range(8):
        rx = ROOMS_X + k * ROOM_W
        T['rooms'].append(room_front(mc, ctx, rx, WALL, k + 1))
        # a doormat
        for y in range(WALL[1] + 2, WALL[1] + 6):
            for x in range(rx + 3, rx + 19):
                col = rgb('#8a5a3a') if (x + y) % 2 else rgb('#7a4a2e')
                if y == WALL[1] + 2 or x == rx + 3:
                    col = rgb('#a8764e')
                a[y, x, :3] = col
    # what is left out on the walkway: a room-service tray, an ice bucket, flip-flops, a chair
    tray = Cv(12, 6)
    tray.part(mc.rows(0, 0, 11, 5), Mat('#c8ccd0', hi='#f0f4f6', lo='#8a9096'), hi='tl', lo='rb')
    tray.rect(2, 1, 5, 3, rgb('#f6f2ea')); tray.px(3, 2, rgb('#d84a2a')); tray.rect(7, 1, 9, 4, rgb('#e8e0c8')); tray.px(8, 2, rgb('#c89a4a'))
    put(at_tl(tray, ROOMS_X + 2 * ROOM_W + 22, WALL[1] + 4))
    put(at(art.cooler_bucket(), ROOMS_X + 5 * ROOM_W + 22, WALL[1] + 9), shadow=True)
    for (fx, fy, col) in ((ROOMS_X + 6 * ROOM_W + 24, WALL[1] + 6, '#ff5a8a'), (ROOMS_X + 6 * ROOM_W + 28, WALL[1] + 7, '#ff5a8a')):
        for dy in range(4):
            a[fy + dy, fx, :3] = rgb(col); a[fy + dy, fx + 1, :3] = rgb('#c83a6a')
    mc.block(x0, ROOF, x1, WALL[1])
    # nobody walks on the walkway or in front of the office (2026-11-24): stood against the wall a person is as
    # tall as the doors and breaks the depth; they keep to the lot in front of the railing
    mc.block(OFFICE[0], WALL[1], WING[0], WALKWAY[1] - 2)
    T['walkChairs'] = []
    # two plastic chairs out on the walkway, by rooms 3 and 7 (seats)
    for k in (2, 6):
        cx = ROOMS_X + k * ROOM_W + ROOM_W - 2
        ch = art.patio_chair()
        put(at(ch, cx, WALL[1] + 12), shadow=True)
        # (not seats: nobody stands on the walkway, where a person would dwarf the rooms' doors)
    # the railing along the walkway's front, with gaps for the steps down
    gaps = [(ROOMS_X + ROOM_W + 14, ROOMS_X + ROOM_W + 32), (ROOMS_X + 5 * ROOM_W + 14, ROOMS_X + 5 * ROOM_W + 32)]
    teal = Mat('#3a9a92', hi='#7ad0c4', lo='#1e5e58')
    ry = WALKWAY[1]
    rx0 = ALCOVE[1] - 2

    def railing(c):
        segs = []
        s = rx0
        for g0, g1 in gaps:
            segs.append((s, g0))
            s = g1
        segs.append((s, x1))
        for s0, s1 in segs:
            for x in range(s0, s1 + 1):
                c.px(x, ry - 9, teal.hi); c.px(x, ry - 8, teal.lo)     # the top rail
                c.px(x, ry - 4, teal.base)                             # the middle rail
            for x in list(range(s0, s1 - 1, 12)) + [s1 - 1]:
                for y in range(ry - 9, ry + 1):
                    c.px(x, y, teal.hi if y < ry - 7 else teal.base); c.px(x + 1, y, teal.lo)
        return segs
    put(railing, over=ry + 1)
    segs = []
    s = rx0
    for g0, g1 in gaps:
        segs.append((s, g0)); s = g1
    segs.append((s, x1))
    for s0, s1 in segs:
        mc.block(s0, ry - 1, s1 + 1, ry)
    # the steps down at the gaps: two treads of concrete, lit on top
    for g0, g1 in gaps:
        for y in range(ry + 1, ry + 6):
            for x in range(g0 + 2, g1):
                k = y - ry - 1
                a[y, x, :3] = rgb('#e2dace') if k in (0, 3) else rgb('#b8b0a2') if k in (1, 4) else rgb('#cec6b8')
    T['railTowel'] = None
    # a beach towel hung over the railing to dry
    def towel(c):
        tx = ROOMS_X + 3 * ROOM_W + 8
        for y in range(ry - 9, ry - 1):
            for x in range(tx, tx + 12):
                band = (x - tx) // 3 % 2
                col = rgb('#f0c030') if band else rgb('#e8503a')
                if y > ry - 3:
                    col = mc.shade(col, 0.2)
                c.px(x, y, col)
    put(towel, over=ry + 2)


# ══════════ the forward wing ══════════

def draw_wing(mc, L, ctx):
    """The wing that comes forward on the right: its big flat roof seen from above (tar and gravel inside a terracotta
    parapet, an evaporative cooler, vent pipes, a TV aerial), its front wall with rooms 9 and 10, and its walkway."""
    rgb, mix, shade, tint, Mat, Cv, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.noise, mc.hsh
    put, at, at_tl, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['shadow']
    a = mc.base.a
    T = L['things']
    x0, x1, wt, wf = WING
    roof_strip(mc, x0, mc.W - 1, ROOF, wt - 1)
    # its west face, the edge seen side-on: a strip of stucco in shade where it stands up off the walkway
    for y in range(WALL[1] + 1, wt + 2):
        for x in range(x0, x0 + 3):
            a[y, x, :3] = shade(stucco(mc, x, y, 5), 0.35)
    for y in range(wt, wf + 1):
        for x in range(x0, mc.W):
            col = stucco(mc, x, y, 4)
            k = y - wt
            if k < 3:
                col = shade(col, 0.32 - 0.1 * k)
            if wf - y < 4:
                col = rgb('#3a8a84') if wf - y > 1 else rgb('#2a6662') if wf - y == 1 else rgb('#1e4a48')
                if wf - y == 3:
                    col = rgb('#5ab0a6')
            if x < x0 + 3:
                col = shade(col, 0.15)
            a[y, x, :3] = col
    for y in range(WING_WALK[0], WING_WALK[1] + 3):
        for x in range(x0, mc.W):
            n = noise(x, y, 8, 76)
            col = rgb('#d8d0c2') if n > 0.2 else rgb('#cec6b6') if n > -0.3 else rgb('#c4bcac')
            if y < WING_WALK[0] + 3:
                col = shade(col, 0.22 - 0.07 * (y - WING_WALK[0]))
            if y >= WING_WALK[1] + 1:
                col = rgb('#b0a898') if y == WING_WALK[1] + 1 else rgb('#8a8274')
            a[y, x, :3] = col
    # its shadow cast on the walkway of the long wing (the sun from the top left: down and to the right of it, so only
    # a sliver where its corner is)
    for y in range(WALKWAY[0], WALKWAY[1] + 1):
        for x in range(x0 - 2, x0):
            a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.18)
    for k, rx in enumerate((x0 + 4, x0 + 50)):
        T['rooms'].append(room_front(mc, ctx, rx, (wt, wf), 9 + k))
        for y in range(wf + 2, wf + 6):
            for x in range(rx + 3, rx + 19):
                col = rgb('#8a5a3a') if (x + y) % 2 else rgb('#7a4a2e')
                if y == wf + 2 or x == rx + 3:
                    col = rgb('#a8764e')
                a[y, x, :3] = col
    mc.block(x0, ROOF, mc.W, wf)
    mc.block(x0, wf, mc.W, WING_WALK[1] - 2)                                # (nor on this wing's walkway: as the long wing's)
    # on its roof: the evaporative cooler (a box with louvred sides and a duct down), vent stacks, a TV aerial
    def cooler(c):
        bx, by = 452, 72
        c.part(mc.rows(bx, by, bx + 30, by + 22), Mat('#b8b4aa', hi='#e2ded4', lo='#7a766c'), hi='tl', lo='rb')
        for y in range(by + 9, by + 21, 2):
            c.rect(bx + 2, y, bx + 28, y, rgb('#8a867c'))
        c.part(mc.rows(bx, by, bx + 30, by + 7), Mat('#c8c4ba', hi='#f2eee4', lo='#8a867c'), hi='t', lo='b')
        c.part(mc.rows(bx + 10, by + 23, bx + 20, by + 34), Mat('#a8aeb4', hi='#d8dee4', lo='#6a7076'), hi='l', lo='r')
    shadow(470, 108, 22, 4, 0.3, seed=77)
    put(cooler)
    for (vx, vy) in ((436, 66), (500, 62), (508, 110), (440, 112)):
        def vent(c, vx=vx, vy=vy):
            c.part(mc.rows(vx, vy, vx + 4, vy + 7), Mat('#9aa0a6', hi='#d0d6dc', lo='#5e646a'), hi='l', lo='r')
            c.rect(vx - 1, vy - 1, vx + 5, vy, rgb('#6a7076'))
        shadow(vx + 4, vy + 8, 4, 1.5, 0.3, seed=vx)
        put(vent)

    def aerial(c):
        ax, ay = 498, 84
        for y in range(ay - 30, ay):
            c.px(ax, y, rgb('#7a8088'))
        for k, w in enumerate((12, 9, 7, 5)):
            y = ay - 28 + k * 4
            c.rect(ax - w, y, ax + w, y, rgb('#9aa0a8'))
    put(aerial)
    T['wingRoof'] = [x0, ROOF, mc.W - x0, wt - ROOF]


# ══════════ the office and the alcove ══════════

def draw_office(mc, L, ctx):
    """The office at the left end: a big window with the counter seen through it, the RING BELL card propped in it and
    the bell on the counter; OFFICE in neon over the glass door; the switch for the sign's NO by the door; a bench under
    the window. The alcove beside it: the ice machine and the soda machine (drinks: a spots entry)."""
    rgb, mix, shade, tint, Mat, Cv, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.noise, mc.hsh
    put, at, at_tl, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['shadow']
    T = L['things']
    a = mc.base.a
    top, foot = WALL
    # the storefront window: the lobby inside, the counter, the bell, the card
    wx0, wy0, wx1, wy1 = 12, top + 8, 56, foot - 8
    frame = Mat('#b8bcbc', hi='#eef2f2', lo='#767c7c')

    def win(c):
        c.part(mc.rows(wx0 - 2, wy0 - 2, wx1 + 2, wy1 + 2), frame, hi='tl', lo='rb')
        for y in range(wy0, wy1 + 1):
            for x in range(wx0, wx1 + 1):
                # the lobby: a warm wall, wood panelling below, the counter across
                if y < wy0 + 14:
                    col = rgb('#d8a868') if (x + y) % 7 else rgb('#c89858')
                else:
                    col = rgb('#8a5a32') if (x // 3) % 2 else rgb('#7a4e2a')
                if y in (wy0 + 14, wy0 + 15):
                    col = rgb('#c8844a') if y == wy0 + 14 else rgb('#5a3a1e')   # the counter's top
                c.px(x, y, col)
        # a framed picture and a key rack on the lobby wall
        c.part(mc.rows(wx0 + 3, wy0 + 2, wx0 + 13, wy0 + 9), Mat('#6a4a2a'), hi='tl', lo='rb')
        c.rect(wx0 + 4, wy0 + 3, wx0 + 12, wy0 + 8, rgb('#e89a5a')); c.rect(wx0 + 4, wy0 + 6, wx0 + 12, wy0 + 8, rgb('#c87a3a'))
        c.px(wx0 + 8, wy0 + 4, rgb('#ffe08a'))
        # the bell on the counter
        bx, by = wx0 + 24, wy0 + 13
        c.rect(bx - 2, by - 1, bx + 2, by, rgb('#f0d070')); c.px(bx - 2, by - 1, rgb('#fff0b0'))
        c.px(bx, by - 2, rgb('#f0d070')); c.rect(bx - 3, by + 1, bx + 3, by + 1, rgb('#6a5a3a'))
        # the RING BELL card, propped in the window
        c.rect(wx0 + 34, wy0, wx0 + 34, wy0 + 1, rgb('#8a8a90')); c.rect(wx0 + 30, wy0 + 1, wx0 + 38, wy0 + 1, rgb('#8a8a90'))
        c.part(mc.rows(wx0 + 25, wy0 + 2, wx0 + 43, wy0 + 13), Mat('#fbf6ea', hi='#ffffff', lo='#c8c0b0'), hi='tl', lo='rb')
        c.rect(wx0 + 26, wy0 + 3, wx0 + 42, wy0 + 3, rgb('#c82a2a'))
        art.tiny(c, wx0 + 27, wy0 + 6, 'RING', rgb('#c82a2a'))
        c.rect(wx0 + 28, wy0 + 12, wx0 + 40, wy0 + 12, rgb('#2a2a6a'))                  # underlined
        # the glass's sheen: two diagonals
        for k in range(10):
            for d in (0, 1):
                x, y = wx0 + 2 + k + d, wy1 - k * 2
                if wy0 <= y <= wy1 and c.get(x, y):
                    c.px(x, y, mix(c.get(x, y), (255, 255, 255), 0.35))
        # the mullion
        c.rect(wx0 + 22, wy0, wx0 + 22, wy1, frame.base)
    put(win)
    T['bell'] = dict(box=[wx0 + 18, wy0 + 6, 28, 22], foot=[34, foot + 22], at=[wx0 + 24, wy0 + 11])
    # the glass door, OPEN on it
    dx0 = 64

    def door(c):
        c.part(mc.rows(dx0 - 1, foot - 29, dx0 + 18, foot), frame, hi='tl', lo='rb')
        for y in range(foot - 27, foot - 1):
            for x in range(dx0 + 1, dx0 + 17):
                c.px(x, y, rgb('#3a4a52') if (x - y) % 9 > 1 else rgb('#6a8088'))
        c.rect(dx0 + 1, foot - 13, dx0 + 16, foot - 12, frame.base)            # the push bar
        c.part(mc.rows(dx0 + 1, foot - 24, dx0 + 16, foot - 18), Mat('#f0e8d8', hi='#ffffff', lo='#b8b0a0'), hi='tl', lo='rb')
        art.tiny(c, dx0 + 2, foot - 23, 'OPEN', rgb('#c82a2a'))
    put(door)
    T['officeDoor'] = [dx0 - 1, foot - 29, 20, 30]
    # OFFICE over the door and window, in neon tubes on a little board (the page lights it)
    def ofs(c):
        c.part(mc.rows(10, top + 1, 84, top + 6), Mat('#2a6e6a', hi='#4a9a92', lo='#1a4a46'), hi='tl', lo='rb')
        art.tiny(c, 34, top + 1, 'OFFICE', rgb('#ffb0c8'))
    put(ofs)
    T['officeSign'] = [33, top + 1, art.tiny_w('OFFICE') + 2, 6]
    mc.light(34, foot - 6, 34, 18, '#ffd8a0', 0.28)
    # the switch for the sign, by the door: a grey box with a big toggle
    sx, sy = 86, top + 20

    def switch(c):
        c.part(mc.rows(sx, sy, sx + 7, sy + 11), Mat('#9aa0a6', hi='#d4dade', lo='#5e646a'), hi='tl', lo='rb')
        c.rect(sx + 3, sy + 3, sx + 4, sy + 7, rgb('#2a2a2e')); c.rect(sx + 3, sy + 2, sx + 4, sy + 4, rgb('#e8e8ec'))
        art.tiny(c, sx + 1, sy - 6, 'NO', rgb('#c82a2a'))
    put(switch)
    T['switch'] = dict(box=[sx - 3, sy - 8, 14, 22], foot=[sx + 3, foot + 22])
    # the bench under the window (seats)
    b = art.bench(34)
    put(at_tl(b, 16, foot - 9), shadow=True)
    T['officeBench'] = []
    for bx in (25, 41):
        T['officeBench'].append(len(L['seats']))
        L['seats'].append(dict(x=bx, y=foot + 9, ax=bx, ay=foot + 22, pose='front', flip=False, hit=[bx - 9, foot - 18, 18, 30]))
    mc.block(16, foot, 50, foot + 4)
    # a potted barrel cactus by the door
    pot = Cv(14, 20)
    pot.paste(art.barrel_cactus(), 0, 0)
    pot.part(mc.rows(2, 12, 11, 19), Mat('#c0643a', hi='#e08858', lo='#8a3e22'), hi='tl', lo='rb')
    pot.rect(1, 12, 12, 13, mc.rgb('#d8784a'))
    put(at(pot, 88, foot + 10), over=foot + 10, shadow=True)
    mc.block(84, foot + 6, 92, foot + 10)
    # the alcove: the ice machine and the soda machine
    ice = art.ice_machine()
    put(at_tl(ice, ALCOVE[0] + 3, foot - 29), shadow=True)
    T['ice'] = dict(box=[ALCOVE[0] + 3, foot - 29, 18, 30], spout=[ALCOVE[0] + 12, foot - 8], foot=[ALCOVE[0] + 12, foot + 22])
    vm = art.vending()
    put(at_tl(vm, ALCOVE[0] + 19, foot - 35), shadow=True)
    L['spots'] = [['fridge', ALCOVE[0] + 19, foot - 35, 20, 36]]
    T['vend'] = [ALCOVE[0] + 21, foot - 27, 12, 19]
    mc.light(ALCOVE[0] + 29, foot + 4, 26, 16, '#ff8a6a', 0.3)
    mc.light(ALCOVE[0] + 12, foot + 4, 18, 12, '#cfe8ff', 0.2)
    # a puddle under the ice machine
    for y in range(foot + 1, foot + 5):
        for x in range(ALCOVE[0] + 2, ALCOVE[0] + 22):
            d = ((x - ALCOVE[0] - 12) / 10) ** 2 + ((y - foot - 2) / 2.2) ** 2
            if d < 1:
                a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), rgb('#7a8a9a'), 0.4 if d < 0.5 else 0.2)


# ══════════ round the pool ══════════

def draw_poolside(mc, L, ctx):
    """The diving board, the ladder, the loungers and their umbrellas, the radio table and its chairs in the pool's bite,
    three plastic flamingos, the palms in pots at the deck's corners, the bug zapper on its hook, the seats on
    the coping (feet in the water) and the rings (the page draws them drifting)."""
    rgb, mix, shade, tint, Mat, Cv, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.noise, mc.hsh
    put, at, at_tl, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['shadow']
    T = L['things']
    # the board: its stand on the deck, the board out over the deep end
    bd = art.diving_board()
    bx, by = BOARD
    shadow(bx + 32, by + 15, 22, 2, 0.28, seed=80)
    put(at_tl(bd, bx, by), over=by + 12)           # (a piece of its own, over the light the page nets across the water)
    mc.block(bx, by + 3, bx + 13, by + 12)
    # the ladder at the far edge
    ld = art.pool_ladder()
    lx = 366
    put(at_tl(ld, lx - 7, pool_top(lx) - 6))
    T['ladder'] = [lx, pool_top(lx) + 8]
    # seats on the far coping, feet in the water
    T['edge'] = []
    for ex in (214, 238, 262):
        ey = pool_top(ex) + 6
        T['edge'].append(len(L['seats']))
        L['seats'].append(dict(x=ex, y=ey, ax=ex, ay=pool_top(ex) - 8, pose='front', flip=False, hit=[ex - 9, ey - 26, 18, 28]))
    # the rings: where each one drifts round (the page draws it and whoever sits in it)
    T['rings'] = []
    for (rx, ry, col) in ((326, 210, 0), (226, 218, 1)):
        T['rings'].append(dict(seat=len(L['seats']), c=[rx, ry], col=col))
        L['seats'].append(dict(x=rx, y=ry, ax=rx, ay=ry, pose='front', flip=False, hit=[rx - 12, ry - 22, 24, 26]))
    back0, front0 = art.ring_float('#ff6a8a', '#ffffff')
    back1, front1 = art.ring_float('#ffc81a', '#e0302a')
    sheet = Cv(26, 48)
    for k, cv in enumerate((back0, front0, back1, front1)):
        sheet.paste(cv, 0, k * 12)
    EXTRA['rings'] = sheet.a
    # the light netted on the water, a tile that repeats (the page drifts it across the pool)
    cw, chh = 64, 40
    cau = Cv(cw, chh)
    for y in range(chh):
        for x in range(cw):
            u, v = 2 * math.pi * x / cw, 2 * math.pi * y / chh
            f = math.sin(2 * u + 1.6 * math.sin(v)) + math.sin(2 * v + 1.3 * math.sin(u + 0.7)) + 0.6 * math.sin(u + 3 * v)
            g = math.sin(3 * u - 1.2 * math.sin(2 * v)) + math.sin(v + 1.4 * math.sin(2 * u))
            if abs(f) < 0.16 or abs(g) < 0.12:
                cau.px(x, y, (236, 255, 255))
    cau.a[..., 3] = np.where(cau.a[..., 3] > 0, 150, 0)
    EXTRA['caustic'] = cau.a
    # the loungers and umbrellas along the near deck
    T['loungers'] = []
    lys = 262
    for k, (lx_, stripe) in enumerate(((112, '#e8743a'), (132, '#3ab0a8'), (382, '#e8743a'), (402, '#3ab0a8'))):
        lg = art.lounger(stripe)
        shadow(lx_ + 2, lys + 1, 8, 2, 0.3, seed=81 + k)
        put(at(lg, lx_, lys))
        T['loungers'].append(len(L['seats']))
        L['seats'].append(dict(x=lx_, y=lys - 4, ax=lx_ + (12 if k % 2 else -12), ay=lys - 2, pose='front', flip=False, hit=[lx_ - 8, lys - 34, 16, 36]))
        mc.block(lx_ - 6, lys - 26, lx_ + 6, lys - 12)
    for (ux, cols) in ((122, ('#e85a3a', '#f6efe0')), (392, ('#2a9aa8', '#f6efe0'))):
        um = art.umbrella(*cols)
        shadow(ux + 10, 230, 20, 7, 0.22, seed=ux)
        put(at(um, ux, 266), over=244)              # (sorted above the loungers' sitters: they sit in its shade, in front of its pole)
        mc.block(ux - 3, 262, ux + 3, 266)
    # the radio table and two chairs in the pool's bite
    rt = art.radio_table()
    tx, ty = 268, 256
    shadow(tx + 2, ty, 10, 2, 0.3, seed=85)
    put(at(rt, tx, ty), over=ty, shadow=True)
    mc.block(tx - 9, ty - 6, tx + 9, ty)
    T['radio'] = [tx - 10, ty - 25, 20, 24]
    T['table'] = []
    for cx in (244, 292):
        ch = art.patio_chair()
        put(at(ch, cx, 256), shadow=True)
        T['table'].append(len(L['seats']))
        L['seats'].append(dict(x=cx, y=256, ax=cx, ay=262, pose='front', flip=False, hit=[cx - 9, 228, 18, 30]))
    # three plastic flamingos on the far deck
    for k, (jx, grump) in enumerate(((318, False), (332, False), (346, True))):
        fl = art.flamingo(grump=grump)
        jy = 154
        shadow(jx + 2, jy, 4, 1.2, 0.35, seed=86 + k)
        put(at(fl, jx, jy), over=jy)
        mc.block(jx - 2, jy - 2, jx + 2, jy)
    # palms in pots at the deck's corners
    for k, (px, py) in enumerate(((102, 164), (410, 150))):
        pm = art.palm_pot(seed=k)
        shadow(px + 10, py + 1, 16, 4, 0.25, seed=90 + k)
        put(at(pm, px, py), over=py)
        mc.block(px - 8, py - 12, px + 8, py)
    # the bug zapper on its hook, by the deck's corner (it snaps: the page)
    bz = art.bug_zapper()
    zx, zy = 86, 236
    shadow(zx + 5, zy + 1, 3, 1, 0.35, seed=95)
    put(at(bz, zx, zy), over=zy)
    mc.block(zx + 2, zy - 2, zx + 6, zy)
    T['zapper'] = [zx - 7 + 2, zy - 46 + 7, 8, 12]
    # deck lamps: two short bollards with lamps at the steps' foot of the walkway
    mc.light(98, zy - 38, 26, 22, '#7ab8ff', 0.18)


# ══════════ the lot ══════════

def draw_lot(mc, L, ctx):
    """The desert round it all: a big saguaro by the office, prickly pear and agave and barrel cacti, sandstone rocks, a
    wagon wheel against them, a cow's skull; and the pink '59 parked nose-in at room 9."""
    rgb, mix, shade, tint, Mat, Cv, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.noise, mc.hsh
    put, at, at_tl, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['shadow']
    T = L['things']
    # the big saguaro
    sg = art.saguaro(58, arms=((20, 'l', 14), (28, 'r', 12)), seed=3)
    sx, sy = 50, 198
    shadow(sx + 14, sy + 2, 18, 4, 0.3, seed=100)
    put(at(sg, sx, sy), over=sy)
    mc.block(sx - 5, sy - 4, sx + 5, sy)
    # a ring of rocks round it, and plants
    for k, (rx, ry, w, h) in enumerate(((36, 204, 12, 8), (64, 206, 10, 7), (24, 186, 9, 6), (76, 190, 8, 6))):
        r = art.rock(w, h, seed=110 + k)
        shadow(rx + 2, ry + 1, w * 0.55, 2, 0.3, seed=k)
        put(at(r, rx, ry), over=ry)
        mc.block(rx - w // 2 + 1, ry - h // 2, rx + w // 2 - 1, ry)
    pp = art.prickly_pear()
    shadow(30, 252, 12, 3, 0.3, seed=120)
    put(at(pp, 28, 252), over=252)
    mc.block(18, 244, 38, 252)
    ag = art.agave(22, 16, seed=1)
    shadow(82, 254, 10, 3, 0.3, seed=121)
    put(at(ag, 80, 254), over=254)
    mc.block(72, 248, 88, 254)
    for k, (bx, by) in enumerate(((14, 150), (100, 260), (412, 160))):
        bc = art.barrel_cactus(seed=k)
        shadow(bx + 1, by, 5, 1.5, 0.3, seed=130 + k)
        put(at(bc, bx, by), over=by)
        mc.block(bx - 4, by - 3, bx + 4, by)
    for k, (gx, gy) in enumerate(((28, 132), (86, 262))):
        ag = art.agave(16, 12, seed=10 + k)
        shadow(gx + 1, gy, 7, 2, 0.3, seed=140 + k)
        put(at(ag, gx, gy), over=gy)
        mc.block(gx - 6, gy - 4, gx + 6, gy)
    # the wagon wheel leaning on a rock, and a cow's skull
    def wheel(c):
        wx, wy, r = 22, 232, 9
        for k in range(48):
            ang = k / 48 * math.pi * 2
            x, y = wx + math.cos(ang) * r, wy + math.sin(ang) * r * 0.95
            c.px(int(x), int(y), rgb('#8a5a32') if math.cos(ang) + math.sin(ang) < 0 else rgb('#5a3a1e'))
            c.px(int(x + math.cos(ang)), int(y + math.sin(ang)), rgb('#3a3a40'))
        for k in range(8):
            ang = k / 8 * math.pi * 2
            art.line(c, wx, wy, int(wx + math.cos(ang) * (r - 1)), int(wy + math.sin(ang) * (r - 1)), rgb('#a8784a'))
        c.rect(wx - 1, wy - 1, wx + 1, wy + 1, rgb('#5a3a1e'))
    r = art.rock(14, 9, seed=150)
    put(at(r, 30, 244), over=244)
    put(wheel, over=244)
    mc.block(12, 236, 38, 244)

    def skull(c):
        x, y = 88, 222
        c.rect(x, y, x + 5, y + 4, rgb('#f2ead8')); c.px(x, y, rgb('#ffffff'))
        c.px(x + 1, y + 1, rgb('#3a2a1e')); c.px(x + 4, y + 1, rgb('#3a2a1e'))
        c.rect(x + 2, y + 4, x + 3, y + 6, rgb('#e0d6c0'))
        for k in range(4):
            c.px(x - 1 - k, y - k // 2, rgb('#e8dcc4')); c.px(x + 6 + k, y - k // 2, rgb('#d8ccb4'))
    put(skull)
    # the car, nose-in at room 9
    car = art.classic_car()
    cx, cy = CAR
    shadow(cx + 4, cy - 2, 23, 10, 0.32, seed=160)
    shadow(cx + 6, cy - 30, 24, 28, 0.22, seed=161)
    put(at(car, cx, cy), over=cy, shadow=True)
    mc.block(cx - 21, cy - 60, cx + 21, cy)
    T['car'] = [cx - 21, cy - 65, 42, 66]


# ══════════ the sign ══════════

def draw_sign(mc, L, ctx):
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    s, parts, bulbs = art.sign_post()
    sx, sy = SIGN
    ox, oy = sx - 42, sy - s.h + 1
    shadow(sx + 6, sy + 1, 9, 2.5, 0.35, seed=170)
    shadow(sx - 6, sy - 40, 28, 8, 0.12, seed=171)
    put(lambda c: c.paste(s, ox, oy), over=sy)
    mc.block(sx - 6, sy - 6, sx + 6, sy)
    T['sign'] = dict(at=[ox, oy, s.w, s.h], parts={k: [ox + v[0], oy + v[1], v[2], v[3]] for k, v in parts.items()},
                     bulbs=[[ox + b[0], oy + b[1]] for b in bulbs], name='SAGUARO')
    for k in ('name', 'motel', 'no', 'vacancy'):
        EXTRA['neon_' + k] = art.neon_layer(k).a
    mc.light(ox + 40, oy + 30, 70, 40, '#ff5aa0', 0.22)


def draw_stop(mc, L, ctx):
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=190)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 30, STOP[0] + 2, STOP[1])
    bus.route(L)
    mc.light(STOP[0] + 12, STOP[1] - 8, 40, 22, '#fff0c8', 0.3)
    T['stopLight'] = [STOP[0] + 12, STOP[1] - 14]
    # the tumbleweed's sheet (the page rolls one through now and then)
    EXTRA['tumble'] = art.tumbleweed_sheet().a


# ══════════ the small things ══════════

def draw_extras(mc, L, ctx):
    """What makes it a place: on the wing's roof a skylight, a roof hatch and a satellite dish; on the deck the POOL RULES
    board, a life ring on its post, a towel cart, the skimmer net laid down; along the sidewalk a payphone, a bin and a
    newspaper box, weeds in the joints; tufts of dry grass in the lot."""
    rgb, mix, shade, tint, Mat, Cv, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.noise, mc.hsh
    put, at, at_tl, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['shadow']
    a = mc.base.a
    T = L['things']
    steel = Mat('#a8aeb6', hi='#dce2e8', lo='#646a72')
    # ── the roof ──
    def skylight(c):
        x0, y0 = 436, 88
        c.part(mc.rows(x0, y0, x0 + 14, y0 + 10), Mat('#c8c4bc', hi='#ece8e0', lo='#8a867e'), hi='tl', lo='rb')
        for y in range(y0 + 2, y0 + 9):
            for x in range(x0 + 2, x0 + 13):
                c.px(x, y, rgb('#a8d0e0') if (x - y) % 6 else rgb('#e8f6fc'))
    shadow(446, 100, 9, 2, 0.3, seed=200)
    put(skylight)

    def hatch(c):
        x0, y0 = 486, 98
        c.part(mc.rows(x0, y0, x0 + 13, y0 + 11), Mat('#8a9098', hi='#c0c6ce', lo='#525860'), hi='tl', lo='rb')
        for y in range(y0 + 2, y0 + 10, 2):
            c.rect(x0 + 2, y, x0 + 11, y, rgb('#6e747c'))
        c.rect(x0 + 5, y0 + 10, x0 + 8, y0 + 10, rgb('#3a3e44'))
    shadow(494, 110, 8, 2, 0.3, seed=201)
    put(hatch)

    def dish(c):
        cx, cy = 446, 66
        for y, x0, x1 in mc.ellipse(cx, cy, 7, 6):
            for x in range(x0, x1 + 1):
                d = math.hypot((x - cx) / 7, (y - cy) / 6)
                c.px(x, y, rgb('#f4f4f0') if d < 0.5 and x < cx else rgb('#dcdcd6') if d < 0.8 else rgb('#a8a8a2'))
        art.line(c, cx, cy, cx + 6, cy - 4, rgb('#6a6a70'))
        c.rect(cx + 5, cy - 5, cx + 6, cy - 4, rgb('#3a3a40'))
        c.rect(cx - 1, cy + 6, cx + 1, cy + 9, rgb('#7a7a80'))
    shadow(450, 77, 7, 2, 0.3, seed=202)
    put(dish)
    for (x, y) in ((476, 116), (432, 72), (512, 92)):                   # drain stains on the gravel
        for yy in range(y - 3, y + 4):
            for xx in range(x - 6, x + 7):
                if ((xx - x) / 6) ** 2 + ((yy - y) / 3) ** 2 < 1 and hsh(xx, yy, 203) % 3:
                    a[yy, xx, :3] = shade(tuple(int(v) for v in a[yy, xx, :3]), 0.12)
    # ── the deck ──
    def rules(c):
        x0, y0 = 152, 128
        c.rect(x0 + 2, y0 + 16, x0 + 3, y0 + 26, rgb('#8a8e94')); c.rect(x0 + 21, y0 + 16, x0 + 22, y0 + 26, rgb('#5a5e64'))
        c.part(mc.rows(x0, y0, x0 + 24, y0 + 16), Mat('#f4efe2', hi='#ffffff', lo='#c4bca8'), hi='tl', lo='rb')
        c.rect(x0 + 1, y0 + 1, x0 + 23, y0 + 6, rgb('#2a6ab8'))
        art.tiny(c, x0 + 4, y0 + 1, 'RULES', rgb('#ffffff'))
        for k in range(4):
            yy = y0 + 8 + k * 2
            c.rect(x0 + 3, yy, x0 + 3 + 6 + (hsh(k, 1, 204) % 13), yy, rgb('#6a6a72'))
    shadow(166, 155, 12, 2, 0.3, seed=205)
    put(rules, over=154)
    mc.block(152, 150, 176, 154)
    T['rules'] = [150, 126, 28, 30]

    def lifering(c):
        x0, y0 = 396, 182
        c.rect(x0 + 6, y0, x0 + 7, y0 + 24, rgb('#e8e8e4')); c.px(x0 + 7, y0, rgb('#ffffff'))
        for y in range(y0 + 2, y0 + 16):
            for x in range(x0, x0 + 14):
                d = math.hypot((x - x0 - 6.5) / 7, (y - y0 - 8.5) / 7)
                if 0.48 < d < 1:
                    ang = math.atan2(y - y0 - 8.5, x - x0 - 6.5)
                    col = rgb('#f04a2a') if int((ang + math.pi) / (2 * math.pi) * 4) % 2 else rgb('#fff6ee')
                    if d > 0.85:
                        col = shade(col, 0.2)
                    c.px(x, y, col)
    shadow(404, 207, 4, 1.2, 0.35, seed=206)
    put(lifering, over=206)
    mc.block(400, 202, 408, 206)

    def towels(c):
        x0, y0 = 188, 242
        c.part(mc.rows(x0, y0 + 8, x0 + 20, y0 + 10), Mat('#c8ccd0', hi='#f0f4f6', lo='#7a8086'), hi='t', lo='b')   # the cart's shelf
        c.rect(x0, y0 + 11, x0 + 1, y0 + 19, rgb('#9aa0a6')); c.rect(x0 + 19, y0 + 11, x0 + 20, y0 + 19, rgb('#6a7076'))
        c.rect(x0 + 1, y0 + 17, x0 + 19, y0 + 17, rgb('#8a9096'))
        for k, col in enumerate(('#f4f4f0', '#3ab0a8', '#f4f4f0', '#e8743a')):
            yy = y0 + 6 - k * 2
            c.part(mc.rows(x0 + 2, yy, x0 + 18, yy + 1), Mat(col), hi='t', lo='b')
        for k, col in enumerate(('#f4f4f0', '#f0c030')):
            yy = y0 + 15 - k * 2
            c.part(mc.rows(x0 + 3, yy, x0 + 17, yy + 1), Mat(col), hi='t', lo='b')
        c.px(x0 + 1, y0 + 20, rgb('#2a2a30')); c.px(x0 + 19, y0 + 20, rgb('#2a2a30'))
    shadow(200, 263, 11, 2, 0.3, seed=207)
    put(towels, over=262)
    mc.block(188, 254, 210, 262)
    T['towels'] = [186, 236, 26, 28]

    def net(c):
        art.line(c, 150, 262, 182, 254, rgb('#c8ccd0'))
        art.line(c, 150, 263, 182, 255, rgb('#7a8086'))
        for y in range(250, 258):
            for x in range(182, 192):
                d = math.hypot((x - 187) / 5, (y - 254) / 4)
                if d < 1:
                    c.px(x, y, rgb('#2a4a6a') if (x + y) % 2 else rgb('#5a7a9a'))
                    if d > 0.8:
                        c.px(x, y, rgb('#9aa0a6'))
    put(net)
    # ── the sidewalk ──
    def payphone(c):
        x0, y0 = 222, 258
        c.rect(x0 + 6, y0 + 20, x0 + 8, y0 + 42, rgb('#8a9098')); c.rect(x0 + 6, y0 + 20, x0 + 6, y0 + 42, rgb('#c0c6ce'))
        c.part(mc.rows(x0, y0, x0 + 20, y0 + 6), Mat('#2a5ab8', hi='#5a8ae8', lo='#183a7a'), hi='t', lo='b')     # its hood
        c.ascii(['.#######.', '##.....##', '#.......#'], {'#': rgb('#ffffff')}, ox=x0 + 6, oy=y0 + 2)   # a handset sign (PHONE filled the hood edge to edge)
        c.part(mc.rows(x0 + 2, y0 + 7, x0 + 18, y0 + 22), steel, hi='tl', lo='rb')
        c.rect(x0 + 4, y0 + 9, x0 + 6, y0 + 18, rgb('#2a2a30')); c.px(x0 + 4, y0 + 9, rgb('#5a5a66'))         # the handset
        for k in range(9):
            c.px(x0 + 10 + (k % 3) * 2, y0 + 10 + (k // 3) * 2, rgb('#e8e8ec'))                                # the keys
        art.line(c, x0 + 6, y0 + 18, x0 + 9, y0 + 21, rgb('#2a2a30'))
    shadow(234, 293, 6, 1.5, 0.35, seed=208)
    put(payphone, over=292)
    mc.block(226, 288, 236, 292)

    def bin_(c):
        x0, y0 = 326, 276
        c.part(mc.rows(x0, y0, x0 + 11, y0 + 2), Mat('#4a5a3a', hi='#6a7a52', lo='#2a3a22'), hi='t', lo='b')
        for y in range(y0 + 3, y0 + 16):
            for x in range(x0 + 1, x0 + 11):
                c.px(x, y, rgb('#6a7a4e') if (x - x0) % 3 else rgb('#4a5a36'))
        c.rect(x0 + 1, y0 + 3, x0 + 10, y0 + 3, rgb('#2a3422'))
    shadow(332, 293, 7, 1.5, 0.35, seed=209)
    put(bin_, over=292)
    mc.block(326, 286, 338, 292)

    def papers(c):
        x0, y0 = 346, 274
        c.part(mc.rows(x0, y0, x0 + 12, y0 + 12), Mat('#e8c838', hi='#fff07a', lo='#a88818'), hi='tl', lo='rb')
        c.rect(x0 + 2, y0 + 2, x0 + 10, y0 + 7, rgb('#e8ecf0')); c.rect(x0 + 3, y0 + 3, x0 + 9, y0 + 3, rgb('#2a2a30'))
        c.rect(x0 + 3, y0 + 5, x0 + 8, y0 + 5, rgb('#8a8a92'))
        c.rect(x0 + 2, y0 + 13, x0 + 3, y0 + 18, rgb('#6a6a70')); c.rect(x0 + 9, y0 + 13, x0 + 10, y0 + 18, rgb('#4a4a50'))
    shadow(352, 293, 7, 1.5, 0.35, seed=210)
    put(papers, over=292)
    mc.block(346, 286, 358, 292)
    for x in range(30, mc.W, 30):                                        # weeds in the joints
        if hsh(x, 1, 211) % 3 == 0 and not (DRIVE[0] <= x <= DRIVE[1]):
            for k in range(3):
                y = WALK[0] + 6 + hsh(x, k, 212) % 20
                a[y, x, :3] = rgb('#6a8a3a'); a[y - 1, x + (k % 2), :3] = rgb('#8aa84a')
    # tufts of dry grass in the lot
    for k in range(60):
        x = 8 + hsh(k, 1, 213) % 510
        y = 122 + hsh(k, 2, 213) % 144
        if DECK[0] - 3 <= x <= DECK[2] + 3 and DECK[1] - 3 <= y <= DECK[3] + 3:
            continue
        if x >= DECK[2] - 3 and y > WING_WALK[1]:
            continue
        if any(bx0 - 3 <= x <= bx1 + 3 and by0 - 4 <= y <= by1 + 2 for bx0, by0, bx1, by1 in mc.blocked):
            continue
        for j in range(5):
            xx = x + j - 2
            yy = y - (2 - abs(j - 2))
            a[yy, xx, :3] = rgb('#c8b060') if j % 2 else rgb('#a89048')
            a[y + 1, xx, :3] = shade(tuple(int(v) for v in a[y + 1, xx, :3]), 0.15)
