"""The mountain overlook's own kit, for scripts/basement/overlook.py (a file starting with _ is not a fit-out: the
basement script skips it). Each function returns a canvas of its own (mc.Cv) drawn in the house style, lit from the top
left, a lit edge and a shaded one on every part, the outline put on when it is placed.

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here.

The view (view()) is the top of the scene: the far peak with its snow, ridge behind ridge going blue and pale with the
distance, the valley floor with its fields, the river, the road and the little town, the forested slopes coming down
either side and the treetops below the cliff. It is drawn with its sky left clear, in the season's colours: the page
puts the sky of the hour behind it (client/src/basement/overlook.tsx)."""
import math

import numpy as np

mc = rgb = mix = shade = tint = Mat = Cv = rows = ellipse = hsh = noise = None
VIEW_H = 132                          # the view's band: rows 0..131 of the scene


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


# A small lettering, three dots by five, for the signs (the house's own font lacks most of these)
TINY = {
    'A': '010 101 111 101 101', 'B': '110 101 110 101 110', 'C': '011 100 100 100 011', 'D': '110 101 101 101 110',
    'E': '111 100 110 100 111', 'F': '111 100 110 100 100', 'G': '011 100 101 101 011', 'H': '101 101 111 101 101',
    'I': '111 010 010 010 111', 'J': '001 001 001 101 010', 'K': '101 110 100 110 101', 'L': '100 100 100 100 111',
    'M': '101 111 111 101 101', 'N': '101 111 111 111 101', 'O': '010 101 101 101 010', 'P': '110 101 110 100 100',
    'Q': '010 101 101 110 011', 'R': '110 101 110 101 101', 'S': '011 100 010 001 110', 'T': '111 010 010 010 010',
    'U': '101 101 101 101 111', 'V': '101 101 101 101 010', 'W': '101 101 111 111 101', 'X': '101 101 010 101 101',
    'Y': '101 101 010 010 010', 'Z': '111 001 010 100 111', '0': '111 101 101 101 111', '1': '010 110 010 010 111',
    '2': '110 001 010 100 111', '3': '110 001 010 001 110', '4': '101 101 111 001 001', '5': '111 100 110 001 110',
    '6': '011 100 111 101 111', '7': '111 001 010 010 010', '8': '111 101 111 101 111', '9': '111 101 111 001 110',
    '.': '0 0 0 0 1', ' ': '00 00 00 00 00', '<': '001 010 100 010 001', '>': '100 010 001 010 100', '-': '000 000 111 000 000',
}


def tiny_w(s):
    return sum(len(TINY[ch].split()[0]) + 1 for ch in s) - 1


def tiny(c, x, y, s, col):
    for ch in s:
        g = TINY[ch].split()
        for r, ln in enumerate(g):
            for k, bit in enumerate(ln):
                if bit == '1':
                    c.px(x + k, y + r, col)
        x += len(g[0]) + 1


# ───────────────────────── the view ─────────────────────────

# the season's woods, near (darkest to lightest); what is evergreen among them; the fields' patchwork
WOODS = dict(
    summer=('#173a22', '#1f4c2a', '#2b6234', '#3c7a40', '#56944e'),
    spring=('#1c4a28', '#286034', '#3a7c3e', '#58984c', '#7cb460'),
    fall=('#5a2a14', '#8a3a18', '#c0581e', '#de8a2a', '#eebc44'),
    winter=('#3a322c', '#4e443a', '#62574a', '#776a5a', '#8c7e6c'),
    snow=('#7e8898', '#a4aebe', '#c8d2e0', '#e4eaf2', '#f8fbff'),
)
PINES = ('#102a1a', '#163824', '#1e4a2c', '#2a5e36', '#3a7442')
FIELDS = dict(
    summer=('#5e8a3a', '#7aa046', '#a4b45a', '#c8b866', '#4e7a34', '#8aa850'),
    spring=('#6a9c44', '#88b452', '#7a5a3a', '#a07a4c', '#5a8c3c', '#9ac060'),
    fall=('#b89a4a', '#8a7a3c', '#c8a85a', '#7a5a34', '#9a8a44', '#d4b468'),
    winter=('#8a7a58', '#9c8a62', '#7a6a4c', '#a8966c', '#6e6046', '#94845e'),
    snow=('#e8eef6', '#dce4ee', '#f4f8fc', '#d0d8e4', '#eaf0f8', '#ffffff'),
)
HAZE = (160, 190, 224)
SNOW_HAZE = (206, 218, 234)


def ridge_tops(W):
    """The skyline of each layer of the view, far to near: a list of arrays of the top row at each x."""
    xs = np.arange(W, dtype=np.float32)

    def wob(seed, amp):
        return np.array([noise(int(x), seed * 7, 13, seed) * amp for x in range(W)], np.float32)
    peak = 14 + np.abs(xs - 392) ** 1.18 * 0.34 + wob(3, 2.2) + np.where(np.abs(xs - 380) < 18, -np.cos((xs - 380) / 18 * math.pi / 2) * 2, 0)
    shoulder = 34 + np.abs(xs - 300) ** 1.1 * 0.2 + wob(5, 2)               # a lesser peak to its left
    r1 = 46 + 5 * np.sin(xs / 37) + 3 * np.sin(xs / 13 + 1) + wob(7, 2)
    r2 = 60 + 6 * np.sin(xs / 51 + 2) + 3 * np.sin(xs / 17 + 3) + wob(9, 2)
    r3 = 74 + 6 * np.sin(xs / 43 + 4) + 2.5 * np.sin(xs / 11) + wob(11, 1.6)
    left = 62 + xs * 0.34 + 3 * np.sin(xs / 15) + wob(13, 1.5)             # the slope coming down on the left
    right = 58 + (W - 1 - xs) * 0.38 + 3 * np.sin(xs / 14 + 2) + wob(15, 1.5)   # and on the right
    near = 120 + 2.5 * np.sin(xs / 9) + 1.5 * np.sin(xs / 4.1) + wob(17, 1.4)    # the treetops under the cliff
    return dict(peak=np.minimum(peak, shoulder), r1=r1, r2=r2, r3=r3, left=left, right=right, near=near)


def river_y(x):
    return 104 + 6 * math.sin(x / 41.0) + 2.4 * math.sin(x / 17.0 + 1)


def road_y(x):
    """The road: along the river's near bank to the town, over the bridge at x 318, and on along its far bank."""
    r = river_y(x)
    if x < 312:
        return r + 5 + 1.2 * math.sin(x / 23.0)
    if x > 324:
        return r - 5 + 1.2 * math.sin(x / 23.0)
    t = (x - 312) / 12
    return r + 5 - 10 * t


def view(season):
    """The view, sky left clear: returns the canvas, the town's windows (for its lights at night), the road (points
    along it, for the odd car), the hollows (where cloud lies) and where the peak's top is."""
    W, H = mc.W, VIEW_H
    c = Cv(W, H)
    a = c.a
    tops = ridge_tops(W)
    woods = [rgb(x) for x in WOODS[season]]
    pines = [rgb(x) for x in PINES]
    fields = [rgb(x) for x in FIELDS[season]]
    snowy = season == 'snow'
    haze = SNOW_HAZE if snowy else HAZE
    rock = [rgb(x) for x in ('#4e5866', '#66707e', '#808a98', '#9ca6b2', '#bcc4ce')]
    snowc = [rgb(x) for x in ('#9aa8bc', '#c4d0de', '#e4ecf4', '#f6f9fc', '#ffffff')]

    def put(x, y, col):
        a[y, x, :3] = col
        a[y, x, 3] = 255

    def crown(x, y, s, seed, pal, ever=0.0, blossom=None):
        """A dot of woodland seen from far above: a crown s dots across, lit at its top left; some of them pines."""
        if snowy:
            return snow_crown(x, y, s, seed, ever)
        if s <= 2:                                               # far off: only a mottle of light and dark woods
            n = noise(x, y, 2, seed) * 1.4 + noise(x, y, 6, seed + 1) * 0.6
            ever_ = noise(x, y, 9, seed + 2) > 0.55 - ever
            p = pines if ever_ else pal
            k = 2 + (1 if n > 0.35 else -1 if n < -0.35 else 0)
            if season == 'fall' and p is pal:
                k = 1 + int((noise(x, y, 4, seed + 3) + 1) * 1.99)
            col = p[max(0, min(4, k))]
            if snowy and p is pines and hsh(x, y, seed) % 2:
                col = mix(col, (240, 246, 252), 0.55)
            if blossom and hsh(x, y, seed) % 23 == 0:
                col = rgb(blossom[hsh(x, y, seed + 1) % len(blossom)])
            return col
        ox = int(noise(x, y, 5, seed) * 2)
        cx, cy = (x + ox + (y // s) * (s // 2)) // s, y // s
        u, v = ((x + ox + (y // s) * (s // 2)) % s) / s, (y % s) / s
        h = hsh(cx, cy, seed)
        p = pines if (h % 100) < ever * 100 else pal
        if season == 'fall' and p is pal:
            k = 1 + h % 4                                        # each tree its own colour in the fall
        else:
            k = 2 + (h >> 3) % 2 - 1 if s > 2 else 2
        if u + v < 0.6:
            k = min(4, k + 1)
        elif u + v > 1.35:
            k = max(0, k - 2)
        col = p[k]
        if snowy and p is pines:                                 # snow on the evergreens: all but their shaded underside
            col = mix(col, (236, 242, 250), 0.72 if v < 0.45 + (h % 3) * 0.12 else 0.3 + (h % 2) * 0.12)
        if blossom and h % 9 == 0 and u + v < 0.9:
            col = rgb(blossom[(h >> 5) % len(blossom)])
        return col

    snow_ground = [rgb(x) for x in ('#b4c0d0', '#c8d2e0', '#dae2ec', '#e8eef6', '#f6f9fc')]
    bare = [rgb(x) for x in ('#5a524c', '#7a726a', '#9a928a')]

    def snow_crown(x, y, s, seed, ever):
        """The woods under snow, from far above: snow lying in soft drifts of light and shade (never in rows), the
        evergreens a grey-green breathed through it in stands, and close to, single snow-laden pines and bare trees."""
        n = noise(x + y * 0.4, y, 9, seed) * 0.55 + noise(x - y * 0.3, y, 23, seed + 5) * 0.45
        g = mix(snow_ground[1], snow_ground[4], max(0.0, min(1.0, 0.62 + n * 0.55)))     # (a smooth drift, no steps)
        stand_ = noise(x, y, 13, seed + 2) + noise(x, y, 5, seed + 7) * 0.25 > 0.5 - ever
        if s <= 2:                                               # far off: stands of pines tinting the snow, stippled
            if stand_:
                g = mix(g, pines[2], 0.16 + 0.08 * noise(x, y, 4, seed + 3))
                if hsh(x, y, seed) % 6 == 0:
                    g = mix(g, pines[1], 0.38)
            elif hsh(x, y, seed + 9) % 13 == 0:
                g = mix(g, bare[1], 0.3)                         # (a bare tree's twigs)
            return g
        # near: single trees in a loose scatter (each in a cell of its own, set off its middle, many cells empty), lit
        # at the top left with snow on their upper side
        s2 = s + 3
        cx, cy = x // s2, y // s2
        h = hsh(cx, cy, seed)
        tx, ty = cx * s2 + 1 + h % (s2 - 2), cy * s2 + 1 + (h >> 3) % (s2 - 2)
        r = 1.1 + ((h >> 6) % 3) * 0.45
        dx, dy = x - tx, y - ty
        if dx * dx + dy * dy > r * r or ((h >> 9) % 3 == 0 if stand_ else (h >> 9) % 4):
            if dx * dx + (dy - 1.5) ** 2 < r * r and dx >= 0:
                return shade(g, 0.1)                             # (its shadow on the snow, down and right)
            return g
        if not stand_:
            return mix(g, bare[0 if dx + dy > 0.5 else 2], 0.6)  # a bare tree, its twigs
        d = (dx + dy) / max(1.0, r)
        col = pines[2 + (h >> 4) % 2]
        return mix(col, (238, 244, 252), 0.8 if d < -0.2 else 0.45 if d < 0.7 else 0.1)

    blossom = ('#f6b4cc', '#fdfbf4') if season == 'spring' else None
    town = []
    for x in range(W):
        for y in range(H):
            col = None
            depth = 0.0
            # the far peak and its shoulder: bare rock and snow, lit on its left face
            t = tops['peak'][x]
            if y >= t and y < 54:
                slope = tops['peak'][min(W - 1, x + 2)] - tops['peak'][max(0, x - 2)]
                k = 3 if slope < -0.5 else 1 if slope > 0.5 else 2
                gully = noise(x, y, 4, 21) + (y - t) * 0.02
                line_ = 25 + noise(x, 0, 9, 22) * 5 + (y - t) * 0.0
                if y < line_ + (4 if gully < 0 else -2) or snowy or (season == 'winter' and y < line_ + 9):
                    col = snowc[min(4, k + 1)] if k >= 2 else snowc[k]
                else:
                    col = rock[k + (1 if hsh(x, y, 23) % 5 == 0 else 0)]
                depth = 0.66
            for name, d, s, ever in (('r1', 0.6, 1, 0.3), ('r2', 0.48, 1, 0.3), ('r3', 0.36, 2, 0.35)):
                if y >= tops[name][x]:
                    slope = tops[name][min(W - 1, x + 2)] - tops[name][max(0, x - 2)]
                    cc = crown(x, y, s, 30 + int(d * 100), woods, ever, blossom)
                    if snowy:                                        # (under snow, the light turns smoothly with the slope)
                        cc = tint(cc, min(0.14, -slope * 0.06)) if slope < 0 else shade(cc, min(0.16, slope * 0.06))
                    elif slope < -0.6:
                        cc = tint(cc, 0.12)
                    elif slope > 0.6:
                        cc = shade(cc, 0.16)
                    if y - tops[name][x] < 1:
                        cc = tint(cc, 0.1)                           # the ridge's rim, catching the light
                    col, depth = cc, d + min(0.18, (y - tops[name][x]) * 0.01)    # (haze gathering in the hollow under it)
            # the valley floor: fields, hedges, woods, the river and the road, the town
            if y >= 86 and col is not None and y >= tops['r3'][x] + 3:
                fy = y - 86
                cell = (int((x + fy * 0.6 + noise(x, y, 11, 40) * 6) / (10 + fy * 0.5)), int((fy + noise(x, y, 7, 41) * 2) / (2 + fy * 0.18)))
                fc = fields[hsh(cell[0], cell[1], 42) % len(fields)]
                if hsh(x, y, 43) % 6 == 0:
                    fc = shade(fc, 0.06)
                if noise(x, y, 14, 44) > 0.38:
                    fc = crown(x, y, 2, 45, woods, 0.35, blossom)       # a wood between the fields
                col, depth = fc, 0.28
                ry = river_y(x)
                if abs(y - ry) < 1.2 + fy * 0.03:
                    col = rgb('#c8dcea') if (x + y) % 5 else rgb('#eef6fc')
                    if snowy:
                        col = rgb('#9ab0c4')
                    elif season == 'winter':
                        col = rgb('#8aa4bc')
                    depth = 0.2
                elif abs(y - ry) < 2.2 + fy * 0.03:
                    col = shade(fields[0], 0.2) if not snowy else rgb('#a8b8c8')         # its banks
                if abs(y - road_y(x)) < 0.6 and 150 < x < 470:
                    col = rgb('#d8d2c4') if not snowy else rgb('#8a8a92')
                    depth = 0.24
            # the slopes coming down either side, nearer, woods
            for name, d in (('left', 0.14), ('right', 0.12)):
                if y >= tops[name][x]:
                    slope = tops[name][min(W - 1, x + 2)] - tops[name][max(0, x - 2)]
                    cc = crown(x, y, 3, 60 + int(d * 100), woods, 0.4, blossom)
                    if slope < 0:
                        cc = tint(cc, 0.1)
                    else:
                        cc = shade(cc, 0.12)
                    if y - tops[name][x] < 1:
                        cc = tint(cc, 0.14)
                    col, depth = cc, d
            # the treetops just under the cliff
            if y >= tops['near'][x]:
                col, depth = crown(x, y, 5, 80, woods, 0.45, blossom), 0.0
                if y - tops['near'][x] < 1:
                    col = tint(col, 0.12)
            if col is None:
                continue
            put(x, y, mix(col, haze, depth))
    # the little town where the road crosses: houses, the church, the water tower; its windows for the night
    T0 = 300
    for k in range(26):
        hx = T0 + hsh(k, 1, 50) % 70
        hy = int(river_y(hx) + (-6 - hsh(k, 2, 50) % 5 if k % 2 else 4 + hsh(k, 2, 50) % 5))
        if hy >= tops['near'][hx] - 1 or hy < tops['r3'][hx] + 3:
            continue
        roof = rgb(('#a8483a', '#7a5a4a', '#5a6270', '#b85a3a', '#8a3a30')[hsh(k, 3, 50) % 5])
        wall = rgb(('#f2ece0', '#e8dcc8', '#f8f4ec', '#d8ccb8')[hsh(k, 4, 50) % 4])
        if snowy:
            roof = rgb('#f4f8fc')
        for dx in range(3):
            put(hx + dx, hy - 1, tint(roof, 0.15) if dx == 0 else roof)
            put(hx + dx, hy, wall if dx < 2 else shade(wall, 0.2))
        town.append([hx + hsh(k, 5, 50) % 2, hy])
    cx_ = 338                                                    # the church, white, with its steeple
    cy_ = int(river_y(cx_) - 7)
    for dy in range(4):
        for dx in range(4):
            put(cx_ + dx, cy_ - dy, rgb('#fbfaf6') if dx < 3 else rgb('#c8c4bc'))
    for dy in range(4, 9):
        put(cx_ + 1, cy_ - dy, rgb('#fbfaf6')); put(cx_ + 2, cy_ - dy, rgb('#c8c4bc') if dy < 7 else rgb('#fbfaf6'))
    put(cx_ + 1, cy_ - 9, rgb('#e8e4dc'))
    town.append([cx_ + 1, cy_ - 1])
    wx_, wy_ = 362, int(river_y(362) - 10)                       # the water tower
    for dx in range(-2, 3):
        put(wx_ + dx, wy_ - 4, rgb('#c8ccd4') if dx < 1 else rgb('#8a8e98'))
        put(wx_ + dx, wy_ - 3, rgb('#b8bcc4') if dx < 1 else rgb('#7a7e88'))
    put(wx_ - 1, wy_ - 5, rgb('#e2e6ec')); put(wx_, wy_ - 5, rgb('#d0d4da'))
    for dy in range(-2, 1):
        put(wx_ - 2, wy_ + dy, rgb('#6a6e78')); put(wx_ + 2, wy_ + dy, rgb('#5a5e68'))
    bx_ = 318                                                    # the bridge, white rails over the river
    for x in range(bx_ - 1, bx_ + 13):
        y = int(round(road_y(x)))
        put(x, y, rgb('#f2f0ea')); put(x, y + 1, rgb('#7a7a80'))
    fx_, fy_ = 196, int(river_y(196) + 8)                        # a red barn and its silo, upstream
    for dx in range(5):
        put(fx_ + dx, fy_ - 2, rgb('#7a3a30') if dx else rgb('#9a5040'))
        put(fx_ + dx, fy_ - 1, rgb('#b8382c') if dx < 4 else rgb('#7a2a20'))
        put(fx_ + dx, fy_, rgb('#a83028') if dx < 4 else rgb('#6a2018'))
    for dy in range(4):
        put(fx_ + 6, fy_ - dy, rgb('#d8d4cc')); put(fx_ + 7, fy_ - dy, rgb('#a8a49c'))
    put(fx_ + 6, fy_ - 4, rgb('#9aa0a8')); put(fx_ + 7, fy_ - 4, rgb('#7a8088'))
    town.append([fx_ + 2, fy_])
    road = [[x, round(road_y(x), 1)] for x in range(156, 468, 6)]
    hollows = [[150, 92, 90], [250, 84, 80], [430, 86, 70], [330, 100, 110], [80, 74, 60]]
    return c, dict(town=town, road=road, hollows=hollows, peak=[392, 14])


# ───────────────────────── the shelf's pieces ─────────────────────────

def bent_pine(var=0, flip=False):
    """A pine bent by the wind off the valley: a stout trunk leaning and twisting up, its boughs held out in broad flat
    pads, most of them on the side the wind blows them, as the old pines on a ridge grow. 76 by 104; the trunk's foot
    is the middle of its bottom row. Returns it and where the trunk is at a height (a function: dots above the foot ->
    x from the canvas's left), for slinging things from."""
    w, h = 76, 104
    c = Cv(w, h)
    bark = tones('#5e4030', 0.2)
    side = -1 if flip else 1
    lean = 10 + var % 3 * 3
    cx0 = w // 2 - side * 6

    def tx(up):
        t = up / 84
        return cx0 + side * lean * t ** 1.5 + math.sin(t * 5 + var) * 1.6

    for up in range(0, 88):
        y = h - 1 - up
        wd = 7.5 - up * 0.055 + (3 if up < 2 else 1.5 if up < 5 else 0)
        x0 = tx(up) - wd / 2
        for x in range(int(round(x0)), int(round(x0 + wd))):
            u = (x - x0) / max(1, wd)
            col = bark[3] if u < 0.25 else bark[0] if u > 0.78 else bark[1] if u > 0.55 else bark[2]
            if hsh(x, y // 2, 300 + var) % 5 == 0 and 0.2 < u < 0.8:
                col = bark[0]                                          # the plates of the bark
            elif hsh(x, y // 3, 301 + var) % 11 == 0 and u < 0.5:
                col = bark[4]
            c.px(x, y, col)
    leaf = [rgb(x) for x in ('#12301c', '#1a4226', '#245632', '#30683c', '#46804c')]
    # (up, out along the wind, half-width, half-height): low pads long and flat, high ones shorter; a few to the lee
    pads = [(34, 22, 15, 6), (46, 26, 15, 6), (58, 20, 14, 5), (68, 14, 13, 5), (78, 8, 12, 5), (40, -14, 10, 5), (60, -10, 9, 4),
            (86, 0, 13, 6)]
    for k, (up, dx, rx, ry) in enumerate(pads):
        up = up + hsh(k, var, 310) % 4
        bx = tx(min(up, 86))
        px_ = bx + side * (dx + hsh(k, var, 311) % 4)
        py_ = h - 1 - up - 3
        if dx:
            line(c, round(bx), h - 1 - up, round(px_ - side * rx * 0.4), round(py_ + 2), bark[1])     # the limb out to it
            line(c, round(bx), h - 2 - up, round(px_ - side * rx * 0.4), round(py_ + 1), bark[2])
        rx_ = rx + hsh(k, var, 312) % 3
        mc.clump(c, px_, py_, rx_, ry, leaf, 320 + k + var * 7)
        mc.clump(c, px_ + side * rx_ * 0.4, py_ - ry * 0.5, rx_ * 0.55, ry * 0.7, leaf, 340 + k + var * 7)   # a second tuft on top
        for j in range(int(rx_ * 2)):                                  # the needles' fringe hanging under the pad
            xx = round(px_ - rx_ + 1 + j)
            yy = round(py_ + ry)
            if c.get(xx, yy) and hsh(xx, k, var) % 3:
                c.px(xx, yy + 1, leaf[0])
    return c, (lambda up: tx(up))


def hammock(w, cols=('#d8402e', '#f2c230', '#2f7ab8', '#f4efe2')):
    """A hammock slung between two trunks w apart, seen from the front and a little above: the ropes from the trunks,
    the spreader bars, and the striped cloth sagging between, its inside showing over its near edge. w+4 wide, 36 tall;
    the ropes are tied at (2, 2) and (w+1, 2), the cloth's lowest middle at row 30."""
    c = Cv(w + 4, 36)
    x0, x1 = 2, w + 1
    rope = rgb('#c8b894')
    bar = Mat('#a07a4a', hi='#c89a62', lo='#6a4a2a')
    s0, s1 = x0 + 10, x1 - 10                                          # the spreader bars' ends
    for x in range(x0, s0 + 1):                                        # the ropes, fanning down to the bar
        t = (x - x0) / (s0 - x0)
        for dy in (-1, 0, 1):
            c.px(x, round(2 + t * (12 + dy * 2)), rope if dy else tint(rope, 0.15))
    for x in range(s1, x1 + 1):
        t = (x1 - x) / (x1 - s1)
        for dy in (-1, 0, 1):
            c.px(x, round(2 + t * (12 + dy * 2)), rope if dy else shade(rope, 0.1))
    stripes = [rgb(x) for x in cols]

    def far(x):
        t = (x - s0) / (s1 - s0)
        return 12 + 12 * math.sin(math.pi * t) ** 0.8

    def near(x):
        t = (x - s0) / (s1 - s0)
        return 15 + 15 * math.sin(math.pi * t) ** 0.8

    for x in range(s0, s1 + 1):
        st = stripes[((x - s0) // 4) % len(stripes)]
        yf, yn = far(x), near(x)
        for y in range(int(round(yf)), int(round(yn)) + 1):
            t = (y - yf) / max(1, yn - yf)
            col = shade(st, 0.25 - 0.2 * t)                             # the inside, deeper toward the far side
            c.px(x, y, col)
        c.px(x, round(yn), tint(st, 0.2))                               # the near edge, lit, the cloth rolled over it
        c.px(x, round(yn) + 1, shade(st, 0.35))
        c.px(x, round(yf), tint(st, 0.08))
    for bx in (s0, s1):                                                # the spreader bars
        c.part(rows(bx - 1, 11, bx + 1, 17), bar, hi='l', lo='r')
    return c


def hammock_layers(hm):
    """A hammock() split in two for the page: the whole of it (drawn behind whoever sits in it) and its near edge alone,
    the lit roll of cloth along its front and the dot under it (drawn in front of their legs). Both hm's size."""
    lip = Cv(hm.w, hm.h)
    for x in range(12, hm.w - 12):
        col = np.nonzero(hm.a[:, x, 3])[0]
        if not len(col):
            continue
        low = int(col.max())
        lip.a[max(0, low - 2):low + 1, x] = hm.a[max(0, low - 2):low + 1, x]
    return hm, lip


def binoculars():
    """A coin-operated tower viewer on its post, seen from behind and a little above (its eyepieces toward us, looking
    out at the view): a green head with two barrels and their rubber eyecups, the coin box under it, the post and its
    foot plate. 20 wide, 40 tall; its foot is the middle of its bottom row."""
    c = Cv(20, 40)
    g = Mat('#2e7a5a', hi='#5aae86', lo='#1a4a36')
    steel = Mat('#9aa0a8', hi='#d6dae0', lo='#5a5e68')
    c.part(rows(8, 20, 11, 37), steel, hi='l', lo='r')                 # the post
    c.part(rows(5, 37, 14, 39), Mat('#6a6e76', hi='#9a9ea6', lo='#3a3e46'), hi='t', lo='b')   # its foot
    c.part(rows(6, 20, 13, 27), g, hi='tl', lo='rb')                   # the coin box
    c.rect(8, 22, 11, 22, rgb('#1a1a1e')); c.rect(8, 21, 11, 21, rgb('#f2c230'))   # the slot, the brass plate over it
    c.rect(8, 24, 11, 25, rgb('#e8e4d8')); c.px(9, 24, rgb('#2a2a30'))     # the price card
    c.part([(4, 4, 15), (5, 3, 16)] + rows(2, 6, 17, 15) + [(16, 3, 16), (17, 4, 15)], g, hi='tl', lo='rb')   # the head
    c.rect(5, 5, 12, 5, tint(g.hi, 0.2))
    for ex in (3, 12):                                                 # the two barrels' ends and their eyecups
        c.part(rows(ex, 10, ex + 4, 15), Mat('#1e2024', hi='#3a3e44', lo='#0e0e10'), hi='tl', lo='rb')
        c.rect(ex + 1, 11, ex + 3, 13, rgb('#2a3a4a')); c.px(ex + 1, 11, rgb('#8ab0d0'))   # a glint in the glass
    c.part(rows(7, 1, 12, 3), Mat('#3a8a6a', hi='#6abe96', lo='#1a4a36'), hi='t', lo='b')   # the hood over the top
    c.rect(1, 9, 2, 12, steel.lo); c.rect(17, 9, 18, 12, steel.lo)         # the handles each side
    c.px(1, 9, steel.hi); c.px(17, 9, steel.hi)
    return c


def trail_sign():
    """The trail sign at the trailhead: a cedar post with routed boards pointing the ways, their distances in miles,
    and a little roof over the top. 84 wide, 48 tall; its foot is the middle of its bottom row."""
    c = Cv(84, 48)
    wood = Mat('#8a5e36', hi='#b88a56', lo='#5a3a20')
    board = Mat('#6a4428', hi='#8e6038', lo='#432a16')
    px_ = 40
    c.part(rows(px_, 4, px_ + 3, 47), wood, hi='l', lo='r')
    c.part([(0, px_ - 3, px_ + 6), (1, px_ - 5, px_ + 8), (2, px_ - 6, px_ + 9), (3, px_ - 6, px_ + 9)], Mat('#5a3a24', hi='#7a5434', lo='#3a2414'), hi='t', lo='b')
    ink = rgb('#f2e6c8')
    for k, (text, right, y) in enumerate((('SUMMIT 2.4', True, 7), ('FALLS 1.1', False, 16), ('BUS STOP', False, 25))):
        bw = tiny_w(text) + 7
        if right:
            x0 = px_ - 2
            pts = [(y + r, x0, x0 + bw + (3 - abs(r - 3))) for r in range(7)]
        else:
            x0 = px_ + 5 - bw
            pts = [(y + r, x0 - (3 - abs(r - 3)), x0 + bw) for r in range(7)]
        c.part(pts, board, hi='t', lo='b')
        tiny(c, x0 + (3 if right else 4), y + 1, text, ink)
        for x in range(x0, x0 + bw):
            if hsh(x, y, 340 + k) % 7 == 0:
                c.px(x, y + 6, board.lo)
    return c


def peak_finder():
    """The brass plate naming the peaks, on a rough-hewn granite pedestal: the plate tilted up toward whoever reads it,
    its near edge showing its thickness, the skyline engraved across it with a line from each peak to its name, a raised
    rim, rubbed bright where hands point. 30 wide, 32 tall; its foot is the middle of its bottom row."""
    c = Cv(30, 32)
    gran = [rgb(x) for x in ('#4e4e52', '#68686c', '#828286', '#9c9ca0', '#b8b8ba', '#d2d2d2')]
    for y in range(13, 32):                                           # the pedestal: one block, wider at its foot
        t = (y - 13) / 18
        l = round(8 - t * 3 + (1 if hsh(0, y, 352) % 4 == 0 else 0))
        r = round(21 + t * 3 - (1 if hsh(1, y, 352) % 4 == 0 else 0))
        for x in range(l, r + 1):
            u = (x - l) / max(1, r - l)
            k = 4 if u < 0.12 else 3 if u < 0.4 else 2 if u < 0.75 else 1
            if x == r or y == 31:
                k = 0
            col = gran[k]
            n = hsh(x, y, 353) % 13
            if n == 0:
                col = gran[min(5, k + 1)]
            elif n == 1:
                col = gran[max(0, k - 1)]
            if u < 0.5 and noise(x, y, 3, 354) > 0.5:
                col = mix(col, rgb('#a8c070') if hsh(x, y, 355) % 3 else rgb('#e89a3a'), 0.5)   # lichen
            c.px(x, y, col)
    for x, y in ((17, 16), (16, 17), (16, 18), (17, 19), (17, 20), (18, 21)):                  # a crack down its face
        c.px(x, y, gran[0])
    c.part(rows(11, 23, 18, 27), Mat('#b08830', hi='#e8c45a', lo='#6a4a14'), hi='tl', lo='rb')   # the little plaque on its face
    c.rect(12, 25, 17, 25, rgb('#5a3a10'))
    brass = [rgb(x) for x in ('#5a3c10', '#8a6420', '#b8902e', '#e0bc54', '#fff0a8')]
    # the plate: an oblong of brass tilted up toward us on the pedestal, its near edge's thickness under it
    for y in range(1, 12):
        inset = 1 if y < 3 else 0
        for x in range(3 + inset, 27 - inset):
            u = (x - 3) / 23
            k = 3 if u < 0.3 else 2 if u < 0.8 else 1
            if 0.35 < u < 0.65 and 5 < y < 10:
                k = 4 if (x + y) % 3 else 3                            # rubbed bright in the middle
            if y == 1 or x == 3 + inset:
                k = 4                                                  # the rim, lit
            elif x == 26 - inset:
                k = 0
            c.px(x, y, brass[k])
    for x in range(3, 27):
        c.px(x, 12, brass[1])
        c.px(x, 13, brass[0])                                          # its near edge
    sky = {}
    for x in range(5, 25):                                            # the skyline, engraved: Mt. Ellery off to the right
        yy = round(6 - max(0, 3.5 - abs(x - 19) * 0.7) - 0.8 * math.sin(x / 2.0))
        sky[x] = max(2, min(7, yy))
        c.px(x, sky[x], brass[0])
    c.px(19, sky[19] + 1, brass[4])                                    # its snow, polished
    for tx in (7, 12, 19, 23):                                        # the lines from where you stand to each peak
        for i in range(8):
            t = i / 7
            x, y = round(15 + (tx - 15) * t), round(10 - (10 - sky[tx] - 1) * t)
            if c.get(x, y) and (x, y) != (tx, sky[tx]):
                c.px(x, y, brass[1])
    c.px(15, 10, brass[0])
    return c


def lamp_footing(seed=0):
    """A squared granite block a lantern hook is set into: its top lit, the iron collar the post goes down into, its front
    face in shade on the right, a chip off one corner. 12 wide, 8 tall; the post's place is columns 5 and 6."""
    c = Cv(12, 8)
    gran = [rgb(x) for x in ('#4e4e52', '#68686c', '#828286', '#9c9ca0', '#b8b8ba', '#d2d2d2')]
    for y in range(8):
        for x in range(12):
            if (x, y) in ((0, 0), (11, 0)) or (seed % 2 and (x, y) in ((11, 1), (10, 0))):
                continue
            if y < 3:
                k = 5 if y == 0 else 4 if x < 6 else 3
            else:
                k = 3 if x < 2 else 0 if x > 9 or y == 7 else 1 if x > 6 else 2
            col = gran[k]
            if hsh(x, y, 360 + seed) % 7 == 0:
                col = gran[max(0, k - 1)]
            c.px(x, y, col)
    iron = rgb('#2a2a30')
    c.rect(4, 0, 7, 1, iron)
    c.px(4, 0, rgb('#5a5a66'))
    c.px(7, 1, rgb('#141418'))
    if seed % 3 == 0:
        for x, y in ((2, 4), (3, 4), (2, 5)):
            c.px(x, y, rgb('#a8c070'))                                 # lichen
    return c


def rolled_hammock(w, cols=('#d8402e', '#f2c230', '#2f7ab8', '#f4efe2')):
    """The hammock for the winter: rolled tight along its ropes and lashed, still slung between the trunks (w apart).
    w+4 wide, 36 tall; the ropes are tied at (2, 2) and (w+1, 2), as hammock()."""
    c = Cv(w + 4, 36)
    x0, x1 = 2, w + 1
    rope = rgb('#c8b894')
    stripes = [rgb(x) for x in cols]

    def sag(x):
        t = (x - x0) / (x1 - x0)
        return 2 + 9 * math.sin(math.pi * t)

    for x in range(x0, x1 + 1):
        y = round(sag(x))
        c.px(x, y, rope)
        if x0 + 8 < x < x1 - 8:                                         # the roll of cloth, round, lit on top
            st = stripes[((x - x0) // 4) % len(stripes)]
            c.px(x, y - 1, tint(st, 0.25))
            c.px(x, y, st)
            c.px(x, y + 1, st)
            c.px(x, y + 2, shade(st, 0.35))
            if (x - x0) % 9 == 0:                                      # its lashings
                for dy in range(-1, 3):
                    c.px(x, y + dy, rope if dy < 2 else shade(rope, 0.3))
    return c


def winter_log(w):
    """A log laid between the trunks for the winter, to sit on, with a folded wool blanket over it: w wide, 10 tall."""
    c = Cv(w, 10)
    log = Mat('#6a4a30', hi='#8a6644', lo='#4a3020')
    c.part(rows(0, 1, w - 1, 9), log, hi='t', lo='b')
    for x in range(2, w - 1):
        for yy in (3, 6):
            if hsh(x // 3, yy, 362) % 3 == 0:
                c.px(x, yy, log.lo)
    c.part(ellipse(w - 2, 5, 2, 4), Mat('#d9b98a', hi='#ecd3a8', lo='#b08e5e'), hi='t', lo='b')     # its cut end
    wool = [rgb(x) for x in ('#5a1a1a', '#8a2626', '#b23a32', '#d4584a')]
    cream = rgb('#efe4c8')
    b0, b1 = w // 2 - 11, w // 2 + 11
    for x in range(b0, b1):                                            # a red wool blanket, folded over it, down its face
        for y in range(0, 9):
            k = 3 if y == 0 else 2 if y < 3 else 1
            if x - b0 < 2:
                k = min(3, k + 1)                                      # (its lit end)
            elif b1 - x <= 2 or y == 8:
                k = 0
            col = wool[k]
            if (x - b0) in (3, 4) or (b1 - x) in (4, 5):
                col = cream if k >= 2 else shade(cream, 0.25)          # a stripe near each end
            if y in (3, 6) and hsh(x, y, 363) % 3 == 0:
                col = wool[max(0, k - 1)]                              # (the fold's creases)
            c.px(x, y, col)
    plaid = wool
    for x in range(b0, b1, 2):
        c.px(x, 9, plaid[0])                                           # its fringe
    return c


def cocoa_crate():
    """For the winter, in the cooler's place: a wooden crate with a big steel jug of hot cocoa on it, its tap, and a
    stack of paper cups. 26 wide, 24 tall; its foot is the middle of its bottom row."""
    c = Cv(26, 24)
    wood = Mat('#9a7448', hi='#c49c68', lo='#5a4026')
    c.part(rows(1, 11, 24, 23), wood, hi='tl', lo='rb')
    for y in (15, 19):
        c.rect(2, y, 23, y, wood.lo)
    for x in (2, 23):
        c.rect(x, 12, x, 22, shade(wood.base, 0.15))
    c.rect(6, 16, 18, 18, rgb('#3a2a18'))                              # its stencil
    c.rect(7, 17, 17, 17, rgb('#c49c68'))
    steel = Mat('#8a9aa8', hi='#d8e2ea', lo='#4a5664')
    c.part(rows(4, 1, 15, 11), steel, hi='l', lo='r')                  # the jug
    c.part(rows(5, 0, 14, 1), Mat('#2e6a9a', hi='#5a9ac8', lo='#1a3a5a'), hi='t', lo='b')   # its lid
    c.rect(6, 5, 13, 6, rgb('#7a3a22'))
    c.rect(7, 5, 12, 5, rgb('#a85a34'))                                # its label, cocoa brown
    c.rect(15, 8, 17, 8, rgb('#2a2a30'))
    c.px(17, 9, rgb('#2a2a30'))                                        # the tap
    for k in range(3):                                                 # the cups, stacked
        c.rect(19, 4 + k * 2, 22, 5 + k * 2, rgb('#f4efe2') if k % 2 == 0 else rgb('#e2dccc'))
    c.px(19, 4, rgb('#ffffff'))
    c.rect(22, 4, 22, 9, rgb('#b8b0a0'))
    return c


def echo_sign():
    """A small weathered board on a stake: ECHO POINT, an arrow out over the edge. 26 wide, 26 tall."""
    c = Cv(26, 26)
    wood = Mat('#8a6a46', hi='#b09068', lo='#5a4028')
    c.part(rows(12, 10, 14, 25), wood, hi='l', lo='r')
    c.part(rows(0, 0, 25, 14), Mat('#7a5a3a', hi='#a07e56', lo='#4a3420'), hi='tl', lo='rb')   # (a row deeper: a row of board between the lines)
    ink = rgb('#f0e4c4')
    tiny(c, (26 - tiny_w('ECHO')) // 2, 2, 'ECHO', ink)
    tiny(c, (26 - tiny_w('POINT')) // 2, 8, 'POINT', ink)
    for x in range(1, 25):
        if hsh(x, 0, 360) % 5 == 0:
            c.px(x, 14, rgb('#3a2a18'))
    return c


def stone_bench(w):
    """A bench of one long granite slab on two squared blocks, backless: the slab's top (lit, flecked) and, apart, its
    front face and the blocks, to go in front of whoever sits on it. Returns (top, front): the top w by 10, the front w
    by 12 (to be put with its top at the slab's front edge)."""
    top, front = Cv(w, 10), Cv(w, 12)
    gran = [rgb(x) for x in ('#6a6a6c', '#86868a', '#9c9ca0', '#b4b4b6', '#cecece')]
    for y in range(10):
        for x in range(w):
            k = 3 if y < 2 else 2
            if x < 2:
                k = 4 if y < 8 else 3
            elif x > w - 3:
                k = 1
            h = hsh(x, y, 370) % 13
            col = gran[k]
            if h == 0:
                col = gran[k - 1]
            elif h == 1:
                col = rgb('#e8e4dc')
            elif h == 2:
                col = rgb('#3a3a3e')
            if y == 0:
                col = gran[4]
            top.px(x, y, col)
    for y in range(12):
        for x in range(w):
            if y < 5:                                                 # the slab's front face
                col = gran[1] if y > 0 else gran[2]
                if hsh(x, y, 371) % 11 == 0:
                    col = gran[0]
                front.px(x, y, col)
            elif 4 <= x <= 13 or w - 14 <= x <= w - 5:                # the blocks under it
                col = gran[2] if x in (4, w - 14) else gran[0] if x in (13, w - 5) else gran[1]
                if y == 5:
                    col = shade(col, 0.3)
                front.px(x, y, col)
    return top, front


def boulder(w, h, seed=0, flat=False):
    """A granite boulder, lit from the top left: rounded, flecked, a crack or two, lichen in pale green and orange on
    its lit side. `flat`: its top sawn level by the weather (the cairn's foundation). w by h."""
    c = Cv(w, h)
    gran = [rgb(x) for x in ('#4e4e52', '#68686c', '#828286', '#9c9ca0', '#b8b8ba', '#d2d2d2')]
    cx, cy = (w - 1) / 2, (h - 1) / 2
    for y in range(h):
        for x in range(w):
            dx, dy = (x - cx) / (w / 2), (y - cy) / (h / 2)
            if flat and y < h * 0.3:
                dy = 0
            d = dx * dx + dy * dy * (0.9 if flat else 1.0) + noise(x, y, 3, seed) * 0.12
            if d > 1:
                continue
            side = dx * 0.55 + dy * 0.8
            k = 4 if side < -0.55 else 3 if side < -0.1 else 2 if side < 0.35 else 1 if side < 0.75 else 0
            if flat and y < h * 0.3:
                k = 4 if y < 2 or x < w * 0.25 else 3                  # its flat top, catching the light
            if d > 0.86 and side > 0.3:
                k = 0
            col = gran[k]
            n = hsh(x, y, seed + 380) % 17
            if n == 0:
                col = gran[min(5, k + 1)]
            elif n == 1:
                col = gran[max(0, k - 1)]
            if side < 0 and noise(x, y, 4, seed + 381) > 0.45:
                col = mix(col, rgb('#a8c070') if hsh(x // 2, y // 2, seed) % 3 else rgb('#e89a3a'), 0.55)    # lichen
            c.px(x, y, col)
    for k in range(1 + seed % 2):                                     # a crack
        x, y = int(cx + (hsh(k, 1, seed) % 5) - 2), int(h * 0.25)
        for i in range(int(h * 0.5)):
            if c.get(x, y):
                c.px(x, y, gran[0])
            y += 1
            x += (hsh(k, i, seed + 1) % 3) - 1
    return c


def marmot_sheet():
    """The marmot, in four frames of 14 by 14 (its feet at the middle of the bottom row): just its ears and eyes over
    the rocks, head and shoulders up, sat up on its haunches looking about, and whistling."""
    F = 14
    sheet = Cv(F * 4, F)
    fur = [rgb(x) for x in ('#3a2a1e', '#5a4230', '#7a5c40', '#9a7a56', '#c4a47c')]
    belly = rgb('#c8a67a')

    def body(c, ox, top):
        """Its head and as much of it as shows from row `top` down."""
        for y in range(top, F):
            for x in range(F):
                dx = (x - 6.5) / (4.5 if y > top + 4 else 3.4)
                if abs(dx) > 1:
                    continue
                k = 3 if dx < -0.3 else 1 if dx > 0.5 else 2
                if y == top:
                    k = min(4, k + 1)
                if y > top + 5 and abs(dx) < 0.4:
                    c.px(ox + x, y, belly)
                    continue
                c.px(ox + x, y, fur[k])
        c.px(ox + 4, top - 1, fur[2]); c.px(ox + 9, top - 1, fur[1])     # ears
        c.px(ox + 5, top + 2, rgb('#101010')); c.px(ox + 8, top + 2, rgb('#101010'))   # eyes
        c.px(ox + 5, top + 1, fur[4]); c.px(ox + 8, top + 1, fur[4])
        c.rect(ox + 6, top + 3, ox + 7, top + 4, rgb('#e0c8a0'))         # the pale muzzle
        c.px(ox + 6, top + 3, rgb('#2a1a14'))
    body(sheet, 0, 10)
    body(sheet, F, 5)
    body(sheet, F * 2, 1)
    body(sheet, F * 3, 1)
    sheet.rect(F * 3 + 6, 5, F * 3 + 7, 6, rgb('#2a1210'))              # its mouth open, whistling
    for k in (2, 3):                                                   # its paws held up in front
        sheet.px(F * k + 5, 8, fur[4]); sheet.px(F * k + 8, 8, fur[4])
    return sheet


def hawk_sheet():
    """A red-tailed hawk far off, circling: three frames of 13 by 7, wings up, level, down."""
    F, G = 13, 7
    sheet = Cv(F * 3, G)
    dark, mid, pale = rgb('#3a2418'), rgb('#6a4630'), rgb('#c89a6a')
    for k, lift in enumerate((-2, 0, 1)):
        ox = F * k
        sheet.rect(ox + 5, 3, ox + 7, 4, mid); sheet.px(ox + 6, 2, dark)          # its body and head
        sheet.px(ox + 6, 5, rgb('#a84a2a')); sheet.px(ox + 6, 6, rgb('#c0603a'))  # the red tail
        for j in range(1, 6):
            y = 3 + round(lift * j / 5)
            sheet.px(ox + 5 - j, y, dark if j > 3 else mid); sheet.px(ox + 7 + j, y, dark if j > 3 else mid)
            if j < 4:
                sheet.px(ox + 5 - j, y + 1, pale); sheet.px(ox + 7 + j, y + 1, pale)
    return sheet


def wildflowers(season, seed):
    """A small clump of the season's wildflowers on their stems, 9 by 7 (in winter, dead stalks and seed heads)."""
    pal = dict(summer=('#f2c230', '#9a6ad8', '#fdfbf4', '#e8506a'), spring=('#fdfbf4', '#f6b4cc', '#7aa2e8', '#f6d21c'),
               fall=('#8a6ad8', '#e8b82a', '#b48ae6', '#d8a030'), winter=('#8a6a42', '#6a5030', '#a08458'),
               snow=('#8a6a42', '#6a5030', '#a08458'))[season]           # (in winter, last year's seed heads)
    c = Cv(9, 7)
    stem = rgb('#3f7a3a') if season in ('summer', 'spring') else rgb('#6a7a3a') if season == 'fall' else rgb('#7a6448')
    for k in range(5):
        x = 1 + hsh(k, 1, seed) % 7
        top = 1 + hsh(k, 2, seed) % 3
        for y in range(top + 1, 7):
            c.px(x, y, stem)
        col = rgb(pal[hsh(k, 3, seed) % len(pal)])
        c.px(x, top, col); c.px(x - 1, top + 1, shade(col, 0.15)); c.px(x + 1, top + 1, shade(col, 0.25))
        c.px(x, top + 1, tint(col, 0.3))
    return c


def register_box():
    """The trail register: a little grey box on a stake with a hinged lid, a pencil on a string. 12 by 26."""
    c = Cv(12, 26)
    c.part(rows(5, 10, 6, 25), Mat('#7a5a3a', hi='#9a7a54', lo='#4a3420'), hi='l', lo='r')
    box = Mat('#7a8088', hi='#a8aeb6', lo='#4a5058')
    c.part(rows(0, 0, 11, 2), Mat('#8a9098', hi='#c0c6cc', lo='#5a6068'), hi='t', lo='b')
    c.part(rows(0, 3, 11, 10), box, hi='l', lo='rb')
    for x in range(2, 10, 2):
        c.px(x, 6, rgb('#e8e4d8'))
    c.rect(3, 8, 8, 8, rgb('#f2f0e6'))
    c.px(10, 11, rgb('#f2c230')); c.px(10, 12, rgb('#f2c230')); c.px(10, 13, rgb('#2a2a2a'))
    return c


def grass(season, seed, tall=8):
    """A tuft of thin mountain grass: fine blades leaning in the wind, olive at the foot and pale at the tips, a seed
    head or two. 11 wide, tall+2."""
    pal = dict(summer=('#3a5a2a', '#5a7a3a', '#86a052', '#b4c07a', '#dcd8a0'), spring=('#3a6a2e', '#5a8c3e', '#82ac54', '#a8c86e', '#e0e8b0'),
               fall=('#5a5a2a', '#7a7438', '#a09a4e', '#c4b86a', '#e4d6a0'), winter=('#6a5a3a', '#86744c', '#a08c5e', '#b8a474', '#d4c49a'),
               snow=('#6a5a3a', '#86744c', '#a08c5e', '#b8a474', '#d4c49a'))[season]
    g = [rgb(x) for x in pal]
    c = Cv(11, tall + 2)
    for k in range(6):
        lean = (hsh(k, seed, 91) % 7 - 2) * 0.5
        L = tall * (0.45 + (hsh(k, seed, 92) % 55) / 100)
        for i in range(int(L)):
            t = i / L
            x = 5 + round(lean * t * t * 2) + (k - 3) // 2
            c.px(x, tall + 1 - i, g[min(4, int(t * 4.2))])
        if hsh(k, seed, 93) % 3 == 0:
            x = 5 + round(lean * 2) + (k - 3) // 2
            c.px(x, tall + 1 - int(L), g[4])
    return c
