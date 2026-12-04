"""The mountain overlook: out on the bus, where the road ends. A rocky shelf at the edge of a mountain, seen from above
and in front like every scene. The top of the picture is the view (drawn in scripts/basement/_overlook_art.py with its
sky left clear: the page puts the sky of the hour behind it): the far peak with snow on it, ridge behind ridge going blue
and pale, the valley far below with its fields, the river, the road and a little town, cloud lying in the hollows (the
page), the woods coming down either side and the treetops under the cliff.

The shelf: bare granite and thin grass, a dry-stone wall along the drop on the left and a split-rail fence on the right,
and between them, on the very edge, the cairn's foundation stone (the cairn itself is the page's: it changes). Two
hammocks slung between wind-bent pines on the left (seats), a picnic table and a granite bench facing the view (seats),
the coin binoculars, the brass plate naming the peaks, the echo point, a cooler hikers left (drinks), wildflowers, the
marmots' rocks. The trail comes up from the trailhead at the bottom, where the road ends and the bus turns: the trail
sign, the register box, the bus stop on the pavement.

The page (client/src/basement/overlook.tsx) and the server (server/basement/overlook.ts) do the rest; the rules both need
are in client/src/basement/overlook-logic.ts. SHELL = False: no basement, its own ground."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'The overlook'
BLURB = 'A long view, hammocks, the cairn'
ORDER = 1200
SHELL = False
VIGNETTE = 0.1
GROUND = (4, 154, 524, 302)                      # where feet may go: back from the edge, down to the gutter
EXTRA = {}
SEASONS = ('spring', 'fall', 'winter', 'snow')   # drawn once a season as well (scripts/basement/_seasons.py; summer is base.png)
SEASONAL_EXTRA = ('view',)                       # (the view goes with the season: its woods and fields)


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


camp = _load('camp_art')
bus = _load('bus_art')
gk = _load('gokart_art')
art = _load('overlook_art')
S = camp.S

VIEW_H = art.VIEW_H                              # the view: rows 0..131
LIP = 132                                        # the brink
WALL = (0, 238)                                  # the dry-stone wall along the drop, x from..to
FENCE = (290, 528)                               # the split-rail fence
EDGE_Z = 149                                     # the wall's and the fence's foot

# the bottom of the picture, as at the archery range: the pavement, its kerb, the road the bus runs along
WALK = (290, 300)
KERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333
STOP = (40, 295)                                 # the foot of the bus stop's pole
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (56, 297): the bus stands over x 12..162

CAIRN = (264, 164)                               # the foot of the cairn's foundation stone, on the brink
CAIRN_STAND = (238, 180)                         # where its builders stand: beside it, so all can see the pile
SCOPE = (206, 166)                               # the binoculars' foot
ECHO = (372, 162)                                # the echo point's sign
ECHO_STAND = (350, 176)
FINDER = (446, 164)                              # the brass plate's plinth
PINES = ((22, 200, False), (90, 196, True), (122, 264, False), (192, 264, True))   # foot x, y, flipped
EXTRA_PINES = ((508, 204, True), (486, 152, True))
PICNIC = (318, 250)
BENCH = (404, 208, 58)                           # the granite bench: x, y (its front), width
COOLER = (368, 262)
SIGN = (236, 286)
REGISTER = (196, 284)
LAMPS = ((290, 284), (298, 210), (474, 262), (128, 172))     # the lanterns on their hooks, each set in a stone
LAMP_FLIP = (True, False, False, False)          # (the one by the picnic bench hangs its lantern left, off the seat)
MARMOTS = ((498, 236), (150, 230), (404, 280), (58, 248), (304, 190))


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    camp.setup(mc)
    gk.setup(mc)
    art.setup(mc)
    S.begin(mc)
    season = S.season(mc)
    snowy = season == 'snow'
    T = L['things']
    T['lamps'] = []

    def put(draw_, over=None, shadow=False, edge=True, fine=None, snow=True):
        """mc.put / mc.put_over for a scene with no walls (as at the archery range)."""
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
            mc.block(x - cv.w // 2 + 1, y - min(cv.h, 30), x + cv.w // 2 - 1, y)

    ctx = dict(put=put, at=at, shadow=shadow, stand=stand)
    draw_view(mc, L)
    draw_ground(mc, L)
    draw_road(mc)
    draw_edge(mc, L, ctx)
    draw_pines(mc, L, ctx)
    draw_things(mc, L, ctx)
    walk_blocks(mc, L)
    mc.occluders.sort(key=lambda o: o[1]['z'])          # (in the order they stand, so the preview is as the page draws it)
    T['busLane'] = BUS_LANE
    T['status'] = 'At the overlook'
    T['bg'] = 'var(--overlook-bg, #4a5a48)'
    S.end(mc)


# â•â•â•â•â•â•â•â•â•â• the view â•â•â•â•â•â•â•â•â•â•

def draw_view(mc, L):
    """The view into the base picture (under a plain sky, for the preview and in case the page's is slow) and, sky
    left clear, as a picture of its own for the page."""
    rgb, mix, base = mc.rgb, mc.mix, mc.base
    v, info = art.view(S.season(mc))
    a = base.a
    a[..., 3] = 255
    for y in range(VIEW_H):
        sky = mix((96, 150, 214), (206, 226, 242), y / VIEW_H)
        a[y, :, :3] = sky
    m = v.a[..., 3] > 0
    a[:VIEW_H][m] = v.a[m]
    EXTRA['view'] = v.a
    T = L['things']
    T['sky'] = [0, 0, mc.W, VIEW_H]
    T['town'] = info['town']
    T['road'] = info['road']
    T['hollows'] = info['hollows']
    T['peak'] = info['peak']


# â•â•â•â•â•â•â•â•â•â• the shelf â•â•â•â•â•â•â•â•â•â•

def draw_ground(mc, L):
    """Granite breaking through thin grass: slabs of it, lit along their top-left edges and shaded along their
    bottom-right, cracked, lichened; the grass between in the season's colours, worn to earth along the trail; the
    rock lip along the brink."""
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    G = mc.GREENS
    tile = mc.grass_tile()
    a = base.a
    season = S.season(mc)
    snowy = season == 'snow'
    gran = [rgb(c) for c in ('#5a5a5e', '#727276', '#8a8a8c', '#a2a2a2', '#bababa')]
    earth = [rgb(c) for c in ('#6a5236', '#7e6444', '#927854', '#a88c64', '#bca078')]
    if snowy:
        earth = [rgb(c) for c in ('#b8c4d4', '#ccd6e2', '#dde5ee', '#eaf0f6', '#f6f9fc')]

    def rockiness(x, y):
        return noise(x, y, 34, 201) * 0.7 + noise(x, y, 12, 202) * 0.3 + max(0, (176 - y) / 44) - 0.06

    def trail(x, y):
        """How far (x, y) is from the trail's middle: up from the trailhead, round to the cairn, and off right."""
        best = 99.0
        for k in range(60):
            t = k / 59
            px_, py_ = 214 + 50 * t + 22 * math.sin(t * 3.4), 290 - 106 * t                  # up to the cairn
            best = min(best, math.hypot(x - px_, (y - py_) * 1.2))
            qx, qy = 262 + 266 * t, 214 - 26 * t + 8 * math.sin(t * 5)                   # and off to the summit
            if y < 250:
                best = min(best, math.hypot(x - qx, (y - qy) * 1.3))
        return best

    tr = np.full((H, W), 99.0, np.float32)
    for y in range(LIP, WALK[0]):
        for x in range(0, W, 2):
            d = trail(x, y)
            tr[y, x] = d
            if x + 1 < W:
                tr[y, x + 1] = d
    # The granite: slabs split along their joints (the cells of a jittered grid, each wholly rock or wholly grass, so
    # their edges run straight and break at angles), each raised a few dots above the turf with a shaded face where it
    # drops to the grass, its top lit along its upper-left rim and darkening to its lower right, joints between slabs
    # cracked dark with moss in them, a ledge where one slab stands higher than the one below it.
    SX, SY = 19, 12
    gy0 = VIEW_H - SY
    ncx, ncy = W // SX + 3, (WALK[0] - gy0) // SY + 3
    seeds = []
    for j in range(ncy):
        for i in range(ncx):
            sx_ = (i - 1) * SX + 2 + hsh(i, j, 401) % (SX - 4)
            sy_ = gy0 + (j - 1) * SY + 2 + hsh(i, j, 402) % (SY - 4)
            r = rockiness(min(W - 1, max(0, sx_)), sy_)
            rock = r > 0.27 and not (WALK[0] - 14 < sy_)
            seeds.append((sx_, sy_, rock, 3 + hsh(i, j, 403) % 3, hsh(i, j, 404) % 3, hsh(i, j, 405)))
    ys_, xs_ = np.mgrid[VIEW_H:WALK[0], 0:W]
    d1 = np.full(xs_.shape, 1e9, np.float32); d2 = d1.copy()
    i1 = np.zeros(xs_.shape, np.int32); i2 = i1.copy()
    ci, cj = xs_ // SX + 1, (ys_ - gy0) // SY + 1
    sxa = np.array([q[0] for q in seeds], np.float32); sya = np.array([q[1] for q in seeds], np.float32)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            ii, jj = np.clip(ci + di, 0, ncx - 1), np.clip(cj + dj, 0, ncy - 1)
            k = jj * ncx + ii
            d = np.hypot(xs_ - sxa[k], (ys_ - sya[k]) * 1.45)
            closer = d < d1
            nearer2 = (~closer) & (d < d2) & (k != i1)
            d2 = np.where(closer, d1, np.where(nearer2, d, d2)); i2 = np.where(closer, i1, np.where(nearer2, k, i2))
            d1 = np.where(closer, d, d1); i1 = np.where(closer, k, i1)
    isrock = np.array([q[2] for q in seeds])
    lift = np.array([q[3] for q in seeds])
    R = np.zeros((H + 8, W), bool)
    R[VIEW_H:WALK[0]] = isrock[i1]
    LAB = np.full((H + 8, W), -1, np.int32)
    LAB[VIEW_H:WALK[0]] = np.where(isrock[i1], i1, -1)
    JOINT = np.zeros((H + 8, W), bool)
    JOINT[VIEW_H:WALK[0]] = isrock[i1] & isrock[i2] & ((d2 - d1) < 1.25)
    moss = [rgb(c) for c in (('#3e5a2a', '#56762e') if season in ('summer', 'spring') else ('#5a5a2e', '#74703a') if season == 'fall' else ('#5e5644', '#6e6450'))]
    if snowy:
        moss = [rgb('#c8d2e0'), rgb('#e4eaf2')]

    def granite(x, y):
        """The colour of the granite at (x, y): None if it is grass."""
        if not R[y, x]:
            return None
        lab = LAB[y, x]
        sx_, sy_, _, hgt, tone, sd = seeds[lab]
        if JOINT[y, x]:                                                  # the joint between two slabs
            if noise(x, y, 4, 420) > 0.15 and hsh(x, y, 421) % 3:
                return moss[hsh(x, y, 422) % 2]
            return gran[0]
        below = 0                                                        # the face where it drops to the turf
        for k in range(1, hgt + 1):
            if not R[y + k, x]:
                below = k
                break
        if below:
            col = gran[0] if below == 1 else gran[1]
            if hsh(x, y // 2, 423) % 5 == 0:
                col = gran[0]                                            # (the face's vertical grain)
            if below == 1 and hsh(x, 0, 424) % 4 == 0:
                col = moss[0] if not snowy else gran[1]
            return col
        for k in (1, 2):                                                 # a ledge: this slab stands over a lower one
            if JOINT[y + k, x] and LAB[y + k + 2, x] >= 0 and seeds[LAB[y + k + 2, x]][3] < hgt:
                return gran[1] if k == 1 else gran[2]
        up, left = (LAB[y - 1, x] != lab), (LAB[y, x - 1] != lab if x else False)
        if up or left:                                                   # its lit rim, top and left
            if (up and LAB[y - 1, x] < 0 and hsh(x, y, 425) % 4 == 0):
                return None                                              # (a blade of grass over the rim)
            col = gran[4]
            if snowy:
                col = rgb('#f6f9fc')
            return col
        rel = (x - sx_) / SX + (y - sy_) / SY
        k = 2 + tone // 2 + (1 if rel < -0.55 else -1 if rel > 0.7 else 0)
        k = max(1, min(3, k))
        h = hsh(x, y, 204) % 23
        col = gran[k]
        if h == 0:
            col = gran[min(4, k + 1)]
        elif h == 1:
            col = gran[max(0, k - 1)]
        elif h == 2 and k >= 2:
            col = rgb('#d8d4cc')                                         # a quartz fleck
        if sd % 3 == 0:                                                  # a hairline crack across the slab
            ang = (sd >> 4) % 628 / 100
            u = (x - sx_) * math.sin(ang) - (y - sy_) * 1.45 * math.cos(ang)
            v = (x - sx_) * math.cos(ang) + (y - sy_) * 1.45 * math.sin(ang)
            if abs(u + math.sin(v * 0.6) * 0.8) < 0.5 and abs(v) < 7 + sd % 5:
                return gran[0]
            if 0.5 <= u + math.sin(v * 0.6) * 0.8 < 1.5 and abs(v) < 7 + sd % 5:
                col = gran[min(4, k + 1)]
        if k >= 2 and noise(x, y, 5, 205) > 0.5:
            col = mix(col, rgb('#a8b880') if hsh(x // 3, y // 3, 206) % 9 else rgb('#d0a050'), 0.35)    # lichen
        if snowy and k >= 2 and noise(x, y, 7, 208) > -0.3:
            col = mix(col, rgb('#eef3fa'), 0.85 if k > 2 else 0.6)
        return col

    for y in range(VIEW_H, WALK[0]):
        for x in range(W):
            i = tile[y % 32][x % 32]
            col = G[i] if snowy or season == 'winter' else mix(G[i], (150, 146, 88), 0.2 + 0.1 * (hsh(x // 3, y // 2, 213) % 2))
            if noise(x, y, 18, 203) < -0.35 and i >= 2 and (x + y) % 3 == 0:
                col = mc.DRY
            gcol = granite(x, y)
            onrock = gcol is not None
            if onrock:
                col = gcol
            else:
                above = 1 if R[y - 1, x] else 2 if R[y - 2, x] else 0
                if above:                                                # the slab's shadow on the turf under it
                    col = shade(col, 0.32 if above == 1 else 0.16)
                    if above == 1 and hsh(x, y, 426) % 7 == 0:
                        col = gran[1]                                    # (grit fallen off it)
                elif (R[y, x - 1] or R[y, x + 1 if x + 1 < W else x]) and hsh(x, y, 427) % 3 == 0:
                    col = shade(col, 0.1)
            d = tr[y, x]
            if d < 6 + noise(x, y, 5, 209) * 1.5:                              # the trail: trodden earth and grit
                e = earth[2 + (hsh(x, y, 210) % 3) - 1]
                if hsh(x, y, 211) % 9 == 0:
                    e = gran[3]
                if d > 4.5:
                    e = mix(e, col, 0.45)
                col = mix(e, col, 0.45) if onrock else e                       # (over the rock: dust in the worn way)
            a[y, x, :3] = col
    # the brink: the rock lip, its face falling away into the treetops
    for x in range(W):
        top = LIP - 1 + int(noise(x, 0, 6, 212) * 2)
        for y in range(top, LIP + 4):
            k = 4 if y == top else 3 if y == top + 1 else 1 if y > LIP + 1 else 2
            a[y, x, :3] = gran[k] if not (snowy and y == top) else rgb('#f4f8fc')
    grass = set(G) | {mc.DRY}
    S.litter(mc, base, lambda x, y: y > LIP + 6 and y < WALK[0] - 2 and base.get(x, y) in grass, seed=7)


def draw_road(mc):
    """The pavement along the bottom, its kerb, and the road the bus comes along, where it ends and turns: as at the
    archery range."""
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = base.a
    pave = [rgb(c) for c in ('#b0aca2', '#bebab0', '#cac6bc', '#a29e94')]
    road_tar = [rgb(c) for c in ('#34353b', '#3c3d44', '#44454c', '#4c4d54', '#55565d')]
    snowy = S.season(mc) == 'snow'
    for y in range(WALK[0], H):
        for x in range(W):
            if y <= WALK[1]:
                sx = (x + (7 if y > 295 else 0)) // 22
                col = pave[(hsh(sx, y // 6, 80) % 3)]
                if (x + (7 if y > 295 else 0)) % 22 == 0 or y == 295:
                    col = rgb('#8a867e')
                elif hsh(x, y, 81) % 11 == 0:
                    col = shade(col, 0.05)
                if y == WALK[0]:
                    col = shade(col, 0.28)
                elif y == WALK[0] + 1:
                    col = shade(col, 0.1)
                elif y == WALK[1]:
                    col = shade(col, 0.08)
                if snowy and hsh(x, y, 79) % 3:
                    col = mix(col, rgb('#eef3fa'), 0.6 if (x // 22 + y) % 4 else 0.3)
            elif y <= KERB[1]:
                kk = y - KERB[0]
                col = rgb(('#ece9e1', '#d6d3ca', '#9e9a91', '#7e7a72')[kk])
                if x % 48 == 0 and kk > 0:
                    col = shade(col, 0.2)
            elif y <= ROAD[0] + 2:
                col = rgb('#3a3936') if y == ROAD[0] else rgb('#a9a69e') if y == ROAD[0] + 1 else rgb('#8e8b84')
                if snowy:
                    col = rgb('#dfe6ee') if y > ROAD[0] else col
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
                if snowy:                                                      # packed snow, the wheel tracks worn dark through it
                    track = min(abs(y - BUS_LANE + 9), abs(y - BUS_LANE + 3))
                    k = 0.85 if track > 3 else 0.35 if track > 1 else 0.1
                    k += noise(x, y, 6, 88) * 0.12
                    col = mix(col, rgb('#dde4ee'), max(0.0, min(1.0, k)))
            a[y, x, :3] = col
    yel = rgb('#e8c43a')
    fx = EXIT['foot']['x']
    sx0, sx1 = fx - 38, fx + 132
    if not snowy:
        for x in range(max(0, sx0), sx1 + 1):                              # the stop's box painted in the road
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
        # the turning circle's end: TURN painted at the right, where the road gives out
        t = mc.Cv(W, H)
        mc.sign(t, 412, ROAD[0] + 12, 'ROAD ENDS', 1, rgb('#ecebe4'))                 # (between the two cracks there)
        for y, x in zip(*np.nonzero(t.a[..., 3] > 0)):
            if hsh(x, y, 90) % 6:
                a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (236, 235, 228), 0.8)
    for kk in range(4):                                                    # cracks
        x, y = 30 + hsh(kk, 1, 192) % 470, ROAD[0] + 8 + hsh(kk, 2, 192) % 18
        ang = (hsh(kk, 3, 192) % 628) / 100
        for i in range(14 + hsh(kk, 4, 192) % 20):
            ang += ((hsh(kk, i, 193) % 7) - 3) * 0.18
            x += math.cos(ang); y += math.sin(ang) * 0.5
            if ROAD[0] + 5 < y < H and 0 <= x < W:
                a[round(y), round(x), :3] = rgb('#24252a')
    for gx_ in (262, 470):                                                 # drains in the gutter
        for y in range(ROAD[0], ROAD[0] + 5):
            for x in range(gx_, gx_ + 14):
                edge = x in (gx_, gx_ + 13) or y in (ROAD[0], ROAD[0] + 4)
                a[y, x, :3] = rgb('#2a2b30') if edge else rgb('#56585e') if (x - gx_) % 2 else rgb('#16171b')
    for y in range(WALK[1] - 4, WALK[1] + 1):                              # the studded slabs where the bus's door opens
        for x in range(fx - 12, fx + 13):
            a[y, x, :3] = rgb('#c8a870') if (x + y) % 2 else rgb('#b0925c')
            if x in (fx - 12, fx + 12):
                a[y, x, :3] = rgb('#8f8b82')
    for x in range(W):                                                     # a log edging where the shelf meets the pavement
        a[288, x, :3] = rgb('#7a5a3a') if x % 11 else rgb('#4f3620')
        a[289, x, :3] = rgb('#4f3620')


def draw_edge(mc, L, ctx):
    """Along the drop: the dry-stone wall on the left, the split-rail fence on the right, and between them, on the
    brink itself, the slab the cairn is built on."""
    rgb, mix, shade, tint, Mat, Cv = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv
    W, hsh, noise = mc.W, mc.hsh, mc.noise
    put, shadow = ctx['put'], ctx['shadow']
    gran = [rgb(c) for c in ('#4a4a4e', '#626266', '#7c7c80', '#96969a', '#b2b2b4', '#cacaca')]

    def wall(c):
        """Field stones laid dry, in two courses and a row of capstones on edge along the top."""
        x0, x1 = WALL
        top = EDGE_Z - 14
        for x in range(x0, x1):
            for y in range(top, EDGE_Z + 1):
                if y < top + 4:                                                # the capstones, on edge, their tops lit
                    sx = (x + 3) // 5
                    u = (x + 3) % 5
                    col = gran[4] if y == top else gran[3] if u < 2 else gran[2]
                    if u == 4:
                        col = gran[1]
                    if y == top and u == 4:
                        continue
                    if hsh(sx, 0, 220) % 4 == 0:
                        col = mix(col, rgb('#a8b880'), 0.25)
                else:                                                          # the face: rounded stones, bedded
                    row = (y - top - 4) // 5
                    off = (row * 7) % 11
                    sx = (x + off) // 11
                    u, v = ((x + off) % 11) / 11, ((y - top - 4) % 5) / 5
                    k = 3 if u + v < 0.5 else 1 if u + v > 1.4 else 2
                    if (x + off) % 11 == 10 or (y - top - 4) % 5 == 4:
                        col = rgb('#2a2a2e')
                    else:
                        col = gran[k + (hsh(sx, row, 221) % 2)]
                        if hsh(x, y, 222) % 13 == 0:
                            col = gran[max(0, k - 1)]
                if x > x1 - 3:
                    col = shade(col, 0.15)
                c.px(x, y, col)
        for x in range(x1 - 2, x1 + 6):                                       # the wall's end, tumbling down
            for y in range(EDGE_Z - 6 + (x - x1 + 2), EDGE_Z + 1):
                c.px(x, y, gran[2] if (x + y) % 3 else gran[1])
    shadow((WALL[0] + WALL[1]) / 2, EDGE_Z + 1, (WALL[1] - WALL[0]) / 2, 2.5, 0.3, seed=230)
    put(wall, over=EDGE_Z)

    def fence(c):
        """Split rails, grey with weather, lapped into the posts: two rails between each pair."""
        wood = Mat('#8a7e6c', hi='#b4a890', lo='#5a5044')
        x0, x1 = FENCE
        posts = list(range(x0 + 2, x1 + 30, 30))
        for k, px_ in enumerate(posts):
            for ry in (EDGE_Z - 22, EDGE_Z - 12):                              # the rails, toward the next post
                if px_ + 3 >= W:
                    continue
                sag = hsh(k, ry, 231) % 2
                for x in range(px_ + 3, min(W, px_ + 31)):
                    for dy in range(3):
                        col = wood.hi if dy == 0 else wood.base if dy == 1 else wood.lo
                        if dy == 1 and hsh(x // 3, ry, 232) % 5 == 0:
                            col = shade(col, 0.12)                             # the split's grain
                        c.px(x, ry + dy + (sag if 8 < x - px_ < 22 else 0), col)
            if px_ < W:
                c.part(mc.rows(px_, EDGE_Z - 26, px_ + 3, EDGE_Z), wood, hi='l', lo='r')
                c.rect(px_, EDGE_Z - 26, px_ + 3, EDGE_Z - 26, tint(wood.hi, 0.15))
                for y in range(EDGE_Z - 24, EDGE_Z, 3):
                    if hsh(k, y, 233) % 3 == 0:
                        c.px(px_ + 1 + hsh(k, y, 234) % 2, y, wood.lo)
    for px_ in range(FENCE[0] + 2, W, 30):
        shadow(px_ + 3, EDGE_Z + 1, 3, 1.2, 0.3, seed=px_)
    put(fence, over=EDGE_Z)

    # the cairn's foundation: a great flat-topped stone on the brink
    fd = art.boulder(40, 18, seed=7, flat=True)
    shadow(CAIRN[0] + 3, CAIRN[1] + 1, 23, 3.5, 0.4, seed=240)
    put(ctx['at'](fd, *CAIRN), over=CAIRN[1])
    for k, (dx, dy, w, h) in enumerate(((-30, 3, 14, 8), (28, 2, 12, 7), (-18, 9, 8, 5), (36, 8, 7, 4), (14, 10, 6, 4))):   # loose stones round it
        st = art.boulder(w, h, seed=40 + k)
        shadow(CAIRN[0] + dx + 2, CAIRN[1] + dy + 1, w * 0.55, 1.4, 0.3, seed=241 + k)
        put(ctx['at'](st, CAIRN[0] + dx, CAIRN[1] + dy))
    # a lantern left on the flat stone at its right, so the pile is lit at night
    ln = camp.lantern()
    lx_, ly_ = CAIRN[0] + 28, CAIRN[1] + 2 - 7                  # (on the loose stone at dx 28, 7 tall)
    put(ctx['at'](ln, lx_, ly_), over=CAIRN[1] + 3)
    L['things']['lamps'].append([lx_, ly_ - 7])
    mc.light(lx_ - 16, CAIRN[1] - 40, 30, 44, '#ffd890', 0.22)
    mc.block(CAIRN[0] - 34, CAIRN[1] - 30, CAIRN[0] + 38, CAIRN[1] + 4)
    T = L['things']
    T['cairn'] = dict(foot=[CAIRN[0] - 1, CAIRN[1] - 13], z=CAIRN[1] + 1)


def draw_pines(mc, L, ctx):
    """The wind-bent pines, and the hammocks slung between them; one more pine at the right, and one on the brink."""
    put, shadow = ctx['put'], ctx['shadow']
    T = L['things']
    T['hammocks'] = []
    trunks = []
    for k, (x, y, flip) in enumerate(PINES + EXTRA_PINES):
        p, tx = art.bent_pine(var=k, flip=flip)
        shadow(x + 10, y + 2, 26, 5, 0.32, seed=250 + k)
        put(ctx['at'](p, x, y), over=y)
        mc.block(x - 5, y - 30, x + 5, y)
        trunks.append((x - p.w // 2, y - p.h + 1, tx, p))
    cols = (('#d8402e', '#f2c230', '#2f7ab8', '#f4efe2'), ('#2e8a5a', '#f4efe2', '#e86a2a', '#3a4a8a'))
    for j, (a_, b_) in enumerate(((0, 1), (2, 3))):
        (ax0, ay0, atx, ap), (bx0, by0, btx, bp) = trunks[a_], trunks[b_]
        foot = PINES[a_][1]
        tie = 32
        xa = round(ax0 + atx(tie)) + 2
        xb = round(bx0 + btx(tie)) - 2
        cold = S.season(mc) in ('winter', 'snow')
        hm = (art.rolled_hammock if cold else art.hammock)(xb - xa - 4, cols[j])
        y0 = foot - tie - 2
        shadow((xa + xb) / 2, foot + 3, (xb - xa) * 0.35, 3, 0.25, seed=260 + j)
        sx = round((xa + xb) / 2)
        if cold:                                                         # (rolled up for the winter: a log to sit on instead)
            put(lambda c, hm=hm, xa=xa, y0=y0: c.paste(hm, xa, y0))
            lg = art.winter_log(xb - xa - 16)
            put(lambda c, lg=lg, x=xa + 8, y=foot - 7: c.paste(lg, x, y), snow=False)
        else:
            # (the page draws it, swinging gently toward us and back, and whoever sits in it with it: the whole hammock
            #  behind them, its near edge in front of their legs)
            back, lip = art.hammock_layers(hm)
            EXTRA[f'hammock{j}'] = back.a
            EXTRA[f'hammock{j}lip'] = lip.a
        # (the same in every season, as all of `things` must be: the page leaves it out when the hammocks are rolled up)
        T.setdefault('slung', []).append(dict(x=xa, y=y0, w=hm.w, h=36, img=j, seat=len(L['seats']), z=foot + 3))
        # (whoever sits sits in its middle, feet down on the ground in front)
        T['hammocks'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=foot + 2, ax=sx, ay=foot + 14, pose='front', flip=False, hit=[sx - 14, foot - 30, 28, 34]))
        mc.block(xa + 6, foot - 8, xb - 6, foot - 1)


def draw_things(mc, L, ctx):
    """The binoculars, the echo point, the brass plate; the picnic table, the granite bench, the cooler; the trailhead
    (its sign, the register), the lanterns, the boulders and the marmots' rocks, wildflowers and grass; the bus stop."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh = mc.W, mc.H, mc.hsh
    put, at, shadow, stand = ctx['put'], ctx['at'], ctx['shadow'], ctx['stand']
    T = L['things']
    season = S.season(mc)

    # â”€â”€ the coin binoculars, on the brink by the wall's end â”€â”€
    bn = art.binoculars()
    stand(bn, *SCOPE)
    T['scope'] = dict(box=[SCOPE[0] - bn.w // 2 - 2, SCOPE[1] - bn.h - 1, bn.w + 4, bn.h + 2], foot=[SCOPE[0], SCOPE[1] + 12])

    # â”€â”€ the echo point: an outcrop on the brink, and its sign â”€â”€
    oc = art.boulder(34, 12, seed=11, flat=True)
    shadow(ECHO[0] - 14 + 2, ECHO[1] + 1, 18, 2.5, 0.35, seed=270)
    put(at(oc, ECHO[0] - 14, ECHO[1]), over=ECHO[1])
    es = art.echo_sign()
    stand(es, ECHO[0] + 10, ECHO[1] + 2, k=0.25)
    mc.block(ECHO[0] - 31, ECHO[1] - 10, ECHO[0] + 3, ECHO[1])
    T['echo'] = dict(box=[ECHO[0] - 32, ECHO[1] - 26, 58, 30], foot=list(ECHO_STAND), mouth=[ECHO[0] - 14, ECHO[1] - 20])

    # â”€â”€ the brass plate naming the peaks â”€â”€
    pf = art.peak_finder()
    stand(pf, *FINDER)

    # â”€â”€ the picnic table on the grass â”€â”€
    T['picnic'] = []
    px_, py_ = PICNIC
    far, nearb = gk.picnic_table()
    x0 = px_ - gk.PICNIC_W // 2
    y0 = py_ - 33
    # (no fries out here: the go-kart track's table with a map and a thermos on it instead)
    far.a[5:12, 12:46, 3] = 0
    top = Mat('#c08a56', hi='#e2b07a', lo='#84582e')
    far.part(mc.rows(0, 12, far.w - 1, 21), top, hi='tl', lo='b')
    for yy in (15, 18):
        far.rect(1, yy, far.w - 2, yy, shade(top.base, 0.18))
    bench_part, top_part = Cv(W, H), Cv(W, H)
    for yy in range(far.h):
        for xx in range(far.w):
            col = far.get(xx, yy)
            if col:
                (bench_part if yy < 9 else top_part).px(x0 + xx, y0 + yy, col)
    top_part.part(mc.rows(x0 + 18, y0 + 13, x0 + 30, y0 + 18), Mat('#f2ecd8', hi='#ffffff', lo='#c8bea0'), hi='t', lo='rb')   # a map, open
    top_part.rect(x0 + 20, y0 + 15, x0 + 27, y0 + 15, rgb('#7aa86a')); top_part.rect(x0 + 22, y0 + 16, x0 + 29, y0 + 16, rgb('#5a8ac8'))
    top_part.px(x0 + 24, y0 + 14, rgb('#d8282e'))
    top_part.part(mc.rows(x0 + 35, y0 + 8, x0 + 38, y0 + 16), Mat('#2e6a9a', hi='#5a9ac8', lo='#1a3a5a'), hi='l', lo='r')     # a thermos
    top_part.rect(x0 + 35, y0 + 7, x0 + 38, y0 + 8, rgb('#c8ccd4'))
    put(lambda c, b=bench_part: c.paste(b, 0, 0))
    shadow(px_ + 3, py_ + 1, 28, 3, 0.3, seed=280)
    put(lambda c, t=top_part: c.paste(t, 0, 0), over=py_ - 8)
    put(lambda c, n=nearb, x0=x0, y0=y0: c.paste(n, x0, y0), over=py_ + 1)
    mc.block(x0 + 2, y0 + 10, x0 + gk.PICNIC_W - 3, py_ - 2)
    for dx in (-12, 12):
        T['picnic'].append(len(L['seats']))
        L['seats'].append(dict(x=px_ + dx, y=py_ - 12, ax=px_ + dx, ay=y0 - 6, pose='front', flip=False, hit=[px_ + dx - 10, y0 - 30, 20, 30]))
    for dx in (-12, 12):
        T['picnic'].append(len(L['seats']))
        L['seats'].append(dict(x=px_ + dx, y=py_ - 3, ax=px_ + dx, ay=py_ + 10, pose='back', flip=False, hit=[px_ + dx - 10, py_ - 30, 20, 34]))
    lan = camp.lantern()
    put(at(lan, x0 + 48, y0 + 14), over=py_ - 8)
    T['lamps'].append([x0 + 48, y0 + 8])
    mc.light(x0 + 48, y0 + 14, 40, 24, '#ffe2a0', 0.24)

    # â”€â”€ the granite bench, facing the view â”€â”€
    bx, by, bw = BENCH
    btop, bfront = art.stone_bench(bw)
    put(lambda c: c.paste(btop, bx, by - 10), shadow=True)
    put(lambda c: c.paste(bfront, bx, by), over=by + 12)
    shadow(bx + bw / 2 + 2, by + 12, bw * 0.5, 2, 0.3, seed=290)
    mc.block(bx, by - 10, bx + bw - 1, by + 11)
    T['bench'] = []
    for kk in range(2):
        sx = bx + 15 + 28 * kk
        T['bench'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=by + 2, ax=sx, ay=by - 20, pose='back', flip=False, hit=[sx - 13, by - 30, 26, 42]))

    # â”€â”€ the cooler some hikers left â”€â”€
    cl0 = camp.cooler('#d8402e')
    cl = art.cocoa_crate() if season in ('winter', 'snow') else cl0      # (in the cold: hot cocoa in its place)
    stand(cl, *COOLER, block=False)
    mc.block(COOLER[0] - cl0.w // 2 + 1, COOLER[1] - min(cl0.h, 30), COOLER[0] + cl0.w // 2 - 1, COOLER[1])
    L['spots'] = [['cooler', COOLER[0] - 14, COOLER[1] - 20, 28, 21]]

    # â”€â”€ the trailhead: the sign, the register â”€â”€
    sg = art.trail_sign()
    stand(sg, *SIGN, k=0.3)
    T['sign'] = [SIGN[0] - sg.w // 2, SIGN[1] - sg.h + 1, sg.w, sg.h]
    rb = art.register_box()
    stand(rb, *REGISTER, k=0.25)
    bin1 = mc.bin_('#2f6a44', True)
    stand(bin1, 512, 284, k=0.3)

    # â”€â”€ lanterns on shepherd's hooks along the trail â”€â”€
    for k, (x, y) in enumerate(LAMPS):
        hk, glass = camp.shepherd_hook()
        hk.a[44:, :, 3] = 0                                              # (its spike foot goes into the stone, not the turf)
        if LAMP_FLIP[k]:
            hk.a = hk.a[:, ::-1].copy()
            glass = (hk.w - 1 - glass[0], glass[1])
        ft = art.lamp_footing(seed=k)
        px_ = x + 4 if LAMP_FLIP[k] else x - 4                          # (where its post is)
        shadow(px_ + 7, y + 1, 8, 2, 0.38, seed=300 + k)
        put(at(hk, x, y), over=y)
        put(at(ft, px_, y + 1), over=y + 1)
        mc.block(x - 10, y - 30, x + 5, y)
        lx, ly = x - hk.w // 2 + glass[0], y - hk.h + 1 + glass[1]
        T['lamps'].append([lx, ly])
        mc.light(lx, ly + 6, 34, 22, '#ffd890', 0.24)

    # â”€â”€ boulders about the shelf, the marmots' rocks among them â”€â”€
    for k, (x, y, w, h) in enumerate(((470, 228, 26, 15), (482, 236, 14, 9), (140, 222, 22, 13), (158, 228, 12, 8), (392, 274, 24, 13),
                                      (414, 278, 12, 8), (48, 242, 22, 12), (70, 246, 12, 8), (514, 162, 18, 10), (34, 162, 22, 12),
                                      (172, 160, 14, 8), (320, 184, 16, 9), (296, 188, 10, 6), (240, 236, 12, 7), (500, 270, 14, 8))):
        bl = art.boulder(w, h, seed=60 + k)
        shadow(x + 3, y + 1, w * 0.55, 2, 0.35, seed=310 + k)
        put(at(bl, x, y), over=y)
        if w > 14:
            mc.block(x - w // 2 + 2, y - h + 2, x + w // 2 - 2, y)
    T['marmots'] = [list(m) for m in MARMOTS]
    for k, (mx, my) in enumerate(MARMOTS):                              # each one's burrow: a dark hole under its rock
        for dy in range(-1, 2):
            for dx in range(-4, 5):
                if dx * dx / 16 + dy * dy < 1.2:
                    base.px(mx + dx, my + dy, (34, 26, 20) if dy >= 0 else (58, 44, 32))

    # â”€â”€ grass and wildflowers in the pockets of soil â”€â”€
    for k in range(34):
        x, y = 12 + hsh(k, 1, 320) % 504, 160 + hsh(k, 2, 320) % 122
        if any(abs(x - sx) < 22 and abs(y - sy) < 16 for sx, sy in (PICNIC, COOLER, SIGN, REGISTER, CAIRN_STAND, ECHO_STAND, SCOPE, FINDER) + LAMPS):
            continue
        bx_, by_, bw_ = BENCH                                            # (nothing grows on the bench's slab, nor its foot)
        if bx_ - 14 < x < bx_ + bw_ + 4 and by_ - 22 < y < by_ + 16:
            continue
        tf = art.grass(season, k, 6 + k % 5)
        put(at(tf, x, y), over=y)
        fl = art.wildflowers(season, k)
        if fl is not None and k % 2 == 0:
            put(at(fl, x + 8, y + 2), over=y + 2)
    for k, (x, y) in enumerate(((60, 176), (330, 282), (452, 282), (16, 272), (520, 244))):
        bu = camp.bush(7 + k % 3, seed=70 + k)
        put(at(bu, x, y), over=y)

    # â”€â”€ the bus stop on the pavement â”€â”€
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=440)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 30, STOP[0] + 2, STOP[1])
    bus.route(L)
    mc.light(STOP[0] + 30, 292, 60, 16, '#fff0d0', 0.1)

    # â”€â”€ where people stand about â”€â”€
    L['stands'] += [dict(x=CAIRN_STAND[0] - 22, y=CAIRN_STAND[1] + 8, face='up'), dict(x=CAIRN_STAND[0] + 58, y=CAIRN_STAND[1] + 2, face='up'),
                    dict(x=ECHO_STAND[0] + 22, y=ECHO_STAND[1] + 4, face='up'), dict(x=420, y=180, face='up'), dict(x=470, y=184, face='up'),
                    dict(x=150, y=180, face='up'), dict(x=60, y=216, face='down'), dict(x=250, y=214, face='down'), dict(x=440, y=240, face='left'),
                    dict(x=226, y=270, face='up'), dict(x=330, y=296, face='up'), dict(x=480, y=296, face='up')]

    # â”€â”€ the pictures the page needs â”€â”€
    EXTRA['marmot'] = art.marmot_sheet().a
    EXTRA['hawk'] = art.hawk_sheet().a
    T['sheets'] = dict(marmot=[14, 14, 4], hawk=[13, 7, 3])


def walk_blocks(mc, L):
    """Nothing more than GROUND and what stands on it: the edge is above GROUND's top."""
    return
