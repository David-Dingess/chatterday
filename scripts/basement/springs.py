"""The hot springs in the snow: out on the bus, up a mountain road. Always winter here: deep snow on everything, snow
falling, and four rock pools of milky turquoise water stepping down the hillside one into the next, the hottest at the
top where the spring comes out of the rocks, each spilling over its lip into the one below. Swept cedar walkways and
steps between them; stone lanterns; a small timber bathhouse up on the left with its baskets and towels on the porch,
a bench, and a bronze bell by the door; a tea stand with a kettle on its brazier, red felt benches under a red
parasol; a cedar barrel on its deck on the right, with its ladder; the smallest pool up by the frozen waterfall; a
snowman; the lowest pool's outflow frozen into a stream; and the bus stop on the cleared path along the bottom, the mountain road under it.

Walk into a pool and you sink to your shoulders; its ledges are seats (the page: client/src/basement/springs.tsx; the
server: server/basement/springs.ts; the numbers both use: springs-logic.ts). SHELL = False: no basement, its own ground.
No seasons (it is always winter up here): the page lays the night over it, with holes of light round the lanterns."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'Hot springs'
BLURB = 'Steaming pools in the snow'
ORDER = 1210
SHELL = False
VIGNETTE = 0.12
GROUND = (6, 64, 522, 300)                       # where feet may go: the springs, the walkways, the path to the gutter
EXTRA = {}


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


bus = _load('bus_art')
art = _load('springs_art')

# ── where everything is ──
WALK = (268, 300)                                # the cleared path along the bottom (riders wait on it)
KERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333
STOP = (24, 296)                                 # the foot of the bus stop's pole
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (40, 298): the bus stands over x 0..146
# the pools: middle, half across, half down; hottest first. Each spills into the next one down the hill.
POOLS = [
    dict(id='hot', name='The top pool', c=(272, 92, 46, 17), heat=42, face=7),
    dict(id='big', name='The big pool', c=(238, 170, 90, 30), heat=39, face=8),
    dict(id='low', name='The lower pool', c=(334, 236, 60, 16), heat=36, face=6),
    dict(id='monkey', name='The little pool', c=(402, 92, 30, 14), heat=40, face=6),
]
HOUSE = (6, 152, 40, 80)                         # the bathhouse: x0, x1, its eave, the foot of its front wall
PORCH = (82, 112)                                # its porch deck, top and foot
DOOR = (58, 80)
STAND = (8, 98, 132, 190)                        # the tea stand: x0, x1, its roof's top, its counter's foot
DECK = (428, 510, 150, 236)                      # the deck
BARREL = (472, 214)                              # the barrel's foot (middle of its bottom row)
W1 = (116, 130)                                  # the walkway across, top and foot
W2 = (122, 140)                                  # the walkway down, left and right
LANTERNS = [(200, 114), (338, 114), (110, 134), (350, 206), (258, 264), (154, 264), (414, 146), (500, 244)]
SNOWMAN = (186, 246)


def pool_d(p, x, y):
    """How far out from a pool's middle a dot is (1 at its edge): a rounded rectangle of an ellipse, a little wobbly."""
    cx, cy, rx, ry = p['c']
    dx, dy = abs(x - cx) / rx, abs(y - cy) / ry
    return (dx ** 2.6 + dy ** 2.6) ** (1 / 2.6) + _wob(x, y, p) * 0.05


_mc = None


def _wob(x, y, p):
    return _mc.noise(x, y, 7, 300 + p['c'][0]) if _mc else 0


def in_pool(x, y):
    for k, p in enumerate(POOLS):
        if pool_d(p, x, y) < 1:
            return k
    return -1


def pool_bottom(p, x):
    """The row of a pool's near edge in column x (or None)."""
    cx, cy, rx, ry = p['c']
    for y in range(int(cy + ry + 3), int(cy) - 1, -1):
        if pool_d(p, x, y) < 1:
            return y
    return None


def pool_top(p, x):
    cx, cy, rx, ry = p['c']
    for y in range(int(cy - ry - 3), int(cy) + 1):
        if pool_d(p, x, y) < 1:
            return y
    return None


def draw(mc, L):
    global _mc
    _mc = mc
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    art.setup(mc)
    T = L['things']
    snow = art.snow

    def put(draw_, over=None, shadow=False, edge=True, cap=False):
        """mc.put / mc.put_over for a scene with no walls (outlined on a canvas one dot bigger all round). cap: snow
        along every top edge of it (mc.snow_on)."""
        t = Cv(W, H)
        draw_(t)
        a = np.pad(t.a, ((1, 1), (1, 1), (0, 0)))
        a = (mc.outline(a) if edge else a)[1:-1, 1:-1]
        if cap:
            top = a[0].copy()
            a = mc.snow_on(a)
            a[0] = top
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
        """A shadow on the snow: blue, soft at its edge."""
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + noise(x, y, 9, seed) * 0.25
                if d <= 1 and (d < 0.74 or (x + y) % 2 == 0) and 0 <= x < W and 0 <= y < H and base.get(x, y):
                    base.px(x, y, mix(base.get(x, y), (40, 58, 110), k))

    ctx = dict(put=put, at=at, at_tl=at_tl, shadow=shadow)
    base.a[..., 3] = 255
    draw_snow(mc, L)
    draw_road(mc, L, ctx)
    draw_mountain(mc, L, ctx)
    draw_pools(mc, L, ctx)
    draw_walks(mc, L, ctx)
    draw_house(mc, L, ctx)
    draw_stand(mc, L, ctx)
    draw_deck(mc, L, ctx)
    draw_lanterns(mc, L, ctx)
    draw_props(mc, L, ctx)
    draw_stop(mc, L, ctx)
    T['busLane'] = BUS_LANE
    T['status'] = 'At the hot springs'
    T['bg'] = 'var(--springs-bg, #c8d4e4)'
    EXTRA['snowman'] = art.snowman_sheet().a
    T['sheets'] = dict(snowman=[art.SM_W, art.SM_H, art.SM_STAGES])
    L['stands'] += [dict(x=130, y=150, face='right'), dict(x=180, y=124, face='down'), dict(x=330, y=124, face='down'),
                    dict(x=134, y=230, face='right'), dict(x=420, y=200, face='right'), dict(x=230, y=258, face='up'),
                    dict(x=300, y=124, face='up'), dict(x=100, y=262, face='up')]


# ══════════ the snow ══════════

def draw_snow(mc, L):
    """Snow over everything: lumps and drifts lit from the top left (white facing the light, blue in the hollows),
    sparkles, and the trodden tracks people have made between the places they go."""
    rgb, mix, noise, hsh = mc.rgb, mc.mix, mc.noise, mc.hsh
    a = mc.base.a
    S = [rgb(x) for x in art.SNOW]
    hf = np.zeros((mc.H + 2, mc.W + 2), np.float32)
    for y in range(mc.H + 2):
        for x in range(mc.W + 2):
            hf[y, x] = noise(x, y, 22, 11) * 0.7 + noise(x, y, 7, 12) * 0.3
    for y in range(mc.H):
        for x in range(mc.W):
            slope = (hf[y, x] - hf[y + 2, x + 2])          # facing up and to the left: lit
            v = slope * 5.0 + 0.15
            i = 6 if v > 0.55 else 5 if v > 0.2 else 4 if v > -0.15 else 3 if v > -0.5 else 2
            if i == 5 and hf[y + 1, x + 1] > 0.3 and (x + y) % 3:
                i = 6
            # ripples the wind has left: a lit crest, its lee in shade
            rp = math.sin(x * 0.21 + y * 0.62 + noise(x, y, 16, 16) * 5)
            if noise(x, y, 40, 17) > 0.15:
                if rp > 0.93:
                    i = min(6, i + 1)
                elif -0.2 < rp < 0.1:
                    i = max(2, i - 1)
            i = max(1, i - 1) if i < 6 else 5                  # (the ground a shade bluer than what lies on it, so tops stand out)
            h = hsh(x, y, 13) % 140
            if h == 0:
                col = rgb('#ffffff')                       # a sparkle
            elif h == 1 and i < 5:
                col = S[i + 1]
            else:
                col = S[i]
            a[y, x, :3] = col
    # the tracks: trodden snow, a little grey and packed, footprints in it
    tracks = [((40, 268), (60, 240), (110, 214), (131, 190)), ((300, 128), (330, 110), (372, 108)),
              ((420, 132), (440, 150)), ((170, 210), (186, 238), (200, 258)), ((400, 260), (430, 240), (452, 236))]
    for pts in tracks:
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0)))
            for i in range(n):
                t = i / n
                x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                for dx in range(-4, 5):
                    xx, yy = int(x + dx), int(y + noise(x, dx, 5, 14))
                    if 0 <= xx < mc.W and 0 <= yy < mc.H and hsh(xx, yy, 15) % 3 and abs(dx) < 4:
                        a[yy, xx, :3] = mix(tuple(int(v) for v in a[yy, xx, :3]), rgb('#a8b6c8'), 0.5 if abs(dx) < 3 else 0.25)
                if i % 5 == 0:                                 # a footprint, left then right
                    side = 2 if (i // 5) % 2 else -2
                    px, py = int(x + side), int(y)
                    for (fx, fy, col) in ((0, 0, '#7d8ea8'), (1, 0, '#8a9cb8'), (0, 1, '#9aabc2'), (1, 1, '#a6b6cc'), (0, -1, '#e6edf6')):
                        if 0 <= px + fx < mc.W and 0 <= py + fy < mc.H:
                            a[py + fy, px + fx, :3] = rgb(col)


# ══════════ the cleared path, the kerb and the mountain road ══════════

def draw_road(mc, L, ctx):
    rgb, mix, shade, tint, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.noise, mc.hsh
    a = mc.base.a
    tar = [rgb(x) for x in ('#24262c', '#2e3038', '#383a42', '#44464e', '#52545c')]
    for y in range(WALK[0] - 6, mc.H):
        for x in range(mc.W):
            if y < WALK[0]:
                # the bank of snow along the top of the path, shovelled up, in shade on its near side
                k = WALK[0] - y
                if noise(x, y, 6, 20) * 2 + k > 2:
                    a[y, x, :3] = rgb(art.SNOW[6 if k > 4 else 5 if k > 2 else 3])
                continue
            if y <= WALK[1]:
                # packed snow and grit, swept: grey-white, salted brown in places
                n = noise(x, y, 14, 21)
                col = rgb('#c6ccd6') if n > 0.2 else rgb('#b4bcc8') if n > -0.3 else rgb('#a4acba')
                h = hsh(x, y, 22) % 23
                if h == 0:
                    col = rgb('#8a7a6a')                       # grit
                elif h == 1:
                    col = rgb('#e2e8f0')
                if (x + 2 * y) % 41 == 0 and noise(x, y, 5, 23) > 0:
                    col = shade(col, 0.15)                     # the shovel's scrape marks
                if y == WALK[0]:
                    col = shade(col, 0.25)
                elif y >= WALK[1] - 1:
                    col = shade(col, 0.12)
            elif y <= KERB[1]:
                kk = y - KERB[0]
                col = rgb(('#e8eef6', '#c4ccd8', '#8a929e', '#5e646e')[kk])
                if x % 44 == 0 and kk > 0:
                    col = shade(col, 0.2)
            else:
                # the road: wet black asphalt, slush in the wheel tracks, snow along its edges
                h = hsh(x, y, 24) % 100
                kk = 2 if h < 60 else 1 if h < 80 else 3 if h < 93 else 0 if h < 97 else 4
                col = tar[kk]
                for wy in (BUS_LANE - 10, BUS_LANE - 3, ROAD[0] + 6):
                    if abs(y - wy) <= 1 and hsh(x // 2, y, 25) % 3:
                        col = mix(col, rgb('#8a96a8'), 0.4)    # slush in the tracks
                if y < ROAD[0] + 3:
                    col = mix(col, rgb('#d8e0ea'), 0.7 - 0.2 * (y - ROAD[0]))
                if y > ROAD[0] + 12 and y < ROAD[0] + 15 and x % 30 < 16:
                    col = mix(col, rgb('#d8c040'), 0.6)        # the centre line, under slush
            a[y, x, :3] = col
    # the bus stop's box on the road, and tactile paving where riders wait
    yel = rgb('#e8c43a')
    fx = EXIT['foot']['x']
    sx0, sx1 = max(1, fx - 38), fx + 132
    for x in range(sx0, sx1 + 1):
        for y in (ROAD[0] + 4, ROAD[0] + 5):
            if hsh(x, y, 27) % 4:
                a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), yel, 0.7)
    t = mc.Cv(mc.W, mc.H)
    mc.sign(t, (sx0 + sx1) // 2 - 16, ROAD[0] + 17, 'BUS STOP', 1, yel)
    for y, x in zip(*np.nonzero(t.a[..., 3] > 0)):
        if hsh(x, y, 28) % 5:
            a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), yel, 0.7)
    for y in range(WALK[1] - 4, WALK[1] + 1):
        for x in range(fx - 12, fx + 13):
            a[y, x, :3] = rgb('#b09060') if (x + y) % 2 else rgb('#987a4c')
            if x in (fx - 12, fx + 12):
                a[y, x, :3] = rgb('#6e6c66')
    # snow banks along the far kerb where the plough left them (not at the stop)
    for x in range(fx + 140, mc.W):
        for y in range(KERB[0] - 3, KERB[0] + 1):
            if noise(x, y, 5, 29) * 3 + (y - KERB[0] + 3) > 0.5:
                a[y, x, :3] = rgb(art.SNOW[5 if y < KERB[0] - 1 else 3])


# ══════════ the mountainside behind ══════════

def draw_mountain(mc, L, ctx):
    """Behind the springs, across the top: the mountainside going up into deep snow, boulders under it, snow-laden
    pines, the rocks the spring comes out of (steaming, the water trickling down into the top pool), and on the right
    a frozen waterfall over a ledge of rock, its pool at the foot frozen solid."""
    rgb, mix, shade, tint, Mat, Cv, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.noise, mc.hsh
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    a = mc.base.a
    # the slope: deeper, bluer snow higher up, in long drifts
    for y in range(0, 70):
        for x in range(152, mc.W):
            k = (70 - y) / 70
            cur = tuple(int(v) for v in a[y, x, :3])
            drift = math.sin(x / 23.0 + y / 9.0 + noise(x, y, 30, 31) * 2) * 0.5 + 0.5
            col = mix(cur, rgb('#aebdd2'), 0.25 * k * (1 - drift))
            if drift > 0.92:
                col = mix(col, rgb('#ffffff'), 0.5)
            a[y, x, :3] = col
    # the rocks the spring comes out of, above the top pool
    p = POOLS[0]
    cx, cy = p['c'][0], p['c'][1] - p['c'][3]
    for k, (dx, dy, w, h) in enumerate(((-22, -14, 22, 16), (-4, -18, 18, 14), (14, -12, 20, 15), (-34, -4, 14, 10), (30, -2, 16, 11))):
        b = art.boulder(w, h, seed=40 + k, cap=0.4)
        shadow(cx + dx + 3, cy + dy + 2, w * 0.5, 3, 0.3, seed=k)
        put(at(b, cx + dx, cy + dy), shadow=True)
    # the cleft between them, wet and dark, the water running out of it
    for y in range(cy - 16, cy + 2):
        for x in range(cx - 4, cx + 3):
            if abs(x - cx + 1 + math.sin(y / 3) * 1.2) < 1.6 + (y - cy + 16) * 0.12:
                a[y, x, :3] = rgb('#a8e0d8') if (x + y) % 3 else rgb('#e4f6f2')
    mc.block(cx - 44, cy - 28, cx + 40, cy - 2)
    # pines along the top, behind everything, snow-laden; the deepest the bluest
    T = L['things']
    T['boughs'] = []
    row = [(164, 44, 0.8), (196, 30, 0.7), (232, 40, 0.85), (316, 34, 0.75), (348, 46, 0.9), (382, 30, 0.7), (430, 40, 0.8),
           (200, 70, 1.0), (338, 70, 1.0)]
    for k, (x, y, s) in enumerate(row):
        t, bough = art.snow_pine(var=k, scale=s)
        shadow(x + 12, y + 4, 22 * s, 7 * s, 0.22, seed=k + 50)         # (the low sun: a long blue shadow down the snow)
        shadow(x + 4, y + 1, 10 * s, 3 * s, 0.3, seed=k + 60)
        put(at(t, x, y), over=y)
        mc.block(x - 5, y - 4, x + 5, y)
        if y > 60:                                         # the near two: their lowest boughs over where people walk
            bx, by, bw, bh = bough
            ox, oy = x - t.w // 2, y - t.h + 1
            T['boughs'].append(dict(box=[ox + bx, oy + by, bw, bh], under=[ox + bx - 2, y - 4, bw + 4, 22]))
    # the frozen waterfall, top right: a ledge of dark rock, the fall frozen in columns of ice, its pool frozen
    def fall(c):
        for y in range(0, 62):
            for x in range(446, mc.W):
                edge = 446 + 10 * math.sin(y / 11.0) + noise(x, y, 9, 61) * 6
                if x < edge:
                    continue
                n = noise(x, y, 6, 62)
                col = rgb(art.GRANITE[1 if n > 0.2 else 0 if n > -0.3 else 2])
                if y < 6 + noise(x, 0, 8, 63) * 4 or (hsh(x // 5, y // 4, 64) % 5 == 0 and n > 0.3):
                    col = art.snow(5 if x < 490 else 4)           # snow on its ledges
                c.px(x, y, col)
        for x in range(468, 512):                                   # the ice: columns hanging, pale blue, glinting
            u = (x - 468) / 44
            top = 10 + int(noise(x, 0, 5, 65) * 4)
            bot = 58 + int(noise(x, 1, 4, 66) * 4)
            for y in range(top, bot):
                col = rgb('#dff2fc') if (x % 4 == 0) else rgb('#b8dcf0') if (x % 4 == 1) else rgb('#9cc8e4')
                if u > 0.75:
                    col = mix(col, rgb('#7aa4c8'), 0.4)
                if hsh(x, y // 3, 67) % 11 == 0:
                    col = rgb('#ffffff')
                c.px(x, y, col)
        for y in range(56, 76):                                     # its pool, frozen: ice with snow blown over it
            for x in range(446, mc.W):
                d = ((x - 488) / 42) ** 2 + ((y - 66) / 10) ** 2
                if d > 1 + noise(x, y, 5, 68) * 0.15:
                    continue
                col = rgb('#c4dcec') if d > 0.6 else rgb('#d8eaf6')
                if (x - y * 2) % 19 == 0:
                    col = rgb('#8aaccc')                            # a crack in the ice
                if noise(x, y, 6, 69) > 0.35:
                    col = art.snow(5)
                c.px(x, y, col)
    put(fall)
    for x0 in (452, 500):
        b = art.boulder(18, 13, seed=70 + x0, cap=0.5)
        put(at(b, x0, 82), shadow=True)
    mc.block(440, 0, 528, 84)
    # down the right edge, past the deck: two more pines
    for k, (x, y) in enumerate(((522, 136), (520, 268))):
        t, _ = art.snow_pine(var=20 + k, scale=0.9)
        shadow(x + 4, y + 2, 12, 3, 0.35, seed=k + 70)
        put(at(t, x, y), over=y)
        mc.block(x - 6, y - 6, x + 8, y)


# ══════════ the pools ══════════

def draw_pools(mc, L, ctx):
    """Each pool: its milky turquoise water, deeper in the middle, shadowed under its far rim, a sheen of sky across it;
    a crust of pale minerals round its edge; wet dark rocks round its rim, snow lying on their outer sides; and under its
    near rim the face of the terrace it stands on, stacked stones with icicles, where it spills over into the next."""
    rgb, mix, shade, tint, Mat, Cv, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.noise, mc.hsh
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    a = mc.base.a
    WT = [rgb(x) for x in art.WATER]
    T = L['things']
    crust = [rgb(x) for x in ('#e8e0c4', '#d6caa4', '#c8a876', '#f2eee0')]
    # the terraces' faces first (each pool's rim sits on top of its face)
    for p in POOLS:
        cx, cy, rx, ry = p['c']
        for x in range(int(cx - rx) - 2, int(cx + rx) + 3):
            yb = pool_bottom(p, x)
            if yb is None:
                continue
            f0, f1 = yb + 4, yb + 4 + p['face']
            for y in range(f0, f1 + 1):
                k = (y - f0) / max(1, p['face'])
                row = (y - f0) // 4
                bx = (x + row * 5) % 9
                n = hsh((x + row * 5) // 9, row, 80 + cx) % 4
                col = rgb(art.GRANITE[[2, 3, 2, 1][n]])
                if bx == 0 or (y - f0) % 4 == 3:
                    col = rgb(art.GRANITE[0])                       # the joints between the stones
                elif (y - f0) % 4 == 0:
                    col = tint(col, 0.15)
                col = shade(col, 0.12 + 0.2 * k)
                if hsh(x, 0, 81 + cx) % 5 == 0 and y < f1 - 1:
                    col = mix(col, rgb('#2a3a44'), 0.45)            # wet streaks down it
                a[y, x, :3] = col
            for y in range(f1 + 1, f1 + 4):                          # its shadow on the snow at its foot
                if 0 <= y < mc.H:
                    a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (40, 58, 110), 0.3 - 0.08 * (y - f1 - 1))
            if hsh(x, 5, 82 + cx) % 3 == 0:                          # icicles under its lip
                n = 1 + hsh(x, 6, 83) % 4
                for k in range(n):
                    a[f0 + k, x, :3] = rgb('#eef8ff') if k == 0 else rgb('#c8e2f4') if k < n - 1 else rgb('#9ec4e0')
    # the water and the crust round it
    for p in POOLS:
        cx, cy, rx, ry = p['c']
        hot = p['heat'] >= 40
        for y in range(int(cy - ry) - 4, int(cy + ry) + 5):
            for x in range(int(cx - rx) - 4, int(cx + rx) + 5):
                if not (0 <= x < mc.W and 0 <= y < mc.H):
                    continue
                d = pool_d(p, x, y)
                if d < 1:
                    depth = 1 - d
                    i = 5 if depth < 0.07 else 4 if depth < 0.22 else 3 if depth < 0.5 else 2
                    lump = noise(x, y, 10, 90 + cx)
                    if lump > 0.45 and i > 2:
                        i -= 1
                    elif lump < -0.5 and i < 5:
                        i += 1
                    # the far rim's shadow on the water: a band hugging the far rim, widest straight across from us
                    # and thinning to nothing at the pool's sides, its inner edge ragged (no straight row anywhere)
                    up = max(0.0, (cy - y) / ry)
                    if up > 0:
                        up = min(1.0, up) ** 0.6
                        rag = noise(x, y, 4, 95 + cx) * 0.07
                        if d > 1 - 0.40 * up + rag:
                            i = min(i, 2)
                        if d > 1 - 0.17 * up + rag * 0.6:
                            i = min(i, 1)
                    col = WT[i]
                    # the sky in it: a paler band across its near half, broken by ripples, fading in over a few rows
                    band = math.sin(x / 9.0 + noise(x, y, 6, 91) * 2.5 + y * 0.9)
                    ramp = (y - cy) / ry / 0.45 + noise(x, y, 5, 96 + cx) * 0.35
                    ramp = max(0.0, min(1.0, ramp))
                    if ramp > 0 and band > 1 - 0.45 * ramp and d < 0.9:
                        col = mix(col, WT[5], 0.45 * ramp)
                    if hsh(x // 2, y, 94 + cx) % 211 == 0 and d < 0.85:
                        col = WT[6]                                      # a glint
                        if x + 1 < mc.W:
                            a[y, x + 1, :3] = WT[6]
                    if hot:
                        col = mix(col, rgb('#d4ece6'), 0.2)             # the hottest are the milkiest
                    a[y, x, :3] = col
                elif d < 1.1:
                    h = hsh(x, y, 92) % 7
                    col = crust[0] if h < 3 else crust[1] if h < 5 else crust[2] if h < 6 else crust[3]
                    if noise(x, y, 5, 93) > 0.45:
                        col = mix(col, rgb('#c88a4a'), 0.35)            # rusty iron staining
                    a[y, x, :3] = col
    # the rim: rocks round each pool, wet on the water's side, snow on their tops; the near ones in front of soakers
    T['rim'] = []
    for pk, p in enumerate(POOLS):
        cx, cy, rx, ry = p['c']
        per = math.pi * (rx + ry)
        n = int(per / 9)
        for k in range(n):
            ang = 2 * math.pi * k / n + 0.13 * (hsh(k, 1, pk) % 5 - 2) / 5
            ca, sa = math.cos(ang), math.sin(ang)
            # out along the angle to the edge
            r = 1.0
            ex, ey = cx + ca * rx, cy + sa * ry
            for _ in range(30):
                if pool_d(p, ex, ey) >= 1.06:
                    break
                ex, ey = ex + ca * 0.7, ey + sa * 0.7
            if p['id'] == 'hot' and abs(ang - 3 * math.pi / 2) < 0.38:
                continue                                                # (the spring's own rocks are there)
            if p['id'] == 'big' and -1.95 < ang - 2 * math.pi < -1.55 and False:
                continue
            w = 8 + hsh(k, 2, pk) % 6
            h = 6 + hsh(k, 3, pk) % 3
            b = art.boulder(w, h, seed=100 + pk * 40 + k, cap=0.55 if sa < 0 else 0.42, wet=True)
            near = sa > 0.2
            put(at(b, int(ex), int(ey + h * 0.45)), shadow=not near)
    # the cascades: the top pool into the big one (under the walkway's bridge), the big one into the lower, the
    # the little pool trickling down its own face
    def cascade(x0, y0, x1, y1, w, seed):
        n = int(max(abs(x1 - x0), abs(y1 - y0)))
        for i in range(n + 1):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            for dx in range(-w, w + 1):
                xx, yy = int(x + dx), int(y)
                if not (0 <= xx < mc.W and 0 <= yy < mc.H):
                    continue
                u = abs(dx) / max(1, w)
                h = hsh(xx, yy // 2, seed) % 6
                col = WT[6] if h == 0 else WT[5] if h < 3 else WT[4]
                if u > 0.8:
                    col = WT[3]
                if (yy + xx // 2 + seed) % 5 == 0:
                    col = rgb('#ffffff')                                # white water
                a[yy, xx, :3] = col
        for dx in range(-w - 3, w + 4):                                 # foam where it lands
            for dy in (0, 1):
                xx, yy = int(x1 + dx), int(y1 + dy)
                if 0 <= xx < mc.W and hsh(xx, yy, seed + 1) % 3:
                    a[yy, xx, :3] = rgb('#f2fbf8') if (xx + dy) % 2 else WT[5]
    cascade(250, 108, 236, 141, 3, 95)
    cascade(312, 199, 300, 224, 3, 96)
    cascade(392, 105, 380, 116, 2, 97)
    T['falls'] = [[243, 124], [306, 212], [386, 112]]
    # the lower pool's outflow, running off to the right and frozen: a stream of ice under snow banks
    def stream(c):
        ICE = [rgb(v) for v in ('#4a6e92', '#5e86a8', '#7aa2c2', '#98bcd6', '#bcd8ea', '#e4f2fc')]
        # a few long cracks, each wandering along the channel
        cracks = set()
        for s in range(5):
            x, off = 392 + hsh(s, 1, 97) % 120, (hsh(s, 2, 97) % 7 - 3) * 0.6
            for k in range(14 + hsh(s, 3, 97) % 18):
                cracks.add((x, round(off)))
                x += 1
                if hsh(x, s, 97) % 3 == 0:
                    off += 1 if hsh(x, s, 98) % 2 else -1
                    off = max(-3.5, min(3.5, off))
                if hsh(x, s, 99) % 11 == 0:                             # a short branch
                    cracks.add((x, round(off) + (1 if off < 0 else -1)))
        for x in range(388, mc.W):
            yc = 250 + (x - 388) * 0.1 + 3 * math.sin(x / 17.0)
            hw = 5.5 + 1.5 * math.sin(x / 9.0)
            for y in range(int(yc - hw) - 4, int(yc + hw) + 5):
                d = y - yc
                if abs(d) < hw:
                    u = (d + hw) / (2 * hw)                             # 0 at the far bank, 1 at the near
                    # dark clear ice down the channel's middle, paler where it is thin at the banks
                    deep = 1 - abs(u - 0.5) * 2
                    i = 1 if deep > 0.55 else 2 if deep > 0.25 else 3
                    if noise(x, y, 8, 100) > 0.3 and i < 3:
                        i += 1                                          # cloudy patches
                    if u < 0.22:
                        i = 0 if u < 0.1 else min(i, 1)                 # the far bank's shadow on the ice
                    col = ICE[i]
                    if (x + 2 * int(y)) % 23 == 0 and 0.2 < u < 0.8:
                        col = ICE[4]                                    # streaks of light along the flow
                    if (x, round(d)) in cracks:
                        col = ICE[5] if hsh(x, 1, 101) % 2 else ICE[0]  # a crack, catching the light here and there
                        if 0 <= y + 1 < mc.H:
                            c.px(x, y + 1, ICE[0])
                    if hsh(x, y, 98) % 37 == 0:
                        col = ICE[5]                                    # a bubble in the ice
                    if noise(x, y, 4, 99) > 0.62 and u > 0.35:
                        col = art.snow(5) if noise(x, y, 4, 99) < 0.72 else art.snow(4)   # a little snow blown onto it
                    c.px(x, y, col)
                elif -hw - 4 < d < 0:
                    # the far bank: its face toward us in shade, its lip lit, overhanging the ice a little
                    e = -d - hw
                    c.px(x, y, art.snow(1) if e < 1 else art.snow(2) if e < 2 else art.snow(6) if e < 3 else art.snow(4))
                elif 0 < d < hw + 4:
                    # the near bank: a dark line where the snow meets the ice, then its top, lit
                    e = d - hw
                    c.px(x, y, mix(ICE[0], art.snow(1), 0.3) if e < 1 else art.snow(6) if e < 2.5 else art.snow(4))
    put(stream, edge=False)
    T['stream'] = [388, 240, mc.W - 388, 22]
    # thermometers on posts by the pools
    T['thermo'] = []
    for p, (x, y) in zip(POOLS, ((322, 80), (334, 150), (398, 230), (438, 104))):
        th = art.thermometer()
        shadow(x + 2, y + 1, 3, 1, 0.3, seed=x)
        put(at(th, x, y), over=y)
        mc.block(x - 1, y - 2, x + 1, y)
        T['thermo'].append(dict(box=[x - 4, y - 18, 9, 19], say='%s: %d°C' % (p['name'], p['heat'])))
    # where each pool is and its seats (ledges under the water), for the page and the server
    T['pools'] = [dict(id=p['id'], name=p['name'], c=list(p['c']), heat=p['heat'], seats=[]) for p in POOLS]
    ledges = {
        'hot': [(252, 84, 'front'), (276, 82, 'front'), (300, 86, 'front')],
        'big': [(186, 156, 'front'), (220, 150, 'front'), (254, 150, 'front'), (288, 154, 'front'), (166, 176, 'front'),
                (210, 192, 'back'), (264, 194, 'back')],
        'low': [(304, 234, 'front'), (334, 230, 'front'), (364, 234, 'front')],
        'monkey': [(388, 96, 'front'), (414, 98, 'front')],
    }
    for pk, p in enumerate(POOLS):
        for (x, y, pose) in ledges[p['id']]:
            T['pools'][pk]['seats'].append(len(L['seats']))
            ay = y + 8 if pose == 'front' else y - 8
            L['seats'].append(dict(x=x, y=y, ax=x, ay=ay, pose=pose, flip=False, hit=[x - 10, y - 26, 20, 28]))


# ══════════ the walkways ══════════

def draw_walks(mc, L, ctx):
    """Swept cedar walkways: one across the hillside between the top pools and the big one (a bridge where the top
    pool's water runs under it), one down from it beside the tea stand to the path, steps where the terraces drop, and
    snow banked at their sides."""
    rgb, mix, shade, tint, Mat, Cv, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.noise, mc.hsh
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    D = art.DECK

    def planks_across(c, x0, x1, y0, y1, seed):
        """Boards running across (left to right), a seam every 5 rows, butt joints staggered, nail heads."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                r = (y - y0) % 5
                b = (y - y0) // 5
                col = D.base if hsh(b, (x + b * 13) // 37, seed) % 3 else mix(D.base, D.hi, 0.3)
                if r == 0:
                    col = D.hi
                elif r == 4:
                    col = D.lo
                elif hsh(x // 3, y, seed + 1) % 7 == 0:
                    col = shade(col, 0.1)                              # the grain
                if (x + b * 13) % 37 == 0:
                    col = shade(D.lo, 0.2)                             # a butt joint
                if r == 2 and (x + b * 13) % 37 in (2, 34):
                    col = rgb('#3a3a40')                               # nail heads
                if y == y1:
                    col = shade(D.lo, 0.3)
                c.px(x, y, col)

    def planks_down(c, x0, x1, y0, y1, seed):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                r = (x - x0) % 5
                b = (x - x0) // 5
                col = D.base if hsh(b, (y + b * 11) // 31, seed) % 3 else mix(D.base, D.hi, 0.3)
                if r == 0:
                    col = D.hi
                elif r == 4:
                    col = D.lo
                elif hsh(x, y // 3, seed + 1) % 7 == 0:
                    col = shade(col, 0.1)
                if (y + b * 11) % 31 == 0:
                    col = shade(D.lo, 0.2)
                if x == x1:
                    col = shade(D.lo, 0.3)
                c.px(x, y, col)

    def walks(c):
        planks_across(c, 96, 440, W1[0], W1[1], 120)                   # across
        planks_down(c, W2[0], W2[1], W1[1] + 1, WALK[0] - 7, 121)      # and down to the path
        # steps where the hill drops: a riser across the walkway down, in shade, its nosing lit
        for sy in (176, 222):
            for x in range(W2[0], W2[1] + 1):
                c.px(x, sy, D.hi); c.px(x, sy + 1, shade(D.lo, 0.4)); c.px(x, sy + 2, shade(D.lo, 0.25))
        planks_down(c, 418, 436, W1[1] + 1, DECK[2], 122)              # to the deck
    put(walks, edge=True)
    # snow banked along their sides (swept off them)
    a = mc.base.a
    for x in range(96, 441):
        for k in range(3):
            if noise(x, k, 4, 123) > -0.3:
                a[W1[0] - 1 - k, x, :3] = art.snow(6 - k)
            if noise(x, k, 4, 124) > -0.2 and not (W2[0] <= x <= W2[1]) and not (418 <= x <= 436):
                a[W1[1] + 2 + k, x, :3] = mix(art.snow(2), (40, 58, 110), 0.15 * (2 - k))
    for y in range(W1[1] + 1, WALK[0] - 7):
        for k in range(3):
            if noise(k, y, 4, 125) > -0.3:
                a[y, W2[0] - 1 - k, :3] = art.snow(6 - k)
                a[y, W2[1] + 2 + k, :3] = mix(art.snow(2), (40, 58, 110), 0.12 * (2 - k))
    # the bridge over the top pool's water: its rails each side
    rail = Mat('#7a5232', hi='#9e7048', lo='#4e321c')

    def bridge_rail(yy):
        def f(c):                                                       # a low rail each side of the crossing
            for x0 in (230, 258):
                c.part(mc.rows(x0, yy - 5, x0 + 1, yy + 1), rail, hi='l', lo='r')
            c.part(mc.rows(230, yy - 4, 259, yy - 3), rail, hi='t', lo='b')
        return f
    put(bridge_rail(W1[0] - 3), cap=True)
    put(bridge_rail(W1[1] + 1), over=W1[1] + 2, cap=True)
    # where the water goes under, showing either side of the planks
    for y in (W1[0] - 2, W1[0] - 1, W1[1] + 1, W1[1] + 2):
        for x in range(238, 250):
            a[y, x, :3] = rgb(art.WATER[5 if (x + y) % 3 else 6])
    # stepping stones into the big pool on its left, and into the top pool


# ══════════ the bathhouse ══════════

def draw_house(mc, L, ctx):
    """The bathhouse, top left: dark cedar boards in a timber frame on a stone footing, two paper windows lit warm, the
    doorway hung with an indigo curtain (the hot springs' mark on it, white), a little board over it; its roof under a
    thick quilt of snow with icicles all along the eave; on the porch, a bench against the wall, the baskets for clothes
    on their shelf, towels on a rail, a pair of sandals at the step, and the bronze bell by the door."""
    rgb, mix, shade, tint, Mat, Cv, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.noise, mc.hsh
    put, at, at_tl, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['shadow']
    x0, x1, eave, foot = HOUSE
    T = L['things']
    TM = art.TIMBER

    def house(c):
        # the front wall: vertical boards, a frame of posts and a rail
        for y in range(eave, foot + 1):
            for x in range(x0, x1 + 1):
                b = (x - x0) // 4
                col = TM.base if b % 3 else mix(TM.base, TM.hi, 0.2)
                if (x - x0) % 4 == 0:
                    col = shade(TM.lo, 0.1)
                elif hsh(x, y // 4, 130) % 6 == 0:
                    col = shade(col, 0.12)
                if y < eave + 5:
                    col = shade(col, 0.35 - 0.06 * (y - eave))          # in the eave's shadow
                c.px(x, y, col)
        for px_ in (x0, 52, 86, x1 - 3):                                # the posts
            c.part(mc.rows(px_, eave, px_ + 3, foot), Mat('#3a281a', hi='#5a4030', lo='#22160e'), hi='l', lo='r')
        c.part(mc.rows(x0, 74, x1, 76), Mat('#3a281a', hi='#5a4030', lo='#22160e'), hi='t', lo='b')
        # the footing: rough stones
        for y in range(foot - 3, foot + 1):
            for x in range(x0, x1 + 1):
                bx = (x + (y // 2) * 4) % 8
                col = rgb(art.GRANITE[3 if bx < 6 else 1])
                if y == foot - 3:
                    col = rgb(art.GRANITE[4])
                c.px(x, y, col)
        # the windows: paper screens in a lattice, lit from inside
        for wx0, wx1 in ((14, 46), (96, 146)):
            c.part(mc.rows(wx0 - 1, 50, wx1 + 1, 70), Mat('#3a281a', hi='#5a4030', lo='#22160e'), hi='tl', lo='rb')
            for y in range(51, 70):
                for x in range(wx0, wx1 + 1):
                    col = rgb('#f2dca8') if (x + y) % 5 else rgb('#ead09a')
                    if (x - wx0) % 6 == 5 or (y - 51) % 6 == 5:
                        col = rgb('#6a4a30')                                # the lattice
                    c.px(x, y, col)
            c.rect(wx0, 70, wx1, 71, rgb('#5a4030'))                        # the sill, snow on it
            for x in range(wx0, wx1 + 1):
                c.px(x, 69, art.snow(6) if x < wx1 - 4 else art.snow(4))
        # the doorway: dark inside, warm light, the curtain hung across its top half
        dx0, dx1 = DOOR
        c.rect(dx0, 46, dx1, foot - 3, rgb('#2a1a12'))
        for y in range(62, foot - 3):
            for x in range(dx0 + 2, dx1 - 1):
                c.px(x, y, rgb('#c88a4a') if (x + y) % 4 else rgb('#a86a3a'))      # the warm floor inside
        c.part(mc.rows(dx0 - 2, 44, dx1 + 2, 46), Mat('#3a281a', hi='#5a4030', lo='#22160e'), hi='t', lo='b')
        ind = Mat('#24386a', hi='#3a5490', lo='#14203e')
        for k, (nx0, nx1) in enumerate(((dx0, dx0 + 10), (dx0 + 12, dx1))):         # the curtain, in two
            c.part(mc.rows(nx0, 47, nx1, 63), ind, hi='tl', lo='rb')
            for x in range(nx0, nx1 + 1, 3):
                c.px(x, 63, ind.lo)
        w = rgb('#f4f2ea')
        mx = (dx0 + dx1) // 2
        for k, ox in enumerate((-4, 0, 4)):                                         # the springs' mark: three wisps
            for y in range(50, 56):
                c.px(mx + ox + (1 if (y + k) % 4 < 2 else 0), y, w)
        for x in range(mx - 6, mx + 7):                                             # over its bowl
            c.px(x, 58 + (1 if abs(x - mx) > 4 else 0), w)
        c.px(mx - 6, 57, w); c.px(mx + 6, 57, w)
        # the roof, hipped, seen from above and in front: the ridge along the top, the long front slope down to the
        # eave and the two short hips at the ends, all under a thick quilt of snow (lumpy, lit on the left, in blue
        # shade on the right hip), the snow's rounded lip hanging over the eave; dark tiles where it has slid off
        rx0, rx1, ridge = x0 - 5, x1 + 5, 6
        hip_l, hip_r = x0 + 26, x1 - 26                                             # the ridge's ends
        for y in range(0, eave):
            t = max(0.0, (y - ridge) / (eave - ridge))
            lx = hip_l - (hip_l - rx0) * t if y >= ridge else None
            rxx = hip_r + (rx1 - hip_r) * t if y >= ridge else None
            for x in range(rx0, rx1 + 1):
                if y < ridge:
                    if not (hip_l - 2 <= x <= hip_r + 2) or y < ridge - 3:
                        continue
                    col = art.snow(6) if y == ridge - 3 else art.snow(5)            # the snow heaped on the ridge
                    c.px(x, y, col)
                    continue
                if x < lx - 0.5 or x > rxx + 0.5:
                    continue
                lump = noise(x, y, 8, 131) * 0.5 + noise(x, y, 3, 137) * 0.2
                if x < lx + (hip_l - lx) * 1.0 and x < hip_l and (x - lx) < (y - ridge) * 0.9:
                    v = 0.5 + lump                                                  # the left hip, facing the light
                elif x > hip_r and (rxx - x) < (y - ridge) * 0.9:
                    v = -0.7 + lump                                                 # the right hip, in shade
                else:
                    v = 0.1 + lump - t * 0.35                                       # the front slope
                col = art.snow(6 if v > 0.45 else 5 if v > 0.05 else 4 if v > -0.35 else 3 if v > -0.75 else 2)
                if abs(x - lx) < 1 or abs(x - rxx) < 1:
                    col = art.snow(3) if x > hip_r else art.snow(6)                 # the hips' edges
                if y == ridge:
                    col = art.snow(3)                                               # the crease under the ridge's heap
                c.px(x, y, col)
        for x in range(rx0 + 1, rx1):                                               # the lip over the eave
            dip = 1 if hsh(x // 6, 0, 138) % 3 == 0 else 0
            c.px(x, eave - 5 + dip, art.snow(6) if x < rx1 - 30 else art.snow(5))
            c.px(x, eave - 4 + dip, art.snow(4))
            c.px(x, eave - 3, art.snow(2) if not dip else art.snow(3))
        for x in range(rx0 + 1, rx1):                                               # the eave: tiles' ends, the fascia
            bare = noise(x, 0, 6, 139) > 0.35
            c.px(x, eave - 2, (rgb('#5a5e6a') if x % 4 == 0 else rgb('#3a3e4a')) if bare or x % 4 else art.snow(3))
            c.px(x, eave - 1, rgb('#22242c'))
        # the boiler's flue on the roof, on the right: a black pipe with its cap, snow on the cap
        fx = x1 - 34
        c.part(mc.rows(fx, 8, fx + 4, 22), Mat('#2a2a30', hi='#5a5a66', lo='#121216'), hi='l', lo='r')
        c.part(mc.rows(fx - 2, 5, fx + 6, 7), Mat('#3a3a44', hi='#6a6a76', lo='#1a1a20'), hi='t', lo='b')
        c.rect(fx - 2, 4, fx + 6, 4, art.snow(6)); c.rect(fx - 1, 3, fx + 5, 3, art.snow(5))
        for y in range(22, 25):
            c.rect(fx - 1, y, fx + 5, y, art.snow(3 + (y - 22)))
        art.icicles(c, rx0 + 1, rx1 - 1, eave, seed=133, longest=7)
        # the little board over the door
        bd = Mat('#c8a070', hi='#e0bc8c', lo='#8a6840')
        c.part(mc.rows(mx - 13, 37, mx + 13, 45), bd, hi='t', lo='rb')                 # (a row taller: a dot of board round the word)
        art.tiny(c, mx - art.tiny_w('ONSEN') // 2, 39, 'ONSEN', rgb('#3a2414'))
    put(house)
    mc.block(0, 0, x1 + 4, foot)
    L['things']['flue'] = [x1 - 32, 3]
    L['things']['house'] = [x0, eave, x1 - x0 + 1, foot - eave + 1]
    for wx0, wx1 in ((14, 46), (96, 146)):
        mc.light((wx0 + wx1) // 2, 74, (wx1 - wx0) * 0.8, 16, '#ffd890', 0.25)
    mc.light((DOOR[0] + DOOR[1]) // 2, 84, 22, 14, '#ffc070', 0.25)
    T['windows'] = [[14, 51, 33, 19], [96, 51, 51, 19], [DOOR[0] + 2, 62, DOOR[1] - DOOR[0] - 3, foot - 65]]
    # the porch: decking across, in front of the wall, steps down at the front
    D = art.DECK

    def porch(c):
        for y in range(PORCH[0], PORCH[1] + 1):
            for x in range(x0, x1 + 1):
                r = (y - PORCH[0]) % 5
                col = D.hi if r == 0 else D.lo if r == 4 else D.base
                if hsh(x // 3, y, 134) % 7 == 0 and 0 < r < 4:
                    col = shade(col, 0.1)
                if (x + (y // 5) * 17) % 41 == 0:
                    col = shade(D.lo, 0.2)
                if y == PORCH[1]:
                    col = shade(D.lo, 0.3)
                c.px(x, y, col)
        for y in range(PORCH[0], PORCH[0] + 3):
            for x in range(x0, x1 + 1):
                c.px(x, y, shade(c.get(x, y), 0.3 - 0.1 * (y - PORCH[0])))      # the wall's shadow on it
        c.part(mc.rows(60, PORCH[1] + 1, 96, PORCH[1] + 3), D, hi='t', lo='b')      # the step down
    put(porch)
    for x in range(x0, x1 + 1):                                                     # snow at the porch's edge
        if noise(x, 0, 4, 135) > -0.2:
            mc.base.px(x, PORCH[1] + 1, art.snow(5)) if not 60 <= x <= 96 else None
    shadow(80, PORCH[1] + 5, 72, 3, 0.25, seed=136)
    # the bench against the wall, left of the door
    bench_w = 40

    def bench(c):
        wood = Mat('#8a5e3a', hi='#b07c50', lo='#5a3a20')
        c.part(mc.rows(12, 88, 12 + bench_w, 91), wood, hi='t', lo='b')
        c.rect(13, 89, 11 + bench_w, 89, tint(wood.base, 0.1))
        for lx in (14, 10 + bench_w):
            c.rect(lx, 92, lx + 1, 97, wood.lo); c.px(lx, 92, wood.base)
    put(bench, shadow=True)
    mc.block(12, 86, 12 + bench_w, 96)
    T['porchBench'] = []
    for sx in (22, 42):
        T['porchBench'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=101, ax=sx, ay=108, pose='front', flip=False, hit=[sx - 10, 74, 20, 30]))
    # the baskets on their shelf, right of the door, and the towels on their rail
    bk = art.bath_baskets()
    put(at(bk, 102, 98), shadow=True)
    mc.block(85, 84, 120, 98)
    tr = art.towel_rail()
    put(at(tr, 136, 104), over=104, shadow=True)
    mc.block(122, 84, 150, 104)
    # sandals at the step
    for k, sx in enumerate((66, 72)):
        sd = Cv(4, 7)
        sd.part(mc.rows(0, 0, 3, 6), Mat('#c8a070', hi='#e0bc8c', lo='#8a6840'), hi='tl', lo='rb')
        sd.px(1, 1, rgb('#c8323a')); sd.px(2, 1, rgb('#c8323a')); sd.px(1, 2, rgb('#c8323a'))
        put(at(sd, sx, 110))
    # the bell, hung from the eave by the door
    bl = art.bell()
    bx, by = DOOR[1] + 6, 41
    put(at_tl(bl, bx - 4, by), over=PORCH[0] + 2)
    T['bell'] = dict(box=[bx - 7, by - 2, 15, 22], at=[bx, by + 6], foot=[bx + 2, 96])


# ══════════ the tea stand ══════════

def draw_stand(mc, L, ctx):
    """The tea stand, left of the walkway down: a little open-fronted booth of cedar under a snowy shingle roof, a red
    curtain across its top with TEA on a board, its counter laid with cups and a teapot, tins on the shelf behind, a red
    paper lantern at the corner; the kettle on its brazier beside it, steaming; and in front, two red felt benches
    under a big red parasol."""
    rgb, mix, shade, tint, Mat, Cv, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.noise, mc.hsh
    put, at, at_tl, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['shadow']
    x0, x1, top, foot = STAND
    T = L['things']
    C = art.CEDAR
    wood = Mat('#7a5232', hi='#9e7048', lo='#4e321c')

    def stand(c):
        # the back wall inside, and its shelf of tins
        for y in range(top + 16, foot - 18):
            for x in range(x0 + 3, x1 - 3):
                col = shade(wood.base, 0.35) if (x - x0) % 5 else shade(wood.lo, 0.3)
                c.px(x, y, col)
        c.part(mc.rows(x0 + 4, top + 26, x1 - 4, top + 27), wood, hi='t', lo='b')
        for k, xx in enumerate(range(x0 + 8, x1 - 8, 9)):
            col = ('#2e6a4a', '#c8a040', '#8a2a2a', '#2e4a86', '#c8a040', '#5a3a6a', '#2e6a4a', '#8a2a2a', '#c8a040')[k % 9]
            m = Mat(col, hi=tint(rgb(col), 0.35), lo=shade(rgb(col), 0.3))
            c.part(mc.rows(xx, top + 19, xx + 5, top + 25), m, hi='tl', lo='rb')
            c.rect(xx, top + 19, xx + 5, top + 19, rgb('#c8ccd2'))
        # the counter: its top, laid with cups and a pot; its front, boards
        c.part(mc.rows(x0 + 1, foot - 20, x1 - 1, foot - 17), C, hi='t', lo='b')
        for y in range(foot - 16, foot + 1):
            for x in range(x0 + 1, x1):
                col = C.base if ((x - x0) // 6) % 2 else mix(C.base, C.lo, 0.25)
                if (x - x0) % 6 == 0:
                    col = shade(C.lo, 0.2)
                if y == foot:
                    col = shade(C.lo, 0.3)
                c.px(x, y, col)
        for k, cx_ in enumerate((x0 + 14, x0 + 22, x0 + 30, x0 + 58, x0 + 66)):
            cup = Mat('#e8eee8', hi='#ffffff', lo='#a8b4ac') if k % 2 else Mat('#9ac4b0', hi='#c4e4d4', lo='#5a8a74')
            c.part(mc.rows(cx_, foot - 23, cx_ + 3, foot - 20), cup, hi='tl', lo='rb')
            c.px(cx_ + 1, foot - 23, rgb('#6a9a4a'))                                   # green tea in it
        pot = Mat('#5a3a2a', hi='#8a5a3a', lo='#3a2418')
        c.part(mc.ellipse(x0 + 44, foot - 23, 5, 3.6), pot, hi='tl', lo='rb')
        c.rect(x0 + 42, foot - 27, x0 + 46, foot - 27, pot.lo); c.px(x0 + 44, foot - 28, pot.hi)
        c.rect(x0 + 49, foot - 25, x0 + 51, foot - 24, pot.base)
        c.part(mc.rows(x0 + 74, foot - 26, x0 + 84, foot - 21), Mat('#e8e0c8', hi='#fffaf0', lo='#a8a088'), hi='tl', lo='rb')
        for k in range(3):                                                             # a plate of sweet dumplings
            c.px(x0 + 76 + k * 3, foot - 24, rgb(('#f4b4c4', '#f4f2ea', '#8ac46a')[k])); c.px(x0 + 77 + k * 3, foot - 24, rgb(('#e898ac', '#d8d4c8', '#6aa44a')[k]))
        # the posts at the front corners
        for px_ in (x0, x1 - 3):
            c.part(mc.rows(px_, top + 12, px_ + 3, foot), Mat('#3a281a', hi='#5a4030', lo='#22160e'), hi='l', lo='r')
        # the red curtain across the top, in panels, TEA on a board in the middle
        red = Mat('#b82e32', hi='#e05a50', lo='#7a1a20')
        for k in range(6):
            nx0 = x0 + 4 + k * 14
            c.part(mc.rows(nx0, top + 12, nx0 + 12, top + 20), red, hi='tl', lo='rb')
            c.px(nx0 + 6, top + 20, red.lo)
        # the roof: shingles under snow, its eave dripping icicles
        for y in range(top, top + 12):
            for x in range(x0 - 4, x1 + 5):
                v = noise(x, y, 9, 140) * 0.6 - (x - x0) / (x1 - x0) * 0.6 + 0.2
                col = art.snow(6 if v > 0.2 else 5 if v > -0.25 else 4)
                if y > top + 8:
                    col = art.snow(3 if y > top + 9 else 4)
                c.px(x, y, col)
        for x in range(x0 - 4, x1 + 5):
            c.px(x, top + 11, rgb('#5a3a24') if x % 3 else rgb('#7a5232'))
        art.icicles(c, x0 - 3, x1 + 4, top + 12, seed=141, longest=5)
        # TEA on a board hung on the eave's front, over the curtain (after the roof, so the icicles do not cross it)
        bd = Mat('#e8dcc0', hi='#fffaf0', lo='#a89a7a')
        mx = (x0 + x1) // 2
        c.part(mc.rows(mx - 11, top + 10, mx + 11, top + 20), bd, hi='t', lo='rb')
        mc.sign(c, mx - mc.sign_width('TEA') // 2, top + 12, 'TEA', 1, rgb('#2a1a12'))
    put(stand, over=foot)
    mc.block(x0 - 2, top, x1 + 2, foot)
    shadow((x0 + x1) // 2 + 4, foot + 3, (x1 - x0) // 2 + 6, 3, 0.35, seed=142)
    # the red paper lantern hanging at the right front corner
    def lantern(c):
        lx, ly = x1 - 1, top + 22
        c.rect(lx, top + 12, lx, ly - 4, rgb('#2a1a12'))
        c.part(mc.ellipse(lx, ly + 2, 4, 6), Mat('#e0443a', hi='#ff8a6a', lo='#9a2026'), hi='tl', lo='rb')
        for y in (ly - 1, ly + 2, ly + 5):
            c.rect(lx - 3, y, lx + 3, y, rgb('#b82e32'))
        c.rect(lx - 2, ly - 4, lx + 2, ly - 4, rgb('#2a1a12')); c.rect(lx - 2, ly + 8, lx + 2, ly + 8, rgb('#2a1a12'))
        c.px(lx - 1, ly + 1, rgb('#ffd0a0'))
    put(lantern, over=foot + 1)
    mc.light(x1 - 1, top + 24, 26, 20, '#ff9a6a', 0.25)
    mc.light((x0 + x1) // 2, foot - 22, 44, 16, '#ffd890', 0.2)
    T['standLantern'] = [x1 - 1, top + 24]
    T['stand'] = [x0, top, x1 - x0 + 1, foot - top + 1]
    L['spots'] = [['fridge', x0, top + 10, x1 - x0 + 1, foot - top - 9]]  # 'Grab a drink' (has coffee)
    # the brazier and its kettle, beside the stand
    br, spout = art.brazier()
    bx, bfoot = 112, 196
    shadow(bx + 2, bfoot + 1, 11, 2, 0.35, seed=143)
    put(at(br, bx, bfoot), over=bfoot)
    mc.block(bx - 9, bfoot - 6, bx + 9, bfoot)
    T['kettle'] = [bx - br.w // 2 + spout[0], bfoot - br.h + 1 + spout[1]]
    T['coals'] = [bx, bfoot - 9]
    mc.light(bx, bfoot - 8, 18, 10, '#ff7a3a', 0.25)
    # the red benches, and the parasol over them
    T['teaBench'] = []
    for bx0 in (16, 62):
        rb = art.red_bench(40)
        put(at_tl(rb, bx0, 232), shadow=True)
        mc.block(bx0, 232, bx0 + 39, 244)
        for sx in (bx0 + 10, bx0 + 30):
            T['teaBench'].append(len(L['seats']))
            L['seats'].append(dict(x=sx, y=248, ax=sx, ay=256, pose='front', flip=False, hit=[sx - 10, 220, 20, 30]))
    ps = art.parasol()
    put(at(ps, 59, 238), over=238)
    mc.block(57, 234, 60, 238)


# ══════════ the deck ══════════

def draw_deck(mc, L, ctx):
    """The deck on the right: cedar decking, swept, snow at its edges; a barrel on it with its ladder, a bucket, a towel
    on a hook."""
    rgb, mix, shade, tint, Mat, Cv, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.noise, mc.hsh
    put, at, at_tl, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['shadow']
    dx0, dx1, dy0, dy1 = DECK
    T = L['things']
    D = art.DECK

    def deck(c):
        for y in range(dy0, dy1 + 1):
            for x in range(dx0, dx1 + 1):
                r = (y - dy0) % 5
                col = D.hi if r == 0 else D.lo if r == 4 else D.base
                if hsh(x // 3, y, 150) % 7 == 0 and 0 < r < 4:
                    col = shade(col, 0.1)
                if (x + (y // 5) * 17) % 29 == 0:
                    col = shade(D.lo, 0.2)
                if y == dy1:
                    col = shade(D.lo, 0.3)
                c.px(x, y, col)
        c.part(mc.rows(dx0, dy1 + 1, dx1, dy1 + 3), Mat('#5a4230', hi='#7a5a42', lo='#3a2a1e'), hi='t', lo='b')    # its edge
    put(deck)
    a = mc.base.a
    for x in range(dx0, dx1 + 1):
        for k in range(3):
            if noise(x, k, 4, 151) > -0.2 + k * 0.3:
                a[dy0 + k, x, :3] = art.snow(6 - k)                  # snow drifted along its back edge
    shadow((dx0 + dx1) // 2, dy1 + 5, (dx1 - dx0) // 2 + 2, 3, 0.3, seed=152)
    # the barrel, and its ladder on its left
    br = art.barrel()
    bx, bfoot = BARREL
    left, topy = bx - br.w // 2, bfoot - br.h + 1
    shadow(bx + 5, bfoot + 1, 19, 4, 0.4, seed=153)
    put(at(br, bx, bfoot), shadow=True)
    # its front (the staves below the rim's middle and the near rim) in front of whoever is in it
    front = Cv(br.w, br.h)
    icx, icy, irx, iry = art.BARREL_IN
    for y in range(int(icy) + 1, br.h):
        for x in range(br.w):
            col = br.get(x, y)
            if col is None:
                continue
            if ((x - icx) / irx) ** 2 + ((y - icy) / iry) ** 2 >= 1:
                front.px(x, y, col)
    put(at(front, bx, bfoot), over=bfoot + 2)
    ld = art.ladder()
    put(at(ld, left - 3, bfoot), over=bfoot + 1)
    mc.block(left - 9, bfoot - 16, left + br.w, bfoot)
    # a bucket and a towel hook on the deck
    bk = art.bucket()
    put(at(bk, 500, 200), over=200, shadow=True)
    mc.block(494, 196, 506, 200)

    def hook(c):
        c.rect(500, 156, 501, 186, rgb('#5a3c28')); c.px(500, 156, rgb('#7a5a3c'))
        c.rect(497, 160, 503, 160, rgb('#3a2418'))
        c.part(mc.rows(496, 161, 504, 176), Mat('#f4f2ea', hi='#ffffff', lo='#b8b6ae'), hi='tl', lo='rb')
        c.rect(497, 168, 503, 168, rgb('#2e4a86')); c.rect(497, 170, 503, 170, rgb('#2e4a86'))
    put(hook, over=186, cap=True)
    mc.block(496, 182, 504, 186)

    def deck_lamp(c):                                                   # a paper lantern on an arm off the hook's post
        c.rect(501, 150, 501, 156, rgb('#5a3c28')); c.rect(486, 150, 501, 150, rgb('#5a3c28')); c.px(486, 150, rgb('#7a5a3c'))
        c.rect(486, 151, 486, 153, rgb('#2a1a12'))
        c.part(mc.ellipse(486, 158, 3.5, 4.5), Mat('#f4e2b0', hi='#fff8e0', lo='#c8a870'), hi='tl', lo='rb')
        for y in (156, 159):
            c.rect(483, y, 489, y, rgb('#c8a870'))
        c.rect(484, 163, 488, 163, rgb('#2a1a12')); c.px(485, 157, rgb('#ffffff'))
    put(deck_lamp, over=200, cap=True)
    mc.light(486, 168, 40, 28, '#ffd890', 0.24)
    T['deckLamp'] = [486, 158]
    # a rail round the deck's back and its right side, cedar, snow along it
    rail = Mat('#7a5232', hi='#9e7048', lo='#4e321c')

    def rails(c):
        for x in range(440, dx1 + 1, 14):
            c.part(mc.rows(x, dy0 - 12, x + 1, dy0 + 1), rail, hi='l', lo='r')
        c.part(mc.rows(438, dy0 - 12, dx1 + 1, dy0 - 11), rail, hi='t', lo='b')
        c.part(mc.rows(438, dy0 - 6, dx1 + 1, dy0 - 6), rail, hi='t', lo='b')
        for y in range(dy0, dy1 - 10, 14):
            c.part(mc.rows(dx1 - 1, y - 12, dx1, y + 1), rail, hi='l', lo='r')
        c.part(mc.rows(dx1 - 1, dy0 - 12, dx1, dy1 - 12), rail, hi='l', lo='r')
    put(rails, cap=True)
    mc.block(436, dy0 - 12, dx1 + 2, dy0)
    mc.block(dx1 - 3, dy0, dx1 + 2, dy1 - 10)


# ══════════ the stone lanterns ══════════

def draw_lanterns(mc, L, ctx):
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    T['lanterns'] = []
    for k, (x, y) in enumerate(LANTERNS):
        ln, glow = art.stone_lantern()
        shadow(x + 3, y + 1, 9, 2, 0.35, seed=160 + k)
        put(at(ln, x, y), over=y)
        mc.block(x - 6, y - 4, x + 6, y)
        gx, gy = x - ln.w // 2 + glow[0], y - ln.h + 1 + glow[1]
        T['lanterns'].append([gx, gy])
        mc.light(gx, gy + 6, 34, 24, '#ffc870', 0.22)


# ══════════ the rest: boulders, the snowman, a bench by the lower pool ══════════

def draw_props(mc, L, ctx):
    rgb, mix, shade, tint, Mat, Cv, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.noise, mc.hsh
    put, at, at_tl, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['shadow']
    T = L['things']
    # boulders in the snow here and there
    for k, (x, y, w, h) in enumerate(((176, 112, 16, 11), (352, 160, 18, 12), (404, 186, 14, 10), (114, 226, 12, 9), (232, 226, 14, 10),
                                       (480, 106, 20, 13), (420, 64, 16, 11), (248, 72, 0, 0))):
        if not w:
            continue
        b = art.boulder(w, h, seed=170 + k, cap=0.55)
        shadow(x + 4, y + 1, w * 0.6, 3, 0.35, seed=k + 171)
        put(at(b, x, y), over=y)
        mc.block(x - w // 2 + 2, y - h // 2, x + w // 2 - 2, y)
    # shrubs buried in snow, along the edges and in the corners
    for k, (x, y, w, h, kind) in enumerate(((164, 210, 18, 12, 'ever'), (112, 206, 14, 10, 'twig'), (380, 176, 20, 13, 'ever'),
                                             (12, 212, 18, 12, 'ever'), (98, 262, 16, 10, 'ever'),
                                             (474, 252, 18, 12, 'twig'), (390, 126, 14, 9, 'twig'), (168, 102, 12, 8, 'ever'),
                                             (330, 262, 16, 9, 'ever'), (438, 128, 16, 10, 'ever'), (14, 122, 16, 10, 'twig'))):
        sh = art.snow_shrub(w, h, seed=200 + k, kind=kind)
        shadow(x + 3, y + 1, w * 0.55, 2.5, 0.3, seed=k + 201)
        put(at(sh, x, y), over=y)
        mc.block(x - w // 2 + 3, y - h // 2, x + w // 2 - 3, y)
    # firewood for the boiler, stacked against the bathhouse's end
    wp = art.woodpile()
    put(at(wp, 168, 84), over=84, shadow=True)
    mc.block(154, 70, 182, 84)
    mc.block(154, 84, 168, 92)                                         # (the corner between it and the porch)
    # bath buckets stacked by the top pool
    ok = art.oke_stack()
    shadow(190, 100, 14, 2, 0.3, seed=210)
    put(at(ok, 188, 99), over=99, shadow=True)
    mc.block(175, 92, 202, 99)
    # the signpost where the walkways meet
    sp = art.signpost([('BATHS', 'l'), ('DECK', 'r'), ('BUS', 'l')])
    shadow(150, 115, 5, 1.5, 0.35, seed=211)
    put(at(sp, 150, 114), over=114)
    mc.block(146, 110, 154, 114)
    # a shovel stuck in the bank by the path, a sled leant beside it
    sv = art.shovel()
    put(at(sv, 104, 268), over=268)
    sl = art.sled()
    put(at(sl, 118, 268), over=268)
    mc.block(98, 262, 124, 268)
    # the snowman (the page draws it, finished): its patch of rolled-up snow
    sx, sy = SNOWMAN
    for y in range(sy - 8, sy + 6):
        for x in range(sx - 26, sx + 18):
            d = ((x - sx + 4) / 22) ** 2 + ((y - sy) / 6) ** 2
            if d < 1 and hsh(x, y, 180) % 3 and mc.base.get(x, y):
                mc.base.px(x, y, mix(mc.base.get(x, y), rgb('#9aabc2'), 0.3))   # where the snow was rolled up off the ground
    mc.block(sx - 9, sy - 4, sx + 9, sy)
    T['snowman'] = dict(foot=[sx, sy])
    # a cedar bench by the lower pool, looking up at the big one
    wood = Mat('#8a5e3a', hi='#b07c50', lo='#5a3a20')
    bw = 44

    def bench(c):
        c.part(mc.rows(196, 256, 196 + bw, 259), wood, hi='t', lo='b')
        c.part(mc.rows(196, 262, 196 + bw, 268), wood, hi='t', lo='b')
        c.rect(196, 264, 196 + bw, 264, wood.lo)
        for lx in (199, 192 + bw):
            c.rect(lx, 269, lx + 1, 272, wood.lo)
    put(bench, over=272, cap=True)
    mc.block(196, 254, 196 + bw, 272)
    T['lowBench'] = []
    for sx_ in (207, 229):
        T['lowBench'].append(len(L['seats']))
        L['seats'].append(dict(x=sx_, y=263, ax=sx_, ay=246, pose='back', flip=False, hit=[sx_ - 11, 230, 22, 42]))


def draw_stop(mc, L, ctx):
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=190)
    put(at(pole, *STOP), over=STOP[1], cap=True)
    mc.block(STOP[0] - 4, STOP[1] - 30, STOP[0] + 2, STOP[1])
    bus.route(L)
    mc.light(STOP[0] + 12, STOP[1] - 8, 40, 22, '#fff0c8', 0.3)
    T['stopLight'] = [STOP[0] + 12, STOP[1] - 14]
