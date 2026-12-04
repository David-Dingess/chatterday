"""The downtown rooftop: out on the bus. The flat roof of a tall building, seen from above and in front like every scene.
Across the top, beyond the brick parapet, the skyline (drawn by day and by night in scripts/basement/_rooftop_art.py; the
page puts the sky behind it by the hour, winks its windows and sends a blimp or a plane across). The roof: tar and gravel,
a cedar water tower on its stand, two condensers with their fans (the page turns them), a skylight lit from the stairwell,
the stair head with its steel door and a pigeon loft on top. Made into a terrace on a timber deck: a pergola strung with
bulbs over a sofa, two armchairs and a bench round a fire table, a bar with stools and a drinks fridge, planters with palms
and grasses, a rug, lanterns. Along the parapet: the coin telescope, the crate of fireworks with its launch tube, the
a pot of flowers and the chalkboard of what is on tonight.

The roof is level with the Skyway, the elevated avenue that runs past its front: the bus stops there, at the pole by the
stair head's door. SHELL = False: no basement, its own ground. No seasons: it is a city roof (the night is most of it)."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'Downtown rooftop'
BLURB = 'The skyline, string lights, fireworks to set off'
ORDER = 1190
SHELL = False
VIGNETTE = 0.1
GROUND = (6, 124, 521, 300)                      # where feet may go: the roof and the Skyway's pavement, not its road
EXTRA = {}


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


bus = _load('bus_art')
art = _load('rooftop_art')

SKY = art.SKY                                    # the sky band, rows 0..97
COPE = (98, 101)                                 # the parapet's coping
PARA = (102, 117)                                # its brick face
WALK = (290, 300)                                # the Skyway's pavement
KERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333
STOP = (92, 296)                                 # the foot of the bus stop's pole, by the stair head's door
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (108, 298); the bus stands over x 64..214
RAIL = (160, 276, 289)                           # the railing along the roof's front edge: from x, its top, its foot
DECK = (158, 140, 521, 275)                      # the timber deck: x0, y0, x1, y1
POSTS = ((168, 146), (352, 146), (168, 272), (352, 272))   # the pergola's posts (feet)
POST_H = 56
FIRE = (260, 200)                                # the fire table's middle and its top
SOFA = (216, 150)
BAR = (404, 198, 516, 230)                       # the counter: x0, top, x1, foot
STOOLS = (418, 442, 466, 490)
STOOL_FOOT = 244


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    art.setup(mc)
    T = L['things']
    T['glows'] = []
    T['windows'] = []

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

    def at_tl(cv, x, y):
        return lambda c: c.paste(cv, x, y)

    def shadow(cx, cy, rx, ry, k=0.32, seed=1):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + noise(x, y, 9, seed) * 0.25
                if d <= 1 and (d < 0.74 or (x + y) % 2 == 0) and 0 <= x < W and 0 <= y < H and base.get(x, y):
                    base.px(x, y, mix(base.get(x, y), (16, 14, 22), k))

    def stand(cv, x, y, over=None, sh=True, block=True, k=0.3):
        """Something standing on the roof with the middle of its foot at (x, y): a shadow, and in the way."""
        if sh:
            shadow(x + 2, y + 1, cv.w * 0.45, 2.2, k, seed=x + y)
        put(at(cv, x, y), over=y if over is None else over)
        if block:
            mc.block(x - cv.w // 2 + 1, y - 3, x + cv.w // 2 - 1, y)

    ctx = dict(put=put, at=at, at_tl=at_tl, shadow=shadow, stand=stand)
    draw_skyline(mc, L, ctx)
    draw_roof(mc, L, ctx)
    draw_road(mc, L, ctx)
    draw_parapet(mc, L, ctx)
    draw_plant(mc, L, ctx)
    draw_terrace(mc, L, ctx)
    draw_bar(mc, L, ctx)
    draw_stairhead(mc, L, ctx)
    draw_edge(mc, L, ctx)
    T['busLane'] = BUS_LANE
    T['status'] = 'On a rooftop downtown'
    T['bg'] = 'var(--rooftop-bg, #2a2a34)'
    L['stands'] += [dict(x=250, y=132, face='up'), dict(x=286, y=132, face='up'), dict(x=100, y=150, face='up'), dict(x=140, y=172, face='left'),
                    dict(x=372, y=134, face='up'), dict(x=398, y=176, face='down'), dict(x=180, y=286, face='up'), dict(x=150, y=250, face='right'),
                    dict(x=370, y=250, face='left'), dict(x=440, y=258, face='up'), dict(x=320, y=284, face='up'), dict(x=150, y=290, face='up')]


# ══════════ the skyline ══════════

def draw_skyline(mc, L, ctx):
    S = art.skyline(mc.W)
    base = mc.base
    for y in range(SKY):
        for x in range(mc.W):
            t = y / SKY
            sky = art.mix((112, 172, 234), (204, 226, 244), t)
            c = S.d.get(x, y)
            base.px(x, y, c if c else sky)
    EXTRA['skyday'] = S.d.a
    EXTRA['skynight'] = S.n.a
    T = L['things']
    T['sky'] = [0, 0, mc.W, SKY]
    T['wink'] = S.wink
    T['beacons'] = S.beacons
    T['neon'] = S.neon
    T['bridge'] = S.lamps
    T['clock'] = S.clock
    EXTRA['pigeon'] = art.pigeon_sheet().a
    EXTRA['fan'] = art.fan_blades(12).a
    EXTRA['blimp'] = art.blimp().a


# ══════════ the roof: tar and gravel, the deck, pavers, drains ══════════

def on_deck(x, y):
    return DECK[0] <= x <= DECK[2] and DECK[1] <= y <= DECK[3]


def draw_roof(mc, L, ctx):
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = base.a
    a[..., 3] = 255
    gravel = [rgb(c) for c in ('#5a5650', '#68635c', '#757068', '#837e75', '#938d83')]
    for y in range(SKY, 290):
        for x in range(W):
            h = hsh(x, y, 11) % 100
            k = 1 if h < 36 else 2 if h < 64 else 0 if h < 78 else 3 if h < 94 else 4
            lump = noise(x, y, 6, 12)
            if lump > 0.4 and k < 4:
                k += 1
            elif lump < -0.4 and k > 0:
                k -= 1
            col = gravel[k]
            t = noise(x, y, 34, 13)
            if t > 0.38:
                col = mix(col, rgb('#2e2c2c'), min(0.6, (t - 0.38) * 2.2))          # bare tar where the gravel has worn away
            m = noise(x, y, 60, 14) * 0.05
            col = tint(col, m) if m > 0 else shade(col, -m)
            a[y, x, :3] = col
    # pebbles: a lit top-left and a shaded foot
    for k in range(1400):
        x, y = 2 + hsh(k, 1, 15) % (W - 4), 120 + hsh(k, 2, 15) % 168
        cur = tuple(int(v) for v in a[y, x, :3])
        a[y, x, :3] = tint(cur, 0.28)
        a[y + 1, x + 1, :3] = shade(cur, 0.3)
    # the membrane's seams under the gravel: long lines, lifted a little, one lit lip
    for sy in (150, 196, 242):
        for x in range(W):
            yy = sy + round(noise(x, sy, 40, 16) * 2)
            if hsh(x, yy, 17) % 4:
                a[yy, x, :3] = shade(tuple(int(v) for v in a[yy, x, :3]), 0.22)
                a[yy - 1, x, :3] = tint(tuple(int(v) for v in a[yy - 1, x, :3]), 0.1)
    # drains: round cast grates in a dished patch
    for dx_, dy_ in ((126, 182), (150, 272)):
        for y in range(dy_ - 5, dy_ + 6):
            for x in range(dx_ - 8, dx_ + 9):
                d = ((x - dx_) / 8) ** 2 + ((y - dy_) / 5) ** 2
                if d < 1:
                    a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.25 * (1 - d))
        for y in range(dy_ - 2, dy_ + 3):
            for x in range(dx_ - 3, dx_ + 4):
                if ((x - dx_) / 3.5) ** 2 + ((y - dy_) / 2.5) ** 2 <= 1:
                    a[y, x, :3] = rgb('#1a1a1e') if (x + y) % 2 else rgb('#4a4a52')
        a[dy_ - 2, dx_ - 1, :3] = rgb('#7a7a82')
    # concrete pavers: a path from the Skyway, past the stair head, to the deck
    def paver(x0, y0):
        for y in range(y0, y0 + 10):
            for x in range(x0, x0 + 14):
                col = rgb('#b0aaa0') if hsh(x // 3, y // 3, 18) % 3 else rgb('#a29c92')
                if y == y0 or x == x0:
                    col = rgb('#ccc6bc')
                elif y == y0 + 9 or x == x0 + 13:
                    col = rgb('#7a756c')
                if hsh(x, y, 19) % 17 == 0:
                    col = shade(col, 0.1)
                a[y, x, :3] = col
        for x in range(x0 + 1, x0 + 15):
            a[y0 + 10, x, :3] = shade(tuple(int(v) for v in a[y0 + 10, x, :3]), 0.3)
    for x0, y0 in ((84, 278), (100, 278), (116, 278), (132, 266), (144, 254), (140, 278)):
        paver(x0, y0)
    # the deck: teak-coloured boards running across, their ends staggered, a lip at its front and its left
    boards = [rgb(c) for c in ('#7a5a44', '#86644a', '#927052', '#9e7c5c')]
    for y in range(DECK[1], DECK[3] + 1):
        r = (y - DECK[1]) // 5
        for x in range(DECK[0], DECK[2] + 1):
            ry = (y - DECK[1]) % 5
            off = (r * 37) % 60
            if ry == 4:
                col = rgb('#3e2818')
            else:
                col = boards[hsh((x + off) // 60, r, 20) % 4]
                if ry == 0:
                    col = tint(col, 0.12)
                elif ry == 3:
                    col = shade(col, 0.08)
                w = math.sin((x + r * 13) / 7.0) + math.sin((x + r * 5) / 2.9) * 0.5
                if w > 1.1:
                    col = shade(col, 0.07)
                if (x + off) % 60 == 0:
                    col = rgb('#3e2818')                                   # the board ends
                if ry == 1 and (x + off) % 60 in (2, 57):
                    col = rgb('#c8c0a8')                                   # screws
            a[y, x, :3] = col
    for x in range(DECK[0], DECK[2] + 1):                                  # its front edge: the fascia board, then shadow
        a[DECK[3] + 1, x, :3] = rgb('#6a4428')
        a[DECK[3] + 2, x, :3] = rgb('#4a2e1a')
        a[DECK[3] + 3, x, :3] = shade(tuple(int(v) for v in a[DECK[3] + 3, x, :3]), 0.35)
    for y in range(DECK[1], DECK[3] + 3):
        a[y, DECK[0] - 1, :3] = rgb('#c08a5a')
        a[y, DECK[0] - 2, :3] = shade(tuple(int(v) for v in a[y, DECK[0] - 2, :3]), 0.3)
    for x in range(DECK[0] - 1, DECK[2] + 1):
        a[DECK[1] - 1, x, :3] = rgb('#c8946a')                             # its back edge, lit
    # the rug under the seats: a flat-weave in stripes, fringed
    rx0, ry0, rx1, ry1 = 186, 186, 336, 262
    cols = [rgb(c) for c in ('#b8a88a', '#2e4e5e', '#d8ccb0', '#a85a36', '#2e4e5e', '#d8ccb0')]
    for y in range(ry0, ry1 + 1):
        for x in range(rx0, rx1 + 1):
            band = ((y - ry0) // 6) % len(cols)
            col = cols[band]
            if (x + y) % 2 == 0:
                col = shade(col, 0.06)
            if (x - rx0) % 18 in (8, 9) and band in (1, 4):
                col = rgb('#e8dcc0')                                       # little diamonds in the blue bands
            if y in (ry0, ry1) or x in (rx0, rx1):
                col = rgb('#8a4a2a')
            a[y, x, :3] = col
        for x in (rx0 - 1, rx0 - 2, rx1 + 1, rx1 + 2):
            if y % 2 == 0:
                a[y, x, :3] = rgb('#e8dcc0')                                # the fringe
    for x in range(rx0 + 1, rx1 + 3):
        a[ry1 + 1, x, :3] = shade(tuple(int(v) for v in a[ry1 + 1, x, :3]), 0.3)
    # white flecks under the pigeon loft and along the coping (pigeons will be pigeons)
    for k in range(40):
        x, y = 8 + hsh(k, 1, 21) % 140, 236 + hsh(k, 2, 21) % 50
        if not on_deck(x, y):
            a[y, x, :3] = rgb('#e8e8e0')


# ══════════ the Skyway: pavement, kerb, road ══════════

def draw_road(mc, L, ctx):
    rgb, mix, shade, tint, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = base.a
    pave = [rgb(c) for c in ('#b8b4aa', '#c6c2b8', '#d2cec4', '#a9a59b')]
    tar = [rgb(c) for c in ('#34353b', '#3c3d44', '#44454c', '#4c4d54', '#55565d')]
    for y in range(WALK[0], H):
        for x in range(W):
            if y <= WALK[1]:
                sx = (x + (7 if y > 295 else 0)) // 22
                col = pave[hsh(sx, y // 6, 80) % 3]
                if (x + (7 if y > 295 else 0)) % 22 == 0 or y == 295:
                    col = rgb('#8f8b82')
                elif hsh(x, y, 81) % 11 == 0:
                    col = shade(col, 0.05)
                if y == WALK[0]:
                    col = shade(col, 0.3)
                elif y == WALK[0] + 1:
                    col = shade(col, 0.12)
            elif y <= KERB[1]:
                kk = y - KERB[0]
                col = rgb(('#ece9e1', '#d6d3ca', '#9e9a91', '#7e7a72')[kk])
                if x % 48 == 0 and kk > 0:
                    col = shade(col, 0.2)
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
                col = tar[kk]
                for wy in (BUS_LANE - 9, BUS_LANE - 3):
                    if abs(y - wy) <= 1 and hsh(x // 2, y, 86) % 3:
                        col = shade(col, 0.1)
            a[y, x, :3] = col
    # the Skyway's expansion joint: a steel plate across the road
    for y in range(ROAD[0] + 3, H):
        for x in (402, 403, 404, 405):
            a[y, x, :3] = rgb('#7a7e86') if x in (402, 405) else rgb('#5a5e66')
            if (y + x) % 3 == 0:
                a[y, x, :3] = rgb('#9a9ea6')
    # the bus stop's box on the road, BUS STOP in it
    yel = rgb('#e8c43a')
    fx = EXIT['foot']['x']
    sx0, sx1 = max(1, fx - 38), fx + 132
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
    # the centre line, cracks, a drain
    for x in range(W):
        if x % 26 < 14:
            for y in (ROAD[0] + 22, ROAD[0] + 23):
                if hsh(x, y, 96) % 5:
                    a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), rgb('#e8e4d8'), 0.6)
    for kk in range(5):
        x, y = 20 + hsh(kk, 1, 92) % 490, ROAD[0] + 8 + hsh(kk, 2, 92) % 18
        ang = (hsh(kk, 3, 92) % 628) / 100
        for i in range(14 + hsh(kk, 4, 92) % 20):
            ang += ((hsh(kk, i, 93) % 7) - 3) * 0.18
            x += math.cos(ang); y += math.sin(ang) * 0.5
            if ROAD[0] + 5 < y < H and 0 <= x < W:
                a[round(y), round(x), :3] = rgb('#24252a')
    for gx_ in (300, 470):
        for y in range(ROAD[0], ROAD[0] + 5):
            for x in range(gx_, gx_ + 14):
                edge = x in (gx_, gx_ + 13) or y in (ROAD[0], ROAD[0] + 4)
                a[y, x, :3] = rgb('#2a2b30') if edge else rgb('#56585e') if (x - gx_) % 2 else rgb('#16171b')
    # the tactile paving where riders wait
    for y in range(WALK[1] - 4, WALK[1] + 1):
        for x in range(fx - 12, fx + 13):
            a[y, x, :3] = rgb('#c8a870') if (x + y) % 2 else rgb('#b0925c')
            if x in (fx - 12, fx + 12):
                a[y, x, :3] = rgb('#8f8b82')
    # lamp posts along the Skyway's pavement, out of the bus's way
    T = L['things']
    for lx in (246, 464):                                          # (the bus stands over x 64..214)
        lp = lamp_post(mc, 46)
        ctx['stand'](lp, lx, 299, k=0.3)
        T['glows'].append([lx - 2, 299 - 46 + 7, 1])
        mc.light(lx, 296, 40, 14, '#fff0c8', 0.32)
    mc.light(STOP[0] + 10, 294, 34, 14, '#fff0c8', 0.3)            # the stop, lit by the stair head's lamp and its own sign
    # the Skyway's sign by the far lamp: it is a road in the air
    # the Skyway's far guard rail along the foot of the picture, and the gap under it: the city's lights far below
    for x in range(W):
        for y, col in ((H - 5, '#b8bcc4'), (H - 4, '#8a8e96'), (H - 3, '#4a4e56')):
            a[y, x, :3] = rgb(col)
        if x % 16 == 3:
            for y in range(H - 5, H):
                a[y, x, :3] = rgb('#6a6e76') if y < H - 2 else rgb('#3a3e46')
        for y in (H - 2, H - 1):
            if x % 16 != 3:
                a[y, x, :3] = rgb('#0e1020') if hsh(x, y, 120) % 9 else rgb('#f2c870')


def skyway_sign(mc):
    """A green road sign on two posts: SKYWAY, and under it LEVEL 34. 40 wide, 40 tall."""
    rgb, Mat, Cv, rows = mc.rgb, mc.Mat, mc.Cv, mc.rows
    c = Cv(40, 40)
    post = Mat('#8a8e98', hi='#c4c8d0', lo='#50545c')
    for x in (8, 30):
        c.part(rows(x, 14, x + 1, 39), post, hi='l', lo='r')
    c.part(rows(0, 0, 39, 18), Mat('#1e6a3e', hi='#3a9a5e', lo='#0e3a22'), hi='tl', lo='rb')
    c.rect(2, 2, 37, 2, rgb('#e8f0e8')); c.rect(2, 16, 37, 16, rgb('#e8f0e8'))
    c.rect(2, 2, 2, 16, rgb('#e8f0e8')); c.rect(37, 2, 37, 16, rgb('#e8f0e8'))
    art.tiny(c, 20 - art.tiny_w('SKYWAY') // 2, 4, 'SKYWAY', '#f4f6f4')
    art.tiny(c, 20 - art.tiny_w('LEVEL 34') // 2, 10, 'LEVEL 34', '#c8e0c8')   # (the sign a row deeper so it clears the border)
    return c


def lamp_post(mc, h):
    """A street lamp: a dark grey pole on a foot, a cobra-head lamp out on an arm toward the road. 18 wide."""
    rgb, Mat, Cv, rows = mc.rgb, mc.Mat, mc.Cv, mc.rows
    c = Cv(18, h)
    pole = Mat('#4a4e58', hi='#7a7e88', lo='#24262e')
    c.part(rows(8, 4, 9, h - 4), pole, hi='l', lo='r')
    c.part(rows(7, h - 10, 10, h - 7), pole, hi='l', lo='r')
    c.part(rows(6, h - 4, 11, h - 1), Mat('#9a968c', hi='#c8c4ba', lo='#6a665e'), hi='t', lo='b')
    c.part(rows(2, 3, 13, 5), pole, hi='t', lo='b')
    c.rect(3, 6, 12, 7, rgb('#fff2c8')); c.rect(3, 6, 5, 6, rgb('#ffffff'))
    return c


# ══════════ the parapet: brick, coping, the far edge's things ══════════

def draw_parapet(mc, L, ctx):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, hsh, noise = mc.W, mc.hsh, mc.noise
    put, at, stand, shadow = ctx['put'], ctx['at'], ctx['stand'], ctx['shadow']
    T = L['things']
    a = base.a
    br = [rgb(c) for c in ('#7e3e2e', '#8e4838', '#9a5240', '#a85c48', '#b46852')]
    for y in range(COPE[0], PARA[1] + 3):
        for x in range(W):
            if y <= COPE[1]:
                col = rgb(('#e8e0d0', '#d4ccbc', '#b8b0a2', '#8a8478')[y - COPE[0]])
                if x % 24 == 0:
                    col = shade(col, 0.25)                                 # joints in the coping stones
                elif hsh(x, y, 30) % 13 == 0:
                    col = shade(col, 0.06)
            elif y <= PARA[1]:
                r = (y - PARA[0]) // 4
                off = 5 if r % 2 else 0
                bx, by = (x + off) % 10, (y - PARA[0]) % 4
                if by == 3 or bx == 9:
                    col = rgb('#5e5048')
                else:
                    col = br[hsh((x + off) // 10, r, 31) % 5]
                    if by == 0:
                        col = tint(col, 0.08)
                    if hsh(x, y, 32) % 17 == 0:
                        col = shade(col, 0.1)
                if y == PARA[0]:
                    col = shade(col, 0.35)                                 # under the coping's lip
                t = noise(x, y, 18, 33)
                if t > 0.45:
                    col = mix(col, rgb('#c8c0b0'), 0.25)                   # efflorescence, the salt coming out of the brick
            else:
                col = shade(tuple(int(v) for v in a[y, x, :3]), 0.4 - 0.15 * (y - PARA[1] - 1))
            a[y, x, :3] = col
    # the side parapets, down both edges: their coping seen from above, the brick's inner face
    for y in range(COPE[0], 290):
        for x, col in ((0, '#8a8478'), (1, '#e8e0d0'), (2, '#d4ccbc'), (3, '#9a5240'), (4, '#7e3e2e'), (5, None)):
            a[y, x, :3] = rgb(col) if col else shade(tuple(int(v) for v in a[y, x, :3]), 0.3)
        for x, col in ((W - 1, '#5a5650'), (W - 2, '#b8b0a2'), (W - 3, '#d4ccbc'), (W - 4, '#8e4838'), (W - 5, '#6a3426'), (W - 6, None)):
            a[y, x, :3] = rgb(col) if col else shade(tuple(int(v) for v in a[y, x, :3]), 0.2)
        if y % 24 == 0:
            a[y, 1, :3] = rgb('#a8a092'); a[y, W - 3, :3] = rgb('#a8a092')
    mc.block(0, 0, W, PARA[1] + 3)
    mc.block(0, 0, 5, 289)
    mc.block(W - 6, 0, W, 289)
    # the coin telescope
    ts = art.telescope()
    stand(ts, 108, 134, k=0.3)
    mc.block(78, PARA[1] + 3, 96, 134)                      # (the corner by the vent and the water tower)
    mc.block(108 - ts.w // 2 + 1, PARA[1] + 3, 108 + ts.w // 2 - 1, 134)
    T['telescope'] = dict(box=[108 - ts.w // 2 - 1, 134 - ts.h, ts.w + 2, ts.h + 1], foot=[108, 146])
    # the crate of fireworks and its tube on the coping
    cr = art.crate()
    stand(cr, 150, 134, k=0.32)
    mc.block(150 - cr.w // 2 + 1, PARA[1] + 3, 150 + cr.w // 2 - 1, 134)
    T['crate'] = dict(box=[150 - cr.w // 2, 134 - cr.h + 1, cr.w, cr.h], foot=[146, 146], launch=[150 - cr.w // 2 + 30, 100])
    # a pot of flowers on the coping by the crate, and the wind's flag by it
    pt, _ = art.planter(26, 10, 'flowers', seed=7)
    stand(pt, 198, 134, k=0.28)
    mc.block(198 - pt.w // 2 + 1, PARA[1] + 3, 198 + pt.w // 2 - 1, 134)
    fp = Cv(5, 34)
    fp.part(mc.rows(2, 2, 2, 33), Mat('#c8ccd4', hi='#f0f2f6', lo='#8a8e98'), hi='l', lo='r')
    fp.part(mc.rows(1, 0, 3, 1), Mat('#e8c030', hi='#fff0a0', lo='#a8801a'), hi='t', lo='b')
    fp.part(mc.rows(0, 30, 4, 33), Mat('#6a6e78', hi='#9a9ea8', lo='#3a3e46'), hi='t', lo='b')
    put(at(fp, 214, 101), over=101)
    T['flag'] = [216, 70]
    # the chalkboard of what is on tonight
    cb = art.chalkboard()
    stand(cb, 324, 136, k=0.3)
    x0, y0 = 324 - cb.w // 2, 136 - cb.h + 1
    mc.block(x0, PARA[1] + 3, x0 + cb.w - 1, 136)
    # a long planter of grasses against the parapet, lanterns at its ends
    gp, gh = art.planter(54, 12, 'grass', seed=4)
    stand(gp, 380, 130, k=0.3)
    mc.block(354, 120, 406, 130)
    for lx in (346, 412):
        ln = art.lantern(18)
        stand(ln, lx, 132, k=0.28)
        T['glows'].append([lx, 132 - 11, 0])
        mc.light(lx, 128, 18, 10, '#ffd890', 0.25)


# ══════════ the plant: the water tower, the condensers, the skylight ══════════

def draw_plant(mc, L, ctx):
    rgb, Mat, Cv = mc.rgb, mc.Mat, mc.Cv
    put, at, at_tl, stand, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['stand'], ctx['shadow']
    T = L['things']
    # the water tower on its stand
    wt = art.water_tower()
    x0, foot = 10, 168
    for lx in (4, 56):
        shadow(x0 + lx + 4, foot + 1, 6, 2, 0.35, seed=lx)
    shadow(x0 + 34, foot - 4, 30, 5, 0.22, seed=3)
    put(at_tl(wt, x0, foot - wt.h + 1), over=foot)
    mc.block(x0, 124, x0 + wt.w - 1, foot)
    T['tower'] = [x0, foot - wt.h + 1, wt.w, wt.h]
    # a satellite dish on its ballast, a hose and a bucket
    ctx['stand'](art.dish(), 138, 164, k=0.3)
    ctx['stand'](art.hose_bucket(), 92, 192, k=0.28)
    ctx['stand'](art.keg_crates(), 376, 194, k=0.3)
    # roof vents: two gooseneck pipes on the gravel
    for vx, vy in ((96, 158), (84, 136)):
        v = Cv(10, 16)
        v.part(mc.rows(3, 4, 6, 15), Mat('#9a9ea6', hi='#c8ccd2', lo='#5a5e66'), hi='l', lo='r')
        v.part([(0, 2, 7), (1, 1, 8), (2, 1, 8), (3, 2, 7)], Mat('#8a8e96', hi='#b4b8be', lo='#4a4e56'), hi='t', lo='b')
        v.rect(2, 3, 7, 3, rgb('#2a2c32'))
        stand(v, vx, vy, k=0.3)
    # two condensers behind the bar, their fans turned by the page
    T['fans'] = []
    for k, ux in enumerate((420, 468)):
        ac, (fx, fy, rx, ry) = art.ac_unit(44)
        uy = 158
        shadow(ux + 24, uy + 1, 22, 2.5, 0.35, seed=40 + k)
        put(at_tl(ac, ux, uy - ac.h + 1), over=uy)
        mc.block(ux, 120, ux + ac.w - 1, uy)
        T['fans'].append([ux + fx, uy - ac.h + 1 + fy, rx, ry])
    # copper lines from them, along the gravel to the parapet
    a = mc.base.a
    for x in range(414, 422):
        for y in (150, 151):
            a[y, x, :3] = rgb('#d8904a') if y == 150 else rgb('#8a5a2a')
    # the skylight, lit from the stairwell under it
    sk = art.skylight()
    sx0, sfoot = 100, 222
    shadow(sx0 + 28, sfoot + 1, 27, 2.5, 0.3, seed=50)
    put(at_tl(sk, sx0, sfoot - sk.h + 1), over=sfoot)
    mc.block(sx0, 200, sx0 + sk.w - 1, sfoot)
    T['skylight'] = dict(box=[sx0, sfoot - sk.h + 1, sk.w, sk.h], glass=[sx0 + 4, sfoot - sk.h + 5, sk.w - 8, sk.h - 14], foot=[sx0 + sk.w // 2, sfoot + 12])
    T['windows'].append([sx0 + 4, sfoot - sk.h + 5, sk.w - 8, sk.h - 14, sfoot])
    mc.light(sx0 + 26, sfoot - 10, 40, 24, '#ffe8b0', 0.35)


# ══════════ the terrace: the pergola, its seats round the fire table, planters, lanterns ══════════

def draw_terrace(mc, L, ctx):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    put, at, at_tl, stand, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['stand'], ctx['shadow']
    T = L['things']
    # the sofa at the back, facing us and the fire
    linen = Mat('#d8ccb4', hi='#f0e6d2', lo='#a89a80')
    cush = Mat('#3e6a78', hi='#6a98a8', lo='#244450')
    sofa_n0 = len(L['seats'])
    mc.sofa(*SOFA, 3, linen, cushion=cush)
    # the two armchairs at the ends of the fire table
    rattan = Mat('#c8a070', hi='#e8c898', lo='#8a6a42')
    chair_n0 = len(L['seats'])
    mc.side_chair(180, 192, True, rattan, frame=Mat('#6a4a2a', hi='#8a6a42', lo='#3a2a1a'), nails=None)
    mc.side_chair(316, 192, False, rattan, frame=Mat('#6a4a2a', hi='#8a6a42', lo='#3a2a1a'), nails=None)
    # the bench across the front, its sitters facing the fire and the skyline beyond
    bench_n0 = len(L['seats'])
    mc.back_bench(221, 252, 3, Mat('#3e6a78', hi='#6a98a8', lo='#244450'))
    # the fire table
    ft, (tx, ty, tw, th) = art.fire_table()
    x0, y0 = FIRE[0] - ft.w // 2, FIRE[1]
    shadow(FIRE[0] + 2, y0 + ft.h, ft.w * 0.5, 2.5, 0.35, seed=60)
    put(at_tl(ft, x0, y0), over=y0 + ft.h - 1)
    mc.block(x0, y0 + 4, x0 + ft.w - 1, y0 + ft.h - 1)
    T['fire'] = [x0 + tx, y0 + ty, tw, th]
    mc.light(FIRE[0], y0 + 8, 54, 34, '#ffb060', 0.42)
    # side tables with drinks by the armchairs
    for sx in (172, 348):
        st = Cv(12, 14)
        st.part(mc.ellipse(6, 3, 5.5, 2.5), Mat('#d8d0c0', hi='#f4efe4', lo='#a8a090'), hi='tl', lo='rb')
        st.part(mc.rows(5, 5, 6, 12), Mat('#2a2a30', hi='#4a4a52', lo='#141418'), hi='l', lo='r')
        st.part(mc.ellipse(6, 12.5, 4, 1.5), Mat('#2a2a30', hi='#4a4a52', lo='#141418'), hi='t', lo='b')
        st.rect(4, 1, 5, 2, rgb('#e8c060')); st.px(4, 0, rgb('#f4f1e6'))           # a glass with something golden
        stand(st, sx, 228, k=0.3)
    # lanterns on the deck
    for lx, ly in ((176, 252), (344, 252), (204, 150), (410, 270), (444, 270)):
        ln = art.lantern(18)
        stand(ln, lx, ly, k=0.28)
        T['glows'].append([lx, ly - 11, 0])
        mc.light(lx, ly - 4, 20, 12, '#ffd890', 0.28)
    # the pergola: four posts, beams round the top, three joists across, strings of bulbs under the joists
    wood = Mat('#6a4a30', hi='#96704c', lo='#3e2a1a')
    for k, (px_, py_) in enumerate(POSTS):
        p = Cv(5, POST_H)
        p.part(mc.rows(0, 0, 4, POST_H - 1), wood, hi='l', lo='r')
        p.rect(0, POST_H - 6, 4, POST_H - 5, rgb('#2a2a30'))                  # a steel shoe
        shadow(px_ + 3, py_ + 1, 4, 1.5, 0.35, seed=70 + k)
        put(at(p, px_, py_), over=py_)
        mc.block(px_ - 2, py_ - 3, px_ + 2, py_)
    xl, xr = POSTS[0][0], POSTS[1][0]
    ytop_b, ytop_f = POSTS[0][1] - POST_H + 1, POSTS[2][1] - POST_H + 1

    def beam(c, x0, y0, x1, y1, th=3):
        for y in range(y0, y1 + th):
            for x in range(x0 - 2, x1 + 3):
                if y - y0 < th or y1 > y0:
                    pass
        if y0 == y1:
            c.part(mc.rows(x0 - 3, y0, x1 + 3, y0 + th - 1), wood, hi='t', lo='b')
        else:
            c.part(mc.rows(x0 - 1, y0, x0 + 2, y1), wood, hi='l', lo='r')
    T['bulbs'] = []
    put(lambda c: beam(c, xl, ytop_b, xr, ytop_b), over=PARA[1] + 2)          # the back beam (behind everybody, even at the rail)
    joists = (ytop_b + 42, ytop_b + 84)
    # (overhead, but sorted behind everybody on the roof, at the rail too: a beam or a string of bulbs is never drawn across a face)
    UNDER = PARA[1] + 2
    put(lambda c: beam(c, xl, ytop_f, xr, ytop_f), over=UNDER)                # the front beam
    put(lambda c: beam(c, xl, ytop_b, xl, ytop_f + 3), over=UNDER)           # the side beams
    put(lambda c: beam(c, xr, ytop_b, xr, ytop_f + 3), over=UNDER)
    for jy in (ytop_b,) + joists + (ytop_f,):
        def string(c, jy=jy):
            n = 0
            for x in range(xl + 3, xr - 2):
                u = (x - xl - 3) / (xr - xl - 5)
                sag = 1 + round(math.sin(u * math.pi * 4) ** 2 * 3)
                y = jy + 3 + sag
                c.px(x, y, rgb('#24242a'))
                if (x - xl) % 9 == 4:
                    c.px(x, y + 1, rgb('#fff2c0')); c.px(x, y + 2, rgb('#f2c860'))
                    c.px(x + 1, y + 1, rgb('#ffe4a0'))
        put(string, over=PARA[1] + 2 if jy == ytop_b else UNDER, edge=False)
        for x in range(xl + 3, xr - 2):
            if (x - xl) % 9 == 4:
                u = (x - xl - 3) / (xr - xl - 5)
                sag = 1 + round(math.sin(u * math.pi * 4) ** 2 * 3)
                T['bulbs'].append([x, jy + 3 + sag + 1])
    for (lx, ly) in ((200, 168), (260, 168), (320, 168), (200, 226), (320, 226), (260, 272)):
        mc.light(lx, ly, 44, 22, '#ffe0a0', 0.18)
    # planters: a palm at each front corner of the deck, grasses between them along the front rail
    for k, (px_, kind, pw) in enumerate(((372, 'palm', 30), (500, 'palm', 30))):
        pl, ph = art.planter(pw, 14, kind, seed=k * 7 + 1)
        stand(pl, px_, 272, k=0.3)
        mc.block(px_ - pw // 2, 262, px_ + pw // 2, 272)
    pl, ph = art.planter(26, 14, 'palm', seed=31)
    stand(pl, 186, 272, k=0.3)
    mc.block(173, 262, 199, 272)
    # the seats' words
    T['sofa'] = list(range(sofa_n0, sofa_n0 + 3))
    T['chairs'] = list(range(chair_n0, chair_n0 + 2))
    T['bench'] = list(range(bench_n0, bench_n0 + 3))


# ══════════ the bar: a back bar of bottles, the counter, stools, the drinks fridge ══════════

def draw_bar(mc, L, ctx):
    rgb, mix, shade, tint, Mat, Cv = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv
    put, at, at_tl, stand, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['stand'], ctx['shadow']
    T = L['things']
    bx0, btop, bx1, bfoot = BAR
    # the back bar: shelves of bottles in a dark cabinet, a board over it
    w = bx1 - bx0 - 8
    bb = Cv(w, 40)
    cab = Mat('#3a2a22', hi='#5a4232', lo='#20160e')
    bb.part(mc.rows(0, 8, w - 1, 39), cab, hi='tl', lo='rb')
    bb.part(mc.rows(2, 0, w - 3, 8), Mat('#1e2430', hi='#3a4458', lo='#10141a'), hi='tl', lo='rb')
    art.tiny(bb, w // 2 - art.tiny_w('COCKTAILS') // 2, 2, 'COCKTAILS', '#ffd27a')
    bcols = ('#3a8a4a', '#c8a040', '#8a2a2a', '#e8e4d8', '#4a6ab8', '#c86a2a', '#6a3a8a', '#d8d8c0')
    for sy in (12, 22):
        bb.rect(2, sy + 8, w - 3, sy + 8, rgb('#7a5a3a'))
        bb.rect(2, sy + 9, w - 3, sy + 9, rgb('#20160e'))
        for k, x in enumerate(range(4, w - 4, 4)):
            col = rgb(bcols[(k * 3 + sy) % len(bcols)])
            tall = 5 + (k + sy) % 3
            bb.rect(x, sy + 8 - tall, x + 1, sy + 7, col)
            bb.px(x, sy + 8 - tall, tint(col, 0.4)); bb.px(x, sy + 8 - tall - 1, rgb('#2a2a2a'))
            bb.px(x, sy + 9 - tall + 2, tint(col, 0.5))
    bb.rect(2, 32, w - 3, 37, rgb('#4a3626'))
    for x in range(6, w - 6, 10):
        bb.rect(x, 33, x + 6, 36, rgb('#5a4432')); bb.px(x + 3, 34, rgb('#c8a050'))
    put(at_tl(bb, bx0 + 8, btop - 40 - 10 + 1), over=btop - 10)
    mc.block(bx0 + 8, btop - 22, bx1, btop - 10)
    mc.block(bx0, 152, bx1, btop)                          # (nobody between the condensers and the back bar, nor behind it)
    # the counter: a pale stone top with things on it, a fluted front of dark wood, a brass foot rail
    w = bx1 - bx0 + 1
    h = bfoot - btop + 1
    ct = Cv(w, h)
    ct.part(mc.rows(0, 0, w - 1, 7), Mat('#e4ded2', hi='#fffaf0', lo='#a8a296'), hi='tl', lo='rb')
    for x in range(2, w - 2):
        if mc.hsh(x, 3, 90) % 9 == 0:
            ct.px(x, 3 + mc.hsh(x, 4, 90) % 3, rgb('#c8c2b6'))                 # veins in the stone
    ct.part(mc.rows(1, 8, w - 2, h - 1), Mat('#4a3226', hi='#6a4a36', lo='#2a1a12'), hi='l', lo='rb')
    for x in range(4, w - 3, 4):
        ct.rect(x, 10, x, h - 4, rgb('#3a2418'))
        ct.rect(x + 1, 10, x + 1, h - 4, rgb('#5a3e2c'))
    for x in range(2, w - 2):
        ct.px(x, h - 7, rgb('#e8c060')); ct.px(x, h - 6, rgb('#a8802a'))
    # on the counter: a cocktail shaker, glasses, a bowl of lemons, a tip jar, the taps
    ct.part(mc.rows(10, -1, 12, 4), Mat('#c8ccd4', hi='#f0f2f6', lo='#7a7e88'), hi='l', lo='r')
    for gx in (20, 26, 60, 66):
        ct.rect(gx, 2, gx + 2, 4, rgb('#e8f0f4')); ct.px(gx + 1, 3, rgb('#e8a040') if gx < 50 else rgb('#d84a6a'))
    for k in range(5):
        ct.px(38 + k, 3 + (k % 2), rgb('#f2d020')); ct.px(38 + k, 4, rgb('#c8a010'))
    ct.rect(84, 1, 87, 4, rgb('#b8d0d8')); ct.px(85, 2, rgb('#7ab05a'))
    for tx in (96, 100, 104):
        ct.rect(tx, -2, tx, 3, rgb('#2a2a30')); ct.px(tx, -3, rgb('#e8c060'))
    shadow(bx0 + w // 2 + 2, bfoot + 1, w * 0.5, 2.5, 0.35, seed=91)
    put(at_tl(ct, bx0, btop), over=bfoot)
    mc.block(bx0, btop, bx1, bfoot)
    T['bar'] = dict(box=[bx0, btop - 50, w, h + 50])
    T['windows'].append([bx0 + 10, btop - 38, w - 12, 30, btop - 10])
    mc.light(bx0 + w // 2, btop + 6, 66, 30, '#ffd890', 0.3)
    T['glows'] += [[bx0 + 24, btop - 44, 2], [bx0 + 80, btop - 44, 2]]
    # the drinks fridge at its end: a glass door, cans and bottles lit inside
    fr = Cv(18, 40)
    fr.part(mc.rows(0, 0, 17, 39), Mat('#2a2c32', hi='#4a4c54', lo='#14161a'), hi='tl', lo='rb')
    for y in range(3, 36):
        for x in range(2, 16):
            col = rgb('#c8e4f0') if (x + y) % 7 else rgb('#e8f6fc')
            fr.px(x, y, mix(col, rgb('#6a9ab0'), 0.3))
    for k, sy in enumerate((9, 17, 25, 33)):
        fr.rect(2, sy, 15, sy, rgb('#8a9aa2'))
        for x in range(3, 15, 3):
            col = rgb(('#d83a3a', '#3a8a4a', '#e8c030', '#4a6ab8', '#f4f1e6')[(x + k) % 5])
            fr.rect(x, sy - 4, x + 1, sy - 1, col); fr.px(x, sy - 4, tint(col, 0.4))
    fr.rect(15, 14, 15, 24, rgb('#c8ccd4'))
    fx0 = bx0 - 20
    shadow(fx0 + 10, bfoot + 1, 9, 2, 0.35, seed=92)
    put(at_tl(fr, fx0, bfoot - 39), over=bfoot)
    mc.block(fx0, bfoot - 20, fx0 + 17, bfoot)
    L['spots'] = [['cooler', fx0 - 2, bfoot - 41, 22, 44]]
    T['windows'].append([fx0 + 2, bfoot - 36, 14, 33, bfoot])
    mc.light(fx0 + 9, bfoot - 10, 18, 24, '#d8f0ff', 0.3)
    # the stools
    T['stools'] = []
    for sx in STOOLS:
        st = art.stool()
        shadow(sx + 2, STOOL_FOOT + 1, 7, 2, 0.35, seed=sx)
        put(at(st, sx, STOOL_FOOT), over=STOOL_FOOT - 7)
        mc.block(sx - 5, STOOL_FOOT - 3, sx + 5, STOOL_FOOT)
        T['stools'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=STOOL_FOOT - 6, ax=sx, ay=STOOL_FOOT + 12, pose='back', flip=False, hit=[sx - 10, STOOL_FOOT - 40, 20, 42]))


# ══════════ the stair head, its pigeon loft, the bus stop ══════════

def draw_stairhead(mc, L, ctx):
    rgb = mc.rgb
    put, at, at_tl, stand, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['stand'], ctx['shadow']
    T = L['things']
    sh, door, lamp = art.stairhead()
    sx0, sfoot = 6, 288
    sy0 = sfoot - sh.h + 1
    loft = art.pigeon_loft()
    lx0 = sx0 + 8
    ly0 = sy0 + 9 - loft.h

    def both(c):
        c.paste(sh, sx0, sy0)
        c.paste(loft, lx0, ly0)
    put(both, over=sfoot)
    mc.block(sx0, sy0, sx0 + sh.w - 1, sfoot)
    T['stairDoor'] = [sx0 + door[0], sy0 + door[1], door[2], door[3]]
    T['loft'] = dict(box=[lx0, ly0, loft.w, loft.h], perch=[lx0 + loft.w // 2, ly0 + 1])
    T['glows'].append([sx0 + lamp[0], sy0 + lamp[1], 1])
    mc.light(sx0 + lamp[0], sy0 + lamp[1] + 12, 30, 20, '#fff0c8', 0.35)
    # where the pigeons peck about, on the gravel by the stair head and along the coping
    T['pigeons'] = [[94, 248], [120, 236], [146, 246], [86, 262], [132, 258], [160, 236]]
    # the bus stop's pole, by the door
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=420)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 30, STOP[0] + 2, STOP[1])
    bus.route(L)


# ══════════ the roof's front edge: a steel railing to the Skyway, open by the stop ══════════

def draw_edge(mc, L, ctx):
    rgb, Mat, Cv = mc.rgb, mc.Mat, mc.Cv
    put = ctx['put']
    x0, top, foot = RAIL
    W = mc.W
    w = W - 6 - x0
    c = Cv(w, foot - top + 1)
    steel = Mat('#3a3e48', hi='#6a6e7a', lo='#1e2028')
    c.part(mc.rows(0, 0, w - 1, 1), steel, hi='t', lo='b')                       # the handrail
    c.part(mc.rows(0, 7, w - 1, 7), steel, hi='t', lo='b')                       # a mid rail
    for x in range(0, w, 6):
        c.part(mc.rows(x, 2, x + 1, foot - top), steel, hi='l', lo='r')
    c.part(mc.rows(0, foot - top - 1, w - 1, foot - top), Mat('#9a968c', hi='#c8c4ba', lo='#6a665e'), hi='t', lo='b')    # its kerb
    a = mc.base.a
    for x in range(x0, W - 6):
        a[foot + 1, x, :3] = mc.shade(tuple(int(v) for v in a[foot + 1, x, :3]), 0.3)
    put(lambda cc: cc.paste(c, x0, top), over=foot)
    mc.block(x0, foot - 4, W - 6, foot)
    # the Skyway's sign on its pavement (put last, so the picture shows it in front of the terrace, as the page does)
    ctx['stand'](skyway_sign(mc), 500, 299, k=0.3)
