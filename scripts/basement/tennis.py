"""The tennis court: out on the bus. One hard court runs up the middle of the picture, its net across the middle, a
player at the top end and one at the bottom: a blue playing surface with crisp white lines on a green surround,
scuffed along the baselines where feet turn, the net with its white band, its posts and its shadow. The umpire's high
chair stands at the net on the left; a players' bench each side, with towels, bags and a ball hopper; a ball machine
parked at the side (the page's: it rolls out to feed anybody alone on court); a chain-link fence all round, green wind
screen on the far and side runs, a low rail along the near side so the near player is seen; floodlights on tall masts
along both sides (night under the lights).

Outside the fence: the scoreboard with its flip numbers and the water cooler on the left, by the picnic table and the
racket rack; the booking hut and a small stand of bleachers on the right; hedges and trees beyond the far fence. The
bus stop is on the pavement along the bottom, outside the gate, the road under it, as at the go-kart track.

The ball, the players' rackets, the ball machine, the scores and the calls are the page's (client/src/basement/
tennis.tsx) and the server's (server/basement/tennis.ts); the court's numbers both need are in
client/src/basement/tennis-logic.ts (they must match COURT below). SHELL = False: no basement, its own ground."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'Tennis court'
BLURB = 'Real rallies, one on one'
ORDER = 1140
SHELL = False
VIGNETTE = 0.1
GROUND = (4, 4, 524, 302)                        # where feet may go: down to the gutter, not out into the road (less what walk_blocks fences off)
EXTRA = {}


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


camp = _load('camp_art')
bus = _load('bus_art')
gk = _load('gokart_art')
ca = _load('cages_art')
art = _load('tennis_art')

# the bottom of the picture, as at the go-kart track: the pavement riders wait on, its kerb, the road the bus runs along
WALK = (290, 300)
KERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333                                   # the y of the bus's wheels (its top is 72 above)
STOP = (24, 295)                                 # the foot of the bus stop's pole
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (40, 297): the bus stands over x -4..146

# the fence round the court: its feet (the far run at FY0, the near rail at FY1, the sides at FX0 and FX1)
FX0, FX1, FY0, FY1 = 112, 416, 40, 284
FENCE_H, RAIL_H = 34, 14                         # the far and side runs stand this tall; the near rail is low
GATES = ((118, 140), (388, 410))                 # the gates in the near rail, by the corners
# the court (client/src/basement/tennis-logic.ts COURT has the same numbers)
COURT = dict(dl=184, dr=344, sl=200, sr=328, top=68, bot=260, net=164, svt=110, svb=218, cx=264, netH=13, post=(178, 350))
SPOT_TOP = (264, 50)                             # where each end's player waits, behind the middle of the baseline
SPOT_BOT = (264, 274)


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    camp.setup(mc)
    gk.setup(mc)
    ca.setup(mc)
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
            mc.block(x - cv.w // 2 + 1, y - cv.h + 3, x + cv.w // 2 - 1, y)      # (all of it: nobody's feet inside it)

    H_ = dict(put=put, at=at, shadow=shadow, stand=stand)
    draw_ground(mc, L)
    draw_court(mc, L)
    draw_back(mc, L, H_)
    draw_fence(mc, L, H_)
    draw_round(mc, L, H_)
    walk_blocks(mc, L)
    seal_pockets(mc, L)
    T['busLane'] = BUS_LANE
    T['status'] = 'At the tennis court'
    T['bg'] = 'var(--tennis-bg, #2a4a2c)'


# ══════════════════════════ the ground: grass, the paths, the pavement and the road ══════════════════════════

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
    # a path of paving slabs from the gate round the left of the fence and up past the picnic table to the scoreboard;
    # and one from the right-hand gate to the bleachers and the hut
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
    slabs(12, 214, 100, 288, 10)                                 # the patio round the picnic table, out to the pavement
    slabs(40, 104, 72, 214, 11)                                  # up to the water and the scoreboard
    slabs(428, 252, 520, 288, 12)                                # by the right-hand gate
    slabs(492, 96, 520, 252, 13)                                 # up behind the bleachers to the hut
    slabs(428, 96, 492, 120, 14)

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
    for kk, (pcx, pcy, prx, pry) in enumerate(((310, 322, 26, 7), (470, 318, 14, 6))):     # patches, sealed with tar
        for y in range(pcy - pry - 2, min(H, pcy + pry + 3)):
            for x in range(pcx - prx - 3, pcx + prx + 4):
                dd = max(abs(x - pcx) / prx, abs(y - pcy) / pry) + noise(x, y, 4, 90 + kk) * 0.12
                if dd > 1.04 or y <= ROAD[0] + 2:
                    continue
                cur = tuple(int(v) for v in a[y, x, :3])
                a[y, x, :3] = mix(cur, (36, 37, 42), 0.75) if dd > 0.95 and hsh(x, y, 91) % 3 else shade(cur, 0.13)
    for kk in range(5):                                                # cracks
        x, y = 20 + hsh(kk, 1, 92) % 490, ROAD[0] + 8 + hsh(kk, 2, 92) % 18
        ang = (hsh(kk, 3, 92) % 628) / 100
        for i in range(14 + hsh(kk, 4, 92) % 20):
            ang += ((hsh(kk, i, 93) % 7) - 3) * 0.18
            x += math.cos(ang); y += math.sin(ang) * 0.5
            if ROAD[0] + 5 < y < H and 0 <= x < W:
                a[round(y), round(x), :3] = rgb('#24252a')
    for kk, (ox_, oy_, orx, ory) in enumerate(((240, 326, 10, 3), (420, 328, 8, 2.5))):    # oil where traffic waits
        for y in range(int(oy_ - ory) - 1, min(H, int(oy_ + ory) + 2)):
            for x in range(int(ox_ - orx) - 1, int(ox_ + orx) + 2):
                dd = ((x - ox_) / orx) ** 2 + ((y - oy_) / ory) ** 2 + noise(x, y, 3, 94 + kk) * 0.4
                if dd < 1:
                    a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (22, 20, 26), 0.45 * (1 - dd) + 0.1)
    for gx_ in (290, 476):                                             # drains in the gutter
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


# ══════════════════════════ the court ══════════════════════════

def draw_court(mc, L):
    """The green surround inside the fence, the blue court, the lines, the scuffs, the net's footing (the net itself is
    drawn with the fence, in front of whoever is beyond it)."""
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    hsh, noise = mc.hsh, mc.noise
    a = base.a
    C = COURT
    green = [rgb(c) for c in ('#2f6e4a', '#357a52', '#3b845a', '#428e62')]
    blue = [rgb(c) for c in ('#24568e', '#2a6098', '#2f68a2', '#3672ac')]
    for y in range(FY0 + 1, FY1):
        for x in range(FX0 + 2, FX1 - 1):
            inside = C['dl'] <= x <= C['dr'] and C['top'] <= y <= C['bot']
            pal = blue if inside else green
            # acrylic over asphalt: a fine sandy grain, slow patches where it has been resurfaced, the roller's laps
            h = hsh(x, y, 500) % 100
            k = 2 if h < 55 else 1 if h < 72 else 3 if h < 90 else 0
            lump = noise(x, y, 30, 501)
            if lump > 0.45 and k < 3:
                k += 1
            elif lump < -0.5 and k > 0:
                k -= 1
            col = pal[k]
            if (y // 22) % 2 == 0 and hsh(x, y, 502) % 5 == 0:
                col = tint(col, 0.03)                               # the laps of the roller, faint across it
            if not inside and noise(x, y, 6, 503) > 0.62:
                col = shade(col, 0.06)                              # damp and dust settled in the surround
            a[y, x, :3] = col
    # scuffs: where feet turn and slide behind each baseline and at the T, rubber dragged pale across the blue
    for (sx, sy, rx, ry, k) in ((C['cx'], C['top'] - 6, 40, 9, 0.22), (C['cx'], C['bot'] + 6, 40, 9, 0.22), (C['cx'], C['svt'], 14, 5, 0.12),
                                (C['cx'], C['svb'], 14, 5, 0.12), (C['cx'] - 40, C['top'] - 4, 16, 5, 0.12), (C['cx'] + 40, C['bot'] + 4, 16, 5, 0.12)):
        for y in range(int(sy - ry), int(sy + ry) + 1):
            for x in range(int(sx - rx), int(sx + rx) + 1):
                d = ((x - sx) / rx) ** 2 + ((y - sy) / ry) ** 2 + noise(x, y, 5, sx + sy) * 0.4
                if d < 1 and hsh(x, y, 504) % 3:
                    cur = tuple(int(v) for v in a[y, x, :3])
                    a[y, x, :3] = mix(cur, (196, 200, 206), k * (1 - d) * (0.6 + 0.4 * (hsh(x // 3, y, 505) % 2)))
        for j in range(10):                                           # black streaks off rubber soles
            x0, y0 = sx - rx * 0.7 + hsh(j, 1, sx) % int(rx * 1.4), sy - ry * 0.6 + hsh(j, 2, sy) % max(1, int(ry * 1.2))
            ln = 4 + hsh(j, 3, sx) % 6
            dx = 1 if hsh(j, 4, sx) % 2 else -1
            for i in range(ln):
                xx, yy = int(x0 + i * dx), int(y0 + i * 0.3)
                cur = tuple(int(v) for v in a[yy, xx, :3])
                a[yy, xx, :3] = mix(cur, (30, 32, 40), 0.35)
    # the lines: two dots wide for the baselines, one elsewhere; white with a cool edge, chipped here and there
    white, edge = rgb('#f4f6f8'), rgb('#c8d2dc')

    def hline(x0, x1, y, wide=1):
        for x in range(x0, x1 + 1):
            for d in range(wide):
                c = white if hsh(x, y + d, 510) % 37 else edge
                a[y + d, x, :3] = c
            a[y + wide, x, :3] = mix(tuple(int(v) for v in a[y + wide, x, :3]), (20, 30, 60), 0.18)

    def vline(x, y0, y1):
        for y in range(y0, y1 + 1):
            a[y, x, :3] = white if hsh(x, y, 511) % 41 else edge
            a[y, x + 1, :3] = mix(tuple(int(v) for v in a[y, x + 1, :3]), (20, 30, 60), 0.14)
    hline(C['dl'], C['dr'], C['top'], 2)
    hline(C['dl'], C['dr'], C['bot'] - 1, 2)
    for x in (C['dl'], C['sl'], C['sr'], C['dr']):
        vline(x, C['top'], C['bot'])
    hline(C['sl'], C['sr'], C['svt'])
    hline(C['sl'], C['sr'], C['svb'])
    vline(C['cx'], C['svt'], C['svb'])
    for (y, d) in ((C['top'] + 2, 1), (C['bot'] - 2, -1)):            # the centre marks
        for k in range(3):
            a[y + k * d, C['cx'], :3] = white
    # the net's footing: a strip of worn paint under it, and the posts' sockets
    for x in range(C['post'][0] - 2, C['post'][1] + 3):
        y = C['net']
        cur = tuple(int(v) for v in a[y + 1, x, :3])
        a[y + 1, x, :3] = shade(cur, 0.12)
    # a painted logo on the surround behind each baseline: the club's initials, worn
    t = mc.Cv(mc.W, mc.H)
    for (yy, txt) in ((C['top'] - 22, 'PARK COURTS'), (C['bot'] + 13, 'COURT 1')):
        tw = mc.sign_width(txt)
        mc.sign(t, C['cx'] - tw // 2, yy, txt, 1, rgb('#e8ecf0'))
    for y, x in zip(*np.nonzero(t.a[..., 3] > 0)):
        if hsh(x, y, 512) % 4:
            a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (232, 236, 240), 0.38)


# ══════════════════════════ the fence, the net, the masts ══════════════════════════

def draw_fence(mc, L, H_):
    put, at, shadow = H_['put'], H_['at'], H_['shadow']
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    T = L['things']
    C = COURT
    steel = Mat('#8a9098', hi='#d0d4da', lo='#4a4e58')
    screen = [rgb(c) for c in ('#163a26', '#1c4630', '#22523a', '#2a5e44')]
    mesh_c, mesh_d = rgb('#a8aeb6'), rgb('#7a8088')
    a = base.a
    top = FY0 - FENCE_H

    # ── the far run: the wind screen (a dark green cloth, laced to the fence, the club's name stencilled on it), chain link
    # above it with the hedge showing through, the top rail, the posts ──
    def far(c):
        for y in range(top, FY0 + 1):
            for x in range(FX0, FX1 + 1):
                if y >= top + 10:
                    k = 1 + (hsh(x, y, 520) % 3 == 0)
                    if (x - FX0) % 38 in (0, 1):
                        k = 0                                       # where one length of cloth meets the next
                    elif (y - top) % 6 == 0 and (x % 4) == 0:
                        k = 3                                       # the lacing
                    if y == top + 10:
                        k = 3
                    if y >= FY0 - 1:
                        k = 0
                    c.px(x, y, screen[k])
                elif ((x + y) % 4 == 0 or (x - y) % 4 == 0):
                    c.px(x, y, mesh_c if (x + y) % 8 < 4 else mesh_d)
        tw = mc.sign_width('PARK TENNIS CLUB')
        mc.sign(c, C['cx'] - tw // 2, top + 15, 'PARK TENNIS CLUB', 1, rgb('#8ab89a'))
        c.part(mc.rows(FX0, top, FX1, top + 1), steel, hi='t', lo='b')
        for x in range(FX0, FX1 + 1, 38):
            c.part(mc.rows(x - 1, top - 1, x + 1, FY0), steel, hi='l', lo='r')
            c.rect(x - 1, top - 2, x + 1, top - 2, steel.hi)
    put(far)
    for y in range(FY0 + 1, FY0 + 5):                                  # the far run's shadow on the surround
        for x in range(FX0 + 2, FX1 - 1):
            a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.26 - 0.06 * (y - FY0 - 1))

    # ── the side runs, seen end on: the cloth's edge, posts and the rail (they stand up into the picture) ──
    def sides(c):
        for x in (FX0, FX1):
            for y in range(top, FY1 - RAIL_H):
                c.px(x, y, screen[1] if (y // 3) % 2 else screen[2])
                c.px(x + (1 if x == FX0 else -1), y, screen[0])
            for y in range(FY0 + 30, FY1 + 1, 38):
                c.part(mc.rows(x - 1, y - FENCE_H, x + 1, y), steel, hi='l', lo='r')
                c.rect(x - 2, y - FENCE_H - 1, x + 2, y - FENCE_H - 1, steel.hi)
    put(sides)
    for x in (FX0, FX1):
        mc.block(x - 2, FY0 - 4, x + 2, FY1)
    for y in range(FY0, FY1):                                          # their shadows: the left run's falls inside, the right's outside
        for dx in (2, 3, 4):
            for x in (FX0 + dx, FX1 + dx):
                if 0 <= x < W:
                    a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.2 - 0.05 * (dx - 2))

    # ── the near rail: low chain link on posts, a top rail, the two gates (open, swung back) ──
    def near(c):
        for y in range(FY1 - RAIL_H, FY1 + 1):
            for x in range(FX0, FX1 + 1):
                if any(g0 <= x <= g1 for g0, g1 in GATES):
                    continue
                if ((x + y) % 5 == 0 or (x - y) % 5 == 0) and hsh(x, y, 530) % 4:
                    c.px(x, y, mesh_c if (x + y) % 10 < 5 else mesh_d)
        segs, x = [], FX0
        for g0, g1 in GATES:
            segs.append((x, g0 - 1)); x = g1 + 1
        segs.append((x, FX1))
        for s0, s1 in segs:
            c.part(mc.rows(s0, FY1 - RAIL_H, s1, FY1 - RAIL_H + 1), steel, hi='t', lo='b')
            c.rect(s0, FY1, s1, FY1, steel.lo)
        for px_ in list(range(FX0, FX1 + 1, 38)) + [g for gg in GATES for g in (gg[0] - 1, gg[1] + 1)]:
            c.part(mc.rows(px_ - 1, FY1 - RAIL_H - 2, px_ + 1, FY1), steel, hi='l', lo='r')
            c.rect(px_ - 1, FY1 - RAIL_H - 3, px_ + 1, FY1 - RAIL_H - 3, steel.hi)
        for g0, g1 in GATES:                                            # each gate swung open, out onto the grass
            hx = g0 - 1 if g0 < 200 else g1 + 1
            dx = 1 if g0 < 200 else -1
            for i in range(0, 14):
                xx, yy = hx + dx * (2 + i // 3), FY1 + 2 + i
                c.px(xx, yy - RAIL_H + 2, steel.base)
                c.px(xx, yy, steel.lo)
                if i % 3 == 0:
                    for k in range(RAIL_H - 2):
                        c.px(xx, yy - k, mesh_d if k % 2 else mesh_c)
    put(near, over=FY1)
    segs = []
    x = FX0
    for g0, g1 in GATES:
        mc.block(x, FY1 - 3, g0 - 3, FY1); x = g1 + 3
    mc.block(x, FY1 - 3, FX1, FY1)
    for y in range(FY1 + 1, FY1 + 3):
        for x in range(FX0, FX1 + 1):
            if not any(g0 <= x <= g1 for g0, g1 in GATES) and (x + y) % 2 == 0:
                a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.16)

    # ── the net: the posts and their winders, the mesh, the white band sagging to the middle, the centre strap; its
    # shadow thrown down and to the right across the court ──
    p0, p1, ny, nh = C['post'][0], C['post'][1], C['net'], C['netH']

    def band_y(x):
        u = (x - p0) / (p1 - p0)
        return ny - nh + round(2 * math.sin(u * math.pi))           # (it sags a little to the strap in the middle)
    for x in range(p0 + 2, p1 - 1):                                    # the shadow first, on the base
        by = band_y(x)
        for k in range(nh + 1):
            sy = ny + 2 + k // 3
            sx = x + 3 + k // 2
            if 0 <= sx < W and (k % 2 == 0 or (x + k) % 2 == 0):
                a[sy, sx, :3] = shade(tuple(int(v) for v in a[sy, sx, :3]), 0.2)

    def net(c):
        for x in range(p0 + 2, p1 - 1):
            by = band_y(x)
            for y in range(by + 2, ny + 1):
                if (x + y) % 4 == 0 or (x - y) % 4 == 0:
                    c.px(x, y, rgb('#14161c') if (x + y) % 8 < 4 else rgb('#262932'))
            c.px(x, by + 2, rgb('#1a1c22'))
            c.px(x, by, rgb('#ffffff')); c.px(x, by + 1, rgb('#d4dae2'))           # the band, lit along its top
            c.px(x, ny, rgb('#3a3d46'))
        cx = C['cx']                                                   # the centre strap
        c.rect(cx - 1, band_y(cx) + 2, cx + 1, ny, rgb('#e8ecf0')); c.rect(cx + 1, band_y(cx) + 2, cx + 1, ny, rgb('#a8b0ba'))
        c.rect(cx - 1, ny + 1, cx + 1, ny + 1, rgb('#5a5e68'))
        post = Mat('#2e6a44', hi='#5a9a6e', lo='#163a26')
        for px_ in (p0, p1):
            c.part(mc.rows(px_ - 1, ny - nh - 3, px_ + 1, ny), post, hi='l', lo='r')
            c.rect(px_ - 1, ny - nh - 4, px_ + 1, ny - nh - 4, post.hi)
            c.part(mc.rows(px_ - 2, ny, px_ + 2, ny + 1), Mat('#5a5e68', hi='#8a8e96', lo='#3a3d46'), hi='t', lo='b')
        c.rect(p0 - 3, ny - nh + 3, p0 - 2, ny - nh + 4, rgb('#c8ccd2')); c.px(p0 - 4, ny - nh + 4, rgb('#8a8e96'))   # the winder's handle
    put(net, over=ny, edge=False)
    T['netband'] = [[x, band_y(x)] for x in (p0 + 2, C['cx'], p1 - 2)]

    # ── the floodlight masts, two each side outside the fence ──
    T['lamps'] = []
    for k, (fx, fy) in enumerate(((104, 104), (104, 232), (420, 92), (420, 262))):
        fl, head = gk.floodlight(110)
        shadow(fx + 2, fy + 1, 7, 2, 0.35, seed=430 + k)
        put(at(fl, fx, fy), over=fy)
        mc.block(fx - 1, fy - 8, fx + 1, fy)                             # (a pole: only its foot is in the way)
        hx, hy = fx - fl.w // 2 + head[0], fy - fl.h + 1 + head[1]
        T['lamps'].append([hx, hy])
        mc.light(hx, hy, 18, 12, '#f4f6ff', 0.3)
    # the light they throw: pools over each half and the middle, and down the sides
    for (cx, cy, rx, ry) in ((264, 110, 120, 70), (264, 220, 120, 70), (264, 164, 150, 40)):
        mc.light(cx, cy, rx, ry, '#eef2ff', 0.12)


# ══════════════════════════ round the court ══════════════════════════

def draw_round(mc, L, H_):
    put, at, shadow, stand = H_['put'], H_['at'], H_['shadow'], H_['stand']
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    T = L['things']
    C = COURT

    # ══════════ the two ends: a player's spot behind the middle of each baseline ══════════
    T['ends'] = []
    for k, (sx, sy, face) in enumerate(((SPOT_TOP[0], SPOT_TOP[1], 'down'), (SPOT_BOT[0], SPOT_BOT[1], 'up'))):
        T['ends'].append(len(L['seats']))
        half = [C['dl'] - 12, FY0 + 2, C['dr'] - C['dl'] + 24, C['net'] - FY0 - 6] if k == 0 else [C['dl'] - 12, C['net'] + 6, C['dr'] - C['dl'] + 24, FY1 - C['net'] - 8]
        L['seats'].append(dict(x=sx, y=sy, ax=sx, ay=sy, pose='stand', flip=False, face=face, only=True, hit=half))



    # ══════════ the umpire's chair, at the net on the left ══════════
    uc = art.umpire_chair()
    ux, uy = 160, C['net'] + 10
    shadow(ux + 5, uy + 1, 15, 3, 0.35, seed=300)
    put(at(uc, ux, uy), over=uy)
    mc.block(ux - 15, uy - uc.h + 8, ux + 15, uy)                        # (the whole chair: nobody walks between its legs)
    T['chair'] = [ux - uc.w // 2, uy - uc.h + 1, uc.w, uc.h]

    # ══════════ the players' benches, one each side, with towels, bags, a ball hopper ══════════
    T['benches'] = []
    for side, (bx, faces_right, towel_c, bag_c) in enumerate(((124, True, '#f4f4ee', '#c8282c'), (394, False, '#7ac8e8', '#1f4aa8'))):
        T['benches'] += side_bench(mc, L, H_, bx, 200, 2, faces_right, towel_c)
        bg = art.bag(bag_c, flip=not faces_right)
        gx = bx - 6 if faces_right else bx - 10
        put(lambda c, bg=bg, gx=gx: c.paste(bg, gx, 240), shadow=True)
        mc.block(gx, 241, gx + 25, 248)
        hp = art.ball_hopper()
        hx = bx + (24 if faces_right else -14)
        stand(hp, hx, 186)
    T['hoppers'] = [[124 + 24, 186], [394 - 14, 186]]

    # ══════════ the ball machine's place, parked at the side (the page draws it) ══════════
    mx, my = 392, 100
    shadow(mx + 2, my + 1, 12, 2.5, 0.25, seed=310)
    a = base.a
    for x in range(mx - 14, mx + 15):                                   # a worn patch where it stands
        for y in range(my - 4, my + 4):
            if ((x - mx) / 15) ** 2 + ((y - my) / 4.5) ** 2 < 1 and hsh(x, y, 311) % 3:
                a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (90, 110, 100), 0.25)
    mc.block(mx - 12, my - 5, mx + 12, my)
    T['machine'] = dict(park=[mx, my], feed=[[C['cx'], C['top'] - 10], [C['cx'], C['bot'] + 12]])

    # ══════════ a court roller leaning on the fence, a bucket of lost balls ══════════
    rl = Cv(14, 30)
    st = Mat('#9aa0a8', hi='#d6dae0', lo='#5a5e68')
    art.line(rl, 7, 0, 7, 22, st.lo); art.line(rl, 8, 0, 8, 22, st.base)
    rl.rect(4, 0, 11, 1, rgb('#2a2a30'))
    rl.part(mc.ellipse(7, 25, 6.5, 3.5), Mat('#3a5a8a', hi='#6a8ac0', lo='#22385a'), hi='tl', lo='rb')
    rl.rect(1, 25, 13, 25, rgb('#7a9ad0'))
    stand(rl, 130, 70, k=0.25)
    bk = Cv(12, 11)
    bk.part(mc.rows(1, 3, 10, 10), Mat('#c8282c', hi='#f05a4a', lo='#7a1414'), hi='tl', lo='rb')
    bk.part(mc.ellipse(5.5, 2.5, 5, 2), Mat('#4a1010', lo='#2a0808'), hi='', lo='')
    for (x, y) in ((3, 1), (6, 2), (8, 1), (4, 3)):
        bk.px(x, y, rgb('#dcee4a')); bk.px(x + 1, y, rgb('#a8ba38'))
    stand(bk, 404, 64, k=0.25)

    # ══════════ outside, on the left: the scoreboard, the water, the racket rack, the picnic table ══════════
    sb, srows, sstrip = art.scoreboard()
    sbx, sby = 52, 96
    s0x, s0y = sbx - sb.w // 2, sby - sb.h + 1
    shadow(sbx + 4, sby + 1, 36, 2.5, 0.35, seed=400)
    put(at(sb, sbx, sby), over=sby)
    mc.block(s0x + 2, s0y + 6, s0x + sb.w - 3, sby)
    T['score'] = dict(rows=[[s0x + r[0], s0y + r[1], r[2], r[3], s0x + r[4], s0y + r[5], r[6], r[7], s0x + r[8], s0y + r[9]] for r in srows],
                      strip=[s0x + sstrip[0], s0y + sstrip[1], sstrip[2], sstrip[3]], box=[s0x, s0y, sb.w, 60], z=sby + 1)
    mc.light(sbx, s0y + 18, 40, 22, '#fff6e0', 0.16)
    T['lamps'].append([sbx, s0y + 7])

    wc = art.water_cooler()
    stand(wc, 30, 136)
    L['spots'] = [['cooler', 30 - 17, 136 - 33, 34, 34]]
    T['cooler'] = [30, 136]
    put(at(mc.bin_('#2f6a44', True), 62, 136), over=136, shadow=True)
    mc.block(56, 115, 68, 136)

    rk = art.racket_rack()
    stand(rk, 84, 170)
    T['rack'] = [84 - rk.w // 2, 170 - rk.h + 1, rk.w, rk.h]

    T['picnic'] = []
    px_, py_ = 52, 236
    far, nearb = gk.picnic_table()
    x0 = px_ - gk.PICNIC_W // 2
    y0 = py_ - 33
    bench_part, top_part = Cv(W, H), Cv(W, H)
    for yy in range(far.h):
        for xx in range(far.w):
            col = far.get(xx, yy)
            if col:
                (bench_part if yy < 9 else top_part).px(x0 + xx, y0 + yy, col)
    put(lambda c, b=bench_part: c.paste(b, 0, 0))
    shadow(px_ + 3, py_ + 1, 28, 3, 0.3, seed=410)
    put(lambda c, t=top_part: c.paste(t, 0, 0), over=py_ - 8)
    put(lambda c, n=nearb, x0=x0, y0=y0: c.paste(n, x0, y0), over=py_ + 1)
    mc.block(x0 + 2, y0 + 10, x0 + gk.PICNIC_W - 3, py_ - 2)
    for dx in (-12, 12):
        T['picnic'].append(len(L['seats']))
        L['seats'].append(dict(x=px_ + dx, y=py_ - 12, ax=px_ + dx, ay=y0 - 6, pose='front', flip=False, hit=[px_ + dx - 10, y0 - 30, 20, 30]))
    for dx in (-12, 12):
        T['picnic'].append(len(L['seats']))
        L['seats'].append(dict(x=px_ + dx, y=py_ - 3, ax=px_ + dx, ay=py_ + 10, pose='back', flip=False, hit=[px_ + dx - 10, py_ - 30, 20, 34]))

    # ══════════ outside, on the right: the booking hut, the bleachers ══════════
    ht, win, lamp = art.hut()
    hx0, hfoot = 440, 86
    htop = hfoot - ht.h + 1
    shadow(hx0 + ht.w // 2 + 4, hfoot + 1, ht.w * 0.5, 2.5, 0.35, seed=420)
    put(lambda c: c.paste(ht, hx0, htop))
    mc.block(hx0, 4, hx0 + ht.w - 1, hfoot)
    T['windows'] = [[hx0 + win[0], htop + win[1], win[2], win[3]]]
    T['hut'] = [hx0, htop, ht.w, ht.h]
    mc.light(hx0 + lamp[0], htop + lamp[1] + 6, 16, 12, '#ffe8b0', 0.2)
    T['lamps'].append([hx0 + lamp[0], htop + lamp[1]])
    mc.light(hx0 + win[0] + win[2] // 2, hfoot + 6, 30, 14, '#ffd890', 0.18)
    T['bleachers'] = bleachers(mc, L, H_, 446, 150, 3, 3)

    # ══════════ on the pavement: a bench to wait on (clear of the bus), bins ══════════
    bn = gk.bench(40)
    bnx, bny = 470, 297
    shadow(bnx + 2, bny + 1, 20, 2, 0.3, seed=441)
    put(at(bn, bnx, bny))
    mc.block(bnx - 19, bny - 20, bnx + 19, bny)
    T['bench'] = []
    for dx in (-9, 9):
        T['bench'].append(len(L['seats']))
        L['seats'].append(dict(x=bnx + dx, y=bny + 1, ax=bnx + dx, ay=bny - 26, pose='front', flip=False, hit=[bnx + dx - 9, bny - 26, 18, 28]))
    stand(mc.bin_('#2f6a44', True), 506, 296, k=0.3)

    # ══════════ the bus stop, on the pavement outside the left gate ══════════
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=440)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 42, STOP[0] + 2, STOP[1])          # (the pole and just behind it: nobody is put standing in it)
    bus.route(L)

    # ══════════ bushes and trees at the edges ══════════
    for k, (x, y, r) in enumerate(((8, 288, 6), (110, 288, 6), (420, 288, 6), (522, 252, 7), (6, 196, 7), (96, 196, 6), (524, 108, 8), (512, 96, 6))):
        put(at(camp.bush(r, seed=450 + k, evergreen=True), x, y), over=y)
        mc.block(x - r + 2, y - 2 * r + 3, x + r - 2, y)
    for k, (x, y, kind, var) in enumerate(()):
        tr, sh = mc.tree(kind, var)
        shadow(x + 6, y + 1, 10, 3, 0.3, seed=460 + k)
        put(at(tr, x, y), over=y)
        mc.block(x - 6, y - 4, x + 6, y)

    # ══════════ the surround's odds and ends: balls lost along the fence, leaves blown into the corners, a drain, bottles ══════════
    a = base.a
    def ball_on(x, y):
        a[y, x, :3] = rgb('#eef68a'); a[y, x + 1, :3] = rgb('#c8da48')
        a[y + 1, x, :3] = rgb('#a8ba38'); a[y + 1, x + 1, :3] = rgb('#7a8a2a')
        a[y + 2, x, :3] = shade(tuple(int(v) for v in a[y + 2, x, :3]), 0.3); a[y + 2, x + 1, :3] = shade(tuple(int(v) for v in a[y + 2, x + 1, :3]), 0.3)
    for (x, y) in ((118, 52), (122, 58), (300, 44), (306, 45), (409, 150), (408, 214), (116, 250), (372, 270), (210, 276), (150, 104), (360, 60)):
        ball_on(x, y)
    leaf = [rgb(c) for c in ('#8a5a2a', '#b07a32', '#6a7a2a', '#c8923a')]
    for (cx_, cy_, n) in ((118, 46, 26), (408, 46, 22), (118, 278, 18), (408, 278, 20), (264, 44, 10)):
        for j in range(n):
            x = cx_ + (hsh(j, 1, cx_) % 15) - 7
            y = cy_ + (hsh(j, 2, cy_) % 9) - 4
            if FX0 + 2 <= x <= FX1 - 2 and FY0 + 1 <= y <= FY1 - 2:
                a[y, x, :3] = leaf[hsh(j, 3, cx_) % 4]
                if hsh(j, 4, cx_) % 2:
                    a[y, x + 1, :3] = leaf[(hsh(j, 3, cx_) + 1) % 4]
    for (gx_, gy_) in ((150, 150), (378, 150)):                         # drains in the surround, at the net
        for y in range(gy_, gy_ + 6):
            for x in range(gx_, gx_ + 10):
                edge = x in (gx_, gx_ + 9) or y in (gy_, gy_ + 5)
                a[y, x, :3] = rgb('#2a2c32') if edge else rgb('#5a5e66') if (x - gx_) % 2 else rgb('#141418')
    for (bx_, by_, col) in ((142, 230, '#2f62d8'), (388, 236, '#e8ecf0'), (383, 238, '#d8282e')):    # water bottles by the benches
        t = Cv(4, 9)
        t.part(mc.rows(0, 2, 3, 8), Mat(col, hi=tint(rgb(col), 0.4), lo=shade(rgb(col), 0.35)), hi='l', lo='r')
        t.rect(1, 0, 2, 1, rgb('#1c1c22'))
        put(lambda c, t=t, bx_=bx_, by_=by_: c.paste(t, bx_, by_ - 8), shadow=True)
    # long shadows of the masts across the grass and the surround (lit from the top left: they fall down and right)
    for (fx, fy) in ((104, 104), (104, 232), (420, 92), (420, 262)):
        for k in range(18):
            x, y = fx + 2 + k // 3, fy + 1 + k // 6
            if 0 <= x < W and 0 <= y < H:
                a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.18)
    # ══════════ the right-hand lawn: a bike rack with a bike in it ══════════
    br = Cv(34, 18)
    st = Mat('#9aa0a8', hi='#d6dae0', lo='#5a5e68')
    for x in range(2, 33, 6):
        for (y, x0, x1) in mc.ellipse(x + 2, 9, 2.5, 7):
            br.px(x0, y, st.hi); br.px(x1, y, st.lo)
    br.rect(0, 15, 33, 16, st.lo); br.rect(0, 15, 33, 15, st.base)
    bike = Cv(32, 20)
    for (wx, wy) in ((7, 13), (25, 13)):                                # two wheels: tyre, rim, spokes, hub
        for i in range(40):
            an = i * math.pi / 20
            bike.px(round(wx + 6 * math.cos(an)), round(wy + 6 * math.sin(an)), rgb('#1c1c22'))
            bike.px(round(wx + 5 * math.cos(an)), round(wy + 5 * math.sin(an)), rgb('#8a8e96') if math.sin(an) > 0 else rgb('#c8ccd2'))
        for i in range(6):
            an = i * math.pi / 3
            art.line(bike, wx, wy, round(wx + 4 * math.cos(an)), round(wy + 4 * math.sin(an)), rgb('#6a6e76'))
        bike.px(wx, wy, rgb('#d6dae0'))
    red, redl = rgb('#c8282c'), rgb('#f05a4a')
    for (x0, y0, x1, y1) in ((7, 13, 13, 5), (13, 5, 22, 5), (12, 6, 16, 13), (16, 13, 7, 13), (22, 5, 25, 13), (16, 13, 22, 5)):
        art.line(bike, x0, y0, x1, y1, red)
    art.line(bike, 13, 4, 22, 4, redl)
    bike.rect(10, 2, 15, 3, rgb('#1c1c22')); bike.px(10, 2, rgb('#4a4a52'))          # the saddle
    art.line(bike, 22, 5, 21, 1, rgb('#5a5e68')); bike.rect(19, 1, 24, 1, rgb('#2a2a30'))   # the bars
    bike.rect(15, 13, 17, 14, rgb('#3a3d46'))                                          # the pedals
    put(lambda c: c.paste(br, 486, 244), shadow=True)
    put(lambda c: c.paste(bike, 487, 243), over=262)
    mc.block(484, 243, 520, 262)

    # ══════════ where people stand about ══════════
    L['stands'] += [dict(x=130, y=100, face='right'), dict(x=380, y=130, face='left'), dict(x=150, y=272, face='up'), dict(x=380, y=274, face='up'),
                    dict(x=40, y=170, face='right'), dict(x=24, y=196, face='right'), dict(x=450, y=268, face='up'), dict(x=90, y=286, face='up'),
                    dict(x=240, y=296, face='up'), dict(x=330, y=296, face='up')]

    # ══════════ the pictures the page needs ══════════
    EXTRA['ball'] = art.ball_sheet().a
    EXTRA['racket'] = art.racket_sheet().a
    EXTRA['machine'] = art.machine_sheet().a
    T['sheets'] = dict(ball=[art.BALL_CELL, art.BALL_N], racket=[art.RACKET_CELL, art.RACKET_N], machine=[art.MACH_W, art.MACH_H])
    T['court'] = dict(COURT, fence=[FX0, FY0, FX1, FY1])


def side_bench(mc, L, H_, bx, y0, n, faces_right, towel_c):
    """A players' bench seen end on, running up the picture beside the court, its sitters side on facing the court: a
    seat of slats on steel legs, a backrest along the side away from the court, a towel over it. Their feet are at
    (x, y0 + 26 k); the seat is 14 above them. Returns the seats' numbers."""
    put, shadow = H_['put'], H_['shadow']
    rgb, mix, shade, tint, Mat, Cv = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv
    gap = 26
    ya, yb = y0 - 12, y0 + gap * (n - 1) + 10           # the bench's two ends, on the ground
    wood = Mat('#a37747', hi='#c79a66', lo='#6f4d2c')
    iron = Mat('#2a2e36', hi='#4a5060', lo='#14161c')
    back_x = bx - 3 if faces_right else bx + 10

    def f(c):
        for y in range(ya - 14, yb - 13):                # the seat's top: slats running along it
            for x in range(bx, bx + 10):
                k = (x - bx) % 3
                col = wood.hi if k == 0 else wood.lo if k == 2 else wood.base
                if (y - ya) % 17 == 0:
                    col = shade(col, 0.15)
                c.px(x, y, col)
        c.part(mc.rows(bx, yb - 13, bx + 9, yb - 11), wood, hi='t', lo='b')           # its near end
        for lx in (bx + 1, bx + 7):
            c.part(mc.rows(lx, yb - 10, lx + 1, yb), iron, hi='l', lo='r')
        c.part(mc.rows(back_x, ya - 26, back_x + 2, yb - 14), wood, hi='tl', lo='rb')  # the backrest
        for y in range(ya - 24, yb - 15, 6):
            c.px(back_x + 1, y, wood.lo)
        c.part(mc.rows(back_x, yb - 14, back_x + 2, yb - 12), iron, hi='t', lo='b')
        tl = art.towel(towel_c)
        c.paste(tl if faces_right else tl.flipped(), back_x - (6 if faces_right else 2), ya - 6)
    shadow(bx + 7, (ya + yb) / 2 + 1, 9, (yb - ya) / 2, 0.22, seed=bx)
    put(f, shadow=True)
    mc.block(min(bx, back_x) - 1, ya - 26, max(bx + 9, back_x + 2), yb)
    seats = []
    for k in range(n):
        y = y0 + gap * k
        x = bx + 2 if faces_right else bx + 7
        ax = bx + 24 if faces_right else bx - 16
        seats.append(len(L['seats']))
        L['seats'].append(dict(x=x, y=y, ax=ax, ay=y, pose='side', flip=faces_right, hit=[x - 10, y - 32, 22, 34]))
    return seats


def bleachers(mc, L, H_, x0, y0, tiers, n):
    """A small stand of aluminium bleachers beside the court, its watchers side on facing it (to the left): tiers
    stepping up away from the court, each a seat plank with a footboard in front of it, risers in shade under them, a
    rail at the back. Tier k's sitters have their feet on its footboard, 9 k above the ground. Returns the seats."""
    put, shadow = H_['put'], H_['shadow']
    rgb, shade, tint, Mat = mc.rgb, mc.shade, mc.tint, mc.Mat
    gap, tw, rise = 30, 24, 9
    ya, yb = y0 - 14, y0 + gap * (n - 1) + 10
    alu = Mat('#c8ccd2', hi='#f2f4f6', lo='#8a8e96')
    frame = Mat('#9aa0a8', hi='#d6dae0', lo='#5a5e68')

    def f(c):
        dark = rgb('#2a2c34')
        for k in range(tiers):
            tx = x0 + tw * k
            lift = 6 + rise * k
            # under the tier: its shadow, and the open frame at the near end (legs, a brace), the ground seen between
            for y in range(ya - lift + 2, yb + 1):
                for x in range(tx - 6, tx + 13):
                    if y > yb - lift + 2 and x not in (tx - 5, tx - 4, tx + 10, tx + 11):
                        continue
                    c.px(x, y, dark if (x + y) % 3 else rgb('#34363e'))
            for lx in (tx - 5, tx + 10):
                c.part(mc.rows(lx, yb - lift + 2, lx + 1, yb), frame, hi='l', lo='r')
            art.line(c, tx - 4, yb - 1, tx + 10, yb - lift + 3, frame.lo)
            # the footboard and the seat plank: aluminium, running along the tier, lit along the left, a gap between
            c.part(mc.rows(tx - 6, ya - lift - 2, tx - 1, yb - lift - 2), alu, hi='tl', lo='rb')
            c.part(mc.rows(tx + 2, ya - lift - 8, tx + 12, yb - lift - 8), alu, hi='tl', lo='rb')
            for y in range(ya - lift - 7, yb - lift - 8):                             # slats across it, each lit along its top
                k3 = (y - ya) % 4
                if k3 == 0:
                    c.rect(tx + 3, y, tx + 11, y, rgb('#5a5e68'))
                elif k3 == 1:
                    c.rect(tx + 3, y, tx + 11, y, alu.hi)
            c.part(mc.rows(tx + 2, yb - lift - 7, tx + 12, yb - lift - 5), Mat('#8a8e96', hi='#b8bcc4', lo='#5a5e68'), hi='t', lo='b')
            c.part(mc.rows(tx - 6, yb - lift - 1, tx - 1, yb - lift + 1), Mat('#8a8e96', hi='#b8bcc4', lo='#5a5e68'), hi='t', lo='b')
            # a seat pad for each sitter on the plank, blue, lit along its front edge, and its shadow on the footboard
            for j in range(n):
                sy = y0 + gap * j - lift
                c.part(mc.rows(tx + 3, sy - 22, tx + 11, sy - 10), Mat('#2f62d8', hi='#6a96f6', lo='#1b3c94'), hi='tl', lo='rb')
                c.rect(tx + 3, sy - 9, tx + 11, sy - 9, tint(rgb('#6a96f6'), 0.3))
                c.rect(tx - 5, sy - 6, tx - 2, sy - 6, rgb('#6a6e78'))
            # the stand's near end: a plate stepping up tier by tier, so the rise reads
            top_ = yb - lift - 8
            c.part(mc.rows(tx - 6, top_ + 3, tx + 12, yb), Mat('#a8acb4', hi='#d6dae0', lo='#6a6e78'), hi='t', lo='rb')
            c.rect(tx - 6, top_ + 3, tx + 12, top_ + 3, rgb('#f2f4f6'))
            for yy in range(top_ + 6, yb, 4):
                c.rect(tx - 4, yy, tx + 10, yy, rgb('#8a8e96'))
        bx = x0 + tw * tiers                                                          # the rail at the back
        lift = 6 + rise * (tiers - 1)
        top = ya - lift - 26
        c.part(mc.rows(bx - 9, top, bx - 8, yb - lift - 8), frame, hi='l', lo='r')
        for y in (top, top + 8):
            c.rect(bx - 9, y, bx - 7, y, frame.hi)
        for yy in range(top + 12, yb - lift - 8, 14):
            c.rect(bx - 9, yy, bx - 7, yy + 1, frame.lo)
    put(f, shadow=True)
    mc.block(x0 - 7, ya - 6 - rise * (tiers - 1) - 10, x0 + tw * tiers + 1, yb)       # (the whole stand, to its own top edge)
    # each tier's shadow: thrown down and to the right (the light is from the top left) across the right side of the tier
    # below it, where the step up is; and from the top tier onto the paving beside the stand
    a = mc.base.a
    for k in range(tiers):
        tx = x0 + tw * k
        lift = 6 + rise * k
        sx0, sx1 = (tx + 8, tx + 12) if k < tiers - 1 else (tx + 13, tx + 19)
        for y in range(ya - lift - 6, yb - lift - 4):
            for x in range(sx0, sx1 + 1):
                if 0 <= x < mc.W:
                    k_ = 0.46 - 0.06 * (x - sx0)
                    a[y, x, :3] = mc.shade(tuple(int(v) for v in a[y, x, :3]), k_)
    seats = []
    for k in range(tiers):
        for j in range(n):
            x, y = x0 + tw * k + 5, y0 + gap * j - 6 - rise * k
            seats.append(len(L['seats']))
            L['seats'].append(dict(x=x, y=y, ax=x0 - 16, ay=y0 + gap * j, pose='side', flip=False, hit=[x - 6, y - 30, 20, 32]))
    return seats

def draw_back(mc, L, H_):
    """Beyond the far fence: a hedge along it, trees over it."""
    put, at = H_['put'], H_['at']
    for k, (tx, ty, kind, var) in enumerate(((150, 12, 'pine', 2), (232, 8, 'pine', 3), (300, 10, 'pine', 1), (380, 12, 'pine', 2))):
        tr, sh = mc.tree(kind, var)
        put(at(tr, tx, ty))
    for k, x in enumerate(range(108, 420, 16)):
        put(at(camp.bush(9, seed=600 + k, evergreen=True), x + 8, FY0 - FENCE_H + 6))


def walk_blocks(mc, L):
    """Where feet may go: the pavement; the paths and grass outside the fence on both sides; inside it, only the runs
    round the court (to the benches, and behind each baseline to the players' spots), through the two gates. The court
    itself is the players' (they are steered on it by the page), and the road is the bus's. Everything else is blocked,
    exact to the cell (open_grid pads a block by 9 dots across, 1 above and 4 below, which these allow for)."""
    W, H, CELL = mc.W, mc.H, mc.CELL
    C = COURT
    regions = [(4, 286, 524, 302), (4, 96, 104, 290), (426, 96, 524, 290),
               (FX0 + 6, FY0 + 6, C['dl'] - 8, FY1 - 4), (C['dr'] + 8, FY0 + 6, FX1 - 6, FY1 - 4),
               (FX0 + 6, FY0 + 6, FX1 - 6, C['top'] - 12), (FX0 + 6, C['bot'] + 10, FX1 - 6, FY1 - 4)]
    for g0, g1 in GATES:
        regions.append((g0 + 2, FY1 - 6, g1 - 2, 292))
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


def seal_pockets(mc, L):
    """Every free cell must be reachable on foot from where riders get off the bus (the page walks people by a 4-way
    search over the grid, and puts them straight into a cell it cannot reach: a jump). So the grid is worked out here as
    the basement script will (open_grid), searched from the rider spot, and any free cell the search does not reach is
    blocked, exactly that cell. The count is printed: it must be zero once the props are where they should be, apart from
    those this seals."""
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
        mc.block(x + 4, y, x - 4, y - 4)          # (that cell alone: open_grid pads a block 9 across, 1 above, 4 below)
    print('tennis: %d free cells could not be walked to from the stop, and were blocked: %s' % (len(cut), [(c * CELL, r * CELL) for c, r in cut]))
