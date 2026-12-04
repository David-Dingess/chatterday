"""The Japanese garden: out on the bus. A stroll garden behind a plastered wall, seen from above and in front like every
scene. Top left, the tea house: a tiled roof, paper screens between dark posts (one slid open on the tatami room), and
the wooden veranda in front where people sit with their feet down over the edge. In front of it, the dry garden: white
gravel raked in lines round its mossy rocks, edged in stone, the rake leaning on its post at the corner (the raking
itself is the page's: client/src/basement/garden.tsx draws everybody's strokes from what the server keeps). To the
right, the koi pond in two lobes joined by a narrow channel, the arched red bridge over that, the rock island with its
pine trained out over the water, water lilies, stepping stones across the south lobe's corner; the bamboo grove in the
top right with the deer-scarer at its foot (the tube is the page's: it fills, tips and knocks). Stone lanterns, the
wash basin, the rack of wishing plaques, azaleas clipped round, moss, a gravel path winding from the roofed gate at the
bottom, where the bus stops.

Five seasons (_seasons.py): cherry blossom in the spring (petals on the pond), deep green summer, the maples red in the
fall, bare branches and the lanterns capped in snow in winter. Night: the lanterns and the paper screens are the light.

The page (client/src/basement/garden.tsx) and the server (server/basement/garden.ts) do the rest; the rules both need
are in client/src/basement/garden-logic.ts. SHELL = False: no basement, its own ground."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'Japanese garden'
BLURB = 'Koi, sand to rake, tea on the veranda'
ORDER = 1240
SHELL = False
VIGNETTE = 0.12
GROUND = (4, 48, 524, 302)                       # where feet may go: below the wall, down to the gutter
EXTRA = {}
SEASONS = ('spring', 'fall', 'winter', 'snow')
SEASONAL_EXTRA = ('rocks', 'pondmask')           # (the rocks over the sand, and the open water the koi show in)


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


camp = _load('camp_art')
bus = _load('bus_art')
art = _load('garden_art')
S = camp.S

# ── where things are ──
WALL_Y = (30, 50)                                # the garden wall along the back: its coping's top to its foot
TEA = (14, 198)                                  # the tea house, x from..to
ROOF_TOP, EAVE, FLOOR, DECK_FRONT, TEA_FOOT = 14, 72, 110, 121, 130
VERANDA_SEATS = (44, 78, 112, 146)
TRAY = (176, 112)                                # the tea tray on the veranda (the drinks)
SAND = (27, 171, 207, 265)                       # the dry garden's gravel, inside its stone edging (x0, y0, x1, y1)
DG = (19, 163, 215, 273)                         # and its edging's outside
K = 0.6                                          # a circle on the ground is this flat seen from here
ROCKS = ((78, 216, 15, 22, 0.5), (152, 196, 10, 16, 0.4), (168, 203, 6, 10, 0.3), (130, 246, 9, 7, 0.6))   # foot middle x, y, radius, height, moss
RAKE_POST = (214, 168)
RAKE_STAND = (232, 196)
LOBES = ((370, 152, 116, 32), (368, 238, 100, 25), (361, 199, 22, 22))      # the pond: north, south, the channel
ISLAND = (436, 148, 19, 9)
BR = (322, 400, 201, 9)                          # the bridge: x from..to, the row walked along, the arch's rise
STONES_X = 456                                   # the stepping stones across the south lobe's corner
TUBE = (470, 126)                                # the deer-scarer's pivot
BASIN = (194, 161)
RACK = (226, 106)
BENCH = (344, 108, 48)                           # the shore bench: x, foot y, width
GATE = (228, 264)                                # the gate's posts (x), its foot at FENCE_Y
FENCE_Y = 286
WALK = (288, 300)
KERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333
STOP = (206, 296)
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (222, 298); the bus stands over x 178..328
FOOD = (312, 220)                                # the box of koi food on the west bank


SNOW = ('#7d8ea8', '#9aabc2', '#b8c6d8', '#d2dcea', '#e6edf6', '#f4f7fc', '#ffffff')


def quilt(mc, c, x0, x1, y0, y1, shade_from=None, seed=0):
    """Snow lying thick over what is drawn on c between those rows (a roof, a wall's coping): lumpy, lit toward the top
    left, blue in the shade right of shade_from."""
    sn = [mc.rgb(v) for v in SNOW]
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if not c.get(x, y):
                continue
            v = 4 + mc.noise(x, y, 6, seed) * 1.6 + mc.noise(x, y, 2, seed + 1) * 0.5 - (y - y0) / max(1, y1 - y0) * 0.8
            if shade_from is not None and x > shade_from:
                v -= 1.8
            c.px(x, y, sn[max(1, min(6, round(v)))])


def arch(x):
    x0, x1, _, rise = BR
    if x <= x0 or x >= x1:
        return 0.0
    return rise * math.sin(math.pi * (x - x0) / (x1 - x0)) ** 0.85


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, noise = mc.W, mc.H, mc.noise
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    camp.setup(mc)
    art.setup(mc)
    S.begin(mc)
    season = S.season(mc)
    snowy = season == 'snow'
    T = L['things']
    T['lamps'] = []

    def put(draw_, over=None, shadow=False, edge=True, snow=True, layer=None):
        """mc.put / mc.put_over for a scene with no walls (as at the overlook); `layer` puts it on a canvas of our own."""
        t = Cv(W, H)
        draw_(t)
        a = np.pad(t.a, ((1, 1), (1, 1), (0, 0)))
        a = (mc.outline(a) if edge else a)[1:-1, 1:-1]
        if snowy and snow:
            a = S.snow(mc, a)
        m = a[..., 3] > 0
        if not m.any():
            return
        if layer is not None:
            layer.a[m] = a[m]
        if shadow:
            mc.foot_shadow(m)
        if over is None:
            base.a[m] = a[m]
            return
        ys, xs = np.nonzero(m)
        x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
        for c0 in range(x0, x1 + 1, 200):
            c1 = min(x1, c0 + 199)
            mc.occluders.append((a[y0:y1 + 1, c0:c1 + 1].copy(), dict(x=c0, y=y0, w=c1 - c0 + 1, h=y1 - y0 + 1, z=over)))

    def at(cv, x, y):
        return lambda c: c.paste(cv, x - cv.w // 2, y - cv.h + 1)

    def shadow(cx, cy, rx, ry, k=0.32, seed=1):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + noise(x, y, 9, seed) * 0.25
                if d <= 1 and (d < 0.74 or (x + y) % 2 == 0) and 0 <= x < W and 0 <= y < H and base.get(x, y):
                    base.px(x, y, mix(base.get(x, y), (14, 22, 30), k))

    def stand(cv, x, y, over=None, sh=True, block=True, k=0.3):
        if sh:
            shadow(x + 2, y + 1, cv.w * 0.45, 2.2, k, seed=x + y)
        put(at(cv, x, y), over=y if over is None else over)
        if block:
            mc.block(x - cv.w // 2 + 1, y - min(cv.h, 24), x + cv.w // 2 - 1, y)

    ctx = dict(put=put, at=at, shadow=shadow, stand=stand)
    water = draw_ground(mc, L)
    draw_back(mc, L, ctx)
    draw_grove(mc, L, ctx)
    draw_teahouse(mc, L, ctx)
    draw_dry(mc, L, ctx)
    draw_pond(mc, L, ctx, water)
    draw_road(mc)
    draw_things(mc, L, ctx)
    draw_front(mc, L, ctx)
    mc.occluders.sort(key=lambda o: o[1]['z'])
    T['busLane'] = BUS_LANE
    T['status'] = 'In the Japanese garden'
    T['bg'] = 'var(--garden-bg, #2a3e24)'
    S.end(mc)


# ══════════ the ground ══════════

def in_pond(x, y):
    """How far inside the pond (x, y) is: above 0 is water (the island is land)."""
    best = -9.0
    for cx, cy, rx, ry in LOBES:
        best = max(best, 1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2)
    ix, iy, irx, iry = ISLAND
    isl = 1 - ((x - ix) / irx) ** 2 - ((y - iy) / iry) ** 2
    if isl > 0:
        return -isl
    return best


def path_d(x, y, paths):
    best = 99.0
    for pts in paths:
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            best = min(best, math.hypot(x - ax - t * dx, (y - ay - t * dy) * 1.3))
    return best


PATHS = (
    ((246, 292), (244, 270), (236, 240), (232, 205), (232, 170), (233, 146), (240, 124), (256, 110)),        # up from the gate
    ((232, 201), (280, 199), (324, 201)),                                                                     # out on the west bank
    ((398, 201), (440, 205), (480, 208), (506, 220)),                                                         # the east bank
    ((256, 110), (300, 104), (360, 101), (414, 104), (448, 112)),                                             # along the north shore
    ((506, 220), (508, 250), (494, 272), (470, 278), (420, 277), (360, 278), (300, 277), (262, 280), (246, 288)),   # round the south
)


def draw_ground(mc, L):
    """Moss everywhere it is not walked on, in the season's colours (lumps of deeper and paler moss, a few fallen leaves
    or petals); the gravel path winding through it, raked smooth, its pebbles picked out; the pond's water. Returns the
    water mask (summer's open water, the same every season)."""
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = base.a
    season = S.season(mc)
    snowy = season == 'snow'
    mz = art.moss(season)
    tile = mc.grass_tile()
    gravel = [rgb(c) for c in ('#8a8476', '#a49e8e', '#b6b0a0', '#c6c0b0', '#d6d0c0')]
    if snowy:
        gravel = [rgb(c) for c in ('#a8b2c0', '#c0cad6', '#d6dee8', '#e6ecf4', '#f2f6fa')]
    water = np.zeros((H, W), bool)
    a[..., 3] = 255
    for y in range(0, WALK[0]):
        for x in range(W):
            i = tile[y % 32][x % 32]
            lump = noise(x, y, 16, 501) + noise(x, y, 5, 502) * 0.35
            big = noise(x, y, 40, 506)
            k = max(0, min(4, i + (1 if lump > 0.4 else -1 if lump < -0.45 else 0) + (1 if big > 0.45 else -1 if big < -0.5 else 0)))
            col = mz[k]
            if not snowy and hsh(x, y, 503) % 41 == 0:
                col = mz[4]                                              # a bright tip of moss
            d = path_d(x, y, PATHS) if 40 < y else 99
            edge = 6.5 + noise(x, y, 5, 504) * 1.5
            if d < edge:
                h = hsh(x, y, 505)
                g = 2 + (h % 3) - 1
                if (x * 3 + y * 5) % 7 == 0 and h % 2:
                    g = 4                                                # a pale pebble
                elif h % 13 == 0:
                    g = 0
                col = gravel[g]
                if d > edge - 1.2:
                    col = mix(col, mz[1], 0.5)                           # moss creeping over its edge
            a[y, x, :3] = col
            if in_pond(x, y) > 0:
                water[y, x] = True
    mset = set(mz)
    ok = lambda x, y: 0 <= x < W and WALL_Y[1] + 2 < y < WALK[0] - 4 and tuple(int(v) for v in a[y, x, :3]) in mset
    if season in ('fall', 'winter'):
        S.litter(mc, base, ok, seed=11)
    return water


def draw_road(mc):
    """The pavement along the bottom, its kerb, and the road the bus comes along (as at the overlook)."""
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = base.a
    pave = [rgb(c) for c in ('#a6a296', '#b4b0a4', '#c0bcb0', '#98948a')]
    tar = [rgb(c) for c in ('#34353b', '#3c3d44', '#44454c', '#4c4d54', '#55565d')]
    snowy = S.season(mc) == 'snow'
    for y in range(WALK[0], H):
        for x in range(W):
            if y <= WALK[1]:
                sx = (x + (9 if y > 294 else 0)) // 18
                col = pave[hsh(sx, y // 6, 80) % 3]
                if (x + (9 if y > 294 else 0)) % 18 == 0 or y == 294:
                    col = rgb('#86827a')
                elif hsh(x, y, 81) % 11 == 0:
                    col = shade(col, 0.05)
                if y == WALK[0]:
                    col = shade(col, 0.3)
                elif y == WALK[0] + 1:
                    col = shade(col, 0.12)
                elif y == WALK[1]:
                    col = shade(col, 0.08)
                if snowy and hsh(x, y, 79) % 3:
                    col = mix(col, rgb('#eef3fa'), 0.6 if (x // 18 + y) % 4 else 0.3)
            elif y <= KERB[1]:
                kk = y - KERB[0]
                col = rgb(('#ece9e1', '#d6d3ca', '#9e9a91', '#7e7a72')[kk])
                if x % 48 == 0 and kk > 0:
                    col = shade(col, 0.2)
            elif y <= ROAD[0] + 2:
                col = rgb('#3a3936') if y == ROAD[0] else rgb('#a9a69e') if y == ROAD[0] + 1 else rgb('#8e8b84')
                if snowy and y > ROAD[0]:
                    col = rgb('#dfe6ee')
            else:
                h = hsh(x, y, 84) % 100
                kk = 2 if h < 64 else 1 if h < 80 else 3 if h < 92 else 0 if h < 97 else 4
                lump = noise(x, y, 22, 85)
                if lump > 0.35 and kk > 0:
                    kk -= 1
                elif lump < -0.4 and kk < 4:
                    kk += 1
                col = tar[kk]
                for wy in (BUS_LANE - 9, BUS_LANE - 3):
                    if abs(y - wy) <= 1 and hsh(x // 2, y, 86) % 3:
                        col = shade(col, 0.1)
                if snowy:
                    track = min(abs(y - BUS_LANE + 9), abs(y - BUS_LANE + 3))
                    k = (0.85 if track > 3 else 0.35 if track > 1 else 0.1) + noise(x, y, 6, 88) * 0.12
                    col = mix(col, rgb('#dde4ee'), max(0.0, min(1.0, k)))
            a[y, x, :3] = col
    yel = rgb('#e8c43a')
    fx = EXIT['foot']['x']
    sx0, sx1 = fx - 38, fx + 132
    if not snowy:
        for x in range(sx0, sx1 + 1):
            for y in (ROAD[0] + 3, ROAD[0] + 4):
                if hsh(x, y, 87) % 6:
                    a[y, x, :3] = yel if y == ROAD[0] + 3 else shade(yel, 0.2)
        for x in (sx0, sx1):
            for y in range(ROAD[0] + 3, ROAD[0] + 14):
                if hsh(x, y, 88) % 5:
                    a[y, x, :3] = yel
        t = mc.Cv(W, H)
        mc.sign(t, (sx0 + sx1) // 2 - 16, ROAD[0] + 8, 'BUS STOP', 1, yel)
        for y, x in zip(*np.nonzero(t.a[..., 3] > 0)):
            if hsh(x, y, 89) % 7:
                a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), yel, 0.85)
    for kk in range(4):                                                    # cracks
        x, y = 30 + hsh(kk, 1, 192) % 470, ROAD[0] + 8 + hsh(kk, 2, 192) % 18
        ang = (hsh(kk, 3, 192) % 628) / 100
        for i in range(14 + hsh(kk, 4, 192) % 20):
            ang += ((hsh(kk, i, 193) % 7) - 3) * 0.18
            x += math.cos(ang); y += math.sin(ang) * 0.5
            if ROAD[0] + 5 < y < H and 0 <= x < W:
                a[round(y), round(x), :3] = rgb('#24252a')
    for gx_ in (90, 420):                                                  # drains in the gutter
        for y in range(ROAD[0], ROAD[0] + 5):
            for x in range(gx_, gx_ + 14):
                edge = x in (gx_, gx_ + 13) or y in (ROAD[0], ROAD[0] + 4)
                a[y, x, :3] = rgb('#2a2b30') if edge else rgb('#56585e') if (x - gx_) % 2 else rgb('#16171b')
    for y in range(WALK[1] - 4, WALK[1] + 1):                              # the studded slabs where the bus's door opens
        for x in range(fx - 12, fx + 13):
            a[y, x, :3] = rgb('#c8a870') if (x + y) % 2 else rgb('#b0925c')
            if x in (fx - 12, fx + 12):
                a[y, x, :3] = rgb('#8f8b82')


# ══════════ the back: the woods over the wall, the wall ══════════

def draw_back(mc, L, ctx):
    """Over the wall, the tops of the cedars beyond (evergreen: snow on them in the snow), a maple among them turning in
    the fall; the wall itself, plaster between dark posts under a coping of grey tiles, on a stone footing."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, hsh, noise = mc.W, mc.hsh, mc.noise
    put = ctx['put']
    season = S.season(mc)
    t = art.leaves('pine', 'summer')
    if season == 'winter':
        t = [mix(c, (60, 70, 60), 0.2) for c in t]

    def woods(c):
        for y in range(0, WALL_Y[0] + 4):
            for x in range(W):
                c.px(x, y, t[0])
        for k in range(34):
            cx = -10 + k * 17 + hsh(k, 1, 520) % 9
            cy = 4 + hsh(k, 2, 520) % 18
            art.pad(c, cx, cy, 13 + hsh(k, 3, 520) % 6, 9 + hsh(k, 4, 520) % 4, t, seed=530 + k, needles=True)
        if season in ('fall', 'spring'):                                  # a maple beyond the wall, turning (or in new leaf)
            mt = art.leaves('maple', season)
            for k, (cx, cy) in enumerate(((390, 12), (408, 20), (376, 22))):
                art.pad(c, cx, cy, 12, 8, mt, seed=540 + k, dots=True)
    put(woods, edge=False)

    tile = [rgb(c) for c in ('#2a2e36', '#3a404a', '#4c545e', '#626c78', '#7e8894')]
    plaster = [rgb(c) for c in ('#bcb4a2', '#d6cfbe', '#e8e2d2', '#f4efe2')]
    post = art.DARKWOOD

    def wall(c):
        y0, y1 = WALL_Y
        for x in range(W):
            for y in range(y0, y0 + 6):                                    # the coping's tiles, seen from above: rows of rolls
                u = (x + (y - y0) // 3 * 3) % 6
                col = tile[3] if u == 0 else tile[2] if u < 3 else tile[1]
                if y == y0:
                    col = tile[4] if u < 3 else tile[3]
                c.px(x, y, col)
            for y in (y0 + 6, y0 + 7):                                     # the round tile ends along its front
                u = x % 6
                col = tile[4] if (u in (1, 2) and y == y0 + 6) else tile[2] if u < 5 else tile[0]
                c.px(x, y, col)
            c.px(x, y0 + 8, tile[0])
            for y in range(y0 + 9, y1 - 3):                                # the plaster, in the coping's shadow at its top
                col = plaster[2] if hsh(x, y, 550) % 9 else plaster[1]
                if noise(x, y, 7, 551) > 0.55:
                    col = plaster[1]                                       # weathered
                if y < y0 + 12:
                    col = shade(col, 0.28 - 0.08 * (y - y0 - 9))
                if (y - y0 - 13) % 3 == 0 and y0 + 12 < y < y1 - 5 and 0:
                    col = plaster[0]
                c.px(x, y, col)
            for y in range(y1 - 3, y1 + 1):                                # the stone footing
                col = rgb(art.GRANITE[3]) if (x + (y % 2) * 5) % 10 else rgb(art.GRANITE[1])
                if y == y1 - 3:
                    col = rgb(art.GRANITE[4])
                c.px(x, y, col)
        for x in range(4, W, 44):                                          # the posts
            c.part(mc.rows(x, y0 + 8, x + 3, y1 - 4), post, hi='l', lo='r')
        for x in range(W):                                                 # the five lines of a temple wall
            for k in range(3):
                y = y0 + 13 + k * 3
                if c.get(x, y) and c.get(x, y) in plaster:
                    c.px(x, y, rgb('#f8f4ea') if k == 0 else plaster[1])
        if season == 'snow':
            quilt(mc, c, 0, W - 1, y0, y0 + 5, seed=556)
    put(wall)
    a = base.a
    for x in range(W):                                                     # the wall's shadow on the moss at its foot
        for y in range(WALL_Y[1] + 1, WALL_Y[1] + 5):
            a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (14, 22, 30), 0.34 - 0.08 * (y - WALL_Y[1] - 1))


# ══════════ the bamboo grove, and the deer-scarer ══════════

def grove_edge(x):
    """The grove's front (the lowest its culms stand) at x."""
    return 92 + (x - 452) * 0.95 + 6 * math.sin(x / 9.0)


def draw_grove(mc, L, ctx):
    """The bamboo grove in the top right: green culms crowding up out of the picture, each lit down its left side with its
    nodes ringed, leaves feathering out between them, dry leaves on the ground under; the deer-scarer at its foot, a
    stone basin for it to spill into and the stone its tail knocks, and the bamboo pipe that feeds it."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, hsh, noise = mc.W, mc.hsh, mc.noise
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    season = S.season(mc)
    snowy = season == 'snow'
    cul = [rgb(c) for c in ('#3a5a22', '#4e7a2a', '#6a9a36', '#8ab84a', '#b4d470')]
    if season == 'winter':
        cul = [mix(c, (150, 150, 90), 0.2) for c in cul]
    lv = [rgb(c) for c in ('#1e4a1e', '#2a6026', '#3a7a30', '#52923c', '#74ac4e')]
    if season in ('winter', 'snow'):
        lv = [mix(c, (140, 140, 80), 0.18) for c in lv]

    def grove(c):
        culms = []
        for k in range(26):
            x = 452 + hsh(k, 1, 560) % 78
            foot = min(int(grove_edge(x)) - 2 - hsh(k, 2, 560) % 18, 160)
            culms.append((foot, x, 3 + hsh(k, 3, 560) % 2))
        culms.sort()
        for foot, x, w in culms:                                           # from the back (higher feet) forward
            lean = ((hsh(x, 0, 561) % 5) - 2) * 0.04
            for y in range(0, foot + 1):
                xx = round(x + (foot - y) * lean)
                for i in range(w):
                    col = cul[4] if i == 0 else cul[2] if i < w - 1 else cul[0]
                    if (y + x * 3) % 17 == 0:
                        col = cul[1] if i else cul[3]                      # a node
                    elif (y + x * 3) % 17 == 1:
                        col = cul[4] if i < w - 1 else cul[1]
                    c.px(xx + i, y, col)
            # the leaves: sprays off the culm, thicker high up
            for j in range(6):
                ly = hsh(x, j, 562) % max(8, foot - 20)
                side = 1 if (j + x) % 2 else -1
                for s in range(6 + hsh(x, j, 563) % 5):
                    lx = round(x + (foot - ly) * lean) + side * (2 + s)
                    yy = ly + s // 2
                    c.px(lx, yy, lv[2 + (s % 3 == 0)]); c.px(lx, yy + 1, lv[1])
                    if s % 2 == 0:
                        c.px(lx, yy - 1, lv[4] if side < 0 else lv[3])
        for k in range(140):                                               # a canopy of leaves overhead
            x, y = 450 + hsh(k, 1, 564) % 80, hsh(k, 2, 564) % 60
            if c.get(x, y) or (hsh(k, 3, 564) % 3 == 0):
                for s in range(4):
                    c.px(x + s, y + s // 2, lv[(k + s) % 5])
    # the ground under the grove: dark, dry leaves on it
    a = base.a
    for y in range(WALL_Y[0], 170):
        for x in range(448, W):
            e = grove_edge(x)
            if y < e + 4:
                col = rgb('#4a4a2a') if hsh(x, y, 565) % 3 else rgb('#7a6a3a')
                if hsh(x, y, 566) % 7 == 0:
                    col = rgb('#a89050')
                if snowy:
                    col = rgb('#dfe6ee') if hsh(x, y, 567) % 4 else rgb('#b8c4d4')
                if y > e:
                    col = mix(col, tuple(int(v) for v in a[y, x, :3]), (y - e) / 4)
                a[y, x, :3] = col
    put(grove, edge=False)
    # a low bamboo fence along its front
    def fence(c):
        bam = Mat('#a8a05a', hi='#d8d08a', lo='#6a6430')
        xs = list(range(452, W, 2))
        for x in xs:
            e = int(grove_edge(x)) + 6
            for y in range(e - 9, e + 1):
                c.px(x, y, bam.hi if (x // 2) % 2 else bam.base)
            c.px(x, e - 9, bam.hi)
        for x in range(452, W):
            e = int(grove_edge(x)) + 6
            c.px(x, e - 6, rgb('#2a2418')); c.px(x, e - 5, bam.lo)
    put(fence)
    for x in range(452, W, 3):
        mc.block(x - 1, 0, x + 2, int(grove_edge(x)) + 4)

    # the deer-scarer: its posts, the stone it knocks, the basin it spills into, the pipe that fills it
    px_, py_ = TUBE
    st = Mat(art.GRANITE[2], hi=art.GRANITE[4], lo=art.GRANITE[0])

    def scarer(c):
        c.part(mc.ellipse(px_ + 22, py_ + 17, 12, 6), st, hi='tl', lo='rb')            # the basin under its open end
        c.part(mc.ellipse(px_ + 22, py_ + 16, 9, 4), Mat('#2e5a64', hi='#6a9aa4', lo='#1a3a42'), hi='b', lo='t')
        c.part(mc.ellipse(px_ - 17, py_ + 13, 6, 3), st, hi='tl', lo='rb')             # the knocking stone under its tail
        bam = Mat('#8a9040', hi='#c0c46a', lo='#5a5e22')
        for dx in (-3, 3):                                                             # the two posts it swings between
            c.part(mc.rows(px_ + dx - (1 if dx < 0 else 0), py_ - 3, px_ + dx + (0 if dx < 0 else 1), py_ + 15), bam, hi='l', lo='r')
            c.px(px_ + dx, py_ - 4, bam.lo)
        c.rect(px_ - 4, py_ + 15, px_ + 5, py_ + 16, rgb('#3a3020'))
        art.thick(c, px_ + 46, py_ - 22, px_ + 26, py_ - 10, 3, bam)                    # the pipe, from the grove
        c.px(px_ + 26, py_ - 9, rgb('#bfe4ec')); c.px(px_ + 25, py_ - 8, rgb('#88c0d0')); c.px(px_ + 25, py_ - 6, rgb('#bfe4ec'))
        for (x, y) in ((px_ + 46, py_ - 22), (px_ + 36, py_ - 16)):                    # on its crossed stakes
            art.line(c, x - 3, y - 2, x + 2, y + 12, bam.lo); art.line(c, x + 3, y - 2, x - 2, y + 12, bam.lo)
    shadow(px_ + 4, py_ + 19, 30, 4, 0.3, seed=570)
    put(scarer)
    mc.block(px_ - 24, py_ - 12, px_ + 34, py_ + 21)
    T = L['things']
    T['tube'] = dict(pivot=[px_, py_], box=[px_ - 26, py_ - 16, 60, 38])
    tb, dims = art.tube_sheet()
    EXTRA['tube'] = tb.a
    T['tubeSheet'] = list(dims)
    # the trickle from the basin down to the pond
    a = base.a
    for k in range(16):
        x, y = px_ + 24 - k // 3, py_ + 22 + k
        if 0 <= y < 334:
            a[y, x, :3] = rgb('#7ab0c0') if k % 3 else rgb('#c0e0e8')
            a[y, x + 1, :3] = rgb('#3a6a7a')


# ══════════ the tea house ══════════

def draw_teahouse(mc, L, ctx):
    """The tea house, top left, drawn into the picture (nobody goes behind it): a hipped roof of grey tiles with its
    ridge and the curl of its ends, deep eaves throwing a shadow down the wall; paper screens in a lattice between dark
    cedar posts, one slid open on the tatami room (a scroll hung in the alcove, a flower under it, the kettle on its
    brazier); the veranda in front, its boards running along, a stone step with sandals on it. The veranda's edge is
    where people sit."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    hsh, noise = mc.hsh, mc.noise
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    x0, x1 = TEA
    T = L['things']
    tile = [rgb(c) for c in ('#22262e', '#30363e', '#40474f', '#545c66', '#6c7682', '#8a94a0')]
    cedar = Mat('#6a4630', hi='#8e6446', lo='#3e281a')
    deck = Mat('#a8865e', hi='#ccaa7e', lo='#6e5438')
    paper = [rgb(c) for c in ('#d8ccae', '#ece2c6', '#f6eed8', '#fffaea')]
    kum = rgb('#5a3e2a')
    screens = []

    def house(c):
        # the wall: posts, and between them the paper screens in their lattice
        posts = [x0 + 2, 46, 80, 114, 150, x1 - 4]
        for y in range(EAVE, FLOOR + 1):
            for x in range(x0, x1 + 1):
                c.px(x, y, cedar.base)
        for i in range(len(posts) - 1):
            sx0, sx1 = posts[i] + 4, posts[i + 1] - 1
            if i == 2:                                                     # this one slid open: the tatami room
                for y in range(EAVE + 2, FLOOR - 1):
                    for x in range(sx0, sx1 + 1):
                        col = rgb('#3a2a1e')
                        if y > FLOOR - 16:                                 # the mats, edged in black cloth
                            col = rgb('#b4ac6a') if (x + y) % 3 else rgb('#a29a5a')
                            if (y - (FLOOR - 16)) % 9 == 0 or x == sx0 + 14:
                                col = rgb('#2a2620')
                        elif x > sx1 - 12:                                 # the alcove: a scroll, a flower
                            col = rgb('#4a3826')
                        c.px(x, y, col)
                c.part(mc.rows(sx1 - 8, EAVE + 6, sx1 - 4, EAVE + 22), Mat('#e8e0c8', hi='#fffaf0', lo='#b8ae94'), hi='tl', lo='rb')
                for y in range(EAVE + 9, EAVE + 19, 2):
                    c.rect(sx1 - 7, y, sx1 - 5, y, rgb('#3a3028'))
                c.rect(sx1 - 8, EAVE + 5, sx1 - 4, EAVE + 5, rgb('#6a4a2a'))
                c.part(mc.rows(sx1 - 8, FLOOR - 20, sx1 - 5, FLOOR - 17), Mat('#3a4a5a', hi='#5a6a7a', lo='#22303a'), hi='tl', lo='rb')
                c.px(sx1 - 7, FLOOR - 22, rgb('#e84a5a')); c.px(sx1 - 6, FLOOR - 23, rgb('#e84a5a')); c.px(sx1 - 6, FLOOR - 21, rgb('#3a7a3a'))
                c.part(mc.rows(sx0 + 3, FLOOR - 12, sx0 + 9, FLOOR - 8), Mat('#5a3020', hi='#8a4a30', lo='#3a1a10'), hi='t', lo='b')   # the brazier
                c.part(mc.rows(sx0 + 4, FLOOR - 17, sx0 + 8, FLOOR - 13), Mat('#2a2a2e', hi='#5a5a62', lo='#121216'), hi='tl', lo='rb')   # the kettle
                c.px(sx0 + 6, FLOOR - 18, rgb('#2a2a2e'))
                # the screen slid aside, over the next post's half
                continue
            screens.append([sx0, EAVE + 2, sx1 - sx0 + 1, FLOOR - EAVE - 3])
            for y in range(EAVE + 2, FLOOR - 1):
                for x in range(sx0, sx1 + 1):
                    u, v = (x - sx0) % 7, (y - EAVE - 2) % 8
                    col = paper[2] if (x + y) % 5 else paper[1]
                    if u == 6 or v == 7:
                        col = kum
                    elif u == 0 or v == 0:
                        col = paper[3]
                    if y > FLOOR - 9:
                        col = cedar.lo if v != 7 else shade(cedar.lo, 0.2)  # the wooden panel along the screen's foot
                        if y == FLOOR - 8:
                            col = cedar.hi
                    c.px(x, y, col)
        for px_ in posts:
            c.part(mc.rows(px_, EAVE, px_ + 3, FLOOR), cedar, hi='l', lo='r')
        c.part(mc.rows(x0, FLOOR - 1, x1, FLOOR), Mat(cedar.lo, lo=shade(cedar.lo, 0.3)), hi='', lo='b')    # the sill
        # the eave's shadow down the wall
        for y in range(EAVE, EAVE + 7):
            for x in range(x0, x1 + 1):
                if c.get(x, y):
                    c.px(x, y, shade(c.get(x, y), 0.5 - 0.07 * (y - EAVE)))
        # the veranda: its boards running along, the lit front edge, the shadow under it, its posts
        for y in range(FLOOR + 1, DECK_FRONT + 1):
            for x in range(x0 - 4, x1 + 5):
                col = deck.base if (y - FLOOR) % 3 else deck.lo
                if (y - FLOOR) % 3 == 1:
                    col = mix(deck.base, deck.hi, 0.4)
                if hsh(x // 9, y // 3, 590) % 5 == 0 and x % 9 == 0:
                    col = deck.lo                                          # where one board butts the next
                if hsh(x, y, 591) % 13 == 0:
                    col = shade(col, 0.1)
                c.px(x, y, col)
        for x in range(x0 - 4, x1 + 5):
            c.px(x, DECK_FRONT, deck.hi)
            for y in range(DECK_FRONT + 1, DECK_FRONT + 5):
                c.px(x, y, cedar.base if y < DECK_FRONT + 3 else cedar.lo)
            for y in range(DECK_FRONT + 5, TEA_FOOT + 1):
                c.px(x, y, rgb('#1e1810'))
        for px_ in range(x0, x1 + 1, 34):
            c.part(mc.rows(px_, DECK_FRONT + 5, px_ + 2, TEA_FOOT), cedar, hi='l', lo='r')
        # the roof: hipped, of grey tiles in rolls running down it, the ridge along the top with its curled ends
        rx0, rx1 = x0 - 10, x1 + 10
        ridge = ROOF_TOP + 6
        hip_l, hip_r = rx0 + 34, rx1 - 34
        for y in range(ROOF_TOP, EAVE + 1):
            tt = max(0.0, (y - ridge) / (EAVE - ridge))
            lx = hip_l - (hip_l - rx0) * tt
            rxx = hip_r + (rx1 - hip_r) * tt
            for x in range(rx0, rx1 + 1):
                if y < ridge:
                    if hip_l - 2 <= x <= hip_r + 2:                         # the ridge
                        col = tile[4] if y == ROOF_TOP + 1 else tile[3] if y < ridge - 2 else tile[1]
                        if y == ROOF_TOP and (x < hip_l + 3 or x > hip_r - 3):
                            continue
                        c.px(x, y, col)
                    continue
                if x < lx or x > rxx:
                    continue
                if x < hip_l and (x - lx) < (y - ridge) * 1.05:             # the left hip, in the light
                    u = (y + x // 2) % 5
                    col = tile[4] if u == 0 else tile[3]
                elif x > hip_r and (rxx - x) < (y - ridge) * 1.05:          # the right hip, in shade
                    u = (y - x // 2) % 5
                    col = tile[2] if u == 0 else tile[1]
                else:                                                      # the front, its rolls running down
                    u = (x - rx0) % 5
                    col = tile[3] if u == 0 else tile[4] if u == 1 else tile[2] if u < 4 else tile[1]
                    if (y - ridge) % 6 == 5:
                        col = shade(col, 0.15)                             # the courses of tiles
                    col = mix(col, tile[2], tt * 0.3)
                if y >= EAVE - 1:
                    col = tile[0] if y == EAVE else tile[5] if (x - rx0) % 5 in (1, 2) else tile[3]   # the round tile ends
                c.px(x, y, col)
        for end, d in ((hip_l - 3, -1), (hip_r + 3, 1)):                   # the curled ridge ends
            for k in range(5):
                c.px(end + d * k, ROOF_TOP + 1 - (k // 2), tile[4]); c.px(end + d * k, ROOF_TOP + 2 - (k // 2), tile[2])
        for k in range(70):                                                # weathering: a darker tile here and there
            x, y = rx0 + 8 + hsh(k, 1, 595) % (rx1 - rx0 - 16), ridge + 3 + hsh(k, 2, 595) % (EAVE - ridge - 6)
            cur = c.get(x, y)
            if cur in tile[1:5]:
                c.px(x, y, mix(cur, rgb('#4a5a4a'), 0.45))
        if S.season(mc) == 'snow':
            # snow lying on the roof, keeping its planes: the lit left hip, the front, the shaded right hip, the ridge
            # with a line of shade under its cap, the hips' edges, and the eaves' round tile ends showing under a lip
            sn = [rgb(v) for v in SNOW]
            for y in range(ROOF_TOP, EAVE - 1):
                tt = max(0.0, (y - ridge) / (EAVE - ridge))
                lx = hip_l - (hip_l - rx0) * tt
                rxx = hip_r + (rx1 - hip_r) * tt
                for x in range(rx0, rx1 + 1):
                    if not c.get(x, y):
                        continue
                    lump = noise(x, y, 5, 596) * 0.9 + noise(x, y, 2, 597) * 0.35
                    if y < ridge:
                        if y == ridge - 1:
                            continue                                       # (the cap's shaded underside: the ridge line)
                        v = 6 if y <= ROOF_TOP + 1 else 5 + lump * 0.6
                        if x > hip_r - 6:
                            v -= 1.2
                    elif x < hip_l and (x - lx) < (y - ridge) * 1.05:      # the left hip, in the light
                        v = 5.7 + lump * 0.7 - tt * 0.4
                        if abs((x - lx) - (y - ridge) * 1.05) < 1.6:
                            v = 2.6                                        # (the hip's edge)
                    elif x > hip_r and (rxx - x) < (y - ridge) * 1.05:     # the right hip, in shade
                        v = 1.8 + lump * 0.6 - tt * 0.3
                        if abs((rxx - x) - (y - ridge) * 1.05) < 1.1:
                            v = 4.2                                        # (its edge catches a little light)
                    else:                                                  # the front: soft courses under the snow
                        v = 3.6 + lump * 0.7 - tt * 0.5
                        if (y - ridge) % 6 == 5 and (x + y) % 3:
                            v -= 0.9
                    if y >= EAVE - 3:
                        v = 6 if y == EAVE - 2 else v                      # the lip of the snow over the eave
                        if y == EAVE - 2 and hsh(x // 3, 1, 598) % 4 == 0:
                            continue                                       # (gaps where the tiles show)
                    c.px(x, y, sn[max(1, min(6, round(v)))])
            for x in range(rx0 + 3, rx1 - 2, 4):                           # icicles under the lip, here and there
                if hsh(x, 3, 599) % 3 == 0:
                    for k in range(1 + hsh(x, 4, 599) % 3):
                        c.px(x, EAVE + 1 + k, sn[5] if k == 0 else sn[3])
    put(house)
    for y in range(TEA_FOOT + 1, TEA_FOOT + 5):                              # the veranda's shadow on the moss
        for x in range(x0 - 4, x1 + 5):
            cur = base.get(x, y)
            if cur:
                base.px(x, y, mix(cur, (14, 22, 30), 0.36 - 0.08 * (y - TEA_FOOT - 1)))
    mc.block(x0 - 4, 60, x1 + 4, TEA_FOOT)
    T['screens'] = screens
    # the stone step, with sandals
    stp = art.boulder(22, 7, seed=33)
    put(at(stp, 112, TEA_FOOT + 6))
    def sandals(c):
        for dx in (0, 6):
            c.part(mc.rows(104 + dx, TEA_FOOT, 107 + dx, TEA_FOOT + 1), Mat('#c8a870', hi='#e8c890', lo='#8a7040'), hi='t', lo='b')
            c.px(105 + dx, TEA_FOOT - 1, rgb('#c8342a'))
    put(sandals)
    # the tea tray on the veranda: a pot and cups
    tx, ty = TRAY
    def tray(c):
        c.part(mc.rows(tx - 11, ty, tx + 11, ty + 3), Mat('#3a1a14', hi='#6a3424', lo='#1e0c08'), hi='t', lo='b')
        c.part(mc.rows(tx - 8, ty - 6, tx - 2, ty - 1), Mat('#5a4a3a', hi='#8a7a62', lo='#2e2418'), hi='tl', lo='rb')   # the pot
        c.rect(tx - 9, ty - 4, tx - 9, ty - 3, rgb('#5a4a3a'))
        c.px(tx - 5, ty - 7, rgb('#2e2418'))
        for dx in (2, 6):
            c.part(mc.rows(tx + dx, ty - 3, tx + dx + 2, ty - 1), Mat('#e8e2d0', hi='#ffffff', lo='#a8a08c'), hi='t', lo='rb')
            c.px(tx + dx + 1, ty - 3, rgb('#6a8a3a'))
    put(tray)
    L['spots'] = [['fridge', tx - 14, ty - 10, 28, 16]]
    T['tray'] = [tx - 14, ty - 10, 28, 16]
    # the seats: along the veranda's edge, legs down over it
    T['veranda'] = []
    for sx in VERANDA_SEATS:
        T['veranda'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=TEA_FOOT + 2, ax=sx, ay=TEA_FOOT + 16, pose='front', flip=False, hit=[sx - 14, FLOOR - 16, 28, 36]))
    for sc in screens:                                                       # the paper screens are the light at night
        mc.light(sc[0] + sc[2] // 2, TEA_FOOT + 4, sc[2] * 0.9, 18, '#ffd890', 0.2)


# ══════════ the dry garden ══════════

def draw_dry(mc, L, ctx):
    """The dry garden: white gravel raked in long lines, rippling round its rocks, inside a kerb of cut stone with a line of
    dark river pebbles along it; the rocks standing up out of it, moss round their feet. The rocks are also kept as a
    picture of their own (EXTRA rocks), for the page to lay over its raking."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    hsh, noise = mc.hsh, mc.noise
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    season = S.season(mc)
    snowy = season == 'snow'
    a = base.a
    x0, y0, x1, y1 = SAND
    sand = [rgb(c) for c in ('#9a968a', '#b8b4a8', '#d2cec2', '#e2ded2', '#f0ece2')]
    if snowy:
        sand = [rgb(c) for c in ('#a8b4c6', '#c4d0de', '#dce4ee', '#eaf0f6', '#f8fbfe')]
    g = [rgb(c) for c in art.GRANITE]
    for y in range(DG[1], DG[3] + 1):
        for x in range(DG[0], DG[2] + 1):
            inside = x0 <= x <= x1 and y0 <= y <= y1
            if inside:
                # raked: straight lines along, but rings round each rock
                best, r_ = None, 0
                for (rx, ry, rr, _, _) in ROCKS:
                    d = math.hypot(x - rx, (y - ry) / K)
                    if d < rr + 22 and (best is None or d - rr < best):
                        best, r_ = d - rr, d
                if best is not None:
                    v = (r_ % 4)
                else:
                    v = (y - y0) % 4
                k = 3 if v < 1 else 1 if v < 2 else 2 if v < 3 else 4
                if best is not None and best < 1.5:
                    k = 2
                col = sand[k]
                if hsh(x, y, 600) % 9 == 0:
                    col = sand[max(0, k - 1)]
                elif hsh(x, y, 601) % 13 == 0:
                    col = sand[4]
            else:
                # the kerb: cut granite, its top lit; inside it a line of dark pebbles
                ring = min(x - DG[0], DG[2] - x, y - DG[1], DG[3] - y)
                if ring <= 3:
                    seg = ((x + y * 0) // 14) if (y - DG[1] <= 3 or DG[3] - y <= 3) else (y // 10)
                    col = g[4] if ring == 0 else g[3] if ring == 1 else g[2] if ring == 2 else g[1]
                    if (y - DG[1] <= 3 or DG[3] - y <= 3) and (x - DG[0]) % 14 == 0 and ring > 0:
                        col = g[0]
                    elif (x - DG[0] <= 3 or DG[2] - x <= 3) and (y - DG[1]) % 10 == 0 and ring > 0:
                        col = g[0]
                    if snowy and ring == 0:
                        col = rgb('#f4f8fc')
                else:
                    col = rgb('#3a3a3e') if (x + y) % 2 else rgb('#5a5a60')
                    if hsh(x, y, 602) % 3 == 0:
                        col = rgb('#76767c')
                    if snowy and hsh(x, y, 603) % 3:
                        col = rgb('#dfe6ee')
            a[y, x, :3] = col
    for x in range(DG[0], DG[2] + 2):                                       # the kerb's shadow on the moss below
        for y in (DG[3] + 1, DG[3] + 2):
            a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (14, 22, 30), 0.3 if y == DG[3] + 1 else 0.15)
    mc.block(DG[0], DG[1], DG[2], DG[3])
    # the rocks: on the picture, and on a layer of their own for the page
    layer = Cv(mc.W, mc.H)
    for k, (rx, ry, rr, hh, mossy) in enumerate(ROCKS):
        rock = art.boulder(2 * rr + 1, hh, seed=610 + k, mossy=mossy, season=season)
        # moss round its foot, and its shadow on the gravel
        def foot(c, rx=rx, ry=ry, rr=rr, k=k):
            mz = art.moss(season)
            for y in range(int(ry - rr * K) - 1, int(ry + rr * K * 0.5) + 3):
                for x in range(rx - rr - 4, rx + rr + 5):
                    d = math.hypot(x - rx, (y - ry) / K * 1.25)
                    if d < rr + 2.5 + noise(x, y, 3, 620 + k) * 1.5:
                        c.px(x, y, mz[1 + (mc.hsh(x, y, 621) % 3)])
        put(foot, edge=False, layer=layer)
        put(at(rock, rx, ry + 2), layer=layer)
    a2 = layer.a
    sh = np.zeros_like(a2)
    for k, (rx, ry, rr, hh, mossy) in enumerate(ROCKS):                     # a soft shadow to the lower right of each
        for y in range(ry - 2, ry + 6):
            for x in range(rx - rr + 2, rx + rr + 8):
                d = ((x - rx - 4) / (rr + 3)) ** 2 + ((y - ry - 2) / 3.2) ** 2
                if d < 1 and not a2[y, x, 3]:
                    sh[y, x] = (20, 24, 34, 70 if d > 0.6 else 100)
                    a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (20, 24, 34), 0.3 if d > 0.6 else 0.4)
    crop = np.where(a2[..., 3:] > 0, a2, sh)
    EXTRA['rocks'] = crop[y0:y1 + 1, x0:x1 + 1].copy()
    T = L['things']
    T['sand'] = [x0, y0, x1 - x0 + 1, y1 - y0 + 1]
    T['rocks'] = [[rx, ry, rr] for (rx, ry, rr, _, _) in ROCKS]
    T['k'] = K
    # the post at the corner, the smoothing board hung on it (the rake is the page's)
    pst = art.rake_post()
    shadow(RAKE_POST[0] + 2, RAKE_POST[1] + 1, 5, 1.5, 0.3, seed=630)
    put(at(pst, *RAKE_POST), over=RAKE_POST[1])
    mc.block(RAKE_POST[0] - 3, RAKE_POST[1] - 6, RAKE_POST[0] + 3, RAKE_POST[1])
    T['rake'] = dict(post=list(RAKE_POST), stand=list(RAKE_STAND), box=[RAKE_POST[0] - 8, RAKE_POST[1] - 34, 18, 36])
    EXTRA['rake'] = art.rake().a
    EXTRA['rakehead'] = art.rake_head().a


# ══════════ the pond ══════════

def draw_pond(mc, L, ctx, water):
    """The water (dark in the middle, clearer toward the edges, the sky in it, the banks' shadow along the north side);
    its edging of rounded stones, moss between them; the rock island with its pine; the arched red bridge over the
    channel; the stepping stones; water lilies, and in the spring cherry petals floating, in the fall red leaves."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    season = S.season(mc)
    snowy = season == 'snow'
    a = base.a
    deep = dict(summer=('#163a40', '#1e4a50', '#285c60', '#36706e', '#4a8680', '#7ab0a8'),
                spring=('#18403e', '#20504c', '#2c625a', '#3c7668', '#528a78', '#86b8a4'),
                fall=('#14343e', '#1a424c', '#24525a', '#30646a', '#447a7a', '#76a6a4'),
                winter=('#16303e', '#1c3c4a', '#264a58', '#325a68', '#46707c', '#7aa0ae'))
    wc = [rgb(c) for c in deep.get(season if season != 'snow' else 'winter', deep['summer'])]
    ys, xs = np.nonzero(water)
    by0, by1, bx0, bx1 = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
    for y, x in zip(ys, xs):
        d = in_pond(x, y)
        k = 0 if d > 0.7 else 1 if d > 0.4 else 2 if d > 0.18 else 3
        n = noise(x, y, 14, 640)
        if n > 0.4 and k > 0:
            k -= 1
        col = wc[k]
        above = sum(1 for dy in range(1, 5) if y - dy >= 0 and not water[y - dy, x])
        if above:                                                          # the bank's shadow and its face along the north side
            col = shade(col, 0.1 * above)
            if not water[y - 1, x]:
                col = rgb(art.GRANITE[1])
        if (hsh(x // 6, y, 641) % 19 == 0) and noise(x, y, 8, 642) > 0.1:   # the sky's light in ripples
            col = wc[4] if hsh(x, y, 643) % 3 else wc[5]
        if BR[0] + 2 <= x <= BR[1] - 2 and BR[2] + 12 <= y <= BR[2] + 12 + arch(x) * 0.8 and hsh(x // 2, y, 710) % 3:
            col = mix(col, (180, 60, 40), 0.28)                            # the bridge's red, broken in the water under it
        a[y, x, :3] = col
    snap = a[..., :3].copy()
    # the edging: rounded stones all round the water, moss between them
    g = [rgb(c) for c in art.GRANITE]
    mz = art.moss(season)
    near = np.zeros_like(water)
    for dy in range(-3, 4):
        for dx in range(-4, 5):
            if dx * dx / 16 + dy * dy / 9 <= 1:
                near |= np.roll(np.roll(water, dy, 0), dx, 1)
    edge = near & ~water
    for y, x in zip(*np.nonzero(edge)):
        cx_, cy_ = x // 5, y // 3
        h = hsh(cx_, cy_, 650)
        u, v = (x % 5) / 5, (y % 3) / 3
        if h % 5 == 0:
            col = mz[1 + (hsh(x, y, 651) % 3)]
        else:
            kk = 4 if (u < 0.4 and v < 0.5) else 3 if u + v < 1.0 else 2
            if u > 0.8 or v > 0.7:
                kk = 1
            col = g[kk + (h % 2) - 1 if kk > 1 else kk]
            if snowy and v < 0.5 and u < 0.8:
                col = rgb('#eef3fa')
        a[y, x, :3] = col
    # the island: rocks and moss, its pine
    ix, iy, irx, iry = ISLAND
    for y in range(iy - iry - 3, iy + iry + 3):
        for x in range(ix - irx - 3, ix + irx + 3):
            d = ((x - ix) / irx) ** 2 + ((y - iy) / iry) ** 2
            if d < 1:
                col = mz[3 if (x - ix) + (y - iy) * 2 < -4 else 2 if d < 0.6 else 1]
                if hsh(x, y, 660) % 11 == 0:
                    col = mz[4]
                a[y, x, :3] = col
    for k, (dx, dy, w, h) in enumerate(((-14, 4, 14, 9), (12, 5, 12, 8), (-2, 8, 10, 6), (16, -3, 9, 6))):
        st = art.boulder(w, h, seed=670 + k, mossy=0.3, season=season)
        put(at(st, ix + dx, iy + dy))
    pn = art.pine(var=2)
    pn.a = pn.a[:, ::-1].copy()                                            # leaning out to the west, over the water
    pfx, pfy = ix - 2, iy + 2
    shadow(pfx - 18, pfy + 3, 30, 5, 0.25, seed=671)
    put(lambda c: c.paste(pn, pfx - (pn.w - 1 - 24), pfy - pn.h + 1), over=pfy)
    mc.block(ix - irx, iy - iry, ix + irx, iy + iry)
    # lilies (summer; a few in spring and fall), petals in the spring, red leaves in the fall
    if season in ('summer', 'spring', 'fall'):
        n = dict(summer=16, spring=8, fall=11)[season]
        pad_ = [rgb(c) for c in (('#2a5a26', '#3a7430', '#52903c', '#6ea84a') if season != 'fall' else ('#5a5a22', '#7a7a2a', '#9a8a34', '#b8a040'))]
        spots = ((290, 236), (304, 246), (322, 232), (420, 244), (432, 236), (402, 252), (280, 226), (444, 226), (300, 140), (282, 160),
                 (360, 134), (392, 172), (318, 172), (270, 248), (414, 226), (350, 252))
        for k, (lx, ly) in enumerate(spots[:n]):
            rr = 3 + hsh(k, 1, 680) % 3
            for y in range(ly - rr, ly + rr + 1):
                for x in range(lx - rr * 2, lx + rr * 2 + 1):
                    dd = ((x - lx) / (rr * 1.7)) ** 2 + ((y - ly) / rr) ** 2 * 1.1
                    notch = x > lx and abs(y - ly) <= (x - lx) * 0.35
                    if dd < 1 and not notch and 0 <= y < H and water[y, x]:
                        col = pad_[3 if dd < 0.3 and x < lx else 2 if (x - lx) + (y - ly) * 2 < 0 else 1]
                        if dd > 0.7:
                            col = pad_[0] if y > ly else pad_[1]
                        a[y, x, :3] = col
            if season == 'summer' and k % 3 == 0:                          # a flower on it
                fc = rgb('#f4b8cc') if k % 2 else rgb('#fbf4ea')
                for (fx, fy) in ((0, -1), (-1, 0), (1, 0), (0, 0)):
                    a[ly + fy, lx - 2 + fx, :3] = fc
                a[ly - 1, lx - 2, :3] = tint(fc, 0.5)
                a[ly, lx - 2, :3] = rgb('#f2c230')
    if season == 'spring':
        for k in range(260):
            x, y = bx0 + hsh(k, 1, 690) % (bx1 - bx0), by0 + hsh(k, 2, 690) % (by1 - by0)
            if water[y, x] and (y < 190 or hsh(k, 3, 690) % 3 == 0):
                a[y, x, :3] = rgb('#f8c8da') if k % 3 else rgb('#fff0f6')
                if k % 4 == 0 and water[y, x + 1]:
                    a[y, x + 1, :3] = rgb('#e8a0bc')
    elif season == 'fall':
        for k in range(70):
            x, y = bx0 + hsh(k, 1, 691) % (bx1 - bx0), by0 + hsh(k, 2, 691) % (by1 - by0)
            if water[y, x] and water[y, x + 1]:
                cl = rgb(('#c8301e', '#e8562a', '#f6903c', '#a82018')[k % 4])
                a[y, x, :3] = cl; a[y, x + 1, :3] = shade(cl, 0.2)
                if k % 2:
                    a[y - 1, x, :3] = tint(cl, 0.2)
    # the stepping stones across the south lobe's corner
    for k, sy in enumerate((223, 231, 239, 247, 255)):
        sx = STONES_X + (3 if k % 2 else -3)
        st = art.boulder(12, 5, seed=700 + k)
        for y in range(sy - 2, sy + 4):                                    # a ring of ripple round each
            for x in range(sx - 9, sx + 10):
                if water[y, x] and abs(math.hypot((x - sx) / 8.5, (y - sy) / 3.2) - 1) < 0.16:
                    a[y, x, :3] = wc[4]
        put(at(st, sx, sy + 2))
    # the bridge
    draw_bridge(mc, L, ctx, water)
    # the box of koi food on the west bank
    fb = art.koi_food()
    ctx['stand'](fb, *FOOD, k=0.25)
    T = L['things']

    # the open water, the same every season (for the page to know where a click means food), and the open water this
    # season's picture shows (for the koi to be seen in: not under the bridge, the lilies, the stones, the island)
    open_ = water.copy()
    x0b, x1b = BR[0], BR[1]
    open_[186:214, x0b:x1b + 1] &= False                                   # (under the bridge's deck and rails)
    for sy in range(220, 262):
        open_[sy, STONES_X - 8:STONES_X + 9] &= False
    ys, xs = np.nonzero(open_)
    spans = []
    for y in range(by0, by1 + 1):
        row = open_[y]
        x = bx0
        while x <= bx1:
            if row[x]:
                s = x
                while x <= bx1 and row[x]:
                    x += 1
                spans.append([y, s, x - 1])
            x += 1
    lane_ok()
    T['pond'] = dict(box=[bx0, by0, bx1 - bx0 + 1, by1 - by0 + 1], spans=spans, lanes=LANES, lobes=[list(l) for l in LOBES])
    # (this season's: water whose colour is still the water's, after everything was drawn on it, is decided at the end)
    T['_water'] = (water, by0, by1, bx0, bx1, snap)
    # the pond's walls: everything but the bridge and the stepping stones
    for y in range(by0, by1 + 1, 3):
        band = water[y:y + 3].any(axis=0)
        xs_ = np.nonzero(band)[0]
        if not len(xs_):
            continue
        runs, s = [], xs_[0]
        for i in range(1, len(xs_) + 1):
            if i == len(xs_) or xs_[i] != xs_[i - 1] + 1:
                runs.append((s, xs_[i - 1])); s = xs_[i] if i < len(xs_) else s
        for (s, e) in runs:
            pieces = [(s, e)]
            if 184 <= y <= 216:
                pieces = [(p0, min(p1, BR[0] - 2)) for p0, p1 in pieces if p0 < BR[0] - 2] + [(max(p0, BR[1] + 2), p1) for p0, p1 in pieces if p1 > BR[1] + 2]
            if 214 <= y <= 262:
                pieces = [q for p0, p1 in pieces for q in ((p0, min(p1, STONES_X - 13)), (max(p0, STONES_X + 13), p1)) if q[0] <= q[1]]
            for p0, p1 in pieces:
                if p1 - p0 >= 4:
                    mc.block(int(p0) + 7, y, int(p1) - 7, min(y + 2, by1))
    # the channel's water either side of the bridge's walk
    mc.block(BR[0] + 14, 176, BR[1] - 14, 192)
    mc.block(BR[0] + 14, 209, BR[1] - 14, 224)


# koi swim lanes: closed loops through the water (each koi follows one, at its own pace); the page and the server share
# these through the layout (client/src/basement/garden-logic.ts)
LANES = [
    [(280, 150), (320, 132), (380, 130), (406, 136), (398, 168), (350, 176), (300, 172)],                     # round the north lobe
    [(300, 140), (360, 160), (410, 170), (445, 170), (468, 156), (462, 140), (440, 135), (380, 140), (330, 130)],
    [(290, 232), (330, 222), (400, 222), (436, 236), (420, 254), (350, 256), (296, 250)],                     # round the south lobe
    [(320, 244), (360, 232), (420, 232), (440, 246), (380, 252)],
    [(300, 160), (350, 172), (361, 199), (380, 230), (430, 240), (400, 252), (330, 244), (350, 222), (356, 190), (320, 150)],   # through the channel
    [(400, 136), (442, 135), (466, 156), (430, 174), (370, 168), (364, 200), (372, 226), (320, 236), (300, 226), (350, 214), (352, 180), (340, 150)],
]


def lane_ok():
    """Each koi lane, sampled as the page samples it (Catmull-Rom, closed), must keep well inside the water."""
    bad = []
    for li, way in enumerate(LANES):
        n = len(way)
        for i in range(n):
            p0, p1, p2, p3 = way[(i - 1) % n], way[i], way[(i + 1) % n], way[(i + 2) % n]
            steps = max(4, math.ceil(math.hypot(p2[0] - p1[0], p2[1] - p1[1])))
            for st in range(steps):
                t = st / steps
                f = lambda a, b, c, d: 0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3)
                x, y = f(p0[0], p1[0], p2[0], p3[0]), f(p0[1], p1[1], p2[1], p3[1])
                if in_pond(x, y) < 0.12 or in_pond(x - 4, y) < 0.02 or in_pond(x + 4, y) < 0.02:
                    bad.append((li, i, round(x), round(y)))
    if bad:
        seen = {}
        for li, i, x, y in bad:
            seen.setdefault((li, i), (x, y))
        raise SystemExit('garden: koi lanes out of the water: %s' % ', '.join('lane %d after point %d at %s' % (k[0], k[1], v) for k, v in seen.items()))


def draw_bridge(mc, L, ctx, water):
    """The arched red bridge over the channel: the far rail and its posts, the deck of boards laid across, rising to its
    crown; the near girder with the water's dark under its arch; the near rail, its posts capped with bronze. The deck is
    on the picture; the near rail is a piece in front of whoever crosses."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    hsh = mc.hsh
    put = ctx['put']
    x0, x1, wy, rise = BR
    V = art.VERMILION
    deck = Mat('#8a6a4a', hi='#b49470', lo='#5a4430')
    bronze = Mat('#7a6a3a', hi='#c8b060', lo='#4a3a18')
    a = base.a

    def far(c):
        for x in range(x0 - 2, x1 + 3):
            h = arch(x)
            top = round(wy - 11 - h)
            for y in range(top + 3, round(wy - 6 - h) + 1):                # the deck's far edge
                c.px(x, y, V.lo)
            c.px(x, top, V.hi); c.px(x, top + 1, V.base); c.px(x, top + 2, V.lo)   # the far rail
        for k, x in enumerate(range(x0, x1 + 1, 13)):
            h = arch(x)
            top = round(wy - 11 - h)
            c.part(mc.rows(x - 1, top - (3 if k in (0, 6) else 0), x + 1, round(wy - 6 - h)), V, hi='l', lo='r')
            if k in (0, 6):
                c.part(mc.rows(x - 1, top - 6, x + 1, top - 4), bronze, hi='tl', lo='rb')
        for x in range(x0, x1 + 1):                                        # the deck, its boards across
            h = arch(x)
            for y in range(round(wy - 6 - h), round(wy + 6 - h)):
                col = deck.base if (x - x0) % 3 else deck.lo
                if (x - x0) % 3 == 1:
                    col = mix(deck.base, deck.hi, 0.5)
                if y == round(wy - 6 - h):
                    col = shade(col, 0.25)
                c.px(x, y, col)
        for x in range(x0 - 2, x1 + 3):                                    # the near girder, following the arch
            h = arch(x)
            for y in range(round(wy + 6 - h), round(wy + 11 - h)):
                kk = y - round(wy + 6 - h)
                c.px(x, y, V.hi if kk == 0 else V.base if kk < 3 else V.lo)
        wat = [rgb(v) for v in ('#10262c', '#183a42', '#22505a', '#2e6670', '#4a8a90', '#7ab4b4')]
        for x in range(x0 + 4, x1 - 3):                                    # under its arch: the channel's water, seen through
            h = arch(x)
            top, bot = round(wy + 11 - h), round(wy + 11)
            for y in range(top, bot):
                u = (y - top) / max(1, bot - top)                          # (dark under the deck, lighter toward us)
                col = wat[0] if y - top < 2 else wat[1] if u < 0.45 else wat[2] if u < 0.8 else wat[3]
                if u > 0.35 and (y * 5 + x // 4) % 7 == 0 and (x + y) % 3:
                    col = wat[4]                                           # (ripples catching the light beyond)
                if u > 0.6 and (y * 3 + x // 6) % 11 == 0:
                    col = wat[5]
                c.px(x, y, col)
        for x in range(x0 + 2, x1 - 1):                                    # the arch's red mirrored on the water
            h = arch(x)
            for k in range(max(1, round(h * 0.35))):
                y = round(wy + 11) + k
                if water[y, x] and (x + k) % 4:
                    cur = c.get(x, y) or tuple(int(v) for v in a[y, x][:3])
                    c.px(x, y, mix(cur, V.lo, 0.34 - 0.07 * k))
        for x in (x0 - 3, x1 - 1):                                         # the stone abutments
            c.part(mc.rows(x, wy + 5, x + 5, wy + 13), Mat(art.GRANITE[3], hi=art.GRANITE[5], lo=art.GRANITE[1]), hi='tl', lo='rb')
    put(far)

    def near(c):
        for x in range(x0 - 2, x1 + 3):
            h = arch(x)
            top = round(wy - 3 - h)
            c.px(x, top, V.hi); c.px(x, top + 1, V.base); c.px(x, top + 2, V.lo)       # the top rail
            c.px(x, top + 6, V.base); c.px(x, top + 7, V.lo)                           # the middle rail
        for k, x in enumerate(range(x0, x1 + 1, 13)):
            h = arch(x)
            top = round(wy - 3 - h)
            end = k in (0, 6)
            c.part(mc.rows(x - 1, top - (3 if end else 0), x + 1, round(wy + 7 - h)), V, hi='l', lo='r')
            if end:                                                        # bronze onion caps on the end posts
                c.part([(top - 8, x, x), (top - 7, x - 1, x + 1)] + mc.rows(x - 2, top - 6, x + 2, top - 4), bronze, hi='tl', lo='rb')
    put(near, over=wy + 7)
    T = L['things']
    T['bridge'] = dict(x0=x0, x1=x1, y=wy, rise=rise, top=wy - 8, bottom=wy + 8)


# ══════════ things about the garden ══════════

def draw_things(mc, L, ctx):
    """The lanterns, the wash basin, the rack of wishing plaques, the shore bench; the cherry, the maples, azaleas clipped
    round, ferns and moss mounds."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh = mc.W, mc.H, mc.hsh
    put, at, shadow, stand = ctx['put'], ctx['at'], ctx['shadow'], ctx['stand']
    T = L['things']
    season = S.season(mc)

    # ── the trees (each a piece in front of whoever walks behind it) ──
    ch = art.cherry(season)
    cfx, cfy = 284, 86
    shadow(cfx + 10, cfy + 2, 40, 6, 0.28, seed=720)
    put(at(ch, cfx, cfy), over=cfy)
    mc.block(cfx - 4, cfy - 8, cfx + 4, cfy)
    if season == 'spring':                                                 # petals fallen under it
        a = base.a
        for k in range(160):
            x, y = cfx - 60 + hsh(k, 1, 721) % 120, cfy - 30 + hsh(k, 2, 721) % 50
            if WALL_Y[1] + 2 < y < 118 and 0 <= x < W and in_pond(x, y) < 0:
                a[y, x, :3] = rgb('#f8c8da') if k % 3 else rgb('#fff0f6')
    for (mx, my, red, var) in ((404, 96, False, 0), (500, 280, True, 1)):
        mp = art.maple(season, red=red, var=var)
        shadow(mx + 8, my + 2, 30, 5, 0.28, seed=730 + var)
        put(at(mp, mx, my), over=my)
        mc.block(mx - 3, my - 6, mx + 3, my)

    # ── stone lanterns ──
    for k, (x, y) in enumerate(((24, 158), (258, 96), (494, 190), (512, 246), (276, 276))):
        ln, (wx, wy) = art.lantern()
        stand(ln, x, y, k=0.32)
        lx, ly = x - ln.w // 2 + wx, y - ln.h + 1 + wy
        T['lamps'].append([lx, ly])
        mc.light(lx, ly + 10, 30, 22, '#ffcf80', 0.24)
    yk, (wx, wy) = art.yukimi()
    stand(yk, 300, 188, k=0.3)
    T['lamps'].append([300 - yk.w // 2 + wx, 188 - yk.h + 1 + wy])
    mc.light(300, 186, 30, 18, '#ffcf80', 0.22)

    # ── the wash basin by the tea house ──
    bs = art.basin()
    stand(bs, *BASIN, k=0.28, block=False)
    mc.block(BASIN[0] - 9, BASIN[1] - 5, BASIN[0] + 9, BASIN[1])
    T['basin'] = [BASIN[0] - bs.w // 2, BASIN[1] - bs.h + 1, bs.w, bs.h]

    # ── the rack of wishing plaques ──
    rk = art.ema_rack()
    stand(rk, *RACK, k=0.3)
    rx0, ry0 = RACK[0] - rk.w // 2, RACK[1] - rk.h + 1
    pegs = []
    for row, ry in enumerate((14, 24, 34)):
        for i in range(7):
            pegs.append([rx0 + 5 + i * 6 + (row % 2) * 2, ry0 + ry + 2])
    T['ema'] = dict(box=[rx0, ry0, rk.w, rk.h], foot=[RACK[0], RACK[1] + 12], pegs=pegs[:20])
    EXTRA['ema'] = art.ema_sheet().a

    # ── the shore bench, facing the pond ──
    bx, by, bw = BENCH
    bn = art.bench(bw)
    shadow(bx + bw / 2 + 2, by + 1, bw * 0.5, 2, 0.3, seed=740)
    put(lambda c: c.paste(bn, bx, by - bn.h + 1), over=by)
    mc.block(bx, by - 12, bx + bw - 1, by)
    T['bench'] = []
    for kk, sx in enumerate((bx + 12, bx + 36)):
        T['bench'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=by - 4, ax=bx - 12 if kk == 0 else bx + bw + 10, ay=by - 4, pose='front', flip=False, hit=[sx - 12, by - 36, 24, 36]))

    # ── azaleas, clipped round; ferns; moss mounds ──
    for k, (x, y, w, h) in enumerate(((60, 158, 22, 12), (160, 160, 20, 11), (216, 268, 20, 11), (330, 100, 18, 10),
                                      (440, 98, 20, 11), (492, 200, 18, 10), (290, 210, 16, 9), (478, 272, 18, 10), (8, 180, 16, 12),
                                      (8, 240, 16, 12), (368, 280, 18, 9), (330, 216, 14, 8))):
        az = art.azalea(season, w, h, seed=k, flower=('#e04a8a', '#f070a0', '#d83a6a')[k % 3])
        shadow(x + 2, y + 1, w * 0.5, 2, 0.3, seed=750 + k)
        put(at(az, x, y), over=y)
        mc.block(x - w // 2 + 2, y - h + 3, x + w // 2 - 2, y)
    for k, (x, y) in enumerate(((236, 96), (316, 92), (470, 190), (226, 262), (520, 160), (12, 140))):
        fn = camp.fern(0.8, seed=760 + k)
        S.wither(mc, fn, seed=k, kind='plant')
        put(at(fn, x, y), over=y)

    # ── where people stand about ──
    L['stands'] += [dict(x=60, y=150, face='down'), dict(x=180, y=150, face='down'), dict(x=244, y=230, face='left'), dict(x=270, y=201, face='right'),
                    dict(x=430, y=204, face='left'), dict(x=500, y=226, face='left'), dict(x=420, y=278, face='up'), dict(x=320, y=278, face='up'),
                    dict(x=300, y=112, face='down'), dict(x=410, y=114, face='down'), dict(x=246, y=126, face='right'), dict(x=480, y=258, face='left')]
    T['raker'] = dict(x=RAKE_STAND[0], y=RAKE_STAND[1], face='left')


def draw_front(mc, L, ctx):
    """The low bamboo fence along the front, the roofed gate in it with its bell, and the bus stop on the pavement; at the
    end, this season's open water for the koi."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh = mc.W, mc.H, mc.hsh
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    bam = Mat('#b0a460', hi='#e0d692', lo='#6e6634')
    post = art.DARKWOOD
    gx0, gx1 = GATE
    fy = FENCE_Y

    def fence(c):
        for (f0, f1) in ((0, gx0 - 1), (gx1 + 4, W - 1)):
            for x in range(f0, f1 + 1):
                for ry in (fy - 15, fy - 9, fy - 4):                       # three rails of bamboo
                    c.px(x, ry, bam.hi); c.px(x, ry + 1, bam.lo)
                    if (x - f0) % 23 == 11:
                        c.px(x, ry, bam.lo)                                # a node
            for x in range(f0 + 3, f1, 6):                                 # canes upright, lashed at each crossing
                for y in range(fy - 17, fy + 1):
                    c.px(x, y, bam.hi if y > fy - 17 else bam.base); c.px(x + 1, y, bam.lo)
                for ry in (fy - 15, fy - 9, fy - 4):
                    c.px(x, ry - 1, rgb('#1e1a14')); c.px(x + 1, ry + 2, rgb('#1e1a14'))
            for x in range(f0 + 1, f1, 46):                                # posts
                c.part(mc.rows(x, fy - 20, x + 3, fy), post, hi='l', lo='r')
        # the gate: two posts, a tie beam, a little hipped roof of tiles
        tile = [rgb(c) for c in ('#22262e', '#30363e', '#40474f', '#545c66', '#6c7682', '#8a94a0')]
        for x in (gx0 - 2, gx1):
            c.part(mc.rows(x, fy - 52, x + 5, fy), post, hi='l', lo='r')
            c.rect(x - 1, fy - 2, x + 6, fy, rgb(art.GRANITE[2]))
        c.part(mc.rows(gx0 - 6, fy - 48, gx1 + 9, fy - 45), post, hi='t', lo='b')
        rt, rb = fy - 66, fy - 52
        for y in range(rt, rb + 1):
            tt = (y - rt) / (rb - rt)
            l, r = round(gx0 - 2 - 14 * tt), round(gx1 + 6 + 14 * tt)
            for x in range(l, r + 1):
                if y == rt:
                    col = tile[4]
                elif y <= rt + 2:
                    col = tile[3] if y == rt + 1 else tile[1]
                elif y >= rb - 1:
                    col = tile[0] if y == rb else tile[5] if (x % 5) in (1, 2) else tile[3]
                else:
                    u = x % 5
                    col = tile[3] if u == 0 else tile[4] if u == 1 else tile[2] if u < 4 else tile[1]
                    if x < l + 4:
                        col = tile[4]
                    elif x > r - 4:
                        col = tile[1]
                c.px(x, y, col)
        for d, ex in ((-1, round(gx0 - 16)), (1, round(gx1 + 20))):
            c.px(ex + d, rb - 1, tile[4]); c.px(ex + 2 * d, rb - 2, tile[4])
        if S.season(mc) == 'snow':
            quilt(mc, c, gx0 - 20, gx1 + 24, rt, rb - 2, shade_from=gx1 + 4, seed=790)
        # the bell's bracket, its rope striped red and white
        bxp = gx0 + 6
        c.rect(bxp, fy - 44, bxp, fy - 42, rgb('#2a1a10'))
        for y in range(fy - 30, fy - 18):
            c.px(bxp, y, rgb('#d8342a') if (y // 2) % 2 else rgb('#f4efe2'))
        c.px(bxp - 1, fy - 18, rgb('#d8342a')); c.px(bxp + 1, fy - 18, rgb('#d8342a'))
    put(fence, over=fy)
    for (f0, f1) in ((0, gx0 - 1), (gx1 + 4, W - 1)):
        for x in range(f0, f1 + 1):
            for y in (fy + 1,):
                cur = base.get(x, y)
                if cur:
                    base.px(x, y, mix(cur, (14, 22, 30), 0.3))
        mc.block(f0, fy - 4, f1, fy)
    mc.block(gx0 - 3, fy - 4, gx0 + 3, fy)
    mc.block(gx1 - 1, fy - 4, gx1 + 6, fy)
    bl = art.bell()
    EXTRA['bell'] = bl.a
    T['bell'] = dict(at=[gx0 + 6, fy - 42], box=[gx0 - 2, fy - 46, 18, 32], foot=[gx0 + 14, fy + 6])
    T['lamps'].append([gx0 + 17, fy - 50])
    mc.light((gx0 + gx1) // 2 + 2, fy - 4, 40, 16, '#ffd890', 0.2)

    # the bus stop on the pavement, by the gate
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=780)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 30, STOP[0] + 2, STOP[1])
    bus.route(L)

    # the open water this season's picture shows, for the koi
    water, by0, by1, bx0, bx1, snap = T.pop('_water')
    m = np.zeros((by1 - by0 + 1, bx1 - bx0 + 1, 4), np.uint8)
    sub = base.a[by0:by1 + 1, bx0:bx1 + 1, :3].astype(int)
    pond = water[by0:by1 + 1, bx0:bx1 + 1]
    # (a dot is open if it is water and nothing was laid on it: compare against the pond's own colours)
    ok = pond.copy()
    for ov, e in mc.occluders:                                              # (and nothing in front of it)
        ys_, xs_ = np.nonzero(ov[..., 3] > 0)
        for yy, xx in zip(ys_ + e['y'], xs_ + e['x']):
            if by0 <= yy <= by1 and bx0 <= xx <= bx1:
                ok[yy - by0, xx - bx0] = False
    ok &= (sub == snap[by0:by1 + 1, bx0:bx1 + 1].astype(int)).all(axis=-1)
    m[ok] = (255, 255, 255, 255)
    EXTRA['pondmask'] = m
