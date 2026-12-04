"""The gas station at 2 AM: out on the bus. A lonely roadside filling station seen from above and in front like every
scene, and always the small hours here, whatever the real time: it is drawn and lit as night (everything is drawn in its
own colours first, then relight() lays the night's light over it all: a blue dark, and pools of light round the canopy's
strip lights, the shop's door, the price sign, the street lamp).

On the left, the convenience store, cut away like the house's rooms: its back wall across the top (the wall of drinks
fridges glowing, the slushie machine with its three drums and the coffee on the back counter, the cigarette rack and the
lottery case behind the counter, a security mirror in the corner), the clerk (the page draws him) at his counter with the till, the hot-dog
roller and the candy rack, two aisles of snacks, the magazine rack, a mop bucket and a wet-floor sign; the front wall cut
down to a stub, the door in it. In front of it, on its raised apron: the propane cage, the ice chest, the pay phone, the
board of the $20.00 Club by the door, a bench; its kerb, painted yellow, to sit on.

On the right, the forecourt: oil-stained concrete shining wet, weeds in its cracks; the canopy (cut away as the house's
ceilings are: its roof and its lit front edge along the top, its columns down to the islands), two islands with a
dispenser each (a hose either side: pumps 1 to 4), the air and vacuum machine, a dumpster in the corner (a black cat
on it: the page), an old pickup parked with its tailgate down, the price sign on its legs at the front. Beyond it all,
along the top, the highway in the dark (the page sends cars and lorries by), and far off a radio mast. Along the bottom,
the pavement, the street lamp, the bus stop and the road the bus comes on.

The page: client/src/basement/gasstation.tsx; the server: server/basement/gasstation.ts; the numbers both use:
gasstation-logic.ts. SHELL = False: no basement, its own ground. No seasons (a paved lot, and always the same night)."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'The gas station'
BLURB = 'Always 2 AM: slushies, scratch-offs, stop the pump on $20.00'
ORDER = 1220
SHELL = False
VIGNETTE = 0.16
GROUND = (4, 62, 524, 300)                       # where feet may go: the shop, the forecourt, the pavement to the gutter
EXTRA = {}


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


bus = _load('bus_art')
art = _load('gasstation_art')

# ── where everything is ──
SX1 = 226                                        # the shop's inside runs from x 4 to here; its right wall, then the forecourt
RWALL = (226, 232)
WF = 82                                          # the foot of the shop's back wall
FRONT = (198, 206)                               # the front wall's stub: its top and its foot
DOOR = (124, 152)
APRON = (207, 250)                               # the raised pavement in front of the shop
KERB = (251, 258)                                # its kerb: the yellow lip, then its face
LOT_TOP = 62                                     # the forecourt's back kerb
WALK = (276, 300)                                # the pavement along the road
RKERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333
HWY = (16, 41)                                   # the highway's road, along the top
STOP = (22, 296)                                 # the foot of the bus stop's pole
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (38, 298): the bus stands over x 0..144
FRIDGES = (6, 84, 34)                            # the drinks wall: x0, x1, its doors' top
BACKC = (86, 172, 62, 66, 86)                    # the back counter: x0, x1, its top's far edge, its front's top, its foot
COUNTER = (174, SX1, 96, 101, 116)               # the clerk's counter, the same
CANOPY = (286, 466, 50, 78, 94)                  # the canopy: x0, x1, its roof's far edge, its front edge's top, its foot
ISLANDS = (336, 414)                             # the islands' middles
ISLAND_Y = (128, 204)
PUMP_FOOT = 172
PICKUP = (497, 270)                              # the pickup's foot
SIGN_FOOT = (272, 274)
LAMP_FOOT = (458, 298)
AMB = (0.30, 0.34, 0.54)
PUDDLES = ((396, 232, 22, 5), (300, 120, 12, 3), (478, 178, 12, 3.5), (180, 268, 16, 3), (90, 290, 20, 2.5), (352, 292, 26, 3), (300, 212, 10, 3))                         # the night's own light, where no lamp reaches


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H = mc.W, mc.H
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
            if (a[y0:y1 + 1, c0:c1 + 1, 3] > 0).any():
                mc.occluders.append((a[y0:y1 + 1, c0:c1 + 1].copy(), dict(x=c0, y=y0, w=c1 - c0 + 1, h=y1 - y0 + 1, z=over)))

    def at(cv, x, y):
        return lambda c: c.paste(cv, x - cv.w // 2, y - cv.h + 1)

    def shadow(cx, cy, rx, ry, k=0.32, seed=1):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + mc.noise(x, y, 9, seed) * 0.25
                if d <= 1 and (d < 0.74 or (x + y) % 2 == 0) and 0 <= x < W and 0 <= y < H and base.get(x, y):
                    base.px(x, y, mix(base.get(x, y), (14, 12, 22), k))

    ctx = dict(put=put, at=at, shadow=shadow, lights=[], emit=[], holes=[])
    base.a[..., 3] = 255
    draw_ground(mc, L, ctx)
    ground = base.a[..., :3].copy()
    draw_top(mc, L, ctx)
    draw_store(mc, L, ctx)
    draw_front(mc, L, ctx)
    draw_apron(mc, L, ctx)
    draw_forecourt(mc, L, ctx)
    walk_blocks(mc)
    seal_pockets(mc)
    relight(mc, L, ctx)
    wet(mc, L, ctx, ground)
    EXTRA['nozzle'] = art.nozzles().a
    EXTRA['cat'] = art.cat_sheet().a
    EXTRA['traffic'] = art.traffic_sheet().a
    T['busLane'] = BUS_LANE
    T['status'] = 'At the gas station'
    T['bg'] = '#0a0c18'
    T['holes'] = ctx['holes']
    T['store'] = [0, 0, RWALL[1] + 1, FRONT[1] + 1]
    T['dark'] = [[RWALL[1] + 1, 0, W - RWALL[1] - 1, H], [0, FRONT[1] + 1, RWALL[1] + 1, H - FRONT[1] - 1]]
    stands(L)


# ══════════ the ground: concrete, the shop's apron, the pavement, the road ══════════

def draw_ground(mc, L, ctx):
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = base.a
    conc = [rgb(c) for c in ('#8e8a80', '#98948a', '#a29e94', '#868278')]
    tar = [rgb(c) for c in ('#26272c', '#2c2d33', '#33343a', '#3a3b42', '#43444b')]
    stains = [(300, 186, 16, 7), (372, 190, 14, 6), (378, 150, 10, 5), (452, 186, 17, 7), (296, 150, 9, 4), (420, 238, 20, 6),
              (250, 214, 12, 5), (150, 262, 18, 5), (60, 258, 14, 4), (330, 250, 10, 4), (480, 120, 12, 5), (497, 250, 22, 8)]
    for y in range(0, H):
        for x in range(0, W):
            if y < WALK[0]:
                # the forecourt's concrete, in slabs with saw-cut joints; weathered, stained, wet
                sx, sy = (x - 6) // 44, (y - LOT_TOP) // 36
                col = conc[hsh(sx, sy, 300) % 4]
                lump = noise(x, y, 14, 301) * 0.5 + noise(x, y, 5, 302) * 0.5
                col = tint(col, 0.06 * lump) if lump > 0 else shade(col, -0.1 * lump)
                n = hsh(x, y, 303) % 100
                if n < 6:
                    col = shade(col, 0.12)
                elif n > 95:
                    col = tint(col, 0.1)
                jx, jy = (x - 6) % 44, (y - LOT_TOP) % 36
                if jx == 0 or jy == 0:
                    col = shade(col, 0.35)
                elif jx == 1 or jy == 1:
                    col = tint(col, 0.08)
                for (ox, oy, rx, ry) in stains:                                      # oil
                    d = ((x - ox) / rx) ** 2 + ((y - oy) / ry) ** 2 + noise(x, y, 4, 304 + ox) * 0.45
                    if d < 1:
                        col = mix(col, rgb('#2a2824'), 0.55 * (1 - d) ** 0.5)
                        if d < 0.5 and (x * 3 + y * 5) % 11 == 0:
                            col = mix(col, rgb(('#6a4a8a', '#3a6a7a', '#8a7a3a')[(x + y) % 3]), 0.5)   # the rainbow on it
                if (x - 2 * y) % 131 == 0 and hsh(x // 16, y // 16, 305) % 3 == 0:
                    col = shade(col, 0.18)                                            # tyre marks
                wetk = noise(x, y, 18, 306)
                if wetk > 0.25:
                    col = shade(col, 0.1 + 0.08 * min(1, (wetk - 0.25) * 3))
            elif y <= WALK[1]:
                # the pavement: slabs, wet
                sx = (x + (11 if (y - WALK[0]) // 12 % 2 else 0)) // 22
                col = [rgb(c) for c in ('#8a8880', '#94928a', '#9e9c94')][hsh(sx, (y - WALK[0]) // 12, 310) % 3]
                if (x + (11 if (y - WALK[0]) // 12 % 2 else 0)) % 22 == 0 or (y - WALK[0]) % 12 == 0:
                    col = rgb('#6e6c66')
                elif hsh(x, y, 311) % 11 == 0:
                    col = shade(col, 0.06)
                if noise(x, y, 11, 312) > 0.2:
                    col = shade(col, 0.08)
                if y == WALK[0]:
                    col = shade(col, 0.25)
            elif y <= RKERB[1]:
                k = y - RKERB[0]
                col = rgb(('#d6d3ca', '#bebab0', '#8e8a82', '#6e6a62')[k])
                if x % 48 == 0 and k > 0:
                    col = shade(col, 0.2)
                elif hsh(x, y, 313) % 13 == 0:
                    col = shade(col, 0.06)
            else:
                h_ = hsh(x, y, 314) % 100
                kk = 2 if h_ < 64 else 1 if h_ < 80 else 3 if h_ < 92 else 0 if h_ < 97 else 4
                lump = noise(x, y, 22, 315)
                if lump > 0.35 and kk > 0:
                    kk -= 1
                elif lump < -0.4 and kk < 4:
                    kk += 1
                col = tar[kk]
                for wy in (BUS_LANE - 9, BUS_LANE - 3):
                    if abs(y - wy) <= 1 and hsh(x // 2, y, 316) % 3:
                        col = shade(col, 0.1)
                if y <= ROAD[0] + 2:
                    col = rgb('#2a2926') if y == ROAD[0] else rgb('#545250')
            a[y, x, :3] = col
    # cracks in the concrete, and weeds in them
    T = L['things']
    for k in range(18):
        x, y = 240 + hsh(k, 1, 320) % 280, LOT_TOP + 8 + hsh(k, 2, 320) % 200
        if k < 5:
            x, y = 10 + hsh(k, 3, 320) % 210, 248 + hsh(k, 4, 320) % 24
        for s in range(10 + hsh(k, 5, 320) % 14):
            x += (1 if hsh(k, s, 321) % 3 else -1) if s % 2 else 0
            y += 1 if s % 2 == 0 else 0
            if 0 <= x < W and 0 <= y < WALK[0]:
                a[y, x, :3] = rgb('#3a3830'); a[y, x + 1, :3] = shade(tuple(int(v) for v in a[y, x + 1, :3]), 0.1)
        weed(mc, x, y, k)
    # puddles: the canopy's light and the sign's caught in them (relight and wet() do the shining)
    for kk, (ox, oy, rx, ry) in enumerate(PUDDLES):
        for y in range(int(oy - ry) - 1, int(oy + ry) + 2):
            for x in range(int(ox - rx) - 1, int(ox + rx) + 2):
                d = ((x - ox) / rx) ** 2 + ((y - oy) / ry) ** 2 + noise(x, y, 3, 330 + kk) * 0.3
                if d < 1 and 0 <= x < W and 0 <= y < H:
                    cur = tuple(int(v) for v in a[y, x, :3])
                    col = mix(cur, rgb('#2a3040'), 0.6)
                    if (x + y * 2) % 9 == 0:
                        col = mix(col, rgb('#8a9ab8'), 0.3)
                    a[y, x, :3] = col
    T['puddles'] = [[p[0], p[1]] for p in PUDDLES]
    # painted on the forecourt: arrows, and STOP ENGINE by the islands
    for (ax_, ay_) in ((300, 230), (450, 230)):
        for r in range(10):
            for x in range(ax_ - 1, ax_ + 2):
                a[ay_ - r, x, :3] = mix(tuple(int(v) for v in a[ay_ - r, x, :3]), rgb('#e8e4d8'), 0.7)
        for r in range(4):
            for x in range(ax_ - 3 + r, ax_ + 4 - r):
                a[ay_ - 10 - r, x, :3] = mix(tuple(int(v) for v in a[ay_ - 10 - r, x, :3]), rgb('#e8e4d8'), 0.7)
    # the bus stop's box on the road, BUS STOP in it
    yel = rgb('#e8c43a')
    fx = EXIT['foot']['x']
    sx0, sx1 = max(1, fx - 36), fx + 120
    for x in range(sx0, sx1 + 1):
        for y in (ROAD[0] + 3, ROAD[0] + 4):
            if hsh(x, y, 340) % 6:
                a[y, x, :3] = yel if y == ROAD[0] + 3 else shade(yel, 0.2)
    for x in (sx0, sx1):
        for y in range(ROAD[0] + 3, ROAD[0] + 14):
            if hsh(x, y, 341) % 5:
                a[y, x, :3] = yel
    t = mc.Cv(W, H)
    mc.sign(t, (sx0 + sx1) // 2 - 16, ROAD[0] + 8, 'BUS STOP', 1, yel)
    for y, x in zip(*np.nonzero(t.a[..., 3] > 0)):
        if hsh(x, y, 342) % 7:
            a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), yel, 0.85)
    for x in range(W):                                                         # the road's centre line
        if x % 26 < 14:
            for y in (ROAD[0] + 22, ROAD[0] + 23):
                if hsh(x, y, 343) % 5:
                    a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), rgb('#e8e4d8'), 0.55)
    for gx_ in (236, 430):                                                     # drains in the gutter
        for y in range(ROAD[0], ROAD[0] + 5):
            for x in range(gx_, gx_ + 14):
                edge = x in (gx_, gx_ + 13) or y in (ROAD[0], ROAD[0] + 4)
                a[y, x, :3] = rgb('#1a1b20') if edge else rgb('#46484e') if (x - gx_) % 2 else rgb('#0e0f12')
    for y in range(WALK[1] - 4, WALK[1] + 1):                                  # tactile paving where riders wait
        for x in range(fx - 12, fx + 13):
            a[y, x, :3] = rgb('#b09060') if (x + y) % 2 else rgb('#987a4c')
            if x in (fx - 12, fx + 12):
                a[y, x, :3] = rgb('#6e6c66')


def weed(mc, x, y, seed):
    """A tuft of weeds out of a crack: a few blades of dandelion leaf and grass, one with a seed head."""
    rgb, base = mc.rgb, mc.base
    greens = [rgb(c) for c in ('#3a6a2a', '#4f8a36', '#2a4a1e', '#6aa04a')]
    for b in range(5 + seed % 4):
        bx = x - 3 + mc.hsh(seed, b, 350) % 7
        tall = 3 + mc.hsh(seed, b, 351) % 5
        lean = (mc.hsh(seed, b, 352) % 3) - 1
        for t in range(tall):
            px, py = bx + (lean if t > tall // 2 else 0), y - t
            if 0 <= px < mc.W and 0 <= py < mc.H:
                base.px(px, py, greens[(b + t) % 4] if t < tall - 1 else greens[3])
    if seed % 3 == 0:
        base.px(x + 1, y - 7, rgb('#e8e4d8')); base.px(x + 2, y - 8, rgb('#f4f0e6')); base.px(x + 1, y - 6, rgb('#4f8a36'))
    elif seed % 3 == 1:
        base.px(x - 1, y - 5, rgb('#f2c230')); base.px(x, y - 5, rgb('#ffe27a'))


# ══════════ along the top: the sky, the highway, its verge ══════════

def draw_top(mc, L, ctx):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, hsh, noise = mc.W, mc.hsh, mc.noise
    a = base.a
    T = L['things']
    x0 = RWALL[1] + 1
    tar = [rgb(c) for c in ('#26272c', '#2c2d33', '#33343a', '#3a3b42')]
    for y in range(0, LOT_TOP):
        for x in range(x0, W):
            if y < 13:
                # the sky: deep blue, a faint orange glow of a town far off low on it, stars; the hills' line
                hill = 9 + round(math.sin(x * 0.05) * 1.6 + math.sin(x * 0.013 + 1) * 2)
                col = mix(rgb('#070a1c'), rgb('#1a1c3a'), y / 13)
                col = mix(col, rgb('#4a2a3a'), max(0.0, 1 - abs(x - 300) / 90) * (y / 13) * 0.6)
                if hsh(x, y, 360) % 47 == 0 and y < hill:
                    col = rgb('#e8ecff') if hsh(x, y, 361) % 3 else rgb('#8a92c8')
                if y >= hill:
                    col = rgb('#0c1018') if (x + y) % 3 else rgb('#10141e')
                    if hsh(x, y, 362) % 61 == 0:
                        col = rgb('#ffd890')                                         # a farmhouse light, far off
            elif y < HWY[0]:
                col = rgb('#1e2a22') if y == 13 else rgb('#5a5e66') if y == 14 else rgb('#2a2c30')   # the far verge, the far rail
                if y == 14 and x % 10 == 0:
                    col = rgb('#8a8e96')
            elif y <= HWY[1]:
                kk = hsh(x, y, 363) % 4
                col = tar[kk if noise(x, y, 12, 364) > -0.3 else max(0, kk - 1)]
                if y in (17, 40):
                    col = mix(col, rgb('#d8d4c8'), 0.55)                              # the edge lines
                elif y in (28, 29) and hsh(x, y, 365) % 5:
                    col = mix(col, rgb('#e8b830'), 0.6)                               # the double yellow
                if y in (22, 35) and hsh(x // 3, y, 366) % 3 == 0:
                    col = shade(col, 0.12)                                            # the wheel ruts
            elif y < 48:
                # the near guard rail: a W-beam on posts
                col = rgb('#2a2c30')
                if y == 43:
                    col = rgb('#c8ccd4')
                elif y == 44:
                    col = rgb('#9aa0a8')
                elif y == 45:
                    col = rgb('#6a7078')
                elif y == 46:
                    col = rgb('#3a3e44')
                elif y == 42:
                    col = rgb('#2e3034')
            else:
                # the verge: rough grass and weeds, darker near the rail
                g = noise(x, y, 4, 367)
                col = rgb('#2a4a26') if g > 0.1 else rgb('#1e3a1e') if g > -0.4 else rgb('#3a5a2e')
                if hsh(x, y, 368) % 7 == 0:
                    col = rgb('#4a6a36')
                if y >= LOT_TOP - 3:
                    col = (rgb('#b8b4a8'), rgb('#9a968a'), rgb('#5a5850'))[y - (LOT_TOP - 3)]   # the lot's back kerb
                elif y < 51:
                    col = shade(col, 0.3)
            a[y, x, :3] = col
    for x in range(x0 + 4, W, 14):                                                     # the rail's posts
        for y in range(43, 52):
            a[y, x, :3] = rgb('#5a4a3a') if y > 46 else rgb('#8a929c')
            a[y, x + 1, :3] = rgb('#3a2e22') if y > 46 else rgb('#5a626c')
    for x in range(x0 + 20, W, 56):                                                     # reflector posts in the verge
        for y in range(48, 57):
            a[y, x, :3] = rgb('#e8e8e8') if y > 49 else rgb('#f2c230')
        a[49, x, :3] = rgb('#ffb02a')
    for k in range(10):                                                                 # tall weeds in the verge
        weed(mc, x0 + 10 + mc.hsh(k, 1, 369) % (W - x0 - 20), 56, k + 40)
    # the radio mast, far off on the hills: a lattice of red-and-white, its light (the page blinks it)
    mx = 498
    for y in range(0, 10):
        w_ = 1 + (y // 4)
        for x in range(mx - w_, mx + w_ + 1):
            if (x + y) % 2 == 0 or x in (mx - w_, mx + w_):
                a[y, x, :3] = rgb('#3a2a30') if (y // 2) % 2 else rgb('#4a4a52')
    T['mast'] = [mx, 0]
    for k, hx in enumerate(range(x0 + 30, W, 96)):
        for y in range(3, 15):
            a[y, hx, :3] = rgb('#4a4e58'); a[y, hx + 1, :3] = rgb('#2a2c34')
        for x in range(hx - 4, hx + 2):
            a[3, x, :3] = rgb('#5a5e68')
        a[4, hx - 4, :3] = rgb('#ffd890'); a[4, hx - 3, :3] = rgb('#ffb04a')
        ctx['lights'].append((hx - 3, 24, 34, 12, '#ffb060', 0.55, 0.6))
        ctx['emit'].append((hx - 4, 4, hx - 3, 4))
    ctx['emit'].append((x0, 0, W - 1, 15))
    T['hwy'] = dict(box=[x0, 0, W - x0, 44], lanes=[27, 40])


# ══════════ the shop ══════════

def draw_store(mc, L, ctx):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    put, at = ctx['put'], ctx['at']
    hsh, noise = mc.hsh, mc.noise
    T = L['things']
    a = base.a
    m = art.mats()
    # the floor: vinyl tiles, cream and pale grey (a few blue), polished, the tubes' light along it in streaks, scuffs
    for y in range(WF, FRONT[1] + 1):
        for x in range(4, SX1):
            tx, ty = (x - 4) // 12, (y - WF) // 12
            u, v = (x - 4) % 12, (y - WF) % 12
            h_ = hsh(tx, ty, 370) % 9
            col = rgb('#e2dccc') if h_ < 5 else rgb('#cfcabe') if h_ < 8 else rgb('#a8b8c8')
            col = shade(col, (hsh(x, y, 371) % 5) * 0.012)
            if hsh(x // 2, y // 2, 372) % 7 == 0:
                col = shade(col, 0.05)                                                   # the chips in the vinyl
            if u == 0 or v == 0:
                col = shade(col, 0.16)
            elif u == 1 or v == 1:
                col = tint(col, 0.06)
            if (y - WF) % 40 in (18, 19) and (x // 2) % 3:
                col = tint(col, 0.22)                                                    # the ceiling's tubes, in the polish
            if (x * 3 - y * 2) % 151 == 0 and hsh(x // 30, y // 30, 373) % 3 == 0:
                col = shade(col, 0.14)                                                   # a heel scuff
            if y < WF + 4:
                col = shade(col, 0.28 - 0.06 * (y - WF))
            a[y, x, :3] = col
    # the back wall: a dropped ceiling's edge, white paint over a red band, the FOOD MART sign, scuffs at the foot
    for y in range(0, WF):
        for x in range(0, SX1):
            if y < 3:
                col = rgb('#16141a') if y < 2 else rgb('#2e2834')
            elif y < 7:
                col = (rgb('#d8d8d0'), rgb('#f2f2ea'), rgb('#bcbcb4'), rgb('#7a7a74'))[y - 3]   # the ceiling tiles' edge
                if x % 24 == 0:
                    col = rgb('#8a8a84')
            elif y < 24:
                col = rgb('#ece8de')
                n = noise(x, y, 16, 374) * 0.03
                col = tint(col, n) if n > 0 else shade(col, -n)
                if y in (7, 8):
                    col = shade(col, 0.2 - 0.08 * (y - 7))
            elif y < 28:
                col = (rgb('#f05a4a'), rgb('#c8262e'), rgb('#c8262e'), rgb('#7a1414'))[y - 24]
            else:
                col = rgb('#e4e0d6')
                n = noise(x, y, 12, 375) * 0.035
                col = tint(col, n) if n > 0 else shade(col, -n)
                if y >= WF - 6:
                    col = shade(col, 0.06 + 0.04 * (y - WF + 6))                           # scuffed along the foot
                if y >= WF - 3:
                    col = rgb('#5a5a62') if y == WF - 3 else rgb('#3a3a42')               # the vinyl cove base
            a[y, x, :3] = col
    t = Cv(mc.W, mc.H)
    mc.sign(t, 18, 12, 'FOOD MART', 1, rgb('#c8262e'))
    for y, x in zip(*np.nonzero(t.a[..., 3] > 0)):
        a[y, x, :3] = t.a[y, x, :3]
    art.tiny(base, 76, 13, 'OPEN 24 HOURS', '#2a5ab8')
    # ── the drinks wall: three glass doors, lit from within, COLD DRINKS over them ──
    fx0, fx1, ftop = FRIDGES

    def fridges(c):
        c.part(mc.rows(fx0, ftop - 10, fx1, WF - 1), m['steel'], hi='tl', lo='rb')
        c.rect(fx0 + 2, ftop - 8, fx1 - 2, ftop - 2, rgb('#1e3a7a'))
        art.tiny(c, (fx0 + fx1) // 2 - art.tiny_w('COLD DRINKS') // 2, ftop - 7, 'COLD DRINKS', '#ffffff')
        n = 3
        dw = (fx1 - fx0 - 2) // n
        for k in range(n):
            c.paste(art.fridge_door(dw, WF - ftop - 3, k + 5), fx0 + 1 + k * dw, ftop)
        c.rect(fx0 + 1, WF - 3, fx1 - 1, WF - 1, rgb('#2a2c34'))
    put(fridges)
    ctx['emit'].append((fx0 + 2, ftop - 8, fx1 - 2, WF - 4))
    L['spots'] = [['fridge', fx0, ftop - 10, fx1 - fx0 + 1, WF - ftop + 10]]
    # the fridges' cold light on the floor in front of them
    mc.pool((fx0 + fx1) // 2, WF + 8, 50, 12, '#d8f0ff', 0.3)
    # ── the back counter: steel cupboards, a laminate top; the slushie machine, its cups, the coffee ──
    bx0, bx1, btop, bft, bfoot = BACKC

    def backc(c):
        for y in range(btop, bft):
            for x in range(bx0, bx1 + 1):
                col = rgb('#d8d0c0') if (x // 3 + y) % 5 else rgb('#cec6b6')
                if y == btop:
                    col = rgb('#a8a090')
                c.px(x, y, col)
        c.rect(bx0, bft - 1, bx1, bft - 1, rgb('#f2ece0'))
        c.part(mc.rows(bx0, bft, bx1, bfoot), Mat('#a8b0ba', hi='#dde3ea', lo='#5e6670'), hi='t', lo='rb')
        for x in range(bx0 + 14, bx1 - 4, 21):
            c.rect(x, bft + 1, x, bfoot - 3, rgb('#5e6670')); c.rect(x + 1, bft + 1, x + 1, bfoot - 3, rgb('#dde3ea'))
            c.rect(x - 4, bft + 5, x - 2, bft + 5, rgb('#eef2f6'))
        c.rect(bx0, bfoot - 2, bx1, bfoot, rgb('#3a3e46'))
    put(backc)
    mc.drop(bx0, bx1, bfoot + 1, 0.3, 2)
    sl, drums, taps = art.slushie()
    sx = 108
    put(at(sl, sx, btop + 3))
    slx0, sly0 = sx - sl.w // 2, btop + 3 - sl.h + 1
    T['slushie'] = dict(box=[slx0, sly0, sl.w, sl.h], drums=[[slx0 + d[0], sly0 + d[1], d[2], d[3]] for d in drums],
                        taps=[[slx0 + t_[0], sly0 + t_[1]] for t_ in taps], foot=[sx, bfoot + 10])
    ctx['emit'].append((slx0, sly0, slx0 + sl.w - 1, sly0 + 30))
    put(at(art.cups(), 134, btop + 3))
    cs = art.coffee_station()
    put(at(cs, 155, btop + 3))
    T['coffee'] = [[147, btop - 12], [154, btop - 12]]
    # ── behind the counter: the cigarette rack and the lottery case, the security mirror in the corner ──
    cg = art.cigarettes(SX1 - 178, 50)
    put(lambda c: c.paste(cg, 178, 22))
    T['lotto'] = [178, 22 + 50 - 15, SX1 - 178, 15]
    mr = art.mirror()
    put(lambda c: c.paste(mr, SX1 - 18, 5))
    T['mirror'] = [SX1 - 18, 5, 16, 14]
    # ── the clerk, behind his counter: the page draws him, as people are drawn (gasstation.tsx); his feet at `at`,
    # the counter (laid over whoever is behind it) hiding him from the waist down ──
    cx_, cfoot = 208, COUNTER[2] + 4
    T['clerk'] = dict(at=[cx_, cfoot], box=[cx_ - 13, cfoot - 46, 26, 40], foot=[196, COUNTER[4] + 10], head=[cx_, cfoot - 43])
    # ── the counter: its top (a laminate, scratched), its front (wood-look panels), the till, the roller, the candy ──
    x0, x1, top, ftop, foot = COUNTER

    def counter(c):
        for y in range(top, ftop):
            for x in range(x0, x1 + 1):
                col = rgb('#d8d0c0') if (x * 2 + y) % 9 else rgb('#cfc6b4')
                if y == top:
                    col = rgb('#a8a090')
                if hsh(x, y, 380) % 23 == 0:
                    col = rgb('#bcb4a2')
                c.px(x, y, col)
        c.rect(x0, ftop - 1, x1, ftop - 1, rgb('#f2ece0'))
        for y in range(ftop, foot + 1):
            for x in range(x0, x1 + 1):
                u = (x - x0) % 13
                col = rgb('#8a5a34')
                if u == 0:
                    col = rgb('#56361c')
                elif u == 1:
                    col = rgb('#b07a4a')
                elif (x + y * 3) % 7 == 0:
                    col = rgb('#7a4e2c')
                if y == ftop:
                    col = rgb('#c8ccd4')
                if y >= foot - 2:
                    col = rgb('#2a2c34')
                c.px(x, y, col)
        c.rect(x0, top, x0, foot, rgb('#56361c'))
        c.paste(art.candy_rack(), 180, ftop + 2)
        rg = art.register()
        c.paste(rg, x1 - rg.w - 1, top + 2 - rg.h + 2)
        ro, rbox = art.roller()
        c.paste(ro, x0 + 4, top + 2 - ro.h + 1)
        T['roller'] = [x0 + 4 + rbox[0], top + 2 - ro.h + 1 + rbox[1], rbox[2], rbox[3]]
        T['rollerBox'] = [x0 + 4, top + 2 - ro.h + 1, ro.w, ro.h]
        # a tip jar, a lighter display, a little LOTTO sign on a stand
        c.part(mc.rows(x0 + 34, top - 4, x0 + 37, top + 2), Mat('#dfeef6', hi='#ffffff', lo='#8aa8b8'), hi='l', lo='r')
        c.px(x0 + 35, top, rgb('#5a8a4a')); c.px(x0 + 36, top + 1, rgb('#c8a040'))
        for k in range(4):
            c.rect(x0 + 40 + k * 2, top - 1, x0 + 40 + k * 2, top + 1, rgb(('#c8262e', '#2a7cf0', '#f2c230', '#3a9a4a')[k]))
    put(counter, over=foot + 2)
    mc.drop(x0, x1, foot + 1, 0.35, 2)
    # ── the aisles ──
    for k, gy in enumerate((132, 178)):
        g = art.gondola(96, 3, k + 1)
        put(lambda c, g=g, gy=gy: c.paste(g, 16, gy - g.h + 1), over=gy)
        mc.drop(16, 111, gy + 1, 0.3, 2)
        mc.block(16, gy - 8, 111, gy)
    # ── the magazine rack against the right wall, the mop bucket and its sign ──
    mg = art.mags()
    put(at(mg, SX1 - 16, 172), over=172)
    mc.drop(SX1 - 30, SX1 - 2, 173, 0.3, 2)
    mc.block(SX1 - 30, 166, SX1, 172)
    T['mags'] = [SX1 - 31, 172 - mg.h + 1, mg.w, mg.h]
    mb = art.mop_bucket()
    put(at(mb, 186, 194), over=194)
    mc.drop(179, 193, 195, 0.3, 1)
    mc.block(179, 190, 193, 194)
    ws = art.wet_sign()
    put(at(ws, 166, 188), over=188)
    mc.block(160, 184, 172, 188)
    T['wet'] = [159, 188 - ws.h + 1, ws.w, ws.h]
    fz = art.freezer()
    put(at(fz, 174, 152), over=152)
    mc.drop(150, 197, 153, 0.35, 2)
    mc.block(150, 142, 197, 152)
    T['freezer'] = [174 - fz.w // 2, 152 - fz.h + 1, fz.w, fz.h]
    ctx['emit'].append((152, 133, 196, 140))
    am = art.atm()
    put(at(am, 16, 196), over=196)
    mc.drop(6, 26, 197, 0.35, 1)
    mc.block(6, 188, 26, 196)
    T['atm'] = [16 - am.w // 2, 196 - am.h + 1, am.w, am.h]
    sd = art.soda_stack()
    put(at(sd, 52, 196), over=196)
    mc.drop(32, 72, 197, 0.35, 1)
    mc.block(32, 188, 72, 196)
    # the shop is lit all through by its tubes
    ctx['emit'].append((0, 0, RWALL[1], FRONT[1]))


# ══════════ in front of the shop: its apron, the kerb ══════════

def draw_apron(mc, L, ctx):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    hsh = mc.hsh
    T = L['things']
    a = base.a
    # the apron: square pavers, darker where it is wet
    for y in range(APRON[0], KERB[1] + 1):
        for x in range(0, RWALL[1] + 1):
            if y <= APRON[1]:
                tx, ty = x // 15, (y - APRON[0]) // 15
                col = [rgb(c) for c in ('#a8a49a', '#b2aea4', '#9e9a90')][hsh(tx, ty, 390) % 3]
                if x % 15 == 0 or (y - APRON[0]) % 15 == 0:
                    col = rgb('#7a766e')
                elif hsh(x, y, 391) % 9 == 0:
                    col = shade(col, 0.06)
                if mc.noise(x, y, 10, 392) > 0.3:
                    col = shade(col, 0.08)
                if y < APRON[0] + 2:
                    col = shade(col, 0.3)
            elif y <= KERB[0] + 1:
                col = rgb('#ffe27a') if y == KERB[0] else rgb('#f2c230')                    # the kerb's yellow lip
                if (x // 6 + y) % 9 == 0:
                    col = rgb('#c8a040')
            else:
                k = y - KERB[0] - 2
                col = mix(rgb('#e0b020'), rgb('#7a6010'), k / 5)                            # its face, painted
                if (x // 5) % 7 == 0 and k > 1:
                    col = rgb('#8a8478')                                                     # paint chipped off
            a[y, x, :3] = col
    for y in range(KERB[1] + 1, KERB[1] + 4):                                                # the kerb's shadow on the concrete
        for x in range(0, RWALL[1] + 1):
            a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.3 - 0.1 * (y - KERB[1] - 1))
    # the door mat
    d0, d1 = DOOR
    for y in range(APRON[0], APRON[0] + 12):
        for x in range(d0 + 2, d1 - 1):
            col = rgb('#2a2a30') if y % 2 else rgb('#36363e')
            if y in (APRON[0], APRON[0] + 11) or x in (d0 + 2, d1 - 2):
                col = rgb('#1a1a20')
            a[y, x, :3] = col
    for y in range(APRON[0] + 3, APRON[0] + 9):                                              # a red border inside its edge
        for x in range(d0 + 5, d1 - 4):
            if y in (APRON[0] + 3, APRON[0] + 8) or x in (d0 + 5, d1 - 5):
                a[y, x, :3] = rgb('#8a2020')
    # the propane cage
    pc = art.propane_cage()
    shadow(25, 241, 20, 2, 0.35, seed=400)
    put(at(pc, 24, 240), over=240)
    mc.block(5, 230, 43, 240)
    T['propane'] = [24 - pc.w // 2, 240 - pc.h + 1, pc.w, pc.h]
    # the ice chest
    ic = art.ice_chest()
    shadow(72, 239, 22, 2, 0.35, seed=401)
    put(at(ic, 71, 238), over=238)
    mc.block(50, 223, 92, 238)
    T['ice'] = [71 - ic.w // 2, 238 - ic.h + 1, ic.w, ic.h]
    # the pay phone
    ph = art.payphone()
    shadow(108, 243, 8, 1.8, 0.35, seed=402)
    put(at(ph, 108, 242), over=242)
    mc.block(103, 238, 113, 242)
    T['phone'] = dict(box=[108 - ph.w // 2, 242 - ph.h + 1, ph.w, ph.h], foot=[112, 250], hand=[108 - ph.w // 2 + 8, 242 - ph.h + 18])
    ctx['lights'].append((108, 208, 14, 10, '#e8f0ff', 0.4, 1.2))
    # the board of the $20.00 Club, by the door
    bd = art.board()
    shadow(167, 245, 14, 2, 0.35, seed=403)
    put(at(bd, 166, 244), over=244)
    mc.block(152, 240, 180, 244)
    bx, by = 166 - bd.w // 2, 244 - bd.h + 1
    T['board'] = dict(box=[bx, by, bd.w, bd.h], slate=[bx + 2, by + 2, bd.w - 4, 23])
    # the bench, against the front of the shop
    bn = art.bench()
    bxs = 182
    put(lambda c: c.paste(bn, bxs, 200), shadow=True)
    mc.drop(bxs + 1, bxs + bn.w - 2, 231, 0.3, 2)
    mc.block(bxs, 200, bxs + bn.w - 1, 228)
    T['bench'] = []
    for k in range(2):
        sx = bxs + 11 + k * 22
        T['bench'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=229, ax=sx, ay=242, pose='front', flip=False, hit=[sx - 11, 200, 22, 31]))
    # the kerb, to sit on
    T['kerb'] = []
    for sx in (34, 60, 86, 222):
        T['kerb'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=263, ax=sx, ay=272, pose='front', flip=False, hit=[sx - 11, 240, 22, 26]))
    # the light out of the shop's door and front, onto the apron and the forecourt before it
    ctx['lights'].append((120, 222, 150, 52, '#ffe8c0', 0.85, 0.9))
    ctx['holes'].append([120, 228, 150, 56])


# ══════════ the forecourt ══════════

def draw_forecourt(mc, L, ctx):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    hsh, noise = mc.hsh, mc.noise
    T = L['things']
    a = base.a
    m = art.mats()
    # the dumpster in the corner, the cat on it (the page draws her)
    dp = art.dumpster()
    dx, dfoot = 262, 100
    shadow(dx + 2, dfoot + 1, 24, 2.4, 0.4, seed=410)
    put(at(dp, dx, dfoot), over=dfoot)
    mc.block(dx - 23, LOT_TOP, dx + 23, dfoot)
    T['dumpster'] = [dx - dp.w // 2, dfoot - dp.h + 1, dp.w, dp.h]
    T['cat'] = [dx - 18, dfoot - dp.h + 1 - 8]
    # the clerk's chair round the side, and his coffee can of cigarette ends
    ch = art.plastic_chair()
    cx_, ctop = 256, 116
    put(lambda c: c.paste(ch, cx_ - 12, ctop), shadow=True)
    mc.drop(cx_ - 11, cx_ + 10, ctop + 31, 0.3, 2)
    mc.block(cx_ - 12, ctop + 8, cx_ + 11, ctop + 29)
    T['chair'] = len(L['seats'])
    L['seats'].append(dict(x=cx_, y=ctop + 29, ax=cx_, ay=ctop + 42, pose='front', flip=False, hit=[cx_ - 12, ctop, 24, 31]))
    ac = art.ashcan()
    put(at(ac, cx_ + 18, ctop + 30), over=ctop + 30)
    T['ash'] = [cx_ + 15, ctop + 24, 6, 7]
    # ── the canopy: its roof seen from above, its lit front edge, the strip of lights under it ──
    cx0, cx1, rtop, ftop, cfoot = CANOPY

    def canopy(c):
        for y in range(rtop, ftop):
            for x in range(cx0, cx1 + 1):
                u = (x - cx0) % 8
                col = rgb('#9a9ea6') if u not in (0, 1) else (rgb('#c8ccd2') if u == 0 else rgb('#6a6e78'))   # the standing seams
                if hsh(x, y, 421) % 9 == 0 and u > 1:
                    col = shade(col, 0.06)
                g = noise(x, y, 12, 420)
                if g > 0.25:
                    col = shade(col, 0.08 + 0.12 * min(1, (g - 0.25) * 2))            # grime where the rain sits
                if (y - rtop) > (ftop - rtop) - 5 and (x * 3 + y) % 7 == 0:
                    col = shade(col, 0.15)                                            # streaks toward the gutter
                if y == rtop or x in (cx0, cx1):
                    col = rgb('#dfe2e8')
                elif y == rtop + 1 or x in (cx0 + 1, cx1 - 1):
                    col = rgb('#6a6e78')
                elif y == ftop - 1:
                    col = rgb('#4a4e58')
                c.px(x, y, col)
        for x in range(cx0 + 4, cx1 - 3):                                             # the conduit for the lights, on brackets
            c.px(x, rtop + 20, rgb('#5a5e68')); c.px(x, rtop + 19, rgb('#8a8e96'))
        for x in range(cx0 + 20, cx1, 40):
            c.rect(x, rtop + 18, x + 1, rtop + 21, rgb('#3a3e48'))
        for dx in (cx0 + 12, cx1 - 14):                                               # the roof drains
            c.part(mc.ellipse(dx, ftop - 4, 3, 1.6), Mat('#3a3e48', hi='#6a6e78', lo='#1a1c22'), hi='t', lo='b')
            c.px(dx, ftop - 4, rgb('#121216'))
        for (px_, py_, rx, ry) in ((330, 66, 16, 3), (420, 70, 12, 2)):            # standing water on the roof
            for y in range(int(py_ - ry), int(py_ + ry) + 1):
                for x in range(int(px_ - rx), int(px_ + rx) + 1):
                    if ((x - px_) / rx) ** 2 + ((y - py_) / ry) ** 2 < 1:
                        c.px(x, y, rgb('#6a7a8a') if (x + y) % 4 else rgb('#8a9aaa'))
        c.part(mc.rows(370, rtop + 6, 392, rtop + 16), Mat('#9aa0a8', hi='#d8dce2', lo='#5a6068'), hi='tl', lo='rb')   # a roof hatch
        for y in range(ftop, cfoot - 2):
            for x in range(cx0, cx1 + 1):
                k = y - ftop
                col = rgb('#f4f4f2')
                if k < 2:
                    col = rgb('#ffffff') if k == 0 else rgb('#dfe0e2')
                elif 2 <= k <= 3:
                    col = rgb('#d02a2a') if k != 2 else rgb('#ff5a4a')
                elif k >= cfoot - ftop - 5:
                    col = rgb('#2a5ab8') if k < cfoot - ftop - 3 else rgb('#16306a')
                c.px(x, y, col)
        w_ = mc.sign_width('SUNNY', 1)
        mc.sign(c, (cx0 + cx1) // 2 - w_ // 2 - 8, ftop + 4, 'SUNNY', 1, rgb('#d02a2a'))     # (all of it in the white band)
        art.tiny(c, (cx0 + cx1) // 2 + w_ // 2 - 2, ftop + 6, 'GAS', '#2a5ab8')
        art.tiny(c, cx0 + 6, ftop + 5, '24 HR', '#2a2c34')
        art.tiny(c, cx1 - 6 - art.tiny_w('DIESEL'), ftop + 5, 'DIESEL', '#2a2c34')
        for x in range(cx0, cx1 + 1):                                                 # under its front edge: the strip lights
            c.px(x, cfoot - 2, rgb('#3a3e48'))
            c.px(x, cfoot - 1, rgb('#ffffff') if (x - cx0) % 22 < 18 else rgb('#8a8e96'))
            c.px(x, cfoot, rgb('#eaf4ff') if (x - cx0) % 22 < 18 else rgb('#5a5e68'))
    put(canopy)
    mc.block(cx0, rtop, cx1, cfoot + 8)
    ctx['emit'].append((cx0, ftop, cx1, cfoot))
    T['strips'] = [[cx0 + k * 22 + 1, cfoot - 1, 17, 2] for k in range((cx1 - cx0) // 22)]
    T['canopy'] = [cx0, rtop, cx1 - cx0 + 1, cfoot - rtop + 1]
    # the canopy's light, falling all over the forecourt under it
    ctx['lights'].append(((cx0 + cx1) // 2, 172, 150, 108, '#eefaff', 1.45, 0.45))
    ctx['holes'].append([(cx0 + cx1) // 2, 166, 150, 100])
    # ── the islands, their columns, the dispensers ──
    T['pumps'] = []
    for k, ix in enumerate(ISLANDS):
        iy0, iy1 = ISLAND_Y
        isl = art.island(24, iy1 - iy0)
        put(lambda c, isl=isl, ix=ix: c.paste(isl, ix - 12, iy0))
        mc.drop(ix - 12, ix + 11, iy1 + 1, 0.35, 2)
        mc.block(ix - 12, iy0, ix + 11, iy1)
        col = art.column(iy0 + 8 - cfoot)
        put(lambda c, col=col, ix=ix: c.paste(col, ix - 4, cfoot + 1), over=iy0 + 8)
        pp = art.pump((k * 2 + 1, k * 2 + 2))
        for bx in (ix - 9, ix + 9):
            put(at(art.bollard(), bx, iy1 - 4), over=iy1 - 4)
        put(at(art.bin_(), ix, iy1 - 8), over=iy1 - 8)
        put(at(pp, ix, PUMP_FOOT), over=PUMP_FOOT)
        px0, py0 = ix - pp.w // 2, PUMP_FOOT - pp.h + 1
        ctx['emit'].append((px0 + 2, py0 + 3, px0 + pp.w - 3, py0 + 18))
        for side in (0, 1):
            n = len(L['seats'])
            sx = ix - 22 if side == 0 else ix + 22
            L['seats'].append(dict(x=sx, y=PUMP_FOOT + 4, ax=sx, ay=PUMP_FOOT + 4, pose='stand', flip=False, face='right' if side == 0 else 'left', only=True, hit=[0, 0, 0, 0]))
            d = art.DISPLAYS[side]
            T['pumps'].append(dict(n=k * 2 + side + 1, seat=n, spot=[sx, PUMP_FOOT + 4], display=[px0 + d[0], py0 + d[1] + 1, d[2], d[3]],
                                   hose=[px0 + art.HOSE[side][0], py0 + art.HOSE[side][1]], holster=[px0 + art.HOLSTER[side][0], py0 + art.HOLSTER[side][1]],
                                   box=[px0 + (0 if side == 0 else pp.w // 2), py0, pp.w // 2, pp.h], side=side))
    # ── the air and vacuum machine ──
    am = art.air_machine()
    ax_, afoot = 503, 104
    shadow(ax_ + 2, afoot + 1, 18, 2, 0.4, seed=411)
    put(at(am, ax_, afoot), over=afoot)
    mc.block(CANOPY[1] + 1, LOT_TOP, mc.W - 1, afoot)
    T['air'] = [ax_ - am.w // 2, afoot - am.h + 1, am.w, am.h]
    ctx['lights'].append((ax_, afoot - 30, 26, 22, '#fff0c8', 0.55, 1.0))
    ctx['emit'].append((ax_ - am.w // 2, afoot - am.h + 1, ax_ - am.w // 2 + am.w - 1, afoot - am.h + 20))
    ctx['holes'].append([ax_, afoot - 20, 30, 30])
    for (piece, x, foot, wpad) in ((art.washer(), 476, 104, 9), (art.firewood(), 508, 160, 13), (art.cone(), 452, 226, 4)):
        shadow(x + 2, foot + 1, wpad + 2, 1.6, 0.35, seed=x)
        put(at(piece, x, foot), over=foot)
        mc.block(x - wpad, foot - 4, x + wpad, foot)
    T['wood'] = [508 - 13, 160 - 25, 26, 26]
    # ── the pickup, its tailgate down; a camping lantern on it ──
    pk = art.pickup()
    px_, pfoot = PICKUP
    shadow(px_ + 2, pfoot, 30, 3, 0.45, seed=412)
    put(at(pk, px_, pfoot), shadow=True)
    p0x, p0y = px_ - pk.w // 2, pfoot - pk.h + 1
    mc.block(p0x, p0y + 10, p0x + pk.w - 1, pfoot)
    T['tailgate'] = []
    tg = p0y + art.TAILGATE_Y
    for sx in (p0x + 16, p0x + 40):
        T['tailgate'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=tg + 11, ax=sx, ay=pfoot + 8, pose='front', flip=False, hit=[sx - 11, tg - 24, 22, 36]))

    def lantern(c):
        lx, ly = p0x + 28, tg + 3
        c.part(mc.rows(lx - 2, ly - 7, lx + 2, ly), Mat('#2e5a3e', hi='#4f8a62', lo='#16301e'), hi='tl', lo='rb')
        c.rect(lx - 1, ly - 5, lx + 1, ly - 2, rgb('#fff0b0'))
        c.rect(lx - 1, ly - 9, lx + 1, ly - 8, rgb('#3a3e48'))
    put(lantern)
    T['lantern'] = [p0x + 28, tg - 1]
    T['pickup'] = [p0x, p0y, pk.w, pk.h]
    ctx['lights'].append((p0x + 28, tg, 40, 26, '#ffd890', 0.7, 1.0))
    ctx['emit'].append((p0x + 27, tg - 4, p0x + 29, tg + 1))
    ctx['holes'].append([p0x + 28, tg + 4, 44, 30])
    # ── the price sign ──
    ps, digits = art.price_sign()
    sx_, sfoot = SIGN_FOOT
    for y in range(sfoot - 12, sfoot + 1):                                            # its planter: a kerbed patch of weeds
        for x in range(sx_ - 24, sx_ + 25):
            edge = y in (sfoot - 12, sfoot) or x in (sx_ - 24, sx_ + 24)
            col = rgb('#b8b4a8') if edge else (rgb('#2a3a1e') if (x + y) % 3 else rgb('#3a4a26'))
            if y == sfoot:
                col = rgb('#6a665e')
            a[y, x, :3] = col
    for k in range(6):
        weed(mc, sx_ - 20 + k * 8, sfoot - 2, k + 60)
    put(at(ps, sx_, sfoot - 3), over=sfoot)
    ps0x, ps0y = sx_ - ps.w // 2, sfoot - 3 - ps.h + 1
    mc.block(sx_ - 24, sfoot - 12, sx_ + 24, sfoot)
    T['sign'] = dict(box=[ps0x, ps0y, ps.w, 50], digits=[[ps0x + d[0], ps0y + d[1], d[2], d[3]] for d in digits])
    ctx['emit'].append((ps0x, ps0y, ps0x + ps.w - 1, ps0y + 49))
    ctx['lights'].append((sx_, ps0y + 34, 40, 34, '#ff7050', 0.45, 1.2))
    ctx['holes'].append([sx_, ps0y + 40, 36, 30])
    # ── the street lamp on the pavement, the bus stop ──
    sl = art.street_lamp().flipped()
    lx, lfoot = LAMP_FOOT
    put(lambda c: c.paste(sl, lx - 33, lfoot - sl.h + 1), over=lfoot)
    mc.block(lx - 3, lfoot - 3, lx + 3, lfoot)
    head = (lx - 26, lfoot - sl.h + 1 + 9)
    ctx['lights'].append((head[0], 298, 80, 34, '#ffb060', 0.95, 0.8))
    ctx['emit'].append((head[0] - 5, head[1] - 1, head[0] + 5, head[1]))
    ctx['holes'].append([head[0], 294, 80, 34])
    T['lamp'] = list(head)
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=413)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 30, STOP[0] + 2, STOP[1])
    bus.route(L)
    ctx['lights'].append((STOP[0] + 16, STOP[1] - 6, 34, 20, '#fff0c8', 0.55, 1.0))
    ctx['holes'].append([STOP[0] + 16, STOP[1] - 10, 36, 26])
    # moths: round the canopy's lights, the lamp, the shop's door (the page flies them)
    T['moths'] = [[330, CANOPY[4] + 4], [420, CANOPY[4] + 4], [head[0], head[1] + 4], [ax_, afoot - 40], [138, 204]]


# ══════════ the shop's front wall's stub, and its cut walls ══════════

def draw_front(mc, L, ctx):
    rgb, mix, shade, tint, Mat, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.base
    put = ctx['put']
    T = L['things']
    f0, f1 = FRONT
    d0, d1 = DOOR

    def wall(c):
        for x in range(0, RWALL[1] + 1):
            if d0 <= x <= d1:
                continue
            for y in range(f0, f1 + 1):
                if y <= f0 + 1:
                    col = rgb('#3a3640') if y == f0 else rgb('#5a5662')                 # the wall's cut top
                elif y <= f0 + 3:
                    col = rgb('#c8ccd4') if y == f0 + 2 else rgb('#8a8e96')            # the window's sill
                elif y <= f1 - 2:
                    col = rgb('#b4a48a') if (x // 8 + y) % 2 else rgb('#a89a82')       # brick, painted
                    if x % 8 == 0:
                        col = rgb('#7a6e5e')
                else:
                    col = rgb('#4a4640') if y == f1 else rgb('#6a645a')
                c.px(x, y, col)
        for x in (d0 - 2, d0 - 1, d1 + 1, d1 + 2):                                       # the door's frame: aluminium
            for y in range(f0 - 6, f1 + 1):
                c.px(x, y, rgb('#dde3ea') if x in (d0 - 2, d1 + 1) else rgb('#7a828c'))
    put(wall, over=f1 + 1)
    for x in range(d0, d1 + 1):
        for y in range(f0 + 2, f1 + 1):
            base.px(x, y, rgb('#c8ccd4') if y == f0 + 2 else rgb('#8a929c') if y < f1 - 1 else rgb('#5a626c'))    # the threshold
    mc.block(0, f0, d0 - 3, f1)
    mc.block(d1 + 3, f0, RWALL[1], f1)
    T['shopDoor'] = [d0, f0, d1 - d0 + 1, f1 - f0 + 1]
    # the shop's right wall, cut: its top seen as a dark band with a pale edge, down to the front
    for y in range(0, f1 + 1):
        for x in range(RWALL[0], RWALL[1] + 1):
            u = x - RWALL[0]
            col = rgb('#2e2a34') if 1 < u < 5 else rgb('#5a5662') if u == 1 else rgb('#16141a')
            if u == 0:
                col = rgb('#8a929c')
            base.px(x, y, col)
    mc.block(RWALL[0] - 1, 0, RWALL[1] + 1, f1)
    for y in range(0, f1 + 1):
        for x in range(0, 4):
            base.px(x, y, (rgb('#16141a'), rgb('#2e2a34'), rgb('#5a5662'), rgb('#8a929c'))[x])


def walk_blocks(mc):
    """Where feet may go besides what stands about: nowhere in the shop's back wall or behind its counters, nowhere up
    on the verge or the highway."""
    mc.block(0, 0, mc.W - 1, LOT_TOP + 1)
    mc.block(0, 0, SX1, WF + 2)
    mc.block(BACKC[0], WF, BACKC[1], BACKC[4])
    mc.block(COUNTER[0] - 2, WF, SX1, COUNTER[4])
    mc.block(FRIDGES[0], WF, FRIDGES[1], WF + 2)


def stands(L):
    L['stands'] += [dict(x=60, y=100, face='up'), dict(x=150, y=146, face='left'), dict(x=60, y=152, face='down'), dict(x=170, y=186, face='down'),
                    dict(x=140, y=120, face='up'), dict(x=40, y=192, face='right'),
                    dict(x=262, y=176, face='right'), dict(x=300, y=230, face='up'), dict(x=376, y=230, face='up'), dict(x=460, y=210, face='left'),
                    dict(x=470, y=120, face='down'), dict(x=320, y=258, face='up'), dict(x=420, y=264, face='left'), dict(x=120, y=290, face='up'),
                    dict(x=300, y=292, face='up'), dict(x=170, y=262, face='left')]


# ══════════ the night: the light laid over everything, and the wet catching it ══════════

def relight(mc, L, ctx):
    """Everything was drawn in its own colours; now the night: a deep blue everywhere (AMB), and each lamp's light added
    where it falls (colour, strength, how quickly it fades: a soft ellipse each), the lit things themselves (`emit`:
    signs, screens, the shop's inside) never darker than they are drawn. The same light is laid over the pieces drawn in
    front of people. A fine ordered dither keeps the falloff from banding."""
    W, H = mc.W, mc.H
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    lm = np.zeros((H, W, 3), np.float32) + np.array(AMB, np.float32)
    for (cx, cy, rx, ry, col, s, power) in ctx['lights']:
        d = ((xs - cx) / rx) ** 2 + ((ys - cy) / ry) ** 2
        k = np.clip(1 - d, 0, 1) ** (1 + power) * s
        lm += k[..., None] * (np.array(mc.rgb(col), np.float32) / 255)
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - 0.5
    lm += (bayer[ys.astype(int) % 4, xs.astype(int) % 4] * 0.05)[..., None]
    for (x0, y0, x1, y1) in ctx['emit']:
        lm[y0:y1 + 1, x0:x1 + 1] = np.maximum(lm[y0:y1 + 1, x0:x1 + 1], 1.0)
    lm = np.clip(lm, 0, 1.3)
    a = mc.base.a
    a[..., :3] = np.clip(a[..., :3].astype(np.float32) * lm, 0, 255).astype(np.uint8)
    for crop, e in mc.occluders:
        sl = lm[e['y']:e['y'] + e['h'], e['x']:e['x'] + e['w']]
        crop[..., :3] = np.clip(crop[..., :3].astype(np.float32) * sl, 0, 255).astype(np.uint8)
    ctx['lm'] = lm


def wet(mc, L, ctx, ground):
    """The wet: under the bright things, their light caught in the concrete and the pavement in long soft streaks (the
    canopy's strip lights, the price sign's red, the shop's door, the street lamp), only on bare ground."""
    rgb, mix = mc.rgb, mc.mix
    a = mc.base.a
    W, H = mc.W, mc.H
    cx0, cx1, _, _, cfoot = CANOPY
    sx_, sfoot = SIGN_FOOT
    streaks = []
    for k in range((cx1 - cx0) // 22):                                                 # each strip light's reflection
        streaks.append((cx0 + k * 22 + 9, cfoot + 30, 6, 60, '#e8f8ff', 0.16))
    streaks.append((138, 266, 16, 10, '#ffe0a0', 0.18))
    lamp = L['things']['lamp']
    streaks.append((lamp[0], 300, 8, 12, '#ffb060', 0.2))
    cx0_, cx1_ = CANOPY[0], CANOPY[1]
    for (ox, oy, rx, ry) in PUDDLES:
        under = cx0_ - 4 <= ox <= cx1_ + 4 and CANOPY[4] < oy < 250
        for y in range(int(oy - ry), int(oy + ry) + 1):
            for x in range(int(ox - rx), int(ox + rx) + 1):
                d = ((x - ox) / rx) ** 2 + ((y - oy) / ry) ** 2 + mc.noise(x, y, 3, 431) * 0.25
                if d >= 0.85 or not (0 <= x < W and 0 <= y < H) or not _bare(mc, x, y):
                    continue
                cur = tuple(int(v) for v in a[y, x, :3])
                v = (y - (oy - ry)) / (2 * ry)
                if under:
                    ref = rgb('#dfeefa') if (x - y) % 5 else rgb('#ffffff')                    # the canopy's light on the water
                    k = 0.3 + 0.15 * (1 - v)
                else:
                    ref = rgb('#141a30') if (x * 5 + y * 3) % 23 else rgb('#c8d0f0')          # the night sky, a star in it
                    k = 0.6
                if (x + y) % 2 and d > 0.6:
                    k *= 0.5
                a[y, x, :3] = mix(cur, ref, k)
    for (cx, cy, rx, ry, col, s) in streaks:
        c = rgb(col)
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                if not (0 <= x < W and 0 <= y < H) or y > RKERB[0]:
                    continue
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if d >= 1 or (x * 7 + y * 3) % 5 == 0:
                    continue
                if mc.noise(x, y, 9, 430) < -0.1:
                    continue                                                            # (only where it is wet)
                if not _bare(mc, x, y):
                    continue
                cur = tuple(int(v) for v in a[y, x, :3])
                a[y, x, :3] = mix(cur, c, s * (1 - d))


_BARE = None


def _bare(mc, x, y):
    """Whether (x, y) is still the ground (nothing stands on it): nothing was blocked there and no piece covers it."""
    global _BARE
    if _BARE is None:
        _BARE = np.ones((mc.H, mc.W), bool)
        for (x0, y0, x1, y1) in mc.blocked:
            _BARE[max(0, y0 - 40):y1 + 1, max(0, x0):x1 + 1] = False
    return bool(_BARE[y, x])


def seal_pockets(mc):
    """Every free cell must be reachable on foot from where riders get off the bus (the page walks people by a 4-way
    search over the grid, and puts them straight into a cell it cannot reach). The grid is worked out here as the
    basement script will (open_grid) and searched from the rider spot; a free cell the search does not reach is blocked,
    that cell alone, and the count printed (it should be 0: the props are blocked whole)."""
    W, H, CELL = mc.W, mc.H, mc.CELL
    x0, y0, x1, y1 = GROUND
    cols, nrows = W // CELL, math.ceil(H / CELL)

    def free(c, r):
        x, y = c * CELL + CELL // 2, r * CELL + CELL // 2
        return x0 <= x <= x1 and y0 <= y <= y1 and not any(bx0 - 9 <= x <= bx1 + 9 and by0 - 1 <= y <= by1 + 4 for bx0, by0, bx1, by1 in mc.blocked)
    grid = [[free(c, r) for c in range(cols)] for r in range(nrows)]
    f = EXIT['foot']
    start = (f['x'] // CELL, f['y'] // CELL)
    seen, todo = {start}, [start]
    while todo:
        c, r = todo.pop()
        for dc, dr in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            n = (c + dc, r + dr)
            if 0 <= n[0] < cols and 0 <= n[1] < nrows and grid[n[1]][n[0]] and n not in seen:
                seen.add(n); todo.append(n)
    cut = [(c, r) for r in range(nrows) for c in range(cols) if grid[r][c] and (c, r) not in seen]
    for c, r in cut:
        x, y = c * CELL + CELL // 2, r * CELL + CELL // 2
        mc.block(x + 4, y, x - 4, y - 4)
    print('gasstation: %d free cells could not be walked to from the stop%s' % (len(cut), (', and were blocked: %s' % [(c * CELL, r * CELL) for c, r in cut]) if cut else ''))
