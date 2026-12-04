"""The downtown rooftop's own kit, for scripts/basement/rooftop.py (a file starting with _ is not a fit-out: the basement
script skips it). Each piece is a canvas of its own (mc.Cv) drawn in the house style: lit from the top left, a lit edge
and a shaded one on every part, texture in every material; the outline goes on when it is placed.

The skyline is drawn twice from one plan of the towers, so the two line up dot for dot: by day (glass catching the sky,
haze in the distance) and by night (dark towers, lit windows, neon, the bridge's lamps). Both have a clear sky: the page
(client/src/basement/rooftop.tsx) puts its own sky behind them by the hour, and fades the night one in over the day one.

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here."""
import math
import random

mc = rgb = mix = shade = tint = Mat = Cv = rows = ellipse = hsh = noise = None

SKY = 98                          # the sky band: rows 0..97 (the parapet's coping starts at 98)


def setup(m):
    global mc, rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise
    mc = m
    rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise = m.rgb, m.mix, m.shade, m.tint, m.Mat, m.Cv, m.rows, m.ellipse, m.hsh, m.noise


def C(h):
    return rgb(h) if isinstance(h, str) else h


def line(c, x0, y0, x1, y1, col, every=1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(0, int(n) + 1, every):
        c.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), col)


def mat(col, k=0.3):
    b = C(col)
    return Mat(b, hi=tint(b, k), lo=shade(b, k + 0.05))


TINY = {
    'A': '010 101 111 101 101', 'B': '110 101 110 101 110', 'C': '011 100 100 100 011', 'D': '110 101 101 101 110',
    'E': '111 100 110 100 111', 'F': '111 100 110 100 100', 'G': '011 100 101 101 011', 'H': '101 101 111 101 101',
    'I': '111 010 010 010 111', 'K': '101 101 110 101 101', 'L': '100 100 100 100 111', 'M': '101 111 111 101 101',
    'N': '110 101 101 101 101', 'O': '010 101 101 101 010', 'P': '110 101 110 100 100', 'R': '110 101 110 101 101',
    'S': '011 100 010 001 110', 'T': '111 010 010 010 010', 'U': '101 101 101 101 111', 'W': '101 101 111 111 101',
    'Y': '101 101 010 010 010', 'V': '101 101 101 101 010', 'X': '101 101 010 101 101', 'Z': '111 001 010 100 111',
    '0': '111 101 101 101 111', '1': '010 110 010 010 111', '2': '110 001 010 100 111', '3': '110 001 010 001 110',
    '4': '101 101 111 001 001', '5': '111 100 110 001 110', '6': '011 100 111 101 111', '7': '111 001 010 010 010',
    '8': '111 101 111 101 111', '9': '111 101 111 001 110', '.': '000 000 000 000 010', ' ': '000 000 000 000 000',
    '-': '000 000 111 000 000', '!': '010 010 010 000 010', "'": '010 010 000 000 000', 'c': '000 011 100 100 011',
}


def tiny(c, x, y, text, col):
    col = C(col)
    for ch in text:
        for r, ln in enumerate(TINY[ch].split()):
            for i, b in enumerate(ln):
                if b == '1':
                    c.px(x + i, y + r, col)
        x += 4


def tiny_w(text):
    return len(text) * 4 - 1


# ═════════════════════════════ the skyline ═════════════════════════════

DAY_SKY = [(118, 176, 236), (150, 196, 242), (200, 224, 244)]       # (only to tint the day glass: the page draws the sky)
DAY_HAZE = (196, 214, 232)
NIGHT_HAZE = (40, 40, 78)
NIGHT_GLOW = (92, 60, 70)                                          # the street's light coming up between the towers
LIT = [(255, 214, 128), (255, 232, 170), (255, 200, 110), (196, 220, 255), (255, 244, 214), (232, 176, 96)]


def sky_at(y):
    t = y / SKY
    return mix(DAY_SKY[0], DAY_SKY[1], t * 2) if t < 0.5 else mix(DAY_SKY[1], DAY_SKY[2], (t - 0.5) * 2)


class Sky:
    """Both pictures of the skyline at once: day and night canvases, and what the page needs to know about them."""

    def __init__(self, w):
        self.w = w
        self.d = Cv(w, SKY)
        self.n = Cv(w, SKY)
        self.wink = []          # windows the page may switch on and off at night: [x, y, w, h, r, g, b, lit]
        self.beacons = []       # red aircraft-warning lights: [x, y]
        self.neon = []          # [x, y, w, h, colour] boxes of lit signs (the page makes them buzz)
        self.lamps = []         # the bridge's lamps: [x, y]
        self.clock = None

    def both(self, x, y, cd, cn):
        if 0 <= x < self.w and 0 <= y < SKY:
            self.d.px(x, y, cd)
            self.n.px(x, y, cn)


def tower(S, x0, x1, top, layer, style, body, seed, lit_p=None, side=None):
    """One tower, front face and (to the right) its shaded side, from `top` down out of the band. layer 0 is far (in haze),
    1 the middle distance, 2 near. style: grid (punched windows), glass (bands of glazing), brick (windows with sills),
    deco (stone, tall slots between piers)."""
    body = C(body)
    sw = side if side is not None else (1, 2, 3)[layer]
    hz = (0.55, 0.3, 0.0)[layer]
    nb = mix((14, 18, 36), body, (0.16, 0.2, 0.24)[layer])
    lit_p = lit_p if lit_p is not None else (0.3, 0.4, 0.46)[layer]
    if layer == 0:
        cw, ch, ww, wh = 3, 3, 1, 1
    elif layer == 1:
        cw, ch, ww, wh = (4, 4, 2, 2) if style != 'glass' else (3, 4, 2, 2)
    else:
        cw, ch, ww, wh = {'grid': (4, 5, 2, 3), 'glass': (3, 4, 2, 3), 'brick': (5, 6, 2, 3), 'deco': (4, 6, 2, 4)}[style]
    face1 = x1 - sw
    for y in range(max(0, top), SKY):
        depth = max(0, (y - 70) / 28)                                  # the haze and the glow thicken toward the street
        for x in range(x0, x1 + 1):
            if not (0 <= x < S.w):
                continue
            onside = x > face1
            fx, fy = x - x0, y - top
            cd = body
            v = noise(x, y, 9, seed) * 0.05
            cd = tint(cd, v) if v > 0 else shade(cd, -v)
            if style == 'brick' and layer == 2:
                if (fy + (fx // 3) * 0) % 3 == 2 and hsh(x // 2, y, seed) % 3 == 0:
                    cd = shade(cd, 0.07)
            cn = nb
            win = None
            # windows
            gx, gy = (fx - 1) % cw, (fy - 2) % ch
            row, col = (fy - 2) // ch, (fx - 1) // cw
            inside = 2 <= fy and fx >= 1 and x <= face1 - 1
            if style == 'glass' and inside and gy < ch - 1:
                win = (row, col)
            elif style == 'deco' and inside and gx < ww and gy < ch - 2:
                win = (row, col)
            elif inside and gx < ww and gy < wh:
                win = (row, col)
            if win is not None and onside:
                win = None
            if win is not None:
                h = hsh(win[1] + x0 * 7, win[0] + seed * 13, 61 + seed)
                g = mix(sky_at(y - 20 + layer * 6), body, 0.3)
                if style == 'glass':
                    g = mix(sky_at(y - 30), (90, 130, 170), 0.35 + 0.15 * ((fx + fy // 2) % 9 == 0))
                    if (fx + fy) % 11 < 2:
                        g = tint(g, 0.25)                               # the sky's sheen sliding down the glass
                if h % 7 == 0:
                    g = mix(g, (232, 226, 210), 0.5)                    # blinds down
                elif h % 5 == 0:
                    g = shade(g, 0.2)
                if gx == 0 and gy == 0 and style != 'glass':
                    g = tint(g, 0.2)
                cd = g
                on = (h >> 4) % 1000 < lit_p * 1000
                lc = LIT[(h >> 2) % len(LIT)]
                if on:
                    cn = lc if not (gx == ww - 1 and ww > 1) else shade(lc, 0.12)
                    if layer == 0:
                        cn = mix(lc, nb, 0.35)
                else:
                    cn = mix(nb, (60, 70, 110), 0.25)
                if layer >= 1 and (gx == 0 and gy == 0) and h % 9 == 1 and len(S.wink) < 170:
                    S.wink.append([x, y, ww if style != 'glass' else min(cw - 1, 2), wh if style != 'glass' else ch - 1, lc[0], lc[1], lc[2], 1 if on else 0])
            else:
                if style == 'glass' and layer >= 1 and not onside:
                    cd = shade(body, 0.08)                              # the mullions and spandrels
                    cn = mix(nb, (40, 48, 80), 0.3)
            # the lit left edge, the cornice, the shaded side
            if x == x0:
                cd = tint(cd, 0.22); cn = tint(cn, 0.06)
            if onside:
                cd = shade(cd, 0.28 + 0.06 * (x - face1)); cn = shade(cn, 0.3)
            if fy == 0:
                cd = tint(cd, 0.3); cn = tint(nb, 0.12)
            elif fy == 1:
                cd = shade(cd, 0.14)
            # the distance
            cd = mix(cd, DAY_HAZE, min(0.85, hz + depth * 0.22))
            cn = mix(cn, NIGHT_HAZE, hz * 0.6)
            if depth > 0:
                cn = mix(cn, NIGHT_GLOW, depth * (0.25 + 0.15 * layer))
            S.both(x, y, cd, cn)


def roof_box(S, x0, x1, y0, y1, body, layer=2):
    """A plant room or a stair head on a tower's roof: a little box, lit on its left."""
    body = C(body)
    nb = mix((14, 18, 36), body, 0.2)
    hz = (0.55, 0.3, 0.0)[layer]
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            cd = tint(body, 0.2) if x == x0 or y == y0 else shade(body, 0.25) if x == x1 else body
            S.both(x, y, mix(cd, DAY_HAZE, hz), mix(nb, NIGHT_HAZE, hz * 0.6))


def antenna(S, x, y0, y1, beacon=True, layer=2):
    for y in range(y0, y1 + 1):
        S.both(x, y, mix((90, 96, 108), DAY_HAZE, (0.5, 0.25, 0)[layer]), (30, 32, 50))
        if (y - y0) % 5 == 0 and y > y0 + 2:
            S.both(x - 1, y, (110, 116, 128), (36, 38, 58)); S.both(x + 1, y, (70, 76, 88), (26, 28, 44))
    if beacon:
        S.both(x, y0 - 1, (200, 60, 60), (255, 70, 70))
        S.beacons.append([x, y0 - 1])


def tank(S, x0, y_foot, layer=1):
    """A wooden water tank on a tower's roof, as big cities have: legs, a staved barrel, a cone."""
    hz = (0.55, 0.3, 0.0)[layer]
    for y in range(y_foot - 4, y_foot + 1):
        for x in (x0 + 1, x0 + 7):
            S.both(x, y, mix((70, 66, 64), DAY_HAZE, hz), (24, 24, 36))
    for y in range(y_foot - 11, y_foot - 4):
        for x in range(x0, x0 + 9):
            c = (150, 104, 66) if x > x0 else (186, 136, 92)
            if x == x0 + 8:
                c = (110, 74, 46)
            if (y - y_foot) % 3 == 0:
                c = shade(c, 0.2)
            S.both(x, y, mix(c, DAY_HAZE, hz), mix((30, 26, 36), NIGHT_HAZE, hz * 0.5))
    for k in range(4):
        for x in range(x0 + k, x0 + 9 - k):
            S.both(x, y_foot - 12 - k, mix((104, 80, 66), DAY_HAZE, hz), (28, 24, 34))


def sign_letters(S, x, y, text, day, night, core, vertical=False, k=1):
    """Neon letters on a dark frame: by day the tubes are pale glass, by night lit."""
    pts = []
    for i, ch in enumerate(text):
        rws = mc_font(ch)
        ox, oy = (x, y + i * (len(rws) + 2) * k) if vertical else (x + i * (len(rws[0]) + 1) * k, y)
        for r, ln in enumerate(rws):
            for j, b in enumerate(ln):
                if b == '1':
                    for a in range(k):
                        for bb in range(k):
                            pts.append((ox + j * k + a, oy + r * k + bb, r == 0 or (r > 0 and rws[r - 1][j] != '1')))
    for px, py, top in pts:
        S.both(px, py, C(day), C(core) if top else C(night))
    return pts


def mc_font(ch):
    return mc.SIGN_FONT[ch].split() if hasattr(mc, 'SIGN_FONT') else TINY[ch].split()


def frame_box(S, x0, y0, x1, y1, day='#3a3e4a', night='#16182a'):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            e = x in (x0, x1) or y in (y0, y1)
            S.both(x, y, shade(C(day), 0.2) if e else C(day), C(night))


def skyline(w):
    """The city across the top: far towers in haze, the middle distance, the river and its bridge, the near towers (a
    clock tower, an art deco needle, a hotel with its neon, the tallest with its mast), each with hundreds of windows."""
    S = Sky(w)
    rng = random.Random(11)
    # the far city: a long ridge of towers in haze
    x = -4
    k = 0
    while x < w:
        tw = rng.randint(9, 24)
        top = rng.randint(34, 66)
        style = rng.choice(('grid', 'glass', 'grid', 'brick'))
        body = rng.choice(('#8a94a8', '#9aa0ae', '#7e8aa0', '#a49c98', '#8c9ab0'))
        tower(S, x, x + tw, top, 0, style, body, 100 + k)
        if rng.random() < 0.25:
            antenna(S, x + tw // 2, top - rng.randint(5, 10), top - 1, beacon=rng.random() < 0.5, layer=0)
        x += tw + rng.randint(-3, 2)
        k += 1
    # the middle distance
    mids = [(-2, 30, 40, 'brick', '#8a6e60'), (36, 62, 28, 'grid', '#6f7f96'), (70, 94, 44, 'glass', '#5a7898'), (226, 250, 30, 'grid', '#7a8292'),
            (252, 270, 48, 'brick', '#9a7262'), (300, 326, 36, 'glass', '#4f6f90'), (330, 352, 52, 'grid', '#8890a0'), (356, 380, 40, 'brick', '#866c62'),
            (384, 404, 30, 'glass', '#5c7a9a'), (404, 424, 46, 'grid', '#7a8496'), (470, 496, 26, 'grid', '#6a7a8e'), (498, 530, 50, 'brick', '#8e7464')]
    for i, (a, b, top, style, body) in enumerate(mids):
        tower(S, a, b, top, 1, style, body, 200 + i)
    tank(S, 340, 51, layer=1)
    antenna(S, 312, 22, 35, layer=1)
    antenna(S, 236, 20, 29, layer=1)
    roof_box(S, 260, 266, 43, 47, '#8a6a5a', layer=1)
    # the river and the bridge across the gap
    for y in range(84, SKY):
        for xx in range(286, 436):
            t = (y - 84) / 14
            cd = mix((120, 150, 180), (92, 120, 150), t)
            if hsh(xx // 3, y, 7) % 7 == 0:
                cd = tint(cd, 0.25)
            cn = mix((14, 18, 40), (20, 24, 50), t)
            if hsh(xx // 2, y, 8) % 9 == 0:
                cn = (70, 60, 70)
            S.both(xx, y, cd, cn)
    for xx in range(286, 436):                                           # the far bank's embankment
        S.both(xx, 83, (150, 146, 140), (40, 40, 60)); S.both(xx, 84, (110, 108, 104), (28, 28, 44))
    deck = 76
    p1, p2 = 316, 404
    for px_ in (p1, p2):                                                 # the two pylons
        for y in range(48, SKY):
            for xx in range(px_ - 2, px_ + 3):
                cd = (176, 170, 160) if xx == px_ - 2 else (140, 134, 126) if xx < px_ + 2 else (100, 96, 92)
                if y in (50, 51, 62):
                    cd = (120, 116, 110)
                S.both(xx, y, mix(cd, DAY_HAZE, 0.2), (34, 34, 52))
        S.beacons.append([px_, 47]); S.both(px_, 47, (200, 60, 60), (255, 70, 70))
    for xx in range(282, 440):                                           # the main cable: a catenary between the pylons, out to the banks
        if p1 <= xx <= p2:
            u = (xx - p1) / (p2 - p1)
            cy = 50 + (1 - (2 * u - 1) ** 2) * 22
        elif xx < p1:
            cy = 50 + (p1 - xx) / (p1 - 282) * 24
        else:
            cy = 50 + (xx - p2) / (439 - p2) * 24
        S.both(xx, round(cy), (88, 86, 92), (60, 54, 70))
        if xx % 4 == 0 and round(cy) < deck:
            for y in range(round(cy) + 1, deck):
                S.both(xx, y, mix((120, 118, 124), DAY_HAZE, 0.35), (34, 34, 50))
    for xx in range(282, 440):                                           # the deck: a lit road with a rail along it
        S.both(xx, deck, (168, 162, 154), (60, 54, 64))
        S.both(xx, deck + 1, (120, 116, 112), (26, 26, 40))
        S.both(xx, deck + 2, (86, 84, 82), (20, 20, 34))
        if xx % 6 == 2:
            S.both(xx, deck - 1, (200, 196, 180), (255, 220, 150))
            S.lamps.append([xx, deck - 1])
        if xx % 6 == 2:
            S.n.px(xx, deck + 3, (110, 80, 60))                              # each lamp's light on the water below
            S.n.px(xx, deck + 9 + (xx % 3), (90, 70, 60))
    # the near city
    tower(S, -6, 34, 40, 2, 'brick', '#9a6a54', 300)                     # (mostly behind the water tower)
    roof_box(S, 6, 16, 34, 39, '#7a5444')
    tower(S, 92, 128, 24, 2, 'glass', '#4a6a8e', 301)
    antenna(S, 104, 12, 23)
    tower(S, 132, 162, 46, 2, 'brick', '#a87458', 302)
    # the hotel's sign, down its right side
    frame_box(S, 163, 44, 171, 89, '#30323e', '#121220')
    pts = sign_letters(S, 165, 47, 'HOTEL', '#d8c8d0', '#ff4aa8', '#ffd0ec', vertical=True)
    S.neon.append([163, 44, 9, 46, '#ff4aa8'])
    # the clock tower: a stone shaft, the clock, a copper spire
    tower(S, 178, 204, 22, 2, 'deco', '#c8b89a', 303, side=3)
    for y in range(4, 22):                                               # the spire
        half = (y - 4) / 18 * 12
        for xx in range(round(191 - half), round(191 + half) + 1):
            cd = (96, 168, 140) if xx < 191 else (62, 122, 102)
            if xx == round(191 - half):
                cd = (150, 210, 180)
            S.both(xx, y, cd, (22, 34, 40))
    S.both(191, 2, (200, 180, 120), (60, 54, 40)); S.both(191, 3, (200, 180, 120), (60, 54, 40))
    for y in range(22, 40):                                              # the belfry: a band of stone, the clock in it
        for xx in range(178, 205):
            if y in (22, 39):
                S.both(xx, y, (226, 214, 190), (46, 44, 56))
            elif 23 <= y <= 38:
                S.both(xx, y, (204, 192, 168) if xx > 178 else (230, 220, 200), (30, 30, 46))
    cx, cy, r = 191, 31, 7
    for y in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            d = math.hypot(xx - cx, y - cy)
            if d <= r + 0.3:
                cd = (246, 242, 230) if d < r - 0.8 else (70, 60, 50)
                cn = (255, 236, 180) if d < r - 0.8 else (90, 70, 40)
                S.both(xx, y, cd, cn)
    for k in range(12):                                                  # the hour marks
        a = k / 12 * math.tau
        xx, yy = round(cx + math.sin(a) * (r - 2)), round(cy - math.cos(a) * (r - 2))
        S.both(xx, yy, (60, 54, 50), (150, 110, 60))
    S.clock = [cx, cy, r]
    # the art deco needle: setbacks and a spire, stone piers between tall windows
    tower(S, 214, 262, 40, 2, 'deco', '#d8cdb8', 304)
    tower(S, 222, 254, 26, 2, 'deco', '#d8cdb8', 305)
    tower(S, 230, 246, 14, 2, 'deco', '#dcd2be', 306, side=2)
    for y in range(0, 14):
        half = max(0, (y - 1) / 13 * 4)
        for xx in range(round(238 - half), round(238 + half) + 1):
            S.both(xx, y, (232, 228, 214) if xx <= 238 else (180, 172, 156), (40, 40, 56))
    S.beacons.append([238, 0]); S.both(238, 0, (200, 60, 60), (255, 70, 70))
    # the diner-sign tower with EAT on its roof
    tower(S, 266, 296, 56, 2, 'grid', '#7a8a7a', 307)
    frame_box(S, 270, 44, 292, 54, '#3a3e4a', '#14161e')
    for xx in (273, 289):
        for y in range(55, 57):
            S.both(xx, y, (60, 60, 70), (20, 20, 30))
    sign_letters(S, 273, 46, 'EAT', '#e8d0c0', '#ff6a3a', '#ffe0c0')
    S.neon.append([270, 44, 23, 11, '#ff6a3a'])
    # the tallest: glass, a crown of fins and a mast
    tower(S, 432, 476, 10, 2, 'glass', '#3e5c80', 308)
    for xx in range(432, 477, 4):                                        # the crown's fins
        for y in range(4, 10):
            S.both(xx, y, (170, 190, 210), (40, 50, 80))
    antenna(S, 454, 0, 9)
    # the near right: an apartment block with LOFTS on its roof
    tower(S, 480, 532, 46, 2, 'brick', '#8e5a4a', 309)
    frame_box(S, 484, 33, 516, 43, '#3a3e4a', '#14161e')
    for xx in (488, 512):
        S.both(xx, 44, (60, 60, 70), (20, 20, 30)); S.both(xx, 45, (60, 60, 70), (20, 20, 30))
    sign_letters(S, 486, 35, 'LOFTS', '#d0e4e8', '#3ae8ff', '#d8fcff')
    S.neon.append([484, 33, 33, 11, '#3ae8ff'])
    tank(S, 470, 45, layer=2) if False else None
    # a low block between, in the gap's near corner, with a plant room
    tower(S, 412, 432, 66, 2, 'grid', '#8a8478', 310)
    roof_box(S, 416, 424, 60, 65, '#6a645a')
    return S


# ═════════════════════════════ the roof's pieces ═════════════════════════════

def water_tower():
    """The water tower on its legs: a cedar barrel bound with steel hoops, a conical roof with a finial and a hatch, a
    ladder up its side, on a steel stand of four legs with X braces. 64 wide, 140 tall; its foot is the bottom row."""
    w, h = 64, 140
    c = Cv(w, h)
    steel = Mat('#5a5e68', hi='#8a8e98', lo='#30323a')
    rust = C('#8a4a2a')
    # the stand: four legs (two seen at the front, two behind them inset), braces, a deck under the tank
    leg_top = 74
    for lx in (12, 48):                                                  # the back pair, darker, inset
        c.part(rows(lx, leg_top, lx + 2, h - 12), Mat('#44464e', hi='#5e6068', lo='#26282e'), hi='l', lo='r')
    for lx in (4, 56):
        c.part(rows(lx, leg_top, lx + 3, h - 3), steel, hi='l', lo='r')
        c.part(rows(lx - 2, h - 4, lx + 5, h - 1), Mat('#a8a49a', hi='#c8c4ba', lo='#7a766e'), hi='t', lo='b')    # concrete feet
    for y0, y1 in ((leg_top + 4, 104), (104, h - 6)):
        line(c, 7, y0, 56, y1, steel.lo); line(c, 56, y0, 7, y1, steel.base)
        line(c, 7, y0 + 1, 56, y1 + 1, shade(steel.lo, 0.2))
    for y in (104, h - 6):
        c.part(rows(4, y, 59, y + 1), steel, hi='t', lo='b')
    c.part(rows(0, leg_top - 4, 63, leg_top), Mat('#7a6a56', hi='#a08a6e', lo='#4a3e30'), hi='t', lo='b')    # the deck
    for x in range(1, 63, 4):
        c.px(x, leg_top - 2, C('#4a3e30'))
    # the barrel
    top, bot = 22, leg_top - 5
    cedar = [C(v) for v in ('#5e3e2a', '#714c34', '#855e40', '#98704e', '#ac8460')]
    for y in range(top, bot + 1):
        for x in range(3, 61):
            u = (x - 3) / 57
            k = 3 if u < 0.18 else 4 if u < 0.3 else 2 if u < 0.62 else 1 if u < 0.85 else 0
            if (x - 3) % 5 == 0:
                k = max(0, k - 1)                                         # the joints between staves
            col = cedar[k]
            if hsh(x, y // 3, 5) % 13 == 0:
                col = shade(col, 0.12)
            if hsh(x // 5, y, 6) % 23 == 0:
                col = tint(col, 0.1)
            if y > bot - 6 and hsh(x, y, 7) % 3 == 0:
                col = mix(col, C('#3a2a20'), 0.3)                         # damp at the foot
            c.px(x, y, col)
    for hy in (top + 4, top + 14, top + 24, top + 33, top + 41, bot - 2):   # the hoops
        for x in range(2, 62):
            u = (x - 2) / 59
            c.px(x, hy, C('#2a2a30') if u > 0.8 else C('#5a5a62') if u > 0.4 else C('#8a8a92'))
            if hsh(x, hy, 8) % 5 == 0:
                c.px(x, hy + 1, rust)
    # the roof: a shallow cone with its shingles, lit on the left, a hatch and a finial
    for y in range(4, top + 2):
        half = 4 + (y - 4) / (top - 2) * 30
        for x in range(round(32 - half), round(32 + half) + 1):
            u = (x - 32 + half) / (2 * half)
            col = C('#5a4a40') if u > 0.7 else C('#7a6656') if u > 0.35 else C('#9a8470')
            if (y + (x // 3) % 2) % 3 == 0:
                col = shade(col, 0.14)
            if y == top + 1:
                col = C('#3a2e26')
            c.px(x, y, col)
    c.part(rows(28, 12, 36, 17), Mat('#6a5a4a', hi='#8a7a68', lo='#3a3028'), hi='tl', lo='rb')            # the hatch
    c.part(rows(31, 0, 33, 4), Mat('#c8a050', hi='#f0d080', lo='#8a6a2a'), hi='l', lo='r')             # the finial
    # the ladder up its right side
    for x in (52, 57):
        for y in range(top - 2, h - 4):
            c.px(x, y, C('#3a3c44') if x == 57 else C('#6a6e78'))
    for y in range(top, h - 4, 4):
        for x in range(52, 58):
            c.px(x, y, C('#585c66'))
    return c


def ac_unit(w=44):
    """A rooftop condenser seen from above and in front: its grey top with the round fan grille in it (the page turns
    the fan), louvred sides, a pipe run out of its side. w wide, 40 tall; returns it and the fan's middle and radii."""
    h = 40
    c = Cv(w, h)
    body = Mat('#b4b8b8', hi='#d8dcda', lo='#7a7e80')
    c.part(rows(0, 0, w - 1, 15), Mat('#c4c8c6', hi='#e4e8e6', lo='#8a8e90'), hi='tl', lo='rb')          # the top
    c.part(rows(0, 16, w - 1, h - 4), body, hi='l', lo='rb')                                           # the front
    for y in range(18, h - 5, 2):                                                                      # louvres
        for x in range(3, w - 3):
            c.px(x, y, shade(body.base, 0.2))
            c.px(x, y + 1, tint(body.base, 0.08))
    c.part(rows(w - 14, 20, w - 4, 28), Mat('#9a9e9e', hi='#c0c4c2', lo='#6a6e70'), hi='tl', lo='rb')  # the service panel
    c.px(w - 12, 22, C('#e8c030')); c.px(w - 11, 22, C('#e8c030'))
    fx, fy, rx, ry = w // 2 - 2, 8, w // 2 - 6, 6
    for y in range(fy - ry, fy + ry + 1):
        for x in range(fx - rx, fx + rx + 1):
            d = ((x - fx) / rx) ** 2 + ((y - fy) / ry) ** 2
            if d <= 1:
                col = C('#2a2c32') if d > 0.82 else C('#16181c')
                if d <= 0.82 and ((x - fx) % 3 == 0 or (y - fy) % 2 == 0):
                    col = C('#4a4c54')                                                                # the grille over it
                c.px(x, y, col)
    c.part(rows(fx - 1, fy - 1, fx + 1, fy + 1), Mat('#6a6c74', hi='#9a9ca4', lo='#3a3c44'), hi='tl', lo='rb')
    for x in (2, w - 4):                                                                               # its feet on rails
        c.part(rows(x, h - 4, x + 2, h - 1), Mat('#4a4c54', hi='#6a6c74', lo='#2a2c32'), hi='t', lo='b')
    c.rect(1, h - 2, w - 2, h - 2, C('#3a3c44'))
    return c, (fx, fy, rx, ry)


def stairhead():
    """The stair head: a brick box with a flat roof and its coping (the stairs come up inside), a grey steel door with a
    push bar and a little caged lamp over it, a stencilled ROOF, conduits up its face. 72 wide, 66 tall; returns it, the
    door's box and the lamp, from its top-left."""
    w, h = 72, 66
    c = Cv(w, h)
    roof_y = 12
    # the roof slab, seen from above: tar paper, its coping lit along the front
    c.part(rows(0, 0, w - 1, roof_y), Mat('#5a5652', hi='#7a7470', lo='#3a3634'), hi='tl', lo='')
    for y in range(1, roof_y - 1):
        for x in range(1, w - 1):
            if hsh(x, y, 40) % 9 == 0:
                c.px(x, y, C('#6a6460'))
            elif hsh(x, y, 41) % 11 == 0:
                c.px(x, y, C('#48443f'))
    c.part(rows(0, roof_y - 1, w - 1, roof_y + 2), Mat('#c8c0b0', hi='#e8e0d0', lo='#8a8478'), hi='t', lo='b')   # the coping
    # the brick face
    br = [C(v) for v in ('#8a4a36', '#9a5440', '#a86048', '#b46a50')]
    for y in range(roof_y + 3, h):
        for x in range(w):
            r = (y - roof_y - 3) // 3
            off = 4 if r % 2 else 0
            bx, by = (x + off) % 8, (y - roof_y - 3) % 3
            if by == 2 or bx == 7:
                col = C('#6a5a50')
            else:
                col = br[hsh((x + off) // 8, r, 42) % 4]
                if by == 0:
                    col = tint(col, 0.08)
            if x < 2:
                col = tint(col, 0.15)
            elif x > w - 4:
                col = shade(col, 0.25)
            if y > h - 4:
                col = shade(col, 0.2)
            c.px(x, y, col)
    # the door: steel in a frame, a push bar, a kick plate, a small window with wire in it
    dx0, dx1, dy0 = 20, 40, 24
    c.part(rows(dx0 - 2, dy0 - 2, dx1 + 2, h - 1), Mat('#4a4c54', hi='#6a6c74', lo='#2a2c32'), hi='tl', lo='rb')
    c.part(rows(dx0, dy0, dx1, h - 1), Mat('#8a9098', hi='#b4bac2', lo='#5a6068'), hi='tl', lo='rb')
    for y in range(dy0 + 2, h - 2, 7):
        c.rect(dx0 + 2, y, dx1 - 2, y, C('#7a8088'))
    c.part(rows(dx0 + 5, dy0 + 4, dx0 + 14, dy0 + 11), Mat('#3a4a5a', hi='#7a9aba', lo='#1a2a3a'), hi='tl', lo='rb')
    for k in range(dx0 + 6, dx0 + 14, 3):
        c.rect(k, dy0 + 5, k, dy0 + 10, C('#8a9aaa'))
    c.rect(dx0 + 2, dy0 + 20, dx1 - 2, dy0 + 21, C('#d8dce2')); c.rect(dx0 + 2, dy0 + 22, dx1 - 2, dy0 + 22, C('#4a4e56'))   # the push bar
    c.rect(dx0 + 1, h - 6, dx1 - 1, h - 2, C('#a8acb2'))
    c.px(dx1 - 3, dy0 + 16, C('#e8e8ec'))
    tiny(c, dx0 + 3, dy0 - 9 + 1, 'ROOF', '#f0e8d8')
    # a wall lamp beside the door, clear of the lettering: a bracket, a hood, a frosted glass under it
    lx, ly = dx1 + 6, dy0 + 2
    c.rect(lx - 2, ly + 1, lx - 1, ly + 1, C('#3a3c44'))
    c.part(rows(lx - 2, ly - 2, lx + 2, ly), Mat('#3a3c44', hi='#5a5c64', lo='#1a1c22'), hi='t', lo='b')
    c.rect(lx - 1, ly + 1, lx + 1, ly + 4, C('#fff0c0')); c.rect(lx - 1, ly + 1, lx - 1, ly + 3, C('#ffffff'))
    # conduits and a junction box up the face to its right
    for y in range(roof_y + 4, h - 2):
        c.px(52, y, C('#9a9ea6')); c.px(53, y, C('#6a6e76'))
        c.px(58, y, C('#9a9ea6')); c.px(59, y, C('#6a6e76'))
    c.part(rows(50, 30, 61, 38), Mat('#8a8e96', hi='#aeb2ba', lo='#5a5e66'), hi='tl', lo='rb')
    c.px(55, 33, C('#e8c030'))
    return c, (dx0, dy0, dx1 - dx0 + 1, h - dy0), (lx, ly + 3)


def pigeon_loft():
    """A pigeon loft for the stair head's roof: a little shed of painted boards, a pitched roof of tin, a wire-fronted
    landing board where the birds go in and out, two pigeons on its ridge. 56 wide, 40 tall."""
    w, h = 56, 40
    c = Cv(w, h)
    board = [C(v) for v in ('#d8d0c0', '#c8c0b0', '#b0a898', '#e8e2d4')]
    for y in range(12, h - 2):
        for x in range(2, w - 2):
            k = 0 if x % 4 else 2
            if x < 4:
                k = 3
            elif x > w - 5:
                k = 2
            col = board[k]
            if hsh(x // 4, y // 2, 50) % 11 == 0:
                col = shade(col, 0.1)
            c.px(x, y, col)
    # the tin roof: two slopes, corrugated
    for y in range(0, 13):
        for x in range(0, w):
            if abs(x - w // 2) <= y * 2.4 + 3:
                lit = x < w // 2
                col = C('#b8bcc4') if lit else C('#7e828c')
                if x % 3 == 0:
                    col = shade(col, 0.15)
                if y == 12:
                    col = C('#4a4c54')
                c.px(x, y, col)
    for x in range(w // 2 - 2, w // 2 + 3):
        c.px(x, 0, C('#d8dce2'))
    # the wire front and landing board
    c.part(rows(8, 16, w - 9, 30), Mat('#2a2826', hi='#3a3834', lo='#1a1816'), hi='tl', lo='rb')
    for y in range(17, 30):
        for x in range(9, w - 9):
            if (x + y) % 3 == 0 or (x - y) % 3 == 0:
                c.px(x, y, C('#8a8c92'))
    c.part(rows(4, 31, w - 5, 33), Mat('#a08060', hi='#c8a880', lo='#6a5034'), hi='t', lo='b')
    for x in (6, w - 8):
        c.rect(x, h - 3, x + 1, h - 1, C('#4a3a2a'))
    # two pigeons on the ridge
    for bx, flip in ((w // 2 - 9, False), (w // 2 + 4, True)):
        pg = pigeon_frame(0)
        if flip:
            pg = pg.flipped()
        c.paste(pg, bx, -3)
    # one on the landing board
    c.paste(pigeon_frame(1), 14, 25)
    return c


def pigeon_frame(k):
    """A town pigeon, 8 x 7: grey with a darker head, a green-violet sheen at its neck, pink feet. k: 0 standing,
    1 pecking, 2 and 3 wings up and down (flying)."""
    c = Cv(8, 7)
    g, d, l, n, f = C('#8a8e9a'), C('#5a5e6a'), C('#b4b8c2'), C('#6aa090'), C('#e88a8a')
    if k == 0:
        c.ascii(['.dd.....', 'dddn....', '.nlggg..', '.lgggggd', '..ggggdd', '...f.f..'], dict(d=d, n=n, l=l, g=g, f=f), oy=1)
    elif k == 1:
        c.ascii(['........', '..lggg..', '.nlggggd', 'ddggggdd', 'dd.f.f..'], dict(d=d, n=n, l=l, g=g, f=f), oy=2)
    elif k == 2:
        c.ascii(['l.....l.', 'll...ll.', '.lgggl..', 'ddgggggd', '.n.ggd..'], dict(d=d, n=n, l=l, g=g, f=f), oy=1)
    else:
        c.ascii(['........', '.dgggggd', 'ddgggggd', '.lll.ll.', 'll....l.'], dict(d=d, n=n, l=l, g=g, f=f), oy=1)
    return c


def pigeon_sheet():
    """The pigeons for the page: four frames, each 8 x 7 with a dot of room, side by side (36 x 7)."""
    c = Cv(36, 7)
    for k in range(4):
        c.paste(pigeon_frame(k), k * 9, 0)
    return c


def fan_blades(r=12):
    """A condenser fan's blades for the page to turn: four broad blades round a hub, dark grey, 2r+1 square."""
    s = 2 * r + 1
    c = Cv(s, s)
    for y in range(s):
        for x in range(s):
            dx, dy = x - r, y - r
            d = math.hypot(dx, dy)
            if d > r or d < 1.5:
                continue
            a = (math.atan2(dy, dx) % (math.pi / 2)) / (math.pi / 2)
            if a < 0.55:
                col = C('#5a5e68') if a < 0.15 else C('#40444c')
                if d > r - 1.2:
                    col = C('#2a2c32')
                c.px(x, y, col)
    for y in range(r - 2, r + 3):
        for x in range(r - 2, r + 3):
            if math.hypot(x - r, y - r) <= 2.2:
                c.px(x, y, C('#8a8e98') if x <= r and y <= r else C('#50545c'))
    return c


def skylight():
    """A hipped glass skylight on a kerb of galvanised flashing: four panes of wired glass in an aluminium frame, the light
    from the stairwell below coming up through them. 52 wide, 30 tall."""
    w, h = 52, 30
    c = Cv(w, h)
    kerb = Mat('#a8acb2', hi='#d0d4da', lo='#6a6e76')
    c.part(rows(0, h - 9, w - 1, h - 1), kerb, hi='tl', lo='rb')
    for x in range(2, w - 2, 6):
        c.px(x, h - 5, C('#8a8e96'))
    # the glass: a ridge along the top, four sloped panes
    ridge_y, ry0 = 4, h - 9
    for y in range(0, ry0):
        for x in range(2, w - 2):
            inset = max(0, (ridge_y - y)) * 3
            if not (2 + inset <= x <= w - 3 - inset):
                continue
            left = x < w // 2
            col = C('#9ac4d8') if y < ridge_y else C('#7aa8c4') if left else C('#5a86a4')
            if y >= ridge_y:
                t = (y - ridge_y) / (ry0 - ridge_y)
                col = mix(col, C('#e8d8a8'), 0.15 + 0.35 * t)               # the warm light from below
            if (x + y * 2) % 9 == 0 and y >= ridge_y:
                col = tint(col, 0.35)                                       # the sheen
            if (x - 2) % 4 == 0 and (y % 4 == 0):
                col = shade(col, 0.1)                                       # the wire in it
            c.px(x, y, col)
    for x in range(2, w - 2):                                               # the frame: ridge, a bar down the middle, its foot
        c.px(x, ridge_y, C('#d8dce2'))
        c.px(x, ry0 - 1, C('#8a8e96'))
    for y in range(ridge_y, ry0):
        for x in (w // 2 - 1, w // 2, 12, w - 13):
            c.px(x, y, C('#c8ccd2') if x != w // 2 else C('#7a7e86'))
    return c


def telescope():
    """A coin-op viewer on a post, seen from behind as one stands at it: a green enamel head like a pair of binoculars
    (the two lens hoods out toward the city, the two eyepieces and the visor toward us), the coin box under it with its
    slot, on a yoke and a fluted post bolted to a round foot. 24 wide, 40 tall; its foot is the bottom row."""
    w, h = 24, 40
    c = Cv(w, h)
    green = Mat('#3a8a62', hi='#7ac89a', lo='#1e4e38')
    dark = Mat('#24262c', hi='#4a4c54', lo='#121418')
    steel = Mat('#8a8e98', hi='#c4c8d0', lo='#50545c')
    c.part(rows(10, 22, 13, h - 5), steel, hi='l', lo='r')                                   # the post
    for y in range(24, h - 6, 3):
        c.px(11, y, steel.lo)
    c.part(rows(6, h - 5, 17, h - 1), Mat('#6a6e78', hi='#9a9ea8', lo='#3a3e46'), hi='t', lo='b')     # its foot
    c.px(7, h - 3, steel.hi); c.px(16, h - 3, steel.lo)
    c.part(rows(7, 17, 16, 21), steel, hi='t', lo='b')                                     # the yoke
    for lx in (2, 13):                                                                   # the two barrels and their hoods
        c.part(rows(lx, 0, lx + 8, 3), dark, hi='t', lo='b')
        c.part(rows(lx, 4, lx + 8, 13), green, hi='tl', lo='rb')
        c.rect(lx + 1, 6, lx + 7, 6, tint(green.hi, 0.2))
    c.part(rows(9, 5, 14, 12), green, hi='t', lo='b')                                    # the bridge between them
    c.part(rows(3, 13, 20, 15), dark, hi='t', lo='b')                                    # the visor
    for ex in (5, 15):
        c.part(rows(ex, 14, ex + 3, 16), Mat('#3a3c44', hi='#6a6c74', lo='#1a1c22'), hi='t', lo='b')
    c.part(rows(8, 22, 15, 28), Mat('#c8a040', hi='#f0d070', lo='#8a6a20'), hi='tl', lo='rb')         # the coin box
    c.rect(10, 24, 13, 24, C('#2a2010'))
    tiny(c, 9, 26, '', '#2a2010')
    c.px(11, 27, C('#fff0a0'))
    return c


def crate():
    """A wooden crate of fireworks with its lid propped against it: rockets on sticks standing up in it, their red and
    blue and gold cones, a stencilled warning; a steel launch tube clamped to the coping beside it. 34 wide, 34 tall."""
    w, h = 34, 34
    c = Cv(w, h)
    wood = Mat('#b8885a', hi='#d8a878', lo='#7a5632')
    # the rockets standing in it
    cols = ('#d83a3a', '#3a6ad8', '#e8c030', '#3ab868', '#c83ad8', '#e87a2a', '#f4f1e6')
    for k, x in enumerate(range(4, 24, 3)):
        top = 2 + (k * 5) % 7
        c.rect(x + 1, top + 6, x + 1, 18, C('#c8b08a'))                        # the stick
        col = C(cols[k % len(cols)])
        c.part(rows(x, top + 2, x + 2, top + 7), Mat(col, hi=tint(col, 0.3), lo=shade(col, 0.3)), hi='l', lo='r')
        c.px(x + 1, top + 1, tint(col, 0.2)); c.px(x + 1, top, C('#f4f1e6'))
    # the crate: slats, a lit top edge, corner posts
    c.part(rows(0, 16, 27, h - 1), wood, hi='tl', lo='rb')
    for y in (20, 25, 30):
        c.rect(1, y, 26, y, wood.lo)
    for x in (1, 25):
        c.rect(x, 17, x + 1, h - 2, shade(wood.base, 0.12))
    c.rect(4, 28, 22, 28, C('#e8c030'))
    # the launch tube
    tube = Mat('#5a5e68', hi='#8a8e98', lo='#30323a')
    c.part(rows(29, 6, 32, h - 1), tube, hi='l', lo='r')
    c.part(rows(28, 4, 33, 6), Mat('#2a2c32', hi='#4a4c54', lo='#14161a'), hi='t', lo='b')
    c.rect(28, 20, 33, 21, C('#c8a040'))
    return c


def chalkboard():
    """A chalkboard on an A-frame: its slate in a wooden frame, TONIGHT chalked across the top and what is on under it
    (fireworks at dusk, a rocket and its stars drawn beside), chalk on the ledge. 60 wide, 40 tall."""
    w, h = 60, 40
    c = Cv(w, h)
    wood = Mat('#8a6040', hi='#b88a5e', lo='#4e3420')
    for x0, x1 in ((5, 1), (w - 6, w - 2)):
        line(c, x0, 32, x1, h - 1, wood.lo)
        line(c, x0 + 1, 32, x1 + 1, h - 1, wood.base)
    c.part(rows(0, 0, w - 1, 33), wood, hi='tl', lo='rb')
    for y in range(2, 32):
        for x in range(2, w - 2):
            col = C('#2e3a34')
            if hsh(x, y, 70) % 7 == 0:
                col = C('#3a4840')                                           # old chalk rubbed in
            elif hsh(x // 6, y // 4, 71) % 9 == 0:
                col = C('#34423a')
            c.px(x, y, col)
    # (a row lower than the string lights, and short of the pergola post that stands over the board's right end)
    tiny(c, 3, 4, 'TONIGHT', '#e8e4d8')
    for x in range(4, 31):
        if x % 3:
            c.px(x, 10, C('#7a8a80'))
    tiny(c, 4, 13, 'FIREWORKS', '#f2d878')
    tiny(c, 4, 20, 'AT DUSK', '#c0d8f2')
    for px_, py_ in ((46, 26), (47, 25), (48, 24), (49, 23), (50, 22)):              # a rocket going up, and its burst
        c.px(px_, py_, C('#f2c0c8'))
    for dx, dy in ((0, -4), (3, -3), (4, 0), (3, 3), (0, 4), (-3, 3), (-4, 0), (-3, -3)):
        c.px(51 + dx, 14 + dy, C('#f4f1e6'))
    c.px(51, 14, C('#f2d878'))
    c.part(rows(1, 32, w - 2, 34), wood, hi='t', lo='b')
    c.rect(10, 31, 13, 31, C('#f4f1e6')); c.rect(18, 31, 19, 31, C('#f2c0c8')); c.rect(24, 31, 26, 31, C('#c0d8f2'))
    return c


def fire_table():
    """A long concrete fire table: board-formed concrete sides, a dark top round a trough of blue glass beads (the page
    lights the flames). 58 wide, 22 tall; returns it and the trough, from its top-left."""
    w, h = 58, 22
    c = Cv(w, h)
    conc = Mat('#8a8680', hi='#b4b0a8', lo='#5a5652')
    c.part(rows(0, 0, w - 1, 8), Mat('#4a4744', hi='#6a6662', lo='#2e2c2a'), hi='tl', lo='rb')     # the top
    c.part(rows(0, 9, w - 1, h - 1), conc, hi='l', lo='rb')
    for y in range(10, h - 1):
        for x in range(1, w - 1):
            if y % 4 == 1:
                c.px(x, y, shade(conc.base, 0.1))                                                # the board marks
            elif hsh(x, y, 80) % 13 == 0:
                c.px(x, y, tint(conc.base, 0.08))
    tx0, tx1, ty0, ty1 = 6, w - 7, 2, 6
    for y in range(ty0, ty1 + 1):
        for x in range(tx0, tx1 + 1):
            col = C('#2a4a6a') if (x + y) % 3 else C('#4a7aa8')
            if hsh(x, y, 81) % 5 == 0:
                col = C('#8ac0e8')
            c.px(x, y, col)
    for x in range(tx0, tx1 + 1, 4):
        c.px(x, ty0 + 2, C('#c8a040'))                                                          # the burner's jets
    return c, (tx0, ty0, tx1 - tx0 + 1, ty1 - ty0 + 1)


def planter(w, h=16, kind='palm', seed=0):
    """A long cedar planter box with its plants: a fan palm, ornamental grasses, or a clipped box. Returns it (taller than
    the box by the plant) and its own height of box."""
    tall = {'palm': 46, 'grass': 22, 'box': 14, 'flowers': 12}[kind]
    c = Cv(w, h + tall)
    wood = Mat('#9a6a44', hi='#c8945e', lo='#5e3e24')
    y0 = tall
    c.part(rows(0, y0, w - 1, y0 + h - 1), wood, hi='tl', lo='rb')
    for y in range(y0 + 3, y0 + h - 1, 4):
        c.rect(1, y, w - 2, y, wood.lo)
    for x in range(1, w - 1):
        c.px(x, y0 + 1, C('#4a3020') if hsh(x, 1, seed) % 3 else C('#5a3e2a'))                    # the soil
    if kind == 'palm':
        cx = w // 2
        trunk = [C(v) for v in ('#6a5038', '#8a6a48', '#a88660')]
        for y in range(14, y0 + 2):
            for x in range(cx - 2, cx + 2):
                col = trunk[2] if x == cx - 2 else trunk[1] if x < cx + 1 else trunk[0]
                if (y + x) % 3 == 0:
                    col = shade(col, 0.2)
                c.px(x, y, col)
        greens = [C(v) for v in ('#1e5a2e', '#2e7a3e', '#4a9a4e', '#7ac46a')]
        rnd = random.Random(seed)
        for k in range(9):
            a = -math.pi * 0.95 + k * (math.pi * 0.9 / 8) + rnd.uniform(-0.1, 0.1)
            ln = rnd.randint(13, 20)
            for i in range(ln):
                t = i / ln
                x = cx + math.cos(a) * i
                y = 13 + math.sin(a) * i * 0.75 + t * t * 9
                g = greens[3] if (k < 4 and i < ln * 0.6) else greens[2] if k < 6 else greens[1]
                c.px(round(x), round(y), g)
                for s in (-1, 1):
                    if i % 2 == 0 and i > 2:
                        c.px(round(x + math.sin(a) * s * 2), round(y + 1 + (1 - t)), greens[1] if s > 0 else greens[2])
                        c.px(round(x + math.sin(a) * s * 3), round(y + 2), greens[0])
        c.px(cx, 12, greens[3]); c.px(cx - 1, 12, greens[3])
    elif kind == 'grass':
        rnd = random.Random(seed + 3)
        greens = [C(v) for v in ('#5a7a3a', '#7a9a4a', '#a8b86a', '#d8c88a')]
        for k in range(w * 2):
            bx = 2 + rnd.random() * (w - 4)
            ln = rnd.randint(10, tall)
            lean = rnd.uniform(-0.6, 0.6)
            for i in range(ln):
                c.px(round(bx + lean * i * i / ln), y0 + 1 - i, greens[min(3, i * 4 // ln)])
        for k in range(6):                                                    # plumes
            bx = 3 + rnd.random() * (w - 6)
            for i in range(4):
                c.px(round(bx), 2 + i + rnd.randint(0, 3), C('#f0e0b0'))
    elif kind == 'box':
        greens = [C(v) for v in ('#1e4a2a', '#2e6a3a', '#4a8a4a', '#7ab86a')]
        for y in range(2, y0 + 2):
            for x in range(1, w - 1):
                u = (x - 1) / (w - 2)
                v = (y - 2) / y0
                k = 3 if u < 0.25 and v < 0.4 else 2 if u < 0.6 else 1
                if hsh(x, y, seed + 90) % 5 == 0:
                    k = max(0, k - 1)
                c.px(x, y, greens[k])
    return c, h


def lantern(h=18):
    """A floor lantern: black iron, four panes of warm glass round a candle, a ring on top. 10 wide."""
    c = Cv(10, h)
    iron = Mat('#2a2a30', hi='#4a4a52', lo='#141418')
    c.part(rows(4, 0, 5, 1), iron, hi='l', lo='r')
    c.part([(2, 2, 7), (3, 1, 8)], iron, hi='t', lo='b')
    for y in range(4, h - 3):
        for x in range(1, 9):
            col = C('#fff0c0') if x in (3, 4) else C('#f2c870') if x < 7 else C('#c8904a')
            if x in (1, 8) or x == 5:
                col = iron.base if x != 8 else iron.lo
            c.px(x, y, col)
    c.rect(4, h - 7, 5, h - 5, C('#ffffff'))
    c.part(rows(1, h - 3, 8, h - 1), iron, hi='t', lo='b')
    return c


def stool():
    """A bar stool: a round seat of teak on a black steel post with a foot ring and a round base. 14 wide, 26 tall."""
    c = Cv(14, 26)
    teak = Mat('#a8703e', hi='#d0965e', lo='#6a4422')
    steel = Mat('#2a2c32', hi='#5a5c64', lo='#141418')
    c.part(rows(6, 5, 7, 22), steel, hi='l', lo='r')
    c.part(ellipse(6.5, 15, 5, 1.5), steel, hi='t', lo='b')
    for x in range(3, 11):
        c.px(x, 15, C('#141418') if 4 < x < 9 else steel.hi)
    c.part(ellipse(6.5, 23.5, 5.5, 2), steel, hi='t', lo='b')
    c.part(ellipse(6.5, 3, 6.5, 3), teak, hi='tl', lo='rb')
    c.part(rows(0, 3, 13, 5), teak, hi='', lo='b')
    c.rect(3, 1, 7, 1, tint(teak.hi, 0.2))
    return c


def blimp():
    """The blimp: a silver envelope with its fins and a gondola, a board down its side (the page lights it at night). 64 x
    22."""
    w, h = 64, 22
    c = Cv(w, h)
    for y in range(0, 16):
        for x in range(0, w):
            d = ((x - 30) / 30) ** 2 + ((y - 7.5) / 7.5) ** 2
            if d <= 1:
                u = (y - 0) / 15
                col = C('#f0f2f6') if u < 0.25 else C('#c8ccd4') if u < 0.6 else C('#8a8e98')
                if x < 10 and u < 0.5:
                    col = C('#ffffff')
                c.px(x, y, col)
    for y in range(1, 15):                                                   # the fins
        for x in range(56, 63):
            if abs(y - 7.5) > (x - 56) * 0.4 + 2 and abs(y - 7.5) < (x - 54) * 1.1:
                c.px(x, y, C('#d83a3a') if abs(y - 7.5) > 4 else C('#a82a2a'))
    c.part(rows(14, 5, 44, 10), Mat('#1e2a4a', hi='#3a4a7a', lo='#0e1426'), hi='t', lo='b')       # the board
    for x in range(16, 44, 3):                                               # the board's bulbs (no lettering)
        c.px(x, 7, C('#f4f1e6')); c.px(x + 1, 9, C('#8a9ac8'))
    c.part(rows(24, 16, 34, 19), Mat('#4a4e58', hi='#7a7e88', lo='#2a2c32'), hi='t', lo='b')       # the gondola
    for x in range(26, 33, 2):
        c.px(x, 17, C('#f2d890'))
    return c


def dish():
    """A satellite dish on a ballast frame: a white dish turned up to the south, its arm and the feed, the frame held down
    with concrete blocks. 30 wide, 26 tall."""
    w, h = 30, 26
    c = Cv(w, h)
    for y in range(0, 18):
        for x in range(2, 26):
            d = ((x - 14) / 12) ** 2 + ((y - 8) / 8.5) ** 2
            if d <= 1:
                col = C('#f0f0ec') if d < 0.5 and x < 16 else C('#d0d0cc') if d < 0.85 else C('#9a9a96')
                if x > 18 and d > 0.4:
                    col = shade(col, 0.15)
                c.px(x, y, col)
    line(c, 14, 9, 22, 2, C('#6a6e78')); c.part(rows(21, 0, 24, 3), Mat('#4a4e58', hi='#7a7e88', lo='#2a2c32'), hi='tl', lo='rb')
    c.part(rows(12, 16, 15, 21), Mat('#8a8e98', hi='#b8bcc4', lo='#50545c'), hi='l', lo='r')
    c.part(rows(2, 21, 27, 22), Mat('#6a6e78', hi='#9a9ea8', lo='#3a3e46'), hi='t', lo='b')
    for bx in (1, 21):
        c.part(rows(bx, 20, bx + 7, h - 1), Mat('#a8a49a', hi='#ccc8be', lo='#76726a'), hi='tl', lo='rb')
    return c


def hose_bucket():
    """A green hose coiled on a wall reel's stand and a galvanised bucket beside it. 26 wide, 18 tall."""
    w, h = 26, 18
    c = Cv(w, h)
    c.part(rows(3, 14, 4, h - 1), Mat('#4a4e58', hi='#7a7e88', lo='#2a2c32'), hi='l', lo='r')
    c.part(rows(13, 14, 14, h - 1), Mat('#4a4e58', hi='#7a7e88', lo='#2a2c32'), hi='l', lo='r')
    for r in (7, 5, 3):
        for a in range(0, 360, 8):
            x = 9 + math.cos(math.radians(a)) * r
            y = 8 + math.sin(math.radians(a)) * r
            c.px(round(x), round(y), C('#3a9a4a') if math.sin(math.radians(a)) < 0 else C('#246a30'))
    c.part(rows(8, 7, 10, 9), Mat('#c8a040', hi='#f0d070', lo='#8a6a20'), hi='tl', lo='rb')
    c.part([(9, 17, 24)] + rows(18, 10, 24, h - 1), Mat('#a8acb2', hi='#d8dce2', lo='#6a6e76'), hi='tl', lo='rb')
    c.rect(18, 10, 24, 11, C('#5a7a9a'))
    line(c, 17, 9, 21, 6, C('#8a8e96')); line(c, 21, 6, 25, 9, C('#8a8e96'))
    return c


def keg_crates():
    """By the bar: a steel keg on its side on a pallet, two plastic crates of empties stacked beside it. 30 wide, 22 tall."""
    w, h = 30, 22
    c = Cv(w, h)
    c.part(rows(0, h - 3, 17, h - 1), Mat('#a88a60', hi='#c8aa80', lo='#6a5434'), hi='t', lo='b')
    for x in (2, 8, 14):
        c.rect(x, h - 2, x + 1, h - 1, C('#4a3a24'))
    for y in range(6, h - 3):
        for x in range(1, 17):
            u = (y - 6) / (h - 9)
            col = C('#e0e4ea') if u < 0.2 else C('#b8bec6') if u < 0.55 else C('#7a808a')
            if x in (4, 13):
                col = shade(col, 0.25)
            c.px(x, y, col)
    c.part(ellipse(2, 12, 1.5, 5.5), Mat('#c8ccd2', hi='#eef0f4', lo='#8a8e96'), hi='t', lo='b')
    c.rect(1, 11, 2, 12, C('#2a2c32'))
    for k, (y0, col) in enumerate(((10, '#2a6ac8'), (0, '#d83a3a'))):
        cm = Mat(col, hi=tint(C(col), 0.3), lo=shade(C(col), 0.3))
        c.part(rows(18, y0, 29, y0 + 10 if k == 0 else 9), cm, hi='tl', lo='rb')
        c.rect(20, y0 + 3, 27, y0 + 4, shade(cm.base, 0.35))
        for bx in range(19, 29, 3):
            c.px(bx, y0 + 1, C('#5a3a1a')); c.px(bx + 1, y0 + 1, C('#7a5a2a'))
    return c
