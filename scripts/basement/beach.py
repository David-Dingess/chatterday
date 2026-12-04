"""The beach: out on the bus. The sea along the top third (deep water, then turquoise shallows, then the surf on the wet
sand), dry sand through the middle with its ripples, footprints, shells, the wrack line of seaweed and driftwood, and
dunes with marram grass and a sand fence along the bottom. A boardwalk comes through the dunes from the pavement and
the bus stop at the bottom left; a second, narrower one on the right. A wooden pier walks out to sea on the right, lamps
along it and a bench at its end.

On the sand: the lifeguard's high chair (climb up and sit in it) with its flags, a rowing boat pulled up, two beach
umbrellas (loungers under one, towels under the other), the sandcastle's plot on the damp sand by the tide line with
its driftwood sign, the bonfire pit in a ring of driftwood logs (seats), a volleyball net on a roped court, a cooler, a
surfboard stuck in the sand and a rack of them for hire, tiki torches and the notice board.

What moves or changes is the page's (client/src/basement/beach.tsx) and the server's (server/basement/beach.ts): the
surf and the waves, the light on the water by the hour, gulls, the bonfire, the sandcastle (castle.png, a stage to a
cell), the volleyball. Always summer; the night is laid over it by the page. SHELL = False:
no basement, its own ground."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'The beach'
BLURB = 'Surf, a bonfire, beach volleyball'
ORDER = 1160
SHELL = False
VIGNETTE = 0.1
GROUND = (4, 40, 524, 302)                      # where feet may go: the sea's edge to the gutter (less what walk_blocks fences off)
EXTRA = {}


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


camp = _load('camp_art')
yard = _load('yard_art')
bus = _load('bus_art')
gk = _load('gokart_art')
art = _load('beach_art')

# the bottom of the picture, as at the go-kart track: the pavement riders wait on, its kerb, the road the bus runs along
WALK = (288, 300)
KERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333
STOP = (24, 295)                                # the foot of the bus stop's pole
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (40, 297): the bus stands over x -4..146

BOARDWALKS = ((52, 82), (404, 428))             # the boardwalks through the dunes (x from, to)
PIER = (472, 22, 502, 160)                      # the pier's deck: x0, y0 (its far end, out at sea), x1, y1 (where it meets the sand)
COURT = dict(x0=338, y0=136, x1=452, y1=238, net=187)     # the volleyball court's rope lines, and the net across it
FIRE = (214, 230)                               # the middle of the bonfire pit
CASTLE = (170, 140)                             # the sandcastle's foot (the middle of its front)
MOON_X = 300                                    # where the moon's path on the water is (the page draws it)


def shore(x):
    """Where the sea meets the wet sand (its still line: the page runs the surf up past it and back)."""
    return 98 + 3 * math.sin(x / 41.0) + 2 * math.sin(x / 17.0 + 1.3)


def wet(x):
    """Where the wet sand ends and the dry begins (the highest the waves have lately come)."""
    return shore(x) + 20 + 3 * math.sin(x / 29.0 + 0.5)


def dune(x):
    """The top of the dunes along the bottom."""
    return 262 + 3 * math.sin(x / 23.0) + 2 * math.sin(x / 9.0 + 0.7)


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    camp.setup(mc)
    yard.setup(mc)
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
                    base.px(x, y, mix(base.get(x, y), (60, 40, 30), k))

    def stand(cv, x, y, over=None, sh=True, block=True, k=0.3):
        """Something standing on the ground with the middle of its foot at (x, y): a shadow, and in the way."""
        if sh:
            shadow(x + 2, y + 1, cv.w * 0.45, 2.2, k, seed=x + y)
        put(at(cv, x, y), over=y if over is None else over)
        if block:
            mc.block(x - cv.w // 2 + 1, y - min(cv.h, 14) + 3, x + cv.w // 2 - 1, y)

    H_ = dict(put=put, at=at, shadow=shadow, stand=stand)
    draw_ground(mc, L)
    draw_pier(mc, L, H_)
    draw_bottom(mc, L, H_)
    draw_sand(mc, L, H_)
    walk_blocks(mc, L)
    seal_pockets(mc, L)
    T['busLane'] = BUS_LANE
    T['status'] = 'At the beach'
    T['bg'] = 'var(--beach-bg, #2a6a8a)'
    T['sea'] = dict(shore=[round(shore(x), 1) for x in range(W)], wet=[round(wet(x), 1) for x in range(W)], moon=MOON_X)


# ══════════════════════════ the ground: sea, surf, sand, dunes, pavement, road ══════════════════════════

def draw_ground(mc, L):
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = base.a
    a[..., 3] = 255
    # the water's colour by how far out it is (dots from the shore): sandy and clear at the edge, turquoise, then blue
    ramp = [(0, rgb('#9ad8c8')), (5, rgb('#62c6c4')), (16, rgb('#3caabb')), (34, rgb('#2a86aa')), (58, rgb('#22689a')), (90, rgb('#1b4c80'))]

    def water(d):
        for k in range(1, len(ramp)):
            if d <= ramp[k][0]:
                d0, c0 = ramp[k - 1]; d1, c1 = ramp[k]
                return mix(c0, c1, (d - d0) / (d1 - d0))
        return ramp[-1][1]
    sand = [rgb(c) for c in ('#c8ae78', '#d8c08a', '#e4cf9c', '#ecdbac', '#f4e6c0')]
    wets = [rgb(c) for c in ('#8a7048', '#9a7e54', '#a88c60', '#b89c70', '#c8ae84')]
    for x in range(W):
        s, wt, dn = shore(x), wet(x), dune(x)
        for y in range(0, H):
            if y < s:
                d = s - y
                col = water(d)
                # the swell: long crests across it, a little lighter on their tops and darker in the troughs, bending
                # with the bottom; finer chop on top; in the shallows the net of light the waves throw on the sand
                ph = (y + 3.0 * math.sin(x / 23.0) + 1.5 * math.sin(x / 7.3 + y / 11.0)) / (5.0 + d * 0.03)
                sw = math.sin(ph * 2 * math.pi)
                if sw > 0.86 and hsh(x // 3, y, 1) % 5:
                    col = tint(col, 0.1 + (0.06 if d > 30 else 0))
                elif sw < -0.7:
                    col = shade(col, 0.06)
                n = noise(x, y, 14, 2)
                col = tint(col, 0.04 * n) if n > 0 else shade(col, -0.05 * n)
                if 3 < d < 26:
                    cx_ = abs(math.sin(x / 4.1 + math.sin(y / 3.3)) * math.sin(y / 3.7 + math.sin(x / 5.3)))
                    if cx_ > 0.83:
                        col = tint(col, 0.13 * (1 - d / 30))            # the caustics
                if d > 14 and hsh(x, y, 3) % 61 == 0:
                    col = tint(col, 0.3)                                # a white fleck on a crest
                # foam: the line of it at the edge, lace behind it
                if d < 2.2:
                    col = mix(col, rgb('#f4fbf8'), 0.85 if hsh(x, y, 4) % 4 else 0.5)
                elif d < 6 and noise(x, y, 3, 5) > 0.35 - d * 0.04:
                    col = mix(col, rgb('#e8f6f4'), 0.55)
            elif y < wt:
                # the wet sand: dark and glossy, the sky shining in it near the water, bubble holes, the ripple of the
                # last wave's edge
                d = (y - s) / max(1, wt - s)
                k = 1 if d < 0.25 else 2 if d < 0.6 else 3 if d < 0.88 else 4
                n = noise(x, y, 8, 6)
                if n > 0.4 and k > 0:
                    k -= 1
                col = wets[k]
                if d < 0.45 and noise(x, y, 12, 7) > 0.15:
                    col = mix(col, rgb('#b8d4d8'), 0.22 * (1 - d / 0.45))   # the sky in the wet
                if hsh(x, y, 8) % 47 == 0:
                    col = shade(col, 0.3)                                # a bubble hole
                for lap in (0.32, 0.64):
                    if abs(d - lap - 0.04 * math.sin(x / 9.0 + lap * 10)) < 0.03:
                        col = tint(col, 0.12)                            # the lace a wave left, dried
            elif y < dn:
                # the dry sand: warm, fine, wind ripples across it (each lit on its windward face, shaded on the lee)
                u = y + 4.0 * math.sin(x / 16.0) + 2.0 * math.sin(x / 5.7 + y / 30.0)
                r = u % 7.0
                k = 2
                if r < 1.1:
                    k = 3
                elif r < 1.8:
                    k = 4 if hsh(x, y, 9) % 3 else 3
                elif r > 5.6:
                    k = 1
                lump = noise(x, y, 30, 10)
                if lump > 0.4 and k < 4:
                    k += 1
                elif lump < -0.45 and k > 0:
                    k -= 1
                col = sand[k]
                h = hsh(x, y, 11) % 100
                if h < 3:
                    col = shade(col, 0.1)
                elif h > 97:
                    col = tint(col, 0.2)                                 # a glint of quartz
                elif h == 50:
                    col = mix(col, rgb('#8a6a5a'), 0.4)                 # a dark grain
                if y - wt < 3:
                    col = mix(col, wets[4], 0.5 - (y - wt) * 0.15)
            else:
                col = (0, 0, 0)                                          # (the dunes: drawn below)
            a[y, x, :3] = col
    # the swimming area's limit: a rope of floats across the sea (yellow and white), sagging between them, each with
    # its lit top and its shadow on the water; a red marker buoy at each end
    for x in range(0, PIER[0] - 4):
        y = 38 + round(1.5 * math.sin(x / 9.0))
        a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), rgb('#e8e0c8'), 0.55)
        if x % 9 == 0:
            for (dx, dy, col) in ((0, -1, '#fff6c0'), (1, -1, '#f2c230'), (-1, 0, '#f2c230'), (0, 0, '#f2c230'), (1, 0, '#c89a20'), (2, 0, '#8a6a20'),
                                  (0, 1, '#a88a20'), (1, 1, '#6a5a2a')):
                xx = x + dx
                if 0 <= xx < W:
                    a[y + dy, xx, :3] = rgb(col) if (x // 9) % 2 else mix(rgb(col), (250, 250, 245), 0.75)
            a[y + 2, x + 1, :3] = shade(tuple(int(v) for v in a[y + 2, x + 1, :3]), 0.25)
    for bx in (6, PIER[0] - 10):
        for (dx, dy, col) in ((0, -4, '#ff8a7a'), (1, -4, '#e8343a'), (-1, -3, '#ff8a7a'), (0, -3, '#e8343a'), (1, -3, '#e8343a'), (2, -3, '#9a1414'),
                              (-1, -2, '#f4efe2'), (0, -2, '#f4efe2'), (1, -2, '#d8d0c0'), (2, -2, '#9a927e'), (-1, -1, '#e8343a'), (0, -1, '#e8343a'),
                              (1, -1, '#c8282c'), (2, -1, '#7a1010'), (0, 0, '#5a1010'), (1, 0, '#5a1010')):
            a[38 + dy, bx + dx, :3] = rgb(col)
        for dx in range(-2, 5):
            a[39, bx + dx, :3] = mix(tuple(int(v) for v in a[39, bx + dx, :3]), (240, 250, 248), 0.5)
    # a sailing dinghy far out, heeled over a little: a white sail lit on its left, the hull, its wake
    sx, sy = 150, 18
    for j in range(14):
        for i in range(0, 1 + j // 2):
            col = rgb('#ffffff') if i < j // 4 + 1 else rgb('#d8dce4')
            a[sy - 14 + j, sx + i - (j // 7), :3] = col
    for i in range(-1, 9):
        a[sy, sx + i, :3] = rgb('#c8282c') if i < 8 else rgb('#7a1414')
        a[sy + 1, sx + i, :3] = rgb('#7a1414')
    for i in range(10, 26):
        if i % 3:
            a[sy + 1 + (i > 18), sx + i - 4, :3] = mix(tuple(int(v) for v in a[sy + 1, sx + i - 4, :3]), (240, 250, 250), 0.45)
    draw_dunes(mc, L)
    draw_road(mc, L)
    draw_strand(mc, L)


def draw_strand(mc, L):
    """What lies on the sand: the wrack line of seaweed and bits of wood along the last high tide, shells, footprints
    from the boardwalks to the sea and along the water, a dog's paw prints, a gull's tracks, a dug hole, a dropped
    spade's mark."""
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = base.a

    def cur(x, y):
        return tuple(int(v) for v in a[y, x, :3])
    weed = [rgb(c) for c in ('#2a3a1a', '#3a4a22', '#4a5a2a', '#5a4a2a', '#6a5a30')]
    for x in range(2, W - 2):                                            # the wrack line
        y0 = wet(x) + 4 + 2 * math.sin(x / 13.0)
        if PIER[0] - 2 <= x <= PIER[2] + 2:
            continue
        if noise(x, 0, 18, 20) > -0.2:
            for j in range(1 + hsh(x, 1, 21) % 3):
                y = int(y0 + (hsh(x, j, 22) % 5) - 2)
                if hsh(x, j, 23) % 3:
                    a[y, x, :3] = weed[hsh(x, j, 24) % 5]
                    if hsh(x, j, 25) % 4 == 0:
                        a[y + 1, x, :3] = shade(cur(x, y + 1), 0.2)
    for k in range(26):                                                  # clumps of kelp, a bladder or two
        x = 8 + hsh(k, 1, 26) % (W - 16)
        if PIER[0] - 6 <= x <= PIER[2] + 6:
            continue
        y = int(wet(x) + 2 + hsh(k, 2, 26) % 6)
        ang = (hsh(k, 3, 26) % 628) / 100
        for i in range(8 + hsh(k, 4, 26) % 8):
            ang += ((hsh(k, i, 27) % 5) - 2) * 0.3
            xx, yy = int(x + i * math.cos(ang)), int(y + i * math.sin(ang) * 0.5)
            if 0 <= xx < W and 0 <= yy < H:
                a[yy, xx, :3] = weed[1 + (i % 3)]
                if i % 4 == 2:
                    a[yy, xx, :3] = rgb('#7a6a30')
    # shells and pebbles scattered over the sand
    shells = [('#f4ece0', '#c8b8a0'), ('#f2c0b0', '#c88a78'), ('#e8dcc8', '#a89878'), ('#d8d0e8', '#9a90b0'), ('#3a3a44', '#1a1a22')]
    for k in range(150):
        x = 6 + hsh(k, 1, 30) % (W - 12)
        y = int(wet(x) - 6 + hsh(k, 2, 30) % 140)
        if y >= dune(x) - 3 or (PIER[0] - 2 <= x <= PIER[2] + 2 and y < PIER[3] + 10):
            continue
        hi, lo = shells[hsh(k, 3, 30) % 5]
        a[y, x, :3] = rgb(hi)
        a[y, x + 1, :3] = rgb(lo)
        if hsh(k, 4, 30) % 2:
            a[y - 1, x, :3] = mix(rgb(hi), (255, 255, 255), 0.4)
        a[y + 1, x + 1, :3] = shade(cur(x + 1, y + 1), 0.18)

    def print_(x, y, k=0.2, w=2):
        for i in range(w):
            for j in range(2 if w > 1 else 1):
                xx, yy = int(x + i), int(y + j)
                if 0 <= xx < W and 0 <= yy < H:
                    a[yy, xx, :3] = shade(cur(xx, yy), k if j == 0 else k * 0.5)
        if 0 <= int(y) - 1 < H:
            a[int(y) - 1, int(x), :3] = tint(cur(int(x), int(y) - 1), 0.12)   # the sand kicked up behind it
    # footprints: from each boardwalk down to the water, wandering; and along the water's edge
    for (sx, sy, ex, ey, seed) in ((66, 252, 140, 128, 1), (70, 252, 30, 130, 2), (416, 252, 390, 122, 3), (160, 128, 300, 124, 4), (12, 122, 120, 126, 5)):
        n = int(math.hypot(ex - sx, ey - sy) / 5)
        for i in range(n):
            t = i / max(1, n)
            x = sx + (ex - sx) * t + 6 * math.sin(t * 5 + seed)
            y = sy + (ey - sy) * t + 2 * math.sin(t * 7 + seed)
            side = 1.6 if i % 2 else -1.6
            nx, ny = -(ey - sy), (ex - sx)
            ln = math.hypot(nx, ny) or 1
            px_, py_ = x + nx / ln * side, y + ny / ln * side * 0.6
            if COURT['x0'] - 4 < px_ < COURT['x1'] + 4 and COURT['y0'] - 4 < py_ < COURT['y1'] + 4:
                continue
            if 0 < px_ < W - 2 and 4 < py_ < H - 4 and py_ < dune(int(px_)) - 3:
                print_(px_, py_, 0.22 if py_ > wet(int(px_)) else 0.3)
    for i in range(30):                                                   # a dog's paw prints, zig-zagging
        x, y = 120 + i * 4 + 3 * math.sin(i), 150 + 10 * math.sin(i / 3.0) + (i % 2) * 2
        if not (COURT['x0'] - 4 < x < COURT['x1'] + 4) and not (150 < x < 230 and 120 < y < 150):
            a[int(y), int(x), :3] = shade(cur(int(x), int(y)), 0.18)
    for i in range(10):                                                   # a gull's tracks: little arrows
        x, y = 446 + i * 3, 128 + (i % 2) * 2
        for (dx, dy) in ((0, 0), (-1, -1), (1, -1), (0, 1)):
            a[y + dy, x + dx, :3] = shade(cur(x + dx, y + dy), 0.22)
    # the volleyball court's sand: churned up inside the ropes, deeper where feet land
    C = COURT
    for y in range(C['y0'] + 1, C['y1']):
        for x in range(C['x0'] + 1, C['x1']):
            n = noise(x, y, 6, 40)
            if n > 0.25:
                a[y, x, :3] = shade(cur(x, y), 0.07 + 0.05 * (n - 0.25))
            elif n < -0.4:
                a[y, x, :3] = tint(cur(x, y), 0.06)
            if hsh(x, y, 41) % 23 == 0:
                a[y, x, :3] = shade(cur(x, y), 0.18)


def draw_dunes(mc, L):
    """The dunes along the bottom: sand banked up in hummocks (each lit on its left, shaded down its right and at its
    foot), marram grass in clumps all over them, the sand fence along their seaward foot (grey slats wired together,
    leaning, half buried), the boardwalks through them."""
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = base.a
    sand = [rgb(c) for c in ('#a88a58', '#bea06a', '#d2b67e', '#e2c892', '#eed8a8')]
    bumps = [(x, 268 + (hsh(i, 1, 60) % 10), 14 + hsh(i, 2, 60) % 12) for i, x in enumerate(range(-8, W + 16, 22))]
    for x in range(W):
        dn = dune(x)
        for y in range(int(dn), WALK[0]):
            # the height of the dune here: the hummocks, smoothly
            h = 0
            slope = 0
            for (bx, by, br) in bumps:
                d = ((x - bx) / br) ** 2 + ((y - by) / (br * 0.6)) ** 2
                if d < 1:
                    v = (1 - d) ** 2
                    if v > h:
                        h = v
                        slope = (x - bx) / br + (y - by) / (br * 0.6) * 0.5
            k = 2 + (1 if slope < -0.25 else 0) + (1 if slope < -0.6 else 0) - (1 if slope > 0.3 else 0) - (1 if slope > 0.7 else 0)
            if h < 0.05:
                k = 1
            if y - dn < 2:
                k = min(4, k + 1)
            r = (y + 3 * math.sin(x / 9.0)) % 5
            if r < 0.8 and k < 4:
                k += 1
            n = hsh(x, y, 61) % 100
            col = sand[max(0, min(4, k))]
            if n < 4:
                col = shade(col, 0.1)
            if y >= WALK[0] - 3:
                col = shade(col, 0.18 + 0.06 * (y - WALK[0] + 3))           # where the dune meets the promenade's wall
            a[y, x, :3] = col
    # the promenade's low wall along the dunes' foot: pale concrete coping, lit along its top
    for x in range(W):
        a[WALK[0] - 2, x, :3] = rgb('#d8d4c8'); a[WALK[0] - 1, x, :3] = rgb('#b8b4a8')
        if x % 24 == 0:
            a[WALK[0] - 1, x, :3] = rgb('#8a867e')
    # marram grass in clumps over the dunes (not on the boardwalks)
    def on_walk(x):
        return any(b0 - 4 <= x <= b1 + 4 for b0, b1 in BOARDWALKS)
    t = mc.Cv(W, H)
    for k in range(120):
        x = 4 + hsh(k, 1, 62) % (W - 8)
        if on_walk(x):
            continue
        y = int(dune(x)) + 6 + hsh(k, 2, 62) % (WALK[0] - 8 - int(dune(x)) - 6)
        tuft = art.marram(seed=k, tall=9 + hsh(k, 3, 62) % 6, dark=0.12 if y > 278 else 0.0)
        t.paste(tuft, x - tuft.w // 2, y - tuft.h + 1)
        for dx in range(-4, 6):                                           # its shadow down and right
            xx, yy = x + dx, y + 1
            if 0 <= xx < W and yy < WALK[0] - 2:
                a[yy, xx, :3] = shade(tuple(int(v) for v in a[yy, xx, :3]), 0.14)
    m = t.a[..., 3] > 0
    a[m, :3] = t.a[m, :3]
    # the sand fence: weathered grey slats wired top and bottom, leaning seaward, half buried, along the dunes' foot
    slat = [rgb(c) for c in ('#5a5248', '#7a7064', '#9a9082', '#b8ae9e')]
    for x in range(2, W - 2):
        if on_walk(x):
            continue
        fy = int(dune(x)) + 4
        if (x // 3) % 2 == 0:
            ht = 9 + (hsh(x // 3, 1, 63) % 3) - (2 if hsh(x // 30, 2, 63) % 4 == 0 else 0)
            for j in range(ht):
                xx = x - j // 5
                c = slat[2] if x % 3 == 0 else slat[1]
                if j == ht - 1:
                    c = slat[3]
                if j < 2:
                    c = mix(c, rgb('#d2b67e'), 0.6)                     # buried at its foot
                a[fy - j, xx, :3] = c
            a[fy + 1, x + 1, :3] = shade(tuple(int(v) for v in a[fy + 1, x + 1, :3]), 0.25)
        for wy in (fy - 3, fy - 7):                                       # the wire
            if (x // 3) % 2 == 1:
                a[wy, x - (fy - wy) // 5, :3] = rgb('#4a4a50')
    # the boardwalks through the dunes: planks across, nailed, grey-brown and worn pale down the middle, sand blown on
    # their edges; a rope rail on posts each side
    plank = [rgb(c) for c in ('#6a5a44', '#8a7458', '#a48a6a', '#bca282')]
    for (b0, b1) in BOARDWALKS:
        y_top = int(min(dune(b0), dune(b1))) - 8
        for y in range(y_top, WALK[0]):
            for x in range(b0, b1 + 1):
                pr = (y - y_top) % 5
                k = 3 if pr == 0 else 0 if pr == 4 else 2
                if abs(x - (b0 + b1) / 2) < (b1 - b0) * 0.25 and k == 2 and hsh(x, y, 64) % 3:
                    k = 3                                                # worn pale down the middle
                c = plank[k]
                if (x - b0) % 14 == 0 or hsh((x - b0) // 14, (y - y_top) // 5, 65) % 9 == 0 and (x - b0) % 14 == 7:
                    c = plank[0]                                         # the joints
                if pr == 2 and (x - b0) in (2, b1 - b0 - 2):
                    c = rgb('#3a3030')                                   # nail heads
                if x in (b0, b1):
                    c = shade(c, 0.2)
                if (x - b0 < 4 or b1 - x < 4) and noise(x, y, 4, 66) > 0.2:
                    c = mix(c, rgb('#e2c892'), 0.7)                      # sand blown on its edges
                a[y, x, :3] = c
            for x in range(b0 - 4, b0):                                  # the dune's shade on its sides
                if 0 <= x:
                    a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.18 - 0.04 * (b0 - x))
            for x in range(b1 + 1, b1 + 4):
                if x < W:
                    a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.1)
        # its top end runs out onto the sand, buried in it
        for y in range(y_top - 4, y_top):
            for x in range(b0 + 2, b1 - 1):
                if hsh(x, y, 67) % 3 or y > y_top - 2:
                    a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), plank[2], 0.35)


def draw_road(mc, L):
    """The promenade's pavement, its kerb, and the road the bus comes along (as at the go-kart track and the court)."""
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = base.a
    pave = [rgb(c) for c in ('#c8bea8', '#d4cab4', '#ded4be', '#bab09a')]
    road_tar = [rgb(c) for c in ('#34353b', '#3c3d44', '#44454c', '#4c4d54', '#55565d')]
    for y in range(WALK[0], H):
        for x in range(W):
            if y <= WALK[1]:
                sx = (x + (11 if y > 294 else 0)) // 22
                col = pave[(hsh(sx, y // 6, 80) % 3)]
                if (x + (11 if y > 294 else 0)) % 22 == 0 or y == 294:
                    col = rgb('#9a917e')
                elif hsh(x, y, 81) % 11 == 0:
                    col = shade(col, 0.05)
                if noise(x, y, 6, 79) > 0.45:
                    col = mix(col, rgb('#e2c892'), 0.55)                  # sand blown over it
                if y == WALK[0]:
                    col = shade(col, 0.3)
                elif y == WALK[0] + 1:
                    col = shade(col, 0.12)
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
                col = rgb('#3a3936') if y == ROAD[0] else rgb('#c8b890') if y == ROAD[0] + 1 else rgb('#8e8b84')
                if hsh(x, y, 84) % 3 == 0:
                    col = rgb('#b8a880')                                 # sand in the gutter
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
                if noise(x, y, 5, 87) > 0.55 and y < ROAD[0] + 9:
                    col = mix(col, rgb('#b8a880'), 0.35)                  # sand blown into the road's edge
            a[y, x, :3] = col
    yel = rgb('#e8c43a')
    fx = EXIT['foot']['x']
    sx0, sx1 = max(2, fx - 38), fx + 106
    for x in range(sx0, sx1 + 1):                                         # the stop's box painted in the road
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
    for x in range(W):                                                    # the centre line, faded, beyond the stop
        if x > sx1 + 12 and (x // 10) % 2 == 0 and hsh(x, 1, 90) % 7:
            a[ROAD[1] - 1, x, :3] = mix(tuple(int(v) for v in a[ROAD[1] - 1, x, :3]), (230, 226, 210), 0.55)
    for kk in range(5):                                                   # cracks
        x, y = 160 + hsh(kk, 1, 92) % 360, ROAD[0] + 8 + hsh(kk, 2, 92) % 18
        ang = (hsh(kk, 3, 92) % 628) / 100
        for i in range(14 + hsh(kk, 4, 92) % 20):
            ang += ((hsh(kk, i, 93) % 7) - 3) * 0.18
            x += math.cos(ang); y += math.sin(ang) * 0.5
            if ROAD[0] + 5 < y < H and 0 <= x < W:
                a[round(y), round(x), :3] = rgb('#24252a')
    for gx_ in (240, 470):                                                # drains in the gutter
        for y in range(ROAD[0], ROAD[0] + 5):
            for x in range(gx_, gx_ + 14):
                edge = x in (gx_, gx_ + 13) or y in (ROAD[0], ROAD[0] + 4)
                a[y, x, :3] = rgb('#2a2b30') if edge else rgb('#56585e') if (x - gx_) % 2 else rgb('#16171b')
    for y in range(WALK[1] - 4, WALK[1] + 1):                             # the studded slabs where the bus's door opens
        for x in range(fx - 12, fx + 13):
            a[y, x, :3] = rgb('#c8a870') if (x + y) % 2 else rgb('#b0925c')
            if x in (fx - 12, fx + 12):
                a[y, x, :3] = rgb('#8f8b82')


# ══════════════════════════ the pier ══════════════════════════

def draw_pier(mc, L, H_):
    """A wooden pier on piles out over the water: its deck of planks across, worn pale where feet go, the piles
    showing under its edges with the water foaming round them and the deck's shadow on the sea; a rail of posts and a
    top rail along each side, lamps on posts, a life ring, a bench at the end looking out to sea, steps down to the
    sand at its foot."""
    put, at, shadow, stand = H_['put'], H_['at'], H_['shadow'], H_['stand']
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    T = L['things']
    a = base.a
    x0, y0, x1, y1 = PIER
    plank = [rgb(c) for c in ('#5a4632', '#7a6044', '#947a5a', '#ac9270', '#c4ac88')]
    # the deck's shadow on the water and the sand, thrown down and to the right
    for y in range(y0 + 3, y1 + 6):
        for x in range(x1 + 1, x1 + 7):
            if x < W:
                a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.32 - 0.04 * (x - x1))
    # the piles: pairs of dark posts under each edge every 16, with a ring of foam round each where it meets the sea
    for py in range(y0 + 10, y1 + 2, 16):
        for px_ in (x0 - 1, x1 - 1):
            for y in range(py, py + 8):
                for x in (px_, px_ + 1, px_ + 2):
                    if 0 <= x < W:
                        a[y, x, :3] = rgb('#2a2018') if x == px_ + 2 else rgb('#4a3a2a')
            if py + 8 < shore(px_):
                for (dx, dy) in ((-1, 8), (0, 9), (1, 9), (2, 9), (3, 8), (4, 8)):
                    xx = px_ + dx
                    if 0 <= xx < W:
                        a[py + dy, xx, :3] = mix(tuple(int(v) for v in a[py + dy, xx, :3]), (240, 250, 248), 0.6)
    # the deck
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            pr = (y - y0) % 4
            k = 4 if pr == 0 else 0 if pr == 3 else 2
            if abs(x - (x0 + x1) / 2) < 6 and k == 2 and hsh(x, y, 70) % 3:
                k = 3                                                    # worn pale where feet go
            if k == 2 and hsh(x // 6, y // 4, 71) % 5 == 0:
                k = 1                                                    # a darker board
            c = plank[k]
            if pr == 1 and (x - x0) in (2, x1 - x0 - 2):
                c = rgb('#2a2420')                                       # nail heads
            if x in (x0, x1):
                c = plank[0] if x == x1 else plank[3]
            a[y, x, :3] = c
    # steps down to the sand at its foot
    for k, y in enumerate(range(y1 + 1, y1 + 9)):
        for x in range(x0 + 2, x1 - 1):
            c = plank[3] if (y - y1) % 3 == 1 else plank[1]
            a[y, x, :3] = shade(c, 0.04 * k)
    # the rails: a post every 16 each side and a top rail between them (in the picture: the posts' tops and the rail
    # seen from above, the posts' faces toward us), its shadow on the deck
    rail = Mat('#8a6a4a', hi='#b08a62', lo='#4a3624')

    def rails(c):
        for rx in (x0, x1 - 2):
            c.part(mc.rows(rx, y0 - 6, rx + 2, y1 - 6), rail, hi='l', lo='r')
            for py in range(y0, y1 + 1, 16):
                c.part(mc.rows(rx, py - 9, rx + 2, py), rail, hi='tl', lo='rb')
                c.rect(rx, py - 9, rx + 2, py - 9, rail.hi)
        c.part(mc.rows(x0, y0 - 9, x1, y0 - 6), rail, hi='t', lo='b')     # across the end
    put(rails)
    for y in range(y0 - 5, y1 - 4):                                       # the left rail's shadow on the deck
        a[y, x0 + 3, :3] = shade(tuple(int(v) for v in a[y, x0 + 3, :3]), 0.2)
    # lamps on the left rail, a life ring on the right
    T['lamps'] = []
    for ly in (54, 118):
        lp = art.pier_lamp(30)
        put(at(lp, x0 + 1, ly), over=ly)
        T['lamps'].append([x0 + 1, ly - 26])
        mc.light(x0 + 6, ly - 12, 26, 18, '#ffe8a8', 0.24)
    lr = art.life_ring()
    put(lambda c: c.paste(lr, x1 - 6, 84))
    # the bench at the end, looking out to sea (its sitters face away from us)
    bn = art.bench_back(24)
    by = y0 + 22
    put(lambda c: c.paste(bn, (x0 + x1) // 2 - 12, by - 19), over=by + 1)
    mc.block((x0 + x1) // 2 - 12, by - 14, (x0 + x1) // 2 + 11, by)
    T['pierBench'] = []
    for dx in (-6, 6):
        sx = (x0 + x1) // 2 + dx
        T['pierBench'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=by - 4, ax=sx, ay=by + 14, pose='back', flip=False, hit=[sx - 6, by - 36, 12, 38]))
    T['pier'] = [x0, y0, x1, y1 + 8]


# ══════════════════════════ the bottom: the stop, the pavement ══════════════════════════

def draw_bottom(mc, L, H_):
    put, at, shadow, stand = H_['put'], H_['at'], H_['shadow'], H_['stand']
    rgb, Mat, Cv = mc.rgb, mc.Mat, mc.Cv
    T = L['things']
    # the bus stop, on the pavement at the bottom left, by the boardwalk
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=440)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 42, STOP[0] + 2, STOP[1])
    bus.route(L)
    # a bench to wait on and a bin, along the pavement clear of the bus; lamps along the promenade
    bn = gk.bench(40)
    bnx, bny = 470, 297
    shadow(bnx + 2, bny + 1, 20, 2, 0.3, seed=441)
    put(at(bn, bnx, bny))
    mc.block(bnx - 19, bny - 20, bnx + 19, bny)
    T['bench'] = []
    for dx in (-9, 9):
        T['bench'].append(len(L['seats']))
        L['seats'].append(dict(x=bnx + dx, y=bny + 1, ax=bnx + dx, ay=bny - 26 if False else 292, pose='front', flip=False, hit=[bnx + dx - 9, bny - 26, 18, 28]))
    stand(mc.bin_('#2f6a9a', True), 506, 296, k=0.3)
    for lx in (190, 330):
        lp = art.pier_lamp(40)
        shadow(lx + 2, 291, 3, 1.4, 0.3, seed=lx)
        put(at(lp, lx, 290), over=290)
        mc.block(lx - 1, 288, lx + 1, 289)
        T['lamps'].append([lx, 254])
        mc.light(lx, 262, 26, 18, '#ffe8a8', 0.22)


# ══════════════════════════ on the sand ══════════════════════════

def draw_sand(mc, L, H_):
    put, at, shadow, stand = H_['put'], H_['at'], H_['shadow'], H_['stand']
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    T = L['things']
    a = base.a

    # ══════════ the lifeguard's chair, with its flags, at the left by the water ══════════
    lc, (sx, sy) = art.lifeguard_chair()
    lx, ly = 54, 154
    for k in range(14):                                                     # its long shadow, down and right
        for j in range(-4, 5):
            x, y = lx + 6 + k, ly + 1 + k // 3 + j // 3
            if 0 <= x < W:
                a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), (60, 40, 30), 0.18)
    shadow(lx + 3, ly + 1, 19, 3, 0.3, seed=300)
    put(at(lc, lx, ly), over=ly)
    mc.block(lx - 19, ly - 30, lx + 19, ly)
    T['chair'] = dict(seat=len(L['seats']), box=[lx - lc.w // 2, ly - lc.h + 1, lc.w, 30])
    L['seats'].append(dict(x=lx - lc.w // 2 + sx, y=ly - lc.h + 1 + sy, ax=lx, ay=ly + 10, pose='back', flip=False, hit=[lx - 18, ly - lc.h + 1 - 30, 36, 60]))
    fp = art.flag_pole()
    stand(fp, 86, 146)
    put(at(art.flag_pole(('#f2c230', '#2f62d8'), 34), 22, 140), over=140)
    mc.block(18, 134, 26, 140)

    # ══════════ the rowing boat, pulled up the sand at the far left ══════════
    bt = art.rowing_boat()
    bx, byy = 38, 214
    shadow(bx + 4, byy - 2, 30, 5, 0.3, seed=301)
    put(at(bt, bx, byy), over=byy - 6)
    mc.block(bx - 28, byy - 22, bx + 28, byy - 4)
    T['boat'] = [bx - bt.w // 2, byy - bt.h + 1, bt.w, bt.h]
    oar = Cv(40, 6)                                                         # its other oar, left out on the sand
    ow = Mat('#e0b880', hi='#f8dcac', lo='#9a7448')
    art.line(oar, 9, 2, 39, 4, ow.base); art.line(oar, 9, 1, 39, 3, ow.hi)
    oar.part(mc.rows(0, 0, 9, 3), ow, hi='t', lo='b')
    put(lambda c: c.paste(oar, bx - 30, byy - 40), shadow=True)

    # ══════════ umbrella B over two towels, a bag, flip-flops ══════════
    ub, (ucx, ucy) = art.umbrella(('#2f9ad8', '#f4efe2'), pole=44)
    ux, uy = 104, 196
    tw1 = art.towel(('#e8506a', '#f4efe2', '#f2c230'), seed=1)
    tw2 = art.towel(('#2f62d8', '#7ac8e8', '#f4efe2'), seed=2)
    put(lambda c: c.paste(tw1, ux - 30, uy - 18), edge=True)
    put(lambda c: c.paste(tw2, ux + 12, uy - 18), edge=True)
    T['towels'] = []
    for tx in (ux - 21, ux + 21):
        T['towels'].append(len(L['seats']))
        L['seats'].append(dict(x=tx, y=uy + 2, ax=tx, ay=uy + 20, pose='front', flip=False, hit=[tx - 10, uy - 30, 20, 34]))
    shadow(ux + 8, uy + 4, 26, 7, 0.22, seed=302)                           # the umbrella's shade on the sand
    put(at(ub, ux, uy), over=uy + 10)
    mc.block(ux - 2, uy - 4, ux + 2, uy)
    stand(art.beach_bag('#e8a030'), ux + 46, uy - 2, k=0.25)
    put(lambda c: c.paste(art.flipflops('#2f9ad8'), ux - 26, uy + 3))
    put(lambda c: c.paste(art.flipflops('#e8506a'), ux + 20, uy + 4))

    # ══════════ umbrella A over two loungers ══════════
    ua, _ = art.umbrella(('#e8343a', '#f4efe2'), pole=46)
    uax, uay = 256, 190
    shadow(uax + 10, uay + 2, 30, 8, 0.2, seed=303)
    T['loungers'] = []
    for lxx in (uax - 18, uax + 18):
        lg = yard.lounger()
        shadow(lxx + 2, 206, 12, 3, 0.3, seed=lxx)
        put(at(lg, lxx, 206), over=206)
        mc.block(lxx - 11, 160, lxx + 11, 206)
        T['loungers'].append(len(L['seats']))
        L['seats'].append(dict(x=lxx, y=208, ax=lxx, ay=218, pose='front', flip=False, hit=[lxx - 11, 150, 22, 58]))
    put(at(ua, uax, uay), over=210)
    T['lift'] = -13
    stand(art.beach_ball(), 196, 194, k=0.2)

    # ══════════ the sandcastle's plot, its sign, a bucket and spade ══════════
    cx, cy = CASTLE
    for (y, x0, x1) in mc.ellipse(cx, cy - 4, 32, 9):                       # damp sand, patted flat and dug about
        for x in range(x0, x1 + 1):
            d = ((x - cx) / 32) ** 2 + ((y - cy + 4) / 9) ** 2
            if d < 1 and (d < 0.8 or hsh(x, y, 310) % 2):
                cur = tuple(int(v) for v in a[y, x, :3])
                a[y, x, :3] = mix(cur, rgb('#a88a5c'), 0.35 if d < 0.8 else 0.18)
                if hsh(x, y, 311) % 13 == 0:
                    a[y, x, :3] = shade(cur, 0.25)                            # finger marks, scoops
    mc.block(cx - 24, cy - 16, cx + 24, cy)
    T['castle'] = dict(foot=[cx, cy], box=[cx - 28, cy - 50, 56, 54], spot=[cx, cy + 12])
    sg, (wx, wy, ww, wh) = art.drift_sign(38, 40)
    sgx, sgy = 210, 150
    stand(sg, sgx, sgy, k=0.25)
    T['sign'] = [sgx - sg.w // 2 + wx, sgy - sg.h + 1 + wy, ww, wh]
    stand(art.bucket_spade('#f2c230'), cx - 36, cy + 8, k=0.2)
    stand(art.bucket_spade('#e8506a'), cx + 30, cy + 10, k=0.2)

    # ══════════ the bonfire: the pit in a ring of driftwood logs ══════════
    fx, fy = FIRE
    t = Cv(W, H)
    art.pit_ring(t, fx, fy)
    put(lambda c: c.paste(t, 0, 0), edge=False)
    mc.block(fx - 18, fy - 10, fx + 18, fy + 6)
    T['fire'] = [fx, fy]
    T['firebox'] = [fx - 20, fy - 40, 40, 50]
    T['ring'] = []
    # the far log (its sitters face us and the fire), the near log (they face away, to the fire), one each side
    for (lx0, ly0, w, pose, flip, seats) in ((fx - 24, fy - 16, 48, 'front', False, (fx - 11, fx + 11)), (fx - 24, fy + 18, 48, 'back', False, (fx - 11, fx + 11))):
        lg = art.drift_log(w, 9, seed=lx0 + ly0)
        shadow(lx0 + w // 2 + 2, ly0 + 9, w * 0.5, 2, 0.25, seed=lx0)
        if pose == 'back':
            put(lambda c, lg=lg, lx0=lx0, ly0=ly0: c.paste(lg, lx0, ly0), over=ly0 + 10)
        else:
            put(lambda c, lg=lg, lx0=lx0, ly0=ly0: c.paste(lg, lx0, ly0))
        mc.block(lx0, ly0 + 2, lx0 + w - 1, ly0 + 8)
        for sx_ in seats:
            T['ring'].append(len(L['seats']))
            if pose == 'front':
                L['seats'].append(dict(x=sx_, y=ly0 + 8, ax=sx_, ay=ly0 - 10, pose='front', flip=False, hit=[sx_ - 11, ly0 - 32, 22, 42]))
            else:
                L['seats'].append(dict(x=sx_, y=ly0 + 6, ax=sx_ + (-24 if sx_ < fx else 24), ay=ly0 + 6, pose='back', flip=False, hit=[sx_ - 11, ly0 - 30, 22, 40]))
    for (lx0, faces_right) in ((fx - 38, True), (fx + 30, False)):
        lg = art.stump(16, 11, seed=lx0)
        shadow(lx0 + 10, fy + 9, 9, 2, 0.28, seed=lx0)
        put(lambda c, lg=lg, lx0=lx0: c.paste(lg, lx0 - 2, fy - 4), over=fy + 8)
        mc.block(lx0 - 1, fy - 2, lx0 + 12, fy + 8)
        sx_ = lx0 + 5
        T['ring'].append(len(L['seats']))
        L['seats'].append(dict(x=sx_ + (2 if faces_right else -2), y=fy + 6, ax=sx_ + (-16 if faces_right else 16), ay=fy + 6, pose='side', flip=faces_right, hit=[sx_ - 10, fy - 30, 20, 40]))
    T['woodFrom'] = [fx - 60, fy + 10]
    # a pile of driftwood gathered for it
    pile = Cv(30, 16)
    for k, (x0, y0, x1, y1) in enumerate(((0, 12, 26, 9), (3, 9, 28, 13), (6, 6, 24, 10), (2, 13, 22, 14))):
        art.line(pile, x0, y0, x1, y1, rgb(art.DRIFT[2 + k % 2])); art.line(pile, x0, y0 + 1, x1, y1 + 1, rgb(art.DRIFT[1]))
        art.line(pile, x0, y0 - 1, x1, y1 - 1, rgb(art.DRIFT[4]))
    stand(pile, fx - 62, fy + 20, k=0.22)
    T['pile'] = [fx - 77, fy + 4, 30, 18]
    # the cooler, by the fire
    cl = art.cooler()
    stand(cl, fx + 56, fy + 22)
    L['spots'] = [['cooler', fx + 56 - cl.w // 2, fy + 22 - cl.h + 1, cl.w, cl.h]]
    T['cooler'] = [fx + 56, fy + 22]

    # ══════════ tiki torches round the fire and at the boardwalks ══════════
    T['torches'] = []
    for (tx, ty) in ((fx - 44, fy - 22), (40, 256), (392, 256), (440, 256), (318, 256)):
        tk = camp.tiki_torch()
        shadow(tx + 2, ty + 1, 3, 1.4, 0.3, seed=tx)
        put(at(tk, tx, ty), over=ty)
        mc.block(tx - 2, ty - 3, tx + 2, ty)
        fxx, fyy = tx - tk.w // 2 + tk.flame[0], ty - tk.h + 1 + tk.flame[1]
        T['torches'].append([fxx, fyy])
        mc.light(fxx, fyy + 6, 22, 16, '#ffa850', 0.2)

    # ══════════ the volleyball court: rope lines and stakes, the posts and the net ══════════
    C = COURT
    rope, rope_d = rgb('#3a7ad8'), rgb('#1f4a98')
    rope_l = rgb('#8ab8f0')
    for x in range(C['x0'], C['x1'] + 2):                                    # along: a lit top, the twist, a dark under-edge, its shadow
        for y in (C['y0'], C['y1']):
            a[y - 1, x, :3] = rope_l if (x // 2) % 2 else rope
            a[y, x, :3] = rope_d if (x // 2) % 2 == 0 else rope
            a[y + 1, x, :3] = rgb('#14305a')
            a[y + 2, x, :3] = shade(tuple(int(v) for v in a[y + 2, x, :3]), 0.22)
    for y in range(C['y0'] - 1, C['y1'] + 2):                                # down the sides
        for x in (C['x0'], C['x1']):
            a[y, x - 1, :3] = rope_l if (y // 2) % 2 else rope
            a[y, x, :3] = rope_d if (y // 2) % 2 == 0 else rope
            a[y, x + 1, :3] = rgb('#14305a')
            a[y, x + 2, :3] = shade(tuple(int(v) for v in a[y, x + 2, :3]), 0.2)
    for (kx, ky) in ((C['x0'], C['y0']), (C['x1'], C['y0']), (C['x0'], C['y1']), (C['x1'], C['y1'])):
        for dy in range(-2, 1):
            a[ky + dy, kx, :3] = rgb('#d8c8a0'); a[ky + dy, kx + 1, :3] = rgb('#8a7a5a')
    ny = C['net']
    p0, p1 = C['x0'] - 6, C['x1'] + 6
    NH, MESH = 26, 9                                                      # the band's height over the sand, and the mesh's depth
    for x in range(p0 + 2, p1 - 1):                                         # the net's shadow on the sand, down and right
        for k in range(MESH):
            sy, sx = ny + 3 + k // 3, x + 4 + (NH - MESH + k) // 4
            if 0 <= sx < W and (k % 2 == 0 or (x + k) % 2 == 0):
                a[sy, sx, :3] = shade(tuple(int(v) for v in a[sy, sx, :3]), 0.16)

    def band_y(x):
        return ny - NH

    def net(c):
        for x in range(p0 + 2, p1 - 1):
            by = band_y(x)
            for y in range(by + 2, by + MESH):
                if (x + y) % 4 == 0 or (x - y) % 4 == 0:
                    c.px(x, y, rgb('#2a2e3a') if (x + y) % 8 < 4 else rgb('#4a4e5a'))
            c.px(x, by, rgb('#ffffff')); c.px(x, by + 1, rgb('#d4dae2'))
            c.px(x, by + MESH, rgb('#d8dce4'))
        pm = Mat('#c8ccd2', hi='#f4f6f8', lo='#6a6e76')
        for px_ in (p0, p1):
            c.part(mc.rows(px_ - 1, ny - NH - 3, px_ + 1, ny), pm, hi='l', lo='r')
            c.rect(px_ - 1, ny - NH - 4, px_ + 1, ny - NH - 4, pm.hi)
            c.part(mc.rows(px_ - 2, ny - 14, px_ + 2, ny - 2), Mat('#2f62d8', hi='#6a96f6', lo='#1b3c94'), hi='l', lo='r')
        for (gx0, gx1) in ((p0, p0 - 10), (p1, p1 + 10)):                    # guy ropes pegged out
            art.line(c, gx0, ny - NH - 2, gx1, ny + 2, rgb('#d8c8a0'))
            c.rect(gx1 - 1, ny + 1, gx1 + 1, ny + 2, rgb('#6a4a2a'))
    put(net, over=ny + 1)
    mc.block(p0 - 12, ny - 3, p0 + 3, ny + 2); mc.block(p1 - 3, ny - 3, p1 + 12, ny + 2)
    mc.block(p0 + 4, ny - 1, p1 - 4, ny + 1)                                # (nobody walks through the net)
    T['court'] = dict(C, posts=[p0, p1], netH=NH, band=[[x, band_y(x)] for x in (p0 + 2, (p0 + p1) // 2, p1 - 2)])
    T['ball0'] = [C['x0'] + 16, C['y1'] - 10]

    # ══════════ the right: a surfboard stuck in the sand, the rack of them for hire ══════════
    stand(art.surfboard('#2f9ad8', '#f4efe2', 44), 462, 254, k=0.28)
    rk = art.board_rack()
    stand(rk, 494, 238, k=0.3)
    mc.block(494 - rk.w // 2 + 1, 238 - 30, 494 + rk.w // 2 - 1, 238)
    T['rack'] = [494 - rk.w // 2, 238 - rk.h + 1, rk.w, rk.h]

    # ══════════ the notice board at the top of the left boardwalk ══════════
    nb = art.notice_board()
    nbx, nby = 112, 258
    shadow(nbx + 4, nby + 1, 22, 2.5, 0.3, seed=330)
    put(at(nb, nbx, nby), over=nby)
    mc.block(nbx - 22, nby - 8, nbx + 22, nby)
    T['board'] = [nbx - nb.w // 2, nby - nb.h + 1, nb.w, nb.h]

    # ══════════ odds and ends: a spade left upright, a sun hat, driftwood ══════════
    for (x0, y0, w, seed) in ((330, 252, 30, 5), (150, 118, 22, 6), (6, 124, 26, 7)):
        lg = art.drift_log(w, 6, seed=seed, knots=1)
        put(lambda c, lg=lg, x0=x0, y0=y0: c.paste(lg, x0, y0))
        mc.block(x0, y0 + 2, x0 + w - 1, y0 + 6)

    # ══════════ where people stand about ══════════
    L['stands'] += [dict(x=150, y=176, face='up'), dict(x=200, y=170, face='up'), dict(x=100, y=130, face='up'), dict(x=290, y=130, face='up'),
                    dict(x=360, y=250, face='up'), dict(x=180, y=258, face='up'), dict(x=470, y=150, face='up'), dict(x=486, y=100, face='up'),
                    dict(x=240, y=296, face='up'), dict(x=400, y=296, face='up')]

    # ══════════ the pictures the page needs ══════════
    EXTRA['castle'] = art.castle_sheet().a
    EXTRA['fire'] = art.fire_sheet().a
    EXTRA['wood'] = art.wood_sheet().a
    EXTRA['ball'] = art.ball_sheet().a
    EXTRA['gull'] = art.gull_sheet().a
    T['sheets'] = dict(castle=[art.CW, art.CH, art.CN], fire=[art.FW, art.FH], wood=[art.PW, art.PH], ball=[art.BALL, art.BALL_N],
                       gull=[art.GULL_W, art.GULL_H, art.GULL_N])


def walk_blocks(mc, L):
    """Where feet may go: the sea (wading, then swimming, out to y 44), the wet and dry sand down to the dunes, the
    pier's deck, the two boardwalks and the pavement. The dunes are the grass's, the water right of the pier and the
    road the bus's. Everything else is blocked, exact to the cell (open_grid pads a block by 9 dots across, 1 above and
    4 below, which these allow for)."""
    W, H, CELL = mc.W, mc.H, mc.CELL
    x0, y0, x1, y1 = PIER
    regions = [(4, 44, x0 - 12, 258), (x0 - 12, y1 + 4, 524, 258), (x0 + 10, 44, x1 - 10, y1 + 8),
               (4, 286, 524, 302)]
    for b0, b1 in BOARDWALKS:
        regions.append((b0 + 2, 250, b1 - 2, 292))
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
    search over the grid): any free cell the search does not reach is blocked, that cell alone. The count is printed."""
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
    print('beach: %d free cells could not be walked to from the stop, and were blocked: %s' % (len(cut), [(c * CELL, r * CELL) for c, r in cut]))
