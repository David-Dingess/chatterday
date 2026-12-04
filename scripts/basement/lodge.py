"""The ski lodge: out on the bus, up the mountain road. Always winter. A timber lodge seen cut away from above and in
front like the house's own rooms: log walls under great beams; a stone fireplace big enough to stand in, its fire
roaring (the page draws the flames and the glow), the lodge's St Bernard asleep on the rug before it; leather armchairs
and a plaid sofa round the hearth; a plaid loveseat and the game table under the picture windows, which look out on
Hollis Peak (the page sends skiers down its runs and the chairlift's chairs up it, and lights the runs at night); an
antler chandelier; an upright piano with old photographs over it; the moose head over the trophy shelf; a wall of
skis and snowboards in their racks, boots drying under them, wet footprints over the boards; the bar with its copper
cocoa urn and the mugs (the drinks). Along the bottom, outside in the snow: the porch and the door, a rack of skis, the
hot tub steaming on the deck (walk in and sink to your shoulders), a snowman, and the bus stop on the ploughed road.

The page: client/src/basement/lodge.tsx; the server: server/basement/lodge.ts; the numbers both use: lodge-logic.ts.
SHELL = False: no basement, its own ground. No seasons (it is always winter up here)."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'The ski lodge'
BLURB = 'A great fire, cocoa, a game by the window'
ORDER = 1250
SHELL = False
VIGNETTE = 0.12
GROUND = (6, 98, 522, 300)                       # where feet may go: the lodge's floor, the porch, the path to the gutter
EXTRA = {}


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


bus = _load('bus_art')
art = _load('lodge_art')

# ── where everything is ──
BACK = 96                                        # the foot of the back wall: the floor starts here
FRONT = (222, 236)                               # the lodge's front wall, cut low: its top, and its foot (the porch)
DOOR = (234, 270)                                # the doorway in it
WALK = (284, 300)                                # the ploughed path along the bottom (riders wait on it)
KERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333
STOP = (24, 296)                                 # the foot of the bus stop's pole
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (40, 298): the bus stands over x 0..146
CHIMNEY = (22, 138)                              # the stone chimney breast on the back wall
HEARTH = (50, 110, 38)                           # the fire's opening: x0, x1, the top of its arch
FIRE = (80, 92)                                  # the middle of the fire's bed
APRON = (16, 144, 112)                           # the raised stone hearth: x0, x1, its front edge
PANES = [(196, 14, 60, 66), (262, 14, 60, 66), (328, 14, 60, 66)]    # the picture windows: x, y, w, h
PIANO = (172, 104)                               # the piano's foot (middle of its bottom row)
TABLE = (304, 342, 110, 126)                     # the game table's top: x0, x1, y0, y1
BAR = (402, 520, 146, 178)                       # the bar: x0, x1, its top's back edge, the foot of its front
TUB = (440, 260, 36, 15)                         # the hot tub: middle x, y, half across, half down
PORCH = (112, 522, 238, 280)                     # the porch deck: x0, x1, top, front edge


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

    def shadow(cx, cy, rx, ry, k=0.3, col=(30, 18, 12)):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if d <= 1 and (d < 0.7 or (x + y) % 2 == 0) and 0 <= x < W and 0 <= y < H and base.get(x, y):
                    base.px(x, y, mix(base.get(x, y), col, k))

    ctx = dict(put=put, at=at, at_tl=at_tl, shadow=shadow)
    base.a[..., 3] = 255
    draw_outside(mc, L, ctx)
    draw_back_wall(mc, L, ctx)
    draw_floor(mc, L, ctx)
    draw_windows(mc, L, ctx)
    draw_fireplace(mc, L, ctx)
    draw_wall_things(mc, L, ctx)
    draw_hearth_group(mc, L, ctx)
    draw_window_corner(mc, L, ctx)
    draw_bar(mc, L, ctx)
    draw_front(mc, L, ctx)
    draw_porch(mc, L, ctx)
    draw_stop(mc, L, ctx)
    draw_chandelier(mc, L, ctx)
    T['busLane'] = BUS_LANE
    T['status'] = 'At the ski lodge'
    T['bg'] = 'var(--lodge-bg, #2a1a12)'
    EXTRA['fire'] = art.fire_sheet()
    EXTRA['toss'] = art.toss_log()
    EXTRA['dog'] = bernie_sheet()
    T['sheets'] = dict(fire=[art.FW, art.FH], toss=[art.TW, art.TH], dog=[24, 24, 4])
    L['stands'] += [dict(x=200, y=160, face='left'), dict(x=250, y=196, face='up'), dict(x=330, y=170, face='right'),
                    dict(x=380, y=130, face='right'), dict(x=170, y=206, face='left'), dict(x=300, y=210, face='down'),
                    dict(x=200, y=262, face='down'), dict(x=330, y=270, face='down'), dict(x=100, y=292, face='down'),
                    dict(x=380, y=292, face='left')]


# ══════════ outside: the snow, the path, the road ══════════

def draw_outside(mc, L, ctx):
    """Everything below the lodge's front wall first (the porch is laid over it): snow lying deep, lit from the top
    left, the ploughed path with its bank, the kerb, and the wet mountain road."""
    rgb, mix, shade, tint, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.noise, mc.hsh
    a = mc.base.a
    S = [rgb(x) for x in art.SNOW]
    tar = [rgb(x) for x in ('#24262c', '#2e3038', '#383a42', '#44464e', '#52545c')]
    for y in range(FRONT[0], mc.H):
        for x in range(mc.W):
            if y < WALK[0] - 5:
                hf = noise(x, y, 18, 41) * 0.7 + noise(x, y, 6, 42) * 0.3
                hf2 = noise(x + 2, y + 2, 18, 41) * 0.7 + noise(x + 2, y + 2, 6, 42) * 0.3
                v = (hf - hf2) * 5 + 0.2
                i = 6 if v > 0.55 else 5 if v > 0.15 else 4 if v > -0.2 else 3 if v > -0.6 else 2
                if hsh(x, y, 43) % 61 == 0:
                    i = 6
                col = S[i]
            elif y < WALK[0]:
                k = WALK[0] - y                                    # the bank the plough left, its near face in shade
                col = S[6 if k > 3 else 5 if k > 1 else 3]
                if noise(x, y, 5, 44) > 0.5 and k < 3:
                    col = S[2]
            elif y <= WALK[1]:
                n = noise(x, y, 14, 45)
                col = rgb('#c6ccd6') if n > 0.2 else rgb('#b4bcc8') if n > -0.3 else rgb('#a4acba')
                h = hsh(x, y, 46) % 23
                if h == 0:
                    col = rgb('#8a7a6a')
                elif h == 1:
                    col = rgb('#e2e8f0')
                if (x + 2 * y) % 41 == 0 and noise(x, y, 5, 47) > 0:
                    col = shade(col, 0.15)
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
                h = hsh(x, y, 48) % 100
                kk = 2 if h < 60 else 1 if h < 80 else 3 if h < 93 else 0 if h < 97 else 4
                col = tar[kk]
                for wy in (BUS_LANE - 10, BUS_LANE - 3, ROAD[0] + 6):
                    if abs(y - wy) <= 1 and hsh(x // 2, y, 49) % 3:
                        col = mix(col, rgb('#8a96a8'), 0.4)
                if y < ROAD[0] + 3:
                    col = mix(col, rgb('#d8e0ea'), 0.7 - 0.2 * (y - ROAD[0]))
                if ROAD[0] + 12 < y < ROAD[0] + 15 and x % 30 < 16:
                    col = mix(col, rgb('#d8c040'), 0.6)
            a[y, x, :3] = col
    # the bus stop's box on the road, and the grit where riders wait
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
    # tyre tracks and boot prints in the snow, from the path to the porch steps
    for k in range(18):
        for sx in (-3, 3):
            x, y = 248 + sx + (k % 2) * 2, WALK[0] - 4 - k * 3
            if y > PORCH[3] + 4:
                for dx in (0, 1):
                    a[y, x + dx, :3] = S[2]
                    a[y + 1, x + dx, :3] = S[3]


# ══════════ the back wall: logs, beams ══════════

PINEWALL = ('#5a3418', '#7a4a24', '#94602e', '#ac7638', '#c48c48', '#d8a462')


def log_px(mc, x, y, top, h, seed):
    """One dot of a horizontal log in a wall: round, so lit along its upper half and falling into shade below, the
    chinking pale between logs, the grain along it, knots and checks, each log its own tone."""
    rgb, mix, shade, tint, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.noise, mc.hsh
    r = y - top
    P = [rgb(c) for c in PINEWALL]
    if r == 0:
        return rgb('#d2c09a') if hsh(x, y, seed) % 5 else rgb('#b8a47c')      # the chinking
    if r == 1:
        return rgb('#8a7a5c')
    u = (r - 1) / (h - 1)
    tone = 4 if u < 0.18 else 3 if u < 0.5 else 2 if u < 0.78 else 1 if u < 0.93 else 0
    g = noise(x * 0.25, y * 3 + seed * 7, 6, seed) + math.sin(x / 9.0 + seed) * 0.25
    if g > 0.45 and tone > 0:
        tone -= 1
    elif g < -0.55 and tone < 5:
        tone += 1
    col = P[tone]
    seg = hsh((x + seed * 37) // 130, seed, 5) % 4                            # each length of log its own tone
    col = shade(col, 0.04 * seg) if seg < 2 else tint(col, 0.03 * (seg - 1))
    if hsh(x // 11, seed, 6) % 13 == 0 and 0.3 < u < 0.7 and (x % 11) in (4, 5, 6):
        col = P[0]                                                               # a knot
    if (x * 7 + seed * 13) % 53 == 0 and 0.35 < u < 0.6:
        col = shade(col, 0.3)                                                    # a check (a split along it)
    return col


def draw_back_wall(mc, L, ctx):
    rgb, mix, shade, tint, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.noise, mc.hsh
    a = mc.base.a
    LOGH = 11
    for y in range(0, BACK):
        for x in range(mc.W):
            if y < 9:
                # the great beam along the top: squared timber, adzed, dark
                u = y / 8
                col = rgb('#6a4424') if y == 0 else rgb('#5a3a20') if u < 0.35 else rgb('#46301a') if u < 0.8 else rgb('#2a1a0e')
                if y in (2, 3) and hsh(x // 5, y, 70) % 3 == 0:
                    col = tint(col, 0.1)                                         # adze marks catching the light
                if (x // 6) % 9 == 0 and 3 < y < 7:
                    col = shade(col, 0.15)
                a[y, x, :3] = col
                continue
            k = (y - 9) // LOGH
            top = 9 + k * LOGH
            col = log_px(mc, x, y, top, LOGH, k * 3 + 1)
            if y < 16:
                col = shade(col, 0.35 - 0.04 * (y - 9))                          # under the beam
            if y >= BACK - 6:
                col = shade(col, 0.1 + 0.05 * (y - BACK + 6))                    # where the wall meets the floor
            a[y, x, :3] = col
    # the posts: whole logs standing at the corners and between the bays, their round lit on the left
    for (px0, pw) in ((0, 10), (186, 9), (394, 9), (518, 10)):
        for y in range(0, BACK + 2):
            for x in range(px0, min(mc.W, px0 + pw)):
                u = (x - px0) / (pw - 1)
                col = rgb('#d8a462') if u < 0.2 else rgb('#b07a42') if u < 0.5 else rgb('#8a5a2c') if u < 0.8 else rgb('#5a3418')
                if hsh(x, y // 3, 71) % 7 == 0:
                    col = shade(col, 0.12)
                if y < 9:
                    col = shade(col, 0.3)
                a[y, x, :3] = col
        for x in range(px0, min(mc.W, px0 + pw)):                                # its foot on the floor
            a[BACK + 2, x, :3] = rgb('#2a1a0e')
    # a cross-tie beam's end over each post
    for px0 in (186, 394):
        for y in range(0, 10):
            for x in range(px0 - 3, px0 + 12):
                d = ((x - px0 - 4) / 7.5) ** 2 + ((y - 5) / 5) ** 2
                if d < 1:
                    col = rgb('#c8a070') if d < 0.25 else rgb('#a8804e') if d < 0.6 else rgb('#6a4424')
                    if int(math.sqrt(d) * 6) % 2 and d > 0.2:
                        col = shade(col, 0.12)                                   # its rings
                    a[y, x, :3] = col


# ══════════ the floor ══════════

def draw_floor(mc, L, ctx):
    """Wide pine boards running along the room, each its own honey tone, grain and knots, the joints between them
    staggered, square nails at their ends, a worn pale track from the door to the bar and the fire, and wet footprints
    in from the door."""
    rgb, mix, shade, tint, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.noise, mc.hsh
    a = mc.base.a
    BW = 7
    F = [rgb(c) for c in ('#5e3a1c', '#7a4e28', '#946234', '#a87440', '#bc8850', '#cc9c62')]
    for y in range(BACK, FRONT[0]):
        row = (y - BACK) // BW
        r = (y - BACK) % BW
        for x in range(mc.W):
            off = hsh(row, 0, 80) % 120
            j = (x + off) // (90 + hsh(row, 1, 80) % 60)
            jx = (x + off) % (90 + hsh(row, 1, 80) % 60)
            tone = 3 + (hsh(row, j, 81) % 3) - 1
            g = noise(x * 0.3, y * 2.5 + row * 11, 5, 82 + row) + math.sin(x / 7.0 + row) * 0.2
            if g > 0.5:
                tone -= 1
            elif g < -0.5:
                tone += 1
            if r == 0:
                tone = 0                                                         # the gap between boards
            elif r == 1:
                tone = min(5, tone + 1)                                          # the board's lit edge
            elif r == BW - 1:
                tone = max(1, tone - 1)
            col = F[max(0, min(5, tone))]
            if jx == 0 and r:
                col = F[0]                                                       # a butt joint
            elif jx in (2, 3) and r in (2, BW - 2):
                col = rgb('#3a2a20')                                             # square nails
            if hsh(x // 9, row, 83) % 31 == 0 and r in (3, 4) and x % 9 in (3, 4, 5):
                col = F[1]
            # the track worn pale from the door to the bar and up to the hearth
            wt = max(0.0, 1 - abs(y - (210 - (x - 250) * 0.35 if x > 250 else 210 - (250 - x) * 0.45)) / 16) * (1 if 60 < x < 470 else 0)
            if wt > 0 and hsh(x, y, 84) % 3:
                col = tint(col, 0.08 * wt)
            if y < BACK + 5:
                col = shade(col, 0.4 - 0.07 * (y - BACK))                        # the wall's shadow on the floor
            a[y, x, :3] = col
    # a braided rag rug in the middle of the room: rings of rust, cream, blue and green, round and round
    rcx, rcy, rrx, rry = 330, 184, 58, 20
    BR = [rgb(c) for c in ('#a84a2a', '#e8dcc0', '#2a4a7a', '#c8902a', '#3a6a4a', '#e8dcc0', '#8a2a22')]
    for y in range(rcy - rry - 1, rcy + rry + 2):
        for x in range(rcx - rrx - 1, rcx + rrx + 2):
            d = math.sqrt(((x - rcx) / rrx) ** 2 + ((y - rcy) / rry) ** 2)
            if d < 1:
                ring = int(d * 13)
                col = BR[ring % len(BR)]
                if (x + (y * 2 if x > rcx else -y * 2)) % 4 < 2:
                    col = shade(col, 0.14)                                       # the braid's twist
                if ring == 12:
                    col = shade(col, 0.3)
                a[y, x, :3] = col
    for x in range(rcx - rrx + 6, rcx + rrx - 5):
        yb = rcy + int(rry * math.sqrt(max(0, 1 - ((x - rcx) / rrx) ** 2))) + 1
        a[yb, x, :3] = shade(tuple(int(v) for v in a[yb, x, :3]), 0.25)
    # wet footprints in from the door, toward the boot rack and the fire, fading as they dry
    def prints(x0, y0, x1, y1, n, seed):
        """A trail of wet boot prints: each a sole and a heel, darkening the boards, a glint of water on the fresh ones
        near the door, fading as they go and dry."""
        for k in range(n):
            t = k / max(1, n - 1)
            side = 2 if k % 2 else -2
            x = int(round(x0 + (x1 - x0) * t + side))
            y = int(round(y0 + (y1 - y0) * t))
            fade = 0.78 * (1 - t * 0.6)
            sole = [(dx, dy) for dy in range(0, 4) for dx in range(0, 3) if not (dy == 0 and dx in (0, 2))]
            heel = [(dx, dy) for dy in (5, 6) for dx in range(0, 3) if not (dy == 6 and dx in (0, 2))]
            for (dx, dy) in sole + heel:
                xx, yy = x + dx, y + dy
                if BACK < yy < FRONT[0]:
                    cur = tuple(int(v) for v in a[yy, xx, :3])
                    a[yy, xx, :3] = mix(cur, rgb('#24140a'), fade * (0.8 if (dx + dy + k) % 3 == 0 else 1))
            if t < 0.45:                                                           # water still on the fresh ones
                cur = tuple(int(v) for v in a[y + 1, x, :3])
                a[y + 1, x, :3] = mix(cur, rgb('#e2eef6'), 0.55 * (1 - t))
    prints(250, 216, 440, 108, 16, 1)
    prints(262, 216, 470, 112, 15, 2)
    prints(244, 214, 150, 132, 10, 3)
    prints(256, 216, 330, 190, 6, 4)


# ══════════ the picture windows and the mountain ══════════

def ridge(x):
    """The skyline of Hollis Peak: its summit, the long shoulder down to the left, the lesser top on the right."""
    left = 20 + (296 - x) * 0.3 + 1.5 * math.sin(x / 5.0)
    right = min(20 + (x - 296) * 0.5, 33 + abs(x - 362) * 0.45) + 1.2 * math.sin(x / 4.0)
    return left if x < 296 else right


def view_px(mc, x, y):
    """The view out of the picture windows at a dot: Hollis Peak in daylight. A winter sky, deep blue overhead; a far
    range, blue with distance; the peak's snowfields lit on the left of its ridge and in blue shade on the right, rock
    bands down them; dark firs on its lower slopes with the runs cut down through them, groomed white; the valley
    floor under snow."""
    rgb, mix, shade, tint, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.noise, mc.hsh
    sky = mix(rgb('#3e72b8'), rgb('#cfe2f4'), max(0, min(1, (y - 12) / 40)) ** 0.8)
    if noise(x, y, 14, 96) > 0.45 and y < 36:
        sky = mix(sky, rgb('#f4f8fc'), 0.5)                                      # a wisp of cloud
    col = sky
    far = 44 + 3 * math.sin(x / 9.0) + 2 * math.sin(x / 3.7)
    if y > far:
        col = rgb('#9ab0cc') if y > far + 1.5 else rgb('#e6eef8')                 # the far range
        if noise(x, y, 4, 97) > 0.4:
            col = rgb('#8aa2c0')
    top = ridge(x)
    if y > top:
        d = y - top
        face = 296 + (y - 20) * 0.22                                              # the ridge line falling toward us
        lit = x < face
        col = rgb('#ffffff') if lit and d < 2 else rgb('#f2f6fb') if lit else rgb('#a8bcd6') if d > 2 else rgb('#c8d6e8')
        if lit and x > face - 6:
            col = rgb('#dce6f2')
        # rock bands and gullies running down the faces
        band = noise(x * 0.6 + y * 0.5, y, 5, 98)
        if band > 0.42 and d > 4:
            col = rgb('#6a7286') if lit else rgb('#4a5268')
        elif band > 0.3 and d > 4:
            col = mix(col, rgb('#8a92a8'), 0.4)
        tl = 56 + 3 * math.sin(x / 11.0) + 2 * math.sin(x / 4.0)
        if y > tl:
            # the firs: dark, in snow, the runs cut through them
            fir = hsh(x // 2, (y + (x // 2) % 2) // 3, 91) % 6
            col = rgb('#173326') if fir < 2 else rgb('#22432f') if fir < 4 else rgb('#2e563c') if fir < 5 else rgb('#e6eef6')
            if (y - tl) < 1.5:
                col = rgb('#2e563c')
            for (cx0, cy0, cx1, cy1, wd) in RUNS_PX:
                if cy0 - 8 <= y <= cy1:
                    t = max(0.0, (y - cy0) / max(1, cy1 - cy0))
                    cx = cx0 + (cx1 - cx0) * t + 2.5 * math.sin(t * 5 + cx0)
                    if abs(x - cx) <= wd + t * 1.5:
                        col = rgb('#f8fbfe') if x < cx + 1 else rgb('#d8e4f0')
                        if (y + x // 3) % 4 == 0:
                            col = rgb('#e8eef6')                                  # corduroy from the groomer
    if y > 76:
        col = mix(col, rgb('#eef4fa'), 0.7)                                       # the valley floor, under snow
        if hsh(x, y, 93) % 9 == 0:
            col = rgb('#2a4a38')
    return col


# the runs as drawn (x at the top, y at the top, x at the foot, y at the foot, half their width): the page sends its
# skiers down the same lines
RUNS_PX = [(262, 50, 214, 79, 2), (290, 48, 280, 79, 2), (304, 50, 252, 79, 1), (370, 52, 384, 79, 2), (318, 50, 346, 79, 2)]
LIFT = [(326, 79), (310, 34)]                                    # the chairlift: its foot, its top


def draw_windows(mc, L, ctx):
    rgb, mix, shade, tint, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.hsh
    a = mc.base.a
    T = L['things']
    frame = mc.Mat('#6a4424', hi='#9a6a3a', lo='#3a2410')
    for (px, py, pw, ph) in PANES:
        for y in range(py, py + ph):
            for x in range(px, px + pw):
                col = view_px(mc, x, y)
                # the glass: a faint sheen across it, frost in its lower corners
                if (x - y) % 31 in (0, 1, 2) and y < py + ph - 12:
                    col = mix(col, (255, 255, 255), 0.18)
                fr = min(x - px, px + pw - 1 - x) + (py + ph - 1 - y) * 0.7
                if fr < 6 + 3 * mc.noise(x, y, 3, 94):
                    col = mix(col, rgb('#eef6fc'), 0.55)
                a[y, x, :3] = col
        # the chairlift's towers and cable (the chairs are the page's)
        (lx0, ly0), (lx1, ly1) = LIFT
        for i in range(0, 61):
            t = i / 60
            x, y = round(lx0 + (lx1 - lx0) * t), round(ly0 + (ly1 - ly0) * t)
            for dx in (0, 4):
                if px <= x + dx < px + pw and py <= y < py + ph:
                    a[y, x + dx, :3] = rgb('#2a2e38')
        for t in (0.15, 0.5, 0.85):
            x, y = round(lx0 + (lx1 - lx0) * t), round(ly0 + (ly1 - ly0) * t)
            for yy in range(y, y + 7):
                if px <= x + 2 < px + pw and py <= yy < py + ph:
                    a[yy, x + 2, :3] = rgb('#3a3e48')
            for xx in range(x - 1, x + 6):
                if px <= xx < px + pw and py <= y - 1 < py + ph:
                    a[y - 1, xx, :3] = rgb('#3a3e48')

        # the frame: a deep timber surround, its sill
        def fr(c, px=px, py=py, pw=pw, ph=ph):
            c.part(mc.rows(px - 4, py - 4, px + pw + 3, py - 1), frame, hi='t', lo='b')
            c.part(mc.rows(px - 4, py, px - 1, py + ph - 1), frame, hi='l', lo='r')
            c.part(mc.rows(px + pw, py, px + pw + 3, py + ph - 1), frame, hi='l', lo='r')
            c.part(mc.rows(px - 6, py + ph, px + pw + 5, py + ph + 4), mc.Mat('#8a5a32', hi='#c08a52', lo='#4a2c14'), hi='t', lo='b')
            c.rect(px - 5, py + ph, px + pw + 4, py + ph, rgb('#f4f8fc'))                # snow light on the sill
            c.part(mc.rows(px + pw // 2 - 1, py, px + pw // 2, py + ph - 1), frame, hi='l', lo='r')    # the mullion
            c.part(mc.rows(px, py + 20, px + pw - 1, py + 21), frame, hi='t', lo='b')             # the transom
        ctx['put'](fr)
        # cold light from the window falling on the floor below it
        mc.light(px + pw // 2, BACK + 18, pw * 0.55, 16, '#d8e8ff', 0.16)
    T['panes'] = [list(p) for p in PANES]
    T['runs'] = [list(r[:4]) for r in RUNS_PX]
    T['lift'] = [list(LIFT[0]), list(LIFT[1])]
    # icicles and snow on the outside of the frames' heads
    for (px, py, pw, ph) in PANES:
        for x in range(px, px + pw):
            h = hsh(x, 3, 95)
            if h % 3 == 0:
                for k in range(1 + h % 4):
                    if a[py + k, x, 0] > 60:
                        a[py + k, x, :3] = rgb('#eef8ff') if k == 0 else rgb('#c8e2f4')


# ══════════ the fireplace ══════════

def draw_fireplace(mc, L, ctx):
    """A stone chimney breast up the back wall: rounded river stones, each its own grey or brown, lit on its top left,
    dark mortar between; the great opening, arched, black with soot inside, firebrick at its back in herringbone, iron
    firedogs; a log for a mantel, with a garland, candles and a clock on it, crossed snowshoes over; and the raised
    hearth of flagstones in front, its lip lit."""
    rgb, mix, shade, tint, noise, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.noise, mc.hsh
    a = mc.base.a
    T = L['things']
    x0, x1 = CHIMNEY
    hx0, hx1, htop = HEARTH
    STONES = [rgb(c) for c in ('#8a8478', '#9a9282', '#7a7670', '#a49a86', '#8e8a80', '#9a8a74', '#6e6c68', '#b0a690')]
    # stones: a jittered grid of rounded lumps (each dot goes to its nearest seed)
    seeds = []
    for gy in range(-1, 16):
        for gx in range(-1, 14):
            seeds.append((x0 + gx * 10 + (gy % 2) * 5 + hsh(gx, gy, 100) % 5 - 2, gy * 7 + hsh(gx, gy, 101) % 4 - 1, gx, gy))

    def stone_at(x, y):
        best, second, who = 1e9, 1e9, None
        for (sx, sy, gx, gy) in seeds:
            if abs(sx - x) > 14 or abs(sy - y) > 10:
                continue
            d = ((x - sx) / 1.25) ** 2 + (y - sy) ** 2
            if d < best:
                second, best, who = best, d, (sx, sy, gx, gy)
            elif d < second:
                second = d
        return best, second, who

    def arch_top(x):
        u = (x - (hx0 + hx1) / 2) / ((hx1 - hx0) / 2)
        return htop + 6 * u * u

    for y in range(0, BACK + 2):
        for x in range(x0, x1 + 1):
            inside = hx0 <= x <= hx1 and y >= arch_top(x)
            if inside:
                continue
            best, second, who = stone_at(x, y)
            edge = math.sqrt(second) - math.sqrt(best)
            if edge < 0.9 or who is None:
                col = rgb('#3a342e') if edge < 0.5 else rgb('#5a5248')             # mortar
            else:
                sx, sy, gx, gy = who
                col = STONES[hsh(gx, gy, 102) % len(STONES)]
                dx, dy = x - sx, y - sy
                if dx + dy * 1.4 < -4.5:
                    col = tint(col, 0.22)                                         # its lit top left
                elif dx + dy * 1.4 > 4.0:
                    col = shade(col, 0.28)
                if hsh(x, y, 103) % 9 == 0:
                    col = shade(col, 0.1)
                elif hsh(x, y, 104) % 13 == 0:
                    col = tint(col, 0.08)
            if x <= x0 + 1:
                col = shade(col, 0.3)
            elif x >= x1 - 1:
                col = shade(col, 0.45)
            if y < 9:
                col = shade(col, 0.25)
            # soot over the opening, and the fire's warmth on the stones round it
            dfire = math.hypot((x - FIRE[0]) / 50, (y - FIRE[1] + 20) / 40)
            if dfire < 1:
                col = mix(col, rgb('#ffb060'), 0.22 * (1 - dfire))
            if hx0 - 4 <= x <= hx1 + 4 and arch_top(x) - 12 < y < arch_top(x):
                col = shade(col, 0.25 * (1 - (arch_top(x) - y) / 12))
            a[y, x, :3] = col
    # inside the opening: soot-black, the firebrick back in herringbone lit by the fire from below
    for y in range(htop - 2, BACK - 2):
        for x in range(hx0, hx1 + 1):
            if y < arch_top(x):
                continue
            u = (y - htop) / (BACK - 2 - htop)
            side = min(x - hx0, hx1 - x)
            if side < 8:                                                          # the cheeks, angled in
                col = mix(rgb('#1a1210'), rgb('#4a2a1a'), u * 0.6)
                if (y + side) % 5 == 0:
                    col = shade(col, 0.2)
            else:
                hb = ((x + y) // 4 + (x - y) // 4) % 2
                col = rgb('#4a2216') if hb else rgb('#5a2a1a')
                if (x + y) % 4 == 0 or (x - y) % 4 == 0:
                    col = rgb('#2a1610')
                col = mix(col, rgb('#0e0806'), max(0.15, 0.95 - u * 0.9))         # soot, thick above
            a[y, x, :3] = col
    # the ash bed and the firedogs
    for y in range(BACK - 6, BACK - 1):
        for x in range(hx0 + 4, hx1 - 3):
            a[y, x, :3] = rgb('#5a5450') if hsh(x, y, 105) % 3 else rgb('#8a827a')
    put, at = ctx['put'], ctx['at']
    iron = art.IRON

    def firedogs(c):
        for fx in (FIRE[0] - 16, FIRE[0] + 14):
            c.part(mc.rows(fx, BACK - 14, fx + 2, BACK - 2), iron, hi='l', lo='r')
            c.part(mc.rows(fx - 1, BACK - 16, fx + 3, BACK - 14), art.BRASS, hi='t', lo='b')
            c.rect(fx - 3, BACK - 2, fx + 5, BACK - 1, iron.lo)
        c.part(mc.rows(FIRE[0] - 16, BACK - 8, FIRE[0] + 16, BACK - 7), iron, hi='t', lo='b')
    put(firedogs)
    # the mantel: a whole log, its ends cut, with things along it
    my = 26
    mant = mc.Mat('#8a5a2e', hi='#c08a52', lo='#4a2c12')

    def mantel(c):
        c.part(mc.rows(x0 - 4, my, x1 + 4, my + 6), mant, hi='t', lo='b')
        for x in range(x0 - 2, x1 + 3):
            if mc.hsh(x, 1, 106) % 5 == 0:
                c.px(x, my + 3, mant.lo)
        for ex in (x0 - 4, x1 + 1):
            c.part(mc.ellipse(ex + 1.5, my + 3, 2, 3.4), mc.Mat('#d8b080', hi='#f0d0a0', lo='#a07848'), hi='tl', lo='rb')
        for bx in (x0 + 8, x1 - 10):                                              # its corbels
            c.part(mc.rows(bx, my + 7, bx + 4, my + 12) + mc.rows(bx + 1, my + 13, bx + 3, my + 15), mant, hi='l', lo='rb')
    put(mantel)
    T['mantel'] = [x0, my]

    def on_mantel(c):
        # a garland of fir with red berries, swagged along the front
        for x in range(x0 - 2, x1 + 3):
            sag = int(3 * abs(math.sin((x - x0) / 18 * math.pi)))
            y = my + 5 + sag
            c.px(x, y, rgb('#2a5a3a') if x % 2 else rgb('#1e4a2e'))
            c.px(x, y + 1, rgb('#1a3a24'))
            if mc.hsh(x, 2, 107) % 6 == 0:
                c.px(x, y - 1, rgb('#3a7a4a'))
            if mc.hsh(x, 3, 107) % 9 == 0:
                c.px(x, y + 1, rgb('#d82a2a'))
        # two candles in brass sticks
        for cx in (x0 + 16, x1 - 18):
            c.rect(cx - 1, my - 2, cx + 1, my - 1, art.BRASS.base); c.px(cx - 1, my - 2, art.BRASS.hi)
            c.rect(cx, my - 9, cx + 1, my - 3, rgb('#f2ead8')); c.px(cx + 1, my - 8, rgb('#c8bca0'))
            c.px(cx, my - 11, rgb('#ffe08a')); c.px(cx, my - 12, rgb('#fff6c8')); c.px(cx + 1, my - 11, rgb('#ffb84a'))
        # a brass carriage clock in the middle
        cx = (x0 + x1) // 2
        c.part(mc.rows(cx - 5, my - 10, cx + 5, my - 1), art.BRASS, hi='tl', lo='rb')
        c.part(mc.ellipse(cx, my - 6, 3.2, 3.2), mc.Mat('#f4eedc', hi='#ffffff', lo='#c8c0a8'), hi='tl', lo='rb')
        c.px(cx, my - 7, rgb('#1a1a1a')); c.px(cx, my - 8, rgb('#1a1a1a')); c.px(cx + 1, my - 6, rgb('#1a1a1a'))
        c.rect(cx - 2, my - 12, cx + 2, my - 11, art.BRASS.lo)
        # a little framed photo and a tin of matches
        c.part(mc.rows(x0 + 26, my - 9, x0 + 34, my - 1), art.WALNUT, hi='tl', lo='rb')
        c.rect(x0 + 28, my - 7, x0 + 32, my - 3, rgb('#b89c6e')); c.px(x0 + 30, my - 5, rgb('#6e5438'))
        c.part(mc.rows(x1 - 32, my - 4, x1 - 26, my - 1), mc.Mat('#c83a2a', hi='#ee6a58', lo='#8a2018'), hi='t', lo='b')
    put(on_mantel)
    # crossed snowshoes over the mantel
    # the iron fire irons in their stand by the opening
    def tools(c):
        tx = hx1 + 10
        c.part(mc.rows(tx - 4, BACK + 6, tx + 4, BACK + 8), iron, hi='t', lo='b')
        for k, dx in enumerate((-3, 0, 3)):
            c.rect(tx + dx, BACK - 22 + k, tx + dx, BACK + 5, iron.base if k != 1 else iron.lo)
            c.px(tx + dx, BACK - 23 + k, art.BRASS.hi)
        c.rect(tx - 4, BACK - 4, tx - 2, BACK + 2, iron.lo)                         # the shovel's blade
        c.rect(tx + 2, BACK - 2, tx + 4, BACK + 4, rgb('#5a4a3a'))                   # the brush
    # the raised hearth: big flagstones, its front lip lit
    ax0, ax1, ay1 = APRON
    for y in range(BACK - 1, ay1 + 4):
        for x in range(ax0, ax1 + 1):
            if y > ay1:
                col = rgb('#6a6458') if y == ay1 + 1 else rgb('#4a463e') if y < ay1 + 3 else rgb('#2a2620')
                if (x - ax0) % 22 == 0:
                    col = rgb('#2a2620')
            else:
                fx_ = (x - ax0 + (3 if (y - BACK) // 7 % 2 else 14)) % 22
                fy_ = (y - BACK + 1) % 7
                col = STONES[hsh((x - ax0 + 3) // 22, (y - BACK) // 7, 108) % len(STONES)]
                col = shade(col, 0.05)
                if fx_ == 0 or fy_ == 0:
                    col = rgb('#3a342e')
                elif fx_ == 1 or fy_ == 1:
                    col = tint(col, 0.15)
                if y == ay1:
                    col = tint(col, 0.3)                                              # the lip, lit
                d = math.hypot((x - FIRE[0]) / 60, (y - BACK) / 14)
                if d < 1:
                    col = mix(col, rgb('#ffc070'), 0.28 * (1 - d))
            a[y, x, :3] = col
    put(tools)
    mc.block(x0 - 2, 0, x1 + 2, BACK + 2)
    mc.block(ax0, BACK, hx0 - 6, BACK + 6)
    mc.block(hx1 + 6, BACK, ax1, BACK + 6)
    mc.block(hx0 - 6, BACK, hx1 + 6, BACK + 3)                                    # (into the fire itself, no)
    T['fire'] = list(FIRE)
    T['firebox'] = [hx0 - 2, htop - 4, hx1 - hx0 + 5, BACK - htop + 8]
    T['hearthMouth'] = [hx0, htop, hx1 - hx0 + 1, BACK - htop]
    mc.light(FIRE[0], FIRE[1] + 18, 120, 70, '#ffa850', 0.36)


# ══════════ on the walls: photographs, the moose, the trophy shelf, the skis, the trail map ══════════

def bernie_sheet():
    """Bernie asleep, in the house pets' own drawing (scripts/make-pets.py: its dog, in a St Bernard's coat): the four
    frames of its sleeping row, breathing, side by side. 96 x 24; his feet on row 21."""
    spec = _iu.spec_from_file_location('pets', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', 'make-pets.py'))
    pets = _iu.module_from_spec(spec)
    spec.loader.exec_module(pets)
    look = dict(
        g='#b8723a', d='#8a5222', l='#d8965a', w='#f4ece0', far='#7a4a22', ear='#7a4420', muzzle='#f4ece0',
        collar='#c83a2a', tag='#e8c040', chest='w', paws='w', belly=True,
        head=['..ggggggg..',
              '.egggwggge.',
              'eegkgwgkgee',               # the white blaze up his face, between the eyes
              'eegggwgggee',
              '.egwwwwwge.',
              '..wwwkwww..',
              '..wwwwwww..',
              '...wwwww...'],
        eye_row=2, shut='eekkgwgkkee',
        head_side=['...gggg..',
                   '..ggggee.',
                   '.ggkggeee',
                   'wwwgggeee',
                   'kwwggggg.',
                   '.wwwgggg.',
                   '...wwggg.'],
        head_back=pets.DOG_BACK)
    row = pets.dog(look)[5]                                              # (asleep: flat out, chin on his paws)
    out = np.zeros((24, 96, 4), np.uint8)
    for i, c in enumerate(row):
        out[:, i * 24:(i + 1) * 24] = pets.mk.outlined(c)
    return out


def draw_wall_things(mc, L, ctx):
    rgb, mix, shade, tint, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.hsh
    put, at, at_tl = ctx['put'], ctx['at'], ctx['at_tl']
    T = L['things']
    # the photographs over the piano, two old ones in a row and a third below
    frames = [(144, 13, 18, 14, 'peak'), (165, 11, 17, 21, 'skier'), (152, 36, 22, 15, 'dog')]
    for k, (x, y, w, h, kind) in enumerate(frames):
        pf = art.picture_frame(w, h, 110 + k, kind)
        put(at_tl(pf, x, y))
    # the piano, against the wall, with its bench
    pn = art.upright_piano()
    put(at(pn, *PIANO), shadow=True)
    mc.block(PIANO[0] - 22, BACK, PIANO[0] + 22, PIANO[1])
    T['piano'] = dict(box=[PIANO[0] - 22, PIANO[1] - 49, 44, 50], keys=[PIANO[0] - 20, PIANO[1] - 16, 40, 2])
    pb = art.piano_bench()
    put(at(pb, PIANO[0], PIANO[1] + 13), shadow=True)
    mc.block(PIANO[0] - 13, PIANO[1] + 3, PIANO[0] + 13, PIANO[1] + 9)
    T['pianoSeat'] = len(L['seats'])
    L['seats'].append(dict(x=PIANO[0], y=PIANO[1] + 14, ax=PIANO[0], ay=PIANO[1] + 26, pose='back', flip=False, hit=[PIANO[0] - 14, PIANO[1] - 14, 28, 30]))
    mc.light(PIANO[0] + 12, PIANO[1] - 44, 24, 16, '#ffd890', 0.2)

    # the moose head, over the trophy shelf, between the windows and the skis
    mh, eyes = art.moose_head()
    mx, my = 398, 6
    put(at_tl(mh, mx, my))
    T['moose'] = dict(box=[mx + 8, my, 40, 50], eyes=[[mx + eyes[0][0], my + eyes[0][1]], [mx + eyes[1][0], my + eyes[1][1]]])
    # the trophy shelf under it: a pine shelf on iron brackets, little trophies, a brass plate (the page writes on it)
    sy = 66

    def shelf(c):
        c.part(mc.rows(398, sy, 452, sy + 3), art.PINE, hi='t', lo='b')
        for bx in (402, 446):
            art.line(c, bx, sy + 4, bx + 3, sy + 8, art.IRON.base)
            c.rect(bx, sy + 4, bx, sy + 9, art.IRON.lo)
        c.part(mc.rows(412, sy + 6, 438, sy + 12), art.BRASS, hi='tl', lo='rb')
    put(shelf)
    for k, (tx, col, h) in enumerate(((404, '#e8c040', 12), (416, '#c0c4cc', 10), (428, '#c88a4a', 9), (440, '#e8c040', 9))):
        put(at(art.trophy(col, h), tx + 4, sy - 1))
    T['shelf'] = dict(box=[398, sy - 14, 55, 28], plate=[412, sy + 6, 27, 7])
    # the trail map, pinned up over the skis
    tm = art.trail_map()
    put(at_tl(tm, 458, 10))
    T['map'] = [457, 9, 62, 36]
    # the ski racks: a timber rail along the wall, skis and boards stood in it on their tails
    rail = art.OAK

    def racks(c):
        c.part(mc.rows(456, 58, 516, 61), rail, hi='t', lo='b')
        c.part(mc.rows(456, 88, 516, 92), rail, hi='t', lo='b')
        for x in range(458, 516, 8):
            c.rect(x, 62, x, 63, art.IRON.lo)
    put(racks)
    kit = [('ski', '#d83a3a'), ('board', '#2a6ad8'), ('ski', '#f2c230'), ('ski', '#2a2a32'), ('board', '#3aa05a'), ('ski', '#e8e4dc'), ('board', '#8a3ad8')]
    x = 458
    for k, (what, col) in enumerate(kit):
        piece = art.skis(col, 6, 44, seed=k) if what == 'ski' else art.snowboard(col, 8, 42, seed=k)
        put(at_tl(piece, x, 92 - piece.h + 1 - (k % 2) * 2))
        x += piece.w + 1
    # boots drying on a rubber tray under them, with their puddles
    def tray(c):
        c.part(mc.rows(452, BACK + 4, 518, BACK + 10), mc.Mat('#2a2a30', hi='#4a4a54', lo='#141418'), hi='t', lo='b')
        for x in range(454, 517, 3):
            c.px(x, BACK + 7, rgb('#3a3a44'))
    put(tray)
    for k, (bx, col) in enumerate(((456, '#2a6ad8'), (464, '#2a6ad8'), (476, '#d8d4cc'), (484, '#d8d4cc'), (496, '#d83a3a'), (504, '#d83a3a'))):
        put(at(art.ski_boot(col), bx + 4, BACK + 8 - (k % 2)))
    for (px, py) in ((468, BACK + 11), (490, BACK + 12)):                         # a puddle off the tray
        for x in range(px, px + 8):
            mc.base.px(x, py, mix(mc.base.get(x, py), rgb('#c8dcec'), 0.35))
    mc.block(452, BACK, 518, BACK + 10)
    T['skis'] = [456, 40, 62, 56]
    # on the far left wall, an old toboggan stood on its end
    ss = art.snowshoes()
    put(at_tl(ss, -4, 16))


# ══════════ round the hearth ══════════

def plaid_after(mc, before, n_over, box, check):
    """Lays a plaid (`check(x, y, col)`: the colour for a dot of cloth) over whatever a seat helper drew in box since
    `before` (a copy of the base) and on the pieces it put over people (those after the first n_over)."""
    x0, y0, x1, y1 = box
    a = mc.base.a
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if tuple(a[y, x, :3]) != tuple(before[y, x, :3]):
                a[y, x, :3] = check(x, y, tuple(int(v) for v in a[y, x, :3]))
    for crop, e in mc.occluders[n_over:]:
        for yy in range(e['h']):
            for xx in range(e['w']):
                if crop[yy, xx, 3]:
                    crop[yy, xx, :3] = check(e['x'] + xx, e['y'] + yy, tuple(int(v) for v in crop[yy, xx, :3]))


def tartan(mc, dark, stripe, cloth_test):
    """A check for plaid: dark bands every 8 dots each way (darker where they cross), a thin bright stripe between."""
    def f(x, y, col):
        if not cloth_test(col):
            return col
        bx, by = x % 8 in (0, 1, 2), y % 8 in (0, 1, 2)
        if bx and by:
            return mc.mix(col, dark, 0.62)
        if bx or by:
            return mc.mix(col, dark, 0.38)
        if x % 8 == 5 or y % 8 == 5:
            return mc.mix(col, stripe, 0.35)
        return col
    return f


def draw_hearth_group(mc, L, ctx):
    rgb, mix, shade, tint, hsh, noise = mc.rgb, mc.mix, mc.shade, mc.tint, mc.hsh, mc.noise
    put, at, at_tl = ctx['put'], ctx['at'], ctx['at_tl']
    T = L['things']
    a = mc.base.a
    # the woven rug: deep red, a black-and-cream border, stepped diamonds down its middle
    rx0, rx1, ry0, ry1 = 12, 166, 118, 206
    for y in range(ry0, ry1 + 1):
        for x in range(rx0, rx1 + 1):
            u, v = x - rx0, y - ry0
            edge = min(u, rx1 - x, v, ry1 - y)
            col = rgb('#8a2a22')
            if edge < 2:
                col = rgb('#2a1a16')
            elif edge < 5:
                col = rgb('#e8dcc0') if (x + y) % 4 < 2 else rgb('#2a1a16')
            elif edge < 7:
                col = rgb('#c8902a')
            else:
                cx, cy = (rx0 + rx1) / 2, (ry0 + ry1) / 2
                d = abs(x - cx) / 1.4 + abs(y - cy)
                ring = int(d) // 6
                if d < 34 and ring % 2 == 0:
                    col = rgb('#e8dcc0') if ring % 4 == 0 else rgb('#2a1a16')
                elif d < 34:
                    col = rgb('#c8902a') if ring == 1 else rgb('#8a2a22')
                for qx in (rx0 + 22, rx1 - 22):
                    dq = abs(x - qx) / 1.4 + abs(y - cy)
                    if dq < 12:
                        col = rgb('#2a4a6a') if int(dq) // 4 % 2 == 0 else rgb('#e8dcc0')
            if (x + y * 2) % 3 == 0:
                col = shade(col, 0.08)                                            # the weave
            a[y, x, :3] = col
    for x in range(rx0, rx1 + 1, 3):                                              # tassels
        for k in range(2):
            a[ry0 - 1 - k, x, :3] = rgb('#d8ccb0')
            a[ry1 + 1 + k, x, :3] = rgb('#d8ccb0')
    for x in range(rx0, rx1 + 1):                                                 # its shadow along the foot
        a[ry1 + 3, x, :3] = shade(tuple(int(v) for v in a[ry1 + 3, x, :3]), 0.2)
    # leather armchairs either side of the fire, side on to it
    leather = art.LEATHER
    mc.side_chair(20, 116, True, leather)
    mc.side_chair(116, 116, False, leather)
    T['armchairs'] = [len(L['seats']) - 2, len(L['seats']) - 1]
    # the plaid sofa, its back to us, facing the fire
    plaid = mc.Mat('#b0302a', hi='#d85040', lo='#6a1814')
    before, n_over = mc.base.a.copy(), len(mc.occluders)
    mc.back_bench(42, 186, 3, plaid)
    plaid_after(mc, before, n_over, (40, 170, 122, 204), tartan(mc, (24, 30, 26), (240, 210, 110), lambda c: c[0] > c[1] + 40 and c[0] > 70))
    T['sofa'] = [len(L['seats']) - 3, len(L['seats']) - 2, len(L['seats']) - 1]
    # a lamp on a log-slab table beside the left armchair
    lt = art.lamp_table()
    # Bernie, the lodge's St Bernard, asleep on the rug before the fire: drawn as the house's own pets are (the page
    # breathes him)
    dx, dy = 72, 144                                                     # (his feet: the middle of his bottom row)
    ctx['shadow'](dx + 1, dy, 12, 2.5, 0.3)
    mc.block(dx - 9, dy - 5, dx + 9, dy)
    T['dog'] = dict(at=[dx - 12, dy - 21])
    # the log basket, on the hearth's right end
    lb = art.log_basket()
    put(at(lb, 132, BACK + 14), shadow=True)
    mc.block(120, BACK + 2, 144, BACK + 14)
    T['logs'] = dict(box=[120, BACK - 2, 24, 18], foot=[130, BACK + 22], from_=[132, BACK + 2])
    # a lamp table between the armchair and the hearth's end on the left, lit
    put(at(lt, 10, 120), shadow=True)
    mc.block(4, 108, 18, 120)
    mc.light(10, 104, 30, 22, '#ffd890', 0.22)
    T['lamps'] = [[10, 94]]


# ══════════ the window corner: the loveseat, the game table ══════════

def draw_window_corner(mc, L, ctx):
    rgb, mix, shade, tint, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.hsh
    put, at, at_tl = ctx['put'], ctx['at'], ctx['at_tl']
    T = L['things']
    # a plaid loveseat under the left window, facing us
    plaid = mc.Mat('#2e6a44', hi='#4e9a64', lo='#163a22')
    before, n_over = mc.base.a.copy(), len(mc.occluders)
    mc.sofa(198, BACK + 2, 2, plaid, cushion=mc.Mat('#c8b890', hi='#ece0c0', lo='#9a8a64'))
    plaid_after(mc, before, n_over, (196, BACK, 266, BACK + 40), tartan(mc, (20, 22, 48), (220, 60, 40), lambda c: c[1] > c[0] + 20 and c[1] > c[2]))
    T['loveseat'] = [len(L['seats']) - 2, len(L['seats']) - 1]
    # the game table by the middle window: a square pine table, the board laid on it (the page draws the pieces), and a
    # chair each side, side on to it
    x0, x1, y0, y1 = TABLE
    pine = art.PINE

    def table(c):
        c.part(mc.rows(x0, y0, x1, y1), mc.Mat('#a87440', hi='#d8a464', lo='#6a4422', pat=mc.grain(5, 'x', 0.12, False)), hi='tl', lo='rb', anchor=(0, 0))
        c.part(mc.rows(x0, y1 + 1, x1, y1 + 3), mc.Mat('#7a4e28', hi='#a87440', lo='#4a2c14'), hi='t', lo='b')
        for lx in (x0 + 2, x1 - 4):
            c.part(mc.rows(lx, y1 + 4, lx + 2, y1 + 12), mc.Mat('#7a4e28', hi='#a87440', lo='#4a2c14'), hi='l', lo='r')
        # the board: a dark walnut square with the three squares of the morris in inlaid pale lines
        bx0, by0, bx1, by1 = x0 + 6, y0 + 2, x1 - 6, y1 - 2
        c.part(mc.rows(bx0, by0, bx1, by1), art.WALNUT, hi='tl', lo='rb')
        mx, my = (bx0 + bx1) / 2, (by0 + by1) / 2
        hw, hh = (bx1 - bx0) / 2 - 2, (by1 - by0) / 2 - 1.5
        pale = rgb('#e0c89a')
        for k in (1.0, 0.66, 0.33):
            xa, xb, ya, yb = round(mx - hw * k), round(mx + hw * k), round(my - hh * k), round(my + hh * k)
            for x in range(xa, xb + 1):
                c.px(x, ya, pale); c.px(x, yb, pale)
            for y in range(ya, yb + 1):
                c.px(xa, y, pale); c.px(xb, y, pale)
        for y in range(round(my - hh), round(my - hh * 0.33) + 1):
            c.px(round(mx), y, pale)
        for y in range(round(my + hh * 0.33), round(my + hh) + 1):
            c.px(round(mx), y, pale)
        for x in range(round(mx - hw), round(mx - hw * 0.33) + 1):
            c.px(x, round(my), pale)
        for x in range(round(mx + hw * 0.33), round(mx + hw) + 1):
            c.px(x, round(my), pale)
    put(table, over=y1 + 12, shadow=True)
    mc.drop(x0 + 1, x1 - 1, y1 + 13, 0.3, 2)
    mc.block(x0, y0 + 4, x1, y1 + 12)
    bx0, by0, bx1, by1 = x0 + 6, y0 + 2, x1 - 6, y1 - 2
    chair = mc.Mat('#5a3a24', hi='#7e5636', lo='#382214')
    mc.side_chair(x0 - 25, y0 - 6, True, art.LEATHER, frame=chair)
    mc.side_chair(x1 + 2, y0 - 6, False, art.LEATHER, frame=chair)
    seats = [len(L['seats']) - 2, len(L['seats']) - 1]
    # (walk up to them from below, not from under the table)
    L['seats'][seats[0]]['ax'], L['seats'][seats[0]]['ay'] = x0 - 13, y0 + 28
    L['seats'][seats[1]]['ax'], L['seats'][seats[1]]['ay'] = x1 + 14, y0 + 28
    T['morris'] = dict(table=[x0 - 2, y0 - 2, x1 - x0 + 5, y1 - y0 + 16], board=[bx0, by0, bx1 - bx0 + 1, by1 - by0 + 1], seats=seats)
    # a candle in a jar at the table's corner
    def jar(c):
        c.part(mc.rows(x1 - 4, y0 - 4, x1 - 1, y0 + 1), mc.Mat('#c8dce8', hi='#eef8ff', lo='#8aa0b0'), hi='tl', lo='rb')
        c.px(x1 - 3, y0 - 3, rgb('#ffe08a')); c.px(x1 - 2, y0 - 4, rgb('#fff6c8'))
    put(jar, over=y1 + 12)
    mc.light((x0 + x1) // 2, y1 + 4, 34, 18, '#ffd890', 0.18)
    T['jar'] = [x1 - 3, y0 - 4]


# ══════════ the bar ══════════

def draw_bar(mc, L, ctx):
    rgb, mix, shade, tint, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.hsh
    put, at, at_tl = ctx['put'], ctx['at'], ctx['at_tl']
    T = L['things']
    x0, x1, top, foot = BAR
    # a back counter along the wall behind... no: the skis have the wall. The bar stands out in the room: a heavy slab of
    # pine on a front of split logs, a brass foot rail, the urn and the mugs on top, a jar of marshmallows, a tin of
    # cinnamon, a can of whipped cream, a menu chalked on a slate.
    slab = mc.Mat('#b07a42', hi='#e0b070', lo='#6a4422', pat=mc.grain(9, 'x', 0.12, True))

    def bar(c):
        c.part(mc.rows(x0, top, x1, top + 10), slab, hi='tl', lo='', anchor=(0, 0))                     # the top, seen from above
        c.rect(x0, top + 11, x1, top + 12, rgb('#5a3818'))                                               # its thick front edge
        c.rect(x0, top + 11, x1, top + 11, rgb('#d8a464'))
        for y in range(top + 13, foot + 1):                                                               # the front: split logs, upright
            for x in range(x0 + 1, x1):
                k = (x - x0) % 9
                col = rgb('#c48c48') if k < 2 else rgb('#a87438') if k < 5 else rgb('#86582a') if k < 8 else rgb('#4a2c14')
                if mc.hsh(x // 9, y // 4, 120) % 7 == 0 and k in (3, 4):
                    col = shade(col, 0.15)
                if y >= foot - 1:
                    col = shade(col, 0.35)
                c.px(x, y, col)
        for y in range(foot - 7, foot - 4):                                                               # the brass foot rail
            for x in range(x0 + 2, x1 - 1):
                c.px(x, y, art.BRASS.hi if y == foot - 7 else art.BRASS.base if y == foot - 6 else art.BRASS.lo)
        for bx in range(x0 + 10, x1, 30):
            c.rect(bx, foot - 4, bx + 1, foot - 1, art.BRASS.lo)
    put(bar, over=foot, shadow=True)
    mc.drop(x0, x1, foot + 1, 0.35, 3)
    mc.block(x0, top + 4, x1, foot)
    # on top: the urn, mugs, marshmallows, cinnamon, cream, the slate menu
    urn = art.copper_urn()
    ux = 476
    put(at(urn, ux, top + 8), over=foot)
    T['urn'] = [ux, top - 26]
    T['urnSteam'] = [ux, top - 24]

    def things(c):
        cols = ('#e8e0d0', '#c83a32', '#2a5a9a', '#3a7a4a', '#e8c040', '#e8e0d0', '#8a3ad8')
        for k, col in enumerate(cols):
            c.paste(art.mug(col), x0 + 6 + k * 8 if k < 4 else x0 + 4 + (k - 4) * 8, top + (1 if k < 4 else 6))
        c.part(mc.rows(x0 + 40, top - 6, x0 + 48, top + 4), mc.Mat('#c8dce8', hi='#eef8ff', lo='#8aa0b0'), hi='tl', lo='rb')   # the jar
        for (dx, dy) in ((42, -3), (45, -2), (43, 0), (46, 1), (44, 2), (42, 2)):
            c.rect(x0 + dx, top + dy, x0 + dx + 1, top + dy + 1, rgb('#ffffff'))
        c.rect(x0 + 40, top - 7, x0 + 48, top - 7, rgb('#c83a32'))
        c.part(mc.rows(x0 + 52, top - 2, x0 + 55, top + 4), mc.Mat('#c8862a', hi='#eab050', lo='#8a5418'), hi='tl', lo='rb')   # cinnamon
        c.part(mc.rows(x0 + 58, top - 7, x0 + 61, top + 4), mc.Mat('#e8e8ec', hi='#ffffff', lo='#a8a8b0'), hi='tl', lo='rb')   # cream
        c.rect(x0 + 59, top - 9, x0 + 60, top - 8, rgb('#c83a32'))
        # the slate menu on its little easel
        c.part(mc.rows(x1 - 24, top - 12, x1 - 4, top + 3), mc.Mat('#2a2e2a', hi='#4a524a', lo='#161a16'), hi='tl', lo='rb')
        c.rect(x1 - 24, top - 12, x1 - 4, top - 12, art.PINE.base)
        c.ascii(['.###..', '#...##', '#...#.#', '#...##', '.###..'], {'#': rgb('#e8e8dc')}, ox=x1 - 21, oy=top - 10)   # a mug in chalk
        c.rect(x1 - 13, top - 9, x1 - 7, top - 9, rgb('#a8aca4')); c.rect(x1 - 13, top - 7, x1 - 9, top - 7, rgb('#a8aca4'))
        c.px(x1 - 19, top - 11, rgb('#e8e8dc')); c.px(x1 - 17, top - 11, rgb('#e8e8dc'))                                  # its steam
        c.rect(x1 - 18, top - 2, x1 - 7, top - 2, rgb('#a8aca4'))
        c.rect(x1 - 18, top, x1 - 9, top, rgb('#a8aca4'))
    put(things, over=foot)
    L['spots'] = [['fridge', x0, top - 26, x1 - x0 + 1, foot - top + 26]]
    T['bar'] = [x0, top - 26, x1 - x0 + 1, foot - top + 26]
    # the pendant lamps over the bar, on long cords from the beams
    py_ = top - 30
    # their cords: a short drop, fading up into the dark over the bar (not run down the moose and the skis)
    for px in (430, 490):
        for y in range(py_ - 10, py_):
            if y > py_ - 4 or (y + px) % 2 == 0:
                mc.base.px(px, y, mix(mc.base.get(px, y), rgb('#2a2018'), 0.5 + 0.05 * (y - py_ + 10)))

    def pendants(c):
        for px in (430, 490):
            c.part([(py_, px - 2, px + 2), (py_ + 1, px - 4, px + 4), (py_ + 2, px - 6, px + 6), (py_ + 3, px - 7, px + 7), (py_ + 4, px - 7, px + 7)],
                   mc.Mat('#2a5a3a', hi='#4a8a5a', lo='#163a22'), hi='t', lo='b')
            c.rect(px - 6, py_ + 5, px + 6, py_ + 5, rgb('#fff2c8'))
            c.px(px - 1, py_ - 1, art.BRASS.hi); c.px(px, py_ - 1, art.BRASS.base)
    put(pendants, over=foot + 1)
    for px in (430, 490):
        mc.light(px, top + 2, 34, 22, '#ffd890', 0.26)
    T['pendants'] = [[430, py_ + 6], [490, py_ + 6]]
    # stools along its front: whoever sits faces the bar
    st = art.bar_stool()
    T['stools'] = []
    for sx in (416, 442, 468, 494):
        put(at(st, sx, foot + 22), shadow=True)
        mc.block(sx - 5, foot + 12, sx + 5, foot + 22)
        T['stools'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=foot + 14, ax=sx, ay=foot + 32, pose='back', flip=False, hit=[sx - 9, foot - 18, 18, 42]))


# ══════════ the front wall, cut low, and the doorway ══════════

def draw_front(mc, L, ctx):
    rgb, mix, shade, tint, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.hsh
    put, at = ctx['put'], ctx['at']
    T = L['things']
    a = mc.base.a
    y0, y1 = FRONT
    for y in range(y0, y1):
        for x in range(mc.W):
            if DOOR[0] <= x <= DOOR[1]:
                # the threshold: a worn oak sill, and a doormat
                if y < y0 + 3:
                    col = rgb('#8a5a32') if y == y0 else rgb('#6a4424')
                else:
                    col = rgb('#6a4a2a') if (x + y) % 2 else rgb('#5a3c20')
                    if DOOR[0] + 6 <= x <= DOOR[1] - 6 and y0 + 4 <= y <= y1 - 3:
                        col = rgb('#4a3a2a') if (x // 2 + y) % 2 else rgb('#3a2c1e')
                        if y in (y0 + 4, y1 - 3):
                            col = rgb('#2a1e14')
                a[y, x, :3] = col
                continue
            # the wall cut away at knee height: the sawn top of its logs (pale, their rings), then their faces
            # toward us, outside, in the cold light, snow banked along their foot
            if y < y0 + 5:
                u = (y - y0) / 4
                col = rgb('#e8c08a') if u < 0.2 else rgb('#d4a46a') if u < 0.6 else rgb('#b88850')
                if (x // 3 + y) % 4 == 0:
                    col = shade(col, 0.08)                                       # the saw's marks
                if y == y0 + 4:
                    col = rgb('#6a4424')
            else:
                col = log_px(mc, x, y, y0 + 5 + ((y - y0 - 5) // 5) * 5, 5, 40 + (y - y0 - 5) // 5)
                col = mix(shade(col, 0.1), (150, 170, 200), 0.12)
                sn = mc.noise(x, y, 5, 131) * 2 + (y - y1 + 3)
                if sn > 1.2:
                    col = art.snow(5 if sn > 2 else 3)
            a[y, x, :3] = col
    for x in range(mc.W):
        if not DOOR[0] <= x <= DOOR[1]:
            a[y1, x, :3] = rgb('#2a1a0e')
    # the door frame's posts, and the door itself standing open against the wall outside
    def posts(c):
        for px in (DOOR[0] - 4, DOOR[1] + 1):
            c.part(mc.rows(px, y0 - 8, px + 3, y1), art.OAK, hi='l', lo='r')
            c.part(mc.rows(px - 1, y0 - 10, px + 4, y0 - 8), art.OAK, hi='t', lo='b')
    put(posts, over=y1)
    mc.block(0, y0 - 2, DOOR[0] - 1, y1)
    mc.block(DOOR[1] + 1, y0 - 2, mc.W, y1)
    T['doorway'] = [DOOR[0], y0, DOOR[1] - DOOR[0] + 1, y1 - y0]
    # the coat tree just inside the door
    cs = art.coat_stand()
    put(at(cs, DOOR[0] - 22, y0 - 4), over=y0 - 4, shadow=True)
    mc.block(DOOR[0] - 30, y0 - 10, DOOR[0] - 14, y0 - 2)
    # a boot tray inside the door, snow melting off a pair of boots
    bx0 = DOOR[1] + 22

    def boots(c):
        c.part(mc.rows(bx0, y0 - 12, bx0 + 22, y0 - 6), mc.Mat('#2a2a30', hi='#4a4a54', lo='#141418'), hi='t', lo='b')
        for k, bx in enumerate((bx0 + 2, bx0 + 10)):
            c.part(mc.rows(bx, y0 - 20, bx + 5, y0 - 10) + mc.rows(bx, y0 - 9, bx + 7, y0 - 8), mc.Mat('#6a4a30', hi='#9a7448', lo='#3a2418'), hi='tl', lo='rb')
            c.rect(bx, y0 - 20, bx + 5, y0 - 19, art.snow(5))
            c.rect(bx + 1, y0 - 16, bx + 4, y0 - 16, rgb('#c83a32'))
    put(boots, over=y0 - 6)
    mc.block(bx0, y0 - 12, bx0 + 22, y0 - 6)
    # a bench along the inside of the wall, for boots on and off
    bench = mc.Mat('#8a5a32', hi='#b8844e', lo='#4a2c14')

    def bbench(c):
        x0_ = bx0 + 28
        c.part(mc.rows(x0_, y0 - 18, x0_ + 50, y0 - 14), bench, hi='t', lo='b')
        c.rect(x0_, y0 - 13, x0_ + 50, y0 - 12, bench.lo)
        for lx in (x0_ + 3, x0_ + 46):
            c.rect(lx, y0 - 11, lx + 1, y0 - 4, bench.lo)
        c.part(mc.rows(x0_ + 30, y0 - 22, x0_ + 40, y0 - 18), mc.Mat('#3a7a4a', hi='#6aaa7a', lo='#1e4a2a', pat=mc.weave(6, 0.1)), hi='t', lo='b', anchor=(0, 0))
    put(bbench, shadow=True)
    mc.block(bx0 + 28, y0 - 20, bx0 + 78, y0 - 4)
    T['bootBench'] = []
    for sx in (bx0 + 40, bx0 + 64):
        T['bootBench'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=y0 - 8, ax=sx, ay=y0 - 24, pose='back', flip=False, hit=[sx - 11, y0 - 40, 22, 36]))


# ══════════ the porch, the hot tub, the snowman ══════════

def draw_porch(mc, L, ctx):
    rgb, mix, shade, tint, hsh, noise = mc.rgb, mc.mix, mc.shade, mc.tint, mc.hsh, mc.noise
    put, at, at_tl = ctx['put'], ctx['at'], ctx['at_tl']
    T = L['things']
    a = mc.base.a
    x0, x1, y0, y1 = PORCH
    cx, cy, rx, ry = TUB
    # the deck: boards running across, snow swept off them but lying along the edges and in the corners
    D = [rgb(c) for c in ('#3a3430', '#5e544a', '#7a6e60', '#948676', '#aa9c8a')]
    for y in range(y0, y1 + 5):
        for x in range(x0, x1 + 1):
            if y > y1:
                # the deck's front: its rim joist, then the step down to the path
                col = rgb('#5a4a3a') if y < y1 + 3 else rgb('#2a221c')
                if y == y1 + 1:
                    col = rgb('#9a8a76')
                if x % 40 == 0:
                    col = rgb('#2a1e14')
                a[y, x, :3] = col
                continue
            r = (y - y0) % 6
            tone = 3 if r in (1, 2) else 2 if r < 5 else 1
            if r == 0:
                tone = 0
            if noise(x * 0.3, y * 2, 5, 140 + (y - y0) // 6) > 0.4:
                tone = max(1, tone - 1)
            col = D[tone]
            if (x + (y - y0) // 6 * 37) % 97 == 0:
                col = D[0]
            # snow along the far end and the edges, drifted
            sn = noise(x, y, 7, 141) * 3 + (6 - min(x - x0, x1 - x, 6)) * 0.9 + max(0, (y - y1 + 6)) * 0.5
            if x > 480:
                sn += (x - 480) * 0.12
            if sn > 3.5:
                col = art.snow(6 if sn > 5 else 5 if sn > 4.2 else 4)
            a[y, x, :3] = col
    # the steps down from the door to the path
    for y in range(y1 + 1, WALK[0] + 1):
        for x in range(DOOR[0] - 4, DOOR[1] + 5):
            k = (y - y1 - 1) % 3
            col = rgb('#aa9c8a') if k == 0 else rgb('#7a6e60') if k == 1 else rgb('#3a3430')
            if hsh(x, y, 142) % 9 == 0:
                col = art.snow(4)
            a[y, x, :3] = col
    # the deck in front of the yard on the left: its open end, lit
    for y in range(y0, y1 + 5):
        a[y, x0, :3] = rgb('#aa9c8a')
        a[y, x0 - 1, :3] = rgb('#2a1e14')
    # the hot tub, sunk in the deck: a cedar rim, water steaming (the page moves it), lit blue from inside
    WT = [rgb(c) for c in ('#1a5a7a', '#2a7090', '#3a88a8', '#56a2c0', '#7ec0d8', '#b8e2f0')]
    cedar = rgb('#a8643a')
    for y in range(int(cy - ry - 5), int(cy + ry + 6)):
        for x in range(int(cx - rx - 6), int(cx + rx + 7)):
            dx, dy = (x - cx) / rx, (y - cy) / ry
            d = (abs(dx) ** 3 + abs(dy) ** 3) ** (1 / 3)
            dr = (abs((x - cx) / (rx + 5)) ** 3 + abs((y - cy) / (ry + 4)) ** 3) ** (1 / 3)
            if d < 1:
                depth = 1 - d
                i = 1 + min(3, int(depth * 6))
                if dy < -0.55 and d > 0.8:
                    i = 0                                                         # the inside of the far rim, in shade
                if (x * 3 + y * 7) % 23 == 0 or hsh(x, y, 143) % 41 == 0:
                    i = min(5, i + 1)
                if abs(dx) < 0.25 and abs(dy) < 0.3:
                    i = 4                                                         # the underwater light
                a[y, x, :3] = WT[i]
            elif dr < 1:
                # the cedar rim, seen from above, its staves
                ang = math.atan2(y - cy, (x - cx) * ry / rx)
                stave = int((ang + math.pi) / (math.tau / 40)) % 2
                col = mix(cedar, rgb('#cc8a58'), 0.4) if stave else cedar
                if y < cy and abs(dx) < 1.0 and d < 1.08:
                    col = shade(col, 0.3)
                if y > cy and d < 1.1:
                    col = tint(col, 0.15)                                         # the near lip, lit
                if dr > 0.93:
                    col = shade(col, 0.4)
                a[y, x, :3] = col
    # steps up into it on its left, a rolled-up cover and towels on a rail on its right
    def tubkit(c):
        c.part(mc.rows(int(cx + rx + 6), int(cy - 12), int(cx + rx + 12), int(cy + 10)), mc.Mat('#4a5a6a', hi='#6a7a8a', lo='#2a3440'), hi='tl', lo='rb')
        for y in range(int(cy - 10), int(cy + 9), 4):
            c.rect(int(cx + rx + 6), y, int(cx + rx + 12), y, rgb('#3a4654'))
        art.snow_cap(c, int(cx + rx + 6), int(cx + rx + 12), lambda x: int(cy - 12), 1, seed=8)
        c.part(mc.rows(504, int(cy - 20), 516, int(cy - 18)), art.PINE, hi='t', lo='b')
        for lx in (504, 515):
            c.rect(lx, int(cy - 18), lx, int(cy + 2), art.PINE.lo)
        for k, col in enumerate(('#e8e0d0', '#2a6ad8', '#d83a3a')):
            tx = 505 + k * 4
            c.part(mc.rows(tx, int(cy - 18), tx + 3, int(cy - 6 - k * 2)), mc.Mat(col, hi=tint(rgb(col), 0.3), lo=shade(rgb(col), 0.3)), hi='l', lo='rb')
    put(tubkit, over=int(cy + 10))
    mc.block(int(cx + rx + 5), int(cy - 14), int(cx + rx + 13), int(cy + 10))
    mc.block(502, int(cy - 20), 518, int(cy + 2))
    T['tub'] = dict(c=[cx, cy, rx, ry], seats=[])
    for sx in (cx - 20, cx, cx + 20):
        T['tub']['seats'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=cy - 4, ax=sx, ay=cy + 4, pose='front', flip=False, hit=[sx - 10, cy - 30, 20, 30]))
    mc.light(cx, cy, rx + 6, ry + 6, '#7ec8f0', 0.28)
    # the porch bench under the window by the door, and the ski rack on the other side
    bench = mc.Mat('#7a5232', hi='#a8784a', lo='#4a2e18')

    def pbench(c):
        bx0 = 290
        c.part(mc.rows(bx0, y0 + 2, bx0 + 52, y0 + 6), bench, hi='t', lo='b')
        c.part(mc.rows(bx0, y0 + 10, bx0 + 52, y0 + 15), bench, hi='t', lo='b')
        c.rect(bx0, y0 + 12, bx0 + 52, y0 + 12, bench.lo)
        for lx in (bx0 + 2, bx0 + 49):
            c.rect(lx, y0 + 7, lx + 1, y0 + 9, bench.lo)
            c.rect(lx, y0 + 16, lx + 1, y0 + 20, bench.lo)
        c.part(mc.rows(bx0 + 30, y0 + 6, bx0 + 42, y0 + 9), mc.Mat('#c83a32', hi='#ee6a58', lo='#8a2018', pat=mc.weave(2, 0.08)), hi='t', lo='b', anchor=(0, 0))
    put(pbench, shadow=True)
    mc.block(290, y0, 342, y0 + 18)
    T['porchBench'] = []
    for sx in (304, 330):
        T['porchBench'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=y0 + 18, ax=sx, ay=y0 + 30, pose='front', flip=False, hit=[sx - 11, y0 - 10, 22, 30]))
    rack = art.outdoor_ski_rack()
    put(at(rack, 168, y0 + 18), over=y0 + 18, shadow=True)
    mc.block(145, y0 + 4, 191, y0 + 18)
    # the porch lamps either side of the door
    pl = art.porch_lamp()
    for lx in (DOOR[0] - 14, DOOR[1] + 14):
        put(at(pl, lx, y0 + 10), over=y0 + 10)
        mc.block(lx - 3, y0 + 6, lx + 3, y0 + 10)
        mc.light(lx, y0 - 26, 46, 34, '#ffd890', 0.3)
        mc.light(lx, y0 + 16, 40, 22, '#ffd890', 0.24)                    # (its pool on the porch boards)
    T['porchLamps'] = [[DOOR[0] - 14, y0 - 30], [DOOR[1] + 14, y0 - 30]]
    # a sign on the porch: THE LODGE, carved and painted, on two short posts
    def lsign(c):
        sx0, sy0 = 352, y0 + 4
        c.part(mc.rows(sx0, sy0, sx0 + 44, sy0 + 12), mc.Mat('#5a3a20', hi='#8a5c38', lo='#34200f'), hi='tl', lo='rb')
        art.tiny(c, sx0 + 4, sy0 + 4, 'THE LODGE', rgb('#f2d890'))
        art.snow_cap(c, sx0, sx0 + 44, lambda x: sy0, 2, seed=9)
        for px in (sx0 + 4, sx0 + 39):
            c.part(mc.rows(px, sy0 + 13, px + 2, sy0 + 20), art.OAK, hi='l', lo='r')
    put(lsign, over=y0 + 24, shadow=True)
    mc.block(354, y0 + 16, 396, y0 + 24)
    # the yard to the left: the snowman, a sled, a small fir, a lamp post by the path
    sm = art_snowman(mc)
    put(at(sm, 78, 272), over=272, shadow=True)
    ctx['shadow'](80, 272, 11, 2.5, 0.3, col=(40, 58, 110))
    mc.block(70, 266, 88, 272)
    T['snowman'] = [66, 240, 26, 34]
    sl = art.sled()
    put(at(sl, 98, 252))
    mc.block(84, 244, 112, 252)
    for (tx, ty, s) in ((14, 262, 0.55), (104, 276, 0.4)):
        tree = fir(mc, s, int(tx))
        put(at(tree, tx, ty), over=ty, shadow=True)
        mc.block(tx - 4, ty - 4, tx + 4, ty)


def art_snowman(mc):
    """A snowman in the yard, finished: three balls, coal eyes and buttons, a carrot, stick arms, a red scarf, a hat."""
    rgb, Mat, Cv, ellipse, rows, hsh = mc.rgb, mc.Mat, mc.Cv, mc.ellipse, mc.rows, mc.hsh
    c = Cv(30, 40)
    sn = Mat('#f4f8fc', hi='#ffffff', lo='#a8b8cc')
    cx = 15

    def ball(y, r):
        pts = c.part(ellipse(cx, y, r, r * 0.9), sn, hi='t', lo='rb')
        for (x, yy) in pts:
            if (x - cx) * 0.6 + (yy - y) * 0.7 > r * 0.45 and c.get(x, yy) == sn.base:
                c.px(x, yy, rgb('#d2dcea'))
    ball(31, 9)
    ball(18, 6.5)
    ball(9, 5)
    coal, carrot, stick = rgb('#16141c'), rgb('#f08a2e'), rgb('#5a3a26')
    c.px(cx - 2, 8, coal); c.px(cx + 2, 8, coal)
    for dx in (-2, -1, 0, 1, 2):
        c.px(cx + dx, 11 + (0 if abs(dx) == 2 else 1), coal)
    c.rect(cx, 9, cx + 4, 9, carrot)
    for k in range(7):
        c.px(cx - 7 - k, 16 - k // 2, stick); c.px(cx + 7 + k, 16 - k // 2, stick)
    for y in (16, 20, 27, 33):
        c.px(cx, y, coal)
    scarf = Mat('#2a6ad8', hi='#5a92f0', lo='#1a3a8a')
    c.part(rows(cx - 5, 13, cx + 5, 14), scarf, hi='t', lo='b')
    c.part(rows(cx + 2, 15, cx + 4, 21), scarf, hi='l', lo='rb')
    hat = Mat('#c83a32', hi='#ee6a58', lo='#8a2018')
    c.part(ellipse(cx, 4, 5, 3), hat, hi='t', lo='b')
    c.px(cx, 0, rgb('#ffffff')); c.px(cx + 1, 0, rgb('#e8e8ec'))
    c.rect(cx - 5, 5, cx + 5, 5, rgb('#f4f0e6'))
    return c


def fir(mc, scale, seed):
    """A young fir heavy with snow (smaller than the springs' pines, drawn the same way)."""
    rgb, Cv, hsh, noise = mc.rgb, mc.Cv, mc.hsh, mc.noise
    W, H = int(60 * scale), int(100 * scale)
    c = Cv(W, H)
    cx = W // 2
    for y in range(int(H * 0.82), H):
        for x in range(cx - 2, cx + 2):
            c.px(x, y, rgb('#8a6644') if x < cx - 1 else rgb('#3a2418') if x > cx else rgb('#5a3c28'))
    green = [rgb(x) for x in ('#0e2a24', '#143a2e', '#1c4c38', '#245c42', '#2f6e4c')]
    tiers = 5
    step = (H * 0.82 - 4) / tiers
    for tier in range(tiers):
        top = int(2 + tier * step)
        tall = int(step * 1.8)
        wide = (5 + tier * 5) * scale * 1.3
        for j in range(tall):
            half = 1 + wide * (j / max(1, tall - 1)) ** 0.85
            for x in range(int(round(cx - half)) - 1, int(round(cx + half)) + 2):
                u = (x - cx) / max(1, half)
                if abs(u) > 1.02:
                    continue
                y = top + j + int(round(abs(u) ** 2 * 2))
                if j >= tall - 2 and (x + tier + seed) % 4 < 2:
                    continue
                v = -u * 0.8 - (j / tall) * 0.9 + 0.5
                col = green[0] if j >= tall - 3 else green[4] if v > 1.0 else green[3] if v > 0.55 else green[2] if v > 0.05 else green[1]
                line_ = tall * (0.45 + 0.15 * (1 - abs(u))) + noise(x, tier * 31, 3, seed) * 2
                if j < line_:
                    s = -u * 0.9 + (0.4 if j < line_ - 3 else -0.4)
                    col = art.snow(6) if s > 0.7 else art.snow(5) if s > 0.05 else art.snow(4) if s > -0.6 else art.snow(3)
                    if j > line_ - 1.5:
                        col = art.snow(2)
                c.px(x, y, col)
    return c


# ══════════ the bus stop ══════════

def draw_stop(mc, L, ctx):
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, col=(40, 58, 110))
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 30, STOP[0] + 2, STOP[1])
    bus.route(L)
    mc.light(STOP[0] + 12, STOP[1] - 8, 40, 22, '#fff0c8', 0.3)
    T['stopLight'] = [STOP[0] + 12, STOP[1] - 14]


# ══════════ the antler chandelier, hanging over the middle of the room ══════════

def draw_chandelier(mc, L, ctx):
    put, at = ctx['put'], ctx['at']
    ch = art.antler_chandelier()
    cx = 292
    for y in range(0, 32):                                                  # its chain up to the beam
        mc.base.px(cx, y, mc.rgb('#4a4a54') if y % 3 == 0 else mc.rgb('#22222a'))
    put(at(ch, cx, 102), over=124)
    mc.light(cx, 140, 110, 60, '#ffe0a0', 0.22)
    L['things']['chandelier'] = [cx, 64]
