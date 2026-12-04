"""The batting cages: out on the bus. Four chain-link cages side by side run up the middle of the picture, each with a
pitching machine at its far end behind an L-screen, a HOME RUN target high on the net at the very back, turf worn to dirt
where the batters stand, a plate and chalked boxes at the near end, the padded backstop on the near net (the strike zone
painted on it long ago), balls gathered along the fences, and over the door of each a board with its speed: SLOW PITCH,
50 KNUCKLE, 70 MPH, 90 MPH. The netting overhead is a faint mesh laid over them, in front of whoever is inside.

Round them: the snack shack top left with the cooler; the bat and helmet rack and the token machine by the first cage; a
picnic table; the scoreboard top right with the bleachers below it; benches along the concourse facing the cages;
floodlight masts and lamps hung in the cages for batting at night. The bus stop is on the pavement along the bottom, the
road under it, as at the go-kart track.

The machines' arms, the balls, the bats, the bulbs on the speed boards, the scores and the token that drops are the
page's (client/src/basement/cages.tsx) and the server's (server/basement/cages.ts); the rules both need are in
client/src/basement/cages-logic.ts. SHELL = False: no basement, its own ground."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'Batting cages'
BLURB = 'Pick a speed and swing: home-run streaks'
ORDER = 1120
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
art = _load('cages_art')

# the bottom of the picture, as at the go-kart track: the pavement riders wait on, its kerb, the road the bus runs along
WALK = (290, 300)
KERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333                                   # the y of the bus's wheels (its top is 72 above)
STOP = (66, 295)                                 # the foot of the bus stop's pole
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (82, 297): the bus stands over x 54..204

# the cages: four side by side, each CW wide between its walls, from the back net (BACK) down to the near net (NEAR)
NCAGE = 4
CX0 = 104
CW = 80
BACK = 56                                        # the back net's foot
NEAR = 232                                       # the near net's foot
NET_H = 52                                       # how high the nets and the roof are
PLATE_Y = 200
BAT_DX, BAT_Y = -17, 202                         # where the batter stands: left of the plate (a right-hander), facing it
MACH_Y = 82                                      # the machine's foot
SCREEN_Y = 106                                   # the L-screen's foot
GATE = (4, 30)                                   # the door's opening in the near net, from the cage's left wall
SPEEDS = (('SLOW PITCH', '#ffd84a'), ('50 KNUCKLE', '#7affc8'), ('70 MPH', '#ffb02a'), ('90 MPH', '#ff6a4a'))
BOARD_LEGS = 26                                  # (up clear of the batter's head)


def x0_of(k):
    return CX0 + CW * k


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    camp.setup(mc)
    gk.setup(mc)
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
            mc.block(x - cv.w // 2 + 1, y - 3, x + cv.w // 2 - 1, y)

    # ══════════ the ground ══════════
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
    conc = [rgb(c) for c in ('#a9a59b', '#b8b4aa', '#c4c0b6', '#cfcbc1')]

    def concrete(x0_, y0_, x1_, y1_, seed, slab=24):
        """A poured pad: slabs with their joints, each a shade of its own, stains and the odd crack, a worn lip."""
        for y in range(y0_, y1_ + 1):
            for x in range(x0_, x1_ + 1):
                sx, sy = (x - x0_) // slab, (y - y0_) // slab
                col = conc[1 + hsh(sx, sy, seed) % 3]
                if (x - x0_) % slab == 0 or (y - y0_) % slab == 0:
                    col = rgb('#97938a')
                elif hsh(x, y, seed + 1) % 13 == 0:
                    col = shade(col, 0.06)
                elif hsh(x, y, seed + 2) % 31 == 0:
                    col = tint(col, 0.08)
                lump = noise(x, y, 14, seed + 3)
                if lump > 0.5:
                    col = shade(col, 0.05)
                elif lump < -0.55:
                    col = tint(col, 0.04)
                if (y - y0_) % slab and (x - x0_) % slab and (y + (x // 7)) % 3 == 0 and hsh(x, y, seed + 4) % 3 == 0:
                    col = shade(col, 0.035)                              # the broom's lines across it
                if y in (y0_,) or x in (x0_, x1_):
                    col = shade(col, 0.18)
                a[y, x, :3] = col
        for k in range(max(2, (x1_ - x0_) * (y1_ - y0_) // 4000)):      # cracks, wandering across a slab or two
            x, y = x0_ + 4 + hsh(k, 1, seed + 5) % max(1, x1_ - x0_ - 8), y0_ + 4 + hsh(k, 2, seed + 5) % max(1, y1_ - y0_ - 8)
            ang = (hsh(k, 3, seed + 5) % 628) / 100
            for i in range(8 + hsh(k, 4, seed + 5) % 14):
                ang += ((hsh(k, i, seed + 6) % 7) - 3) * 0.2
                x += math.cos(ang); y += math.sin(ang)
                if x0_ < x < x1_ and y0_ < y < y1_:
                    a[round(y), round(x), :3] = rgb('#86827a')
        for x in range(x0_ + slab, x1_, slab):                          # weeds come up through the joints
            for y in range(y0_ + 2, y1_ - 1):
                if hsh(x, y, seed + 7) % 23 == 0:
                    a[y, x, :3] = G[3]; a[y - 1, x, :3] = G[4]
                    if x + 1 <= x1_:
                        a[y - 1, x + 1, :3] = G[2]

    # the concourse along the front of the cages, the patio round the snack shack, a pad under the bleachers
    concrete(0, 233, W - 1, 289, 10)
    concrete(0, 88, 101, 235, 20)
    concrete(426, 128, W - 1, 235, 30)
    # a worn path of gravel from the patio round the back of the shack, tufts where it meets the grass
    for y in range(236, 290):                                          # dark gum, seed husks, a drain, drips of soda
        for x in range(W):
            if hsh(x, y, 40) % 97 == 0:
                a[y, x, :3] = rgb('#5a5650')
            elif hsh(x, y, 41) % 151 == 0:
                a[y, x, :3] = rgb('#3a2e26')
    for (sx_, sy_, rx_, ry_) in ((154, 262, 7, 2.5), (322, 284, 6, 2), (470, 268, 5, 2)):
        for y in range(int(sy_ - ry_), int(sy_ + ry_) + 1):
            for x in range(int(sx_ - rx_), int(sx_ + rx_) + 1):
                if ((x - sx_) / rx_) ** 2 + ((y - sy_) / ry_) ** 2 + noise(x, y, 3, 42) * 0.3 < 1:
                    a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.14)

    # ══════════ inside each cage: turf down the middle, dirt worn where the batter stands and under the machine ══════════
    turf = [rgb(c) for c in ('#2e7a3a', '#358a42', '#3c964a', '#48a656', '#5ab866')]
    dirt = [rgb(c) for c in ('#8a5a36', '#a06a40', '#b47a4a', '#c48c58', '#d4a06a')]
    for k in range(NCAGE):
        x0 = x0_of(k)
        cx = x0 + CW // 2
        for y in range(BACK, NEAR + 1):
            for x in range(x0 + 1, x0 + CW):
                h = hsh(x, y, 100 + k) % 100
                i = 2 if h < 60 else 1 if h < 76 else 3 if h < 92 else 0 if h < 96 else 4
                if (y - BACK) % 34 == 0:
                    i = max(0, i - 1)                                   # the seams between the rolls of turf
                if ((x - x0) // 10) % 2 and i == 2 and (x + y) % 3 == 0:
                    i = 3                                               # the nap, brushed in stripes
                col = turf[i]
                # dirt: the box round the plate, worn in deep where the batter's feet go; a patch under the machine
                db = max(abs(x - cx) / 34.0, abs(y - (PLATE_Y + 2)) / 22.0) + noise(x, y, 6, 110 + k) * 0.12
                dm = math.hypot((x - cx - 4) / 22.0, (y - MACH_Y - 6) / 16.0) + noise(x, y, 5, 120 + k) * 0.15
                dp = abs(x - cx - 2) / (4.5 + (y - MACH_Y) * 0.012) + noise(x, y, 4, 130 + k) * 0.3   # the lane the balls skid down
                if db < 1 or dm < 1:
                    j = 2 if hsh(x, y, 140 + k) % 5 else (1 if hsh(x, y, 141) % 2 else 3)
                    if db < 1 and abs(x - (cx + BAT_DX)) < 7 and abs(y - BAT_Y) < 5:
                        j = 1 if (x + y) % 3 else 0                     # the holes dug by the batters' back feet
                    col = dirt[j]
                    if (db > 0.9 and db < 1) or (dm > 0.9 and dm < 1):
                        col = mix(col, turf[1], 0.5)                    # the ragged edge of the turf
                elif dp < 1 and BACK + 50 < y < PLATE_Y - 18 and hsh(x, y, 150) % 3:
                    col = mix(col, rgb('#8a9a5a'), 0.45)                # worn pale where the balls skip
                a[y, x, :3] = col
        # the plate: a white pentagon, its point toward us, lit along its top, dusted with dirt
        for y in range(PLATE_Y - 3, PLATE_Y + 4):
            for x in range(cx - 4, cx + 5):
                dy = y - (PLATE_Y - 3)
                if dy > 3 and abs(x - cx) > 4 - (dy - 3) * 1.4:
                    continue
                col = rgb('#f6f4ec') if dy > 0 else rgb('#ffffff')
                if hsh(x, y, 160 + k) % 5 == 0:
                    col = rgb('#d8ccb4')
                a[y, x, :3] = col
        a[PLATE_Y + 4, cx - 1:cx + 2, :3] = rgb('#6a4a2e')
        # the batter's boxes in chalk, faded and scuffed where feet have been
        for bx0 in (cx - 26, cx + 8):
            for y in range(PLATE_Y - 10, PLATE_Y + 11):
                for x in range(bx0, bx0 + 19):
                    edge = x in (bx0, bx0 + 18) or y in (PLATE_Y - 10, PLATE_Y + 10)
                    if edge and hsh(x, y, 170 + k) % 5:
                        a[y, x, :3] = mix(rgb('#f2efe6'), tuple(int(v) for v in a[y, x, :3]), 0.25 + 0.3 * (hsh(x, y, 171) % 2))
        # the balls gathered along the fences: drifts of them in the corners and along the foot of the side nets
        drifts = [(x0 + 4, NEAR - 6, 6), (x0 + CW - 5, NEAR - 6, 6), (x0 + 4, BACK + 6, 9), (x0 + CW - 5, BACK + 6, 9), (cx - 22, BACK + 3, 5)]
        for d_, (bx, by, n) in enumerate(drifts):
            for j in range(n):
                px_ = bx + (hsh(j, d_, 180 + k) % 7) - 3
                py_ = by + (hsh(j, d_ + 9, 180 + k) % 7) - 3
                if not (x0 + 2 <= px_ <= x0 + CW - 3):
                    continue
                a[py_, px_, :3] = rgb('#f4f2ea'); a[py_, px_ + 1, :3] = rgb('#d8d4ca')
                a[py_ + 1, px_, :3] = rgb('#b8b4aa'); a[py_ + 1, px_ + 1, :3] = rgb('#3a6a3a')
                if j % 3 == 0:
                    a[py_, px_ + 1, :3] = rgb('#d8282e')
        for j in range(10):                                           # strays along the side nets, all the way up
            for side in (x0 + 3, x0 + CW - 4):
                py_ = BACK + 20 + hsh(j, side, 190) % (NEAR - BACK - 40)
                if hsh(j, side, 191) % 3 == 0:
                    a[py_, side, :3] = rgb('#f4f2ea'); a[py_ + 1, side, :3] = rgb('#a8a49a')

    # ══════════ behind the cages: a grass bank, a row of pines, a chain-link boundary fence ══════════
    for y in range(0, BACK):
        for x in range(CX0 - 4, x0_of(NCAGE) + 5):
            if noise(x, y, 18, 200) > 0.25 and hsh(x, y, 201) % 3:
                a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.12)
    for k, (tx, ty, var) in enumerate(((118, 40, 1), (170, 30, 2), (222, 42, 3), (282, 34, 1), (330, 44, 2), (384, 32, 3), (420, 44, 1),
                                         (452, 22, 2), (512, 16, 3), (488, 10, 1))):
        tr, sh = mc.tree('pine', var)
        shadow(tx + 6, ty + 1, sh * 0.6 if isinstance(sh, (int, float)) else 10, 3, 0.3, seed=210 + k)
        put(at(tr, tx, ty))

    # ══════════ the pavement along the bottom, its kerb, and the road the bus comes along (as at the go-kart track) ══════════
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
    for x in range(sx0, sx1 + 1):                                     # the stop's box painted in the road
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
    for kk, (pcx, pcy, prx, pry) in enumerate(((330, 322, 26, 7), (480, 318, 14, 6))):     # patches, sealed with tar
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
    # grass edging along the pavement's back where the concourse meets it: a kerb of brick
    for x in range(W):
        a[288, x, :3] = rgb('#8a4a36') if x % 6 else rgb('#5a3024')
        a[289, x, :3] = rgb('#6a3a2a')

    draw_cages(mc, L, put, at, shadow, stand)
    draw_round(mc, L, put, at, shadow, stand)
    walk_blocks(mc, L)
    T['busLane'] = BUS_LANE
    T['status'] = 'At the batting cages'
    T['bg'] = 'var(--cages-bg, #2a4a2c)'


def draw_cages(mc, L, put, at, shadow, stand):
    """The four cages: the back net and its HOME RUN sign, the machine and its screen, the posts, the side nets, the near
    net with its door, the backstop pad and the speed board, and the netting overhead."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    T = L['things']
    steel = Mat('#8a9098', hi='#d0d4da', lo='#4a4e58')
    mesh_c, mesh_d = rgb('#a8aeb6'), rgb('#7a8088')
    xa, xb = x0_of(0), x0_of(NCAGE)
    top = BACK - NET_H                                                 # the nets' tops, as seen (the roof's back edge)
    front = NEAR - NET_H                                               # the roof's front edge, as seen

    # ── the back nets: chain link over the pines behind, a rail top and foot, posts; the HOME RUN signs on them ──
    a = base.a
    for y in range(top, BACK + 1):
        for x in range(xa, xb + 1):
            on = ((x + y) % 5 == 0) or ((x - y) % 5 == 0)
            if on and hsh(x, y, 300) % 7:
                cur = tuple(int(v) for v in a[y, x, :3])
                a[y, x, :3] = mix(cur, mesh_c if (x + y) % 10 < 5 else mesh_d, 0.55)
    signs, boards = [], []

    def back(c):
        c.part(mc.rows(xa, top, xb, top + 1), steel, hi='t', lo='b')
        c.part(mc.rows(xa, BACK - 1, xb, BACK), steel, hi='t', lo='b')
        for k in range(NCAGE + 1):
            x = x0_of(k)
            c.part(mc.rows(x - 1, top, x + 1, BACK), steel, hi='l', lo='r')
        for k in range(NCAGE):
            cx = x0_of(k) + CW // 2
            s = art.home_run_sign()
            sx, sy = cx - s.w // 2, top + 6
            c.paste(s, sx, sy)
            signs.append([sx, sy, s.w, s.h])
            for hx in (sx + 4, sx + s.w - 5):                          # the cable ties it hangs by
                c.rect(hx, sy - 2, hx, sy - 1, rgb('#2a2a30'))
    put(back)

    # ── in each cage: the machine, its L-screen, buckets of balls, a rake ──
    cages = []
    for k in range(NCAGE):
        x0 = x0_of(k)
        cx = x0 + CW // 2
        m = art.machine()
        mx, my = cx + 4, MACH_Y
        shadow(mx + 3, my + 1, 15, 3, 0.35, seed=310 + k)
        put(at(m, mx, my), shadow=True)
        pivot = [mx - m.w // 2 + art.PIVOT[0], my - m.h + 1 + art.PIVOT[1]]
        scr = art.l_screen()
        shadow(cx + 3, SCREEN_Y + 1, 17, 2.5, 0.35, seed=320 + k)
        put(at(scr, cx + 2, SCREEN_Y))
        bk = art.ball_bucket(True)
        put(at(bk, cx - 22, MACH_Y + 2), shadow=True)
        if k % 2 == 0:
            put(at(art.ball_bucket(k == 0), cx + 26, MACH_Y + 8), shadow=True)
        else:
            put(at(art.rake(), x0 + CW - 6, MACH_Y + 20))
        mc.light(cx, 128, 34, 64, '#f4f6ff', 0.16)                     # the lamps hung in the roof: down the cage,
        mc.light(cx, PLATE_Y - 6, 26, 22, '#fff6e0', 0.2)             # and on the batter
        cages.append(dict(x0=x0, cx=cx, pivot=pivot, rel=[pivot[0], MACH_Y - 2, MACH_Y - pivot[1] + 9], plate=[cx, PLATE_Y],
                          bat=[cx + BAT_DX, BAT_Y], sign=signs[k], wallL=x0, wallR=x0 + CW))

    # ── the side nets, seen edge on: a post at each end and one between, the rail along their tops ──
    def sides(c):
        for k in range(NCAGE + 1):
            x = x0_of(k)
            for y in range(top, NEAR + 1):
                if (y % 3 == 0 or (y + x) % 7 == 0) and y > top + 1:
                    c.px(x, y, mesh_d)
            for gy in (BACK + 60, BACK + 120):                         # the posts in the middle, their feet on the turf
                c.part(mc.rows(x - 1, gy - NET_H, x + 1, gy), steel, hi='l', lo='r')
                c.rect(x - 2, gy, x + 2, gy, steel.lo)
    put(sides, edge=False)

    # ── the near nets, in front of the batters: chain link, the door, the backstop pad, posts, the speed board ──
    def near_mesh(c):
        for k in range(NCAGE):
            x0 = x0_of(k)
            for y in range(front + 2, NEAR - 1):
                for x in range(x0 + 2, x0 + CW - 1):
                    if x0 + GATE[0] - 1 <= x <= x0 + GATE[1] + 1:
                        continue
                    if ((x + y) % 8 == 0 or (x - y) % 8 == 0) and hsh(x, y, 330) % 5 < 2:      # (faint, so whoever bats is seen through it)
                        c.px(x, y, mesh_c if (x + y) % 10 < 5 else mesh_d)

    def near_solid(c):
        c.part(mc.rows(xa - 1, front, xb + 1, front + 2), steel, hi='t', lo='b')        # the top rail, all along
        for k in range(NCAGE):
            x0 = x0_of(k)
            cx = x0 + CW // 2
            c.part(mc.rows(x0 + GATE[1] + 1, NEAR - 2, x0 + CW, NEAR - 1), steel, hi='t', lo='b')   # the foot rail
            for x in (x0 + GATE[1] + 1,):                               # the door's post (the wall's own post is its other side)
                c.part(mc.rows(x - 1, front, x + 1, NEAR), steel, hi='l', lo='r')
                c.rect(x - 2, NEAR, x + 2, NEAR, steel.lo)
            for hy in (front + 10, NEAR - 12):                          # the door's hinges
                c.rect(x0 + GATE[1] + 2, hy, x0 + GATE[1] + 3, hy + 2, rgb('#2a2a30'))
            pad = art.backstop_pad()
            c.paste(pad, cx - pad.w // 2, NEAR - pad.h - 1)
            sb, bulbs = art.speed_board(*SPEEDS[k])
            legs = Cv(sb.w, sb.h + BOARD_LEGS)
            legs.paste(sb, 0, 0)
            for lx in (4, sb.w - 6):
                legs.part(mc.rows(lx, sb.h, lx + 1, sb.h + BOARD_LEGS - 1), Mat('#5a5e68', hi='#9aa0a8', lo='#3a3d46'), hi='l', lo='r')
            bx, by = cx - sb.w // 2, front - legs.h + 1
            c.paste(legs, bx, by)
            cages[k]['board'] = [bx, by, sb.w, 15]
            cages[k]['bulbs'] = [[bx + p[0], by + p[1]] for p in bulbs]
        for k in range(NCAGE + 1):                                      # the corner posts, on their plates
            x = x0_of(k)
            c.part(mc.rows(x - 1, front, x + 1, NEAR), steel, hi='l', lo='r')
            c.part(mc.rows(x - 3, NEAR - 1, x + 3, NEAR), Mat('#a8a59c', hi='#cfccc3', lo='#77746c'), hi='t', lo='b')
    # ── the netting overhead: a faint mesh across the tops of the cages, two lamps hung from it in each ──
    def roof(c):
        for y in range(top + 3, front - 1):
            for x in range(xa + 2, xb - 1):
                if ((x + 2 * y) % 18 == 0 or (x - 2 * y) % 18 == 0) and hsh(x, y, 340) % 3 == 0:      # (faint)
                    c.px(x, y, rgb('#a4aab2') if (x + 2 * y) % 18 == 0 else rgb('#8a9098'))

    def lamps(c):
        for k in range(NCAGE):
            cx = x0_of(k) + CW // 2
            for ly in (96, 128):
                c.rect(cx - 1, ly - 7, cx - 1, ly - 5, rgb('#3a3d46'))          # its wire up to the roof
                c.part([(ly - 4, cx - 4, cx + 3)] + mc.rows(cx - 6, ly - 3, cx + 5, ly), Mat('#3a3d46', hi='#6a6e78', lo='#1a1c22'), hi='t', lo='b')
                c.rect(cx - 5, ly + 1, cx + 4, ly + 1, rgb('#fff6d8'))
    t0, tl, t1, t2 = Cv(W, H), Cv(W, H), Cv(W, H), Cv(W, H)
    roof(t0)
    lamps(tl)
    near_mesh(t1)
    near_solid(t2)
    comb = t0.a.copy()
    for t_, edge in ((tl, True), (t1, False), (t2, True)):
        s_ = mc.outline(np.pad(t_.a, ((1, 1), (1, 1), (0, 0))))[1:-1, 1:-1] if edge else t_.a
        m_ = s_[..., 3] > 0
        comb[m_] = s_[m_]
    by_cage(mc, comb, NEAR)
    for y in range(NEAR + 1, NEAR + 4):                                # the near net's shadow on the concourse
        for x in range(xa, xb + 1):
            if (x + y) % 2 == 0 or y == NEAR + 1:
                base.px(x, y, shade(base.get(x, y), 0.22 - 0.05 * (y - NEAR)))

    T['lamps'] = [[x0_of(k) + CW // 2, ly + 1] for k in range(NCAGE) for ly in (96, 128)]
    T['cages'] = cages


def by_cage(mc, arr, z):
    """A scene-sized picture of something over all four cages, put in front of people as one piece a cage (the sheet the
    pieces are packed on is only 256 wide)."""
    for k in range(NCAGE):
        c0 = x0_of(k) - 3 if k else 0
        c1 = x0_of(k + 1) - 3 if k < NCAGE - 1 else mc.W
        part = arr[:, c0:c1]
        ys, xs = np.nonzero(part[..., 3] > 0)
        if not len(xs):
            continue
        x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
        mc.occluders.append((part[y0:y1 + 1, x0:x1 + 1].copy(), dict(x=c0 + x0, y=y0, w=x1 - x0 + 1, h=y1 - y0 + 1, z=z)))


def draw_round(mc, L, put, at, shadow, stand):
    """Round the cages: the snack shack and its cooler, the rack and the token machine, a picnic table, the scoreboard
    and the bleachers, the benches along the concourse, bins, the floodlight masts, the bus stop; the seats, the batters'
    spots and the places to stand."""
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    T = L['things']

    # ══════════ the batters' spots: one in each cage, left of the plate, facing it ══════════
    for k, cg in enumerate(T['cages']):
        sx, sy = cg['bat']
        cg['spot'] = len(L['seats'])
        L['seats'].append(dict(x=sx, y=sy, ax=sx, ay=sy, pose='stand', flip=False, face='right', only=True, hit=[sx - 9, sy - 40, 18, 42]))
        cg['hit'] = [cg['x0'] + 3, 4, CW - 6, NEAR - 4]
        cg['gate'] = [cg['x0'] + (GATE[0] + GATE[1]) // 2, NEAR + 8]

    # ══════════ the snack shack, top left, and the cooler by it ══════════
    sk, win, lamp = art.snack_stand()
    sx0, sfoot = 3, 90
    stop_ = sfoot - sk.h + 1
    shadow(sx0 + sk.w // 2 + 4, sfoot + 1, sk.w * 0.5, 2.5, 0.35, seed=400)
    put(lambda c: c.paste(sk, sx0, stop_))
    mc.block(sx0, 4, sx0 + sk.w - 1, sfoot)
    T['windows'] = [[sx0 + win[0], stop_ + win[1], win[2], win[3]]]
    mc.light(sx0 + win[0] + win[2] // 2, sfoot + 6, 34, 20, '#ffd890', 0.22)
    mc.light(sx0 + lamp[0], stop_ + lamp[1], 12, 10, '#ffe8b0', 0.2)
    T['lamps'].append([sx0 + lamp[0], stop_ + lamp[1]])
    cl = camp.cooler('#c8282c')
    stand(cl, 86, 108)
    L['spots'] = [['cooler', 86 - 14, 108 - 20, 28, 21]]
    bin1 = mc.bin_('#2f6a44', True)
    stand(bin1, 8, 112, k=0.3)

    # ══════════ the picnic table on the patio ══════════
    T['picnic'] = []
    px_, py_ = 46, 172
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

    # ══════════ the bat rack and the token machine, by the first cage's door ══════════
    rk = art.bat_rack()
    stand(rk, 30, 226)
    T['rack'] = [30 - rk.w // 2, 226 - rk.h + 1, rk.w, rk.h]
    tm, tray = art.token_machine()
    tx, ty = 84, 226
    stand(tm, tx, ty)
    T['token'] = dict(box=[tx - tm.w // 2, ty - tm.h + 1, tm.w, tm.h], tray=[tx - tm.w // 2 + tray[0], ty - tm.h + 1 + tray[1]], z=ty + 1, foot=[tx, ty + 10])
    mc.light(tx, ty - 32, 12, 10, '#fff2b0', 0.18)
    T['lamps'].append([tx, ty - 32])

    # ══════════ the scoreboard, top right ══════════
    sb, panel = art.scoreboard()
    bx_, bfoot = 477, 106
    b0x, b0y = bx_ - sb.w // 2, bfoot - sb.h + 1
    shadow(bx_ + 4, bfoot + 1, 34, 2.5, 0.35, seed=420)
    put(at(sb, bx_, bfoot), over=bfoot)
    mc.block(b0x + 12, bfoot - 3, b0x + sb.w - 13, bfoot)
    T['score'] = dict(panel=[b0x + panel[0], b0y + panel[1], panel[2], panel[3]], box=[b0x, b0y, sb.w, 68], z=bfoot + 1)
    for lx in (16, sb.w // 2 - 3, sb.w - 22):
        mc.light(b0x + lx + 3, b0y + 24, 24, 22, '#fff6e0', 0.14)
        T['lamps'].append([b0x + lx + 3, b0y + 6])

    # ══════════ the bleachers under it, facing up at the board (seats seen from behind, as at the go-kart track) ══════════
    T['bleachers'] = []
    gap, n = 26, 2
    for row, (gy, col) in enumerate(((150, '#1f4aa8'), (190, '#c8282c'), (230, '#1f4aa8'))):
        x0 = 447
        w = gap * n + 6
        cm = Mat(col, hi=tint(rgb(col), 0.35), lo=shade(rgb(col), 0.35))

        def pans(c, gy=gy, x0=x0, cm=cm):
            for kk in range(n):
                sx = x0 + 3 + gap * kk
                c.part([(gy - 9, sx + 3, sx + gap - 5)] + mc.rows(sx + 2, gy - 8, sx + gap - 4, gy - 3), Mat(cm.hi, hi=tint(cm.hi, 0.2), lo=cm.base), hi='t', lo='b')
        put(pans, shadow=True)

        def backs(c, gy=gy, x0=x0, cm=cm, row=row, w=w):
            stl = Mat('#9aa0a8', hi='#d6dae0', lo='#5a5e68')
            c.part(mc.rows(x0, gy + 8, x0 + w - 1, gy + 10), stl, hi='t', lo='b')
            for kk in range(n):
                sx = x0 + 3 + gap * kk
                spans = [(gy - 3, sx + 5, sx + gap - 7), (gy - 2, sx + 3, sx + gap - 5)] + mc.rows(sx + 2, gy - 1, sx + gap - 4, gy + 7)
                c.part(spans, cm, hi='tl', lo='rb')
                c.rect(sx + 5, gy + 1, sx + gap - 8, gy + 1, shade(cm.base, 0.15))
                c.rect(sx + 5, gy + 4, sx + gap - 8, gy + 4, shade(cm.base, 0.15))
                c.rect(sx + gap // 2 - 3, gy - 1, sx + gap // 2 - 1, gy - 1, tint(cm.hi, 0.3))
                art.tiny(c, sx + gap // 2 - 3, gy + 2, str(row * n + kk + 1), rgb('#f4f4ee'))
                c.rect(sx + 6, gy + 11, sx + 7, gy + 13, stl.lo)
            for lx in (x0 + 1, x0 + w - 3):
                c.part(mc.rows(lx, gy + 8, lx + 1, gy + 14), stl, hi='l', lo='r')
        put(backs, over=gy + 14)
        mc.block(x0, gy - 10, x0 + w - 1, gy + 14)
        for kk in range(n):
            sx = x0 + 3 + gap // 2 + gap * kk
            T['bleachers'].append(len(L['seats']))
            L['seats'].append(dict(x=sx, y=gy + 2, ax=sx, ay=gy - 20, pose='back', flip=False, hit=[sx - gap // 2, gy - 30, gap, 44]))
    fnt = art.drinking_fountain()
    stand(fnt, 434, 262)
    T['fountain'] = [434 - fnt.w // 2, 262 - fnt.h + 1, fnt.w, fnt.h]

    # ══════════ on the concourse: a ring painted at each door to wait in, dirt carried out on shoes, the rules, gum ══════════
    a = base.a
    for k in range(NCAGE):
        gx, gy = x0_of(k) + (GATE[0] + GATE[1]) // 2, NEAR + 15
        for y in range(gy - 6, gy + 7):
            for x in range(gx - 11, gx + 12):
                d = math.hypot((x - gx) / 10.5, (y - gy) / 5.5)
                if 0.8 < d <= 1.0 and hsh(x, y, 470 + k) % 6:
                    a[y, x, :3] = mix(rgb('#f2c230'), tuple(int(v) for v in a[y, x, :3]), 0.2 + 0.25 * (hsh(x, y, 471) % 2))
        for j in range(40):                                            # dirt trodden out through the door
            x = gx + (hsh(j, k, 472) % 21) - 10
            y = NEAR + 2 + (hsh(j, k, 473) % 14)
            if hsh(j, k, 474) % 3:
                a[y, x, :3] = mix(rgb('#a06a40'), tuple(int(v) for v in a[y, x, :3]), 0.4)
        for x in range(x0_of(k) + GATE[1] + 4, x0_of(k) + CW - 3):    # a yellow line along the net: stand back
            if x % 6 < 4:
                a[NEAR + 4, x, :3] = rgb('#d8b830')
    vm = art.vending()
    stand(vm, 92, 182)
    T['vending'] = [92 - vm.w // 2, 182 - vm.h + 1, vm.w, vm.h]
    mc.light(92, 164, 14, 14, '#cfe6ff', 0.14)
    T['lamps'].append([92, 160])
    kb = art.kit_bag()
    put(lambda c: c.paste(kb, 482, 247), shadow=True)
    mc.block(484, 250, 506, 255)
    bl = art.bat_lying()
    put(lambda c: c.paste(bl, 436, 216))
    put(at(art.ball_bucket(True), 470, 258), shadow=True)
    mc.block(465, 254, 475, 258)
    rb = art.rules_board()
    stand(rb, 94, 254, k=0.25)
    gb = art.gumball()
    stand(gb, 62, 108)
    bat_ = art.bat_sheet()

    # ══════════ the benches along the concourse, facing the cages ══════════
    T['benches'] = []
    for bx in (214, 312):
        first = len(L['seats'])
        mc.back_bench(bx, 268, 3, Mat('#2e6a44', hi='#4e9a64', lo='#1a4228'))
        T['benches'] += list(range(first, len(L['seats'])))
    for k, (bx_, by_) in enumerate(((302, 285), (404, 285))):
        stand(mc.bin_('#2f6a44' if k else '#5a5e68', k == 1), bx_, by_, k=0.3)
    sb_ = art.seed_bag()
    put(lambda c: c.paste(sb_, 262, 283))
    put(lambda c: c.paste(sb_, 351, 287))

    # ══════════ floodlight masts at the corners ══════════
    for k, (fx, fy) in enumerate(((10, 252), (520, 268))):
        fl, head = gk.floodlight()
        shadow(fx + 2, fy + 1, 7, 2, 0.35, seed=430 + k)
        put(at(fl, fx, fy), over=fy)
        mc.block(fx - 4, fy - 3, fx + 4, fy)
        hx, hy = fx - fl.w // 2 + head[0], fy - fl.h + 1 + head[1]
        T['lamps'].append([hx, hy])
        mc.light(hx, hy, 20, 14, '#f4f6ff', 0.3)
    for (cx, cy, rx, ry) in ((52, 200, 52, 60), (478, 200, 52, 60), (264, 262, 170, 26), (120, 292, 80, 18), (420, 292, 90, 18)):
        mc.light(cx, cy, rx, ry, '#eef2ff', 0.14)

    # ══════════ the bus stop and its bench, on the pavement ══════════
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=440)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 30, STOP[0] + 2, STOP[1])          # (the pole and just behind it: nobody is put standing in it)
    bus.route(L)
    bn = gk.bench(40)
    bnx, bny = 30, 297
    shadow(bnx + 2, bny + 1, 20, 2, 0.3, seed=441)
    put(at(bn, bnx, bny))
    mc.block(bnx - 19, bny - 8, bnx + 19, bny)
    T['bench'] = []
    for dx in (-9, 9):
        T['bench'].append(len(L['seats']))
        L['seats'].append(dict(x=bnx + dx, y=bny + 1, ax=bnx + dx, ay=bny + 3, pose='front', flip=False, hit=[bnx + dx - 9, bny - 26, 18, 28]))

    # ══════════ bushes at the edges ══════════
    for k, (x, y, r) in enumerate(((523, 286, 7), (230, 288, 6), (6, 286, 6), (424, 116, 7), (102, 104, 6))):
        put(at(camp.bush(r, seed=450 + k, evergreen=True), x, y), over=y)

    # ══════════ where people stand about ══════════
    L['stands'] += [dict(x=150, y=248, face='up'), dict(x=262, y=250, face='up'), dict(x=402, y=248, face='up'), dict(x=36, y=104, face='up'),
                    dict(x=60, y=118, face='up'), dict(x=470, y=246, face='left'), dict(x=440, y=120, face='up'), dict(x=180, y=296, face='up'),
                    dict(x=360, y=298, face='up'), dict(x=60, y=200, face='right')]

    # ══════════ the pictures the page needs ══════════
    EXTRA['arm'] = art.arm_sheet().a
    EXTRA['bat'] = art.bat_sheet().a
    EXTRA['ball'] = art.ball_sheet().a
    EXTRA['token'] = art.token_sheet().a
    T['sheets'] = dict(arm=[art.ARM_CELL, art.ARM_N], bat=[art.BAT_CELL, art.BAT_N], ball=[art.BALL_CELL, list(art.BALL_SIZES)],
                       token=[art.TOKEN_CELL, art.TOKEN_N])
    T['geom'] = dict(back=BACK, near=NEAR, netH=NET_H, plateY=PLATE_Y, cw=CW)


def walk_blocks(mc, L):
    """Where feet may go: the concourse, the pavement and the road along the bottom; the patio round the snack shack; the
    pad under the bleachers; and in each cage only its batter's box and the way in through its door (nobody walks up the
    pitch). Everything else is blocked, exact to the cell (scripts/make-basement.py open_grid pads a block by 9 dots
    across, 1 above and 4 below, which these allow for)."""
    W, H, CELL = mc.W, mc.H, mc.CELL
    regions = [(4, 238, 524, 333), (4, 94, 100, 238), (428, 110, 524, 238)]
    for k in range(NCAGE):
        x0 = x0_of(k)
        regions.append((x0 + 6, 186, x0 + CW - 6, 226))
        regions.append((x0 + GATE[0] + 2, 222, x0 + GATE[1] - 2, 240))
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
