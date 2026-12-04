"""The soccer field: out on the bus (2026-11-23: it replaces the ball and goal that were in the hangout room). A
full-width grass pitch, seen from above and a little in front: mown in stripes, chalked (touchlines, goal lines, the
halfway line and the centre circle, the penalty boxes with their spots and arcs, the six-yard boxes, the corner arcs),
worn bare in the goalmouths and round the centre spot. A goal at each end with its net, ball-stop netting behind
each, corner flags. Along the far touchline a small stand of two rows of benches facing us, the clubhouse (CITY FC) on
its left and the scoreboard on its right; along the near touchline the two sides' benches (red and blue), the bib
crates and the referee's post at the halfway line, the water and the orange quarters, a bench by the drinks. Two
floodlight masts either side of the stand light the pitch at night, and a park lamp the way up from the bus stop. Drawn
in five seasons (on snow the lines are painted blue). The bus stop is on the pavement along the bottom, the road under it,
as at the go-kart track.

The ball, the players, the scores and the calls are the page's (client/src/basement/soccer.tsx) and the server's
(server/basement/soccer.ts); the pitch's numbers both need are written into the layout here (things.pitch) and read
through client/src/basement/soccer-logic.ts. SHELL = False: no basement, its own ground."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'Soccer field'
BLURB = 'Pick a side and play: WASD, kick, score'
ORDER = 1290
SHELL = False
VIGNETTE = 0.1
GROUND = (4, 4, 524, 302)                        # where feet may go: down to the gutter, not out into the road
EXTRA = {}
SEASONS = ('spring', 'fall', 'winter', 'snow')     # drawn once a season as well (scripts/basement/_seasons.py; summer is base.png)


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


camp = _load('camp_art')
bus = _load('bus_art')
gk = _load('gokart_art')
tn = _load('tennis_art')
pk = _load('park_art')
S = _load('seasons')
art = _load('soccer_art')

# the bottom of the picture, as at the go-kart track: the pavement riders wait on, its kerb, the road the bus runs along
WALK = (290, 300)
KERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333                                   # the y of the bus's wheels (its top is 72 above)
STOP = (24, 295)                                 # the foot of the bus stop's pole
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (40, 297): the bus stands over x -4..146

# the pitch (client/src/basement/soccer-logic.ts reads these from things.pitch)
PX0, PX1, PY0, PY1 = 44, 484, 72, 244            # the goal lines (x) and the touchlines (y)
CX, CY = (PX0 + PX1) // 2, (PY0 + PY1) // 2      # the centre spot
GY0, GY1 = 134, 182                              # the goal mouth, post to post
GOAL_H = 22                                      # the crossbar's height, in dots up the picture
NET = 16                                         # how far back the net runs
LEAN = 0                                         # how far the posts' tops lean back over the net (the camera looks down)
BOX, BOX_Y = 72, (98, 218)                       # the penalty box: its depth from the goal line, and its sides
AREA, AREA_Y = 24, (122, 194)                    # the six-yard box
SPOT = 48                                        # the penalty spot, from the goal line
CIRCLE = (40, 30)                                # the centre circle's radii across and up (looked at from above and in front)
YS = 0.75                                        # how much shorter a distance up the picture is than the same across it


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    camp.setup(mc)
    gk.setup(mc)
    tn.setup(mc)
    pk.setup(mc)
    art.setup(mc)
    S.begin(mc)
    snowy = S.season(mc) == 'snow'
    T = L['things']

    def put(draw_, over=None, shadow=False, edge=True, snow=True):
        """mc.put / mc.put_over for a scene with no walls (outlined on a canvas one dot bigger all round; under snow,
        snow along its tops)."""
        t = Cv(W, H)
        draw_(t)
        a = np.pad(t.a, ((1, 1), (1, 1), (0, 0)))
        a = (mc.outline(a) if edge else a)[1:-1, 1:-1]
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
        """Something standing on the ground with the middle of its foot at (x, y): a shadow, and in the way."""
        if sh:
            shadow(x + 2, y + 1, cv.w * 0.45, 2.2, k, seed=x + y)
        put(at(cv, x, y), over=y if over is None else over)
        if block:
            mc.block(x - cv.w // 2 + 1, y - min(cv.h, 12) + 3, x + cv.w // 2 - 1, y)

    H_ = dict(put=put, at=at, shadow=shadow, stand=stand)
    draw_ground(mc, L)
    grass = set(mc.GREENS) | {mc.DRY}                       # leaves lying about off the pitch in the fall, petals in the spring
    S.litter(mc, base, lambda x, y: base.get(x, y) in grass and not (PX0 - 12 <= x <= PX1 + 12 and PY0 - 10 <= y <= PY1 + 12), seed=5)
    draw_pitch(mc, L)
    draw_far(mc, L, H_)
    draw_ends(mc, L, H_)
    draw_near(mc, L, H_)
    draw_lights(mc, L, H_)
    seal_pockets(mc, L)
    T['pitch'] = dict(px0=PX0, px1=PX1, py0=PY0, py1=PY1, cx=CX, cy=CY, gy0=GY0, gy1=GY1, goalH=GOAL_H, net=NET, lean=LEAN,
                      box=BOX, boxY=list(BOX_Y), area=AREA, areaY=list(AREA_Y), spot=SPOT, ys=YS)
    EXTRA['ball'] = art.ball_sheet()
    T['sheets'] = dict(ball=[art.BALL_CELL, art.BALL_FRAMES])
    T['busLane'] = BUS_LANE
    T['status'] = 'On the soccer field'
    T['bg'] = 'var(--soccer-bg, #2a4a2c)'
    S.end(mc)


# ══════════════════════════ the ground: grass, the pavement and the road ══════════════════════════

def draw_ground(mc, L):
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    G = mc.GREENS
    tile = mc.grass_tile()
    a = base.a
    a[..., 3] = 255
    for y in range(H):
        for x in range(W):
            i = tile[y % 32][x % 32]
            n = noise(x, y, 40, 3)
            if n > 0.42 and i == 2 and (x * 3 + y) % 4 < 2:
                i = 1
            a[y, x, :3] = G[i]
    # a path of paving slabs from the bus stop up the left to the corner of the pitch, and along under the near benches
    slab = [rgb(c) for c in ('#b4b0a6', '#c2beb4', '#cdc9bf', '#a8a49a')]

    def slabs(x0, y0, x1, y1, seed, sw=12, sh=8):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                r = (y - y0) // sh
                off = (sw // 2) if r % 2 else 0
                sx = (x - x0 + off) // sw
                col = slab[hsh(sx, r, seed) % 3]
                if (x - x0 + off) % sw == 0 or (y - y0) % sh == 0:
                    col = rgb('#8f8b82')
                elif (x - x0 + off) % sw == 1 or (y - y0) % sh == 1:
                    col = tint(col, 0.08)
                elif hsh(x, y, seed + 1) % 11 == 0:
                    col = shade(col, 0.06)
                if noise(x, y, 7, seed + 2) > 0.55:
                    col = mix(col, G[2], 0.18)                    # moss creeping over it
                if x in (x0, x1) or y in (y0, y1):
                    col = mix(col, G[1], 0.45)                    # its edge, the grass grown over it
                a[y, x, :3] = col
        for k in range((x1 - x0) * (y1 - y0) // 90):              # tufts in the joints
            x, y = x0 + hsh(k, 1, seed + 3) % max(1, x1 - x0), y0 + hsh(k, 2, seed + 3) % max(1, y1 - y0)
            if (x - x0) % sw in (0, 1) or (y - y0) % sh in (0, 1):
                a[y, x, :3] = G[3]
                if y > y0:
                    a[y - 1, x, :3] = G[4]
    slabs(150, 260, 380, 288, 10)                                # under the benches, both sides of the halfway line
    slabs(392, 258, 524, 288, 11)                                # round the drinks and the bench
    slabs(4, 66, 132, 80, 12)                                    # the clubhouse's step, along to the stand

    # the pavement along the bottom, its kerb, and the road the bus comes along (as at the go-kart track)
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
    sx0, sx1 = max(2, fx - 38), fx + 106
    for x in range(sx0, sx1 + 1):                                     # the stop's box painted in the road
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
    for kk, (pcx, pcy, prx, pry) in enumerate(((330, 322, 26, 7), (480, 318, 14, 6))):     # patches, sealed with tar
        for y in range(pcy - pry - 2, min(H, pcy + pry + 3)):
            for x in range(pcx - prx - 3, pcx + prx + 4):
                dd = max(abs(x - pcx) / prx, abs(y - pcy) / pry) + noise(x, y, 4, 90 + kk) * 0.12
                if dd > 1.04 or y <= ROAD[0] + 2:
                    continue
                cur = tuple(int(v) for v in a[y, x, :3])
                a[y, x, :3] = mix(cur, (36, 37, 42), 0.75) if dd > 0.95 and hsh(x, y, 91) % 3 else shade(cur, 0.13)
    for kk in range(5):                                                # cracks
        x, y = 20 + hsh(kk, 1, 192) % 490, ROAD[0] + 8 + hsh(kk, 2, 192) % 18
        ang = (hsh(kk, 3, 192) % 628) / 100
        for i in range(14 + hsh(kk, 4, 192) % 20):
            ang += ((hsh(kk, i, 193) % 7) - 3) * 0.18
            x += math.cos(ang); y += math.sin(ang) * 0.5
            if ROAD[0] + 5 < y < H and 0 <= x < W:
                a[round(y), round(x), :3] = rgb('#24252a')
    for kk, (ox_, oy_, orx, ory) in enumerate(((250, 326, 10, 3), (420, 328, 8, 2.5))):    # oil where traffic waits
        for y in range(int(oy_ - ory) - 1, min(H, int(oy_ + ory) + 2)):
            for x in range(int(ox_ - orx) - 1, int(ox_ + orx) + 2):
                dd = ((x - ox_) / orx) ** 2 + ((y - oy_) / ory) ** 2 + noise(x, y, 3, 94 + kk) * 0.4
                if dd < 1:
                    a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (22, 20, 26), 0.45 * (1 - dd) + 0.1)
    for gx_ in (300, 470):                                             # drains in the gutter
        for y in range(ROAD[0], ROAD[0] + 5):
            for x in range(gx_, gx_ + 14):
                edge = x in (gx_, gx_ + 13) or y in (ROAD[0], ROAD[0] + 4)
                a[y, x, :3] = rgb('#2a2b30') if edge else rgb('#56585e') if (x - gx_) % 2 else rgb('#16171b')
    for y in range(WALK[1] - 4, WALK[1] + 1):                          # the studded slabs where the bus's door opens
        for x in range(fx - 12, fx + 13):
            a[y, x, :3] = rgb('#c8a870') if (x + y) % 2 else rgb('#b0925c')
            if x in (fx - 12, fx + 12):
                a[y, x, :3] = rgb('#8f8b82')
    for x in range(W):                                                 # a kerb of brick where the grass meets the pavement
        a[288, x, :3] = rgb('#8a4a36') if x % 6 else rgb('#5a3024')
        a[289, x, :3] = rgb('#6a3a2a')


# ══════════════════════════ the pitch ══════════════════════════

def draw_pitch(mc, L):
    """The playing surface: a finer, greener grass than round it, mown in broad stripes across the pitch (light where
    the mower went away from us, dark where it came back); worn to earth in each goalmouth and round the centre spot,
    thinning along the touchline in front of the benches; then the chalk."""
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    hsh, noise = mc.hsh, mc.noise
    a = base.a
    season = S.season(mc)
    PAL = dict(summer=(('#3f8a3e', '#47963f', '#4fa246', '#58ac4c', '#64b856'), ('#367c38', '#3d8639', '#44903f', '#4c9a44', '#56a64c')),
               spring=(('#40903c', '#48a040', '#52ae48', '#5cba4e', '#6ac85a'), ('#378238', '#3e8e3a', '#469a40', '#50a646', '#5ab250')),
               fall=(('#4e823a', '#588c3e', '#629644', '#6c9e4a', '#78a852'), ('#447634', '#4c7e38', '#56883c', '#5e9042', '#68984a')),
               winter=(('#56763e', '#5e7e42', '#668646', '#6e8e4c', '#789654'), ('#4c6c38', '#54743c', '#5c7c40', '#648446', '#6c8c4c')),
               snow=(('#d8e2ee', '#e4ecf4', '#eef3f9', '#f6f9fc', '#ffffff'), ('#ccd8e6', '#d8e2ee', '#e4ecf4', '#eef3f9', '#f6f9fc')))
    lite = [rgb(c) for c in PAL[season][0]]
    dark = [rgb(c) for c in PAL[season][1]]
    earth = [rgb(c) for c in (('#9a948c', '#a8a29a', '#b6b0a8', '#c2bcb4') if season == 'snow' else ('#7a5e3a', '#8a6c44', '#9a7a4e', '#a8885a'))]   # (trodden snow, or bare earth)
    x0, x1, y0, y1 = PX0 - 10, PX1 + 10, PY0 - 8, PY1 + 10
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            band = ((x - PX0) // 40) % 2
            pal = lite if band == 0 else dark
            h = hsh(x, y, 600) % 100
            k = 2 if h < 52 else 1 if h < 70 else 3 if h < 88 else 0 if h < 95 else 4
            lump = noise(x, y, 24, 601)
            if lump > 0.45 and k < 4:
                k += 1
            elif lump < -0.5 and k > 0:
                k -= 1
            if (x + y * 2) % 7 == 0 and h % 3 == 0:
                k = min(4, k + 1)                                      # the blades catching the light
            col = pal[k]
            # the edge of the mown pitch, feathered into the longer grass round it
            e = min(x - x0, x1 - x, y - y0, y1 - y)
            if e < 3 and hsh(x, y, 602) % (e + 2) == 0:
                continue
            # wear: the goalmouths and the centre spot worn through to the earth, scuffed round about
            wear = 0.0
            for (wx, wy, rx, ry, k_) in ((PX0 + 10, (GY0 + GY1) / 2, 16, 26, 1.0), (PX1 - 10, (GY0 + GY1) / 2, 16, 26, 1.0),
                                         (CX, CY, 12, 9, 0.75), (PX0 + SPOT, CY, 7, 5, 0.6), (PX1 - SPOT, CY, 7, 5, 0.6),
                                         (CX, PY1 + 6, 70, 6, 0.55)):
                d = ((x - wx) / rx) ** 2 + ((y - wy) / ry) ** 2 + noise(x, y, 5, 603) * 0.5
                if d < 1:
                    wear = max(wear, k_ * (1 - d))
            if wear > 0:
                # the grass thinned to earth: a soft blend, the earth's own tone in slow lumps, a stud mark here and there
                lump = noise(x, y, 4, 605)
                e_ = earth[2] if lump > 0.2 else earth[1] if lump > -0.3 else earth[3]
                kk = min(1.0, wear * 1.6) * (0.85 if hsh(x, y, 604) % 5 else 0.55)
                col = mix(col, e_, kk)
                if wear > 0.5 and hsh(x, y, 606) % 23 == 0:
                    col = shade(col, 0.15)                             # a stud mark
            a[y, x, :3] = col
    # the chalk: a little uneven, brighter in its middle, a dot missed here and there
    chalk, chalk_lo = rgb('#f4f6ee'), rgb('#d6dcd0')
    if season == 'snow':
        chalk, chalk_lo = rgb('#3a64c8'), rgb('#5a80d8')           # (on snow the lines are painted blue)

    def dot(x, y, k=1.0):
        x, y = int(round(x)), int(round(y))
        if hsh(x, y, 610) % 29 == 0:
            return                                                     # (worn off)
        cur = tuple(int(v) for v in a[y, x, :3])
        a[y, x, :3] = mix(cur, chalk if hsh(x, y, 611) % 5 else chalk_lo, 0.92 * k)

    def hline(xa, xb, y, wide=1):
        for x in range(xa, xb + 1):
            for d in range(wide):
                dot(x, y + d)

    def vline(x, ya, yb):
        for y in range(ya, yb + 1):
            dot(x, y)

    def arc(cx, cy, rx, ry, a0, a1, n=None):
        n = n or int((rx + ry) * abs(a1 - a0) * 1.2) + 8
        seen = set()
        for i in range(n + 1):
            t = a0 + (a1 - a0) * i / n
            p = (int(round(cx + rx * math.cos(t))), int(round(cy + ry * math.sin(t))))
            if p not in seen:
                seen.add(p)
                dot(*p)

    hline(PX0, PX1, PY0, 2)
    hline(PX0, PX1, PY1 - 1, 2)
    vline(PX0, PY0, PY1)
    vline(PX1, PY0, PY1)
    vline(CX, PY0, PY1)
    arc(CX, CY, CIRCLE[0], CIRCLE[1], 0, 2 * math.pi)
    for (dx, dy) in ((0, 0), (1, 0), (0, 1), (1, 1)):
        dot(CX + dx - 1 + 1, CY + dy - 1 + 1)
    for side in (0, 1):
        gl = PX0 if side == 0 else PX1
        s = 1 if side == 0 else -1
        bx = gl + s * BOX
        hline(min(gl, bx), max(gl, bx), BOX_Y[0]); hline(min(gl, bx), max(gl, bx), BOX_Y[1])
        vline(bx, BOX_Y[0], BOX_Y[1])
        ax = gl + s * AREA
        hline(min(gl, ax), max(gl, ax), AREA_Y[0]); hline(min(gl, ax), max(gl, ax), AREA_Y[1])
        vline(ax, AREA_Y[0], AREA_Y[1])
        sx = gl + s * SPOT
        for (dx, dy) in ((0, 0), (1, 0)):
            dot(sx + dx, CY + dy)
        # the arc on the box's edge, the part of a circle round the spot that falls outside the box
        r = 36
        lim = math.acos((BOX - SPOT) / r)
        if side == 0:
            arc(sx, CY, r, r * YS, -lim, lim)
        else:
            arc(sx, CY, r, r * YS, math.pi - lim, math.pi + lim)
    for (cx_, cy_, a0) in ((PX0, PY0, 0), (PX1, PY0, math.pi / 2), (PX1, PY1, math.pi), (PX0, PY1, -math.pi / 2)):
        arc(cx_, cy_, 6, 5, a0, a0 + math.pi / 2)
    # the shade of the far touchline's stand along the top of the pitch, faint, and of the near benches
    for y in range(PY0 - 8, PY0 + 3):
        for x in range(150, 382):
            cur = tuple(int(v) for v in a[y, x, :3])
            a[y, x, :3] = mix(cur, (14, 26, 30), 0.12 * (1 - (y - PY0 + 8) / 11))


# ══════════════════════════ the far side: the clubhouse, the stand, the scoreboard ══════════════════════════

def draw_far(mc, L, H_):
    put, at, shadow, stand = H_['put'], H_['at'], H_['shadow'], H_['stand']
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    T = L['things']
    a = base.a
    # beyond everything: a hedge along the top, trees over it
    for k, (tx, ty, kind, var) in enumerate(((160, 6, 'pine', 2), (240, 4, 'pine', 3), (300, 6, 'pine', 1), (372, 5, 'pine', 2))):
        tr, sh = mc.tree(kind, var)
        put(at(tr, tx, ty))
    for k, x in enumerate(range(116, 410, 14)):
        put(at(camp.bush(9, seed=700 + k, evergreen=True), x + 7, 12))

    # ── the stand: a concrete terrace of two steps along the far touchline, a row of moulded seats on each, facing the
    # pitch; steps up its middle with a handrail; the club's sponsors along the boarded wall at its back ──
    sx0, sx1 = 140, 388
    mid = (sx0 + sx1) // 2
    wall_top = 12
    TIERS = ((20, 33, 39), (40, 53, 62))                         # each tier: its tread's top, the seats' foot, its riser's foot
    conc = [rgb(c) for c in ('#8e8a80', '#9c988e', '#aaa69c', '#b6b2a8', '#c4c0b6', '#d2cec4')]
    for y in range(wall_top, TIERS[1][2] + 1):
        for x in range(sx0, sx1 + 1):
            h = hsh(x, y, 710) % 100
            k = 3 if h < 60 else 2 if h < 80 else 4
            if y < TIERS[0][0]:
                col = rgb('#2e5a3a') if (x // 5) % 2 else rgb('#34643f')     # the back wall: green boarding
                if y == wall_top:
                    col = rgb('#6aaa7a')
                elif y == wall_top + 1:
                    col = rgb('#4a8a5a')
                elif y == TIERS[0][0] - 1:
                    col = rgb('#1a3a24')
            else:
                tier = 0 if y <= TIERS[0][2] else 1
                tread, sfoot, rfoot = TIERS[tier]
                if y <= sfoot + 1:                                   # the tread, lit, a little darker toward its back
                    col = conc[k] if y > tread + 2 else conc[k - 1]
                    if y == sfoot + 1:
                        col = tint(conc[5], 0.2)                     # its nosing, catching the light
                else:                                                # the riser, in shade, darker toward the foot
                    col = conc[1] if y < sfoot + 4 else conc[0]
                    if (x - sx0) % 31 == 0:
                        col = shade(col, 0.18)                       # the joints between the precast units
            if x in (sx0, sx0 + 1):
                col = tint(col, 0.15)
            elif x in (sx1, sx1 - 1):
                col = shade(col, 0.25)
            if hsh(x, y, 711) % 37 == 0:
                col = shade(col, 0.08)                               # stains, a weathered terrace
            a[y, x, :3] = col
    mc.drop(sx0, sx1, TIERS[1][2] + 1, 0.35, 3)
    for (txt, x, bg, fg) in (('CHATTER', 150, '#1f4aa8', '#ffd84a'), ('KARTS', 216, '#d8282e', '#f4f4ee'), ('PIZZA', 286, '#f2c230', '#1c1c22'), ('DINERS', 330, '#1c1c22', '#f2c230')):
        hd = gk.hoarding(txt, bg, fg)
        put(lambda c, hd=hd, x=x: c.paste(hd, x, wall_top - 9))
    # the steps up its middle
    for y in range(TIERS[0][0], TIERS[1][2] + 1):
        for x in range(mid - 7, mid + 8):
            r = (y - TIERS[0][0]) % 7
            col = rgb('#d0ccc2') if r < 4 else rgb('#a29e94') if r < 6 else rgb('#86827a')
            if r == 0:
                col = rgb('#e4e0d6')
            if x in (mid - 7, mid + 7):
                col = rgb('#e4e0d6') if x == mid - 7 else rgb('#7a766e')
            a[y, x, :3] = col
    rail = Mat('#c8ccd2', hi='#f2f4f6', lo='#7a7e88')

    def handrail(c):
        for rx in (mid - 9, mid + 9):
            c.part(mc.rows(rx, TIERS[0][0] - 4, rx, TIERS[1][2] - 2), rail, hi='l', lo='r')
            c.rect(rx, TIERS[0][0] - 5, rx, TIERS[0][0] - 5, rail.hi)
    put(handrail)
    # the seats: red, every fourth white; somebody can sit in every other one
    T['stand'] = []
    for tier, (tread, sfoot, rfoot) in enumerate(TIERS):
        j = 0
        for x in range(sx0 + 8, sx1 - 8, 14):
            if abs(x + 6 - mid) < 14:
                continue
            seat = art.bucket_seat('#f2efe6' if j % 4 == 3 else '#d8302c')
            put(lambda c, seat=seat, x=x, sfoot=sfoot: c.paste(seat, x, sfoot - seat.h + 1))
            cx = x + 6
            if j % 2 == 0:
                T['stand'].append(len(L['seats']))
                L['seats'].append(dict(x=cx, y=sfoot + 7, ax=cx, ay=PY0 + 6, pose='front', flip=False, hit=[cx - 10, sfoot - 30, 20, 36]))
            j += 1
    mc.block(sx0, wall_top - 8, sx1, TIERS[1][2] - 1)

    # ── the clubhouse, on the left of the stand ──
    pv, wins, lamp = art.pavilion()
    px0, pfoot = 4, 64
    ptop = pfoot - pv.h + 1
    shadow(px0 + pv.w // 2 + 4, pfoot + 1, pv.w * 0.5, 2.5, 0.35, seed=720)
    put(lambda c: c.paste(pv, px0, ptop))
    mc.block(px0, 4, px0 + pv.w - 1, pfoot)
    T['windows'] = [[px0 + w_[0], ptop + w_[1], w_[2], w_[3]] for w_ in wins]
    T['door_lamp'] = [px0 + lamp[0], ptop + lamp[1]]
    mc.light(px0 + lamp[0], ptop + lamp[1] + 4, 16, 12, '#ffe8b0', 0.22)
    for w_ in T['windows']:
        mc.light(w_[0] + w_[2] // 2, w_[1] + w_[3] // 2 + 4, 20, 14, '#ffe2b0', 0.14)
    for x, y, cv in ((126, 64, mc.bin_('#2f6a44', True)),):
        stand(cv, x, y, k=0.3)

    # ── the scoreboard, on the right ──
    sb, panels, clock, strip, sb_lamp = art.scoreboard()
    sbx, sbfoot = 408, 66
    sbtop = sbfoot - sb.h + 1
    shadow(sbx + sb.w // 2 + 4, sbfoot + 1, sb.w * 0.45, 2.5, 0.3, seed=730)
    put(lambda c: c.paste(sb, sbx, sbtop), over=sbfoot)
    mc.block(sbx, 4, sbx + sb.w - 1, sbfoot)
    T['score'] = dict(panels=[[sbx + p[0], sbtop + p[1], p[2], p[3]] for p in panels], clock=[sbx + clock[0], sbtop + clock[1], clock[2], clock[3]],
                      strip=[sbx + strip[0], sbtop + strip[1], strip[2], strip[3]], box=[sbx, sbtop, sb.w, 46], z=sbfoot + 1,
                      lamp=[sbx + sb_lamp[0], sbtop + sb_lamp[1]])
    mc.light(sbx + sb_lamp[0], sbtop + 18, 40, 16, '#f4f0d8', 0.14)


# ══════════════════════════ the ends: the goals, the ball-stop netting ══════════════════════════

def draw_ends(mc, L, H_):
    put, at, shadow = H_['put'], H_['at'], H_['shadow']
    rgb, mix, shade, base = mc.rgb, mc.mix, mc.shade, mc.base
    W, hsh = mc.W, mc.hsh
    T = L['things']
    a = base.a
    for side in (0, 1):
        draw_goal(mc, put, side == 0)
    # a clipped hedge down each end, behind the goals, and a tree in each far corner
    for side, x in ((0, 6), (1, W - 7)):
        for k, y in enumerate(range(92, 240, 11)):
            if 120 < y < 200 and False:
                continue
            put(at(camp.bush(8, seed=760 + side * 40 + k, evergreen=True), x, y), over=y)
        mc.block(x - 6, 82, x + 6, 240)
    # the corner flags' poles (the flags are the page's, flying)
    T['flags'] = []
    pole = art.corner_pole()
    for (fx, fy) in ((PX0, PY0), (PX1, PY0), (PX0, PY1), (PX1, PY1)):
        shadow(fx + 2, fy + 1, 2.5, 1.2, 0.3, seed=fx + fy)
        put(at(pole, fx, fy), over=fy)
        T['flags'].append([fx, fy - pole.h + 1, 1 if fx < 264 else -1])
        mc.block(fx - 1, fy - 2, fx + 1, fy)


# ══════════════════════════ the near side: the benches, the bibs, the drinks, the bus stop ══════════════════════════

def draw_near(mc, L, H_):
    put, at, shadow, stand = H_['put'], H_['at'], H_['shadow'], H_['stand']
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh = mc.W, mc.H, mc.hsh
    T = L['things']
    # the two sides' benches, facing the pitch: red left of the halfway line, blue right
    T['dugouts'] = {}
    for team, x0, col in (('r', 166, art.RED), ('b', 292, art.BLUE)):
        m = Mat(col, hi=tint(rgb(col), 0.3), lo=shade(rgb(col), 0.35))
        first = len(L['seats'])
        mc.back_bench(x0, 274, 3, m)
        word = 'HOME' if team == 'r' else 'AWAY'                 # the side's name in white on the back of its bench
        ww = mc.sign_width(word)
        put(lambda c, word=word, ww=ww, x0=x0, m=m: (mc.sign(c, x0 + 39 - ww // 2 + 1, 276, word, 1, m.lo), mc.sign(c, x0 + 39 - ww // 2, 275, word, 1, rgb('#f4f1e6'))), over=274 + 15, edge=False, snow=False)
        T['dugouts'][team] = list(range(first, len(L['seats'])))
        # a holdall and a carrier of bottles at the bench's end
        if team == 'b':                                          # (blue's kit at its bench's end; red's end is the lamp's)
            ex = x0 + 3 * 24 + 6 + 14
            stand(art.kit_bag(col), ex, 280, k=0.25)
            stand(art.bottles(col), ex - 4, 268, k=0.25)
    # the bib crates either side of the referee's post at the halfway line (a click on one: join that side)
    T['crates'] = {}
    for team, x, col in (('r', 246, art.RED), ('b', 282, art.BLUE)):
        cr = art.bib_crate(col)
        stand(cr, x, 258, k=0.3)
        T['crates'][team] = dict(hit=[x - 13, 240, 26, 20], at=[x, 270])
    wp, wh = art.whistle_post()
    stand(wp, 264, 262, k=0.3)
    T['whistle'] = dict(hit=[264 - 8, 262 - wp.h - 2, 16, wp.h + 4], at=[264 - wp.w // 2 + wh[0], 262 - wp.h + 1 + wh[1]])
    # cones and the bag of spare balls by the left corner, out of the bus's way
    for k, (x, y) in enumerate(((62, 252), (70, 253), (66, 250))):
        stand(art.cone('#f07a1e' if k != 1 else '#f2c230'), x, y, block=False, k=0.2)
    stand(art.ball_bag(), 92, 256, k=0.3)
    # a lamp at the end of the red bench, over the way up from the bus stop
    lp = pk.lamp(56)
    stand(lp, 148, 288, k=0.3)
    T['stop_lamp'] = [148 - lp.w // 2 + lp.glass[0], 288 - lp.h + 1 + lp.glass[1]]
    mc.light(T['stop_lamp'][0], T['stop_lamp'][1], 14, 12, '#ffe8b0', 0.3)
    mc.light(110, 284, 80, 22, '#ffe2a8', 0.16)
    # the drinks: the water cooler and the orange quarters on their tables, past the blue bench
    # (in winter the cooler and the oranges are put away: a flask of something hot and the cups instead)
    cold = S.cold(mc)
    wc = art.flask_table() if cold else tn.water_cooler()
    stand(wc, 410, 278, k=0.3)
    ot = art.orange_table(bare=cold)
    stand(ot, 444, 278, k=0.3)
    mc.block(392, 262, 460, 278)
    L['spots'] = [['cooler', 393, 244, 34, 34]]
    T['drinks'] = [393, 244, 68, 34]
    # a bench to sit and watch from, by the drinks
    bn = gk.bench(44)
    bnx, bny = 496, 284
    shadow(bnx + 2, bny + 1, 22, 2, 0.3, seed=741)
    put(at(bn, bnx, bny))
    mc.block(bnx - 21, bny - 8, bnx + 21, bny)
    T['bench'] = []
    for dx in (-10, 10):
        T['bench'].append(len(L['seats']))
        L['seats'].append(dict(x=bnx + dx, y=bny + 1, ax=bnx + dx, ay=bny - 14, pose='front', flip=False, hit=[bnx + dx - 10, bny - 26, 20, 28]))
    stand(mc.bin_('#2f6a44', True), 464, 286, k=0.3)
    # the bus stop
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=740)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 26, STOP[0] + 2, STOP[1])
    bus.route(L)
    # where people stand about
    L['stands'] += [dict(x=86, y=268, face='up'), dict(x=134, y=272, face='up'), dict(x=388, y=252, face='up'), dict(x=462, y=258, face='up'),
                    dict(x=128, y=80, face='down'), dict(x=396, y=80, face='down'), dict(x=26, y=262, face='right')]


# ══════════════════════════ floodlights, lamps ══════════════════════════

def draw_lights(mc, L, H_):
    put, at, shadow = H_['put'], H_['at'], H_['shadow']
    T = L['things']
    T['lamps'] = []
    for k, (fx, fy, tall) in enumerate(((132, 70, 66), (392, 72, 68))):
        fl, head = gk.floodlight(tall)
        shadow(fx + 2, fy + 1, 7, 2, 0.35, seed=750 + k)
        put(at(fl, fx, fy), over=fy)
        mc.block(fx - 4, fy - 3, fx + 4, fy)
        hx, hy = fx - fl.w // 2 + head[0], fy - fl.h + 1 + head[1]
        T['lamps'].append([hx, hy])
        mc.light(hx, hy, 20, 14, '#f4f6ff', 0.32)
    # the pools of light they throw on the pitch (the night shows these as holes in the dark)
    T['lamps'].append(T['stop_lamp'])
    for (cx, cy, rx, ry) in ((110, 110, 110, 64), (264, 100, 120, 60), (418, 110, 110, 64), (110, 200, 110, 64), (264, 200, 120, 64), (418, 200, 110, 64),
                            (264, 262, 150, 30), (440, 268, 90, 26), (187, 155, 100, 56), (341, 155, 100, 56)):
        mc.light(cx, cy, rx, ry, '#eef2ff', 0.16)


def draw_goal(mc, put, faces_right):
    """A goal, seen from above and a little in front, drawn as one piece: the two white posts standing up from the goal
    line (leaning back a little at their tops: the camera looks down on them), the crossbar between their tops, raised
    up the picture, and one net running back from the frame to a lower back bar: its roof, its two sides and its back,
    all one fine white mesh with the grass showing through, the top of the roof catching the light and its far side in
    shade. A contact shadow at each post's foot, the grass in the net's shade under it. Anybody further up the picture
    than the near post's foot is drawn behind it."""
    rgb, mix, Mat, base = mc.rgb, mc.mix, mc.Mat, mc.base
    hsh = mc.hsh
    a = base.a
    gl = PX0 if faces_right else PX1
    s = -1 if faces_right else 1                         # from the goal line back into the net
    bx = gl + s * NET                                    # the back bar's x
    back_h = GOAL_H - 8                                  # (lower than the crossbar)
    tx = gl + s * LEAN                                   # the posts' tops, leaning back

    def blend(x, y, col, k):
        if 0 <= x < mc.W and 0 <= y < mc.H:
            cur = tuple(int(v) for v in a[y, x, :3])
            a[y, x, :3] = mix(cur, col, k)
    # the shade under the net, and a contact shadow at each post's foot
    for y in range(GY0 - 1, GY1 + 2):
        for x in range(min(gl, bx), max(gl, bx) + 1):
            blend(x, y, (24, 30, 20), 0.3 if hsh(x, y, 620) % 4 else 0.4)
    for fy in (GY0, GY1):
        for x in range(gl - 2, gl + 4):
            blend(x, fy + 1, (14, 22, 14), 0.45)
        blend(gl + 4, fy + 1, (14, 22, 14), 0.2)
    lit, mid, dim = rgb('#f2f5f8'), rgb('#d2dae2'), rgb('#a8b4c0')
    white = Mat('#f4f6f8', hi='#ffffff', lo='#9aa4ae')

    def mesh(c, x, y, col):
        if (x + y) % 3 == 0 or (x - y) % 3 == 0:
            c.px(x, y, col)

    def frame(c):
        # the net first: the far side (in shade), the back (a hanging curtain behind it all), the roof (lit), the near side
        lo_x, hi_x = min(gl, bx), max(gl, bx)
        for x in range(lo_x, hi_x + 1):
            u = abs(x - gl) / NET
            for (fy, col) in ((GY0, dim), (GY1, mid)):
                top = round(fy - GOAL_H + LEAN * 0 + u * (GOAL_H - back_h))
                for y in range(top + 1, fy + 1):
                    mesh(c, x, y, col)
        for y in range(GY0 - back_h, GY1 + 1):
            mesh(c, bx, y, dim)
        for y in range(GY0 - GOAL_H, GY1 - back_h + 1):
            for x in range(min(tx, bx), max(tx, bx) + 1):
                u = (x - tx) / (bx - tx)
                top = GY0 - GOAL_H + u * (GOAL_H - back_h)
                bot = GY1 - GOAL_H + u * (GOAL_H - back_h)
                if top <= y <= bot:
                    mesh(c, x, y, lit if y < top + 3 else mid)
        # the back bar and its uprights, thin
        for y in range(GY0 - back_h, GY1 - back_h + 1):
            c.px(bx, y, white.lo)
        for fy in (GY0, GY1):
            for y in range(fy - back_h, fy + 1):
                c.px(bx, y, white.lo)
        # the ropes along the top of each side
        for (fy, col) in ((GY0, dim), (GY1, white.lo)):
            n = abs(bx - tx)
            for i in range(n + 1):
                x = tx + (bx - tx) * i // n
                c.px(x, round(fy - GOAL_H + (GOAL_H - back_h) * i / n), col)
    put(frame, over=GY1 + 1, edge=False)

    def posts(c):
        # the frame: the far post, the crossbar, the near post, each three dots wide, lit on the side toward the light
        def post(fy):
            for k in range(GOAL_H + 1):
                x = gl + round(s * LEAN * k / GOAL_H)
                y = fy - k
                c.px(x - 1, y, white.hi); c.px(x, y, white.base); c.px(x + 1, y, white.lo)
        post(GY0)
        for y in range(GY0 - GOAL_H, GY1 - GOAL_H + 1):
            c.px(tx - 1, y, white.hi); c.px(tx, y, white.base); c.px(tx + 1, y, white.lo)
        c.rect(tx - 1, GY0 - GOAL_H - 1, tx + 1, GY0 - GOAL_H - 1, white.hi)
        post(GY1)
    put(posts, over=GY1 + 1)


def seal_pockets(mc, L):
    """Every free cell must be reachable on foot from where riders get off the bus (the page walks people by a 4-way
    search over the grid, and puts them straight into a cell it cannot reach: a jump). Any free cell the search does not
    reach is blocked, that cell alone."""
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
    print('soccer: %d free cells could not be walked to from the stop, and were blocked: %s' % (len(cut), [(c * CELL, r * CELL) for c, r in cut]))
