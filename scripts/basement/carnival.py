"""The carnival midway: out on the bus (the first of two lots: the boardwalk arcade, scripts/basement/arcade.py, is on
from it along the plank path off the right edge). A travelling carnival on a trodden field, seen from above like every
scene: the Ferris wheel standing at the back in the middle (its frame and hub in the picture; the rim and the gondolas are
the page's, as they turn), the booths along the back (the prize stall hung with plush, balloon darts, the ring toss),
the high striker's tower beside the wheel, ZOLTAN the fortune teller in the top corner, a big top's peak and the trees
behind. The midway in front is sawdust over trampled grass: the ticket booth by the entrance arch, the popcorn and
candy-floss cart (the drinks, its cooler beside it), the board of champions, benches facing the wheel, hay bales to sit
on, crates, bins, a generator (no wires strung over the field: 2026-11-24). The bus stop is on the pavement along the
bottom, the road under it, as at the go-kart track; the painted BOARDWALK / ARCADE arch at the right edge leads on.

What moves and changes is the page's (client/src/basement/carnival.tsx) and the server's (server/basement/carnival.ts);
the rules both need are in client/src/basement/carnival-logic.ts. SHELL = False: no basement, its own ground. It is at
its best after dark: every bulb a light (things.bulbs), the wheel lit by the page. No seasons: a summer fair."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'The carnival'
BLURB = 'The midway: three games, tickets, a Ferris wheel'
ORDER = 1150
SHELL = False
VIGNETTE = 0.1
GROUND = (4, 4, 524, 302)                        # where feet may go: down to the gutter, not out into the road
EXTRA = {}


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


camp = _load('camp_art')
bus = _load('bus_art')
gk = _load('gokart_art')
art = _load('carnival_art')

# the bottom of the picture, as at the go-kart track: the pavement riders wait on, its kerb, the road the bus runs along
WALK = (290, 300)
KERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333
STOP = (62, 295)                                 # the foot of the bus stop's pole
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (78, 297): the bus stands over x 50..200

# the Ferris wheel: its hub, the rim's radius, the frame's legs and feet
HUB = (300, 74)
R = art.WHEEL_R
LEG, FOOT_Y = 58, 180
PLAT = (270, 330, 166, 186)                      # the loading platform (x0, x1, y0, y1); its step down at the front
QUEUE = (300, 192)                               # where riders wait for a car, at the foot of the step

# the booths along the back (x0, foot), and the spots their players stand at
PRIZE = (4, 102)
DARTS = (112, 104)
RINGS_ = (380, 106)
STRIKER = (212, 158)
FORTUNE = (494, 100)
NEXT_RECT = [466, 118, 62, 78]                   # the whole arch: a click on it goes on to the arcade
NEXT_FOOT = (450, 160)                           # the open planks in front of the arch (the arcade's things.back foot)


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    camp.setup(mc)
    gk.setup(mc)
    art.setup(mc)
    T = L['things']
    T['bulbs'] = []
    T['lamps'] = []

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

    draw_ground(mc, L)
    draw_road(mc, L, put, at, shadow, stand)
    draw_back(mc, L, put, at, shadow, stand)
    draw_wheel(mc, L, put, at, shadow, stand)
    draw_booths(mc, L, put, at, shadow, stand)
    draw_front(mc, L, put, at, shadow, stand)
    draw_bulbs(mc, L, put, at, shadow, stand)
    walk_blocks(mc, L)
    T['busLane'] = BUS_LANE
    T['status'] = 'At the carnival'
    T['bg'] = 'var(--carnival-bg, #2a3a2a)'
    # the pictures the page needs: the wheel's rim at each step of its turn, the gondolas, the striker's puck and mallet,
    # the balloons
    rim, S = art.rim_sheet(R)
    EXTRA['rim'] = rim.a
    EXTRA['gondola'] = art.gondola_sheet().a
    EXTRA['puck'] = art.puck_sheet().a
    EXTRA['mallet'] = art.mallet_sheet().a
    EXTRA['balloon'] = art.balloon_sheet().a
    T['sheets'] = dict(rim=[S, art.RIM_FRAMES, art.RIM_COLS], gondola=[art.GON_W, art.GON_H, len(art.GON_COLOURS)], puck=[art.PUCK_CELL, 2],
                       mallet=[art.MALLET_CELL, art.MALLET_N], balloon=[art.BAL_W, art.BAL_H, 8])
    T['next'] = dict(to='arcade', rect=NEXT_RECT, say='On to the boardwalk arcade')


# ══════════ the ground: trodden grass, the sawdust of the midway, the plank path on to the boardwalk ══════════

def draw_ground(mc, L):
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    G = mc.GREENS
    tile = mc.grass_tile()
    a = base.a
    a[..., 3] = 255
    dry = rgb('#86b04c')
    for y in range(H):
        for x in range(W):
            i = tile[y % 32][x % 32]
            n = noise(x, y, 40, 3)
            if n > 0.42 and i == 2 and (x * 3 + y) % 4 < 2:
                i = 1
            col = G[i]
            # trampled: paler and yellower where the crowds go, bare in places
            tr = noise(x, y, 22, 7) * 0.5 + 0.35
            if tr > 0.5 and hsh(x, y, 8) % 3:
                col = mix(col, dry, min(0.6, (tr - 0.5) * 1.4))
            a[y, x, :3] = col
    # the sawdust of the midway: in front of the booths along the back, and a broad sweep from the entrance arch up to the
    # wheel and across to the boardwalk path; ragged edges where it thins out into the grass
    dust = [rgb(c) for c in ('#b8945a', '#c8a468', '#d6b478', '#e2c48a', '#a8844e', '#ecd49c')]

    def depth(x, y):
        d = 0.0
        d = max(d, 1 - abs(y - 126) / 26 if 0 <= x < W else 0)                         # along the booths
        d = max(d, 1 - math.hypot((x - 268) / 250, (y - 222) / 64))                    # the middle of the midway
        d = max(d, 1 - math.hypot((x - 228) / 34, (y - 270) / 30))                     # in through the arch
        d = max(d, 1 - math.hypot((x - 180) / 46, (y - 170) / 26))                     # round the striker
        d = max(d, 1 - math.hypot((x - 450) / 60, (y - 176) / 24))                     # to the boardwalk path
        return d + noise(x, y, 12, 9) * 0.28 + noise(x, y, 4, 10) * 0.1
    for y in range(96, 290):
        for x in range(W):
            d = depth(x, y)
            if d < 0.18:
                continue
            h = hsh(x, y, 20) % 100
            col = dust[2 if h < 40 else 1 if h < 62 else 3 if h < 80 else 0 if h < 90 else 4 if h < 96 else 5]
            if d < 0.32:                                                       # thin: grass coming through
                if hsh(x, y, 21) % 3 == 0:
                    continue
                col = mix(col, tuple(int(v) for v in a[y, x, :3]), 0.35)
            lump = noise(x, y, 7, 22)
            if lump > 0.45:
                col = shade(col, 0.07)
            elif lump < -0.5:
                col = tint(col, 0.06)
            a[y, x, :3] = col
    # in the sawdust: trails of footprints, a barrow's track, damp darker patches where drinks were spilt
    for k in range(70):
        x, y = 10 + hsh(k, 1, 23) % (W - 20), 104 + hsh(k, 2, 23) % 180
        ang = (hsh(k, 3, 23) % 628) / 100
        for j in range(5):
            fx = round(x + math.cos(ang) * j * 5 + (1 if j % 2 else -1) * math.sin(ang) * 1.5)
            fy = round(y + math.sin(ang) * j * 3)
            if 0 <= fx < W - 1 and 96 <= fy < 288 and depth(fx, fy) > 0.35:
                for dx in (0, 1):
                    a[fy, fx + dx, :3] = shade(tuple(int(v) for v in a[fy, fx + dx, :3]), 0.13)
    for k in range(2):
        for t in range(260):
            x = 120 + t + k * 3
            y = round(250 - t * 0.35 + 5 * math.sin(t / 30.0)) + k * 2
            if depth(x, y) > 0.3 and hsh(x, y, 24) % 4:
                a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.1)
    for k, (cx, cy, rx, ry) in enumerate(((150, 262, 9, 3), (380, 140, 7, 2.5), (60, 128, 6, 2))):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + noise(x, y, 3, 28 + k) * 0.3 < 1:
                    a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.16)
    # the grass's own where the crowds have not been: clover, daisies, dandelions, longer tufts, bare scuffed patches
    for k in range(1400):
        x, y = 2 + hsh(k, 1, 25) % (W - 4), 2 + hsh(k, 2, 25) % 286
        if depth(x, y) > 0.1 if 96 <= y < 290 else False:
            continue
        kind = hsh(k, 3, 25) % 12
        if kind < 3:
            a[y, x, :3] = rgb('#d4ecc0'); a[y + 1, x + 1, :3] = rgb('#c4dcb0')
        elif kind < 5:
            a[y, x, :3] = rgb('#f6f2e6'); a[y, x + 1, :3] = rgb('#f2c230') if kind == 3 else rgb('#f6f2e6')
        elif kind < 6:
            a[y, x, :3] = rgb('#f2c230'); a[y - 1, x, :3] = rgb('#ffe070')
        elif kind < 10:
            a[y - 1, x - 1, :3] = G[4]; a[y - 1, x + 1, :3] = G[4]; a[y, x, :3] = G[4]; a[y + 1, x, :3] = G[0]
        else:
            for dy in range(-1, 2):
                for dx in range(-3, 4):
                    if (dx / 3.5) ** 2 + dy * dy < 1 and hsh(x + dx, y + dy, 26) % 3:
                        a[y + dy, x + dx, :3] = mix(tuple(int(v) for v in a[y + dy, x + dx, :3]), rgb('#9a7a4a'), 0.55)
    # a worn track where the trucks came in, two ruts across the grass from the right
    for k in range(2):
        for x in range(380, W):
            y = 268 + k * 7 + round(6 * math.sin((x - 380) / 40.0))
            if hsh(x, k, 27) % 5:
                a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), rgb('#7a5a34'), 0.45)
                a[y + 1, x, :3] = mix(tuple(int(v) for v in a[y + 1, x, :3]), rgb('#5a7a34'), 0.3)
    # what the crowds drop: popcorn, ticket stubs, a straw, flattened cups, the odd dropped candy-floss stick
    for k in range(260):
        x, y = 4 + hsh(k, 1, 30) % (W - 8), 100 + hsh(k, 2, 30) % 186
        if depth(x, y) < 0.3:
            continue
        kind = hsh(k, 3, 30) % 10
        if kind < 4:
            a[y, x, :3] = rgb('#fff6d8'); a[y, x + 1, :3] = rgb('#f0d890')            # popcorn
        elif kind < 6:
            a[y, x, :3] = rgb('#e8343a'); a[y, x + 1, :3] = rgb('#c8282c')            # a ticket stub
        elif kind < 7:
            a[y, x, :3] = rgb('#f4f4ee'); a[y + 1, x + 1, :3] = rgb('#d8d8d0')
        elif kind < 8:
            for j in range(3):
                a[y, x + j, :3] = rgb('#f4efe2') if j else rgb('#ff8ac8')             # a candy-floss stick
        else:
            a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.18)              # a footprint's heel
            a[y, x + 1, :3] = shade(tuple(int(v) for v in a[y, x + 1, :3]), 0.12)
    # the plank path on to the boardwalk: weathered grey boards running off the right edge, its edges lifted
    py0, py1 = 158, 190
    for y in range(py0, py1 + 1):
        x_start = 440 + int(6 * math.sin(y / 7.0)) if y > py0 + 2 else 448
        for x in range(x_start, W):
            bd = (x - 400) // 6                                                        # boards across the way, six dots wide
            col = rgb(('#a8a090', '#b8b0a0', '#9a9284', '#c0b8a8')[(bd * 7 + (y // 41)) % 4])
            if (x - 400) % 6 == 0:
                col = rgb('#5a564e')                                                   # the gaps between the boards
            elif (x - 400) % 6 == 1:
                col = tint(col, 0.12)
            elif hsh(x // 2, y, 40) % 7 == 0:
                col = shade(col, 0.08)                                                 # grain, along each board
            if (x - 400) % 6 == 3 and y in (py0 + 3, py1 - 3):
                col = rgb('#3a3a40')                                                   # nail heads, over the joists
            if x == x_start or y in (py0, py1):
                col = shade(col, 0.3)
            a[y, x, :3] = col
    for x in range(446, W):                                                            # its shadow along the near edge
        a[py1 + 1, x, :3] = mix(tuple(int(v) for v in a[py1 + 1, x, :3]), (20, 24, 20), 0.35)
        a[py1 + 2, x, :3] = mix(tuple(int(v) for v in a[py1 + 2, x, :3]), (20, 24, 20), 0.15)


# ══════════ the back: trees, a big top's peak, the edge of the field ══════════

def draw_back(mc, L, put, at, shadow, stand):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh = mc.W, mc.H, mc.hsh
    a = base.a
    # a darker band of long grass along the very back
    for y in range(0, 30):
        for x in range(W):
            if hsh(x, y, 50) % 4 and y < 24:
                a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.18 * (1 - y / 30))
    # the big top behind the ring toss: red and gold canvas, its peak and a pennant
    def big_top(c):
        cx, top = 440, -2
        for y in range(top + 6, 64):
            half = 10 + (y - top) * 1.35
            for x in range(int(cx - half), int(cx + half) + 1):
                u = (x - cx) / half
                seg = int((u + 1) * 7) % 2
                col = rgb('#c8282c') if seg else rgb('#f2c230')
                col = tint(col, 0.15) if u < -0.5 else shade(col, 0.25) if u > 0.5 else col
                c.px(x, y, col)
        for x in range(cx - 1, cx + 2):
            for y in range(top - 6, top + 7):
                c.px(x, y, rgb('#d6dae0') if x < cx + 1 else rgb('#7f848b'))
        for j in range(6):
            c.rect(cx + 2, top - 6 + j // 2, cx + 8 - j, top - 6 + j // 2, rgb('#2f7ae0'))
    put(big_top)
    # trees along the back edge and down the sides
    for k, (tx, ty, var, kind) in enumerate(((198, 34, 1, 'pine'), (376, 40, 2, 'pine'), (514, 46, 3, 'pine'), (6, 14, 2, 'pine'),
                                              (110, 22, 3, 'pine'), (232, 18, 1, 'pine'), (362, 18, 2, 'pine'), (522, 112, 1, 'pine'))):
        tr, sh = mc.tree(kind, var)
        put(at(tr, tx, ty))


# ══════════ the Ferris wheel's frame and hub, the loading platform, the operator's box ══════════

def draw_wheel(mc, L, put, at, shadow, stand):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh = mc.W, mc.H, mc.hsh
    T = L['things']
    fr, hub = art.wheel_frame(R, LEG, FOOT_Y - HUB[1])
    x0, y0 = HUB[0] - hub[0], HUB[1] - hub[1]
    for sgn in (-1, 1):
        shadow(HUB[0] + sgn * LEG + 3, FOOT_Y + 1, 12, 2.5, 0.35, seed=60 + sgn)
    put(lambda c: c.paste(fr, x0, y0))
    for sgn in (-1, 1):
        mc.block(HUB[0] + sgn * LEG - 9, FOOT_Y - 4, HUB[0] + sgn * LEG + 9, FOOT_Y + 1)
    # the loading platform: planks on a low steel deck, a rail either side, a step down at the front, its edge in yellow
    px0, px1, py0, py1 = PLAT

    def platform(c):
        for y in range(py0, py1 + 1):
            for x in range(px0, px1 + 1):
                col = rgb('#b89a6a') if (y - py0) % 4 else rgb('#7a5a3a')
                if (y - py0) % 4 == 1:
                    col = rgb('#d0b484')
                if x in (px0, px1):
                    col = rgb('#5a5e68')
                c.px(x, y, col)
        for y in (py1 - 1, py1):
            for x in range(px0, px1 + 1):
                c.px(x, y, rgb('#f2c230') if (x // 4) % 2 else rgb('#1c1c22'))          # the edge, hazard-striped
        for y in range(py1 + 1, py1 + 5):                                             # the step's face
            for x in range(px0 + 12, px1 - 11):
                c.px(x, y, rgb('#8a8e96') if y == py1 + 1 else rgb('#5a5e68') if y < py1 + 4 else rgb('#3a3e46'))
        for rx in (px0 + 1, px1 - 2):                                                 # the rails up the sides
            c.part(mc.rows(rx, py0 - 12, rx + 1, py1), Mat('#d6dae0', hi='#ffffff', lo='#7f848b'), hi='l', lo='r')
            c.rect(rx - 0, py0 - 12, rx + 1, py0 - 12, rgb('#ffffff'))
            for y in range(py0 - 6, py1, 6):
                c.rect(rx - 3 if rx < 300 else rx, y, rx + 1 if rx < 300 else rx + 3, y, rgb('#9aa0a8'))
    put(platform)
    # the operator's box at the platform's right: a little red hut with a window, the big lever, a RIDES sign
    def box(c):
        bx0, by0 = px1 + 34, py0 - 26
        c.part(mc.rows(bx0, by0, bx0 + 22, by0 + 3), Mat('#f2efe6', hi='#ffffff', lo='#b8b4a8'), hi='t', lo='b')
        c.part(mc.rows(bx0 + 1, by0 + 4, bx0 + 21, by0 + 32), Mat('#c8282c', hi='#ff5a4a', lo='#7a1414'), hi='l', lo='rb')
        c.rect(bx0 + 4, by0 + 8, bx0 + 17, by0 + 16, rgb('#3a4a5a')); c.rect(bx0 + 4, by0 + 8, bx0 + 17, by0 + 8, rgb('#a8c8d8'))
        c.rect(bx0 + 5, by0 + 13, bx0 + 9, by0 + 16, rgb('#e8b890'))
        art.tiny(c, bx0 + 4, by0 + 20, 'RIDE', '#ffe070')
        c.rect(bx0 + 3, by0 + 26, bx0 + 19, by0 + 26, rgb('#d8b040'))
        c.rect(bx0 - 3, by0 + 18, bx0 - 2, by0 + 30, rgb('#5a5e68'))              # the lever
        c.part(mc.ellipse(bx0 - 2.5, by0 + 17, 2, 2), Mat('#e8343a', hi='#ff8a8a', lo='#8a1a14'), hi='tl', lo='rb')
    shadow(px1 + 46, py0 + 7, 13, 2, 0.3, seed=63)
    put(box, over=py0 + 6)
    mc.block(px1 + 28, py0 - 2, px1 + 57, py0 + 6)
    # a sign by the step: RIDE THE WHEEL
    sg = Cv(36, 28)
    sg.part(mc.rows(16, 14, 18, 27), Mat('#8a6440', hi='#b08454', lo='#5f4026'), hi='l', lo='r')
    sg.part(mc.rows(0, 0, 35, 13), Mat('#1f4aa8', hi='#4a76d8', lo='#102a6a'), hi='tl', lo='rb')
    art.tiny(sg, 3, 2, 'RIDE THE', '#ffe070')
    art.tiny(sg, 8, 8, 'WHEEL', '#ffffff')
    stand(sg, px0 - 16, py1 + 6, k=0.25)
    T['wheel'] = dict(hub=list(HUB), r=R, feet=art.GON_FEET, cell=[art.GON_W, art.GON_H], pivot=list(art.GON_PIVOT), dx=[-6, 6],
                      queue=list(QUEUE), plat=[px0, py0, px1 - px0 + 1, py1 - py0 + 1], hit=[HUB[0] - R - 16, 2, 2 * R + 32, FOOT_Y - 2],
                      colours=art.GON_COLOURS)
    mc.light(HUB[0], HUB[1], 26, 26, '#fff0c0', 0.16)                                # the hub's own bulbs
    mc.light(HUB[0], py0 + 6, 40, 16, '#ffe8b0', 0.18)                              # the platform's lamps
    T['lamps'] += [[px0 + 2, py0 - 12], [px1 - 1, py0 - 12]]
    # the gondolas: two places in each, all boarded at the platform (the page moves whoever is in one round with it)
    from_ = len(L['seats'])
    T['gondolaSeats'] = from_
    for g in range(art.GONDOLAS_N):
        for s, dx in enumerate((-6, 6)):
            L['seats'].append(dict(x=HUB[0] + dx, y=HUB[1] + R + art.GON_FEET, ax=QUEUE[0] + dx * 2, ay=QUEUE[1], pose='front', flip=False, only=True,
                                   hit=[0, 0, 0, 0]))


# ══════════ the booths along the back: the prize stall, balloon darts, the high striker, the ring toss, ZOLTAN ══════════

def draw_booths(mc, L, put, at, shadow, stand):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H = mc.W, mc.H
    T = L['things']

    def booth_at(cv, x0, foot, seed):
        top = foot - cv.h + 1
        shadow(x0 + cv.w // 2 + 4, foot + 1, cv.w * 0.5, 2.5, 0.35, seed=seed)
        put(lambda c: c.paste(cv, x0, top), over=foot)
        mc.block(x0, 4, x0 + cv.w - 1, foot)
        T['bulbs'].extend([x0 + x, top + 21] for x in range(7, cv.w - 2, 6))      # the bulbs along its valance
        mc.light(x0 + cv.w // 2, foot - 30, cv.w * 0.62, 34, '#ffe4a8', 0.3)       # its own light, out over the counter
        return top

    # the prize stall
    ps, tags, pcy = art.prize_stall()
    top = booth_at(ps, PRIZE[0], PRIZE[1], 100)
    T['prizes'] = dict(box=[PRIZE[0], top, ps.w, ps.h], tags={k: [PRIZE[0] + v[0], top + v[1]] for k, v in tags.items()}, z=PRIZE[1] + 1,
                       spot=[PRIZE[0] + ps.w // 2, PRIZE[1] + 14])
    mc.light(PRIZE[0] + ps.w // 2, top + 40, 50, 30, '#ffe8b0', 0.2)
    # balloon darts
    db, board, dcy = art.darts_booth()
    top = booth_at(db, DARTS[0], DARTS[1], 101)
    T['darts'] = dict(box=[DARTS[0], top, db.w, db.h], board=[DARTS[0] + board[0], top + board[1], board[2], board[3]], z=DARTS[1] + 1)
    mc.light(DARTS[0] + db.w // 2, top + 40, 40, 30, '#ffe8b0', 0.2)
    # the ring toss
    rb, table, rcy, bottles = art.rings_booth()
    top = booth_at(rb, RINGS_[0], RINGS_[1], 102)
    T['rings'] = dict(box=[RINGS_[0], top, rb.w, rb.h], table=[RINGS_[0] + table[0], top + table[1], table[2], table[3]], z=RINGS_[1] + 1,
                      bottles=[[RINGS_[0] + bx, top + by] for bx, by in bottles])
    mc.light(RINGS_[0] + rb.w // 2, top + 40, 40, 30, '#ffe8b0', 0.2)
    for k, (x0, foot, w_) in enumerate(((PRIZE[0], PRIZE[1], ps.w), (DARTS[0], DARTS[1], db.w), (RINGS_[0], RINGS_[1], rb.w))):
        T['lamps'].append([x0 + w_ // 2, foot - 64])
    # the high striker
    st, rail, bell, pad = art.striker()
    sx0, stop_ = STRIKER[0] - st.w // 2, STRIKER[1] - st.h + 1
    shadow(STRIKER[0] + 4, STRIKER[1] + 1, 20, 2.5, 0.35, seed=103)
    put(lambda c: c.paste(st, sx0, stop_), over=STRIKER[1])
    mc.block(sx0 + 2, STRIKER[1] - 14, sx0 + st.w - 3, STRIKER[1])
    T['striker'] = dict(rail=[sx0 + rail[0], stop_ + rail[1], stop_ + rail[2]], bell=[sx0 + bell[0], stop_ + bell[1]], pad=[sx0 + pad[0], stop_ + pad[1]],
                        box=[sx0, stop_, st.w, st.h], z=STRIKER[1] + 1)
    mc.light(sx0 + bell[0], stop_ + bell[1], 16, 14, '#fff0c0', 0.2)
    T['lamps'].append([sx0 + bell[0], stop_ + bell[1] - 9])
    # ZOLTAN, the fortune teller, in the top right corner
    ft, glass, eyes = art.fortune()
    fx0, ftop = FORTUNE[0] - ft.w // 2, FORTUNE[1] - ft.h + 1
    shadow(FORTUNE[0] + 3, FORTUNE[1] + 1, 14, 2.2, 0.35, seed=104)
    put(lambda c: c.paste(ft, fx0, ftop), over=FORTUNE[1])
    mc.block(fx0, FORTUNE[1] - 6, fx0 + ft.w - 1, FORTUNE[1])
    T['fortune'] = dict(box=[fx0, ftop, ft.w, ft.h], glass=[fx0 + glass[0], ftop + glass[1], glass[2], glass[3]], eyes=[fx0 + eyes[0], ftop + eyes[1]],
                        spot=[FORTUNE[0], FORTUNE[1] + 14], z=FORTUNE[1] + 1)
    mc.light(FORTUNE[0], ftop + 20, 18, 16, '#c890ff', 0.2)
    # the players' spots: one at each game (only: nobody is put there to stand about)
    for name, (x, y, face) in (('striker', (STRIKER[0] - 30, STRIKER[1] + 4, 'right')), ('darts', (DARTS[0] + 40, DARTS[1] + 16, 'up')),
                               ('rings', (RINGS_[0] + 40, RINGS_[1] + 16, 'up'))):
        T[name]['spot'] = len(L['seats'])
        L['seats'].append(dict(x=x, y=y, ax=x, ay=y, pose='stand', flip=False, face=face, only=True, hit=[0, 0, 0, 0]))
    # crates stacked beside the booths, a barrel, a box of prizes waiting
    for k, (x, y, w_, h_, col, lab) in enumerate(((368, 114, 14, 12, '#b88a52', 'XX'),
                                                  (468, 130, 14, 12, '#a87a46', None))):
        cr = art.crate(w_, h_, col, lab)
        stand(cr, x, y, k=0.28)


# ══════════ the midway's front: the entrance arch, the ticket booth, the cart, the board, benches, bales, bins ══════════

def draw_front(mc, L, put, at, shadow, stand):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H = mc.W, mc.H
    T = L['things']
    # the entrance arch at the field's edge, over the way in from the pavement
    ar, abulbs = art.entrance_arch()
    ax_, afoot = 240, 288
    a0x, a0y = ax_ - ar.w // 2, afoot - ar.h + 1
    for sgn in (-1, 1):
        shadow(ax_ + sgn * (ar.w // 2 - 5) + 2, afoot + 1, 5, 1.5, 0.35, seed=110 + sgn)
    put(lambda c: c.paste(ar, a0x, a0y), over=afoot)
    for px_ in (a0x + 2, a0x + ar.w - 7):
        mc.block(px_ - 1, afoot - 3, px_ + 5, afoot)
    T['bulbs'] += [[a0x + x, a0y + y] for x, y in abulbs]
    mc.light(ax_, a0y + 18, 44, 22, '#ffe0a0', 0.24)
    # the ticket booth, inside the arch on the right
    tb, win, head = art.ticket_booth()
    tx, tfoot = 318, 276
    t0x, t0y = tx - tb.w // 2, tfoot - tb.h + 1
    shadow(tx + 4, tfoot + 1, 22, 2.5, 0.35, seed=112)
    put(lambda c: c.paste(tb, t0x, t0y), over=tfoot)
    mc.block(t0x, tfoot - 30, t0x + tb.w - 1, tfoot)
    T['ticket'] = dict(box=[t0x, t0y, tb.w, tb.h], win=[t0x + win[0], t0y + win[1], win[2], win[3]], head=[t0x + head[0], t0y + head[1]],
                       foot=[tx, tfoot + 12], z=tfoot + 1)
    T['windows'] = [[t0x + win[0], t0y + win[1], win[2], win[3]]]
    mc.light(tx, tfoot - 20, 30, 24, '#ffe0a0', 0.22)
    # the popcorn and candy-floss cart (the drinks: a cooler of sodas slung under it)
    ct, lamp = art.popcorn_cart()
    cx_, cfoot = 120, 236
    c0x, c0y = cx_ - ct.w // 2, cfoot - ct.h + 1
    shadow(cx_ + 3, cfoot + 1, 24, 2.5, 0.35, seed=114)
    put(lambda c: c.paste(ct, c0x, c0y), over=cfoot)
    mc.block(c0x + 1, cfoot - 8, c0x + ct.w - 2, cfoot)
    cl = camp.cooler('#2f7ae0', 18)
    stand(cl, c0x - 11, cfoot + 4)                                     # (on the grass beside the cart, clear of the bench)
    L['spots'] = [['cooler', c0x - 21, c0y + 10, ct.w + 21, ct.h - 4]]
    T['cart'] = dict(box=[c0x, c0y, ct.w, ct.h], z=cfoot + 1)
    mc.light(cx_, cfoot - 26, 30, 22, '#fff0c0', 0.22)
    T['lamps'].append([c0x + lamp[0], c0y + lamp[1]])
    # the board of champions
    bd, panel = art.champs_board()
    bx_, bfoot = 432, 226
    b0x, b0y = bx_ - bd.w // 2, bfoot - bd.h + 1
    shadow(bx_ + 4, bfoot + 1, 28, 2.5, 0.35, seed=116)
    put(lambda c: c.paste(bd, b0x, b0y), over=bfoot)
    mc.block(b0x + 6, bfoot - 3, b0x + bd.w - 7, bfoot)
    T['board'] = dict(panel=[b0x + panel[0], b0y + panel[1], panel[2], panel[3]], box=[b0x, b0y, bd.w, 44], z=bfoot + 1)
    mc.light(bx_, b0y + 22, 36, 24, '#fff6e0', 0.16)
    # the generator, with a little fence of cones round it
    gn = art.generator()
    stand(gn, 492, 258, k=0.35)
    for x, y in ((468, 264), (514, 266)):
        stand(gk.cone(), x, y, k=0.25)
    # benches facing the wheel (sat on, the wheel is in front of you)
    T['benches'] = []
    for bx in (128, 352):
        first = len(L['seats'])
        slat_bench(mc, L, put, bx, 248, 2)
        T['benches'] += list(range(first, len(L['seats'])))
    # hay bales to sit on, round the cart and by the striker
    T['bales'] = []
    for k, (x, y) in enumerate(((36, 214), (64, 222), (174, 208))):
        bl = art.bale(24)
        shadow(x + 2, y + 1, 13, 2, 0.32, seed=120 + k)
        top = y - bl.h + 1
        put(lambda c, bl=bl, x=x, top=top: c.paste(bl, x - 12, top), over=y)
        mc.block(x - 11, y - 9, x + 11, y)
        T['bales'].append(len(L['seats']))
        L['seats'].append(dict(x=x, y=y - 7, ax=x, ay=y + 6, pose='front', flip=False, hit=[x - 12, y - 32, 24, 34]))
    # bins and crates about the midway
    for k, (x, y, col) in enumerate(((330, 286, '#2f6a44'), (482, 286, '#c8282c'), (204, 150, '#2f6a44'))):
        stand(mc.bin_(col, k != 1), x, y, k=0.3)
    for k, (x, y, w_, h_) in enumerate(((512, 228, 16, 12), (510, 218, 12, 10))):
        stand(art.crate(w_, h_, '#b88a52'), x, y, k=0.28)
    # a balloon seller's bunch tied to a stake, barrels of flowers either side of the way in, a sign to the boardwalk,
    # the big top's spare stakes and rope
    stand(art.balloon_bunch(), 24, 252, k=0.25)
    stand(art.barrel_planter('#f2c230'), 290, 287, k=0.3)
    stand(art.a_sign(['THIS WAY', 'TO THE', 'ARCADE']), 488, 226, k=0.25)
    put(lambda c: c.paste(art.stake_pile(), 344, 128), shadow=True)
    # a picnic table on the grass by the generator, for eating your candy floss at
    T['picnic'] = []
    px_, py_ = 438, 276
    far, nearb = gk.picnic_table()
    x0 = px_ - gk.PICNIC_W // 2
    y0 = py_ - 33
    bench_part, top_part = Cv(W, H), Cv(W, H)
    for yy in range(far.h):
        for xx in range(far.w):
            col = far.get(xx, yy)
            if col:
                (bench_part if yy < 9 else top_part).px(x0 + xx, y0 + yy, col)
    put(lambda c: c.paste(bench_part, 0, 0))
    shadow(px_ + 3, py_ + 1, 28, 3, 0.3, seed=125)
    put(lambda c: c.paste(top_part, 0, 0), over=py_ - 8)
    put(lambda c: c.paste(nearb, x0, y0), over=py_ + 1)
    mc.block(x0 + 2, y0 + 10, x0 + gk.PICNIC_W - 3, py_ - 2)
    for dx in (-12, 12):
        T['picnic'].append(len(L['seats']))
        L['seats'].append(dict(x=px_ + dx, y=py_ - 12, ax=px_ + dx, ay=y0 - 6, pose='front', flip=False, hit=[px_ + dx - 10, y0 - 30, 20, 30]))
    for dx in (-12, 12):
        T['picnic'].append(len(L['seats']))
        L['seats'].append(dict(x=px_ + dx, y=py_ - 3, ax=px_ + dx, ay=py_ + 10, pose='back', flip=False, hit=[px_ + dx - 10, py_ - 30, 20, 34]))
    # the boardwalk arch at the right edge, over the plank path
    ba, bbulbs = art.boardwalk_arch()
    bwx, bwfoot = 497, 198
    w0x, w0y = bwx - ba.w // 2, bwfoot - ba.h + 1
    for sgn in (-1, 1):
        shadow(bwx + sgn * (ba.w // 2 - 4) + 2, bwfoot + 1, 5, 1.5, 0.35, seed=130 + sgn)
    put(lambda c: c.paste(ba, w0x, w0y), over=bwfoot)
    for px_ in (w0x + 1, w0x + ba.w - 7):
        mc.block(px_ - 1, bwfoot - 3, px_ + 6, bwfoot)
    T['bulbs'] += [[w0x + x, w0y + y] for x, y in bbulbs]
    T['lamps'] += [[w0x + 4, w0y + 18], [w0x + ba.w - 4, w0y + 18]]
    T['windows'].append([w0x + 1, w0y + 6, ba.w - 2, 12])                         # BOARDWALK, lit from below
    T['windows'].append([w0x + 9, w0y + 23, ba.w - 18, 11])                        # ARCADE
    mc.light(bwx, w0y + 30, 40, 34, '#fff0c8', 0.3)
    mc.light(bwx, w0y + 14, 34, 18, '#e0f0ff', 0.2)
    # the bus stop and its bench, on the pavement
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=140)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 30, STOP[0] + 2, STOP[1])
    bus.route(L)
    bn = gk.bench(26)
    bnx, bny = 18, 297
    shadow(bnx + 2, bny + 1, 13, 2, 0.3, seed=141)
    put(at(bn, bnx, bny))
    mc.block(bnx - 12, bny - 8, bnx + 12, bny)
    T['bench'] = [len(L['seats'])]
    L['seats'].append(dict(x=bnx, y=bny + 1, ax=bnx, ay=bny + 3, pose='front', flip=False, hit=[bnx - 12, bny - 26, 24, 28]))
    # where people stand about
    L['stands'] += [dict(x=150, y=196, face='up'), dict(x=246, y=196, face='up'), dict(x=354, y=196, face='up'), dict(x=420, y=170, face='right'),
                    dict(x=60, y=140, face='up'), dict(x=330, y=254, face='left'), dict(x=402, y=256, face='up'), dict(x=250, y=252, face='up'),
                    dict(x=96, y=270, face='up'), dict(x=462, y=206, face='left'), dict(x=180, y=262, face='up')]


# ══════════ the pools of light over the midway after dark ══════════

def draw_bulbs(mc, L, put, at, shadow, stand):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H = mc.W, mc.H
    T = L['things']
    # the pools of light the bulbs throw on the sawdust after dark (the night shows these as holes in the dark)
    for (cx, cy, rx, ry) in ((60, 160, 60, 40), (160, 210, 60, 40), (300, 210, 90, 30), (440, 180, 60, 34), (240, 262, 60, 30), (110, 260, 60, 24),
                            (420, 270, 70, 22), (60, 290, 60, 14)):
        mc.light(cx, cy, rx, ry, '#ffe8c0', 0.12)


# ══════════ the pavement along the bottom, its kerb, and the road the bus comes along (as at the go-kart track) ══════════

def draw_road(mc, L, put, at, shadow, stand):
    rgb, mix, shade, tint, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = base.a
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
    for x in range(sx0, sx1 + 1):
        for y in (ROAD[0] + 3, ROAD[0] + 4):
            if hsh(x, y, 87) % 6:
                a[y, x, :3] = yel if y == ROAD[0] + 3 else shade(yel, 0.2)
    for x in (max(0, sx0), sx1):
        for y in range(ROAD[0] + 3, ROAD[0] + 14):
            if hsh(x, y, 88) % 5:
                a[y, x, :3] = yel
    t = Cv(W, H)
    mc.sign(t, (sx0 + sx1) // 2 - 16, ROAD[0] + 8, 'BUS STOP', 1, yel)
    for y, x in zip(*np.nonzero(t.a[..., 3] > 0)):
        if hsh(x, y, 89) % 7:
            a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), yel, 0.85)
    for kk, (pcx, pcy, prx, pry) in enumerate(((360, 322, 26, 7), (470, 318, 14, 6))):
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
    for kk, (ox_, oy_, orx, ory) in enumerate(((250, 326, 10, 3), (430, 328, 8, 2.5))):
        for y in range(int(oy_ - ory) - 1, min(H, int(oy_ + ory) + 2)):
            for x in range(int(ox_ - orx) - 1, int(ox_ + orx) + 2):
                dd = ((x - ox_) / orx) ** 2 + ((y - oy_) / ory) ** 2 + noise(x, y, 3, 94 + kk) * 0.4
                if dd < 1:
                    a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (22, 20, 26), 0.45 * (1 - dd) + 0.1)
    for gx_ in (310, 484):
        for y in range(ROAD[0], ROAD[0] + 5):
            for x in range(gx_, gx_ + 14):
                edge = x in (gx_, gx_ + 13) or y in (ROAD[0], ROAD[0] + 4)
                a[y, x, :3] = rgb('#2a2b30') if edge else rgb('#56585e') if (x - gx_) % 2 else rgb('#16171b')
    for y in range(WALK[1] - 4, WALK[1] + 1):
        for x in range(fx - 12, fx + 13):
            a[y, x, :3] = rgb('#c8a870') if (x + y) % 2 else rgb('#b0925c')
            if x in (fx - 12, fx + 12):
                a[y, x, :3] = rgb('#8f8b82')
    # the field's edge along the pavement: a low rope on stakes, gap at the arch
    for x in range(W):
        a[288, x, :3] = shade(tuple(int(v) for v in a[288, x, :3]), 0.2)
        a[289, x, :3] = shade(tuple(int(v) for v in a[289, x, :3]), 0.1)


def slat_bench(mc, L, put, x0, y, n, gap=24):
    """A park bench seen from behind and a little above, its sitters facing up the midway with their backs to us: the
    seat's slats (the ground shows between them), the back's three rails in front of whoever sits, cast-iron ends with
    a scrolled arm and feet, a shadow under it. The same seats as mc.back_bench."""
    rgb, Mat, shade, tint = mc.rgb, mc.Mat, mc.shade, mc.tint
    w = gap * n + 6
    wood = Mat('#b07a44', hi='#d8a468', lo='#6e4624')
    iron = Mat('#2e3a32', hi='#56685a', lo='#141a16')

    def seat(c):
        for sy in (y - 10, y - 7, y - 4):                                    # three slats, a gap between each
            c.part(mc.rows(x0 + 3, sy, x0 + w - 4, sy + 1), wood, hi='t', lo='b')
            for x in range(x0 + 5, x0 + w - 5):
                if mc.hsh(x, sy, 990) % 9 == 0:
                    c.px(x, sy + 1, shade(wood.base, 0.15))                 # grain
            c.px(x0 + 6, sy, rgb('#3a3a40')); c.px(x0 + w - 7, sy, rgb('#3a3a40'))      # bolt heads
        for ex in (x0, x0 + w - 3):                                          # the ends' seat rails, under the slats
            c.part(mc.rows(ex, y - 11, ex + 2, y - 2), iron, hi='l', lo='r')
    put(seat, shadow=True)

    def back(c):
        for ry in (y - 1, y + 3, y + 7):                                     # the back's rails, gaps between
            c.part(mc.rows(x0 + 2, ry, x0 + w - 3, ry + 2), wood, hi='t', lo='b')
            c.rect(x0 + 4, ry, x0 + 9, ry, tint(wood.hi, 0.2))
        for ex in (x0, x0 + w - 3):                                          # cast-iron ends: arm, upright, foot
            c.part(mc.rows(ex, y - 13, ex + 2, y + 13), iron, hi='l', lo='r')
            c.part(mc.rows(ex - 1, y - 14, ex + 3, y - 12), iron, hi='t', lo='b')
            c.part(mc.rows(ex - 1, y + 12, ex + 3, y + 14), iron, hi='t', lo='b')
            c.px(ex + 1, y + 5, iron.hi); c.px(ex + 1, y + 6, iron.lo)
        mid = x0 + w // 2                                                    # a middle leg
        c.part(mc.rows(mid - 1, y + 10, mid, y + 14), iron, hi='l', lo='r')
    put(back, over=y + 14)
    mc.drop(x0 + 1, x0 + w - 2, y + 15, 0.32, 2)
    mc.block(x0, y - 10, x0 + w - 1, y + 14)
    for k in range(n):
        sx = x0 + 3 + gap // 2 + gap * k
        L['seats'].append(dict(x=sx, y=y + 2, ax=sx, ay=y - 20, pose='back', flip=False, hit=[sx - gap // 2, y - 30, gap, 44]))


def walk_blocks(mc, L):
    """Where feet may go besides what stands about: nobody walks behind the Ferris wheel (under its rim, among its
    gondolas) or on its platform past the step, or among the booths' backs; the path on to the boardwalk is open.
    Exact to the cell (scripts/make-basement.py open_grid pads a block by 9 dots across, 1 above and 4 below)."""
    mc.block(HUB[0] - R - 12, 0, HUB[0] + R + 12, PLAT[3] - 4)
    mc.block(0, 0, mc.W, 4)
    # the back of the field is not midway: the gap between the darts booth and the striker's tower (pines behind), and
    # the strip behind ZOLTAN up to the big top and the trees
    mc.block(196, 0, 218, 106)
    mc.block(472, 0, 524, 97)
    # the BOARDWALK / ARCADE arch, its fence and what is behind its signs (a click on it means "on to the arcade"), and
    # the pine's trunk at the right edge
    mc.block(466, 120, 527, 194)
    mc.block(508, 96, 527, 116)
