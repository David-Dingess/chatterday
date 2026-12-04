"""The front yard and the street: not a basement at all, but what is out of the house's front door, in the middle of the
near wall of the room upstairs. The house's front runs along the top with the door open in it (this fit-out's EXIT, which
the page treats as its stairs: the way back in), the porch lanterns either side, the stoop and its mat. Below it the
beds along the wall, the lawn with the red maple and three lawn chairs under it, the flamingo and the gnome, a
sprinkler on the hose from the tap by the wall, the stepping stones down to the mailbox; the drive down the left with
the car in it; then the pavement, the kerb and a two-lane street, the far pavement and its trees.

It is the hub of the outdoors: the bus stop at the kerb (scripts/basement/_bus_art.py fixes where) is where the whole
route starts, and the bus itself and the cars going by are the page's (client/src/basement/street.tsx). A portable
basketball hoop stands at the end of the drive, facing the street, with three spots chalked in the road to shoot from;
the ball, the net's swish and the game are the page's and the server's (server/basement/street.ts). The sprinkler's
water, the mailbox's flag and what is in it are theirs too.

door.png is the front door in the room upstairs, cut through the room's near (south) wall by the page (things['door']),
and doorview.png the stoop and the lawn seen through it (dimmed by the page at night).

Drawn with the yard's own tools from scripts/make-clubhouse.py, at the same scale as the room, in the five seasons.
SHELL = False tells scripts/make-basement.py to skip the basement's walls, stairs and concrete."""
import math

import numpy as np

TITLE = 'Front yard'
BLURB = 'The lawn, the street and the bus stop, out the front door'
ORDER = 997
SHELL = False
VIGNETTE = 0.12
GROUND = (8, 34, 520, 316)                       # where feet may go: x0, y0, x1, y1 (the street included: people play in it)
EXIT = dict(rect=[255, 0, 34, 30], foot=dict(x=271, y=34), face='up')
SEASONS = ('spring', 'fall', 'winter', 'snow')  # drawn once a season as well (scripts/basement/_seasons.py; summer is base.png)
SEASONAL_EXTRA = ('doorview',)                   # (the stoop and lawn seen through the door upstairs go with them)
EXTRA = {}

# rows of the picture, from the top
WALL_Y = 30                                      # the last row of the house's front; the ground starts under it
LAWN_Y1 = 191                                    # the lawn's last row
WALK = (192, 208)                                # the near pavement
KERB = (209, 212)                                # its kerb: the top (lit), then its face, to the street
ROAD = (213, 290)                                # the street, gutter to gutter
MID = 252                                        # the dashes down its middle
FAR_KERB = (291, 293)
FAR_WALK = (294, 307)
DRIVE = (12, 62)                                 # the drive's edges (x), from the house down to the street
DOOR = (255, 288)                                # the doorway (x)
STOOP = (249, 293, 31, 46)                       # the stoop: x0, x1, its top row, its last row
HOOP = (92, 207)                                 # the foot of the hoop's base (middle of its bottom row), at the kerb
SPOTS = ((92, 232, 'close'), (92, 262, 'free'), (124, 285, 'long'))   # where shooters stand, in the road
MAPLE = (178, 146)                               # the foot of the maple's trunk
SPRINKLER = (404, 120)                           # the middle of the sprinkler's foot
SPIGOT = (338, 25)                               # the tap on the wall the hose runs from
MAILBOX = (320, 191)                             # the foot of the mailbox's post
SHELTER = (440, 199)                             # the foot of the bus shelter (the middle of its bottom row): riders at
                                                 # bus.HOME_STOP (456, 206) stand on the pavement in front of its right end
CROSS = (386, 410)                               # the zebra crossing by the stop (x)
LANES = (242, 283)                               # where the wheels of the traffic run: westbound (to the left), eastbound
LAMPS = ((126, 206), (352, 302))                 # the street lamps' feet: one on this pavement, one on the far one
UP_DOOR = (257, 285)                             # the doorway in the room upstairs, in its near wall (x)

import importlib.util as _iu
import os as _os


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


camp = _load('camp_art')                          # the campsite's kit: bushes, the cooler
yard = _load('yard_art')                          # the backyard's: hydrangeas, bedding flowers, the flamingo and gnome
bus = _load('bus_art')                            # the bus, its stop and the shelter
art = _load('street_art')                         # this scene's own
S = _load('seasons')                              # what the season does to it


def path_at(k):
    """The middle of the k-th stepping stone (0 at the stoop, 7 at the pavement)."""
    t = k / 7
    return 271 + 32 * (t * t * (3 - 2 * t)) + (3 if k % 2 else -3) * (0.4 if k in (0, 7) else 1), 54 + k * 19.4


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    camp.setup(mc)
    yard.setup(mc)
    art.setup(mc)
    S.begin(mc)
    season = S.season(mc)
    snowy = season == 'snow'
    cold = season in ('winter', 'snow')
    G = mc.GREENS
    T = L['things']

    def put(draw, over=None, shadow=False, fine=None, snow=True):
        """mc.put / mc.put_over for a scene with no walls (outlined on a canvas one dot bigger all round, so what runs
        off one edge does not come back in at the other). Under snow, snow lies along its tops; `fine` (a bare tree's
        twigs) is laid on after the outline."""
        t = Cv(W, H)
        draw(t)
        a = mc.outline(np.pad(t.a, ((1, 1), (1, 1), (0, 0))))[1:-1, 1:-1]
        if snowy and snow:
            a = S.snow(mc, a)
        if fine:
            fine(a)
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
                    base.px(x, y, mix(base.get(x, y), (14, 30, 34), k))

    def stand(cv, x, y, over=None, sh=True, block=True, k=0.3):
        """Something standing on the ground with the middle of its foot at (x, y): a shadow, and in the way."""
        if sh:
            shadow(x + 2, y + 1, cv.w * 0.45, 2.2, k, seed=x + y)
        put(at(cv, x, y), over=y if over is None else over)
        if block:
            mc.block(x - cv.w // 2 + 1, y - 3, x + cv.w // 2 - 1, y)

    def plant(kind, x, y, var, over=None, red=False):
        t, sh, fine = S.tree(mc, kind, var)
        if red and season in ('summer', 'spring'):                         # a red-leaved maple, as the yard's out front
            S.turn(t.a, 3 if season == 'summer' else 356, 1.2, 0.84)
        if red and fine is None:
            light_crown(t, kind)
        shadow(x + 6, y + 2, sh * 0.8, sh * 0.3, 0.4 if fine is None else 0.2, seed=var)
        put(at(t, x, y), over=over, fine=fine and (lambda a: S.lay(mc, a, fine, x - t.w // 2, y - t.h + 1)))

    def light_crown(t, kind):
        """A crown lit from the top left, strongly, as the yard's trees are: the leaves' own light and dark kept, and over
        them a lift toward the top left of the head (its lit clusters brighter and warmer) and a fall into shade toward its
        bottom right. Only the leaves: the trunk is left as it is."""
        a = t.a.astype(np.float32)
        cx, cy, foot, tw, rx, ry = S.TRUNKS[kind]
        ys, xs = np.mgrid[0:t.h, 0:t.w].astype(np.float32)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        leaf = (a[..., 3] > 0) & ((r > g + 25) | (g > r + 10))                # (the reds, or the greens: not the bark)
        side = ((xs - cx) / rx) * 0.55 + ((ys - cy) / ry) * 0.85           # -1 top left .. 1 bottom right
        lum = (r + g + b) / 3
        mean = lum[leaf].mean() if leaf.any() else 0
        k = 1 + (lum - mean) / max(1, mean) * 1.7 - side * 0.3              # (more contrast in the clusters, and the light)
        out = a[..., :3] * k[..., None]
        warm = np.clip(-side + 0.1, 0, 1)[..., None] * np.array([84, 36, 0], np.float32)
        out = np.clip(out + warm * (lum > mean)[..., None], 0, 255)
        a[leaf, :3] = out[leaf]
        t.a[...] = a.astype(np.uint8)

    def heap(cv):
        """Snow lying thick on a thing left out (a chair's seat and arms, a table, the cooler's lid): two dots of it on
        each top, with its blue-grey lip under."""
        if not snowy:
            return cv
        a = cv.a
        solid = a[..., 3] > 0
        for x in range(cv.w):
            for y in range(cv.h):
                if solid[y, x] and (y == 0 or not solid[y - 1, x]):
                    for d, col in ((0, (255, 255, 255)), (1, (240, 245, 252)), (2, (196, 208, 224))):
                        if y + d < cv.h and solid[y + d, x]:
                            a[y + d, x, :3] = col
        return cv

    # ══════════ the ground ══════════
    tile = mc.grass_tile()
    concrete = [rgb(c) for c in ('#bdb9ae', '#c9c6bd', '#d4d1c8', '#aeaa9f', '#dedbd2')]
    asphalt = [rgb(c) for c in ('#3e4049', '#464852', '#4d4f59', '#555761', '#5e606a')]
    dash = rgb('#e0c45a')
    mulch = [rgb(c) for c in ('#5f3f2a', '#4d3222', '#7a5236', '#3e2818')]
    dx0, dx1 = DRIVE

    def slab(x, y, y0, every=20, off=0):
        """Pavement: poured slabs every `every` dots with a tooled joint, each slab a shade of its own, a broom finish."""
        jx, jy = (x + off) % every, y - y0
        if jx == 0:
            return rgb('#8f8b82')
        k = 1 + (hsh((x + off) // every, y0, 41) % 3) - 1
        col = concrete[1 + (hsh((x + off) // every, y0, 41) % 3 == 0) - (hsh((x + off) // every, y0, 42) % 4 == 0)]
        if jx == 1:
            col = tint(col, 0.1)
        elif jx == every - 1:
            col = shade(col, 0.06)
        if hsh(x, y, 43) % 11 == 0:
            col = shade(col, 0.05)                                         # the broom's lines and grit
        elif hsh(x, y, 44) % 17 == 0:
            col = tint(col, 0.06)
        del k
        return col

    for y in range(H):
        for x in range(W):
            if y <= LAWN_Y1 or y >= FAR_WALK[1] + 1:                       # the lawn, and the verge across the street
                i = tile[y % 32][x % 32]
                if y <= LAWN_Y1:
                    if ((x + y // 2) // 26) % 2 and i == 2 and (x + y) % 2:
                        i = 3                                              # mown in stripes
                    n = noise(x, y, 44, 3)
                    if n > 0.38 and i == 2 and (x * 3 + y) % 4 < 2:
                        i = 1
                    col = G[i]
                    if n < -0.55 and i >= 2 and (x + y * 3) % 5 < 2:
                        col = mc.DRY
                    if y >= LAWN_Y1 - 1:
                        col = shade(col, 0.12)                             # its edge, cut clean along the pavement
                else:
                    col = G[max(0, i - 1)] if noise(x, y, 30, 4) > 0.1 else G[i]
                base.px(x, y, col)
                continue
            base.px(x, y, (0, 0, 0))
    # the drive: concrete slabs from the house to the street, a joint every 40 rows, oil where the car stands
    for y in range(WALL_Y + 1, KERB[1] + 1):
        for x in range(dx0, dx1 + 1):
            col = concrete[2 if hsh(x // 26, (y - 31) // 40, 51) % 3 else 1]
            if (y - 31) % 40 == 0 or x == (dx0 + dx1) // 2 and (y - 31) % 40 > 1:
                col = rgb('#9a968c')
            elif (y - 31) % 40 == 1:
                col = tint(col, 0.08)
            elif hsh(x, y, 52) % 9 == 0:
                col = shade(col, 0.06)
            if x in (dx0, dx1):
                col = shade(col, 0.18) if x == dx1 else tint(col, 0.08)
            d = ((x - 37) / 13) ** 2 + ((y - 104) / 12) ** 2 + noise(x, y, 6, 53) * 0.5
            if d < 1:
                col = mix(col, rgb('#5a5650'), 0.35 * (1 - d))             # an oil stain, under the car's engine
            for tx in (dx0 + 9, dx1 - 9):                                  # tyre marks up it
                if abs(x - tx) <= 2 and hsh(x, y // 3, 54) % 3 == 0 and y > 120:
                    col = shade(col, 0.07)
            if y >= KERB[0]:                                              # its apron, down through the kerb to the gutter
                col = shade(col, 0.04 * (y - KERB[0] + 1))
            base.px(x, y, col)
    # the near pavement, the kerb, the street, the far kerb and pavement
    for y in range(WALK[0], FAR_WALK[1] + 1):
        for x in range(W):
            if dx0 <= x <= dx1 and y <= KERB[1]:
                continue                                                   # (the drive crosses the pavement)
            if y <= WALK[1]:
                col = slab(x, y, WALK[0])
                if y == WALK[0]:
                    col = shade(col, 0.22)                                 # the lawn's edge over it
                elif y == WALK[0] + 1:
                    col = shade(col, 0.08)
                elif y == WALK[1]:
                    col = shade(col, 0.1)
            elif y <= KERB[1]:
                col = rgb('#e6e3db') if y == KERB[0] else rgb('#d4d1c8') if y == KERB[0] + 1 else rgb('#9a968d') if y == KERB[0] + 2 else rgb('#7e7a72')
                if x % 48 == 0 and y > KERB[0]:
                    col = shade(col, 0.2)                                  # the joints between the kerbstones
            elif y <= ROAD[1]:
                if y <= ROAD[0] + 2 or y >= ROAD[1] - 2:                   # the gutters: a pan of smooth concrete
                    col = rgb('#8e8b84') if y in (ROAD[0] + 2, ROAD[1] - 2) else rgb('#a9a69e') if y in (ROAD[0] + 1, ROAD[1] - 1) else rgb('#5a5852')
                    if y == ROAD[0]:
                        col = rgb('#3a3936')                               # the kerb's shadow in the gutter
                    if x % 30 == 0:
                        col = shade(col, 0.15)
                else:
                    h = hsh(x, y, 60) % 100
                    k = 2 if h < 64 else 1 if h < 80 else 3 if h < 92 else 0 if h < 97 else 4
                    lump = noise(x, y, 22, 61)
                    if lump > 0.35 and k > 0:
                        k -= 1
                    elif lump < -0.4 and k < 4:
                        k += 1
                    col = asphalt[k]
                    for lane in LANES:                                     # the wheel tracks, worn darker and polished
                        for off in (-9, 9):
                            if abs(y - (lane - 6 + off // 3)) <= 1 and hsh(x // 2, y, 62) % 3:
                                col = shade(col, 0.08)
                    # the middle: yellow dashes, worn in places
                    if MID <= y <= MID + 1 and x % 40 < 22 and hsh(x, y, 63) % 9:
                        col = dash if y == MID else shade(dash, 0.18)
                base_col = col
                base.px(x, y, base_col)
                continue
            elif y <= FAR_KERB[1]:
                col = rgb('#7e7a72') if y == FAR_KERB[0] else rgb('#e6e3db') if y == FAR_KERB[0] + 1 else rgb('#d4d1c8')
            else:
                col = slab(x, y, FAR_WALK[0], 20, 7)
                if y == FAR_WALK[1]:
                    col = shade(col, 0.16)
            base.px(x, y, col)
    # patches in the street where it was dug up and filled: newer, blacker and smoother, its edges sealed with tar
    for k, (pcx, pcy, prx, pry) in enumerate(((176, 272, 26, 9), (458, 230, 16, 7), (500, 274, 12, 8))):
        for y in range(pcy - pry - 2, pcy + pry + 3):
            for x in range(pcx - prx - 3, pcx + prx + 4):
                d = max(abs(x - pcx) / prx, abs(y - pcy) / pry) + noise(x, y, 4, 66 + k) * 0.12
                if d > 1.04:
                    continue
                cur = base.get(x, y)
                if d > 0.95:
                    col = mix(cur, (36, 37, 42), 0.75) if hsh(x, y, 67) % 3 else cur          # the tar seal round it, broken
                elif MID <= y <= MID + 1 and x % 40 < 22:
                    col = mix(cur, (60, 60, 64), 0.4)                                        # (the dash painted over it, fresher)
                else:
                    col = shade(cur, 0.13 + 0.05 * noise(x, y, 5, 68 + k))                   # the same stone, newer and darker
                base.px(x, y, col)
    # cracks, sealed with tar: thin dark lines wandering across the lanes, forking now and then
    for k in range(9):
        x, y = 20 + hsh(k, 1, 69) % 490, ROAD[0] + 8 + hsh(k, 2, 69) % (ROAD[1] - ROAD[0] - 16)
        ang = (hsh(k, 3, 69) % 628) / 100
        for i in range(18 + hsh(k, 4, 69) % 26):
            ang += ((hsh(k, i, 70) % 7) - 3) * 0.18
            x += math.cos(ang); y += math.sin(ang) * 0.6
            if ROAD[0] + 4 < y < ROAD[1] - 4 and 0 <= x < W:
                base.px(round(x), round(y), rgb('#24252a'))
                if i % 9 == 4:
                    fx, fy = x, y
                    for j in range(5):
                        fx += math.cos(ang + 1.1); fy += math.sin(ang + 1.1) * 0.6
                        if ROAD[0] + 4 < fy < ROAD[1] - 4:
                            base.px(round(fx), round(fy), rgb('#2c2d33'))
    # oil dripped where cars stand and wait: dark soft stains in the middle of each lane
    for k, (ox_, oy_, orx, ory) in enumerate(((330, 238, 9, 3), (214, 281, 7, 2.5), (468, 236, 11, 3.5), (60, 280, 6, 2))):
        for y in range(int(oy_ - ory) - 1, int(oy_ + ory) + 2):
            for x in range(int(ox_ - orx) - 1, int(ox_ + orx) + 2):
                d = ((x - ox_) / orx) ** 2 + ((y - oy_) / ory) ** 2 + noise(x, y, 3, 75 + k) * 0.4
                if d < 1:
                    base.px(x, y, mix(base.get(x, y), (22, 20, 26), 0.45 * (1 - d) + 0.1))
                    if d < 0.2 and hsh(x, y, 79) % 5 == 0:
                        base.px(x, y, mix(base.get(x, y), (90, 70, 120), 0.3))        # (the sheen of oil)
    # the crossing by the bus stop: white bars across the road, worn where the wheels run; the kerbs dropped to it
    for y in range(ROAD[0] + 3, ROAD[1] - 2):
        if (y - ROAD[0] - 3) % 7 >= 4:
            continue
        for x in range(CROSS[0], CROSS[1] + 1):
            worn = any(abs(y - (ln - 6 + o)) <= 1 for ln in LANES for o in (-9, 9)) and hsh(x, y, 77) % 3 == 0
            if hsh(x, y, 78) % 9 == 0 or worn:
                continue
            col = rgb('#eceae2') if (y - ROAD[0] - 3) % 7 == 0 else rgb('#d8d6ce')
            if x in (CROSS[0], CROSS[1]):
                col = rgb('#bab8b0')
            base.px(x, y, col)
    for x in range(CROSS[0] - 2, CROSS[1] + 3):                           # the dropped kerbs, and their warning studs
        for y in (KERB[0], KERB[0] + 1, FAR_KERB[1], FAR_KERB[1] - 1):
            base.px(x, y, rgb('#b8b4aa') if (x + y) % 2 else rgb('#a8a49a'))
        if (x - CROSS[0]) % 3 == 0:
            base.px(x, WALK[1] - 1, rgb('#d8b040')); base.px(x, FAR_WALK[0] + 1, rgb('#d8b040'))
    # a manhole cover, iron, cast in a grid, its rim worn bright
    mh = (300, 270)
    for y, x0, x1 in mc.ellipse(mh[0], mh[1], 10, 4.2):
        for x in range(x0, x1 + 1):
            d = ((x - mh[0]) / 10) ** 2 + ((y - mh[1]) / 4.2) ** 2
            col = rgb('#6a6a6e') if d > 0.72 else rgb('#3a3a40') if (x + 2 * y) % 4 == 0 or (x - 2 * y) % 4 == 0 else rgb('#2c2c32')
            if d > 0.72 and y < mh[1]:
                col = rgb('#8a8a90')
            base.px(x, y, col)
    # the beds along the wall: bark mulch, edged in stones
    for x0, x1 in ((66, STOOP[0] - 3), (STOOP[1] + 3, 522)):
        for x in range(x0, x1 + 1):
            near = min(x - x0, x1 - x)
            front = 47 + round(1.6 * math.sin(x / 13.0)) - (3 - near if near < 3 else 0)
            for y in range(WALL_Y + 1, front + 1):
                base.px(x, y, mulch[hsh(x, y // 2, 70) % 4] if hsh(x, y, 71) % 23 else rgb('#8a6a46'))
            if x % 5 != 4:
                base.px(x, front + 1, rgb('#c4bfb6') if x % 10 < 5 else rgb('#a9a39a')); base.px(x, front + 2, rgb('#847e75'))
    # the stepping stones from the stoop to the pavement, the earth worn bare round each
    stone = Mat('#bdb7a8', hi='#dcd7ca', lo='#857f72')
    dirt = [rgb('#8a6a46'), rgb('#775a3a'), rgb('#a18358')]
    for k in range(8):
        cx, cy = path_at(k)
        for y in range(int(cy - 6), int(cy + 7)):
            for x in range(int(cx - 13), int(cx + 14)):
                d = ((x - cx) / 12) ** 2 + ((y - cy - 1) / 5.4) ** 2 + noise(x, y, 5, 80 + k) * 0.35
                if d < 0.85 or (d < 1 and hsh(x, y, 81) % 3 == 0):
                    base.px(x, y, dirt[hsh(x, y, 82) % 3])
        sp = mc.ellipse(cx, cy, 8 + (k % 2), 3.3)
        st = Cv(W, H)
        st.part(sp, stone, hi='tl', lo='rb')
        for y, x0, x1 in sp:                                               # pitted, a dark seam or two
            for x in range(x0 + 1, x1):
                if hsh(x, y, 83 + k) % 13 == 0:
                    st.px(x, y, shade(stone.base, 0.12))
        put(lambda c, st=st: c.paste(st, 0, 0), snow=False)
    # the lawn's own: clover, dandelions, a longer tuft here and there
    for k in range(260):
        x, y = 70 + hsh(k, 1, 90) % 450, 52 + hsh(k, 2, 90) % 136
        if not all(base.get(x + dx, y + dy) in G for dx, dy in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -2))):
            continue
        kind = hsh(k, 3, 90) % 10
        if cold:
            continue
        if kind < 3:
            base.px(x, y, rgb('#d4ecc0')); base.px(x + 1, y + 1, rgb('#d4ecc0'))
        elif kind < 5 and season != 'fall':
            base.px(x, y, rgb('#f6d21c')); base.px(x, y + 1, G[0])
        else:
            base.px(x - 1, y - 1, G[4]); base.px(x + 1, y - 2, G[4]); base.px(x, y, G[4]); base.px(x, y + 1, G[0])
    # fallen leaves on the grass in the fall (petals in the spring), and in the fall a drift of them in the gutters
    grass = set(G) | {mc.DRY}
    S.litter(mc, base, lambda x, y: base.get(x, y) in grass, seed=5)
    if season == 'fall':
        cols = [rgb(c) for c in ('#c8461c', '#e26a24', '#f29a3a', '#9c5a1e', '#a02c18')]
        for x in range(W):
            for y in list(range(ROAD[0] + 1, ROAD[0] + 5)) + list(range(ROAD[1] - 4, ROAD[1])):
                if hsh(x, y, 95) % 100 < (30 if noise(x, y, 14, 96) > 0 else 8):
                    base.px(x, y, cols[hsh(x, y, 97) % 5])
    if snowy:                                                              # the street ploughed: banks along the kerbs, slush in the gutters, the pavements shovelled to their edges
        for x in range(W):
            for y in range(ROAD[0], ROAD[0] + 7):
                if y - ROAD[0] < 4 + 2 * noise(x, y, 7, 98):
                    base.px(x, y, rgb('#f4f8fc') if y == ROAD[0] or hsh(x, y, 99) % 4 else rgb('#d6e0ee'))
            for y in range(ROAD[1] - 6, ROAD[1] + 1):
                if ROAD[1] - y < 4 + 2 * noise(x, y, 7, 100):
                    base.px(x, y, rgb('#e6eef7') if hsh(x, y, 101) % 4 else rgb('#c4d2e2'))
            for y in range(ROAD[0] + 7, ROAD[1] - 6):
                if x < 170:
                    continue                                               # (the court under the hoop, swept for a game)
                h = hsh(x, y, 102) % 100
                if h < 6 or (any(abs(y - (ln - 6 + o)) <= 2 for ln in LANES for o in (-3, 3)) and h < 2):
                    base.px(x, y, mix(base.get(x, y), (214, 224, 238), 0.55))
            for y in (WALK[0] + 1, WALK[0] + 2, WALK[1], FAR_WALK[0], FAR_WALK[1]):
                if hsh(x, y, 103) % 3:
                    base.px(x, y, rgb('#e6eef7'))

    # ══════════ chalk: the hopscotch on the pavement, the court in the street, the scoreboard on the drive ══════════
    chalk = [rgb('#f4f1e6'), rgb('#dcd8cc'), rgb('#f6c8d8'), rgb('#bfe0f4'), rgb('#f8e8a0')]

    def scuff(x, y, col, k=0):
        """A dot of chalk: rubbed thin here and there."""
        if hsh(x, y, 110 + k) % 11 == 0:
            return
        cur = base.get(x, y)
        if cur:
            base.px(x, y, mix(cur, col, 0.94 if hsh(x, y, 111) % 3 else 0.72))

    def chalk_line(x0, y0, x1, y1, col, k=0):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(int(n) + 1):
            scuff(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), col, k)

    def chalk_box(x0, y0, x1, y1, col, k=0):
        chalk_line(x0, y0, x1, y0, col, k); chalk_line(x0, y1, x1, y1, col, k)
        chalk_line(x0, y0, x0, y1, col, k); chalk_line(x1, y0, x1, y1, col, k)

    def chalk_digit(x, y, ch, col):
        glyphs = {'1': ['.x', 'xx', '.x', '.x', '.x'], '2': ['xx.', '..x', '.x.', 'x..', 'xxx'], '3': ['xx.', '..x', '.x.', '..x', 'xx.'],
                  '4': ['x.x', 'x.x', 'xxx', '..x', '..x'], '5': ['xxx', 'x..', 'xx.', '..x', 'xx.'], '6': ['.xx', 'x..', 'xxx', 'x.x', 'xxx'],
                  '7': ['xxx', '..x', '.x.', '.x.', '.x.'], '8': ['xxx', 'x.x', 'xxx', 'x.x', 'xxx']}
        for r, row in enumerate(glyphs[ch]):
            for i, b in enumerate(row):
                if b == 'x':
                    scuff(x + i, y + r, col, 3)

    if True:                                                               # (in the snow too: the pavement's shovelled)
        # hopscotch along the pavement, in pink and blue; a stone tossed on to the 4. (No numbers: in the paired squares
        # they ran out of their boxes and over the kerb, and were numbered wrong besides; 2026-11-24.)
        hx = 150
        hop = (rgb('#ff5a9a'), rgb('#3a9ae8'))
        cells = [(0, 1), (1, 2), (2, 3), ((3, 4),), (4, 5), ((5, 6),), (6, 7), (7, 8)]
        for k, cell in enumerate(cells):
            x0 = hx + k * 9
            col = hop[k % 2]
            if isinstance(cell[0], tuple):                                 # a pair, one over the other
                chalk_box(x0, WALK[0] + 2, x0 + 9, WALK[0] + 8, col, k); chalk_box(x0, WALK[0] + 8, x0 + 9, WALK[1] - 1, col, k)
            else:
                chalk_box(x0, WALK[0] + 4, x0 + 9, WALK[1] - 3, col, k)
        chalk_line(hx + 72, WALK[0] + 3, hx + 80, WALK[0] + 9, hop[0]); chalk_line(hx + 80, WALK[0] + 9, hx + 72, WALK[1] - 2, hop[0])   # the half-moon at the end
        base.px(hx + 33, WALK[0] + 12, rgb('#6a6a70')); base.px(hx + 34, WALK[0] + 12, rgb('#8a8a90')); base.px(hx + 33, WALK[0] + 13, rgb('#4a4a50'))   # the stone
        # the court chalked in the street under the hoop: the lane to the free-throw line, its circle, the long arc
        cx, ky = HOOP[0], ROAD[0] + 3
        for x0 in (cx - 13, cx + 13):
            chalk_line(x0, ky, x0, 256, chalk[0], 5)
        chalk_line(cx - 13, 256, cx + 13, 256, chalk[0], 5)
        for i in range(0, 361, 3):
            a = math.radians(i / 2)
            scuff(round(cx + 13 * math.cos(a)), round(256 + 6 * math.sin(a)), chalk[0], 6)
        for i in range(0, 721):
            a = math.radians(i / 4)
            x, y = round(cx + 66 * math.cos(a)), round(ky + 60 * math.sin(a))
            if x >= DRIVE[1] + 1 or y > ky + 16:
                scuff(x, y, chalk[1], 7)
        # rings round the three spots to shoot from, a different colour each
        for (sx, sy, _), col in zip(SPOTS, (chalk[3], chalk[0], chalk[4])):
            for i in range(0, 360, 6):
                a = math.radians(i)
                scuff(round(sx + 8 * math.cos(a)), round(sy + 1 + 3 * math.sin(a)), col, 8)
    # the scoreboard on the drive, under the car: a ball, and lines for the best streaks (the names are the page's)
    sb = (dx0 + 4, 140, dx1 - 4, 190)
    if True:                                                               # (in the snow too: the drive is shovelled)
        for i in range(0, 360, 30):
            a = math.radians(i)
            scuff(round(sb[2] - 5 + 3 * math.cos(a)), round(sb[1] + 5 + 3 * math.sin(a)), chalk[4], 9)
        chalk_line(sb[2] - 8, sb[1] + 5, sb[2] - 2, sb[1] + 5, chalk[4])
        chalk_line(sb[0] + 2, sb[1] + 11, sb[2], sb[1] + 11, chalk[0])
        for r in range(4):
            chalk_line(sb[0] + 3, sb[1] + 21 + r * 9, sb[2] - 1, sb[1] + 21 + r * 9, chalk[1])
    T['chalk'] = [sb[0] + 2, sb[1] + 13, sb[2] - sb[0], 36]

    # ══════════ the house's front, along the top ══════════
    siding = [rgb(c) for c in ('#4e5a6e', '#5e6b80', '#6c7a90', '#7e8ca2', '#93a1b6')]
    trim = Mat('#ece8dc', hi='#ffffff', lo='#aaa496')
    brick = [rgb(c) for c in ('#7a3a2a', '#8a4432', '#9a4e3a', '#a85a44')]
    dx_a, dx_b = DOOR
    shutter = Mat('#2f4a3e', hi='#4a6a5a', lo='#1a2c24')

    def house(c):
        for y in range(0, WALL_Y + 1):
            for x in range(W):
                if y <= 21:                                                # lap siding, a board every four rows
                    r = y % 4
                    col = siding[4] if r == 0 else siding[3] if r == 1 else siding[2] if r == 2 else siding[0]
                    if r in (1, 2) and hsh(x // 3, y, 120) % 11 == 0:
                        col = siding[2] if r == 1 else siding[1]           # the grain in the paint
                    if x % 96 == 40 and r != 3:
                        col = siding[1]                                    # where two boards butt
                elif y <= 23:                                              # the water table: a trim board along the foot
                    col = trim.hi if y == 22 else trim.base
                else:                                                      # the brick foundation, in courses
                    course = (y - 24) // 3
                    bx = (x + (course % 2) * 5) % 10
                    col = brick[hsh((x + (course % 2) * 5) // 10, course, 121) % 4]
                    if (y - 24) % 3 == 2 or bx == 0:
                        col = rgb('#b8b0a0')                               # the mortar
                    elif (y - 24) % 3 == 0:
                        col = tint(col, 0.08)
                    if y >= WALL_Y - 1:
                        col = shade(col, 0.3)
                c.px(x, y, col)
        c.rect(0, 24, W - 1, 24, shade(trim.base, 0.45))                   # the trim's shadow on the brick
        # the doorway: white casing either side, the door swung in against the left of the hall, the hall's lino
        # floor running back in, lit by the hall light, and an oak threshold
        c.part(mc.rows(dx_a - 5, 0, dx_a - 1, WALL_Y), trim, hi='l', lo='r')
        c.part(mc.rows(dx_b + 1, 0, dx_b + 5, WALL_Y), trim, hi='l', lo='r')
        lino = (rgb('#ece4d0'), rgb('#a8c8bc'), rgb('#b8b0a0'))
        for y in range(0, WALL_Y - 1):
            for x in range(dx_a, dx_b + 1):
                if y < 9:                                                  # the far side of the hall: the kitchen beyond, in shadow
                    col = rgb('#3a3448') if y < 7 else rgb('#2a2636')
                    if 270 <= x <= 284 and y < 6:
                        col = rgb('#c9ced6') if y == 0 or x in (270, 284) else rgb('#9aa0ac')     # the fridge, far off
                else:
                    sq = 3 + (y - 9) // 5                                  # the tiles, bigger as they come nearer
                    col = lino[((x - dx_a) // sq + (y - 9) // sq) % 2]
                    if (x - dx_a) % sq == 0 or (y - 9) % sq == 0:
                        col = lino[2]
                    col = mix(col, rgb('#ffd890'), 0.08)                   # the hall light on it
                    col = shade(col, 0.22 * (1 - (y - 9) / 20))            # (further in, darker)
                c.px(x, y, col)
        for x in range(dx_a, dx_b + 1):                                    # the shadow inside each jamb
            for y in range(0, WALL_Y - 1):
                if x - dx_a < 3 or dx_b - x < 2:
                    c.px(x, y, shade(c.get(x, y), 0.3 - 0.08 * min(x - dx_a, dx_b - x)))
        door = Mat('#a8282a', hi='#d84a42', lo='#6a1418')                  # the door, deep red, swung back into the hall
        for y in range(0, WALL_Y - 1):
            w = 7 - y // 8
            for x in range(dx_a, dx_a + w):
                col = door.hi if x == dx_a + w - 1 else door.base if (y % 9) not in (0, 8) else door.lo
                c.px(x, y, col)
        c.rect(dx_a + 4, 12, dx_a + 5, 13, rgb('#e2c36a'))                 # its brass knob
        c.part(mc.rows(dx_a, WALL_Y - 1, dx_b, WALL_Y), Mat('#9a6a44', hi='#c08a5a', lo='#6a4428'), hi='t', lo='b')   # the threshold
        # the porch lanterns either side of the door: black coach lanterns on brackets, the glass lit
        for lx in (dx_a - 14, dx_b + 9):
            c.rect(lx + 2, 13, lx + 3, 16, rgb('#22222a'))                 # the bracket
            c.part([(1, lx + 2, lx + 3), (2, lx + 1, lx + 4)] + mc.rows(lx, 3, lx + 5, 3), Mat('#2a2a32', hi='#55555f', lo='#121216'), hi='t', lo='b')
            c.part(mc.rows(lx, 4, lx + 5, 11), Mat('#2a2a32'), hi='', lo='')
            c.rect(lx + 1, 4, lx + 4, 10, rgb('#ffe2a0')); c.rect(lx + 1, 4, lx + 2, 7, rgb('#fff6d8')); c.px(lx + 4, 10, rgb('#e8b860'))
            c.rect(lx, 12, lx + 5, 12, rgb('#22222a'))
        # the house number, in brass, beside the door
        nx = dx_b + 16
        for x, y in ((nx, 15), (nx, 16), (nx, 17), (nx + 1, 17), (nx + 2, 15), (nx + 2, 16), (nx + 2, 17), (nx + 2, 18), (nx + 2, 19),
                     (nx + 4, 15), (nx + 5, 15), (nx + 6, 16), (nx + 5, 17), (nx + 4, 18), (nx + 4, 19), (nx + 5, 19), (nx + 6, 19)):
            if c.get(x + 1, y + 1) != rgb('#e2c36a'):
                c.px(x + 1, y + 1, shade(c.get(x + 1, y + 1) or siding[2], 0.3))       # its shadow on the siding
        for x, y in ((nx, 15), (nx, 16), (nx, 17), (nx + 1, 17), (nx + 2, 15), (nx + 2, 16), (nx + 2, 17), (nx + 2, 18), (nx + 2, 19),
                     (nx + 4, 15), (nx + 5, 15), (nx + 6, 16), (nx + 5, 17), (nx + 4, 18), (nx + 4, 19), (nx + 5, 19), (nx + 6, 19)):
            c.px(x, y, rgb('#e2c36a') if (x + y) % 3 else rgb('#f6e09a'))
        # windows: only the bottoms of them show (the roof is off the top). Each: white casing, the glass with the sky in
        # it and a curtain either side, the sill under it, and shutters
        def window(x0, x1, kind):
            c.part(mc.rows(x0 - 2, 0, x1 + 2, 14), trim, hi='l', lo='r')
            for y in range(0, 13):
                for x in range(x0, x1 + 1):
                    u = (x - x0) / (x1 - x0)
                    col = mix(rgb('#9fc4d8'), rgb('#5a7a94'), y / 14)
                    if (x - y * 1.4) % 23 < 3:
                        col = tint(col, 0.35)                              # a gleam across the glass
                    if kind == 'frost':
                        col = rgb('#d6e2ea') if (x + y) % 3 else rgb('#c4d2dc')
                    elif kind == 'cafe' and y >= 5:
                        col = rgb('#f2e6d0') if (x - x0) % 4 else rgb('#d8c8a8')         # a cafe curtain on its rod
                        if y == 5:
                            col = rgb('#b08a5a')
                    elif kind == 'drapes' and (u < 0.18 or u > 0.82):
                        col = rgb('#7a3a4a') if (x % 3) else rgb('#5a2a38')               # drapes pulled to the sides
                    c.px(x, y, col)
            if kind != 'frost':
                mid = (x0 + x1) // 2
                c.rect(mid, 0, mid + 1, 12, trim.base); c.rect(mid + 1, 0, mid + 1, 12, trim.lo)   # the muntin
            c.part(mc.rows(x0 - 4, 13, x1 + 4, 15), trim, hi='t', lo='b')  # the sill, sticking out
            c.rect(x0 - 3, 16, x1 + 3, 16, shade(siding[2], 0.35))         # its shadow on the siding
            if kind != 'frost':
                for sx in (x0 - 9, x1 + 4):                                # shutters, louvred
                    c.part(mc.rows(sx, 0, sx + 4, 15), shutter, hi='l', lo='r')
                    for y in range(1, 15, 2):
                        c.rect(sx + 1, y, sx + 3, y, shutter.lo)
        window(76, 94, 'frost')                                            # the bathroom
        window(170, 214, 'cafe')                                           # the kitchen
        window(352, 396, 'drapes')                                         # the den
        window(438, 482, 'drapes')
        # a box of flowers under the kitchen window
        c.part(mc.rows(166, 17, 218, 21), Mat('#8a5a3c', hi='#b07a52', lo='#5f3c27'), hi='t', lo='b')
        for x in range(167, 218):
            if not cold:
                col = ('#e8506a', '#ffd23a', '#f2efe6', '#b85ad8')[hsh(x, 1, 130) % 4]
                if hsh(x, 2, 130) % 3:
                    c.px(x, 15 + hsh(x, 3, 130) % 2, rgb(col))
                c.px(x, 16, rgb('#3f8a3c') if x % 2 else rgb('#5dae4f'))
            else:
                c.px(x, 16, rgb('#7a5a42') if x % 3 else rgb('#5a4232'))   # (stalks, in winter)
        # the electric meter by the drive, and a downspout
        c.part(mc.rows(110, 6, 119, 19), Mat('#a8adb4', hi='#dfe3e8', lo='#5f646b'), hi='tl', lo='rb')
        c.part(mc.ellipse(114.5, 10, 3, 3), Mat('#c8dce8', hi='#ffffff', lo='#7a9aaa'), hi='tl', lo='rb')
        c.px(114, 10, rgb('#2a2a30')); c.px(115, 9, rgb('#2a2a30'))
        c.rect(112, 16, 117, 17, rgb('#3a3d46'))
        c.rect(114, 20, 115, 23, rgb('#3a3d46'))                           # its conduit
        c.part(mc.rows(138, 0, 140, WALL_Y - 2), Mat('#e9e4d8', hi='#ffffff', lo='#a9a393'), hi='l', lo='r')
        c.part(mc.rows(136, WALL_Y - 3, 142, WALL_Y), Mat('#e9e4d8', hi='#ffffff', lo='#a9a393'), hi='t', lo='rb')    # its shoe
        # the outside tap, on the brick by the den: a copper pipe out of the wall on its flange, the brass tap, a red wheel
        # on top, the spout turned down with the hose's brass coupling screwed on
        sx, sy = SPIGOT
        cop = Mat('#c87a3a', hi='#f2a868', lo='#7a4220')
        brass = Mat('#c8a040', hi='#f6dc8a', lo='#7a5a12')
        c.part(mc.rows(sx - 7, sy - 5, sx - 5, sy - 1), Mat('#8a8e96', hi='#c3c7cc', lo='#4a4e56'), hi='tl', lo='rb')   # the flange
        c.part(mc.rows(sx - 5, sy - 4, sx - 1, sy - 2), cop, hi='t', lo='b')                          # the pipe
        c.part([(sy - 5, sx, sx + 3), (sy - 4, sx - 1, sx + 4)] + mc.rows(sx - 1, sy - 3, sx + 4, sy), brass, hi='tl', lo='rb')   # the tap
        c.rect(sx + 1, sy - 7, sx + 2, sy - 6, brass.lo)                                              # its stem
        c.part([(sy - 10, sx - 1, sx + 4), (sy - 9, sx - 2, sx + 5), (sy - 8, sx - 1, sx + 4)], Mat('#d8342c', hi='#ff6a4a', lo='#8a1a14'), hi='t', lo='b')   # the wheel
        c.px(sx + 1, sy - 9, rgb('#ffb0a0'))
        c.part(mc.rows(sx + 1, sy + 1, sx + 3, sy + 3), brass, hi='l', lo='r')                         # the spout and coupling
        c.rect(sx + 1, sy + 3, sx + 3, sy + 3, brass.hi)
    put(house, snow=False)
    for y in range(WALL_Y + 1, WALL_Y + 7):                                # the house's shadow on what is at its foot
        for x in range(W):
            if base.get(x, y) and not (dx_a <= x <= dx_b and y < WALL_Y + 3):
                base.px(x, y, mix(base.get(x, y), (14, 30, 34), 0.36 - 0.06 * (y - WALL_Y - 1)))
    if snowy:                                                              # snow on the sills and along the foundation
        for x in range(W):
            if base.get(x, 13) and base.get(x, 13) == rgb('#ffffff'):
                base.px(x, 13, rgb('#ffffff'))
    mc.block(0, 0, W - 1, WALL_Y - 2)
    mc.block(0, 0, dx_a - 4, WALL_Y)
    mc.block(dx_b + 4, 0, W - 1, WALL_Y)
    for lx in (dx_a - 12, dx_b + 11):
        mc.light(lx + 1, 9, 22, 18, '#ffcf80', 0.22)                        # the porch lanterns
    mc.light(271, 40, 40, 16, '#ffcf80', 0.16)                              # and their light on the stoop
    mc.light(271, 20, 16, 12, '#ffdca0', 0.2)                               # the hall light through the open door
    T['windows'] = [[170, 0, 45, 13], [352, 0, 45, 13], [438, 0, 45, 13], [76, 0, 19, 13]]
    T['lanterns'] = [[dx_a - 12, 7], [dx_b + 11, 7]]
    for x0, y0, w, h in T['windows']:
        mc.light(x0 + w // 2, 8, w // 2 + 10, 16, '#ffd890', 0.14)

    # ══════════ the stoop, its mat and the pots ══════════
    s0, s1, sy0, sy1 = STOOP
    stoop = Mat('#cfccc3', hi='#e6e3db', lo='#9a968d')

    def stoop_(c):
        c.part(mc.rows(s0, sy0, s1, sy0 + 8), stoop, hi='t', lo='')        # the top
        for x in range(s0 + 1, s1):
            if hsh(x, 1, 140) % 6 == 0:
                c.px(x, sy0 + 3 + hsh(x, 2, 140) % 4, shade(stoop.base, 0.06))
        c.rect(s0, sy0 + 9, s1, sy0 + 10, rgb('#a9a59c'))                  # the riser under its nose
        c.rect(s0, sy0 + 9, s1, sy0 + 9, rgb('#bcb8ae'))
        c.part(mc.rows(s0 - 2, sy0 + 11, s1 + 2, sy1 - 2), stoop, hi='t', lo='')    # the step down, wider
        c.rect(s0 - 2, sy1 - 1, s1 + 2, sy1, rgb('#8e8a82'))               # and its riser
        c.rect(s1, sy0, s1, sy0 + 10, stoop.lo); c.rect(s1 + 2, sy0 + 11, s1 + 2, sy1, stoop.lo)
        # the doormat: coir, a darker border and HI on it
        m0, m1 = 260, 282
        # (a row deeper, so HI has coir clear over and under it: it ran into the border, 2026-11-24)
        for y in range(sy0 + 1, sy0 + 8):
            for x in range(m0, m1 + 1):
                col = rgb('#b8884a') if (x + y) % 2 else rgb('#a87a40')
                if x in (m0, m1) or y in (sy0 + 1, sy0 + 7):
                    col = rgb('#6a4a28')
                c.px(x, y, col)
        for x, y in ((267, 3), (267, 4), (267, 5), (268, 4), (269, 3), (269, 4), (269, 5), (271, 3), (271, 4), (271, 5)):
            c.px(x, sy0 + y, rgb('#5a3a1c'))
    put(stoop_, shadow=True)
    shadow(s1 + 4, (sy0 + sy1) // 2 + 2, 3, 8, 0.3, seed=141)
    for px_, col in ((s0 + 3, '#e0444c'), (s1 - 3, '#f2c230')):           # a pot of flowers at each back corner
        pt = Cv(11, 14)
        if cold:
            pt.part(mc.ellipse(5, 6, 4, 2), Mat('#6a4a2a', hi='#8a6a42', lo='#4a321c'), hi='t', lo='b')
            for k in range(6):
                pt.px(2 + k, 3 + k % 3, rgb('#5a4232'))
        else:
            mc.clump(pt, 5, 4, 5, 4, mc.LEAF['box'], 240 + px_)
            for x, y in ((2, 2), (5, 1), (8, 3), (3, 5), (6, 4), (8, 6), (1, 5)):
                pt.px(x, y, rgb(col)); pt.px(x + 1, y, mix(rgb(col), (255, 255, 255), 0.4))
        pt.part(mc.rows(1, 8, 9, 9) + mc.rows(2, 10, 8, 13), Mat('#b9643c', hi='#dd8f63', lo='#7a3f26'), hi='t', lo='rb')
        stand(pt, px_, sy0 + 6, k=0.25)

    # ══════════ the beds along the wall ══════════
    for k, (kind, x, rest) in enumerate((('box', 76, 9), ('hyd', 100, '#7aa2e8'), ('cone', 124, 0), ('box', 146, 8), ('hyd', 172, '#ff9ac2'),
                                         ('box', 198, 9), ('azalea', 224, '#ff7fb0'), ('box', 312, 8), ('hyd', 364, '#b48ae6'), ('box', 388, 9),
                                         ('grass', 412, 0), ('hyd', 438, '#7aa2e8'), ('box', 464, 10), ('azalea', 488, '#fdfbf4'), ('cone', 512, 0))):
        y = 45 + (k % 2)
        if kind == 'hyd':
            cv = yard.hydrangea(seed=k, colour=rest)
        elif kind == 'box':
            cv = camp.bush(rest, seed=200 + k, evergreen=True)
        elif kind == 'azalea':
            cv = mc.shrub('azalea', 9, rest) if not cold else camp.bush(9, seed=210 + k, evergreen=True)
        elif kind == 'grass':
            cv = S.wither(mc, mc.shrub('grass'), k)
        else:
            cv = mc.shrub('cone')
        put(at(cv, x, y))
    for x0 in range(70, STOOP[0] - 20, 30):                                # bedding flowers along the front edge
        fl = yard.flowers(30, seed=x0)
        put(lambda c, fl=fl, x0=x0: c.paste(fl, x0, 39 + round(1.6 * math.sin(x0 / 13.0))), snow=False)
    for x0 in (STOOP[1] + 4,):
        fl = yard.flowers(26, seed=x0 + 3)
        put(lambda c, fl=fl, x0=x0: c.paste(fl, x0, 39 + round(1.6 * math.sin(x0 / 13.0))), snow=False)
    mc.block(66, WALL_Y, STOOP[0] - 3, 46)
    mc.block(STOOP[1] + 3, WALL_Y, W - 1, 46)

    # ══════════ the drive: the bins against the house, the car, the hoop at its foot ══════════
    for k, (bx, col, mark) in enumerate(((22, '#2f6a44', False), (38, '#2f5fa8', True))):
        stand(mc.bin_(col, mark), bx, 50, k=0.3)
    car = art.car_rear('#b8282a')
    shadow(39, 124, 23, 4, 0.42, seed=150)
    put(at(car, 37, 123), over=123)
    mc.block(16, 64, 58, 123)
    hp = art.hoop()
    hx0, hy0 = HOOP[0] - hp.w // 2, HOOP[1] - hp.h + 1
    shadow(HOOP[0] + 3, HOOP[1] + 1, 20, 3, 0.4, seed=151)
    put(at(hp, *HOOP), over=HOOP[1])
    mc.block(hx0 + 8, HOOP[1] - 12, hx0 + 41, HOOP[1])
    T['hoop'] = dict(rim=[hx0 + art.HOOP_RIM[0], hy0 + art.HOOP_RIM[1]], net=[hx0 + art.NET_AT[0], hy0 + art.NET_AT[1]],
                     board=[hx0 + 1, hy0, 48, 27], box=[hx0, hy0, hp.w, hp.h], ground=list(HOOP), spots=[])
    for sx, sy, kind in SPOTS:
        T['hoop']['spots'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=sy, ax=sx, ay=sy, pose='stand', flip=False, face='up', only=True, hit=[sx - 8, sy - 38, 16, 40]))

    # ══════════ the lawn: the maple, the lawn chairs and the lemonade under it, the flamingo, the gnome ══════════
    plant('maple', MAPLE[0], MAPLE[1], 7, over=MAPLE[1], red=True)
    mc.block(MAPLE[0] - 5, MAPLE[1] - 5, MAPLE[0] + 5, MAPLE[1])
    T['chairs'] = []
    for k, (cx, cy, web) in enumerate(((146, 170, ('#3f8a3c', '#f2efe6')), (180, 178, ('#2f62d8', '#f2efe6')), (214, 170, ('#e8506a', '#f6e6a0')))):
        ch = heap(art.lawn_chair(web))
        shadow(cx + 2, cy + 1, 12, 2.5, 0.32, seed=160 + k)
        put(at(ch, cx, cy + 1), shadow=False)
        mc.block(cx - 11, cy - 14, cx + 11, cy - 2)
        T['chairs'].append(len(L['seats']))
        L['seats'].append(dict(x=cx, y=cy, ax=cx, ay=cy + 14, pose='front', flip=False, hit=[cx - 12, cy - 30, 24, 32]))
    st = heap(art.side_table())
    stand(st, 198, 188, over=188)
    cl = heap(camp.cooler('#2f62d8'))
    stand(cl, 244, 178)
    L['spots'] = [['cooler', 244 - 14, 178 - 20, 28, 21]]
    stand(yard.flamingo(), 248, 112, sh=True, k=0.25)
    stand(yard.flamingo(), 262, 118, sh=True, k=0.25)                      # (a pair of them, as anybody's would be)
    stand(yard.gnome(), 304, 62, k=0.25)
    # a dogwood on the right of the lawn in a ring of mulch, the birdbath, and a bike left lying on the grass
    for y in range(146, 162):
        for x in range(478, 522):
            d = ((x - 500) / 20) ** 2 + ((y - 154) / 6.5) ** 2 + noise(x, y, 5, 77) * 0.2
            if d < 1:
                base.px(x, y, mulch[hsh(x, y // 2, 78) % 4] if d < 0.86 else rgb('#a9a39a'))
    plant('dogwood', 500, 156, 12, over=156)
    mc.block(494, 150, 506, 156)
    stand(yard.birdbath(), 452, 80)
    bk = art.bike()
    shadow(360, 176, 17, 4, 0.28, seed=79)
    put(at(bk, 358, 176))

    # ══════════ the hose from the tap to the sprinkler, and the sprinkler ══════════
    spx, spy = SPRINKLER
    # (it hangs from the tap down over the bed, lies coiled on the grass where it was left, and wanders off to the sprinkler;
    #  in winter the tap is shut off and the hose is put away: coiled up tight on the bed's edge under the tap)
    knots = [(SPIGOT[0] + 2, SPIGOT[1] + 4), (SPIGOT[0] + 3, 40), (SPIGOT[0] + 6, 52), (SPIGOT[0] + 14, 60), (SPIGOT[0] + 26, 62),
             (SPIGOT[0] + 30, 70), (SPIGOT[0] + 20, 76), (SPIGOT[0] + 9, 70), (SPIGOT[0] + 14, 62), (SPIGOT[0] + 27, 65),
             (SPIGOT[0] + 32, 73), (SPIGOT[0] + 22, 80), (SPIGOT[0] + 8, 74), (SPIGOT[0] + 18, 66), (SPIGOT[0] + 36, 72),
             (SPIGOT[0] + 44, 90), (SPIGOT[0] + 40, 104), (spx - 18, spy + 2), (spx - 11, spy - 1)]
    if cold:
        sx_, sy_ = SPIGOT[0] + 2, SPIGOT[1] + 4
        knots = [(sx_, sy_), (sx_, 40), (sx_ + 3, 47), (sx_ + 9, 50)]
    hose = []
    for i in range(len(knots) - 1):                                         # a Catmull-Rom curve through them
        p0, p1, p2, p3 = knots[max(0, i - 1)], knots[i], knots[i + 1], knots[min(len(knots) - 1, i + 2)]
        for j in range(16):
            t = j / 16
            hose.append(tuple(0.5 * ((2 * p1[q]) + (-p0[q] + p2[q]) * t + (2 * p0[q] - 5 * p1[q] + 4 * p2[q] - p3[q]) * t * t
                                     + (-p0[q] + 3 * p1[q] - 3 * p2[q] + p3[q]) * t ** 3) for q in (0, 1)))
    hose.append(knots[-1])

    def hose_(c):
        for (x0, y0), (x1, y1) in zip(hose, hose[1:]):
            n = max(abs(x1 - x0), abs(y1 - y0), 1)
            for i in range(int(n * 2) + 1):
                x, y = round(x0 + (x1 - x0) * i / (n * 2)), round(y0 + (y1 - y0) * i / (n * 2))
                c.px(x, y, rgb('#4ab85a')); c.px(x, y + 1, rgb('#2a7a3a'))
        if cold:                                                           # the coil: rings lying one inside the next
            cx_, cy_ = SPIGOT[0] + 4, 51
            for r in (11, 7.5, 4):
                for i in range(120):
                    a_ = i / 120 * 2 * math.pi
                    x, y = round(cx_ + r * math.cos(a_)), round(cy_ + r * 0.45 * math.sin(a_))
                    c.px(x, y, rgb('#4ab85a') if math.sin(a_) < 0.2 else rgb('#2a7a3a'))
    put(hose_, snow=False)
    for (x0, y0) in hose[::3]:                                             # its shadow on the grass
        if y0 > 47 and base.get(round(x0) + 1, round(y0) + 2):
            base.px(round(x0) + 1, round(y0) + 2, mix(base.get(round(x0) + 1, round(y0) + 2), (14, 30, 34), 0.25))
    sk = art.sprinkler() if not cold else art.bucket()                    # (in winter the sprinkler is put away: a bucket left upturned)
    stand(sk, spx, spy, block=False, k=0.25)
    mc.block(spx - 9, spy - 4, spx + 9, spy)
    T['sprinkler'] = [spx, spy - 4]
    T['spigot'] = [SPIGOT[0] - 9, SPIGOT[1] - 12, 18, 20]

    # ══════════ the mailbox at the foot of the path ══════════
    mb = art.mailbox()
    stand(mb, MAILBOX[0], MAILBOX[1], k=0.3)
    mx0, my0 = MAILBOX[0] - mb.w // 2, MAILBOX[1] - mb.h + 1
    T['mailbox'] = dict(box=[mx0 - 2, my0 - 4, mb.w + 4, mb.h + 4], flag=[mx0 + 15, my0 - 3], foot=[MAILBOX[0] - 14, MAILBOX[1] + 6])

    # ══════════ the street's own: the hydrant, the drain, the lamps ══════════
    stand(art.hydrant(), 362, 206, k=0.35)
    dr = art.drain()
    put(lambda c: c.paste(dr, 186, KERB[0] + 1), snow=False)
    T['lamps'] = []
    for k, (lx, ly) in enumerate(LAMPS):
        lp = art.streetlamp()
        shadow(lx + 2, ly + 1, 6, 2, 0.35, seed=170 + k)
        put(at(lp, lx, ly), over=ly)
        mc.block(lx - 3, ly - 3, lx + 3, ly)
        gx, gy = lx - lp.w // 2 + lp.globe[0], ly - lp.h + 1 + lp.globe[1]
        T['lamps'].append([gx, gy])
        mc.light(gx, gy, 14, 14, '#ffe2a8', 0.3)                           # the globe itself
        mc.light(lx + 4, ly + 6, 74, 34, '#ffd890', 0.2)                    # and the pool of light on the ground under it

    # ══════════ the bus stop: the shelter and its bench, the pole ══════════
    sh, seat = bus.shelter(mc)
    sx0, sy0_ = SHELTER[0] - sh.w // 2, SHELTER[1] - sh.h + 1
    shadow(SHELTER[0] + 3, SHELTER[1] + 1, 26, 3, 0.4, seed=180)
    put(at(sh, *SHELTER), over=SHELTER[1] - 2)
    mc.block(sx0 + 1, SHELTER[1] - 18, sx0 + sh.w - 2, SHELTER[1] - 3)
    T['bench'] = []
    for dx in (-18, 4):                                                    # two on the bench (the right of it is where riders wait)
        T['bench'].append(len(L['seats']))
        L['seats'].append(dict(x=SHELTER[0] + dx, y=SHELTER[1] + 2, ax=SHELTER[0] + dx, ay=SHELTER[1] + 9, pose='front', flip=False,
                               hit=[SHELTER[0] + dx - 10, sy0_ + seat[1] - 18, 20, 32]))
    mc.light(SHELTER[0], sy0_ + 20, 36, 28, '#f2f6ff', 0.2)                # the strip light under the shelter's roof
    T['lamps'].append([SHELTER[0], sy0_ + 12])
    pole = bus.stop(mc)
    px_, py_ = bus.HOME_POLE
    shadow(px_ + 2, py_ + 1, 4, 1.5, 0.35, seed=181)
    put(at(pole, px_, py_), over=py_)
    mc.block(px_ - 2, py_ - 2, px_ + 2, py_)
    T['busStop'] = dict(rect=[sx0, sy0_, px_ + 9 - sx0, py_ + 2 - sy0_], wait=list(bus.HOME_STOP))

    # ══════════ the kerb, to sit on ══════════
    T['kerb'] = []
    for kx in (262, 286):
        T['kerb'].append(len(L['seats']))
        L['seats'].append(dict(x=kx, y=ROAD[0] + 5, ax=kx, ay=WALK[0] + 9, pose='front', flip=False, hit=[kx - 10, ROAD[0] - 26, 20, 32]))
    # the stoop, to sit on
    T['step'] = []
    for sx in (STOOP[0] + 8, STOOP[1] - 8):
        T['step'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=STOOP[3] + 2, ax=sx, ay=STOOP[3] + 12, pose='front', flip=False, hit=[sx - 9, STOOP[2] + 2, 18, 18]))

    # ══════════ across the street: the neighbours' white picket fence, a hedge in front of it, trees in front of it all ══════════
    def pickets(c):
        y0, y1 = FAR_WALK[1] + 4, FAR_WALK[1] + 17
        pk = Mat('#ece8dc', hi='#ffffff', lo='#a9a393')
        c.rect(0, y0 + 4, W - 1, y0 + 5, pk.lo); c.rect(0, y0 + 10, W - 1, y0 + 11, pk.lo)       # the rails, behind
        for x in range(1, W, 6):
            c.part([(y0, x + 1, x + 1)] + mc.rows(x, y0 + 1, x + 2, y1), pk, hi='tl', lo='r')       # the pickets, pointed
    put(pickets)                                                           # (in the base: nobody walks behind it)
    for k, x in enumerate(range(2, 540, 21)):
        put(at(camp.bush(9 + hsh(k, 1, 190) % 3, seed=190 + k, evergreen=True), x, 330 + hsh(k, 2, 190) % 5), over=400)
    for k, (kind, x, y) in enumerate((('dogwood', 214, 350), ('maple', 296, 362), ('dogwood', 420, 348), ('birch', 500, 372), ('dogwood', 22, 352))):
        plant(kind, x, y, 30 + k, over=400)
    mc.block(0, FAR_WALK[1] + 8, W - 1, H - 1)

    # ══════════ where people stand about ══════════
    L['stands'] += [dict(x=110, y=96, face='right'), dict(x=232, y=140, face='left'), dict(x=330, y=110, face='down'), dict(x=440, y=90, face='down'),
                    dict(x=480, y=150, face='left'), dict(x=360, y=170, face='down'), dict(x=250, y=202, face='down'), dict(x=500, y=204, face='left'),
                    dict(x=160, y=300, face='up'), dict(x=440, y=300, face='up')]
    T['lanes'] = list(LANES)
    T['road'] = list(ROAD)
    T['stopX'] = bus.HOME_STOP[0] - (bus.DOOR[0] + bus.DOOR[2] // 2)      # where the bus's nose is when it stands at the stop (its doors at the riders)
    T['wet'] = [spx, spy + 6, 46, 30]
    T['status'] = 'Out front'
    T['bg'] = 'var(--street-bg, #2a4a2c)'

    # ══════════ the door in the room upstairs: drawn here, laid over the room's near wall by the page ══════════
    # The room's near (south) wall shows only its top: dark, its first row lit. The doorway is cut through it between
    # x 257 and 285 (where the mat is on the kitchen lino): white casing either side, the oak sill across the wall's
    # thickness, and beyond it the stoop and the lawn (doorview.png, dimmed by the page at night).
    u0, u1 = UP_DOOR
    FE = mc.FLOOR_END

    def up_door(c):
        oak = Mat('#8a5a3c', hi='#b07a52', lo='#5f3c27')
        for x0_, x1_ in ((u0 - 3, u0 - 1), (u1 + 1, u1 + 3)):              # the casing, either side
            c.part(mc.rows(x0_, FE + 1, x1_, H - 1), trim, hi='l', lo='r')
        c.rect(u0 - 1, FE + 1, u0 - 1, H - 1, rgb('#6a6658'))              # the jambs, in shadow
        c.rect(u1 + 1, FE + 1, u1 + 1, H - 1, rgb('#8a8676'))
        c.rect(u0, FE + 1, u1, FE + 2, oak.base)                           # the sill
        c.rect(u0, FE + 1, u1, FE + 1, oak.hi)
        for x in range(u0 + 5, u1, 6):
            c.px(x, FE + 2, oak.lo)

    def up_view(c):                                                        # the stoop and its mat, the lawn past it
        for y in range(FE + 3, H):
            for x in range(u0, u1 + 1):
                col = rgb('#cfccc3') if y < H - 1 else G[2]
                if y == FE + 3:
                    col = rgb('#8a877f')                                   # the sill's shadow on the stoop
                if y == H - 2:
                    col = rgb('#a9a59c')                                   # the stoop's nose, and the step down
                if y == H - 1 and x % 3 == 0:
                    col = G[1]
                c.px(x, y, col)
    up = Cv(W, H)
    up_door(up)
    view = Cv(W, H)
    up_view(view)
    both = np.maximum(up.a[..., 3], view.a[..., 3])
    ys, xs = np.nonzero(both)
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
    EXTRA['door'] = up.a[y0:y1 + 1, x0:x1 + 1].copy()
    EXTRA['doorview'] = view.a[y0:y1 + 1, x0:x1 + 1].copy()
    T['door'] = dict(at=[x0, y0, x1 - x0 + 1, y1 - y0 + 1], hit=[254, 316, 36, 18], foot=dict(x=271, y=322), side='south', say='Out the front door')

    # ══════════ the pictures the page needs ══════════
    EXTRA['bus'] = mc.outline(bus.bus(mc).a)
    EXTRA['cars'] = mc.outline(art.cars_sheet().a)
    EXTRA['ball'] = mc.outline(np.pad(art.ball_sheet().a, ((0, 0), (0, 0), (0, 0))))
    EXTRA['net'] = art.net_sheet().a
    EXTRA['flag'] = mc.outline(art.flag_sheet().a)
    T['sheets'] = dict(ball=art.BALL, net=[art.NET_W, art.NET_H], flag=[art.FLAG_W, art.FLAG_H], car=[art.CAR_W, art.CAR_H], cars=4, carLamp=art.CAR_LAMP, bus=[bus.BUS_W, bus.BUS_H], door=list(bus.DOOR), busLamp=bus.LAMP)
    S.end(mc)
