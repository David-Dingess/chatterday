"""The city park: out on the bus. A town park seen from above and in front like every scene, behind iron railings on
the street where the bus stops. In through the gate, under its iron arch, a paved plaza with a round fountain in the
middle (the page plays its jets) and pigeons on the setts (the page's: they scatter when somebody walks through); pale
gravel paths out from it between mown lawns. Top left, the bandstand, a green-roofed octagon with a railing round it.
Below it, the playground on bark chips: a swing set of three (sit on one and it swings), a slide, a seesaw and a
roundabout (the swings' seats, the plank and the roundabout's top are the page's; the slide, the seesaw and the
roundabout are scenery). In the middle the big lawn, the kites' stand on it (scenery) and a flagpole (the flag is the
page's: it shows the wind), the great
oak at its top with a bench under it. Top right, the duck pond: reeds, an island with a willow and a duck house, a
wooden jetty out over the water (the ducks are the page's). Bottom right, picnic tables under a maple and the hot-dog
and lemonade cart. Old lamps along the paths, bins, a drinking fountain, the noticeboard by the gate, flower beds laid
out in patterns.

Five seasons (_seasons.py): blossom on the dogwoods and tulips in the beds in the spring; deep shade in summer, the
beds in full flower; heaps of leaves under the trees and the willow gone yellow in the fall; bare trees, a frozen edge
to the pond and the fountain off in winter; snow. Night: the lamps are the light.

The page (client/src/basement/park.tsx) and the server (server/basement/park.ts) do the rest; the rules both need are
in client/src/basement/park-logic.ts. SHELL = False: no basement, its own ground."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'The park'
BLURB = 'The duck pond, the swings, a kite to fly'
ORDER = 1270
SHELL = False
VIGNETTE = 0.12
GROUND = (8, 46, 520, 302)                       # where feet may go: below the hedge, down to the gutter
EXTRA = {}
SEASONS = ('spring', 'fall', 'winter', 'snow')
SEASONAL_EXTRA = ()


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


camp = _load('camp_art')
bus = _load('bus_art')
art = _load('park_art')
S = camp.S

# ── where things are ──
HEDGE_Y = 44                                     # the foot of the hedge along the back
WALK = (288, 300)
KERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333
FENCE_Y = 285                                    # the railings' foot
GATE = (250, 282)                                # the gateway: between the piers
STOP = (224, 296)
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (240, 298); the bus stands over x 196..346
PLAZA = (266, 230, 66, 34)                       # the paved plaza: middle, half across, half down
FOUNT = (266, 228, 30, 12)                       # the fountain's basin: middle, half across, half down
BAND = (78, 92, 38, 14)                          # the bandstand's floor: middle, half across, half down
PLAY = (8, 128, 176, 280)                        # the playground's bark: x0, y0, x1, y1
SWING_X = (40, 64, 88)                           # the swings, where they hang
SWING_FOOT = 178                                 # the swing set's feet (and where a swinger's feet are, at rest: 3 less)
SEESAW = (62, 242)                               # the seesaw's pivot (its foot)
ROUND = (130, 240, 22)                           # the roundabout: middle, radius
SLIDE = (154, 218)                               # the slide's foot (its bottom row's middle)
LOBES = ((446, 106, 72, 40), (394, 136, 32, 18))  # the pond: the main water, the bay
ISLAND = (400, 96, 16, 8)
JETTY = (488, 508, 112, 160)                     # x0, x1, its end (y), its foot on the bank (y)
OAK = (262, 98)
KITES = (214, 148)                               # the kites' stand (its foot)
FLAG = (310, 136)
CART = (378, 263)
BEDS = ((204, 257, 20, 7), (326, 257, 20, 7), (392, 168, 18, 8))
SANDPIT = (12, 200, 48, 224)
WORN = ((130, 262, 26), (160, 222, 12), (62, 256, 30), (150, 196, 10), (64, 192, 34))   # bark trodden to earth: x, y, radius
RIDER = (96, 208)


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
    T['sheets'] = {}

    def put(draw_, over=None, shadow=False, edge=True, snow=True, fine=None):
        """mc.put / mc.put_over for a scene with no walls; `fine` is laid on after the outline (a bare tree's twigs)."""
        t = Cv(W, H)
        draw_(t)
        a = np.pad(t.a, ((1, 1), (1, 1), (0, 0)))
        a = (mc.outline(a) if edge else a)[1:-1, 1:-1]
        if fine is not None:
            S.lay(mc, a, fine[0], fine[1], fine[2])
        if snowy and snow:
            a = S.snow(mc, a)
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

    def stand(cv, x, y, over=None, sh=True, block=True, k=0.3, bw=None):
        if sh:
            shadow(x + 2, y + 1, cv.w * 0.45, 2.2, k, seed=x + y)
        put(at(cv, x, y), over=y if over is None else over)
        if block:
            hw = (bw if bw is not None else cv.w) // 2
            mc.block(x - hw + 1, y - min(cv.h, 10), x + hw - 1, y)

    ctx = dict(put=put, at=at, shadow=shadow, stand=stand)
    water = draw_ground(mc, L)
    draw_road(mc)
    draw_back(mc, L, ctx)
    draw_pond(mc, L, ctx, water)
    draw_playground(mc, L, ctx)
    draw_bandstand(mc, L, ctx)
    draw_plaza(mc, L, ctx)
    draw_trees(mc, L, ctx)
    draw_things(mc, L, ctx)
    draw_front(mc, L, ctx)
    mc.occluders.sort(key=lambda o: o[1]['z'])
    T['busLane'] = BUS_LANE
    T['status'] = 'At the park'
    T['bg'] = 'var(--park-bg, #2e4a26)'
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


PATHS = (
    ((266, 300), (266, 262)),                                                         # in from the gate
    ((206, 236), (180, 240), (156, 246)),                                             # out to the playground
    ((214, 210), (184, 178), (140, 140), (106, 122), (84, 118)),                      # up to the bandstand's steps
    ((266, 198), (264, 160), (262, 116)),                                             # up the middle to the oak's bench
    ((316, 206), (346, 178), (352, 140), (352, 100), (356, 62)),                      # up the pond's west side
    ((326, 236), (372, 214), (420, 196), (468, 182), (498, 170), (498, 158)),         # out to the jetty
    ((468, 182), (518, 190)),                                                         # on round the picnic tables
    ((116, 72), (170, 60), (240, 58), (300, 58), (356, 62), (420, 54), (518, 54)),     # along the top
    ((420, 196), (418, 240), (414, 282)),                                             # down by the cart
)
PATH_W = 6.5


def path_d(xs, ys):
    """The distance to the nearest path, for every dot (numpy arrays of x and y), in the ground's proportions."""
    best = np.full(xs.shape, 99.0)
    for pts in PATHS:
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            dx, dy = bx - ax, by - ay
            t = np.clip(((xs - ax) * dx + (ys - ay) * dy) / (dx * dx + dy * dy), 0, 1)
            d = np.hypot(xs - ax - t * dx, (ys - ay - t * dy) * 1.3)
            best = np.minimum(best, d)
    return best


def draw_ground(mc, L):
    """The lawns, mown in stripes, in the season's colours; the gravel paths, pale, their edges softened by the grass;
    the playground's bark; the flower beds. Returns the pond's water mask (painted later)."""
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = base.a
    season = S.season(mc)
    snowy = season == 'snow'
    tile = mc.grass_tile()
    greens = list(mc.GREENS)
    a[..., 3] = 255
    ys, xs = np.mgrid[0:H, 0:W]
    pd = path_d(xs.astype(float), ys.astype(float))
    water = np.zeros((H, W), bool)
    gravel = [rgb(c) for c in ('#9a907c', '#b4aa94', '#c8bea8', '#d8cfba', '#e6dec8')]
    if snowy:
        gravel = [rgb(c) for c in ('#a8b2c0', '#c0cad6', '#d6dee8', '#e6ecf4', '#f2f6fa')]
    bark = [rgb(c) for c in ('#4a2c18', '#6a3e22', '#8a5430', '#a86a3a', '#c48450')]
    px0, py0, px1, py1 = PLAY
    lawn = np.zeros((H, W), bool)
    for y in range(0, WALK[0]):
        for x in range(W):
            i = tile[y % 32][x % 32]
            lump = noise(x, y, 18, 701) + noise(x, y, 6, 702) * 0.3
            k = i + (1 if lump > 0.45 else -1 if lump < -0.5 else 0)
            # mown stripes, wide bands running across the big lawns
            if not snowy and ((x + y // 2) // 14) % 2 == 0:
                k += 1 if season != 'winter' else 0
            k = max(0, min(4, k))
            col = greens[k]
            if not snowy and hsh(x, y, 703) % 53 == 0:
                col = mix(col, rgb('#f6f2d8'), 0.6) if season in ('summer', 'spring') else col      # a daisy in the grass
            d = pd[y, x]
            edge = PATH_W + noise(x, y, 5, 704) * 1.2
            if d < edge:
                h = hsh(x, y, 705)
                g = 2 + (h % 3) - 1
                if (x * 3 + y * 5) % 7 == 0 and h % 2:
                    g = 4                                                    # a pale stone
                elif h % 11 == 0:
                    g = 0
                if d > edge - 1.4:
                    g = max(0, g - 1)                                        # its edge, trodden into the grass
                col = gravel[g]
                if d > edge - 0.8:
                    col = mix(col, greens[1], 0.5)
                if snowy and h % 5 == 0:
                    col = rgb('#ffffff')
            else:
                lawn[y, x] = True
            # the playground's bark chips, inside a log edging
            inside = px0 <= x <= px1 and py0 <= y <= py1
            if inside:
                rr = min(x - px0, px1 - x, y - py0, py1 - y)
                if rr <= 2:
                    seg = (x // 9 if (y - py0 <= 2 or py1 - y <= 2) else y // 9)
                    col = rgb('#8a6440') if rr == 0 else rgb('#6a4a2c') if rr == 1 else rgb('#4a3020')
                    if seg % 2 == 0 and rr == 0:
                        col = rgb('#a87a50')
                    if snowy and rr == 0:
                        col = rgb('#f4f8fc')
                else:
                    h = hsh(x // 2, y, 706)
                    k = 1 + h % 3
                    if hsh(x, y, 707) % 7 == 0:
                        k = 4
                    elif hsh(x, y, 708) % 9 == 0:
                        k = 0
                    patch = noise(x, y, 22, 712) + noise(x, y, 9, 713) * 0.4
                    if patch > 0.42 and k > 0:
                        k -= 1                                               # damp chips, darker
                    elif patch < -0.5 and k < 4:
                        k += 1                                               # dry chips, sun-bleached
                    col = bark[k]
                    worn = min(((x - wx) / wr) ** 2 + ((y - wy) / (wr * 0.45)) ** 2 for wx, wy, wr in WORN)
                    if worn < 1 and hsh(x, y, 714) % 3:
                        col = mix(col, rgb('#6a5238'), 0.6 * (1 - worn))     # trodden down to the earth
                    if snowy:
                        col = rgb('#eef3fa') if hsh(x, y, 709) % 11 else rgb('#cfd8e4')
                        if worn < 0.6:
                            col = rgb('#dfe6ee')
                    elif season == 'winter':
                        col = shade(col, 0.08)
                lawn[y, x] = False
            a[y, x, :3] = col
            if in_pond(x, y) > 0:
                water[y, x] = True
    # the flower beds, laid out in patterns
    for k, bed in enumerate(BEDS):
        flower_bed(mc, bed, season, k)
        cx, cy, rx, ry = bed
        lawn[int(cy - ry) - 2:int(cy + ry) + 3, int(cx - rx) - 2:int(cx + rx) + 3] = False
        mc.block(int(cx - rx) + 1, int(cy - ry), int(cx + rx) - 1, int(cy + ry))
    lawn &= ~water
    L['_lawn'] = lawn
    return water


def flower_bed(mc, bed, season, k):
    """A formal bed: an oval of dark earth inside a clipped box edging, its flowers set in rings (tulips in the spring,
    begonias and salvias in the summer, chrysanthemums in the fall; in winter bare earth, mulched, the box still green;
    snow over it all in the snow)."""
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    hsh, noise = mc.hsh, mc.noise
    cx, cy, rx, ry = bed
    earth = [rgb(c) for c in ('#2a1c14', '#3a281c', '#4a3424')]
    box = [rgb(c) for c in ('#1f4a26', '#2a6030', '#3a7a3a', '#55963e')]
    rings = dict(spring=(('#e8343a', '#ff7a6a', '#a81c20'), ('#f6d21c', '#fff07a', '#c8a010'), ('#f4f1e6', '#ffffff', '#c8c2b0')),
                 summer=(('#e83a7a', '#ff86b0', '#a81c50'), ('#f4f1e6', '#ffffff', '#c8c2b0'), ('#c8342a', '#f0604a', '#8a1e18')),
                 fall=(('#e8781c', '#ffa84a', '#a84a10'), ('#c8a020', '#f0d050', '#8a6a10'), ('#8a2a2a', '#b84a3a', '#5a1414')))
    cols = rings.get(season)
    if k % 2 and cols:
        cols = (cols[1], cols[0], cols[2])
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
            if d > 1.0:
                continue
            if d > 0.82:                                                       # the box edging, clipped: lit at the top
                v = (y - cy) / ry
                col = box[3] if v < -0.4 else box[2] if v < 0.3 else box[1]
                if hsh(x, y, 720) % 5 == 0:
                    col = box[0]
                if season == 'snow':
                    col = rgb('#f4f8fc') if v < 0.2 else rgb('#c4d0e0')
                base.px(x, y, col)
                continue
            col = earth[hsh(x, y, 721) % 3]
            if cols:
                ring = cols[0] if d < 0.3 else cols[1] if d < 0.58 else cols[2]
                if (x + y * 2) % 3 == 0 or ((x * 2 + y) % 3 == 0 and hsh(x, y, 722) % 2):
                    col = rgb(ring[0]) if (x + y) % 2 else rgb(ring[1])
                    if hsh(x, y, 723) % 4 == 0:
                        col = rgb(ring[2])
                elif (x + y) % 3 == 1:
                    col = rgb('#2f6a34') if hsh(x, y, 724) % 2 else rgb('#3f8a3c')     # their leaves
            elif season == 'winter':
                col = rgb('#5a3e28') if hsh(x, y, 725) % 3 else rgb('#7a5638')    # bark mulch
                if hsh(x, y, 726) % 23 == 0:
                    col = rgb('#7a4ab0')                                       # a winter pansy or two
            else:
                col = rgb('#eef3fa') if hsh(x, y, 727) % 4 else rgb('#c8d4e2')
            base.px(x, y, col)
    for x in range(int(cx - rx) + 2, int(cx + rx) - 1):                        # its shade on the grass below
        y = int(cy + ry) + 1
        cur = base.get(x, y)
        if cur:
            base.px(x, y, mix(cur, (14, 22, 30), 0.25))


def draw_road(mc):
    """The pavement along the bottom, its kerb, and the road the bus comes along."""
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
    for gx_ in (70, 450):                                                  # drains in the gutter
        for y in range(ROAD[0], ROAD[0] + 5):
            for x in range(gx_, gx_ + 14):
                edge = x in (gx_, gx_ + 13) or y in (ROAD[0], ROAD[0] + 4)
                a[y, x, :3] = rgb('#2a2b30') if edge else rgb('#56585e') if (x - gx_) % 2 else rgb('#16171b')
    for y in range(WALK[1] - 4, WALK[1] + 1):                              # the studded slabs where the bus's door opens
        for x in range(fx - 12, fx + 13):
            a[y, x, :3] = rgb('#c8a870') if (x + y) % 2 else rgb('#b0925c')
            if x in (fx - 12, fx + 12):
                a[y, x, :3] = rgb('#8f8b82')


# ══════════ the back: the town over the hedge, the trees along it, the hedge ══════════

def draw_back(mc, L, ctx):
    """Along the top: the roofs of the town beyond (slate, brick chimneys, a church's spire), the park's boundary trees,
    a clipped yew hedge at their feet; clipped hedges down both sides."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    put = ctx['put']
    season = S.season(mc)
    snowy = season == 'snow'

    def town(c):
        slate = [rgb(x) for x in ('#3a3e4a', '#4a505e', '#5a6272', '#6e7688')]
        brick = Mat('#8a4a34', hi='#b06a4a', lo='#5a2e20')
        x = -6
        k = 0
        while x < W:
            w = 34 + hsh(k, 1, 760) % 20
            top = 2 + hsh(k, 2, 760) % 6
            for y in range(top, 22):
                for xx in range(x, x + w):
                    u = (xx - x) / w
                    col = slate[3] if y == top else slate[2] if u < 0.5 else slate[1]
                    if (y - top) % 3 == 2:
                        col = slate[0]
                    if snowy and (y - top) < 5 and hsh(xx, y, 761) % 4:
                        col = rgb('#eef3fa')
                    c.px(xx, y, col)
            for ch in range(1 + hsh(k, 3, 760) % 2):                            # chimneys
                cx = x + 6 + hsh(k, 4 + ch, 760) % (w - 12)
                c.part(mc.rows(cx, top - 7, cx + 4, top + 1), brick, hi='l', lo='r')
                c.rect(cx - 1, top - 8, cx + 5, top - 7, rgb('#4a2a1e'))
                c.rect(cx + 1, top - 10, cx + 1, top - 9, rgb('#b06a3a')); c.rect(cx + 3, top - 10, cx + 3, top - 9, rgb('#b06a3a'))
            x += w
            k += 1
        # the church's spire, rising over the roofs
        sx = 404
        for y in range(0, 22):
            half = 1 + y * 0.32
            for xx in range(int(round(sx - half)), int(round(sx + half)) + 1):
                c.px(xx, y, rgb('#7a8a8a') if xx <= sx else rgb('#4e5a5c'))
        c.part(mc.rows(sx - 8, 16, sx + 8, 30), Mat('#a89a80', hi='#cec2a6', lo='#76694e'), hi='l', lo='r')
        c.rect(sx - 1, 20, sx + 1, 24, rgb('#2a2a30'))
    put(town, edge=False, snow=False)

    # the boundary trees: a row of them along the top, cut off by the edge of the picture
    for k, (x, kind, var) in enumerate(((30, 'maple', 1), (120, 'oak', 2), (196, 'maple', 3), (330, 'maple', 1), (390, 'maple', 4),
                                        (460, 'oak', 3), (520, 'maple', 2), (262, 'maple', 2))):
        tr, sh, fine = S.tree(mc, kind, var)
        fy = HEDGE_Y - 2
        ox, oy = x - tr.w // 2, fy - tr.h + 1
        put(lambda c, tr=tr, ox=ox, oy=oy: c.paste(tr, ox, oy), fine=(fine, ox, oy) if fine is not None else None)

    # the yew hedge along the back, clipped flat, its top seen from above
    yew = [rgb(x) for x in ('#14301e', '#1c4228', '#245432', '#2e683c', '#3c7e48')]

    def hedge(c):
        for x in range(W):
            top = 30 + round(math.sin(x / 23.0) * 0.8)
            for y in range(top, HEDGE_Y + 1):
                v = (y - top) / (HEDGE_Y - top)
                lump = noise(x, y, 4, 765) * 0.8
                k = 4 if y == top else 3 if y < top + 4 else 2 if v < 0.6 else 1
                k = max(0, min(4, k + round(lump)))
                if y >= HEDGE_Y - 1:
                    k = 0
                c.px(x, y, yew[k])
        if snowy:
            for x in range(W):
                top = 30 + round(math.sin(x / 23.0) * 0.8)
                for y in range(top, top + 4):
                    c.px(x, y, rgb('#f4f8fc') if y < top + 3 else rgb('#c4d0e0'))
    put(hedge, edge=False, snow=False)
    a = base.a
    for x in range(W):                                                       # its shade on the grass
        for y in range(HEDGE_Y + 1, HEDGE_Y + 5):
            a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (14, 22, 30), 0.34 - 0.08 * (y - HEDGE_Y - 1))

    # clipped hedges down both sides, in front of whoever walks by them
    def sides(c):
        for (x0, x1) in ((0, 7), (W - 8, W - 1)):
            for y in range(HEDGE_Y - 4, FENCE_Y):
                for x in range(x0, x1 + 1):
                    u = (x - x0) / 7
                    lump = noise(x, y, 4, 766) * 0.8
                    k = 3 if u < 0.3 else 2 if u < 0.7 else 1
                    if x0 > 0:
                        k = 3 if u < 0.15 else 2 if u < 0.5 else 1
                    k = max(0, min(4, k + round(lump)))
                    c.px(x, y, yew[k])
    put(sides, over=FENCE_Y, snow=True)
    mc.block(0, HEDGE_Y - 4, 9, FENCE_Y)
    mc.block(W - 10, HEDGE_Y - 4, W - 1, FENCE_Y)


# ══════════ the duck pond ══════════

def draw_pond(mc, L, ctx, water):
    """The water (dark in the middle, clearer toward the edges, the sky in it, the bank's shade along the north side),
    a coping of pale stone round it, reeds and cattails along the west and north, lilies; the island with its willow and
    duck house; the wooden jetty out over the water. In the cold the edge freezes (thick in the snow)."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    season = S.season(mc)
    snowy = season == 'snow'
    cold = season in ('winter', 'snow')
    a = base.a
    deep = dict(summer=('#1a3e46', '#224e56', '#2c6066', '#3a7476', '#50888a', '#86b8b6'),
                spring=('#1c4442', '#24544e', '#30665c', '#40786c', '#568c7e', '#8abcac'),
                fall=('#183844', '#1e4650', '#28565e', '#34686e', '#487c7e', '#7aaaa8'),
                winter=('#183442', '#1e404e', '#284e5c', '#345e6c', '#4a7480', '#7ea4b0'))
    wc = [rgb(c) for c in deep.get(season if not cold else 'winter', deep['summer'])]
    ice = [rgb(c) for c in ('#9ab4c8', '#b8cedc', '#d2e2ec', '#e8f2f8', '#ffffff')]
    ys, xs = np.nonzero(water)
    by0, by1, bx0, bx1 = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
    band = 0.24 if season == 'winter' else 0.42 if snowy else 0
    for y, x in zip(ys, xs):
        d = in_pond(x, y)
        k = 0 if d > 0.7 else 1 if d > 0.4 else 2 if d > 0.16 else 3
        n = noise(x, y, 14, 740)
        if n > 0.4 and k > 0:
            k -= 1
        col = wc[k]
        above = sum(1 for dy in range(1, 5) if y - dy >= 0 and not water[y - dy, x])
        if above:
            col = shade(col, 0.1 * above)
        if (hsh(x // 6, y, 741) % 19 == 0) and noise(x, y, 8, 742) > 0.1:
            col = wc[4] if hsh(x, y, 743) % 3 else wc[5]
        if band and d < band + noise(x, y, 5, 744) * 0.06:
            v = d / band
            col = ice[3 if v < 0.5 else 2] if (x + y * 3) % 7 else ice[1]
            if snowy and v < 0.7 and hsh(x, y, 745) % 3:
                col = ice[4]
            if (x - y * 2) % 23 == 0:
                col = ice[0]                                                   # a crack in the ice
        a[y, x, :3] = col
    # the coping: pale stone all round the water, moss and grass between
    st = [rgb(c) for c in ('#6e6858', '#8a8472', '#a8a290', '#c4bea8', '#dcd6c2')]
    near = np.zeros_like(water)
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            if dx * dx / 9 + dy * dy / 9 <= 1:
                near |= np.roll(np.roll(water, dy, 0), dx, 1)
    edge = near & ~water
    for y, x in zip(*np.nonzero(edge)):
        h = hsh(x // 6, y // 3, 750)
        u, v = (x % 6) / 6, (y % 3) / 3
        kk = 4 if (u < 0.3 and v < 0.5) else 3 if u + v < 1.0 else 2
        if u > 0.83 or v > 0.67:
            kk = 1
        col = st[max(0, kk - (h % 2))]
        if snowy and v < 0.6:
            col = rgb('#eef3fa')
        a[y, x, :3] = col
    # lilies (not in the cold)
    if not cold:
        n = dict(summer=12, spring=6, fall=8)[season]
        pad_ = [rgb(c) for c in (('#2a5a26', '#3a7430', '#52903c', '#6ea84a') if season != 'fall' else ('#5a5a22', '#7a7a2a', '#9a8a34', '#b8a040'))]
        spots = ((396, 82), (380, 120), (406, 150), (500, 124), (512, 106), (420, 74), (470, 136), (374, 102), (488, 70), (504, 138), (392, 132), (460, 70))
        for k, (lx, ly) in enumerate(spots[:n]):
            rr = 3 + hsh(k, 1, 780) % 2
            for y in range(ly - rr, ly + rr + 1):
                for x in range(lx - rr * 2, lx + rr * 2 + 1):
                    dd = ((x - lx) / (rr * 1.7)) ** 2 + ((y - ly) / rr) ** 2 * 1.1
                    notch = x > lx and abs(y - ly) <= (x - lx) * 0.35
                    if dd < 1 and not notch and water[y, x]:
                        col = pad_[3 if dd < 0.3 and x < lx else 2 if (x - lx) + (y - ly) * 2 < 0 else 1]
                        if dd > 0.7:
                            col = pad_[0] if y > ly else pad_[1]
                        a[y, x, :3] = col
            if season == 'summer' and k % 3 == 0:
                fc = rgb('#f4b8cc') if k % 2 else rgb('#fbf4ea')
                for (fx, fy) in ((0, -1), (-1, 0), (1, 0), (0, 0)):
                    a[ly + fy, lx - 2 + fx, :3] = fc
                a[ly, lx - 2, :3] = rgb('#f2c230')
    if season == 'fall':
        for k in range(60):
            x, y = bx0 + hsh(k, 1, 791) % (bx1 - bx0), by0 + hsh(k, 2, 791) % (by1 - by0)
            if water[y, x] and water[y, x + 1]:
                cl = rgb(('#c8601e', '#e8902a', '#f6c03c', '#a84a18')[k % 4])
                a[y, x, :3] = cl; a[y, x + 1, :3] = shade(cl, 0.2)
    # the island: grass and stones, the duck house, the willow
    ix, iy, irx, iry = ISLAND
    greens = list(mc.GREENS)
    for y in range(iy - iry - 1, iy + iry + 2):
        for x in range(ix - irx - 1, ix + irx + 2):
            d = ((x - ix) / irx) ** 2 + ((y - iy) / iry) ** 2
            if d < 1:
                col = greens[3 if (x - ix) + (y - iy) * 2 < -4 else 2 if d < 0.6 else 1]
                if d > 0.7:
                    col = st[2] if (x + y) % 3 else st[1]
                    if snowy:
                        col = rgb('#eef3fa')
                a[y, x, :3] = col
    dh = art.duck_house()
    put(at(dh, ix - 8, iy + 4))
    L['things']['duckhouse'] = [ix - 8 - dh.w // 2, iy + 4 - dh.h + 1, dh.w, dh.h]
    wl = art.willow(season, var=1)
    shadow(ix + 4, iy + 2, 20, 4, 0.28, seed=792)
    ox, oy = ix + 6 - wl.w // 2, iy + 3 - wl.h + 1
    put(lambda c: c.paste(wl, ox, oy), over=iy + 3, fine=(wl.fine, ox, oy))
    # the reeds along the west and north shores, and by the island
    for k, (x, y) in enumerate(((376, 96), (370, 112), (372, 126), (386, 84), (412, 72), (434, 68), (366, 142), (382, 152), (512, 84),
                                (516, 104), (388, 102), (414, 102))):
        rd = art.reeds(seed=k, tall=13 + hsh(k, 1, 795) % 6, cattails=k % 3 != 2)
        S.wither(mc, rd, seed=k, kind='plant')
        put(at(rd, x, y), over=y)
    # the jetty: planks across on two stringers, posts down into the water, a rail along one side
    x0, x1, yend, yfoot = JETTY
    wd = Mat('#8a6a48', hi='#b08e68', lo='#5a4430')

    def jetty(c):
        for y in range(yend, yfoot + 1):
            for x in range(x0, x1 + 1):
                col = wd.base if (y - yend) % 4 else wd.lo
                if (y - yend) % 4 == 1:
                    col = mix(wd.base, wd.hi, 0.45)
                if x in (x0, x1):
                    col = wd.lo if x == x1 else wd.hi
                if hsh(x // 6, y // 4, 796) % 7 == 0 and (x - x0) % 6 == 0:
                    col = shade(col, 0.2)
                if snowy and (y - yend) % 4 and hsh(x, y, 797) % 3:
                    col = rgb('#eef3fa')
                c.px(x, y, col)
        for y in range(yend - 4, yend):                                       # its end, the planks' ends seen
            for x in range(x0, x1 + 1):
                c.px(x, y, wd.base if y > yend - 3 else wd.hi)
        for x in range(x0, x1 + 1):                                            # its front face over the water at the end
            pass
        for (px_, py_) in ((x0 - 1, yend + 2), (x1 - 1, yend + 2), (x0 - 1, yend + 22), (x1 - 1, yend + 22)):
            c.part(mc.rows(px_, py_ - 6, px_ + 2, py_ + 3), Mat('#5a4430', hi='#7a5e44', lo='#3a2a1e'), hi='l', lo='r')
    put(jetty)
    a = base.a
    for y in range(yend, yfoot):                                              # its shade on the water, to the right
        for x in (x1 + 1, x1 + 2, x1 + 3):
            if water[y, x]:
                a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (8, 18, 24), 0.4 if x == x1 + 1 else 0.22)
    for x in range(x0, x1 + 1):
        for y in (yend - 5, yend - 6):
            if water[y, x]:
                a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (8, 18, 24), 0.2)
    # a rowing boat tied up by the jetty (in the water the rest of the year; hauled out on the bank in the cold)
    if not cold:
        bt = boat(mc)
        put(at(bt, x0 - 24, yend + 22))
        art.line(base, x0, yend + 12, x0 - 6, yend + 14, rgb('#c8b088'))
    T = L['things']
    T['jetty'] = [x0, yend - 4, x1 - x0 + 1, yfoot - yend + 4]
    # where the water is (for the page: a click on it throws bread), and the ducks' loops
    spans = []
    open_ = water.copy()
    open_[yend - 6:yfoot + 1, x0 - 2:x1 + 4] = False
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
    EXTRA['ducks'] = art.ducks_sheet().a
    T['sheets']['ducks'] = dict(cell=list(art.DUCK), swan=[art.DUCK[0] * 2, 0, 36, 28])
    EXTRA['pigeon'] = art.pigeon_sheet().a
    T['sheets']['pigeon'] = list(art.PIGEON)
    # the pond is walked round, not into: everything but the jetty
    for y in range(by0, by1 + 1, 3):
        bnd = water[y:y + 3].any(axis=0)
        xs_ = np.nonzero(bnd)[0]
        if not len(xs_):
            continue
        runs, s = [], xs_[0]
        for i in range(1, len(xs_) + 1):
            if i == len(xs_) or xs_[i] != xs_[i - 1] + 1:
                runs.append((s, xs_[i - 1]))
                s = xs_[i] if i < len(xs_) else s
        for (s, e) in runs:
            pieces = [(s, e)]
            if yend - 8 <= y <= yfoot:
                pieces = [q for p0, p1 in pieces for q in ((p0, min(p1, x0 - 11)), (max(p0, x1 + 11), p1)) if q[0] <= q[1]]
            for p0, p1 in pieces:
                if p1 - p0 >= 2:
                    mc.block(int(p0) + 6, y, int(p1) - 6, min(y + 2, by1))
    mc.block(x0 - 12, yend - 14, x1 + 12, yend - 6)                           # (off the jetty's end)
    mc.block(ix - irx, iy - iry, ix + irx, iy + iry)


def boat(mc):
    """A little rowing boat on the water, seen from above and in front, bow to the right: white gunwale, varnished
    inside with two thwarts and a pair of oars, green planks down its side."""
    rgb, Mat, Cv = mc.rgb, mc.Mat, mc.Cv
    c = Cv(40, 16)
    for y in range(2, 13):
        for x in range(1, 39):
            dx, dy = (x - 19.5) / 19, (y - 7) / 5.5
            if dx * dx * (1 if dx < 0 else 1.6) + dy * dy > 1:
                continue
            ring = dx * dx * (1 if dx < 0 else 1.6) + dy * dy
            col = rgb('#9a6a40') if ring < 0.55 else rgb('#f2efe6') if ring < 0.75 else rgb('#2e6a44')
            if ring >= 0.75 and dy > 0.2:
                col = rgb('#1e4a30')
            if ring < 0.55 and (x % 9 in (4, 5)):
                col = rgb('#7a5230')                                          # the thwarts
            c.px(x, y, col)
    for x in range(8, 30):
        c.px(x, 6 + (x % 7 == 0), rgb('#c8a070'))                              # an oar along it
    c.rect(1, 13, 37, 13, rgb('#183238'))
    return c


# the ducks' loops through the water (each duck follows one, at its own pace): the page and the server share these
# through the layout (client/src/basement/park-logic.ts). Kept well out from the edge (it freezes in winter).
LANES = [
    [(428, 84), (456, 78), (476, 90), (474, 116), (452, 130), (432, 124), (434, 104)],
    [(436, 96), (460, 88), (468, 108), (450, 120), (432, 112)],
    [(434, 90), (448, 80), (470, 96), (462, 122), (440, 128), (434, 116)],
    [(440, 104), (456, 92), (472, 104), (460, 124), (436, 122)],
]


def lane_ok():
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
                if in_pond(x, y) < 0.35 or in_pond(x - 8, y) < 0.2 or in_pond(x + 8, y) < 0.2:
                    bad.append((li, i, round(x), round(y)))
                ix, iy, irx, iry = ISLAND
                if ((x - ix) / (irx + 10)) ** 2 + ((y - iy) / (iry + 7)) ** 2 < 1:
                    bad.append((li, i, round(x), round(y)))
    if bad:
        seen = {}
        for li, i, x, y in bad:
            seen.setdefault((li, i), (x, y))
        raise SystemExit('park: duck lanes out of the water: %s' % ', '.join('lane %d after point %d at %s' % (k[0], k[1], v) for k, v in seen.items()))


# ══════════ the playground ══════════

def draw_playground(mc, L, ctx):
    """The swing set (its seats are the page's), the slide, the seesaw's pivot (its plank is the page's), the
    roundabout's base and shadow (its top is the page's)."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    # the swing set
    span = SWING_X[-1] - SWING_X[0] + 48
    fr = art.swing_frame(span, tall=56)
    fx0 = SWING_X[0] - 24 - 13
    shadow((SWING_X[0] + SWING_X[-1]) / 2 + 3, SWING_FOOT + 1, span * 0.62, 3, 0.24, seed=800)
    for sx in (SWING_X if S.season(mc) != 'snow' else ()):                    # the hollows scuffed under each swing
        for y in range(SWING_FOOT - 6, SWING_FOOT + 2):
            for x in range(sx - 7, sx + 8):
                d = ((x - sx) / 7) ** 2 + ((y - SWING_FOOT + 2) / 4) ** 2
                if d < 1 and base.get(x, y):
                    base.px(x, y, mix(base.get(x, y), (40, 24, 14), 0.35 * (1 - d)))
    put(lambda c: c.paste(fr, fx0, SWING_FOOT - fr.h + 1), over=SWING_FOOT)
    top = SWING_FOOT - 56 + 4
    for ax in (fx0 + 13, fx0 + 13 + span):
        mc.block(ax - 12, SWING_FOOT - 4, ax - 9, SWING_FOOT)
        mc.block(ax + 9, SWING_FOOT - 4, ax + 12, SWING_FOOT)
    T['swings'] = []
    for sx in SWING_X:
        T['swings'].append(dict(seat=len(L['seats']), pivot=[sx, top + 1], rest=SWING_FOOT - 3))
        L['seats'].append(dict(x=sx, y=SWING_FOOT - 3, ax=sx, ay=SWING_FOOT + 14, pose='front', flip=False, hit=[sx - 10, SWING_FOOT - 40, 20, 40]))
    mc.block(SWING_X[0] - 8, SWING_FOOT - 10, SWING_X[-1] + 8, SWING_FOOT - 5)
    EXTRA['swingseat'] = art.swing_seat().a
    # the slide
    sl = art.slide()
    sx, sy = SLIDE
    shadow(sx + 3, sy + 1, 14, 3, 0.28, seed=801)
    put(lambda c: c.paste(sl, sx - art.SLIDE_FOOT[0], sy - art.SLIDE_FOOT[1] + 3), over=sy)
    ox, oy = sx - art.SLIDE_FOOT[0], sy - art.SLIDE_FOOT[1] + 3
    mc.block(ox + 4, oy + 18, ox + 26, sy - 2)
    T['slide'] = dict(box=[ox, oy, sl.w, sl.h], top=[ox + 15, oy + 26], foot=[sx, sy + 6], ladder=[ox + 15, oy + 34])
    # the seesaw's pivot
    px_, py_ = SEESAW
    sb = art.seesaw_base()
    shadow(px_ + 2, py_ + 1, 34, 2.5, 0.22, seed=802)
    put(at(sb, px_, py_ + 3))
    mc.block(px_ - 6, py_ - 6, px_ + 6, py_)
    sheet = art.seesaw_sheet(9, 72)
    EXTRA['seesaw'] = sheet.a
    T['sheets']['seesaw'] = [72, 24, 9]
    T['seesaw'] = dict(pivot=[px_, py_ - 9])                                # (scenery: nobody sits on it)
    mc.block(px_ - 34, py_ - 4, px_ - 20, py_)
    mc.block(px_ + 20, py_ - 4, px_ + 34, py_)
    # the roundabout: its shadow and the ring it turns on (the top is the page's)
    rx_, ry_, R = ROUND
    K = 0.42
    for y in range(int(ry_ - R * K) - 1, int(ry_ + R * K) + 6):
        for x in range(rx_ - R - 2, rx_ + R + 6):
            d = ((x - rx_ - 3) / (R + 2)) ** 2 + ((y - ry_ - 4) / (R * K + 2)) ** 2
            if d < 1 and base.get(x, y):
                base.px(x, y, mix(base.get(x, y), (20, 14, 10), 0.4 * (1 - d * 0.5)))
    rs, dims = art.roundabout_sheet(12, R)
    EXTRA['roundabout'] = rs.a
    T['sheets']['roundabout'] = list(dims)
    T['round'] = dict(c=[rx_, ry_], r=R, k=K)                               # (scenery: nobody stands on it)
    mc.block(rx_ - R + 3, ry_ - 9, rx_ + R - 3, ry_ - 6)
    T['round']['box'] = [rx_ - R - 2, ry_ - 20, 2 * R + 4, 32]


# ══════════ the bandstand ══════════

def draw_bandstand(mc, L, ctx):
    """The bandstand, top left: a raised octagonal floor of boards on a brick plinth with a lattice skirt, steps up at the
    front, cast-iron columns at its corners with a railing between them, and a roof of green copper rising to a lantern
    and a weathervane; fretwork under the eaves, and a string of lights round them. The floor and the back are on the
    picture; the roof, the front columns and the front rail are in front of whoever stands on it."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    hsh, noise = mc.hsh, mc.noise
    put, shadow = ctx['put'], ctx['shadow']
    season = S.season(mc)
    snowy = season == 'snow'
    cx, cy, rx, ry = BAND
    T = L['things']
    floor = Mat('#b08a5c', hi='#d4ae7e', lo='#7a5c3a')
    brick = Mat('#9a4a34', hi='#c06a4a', lo='#6a2e20')
    white = Mat('#e8e4d8', hi='#ffffff', lo='#a8a294')
    copper = [rgb(c) for c in ('#2a5a52', '#3a7a6a', '#4e947e', '#6ab096', '#90cab0')]
    POST_H = 46
    angs = [math.pi * (k + 0.5) / 4 for k in range(8)]
    pts = [(cx + math.cos(a) * rx, cy + math.sin(a) * ry) for a in angs]
    skirt = 7
    shadow(cx + 4, cy + ry + skirt + 1, rx + 4, 4, 0.3, seed=810)

    def oct_in(x, y, grow=0.0):
        return art_inside([(px + (px - cx) * grow / rx, py + (py - cy) * grow / ry) for px, py in pts], x, y)

    def back(c):
        # the plinth's face (brick, a lattice skirt in front) and the floor of boards
        for y in range(int(cy - ry) - 1, int(cy + ry) + skirt + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if oct_in(x, y):
                    v = (y - cy) / ry
                    col = floor.base if (x - int(cx - rx)) % 5 else floor.lo
                    if (x - int(cx - rx)) % 5 == 1:
                        col = mix(floor.base, floor.hi, 0.4)
                    if hsh(x // 5, y // 7, 812) % 6 == 0 and y % 7 == 0:
                        col = floor.lo
                    if snowy and hsh(x, y, 813) % 3 and v < 0.3:
                        col = rgb('#eef3fa')
                    c.px(x, y, col)
                elif oct_in(x, y - skirt) and y > cy:
                    k = y - (y - skirt)
                    face_y = y
                    col = brick.base if (face_y + (x // 6) % 2 * 2) % 4 else brick.lo
                    if (x + face_y) % 6 == 0:
                        col = rgb('#c8bca8')                                    # the lattice's diamonds
                    if not oct_in(x, y - 1):
                        col = floor.hi if not snowy else rgb('#ffffff')         # the floor's lit edge
                    elif not oct_in(x, y - 2):
                        col = floor.lo
                    c.px(x, y, col)
        # the back railing between the back columns
        for i in range(8):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % 8]
            if min(y0, y1) >= cy:
                continue
            n = int(max(abs(x1 - x0), abs(y1 - y0)))
            for j in range(n + 1):
                x, y = x0 + (x1 - x0) * j / n, y0 + (y1 - y0) * j / n
                c.px(round(x), round(y) - 12, white.hi); c.px(round(x), round(y) - 11, white.lo)
                c.px(round(x), round(y) - 4, white.base)
                if j % 3 == 0:
                    c.rect(round(x), round(y) - 10, round(x), round(y) - 5, white.base)
        # the back columns
        for (x, y) in pts:
            if y < cy:
                c.part(mc.rows(round(x) - 1, round(y) - POST_H, round(x) + 1, round(y)), white, hi='l', lo='r')
        # the ceiling under the roof, seen between the columns at the back: dark boards
        for y in range(int(cy - ry - POST_H) - 2, int(cy - ry - POST_H) + 9):
            for x in range(int(cx - rx) + 4, int(cx + rx) - 3):
                if oct_in(x, y + POST_H, 0.0):
                    c.px(x, y, rgb('#3a2a1e') if (x // 4) % 2 else rgb('#2e2018'))
    put(back)
    # the steps up at the front
    for k in range(3):
        y = int(cy + ry) + skirt - 1 + k * 3
        w = 13 + k * 2

        def step(c, y=y, w=w):
            c.part(mc.rows(cx - w, y, cx + w, y + 2), Mat('#c8bca8', hi='#ece4d0', lo='#8a7e6a'), hi='t', lo='b')
        put(step)
    mc.block(int(cx - rx) + 2, int(cy - ry) + 4, int(cx - rx) + 10, int(cy + ry) + skirt)
    mc.block(int(cx + rx) - 10, int(cy - ry) + 4, int(cx + rx) - 2, int(cy + ry) + skirt)
    mc.block(int(cx - rx) + 10, int(cy + ry), cx - 15, int(cy + ry) + skirt)
    mc.block(cx + 15, int(cy + ry), int(cx + rx) - 10, int(cy + ry) + skirt)
    mc.block(int(cx - rx) + 4, int(cy - ry) - 4, int(cx + rx) - 4, int(cy - ry) + 4)

    def front(c):
        # the front railing (with a gap at the steps), the front columns
        for i in range(8):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % 8]
            if max(y0, y1) < cy:
                continue
            n = int(max(abs(x1 - x0), abs(y1 - y0)))
            for j in range(n + 1):
                x, y = x0 + (x1 - x0) * j / n, y0 + (y1 - y0) * j / n
                if abs(x - cx) < 12 and y > cy + ry * 0.8:
                    continue                                                   # (the way in, at the steps)
                c.px(round(x), round(y) - 12, white.hi); c.px(round(x), round(y) - 11, white.lo)
                c.px(round(x), round(y) - 4, white.base)
                if j % 3 == 0:
                    c.rect(round(x), round(y) - 10, round(x), round(y) - 5, white.base)
        for (x, y) in pts:
            if y >= cy:
                c.part(mc.rows(round(x) - 1, round(y) - POST_H, round(x) + 1, round(y)), white, hi='l', lo='r')
                c.rect(round(x) - 2, round(y) - 2, round(x) + 2, round(y), white.lo)
        # the roof: eight facets of green copper rising from the eaves to a lantern, each lit as it faces the light
        # (from the top left), standing seams down them, the ridges between them pale; a white fascia and fretwork
        ey = cy - POST_H
        erx, ery, hr = rx + 7, ry + 4, 24
        apex = (cx, ey - hr)
        corners = [(cx + math.cos(a) * erx, ey + math.sin(a) * ery) for a in angs]
        mids = [(angs[i] + angs[(i + 1) % 8] + (2 * math.pi if i == 7 else 0)) / 2 for i in range(8)]
        for i in sorted(range(8), key=lambda i: math.sin(mids[i])):
            p0, p1 = corners[i], corners[(i + 1) % 8]
            light = math.cos(mids[i] - math.pi * 1.2)                          # facing the light: left and back
            k = 4 if light > 0.6 else 3 if light > 0.1 else 2 if light > -0.4 else 1 if light > -0.85 else 0
            tri = [apex, p0, p1]
            xs_ = [q[0] for q in tri]
            ys_ = [q[1] for q in tri]
            for y in range(int(min(ys_)) - 1, int(max(ys_)) + 2):
                for x in range(int(min(xs_)) - 1, int(max(xs_)) + 2):
                    if not art_inside(tri, x, y):
                        continue
                    # where across the facet (0 at p0, 1 at p1), from the line through the apex
                    den = (p1[0] - p0[0]) * (y - apex[1]) - (p1[1] - p0[1]) * (x - apex[0])
                    num = (p0[0] - apex[0]) * (y - apex[1]) - (p0[1] - apex[1]) * (x - apex[0])
                    u = num / den if abs(den) > 1e-6 else 0.5
                    col = copper[k]
                    if abs(u - 0.5) < 0.05 or abs(u - 0.25) < 0.035 or abs(u - 0.75) < 0.035:
                        col = copper[max(0, k - 1)]                            # the standing seams
                    if hsh(x, y, 815) % 23 == 0:
                        col = copper[min(4, k + 1)]                            # verdigris, a little patchy
                    if snowy and light > -0.6 and hsh(x, y, 814) % 6:
                        col = rgb('#f4f8fc') if light > 0.1 else rgb('#c8d4e2')
                    c.px(x, y, col)
            if math.sin(mids[i]) > -0.2 or True:
                for j in range(41):                                            # the ridge from the apex down to p0
                    t = j / 40
                    c.px(round(apex[0] + (p0[0] - apex[0]) * t), round(apex[1] + (p0[1] - apex[1]) * t), copper[4] if not snowy else rgb('#ffffff'))
        for i in range(8):                                                     # the fascia along the front eaves, and fretwork under it
            p0, p1 = corners[i], corners[(i + 1) % 8]
            if (p0[1] + p1[1]) / 2 < ey - 1:
                continue
            n = int(max(abs(p1[0] - p0[0]), 1))
            for j in range(n + 1):
                x, y = round(p0[0] + (p1[0] - p0[0]) * j / n), round(p0[1] + (p1[1] - p0[1]) * j / n)
                c.px(x, y, white.hi); c.px(x, y + 1, white.base); c.px(x, y + 2, white.lo)
                if j % 4 == 0:
                    c.px(x, y + 3, white.base); c.px(x, y + 4, white.lo)
                elif j % 4 in (1, 3):
                    c.px(x, y + 3, white.lo)
        # the lantern on top, and the weathervane
        lt = int(apex[1]) + 2
        c.part(mc.rows(cx - 3, lt - 6, cx + 3, lt), white, hi='tl', lo='rb')
        c.rect(cx - 1, lt - 4, cx + 1, lt - 2, rgb('#2a3a3a'))
        c.part([(lt - 10, cx, cx), (lt - 9, cx - 2, cx + 2), (lt - 8, cx - 3, cx + 3), (lt - 7, cx - 4, cx + 4)], Mat(copper[3], hi=copper[4], lo=copper[1]), hi='t', lo='b')
        c.rect(cx, lt - 16, cx, lt - 11, rgb('#2a2a30'))
        for k in range(7):
            c.px(cx - 3 + k, lt - 14, rgb('#2a2a30'))
        c.rect(cx + 2, lt - 16, cx + 4, lt - 15, rgb('#2a2a30')); c.px(cx - 4, lt - 15, rgb('#2a2a30'))    # the cockerel
    put(front, over=int(cy + ry) + 1)
    # the lights round the eaves, for the night
    ey = cy - POST_H
    for k in range(9):
        a = math.pi * (k / 8)
        x, y = cx - math.cos(a) * (rx + 7), ey + math.sin(a) * (ry + 4) + 5
        T['lamps'].append([round(x), round(y)])
    mc.light(cx, cy + 4, rx + 16, ry + 14, '#ffd890', 0.24)
    T['band'] = dict(c=[cx, cy], r=11, box=[int(cx - rx) - 6, int(cy - ry - POST_H) - 40, int(2 * rx) + 12, int(2 * ry + POST_H) + 48])
    L['stands'].append(dict(x=cx, y=cy, face='down'))


def art_inside(pts, x, y):
    px, py, hit = x + 0.5, y + 0.5, False
    for i in range(len(pts)):
        (x0, y0), (x1, y1) = pts[i], pts[i - 1]
        if (y0 > py) != (y1 > py) and px < x0 + (py - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


# ══════════ the plaza and its fountain ══════════

def draw_plaza(mc, L, ctx):
    """The plaza: granite setts laid in rings round the fountain, a kerb round it; the fountain's basin (a moulded rim of
    pale stone round the water) and its column in the middle (in front of whoever goes behind it)."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    hsh, noise = mc.hsh, mc.noise
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    season = S.season(mc)
    snowy = season == 'snow'
    cold = season in ('winter', 'snow')
    a = base.a
    pcx, pcy, prx, pry = PLAZA
    fcx, fcy, frx, fry = FOUNT
    sett = [rgb(c) for c in ('#6e6a62', '#86827a', '#9a968c', '#aeaaa0', '#c4c0b6')]
    for y in range(int(pcy - pry) - 1, int(pcy + pry) + 2):
        for x in range(int(pcx - prx) - 1, int(pcx + prx) + 2):
            d = math.sqrt(((x - pcx) / prx) ** 2 + ((y - pcy) / pry) ** 2)
            if d > 1:
                continue
            if d > 0.95:
                col = sett[4] if y < pcy else sett[1]                          # its kerb
                if (x // 5) % 2 and d > 0.97:
                    col = sett[3] if y < pcy else sett[0]
            else:
                r = math.sqrt(((x - pcx) / 1.0) ** 2 + ((y - pcy) / (pry / prx)) ** 2)
                ring = int(r / 5)
                ang = math.atan2((y - pcy) / (pry / prx), x - pcx)
                cell = int(ang * (r + 1) / 5.5)
                h = hsh(cell, ring, 830)
                col = sett[1 + h % 3]
                ru = (r % 5) / 5
                if ru < 0.2:
                    col = sett[0]                                              # the joint between the rings
                elif ru < 0.4:
                    col = tint(col, 0.06)
                if (ang * (r + 1) / 5.5) % 1 < 0.12:
                    col = sett[0]
                if snowy:
                    col = rgb('#eef3fa') if hsh(x, y, 831) % 5 else rgb('#c8d4e2')
                    if r < frx + 14:
                        col = mix(col, sett[2], 0.5)                           # swept round the fountain
            a[y, x, :3] = col
    # the basin: a moulded rim of pale stone, the water inside (iced in the cold)
    st = Mat('#c8c0ae', hi='#ece6d4', lo='#8a8270')
    wcol = [rgb(c) for c in ('#1e4a5a', '#2a6072', '#3a7a8a', '#5a9aa6', '#9acad0')]
    icec = [rgb(c) for c in ('#a8c0d0', '#c8dae6', '#e0ecf4', '#f4faff')]
    shadow(fcx + 4, fcy + fry + 2, frx + 4, 3, 0.3, seed=832)

    def basin(c):
        for y in range(int(fcy - fry) - 2, int(fcy + fry) + 6):
            for x in range(int(fcx - frx) - 2, int(fcx + frx) + 3):
                d = ((x - fcx) / frx) ** 2 + ((y - fcy) / fry) ** 2
                dd = ((x - fcx) / frx) ** 2 + ((y - fcy - 4) / fry) ** 2
                if d <= 1:
                    inner = ((x - fcx) / (frx - 3)) ** 2 + ((y - fcy) / (fry - 2)) ** 2
                    if inner <= 1:
                        if cold:
                            col = icec[2 if inner < 0.6 else 1]
                            if (x - y * 2) % 13 == 0:
                                col = icec[0]
                            if snowy and hsh(x, y, 833) % 3:
                                col = icec[3]
                        else:
                            col = wcol[1 if inner < 0.5 else 2]
                            if (y - fcy) < -fry * 0.4:
                                col = wcol[0]                                  # the rim's shade on the water
                            if hsh(x // 3, y, 834) % 9 == 0:
                                col = wcol[4]
                            if hsh(x, y, 835) % 37 == 0:
                                col = rgb('#c8a040')                           # a coin on the bottom, catching the light
                    else:
                        col = st.hi if y < fcy - fry * 0.3 else st.base
                        if inner < 1.18 and y > fcy:
                            col = st.lo                                        # the inner lip, in shade
                        if snowy and y < fcy:
                            col = rgb('#ffffff')
                    c.px(x, y, col)
                elif dd <= 1 and y > fcy:
                    col = st.base if y < fcy + fry + 2 else st.lo              # the basin's outer face
                    if (x - fcx) % 8 == 0:
                        col = shade(col, 0.12)
                    c.px(x, y, col)
    put(basin)
    col_ = art.fountain_column(season)
    put(at(col_, fcx, fcy + 2), over=fcy + 3)
    mc.block(fcx - frx + 6, fcy - fry, fcx + frx - 6, fcy + fry - 2)
    T = L['things']
    T['fountain'] = dict(c=[fcx, fcy], r=[frx, fry], top=[fcx, fcy + 2 - col_.h + 12], bowl=[fcx, fcy + 2 - col_.h + 32],
                         box=[fcx - frx - 2, fcy - 54, 2 * frx + 4, 64], z=fcy + 4)
    T['plaza'] = [pcx, pcy, prx, pry]
    # the benches round the plaza's north rim, facing the fountain (and us)
    T['benches'] = T.get('benches', [])
    for bx in (pcx - 46, pcx + 46):
        bench_at(mc, L, ctx, bx, pcy - pry + 8, 'Sit by the fountain')


def bench_at(mc, L, ctx, x, y, say, w=46):
    """A park bench with its foot at (x, y), facing us; two seats on it."""
    put, shadow = ctx['put'], ctx['shadow']
    bn = art.bench(w)
    shadow(x + 3, y + 1, w * 0.5, 2, 0.3, seed=x * 3 + y)
    put(lambda c: c.paste(bn, x - w // 2, y - bn.h + 1), over=y)
    mc.block(x - w // 2 + 2, y - 8, x + w // 2 - 2, y)
    T = L['things']
    for k, sx in enumerate((x - 11, x + 11)):
        T.setdefault('says', {})[str(len(L['seats']))] = say
        L['seats'].append(dict(x=sx, y=y - 4, ax=x - w // 2 - 12 if k == 0 else x + w // 2 + 12, ay=y - 1, pose='front', flip=False,
                               hit=[sx - 11, y - 38, 22, 38]))


# ══════════ the trees ══════════

def draw_trees(mc, L, ctx):
    """The great oak at the top of the lawn (a bench under it), a maple over the picnic tables, dogwoods by the bandstand
    and the gate (in flower in the spring), a birch by the pond, a maple at the playground's edge; under each in the
    fall, its leaves raked into a heap."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh = mc.W, mc.H, mc.hsh
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    season = S.season(mc)
    T = L['things']
    lawn = L['_lawn']
    for k, (x, y, kind, var, sz) in enumerate(((OAK[0], OAK[1], 'oak', 0, 60), (518, 252, 'maple', 2, 40), (150, 120, 'dogwood', 1, 24),
                                               (338, 80, 'birch', 2, 22))):
        tr, sh, fine = S.tree(mc, kind, var)
        shadow(x + sz * 0.3, y + 2, sz, sz * 0.18, 0.3 if season in ('summer', 'spring') else 0.2, seed=840 + k)
        ox, oy = x - tr.w // 2, y - tr.h + 1
        put(lambda c, tr=tr, ox=ox, oy=oy: c.paste(tr, ox, oy), over=y, fine=(fine, ox, oy) if fine is not None else None)
        mc.block(x - 4, y - 6, x + 4, y)
        if season == 'fall':
            heap(mc, x + (sz // 2 if k % 2 else -sz // 2), y + 12, 13 + k % 3, seed=850 + k, lawn=lawn)
        if season == 'spring' and kind == 'dogwood':
            a = base.a
            for j in range(90):
                px_, py_ = x - 34 + hsh(j, 1, 851 + k) % 68, y - 22 + hsh(j, 2, 851 + k) % 34
                if 0 <= px_ < W and 0 <= py_ < H and lawn[py_, px_]:
                    a[py_, px_, :3] = rgb('#f8d8e4') if j % 3 else rgb('#ffffff')
    if season == 'fall':                                                    # heaps raked up along the lawns' edges
        for k, (x, y, r) in enumerate(((178, 128, 12), (236, 178, 10), (298, 176, 11), (384, 198, 10), (404, 250, 11), (46, 114, 11),
                                       (500, 62, 10), (318, 150, 10))):
            heap(mc, x, y, r, seed=860 + k, lawn=lawn)
    # the fall's litter over the lawns; a few brown leaves in winter
    if season in ('fall', 'winter', 'spring'):
        a = base.a
        snapshot = a.copy()
        ok = lambda x, y: 0 <= x < W and 0 <= y < H and lawn[y, x] and tuple(snapshot[y, x, :3]) in set(tuple(int(v) for v in g) for g in mc.GREENS)
        S.litter(mc, base, ok, seed=17)


def heap(mc, x, y, r, seed=0, lawn=None):
    """A heap of raked leaves on the grass, a mound: red, orange, gold and brown, its top lit and its foot in shade,
    outlined like everything that stands up, its shadow to the lower right, a scatter of leaves round it."""
    rgb, mix, shade, hsh = mc.rgb, mc.mix, mc.shade, mc.hsh
    cols = [rgb(c) for c in ('#5a2010', '#7a2a14', '#a83a18', '#c8601e', '#e8902a', '#f6c03c')]
    base = mc.base
    ry = r * 0.62
    c = mc.Cv(mc.W, mc.H)
    for yy in range(int(y - ry) - 1, int(y + 2)):
        for xx in range(int(x - r) - 1, int(x + r) + 2):
            dx, dy = (xx - x) / r, (yy - y) / ry
            if dx * dx + dy * dy > 1 + ((hsh(xx, yy, seed) & 7) - 4) * 0.04 or yy > y:
                continue
            lit = -dx * 0.5 - dy * 0.9                                         # toward the top left
            k = 5 if lit > 0.75 else 4 if lit > 0.35 else 3 if lit > -0.05 else 2 if lit > -0.4 else 1
            h = hsh(xx, yy, seed + 1)
            if h % 4 == 0:
                k = max(0, k - 2)
            elif h % 7 == 0:
                k = min(5, k + 1)
            c.px(xx, yy, cols[k])
    for xx in range(int(x - r) + 1, int(x + r) + 4):                           # its shadow on the grass
        for yy in (int(y) + 1, int(y) + 2):
            if 0 <= xx < mc.W and 0 <= yy < mc.H:
                base.px(xx, yy, mix(base.get(xx, yy), (14, 22, 30), 0.3 if yy == int(y) + 1 else 0.15))
    a = np.pad(c.a, ((1, 1), (1, 1), (0, 0)))
    a = mc.outline(a)[1:-1, 1:-1]
    m = a[..., 3] > 0
    base.a[m] = a[m]
    for j in range(36):
        xx, yy = x - r * 2 + hsh(j, 1, seed) % (r * 4), y - 6 + hsh(j, 2, seed) % 12
        if lawn is None or (0 <= xx < mc.W and 0 <= yy < mc.H and lawn[yy, xx]):
            base.px(xx, yy, cols[2 + j % 4])


# ══════════ things about the park ══════════

def draw_things(mc, L, ctx):
    """The kites' stand and the flagpole on the big lawn; the oak's bench; the cart; the picnic tables; the lamps, bins,
    drinking fountain; the benches by the pond and the playground; where people stand about."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh = mc.W, mc.H, mc.hsh
    put, at, shadow, stand = ctx['put'], ctx['at'], ctx['shadow'], ctx['stand']
    T = L['things']
    season = S.season(mc)
    # ── the kites' stand ──
    ks = art.kite_stand()
    kx, ky = KITES
    stand(ks, kx, ky, k=0.28, bw=40)
    ox, oy = kx - ks.w // 2, ky - ks.h + 1
    T['kites'] = dict(box=[ox, oy, ks.w, ks.h], pegs=[[ox + px_, oy + art.KITE_PEG_Y] for px_ in art.KITE_PEG_XS], foot=[kx, ky + 14],
                      lawn=[150, 100, 360, 200])
    # ── the flagpole ──
    fp = art.flagpole()
    stand(fp, *FLAG, k=0.3)
    T['flag'] = [FLAG[0] - fp.w // 2 + fp.hoist[0], FLAG[1] - fp.h + 1 + fp.hoist[1]]
    # ── the oak's bench ──
    bench_at(mc, L, ctx, OAK[0], OAK[1] + 18, 'Sit under the oak')
    # ── benches by the pond and the playground ──
    bench_at(mc, L, ctx, 330, 112, 'Sit by the pond')
    bench_at(mc, L, ctx, 90, 282, 'Sit and watch the playground')
    # ── the cart ──
    ct = art.cart(season)
    cx, cy = CART
    shadow(cx + 3, cy + 1, 34, 3, 0.32, seed=860)
    put(at(ct, cx, cy + 4), over=cy)
    mc.block(cx - 32, cy - 14, cx + 32, cy)
    T['cart'] = [cx - 34, cy - 60, 68, 64]
    L['spots'] = [['fridge', cx - 34, cy - 40, 68, 44]]
    # ── the picnic tables ──
    T['picnic'] = []
    for k, (tx, ty) in enumerate(((444, 224), (462, 260))):
        far, near = art.picnic_table()
        ox, oy = tx - 30, ty - 35
        shadow(tx + 3, ty - 12, 34, 14, 0.34, seed=870 + k)                  # its shade under the top and benches
        put(lambda c, far=far, ox=ox, oy=oy: c.paste(far, ox, oy), over=ty - 9)
        put(lambda c, near=near, ox=ox, oy=oy: c.paste(near, ox, oy), over=ty)
        mc.block(ox + 1, ty - 24, ox + 58, ty - 12)
        mc.block(ox + 2, ty - 4, ox + 57, ty)
        mc.block(ox + 4, ty - 33, ox + 55, ty - 27)
        for sx in (tx - 14, tx + 14):                                          # on the far bench, facing us
            T['picnic'].append(len(L['seats']))
            L['seats'].append(dict(x=sx, y=ty - 26, ax=tx - 40 if sx < tx else tx + 40, ay=ty - 30, pose='front', flip=False, hit=[sx - 12, ty - 60, 24, 34]))
        for sx in (tx - 14, tx + 14):                                          # on the near bench, backs to us
            T['picnic'].append(len(L['seats']))
            L['seats'].append(dict(x=sx, y=ty - 2, ax=tx - 40 if sx < tx else tx + 40, ay=ty + 2, pose='back', flip=False, hit=[sx - 12, ty - 32, 24, 34]))
    # ── the jetty's end: sit with your feet over the water ──
    x0, x1, yend, yfoot = JETTY
    T['jettySeats'] = []
    for sx in (x0 + 6, x1 - 6):
        T['jettySeats'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=yend - 1, ax=sx, ay=yend + 14, pose='back', flip=False, hit=[sx - 9, yend - 36, 18, 38]))
    # ── lamps ──
    for k, (x, y) in enumerate(((190, 212), (342, 212), (116, 130), (424, 206), (16, 268), (200, 100))):
        lp = art.lamp(52)
        stand(lp, x, y, k=0.3, bw=8)
        gx, gy = x - lp.w // 2 + lp.glass[0], y - lp.h + 1 + lp.glass[1]
        T['lamps'].append([gx, gy])
        mc.light(x, y + 2, 46, 26, '#ffd890', 0.26)
    # ── bins, the drinking fountain, the noticeboard ──
    for (x, y) in ((292, 118), (356, 214), (164, 270), (402, 192), (98, 118), (496, 168)):
        stand(art.bin_(), x, y, k=0.3, bw=10)
    df = art.drinking_fountain()
    stand(df, 188, 228, k=0.3, bw=12)
    T['drink'] = [188 - df.w // 2, 228 - df.h + 1, df.w, df.h]
    nb = art.noticeboard()
    stand(nb, 180, 282, k=0.3, bw=34, over=282)
    T['board'] = dict(box=[180 - nb.w // 2, 282 - nb.h + 1, nb.w, nb.h - 6], foot=[180, 266])
    # ── the sandpit, and the spring rider ──
    sandpit(mc, L, ctx)
    sr = spring_rider(mc)
    stand(sr, *RIDER, k=0.3, bw=16)
    T['rider'] = [RIDER[0] - sr.w // 2, RIDER[1] - sr.h + 1, sr.w, sr.h]
    # ── where people stand about ──
    L['stands'] += [dict(x=200, y=176, face='right'), dict(x=240, y=150, face='down'), dict(x=290, y=170, face='left'), dict(x=320, y=150, face='down'),
                    dict(x=228, y=256, face='right'), dict(x=304, y=254, face='left'), dict(x=438, y=150, face='up'), dict(x=430, y=196, face='up'),
                    dict(x=380, y=94, face='down'), dict(x=112, y=212, face='left'), dict(x=82, y=200, face='down'), dict(x=500, y=58, face='down'),
                    dict(x=376, y=180, face='up'), dict(x=180, y=94, face='down')]
    T['flyer'] = dict(x=230, y=170)


def sandpit(mc, L, ctx):
    """The sandpit in the playground's corner: a frame of timber sleepers round pale sand, dug about, a bucket and spade
    and a sandcastle left in it (snow over it in the snow)."""
    rgb, mix, shade, tint, Mat, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.base
    hsh, noise = mc.hsh, mc.noise
    put = ctx['put']
    x0, y0, x1, y1 = SANDPIT
    snowy = S.season(mc) == 'snow'
    sand = [rgb(c) for c in ('#b8a070', '#d0b888', '#e2cc9c', '#f0deb0')]
    if snowy:
        sand = [rgb(c) for c in ('#c4d0e0', '#dce4ee', '#eef3fa', '#ffffff')]
    sl = Mat('#7a5a3a', hi='#a07a52', lo='#4a3420')
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            rr = min(x - x0, x1 - x, y - y0, y1 - y)
            if rr < 3:
                col = sl.hi if rr == 0 and (y - y0 < 3 or x - x0 < 3) else sl.base if rr < 2 else sl.lo
                if (x - x0) % 14 == 0 and (y - y0 < 3 or y1 - y < 3):
                    col = sl.lo
                if snowy and rr == 0:
                    col = rgb('#ffffff')
            else:
                n = noise(x, y, 5, 990)
                k = 2 if n > -0.2 else 1
                if n > 0.45:
                    k = 3
                if y - y0 < 5:
                    k = max(0, k - 1)                                          # in the frame's shade
                col = sand[k]
                if hsh(x, y, 991) % 17 == 0:
                    col = sand[0]
            base.px(x, y, col)
    mc.block(x0, y0, x1, y1 - 3)

    def toys(c):
        c.part(mc.rows(x0 + 8, y1 - 13, x0 + 14, y1 - 7), Mat('#e8343a', hi='#ff7a6a', lo='#a81c20'), hi='tl', lo='rb')   # a bucket
        c.rect(x0 + 7, y1 - 13, x0 + 15, y1 - 13, rgb('#ff9a8a'))
        c.rect(x0 + 9, y1 - 16, x0 + 13, y1 - 16, rgb('#2a2a30')); c.px(x0 + 8, y1 - 15, rgb('#2a2a30')); c.px(x0 + 14, y1 - 15, rgb('#2a2a30'))
        art.line(c, x0 + 20, y1 - 16, x0 + 25, y1 - 9, rgb('#2f62d8'))        # a spade
        c.rect(x0 + 24, y1 - 9, x0 + 27, y1 - 7, rgb('#f2c230'))
        st = Mat('#d0b888', hi='#f0deb0', lo='#9a8458') if not snowy else Mat('#e6ecf4', hi='#ffffff', lo='#b8c4d4')
        c.part(mc.rows(x0 + 30, y1 - 16, x0 + 40, y1 - 7), st, hi='tl', lo='rb')    # a sandcastle, its towers
        for tx in (x0 + 30, x0 + 34, x0 + 38):
            c.part(mc.rows(tx, y1 - 20, tx + 2, y1 - 17), st, hi='tl', lo='rb')
        c.px(x0 + 35, y1 - 24, rgb('#e8343a')); c.rect(x0 + 35, y1 - 23, x0 + 35, y1 - 21, rgb('#5a3a26'))
    put(toys)


def spring_rider(mc):
    """A spring rider: a yellow duck on a big coiled spring in a concrete foot, handles at its head."""
    rgb, Mat, Cv, rows, ellipse = mc.rgb, mc.Mat, mc.Cv, mc.rows, mc.ellipse
    c = Cv(22, 30)
    yel = Mat('#f2c230', hi='#ffe070', lo='#b08810')
    for y in range(17, 27):                                                    # the spring
        for x in (8, 9, 10, 11, 12, 13):
            if (y + x // 2) % 3 == 0:
                c.px(x, y, rgb('#c8342a'))
            elif (y + x // 2) % 3 == 1:
                c.px(x, y, rgb('#8a1e18'))
    c.part(rows(5, 27, 16, 29), Mat('#9a968c', hi='#c4c0b6', lo='#6e6a62'), hi='t', lo='b')
    c.part(ellipse(10, 13, 9, 5), yel, hi='tl', lo='rb')                       # the duck's body
    c.part(ellipse(16, 6, 4, 4), yel, hi='tl', lo='rb')                        # its head
    c.rect(19, 6, 21, 7, rgb('#f08a20'))
    c.px(17, 5, rgb('#1a1a20'))
    c.part(ellipse(6, 11, 3, 2), Mat('#e0a820', hi='#ffd050', lo='#a07810'), hi='t', lo='b')   # its wing
    c.rect(12, 9, 16, 9, rgb('#2a2a30')); c.px(12, 8, rgb('#5a5a66')); c.px(16, 8, rgb('#5a5a66'))   # the handle
    return c


def draw_front(mc, L, ctx):
    """The railings along the front with the gate in them (stone piers, the leaves swung open, the iron arch over), and
    the bus stop on the pavement."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H = mc.W, mc.H
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    g0, g1 = GATE
    fy = FENCE_Y

    def rails(c):
        art.railing(c, 0, g0 - 14, fy)
        art.railing(c, g1 + 14, W - 1, fy)
    put(rails, over=fy)
    for (f0, f1) in ((0, g0 - 14), (g1 + 14, W - 1)):
        for x in range(f0, f1 + 1):
            cur = base.get(x, fy + 1)
            if cur:
                base.px(x, fy + 1, mix(cur, (14, 22, 30), 0.3))
        mc.block(f0, fy - 4, f1, fy)
    # the piers, the gate's leaves swung back against the railings, the arch
    pr = art.pier(32)
    for px_ in (g0 - 7, g1 + 7):
        shadow(px_ + 2, fy + 1, 8, 1.5, 0.35, seed=880 + px_)
        put(lambda c, px_=px_: c.paste(pr, px_ - pr.w // 2, fy - pr.h + 1), over=fy)
        mc.block(px_ - 7, fy - 5, px_ + 7, fy)
        T['lamps'].append([px_ - pr.w // 2 + pr.glass[0], fy - pr.h + 1 + pr.glass[1]])
        mc.light(px_, fy - 6, 40, 18, '#ffd890', 0.24)
    lf = art.gate_leaf(14, 24)
    put(lambda c: c.paste(lf, g0 - 14 - 14, fy - lf.h + 1), over=fy - 1)
    put(lambda c: c.paste(lf.flipped(), g1 + 14, fy - lf.h + 1), over=fy - 1)
    ar = art.arch(g1 - g0 + 6)
    put(lambda c: c.paste(ar, g0 - 3, fy - 32 - ar.h + 10), over=fy)
    # the bus stop on the pavement, by the gate
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=890)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 30, STOP[0] + 2, STOP[1])
    bus.route(L)
    del L['_lawn']
    T['says'] = T.get('says', {})
