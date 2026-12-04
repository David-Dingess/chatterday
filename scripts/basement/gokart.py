"""The go-kart track: out on the bus. A tarmac loop fills most of the picture: up the left past the pits and under the
start gantry (start/finish), a long sweeping right (turn one) on to the long straight along the top, the hairpin at the
top right, back along the middle, a left-right S down the middle and the last right-hander on to the start straight.
Red-and-white kerbs on the apexes, tyre walls round the outside, hay bales at the hairpin, rubber laid down where the
karts run, a chequered line, the grid painted behind it.

Down the left: the paddock with six karts parked nose-out in their boxes (a click on one gets you in: the page drives
it), the pit lane beside it behind the pit wall, the race office and snack shack at the top with the cooler. In the
infield the timing tower and the leaderboard hoarding (the page writes the times on it), a marshal's post. Bottom
right, behind the catch fence, the spectators: a small grandstand, picnic tables. Floodlight masts all round, for
racing at night. The bus stop is on the pavement along the bottom.

The karts, their driving, the lights on the gantry and the times are the page's (client/src/basement/gokart.tsx) and
the server's (server/basement/gokart.ts); the track's numbers that both need (its centre line, what every dot of ground
is, the boxes and the grid) are written into the layout here (things.track, things.surf...) and read through
client/src/basement/gokart-logic.ts. SHELL = False: no basement, its own ground."""
import math

import numpy as np

TITLE = 'Go-kart track'
BLURB = 'A loop track, real driving, lap records'
ORDER = 1110
SHELL = False
VIGNETTE = 0.1
GROUND = (4, 4, 524, 302)                       # where feet may go: down to the gutter, not out into the road (the track itself is fenced off: see walk_blocks)
EXTRA = {}

import importlib.util as _iu
import os as _os


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


camp = _load('camp_art')
bus = _load('bus_art')
art = _load('gokart_art')
S = _load('seasons')

# the bottom of the picture: the pavement riders wait on, its kerb, and the road the bus runs along (nose to the left,
# in from the right): its wheels on BUS_LANE, its door (x 21..35 of it) at the riders' spot, so the rider's head and
# shoulders show over its roof while they get on, as at the front yard's stop (riders at 206, the bus's wheels at ~243)
WALK = (290, 300)                                # the pavement
KERB = (301, 304)                                # its kerb: the top (lit), then its face, down to the gutter
ROAD = (305, 333)                                # the road, from the gutter to the foot of the picture
BUS_LANE = 333                                   # the y of the bus's wheels (its top is 72 above)
STOP = (84, 295)                                 # the foot of the bus stop's pole, on the pavement, by the bus's nose
EXIT = bus.exit_at(*STOP, side='right', face='down')    # riders wait at (100, 297): the bus stands over x 72..222

# ── the track ──
HW = 23                                          # half the tarmac's width
RUN = 9                                          # the grass between its edge and the tyre walls
WALL = 5                                         # the tyre walls' depth
# the centre line, clockwise as the screen goes: up the start straight, turn one, the top straight, the hairpin, back
# along the middle, the S, the last corner
CTRL = [(150, 228), (150, 170), (150, 116),
        (158, 78), (186, 54), (232, 44),
        (300, 44), (380, 44), (436, 46),
        (472, 58), (488, 90), (476, 122), (442, 136),
        (400, 138), (360, 140),
        (326, 150), (308, 172), (305, 198),
        (296, 222), (270, 239), (222, 247),
        (182, 249), (158, 241)]
LINE_Y = 148                                     # the start/finish line, across the start straight (x 127-173)
PIT = [(178, 266), (150, 275), (120, 273), (104, 260), (101, 240), (101, 122), (103, 102), (114, 88), (136, 76)]
PIT_HW = 11
PIT_END = 256                                    # the pit wall's last row (between the pit lane and the start straight)
PIT_EXIT = [(101, 112), (106, 96), (120, 83), (142, 72)]        # the pit lane's way out, wider than the lane
BOX_X = 68                                       # the karts' middles in their boxes, nose to the pit lane
BOX_Y = [116, 140, 164, 188, 212, 236]
BOX_H = 12                                       # each box's frame, above and below its kart's middle
PADDOCK = (40, 104, 92, 250)                      # the paddock's tarmac (x0, y0, x1, y1)
PIT_SPEED = 34                                   # (the pit lane's limit: in gokart-logic.ts)
SURF_CELL = 2


def catmull(pts, n):
    out = []
    N = len(pts)
    for i in range(N):
        p0, p1, p2, p3 = pts[(i - 1) % N], pts[i], pts[(i + 1) % N], pts[(i + 2) % N]
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * ((2 * p1[q]) + (-p0[q] + p2[q]) * t + (2 * p0[q] - 5 * p1[q] + 4 * p2[q] - p3[q]) * t * t
                                    + (-p0[q] + 3 * p1[q] - 3 * p2[q] + p3[q]) * t ** 3) for q in (0, 1)))
    return out


def resample(pts, step, closed=True):
    """Points every `step` dots along a polyline."""
    P = np.array(pts + ([pts[0]] if closed else []), float)
    seg = np.diff(P, axis=0)
    l = np.hypot(seg[:, 0], seg[:, 1])
    cum = np.r_[0, np.cumsum(l)]
    total = cum[-1]
    n = int(total // step)
    out = []
    for k in range(n + (0 if closed else 1)):
        s = min(total, k * total / n) if closed else min(total, k * step)
        i = min(len(l) - 1, np.searchsorted(cum, s, side='right') - 1)
        t = (s - cum[i]) / max(1e-9, l[i])
        out.append(P[i] + seg[i] * t)
    return np.array(out), total


def centre_line():
    """The centre line every 1 dot, starting on the start/finish line and running the way the karts go; and its length."""
    dense = catmull(CTRL, 40)
    C, total = resample(dense, 1.0)
    # start it where the start straight crosses LINE_Y, going up
    k = min(range(len(C)), key=lambda i: abs(C[i][1] - LINE_Y) + (0 if C[i][0] < 160 else 1e9))
    C = np.roll(C, -k, axis=0)
    return C, total


def field(C, W, H):
    """For every dot: how far it is from the centre line, which point of the line is nearest, and which side it is on
    (+1 right of the way the karts go, -1 left)."""
    YS, XS = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.full((H, W), 1e9, np.float32)
    near = np.zeros((H, W), np.int32)
    side = np.zeros((H, W), np.float32)
    N = len(C)
    R = 120                                          # (further than this from the line nothing is asked)
    for i in range(0, N, 1):
        x0, y0 = C[i]
        x1, y1 = C[(i + 1) % N]
        wx0, wx1 = max(0, int(min(x0, x1)) - R), min(W, int(max(x0, x1)) + R)
        wy0, wy1 = max(0, int(min(y0, y1)) - R), min(H, int(max(y0, y1)) + R)
        xs, ys = XS[wy0:wy1, wx0:wx1], YS[wy0:wy1, wx0:wx1]
        dx, dy = x1 - x0, y1 - y0
        l2 = dx * dx + dy * dy
        t = np.clip(((xs - x0) * dx + (ys - y0) * dy) / l2, 0, 1)
        dd = np.hypot(xs - x0 - t * dx, ys - y0 - t * dy)
        sub = d[wy0:wy1, wx0:wx1]
        m = dd < sub
        sub[m] = dd[m]
        near[wy0:wy1, wx0:wx1][m] = i
        side[wy0:wy1, wx0:wx1][m] = np.sign(dx * (ys - y0) - dy * (xs - x0))[m]
    return d, near, side


def poly_field(pts, W, H):
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.full((H, W), 1e9, np.float32)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        l2 = dx * dx + dy * dy
        t = np.clip(((xs - x0) * dx + (ys - y0) * dy) / l2, 0, 1)
        d = np.minimum(d, np.hypot(xs - x0 - t * dx, ys - y0 - t * dy))
    return d


def curvature(C, span=6):
    """Signed curvature at each point (+: turning right, as the screen goes), from the turn over `span` points either side."""
    N = len(C)
    out = np.zeros(N)
    for i in range(N):
        a, b, c = C[(i - span) % N], C[i], C[(i + span) % N]
        h0 = math.atan2(b[1] - a[1], b[0] - a[0])
        h1 = math.atan2(c[1] - b[1], c[0] - b[0])
        dh = (h1 - h0 + math.pi) % (2 * math.pi) - math.pi
        out[i] = dh / span
    return out


def rle(row):
    out, last, n = [], row[0], 0
    for ch in row:
        if ch == last:
            n += 1
        else:
            out.append('%s%d' % (last, n) if n > 1 else last)
            last, n = ch, 1
    out.append('%s%d' % (last, n) if n > 1 else last)
    return ''.join(out)


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    camp.setup(mc)
    art.setup(mc)
    S.begin(mc)
    G = mc.GREENS
    T = L['things']

    def put(draw_, over=None, shadow=False):
        """mc.put / mc.put_over for a scene with no walls (outlined on a canvas one dot bigger all round)."""
        t = Cv(W, H)
        draw_(t)
        a = mc.outline(np.pad(t.a, ((1, 1), (1, 1), (0, 0))))[1:-1, 1:-1]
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
        mc.occluders.append((a[y0:y1 + 1, x0:x1 + 1].copy(), dict(x=x0, y=y0, w=x1 - x0 + 1, h=y1 - y0 + 1, z=over)))

    def at(cv, x, y):
        return lambda c: c.paste(cv, x - cv.w // 2, y - cv.h + 1)

    def shadow(cx, cy, rx, ry, k=0.32, seed=1):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + noise(x, y, 9, seed) * 0.25
                if d <= 1 and (d < 0.74 or (x + y) % 2 == 0) and 0 <= x < W and 0 <= y < H and base.get(x, y):
                    base.px(x, y, mix(base.get(x, y), (14, 26, 30), k))

    def stand(cv, x, y, over=None, sh=True, block=True, k=0.3):
        """Something standing on the ground with the middle of its foot at (x, y): a shadow, and in the way."""
        if sh:
            shadow(x + 2, y + 1, cv.w * 0.45, 2.2, k, seed=x + y)
        put(at(cv, x, y), over=y if over is None else over)
        if block:
            mc.block(x - cv.w // 2 + 1, y - 3, x + cv.w // 2 - 1, y)

    # ══════════ the track's shape ══════════
    C, total = centre_line()
    N = len(C)
    d, near, side = field(C, W, H)
    kap = curvature(C)
    ks = np.convolve(np.r_[kap[-30:], kap, kap[:30]], np.ones(31) / 31, mode='same')[30:-30]     # smoothed
    s_at = near.astype(np.float32)                                     # (one point a dot: s is the index)
    pit_d = poly_field(PIT, W, H)
    ys, xs = np.mgrid[0:H, 0:W]
    paddock = (xs >= PADDOCK[0]) & (xs <= PADDOCK[2]) & (ys >= PADDOCK[1]) & (ys <= PADDOCK[3])
    tarmac = d < HW
    exit_d = poly_field(PIT_EXIT, W, H)
    pitlane = ((pit_d < PIT_HW) | (exit_d < 15)) & ~tarmac                 # (the way out on to the track splayed wide)
    runoff = (d >= HW) & (d < HW + RUN)
    drive = tarmac | runoff | pitlane | paddock
    # the kerbs: on the inside of every corner tight enough to want one, a stripe either side of the edge
    inside = np.sign(ks[near]) == side                                 # (the inside of a right-hander is its right)
    kerb = (d >= HW - 3) & (d < HW + 3) & (np.abs(ks[near]) > 1 / 75) & inside & ~pitlane
    # the exit kerbs on the outside, where the karts run wide out of the hairpin, the S and turn one
    ahead = np.roll(np.abs(ks), 18)
    kerb |= (d >= HW - 3) & (d < HW + 2) & (ahead[near] > 1 / 60) & (np.abs(ks[near]) < 1 / 55) & ~inside & ~pitlane & (np.abs(ks[near]) > 1 / 400)
    wall = ~drive & (d < HW + RUN + WALL) & (pit_d > PIT_HW + 1)       # the tyre walls' ground

    # ══════════ the ground ══════════
    tile = mc.grass_tile()
    asphalt = [rgb(c) for c in ('#3a3c45', '#42444e', '#494b55', '#51535d', '#5a5c66')]
    pave = [rgb(c) for c in ('#b8b4aa', '#c6c2b8', '#d2cec4', '#a9a59b')]
    # the racing line: the side of the track the karts use through each part (in to the apex, out wide after it)
    lead = np.roll(ks, -14)
    rl = -np.clip(lead * 2600, -(HW - 7), HW - 7)                      # offset from the centre (+: right)
    rl = np.convolve(np.r_[rl[-20:], rl, rl[:20]], np.ones(21) / 21, mode='same')[20:-20]
    off = d * side
    gx = np.empty((H, W, 3), np.uint8)
    for y in range(H):
        for x in range(W):
            i = tile[y % 32][x % 32]
            if ((x + y // 3) // 22) % 2 and i == 2 and (x + y) % 2:
                i = 3                                                  # mown in stripes
            n = noise(x, y, 40, 3)
            if n > 0.4 and i == 2 and (x * 3 + y) % 4 < 2:
                i = 1
            gx[y, x] = G[i]
    base.a[..., :3] = gx
    base.a[..., 3] = 255
    a = base.a
    # the tarmac: an aggregate speckle, lumps of newer and older patches, the rubber of the racing line, paler at the edges
    tm = np.nonzero(tarmac | pitlane)
    for y, x in zip(*tm):
        h = hsh(x, y, 60) % 100
        k = 2 if h < 62 else 1 if h < 80 else 3 if h < 93 else 0 if h < 97 else 4
        lump = noise(x, y, 26, 61)
        if lump > 0.4 and k > 0:
            k -= 1
        elif lump < -0.45 and k < 4:
            k += 1
        col = asphalt[k]
        if tarmac[y, x]:
            i = near[y, x]
            r = abs(off[y, x] - rl[i])
            if r < 7:                                                  # rubber down on the racing line
                col = shade(col, 0.22 * (1 - r / 7) + (0.06 if hsh(x // 2, y, 62) % 3 == 0 else 0))
            elif r > 13 and d[y, x] > HW - 6 and hsh(x, y, 63) % 7 == 0:
                col = rgb('#2a2a30')                                   # marbles: bits of rubber thrown off the line
            if d[y, x] > HW - 4:
                col = tint(col, 0.05)                                  # (the edges, where nobody runs, paler)
        else:
            col = tint(col, 0.08)                                      # the pit lane, newer and greyer
        a[y, x, :3] = col
    # white lines along both edges of the track (where there is no kerb), and the pit lane's
    for y, x in zip(*np.nonzero(tarmac & (d >= HW - 2) & (d < HW - 0.8) & ~kerb)):
        a[y, x, :3] = rgb('#e8e6de') if hsh(x, y, 64) % 9 else rgb('#c8c6be')
    for y, x in zip(*np.nonzero(pitlane & (pit_d >= PIT_HW - 1.6) & (pit_d < PIT_HW - 0.6))):
        a[y, x, :3] = rgb('#e8c84a')                                   # the pit lane's edges in yellow
    # the kerbs: red and white blocks along the edge, each block lit on its leading side
    for y, x in zip(*np.nonzero(kerb)):
        i = near[y, x]
        blk = (i // 6) % 2
        col = rgb('#d8302c') if blk else rgb('#f2f0ea')
        if i % 6 == 0:
            col = tint(col, 0.2)
        elif i % 6 == 5:
            col = shade(col, 0.18)
        if d[y, x] >= HW + 2:
            col = shade(col, 0.3)                                      # its outer lip, down to the grass
        a[y, x, :3] = col
    # the paddock's tarmac: smoother, with oil and the boxes painted on it
    for y in range(PADDOCK[1], PADDOCK[3] + 1):
        for x in range(PADDOCK[0], PADDOCK[2] + 1):
            if pitlane[y, x]:
                continue
            h = hsh(x, y, 70) % 100
            col = asphalt[3 if h < 70 else 2 if h < 88 else 4]
            if x in (PADDOCK[0], PADDOCK[0] + 1) or y in (PADDOCK[1], PADDOCK[3]):
                col = rgb('#8a877e') if x == PADDOCK[0] or y in (PADDOCK[1], PADDOCK[3]) else rgb('#a6a39a')     # a concrete edge
            a[y, x, :3] = col
    for k, by in enumerate(BOX_Y):                                     # the boxes: a white frame and its number
        for x in range(46, 92):
            for yy in (by - BOX_H, by + BOX_H):
                if PADDOCK[1] < yy < PADDOCK[3]:
                    a[yy, x, :3] = rgb('#e6e4dc') if hsh(x, yy, 71) % 7 else rgb('#b8b6ae')
        for yy in range(by - BOX_H, by + BOX_H + 1):
            a[yy, 46, :3] = rgb('#e6e4dc')
        mc.sign(base, 49, by - 3, str(k + 1), 1, rgb('#e6e4dc'))
        for j in range(3):                                             # oil where each kart stands
            ox, oy = BOX_X - 6 + hsh(k, j, 72) % 10, by + 2 + hsh(k, j, 73) % 5
            for yy in range(oy - 1, oy + 2):
                for xx in range(ox - 3, ox + 4):
                    if ((xx - ox) / 3.2) ** 2 + (yy - oy) ** 2 / 1.6 < 1:
                        a[yy, xx, :3] = mix(tuple(int(v) for v in a[yy, xx, :3]), (24, 22, 28), 0.35)

    # the start/finish line: a chequered band across the track and the pit lane, and the grid painted behind it
    ly = LINE_Y
    for y in range(ly - 2, ly + 2):
        for x in range(127, 174):
            if tarmac[y, x]:
                a[y, x, :3] = rgb('#f4f4ee') if ((x - 127) // 2 + (y - ly + 2) // 2) % 2 else rgb('#1c1c22')
    for y in range(ly - 1, ly + 1):
        for x in range(92, 111):
            if pitlane[y, x]:
                a[y, x, :3] = rgb('#f4f4ee')
    T['grid'] = []
    for k in range(6):                                                 # two by two, staggered, nose up the straight
        gxk, gyk = (139, 161)[k % 2], ly + 18 + 13 * k
        T['grid'].append([gxk, gyk, -math.pi / 2])
        for x in range(gxk - 9, gxk + 10):
            a[gyk - 14, x, :3] = rgb('#e8e6de')
        for y in range(gyk - 14, gyk - 9):
            a[y, gxk - 9, :3] = rgb('#e8e6de'); a[y, gxk + 9, :3] = rgb('#e8e6de')
        mc.sign(base, gxk - 2, gyk - 7, str(k + 1), 1, rgb('#d8d6ce'))

    # gravel traps on the outside of the hairpin and turn one: pale stone, raked, the odd bigger pebble
    gravel = [rgb(c) for c in ('#b8a888', '#c8b898', '#d6c8aa', '#a89878', '#e2d6bc')]
    out_of = (np.abs(ks[near]) > 1 / 70) & (np.sign(ks[near]) != side)
    trap = runoff & out_of & ~pitlane & ~kerb & ((near >= 380) & (near <= 520) | (near >= 50) & (near <= 120))
    for y, x in zip(*np.nonzero(trap)):
        h = hsh(x, y, 90) % 100
        col = gravel[1 if h < 45 else 2 if h < 75 else 0 if h < 90 else 3 if h < 97 else 4]
        if (near[y, x] + int(d[y, x] * 1.3)) % 5 == 0 and h % 3:
            col = shade(col, 0.08)                                     # the rake's lines, along the edge
        if d[y, x] < HW + 1.2:
            col = shade(col, 0.2)                                      # its lip, below the tarmac
        a[y, x, :3] = col
    # ruts in the grass where karts have run wide out of the corners: two dark tracks curving back on
    for k, (i0, wide, n_) in enumerate(((130, -1, 36), (660, 1, 40), (785, -1, 40), (905, -1, 30))):
        for j in range(n_):
            i = (i0 + j) % N
            t = j / n_
            off_ = HW + 2 + 7 * math.sin(t * math.pi)
            sgn = wide
            tx, ty = C[i][0], C[i][1]
            tn = C[(i + 1) % N] - C[(i - 1) % N]
            tn = tn / max(1e-6, math.hypot(*tn))
            rx_, ry_ = -tn[1], tn[0]
            for w_ in (-3, 3):
                px_, py_ = int(round(tx + rx_ * sgn * (off_ + w_))), int(round(ty + ry_ * sgn * (off_ + w_)))
                if 0 <= px_ < W and 0 <= py_ < H and runoff[py_, px_] and not trap[py_, px_] and hsh(px_, py_, 91 + k) % 4:
                    a[py_, px_, :3] = mix(tuple(int(v) for v in a[py_, px_, :3]), (92, 70, 44), 0.55)
                    if py_ + 1 < H and runoff[py_ + 1, px_]:
                        a[py_ + 1, px_, :3] = mix(tuple(int(v) for v in a[py_ + 1, px_, :3]), (60, 90, 40), 0.3)
    # the lawn's own away from the track: clover, daisies, a longer tuft here and there
    far_ = d > HW + RUN + WALL + 4
    for k in range(900):
        x, y = 2 + hsh(k, 1, 92) % (W - 4), 2 + hsh(k, 2, 92) % (H - 4)
        if not (far_[y, x] and far_[y + 1, x] and not paddock[y, x] and not pitlane[y, x] and y < WALK[0] - 3):
            continue
        g0 = tuple(int(v) for v in a[y, x, :3])
        if g0 not in [tuple(c) for c in G]:
            continue
        kind = hsh(k, 3, 92) % 10
        if kind < 3:
            a[y, x, :3] = rgb('#d4ecc0'); a[y + 1, x + 1, :3] = rgb('#d4ecc0')
        elif kind < 5:
            a[y, x, :3] = rgb('#f6f2e6'); a[y, x + 1, :3] = rgb('#f2c230') if kind == 3 else rgb('#f6f2e6')
        else:
            a[y - 1, x - 1, :3] = G[4]; a[y - 1, x + 1, :3] = G[4]; a[y, x, :3] = G[4]; a[y + 1, x, :3] = G[0]
    # the gravel path down the paddock's walkway, from the building to the pavement, worn bare at its edges
    path = [rgb(c) for c in ('#a89a80', '#b8aa8e', '#c6b89c', '#988a70')]
    for y in range(86, WALK[0]):
        for x in range(6, 40):
            e = min(x - 6, 39 - x)
            if e < 2 and hsh(x, y, 93) % 3:
                continue
            h = hsh(x, y, 94) % 100
            col = path[1 if h < 50 else 2 if h < 80 else 0 if h < 95 else 3]
            if e == 0:
                col = mix(col, tuple(int(v) for v in a[y, x, :3]), 0.5)
            a[y, x, :3] = col
    for y in range(86, 104):                                           # and across to the hatch and the office door
        for x in range(6, 118):
            if hsh(x, y, 95) % 5 == 0 and y > 100:
                continue
            h = hsh(x, y, 94) % 100
            a[y, x, :3] = path[1 if h < 50 else 2 if h < 80 else 0 if h < 95 else 3]
    # paving up from the pavement to the grandstand and under the picnic tables
    for y in range(276, WALK[0]):
        for x in range(398, 424):
            col = pave[1 + (hsh(x // 13, y // 13, 96) % 2)]
            if (x - 398) % 13 == 0 or (y - 276) % 13 == 0:
                col = rgb('#8f8b82')
            a[y, x, :3] = col
    for (cx, cy) in ((495, 218), (495, 268)):
        for y in range(cy - 26, cy + 14):
            for x in range(cx - 34, cx + 34):
                if 0 <= x < W and y < WALK[0]:
                    col = pave[(hsh(x // 12, y // 12, 97) % 3)]
                    if (x - cx) % 12 == 0 or (y - cy) % 12 == 0:
                        col = rgb('#8f8b82')
                    if x in (cx - 34, cx + 33) or y in (cy - 26, cy + 13):
                        col = rgb('#7e7a72')
                    a[y, x, :3] = col

    # ══════════ the pavement along the bottom (riders wait on it), its kerb, and the road the bus comes along ══════════
    assert not (drive[WALK[0] - 1:] | wall[WALK[0] - 1:]).any(), 'the track runs on to the pavement'
    road_tar = [rgb(c) for c in ('#34353b', '#3c3d44', '#44454c', '#4c4d54', '#55565d')]
    for y in range(WALK[0], H):
        for x in range(W):
            if y <= WALK[1]:                                           # slabs, a row of them, each a shade of its own
                sx = (x + (7 if y > 295 else 0)) // 22
                col = pave[(hsh(sx, y // 6, 80) % 3)]
                if (x + (7 if y > 295 else 0)) % 22 == 0 or y == 295:
                    col = rgb('#8f8b82')                               # the joints
                elif hsh(x, y, 81) % 11 == 0:
                    col = shade(col, 0.05)
                elif hsh(x, y, 82) % 29 == 0:
                    col = tint(col, 0.1)
                if y == WALK[0]:
                    col = shade(col, 0.28)                             # the grass's edge over it
                elif y == WALK[0] + 1:
                    col = shade(col, 0.1)
                elif y == WALK[1]:
                    col = shade(col, 0.08)
            elif y <= KERB[1]:                                         # the kerb: its top lit, its face down to the gutter
                k = y - KERB[0]
                col = rgb(('#ece9e1', '#d6d3ca', '#9e9a91', '#7e7a72')[k])
                if x % 48 == 0 and k > 0:
                    col = shade(col, 0.2)                              # the joints between the kerbstones
                elif hsh(x, y, 83) % 13 == 0:
                    col = shade(col, 0.06)
            elif y <= ROAD[0] + 2:                                     # the gutter: a pan of smooth concrete, in the kerb's shadow
                col = rgb('#3a3936') if y == ROAD[0] else rgb('#a9a69e') if y == ROAD[0] + 1 else rgb('#8e8b84')
                if x % 30 == 0:
                    col = shade(col, 0.15)
            else:
                h = hsh(x, y, 84) % 100
                k = 2 if h < 64 else 1 if h < 80 else 3 if h < 92 else 0 if h < 97 else 4
                lump = noise(x, y, 22, 85)
                if lump > 0.35 and k > 0:
                    k -= 1
                elif lump < -0.4 and k < 4:
                    k += 1
                col = road_tar[k]
                for wy in (BUS_LANE - 9, BUS_LANE - 3):               # the wheel tracks, worn darker and polished
                    if abs(y - wy) <= 1 and hsh(x // 2, y, 86) % 3:
                        col = shade(col, 0.1)
            a[y, x, :3] = col
    # the stop's box painted in the road: a yellow line along the gutter where the bus pulls in, BUS STOP in it, worn
    yel = rgb('#e8c43a')
    sx0, sx1 = EXIT['foot']['x'] - 38, EXIT['foot']['x'] + 132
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
    # patches where the road was dug up, sealed with tar; cracks; oil where the traffic waits; drains in the gutter
    for k, (pcx, pcy, prx, pry) in enumerate(((300, 322, 22, 7), (470, 318, 14, 6))):
        for y in range(pcy - pry - 2, min(H, pcy + pry + 3)):
            for x in range(pcx - prx - 3, pcx + prx + 4):
                dd = max(abs(x - pcx) / prx, abs(y - pcy) / pry) + noise(x, y, 4, 90 + k) * 0.12
                if dd > 1.04 or y <= ROAD[0] + 2:
                    continue
                cur = tuple(int(v) for v in a[y, x, :3])
                a[y, x, :3] = mix(cur, (36, 37, 42), 0.75) if dd > 0.95 and hsh(x, y, 91) % 3 else shade(cur, 0.13)
    for k in range(5):
        x, y = 20 + hsh(k, 1, 92) % 490, ROAD[0] + 8 + hsh(k, 2, 92) % 18
        ang = (hsh(k, 3, 92) % 628) / 100
        for i in range(14 + hsh(k, 4, 92) % 20):
            ang += ((hsh(k, i, 93) % 7) - 3) * 0.18
            x += math.cos(ang); y += math.sin(ang) * 0.5
            if ROAD[0] + 5 < y < H and 0 <= x < W:
                a[round(y), round(x), :3] = rgb('#24252a')
    for k, (ox_, oy_, orx, ory) in enumerate(((150, 326, 10, 3), (400, 328, 8, 2.5))):
        for y in range(int(oy_ - ory) - 1, min(H, int(oy_ + ory) + 2)):
            for x in range(int(ox_ - orx) - 1, int(ox_ + orx) + 2):
                dd = ((x - ox_) / orx) ** 2 + ((y - oy_) / ory) ** 2 + noise(x, y, 3, 94 + k) * 0.4
                if dd < 1:
                    a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (22, 20, 26), 0.45 * (1 - dd) + 0.1)
    for gx_ in (264, 452):                                             # the drains: an iron grate in the gutter
        for y in range(ROAD[0], ROAD[0] + 5):
            for x in range(gx_, gx_ + 14):
                edge = x in (gx_, gx_ + 13) or y in (ROAD[0], ROAD[0] + 4)
                a[y, x, :3] = rgb('#2a2b30') if edge else rgb('#56585e') if (x - gx_) % 2 else rgb('#16171b')
    for (mx_, my_) in ((360, 320),):                                   # a manhole cover in the lane
        for y in range(my_ - 4, my_ + 5):
            for x in range(mx_ - 8, mx_ + 9):
                dd = ((x - mx_) / 8.5) ** 2 + ((y - my_) / 4.5) ** 2
                if dd <= 1:
                    col = rgb('#4a4b52') if (x + y) % 3 else rgb('#5c5d64')
                    if dd > 0.72:
                        col = rgb('#2a2b30') if y > my_ else rgb('#6a6b72')
                    a[y, x, :3] = col
    # the waiting spot at the stop: a strip of studded slabs, buff, at the kerb's edge where the door opens
    fx = EXIT['foot']['x']
    for y in range(WALK[1] - 4, WALK[1] + 1):
        for x in range(fx - 12, fx + 13):
            a[y, x, :3] = rgb('#c8a870') if (x + y) % 2 else rgb('#b0925c')
            if x in (fx - 12, fx + 12):
                a[y, x, :3] = rgb('#8f8b82')

    # keep what the page and the server need of the shape
    step = 4
    pts = C[::step]
    T['track'] = dict(pts=[[round(float(p[0]), 1), round(float(p[1]), 1)] for p in pts], step=step, len=round(float(total), 1), hw=HW,
                      line=[92, ly, 174, ly], pit=PIT_SPEED)
    # what every 2 by 2 of ground is, for the karts: # out (a wall, or not track at all), T tarmac, K kerb, G grass,
    # P pit lane and paddock (written once everything standing in the way is in place: see draw_rest)
    code = np.full((H, W), '#', '<U1')
    code[runoff] = 'G'
    code[tarmac] = 'T'
    code[kerb & (tarmac | runoff)] = 'K'
    code[pitlane | paddock] = 'P'
    gk = dict(C=C, d=d, near=near, side=side, ks=ks, drive=drive, wall=wall, tarmac=tarmac, runoff=runoff, kerb=kerb, pitlane=pitlane,
              paddock=paddock, code=code, total=total)
    draw_rest(mc, L, gk, put, at, shadow, stand)
    rows_ = []
    for y in range(0, H, SURF_CELL):
        rows_.append(rle(''.join(code[y, x] for x in range(0, W, SURF_CELL))))
    T['surf'] = dict(cell=SURF_CELL, w=W // SURF_CELL, h=(H + SURF_CELL - 1) // SURF_CELL, rows=rows_)
    S.end(mc)


def draw_rest(mc, L, gk, put, at, shadow, stand):
    """Everything standing on the ground: the tyre walls and hay bales, the pit wall, the gantry, the paddock's kit, the
    building, the infield's tower, board and marshals, the spectators' fence, grandstand and tables, the floodlights,
    the bus stop; the seats and places to stand; and the walls round the track that walkers keep out of."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    T = L['things']
    C, d, near, ks, drive, code = gk['C'], gk['d'], gk['near'], gk['ks'], gk['drive'], gk['code']
    N = len(C)
    a = base.a

    def obstacle(x0, y0, x1, y1):
        """Something on drivable ground the karts must go round (a leg, a mast): walled off in the karts' map."""
        code[max(0, y0):y1 + 1, max(0, x0):x1 + 1] = '#'

    # ══════════ the tyre walls round the track (hay bales round the hairpin), the pit wall ══════════
    tang = np.roll(C, -1, axis=0) - np.roll(C, 1, axis=0)
    tang /= np.hypot(tang[:, 0], tang[:, 1])[:, None]
    right = np.stack([-tang[:, 1], tang[:, 0]], 1)
    gk['right'] = right
    R = HW + RUN + 2.5
    for sgn in (1, -1):
        pts = []
        for i in range(N):
            p = C[i] + right[i] * R * sgn
            x, y = int(round(p[0])), int(round(p[1]))
            ok = 0 <= x < W and 2 <= y < H
            if ok and (abs(d[y, x] - R) > 1.2 or drive[y, x] or not gk['wall'][y, x]):
                ok = False
            if ok and x < 124 and 104 < y < PIT_END + 6:
                ok = False                                                 # (the pit wall, there)
            pts.append((p[0], p[1], i) if ok else None)
        chunks, chunk, last = [], [], None
        for q in pts:
            if q is None:
                if chunk:
                    chunks.append(chunk)
                chunk, last = [], None
                continue
            if last is None or math.hypot(q[0] - last[0], q[1] - last[1]) >= 8:
                chunk.append(q)
                last = q
                if len(chunk) >= 4:
                    chunks.append(chunk)
                    chunk = []
        if chunk:
            chunks.append(chunk)
        for ch in chunks:
            i0 = ch[len(ch) // 2][2]
            turning = abs(ks[i0]) > 1 / 160
            outside = turning and np.sign(ks[i0]) != sgn
            bale = outside and 400 <= i0 <= 520
            nearside = right[i0][1] * sgn > 0.3                       # (below the track: in front of the karts)

            def draw_chunk(c, ch=ch, bale=bale, outside=outside):
                for (x, y, i) in ch:
                    xi, yi = int(round(x)), int(round(y)) + 2
                    if bale:
                        art.hay_bale(c, xi, yi)
                    else:
                        band = ('#d8282e' if (i // 8) % 2 else '#f4f4ee') if outside else ('#f4f4ee' if (i // 8) % 3 == 0 else None)
                        art.tyre(c, xi, yi, band)
            if nearside:
                put(draw_chunk, over=int(max(q[1] for q in ch)) + 3)
            else:
                put(draw_chunk)
    # the shade along the foot of the walls, on the grass
    for y, x in zip(*np.nonzero((np.abs(d - (HW + RUN - 0.5)) < 1.0) & ~drive)):
        a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (14, 26, 30), 0.25)

    # the pit wall: concrete between the pit lane and the start straight, painted in red and white blocks on top
    def pit_wall(c):
        for y in range(106, PIT_END):
            for x in range(113, 119):
                col = rgb('#d6d3ca') if x < 117 else rgb('#a8a59c')
                if 112 < y < PIT_END - 4 and x < 117:
                    col = rgb('#d8302c') if (y // 10) % 2 else rgb('#f2f0ea')
                if x == 113:
                    col = tint(col, 0.25)
                if y % 30 == 0:
                    col = shade(col, 0.2)                                  # the joints between its sections
                c.px(x, y, col)
        for x in range(113, 119):
            for y in range(PIT_END, PIT_END + 4):
                c.px(x, y, rgb('#8a877e') if y > PIT_END else rgb('#c6c3ba'))   # its end, seen from in front
    put(pit_wall)
    obstacle(113, 106, 118, PIT_END + 3)                                            # (a wall to the karts as well)
    for y in range(106, PIT_END + 4):                                       # its shadow beside it
        for x in (120, 121):
            if not gk['tarmac'][y, x]:
                a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (14, 26, 30), 0.3 if x == 120 else 0.15)

    # ══════════ the start gantry over the line ══════════
    gt, lamps, floods = art.gantry()
    gx0, gy0 = 150 - art.GANTRY_W // 2, LINE_Y - art.GANTRY_H + 1
    shadow(150 + 4, LINE_Y + 2, 36, 2.5, 0.25, seed=300)
    put(lambda c: c.paste(gt, gx0, gy0), over=LINE_Y + 1)
    obstacle(gx0 + art.GANTRY_W - 8, LINE_Y - 4, gx0 + art.GANTRY_W, LINE_Y + 1)
    T['gantry'] = dict(lamps=[[gx0 + lx, gy0 + ly] for lx, ly in lamps], box=[gx0 + 20, gy0 + 2, 32, 24], z=LINE_Y + 2)
    for k, (lx, ly) in enumerate(lamps):
        mc.light(gx0 + lx, gy0 + ly, 6, 6, '#ff6040', 0.08)
    T['gantry_floods'] = [[round(gx0 + fx), round(gy0 + fy)] for fx, fy in floods]
    for fx, fy in T['gantry_floods']:
        mc.light(fx, fy, 14, 10, '#f4f6ff', 0.3)                          # the floodlamps under the gantry's beam
    mc.light(150, LINE_Y + 40, 48, 56, '#eef2ff', 0.2)                    # and the light they throw on the grid

    # ══════════ the paddock: the karts' boxes (the karts are the page's), the kit ══════════
    T['slots'], T['karts'] = [], []
    for k, by in enumerate(BOX_Y):
        T['slots'].append([BOX_X, by, 0])
        T['karts'].append(len(L['seats']))
        L['seats'].append(dict(x=BOX_X, y=by, ax=BOX_X - 32, ay=by + 2, pose='stand', flip=False, face='right', only=True,
                               hit=[BOX_X - 17, by - 19, 34, 24]))
    for x, y, cv in ((24, 134, art.fuel_can()), (22, 188, art.tool_chest()), (24, 240, art.fuel_can('#2e9a48'))):
        stand(cv, x, y, k=0.25)

    def spares(c):                                                     # a stack of spare tyres below the paddock
        for k, (x, y) in enumerate(((44, 266), (54, 267), (49, 262), (49, 258))):
            art.tyre(c, x, y, '#f2c230' if k == 3 else None, 1)
    put(spares, over=268, shadow=True)
    mc.block(40, 263, 58, 268)
    for x, y in ((124, 88),):
        stand(art.cone(), x, y, k=0.25)

    # ══════════ the race office and snack shack, the cooler ══════════
    # (drawn to a person: its roof runs up to the top of the picture, so the paddock below it stays where it was)
    bd, hatch, win, lamp, hatch_box = art.building()
    bx0, by_foot = 4, 84
    btop = by_foot - bd.h + 1
    shadow(bx0 + bd.w // 2 + 4, by_foot + 1, bd.w * 0.5, 2.5, 0.35, seed=310)
    put(lambda c: c.paste(bd, bx0, btop))
    mc.block(bx0, 4, bx0 + bd.w - 1, by_foot)                             # (all of it: a click on its sign stood people on its roof)
    # the shack's front round its hatch, again as a piece in front of the clerk (a real character the page stands in the
    # hatch: gokart.tsx CLERK), so the counter and the frame hide all of them but the head and shoulders. The hatch's
    # opening itself is left out of it: the clerk shows through there.
    ox0, ox1 = bx0 + hatch_box[0] - 12, min(bx0 + bd.w, bx0 + hatch_box[2] + 14)
    oy0, oy1 = btop + hatch_box[1] - 10, by_foot + 1
    front = base.a[oy0:oy1, ox0:ox1].copy()
    front[hatch_box[1] + btop - oy0:hatch_box[3] + btop - oy0 + 1, hatch_box[0] + bx0 - ox0:hatch_box[2] + bx0 - ox0 + 1] = 0
    mc.occluders.append((front, dict(x=ox0, y=oy0, w=ox1 - ox0, h=oy1 - oy0, z=by_foot + 2)))
    T['clerk'] = dict(x=bx0 + hatch_box[2] - 7, y=by_foot - 12, z=by_foot + 1, hatch=[bx0 + hatch_box[0], btop + hatch_box[1], hatch_box[2] - hatch_box[0] + 1, by_foot - btop - hatch_box[1]],
                      serve=[80, 97])
    cl = camp.cooler('#2f62d8')
    stand(cl, 22, 104)
    L['spots'] = [['cooler', 22 - 14, 104 - 20, 28, 21]]
    for bx_, by_, col_ in ((238, 297, '#2f6a44'), (468, 297, '#2f6a44'), (346, 284, '#5a5e68')):
        stand(mc.bin_(col_, col_ != '#5a5e68'), bx_, by_, k=0.3)          # litter bins
    hx = bx0 + hatch[0]
    mc.light(hx, by_foot - 42, 32, 24, '#ffd890', 0.22)                   # the shack's light under its awning
    mc.light(bx0 + win[0] + win[2] // 2, btop + win[1] + win[3] // 2, 22, 18, '#ffe2b0', 0.16)     # the office window
    mc.light(bx0 + lamp[0], btop + lamp[1], 12, 10, '#ffe8b0', 0.2)       # the lamp by its door
    T['windows'] = [[bx0 + win[0], btop + win[1], win[2], win[3]], [hx - 12, by_foot - 56, 24, 26]]

    # ══════════ the infield: the timing tower, the leaderboard, the marshals' post, drums and tyres ══════════
    tw, disp = art.timing_tower()
    tx, ty = 214, 142
    shadow(tx + 6, ty + 1, 22, 3, 0.35, seed=320)
    put(at(tw, tx, ty), over=ty)
    t0x, t0y = tx - tw.w // 2, ty - tw.h + 1
    T['tower'] = [t0x + disp[0], t0y + disp[1], disp[2], disp[3]]
    T['towerZ'] = ty + 1
    mc.light(tx, t0y + 14, 26, 16, '#e8f0ff', 0.14)
    lb, panel = art.leaderboard()
    lx, ly = 228, 203
    shadow(lx + 6, ly + 1, 30, 2.5, 0.35, seed=321)
    put(at(lb, lx, ly), over=ly)
    l0x, l0y = lx - lb.w // 2, ly - lb.h + 1
    T['board'] = dict(panel=[l0x + panel[0], l0y + panel[1], panel[2], panel[3]], box=[l0x, l0y, lb.w, lb.h - 14], z=ly + 1)
    mc.light(lx, l0y + 20, 50, 26, '#f4f6ff', 0.12)
    fs = art.flag_stand()
    mx, my = 262, 132
    shadow(mx + 3, my + 1, 14, 2.2, 0.3, seed=322)
    put(at(fs, mx, my), over=my)
    T['marshal'] = dict(box=[mx - fs.w // 2, my - fs.h + 1, fs.w, fs.h], flag=[mx - 22, my - 10])
    for x, y, col in ((284, 108, '#2f62d8'), (294, 112, '#d8282e'), (282, 198, '#f2c230')):
        stand(art.oil_drum(col), x, y, block=False, k=0.25)

    def tyres_lying(c):
        for k, (x, y) in enumerate(((280, 126), (290, 128), (285, 122))):
            art.tyre(c, x, y, '#f2c230' if k == 2 else None, 1)
    put(tyres_lying, shadow=True)
    for k, (text, bg_, fg, x) in enumerate((('CHATTER', '#1f4aa8', '#ffd84a', 316), ('KARTS', '#d8282e', '#f4f4ee', 404), ('FUEL', '#1c1c22', '#f2c230', 452))):
        hd = art.hoarding(text, bg_, fg)
        shadow(x + 3, 99, hd.w * 0.45, 1.5, 0.3, seed=325 + k)
        put(at(hd, x, 98), over=98)

    # ══════════ the spectators: the catch fence, the grandstand, the picnic tables ══════════
    FR = HW + RUN + WALL + 3
    found = {}
    for i in range(N):
        for sgn in (1, -1):
            p = C[i] + right[i] * FR * sgn
            x, y = int(round(p[0])), int(round(p[1]))
            if 0 <= x < W and 0 <= y < H and abs(d[y, x] - FR) < 1.2 and x > 334 and 150 < y < 300 and not drive[y, x]:
                found.setdefault((round(p[0] / 3), round(p[1] / 3)), (p[0], p[1], i * sgn))
    fp = sorted(found.values(), key=lambda q: q[2])
    steel = Mat('#9aa0a8', hi='#d6dae0', lo='#5a5e68')
    runs, cur = [], []
    for q in fp:
        if cur and math.hypot(q[0] - cur[-1][0], q[1] - cur[-1][1]) > 10:
            runs.append(cur); cur = []
        if not cur or math.hypot(q[0] - cur[-1][0], q[1] - cur[-1][1]) >= 5:
            cur.append(q)
    if cur:
        runs.append(cur)
    for run in runs:
        for k in range(0, len(run) - 1, 3):
            seg = run[k:k + 4]

            def fence(c, seg=seg):
                for j in range(len(seg) - 1):
                    x, y = seg[j][0], seg[j][1]
                    x1, y1 = seg[j + 1][0], seg[j + 1][1]
                    n = max(1, int(math.hypot(x1 - x, y1 - y) * 2))
                    for t in range(n + 1):
                        px_, py_ = round(x + (x1 - x) * t / n), round(y + (y1 - y) * t / n)
                        for h in range(2, 19):
                            if (px_ + h) % 2 == 0:
                                c.px(px_, py_ - h, rgb('#b8bec6') if h % 4 else rgb('#9aa0a8'))   # the chain-link, see-through
                        c.px(px_, py_ - 19, rgb('#dfe3e8'))
                        c.px(px_, py_ - 18, rgb('#7a7e88'))                                    # the top rail
                        c.px(px_, py_ - 1, rgb('#7a7e88'))
                for (x, y, _) in seg[:1]:
                    c.part(mc.rows(round(x) - 1, round(y) - 21, round(x), round(y)), steel, hi='l', lo='r')
            put(fence, over=int(max(p[1] for p in seg)) + 1)
    T['grand'] = []
    # the grandstand: a concrete terrace of two rows of moulded bucket seats on a steel beam, seen from behind as the
    # spectators in them face the S; a handrail up its side, the row letters on the beam's end
    tx0, tx1, ty0, ty1 = 352, 462, 190, 278
    for y in range(ty0, ty1 + 1):
        for x in range(tx0, tx1 + 1):
            col = rgb('#bdb9ae') if (x // 16 + y // 12) % 2 else rgb('#c6c2b8')
            if x % 16 == 0 or y % 12 == 0:
                col = rgb('#a6a298')
            elif hsh(x, y, 400) % 13 == 0:
                col = shade(col, 0.05)
            if x in (tx0, tx1) or y in (ty0, ty1):
                col = rgb('#8f8b82') if x == tx1 or y == ty1 else rgb('#d6d3ca')
            a[y, x, :3] = col
    seat_cols = ('#d8282e', '#2f62d8')
    for row, gy in enumerate((222, 262)):
        n, gap = 4, 24
        x0 = 360
        w = gap * n + 6
        col = seat_cols[row]
        cm = Mat(col, hi=tint(rgb(col), 0.35), lo=shade(rgb(col), 0.35))

        def pans(c, gy=gy, x0=x0, cm=cm):
            for k in range(n):
                sx = x0 + 3 + gap * k
                c.part([(gy - 9, sx + 3, sx + gap - 5)] + mc.rows(sx + 2, gy - 8, sx + gap - 4, gy - 3), Mat(cm.hi, hi=tint(cm.hi, 0.2), lo=cm.base), hi='t', lo='b')
        put(pans, shadow=True)

        def backs(c, gy=gy, x0=x0, cm=cm, row=row):
            steel = Mat('#9aa0a8', hi='#d6dae0', lo='#5a5e68')
            c.part(mc.rows(x0, gy + 8, x0 + w - 1, gy + 10), steel, hi='t', lo='b')          # the beam
            for k in range(n):
                sx = x0 + 3 + gap * k
                spans = [(gy - 3, sx + 5, sx + gap - 7), (gy - 2, sx + 3, sx + gap - 5)] + mc.rows(sx + 2, gy - 1, sx + gap - 4, gy + 7)
                c.part(spans, cm, hi='tl', lo='rb')                                            # the seat's back, moulded
                c.rect(sx + 5, gy + 1, sx + gap - 8, gy + 1, shade(cm.base, 0.15))             # its ribs
                c.rect(sx + 5, gy + 4, sx + gap - 8, gy + 4, shade(cm.base, 0.15))
                c.rect(sx + gap // 2 - 3, gy - 1, sx + gap // 2 - 1, gy - 1, tint(cm.hi, 0.3))  # the light on its rim
                c.rect(sx + gap // 2 - 2, gy + 6, sx + gap // 2, gy + 7, rgb('#f4f4ee'))        # its number
                c.rect(sx + 6, gy + 11, sx + 7, gy + 13, steel.lo)                             # its bracket
            for lx in (x0 + 1, x0 + w - 3):
                c.part(mc.rows(lx, gy + 8, lx + 1, gy + 14), steel, hi='l', lo='r')
            mc.sign(c, x0 - 6, gy + 3, 'AB'[row], 1, rgb('#2a2a30'))
        put(backs, over=gy + 14)
        mc.block(x0, gy - 10, x0 + w - 1, gy + 14)
        for k in range(n):
            sx = x0 + 3 + gap // 2 + gap * k
            T['grand'].append(len(L['seats']))
            L['seats'].append(dict(x=sx, y=gy + 2, ax=sx, ay=gy - 20, pose='back', flip=False, hit=[sx - gap // 2, gy - 30, gap, 44]))
    # a handrail up the terrace's left side, and a flagpole at its corner with the track's flag
    def rail(c):
        steel = Mat('#c8ccd2', hi='#f2f4f6', lo='#7a7e88')
        c.rect(354, 196, 354, 276, steel.base); c.rect(355, 196, 355, 276, steel.lo)
        for y in range(198, 276, 14):
            c.part(mc.rows(353, y - 6, 355, y), steel, hi='l', lo='r')
    put(rail)
    def flagpole(c):
        steel = Mat('#dfe3e8', hi='#ffffff', lo='#8a8e96')
        c.part(mc.rows(456, 136, 457, 196), steel, hi='l', lo='r')
        c.part(mc.ellipse(456.5, 135, 1.6, 1.6), Mat('#f2c230', hi='#ffe070', lo='#a8801a'), hi='tl', lo='rb')
        for y in range(138, 148):                                                   # the chequered flag, flying
            for x in range(458, 476):
                wave = round(1.5 * math.sin((x - 458) / 4.0))
                yy = y + wave
                col = rgb('#f4f4ee') if ((x - 458) // 3 + (y - 138) // 3) % 2 else rgb('#1c1c22')
                if x > 470 and hsh(x, y, 410) % 3 == 0:
                    continue
                c.px(x, yy, col if (x - 458) % 6 < 5 else shade(col, 0.2))
        c.part(mc.rows(453, 195, 460, 197), Mat('#a8a59c', hi='#cfccc3', lo='#77746c'), hi='t', lo='rb')
    put(flagpole, over=197)
    mc.block(452, 192, 461, 197)
    T['picnic'] = []
    for k, (px_, py_) in enumerate(((495, 226), (495, 276))):
        far, nearb = art.picnic_table()
        x0 = px_ - art.PICNIC_W // 2
        y0 = py_ - 33
        bench_part, top_part = Cv(W, H), Cv(W, H)
        for yy in range(far.h):
            for xx in range(far.w):
                col = far.get(xx, yy)
                if col:
                    (bench_part if yy < 9 else top_part).px(x0 + xx, y0 + yy, col)
        put(lambda c, b=bench_part: c.paste(b, 0, 0))
        shadow(px_ + 3, py_ + 1, 28, 3, 0.3, seed=330 + k)
        put(lambda c, t=top_part: c.paste(t, 0, 0), over=py_ - 8)
        put(lambda c, n=nearb, x0=x0, y0=y0: c.paste(n, x0, y0), over=py_ + 1)
        mc.block(x0 + 2, y0 + 10, x0 + art.PICNIC_W - 3, py_ - 2)
        for dx in (-12, 12):
            T['picnic'].append(len(L['seats']))
            L['seats'].append(dict(x=px_ + dx, y=py_ - 12, ax=px_ + dx, ay=y0 - 6, pose='front', flip=False, hit=[px_ + dx - 10, y0 - 30, 20, 30]))
        for dx in (-12, 12):
            T['picnic'].append(len(L['seats']))
            L['seats'].append(dict(x=px_ + dx, y=py_ - 3, ax=px_ + dx, ay=py_ + 10, pose='back', flip=False, hit=[px_ + dx - 10, py_ - 30, 20, 34]))

    # ══════════ the bus stop and its bench, on the pavement ══════════
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=340)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 26, STOP[0] + 2, STOP[1])          # (the pole and just behind it: nobody is put standing in it)
    bus.route(L)
    bn = art.bench(44)
    bnx, bny = 44, 297                                                     # beside the bus's nose, not under it
    shadow(bnx + 2, bny + 1, 22, 2, 0.3, seed=341)
    put(at(bn, bnx, bny))
    mc.block(bnx - 21, bny - 8, bnx + 21, bny)
    T['bench'] = []
    for dx in (-10, 10):
        T['bench'].append(len(L['seats']))
        L['seats'].append(dict(x=bnx + dx, y=bny + 1, ax=bnx + dx, ay=bny + 3, pose='front', flip=False, hit=[bnx + dx - 10, bny - 26, 20, 28]))

    # ══════════ floodlights all round ══════════
    T['lamps'] = list(T['gantry_floods'])
    for k, (fx, fy) in enumerate(((14, 216), (338, 287), (516, 178), (372, 100))):
        fl, head = art.floodlight()
        shadow(fx + 2, fy + 1, 7, 2, 0.35, seed=350 + k)
        put(at(fl, fx, fy), over=fy)
        mc.block(fx - 4, fy - 3, fx + 4, fy)
        hxx, hyy = fx - fl.w // 2 + head[0], fy - fl.h + 1 + head[1]
        T['lamps'].append([hxx, hyy])
        mc.light(hxx, hyy, 20, 14, '#f4f6ff', 0.32)
    # the pools of light they throw on the track (the night shows these as holes in the dark)
    for (cx, cy, rx, ry) in ((150, 140, 52, 92), (296, 190, 64, 64), (462, 92, 62, 62), (300, 48, 112, 34), (210, 248, 82, 34),
                            (66, 180, 44, 84), (420, 236, 62, 56), (110, 300, 76, 26), (360, 300, 70, 24)):
        mc.light(cx, cy, rx, ry, '#eef2ff', 0.18)

    # ══════════ bushes round the edge ══════════
    for k, (x, y, r) in enumerate(((522, 150, 8), (6, 120, 8), (302, 286, 8), (520, 288, 7), (4, 286, 7))):
        put(at(camp.bush(r, seed=360 + k, evergreen=k % 2 == 0), x, y), over=y)

    # ══════════ where people stand about ══════════
    L['stands'] += [dict(x=362, y=196, face='up'), dict(x=470, y=196, face='up'), dict(x=440, y=196, face='up'), dict(x=24, y=158, face='right'),
                    dict(x=24, y=264, face='right'), dict(x=80, y=97, face='up'), dict(x=270, y=297, face='up'), dict(x=432, y=296, face='up')]

    # ══════════ the pictures the page needs ══════════
    EXTRA['karts'] = art.kart_sheet()
    EXTRA['food'] = art.food_sheet()                                       # (the snack shack's, in people's hands)
    T['food'] = dict(cell=[art.FOOD_W, art.FOOD_H], kinds=list(art.FOODS))
    T['sheets'] = dict(kart=[art.CELL_W, art.CELL_H], origin=list(art.ORIGIN), headings=art.HEADINGS, colours=art.KART_COLOURS)
    T['busLane'] = BUS_LANE                                                # (client/src/basement/busride.tsx: the bus's wheels)
    T['status'] = 'At the go-kart track'
    T['bg'] = 'var(--gokart-bg, #2a4a2c)'

    # ══════════ the paddock and the pit lane are for karts: nobody walks among them (2026-11-23: a person is far
    # bigger than a kart). A click on a kart puts them straight in it (gokart.tsx); parked, they step out onto the path.
    mc.block(56, 104, 125, 256)
    mc.block(100, 70, 140, 96)
    # ══════════ the track is fenced off from walkers: the tarmac, its grass, its walls and the infield inside ══════════
    walk_blocks(mc, L, gk)


def walk_blocks(mc, L, gk):
    """Blocks over every walking cell on the track, its run-off and walls, and anything they shut in (the infield), so
    nobody walks or is put there; exact to the cell (scripts/make-basement.py open_grid pads a block by 9 dots across,
    1 above and 4 below, which these allow for)."""
    W, H, CELL = mc.W, mc.H, mc.CELL
    d, pitlane, paddock = gk['d'], gk['pitlane'], gk['paddock']
    cols, nrows = W // CELL, math.ceil(H / CELL)
    no = np.zeros((nrows, cols), bool)
    for r in range(nrows):
        for c in range(cols):
            x, y = c * CELL + CELL // 2, min(H - 1, r * CELL + CELL // 2)
            if d[y, x] < HW + RUN + WALL + 2 and not pitlane[y, x] and not paddock[y, x]:
                no[r, c] = True
            if 110 <= x <= 122 and 104 <= y <= PIT_END + 6:
                no[r, c] = True                                           # the pit wall
    seen = np.zeros_like(no)                                               # what they shut in: whatever the bus stop cannot reach
    sc, sr = EXIT['foot']['x'] // CELL, EXIT['foot']['y'] // CELL
    todo = [(sr, sc)]
    seen[sr, sc] = True
    while todo:
        r, c = todo.pop()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (r + dr, c + dc)
            if 0 <= n[0] < nrows and 0 <= n[1] < cols and not no[n] and not seen[n]:
                seen[n] = True
                todo.append(n)
    no |= ~seen
    for r in range(nrows):
        c = 0
        while c < cols:
            if not no[r, c]:
                c += 1
                continue
            c0 = c
            while c < cols and no[r, c]:
                c += 1
            mc.block(c0 * CELL + 7, r * CELL - 1, (c - 1) * CELL - 1, r * CELL + 4)
