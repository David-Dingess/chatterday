"""The drive-in movie: out on the bus. A drive-in theatre seen from above like every scene: the great white screen on its
lattice frame across the top (the page shows the picture on it: client/src/basement/drivein.tsx), a strip of worn grass
under it with a little playground either side (swings, a slide, a roundabout, a spring horse), a board fence and trees
behind; then the gravel lot, its rows of cars on their ramps facing the screen, a speaker post between them: a woodie
estate backed in with its tailgate down and a quilt in the back, a convertible with its top down, a pickup backed in with
lawn chairs in its bed, a hatchback, a fifties saloon with fins, a camper van with a blanket on its roof; in the second
row a muscle car and a little hatch, lawn chairs between. At the back, the snack bar under its neon sign, with the popcorn
machine heaped in its window and the drinks fridge (the drinks), the projection booth at its end (the page draws its
beam over the lot to the screen, dust drifting in it). At the gate, by the bus stop: the marquee with its changeable
letters and the ticket kiosk with its barrier arm.

Sit on a hood, a tailgate, in a pickup's bed, in the convertible, up on the van, in a lawn chair or on a swing. The page
(drivein.tsx) and the server (server/basement/drivein.ts) do the rest: the programme of reels (or somebody's screen share,
up on the screen), the horn and the headlamps, popcorn at the screen. It is always best after dark: by day
the screen is blank and washed out. SHELL = False: no basement, its own ground. No seasons: a summer night."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'The drive-in'
BLURB = 'Car hoods, the big screen, your screen share on it'
ORDER = 1170
SHELL = False
VIGNETTE = 0.12
GROUND = (4, 28, 524, 302)                       # where feet may go: down to the gutter, not out into the road
EXTRA = {}


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


bus = _load('bus_art')
camp = _load('camp_art')
gk = _load('gokart_art')
art = _load('drivein_art')

# the bottom of the picture, as at the go-kart track: the pavement riders wait on, its kerb, the road the bus runs along
WALK = (290, 300)
KERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333
STOP = (46, 295)                                 # the foot of the bus stop's pole
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (62, 297): the bus stands over x 34..184

FACE = (184, 5, 160, 90)                         # the screen's face: x, y, w, h, 16:9 like a 1080p share (the page draws the picture there)
LAT = (146, 382)                                 # the lattice frame's width, behind it
LEG_FOOT = 106                                   # where the screen's legs stand
ROW_A = 186                                      # the first row's cars stand with their tyres on this line
ROW_B = 266                                      # and the second's
RAMPS = ((112, 128, 187), (203, 214, 267))      # each row's ramp: where its face toward the screen starts, its crest, its foot
SNACK = (336, 282)                               # the snack bar's (and booth's) left edge and foot
LANE = (188, 202)
FENCE = (16, 38)                                 # the board fence across the back (rows)                                # the gravel lane between the rows
ENTRY = (176, 206)                               # the way in from the road, past the kiosk


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    camp.setup(mc)
    gk.setup(mc)
    art.setup(mc)
    T = L['things']
    T['lamps'] = []
    T['windows'] = []

    def put(draw_, over=None, shadow=False, edge=True):
        """mc.put / mc.put_over for a scene with no walls (outlined on a canvas one dot bigger all round)."""
        t = Cv(W, H)
        draw_(t)
        a = np.pad(t.a, ((1, 1), (1, 1), (0, 0)))
        a = (mc.outline(a) if edge else a)[1:-1, 1:-1]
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

    def at_tl(cv, x, y):
        return lambda c: c.paste(cv, x, y)

    def shadow(cx, cy, rx, ry, k=0.32, seed=1):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + noise(x, y, 9, seed) * 0.25
                if d <= 1 and (d < 0.74 or (x + y) % 2 == 0) and 0 <= x < W and 0 <= y < H and base.get(x, y):
                    base.px(x, y, mix(base.get(x, y), (14, 22, 26), k))

    def stand(cv, x, y, over=None, sh=True, block=True, k=0.3):
        """Something standing on the ground with the middle of its foot at (x, y): a shadow, and in the way."""
        if sh:
            shadow(x + 2, y + 1, cv.w * 0.45, 2.2, k, seed=x + y)
        put(at(cv, x, y), over=y if over is None else over)
        if block:
            mc.block(x - cv.w // 2 + 1, y - 3, x + cv.w // 2 - 1, y)

    ctx = dict(put=put, at=at, at_tl=at_tl, shadow=shadow, stand=stand)
    draw_ground(mc, L)
    draw_road(mc, L, ctx)
    draw_back(mc, L, ctx)
    draw_screen(mc, L, ctx)
    draw_playground(mc, L, ctx)
    draw_cars(mc, L, ctx)
    draw_snack(mc, L, ctx)
    draw_gate(mc, L, ctx)
    walk_blocks(mc, L)
    T['busLane'] = BUS_LANE
    T['status'] = 'At the drive-in'
    T['bg'] = 'var(--drivein-bg, #2a3226)'
    T['screen'] = list(FACE)


# ══════════ the ground: grass at the top and the verges, the gravel lot with its ramps ══════════

def lot_shade(y):
    """How the ground is lit across the rows' ramps, from the screen down: each ramp's face toward the screen catches
    the light from the top left, its crest brightest, its long back slope falling into shade toward the lane."""
    k = 0.0
    for top, crest, foot in RAMPS:
        if top <= y < crest:
            k += 0.06 + 0.1 * (y - top) / (crest - top)
        elif crest <= y <= foot:
            u = (y - crest) / (foot - crest)
            k += 0.12 - 0.3 * u ** 0.8
    return k


def draw_ground(mc, L):
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    G = mc.GREENS
    tile = mc.grass_tile()
    a = base.a
    a[..., 3] = 255
    dry = rgb('#9ab05a')
    bare = rgb('#a08a64')
    for y in range(H):
        for x in range(W):
            i = tile[y % 32][x % 32]
            if noise(x, y, 40, 3) > 0.42 and i == 2 and (x * 3 + y) % 4 < 2:
                i = 1
            col = G[i]
            tr = noise(x, y, 18, 7) * 0.5 + 0.4
            if tr > 0.5 and hsh(x, y, 8) % 3:
                col = mix(col, dry, min(0.55, (tr - 0.5) * 1.3))                     # worn, summer-dry
            a[y, x, :3] = col
    # worn paths in the grass strip: under the swings, round the roundabout, across from car to car
    for y in range(80, 124):
        for x in range(W):
            d = max(1 - math.hypot((x - 56) / 46, (y - 96) / 9), 1 - math.hypot((x - 442) / 30, (y - 100) / 9),
                    1 - abs(y - 114) / 6 if 140 < x < 390 else 0) + noise(x, y, 6, 30) * 0.3
            if d > 0.35 and hsh(x, y, 31) % 4:
                a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), bare, min(0.8, (d - 0.35) * 2))
    # the gravel lot
    gravel = [rgb(c) for c in ('#7c7468', '#8a8274', '#989082', '#a69e8e', '#b4ac9a')]

    def lot(x, y):
        if y < 112 - (2 if noise(x, y, 5, 40) > 0 else 0):
            return False
        if y > 289:
            return False
        if x < 106 and y > 246:
            return False                                                         # the verge under the marquee
        return True
    for y in range(104, 292):
        for x in range(W):
            if not lot(x, y):
                continue
            h = hsh(x, y, 41) % 100
            k = 2 if h < 42 else 1 if h < 62 else 3 if h < 82 else 0 if h < 92 else 4
            lump = noise(x, y, 7, 42)
            if lump > 0.45 and k > 0:
                k -= 1
            elif lump < -0.45 and k < 4:
                k += 1
            col = gravel[k]
            s = lot_shade(y) + noise(x, y, 30, 43) * 0.05
            col = tint(col, s) if s > 0 else shade(col, -s)
            if y < 116 and not lot(x, y - 3):
                col = mix(col, rgb('#6a8a44'), 0.3)                                     # grass creeping in at the edge
            a[y, x, :3] = col
    # pebbles: a lit top-left and a shaded foot
    for k in range(900):
        x, y = hsh(k, 1, 44) % (W - 2), 106 + hsh(k, 2, 44) % 184
        if not lot(x, y) or not lot(x + 1, y + 1):
            continue
        cur = tuple(int(v) for v in a[y, x, :3])
        a[y, x, :3] = tint(cur, 0.3)
        a[y, x + 1, :3] = tint(cur, 0.1)
        a[y + 1, x + 1, :3] = shade(cur, 0.3)
    # tyre tracks: two ruts from the lane up into each row's spaces, and along the lane
    def rut(x0, y0, x1, y1, seed):
        n = int(max(abs(x1 - x0), abs(y1 - y0)))
        for i in range(n):
            u = i / n
            x = round(x0 + (x1 - x0) * u + math.sin(u * 3 + seed) * 2)
            y = round(y0 + (y1 - y0) * u)
            for dx in (0, 1):
                if 0 <= x + dx < W and lot(x + dx, y) and hsh(x, y, seed) % 5:
                    a[y, x + dx, :3] = shade(tuple(int(v) for v in a[y, x + dx, :3]), 0.12)
    for k, cx in enumerate((50, 130, 210, 316, 398, 478)):
        for dx in (-14, 14):
            rut(cx + dx, 188, cx + dx * 0.9, 150, 50 + k)
    for k, cx in enumerate((140, 270, 316)):
        for dx in (-14, 14):
            rut(cx + dx, 268, cx + dx * 0.9, 230, 60 + k)
    for ry in (192, 198):
        rut(ENTRY[0] + 10, ry, W - 4, ry + 1, 70 + ry)
    for rx in (ENTRY[0] + 10, ENTRY[1] - 10):
        rut(rx, 289, rx + 4, 198, 80 + rx)
    # oil stains and puddle marks in the lane and the empty places
    for kk, (ox, oy, rx, ry) in enumerate(((262, 196, 9, 3), (360, 194, 6, 2.5), (170, 276, 7, 2.5), (252, 230, 6, 2), (88, 160, 5, 2))):
        for y in range(int(oy - ry) - 1, int(oy + ry) + 2):
            for x in range(int(ox - rx) - 1, int(ox + rx) + 2):
                dd = ((x - ox) / rx) ** 2 + ((y - oy) / ry) ** 2 + noise(x, y, 3, 90 + kk) * 0.4
                if dd < 1:
                    a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (40, 36, 40), 0.42 * (1 - dd) + 0.12)
    # each ramp: a lip of light along its crest (the gravel there scuffed pale by tyres), a line of shade where the back
    # slope meets the lane, and where the face toward the screen rises from the level
    for top, crest, foot in RAMPS:
        for x in range(W):
            wob = round(noise(x, crest, 14, 46) * 1.5)
            for y, k in ((crest + wob - 1, 0.1), (crest + wob, 0.22), (crest + wob + 1, 0.12)):
                if lot(x, y) and hsh(x, y, 47) % 5:
                    a[y, x, :3] = tint(tuple(int(v) for v in a[y, x, :3]), k)
            for y, k in ((foot, 0.2), (foot + 1, 0.1), (top, 0.12)):
                if lot(x, y) and hsh(x, y, 48) % 4:
                    a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), k)
    # the lane between the rows: packed and darker, smoother, where the cars come and go
    for y in range(LANE[0], LANE[1] + 1):
        for x in range(W):
            if lot(x, y):
                e = min(y - LANE[0], LANE[1] - y)
                k = 0.24 if e > 2 else 0.1 + 0.045 * e
                a[y, x, :3] = shade(mix(tuple(int(v) for v in a[y, x, :3]), rgb('#8a8070'), 0.5), k)
    # the way in: packed dark tarmac from the road up to the lane, painted arrows on it
    for y in range(LANE[0] + 1, 290):
        for x in range(ENTRY[0] + 1, ENTRY[1]):
            e = min(x - ENTRY[0], ENTRY[1] - x)
            h = hsh(x, y, 49) % 100
            col = rgb('#4a4a4e') if h < 60 else rgb('#54545a') if h < 85 else rgb('#3e3e44')
            if e <= 1:
                col = rgb('#6a665e') if hsh(x, y, 50) % 3 else rgb('#8a8274')
            if y == LANE[0] + 1:
                col = rgb('#2e2e32')                                                # its clean far edge at the lane
            elif y == LANE[0] + 2:
                col = rgb('#6a6a70')
            a[y, x, :3] = col
    for y in (LANE[0] + 4, LANE[0] + 5):                                            # a painted stop line where it meets the lane
        for x in range(ENTRY[0] + 3, ENTRY[1] - 2):
            a[y, x, :3] = rgb('#e8e4d8') if hsh(x, y, 54) % 7 else rgb('#a8a49a')
    cx = (ENTRY[0] + ENTRY[1]) // 2
    for ay_ in (226, 256):
        for k in range(12):
            for dx in range(-1, 2):
                a[ay_ + k, cx + dx, :3] = rgb('#e8e4d8') if hsh(cx + dx, ay_ + k, 52) % 6 else rgb('#a8a49a')
        for k in range(5):
            for dx in (-k, k):
                a[ay_ + k, cx + dx, :3] = rgb('#e8e4d8')
    # weeds through the gravel along the edges and round the posts
    for k in range(70):
        x, y = hsh(k, 1, 53) % W, 108 + hsh(k, 2, 53) % 180
        if not lot(x, y) or not (y < 120 or x < 10 or x > W - 10 or hsh(k, 3, 53) % 3 == 0):
            continue
        g = mc.GREENS
        a[y, x, :3] = g[1]; a[y - 1, x, :3] = g[3]
        if hsh(k, 4, 53) % 2:
            a[y, x + 1, :3] = g[2]; a[y - 1, x + 2, :3] = g[4]
    # litter: popcorn, a paper cup, ticket stubs, a straw
    for k in range(60):
        x, y = 6 + hsh(k, 1, 95) % (W - 12), 112 + hsh(k, 2, 95) % 176
        if not lot(x, y):
            continue
        kind = hsh(k, 3, 95) % 6
        if kind < 3:
            a[y, x, :3] = rgb('#fff6d8'); a[y, x + 1, :3] = rgb('#f2d878')                  # popcorn
        elif kind == 3:
            a[y, x, :3] = rgb('#e8e4d8'); a[y, x + 1, :3] = rgb('#e8e4d8'); a[y + 1, x, :3] = rgb('#c8282c'); a[y + 1, x + 1, :3] = rgb('#a81a1e')   # a cup on its side
        elif kind == 4:
            a[y, x, :3] = rgb('#f2c8d0'); a[y, x + 1, :3] = rgb('#e8b0c0')                  # a ticket stub
        else:
            a[y, x, :3] = rgb('#d8282e'); a[y + 1, x + 1, :3] = rgb('#f4f1e6')              # a straw


# ══════════ the road, the kerb, the pavement and the way in ══════════

def draw_road(mc, L, ctx):
    rgb, mix, shade, tint, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = base.a
    pave = [rgb(c) for c in ('#b8b4aa', '#c6c2b8', '#d2cec4', '#a9a59b')]
    tar = [rgb(c) for c in ('#34353b', '#3c3d44', '#44454c', '#4c4d54', '#55565d')]
    for y in range(WALK[0], H):
        for x in range(W):
            entry = ENTRY[0] <= x <= ENTRY[1]
            if y <= WALK[1]:
                sx = (x + (7 if y > 295 else 0)) // 22
                col = pave[(hsh(sx, y // 6, 80) % 3)]
                if (x + (7 if y > 295 else 0)) % 22 == 0 or y == 295:
                    col = rgb('#8f8b82')
                elif hsh(x, y, 81) % 11 == 0:
                    col = shade(col, 0.05)
                elif hsh(x, y, 82) % 29 == 0:
                    col = tint(col, 0.1)
                if entry:
                    col = mix(col, rgb('#8a867e'), 0.35)                                  # the drive's dropped kerb, darker
                    if hsh(x, y, 83) % 7 == 0:
                        col = shade(col, 0.1)
                if y == WALK[0]:
                    col = shade(col, 0.28)
                elif y == WALK[0] + 1:
                    col = shade(col, 0.1)
                elif y == WALK[1]:
                    col = shade(col, 0.08)
            elif y <= KERB[1]:
                kk = y - KERB[0]
                col = rgb(('#ece9e1', '#d6d3ca', '#9e9a91', '#7e7a72')[kk])
                if entry:
                    col = rgb(('#bdb9b0', '#b0aca3', '#a3a097', '#8e8a82')[kk])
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
                col = tar[kk]
                for wy in (BUS_LANE - 9, BUS_LANE - 3):
                    if abs(y - wy) <= 1 and hsh(x // 2, y, 86) % 3:
                        col = shade(col, 0.1)
            a[y, x, :3] = col
    # the bus stop's box on the road, BUS STOP in it
    yel = rgb('#e8c43a')
    fx = EXIT['foot']['x']
    sx0, sx1 = max(1, fx - 38), fx + 132
    for x in range(sx0, sx1 + 1):
        for y in (ROAD[0] + 3, ROAD[0] + 4):
            if hsh(x, y, 87) % 6:
                a[y, x, :3] = yel if y == ROAD[0] + 3 else shade(yel, 0.2)
    for x in (sx0, sx1):
        for y in range(ROAD[0] + 3, ROAD[0] + 14):
            if hsh(x, y, 88) % 5:
                a[y, x, :3] = yel
    t = Cv(W, H)
    mc.sign(t, (sx0 + sx1) // 2 - 16, ROAD[0] + 8, 'BUS STOP', 1, yel)
    for y, x in zip(*np.nonzero(t.a[..., 3] > 0)):
        if hsh(x, y, 89) % 7:
            a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), yel, 0.85)
    # the road's centre line (far side), patches, cracks and drains
    for x in range(W):
        if x % 26 < 14:
            for y in (ROAD[0] + 22, ROAD[0] + 23):
                if hsh(x, y, 96) % 5:
                    a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), rgb('#e8e4d8'), 0.6)
    for kk, (pcx, pcy, prx, pry) in enumerate(((330, 318, 24, 6), (470, 322, 14, 5))):
        for y in range(pcy - pry - 2, min(H, pcy + pry + 3)):
            for x in range(pcx - prx - 3, pcx + prx + 4):
                dd = max(abs(x - pcx) / prx, abs(y - pcy) / pry) + noise(x, y, 4, 90 + kk) * 0.12
                if dd > 1.04 or y <= ROAD[0] + 2:
                    continue
                cur = tuple(int(v) for v in a[y, x, :3])
                a[y, x, :3] = mix(cur, (36, 37, 42), 0.75) if dd > 0.95 and hsh(x, y, 91) % 3 else shade(cur, 0.13)
    for kk in range(5):
        x, y = 20 + hsh(kk, 1, 92) % 490, ROAD[0] + 8 + hsh(kk, 2, 92) % 18
        ang = (hsh(kk, 3, 92) % 628) / 100
        for i in range(14 + hsh(kk, 4, 92) % 20):
            ang += ((hsh(kk, i, 93) % 7) - 3) * 0.18
            x += math.cos(ang); y += math.sin(ang) * 0.5
            if ROAD[0] + 5 < y < H and 0 <= x < W:
                a[round(y), round(x), :3] = rgb('#24252a')
    for gx_ in (300, 496):
        for y in range(ROAD[0], ROAD[0] + 5):
            for x in range(gx_, gx_ + 14):
                edge = x in (gx_, gx_ + 13) or y in (ROAD[0], ROAD[0] + 4)
                a[y, x, :3] = rgb('#2a2b30') if edge else rgb('#56585e') if (x - gx_) % 2 else rgb('#16171b')
    # the bus stop's tactile paving where riders wait
    for y in range(WALK[1] - 4, WALK[1] + 1):
        for x in range(fx - 12, fx + 13):
            a[y, x, :3] = rgb('#c8a870') if (x + y) % 2 else rgb('#b0925c')
            if x in (fx - 12, fx + 12):
                a[y, x, :3] = rgb('#8f8b82')
    # the lot's edge along the pavement: a low timber kerb rail on stubby posts, open at the way in
    for x in range(W):
        if ENTRY[0] - 2 <= x <= ENTRY[1] + 2:
            continue
        for y, col in ((286, '#a8845a'), (287, '#8a6a46'), (288, '#5a4430'), (289, None)):
            if col:
                a[y, x, :3] = rgb(col) if hsh(x, y, 97) % 9 else shade(rgb(col), 0.2)
            else:
                a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.25)
        if x % 36 == 4:
            for y in range(284, 289):
                a[y, x, :3] = rgb('#6a5038'); a[y, x + 1, :3] = rgb('#4a3626')
            a[284, x, :3] = rgb('#c8a070')


# ══════════ behind the screen: a board fence and trees ══════════

def draw_back(mc, L, ctx):
    rgb, mix, shade, tint, Mat, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.base
    W, hsh = mc.W, mc.hsh
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    # trees beyond the fence, their crowns cut by the top edge
    for k, (tx, ty, kind) in enumerate(((60, 96, 'maple'), (-10, 104, 'oak'), (126, 92, 'maple'), (410, 92, 'maple'), (530, 104, 'oak'),
                                        (470, 98, 'maple'), (166, 86, 'maple'), (370, 88, 'maple'), (268, 80, 'oak'))):
        tr, sh = mc.tree(kind, var=k + 2)
        clip = mc.Cv(tr.w, tr.h)
        top = ty - tr.h + 1
        for yy in range(tr.h):
            if top + yy < 30:
                for xx in range(tr.w):
                    cc = tr.get(xx, yy)
                    if cc:
                        clip.px(xx, yy, cc)
        put(at(clip, tx, ty))
    # the board fence: grey weathered boards, a rail along their middle, nails
    wood = [rgb(c) for c in ('#6e6458', '#7e7466', '#8e8474', '#9e9482')]
    for x in range(W):
        if LAT[0] - 2 <= x <= LAT[1] + 2:
            continue
        bx = x % 7
        for y in range(FENCE[0], FENCE[1]):
            k = 2 if bx in (1, 2, 3) else 3 if bx == 0 else 1
            if bx == 6:
                k = 0
            col = wood[k]
            if hsh(x // 7, y // 3, 98) % 11 == 0 and bx in (2, 3):
                col = shade(col, 0.1)
            if y < FENCE[0] + 2:
                col = tint(col, 0.15) if y == FENCE[0] else col                         # the boards' tops, lit
            if y >= FENCE[1] - 3:
                col = shade(col, 0.2)
            base.px(x, y, col)
        if x % 7 == 0:
            base.px(x, FENCE[0], wood[0]); base.px(x, FENCE[0] + 1, wood[1])           # the dogeared tops
        for ry in (FENCE[0] + 5, FENCE[1] - 7):
            base.px(x, ry, rgb('#5e554a')); base.px(x, ry + 1, rgb('#8a8070'))
        if x % 7 == 3:
            base.px(x, FENCE[0] + 6, rgb('#3a3632')); base.px(x, FENCE[1] - 6, rgb('#3a3632'))
    for x in range(W):
        if not (LAT[0] - 2 <= x <= LAT[1] + 2):
            for y in (FENCE[1], FENCE[1] + 1):
                base.px(x, y, shade(base.get(x, y), 0.25 if y == FENCE[1] else 0.12))


# ══════════ the screen on its lattice ══════════

def draw_screen(mc, L, ctx):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, hsh, noise = mc.W, mc.hsh, mc.noise
    put, shadow = ctx['put'], ctx['shadow']
    fx, fy, fw, fh = FACE
    lx0, lx1 = LAT
    ink = rgb('#2a2e36')

    def frame(c):
        steel = Mat('#d8d4c8', hi='#f4f1e6', lo='#8a867c')
        dark = Mat('#9a968a', hi='#c8c4b8', lo='#5a5850')
        # the lattice: posts and X braces, behind the face and below it down to the legs
        for px_ in range(lx0, lx1 + 1, 26):
            c.part(mc.rows(px_, 0, px_ + 2, LEG_FOOT - 4), dark, hi='l', lo='r')
        for bay in range(lx0, lx1 - 2, 26):
            for y0, y1 in ((0, 42), (42, 84), (84, LEG_FOOT - 4)):
                art.line(c, bay + 2, y0, bay + 25, y1, dark.base)
                art.line(c, bay + 25, y0, bay + 2, y1, dark.lo)
        for y in (0, 42, 84, LEG_FOOT - 5):
            c.part(mc.rows(lx0, y, lx1 + 2, y + 1), dark, hi='t', lo='b')
        # the legs and their concrete feet
        for px_ in (lx0 + 14, lx0 + 92, lx1 - 90, lx1 - 12):
            c.part(mc.rows(px_, 60, px_ + 3, LEG_FOOT - 1), steel, hi='l', lo='r')
            c.part(mc.rows(px_ - 3, LEG_FOOT - 3, px_ + 6, LEG_FOOT), Mat('#b8b4aa', hi='#d8d4ca', lo='#8a867c'), hi='t', lo='b')
        # the face: off-white panels in a black mask, weathered
        c.part(mc.rows(fx - 3, fy - 3, fx + fw + 2, fy + fh + 2), Mat('#2a2e36', hi='#4a4e56', lo='#14161a'), hi='tl', lo='rb')
        for y in range(fy, fy + fh):
            for x in range(fx, fx + fw):
                col = rgb('#e8e4d8')
                v = noise(x, y, 26, 120) * 0.04 + noise(x, y, 7, 121) * 0.015
                col = tint(col, v) if v > 0 else shade(col, -v)
                ex = min(x - fx, fx + fw - 1 - x, (y - fy) * 2, (fy + fh - 1 - y) * 2)
                if ex < 10:
                    col = shade(col, 0.03 * (10 - ex) / 10)
                if (x - fx) % 24 == 0:
                    col = shade(col, 0.07)                                              # the seams between its panels
                elif (x - fx) % 24 == 1:
                    col = tint(col, 0.05)
                # rust streaks from the bolts along the top
                if (x - fx) % 24 in (3, 21) and y - fy < 6 + hsh(x, 0, 122) % 14 and hsh(x, y, 123) % 3:
                    col = mix(col, rgb('#b08a6a'), 0.25 * (1 - (y - fy) / 22))
                if hsh(x, y, 124) % 211 == 0:
                    col = shade(col, 0.1)
                c.px(x, y, col)
        for x in range(fx, fx + fw, 24):
            c.px(x + 3, fy + 1, rgb('#8a7a6a')); c.px(x + 21, fy + 1, rgb('#8a7a6a'))     # the bolts
        # a patched panel, a little whiter
        for y in range(fy + 46, fy + 64):
            for x in range(fx + 112, fx + 130):
                c.px(x, y, tint(c.get(x, y), 0.04))
        # the catwalk under the face, its railing, the ladder up to it at the left
        c.part(mc.rows(fx - 6, fy + fh + 3, fx + fw + 5, fy + fh + 5), Mat('#6a6e76', hi='#a8acb4', lo='#3a3e46'), hi='t', lo='b')
        for x in range(fx - 6, fx + fw + 6, 2):
            c.px(x, fy + fh + 4, rgb('#4a4e56'))
        for x in range(fx - 6, fx + fw + 6, 12):
            c.rect(x, fy + fh + 6, x, fy + fh + 9, rgb('#3a3e46'))
        ladx = lx0 + 40
        for x in (ladx, ladx + 6):
            c.part(mc.rows(x, fy + fh + 5, x + 1, LEG_FOOT - 1), steel, hi='l', lo='r')
        for y in range(fy + fh + 8, LEG_FOOT - 1, 3):
            c.rect(ladx + 1, y, ladx + 6, y, dark.lo)
        # floodlights on the catwalk, aimed at the face (off: the page has the picture)
        for lx in (fx + 30, fx + fw - 34):
            c.part(mc.rows(lx, fy + fh + 1, lx + 5, fy + fh + 3), Mat('#3a3e46', hi='#6a6e78', lo='#1a1c22'), hi='t', lo='b')
            c.rect(lx + 1, fy + fh + 1, lx + 4, fy + fh + 1, rgb('#c8ccd2'))
        # a sign on the right leg
        c.part(mc.rows(lx1 - 36, 84, lx1 - 2, 98), Mat('#f4f1e6', hi='#ffffff', lo='#b8b0a0'), hi='tl', lo='rb')
        art.tiny(c, lx1 - 19 - art.tiny_w('TUNE IN') // 2, 86, 'TUNE IN', '#2a2e36')
        art.tiny(c, lx1 - 19 - art.tiny_w('FM 88.5') // 2, 92, 'FM 88.5', '#c8282c')
    # its shadow on the grass under it
    for y in range(LEG_FOOT - 6, LEG_FOOT + 6):
        for x in range(lx0 - 4, lx1 + 8):
            d = abs(y - LEG_FOOT) / 6
            if base.get(x, y) and hsh(x, y, 125) % 4 and d < 1:
                base.px(x, y, shade(base.get(x, y), 0.18 * (1 - d)))
    put(frame)
    mc.light(fx + fw // 2, fy + fh // 2, fw // 2 + 30, fh // 2 + 20, '#dfe8ff', 0.0)
    mc.block(lx0 - 2, 0, lx1 + 4, LEG_FOOT)
    L['things']['face'] = list(FACE)


# ══════════ the playground under the screen's wings ══════════

def draw_playground(mc, L, ctx):
    rgb, mix, shade, Mat = mc.rgb, mc.mix, mc.shade, mc.Mat
    put, at, shadow, stand = ctx['put'], ctx['at'], ctx['shadow'], ctx['stand']
    T = L['things']
    # the swings: a frame of green tube, two swings (sit on one and it swings)
    sw, seats = art.swing_set()
    sx0, foot = 14, 100
    for k in range(2):
        cx = sx0 + seats[k][0]
        shadow(cx + 2, foot - 2, 10, 2.5, 0.3, seed=200 + k)
    shadow(sx0 + sw.w // 2 + 2, foot + 1, sw.w * 0.5, 2.5, 0.25, seed=210)
    put(ctx['at_tl'](sw, sx0, foot - sw.h + 1), over=foot)
    mc.block(sx0, foot - 58, sx0 + sw.w - 1, foot - 14)
    mc.block(sx0, foot - 3, sx0 + 8, foot)
    mc.block(sx0 + sw.w - 9, foot - 3, sx0 + sw.w - 1, foot)
    T['swings'] = []
    T['swingHang'] = []                                                  # each swing: x, where its chains hang from, its strap at rest
    for k in range(2):
        x = sx0 + seats[k][0]
        T['swingHang'].append([x, foot - sw.h + 1 + 6, foot - sw.h + 1 + seats[k][1]])
        T['swings'].append(len(L['seats']))
        L['seats'].append(dict(x=x, y=foot - 4, ax=x, ay=foot + 8, pose='front', flip=False, hit=[x - 9, foot - 44, 18, 44]))
    # the slide
    sl = art.slide()
    stand(sl, 112, 104, k=0.28)
    mc.block(98, 50, 126, 104)
    # the roundabout and the spring horse, on the right
    mg = art.merry_go_round()
    shadow(432, 103, 20, 4, 0.3, seed=220)
    put(at(mg, 430, 104))
    mc.block(412, 88, 448, 104)
    sr = art.spring_rider()
    stand(sr, 510, 104, k=0.3)
    # a picnic table on the grass, for the snack bar's hot dogs
    T['picnic'] = []
    px_, py_ = 476, 86
    far, nearb = gk.picnic_table()
    x0 = px_ - gk.PICNIC_W // 2
    y0 = py_ - 33
    bench_part, top_part = mc.Cv(mc.W, mc.H), mc.Cv(mc.W, mc.H)
    for yy in range(far.h):
        for xx in range(far.w):
            col = far.get(xx, yy)
            if col:
                (bench_part if yy < 9 else top_part).px(x0 + xx, y0 + yy, col)
    put(lambda c: c.paste(bench_part, 0, 0))
    shadow(px_ + 3, py_ + 1, 28, 3, 0.3, seed=225)
    put(lambda c: c.paste(top_part, 0, 0), over=py_ - 8)
    put(lambda c: c.paste(nearb, x0, y0), over=py_ + 1)
    mc.block(x0 + 2, y0 + 10, x0 + gk.PICNIC_W - 3, py_ - 2)
    for dx in (-12, 12):
        T['picnic'].append(len(L['seats']))
        L['seats'].append(dict(x=px_ + dx, y=py_ - 12, ax=px_ + dx, ay=y0 - 6, pose='front', flip=False, hit=[px_ + dx - 10, y0 - 30, 20, 30]))
    for dx in (-12, 12):
        T['picnic'].append(len(L['seats']))
        L['seats'].append(dict(x=px_ + dx, y=py_ - 3, ax=px_ + dx, ay=py_ + 10, pose='back', flip=False, hit=[px_ + dx - 10, py_ - 30, 20, 34]))
    # a lamp by the swings, a bench for the grown-ups watching, a bin
    lp, eye = art.lamp_post(54)
    stand(lp, 104, 128 - 22, block=True)
    T['lamps'].append([104 - lp.w // 2 + eye[0], 106 - lp.h + 1 + eye[1]])
    mc.light(104, 112, 34, 16, '#fff0c8', 0.28)
    bn = mc.bin_('#2f6a44', True)
    stand(bn, 140, 110, k=0.3)
    sign = Cv_sign(mc, ['PLEASE', 'DIM YOUR', 'LIGHTS'])
    stand(sign, 403, 62, k=0.25)
    mc.block(396, 40, 410, 62)


def Cv_sign(mc, lines):
    """A little white sign on a post: red words."""
    w = max(art.tiny_w(s) for s in lines) + 6
    h = len(lines) * 6 + 4 + 14
    c = mc.Cv(w, h)
    c.part(mc.rows(0, 0, w - 1, len(lines) * 6 + 3), mc.Mat('#f4f1e6', hi='#ffffff', lo='#b8b0a0'), hi='tl', lo='rb')
    for k, s in enumerate(lines):
        art.tiny(c, w // 2 - art.tiny_w(s) // 2, 2 + k * 6, s, '#c8282c')
    c.part(mc.rows(w // 2 - 1, len(lines) * 6 + 4, w // 2, h - 1), mc.Mat('#6a6e76', hi='#a8acb4', lo='#3a3e46'), hi='l', lo='r')
    return c


# ══════════ the cars, the speaker posts, the lawn chairs ══════════

# (kind, colour(s), the middle of the car, which row)
CARS = [
    ('wagon', ('#2f5a44', '#a8743e'), 50, 'A', 'The woodie'),
    ('convertible', ('#c8282c', '#e8d8b0'), 130, 'A', 'The convertible'),
    ('pickup', ('#7ab0c8',), 210, 'A', 'The pickup'),
    ('hatch', ('#f2c230',), 316, 'A', 'The hatchback'),
    ('fins', ('#f0a0b8', '#f4ecd8'), 398, 'A', 'The fifties saloon'),
    ('van', ('#2aa8a0', '#f2ecd8'), 478, 'A', 'The camper van'),
    ('saloon', ('#3a8ab0', '#f4ecd8'), 140, 'B', 'The two-tone saloon'),
    ('muscle', ('#22242a', '#f08a2a'), 270, 'B', 'The muscle car'),
    ('compact', ('#8ad8b8',), 316, 'B', 'The little hatch'),
]


def make_car(kind, cols):
    if kind == 'wagon':
        return art.wagon(cols[0], cols[1])
    if kind == 'convertible':
        return art.convertible(cols[0], cols[1])
    if kind == 'pickup':
        return art.pickup(cols[0])
    if kind == 'hatch':
        return art.hatch(cols[0])
    if kind == 'fins':
        return art.saloon(cols[0], roof=cols[1], fins=True)
    if kind == 'van':
        return art.van(cols[0], cols[1])
    if kind == 'saloon':
        return art.saloon(cols[0], roof=cols[1])
    if kind == 'muscle':
        return art.saloon(cols[0], stripes=cols[1], scoop=True, chrome=False, spoiler=True)
    return art.hatch(cols[0], w=38, h=54)


def draw_cars(mc, L, ctx):
    rgb, Mat = mc.rgb, mc.Mat
    put, at_tl, shadow, stand = ctx['put'], ctx['at_tl'], ctx['shadow'], ctx['stand']
    T = L['things']
    T['cars'] = []
    for k, (kind, cols, cx, row, name) in enumerate(CARS):
        cv, info = make_car(kind, cols)
        bottom = ROW_A if row == 'A' else ROW_B
        x0, y0 = cx - cv.w // 2, bottom - cv.h + 1
        # its shadow on the gravel: under it and a little to the right and below (lit from the top left)
        for y in range(y0 + 6, bottom + 3):
            for x in range(x0 + 1, x0 + cv.w + 3):
                if mc.base.get(x, y) and (y > bottom - 2 or x > x0 + cv.w - 2):
                    mc.base.px(x, y, mc.mix(mc.base.get(x, y), (14, 22, 26), 0.42 if y > bottom else 0.3))
        put(at_tl(cv, x0, y0), shadow=False)
        car = dict(kind=kind, name=name, box=[x0, y0, cv.w, cv.h], lamps=[[x0 + lx, y0 + ly] for lx, ly in info['lamps']], dir=info['dir'], seats=[])
        mc.block(x0, y0 + (8 if kind == 'wagon' else 4), x0 + cv.w - 1, bottom - 1)
        ay = y0 - 6 if kind != 'wagon' else y0 - 3
        what = {'wagon': 'Sit on the tailgate', 'convertible': 'Sit on the hood', 'pickup': 'Sit in a lawn chair in the pickup\'s bed',
                'van': 'Sit up on the camper van\'s roof'}.get(kind, 'Sit on the hood')
        hit_h = 30
        for sx, sy in info['seats']:
            x, y = x0 + sx, y0 + sy
            car['seats'].append(len(L['seats']))
            L['seats'].append(dict(x=x, y=y, ax=x, ay=ay, pose='back', flip=False, hit=[x - 9, y - hit_h + 4, 18, hit_h]))
            T.setdefault('carSays', {})[str(len(L['seats']) - 1)] = what
        if info.get('over') is not None:
            z = y0 + max(sy for sx, sy in info.get('inside', info['seats'])) + 1
            put(at_tl(info['over'], x0, y0), over=z)
        for sx, sy in info.get('inside', []):
            x, y = x0 + sx, y0 + sy
            car['seats'].append(len(L['seats']))
            L['seats'].append(dict(x=x, y=y, ax=x, ay=ay, pose='back', flip=False, hit=[x - 9, y - 14, 18, 16]))
            T['carSays'][str(len(L['seats']) - 1)] = 'Sit in the convertible'
        T['cars'].append(car)
        # the hood sitters on cars nose-in sit on their bonnets: their hit boxes are the bonnet; the rest of the car is a
        # click on the car itself (the page: honk, if you are in it)
        car['hit'] = [x0, y0, cv.w, cv.h]
    # the speaker posts, one between each pair of cars, and the lawn chairs out beside them
    # (each post stands by a car's driver's window, close to it, so the gap beside it is still a way through)
    for k, (px_, py_) in enumerate(((77, 160), (156, 160), (238, 160), (340, 160), (424, 160), (166, 240))):
        sp = art.speaker_post()
        stand(sp, px_, py_, k=0.3, block=False)
        mc.block(px_ - 2, py_ - 3, px_ + 2, py_)
    T['chairs'] = []
    for k, (cx, fy, cols) in enumerate(((262, 150, ('#3f8a3c', '#f2efe6')),)):
        seat, back, (fxx, fyy) = art.lawn_chair_back(cols)
        x0, y0 = cx - fxx, fy - fyy
        shadow(cx + 2, y0 + 22, 10, 2.2, 0.3, seed=300 + k)
        put(at_tl(seat, x0, y0))
        put(at_tl(back, x0, y0), over=fy + 1)
        mc.block(x0 + 2, y0 + 12, x0 + 19, y0 + 22)
        T['chairs'].append(len(L['seats']))
        L['seats'].append(dict(x=cx, y=fy, ax=cx, ay=y0 - 6, pose='back', flip=False, hit=[x0, y0 - 22, 22, 46]))


# ══════════ the snack bar and the projection booth ══════════

def draw_snack(mc, L, ctx):
    rgb, Mat = mc.rgb, mc.Mat
    put, at_tl, shadow, stand = ctx['put'], ctx['at_tl'], ctx['shadow'], ctx['stand']
    T = L['things']
    cv, info = art.concession()
    x0, y0 = SNACK[0], SNACK[1] - cv.h + 1
    for x in range(x0, x0 + cv.w + 2):
        for y in (SNACK[1] + 1, SNACK[1] + 2):
            if mc.base.get(x, y):
                mc.base.px(x, y, mc.shade(mc.base.get(x, y), 0.3 if y == SNACK[1] + 1 else 0.15))
    put(at_tl(cv, x0, y0), over=SNACK[1])
    mc.block(x0, y0, x0 + cv.w - 1, SNACK[1])
    px_, py_ = info['port']
    T['port'] = [x0 + px_, y0 + py_]
    nx, ny, nw, nh = info['neon']
    T['neon'] = dict(box=[x0 + nx, y0 + ny, nw, nh], text=[x0 + info['neon_text'][0], y0 + info['neon_text'][1]])
    EXTRA['neon'] = info['neon_lit'].a
    pcx, pcy, pcw, pch = info['popcorn']
    T['popcorn'] = dict(box=[x0 + pcx, y0 + pcy, pcw, pch], foot=[x0 + pcx + pcw // 2, SNACK[1] + 4])
    bw = info['booth_win']
    T['booth'] = dict(box=[x0, y0, 50, cv.h], win=[x0 + bw[0], y0 + bw[1], bw[2], bw[3]], foot=[x0 + 30, SNACK[1] + 4])
    sx, sy = info['server']
    T['server'] = [x0 + sx, y0 + sy]
    fx, fy, fw, fh = info['fridge']
    L['spots'] = [['cooler', x0 + fx - 2, y0 + fy - 2, fw + 4, SNACK[1] - (y0 + fy) + 2]]
    T['snack'] = dict(box=[x0 + info['b0'], y0, cv.w - info['b0'], cv.h])
    for wx, wy, ww, wh in info['windows']:
        T['windows'].append([x0 + wx, y0 + wy, ww, wh])
        mc.light(x0 + wx + ww // 2, SNACK[1] + 2, ww // 2 + 12, 10, '#ffd890', 0.35)
    T['windows'].append(list(T['booth']['win']))
    mc.light(x0 + nx + nw // 2, y0 + ny + nh // 2, nw // 2 + 16, nh + 10, '#ff90c8', 0.25)
    mc.light(x0 + bw[0] + bw[2] // 2, y0 + bw[1] + 4, 18, 12, '#ffd890', 0.25)
    T['lamps'] += [[x0 + info['awning'][0] + 20, y0 + info['awning'][1] + 8], [x0 + info['awning'][0] + 90, y0 + info['awning'][1] + 8]]
    mm = info['menu']
    T['menu'] = [x0 + mm[0], y0 + mm[1], mm[2], mm[3]]
    # a bin and a lamp by the snack bar's corner
    bn = mc.bin_('#c8282c', False)
    stand(bn, 330, 284, k=0.3)
    # a lamp at the lane's right end
    lp, eye = art.lamp_post(50)
    stand(lp, 520, 196, k=0.3)
    T['lamps'].append([520 - lp.w // 2 + eye[0], 196 - lp.h + 1 + eye[1]])
    mc.light(522, 200, 30, 12, '#fff0c8', 0.25)


# ══════════ the gate: the marquee, the kiosk, the bus stop ══════════

def draw_gate(mc, L, ctx):
    rgb = mc.rgb
    put, at, at_tl, shadow, stand = ctx['put'], ctx['at'], ctx['at_tl'], ctx['shadow'], ctx['stand']
    T = L['things']
    mq, board, bulbs = art.marquee()
    mx0, mfoot = 2, 287
    my0 = mfoot - mq.h + 1
    for px_ in (12, mq.w - 15):
        shadow(mx0 + px_ + 3, mfoot + 1, 4, 1.5, 0.3, seed=400 + px_)
    put(at_tl(mq, mx0, my0), over=mfoot)
    for px_ in (12, mq.w - 15):
        mc.block(mx0 + px_ - 1, mfoot - 3, mx0 + px_ + 4, mfoot)
    mc.block(mx0, my0, mx0 + mq.w - 1, my0 + 66)
    T['marquee'] = dict(board=[mx0 + board[0], my0 + board[1], board[2], board[3]], box=[mx0, my0, mq.w, 66], bulbs=[[mx0 + x, my0 + y] for x, y in bulbs])
    mc.light(mx0 + mq.w // 2, my0 + 40, 60, 34, '#fff6d8', 0.3)
    # the kiosk, its barrier arm across the way in
    kc, win, head = art.kiosk()
    kx0, kfoot = ENTRY[0], 284
    ky0 = kfoot - kc.h + 1
    shadow(kx0 + 40, kfoot + 1, 16, 2, 0.3, seed=410)
    put(at_tl(kc, kx0, ky0), over=kfoot)
    mc.block(kx0 + 30, ky0, kx0 + kc.w - 1, kfoot)
    T['kiosk'] = dict(box=[kx0 + 30, ky0, kc.w - 30, kc.h], win=[kx0 + win[0], ky0 + win[1], win[2], win[3]], head=[kx0 + head[0], ky0 + head[1]],
                      foot=[kx0 + win[0] + win[2] // 2, kfoot + 6])
    T['windows'].append(list(T['kiosk']['win']))
    mc.light(kx0 + win[0] + win[2] // 2, kfoot + 4, 22, 9, '#ffd890', 0.35)
    # the bus stop's pole
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=420)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 30, STOP[0] + 2, STOP[1])
    bus.route(L)
    # a lamp at the lane's left end, a bench by the little hatch (facing us), a bin
    lp, eye = art.lamp_post(52)
    stand(lp, 108, 200, k=0.3)
    T['lamps'].append([108 - lp.w // 2 + eye[0], 200 - lp.h + 1 + eye[1]])
    mc.light(110, 204, 30, 12, '#fff0c8', 0.25)
    # where people stand about
    L['stands'] += [dict(x=230, y=116, face='up'), dict(x=180, y=114, face='up'), dict(x=350, y=116, face='up'), dict(x=290, y=196, face='up'),
                    dict(x=150, y=196, face='up'), dict(x=200, y=278, face='up'), dict(x=250, y=278, face='up'),
                    dict(x=380, y=290, face='up'), dict(x=460, y=292, face='up'), dict(x=60, y=112, face='up'), dict(x=470, y=112, face='left')]


def walk_blocks(mc, L):
    """Where feet may go besides what stands about: not behind the fence or among the screen's legs, not inside the
    marquee's board or the kiosk. Exact to the cell (scripts/make-basement.py open_grid pads a block by 9 dots across,
    1 above and 4 below)."""
    mc.block(0, 0, mc.W, FENCE[1])
