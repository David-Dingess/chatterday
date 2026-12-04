"""The lazy river: out on the bus, a water park's lazy river seen from above. A channel of clear turquoise water runs in a
winding closed loop round an island, its coping of cream bullnose stones, a band of blue mosaic tile at the waterline,
its painted blue bed showing through the water (the page draws the current over it, ripples moving round the loop).

On the island: the tiki bar under its thatched roof with its stools (drinks), loungers under umbrellas, the lifeguard's
stand, palms. Two footbridges cross the river to it, one at each end. Round the outside: the sandy beach entry with its
steps and the rack of inner tubes, the rock waterfall pouring on to the river from the far bank (you float through it),
arching sprays, the tipping bucket on its frame over the channel, the water slide's tower and its flume dropping into
the channel, decking, tropical planting, towels on rails, the snack shack; along the bottom the fence and the gate, the
pavement where the bus stops and the road.

Float: take a tube at the beach and get in; the current carries you round, lying back in it. The duck race board, the
slide's tower and the rules are scenery. The page is client/src/basement/river.tsx, the server
server/basement/river.ts, the numbers both use river-logic.ts. SHELL = False: no basement, its own ground. No seasons
(it is always summer at a water park); the night is underwater lights, tiki torches and strings of bulbs."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'The lazy river'
BLURB = 'Grab a tube and float the loop'
ORDER = 1260
SHELL = False
VIGNETTE = 0.12
GROUND = (6, 6, 522, 300)                        # where feet may go (less the water, which is blocked cell by cell)
EXTRA = {}


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


bus = _load('bus_art')
camp = _load('camp_art')
be = _load('beach_art')                          # (the beach's lifeguard chair, read, never changed)
art = _load('river_art')
mo = art.mo

# ── the loop ──
CX, CY, AX, AY, NSE = 266, 146, 160, 76, 3.4     # the centre line: a rounded box (a superellipse), wound a little
HWX, HWY = 22, 17                                # the channel's half-width across (on an up-and-down stretch) and down
STEP = 3                                         # the centre line is kept as points this far apart
WALK = (284, 300)                                # the pavement along the bottom (riders wait on it)
KERB = (301, 303)
ROAD = (304, 333)
BUS_LANE = 333
FENCE = 278                                      # the foot of the park's fence along the bottom
GATE = (80, 128)                                 # the gate in it, x0, x1
STOP = (40, 297)                                 # the foot of the bus stop's pole
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (56, 299): the bus stands over x 12..162


def _raw(th):
    c, s = math.cos(th), math.sin(th)
    xn = math.copysign(abs(c) ** (2 / NSE), c)
    yn = math.copysign(abs(s) ** (2 / NSE), s)
    x = CX + AX * xn
    y = CY + AY * yn
    y += 6 * math.sin(math.pi * 1.5 * xn + 0.5) * abs(s) ** 3          # a meander along the top and the bottom
    x += 5 * math.sin(math.pi * yn + 0.3) * abs(c) ** 3                 # and a gentler one down each end
    return x, y


def loop_points():
    """The centre line, clockwise on the picture (east along the top), resampled every STEP dots: for each point its
    x, y, the outward normal (away from the island), the channel's half-width there along that normal, and the
    curvature (positive turning toward the island)."""
    n = 6000
    raw = [_raw(2 * math.pi * k / n) for k in range(n)]
    cum = [0.0]
    for k in range(1, n + 1):
        a, b = raw[k - 1], raw[k % n]
        cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    total = cum[-1]
    m = int(total // STEP)
    step = total / m
    pts = []
    j = 0
    for i in range(m):
        s = i * step
        while cum[j + 1] < s:
            j += 1
        t = (s - cum[j]) / max(1e-9, cum[j + 1] - cum[j])
        a, b = raw[j], raw[(j + 1) % n]
        pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    out = []
    for i in range(m):
        p0, p1 = pts[i - 1], pts[(i + 1) % m]
        tx, ty = p1[0] - p0[0], p1[1] - p0[1]
        ln = math.hypot(tx, ty)
        tx, ty = tx / ln, ty / ln
        nx, ny = ty, -tx                                                 # outward: the island is on the right
        hw = math.hypot(HWX * nx, HWY * ny)
        a0 = math.atan2(pts[i][1] - p0[1], pts[i][0] - p0[0])
        a1 = math.atan2(p1[1] - pts[i][1], p1[0] - pts[i][0])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        out.append([pts[i][0], pts[i][1], nx, ny, hw, da / step])
    return out, step


LOOP, LSTEP = loop_points()
LEN = LSTEP * len(LOOP)


def at_s(s, u=0.0):
    """The point s along the centre line, u of the half-width out from it (out: away from the island)."""
    s %= LEN
    i = int(s // LSTEP)
    f = s / LSTEP - i
    a, b = LOOP[i], LOOP[(i + 1) % len(LOOP)]
    x = a[0] + (b[0] - a[0]) * f
    y = a[1] + (b[1] - a[1]) * f
    nx, ny, hw = a[2] + (b[2] - a[2]) * f, a[3] + (b[3] - a[3]) * f, a[4] + (b[4] - a[4]) * f
    return x + nx * hw * u, y + ny * hw * u


def s_near(x, y):
    """The s of the centre line's point nearest (x, y)."""
    best, bi = 1e9, 0
    for i, p in enumerate(LOOP):
        d = (p[0] - x) ** 2 + (p[1] - y) ** 2
        if d < best:
            best, bi = d, i
    return bi * LSTEP


def field():
    """For every dot of the picture: how far across the channel it is (lat: -1 the island's edge, 1 the outer edge;
    beyond 1 in magnitude, out of the water) and where along the loop (s). Outside the loop's box, lat is 9."""
    H, W = 334, 528
    P = np.array([[p[0], p[1]] for p in LOOP])
    N = np.array([[p[2], p[3]] for p in LOOP])
    HW = np.array([p[4] for p in LOOP])
    lat = np.full((H, W), 9.0)
    sm = np.zeros((H, W))
    ys, xs = np.mgrid[0:H, 0:W]
    for y0 in range(0, H, 16):
        yy, xx = ys[y0:y0 + 16].ravel(), xs[y0:y0 + 16].ravel()
        d = (xx[:, None] - P[None, :, 0]) ** 2 + (yy[:, None] - P[None, :, 1]) ** 2
        k = d.argmin(axis=1)
        dx, dy = xx - P[k, 0], yy - P[k, 1]
        l = (dx * N[k, 0] + dy * N[k, 1]) / HW[k]
        along = -dx * N[k, 1] + dy * N[k, 0]
        lat[y0:y0 + 16] = l.reshape(-1, W)
        sm[y0:y0 + 16] = ((k * LSTEP + along) % LEN).reshape(-1, W)
    return lat, sm


LAT, SMAP = field()
WATER = np.abs(LAT) <= 1.0
COPE = (np.abs(LAT) > 1.0) & (np.abs(LAT) <= 1.0 + 4.5 / 17)
ISLAND = (LAT < -1.0) & (np.abs(LAT) < 8)


def island_at(x, y):
    """Whether (x, y) is on the island (inside the loop, past its coping)."""
    if not (0 <= x < 528 and 0 <= y < 334):
        return False
    return bool(LAT[int(y), int(x)] < -1.27)


def outside_at(x, y):
    if not (0 <= x < 528 and 0 <= y < 334):
        return False
    return bool(LAT[int(y), int(x)] > 1.27)


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    art.setup(mc)
    camp.setup(mc)
    be.setup(mc)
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
        """A shadow on the ground, cool and soft at its edge."""
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + noise(x, y, 9, seed) * 0.2
                if d <= 1 and (d < 0.74 or (x + y) % 2 == 0) and 0 <= x < W and 0 <= y < H:
                    base.px(x, y, mix(base.get(x, y) or (0, 0, 0), (24, 40, 60), k))

    ctx = dict(put=put, at=at, at_tl=at_tl, shadow=shadow)
    base.a[..., 3] = 255
    T['torches'], T['bulbs'], T['lamps'], T['decks'] = [], [], [], []
    L['spots'] = []
    R = globals()
    art.draw_ground(mc, L, ctx, R)
    art.draw_water(mc, L, ctx, R)
    draw_beach_sand(mc, L, ctx)
    art.draw_road(mc, L, ctx, R)
    draw_steps(mc, L, ctx)
    draw_jungle(mc, L, ctx)
    draw_waterfall(mc, L, ctx)
    draw_sprays(mc, L, ctx)
    draw_bridges(mc, L, ctx)
    draw_island(mc, L, ctx)
    draw_beach(mc, L, ctx)
    draw_bucket(mc, L, ctx)
    draw_slide(mc, L, ctx)
    draw_shack(mc, L, ctx)
    draw_edges(mc, L, ctx)
    draw_details(mc, L, ctx)
    draw_stop(mc, L, ctx)
    T['busLane'] = BUS_LANE
    T['status'] = 'On the lazy river'
    T['bg'] = 'var(--river-bg, #6aa86a)'
    T['loop'] = dict(pts=[[round(p[0], 2), round(p[1], 2), round(p[2], 4), round(p[3], 4), round(p[4], 2), round(p[5], 5)] for p in LOOP], step=round(LSTEP, 5), len=round(LEN, 3))
    block_water(mc, L)
    cm = mc.Cv(W, H)                                                    # the water's shape: the page lights it after dark
    for y, x in zip(*np.nonzero(WATER)):
        cm.px(int(x), int(y), (255, 255, 255))
    EXTRA['chanmask'] = cm.a


def block_water(mc, L):
    """Nobody walks in the river: every walking cell whose middle is in the water is blocked (in runs along each row;
    the grid pads a block by 9 across and 1 up and 4 down, so each is given that much less), but for the bridges'
    decks."""
    CELL = mc.CELL
    decks = L['things'].get('decks', [])
    for r in range(334 // CELL + 1):
        y = r * CELL + CELL // 2
        run = None
        for c in range(528 // CELL + 1):
            x = c * CELL + CELL // 2
            wet = y < 334 and x < 528 and abs(LAT[y, x]) <= 1.12 and not any(d[0] <= x <= d[0] + d[2] and d[1] <= y <= d[1] + d[3] for d in decks)
            if wet and run is None:
                run = x
            if (not wet or c == 528 // CELL) and run is not None:
                x1 = (x - CELL) if not wet else x
                mc.block(run + 9, y + 1, x1 - 9, y - 4)
                run = None


# ══════════ where things are on the loop (s: how far along the centre line, from the right-hand end, clockwise) ══════════
ENTRY_S = 150                                    # the beach: tubes go in here
LAP_S = 140                                      # the lap line, just upstream of it (a lap is from here round to here)
STEPS = [dict(s=150, side=1, beach=True), dict(s=300, side=-1), dict(s=705, side=-1), dict(s=822, side=1), dict(s=335, side=1)]
FALL_S = (556, 604)                              # the waterfall pours on the outer half of the channel here
SPRAY_S = (650, 676, 702)
BUCKET_S = 250
BRIDGE_S = (410, 15)                             # the left-hand bridge and the right-hand one


def draw_beach_sand(mc, L, ctx):
    """The beach entry: on the outer bank of the bottom stretch the coping gives way to sand that runs down into the
    river, wet and dark at the water's edge, a line of foam, the sandy bottom shining through the shallows."""
    rgb, mix, shade, hsh = mc.rgb, mc.mix, mc.shade, mc.hsh
    a = mc.base.a
    s0, s1 = 112, 188
    for y in range(180, 285):
        for x in range(260, 420):
            l, s = LAT[y, x], SMAP[y, x]
            if not (s0 <= s <= s1) or l < 0.45 or l > 4.5:
                continue
            edge = min(s - s0, s1 - s) / 14.0                          # (it narrows at its ends)
            reach = 0.45 + 0.4 * (1 - min(1.0, edge))
            if l < reach:
                continue
            if l > 2.6 + 1.6 * min(1.0, edge) + 0.3 * mc.noise(x, y, 6, 300):
                continue
            sd = art.sand(x, y)
            if l < 1.0:
                k = (l - reach) / max(0.05, 1.0 - reach)                # under the water: sand seen through it
                col = mix(tuple(int(v) for v in a[y, x, :3]), sd, 0.25 + 0.45 * k)
                if l > 0.93 and hsh(x, y, 301) % 3:
                    col = mix(col, rgb('#ffffff'), 0.55)                # the foam line
            elif l < 1.25:
                col = shade(sd, 0.22)                                   # wet sand
            elif l < 1.4:
                col = shade(sd, 0.1)
            else:
                col = sd
            a[y, x, :3] = col


def draw_steps(mc, L, ctx):
    T = L['things']
    T['steps'] = []
    for st in STEPS:
        side = st['side']
        if not st.get('beach'):
            art.draw_steps(mc, globals(), st['s'], side)
        land = at_s(st['s'], side * (2.5 if st.get('beach') else 1.85))
        T['steps'].append(dict(s=st['s'], side=side, land=[round(land[0]), round(land[1])]))
    # the lap line: a stripe of red and white mosaic across the channel's bed
    a = mc.base.a
    for y in range(334):
        for x in range(528):
            if abs(LAT[y, x]) < 0.93 and abs(((SMAP[y, x] - LAP_S + LEN / 2) % LEN) - LEN / 2) < 1.6:
                cur = tuple(int(v) for v in a[y, x, :3])
                a[y, x, :3] = mc.mix(cur, mc.rgb('#ffffff') if (x + y) // 2 % 2 else mc.rgb('#e8343a'), 0.45)
    # lamps in the far wall, every so often (the page lights them after dark)
    for s in range(20, int(LEN), 64):
        o, i_ = at_s(s, 1.0), at_s(s, -1.0)
        side = 1 if o[1] < i_[1] - 4 else -1 if i_[1] < o[1] - 4 else 1
        x, y = at_s(s, side * 0.8)
        x, y = int(round(x)), int(round(y))
        art.draw_lamp(mc, x, y)
        L['things']['lamps'].append([x, y])
        mc.light(x, y + 4, 30, 14, '#6ae8ff', 0.2)


def draw_jungle(mc, L, ctx):
    """Behind the river along the top: a wall of tropical planting, banana and elephant ears and ginger, palms
    standing out of it, hibiscus and bird of paradise flowering in it, darker at the back."""
    put, at = ctx['put'], ctx['at']
    hsh = mc.hsh
    for row, (y, dark) in enumerate(((14, 0.45), (24, 0.25), (34, 0.05))):
        x = -10 + row * 9
        k = 0
        while x < mc.W + 10:
            w = 26 + hsh(k, row, 310) % 18
            h = 26 + hsh(k, row, 311) % 12
            if not (176 < x < 262 and row == 2):                        # (the waterfall's rocks stand there)
                fl = ('#e83a4a', '#ff8a3a', '#f8d040', None, '#f06aa8')[hsh(k, row, 312) % 5]
                put(at(art.clump(w, h, seed=row * 100 + k, flowers=fl, dark=dark), int(x), y + hsh(k, row, 313) % 4), edge=row == 2)
            x += w * 0.62
            k += 1
    for (px, py, h, lean, seed) in ((26, 30, 24, -5, 1.1), (150, 28, 26, 4, 2.3), (300, 28, 22, -3, 3.7), (420, 30, 26, 6, 0.4)):
        p, _ = art.palm(h, lean, seed)
        put(at(p, px, py))
    mc.block(6, 0, 522, 30)


def draw_waterfall(mc, L, ctx):
    put, at = ctx['put'], ctx['at']
    T = L['things']
    rp, (lx0, lx1, ly) = art.rockpile(98, 60, seed=7)
    ox, oy = 170, -4
    put(at(rp, ox + rp.w // 2, oy + rp.h - 1))
    mc.block(ox + 2, 0, ox + rp.w - 2, 44)
    x0, x1 = ox + lx0, ox + lx1
    land = at_s((FALL_S[0] + FALL_S[1]) / 2, 0.45)[1]
    T['fall'] = dict(x0=x0, x1=x1, top=oy + ly, bot=round(land), s0=FALL_S[0], s1=FALL_S[1])
    EXTRA['fall'] = art.fall_sheet(x1 - x0, max(4, round(land) - (oy + ly))).a
    # spray and mist dampen the coping under it; the water there is churned white (the page adds the moving foam)
    a = mc.base.a
    for y in range(40, 90):
        for x in range(x0 - 10, x1 + 11):
            l, s = LAT[y, x], SMAP[y, x]
            if FALL_S[0] - 6 <= s <= FALL_S[1] + 6 and 0.25 < l < 1.0 and mc.hsh(x, y, 320) % 3 == 0:
                a[y, x, :3] = mc.mix(tuple(int(v) for v in a[y, x, :3]), mc.rgb('#e8fbff'), 0.5)
            elif FALL_S[0] - 6 <= s <= FALL_S[1] + 6 and 1.0 < l < 1.3:
                a[y, x, :3] = mc.shade(tuple(int(v) for v in a[y, x, :3]), 0.15)
    mc.light((x0 + x1) // 2, land, 40, 16, '#8af0ff', 0.2)


def draw_sprays(mc, L, ctx):
    put, at = ctx['put'], ctx['at']
    T = L['things']
    T['sprays'] = []
    for s in SPRAY_S:
        x, y = at_s(s, 1.38)
        x, y = round(x), round(y) + 3
        put(at(art.nozzle(), x, y))
        tx, ty = at_s(s + 16, -0.2)
        T['sprays'].append([x, y - 12, round(tx), round(ty)])
        mc.block(x - 2, y - 3, x + 2, y)


def draw_bridges(mc, L, ctx):
    put, at = ctx['put'], ctx['at']
    T = L['things']
    T['bridges'] = []
    for k, s in enumerate(BRIDGE_S):
        cx, cy = at_s(s)
        hw = LOOP[int(s // LSTEP)][4]
        w = int(2 * hw + 34)
        x0 = int(round(cx - w / 2))
        y0 = int(round(cy - 15))
        far, near = art.bridge(w, seed=k)
        put(lambda c, f=far: c.paste(f, x0, y0))
        # (its near rail is laid over people only above its deck: anybody on the deck, or floating under it, is drawn in
        # front of the bridge, never hidden by it)
        put(lambda c, n=near: c.paste(n, x0, y0), over=y0 + 8)
        for y in range(y0 + 23, y0 + 27):                               # its shadow on the water
            for x in range(x0 + 2, x0 + w - 2):
                if abs(LAT[y, x]) <= 1.0:
                    mc.base.a[y, x, :3] = mc.shade(tuple(int(v) for v in mc.base.a[y, x, :3]), 0.3 - 0.06 * (y - y0 - 23))
        T['decks'].append([x0, y0 + 9, w, 11])
        T['bridges'].append(dict(s=s, x0=x0, x1=x0 + w, top=y0 + 8, bot=y0 + 22))
        mc.block(x0 + 9, y0 + 1, x0 + w - 9, y0 + 4)                     # its far rail (the grid pads it down to the deck)
        mc.block(x0 + 9, y0 + 22, x0 + w - 9, y0 + 22)                   # its near rail
        for ex in (x0 - 5, x0 + w + 5):
            put(at(camp.tiki_torch(), ex, y0 + 22), over=y0 + 22)
            T['torches'].append([ex, y0 + 22 - 38])
            mc.light(ex, y0 + 14, 30, 20, '#ffb050', 0.3)
            mc.block(ex - 2, y0 + 20, ex + 2, y0 + 22)


def draw_island(mc, L, ctx):
    """On the island: the tiki bar and its stools on a deck of boards, the lifeguard's chair looking over the far
    stretch, loungers under umbrellas, palms, torches, strings of bulbs."""
    rgb, mix, shade, tint, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.hsh
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    a = mc.base.a
    for y in range(126, 182):                                           # the deck of boards in front of the bar
        for x in range(206, 332):
            if LAT[y, x] > -1.35:
                continue
            col = rgb('#b88a58')
            k = (y - 126) % 4
            col = tint(col, 0.12) if k == 0 else shade(col, 0.25) if k == 3 else col
            if (x + (y // 4) * 17) % 37 == 0:
                col = shade(col, 0.3)                                   # the boards' ends
            elif hsh(x // 3, y, 330) % 9 == 0:
                col = shade(col, 0.08)
            if x in (206, 331) or y == 181:
                col = shade(col, 0.35)
            a[y, x, :3] = col
    bar, _shelf = art.tiki_bar()
    bx, by = 268, 156
    shadow(bx + 4, by + 2, 50, 4, 0.3, seed=331)
    put(at(bar, bx, by), over=by)
    mc.block(bx - 48, 100, bx + 48, by)
    ox, oy = bx - bar.w // 2, by - bar.h + 1
    T['bar'] = [ox, oy, bar.w, bar.h]
    L['spots'].append(['fridge', ox + 6, oy + 46, bar.w - 12, 30])
    mc.light(bx, by - 20, 70, 34, '#ffc070', 0.3)
    T['stools'] = []
    for k, sx in enumerate(range(bx - 34, bx + 35, 17)):
        put(at(art.stool(), sx, by + 18), shadow=True)
        mc.block(sx - 4, by + 12, sx + 4, by + 18)
        T['stools'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=by + 12, ax=sx, ay=by + 28, pose='back', flip=False, hit=[sx - 8, by - 16, 16, 36]))
    for (tx, ty) in ((210, 132), (326, 132), (212, 180), (324, 180)):
        put(at(camp.tiki_torch(), tx, ty), over=ty)
        T['torches'].append([tx, ty - 38])
        mc.light(tx, ty - 8, 32, 22, '#ffb050', 0.32)
        mc.block(tx - 2, ty - 2, tx + 2, ty)
    tops = []
    for (px, py, h, lean, seed) in ((150, 136, 66, 5, 1.7), (394, 140, 70, -6, 4.1), (346, 112, 58, 4, 5.3)):
        p, (tx, ty) = art.palm(h, lean, seed)
        shadow(px + 14, py + 2, 22, 6, 0.22, seed=int(seed * 10))
        put(at(p, px, py), over=py)
        mc.block(px - 4, py - 3, px + 4, py)
        tops.append((px - p.w // 2 + tx, py - p.h + 1 + ty))

    def strings(c):                                                     # bulbs from the bar's roof to the palms
        T['bulbs'].extend(camp.bulbs(c, bx - 50, 82, tops[0][0], tops[0][1] + 6, 10, every=9))
        T['bulbs'].extend(camp.bulbs(c, bx + 50, 82, tops[2][0], tops[2][1] + 6, 8, every=9))
        T['bulbs'].extend(camp.bulbs(c, tops[2][0], tops[2][1] + 6, tops[1][0], tops[1][1] + 6, 8, every=9))
    put(strings, over=300, edge=False)
    lc, (sx, sy) = be.lifeguard_chair()                                 # the lifeguard's chair
    lx, ly = 186, 120
    shadow(lx + 3, ly + 1, 19, 3, 0.3, seed=340)
    put(at(lc, lx, ly), over=ly)
    mc.block(lx - 19, 92, lx + 19, ly)
    T['guard'] = len(L['seats'])
    L['seats'].append(dict(x=lx - lc.w // 2 + sx, y=ly - lc.h + 1 + sy, ax=lx, ay=ly + 10, pose='back', flip=False, hit=[lx - 18, ly - lc.h + 1 - 30, 36, 60]))
    T['loungers'] = []
    for (x0_, cols) in ((150, ('#e8343a', '#f6efe0')), (362, ('#2a9aa8', '#f6efe0'))):
        lys = 194
        for k, (lx_, stripe) in enumerate(((x0_, '#f08a2a'), (x0_ + 20, '#3ab0a8'))):
            lg = mo.lounger(stripe)
            shadow(lx_ + 2, lys + 1, 8, 2, 0.3, seed=341 + k + x0_)
            put(at(lg, lx_, lys))
            T['loungers'].append(len(L['seats']))
            L['seats'].append(dict(x=lx_, y=lys - 4, ax=lx_ + (12 if k % 2 else -12), ay=lys - 2, pose='front', flip=False, hit=[lx_ - 8, lys - 34, 16, 36]))
            mc.block(lx_ - 6, lys - 26, lx_ + 6, lys - 12)
        um = mo.umbrella(*cols)
        ux = x0_ + 10
        shadow(ux + 10, lys - 30, 20, 7, 0.22, seed=ux)
        put(at(um, ux, lys + 2), over=lys - 22)
        mc.block(ux - 3, lys - 2, ux + 3, lys + 2)


def draw_beach(mc, L, ctx):
    """By the beach entry: the tube rack, where the tubes wait, sitting at the water's edge, the rules, two loungers
    under an umbrella further along, a light post at each end with bulbs strung between."""
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    T['tubes'] = []                                                     # where somebody with a tube waits at the water's edge
    for k in range(10):
        s = 128 + k * 5
        x, y = at_s(s, 1.22)
        lx, ly = at_s(s, 2.1)
        T['tubes'].append(len(L['seats']))
        L['seats'].append(dict(x=round(x), y=round(y), ax=round(lx), ay=round(ly), pose='back', flip=False, only=True, hit=[round(x) - 8, round(y) - 30, 16, 32]))
    T['entry'] = ENTRY_S
    T['lapS'] = LAP_S
    rk = art.tube_rack()
    rx, ry = 398, 274
    shadow(rx + 2, ry + 1, 24, 3, 0.3, seed=350)
    put(at(rk, rx, ry), over=ry)
    mc.block(rx - 24, ry - 10, rx + 24, ry)
    T['rack'] = [rx - rk.w // 2, ry - rk.h + 1, rk.w, rk.h]
    T['rackFoot'] = [rx - 4, ry + 4]
    rs = art.rules_sign()
    put(at(rs, 446, 270), over=270)
    mc.block(442, 266, 450, 270)
    T['edge'] = []                                                      # sit on the edge with your feet in the water
    for s in (196, 208, 220):
        x, y = at_s(s, 1.16)
        lx, ly = at_s(s, 1.75)
        T['edge'].append(len(L['seats']))
        L['seats'].append(dict(x=round(x), y=round(y), ax=round(lx), ay=round(ly) + 4, pose='back', flip=False, hit=[round(x) - 8, round(y) - 30, 16, 32]))
    lys = 272
    for k, (lx_, stripe) in enumerate(((164, '#e8343a'), (184, '#f2c230'))):
        lg = mo.lounger(stripe)
        shadow(lx_ + 2, lys + 1, 8, 2, 0.3, seed=352 + k)
        put(at(lg, lx_, lys))
        T['loungers'].append(len(L['seats']))
        L['seats'].append(dict(x=lx_, y=lys - 4, ax=lx_ + (12 if k % 2 else -12), ay=lys - 2, pose='front', flip=False, hit=[lx_ - 8, lys - 34, 16, 36]))
        mc.block(lx_ - 6, lys - 26, lx_ + 6, lys - 12)
    um = mo.umbrella('#f2c230', '#2f7ad8')
    shadow(184, lys - 30, 20, 7, 0.22, seed=353)
    put(at(um, 174, lys + 2), over=lys - 22)
    mc.block(171, lys - 2, 177, lys + 2)
    p1, p2 = (286, 268), (372, 268)                                     # bulbs across the beach, on two posts
    for (px, py) in (p1, p2):
        put(at(camp.light_post(50), px, py), over=py)
        mc.block(px - 3, py - 3, px + 3, py)
    put(lambda c: T['bulbs'].extend(camp.bulbs(c, p1[0] + 4, p1[1] - 44, p2[0] + 4, p2[1] - 44, 10, every=8)), over=p1[1] + 2, edge=False)
    for (tx, ty) in ((228, 274), (382, 270)):
        T['torches'].append([tx, ty - 38])
        put(at(camp.tiki_torch(), tx, ty), over=ty)
        mc.light(tx, ty - 8, 32, 22, '#ffb050', 0.3)
        mc.block(tx - 2, ty - 2, tx + 2, ty)


def draw_bucket(mc, L, ctx):
    """The tipping bucket: its lattice tower stands on the outer bank, its arm reaching out over the channel; the page
    hangs the bucket from the arm's end, fills it, and tips it."""
    put, shadow = ctx['put'], ctx['shadow']
    T = L['things']
    cx, cy = at_s(BUCKET_S, 0)
    fx, fy = 206, 258
    h = 70
    piv_y = round(cy) - 36
    tw, mx, (px_, py_) = art.bucket_tower(h, round(cx) - fx, (fy - h) - piv_y)
    ox, oy = fx - mx, fy - tw.h + 1
    shadow(fx + 4, fy + 1, 10, 3, 0.3, seed=355)
    put(lambda c: c.paste(tw, ox, oy), over=fy)
    mc.block(fx - 7, fy - 4, fx + 7, fy)
    T['bucket'] = dict(s=BUCKET_S, pivot=[ox + px_, oy + py_], water=[round(cx), round(cy)], z=fy + 1, tower=[ox + mx - 8, oy, 16, tw.h])
    EXTRA['bucket'] = art.bucket_frames().a


def draw_slide(mc, L, ctx):
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    art.draw_flume(mc, ctx)
    tw, top, (sx0, sx1) = art.slide_tower(62)
    fx, fy = 494, 116
    ox, oy = fx - tw.w // 2, fy - tw.h + 1
    shadow(fx + 6, fy + 1, 28, 4, 0.3, seed=360)
    put(at(tw, fx, fy))
    mc.block(ox, 40, ox + tw.w, fy)
    for (x, y, hh) in art.flume_path(1.0)[::26]:
        if hh >= 8:
            mc.block(int(x) - 2, int(y + hh) - 2, int(x) + 2, int(y + hh))


def draw_shack(mc, L, ctx):
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    sh = art.snack_shack()
    fx, fy = 46, 106
    ox, oy = fx - sh.w // 2, fy - sh.h + 1
    shadow(fx + 4, fy + 2, 38, 4, 0.3, seed=370)
    put(at(sh, fx, fy), over=fy)
    mc.block(ox + 1, 36, ox + sh.w - 1, fy)
    L['spots'].append(['fridge', ox + 6, oy + 22, 46, 34])
    T['shack'] = [ox, oy, sh.w, sh.h]
    mc.light(fx - 10, fy - 6, 46, 24, '#ffd890', 0.3)
    far, table, nearb = art.picnic_table()                              # the picnic table in front
    tx0, ty0 = 16, 118
    put(lambda c: c.paste(far, tx0, ty0))
    put(lambda c: c.paste(table, tx0, ty0), over=ty0 + 28)
    put(lambda c: c.paste(nearb, tx0, ty0), over=ty0 + 33)
    mc.block(tx0, ty0 + 9, tx0 + 43, ty0 + 28)
    T['picnic'] = []
    for sx in (tx0 + 12, tx0 + 31):
        T['picnic'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=ty0 + 7, ax=sx, ay=ty0 - 4, pose='front', flip=False, hit=[sx - 9, ty0 - 22, 18, 32]))
    for sx in (tx0 + 12, tx0 + 31):
        T['picnic'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=ty0 + 31, ax=sx, ay=ty0 + 42, pose='back', flip=False, hit=[sx - 9, ty0 + 6, 18, 30]))
    db = art.duck_board()                                               # the duck race's board (scenery), by the left-hand bridge
    dx, dy = 38, 186
    shadow(dx + 2, dy + 1, 15, 3, 0.3, seed=371)
    put(at(db, dx, dy), over=dy)
    mc.block(dx - 15, dy - 6, dx + 15, dy)
    EXTRA['tubes'] = art.tube_sheet().a
    put(at(camp.tiki_torch(), 10, 110), over=110)
    T['torches'].append([10, 110 - 38])
    mc.light(10, 102, 30, 20, '#ffb050', 0.3)
    mc.block(8, 108, 12, 110)


def draw_edges(mc, L, ctx):
    """The fence and its gate along the bottom, a hibiscus hedge inside it, towels drying on rails, an outdoor
    shower, palms in the corners."""
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    for (x0, x1) in ((6, 80), (440, 522)):
        hg = art.hibiscus_hedge(x1 - x0, 16, seed=x0)
        put(lambda c, h=hg, x=x0: c.paste(h, x, FENCE - 15), over=FENCE)
        mc.block(x0, FENCE - 8, x1, FENCE)
    fn = art.pool_fence(mc.W - 12, 15, gaps=((GATE[0] - 6, GATE[1] - 6),))
    put(lambda c: c.paste(fn, 6, FENCE - 14), over=FENCE + 1)
    mc.block(6, FENCE - 4, GATE[0] - 9, FENCE)
    mc.block(GATE[1] + 9, FENCE - 4, 522, FENCE)
    ga = art.gate_arch(GATE[1] - GATE[0] + 16)
    put(lambda c: c.paste(ga, GATE[0] - 8, FENCE - 61), over=FENCE + 2)
    mc.light((GATE[0] + GATE[1]) // 2, FENCE - 4, 40, 20, '#ffd890', 0.25)
    for (tx, ty) in ((GATE[0] - 12, FENCE - 2), (GATE[1] + 12, FENCE - 2)):
        put(at(camp.tiki_torch(), tx, ty), over=ty)
        T['torches'].append([tx, ty - 38])
        mc.light(tx, ty - 8, 30, 20, '#ffb050', 0.3)
    for (x, y, cols) in ((26, 236, ('#e8343a', '#2f7ad8', '#f2c230')), (472, 236, ('#3aa84a', '#f06aa8', '#20b8b0'))):
        tr = art.towel_rail(cols)
        shadow(x + tr.w // 2 + 2, y + 1, 24, 3, 0.25, seed=x)
        put(lambda c, t=tr, x=x, y=y: c.paste(t, x, y - t.h + 1), over=y)
        mc.block(x, y - 3, x + tr.w, y)
    T['towels'] = [[26, 236 - 30, 46, 30], [472, 236 - 30, 46, 30]]
    put(at(art.shower(), 138, 266), over=266)
    mc.block(134, 262, 142, 266)
    T['shower'] = [138 - 9, 266 - 46, 18, 46]
    for (px, py, h, lean, seed) in ((18, 262, 60, 4, 6.1), (508, 262, 64, -4, 7.3), (506, 190, 56, -5, 8.2)):
        p, _ = art.palm(h, lean, seed)
        shadow(px + 12, py + 2, 20, 5, 0.22, seed=int(seed * 10))
        put(at(p, px, py), over=py)
        mc.block(px - 4, py - 3, px + 4, py)


def draw_stop(mc, L, ctx):
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=390)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 30, STOP[0] + 2, STOP[1])
    bus.route(L)
    mc.light(STOP[0] + 12, STOP[1] - 8, 40, 22, '#fff0c8', 0.3)


def draw_details(mc, L, ctx):
    """What makes it a water park: wet footprints from the water to the rack and the gate, drain grates in the deck,
    palms in pots, a life ring on its post, a lost pair of flip-flops, a beach ball, a hose reel, depth tiles."""
    rgb, mix, shade, hsh = mc.rgb, mc.mix, mc.shade, mc.hsh
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    a = mc.base.a

    def free(x, y, r=6):
        return not any(bx0 - r <= x <= bx1 + r and by0 - r <= y <= by1 + r for bx0, by0, bx1, by1 in mc.blocked if bx0 <= bx1)

    # wet footprints: from the beach to the rack, from the steps on to the deck, from the slide's steps
    for (x0, y0, x1, y1) in ((330, 262, 392, 280), (177, 186, 206, 182), (348, 108, 392, 120), (465, 132, 488, 120), (132, 244, 104, 270)):
        n = max(3, int(math.hypot(x1 - x0, y1 - y0) / 7))
        for i in range(n):
            t = i / max(1, n - 1)
            px, py = int(x0 + (x1 - x0) * t + (2 if i % 2 else -2)), int(y0 + (y1 - y0) * t)
            k = 0.28 * (1 - 0.6 * t)
            for (fx, fy) in ((0, 0), (1, 0), (0, 1), (1, 1), (0, -1), (1, -2)):
                if 0 <= px + fx < 528 and 0 <= py + fy < 334 and abs(LAT[py + fy, px + fx]) > 1.3:
                    a[py + fy, px + fx, :3] = shade(tuple(int(v) for v in a[py + fy, px + fx, :3]), k)
    # drain grates in the deck
    for (gx, gy) in ((120, 62), (396, 64), (60, 262), (250, 270), (470, 270), (452, 174)):
        for y in range(gy - 2, gy + 3):
            for x in range(gx - 4, gx + 5):
                c = rgb('#3a3a40') if (x - gx) % 2 == 0 or y in (gy - 2, gy + 2) else rgb('#7a7a82')
                if x in (gx - 4, gx + 4):
                    c = rgb('#a8a49c')
                a[y, x, :3] = c
        for x in range(gx - 4, gx + 5):
            a[gy + 3, x, :3] = shade(tuple(int(v) for v in a[gy + 3, x, :3]), 0.2)
    # palms in pots
    for (px, py, seed) in ((112, 60, 1), (398, 62, 2), (504, 150, 3)):
        pp = mo.palm_pot(seed)
        shadow(px + 4, py + 1, 12, 3, 0.28, seed=400 + seed)
        put(at(pp, px, py), over=py)
        mc.block(px - 8, py - 6, px + 8, py)
    # the life ring on its post, by the left-hand bridge
    lr = be.life_ring()
    put(at(lr, 150, 128), over=128)
    mc.block(146, 124, 154, 128)
    # lost flip-flops by the edge, a beach ball by the loungers, a towel left on the deck
    put(at(be.flipflops('#f06aa8'), 290, 252))
    put(at(be.flipflops('#2f7ad8'), 470, 214))
    put(at(be.beach_ball(), 212, 196))
    put(at(be.towel(('#f2c230', '#e8343a', '#f4efe2'), 14, 22, seed=3), 436, 216))
    # a hose reel against the snack shack's side
    hr = mc.Cv(14, 14)
    hr.part(mc.ellipse(6.5, 6.5, 6, 6), mc.Mat('#2a9a4a', hi='#5aca6a', lo='#146a2a'), hi='tl', lo='rb')
    for k in range(3):
        hr.part(mc.ellipse(6.5, 6.5, 4 - k, 4 - k), mc.Mat('#3ab05a' if k % 2 else '#1a7a3a'), hi='', lo='')
    hr.px(6, 6, rgb('#d8d4cc'))
    put(at(hr, 92, 98), over=98)
    mc.block(88, 94, 96, 98)
    # depth marks on the deck beside the coping: 3 FT, here and there (they were in the coping itself, which is narrower
    # than the letters, and ran into the water; 2026-11-24): each put out just far enough to sit clear of it
    t = mc.Cv(528, 334)
    for s in (60, 390, 630):                                              # (open deck: clear of the tower, the shack, the palms)
        for u in np.arange(1.2, 2.6, 0.05):
            x, y = at_s(s, u)
            x0, y0 = int(x) - 5, int(y) - 2
            if 0 <= x0 and x0 + 12 < 528 and 0 <= y0 and y0 + 6 < 334 and not (WATER | COPE)[y0 - 1:y0 + 7, x0 - 1:x0 + 13].any():
                mo.tiny(t, x0, y0, '3FT', rgb('#1a3a8a'))
                break
    for y, x in zip(*np.nonzero(t.a[..., 3] > 0)):
        a[y, x, :3] = t.a[y, x, :3]
    # places to stand about, on open ground
    for (x, y, face) in ((120, 80, 'down'), (64, 168, 'right'), (110, 252, 'up'), (244, 262, 'up'), (420, 252, 'up'), (478, 176, 'left'),
                         (236, 194, 'down'), (304, 190, 'down'), (168, 160, 'right'), (380, 168, 'left'), (150, 60, 'down'),
                         (360, 60, 'down'), (64, 214, 'right'), (480, 108, 'left'), (300, 262, 'up')):
        if free(x, y, 3) and abs(LAT[y, x]) > 1.5:
            L['stands'].append(dict(x=x, y=y, face=face))
