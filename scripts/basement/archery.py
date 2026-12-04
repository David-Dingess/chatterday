"""The archery range: out on the bus. A clearing in the woods, seen from above like every scene: a shooting line across
the bottom with four lanes (a lane sign, a ground quiver of arrows and a bow stand at each), mown lanes running up the
picture to round straw bosses on their stands at three distances (near, middle, far), their faces in gold, red, blue,
black and white rings; a wall of hay bales behind them as a backstop, and an earth bank behind that; wind flags on poles.
Down the left, past a rope, the novelty targets: a frame of steel plates, a foam deer and a scarecrow with an apple on
his head. On the right the scorer's tent, with a bench and a table of scorecards under it, the chalkboard of records, a
rack of bows, a barrel of arrows and the cooler. Benches behind the line face up the range; lanterns on shepherd's hooks
and range lamps at the line light it at night. The bus stop is on the pavement along the bottom, the road under it.

The archers' bows, the arrows in flight and in the targets, the plates swinging, the apple, the flags and the records on
the chalkboard are the page's (client/src/basement/archery.tsx) and the server's (server/basement/archery.ts); the rules
both need are in client/src/basement/archery-logic.ts. SHELL = False: no basement, its own ground."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'Archery range'
BLURB = 'Draw, hold steady, mind the wind'
ORDER = 1130
SHELL = False
VIGNETTE = 0.12
GROUND = (4, 4, 524, 302)                        # where feet may go: down to the gutter (less what walk_blocks fences off)
EXTRA = {}


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


camp = _load('camp_art')
bus = _load('bus_art')
art = _load('archery_art')
S = camp.S                                       # the seasons (_seasons.py)

# the bottom of the picture, as at the go-kart track and the cages: the pavement, its kerb, the road the bus runs along
WALK = (290, 300)
KERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333
STOP = (40, 295)                                 # the foot of the bus stop's pole
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (56, 297): the bus stands over x 35..185

# the range
NLANE = 4
LX0, LW = 124, 62                                # the lanes: x from LX0, each LW wide
LINE_Y = 224                                     # the shooting line
SPOT_Y = 244                                     # where the archers' feet are, behind it
ROWS = ((92, 0), (146, 12), (192, -12))          # far, middle, near: each boss's foot, and how far it sits off the lane's middle
DIST = ('50', '30', '18')                        # their metres (as in archery-logic.ts TARGETS: far, middle, near)
BALES = (74, 64, 54)                             # the backstop's rows of bales (their feet)
LANE_COLOURS = ('#d8282e', '#2f62d8', '#f2c230', '#2e9a48')
PLATES = (80, 100)                               # the steel plates' frame (its foot)
DEER = (74, 152)
CROW = (92, 206)                                 # the scarecrow
FLAGS = ((LX0 - 2, 82), (LX0 + 2 * LW, 80), (LX0 + 4 * LW + 2, 82), (430, 92))
TENT = (426, 152)                                # the scorer's tent: its foot's middle
TENT_W = 84
BOARD = (497, 180)                               # the chalkboard's foot
SEASONS = ('spring', 'fall', 'winter', 'snow')     # drawn once a season as well (scripts/basement/_seasons.py; summer is base.png)
SEASONAL_EXTRA = ('platesbg', 'applebg')        # (the ground behind the plates and the apple goes with the season)


def lane_x(k):
    return LX0 + LW * k + LW // 2


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    camp.setup(mc)
    art.setup(mc)
    S.begin(mc)
    snowy = S.season(mc) == 'snow'
    cold = S.cold(mc)
    T = L['things']

    def put(draw_, over=None, shadow=False, edge=True, fine=None, snow=True):
        """mc.put / mc.put_over for a scene with no walls (outlined on a canvas one dot bigger all round; under snow, snow
        along its tops; a bare tree's twigs laid on after)."""
        t = Cv(W, H)
        draw_(t)
        a = np.pad(t.a, ((1, 1), (1, 1), (0, 0)))
        a = (mc.outline(a) if edge else a)[1:-1, 1:-1]
        if snowy and snow:
            a = S.snow(mc, a)
        if fine:
            fine(a)
        m = a[..., 3] > 0
        if not m.any():
            return
        if shadow:
            mc.foot_shadow(m)
        if over is None:
            base.a[m] = a[m]
            return
        ys, xs = np.nonzero(m)
        x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
        for c0 in range(x0, x1 + 1, 200):                       # (in strips: the sheet they are packed on is 256 wide)
            c1 = min(x1, c0 + 199)
            mc.occluders.append((a[y0:y1 + 1, c0:c1 + 1].copy(), dict(x=c0, y=y0, w=c1 - c0 + 1, h=y1 - y0 + 1, z=over)))

    def at(cv, x, y):
        return lambda c: c.paste(cv, x - cv.w // 2, y - cv.h + 1)

    def shadow(cx, cy, rx, ry, k=0.32, seed=1):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + noise(x, y, 9, seed) * 0.25
                if d <= 1 and (d < 0.74 or (x + y) % 2 == 0) and 0 <= x < W and 0 <= y < H and base.get(x, y):
                    base.px(x, y, mix(base.get(x, y), (14, 26, 30), k))

    def stand(cv, x, y, over=None, sh=True, block=True, k=0.3):
        """Something standing on the ground with the middle of its foot at (x, y): a shadow, and in the way, all of it:
        nobody may be stood behind it either, hidden by it to the chest (its whole height, up to a person's)."""
        if sh:
            shadow(x + 2, y + 1, cv.w * 0.45, 2.2, k, seed=x + y)
        put(at(cv, x, y), over=y if over is None else over)
        if block:
            mc.block(x - cv.w // 2 + 1, y - min(cv.h, 30), x + cv.w // 2 - 1, y)

    def plant(kind, x, y, var, over=None):
        t, sh, fine = S.tree(mc, kind, var)
        shadow(x + 6, y + 2, sh * 0.8, sh * 0.3, 0.4 if fine is None else 0.2, seed=var)
        put(at(t, x, y), over=over, fine=fine and (lambda a: S.lay(mc, a, fine, x - t.w // 2, y - t.h + 1)))

    draw_ground(mc, L, shadow)
    # ══════════ the woods: a row along the top behind the bank, down both sides ══════════
    kinds = ('pine', 'oak', 'pine', 'maple', 'pine', 'birch', 'pine', 'oak')
    for k, x in enumerate(range(-10, 560, 34)):                                  # the far row, over the bank's top
        plant(kinds[k % 8], x + hsh(k, 1, 500) % 9, 30 + hsh(k, 2, 500) % 6, k + 40)
    for k in range(22):                                                         # undergrowth along their feet
        x = 4 + k * 25 + hsh(k, 3, 500) % 9
        put(at(camp.bush(6 + hsh(k, 4, 500) % 4, seed=k), x, 34 + hsh(k, 5, 500) % 5))
    for k, (x, y, kind) in enumerate(((12, 74, 'pine'), (28, 118, 'oak'), (6, 162, 'pine'), (26, 206, 'maple'), (8, 250, 'pine'),
                                      (514, 74, 'pine'), (500, 118, 'maple'), (524, 150, 'pine'), (462, 66, 'birch'))):
        plant(kind, x, y, k + 80, over=y)
        mc.block(x - 6, y - 24, x + 6, y)                                # (its trunk, up to a person's height)
    for k, (x, y) in enumerate(((34, 140), (40, 182), (22, 230), (500, 136), (516, 104), (48, 92))):
        put(at(camp.bush(7 + k % 3, seed=60 + k), x, y), over=y)
    for k, (x, y) in enumerate(((42, 120), (36, 160), (38, 198), (112, 214), (60, 226), (380, 150), (506, 160))):
        put(at(camp.fern(0.9 + 0.1 * (k % 3), seed=k + 20), x, y), over=y)

    draw_range(mc, L, put, at, shadow, stand)
    draw_round(mc, L, put, at, shadow, stand)
    walk_blocks(mc, L)
    T['busLane'] = BUS_LANE
    T['status'] = 'At the archery range'
    T['bg'] = 'var(--archery-bg, #2c4a2a)'
    S.end(mc)


def draw_ground(mc, L, shadow):
    """The clearing's grass; the earth bank across the top; the lanes mown in stripes, worn where the archers walk up
    to pull; the shooting line in white; the deck the archers stand on; a gravel path behind; the pavement, kerb and road
    along the bottom (as at the go-kart track)."""
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    G = mc.GREENS
    tile = mc.grass_tile()
    a = base.a
    a[..., 3] = 255
    needles = [rgb('#5a4a2e'), rgb('#4a3c26'), rgb('#6e5a36'), rgb('#3c3220')]
    earth = [rgb(c) for c in ('#5a3e26', '#6e4c2e', '#82603a', '#97744a', '#ab8a5c')]
    gravel = [rgb(c) for c in ('#8a8274', '#a39a8a', '#b8ae9c', '#cdc3b0', '#6e685c')]
    lx1 = LX0 + NLANE * LW
    for y in range(H):
        for x in range(W):
            i = tile[y % 32][x % 32]
            n = noise(x, y, 40, 3)
            if n > 0.42 and i == 2 and (x * 3 + y) % 4 < 2:
                i = 1
            col = G[i]
            if n < -0.5 and i >= 2 and (x + y * 3) % 5 < 2:
                col = mc.DRY
            # the forest floor at the edges: needles and leaf litter
            wood = max((30 - y) / 16, (36 - x) / 22 - max(0, y - 250) / 30, (x - 496) / 22 - max(0, y - 170) / 30) + noise(x, y, 16, 9) * 0.45
            if y < 290 and (wood > 0.55 or (wood > 0.2 and hsh(x, y, 70) % 3 == 0)):
                col = needles[hsh(x, y // 2, 71) % 4]
            # the mown lanes: stripes down each lane, light and dark in turn, cross-cut every so often
            if LX0 <= x < lx1 and BALES[0] < y <= LINE_Y:
                k = (x - LX0) // LW
                g = G[3] if k % 2 == 0 else G[2]
                if (y // 18) % 2 == (k % 2):
                    g = mix(g, G[1], 0.35)
                if tile[y % 32][x % 32] <= 1:
                    g = shade(g, 0.06)
                if (x - LX0) % LW in (0, LW - 1) and hsh(x, y, 72) % 4:
                    g = mix(g, rgb('#e8ecd8'), 0.55)                         # the lanes' edges, chalked
                # worn where the archers walk up the middle to pull their arrows
                wx = lane_x(k) + 2 * math.sin(y / 11.0 + k)
                if abs(x - wx) < 2.2 + noise(x, y, 5, 73 + k) and hsh(x, y, 74) % 3 and y > ROWS[0][0] + 4:
                    g = mix(g, rgb('#9a9a5a'), 0.4)
                col = g
            # the earth bank behind the bales: raked earth, grass along its top
            if y < BALES[2] - 4 and 96 <= x <= 400 or (y < BALES[0] and 104 <= x <= 392):
                top = 26 + 3 * math.sin(x / 23.0) + noise(x, y, 8, 75) * 3
                if y > top:
                    d = (y - top) / 26
                    j = 2 if hsh(x, y, 76) % 4 else (1 if hsh(x, y, 77) % 2 else 3)
                    if x < 112 or x > 384:
                        j = max(0, j - 1)
                    if (y - round(top)) % 5 == 0 and hsh(x // 3, y, 81) % 3:
                        j = max(0, j - 1)                                              # the rake's furrows across it
                    elif (y - round(top)) % 5 == 1:
                        j = min(4, j + 1)                                              # and the lit lip of each
                    if d < 0.14:
                        col = G[3] if y - top < 1.5 else G[2] if hsh(x, y, 78) % 3 else G[1]   # grass hanging over its lip
                    else:
                        col = earth[j] if d < 0.7 else earth[max(0, j - 1)]
                        if hsh(x, y, 79) % 41 == 0:
                            col = rgb('#c8c0b0')                                       # a stone in the earth
                        elif hsh(x // 2, y // 3, 80) % 37 == 0 and d < 0.6:
                            col = G[1] if (x + y) % 2 else G[2]                        # a weed come up in it
                        if S.season(mc) == 'snow' and (y - round(top)) % 5 != 0:
                            col = mix(col, rgb('#eef3fa'), 0.82 if hsh(x, y, 82) % 5 else 0.6)   # under snow, the furrows showing
            # the deck: a strip of boards along the line, under the archers
            if LX0 - 4 <= x < lx1 + 4 and LINE_Y + 3 <= y <= LINE_Y + 28:
                bx = (x - LX0 + 4) // 3
                bw = rgb('#b48a5a') if bx % 2 else rgb('#a67c4e')
                if (x - LX0 + 4) % 3 == 2:
                    bw = rgb('#6a4a2c')                                                # the gaps between boards
                elif hsh(bx, y // 30, 80) % 5 == 0:
                    bw = shade(bw, 0.08)
                if hsh(x, y, 81) % 13 == 0:
                    bw = shade(bw, 0.1)                                                # the grain
                if y in (LINE_Y + 3, LINE_Y + 28):
                    bw = rgb('#5a3e24')
                elif y == LINE_Y + 4:
                    bw = tint(bw, 0.18)
                if (x - LX0 + 4) % 3 != 2 and (y - LINE_Y) % 12 == 0:
                    bw = rgb('#d8d4c8') if (x + y) % 3 else bw                         # nail heads
                col = bw
            # the gravel path behind, from the stop along to the tent
            py = 270 + 6 * math.sin(x / 50.0)
            if 0 <= x and abs(y - py) < 7 + noise(x, y, 7, 82) * 1.6 and y < WALK[0] - 1:
                col = gravel[hsh(x, y, 83) % 4] if hsh(x, y, 84) % 7 else gravel[4]
            if x > 380 and abs(x - (450 + 5 * math.sin(y / 30.0))) < 6 + noise(x, y, 7, 85) * 1.5 and 158 < y < 272:
                col = gravel[hsh(x, y, 86) % 4] if hsh(x, y, 87) % 7 else gravel[4]
            a[y, x, :3] = col
    # the shooting line: a white line along the front of the deck, all the way across to the rope
    for x in range(40, lx1 + 4):
        for y in (LINE_Y, LINE_Y + 1):
            if hsh(x, y, 88) % 7:
                a[y, x, :3] = rgb('#f4f4ec') if y == LINE_Y else rgb('#d8d8cc')
    # trodden bare round each archer's spot, and the dust carried out to the path
    for k in range(NLANE):
        cx = lane_x(k)
        for y in range(SPOT_Y - 6, SPOT_Y + 8):
            for x in range(cx - 10, cx + 11):
                if ((x - cx) / 10) ** 2 + ((y - SPOT_Y - 1) / 6) ** 2 + noise(x, y, 4, 89 + k) * 0.3 < 1 and hsh(x, y, 90) % 3:
                    a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (120, 96, 66), 0.35)
    grass = set(G) | {mc.DRY}                                           # leaves lying about in the fall, petals in the spring
    S.litter(mc, base, lambda x, y: base.get(x, y) in grass and not (LX0 <= x < lx1 and BALES[0] < y <= LINE_Y), seed=3)
    draw_road(mc)


def draw_road(mc):
    """The pavement along the bottom, its kerb, and the road the bus comes along: as at the cages."""
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = base.a
    pave = [rgb(c) for c in ('#b8b4aa', '#c6c2b8', '#d2cec4', '#a9a59b')]
    road_tar = [rgb(c) for c in ('#34353b', '#3c3d44', '#44454c', '#4c4d54', '#55565d')]
    for y in range(WALK[0], H):
        for x in range(W):
            if y <= WALK[1]:
                sx = (x + (7 if y > 295 else 0)) // 22
                col = pave[(hsh(sx, y // 6, 80) % 3)]
                if (x + (7 if y > 295 else 0)) % 22 == 0 or y == 295:
                    col = rgb('#8f8b82')
                elif hsh(x, y, 81) % 11 == 0:
                    col = shade(col, 0.05)
                elif hsh(x, y, 82) % 29 == 0:
                    col = tint(col, 0.1)
                if y == WALK[0]:
                    col = shade(col, 0.28)
                elif y == WALK[0] + 1:
                    col = shade(col, 0.1)
                elif y == WALK[1]:
                    col = shade(col, 0.08)
            elif y <= KERB[1]:
                kk = y - KERB[0]
                col = rgb(('#ece9e1', '#d6d3ca', '#9e9a91', '#7e7a72')[kk])
                if x % 48 == 0 and kk > 0:
                    col = shade(col, 0.2)
                elif hsh(x, y, 83) % 13 == 0:
                    col = shade(col, 0.06)
            elif y <= ROAD[0] + 2:
                col = rgb('#3a3936') if y == ROAD[0] else rgb('#a9a69e') if y == ROAD[0] + 1 else rgb('#8e8b84')
                if x % 30 == 0:
                    col = shade(col, 0.15)
            else:
                h = hsh(x, y, 84) % 100
                kk = 2 if h < 64 else 1 if h < 80 else 3 if h < 92 else 0 if h < 97 else 4
                lump = noise(x, y, 22, 85)
                if lump > 0.35 and kk > 0:
                    kk -= 1
                elif lump < -0.4 and kk < 4:
                    kk += 1
                col = road_tar[kk]
                for wy in (BUS_LANE - 9, BUS_LANE - 3):
                    if abs(y - wy) <= 1 and hsh(x // 2, y, 86) % 3:
                        col = shade(col, 0.1)
            a[y, x, :3] = col
    yel = rgb('#e8c43a')
    fx = EXIT['foot']['x']
    sx0, sx1 = fx - 38, fx + 132
    for x in range(max(0, sx0), sx1 + 1):                             # the stop's box painted in the road
        for y in (ROAD[0] + 3, ROAD[0] + 4):
            if hsh(x, y, 87) % 6:
                a[y, x, :3] = yel if y == ROAD[0] + 3 else shade(yel, 0.2)
    for x in (sx0, sx1):
        if x < 0:
            continue
        for y in range(ROAD[0] + 3, ROAD[0] + 14):
            if hsh(x, y, 88) % 5:
                a[y, x, :3] = yel
    t = mc.Cv(W, H)
    mc.sign(t, (max(0, sx0) + sx1) // 2 - 16, ROAD[0] + 8, 'BUS STOP', 1, yel)
    for y, x in zip(*np.nonzero(t.a[..., 3] > 0)):
        if hsh(x, y, 89) % 7:
            a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), yel, 0.85)
    for kk, (pcx, pcy, prx, pry) in enumerate(((350, 322, 26, 7), (470, 318, 14, 6))):     # patches, sealed with tar
        for y in range(pcy - pry - 2, min(H, pcy + pry + 3)):
            for x in range(pcx - prx - 3, pcx + prx + 4):
                dd = max(abs(x - pcx) / prx, abs(y - pcy) / pry) + noise(x, y, 4, 90 + kk) * 0.12
                if dd > 1.04 or y <= ROAD[0] + 2:
                    continue
                cur = tuple(int(v) for v in a[y, x, :3])
                a[y, x, :3] = mix(cur, (36, 37, 42), 0.75) if dd > 0.95 and hsh(x, y, 91) % 3 else shade(cur, 0.13)
    for kk in range(5):                                                # cracks
        x, y = 30 + hsh(kk, 1, 192) % 470, ROAD[0] + 8 + hsh(kk, 2, 192) % 18
        ang = (hsh(kk, 3, 192) % 628) / 100
        for i in range(14 + hsh(kk, 4, 192) % 20):
            ang += ((hsh(kk, i, 193) % 7) - 3) * 0.18
            x += math.cos(ang); y += math.sin(ang) * 0.5
            if ROAD[0] + 5 < y < H and 0 <= x < W:
                a[round(y), round(x), :3] = rgb('#24252a')
    for gx_ in (240, 452):                                             # drains in the gutter
        for y in range(ROAD[0], ROAD[0] + 5):
            for x in range(gx_, gx_ + 14):
                edge = x in (gx_, gx_ + 13) or y in (ROAD[0], ROAD[0] + 4)
                a[y, x, :3] = rgb('#2a2b30') if edge else rgb('#56585e') if (x - gx_) % 2 else rgb('#16171b')
    for y in range(WALK[1] - 4, WALK[1] + 1):                          # the studded slabs where the bus's door opens
        for x in range(fx - 12, fx + 13):
            a[y, x, :3] = rgb('#c8a870') if (x + y) % 2 else rgb('#b0925c')
            if x in (fx - 12, fx + 12):
                a[y, x, :3] = rgb('#8f8b82')
    for x in range(W):                                                 # a timber edging where the grass meets the pavement
        a[288, x, :3] = rgb('#8a6440') if x % 9 else rgb('#5f4026')
        a[289, x, :3] = rgb('#5f4026')


def draw_range(mc, L, put, at, shadow, stand):
    """The backstop of bales, the bosses at their three distances, the distance stakes, the lane signs, quivers and bow
    stands at the line, the wind flags, the rope along the novelty strip and its three targets."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    T = L['things']

    # ── the backstop: bales stacked three high across the lanes, staggered like brick, the top row ragged ──
    def bales(c):
        for row, fy in enumerate(BALES[::-1]):                         # the top row first: the lower rows over them
            off = 0 if row % 2 else 9
            for x in range(LX0 - 14 + off, LX0 + NLANE * LW + 16, 18):
                if row == 0 and hsh(x, 3, 300) % 5 == 0:
                    continue                                           # gaps in the top row
                art.bale(c, x, fy, 17, seed=row * 7 + x % 5, top=True)
    put(bales)
    for x in range(LX0 - 20, LX0 + NLANE * LW + 22):                   # the bales' shadow on the grass
        for y in (BALES[0] + 1, BALES[0] + 2):
            if 0 <= x < W and ((x + y) % 2 == 0 or y == BALES[0] + 1):
                base.px(x, y, shade(base.get(x, y), 0.25))
    for k, (x, y) in enumerate(((112, 76), (300, 77), (376, 76))):
        put(at(art.straw_pile(), x, y))                               # straw pulled loose at their feet

    # ── the bosses: one at each distance in every lane, staggered so the near ones do not hide the far ──
    bosses = []
    for k in range(NLANE):
        cx = lane_x(k)
        row = []
        for j, (fy, dx) in enumerate(ROWS):
            b = art.boss()
            x = cx + dx
            shadow(x + 3, fy + 1, 13, 2.6, 0.38, seed=310 + k * 3 + j)
            put(at(b, x, fy))
            fx, fyy = x - b.w // 2 + art.BOSS_FACE[0], fy - b.h + 1 + art.BOSS_FACE[1]
            row.append([fx, fyy])
        bosses.append(row)
    T['bosses'] = bosses                                                # [lane][far, middle, near] = the face's middle
    T['faceR'] = art.FACE_R

    # ── the distance stakes along the left edge of each lane, and the lane signs at the line ──
    for k in range(NLANE):
        x0 = LX0 + LW * k
        for j, (fy, dx) in enumerate(ROWS):
            st = art.dist_stake(DIST[j])
            put(at(st, x0 + 9, fy + 4))
        put(at(art.lane_sign(k + 1, LANE_COLOURS[k]), x0 + 8, LINE_Y + 2))

    # ── the wind flags: tall poles at the far end, and one by the tent ──
    T['flags'] = []
    for k, (x, y) in enumerate(FLAGS):
        fp = art.flagpole(50 if k < 3 else 58)
        shadow(x + 2, y + 1, 3, 1.2, 0.35, seed=330 + k)
        put(at(fp, x, y), over=y)
        T['flags'].append([x - fp.w // 2 + fp.top[0], y - fp.h + 1 + fp.top[1]])
    if not mc.SEASON or mc.SEASON == 'summer':
        EXTRA['flag'] = art.flag_sheet().a
    T['flagCell'] = [art.FLAG_CELL[0], art.FLAG_CELL[1], art.FLAG_N, art.FLAG_F]

    # ── the novelty strip, down the left past the rope: the plates, the deer, the scarecrow ──
    rk, hangs = art.plates_rack()
    px, py = PLATES
    shadow(px + 3, py + 1, 32, 2.4, 0.35, seed=340)
    for k, (hx, hy) in enumerate(hangs):                               # a dark patch of shot-up ground under the plates
        for y in range(py - 4, py + 2):
            for x in range(px - rk.w // 2 + hx - 4, px - rk.w // 2 + hx + 5):
                if hsh(x, y, 341) % 3 == 0:
                    base.px(x, y, mix(base.get(x, y), (90, 70, 46), 0.4))
    put(at(rk, px, py))
    ox, oy = px - rk.w // 2, py - rk.h + 1
    # the plates themselves, drawn in the picture at rest (the page lays plate.png over them, and the ground behind them
    # from platesbg.png while one swings)
    bg_box = [ox + hangs[0][0] - 7, oy + hangs[0][1] - 1, hangs[-1][0] - hangs[0][0] + 15, art.PLATE_CELL[1] + 3]
    EXTRA['platesbg'] = base.a[bg_box[1]:bg_box[1] + bg_box[3], bg_box[0]:bg_box[0] + bg_box[2]].copy()
    sheet = art.plate_sheet()
    one = Cv(*art.PLATE_CELL)
    one.paste(sheet, 0, 0)
    for (hx, hy) in hangs:
        put(lambda c, hx=hx, hy=hy: c.paste(one, ox + hx - art.PLATE_CELL[0] // 2, oy + hy), edge=False)
    if not mc.SEASON or mc.SEASON == 'summer':
        EXTRA['plate'] = sheet.a
    T['plates'] = dict(hangs=[[ox + hx, oy + hy] for hx, hy in hangs], cell=list(art.PLATE_CELL), bg=bg_box)

    dr, vit = art.deer()
    dx_, dy_ = DEER
    shadow(dx_ + 3, dy_ + 1, 18, 2.6, 0.38, seed=350)
    put(at(dr, dx_, dy_))
    T['deer'] = dict(box=[dx_ - dr.w // 2, dy_ - dr.h + 1, dr.w, dr.h], vital=[dx_ - dr.w // 2 + vit[0], dy_ - dr.h + 1 + vit[1]])

    sc, ap = art.scarecrow()
    cx_, cy_ = CROW
    shadow(cx_ + 3, cy_ + 1, 9, 2.2, 0.38, seed=360)
    put(at(sc, cx_, cy_))
    sx0, sy0 = cx_ - sc.w // 2, cy_ - sc.h + 1
    apx, apy = sx0 + ap[0], sy0 + ap[1]                                # where the apple's foot is
    abox = [apx - art.APPLE[0] // 2 - 1, apy - art.APPLE[1], art.APPLE[0] + 2, art.APPLE[1] + 2]
    EXTRA['applebg'] = base.a[abox[1]:abox[1] + abox[3], abox[0]:abox[0] + abox[2]].copy()
    apl = art.apple()
    put(at(apl, apx, apy + 1))
    if not mc.SEASON or mc.SEASON == 'summer':
        EXTRA['apple'] = apl.a
    T['crow'] = dict(box=[sx0, sy0, sc.w, sc.h], apple=[apx, apy], bg=abox, cell=list(art.APPLE))

    # ── the rope across the novelty strip at the line: posts and a sagging rope with red and white flags ──
    def rope(c):
        posts = (40, 70, 100, LX0 - 4)
        post = Mat('#e8e4d8', hi='#ffffff', lo='#9a968a')
        for x in posts:
            c.part(mc.rows(x - 1, LINE_Y - 14, x + 1, LINE_Y + 1), post, hi='l', lo='r')
            c.rect(x - 1, LINE_Y - 9, x + 1, LINE_Y - 8, rgb('#d8282e'))
        for a_, b_ in zip(posts, posts[1:]):
            for x in range(a_ + 1, b_):
                t = (x - a_) / (b_ - a_)
                y = LINE_Y - 12 + round(3 * 4 * t * (1 - t))
                c.px(x, y, rgb('#e8d8a8'))
                if (x - a_) % 6 == 3:
                    c.px(x, y + 1, rgb('#d8282e') if (x // 6) % 2 else rgb('#f4f4ee')); c.px(x, y + 2, rgb('#d8282e') if (x // 6) % 2 else rgb('#f4f4ee'))
    put(rope, over=LINE_Y + 1)

    # ── at the line: each lane's ground quiver and bow stand; range lamps between the lanes, lighting the targets ──
    for k in range(NLANE):
        cx = lane_x(k)
        q = art.ground_quiver(LANE_COLOURS[k])
        stand(q, cx - 15, SPOT_Y - 2, block=False, k=0.25)
        mc.block(cx - 18, SPOT_Y - 26, cx - 12, SPOT_Y - 2)             # (all of it, up to a person's height: the archer comes up from behind)
        bs = art.bow_stand(('#24242a', '#7a4a2a', '#2a4a9a', '#24242a')[k])
        stand(bs, cx + 21, SPOT_Y - 1, block=False, k=0.3)
        mc.block(cx + 12, SPOT_Y - 24, cx + 30, SPOT_Y - 1)
    T['lamps'] = []
    for k in range(NLANE + 1):
        x = LX0 + LW * k
        lp, lens = art.range_lamp()
        stand(lp, x, LINE_Y + 8, k=0.3)
        T['lamps'].append([x - lp.w // 2 + lens[0], LINE_Y + 8 - lp.h + 1 + lens[1]])
    for k in range(NLANE):                                              # the lamps' throw down each lane, on the bosses
        for j, (fy, dx) in enumerate(ROWS):
            mc.light(lane_x(k) + dx, fy - 16, 22, 20, '#fff4d8', 0.16 - 0.03 * j)
    for (x, y) in ((PLATES[0], PLATES[1] - 14), (DEER[0], DEER[1] - 12), (CROW[0], CROW[1] - 26)):
        mc.light(x, y, 26, 18, '#fff4d8', 0.14)
    for k in range(NLANE):
        mc.light(lane_x(k), SPOT_Y - 12, 30, 22, '#fff0d0', 0.12)


def draw_round(mc, L, put, at, shadow, stand):
    """Round the range: the scorer's tent with its bench and table, the chalkboard, the bow rack, the barrel of arrows,
    the cooler, the benches behind the line, the lanterns, the rules board, the bus stop; the seats, the archers' spots
    and the places to stand."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    T = L['things']

    # ══════════ the archers' spots: one a lane, on the deck behind the line, facing up the range ══════════
    T['lanes'] = []
    for k in range(NLANE):
        cx = lane_x(k)
        n = len(L['seats'])
        L['seats'].append(dict(x=cx, y=SPOT_Y, ax=cx, ay=SPOT_Y, pose='stand', flip=False, face='up', only=True, hit=[cx - 9, SPOT_Y - 42, 18, 44]))
        T['lanes'].append(dict(spot=n, x=cx, y=SPOT_Y, hit=[LX0 + LW * k + 3, BALES[0] + 2, LW - 6, LINE_Y - BALES[0] - 2], colour=LANE_COLOURS[k],
                               back=[cx, SPOT_Y + 16]))

    # ══════════ the scorer's tent: a striped canopy on four legs; under it a bench and a table of scorecards ══════════
    tx, tf = TENT
    x0, x1 = tx - TENT_W // 2, tx + TENT_W // 2
    roof_top, val = tf - 74, tf - 50                                    # the roof's ridge as seen, and the valance's foot
    back_f = tf - 22                                                    # the back legs' feet
    for y in range(back_f - 4, tf + 3):                                 # its shade on the grass under it
        for x in range(x0 + 2, x1 - 1):
            k = 0.3 if y < tf - 2 else 0.18
            if (x + y) % 2 == 0 or y < tf - 1:
                base.px(x, y, mix(base.get(x, y), (14, 26, 30), k))
    leg = Mat('#c8ccd4', hi='#f0f2f6', lo='#7a7e88')

    def back_legs(c):
        for x in (x0 + 6, x1 - 7):
            c.part(mc.rows(x, val - 6, x + 1, back_f), leg, hi='l', lo='r')
    put(back_legs)
    tb = art.table()
    stand(tb, x0 + 22, tf - 8, over=tf - 8)
    lan = camp.lantern()
    put(at(lan, x0 + 30, tf - 16), over=tf - 8)
    bn = art.tent_bench(44)
    shadow(tx + 16, back_f + 8, 22, 2, 0.3, seed=400)
    put(at(bn, tx + 16, back_f + 8))
    mc.block(tx - 6, back_f + 1, tx + 37, back_f + 8)
    T['tent'] = []
    for dx in (5, 27):
        T['tent'].append(len(L['seats']))
        sx = tx - 6 + dx
        L['seats'].append(dict(x=sx, y=back_f + 6, ax=sx, ay=tf + 6, pose='front', flip=False, hit=[sx - 10, back_f - 26, 20, 32]))

    def canopy(c):
        stripe = (Mat('#2e7a4a', hi='#4a9a64', lo='#1a4a2c'), Mat('#f2efe6', hi='#ffffff', lo='#b8b4a8'))
        for y in range(roof_top, val - 5):                              # the roof: its four panels seen from above and in front
            t = (y - roof_top) / (val - 5 - roof_top)
            half = 14 + (TENT_W // 2 - 13) * t
            for x in range(round(tx - half), round(tx + half) + 1):
                u = (x - tx) / max(1, half)
                sector = int((u + 1) * 3.5)                             # stripes fanning from the ridge
                m = stripe[sector % 2]
                col = m.base
                if t < 0.12:
                    col = m.hi
                elif u > 0.55:
                    col = m.lo if t > 0.3 else m.base
                elif u < -0.6:
                    col = m.hi
                if (y - roof_top) % 9 == 0 and hsh(x, y, 401) % 3:
                    col = shade(col, 0.08)                                # the fabric's seams
                c.px(x, y, col)
        c.part(mc.rows(tx - 15, roof_top - 3, tx + 15, roof_top), Mat('#2e7a4a', hi='#4a9a64', lo='#1a4a2c'), hi='t', lo='b')   # the ridge cap
        for x in range(x0, x1 + 1):                                      # the valance, scalloped, in the stripes
            sector = ((x - x0) // 6) % 2
            m = stripe[sector]
            depth = 5 + (1 if (x - x0) % 6 in (2, 3) else 0)
            for y in range(val - 5, val - 5 + depth):
                c.px(x, y, m.hi if y == val - 5 else m.lo if y == val - 6 + depth else m.base)
        for x in (x0, x1 - 1):                                           # the front legs, down to their feet
            c.part(mc.rows(x, val - 6, x + 1, tf), leg, hi='l', lo='r')
            c.rect(x - 1, tf, x + 2, tf, leg.lo)
        for (lx, ly) in ((x0 + 3, val + 1), (x1 - 4, val + 1)):          # a lantern hung under each front corner
            c.rect(lx, val - 1, lx, ly, rgb('#2a2a30'))
            c.paste(camp.lantern(), lx - 4, ly)
    shadow(tx + 6, tf + 2, TENT_W * 0.5, 2.5, 0.3, seed=402)
    put(canopy, over=tf)
    mc.block(x0, back_f - 4, x1, back_f + 1)
    mc.block(x0 - 1, tf - 30, x0 + 2, tf)                               # (the front legs, up to a person's height)
    mc.block(x1 - 2, tf - 30, x1 + 1, tf)
    mc.block(x0 + 4, tf - 16, x0 + 40, tf - 8)                          # the table
    T['lamps'] += [[x0 + 3, val + 7], [x1 - 4, val + 7], [x0 + 30, tf - 25]]
    mc.light(tx, tf - 14, 48, 26, '#ffe2a0', 0.24)
    mc.light(x0 + 30, tf - 22, 18, 12, '#ffe8b0', 0.2)

    # ══════════ the chalkboard of records, right of the tent ══════════
    cb, area = art.chalkboard()
    bx_, bf_ = BOARD
    shadow(bx_ + 3, bf_ + 1, 22, 2.4, 0.35, seed=410)
    put(at(cb, bx_, bf_), over=bf_)
    b0x, b0y = bx_ - cb.w // 2, bf_ - cb.h + 1
    mc.block(b0x + 2, bf_ - 30, b0x + cb.w - 3, bf_)                    # (all of it: nobody stands hidden behind the board)
    T['board'] = dict(area=[b0x + area[0], b0y + area[1], area[2], area[3]], box=[b0x, b0y, cb.w, cb.h - 12], z=bf_ + 1)
    mc.light(bx_, bf_ - 30, 30, 22, '#fff0d0', 0.16)

    # ══════════ the bow rack, the barrel of arrows, the cooler, a wheelbarrow of straw ══════════
    rk = art.bow_rack()
    stand(rk, 408, 214)
    T['rack'] = [408 - rk.w // 2, 214 - rk.h + 1, rk.w, rk.h]
    br = art.barrel()
    stand(br, 478, 214)
    T['barrel'] = [478 - br.w // 2, 214 - br.h + 1, br.w, br.h]
    cl = camp.cooler('#2f62d8')
    stand(cl, 507, 218)
    L['spots'] = [['cooler', 507 - 14, 218 - 20, 28, 21]]
    wb = art.wheelbarrow()
    stand(wb, 396, 84, block=False, k=0.3)                              # (down by the backstop, with fresh straw for it)
    bin1 = mc.bin_('#2f6a44', True)
    stand(bin1, 512, 284, k=0.3)

    # ══════════ the rules board by the line, the benches behind it facing up the range ══════════
    rb = art.sign_rules()
    stand(rb, 104, 262, k=0.25)
    T['benches'] = []
    for bx in (186, 300):
        seat, back = art.back_bench(54)
        by = 276
        put(lambda c, s=seat, bx=bx, by=by: c.paste(s, bx, by - 10), shadow=True)
        put(lambda c, b=back, bx=bx, by=by: c.paste(b, bx, by - 2), over=by + 14)
        mc.block(bx, by - 10, bx + 53, by + 14)
        for kk in range(2):
            sx = bx + 14 + 26 * kk
            T['benches'].append(len(L['seats']))
            L['seats'].append(dict(x=sx, y=by + 2, ax=sx, ay=by - 20, pose='back', flip=False, hit=[sx - 13, by - 30, 26, 44]))

    # ══════════ lanterns on shepherd's hooks along the path, warm at night ══════════
    for k, (x, y) in enumerate(((150, 282), (262, 282), (376, 266), (470, 250))):
        hk, glass = camp.shepherd_hook()
        shadow(x + 2, y + 1, 3, 1.2, 0.3, seed=420 + k)
        put(at(hk, x, y), over=y)
        mc.block(x - 7, y - 30, x + 5, y)                                # (the post and the lantern, up to a person's height)
        lx, ly = x - hk.w // 2 + glass[0], y - hk.h + 1 + glass[1]
        T['lamps'].append([lx, ly])
        mc.light(lx, ly + 6, 34, 22, '#ffd890', 0.24)

    # ══════════ the bus stop on the pavement ══════════
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=440)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 30, STOP[0] + 2, STOP[1])          # (the pole and just behind it: nobody is put standing in it)
    bus.route(L)
    mc.light(STOP[0] + 30, 292, 60, 16, '#fff0d0', 0.1)

    # ══════════ where people stand about ══════════
    L['stands'] += [dict(x=172, y=254, face='up'), dict(x=284, y=254, face='up'), dict(x=350, y=250, face='up'), dict(x=430, y=236, face='up'),
                    dict(x=496, y=240, face='left'), dict(x=420, y=176, face='up'), dict(x=466, y=176, face='right'), dict(x=66, y=242, face='up'),
                    dict(x=226, y=294, face='up'), dict(x=420, y=292, face='up')]

    # ══════════ the pictures the page needs ══════════
    EXTRA['bow'] = art.bow_sheet().a
    T['sheets'] = dict(bow=[art.BOW_CELL[0], art.BOW_CELL[1], art.BOW_FOOT[0], art.BOW_FOOT[1], art.BOW_N])


def walk_blocks(mc, L):
    """Where feet may go: behind the shooting line, all the way across (the deck, the grass and the path, the pavement),
    and the grass round the tent on the right. Nobody walks down the range, among the targets, into the woods or out
    into the road. Exact to the cell (scripts/make-basement.py open_grid pads a block by 9 dots across, 1 above and 4
    below, which these allow for)."""
    W, H, CELL = mc.W, mc.H, mc.CELL
    regions = [(4, LINE_Y + 10, 524, 333), (394, 150, 520, LINE_Y + 12)]
    cols, nrows = W // CELL, math.ceil(H / CELL)
    for r in range(nrows):
        c = 0
        while c < cols:
            x, y = c * CELL + CELL // 2, min(H - 1, r * CELL + CELL // 2)
            if any(rx0 <= x <= rx1 and ry0 <= y <= ry1 for rx0, ry0, rx1, ry1 in regions):
                c += 1
                continue
            c0 = c
            while c < cols:
                x, y = c * CELL + CELL // 2, min(H - 1, r * CELL + CELL // 2)
                if any(rx0 <= x <= rx1 and ry0 <= y <= ry1 for rx0, ry0, rx1, ry1 in regions):
                    break
                c += 1
            mc.block(c0 * CELL + 7, r * CELL - 1, (c - 1) * CELL - 1, r * CELL + 4)
