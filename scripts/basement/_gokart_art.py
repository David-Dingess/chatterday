"""The go-kart track's own kit, for scripts/basement/gokart.py (a file starting with _ is not a fit-out: the basement
script skips it). Each function returns a canvas of its own (mc.Cv) drawn in the house style, lit from the top left,
a lit edge and a shaded one on every part, the outline put on when it is placed; the karts are a sheet for the page.

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here.

The karts are modelled in the round (a little solid of dots: tyres, the tube frame, the side pods and nose cone, the
seat, the engine and the steering wheel; the driver is their own character, sat in by the page) and drawn from that at sixteen headings, so every
heading is the same kart lit the same way: seen from above and a little in front like everything else here (the
ground's depth at DEPTH of its length, heights at RISE), its colour in three tones and a lit edge, then outlined."""
import math

import numpy as np

mc = rgb = mix = shade = tint = Mat = Cv = rows = ellipse = hsh = noise = None


def setup(m):
    global mc, rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise
    mc = m
    rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise = m.rgb, m.mix, m.shade, m.tint, m.Mat, m.Cv, m.rows, m.ellipse, m.hsh, m.noise


def line(c, x0, y0, x1, y1, col, every=1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(0, int(n) + 1, every):
        c.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), col)


def tones(base, k=0.16):
    """Five tones of one colour, darkest first."""
    b = rgb(base) if isinstance(base, str) else base
    return [shade(b, 2.4 * k), shade(b, k), b, tint(b, k), tint(b, 2.2 * k)]


# ───────────────────────── the karts ─────────────────────────

KART_COLOURS = ['#d8282e', '#2f62d8', '#f2c230', '#2e9a48', '#f07a1e', '#8a46c8']     # red, blue, yellow, green, orange, purple
HEADINGS = 16
CELL_W, CELL_H = 48, 48                 # one frame of karts.png (a few clear dots round the kart at every heading)
ORIGIN = (24, 32)                       # where the kart's middle, on the ground, is in its frame
SCALE = 1.2                             # the model's dots to the ground's (a kart 34 long: the street's cars are 92)
DEPTH, RISE = 0.62, 0.86                # the ground's depth and heights, as drawn (seen from above and a little in front)

# what each dot of the model is made of: (tones' base, how glossy)
_MATS = dict(tyre='#2a2a32', tread='#3c3c46', hub='#c8ccd4', frame='#5a5e68', tray='#3a3d46', body=None, panel='#f4f4ee',
             seat='#24242c', engine='#b8bcc4', cap='#d83a2a', pipe='#d0d4dc', wheel='#22222a', suit='#2a3a5a', glove='#1c1c22',
             helmet=None, visor='#1a2638', stripe='#f4f4ee', number='#1a1a22', bumper=None)


def _model(step=0.5):
    """The kart as dots in the round: x forward, y to its right, z up, in the ground's dots; each a material name.
    driver: with somebody in it (a parked kart is empty)."""
    xs = np.arange(-15, 15.01, step)
    ys = np.arange(-10, 10.01, step)
    zs = np.arange(0, 20.01, step)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    out = {}

    def put(name, m):
        out[name] = out.get(name, np.zeros_like(m)) | m

    def box(x0, x1, y0, y1, z0, z1):
        return (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1) & (Z >= z0) & (Z <= z1)

    def wheel(cx, cy, cz, r, hw):
        rr = np.hypot(X - cx, Z - cz)
        side = np.abs(Y - cy) <= hw
        return side & (rr <= r), side & (rr <= r * 0.45) & (np.sign(Y - cy) * np.sign(cy) * (Y - cy) * np.sign(cy) >= hw - 0.6)

    # the four wheels: fat rears, narrower fronts, a hub on each outer face
    for cx, cy, cz, r, hw in ((-9.5, 7.6, 3.4, 3.4, 2.1), (-9.5, -7.6, 3.4, 3.4, 2.1), (9.0, 7.0, 3.0, 3.0, 1.5), (9.0, -7.0, 3.0, 3.0, 1.5)):
        t, _ = wheel(cx, cy, cz, r, hw)
        hub = t & (np.abs(Y - cy) >= hw - 0.6) & (np.sign(Y - cy) == np.sign(cy)) & (np.hypot(X - cx, Z - cz) <= r * 0.5)
        put('tyre', t & ~hub)
        put('hub', hub)
    # the tube frame and the floor tray
    for yy in (-4.0, 4.0):
        put('frame', (np.hypot(Y - yy, Z - 1.6) <= 0.8) & (X >= -12) & (X <= 11))
    for xx in (-9.5, 9.0):
        put('frame', (np.hypot(X - xx, Z - 3.2) <= 0.6) & (np.abs(Y) <= 6))           # the axles
    put('tray', box(-5, 8, -4, 4, 0.8, 1.6))
    # the side pods, the nose cone, the front panel, the rear bumper
    pods = (np.abs(Y) >= 4.6) & (np.abs(Y) <= 8.6) & (X >= -5.5) & (X <= 5.5) & (Z >= 1.2) & (Z <= 4.6 - np.clip(np.abs(Y) - 7.4, 0, 2))
    put('body', pods)
    put('panel', pods & (Z >= 3.6) & (np.abs(X) <= 2.6) & (np.abs(Y) >= 6))          # the number panels on the pods
    nose = (X >= 9.6) & (X <= 14.6) & (np.abs(Y) <= 6.2 - (X - 9.6) * 0.55) & (Z >= 1.0) & (Z <= 4.6 - (X - 9.6) * 0.32)
    put('body', nose)
    put('number', nose & (Z >= 3.4) & (np.abs(Y) <= 1.6) & (X >= 10.6) & (X <= 12.8))
    panel = (X >= 4.5) & (X <= 8.0) & (np.abs(Y) <= 3.4) & (Z >= 2.0) & (Z <= 2.0 + (8.0 - X) * 1.2) & (Z >= 2.0 + (8.0 - X) * 1.2 - 1.4)
    put('body', panel)
    put('bumper', box(-14.6, -12.6, -8.8, 8.8, 1.6, 4.4) & ~box(-14.6, -13.4, -6.5, 6.5, 2.6, 3.6))
    return X, Y, Z, out


def _driver(X, Y, Z, out, body_too=True):
    """The driver (body_too) or only the steering wheel: the page sits the driver's own character in the seat over it."""
    def put(name, m):
        out[name] = out.get(name, np.zeros_like(m)) | m

    def capsule(a, b, r):
        ax, ay, az = a
        bx, by, bz = b
        d = np.array([bx - ax, by - ay, bz - az], float)
        l2 = (d ** 2).sum()
        t = np.clip(((X - ax) * d[0] + (Y - ay) * d[1] + (Z - az) * d[2]) / l2, 0, 1)
        return np.sqrt((X - ax - t * d[0]) ** 2 + (Y - ay - t * d[1]) ** 2 + (Z - az - t * d[2]) ** 2) <= r

    for s in (-1, 1) if body_too else ():
        put('suit', capsule((-2.0, s * 1.9, 3.6), (7.2, s * 1.6, 4.2), 1.35))         # the legs, out to the pedals
        put('suit', capsule((-3.4, s * 3.6, 10.6), (0.8, s * 3.2, 7.4), 1.1))          # the arms, to the wheel
        put('glove', capsule((0.8, s * 3.2, 7.4), (2.0, s * 2.8, 8.2), 1.15))
    if body_too:
        body = ((X + 4.2) / 2.6) ** 2 + (Y / 3.9) ** 2 + ((Z - 8.6) / 4.6) ** 2 <= 1
        put('suit', body)
        head = (X + 3.6) ** 2 + Y ** 2 + (Z - 14.6) ** 2 <= 3.9 ** 2
        put('helmet', head)
        vis = head & (X > -2.0) & (Z > 13.2) & (Z < 15.6)
        put('visor', vis)
        put('stripe', head & ~vis & (np.abs(Y) <= 0.8) & (Z > 15.6))
    # the steering wheel: a ring across the kart in front of the chest, on its column
    rr = np.sqrt(Y ** 2 + ((Z - 7.8) / 0.9) ** 2)
    put('wheel', (np.abs(X - 2.4) <= 0.5) & (rr >= 2.0) & (rr <= 2.9))
    put('wheel', capsule((2.4, 0, 7.8), (7.0, 0, 3.0), 0.5))


def _seat_engine(X, Y, Z, out):
    def put(name, m):
        out[name] = out.get(name, np.zeros_like(m)) | m
    seat = ((X >= -7.6) & (X <= -1.0) & (np.abs(Y) <= 3.6) & (Z >= 1.4) & (Z <= 3.2)) | \
           ((X >= -7.6) & (X <= -6.0) & (np.abs(Y) <= 3.4) & (Z >= 3.2) & (Z <= 9.4))
    put('seat', seat)
    eng = (X >= -11.0) & (X <= -6.6) & (Y >= 4.4) & (Y <= 7.6) & (Z >= 2.2) & (Z <= 7.2)
    put('engine', eng)
    put('cap', (X >= -9.4) & (X <= -8.2) & (Y >= 5.4) & (Y <= 6.6) & (Z >= 7.2) & (Z <= 8.4))
    put('pipe', (np.hypot(Y + 5.6, Z - 5.0) <= 1.1) & (X >= -13.0) & (X <= -7.0))        # the silencer, across the back
    put('pipe', (np.hypot(X + 7.4, Z - 5.6) <= 0.7) & (Y >= -5.6) & (Y <= 4.6))


ORDER = ['tray', 'frame', 'tyre', 'hub', 'bumper', 'body', 'panel', 'number', 'seat', 'engine', 'cap', 'pipe', 'suit',
         'glove', 'wheel', 'helmet', 'visor', 'stripe']


def kart_frames(colour, driver=True, helmet=None):
    """Sixteen frames of one kart, heading round from east (0) clockwise as the screen goes (south is 4), each CELL_W x
    CELL_H with the kart's middle on the ground at ORIGIN. Returns a list of RGBA arrays (not yet outlined)."""
    X, Y, Z, parts = _model()
    _seat_engine(X, Y, Z, parts)
    if driver:
        _driver(X, Y, Z, parts, body_too=driver != 'seat')
    body = tones(colour, 0.17)
    hel = tones(helmet or colour, 0.15)
    pal = {}
    for k, v in _MATS.items():
        pal[k] = tones(v, 0.17) if v else None
    pal['body'] = body
    pal['bumper'] = tones(shade(rgb(colour), 0.25), 0.15)
    pal['helmet'] = hel
    # which material each dot is (a later one in ORDER wins)
    mat = np.full(X.shape, -1, np.int16)
    for i, name in enumerate(ORDER):
        if name in parts:
            mat[parts[name]] = i
    solid = mat >= 0
    # each dot's normal: the way out of the solid, from its neighbours (smoothed a little)
    f = solid.astype(np.float32)
    pad = np.pad(f, 2)
    gx = (pad[3:-1, 2:-2, 2:-2] - pad[1:-3, 2:-2, 2:-2]) + 0.5 * (pad[4:, 2:-2, 2:-2] - pad[:-4, 2:-2, 2:-2])
    gy = (pad[2:-2, 3:-1, 2:-2] - pad[2:-2, 1:-3, 2:-2]) + 0.5 * (pad[2:-2, 4:, 2:-2] - pad[2:-2, :-4, 2:-2])
    gz = (pad[2:-2, 2:-2, 3:-1] - pad[2:-2, 2:-2, 1:-3]) + 0.5 * (pad[2:-2, 2:-2, 4:] - pad[2:-2, 2:-2, :-4])
    nx, ny, nz = -gx, -gy, -gz
    nl = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nx, ny, nz = nx / nl, ny / nl, nz / nl
    idx = np.nonzero(solid)
    px, py, pz = X[idx] * SCALE, Y[idx] * SCALE, Z[idx] * SCALE
    mi = mat[idx]
    nxs, nys, nzs = nx[idx], ny[idx], nz[idx]
    frames = []
    # the light, on the screen: from the top left and above (x right, y toward us, z up)
    lx, ly, lz = -0.55, -0.45, 0.70
    ll = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / ll, ly / ll, lz / ll
    for k in range(HEADINGS):
        a = k * 2 * math.pi / HEADINGS
        ca, sa = math.cos(a), math.sin(a)
        wx = px * ca - py * sa                        # on the ground: x across, y down the screen (toward us)
        wy = px * sa + py * ca
        sx = np.round(ORIGIN[0] + wx).astype(int)
        sy = np.round(ORIGIN[1] + wy * DEPTH - pz * RISE).astype(int)
        depth = wy * DEPTH * 0.9 + pz * 1.0           # nearer us and higher wins
        n_x = nxs * ca - nys * sa
        n_y = nxs * sa + nys * ca
        lit = n_x * lx + n_y * ly + nzs * lz
        ok = (sx >= 0) & (sx < CELL_W) & (sy >= 0) & (sy < CELL_H)
        order = np.lexsort((depth[ok], sy[ok], sx[ok]))
        SX, SY, D, LI, MI, NZ, NY = sx[ok][order], sy[ok][order], depth[ok][order], lit[ok][order], mi[ok][order], nzs[ok][order], n_y[ok][order]
        key = SY * CELL_W + SX
        last = np.r_[key[1:] != key[:-1], True]       # the nearest dot in each pixel (sorted by depth within it)
        img = np.zeros((CELL_H, CELL_W, 4), np.uint8)
        dmap = np.full((CELL_H, CELL_W), -1e9)
        mmap = np.full((CELL_H, CELL_W), -1, np.int16)
        for x, y, d, l, m, z_, ny_ in zip(SX[last], SY[last], D[last], LI[last], MI[last], NZ[last], NY[last]):
            name = ORDER[m]
            t = pal[name]
            if name in ('tyre', 'tread', 'frame', 'tray', 'seat', 'wheel', 'glove', 'visor', 'number'):
                i = 3 if l > 0.55 else 2 if l > 0.15 else 1 if l > -0.25 else 0
            else:
                i = 4 if l > 0.78 else 3 if l > 0.42 else 2 if l > 0.02 else 1 if l > -0.35 else 0
            col = t[i]
            if name == 'visor' and l > 0.5:
                col = rgb('#6a8aaa')                  # the light on the visor
            img[y, x, :3] = col
            img[y, x, 3] = 255
            dmap[y, x] = d
            mmap[y, x] = m
        # a lit edge where one part stands in front of another lower one (the house's edge on every part)
        frames.append(img)
    return frames


def _shadow(img, k):
    """The kart's shadow on the ground under it, a little to the bottom right (the light is top left), where nothing of
    the kart is drawn: a soft dark rounded oblong the shape of its footprint at heading k."""
    a_ = k * 2 * math.pi / HEADINGS
    ca, sa = math.cos(a_), math.sin(a_)
    hl, hw = 14.5 * SCALE, 9.5 * SCALE
    for y in range(CELL_H):
        for x in range(CELL_W):
            if img[y, x, 3]:
                continue
            gx, gy = x - ORIGIN[0] - 1.5, (y - ORIGIN[1] - 1.5) / DEPTH
            u, v = gx * ca + gy * sa, -gx * sa + gy * ca
            r = (u / hl) ** 4 + (v / hw) ** 4
            if r < 1:
                img[y, x] = (20, 14, 40, 120 if r < 0.55 else 70)
    return img


def kart_sheet():
    """karts.png: a row for each colour of sixteen frames being driven (the seat empty behind the wheel: the page sits
    the driver's own character in it, gokart.tsx), and a last row of the six karts parked empty (heading east: nose out
    of their boxes toward the pit lane)."""
    sheet = np.zeros((CELL_H * (len(KART_COLOURS) + 1), CELL_W * HEADINGS, 4), np.uint8)
    for r, col in enumerate(KART_COLOURS):
        for k, fr in enumerate(kart_frames(col, 'seat')):
            sheet[r * CELL_H:(r + 1) * CELL_H, k * CELL_W:(k + 1) * CELL_W] = _shadow(mc.outline(fr), k)
        empty = kart_frames(col, False)
        sheet[len(KART_COLOURS) * CELL_H:(len(KART_COLOURS) + 1) * CELL_H, r * CELL_W:(r + 1) * CELL_W] = _shadow(mc.outline(empty[0]), 0)
    return sheet


FOOD_W, FOOD_H = 11, 10
FOODS = ('hot dog', 'fries', 'nachos')


def food_sheet():
    """food.png: what the snack shack hands over, held in a hand (gokart.tsx): a row each for a hot dog, a carton of
    fries and a tray of nachos, three frames across: whole, bitten, the last bite. Seen from a little above and in front,
    lit from the top left."""
    sheet = np.zeros((FOOD_H * len(FOODS), FOOD_W * 3, 4), np.uint8)
    for r in range(len(FOODS)):
        for s in range(3):
            c = Cv(FOOD_W, FOOD_H)
            box = []                                   # (the container's dots: never bitten)
            if r == 0:                                 # a hot dog in a bun, a squiggle of mustard
                bun = Mat('#e8a858', hi='#ffd08a', lo='#a8702e')
                c.part(rows(1, 5, 9, 7) + [(8, 2, 8)], bun, hi='t', lo='b')
                c.part([(3, 2, 8), (4, 1, 9), (5, 1, 9)], Mat('#b8402a', hi='#e87050', lo='#7a2214'), hi='t', lo='b')
                for k in range(0, 7, 2):
                    c.px(2 + k, 3 + (k // 2) % 2, rgb('#ffe050'))
                c.rect(1, 9, 9, 9, rgb('#f4f4ee'))        # a paper napkin under it
                box = [(xx, 9) for xx in range(1, 10)]
            elif r == 1:                               # fries in a red carton
                for k, xx in enumerate(range(2, 9)):
                    top = 1 + (k * 3) % 4
                    c.part(rows(xx, top, xx, 5), Mat('#f2c84a', hi='#ffe890', lo='#c89428'), hi='t', lo='b')
                carton = [(4, 1, 9), (5, 1, 9), (6, 2, 8), (7, 2, 8), (8, 2, 8), (9, 3, 7)]
                c.part(carton, Mat('#d8282e', hi='#ff6a5a', lo='#8a1a14'), hi='tl', lo='rb')
                c.rect(4, 6, 6, 7, rgb('#f2c230'))        # a yellow M-ish stripe
                box = [(xx, yy) for yy, x0, x1 in carton for xx in range(x0, x1 + 1)]
            else:                                      # nachos in a paper tray, cheese over them
                tray = [(7, 0, 10), (8, 1, 9), (9, 2, 8)]
                for k, (cx, cy) in enumerate(((2, 5), (5, 4), (8, 5), (3, 2), (7, 2), (5, 6))):
                    c.part([(cy - 1, cx, cx), (cy, cx - 1, cx + 1), (cy + 1, cx - 1, cx + 1)], Mat('#e8b84a', hi='#ffe08a', lo='#a8802a'), hi='tl', lo='rb')
                for xx, yy in ((3, 4), (4, 5), (6, 4), (7, 3), (5, 5)):
                    c.px(xx, yy, rgb('#ffb020'))         # the cheese
                c.part(tray, Mat('#f4f1e6', hi='#ffffff', lo='#b8b4a8'), hi='t', lo='b')
                box = [(xx, yy) for yy, x0, x1 in tray for xx in range(x0, x1 + 1)]
            keep = set(box)
            if s:                                      # bitten from the right: a round bite out of it
                rr = 3 + s * 2.6
                for yy in range(FOOD_H):
                    for xx in range(FOOD_W):
                        if (xx, yy) not in keep and (xx - 13) ** 2 + ((yy - 4.5) * 0.8) ** 2 < rr * rr:
                            c.a[yy, xx] = 0
            sheet[r * FOOD_H:(r + 1) * FOOD_H, s * FOOD_W:(s + 1) * FOOD_W] = mc.outline(np.pad(c.a, ((1, 1), (1, 1), (0, 0))))[1:-1, 1:-1]
    return sheet


# ───────────────────────── the furniture ─────────────────────────

def word(c, x, y, text, col, k=1):
    mc.sign(c, x, y, text, k, col)


# ──────────── round the track ─────────────────────────

def tyre(c, x, y, band=None, high=2):
    """A stack of `high` old tyres with the middle of its foot at (x, y): each tyre's side a black band with its tread
    and a lit shoulder, the top one's ring seen from above round its dark hole; a band of paint round the top one."""
    rub = tones('#2c2c34', 0.2)
    for k in range(high):
        y1 = y - k * 3
        for yy in (y1, y1 - 1, y1 - 2):
            for xx in range(x - 4, x + 5):
                u = (xx - x + 4) / 8
                i = 3 if u < 0.25 else 1 if u > 0.75 else 2
                if yy == y1 - 2:
                    i = min(4, i + 1)
                col = rub[i]
                if band and k == high - 1 and yy in (y1 - 1, y1):
                    col = tones(band, 0.15)[3 if u < 0.25 else 1 if u > 0.75 else 2]
                elif (xx + yy) % 3 == 0 and yy == y1 - 1:
                    col = rub[0]                                                   # the tread
                c.px(xx, yy, col)
    top = y - high * 3
    for yy, x0, x1 in ellipse(x, top, 4.5, 2.2):
        for xx in range(x0, x1 + 1):
            dx, dy = (xx - x) / 4.5, (yy - top) / 2.2
            r = dx * dx + dy * dy
            col = rub[4] if (r > 0.42 and dy < 0 and dx < 0.3) else rub[3] if r > 0.42 else rub[0]
            c.px(xx, yy, col)


def hay_bale(c, x, y, w=15):
    """A straw bale lying along the ground, its foot's middle at (x, y): the top lit, the face in straw, two twines."""
    straw = tones('#d8b25a', 0.14)
    x0, x1 = x - w // 2, x + w // 2
    for yy in range(y - 9, y + 1):
        for xx in range(x0, x1 + 1):
            top = yy <= y - 6
            i = (4 if yy == y - 9 else 3) if top else 2
            if xx == x0:
                i = min(4, i + 1)
            elif xx == x1:
                i = 1
            if yy == y:
                i = 0
            if not top and hsh(xx, yy, 5) % 4 == 0:
                i = max(0, i - 1)                                                  # the straw's ends
            if top and hsh(xx // 2, yy, 6) % 5 == 0:
                i = 2
            c.px(xx, yy, straw[i])
    for tx in (x0 + w // 3, x1 - w // 3):
        for yy in range(y - 9, y + 1):
            c.px(tx, yy, rgb('#3a6a9a') if yy > y - 6 else rgb('#5a8aba'))


def oil_drum(colour='#2f62d8', band='#f4f4ee'):
    """A 44-gallon drum stood up: its top seen from above (the rim, the bungs), the side lit a third of the way across,
    two rolled hoops, a band of paint, a dent."""
    c = Cv(12, 17)
    t = tones(colour, 0.17)
    for yy in range(4, 17):
        for xx in range(0, 12):
            u = xx / 11
            i = 4 if 0.22 < u < 0.32 else 3 if 0.12 < u < 0.42 else 1 if u > 0.78 else 2
            if yy in (8, 13):
                i = min(4, i + 1)
            elif yy in (9, 14):
                i = max(0, i - 1)
            col = t[i]
            if 10 <= yy <= 11 and band:
                col = tones(band, 0.12)[i]
            if yy == 16:
                col = t[0]
            c.px(xx, yy, col)
    for yy, x0, x1 in ellipse(5.5, 3, 5.5, 2.6):
        for xx in range(x0, x1 + 1):
            dx, dy = (xx - 5.5) / 5.5, (yy - 3) / 2.6
            r = dx * dx + dy * dy
            c.px(xx, yy, t[4] if r > 0.6 and dy < 0 else t[1] if r > 0.6 else t[3] if dx + dy < -0.3 else t[2])
    c.px(3, 3, t[0]); c.px(4, 3, t[0]); c.px(7, 2, t[0])                          # the bungs
    c.px(8, 12, t[1]); c.px(9, 12, t[0])                                            # a dent
    return c


def cone():
    """A traffic cone: orange, a white band, on its square black foot."""
    c = Cv(9, 11)
    o = tones('#f07a1e', 0.16)
    for yy in range(0, 9):
        hw = 0.6 + yy * 0.42
        for xx in range(9):
            dx = xx - 4
            if abs(dx) <= hw:
                u = (dx + hw) / (2 * hw + 0.01)
                i = 4 if u < 0.3 else 3 if u < 0.5 else 1 if u > 0.8 else 2
                col = o[i]
                if yy in (4, 5):
                    col = tones('#f4f4ee', 0.1)[i]
                c.px(xx, yy, col)
    c.rect(0, 9, 8, 10, rgb('#2a2a30')); c.rect(0, 9, 8, 9, rgb('#4a4a52'))
    return c


def flag_stand():
    """The marshals' post: a white box on legs under a red roof, a window, the flags furled in a rack along its front
    (yellow, blue, green, the chequered one, red), a fire extinguisher by it."""
    c = Cv(30, 36)
    wh = Mat('#eceae2', hi='#ffffff', lo='#a8a69c')
    c.part(rows(2, 12, 25, 29), wh, hi='tl', lo='rb')                                # the box
    c.part([(8, 1, 26), (9, 0, 27), (10, 0, 27), (11, 1, 26)], Mat('#c23b3b', hi='#e86a5a', lo='#7a1a14'), hi='t', lo='b')   # its roof
    c.rect(4, 15, 23, 19, rgb('#2a3442')); c.rect(4, 15, 23, 15, rgb('#5a6a7e'))     # a window
    c.rect(5, 16, 9, 18, rgb('#6a8aaa'))
    for lx in (3, 23):
        c.rect(lx, 30, lx + 1, 35, rgb('#5a5e68')); c.px(lx, 30, rgb('#8a8e96'))
    for k, col in enumerate(('#f2d21e', '#2f62d8', '#2e9a48', None, '#d8282e')):    # the flags, furled on their sticks
        fx = 3 + k * 4
        c.rect(fx + 1, 0, fx + 1, 23, rgb('#8a6a46'))
        for yy in range(1, 8):
            for xx in range(fx + 2, fx + 4):
                if col is None:
                    cc = rgb('#f4f4ee') if (xx + yy) % 2 else rgb('#1c1c22')
                else:
                    cc = tones(col, 0.15)[3 if xx == fx + 2 else 1]
                c.px(xx, yy, cc)
    c.part(rows(26, 24, 28, 33), Mat('#d8282e', hi='#ff6a5a', lo='#8a1a14'), hi='l', lo='r')   # the extinguisher
    c.rect(26, 22, 27, 23, rgb('#22222a'))
    return c


FLOOD_H = 96


def floodlight(tall=FLOOD_H):
    """A floodlight mast: a galvanised pole on a concrete foot, a ladder up it, and at the top a bank of six lamps on a
    frame, their faces lit. Returns it and where the lamps' middle is (from its top-left)."""
    c = Cv(26, tall)
    steel = Mat('#9aa0a8', hi='#d6dae0', lo='#5a5e68')
    c.part(rows(12, 12, 14, tall - 4), steel, hi='l', lo='r')
    for yy in range(16, tall - 6, 3):                                               # the ladder's rungs
        c.px(15, yy, rgb('#5a5e68')); c.px(16, yy, rgb('#8a8e96'))
    c.rect(17, 14, 17, tall - 6, rgb('#5a5e68'))
    c.part(rows(9, tall - 4, 17, tall - 1), Mat('#a8a59c', hi='#cfccc3', lo='#77746c'), hi='t', lo='rb')    # its foot
    c.part(rows(1, 12, 24, 13), steel, hi='t', lo='b')                              # the frame
    for k in range(6):                                                              # the lamps, two rows of three
        lx, ly = 1 + (k % 3) * 8, (k // 3) * 6
        c.part(rows(lx, ly, lx + 7, ly + 5), Mat('#3a3d46', hi='#6a6e78', lo='#22242a'), hi='tl', lo='rb')
        c.rect(lx + 1, ly + 2, lx + 6, ly + 4, rgb('#e8e2c0')); c.rect(lx + 1, ly + 2, lx + 3, ly + 3, rgb('#ffffff'))
    return c, (13, 6)


GANTRY_W, GANTRY_H = 72, 58


def gantry():
    """The start gantry, across the start straight: two steel legs either side of the track on their feet, a box beam
    over it with a chequered stripe along its face, and the race lights hung under the beam's middle: a black panel of
    four lamp hoods (lit by the page); and a floodlamp hung under each end of the beam, aimed down at the grid. Returns it,
    where the four lamps' middles are, and where the two floodlamps' faces are (from its top-left)."""
    c = Cv(GANTRY_W, GANTRY_H)
    steel = Mat('#c8ccd2', hi='#f2f4f6', lo='#7a7e88')
    for lx in (1, GANTRY_W - 6):
        c.part(rows(lx, 8, lx + 4, GANTRY_H - 3), steel, hi='l', lo='r')
        for yy in range(14, GANTRY_H - 4, 6):                                        # bracing
            c.px(lx + 1, yy, steel.lo); c.px(lx + 3, yy + 3, steel.lo)
        c.part(rows(lx - 1, GANTRY_H - 3, lx + 5, GANTRY_H - 1), Mat('#8a877e', hi='#b8b5ac', lo='#5a5850'), hi='t', lo='rb')
    beam = Mat('#2a2e3a', hi='#4a5060', lo='#16181e')
    c.part(rows(0, 0, GANTRY_W - 1, 3), Mat('#4a5060', hi='#6a7080', lo='#2a2e3a'), hi='t', lo='')   # its top, seen from above
    c.part(rows(0, 4, GANTRY_W - 1, 12), beam, hi='', lo='b')
    for x in range(2, GANTRY_W - 2):                                                 # a chequered stripe along its face
        for yy in (6, 7, 8, 9):
            c.px(x, yy, rgb('#f4f4ee') if (x // 2 + yy // 2) % 2 else rgb('#1c1c22'))
    # the light panel, hung from the beam's middle
    px0 = GANTRY_W // 2 - 13
    c.rect(px0 + 5, 13, px0 + 5, 15, rgb('#22242a')); c.rect(px0 + 20, 13, px0 + 20, 15, rgb('#22242a'))
    c.part(rows(px0, 15, px0 + 25, 24), Mat('#1c1e24', hi='#3a3e48', lo='#0c0d10'), hi='tl', lo='rb')
    lamps = []
    for k in range(4):
        lx = px0 + 2 + k * 6
        c.part(rows(lx, 16, lx + 4, 23), Mat('#30343e', hi='#50566a', lo='#16181e'), hi='t', lo='b')
        c.rect(lx + 1, 18, lx + 3, 21, rgb('#3a1416') if k < 3 else rgb('#12301a'))  # (unlit: the page lights them)
        lamps.append((lx + 2, 19.5))
    floods = []
    for fx in (8, GANTRY_W - 19):                                                    # the floodlamps under the beam's ends
        c.rect(fx + 3, 13, fx + 3, 14, rgb('#22242a')); c.rect(fx + 8, 13, fx + 8, 14, rgb('#22242a'))
        c.part(rows(fx, 15, fx + 11, 20), Mat('#3a3d46', hi='#6a6e78', lo='#22242a'), hi='tl', lo='rb')
        c.rect(fx + 1, 19, fx + 10, 21, rgb('#e8e2c0')); c.rect(fx + 2, 20, fx + 6, 21, rgb('#ffffff'))   # its face, tipped down
        floods.append((fx + 5.5, 20))
    return c, lamps, floods


TOWER_W, TOWER_H = 40, 86


def timing_tower():
    """The timing tower: a steel frame with a stair up its side to a glass cab at the top (race control: somebody at
    the desk, a mug), and on its face under that a black display for the lap record (the page writes the time) with
    a chequered band over it. Returns it and the display's box (from its top-left)."""
    c = Cv(TOWER_W, TOWER_H)
    steel = Mat('#9aa0a8', hi='#d6dae0', lo='#5a5e68')
    for lx in (4, TOWER_W - 8):                                                       # the legs
        c.part(rows(lx, 40, lx + 3, TOWER_H - 3), steel, hi='l', lo='r')
    for yy in range(44, TOWER_H - 6, 12):                                            # the cross-bracing
        n = TOWER_W - 16
        for i in range(n):
            c.px(8 + i, yy + (i * 10) // n, steel.lo)
            c.px(8 + i, yy + 10 - (i * 10) // n, steel.base)
    for k in range(9):                                                               # the stair up its side
        c.rect(TOWER_W - 5 + (k % 2), TOWER_H - 6 - k * 5, TOWER_W - 1, TOWER_H - 6 - k * 5, rgb('#7a7e88'))
    c.part(rows(TOWER_W - 9, TOWER_H - 3, TOWER_W, TOWER_H - 1), Mat('#a8a59c', hi='#cfccc3', lo='#77746c'), hi='t', lo='rb')
    c.part(rows(1, TOWER_H - 3, 10, TOWER_H - 1), Mat('#a8a59c', hi='#cfccc3', lo='#77746c'), hi='t', lo='rb')
    # the cab: its roof (seen from above), the glass all round, the frame
    c.part([(0, 3, TOWER_W - 4), (1, 1, TOWER_W - 2)] + rows(0, 2, TOWER_W - 1, 5), Mat('#3a3e48', hi='#6a6e7a', lo='#22242a'), hi='t', lo='b')
    c.part(rows(2, 6, TOWER_W - 3, 21), Mat('#eceae2', hi='#ffffff', lo='#a8a69c'), hi='tl', lo='rb')
    for yy in range(8, 18):
        for xx in range(4, TOWER_W - 5):
            col = rgb('#2a3a4e') if yy < 10 else rgb('#3a4e66')
            if (xx - yy) % 13 in (0, 1):
                col = rgb('#8aaac8')                                                  # a gleam on the glass
            if xx in (14, 25):
                col = rgb('#c8c6be')                                                  # the mullions
            c.px(xx, yy, col)
    c.rect(6, 13, 10, 17, rgb('#3a5a8a')); c.part(ellipse(8, 11, 2, 2), Mat('#e8c090'), hi='tl', lo='rb')   # somebody at the desk
    c.rect(17, 16, 23, 17, rgb('#6a5a4a')); c.px(20, 15, rgb('#f2f0ea')); c.px(21, 15, rgb('#f2f0ea'))    # the desk, a mug
    # the display: a black panel across the tower in a frame, a chequered band over it (TIMING was there, and ran into
    # the frame both sides, 2026-11-24: the tower and its clock say it)
    c.part(rows(1, 22, TOWER_W - 2, 41), Mat('#2a2e3a', hi='#4a5060', lo='#16181e'), hi='tl', lo='rb')
    c.rect(3, 31, TOWER_W - 4, 39, rgb('#0a0c10'))
    for yy in range(25, 29):
        for xx in range(5, TOWER_W - 5):
            c.px(xx, yy, rgb('#f4f4ee') if ((xx - 5) // 2 + (yy - 25) // 2) % 2 == 0 else rgb('#1c1c22'))
    return c, (3, 31, TOWER_W - 6, 9)


BOARD_W, BOARD_H = 80, 60


def leaderboard():
    """The leaderboard hoarding: a big board on two posts, LAP RECORDS along its top in yellow on blue, the dark panel
    under it where the page writes the best laps, bolts round its frame, a red strip along its foot. Returns it and the
    panel's box (from its top-left)."""
    c = Cv(BOARD_W, BOARD_H)
    frame = Mat('#c8ccd2', hi='#f2f4f6', lo='#7a7e88')
    for lx in (10, BOARD_W - 14):
        c.part(rows(lx, 44, lx + 3, BOARD_H - 1), Mat('#5a5e68', hi='#8a8e96', lo='#3a3d46'), hi='l', lo='r')
    c.part(rows(0, 0, BOARD_W - 1, 46), frame, hi='tl', lo='rb')
    c.part(rows(2, 2, BOARD_W - 3, 10), Mat('#1f4aa8', hi='#3a6ad0', lo='#12306e'), hi='t', lo='b')
    word(c, (BOARD_W - mc.sign_width('LAP RECORDS')) // 2, 3, 'LAP RECORDS', rgb('#ffd84a'))
    c.rect(2, 11, BOARD_W - 3, 41, rgb('#14161c'))
    c.part(rows(2, 42, BOARD_W - 3, 44), Mat('#d8282e', hi='#ff6a5a', lo='#8a1a14'), hi='t', lo='b')
    for xx in range(4, BOARD_W - 4, 6):
        c.px(xx, 43, rgb('#f4f4ee'))
    for xx in (1, BOARD_W - 2):
        for yy in (1, 23, 45):
            c.px(xx, yy, rgb('#5a5e68'))
    return c, (3, 12, BOARD_W - 6, 29)


def hoarding(text, bg, fg, w=None):
    """A sponsor's board along the track: a printed panel on two stakes, lit along its top."""
    w = w or mc.sign_width(text) + 8
    c = Cv(w, 16)
    m = Mat(bg, hi=tint(rgb(bg), 0.3), lo=shade(rgb(bg), 0.3))
    for lx in (2, w - 4):
        c.rect(lx, 11, lx + 1, 15, rgb('#5a4a3a')); c.px(lx, 11, rgb('#8a7a6a'))
    c.part(rows(0, 0, w - 1, 11), m, hi='tl', lo='rb')
    word(c, 4, 2, text, rgb(fg))
    return c


def bench(w=40, wood='#a37747'):
    """A slatted bench seen from the front: the back rail, the seat in slats, cast-iron ends."""
    c = Cv(w, 22)
    wd = Mat(wood, hi=tint(rgb(wood), 0.25), lo=shade(rgb(wood), 0.35))
    iron = Mat('#2a2e36', hi='#4a5060', lo='#14161c')
    c.part(rows(2, 0, w - 3, 2), wd, hi='t', lo='b'); c.part(rows(2, 4, w - 3, 6), wd, hi='t', lo='b')
    c.part(rows(1, 10, w - 2, 14), wd, hi='t', lo='b')
    for x in range(8, w - 3, 8):
        c.rect(x, 10, x, 14, wd.lo)
    c.rect(1, 15, w - 2, 15, mix(wd.lo, rgb('#202028'), 0.5))
    for lx in (2, w - 5):
        c.part(rows(lx, 0, lx + 2, 21), iron, hi='l', lo='r')
    return c


PICNIC_W = 56


def picnic_table():
    """A picnic table seen from the front and a little above, in two pieces to stand people between: the far bench and
    the table's top (a paper tray of fries and two drinks on it) with its legs; and the near bench."""
    w = PICNIC_W
    far, nearc = Cv(w, 34), Cv(w, 34)
    wd = Mat('#b07a4a', hi='#d8a36a', lo='#7a5030')
    far.part(rows(4, 0, w - 5, 3), wd, hi='t', lo='b')                                # the far bench
    for lx in (8, w - 10):
        far.rect(lx, 4, lx + 1, 8, wd.lo)
    top = Mat('#c08a56', hi='#e2b07a', lo='#84582e')
    far.part(rows(0, 12, w - 1, 21), top, hi='tl', lo='b')                            # the top, in planks
    for yy in (15, 18):
        far.rect(1, yy, w - 2, yy, shade(top.base, 0.18))
    far.part(rows(16, 13, 24, 16), Mat('#f2f0ea', hi='#ffffff', lo='#b8b6ae'), hi='t', lo='rb')   # the fries' tray
    for k in range(7):
        far.px(17 + k, 12 + k % 2, rgb('#f2c230')); far.px(17 + k, 11 + (k + 1) % 2, rgb('#ffe070'))
    for cx in (33, 40):                                                              # two drinks with straws
        far.part(rows(cx, 10, cx + 3, 16), Mat('#d8282e', hi='#ff6a5a', lo='#8a1a14'), hi='l', lo='r')
        far.rect(cx, 9, cx + 3, 9, rgb('#f2f0ea')); far.px(cx + 2, 7, rgb('#f2f0ea')); far.px(cx + 2, 8, rgb('#f2f0ea'))
    for lx in (6, w - 8):                                                            # the legs, under the top
        far.rect(lx, 22, lx + 1, 31, wd.lo); far.rect(lx + 2, 22, lx + 2, 28, wd.base)
    nearc.part(rows(2, 24, w - 3, 28), wd, hi='t', lo='b')                           # the near bench
    for lx in (6, w - 9):
        nearc.rect(lx, 29, lx + 1, 33, wd.lo)
    return far, nearc


def bleachers(w, tiers):
    """Aluminium bleachers seen from behind and above: tiers of planks stepping up away from us, each with its riser in
    shade under it; the frame's ends."""
    tier = 14
    c = Cv(w, tiers * tier + 4)
    alu = Mat('#c8ccd2', hi='#f2f4f6', lo='#8a8e96')
    for r in range(tiers):
        y0 = r * tier
        c.part(rows(0, y0, w - 1, y0 + 4), alu, hi='t', lo='b')                      # the plank
        for x in range(1, w, 3):
            c.px(x, y0 + 2, shade(alu.base, 0.08))
        c.rect(0, y0 + 5, w - 1, y0 + tier - 1, rgb('#6a6e78'))                       # the riser below it, in shade
        c.rect(0, y0 + 5, w - 1, y0 + 5, rgb('#4a4e58'))
        for x in range(4, w, 12):
            c.rect(x, y0 + 6, x + 1, y0 + tier - 1, rgb('#565a64'))                   # its uprights
    c.rect(0, tiers * tier, w - 1, tiers * tier + 3, rgb('#5a5e68'))
    for lx in (0, w - 3):
        c.part(rows(lx, 0, lx + 2, tiers * tier + 3), Mat('#9aa0a8', hi='#d6dae0', lo='#5a5e68'), hi='l', lo='r')
    return c


def tool_chest():
    """A red roll-cab tool chest: drawers with chrome pulls, a lid, castors; a spanner left on top."""
    c = Cv(18, 22)
    red = Mat('#c8282c', hi='#f05a4a', lo='#7a1414')
    c.part(rows(0, 0, 17, 3), Mat('#d83a34', hi='#ff7a6a', lo='#8a1a14'), hi='t', lo='b')
    c.part(rows(0, 4, 17, 18), red, hi='l', lo='rb')
    for yy in (6, 9, 12, 15):
        c.rect(1, yy, 16, yy, red.lo); c.rect(6, yy + 1, 11, yy + 1, rgb('#d8dce2'))
    c.rect(1, 19, 3, 21, rgb('#22222a')); c.rect(14, 19, 16, 21, rgb('#22222a'))
    c.rect(4, 1, 11, 1, rgb('#c8ccd4')); c.px(3, 1, rgb('#c8ccd4')); c.px(12, 1, rgb('#c8ccd4'))     # a spanner
    return c


def fuel_can(col='#d8282e'):
    c = Cv(9, 12)
    m = Mat(col, hi=tint(rgb(col), 0.3), lo=shade(rgb(col), 0.35))
    c.part(rows(0, 3, 8, 11), m, hi='tl', lo='rb')
    c.rect(1, 1, 3, 2, rgb('#f2c230')); c.rect(5, 1, 7, 2, rgb('#22222a'))           # spout and handle
    c.rect(2, 6, 6, 6, m.lo)
    return c


def tyre_rack():
    """A rack of new kart tyres, three shelves of them on their sides in a steel frame."""
    c = Cv(26, 30)
    steel = Mat('#7a7e88', hi='#aab0b8', lo='#4a4e58')
    for r in range(3):
        yy = 9 + r * 9
        for k in range(3):
            tx = 4 + k * 7
            for y2, x0, x1 in ellipse(tx + 1.5, yy - 4, 3.2, 3.6):
                for xx in range(x0, x1 + 1):
                    dx, dy = (xx - tx - 1.5) / 3.2, (y2 - yy + 4) / 3.6
                    r2 = dx * dx + dy * dy
                    c.px(xx, y2, rgb('#16161c') if r2 < 0.2 else rgb('#4a4a56') if (dx + dy < -0.5) else rgb('#2a2a32'))
        c.rect(1, yy, 24, yy, steel.base); c.rect(1, yy + 1, 24, yy + 1, steel.lo)
    for lx in (0, 23):
        c.part(rows(lx, 0, lx + 2, 29), steel, hi='l', lo='r')
    return c


def building(w=112, h=84):
    """The race office and the snack shack, one long hut at the top of the paddock, drawn to a person (one is 48 tall:
    the door is 22 by 52, the eaves 70 over the ground, the hatch's counter at chest height, 29 up): a corrugated roof
    seen from above, weatherboard walls, the office's door and its window (helmets on a rack inside), KARTS on a board;
    the shack's serving hatch under a striped awning, its counter with the sauces, FOOD on the panel under it, a menu
    board, a hot dog on the roof. Returns it, the hatch's middle at the foot of the wall (where people stand to be
    served), the office window's glass (x, y, w, h) and the lamp by the door, all from its top-left."""
    c = Cv(w, h)
    roof = Mat('#8a8e96', hi='#c3c7cc', lo='#5a5e68')
    ry = 12
    for yy in range(0, ry):
        for xx in range(0, w):
            col = roof.hi if yy == 0 else roof.base
            if xx % 5 == 0:
                col = roof.lo                                                      # the corrugations
            elif xx % 5 == 1:
                col = tint(roof.base, 0.15)
            if yy >= ry - 2:
                col = shade(col, 0.15)
            if hsh(xx // 3, yy // 4, 7) % 13 == 0:
                col = mix(col, rgb('#a0602a'), 0.35)                               # rust
            c.px(xx, yy, col)
    for xx in range(0, w):                                                            # the gutter along the eaves
        c.px(xx, ry, rgb('#b8bcc4') if xx % 9 else rgb('#7a7e88'))
    c.rect(0, ry + 1, w - 1, ry + 1, rgb('#3a3d46'))                                  # the eaves' shadow
    wall = tones('#d8d2c0', 0.12)
    for yy in range(ry + 2, h):
        for xx in range(0, w):
            r = (yy - ry - 2) % 6
            col = wall[3] if r == 0 else wall[1] if r == 5 else wall[2]
            if yy <= ry + 5:
                col = shade(col, 0.15 if yy > ry + 3 else 0.25)                      # under the eaves
            if hsh(xx // 7, yy // 6, 8) % 11 == 0 and r not in (0, 5):
                col = shade(col, 0.04)                                             # a weathered board
            if xx in (0, w // 2):
                col = wall[4]
            elif xx in (w - 1, w // 2 - 1):
                col = wall[0]
            c.px(xx, yy, col)
    c.rect(w - 4, ry + 2, w - 3, h - 4, rgb('#9aa0a8')); c.rect(w - 3, ry + 2, w - 3, h - 4, rgb('#6a6e78'))     # the downpipe
    c.rect(w - 5, h - 4, w - 2, h - 3, rgb('#6a6e78'))
    c.rect(0, h - 3, w - 1, h - 1, rgb('#6a6658')); c.rect(0, h - 3, w - 1, h - 3, rgb('#8a8678'))   # the plinth
    # the office, on the left: KARTS on a board, the door, a window with helmets on a rack inside
    c.part(rows(4, ry + 4, 51, ry + 14), Mat('#1f4aa8', hi='#3a6ad0', lo='#12306e'), hi='tl', lo='rb')
    word(c, 8, ry + 6, 'KARTS', rgb('#ffd84a'))
    for yy in range(ry + 6, ry + 13):
        for xx in range(41, 48):
            c.px(xx, yy, rgb('#f4f4ee') if (xx // 2 + yy // 2) % 2 else rgb('#1c1c22'))
    dx0, dx1, dy0, dy1 = 6, 27, h - 3 - 52, h - 4                                      # the door: 22 by 52
    c.part(rows(dx0 - 2, dy0 - 2, dx1 + 2, dy1), Mat('#eceae2', hi='#ffffff', lo='#a8a69c'), hi='tl', lo='r')   # its frame
    c.part(rows(dx0, dy0, dx1, dy1), Mat('#2f4a6e', hi='#4a6a9a', lo='#1a2c44'), hi='tl', lo='rb')
    c.rect(dx0 + 3, dy0 + 3, dx1 - 3, dy0 + 16, rgb('#2a3a4e'))                       # its glass, a gleam
    for k in range(3):
        c.px(dx0 + 5 + k, dy0 + 12 - k, rgb('#8aaac8')); c.px(dx0 + 6 + k, dy0 + 12 - k, rgb('#6a8aaa'))
    c.rect(dx0 + 3, dy0 + 20, dx1 - 3, dy0 + 20, rgb('#1a2c44'))                      # its panels
    c.rect(dx0 + 3, dy0 + 34, dx1 - 3, dy0 + 34, rgb('#1a2c44'))
    c.rect(dx0 + 3, dy1 - 6, dx1 - 3, dy1 - 1, rgb('#b8bcc4')); c.rect(dx0 + 3, dy1 - 6, dx1 - 3, dy1 - 6, rgb('#e2e6ea'))   # kick plate
    c.rect(dx1 - 4, dy0 + 26, dx1 - 2, dy0 + 27, rgb('#e2c36a')); c.px(dx1 - 4, dy0 + 26, rgb('#fff0b0'))   # the handle
    c.part(rows(dx0 + 6, dy0 + 23, dx1 - 6, dy0 + 29), Mat('#f4f4ee', hi='#ffffff', lo='#b8b6ae'), hi='t', lo='b')   # its name plate
    for xx in range(dx0 + 8, dx1 - 7, 2):
        c.px(xx, dy0 + 26, rgb('#3a3d46'))
    c.part(rows(dx1 + 3, dy0 - 3, dx1 + 5, dy0 - 1), Mat('#f2e0a0', hi='#ffffff', lo='#a89a60'), hi='t', lo='b')   # a lamp by it
    wx0, wy0, wx1, wy1 = 33, ry + 19, 53, ry + 43                                     # the window, at a person's eye
    c.part(rows(wx0, wy0, wx1, wy1), Mat('#eceae2', hi='#ffffff', lo='#a8a69c'), hi='tl', lo='rb')
    c.rect(wx0 + 2, wy0 + 2, wx1 - 2, wy1 - 2, rgb('#2a3a4e'))
    c.rect(wx0 + 2, wy0 + 2, wx1 - 2, wy0 + 5, rgb('#22303e'))
    c.rect(wx0 + 2, wy0 + 15, wx1 - 2, wy0 + 15, rgb('#6a5a4a'))                      # the helmets' shelf
    for k, col in enumerate(('#d8282e', '#f4f4ee', '#2f62d8', '#f2c230')):           # helmets on the rack behind it
        hx = wx0 + 3 + k * 4
        c.part(ellipse(hx + 1, wy0 + 12, 1.8, 2.2), Mat(col), hi='tl', lo='rb')
        c.px(hx + 2, wy0 + 12, rgb('#1a2638'))
    c.rect(wx0 + 4, wy0 + 18, wx0 + 9, wy0 + 21, rgb('#4a6a3a'))                      # a plant and a trophy inside
    c.rect(wx1 - 7, wy0 + 17, wx1 - 5, wy0 + 21, rgb('#d8a830')); c.rect(wx1 - 8, wy0 + 16, wx1 - 4, wy0 + 16, rgb('#f2c860'))
    c.rect((wx0 + wx1) // 2, wy0 + 2, (wx0 + wx1) // 2, wy1 - 2, rgb('#c8c6be'))      # the glazing bar
    for xx in range(wx0 + 2, wx1 - 1):
        if (xx - 2) % 11 < 2:
            for yy in range(wy0 + 2, wy1 - 1):
                c.px(xx, yy, mix(c.get(xx, yy), (200, 220, 240), 0.35))                 # a gleam on the glass
    c.part(rows(wx0 - 1, wy1 + 1, wx1 + 1, wy1 + 3), Mat('#eceae2', hi='#ffffff', lo='#a8a69c'), hi='t', lo='b')     # its sill
    c.part(rows(wx0, wy1 + 5, wx1, wy1 + 8), Mat('#8a5a34', hi='#b07a4a', lo='#5a3a20'), hi='t', lo='b')            # a window box
    for xx in range(wx0, wx1 + 1, 3):                                                 # of flowers
        c.px(xx, wy1 + 4, rgb('#3a7a3a')); c.px(xx + 1, wy1 + 4, rgb('#2e6a30'))
        c.px(xx + 1, wy1 + 3, rgb('#f2c230') if xx % 2 else rgb('#d8282e'))
    # the snack shack, on the right: a striped awning over the hatch, the counter at chest height, a menu board
    sx0 = w // 2 + 4
    hatch = (sx0 + 2, h - 1 - 57, w - 24, h - 1 - 30)                                 # (the counter's top 29 over the foot)
    c.part(rows(hatch[0] - 2, hatch[1] - 1, hatch[2] + 2, hatch[3]), Mat('#b8b4a8', hi='#e2ded4', lo='#7a766c'), hi='tl', lo='r')   # its frame
    c.rect(hatch[0], hatch[1], hatch[2], hatch[3], rgb('#2a2420'))
    c.rect(hatch[0], hatch[1], hatch[2], hatch[1] + 2, rgb('#1c1814'))
    for xx in range(hatch[0] + 1, hatch[2]):                                          # inside: a shelf of cups, the fryer
        c.px(xx, hatch[1] + 7, rgb('#5a4a3a'))
        if xx % 3 == 0:
            c.px(xx, hatch[1] + 6, rgb('#f2f0ea')); c.px(xx, hatch[1] + 5, rgb('#d8d6ce'))
    c.rect(hatch[0] + 2, hatch[1] + 13, hatch[0] + 13, hatch[1] + 22, rgb('#8a8e96')); c.rect(hatch[0] + 3, hatch[1] + 14, hatch[0] + 12, hatch[1] + 14, rgb('#f2c860'))
    c.rect(hatch[0] + 2, hatch[1] + 13, hatch[0] + 13, hatch[1] + 13, rgb('#b8bcc4'))
    for k in range(3):                                                                # steam off the fryer
        c.px(hatch[0] + 4 + k * 3, hatch[1] + 10 - k % 2, rgb('#6a625a'))
    # (whoever is serving is a real character, drawn by the page in the hatch: client/src/basement/gokart.tsx CLERK)
    c.rect(hatch[2] - 12, hatch[1] + 9, hatch[2] - 1, hatch[1] + 9, rgb('#4a3e34'))  # a back shelf behind them: buns, a jar
    for k in range(4):
        c.part(rows(hatch[2] - 12 + k * 3, hatch[1] + 7, hatch[2] - 11 + k * 3, hatch[1] + 8), Mat('#e8a858', hi='#ffd08a', lo='#a8702e'), hi='t', lo='b')
    c.part(rows(hatch[0] - 3, hatch[3] + 1, hatch[2] + 3, hatch[3] + 4), Mat('#c8ccd2', hi='#f2f4f6', lo='#7a7e88'), hi='t', lo='b')   # the counter
    c.part(rows(hatch[0] + 15, hatch[3] - 4, hatch[0] + 17, hatch[3]), Mat('#d8282e'), hi='l', lo='r')          # ketchup
    c.part(rows(hatch[0] + 19, hatch[3] - 4, hatch[0] + 21, hatch[3]), Mat('#f2c230'), hi='l', lo='r')          # mustard
    c.part(rows(hatch[0] + 3, hatch[3] - 2, hatch[0] + 10, hatch[3]), Mat('#f2f0ea', hi='#ffffff', lo='#b8b6ae'), hi='t', lo='b')   # napkins
    for xx in range(hatch[0] - 5, hatch[2] + 5):                                      # the awning
        for yy in range(hatch[1] - 8, hatch[1] - 1):
            stripe = ((xx - hatch[0] + 5) // 4) % 2
            col = rgb('#d8282e') if stripe else rgb('#f4f4ee')
            if yy == hatch[1] - 8:
                col = tint(col, 0.25)
            elif yy == hatch[1] - 2:
                if (xx // 2) % 2:
                    continue                                                       # its scalloped edge
                col = shade(col, 0.3)
            c.px(xx, yy, col)
    kp = (hatch[0] - 1, hatch[3] + 6, hatch[2] + 1, h - 6)                            # the panel under the counter
    c.part(rows(*kp), Mat('#d8282e', hi='#ff6a5a', lo='#8a1a14'), hi='tl', lo='rb')
    word(c, (kp[0] + kp[2] - mc.sign_width('FOOD')) // 2 + 1, kp[1] + 4, 'FOOD', rgb('#f4f4ee'))
    for xx in range(kp[0] + 2, kp[2] - 1, 4):
        c.px(xx, kp[3] - 2, rgb('#f4f4ee'))
    mx0 = w - 19                                                                      # the menu board, a chalkboard
    c.part(rows(mx0, ry + 8, w - 7, h - 20), Mat('#6a4a2a', hi='#9a7448', lo='#3a2614'), hi='tl', lo='rb')
    c.rect(mx0 + 2, ry + 10, w - 9, h - 22, rgb('#2a2e2a'))
    c.rect(mx0 + 3, ry + 12, w - 10, ry + 12, rgb('#d8282e'))
    for k in range(8):
        yy = ry + 15 + k * 5
        c.rect(mx0 + 3, yy, mx0 + 5 + (k * 3) % 4, yy, rgb('#e8e4d8'))
        c.rect(w - 12, yy, w - 10, yy, rgb('#f2c230'))
    # the hot dog on the roof: a bun round a sausage, a squiggle of mustard, on a post
    hx, hy = sx0 + 12, 3
    c.rect(hx + 12, hy + 5, hx + 13, ry - 1, rgb('#5a5e68'))
    c.part([(hy + 1, hx + 2, hx + 24), (hy + 2, hx, hx + 26), (hy + 3, hx, hx + 26), (hy + 4, hx + 1, hx + 25), (hy + 5, hx + 3, hx + 23)], Mat('#e8a858', hi='#ffd08a', lo='#a8702e'), hi='t', lo='b')
    c.part([(hy - 2, hx + 2, hx + 24), (hy - 1, hx, hx + 26), (hy, hx - 1, hx + 27), (hy + 1, hx - 1, hx + 27)], Mat('#b8402a', hi='#e87050', lo='#7a2214'), hi='t', lo='b')
    for k in range(0, 24, 3):
        c.px(hx + 1 + k, hy - 1 + (k // 3) % 2, rgb('#ffe050'))
    return c, ((hatch[0] + hatch[2]) // 2, h - 1), (wx0 + 2, wy0 + 2, wx1 - wx0 - 3, wy1 - wy0 - 3), (dx1 + 4, dy0 - 2), hatch
