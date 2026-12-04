"""The desert motel's kit, for scripts/basement/motel.py (a file starting with _ is not a fit-out: the basement script
skips it). Each function returns a canvas of its own (mc.Cv), drawn in the house style: lit from the top left, a lit edge
and a shaded one on every part, texture in the material, the outline put on when it is placed.

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here."""
import math

mc = rgb = mix = shade = tint = Mat = Cv = rows = ellipse = hsh = noise = None
TEAL = STUCCO = CHROME = STEEL = None


def setup(m):
    global mc, rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise, TEAL, STUCCO, CHROME, STEEL
    mc = m
    rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise = m.rgb, m.mix, m.shade, m.tint, m.Mat, m.Cv, m.rows, m.ellipse, m.hsh, m.noise
    TEAL = Mat('#5fb4aa', hi='#8ad4c6', lo='#3a7e78')
    STUCCO = Mat('#ead6b2', hi='#f8ead0', lo='#c4a882')
    CHROME = Mat('#c4ccd4', hi='#f4f8fc', lo='#6c7684')
    STEEL = Mat('#9aa2aa', hi='#d0d6dc', lo='#5e666e')


def line(c, x0, y0, x1, y1, col, every=1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(0, int(n) + 1, every):
        c.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), col)


def tones(base, k=0.16):
    """Five tones of one colour, darkest first."""
    b = rgb(base) if isinstance(base, str) else base
    return [shade(b, 2.4 * k), shade(b, k), b, tint(b, k), tint(b, 2.2 * k)]


# A small lettering, three dots by five, for plaques and little signs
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
    '.': '0 0 0 0 1', ' ': '00 00 00 00 00', '-': '000 000 111 000 000', ':': '0 1 0 1 0', "'": '1 1 0 0 0', '!': '1 1 1 0 1',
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


# ══════════ the desert's plants and rocks ══════════

def saguaro(h=40, arms=((14, 'l', 10), (20, 'r', 12)), seed=0):
    """A saguaro: a ribbed green column, rounded at the top, with arms that go out and turn up. Lit on the left, its
    ribs in lines down it, a few white spines catching the light. h tall; its foot is the middle of its bottom row."""
    w = 7
    W_ = 30
    c = Cv(W_, h + 2)
    g = [rgb(x) for x in ('#24482a', '#336238', '#477c46', '#5e9656', '#7cae6a', '#a4c88a')]

    def column(x0, y0, y1, wd):
        """A ribbed column from y0 (its rounded top) down to y1, wd wide, its left edge at x0."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x0 + wd):
                u = (x - x0) / max(1, wd - 1)
                top = y - y0
                if top < 2 and (x == x0 or x == x0 + wd - 1):
                    continue
                if top == 0 and (x <= x0 + 1 or x >= x0 + wd - 2):
                    continue
                k = 4 if u < 0.2 else 3 if u < 0.45 else 2 if u < 0.7 else 1
                if (x - x0) % 2 == 1 and 0.1 < u < 0.9:
                    k = max(0, k - 1)                                   # the grooves between the ribs
                if top < 2:
                    k = min(5, k + 1)
                col = g[k]
                if hsh(x, y, seed + 7) % 23 == 0 and u < 0.6:
                    col = rgb('#e8e4c8')                                # a spine catching the sun
                c.px(x, y, col)
    cx = W_ // 2 - w // 2
    column(cx, 0, h, w)
    for (ay, side, ah) in arms:
        # out from the trunk at ay, a short elbow, then up ah
        if side == 'l':
            ex = cx - 6
            for y in range(ay, ay + 5):
                for x in range(ex + 2, cx):
                    u = (y - ay) / 4
                    c.px(x, y, g[3] if u < 0.3 else g[2] if u < 0.7 else g[1])
            column(ex, ay - ah, ay + 4, 5)
        else:
            ex = cx + w + 1
            for y in range(ay + 2, ay + 7):
                for x in range(cx + w, ex + 1):
                    u = (y - ay - 2) / 4
                    c.px(x, y, g[3] if u < 0.3 else g[2] if u < 0.7 else g[1])
            column(ex, ay + 2 - ah, ay + 6, 5)
    return c


def prickly_pear(seed=0):
    """A clump of prickly pear: flat oval pads stacked on one another, each lit on its upper left, dotted with spines,
    one or two with a magenta fruit on its rim. 26 wide, 22 tall."""
    c = Cv(26, 22)
    g = [rgb(x) for x in ('#3a5a2a', '#4e7436', '#668c44', '#82a656', '#a2c070')]
    pads = [(8, 16, 6, 5), (17, 15, 6, 5), (12, 9, 5, 5), (20, 7, 4, 4), (5, 8, 4, 4)]
    for k, (px, py, rx, ry) in enumerate(pads):
        for y, x0, x1 in ellipse(px, py, rx, ry):
            for x in range(x0, x1 + 1):
                dx, dy = (x - px) / rx, (y - py) / ry
                v = -dx * 0.6 - dy * 0.7
                i = 4 if v > 0.6 else 3 if v > 0.1 else 2 if v > -0.4 else 1
                if dx * dx + dy * dy > 0.8:
                    i = max(0, i - 1)
                col = g[i]
                if (x * 3 + y * 5 + k) % 7 == 0 and dx * dx + dy * dy < 0.7:
                    col = rgb('#e6dcb0')                                # a tuft of spines
                c.px(x, y, col)
    for (fx, fy) in ((15, 4), (22, 3), (3, 4)):
        c.px(fx, fy, rgb('#c02a6a')); c.px(fx + 1, fy, rgb('#e04a8a')); c.px(fx, fy + 1, rgb('#8a1a4a')); c.px(fx + 1, fy + 1, rgb('#c02a6a'))
    return c


def barrel_cactus(seed=0):
    """A barrel cactus: a squat ribbed ball, a crown of yellow flowers on top, red-hooked spines. 13 wide, 13 tall."""
    c = Cv(13, 13)
    g = [rgb(x) for x in ('#2e4e2c', '#3e6a38', '#568448', '#729e5a', '#94b872')]
    cx, cy = 6, 7.5
    for y, x0, x1 in ellipse(cx, cy, 6, 5.5):
        for x in range(x0, x1 + 1):
            dx, dy = (x - cx) / 6, (y - cy) / 5.5
            v = -dx * 0.7 - dy * 0.5
            i = 4 if v > 0.55 else 3 if v > 0.1 else 2 if v > -0.35 else 1
            if x % 2 == 0:
                i = max(0, i - 1)
            col = g[i]
            if x % 2 == 1 and y % 2 == 0:
                col = rgb('#c85a3a') if v < 0.2 else rgb('#e8a070')     # the hooked spines on the ribs
            c.px(x, y, col)
    for x, col in ((4, '#f4c838'), (5, '#ffe070'), (6, '#f4c838'), (7, '#ffe070'), (8, '#d4a020')):
        c.px(x, 2, rgb(col))
    c.px(5, 1, rgb('#fff0a0')); c.px(7, 1, rgb('#f4c838'))
    return c


def agave(w=22, h=16, seed=0):
    """An agave: stiff blue-grey leaves fanned out from the middle, each lit along its upper edge, a dark tip."""
    c = Cv(w, h)
    cx, by = w / 2, h - 1
    leaves = 11
    for k in range(leaves):
        a = math.pi * (0.06 + 0.88 * k / (leaves - 1)) + (hsh(k, 1, seed) % 7 - 3) * 0.02
        ln = (h - 2) * (0.7 + 0.3 * math.sin(a)) * (0.9 + (hsh(k, 2, seed) % 3) * 0.05)
        for i in range(int(ln)):
            t = i / ln
            x = cx - math.cos(a) * i * (w / 2 - 1) / (h - 2)
            y = by - math.sin(a) * i
            wd = max(0, int(2.2 * (1 - t)))
            for d in range(-wd, wd + 1):
                col = rgb('#7aa0a0') if d < 0 else rgb('#4e7478') if d > 0 else rgb('#628a8a')
                if d == -wd:
                    col = rgb('#a8c8c0')
                c.px(int(x + d * math.sin(a) * 0.6), int(y), col)
            if t > 0.88:
                c.px(int(x), int(y), rgb('#3a2a1e'))
    return c


def rock(w, h, seed=0, hue='#b07850'):
    """A desert rock: warm sandstone, faceted, lit on its top left, a dark seam or two."""
    c = Cv(w, h)
    t = tones(hue, 0.15)
    cx, cy = (w - 1) / 2, (h - 1) / 2 + 0.5
    for y in range(h):
        for x in range(w):
            dx, dy = (x - cx) / (w / 2), (y - cy) / (h / 2)
            r = dx * dx + dy * dy * 1.1 + noise(x, y, 3, seed) * 0.25
            if r > 1:
                continue
            v = -dx * 0.6 - dy * 0.8 + noise(x, y, 4, seed + 1) * 0.3
            i = 4 if v > 0.75 else 3 if v > 0.2 else 2 if v > -0.3 else 1 if v > -0.8 else 0
            if hsh(x, y, seed + 2) % 13 == 0:
                i = max(0, i - 1)
            c.px(x, y, t[i])
    return c


def tumbleweed_sheet():
    """The tumbleweed, in four turns: a ball of dry twigs, see-through in places, pale where the sun catches it. 18 x 16
    each, side by side."""
    n, fw, fh = 4, 18, 16
    c = Cv(fw * n, fh)
    cols = [rgb(x) for x in ('#6a5434', '#8a7046', '#a88c5a', '#c8ae7a', '#e2cc98')]
    for f in range(n):
        ox = f * fw
        rot = f * math.pi / 8
        for s in range(60):
            a0 = hsh(s, 1, 900) / 65535 * math.pi * 2 + rot
            r0 = 1.5 + hsh(s, 2, 900) % 6
            a1 = a0 + (hsh(s, 3, 900) % 100 - 50) / 40
            r1 = 3 + hsh(s, 4, 900) % 5
            x0, y0 = 9 + math.cos(a0) * r0, 8 + math.sin(a0) * r0 * 0.9
            x1, y1 = 9 + math.cos(a1) * (r0 + r1), 8 + math.sin(a1) * (r0 + r1) * 0.9
            for i in range(8):
                t = i / 7
                x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                if (x - 9) ** 2 + ((y - 8) / 0.9) ** 2 > 64:
                    continue
                v = -(x - 9) * 0.1 - (y - 8) * 0.15
                k = 4 if v > 0.5 else 3 if v > 0 else 2 if v > -0.5 else 1
                if hsh(s, i, 901) % 4 == 0:
                    k = max(0, k - 1)
                c.px(ox + int(x), int(y), cols[k])
    return c


def palm_pot(seed=0):
    """A fan palm in a big terracotta pot: the pot (lit on its left, a rolled rim, a dark mouth of soil), a short shaggy
    trunk, and a crown of fan leaves seen from above and a little in front, each a spray of pleats, the near ones lit.
    36 wide, 52 tall; its foot the middle of its bottom row."""
    c = Cv(36, 52)
    cx = 18
    # the pot
    pot = Mat('#c0643a', hi='#e08858', lo='#8a3e22')
    for y in range(38, 52):
        u = (y - 38) / 13
        hw = 8 - int(u * 2.5)
        for x in range(cx - hw, cx + hw + 1):
            dx = (x - cx) / hw
            col = pot.hi if dx < -0.55 else pot.base if dx < 0.45 else pot.lo
            if (y - 38) % 5 == 4:
                col = shade(col, 0.08)
            c.px(x, y, col)
    c.part(rows(cx - 10, 35, cx + 10, 38), pot, hi='t', lo='b')                # the rim
    for x in range(cx - 8, cx + 9):
        c.px(x, 36, rgb('#3a2418') if x % 3 else rgb('#4a3020'))               # soil
    # the trunk
    for y in range(24, 37):
        for x in range(cx - 2, cx + 3):
            col = rgb('#7a5a3a') if x < cx else rgb('#5a4028')
            if (y + x) % 3 == 0:
                col = rgb('#a07a4e')                                           # the old leaf bases, shaggy
            c.px(x, y, col)
    # the fans
    G = [rgb(x) for x in ('#1e4a2a', '#2c6236', '#3e7c42', '#58964e', '#7cb262', '#a6cc7e')]
    fans = [(-150, 13, 0), (-120, 14, 1), (-90, 12, 2), (-60, 14, 3), (-30, 13, 4), (-170, 10, 5), (-10, 11, 6),
            (160, 11, 7), (20, 11, 8), (-105, 9, 9), (-75, 9, 10)]
    for ang, ln, k in fans:
        a = math.radians(ang)
        ox, oy = cx, 22
        ex, ey = ox + math.cos(a) * ln * 1.25, oy + math.sin(a) * ln * 0.9
        near = math.sin(a) > 0
        # the stalk
        line(c, ox, oy, ex, ey, rgb('#5a7a3a'))
        # the fan: pleats spread from its end
        for p in range(-4, 5):
            pa = a + p * 0.16
            for i in range(0, 9):
                t = i / 8
                x = ex + math.cos(pa) * i * 1.05
                y = ey + math.sin(pa) * i * 0.75
                lit = -math.cos(pa) * 0.5 - math.sin(pa) * 0.6
                lv = 4 if lit > 0.45 else 3 if lit > 0 else 2 if lit > -0.45 else 1
                if near:
                    lv = min(5, lv + 1)
                if p % 2:
                    lv = max(0, lv - 1)                                        # the pleat's fold in shade
                if t > 0.85 and hsh(p, i, k) % 2:
                    continue                                                   # the frayed tips
                c.px(int(x), int(y), G[lv])
    return c


# ══════════ round the pool ══════════

def lounger(stripe='#e8743a'):
    """A pool lounger seen from above, its head at the top: a white tubular frame, its back raised (so seen more steeply,
    shorter), striped vinyl straps across it, little wheels at its head. 14 wide, 30 tall."""
    c = Cv(14, 30)
    frame = Mat('#e8ecef', hi='#ffffff', lo='#a8b0b8')
    st = rgb(stripe)
    st_lo = shade(st, 0.25)
    wh = rgb('#f6f2e8')
    # the back (rows 0..9): raised toward us, straps lit
    for y in range(0, 10):
        for x in range(1, 13):
            band = (y // 2) % 2
            col = st if band else wh
            if x in (1, 12):
                col = frame.hi if x == 1 else frame.lo
            elif y % 2 == 1:
                col = shade(col, 0.12)
            c.px(x, y, col)
    c.rect(1, 10, 12, 10, frame.lo)                                             # the hinge
    # the seat and leg rest (rows 11..27), flat, straps across
    for y in range(11, 28):
        for x in range(1, 13):
            band = ((y - 11) // 2) % 2
            col = st if band else wh
            if x in (1, 12):
                col = frame.hi if x == 1 else frame.lo
            elif (y - 11) % 2 == 1:
                col = st_lo if band else rgb('#d8d2c4')
            c.px(x, y, col)
    c.rect(1, 28, 12, 28, frame.lo)
    c.px(1, 29, rgb('#5a626a')); c.px(12, 29, rgb('#5a626a'))                  # its feet
    c.px(0, 2, rgb('#4a4a52')); c.px(13, 2, rgb('#4a4a52'))                    # the wheels at its head
    return c


def canopy(c, cx, apex, rim, R, RY, cols, k=0.85):
    """An umbrella's canopy as it really stands: a shallow cone from the finial out and down to its rim, the ribs bowing
    it into a dome so its edge droops (seen from a little above and in front, so the near half is what shows). Sixteen
    panels round it in two colours, each bellied out between its ribs; lit from the upper left, shaded down the right and
    toward the rim; a scalloped valance hanging from the rim, deepest in the middle of each panel; the finial on top."""
    a = [rgb(cols[0]), rgb(cols[1])]
    H = rim - apex
    N, M = 420, 90
    for i in range(N):
        th = math.pi * i / (N - 1)
        pf = th / (math.pi / 8)
        panel, within = int(min(pf, 7.999)), pf % 1
        for j in range(1, M + 1):
            s = j / M
            x = cx + s * R * math.cos(th)
            y = rim + s * RY * math.sin(th) - H * (1 - s) ** k
            col = a[panel % 2]
            light = -0.16 * math.cos(th) + 0.1 * (1 - s) - 0.06 * s * math.sin(th) + 0.07 * (1 - abs(within - 0.5) * 2) - 0.03
            col = tint(col, light) if light > 0 else shade(col, -light)
            if abs(within - 0.5) > 0.44 and s > 0.08:
                col = shade(col, 0.2)                                      # a rib
            c.px(round(x), round(y), col)
    for i in range(N):                                                     # the valance
        th = math.pi * i / (N - 1)
        pf = th / (math.pi / 8)
        panel, within = int(min(pf, 7.999)), pf % 1
        x, y = round(cx + R * math.cos(th)), round(rim + RY * math.sin(th))
        col = shade(a[panel % 2], 0.12 + 0.12 * max(0, math.cos(th)))
        drop = 1 + round(2.2 * math.sin(math.pi * within))
        for d in range(1, drop + 1):
            c.px(x, y + d, col if d < drop else shade(col, 0.25))
    c.rect(round(cx) - 1, apex - 2, round(cx), apex, rgb('#f4f1e6')); c.px(round(cx), apex - 3, rgb('#ffffff'))   # the finial


def umbrella(a='#e85a3a', b='#f6efe0'):
    """A big patio umbrella: its canopy a shallow domed cone (canopy()), the finial on top, the pole down to a weighted
    base. 46 wide, 60 tall."""
    c = Cv(46, 60)
    for y in range(15, 57):                                                      # the pole
        c.px(22, y, rgb('#f0f0ec') if y > 25 else rgb('#b8b8b4')); c.px(23, y, rgb('#a8acb0') if y > 25 else rgb('#7a7e82'))
    canopy(c, 22.5, 4, 15, 22, 6, (a, b))
    c.rect(17, 56, 28, 59, rgb('#6a6e74')); c.rect(17, 56, 28, 56, rgb('#9a9ea4'))   # the base
    return c


def radio_table():
    """A little round patio table with a transistor radio on it: a white enamelled top (lit, its rim in shade), the radio
    in turquoise and cream with its dial and a chrome aerial up. 22 wide, 26 tall (the aerial included)."""
    c = Cv(22, 26)
    cx, cy = 11, 15
    top = Mat('#eef0ea', hi='#ffffff', lo='#a8aea8')
    for y, x0, x1 in ellipse(cx, cy, 10, 4):
        for x in range(x0, x1 + 1):
            dx, dy = (x - cx) / 10, (y - cy) / 4
            col = top.hi if dx + dy < -0.7 else top.base if dy < 0.5 else top.lo
            c.px(x, y, col)
    c.rect(1, 18, 21, 19, rgb('#9aa0a0'))                                       # its rim
    c.rect(10, 20, 12, 24, rgb('#c8ccc8')); c.px(12, 21, rgb('#8a8e8e'))        # the stem
    c.rect(6, 25, 16, 25, rgb('#7a7e80'))                                       # the foot
    # the radio
    body = Mat('#4ab0a4', hi='#86d8c8', lo='#2a7a70')
    c.part(rows(5, 8, 16, 15), body, hi='tl', lo='rb')
    c.rect(6, 10, 10, 14, rgb('#f2e8d0'))                                       # the speaker grille
    for y in range(10, 15, 2):
        c.rect(6, y, 10, y, rgb('#c8b890'))
    c.rect(12, 10, 15, 12, rgb('#f6d880')); c.px(13, 11, rgb('#c03020'))       # the dial
    c.px(14, 14, rgb('#e8e8e8')); c.px(12, 14, rgb('#e8e8e8'))                 # knobs
    for y in range(0, 8):                                                       # the aerial
        c.px(15 + (1 if y < 3 else 0), y, rgb('#e8eef4') if y % 2 else rgb('#9aa4ae'))
    return c


def patio_chair(col='#f2f0e8'):
    """A white plastic patio chair facing us: its back (moulded slats) up behind whoever sits in it, the seat, the legs.
    16 wide, 26 tall."""
    c = Cv(16, 26)
    m = Mat(col, hi='#ffffff', lo='#b4b2aa')
    c.part(rows(2, 0, 13, 11), m, hi='tl', lo='rb')
    for x in (5, 8, 11):
        for y in range(2, 10):
            c.px(x, y, shade(m.base, 0.14))                                     # the slats' gaps
    c.part(rows(1, 12, 14, 17), m, hi='t', lo='b')                              # the seat
    c.part(rows(0, 13, 1, 22), m, hi='l', lo='r'); c.part(rows(14, 13, 15, 22), m, hi='l', lo='r')   # its arms and front legs
    c.rect(2, 18, 3, 25, m.lo); c.rect(12, 18, 13, 25, m.lo)
    return c


def flamingo(look='left', grump=False):
    """A plastic lawn flamingo, a judge: pink, lit on its left, an S of a neck, a black-tipped beak, two wire legs. The
    stingy one wears a little pair of spectacles. 12 wide, 24 tall."""
    c = Cv(12, 24)
    P = [rgb(x) for x in ('#a8385e', '#d0507a', '#ee7a9c', '#ffa6c0')]
    # body: an egg
    for y, x0, x1 in ellipse(6, 12, 5, 3.5):
        for x in range(x0, x1 + 1):
            dx, dy = (x - 6) / 5, (y - 12) / 3.5
            v = -dx * 0.6 - dy * 0.7
            c.px(x, y, P[3] if v > 0.5 else P[2] if v > -0.1 else P[1] if v > -0.6 else P[0])
    for x in range(8, 12):
        c.px(x, 11 + (x - 8) // 2, P[1])                                        # the tail
    # the neck: up from the front of the body in an S to the head
    neck = [(3, 10), (2, 9), (2, 8), (3, 7), (4, 6), (4, 5), (3, 4), (3, 3)]
    for (x, y) in neck:
        c.px(x, y, P[2]); c.px(x + 1, y, P[1])
    c.rect(2, 1, 4, 3, P[2]); c.px(2, 1, P[3])                                  # the head
    c.px(3, 2, rgb('#1a1a1a'))                                                  # the eye
    c.px(1, 2, rgb('#f0e8d8')); c.px(0, 3, rgb('#1a1a1a')); c.px(1, 3, rgb('#1a1a1a'))   # the beak
    if grump:
        c.px(2, 2, rgb('#d8c060')); c.px(4, 2, rgb('#d8c060')); c.px(3, 1, rgb('#d8c060'))  # spectacles
    for y in range(15, 24):                                                     # the legs
        c.px(5, y, rgb('#4a4a50')); c.px(7, y, rgb('#4a4a50') if y > 17 else rgb('#4a4a50'))
    c.px(7, 16, rgb('#4a4a50')); c.px(8, 17, rgb('#4a4a50'))                   # a knee
    return c


def ring_float(a='#ff6a8a', b='#ffffff'):
    """An inflatable ring, seen from above and in front: candy stripes round it, lit on its top left, the hole in the
    middle where whoever sits in it goes. Two halves: the back (behind the sitter) and the front (over them). 26 x 12."""
    back, front = Cv(26, 12), Cv(26, 12)
    cx, cy, R, r = 12.5, 5.5, 12.5, 4.5
    A, B = tones(a, 0.15), tones(b, 0.1)
    for y in range(12):
        for x in range(26):
            dx, dy = (x - cx) / R, (y - cy) / 5.5
            d = math.hypot(dx, dy)
            if d > 1 or d < 0.5:
                continue
            ang = math.atan2(dy, dx)
            T = A if int(((ang + math.pi) / (2 * math.pi)) * 8) % 2 else B
            tube = (d - 0.5) / 0.5                                                # 0 inner edge, 1 outer
            v = -dx * 0.4 - dy * 0.6 + (0.5 - abs(tube - 0.45)) * 0.8
            k = 4 if v > 0.55 else 3 if v > 0.15 else 2 if v > -0.25 else 1
            col = T[k]
            (front if dy > 0 else back).px(x, y, col)
    return back, front


def diving_board():
    """The diving board, seen from above: a long plank of white fibreglass, its top gritty with blue non-slip, lit on its
    near edge... its stand at the back end: a steel fulcrum and a base bolted down. 54 wide, 14 tall (board 7 deep)."""
    c = Cv(54, 14)
    stand = Mat('#5a8ab0', hi='#8ab8d8', lo='#2e5a7a')
    c.part(rows(0, 3, 13, 12), stand, hi='tl', lo='rb')                          # the base, on the deck
    for x in range(2, 12, 3):
        c.px(x, 11, rgb('#a8c8e0')); c.px(x + 1, 11, rgb('#2a4a66'))           # bolt heads
    c.part(rows(10, 1, 14, 9), STEEL, hi='tl', lo='rb')                         # the fulcrum
    board = Mat('#e8f2f6', hi='#ffffff', lo='#9ab4c4')
    c.part(rows(4, 3, 53, 9), board, hi='t', lo='b')
    for y in range(4, 9):
        for x in range(6, 52):
            if hsh(x, y, 77) % 3 == 0:
                c.px(x, y, rgb('#8ab8d4'))                                      # the gritty non-slip
    c.rect(4, 10, 53, 10, rgb('#6a8494'))                                       # its edge, toward us
    c.rect(51, 3, 53, 9, rgb('#d8e8f0')); c.px(53, 3, rgb('#ffffff'))          # its rounded end
    return c


def pool_ladder():
    """The pool's ladder at its far edge: two chrome rails arching over the coping and down into the water, steps
    between them under the water. 14 wide, 18 tall."""
    c = Cv(14, 18)
    for x0 in (1, 11):
        for y in range(2, 18):
            c.px(x0, y, CHROME.hi if y < 8 else CHROME.base); c.px(x0 + 1, y, CHROME.lo)
        c.px(x0, 1, CHROME.hi); c.px(x0 + 1, 0, CHROME.hi); c.px(x0 + 2, 1, CHROME.base)
    for y in (9, 13, 17):
        c.rect(3, y, 10, y, rgb('#b8c8cc'))
    return c


# ══════════ the building's parts ══════════

def door(n, wear=0):
    """A room's door, faded turquoise: two panels, a brass knob, a peephole, its number on a brass plaque, the paint worn
    pale near the knob and at its foot. 14 wide, 28 tall."""
    c = Cv(14, 28)
    t = [rgb(x) for x in ('#2f6a66', '#438a84', '#5ea8a0', '#7cc4b8', '#a2dccc')]
    for y in range(28):
        for x in range(14):
            k = 2
            if x == 0 or y == 0:
                k = 4
            elif x == 13 or y == 27:
                k = 0
            # two recessed panels: their top and left in shade, bottom and right lit (sunk in)
            for (px0, py0, px1, py1) in ((3, 3, 10, 12), (3, 15, 10, 24)):
                if px0 <= x <= px1 and py0 <= y <= py1:
                    k = 1 if (x == px0 or y == py0) else 3 if (x == px1 or y == py1) else 2
            col = t[k]
            if noise(x, y + n * 30, 3, 40 + n) > 0.45 - wear * 0.2:
                col = mix(col, rgb('#cde8dc'), 0.35)                            # paint sun-faded and chalky
            if y > 24 and hsh(x, y, n) % 3 == 0:
                col = mix(col, rgb('#a88a64'), 0.4)                             # scuffed at its foot
            c.px(x, y, col)
    c.px(11, 14, rgb('#f0d070')); c.px(11, 15, rgb('#a07820')); c.px(12, 14, rgb('#c8a040'))   # the knob
    c.px(7, 5, rgb('#1a2024'))                                                  # peephole
    # the number plaque
    s = str(n)
    w = tiny_w(s) + 4
    x0 = 7 - w // 2
    c.part(rows(x0, 7, x0 + w - 1, 13), Mat('#c89a3a', hi='#f0d080', lo='#7a5818'), hi='tl', lo='rb')
    tiny(c, x0 + 2, 8, s, rgb('#3a2408'))
    return c


CURTAINS = ['#d8782e', '#d4a83a', '#7a9a3e', '#c8586a', '#e0c890', '#5a8ab8', '#b8603e', '#9a6aa8', '#d88a4a', '#6aa08a']


def window(curtain, open_=0.4, seed=0):
    """A room's window: an aluminium frame, the glass dark with the sky's sheen across it, curtains drawn most of the way
    across in the room's own colour (lit on their folds), a gap where the dark room shows. 16 wide, 13 tall."""
    c = Cv(16, 13)
    al = Mat('#b8bcbc', hi='#e8ecec', lo='#7a8080')
    c.part(rows(0, 0, 15, 12), al, hi='tl', lo='rb')
    cu = tones(curtain, 0.14)
    gap0, gap1 = 7 - int(open_ * 3), 8 + int(open_ * 3)
    for y in range(1, 12):
        for x in range(1, 15):
            if gap0 <= x <= gap1:
                col = rgb('#1c2430') if y > 3 else rgb('#3a4a5c')               # the dark room through the gap
                if x - y == gap0 - 2:
                    col = rgb('#6a7c90')
            else:
                fold = (x + (0 if x < gap0 else 1)) % 3
                col = cu[3] if fold == 0 else cu[2] if fold == 1 else cu[1]
                if y == 1:
                    col = cu[0]                                                 # under the rail, in shade
            c.px(x, y, col)
    for k in range(1, 6):                                                       # the glass's sheen, a diagonal
        c.px(1 + k, 12 - k * 2 if 12 - k * 2 > 0 else 1, mix(c.get(1 + k, max(1, 12 - k * 2)) or (0, 0, 0), (255, 255, 255), 0.3))
    c.rect(7, 0, 8, 12, al.base)                                                # the middle bar (sliding sash)
    c.px(7, 0, al.hi)
    return c


def ac_unit(seed=0):
    """A window air conditioner hung through the wall: a beige box, its front louvred, a little rust under it, a dark
    drip-line down the wall. 16 wide, 9 tall."""
    c = Cv(16, 9)
    m = Mat('#d4ccb8', hi='#f0eadc', lo='#9a9282')
    c.part(rows(0, 0, 15, 8), m, hi='tl', lo='rb')
    for y in range(2, 7):
        c.rect(2, y, 9, y, rgb('#8a8272') if y % 2 == 0 else rgb('#bab2a0'))   # the louvres
    c.rect(11, 2, 13, 3, rgb('#5a6a7a')); c.px(11, 2, rgb('#8a9aaa'))         # the panel
    c.px(12, 5, rgb('#e8e0d0')); c.px(12, 6, rgb('#7a7262'))                   # a knob
    if seed % 2:
        c.px(4, 8, rgb('#a0602a')); c.px(5, 8, rgb('#8a4a20'))                 # rust
    return c


def wall_lamp():
    """A porch lamp by a door: a small frosted globe on a brass bracket. 5 wide, 7 tall."""
    c = Cv(5, 7)
    c.rect(2, 0, 2, 1, rgb('#8a6a2a'))
    c.part(rows(0, 2, 4, 5), Mat('#f6eccc', hi='#ffffff', lo='#c8b88a'), hi='tl', lo='rb')
    c.rect(1, 6, 3, 6, rgb('#8a6a2a'))
    return c


def ice_machine():
    """The ice machine in the alcove: a stainless cabinet, its ICE lettering in blue across the top, a hinged bin door
    with a handle, frost on it, a drip tray, a puddle under it. 18 wide, 30 tall."""
    c = Cv(18, 30)
    for y in range(30):
        for x in range(18):
            u = x / 17
            col = STEEL.hi if u < 0.12 else STEEL.base if u < 0.75 else STEEL.lo
            if (x + y * 3) % 11 == 0 and 0.1 < u < 0.8:
                col = tint(col, 0.2)                                            # the brushed steel's streaks
            c.px(x, y, col)
    c.part(rows(0, 0, 17, 9), Mat('#f0f4f8', hi='#ffffff', lo='#b8c0c8'), hi='tl', lo='rb')   # the top panel
    tiny(c, (18 - tiny_w('ICE')) // 2, 3, 'ICE', rgb('#2a6ad8'))              # (the big letters ran off its panel)
    c.part(rows(2, 12, 15, 24), Mat('#c8d0d8', hi='#eef2f6', lo='#7a848e'), hi='tl', lo='rb')  # the bin door
    c.rect(5, 13, 12, 14, rgb('#4a5462')); c.rect(5, 13, 12, 13, rgb('#8a96a4'))  # its handle
    for x in range(3, 15):
        if hsh(x, 1, 91) % 2:
            c.px(x, 23, rgb('#e8f4ff'))                                         # frost along its foot
    c.rect(1, 27, 16, 29, rgb('#4a525c')); c.rect(1, 27, 16, 27, rgb('#8a929c'))  # the plinth
    return c


def vending():
    """The soda machine: red, its front a lit panel of bottles behind glass in rows, a column of buttons, the coin slot,
    the slot at the bottom where the can drops, COLD DRINKS across the top. 20 wide, 36 tall."""
    c = Cv(20, 36)
    red = Mat('#c42a2a', hi='#ea5a4a', lo='#7a1414')
    c.part(rows(0, 0, 19, 35), red, hi='tl', lo='rb')
    c.rect(2, 1, 17, 7, rgb('#f6eedc'))
    tiny(c, (20 - tiny_w('SODA')) // 2, 2, 'SODA', rgb('#c42a2a'))
    # the lit window of bottles
    c.rect(2, 8, 13, 26, rgb('#fff4d0'))
    cans = ['#c42a2a', '#2a6ad8', '#f4c030', '#3aa04a', '#e86aa0', '#f08a2a']
    for r in range(4):
        y = 9 + r * 4 + (r // 2)
        for k in range(4):
            x = 3 + k * 3
            col = rgb(cans[(r * 4 + k) % len(cans)])
            c.rect(x, y, x + 1, y + 2, col); c.px(x, y, tint(col, 0.4))
        c.rect(2, y + 3, 13, y + 3, rgb('#d8c8a0'))                             # each shelf
    for y in range(9, 26, 3):                                                   # the buttons
        c.rect(15, y, 17, y + 1, rgb('#f0e8d8')); c.px(17, y + 1, rgb('#9a8a7a'))
    c.rect(15, 27, 17, 28, rgb('#2a2a2e')); c.px(16, 27, rgb('#8a8a90'))       # the coin slot
    c.rect(3, 29, 12, 32, rgb('#1a1a1e')); c.rect(3, 29, 12, 29, rgb('#4a4a52'))  # the can slot
    return c


def bug_zapper():
    """A bug zapper on a shepherd's hook: a little lantern-shaped cage with a blue tube inside, hung from the hook's
    curl, the iron hook down to the gravel. 14 wide, 46 tall."""
    c = Cv(14, 46)
    iron = rgb('#2a2a30')
    for y in range(4, 46):
        c.px(11, y, iron); c.px(12, y, rgb('#4a4a54'))
    for (x, y) in ((11, 3), (10, 2), (9, 1), (8, 1), (7, 1), (6, 2), (6, 3), (6, 4)):
        c.px(x, y, iron)
    c.rect(2, 5, 9, 6, rgb('#3a3a42')); c.px(2, 5, rgb('#6a6a76'))             # its cap
    for y in range(7, 17):
        for x in range(2, 10):
            col = rgb('#7ab8f0') if 4 <= x <= 7 else rgb('#2a3a5a')
            if x in (2, 9) or y % 2 == 0:
                col = rgb('#4a4a54') if x in (2, 9) else rgb('#3a4a6a') if col != rgb('#7ab8f0') else rgb('#a8d8ff')
            c.px(x, y, col)
    c.rect(2, 17, 9, 18, rgb('#3a3a42'))
    return c


def bench(w=34):
    """A wooden slat bench against the office wall, facing us: two back slats, the seat, iron ends. w wide, 22 tall."""
    c = Cv(w, 22)
    wood = Mat('#a8743e', hi='#cc9a5e', lo='#6e4622')
    iron = Mat('#3a3a40', hi='#6a6a74', lo='#1a1a20')
    for y0 in (1, 6):
        c.part(rows(1, y0, w - 2, y0 + 3), wood, hi='t', lo='b')
    for x0 in (0, w - 3):
        c.part(rows(x0, 0, x0 + 2, 21), iron, hi='l', lo='r')
    c.part(rows(1, 12, w - 2, 15), wood, hi='t', lo='b')
    c.rect(1, 16, w - 2, 16, shade(wood.lo, 0.2))
    for x in range(4, w - 4, 7):
        c.px(x, 13, rgb('#5a3a1e'))
    return c


def cooler_bucket():
    """An ice bucket, the motel's own: a beige plastic pail with a lid. 7 wide, 7 tall."""
    c = Cv(7, 7)
    c.part(rows(0, 0, 6, 1), Mat('#e8dcc4', hi='#fff6e8', lo='#b8a888'), hi='t', lo='b')
    c.part(rows(0, 2, 6, 6), Mat('#d8ccb0', hi='#f0e8d4', lo='#a8987a'), hi='l', lo='r')
    return c


# ══════════ the car ══════════

def classic_car():
    """A '59 convertible parked nose-in, seen from above and behind: long and low, flamingo pink with a white top folded
    down; the boot lid with its chrome strip, the two great tail fins with their bullet lamps, the wraparound chrome
    bumper and the plate; the seats (white and pink tuck-and-roll) inside, the wheel; the bonnet stretching away to its
    windscreen; the whitewall tyres just showing. 42 wide, 66 tall; its foot the middle of its bottom row."""
    c = Cv(42, 66)
    P = [rgb(x) for x in ('#8a2e4a', '#b8486a', '#e06a8e', '#f492ae', '#ffc0d2')]
    cx = 20.5

    def hw_at(y):
        """Half the body's width down its length (bonnet at the top, fins at the bottom)."""
        if y < 4:
            return 15 + y * 0.6
        if y > 50:
            return 19 + min(1.0, (y - 50) / 3)
        return 17.5
    # the body
    for y in range(0, 58):
        hw = hw_at(y)
        for x in range(int(cx - hw), int(cx + hw) + 1):
            u = (x - cx) / hw
            k = 3 if u < -0.75 else 2 if u < 0.55 else 1
            if u < -0.9:
                k = 4
            if u > 0.9:
                k = 0
            col = P[k]
            if abs(u) > 0.62 and abs(u) < 0.68 and 6 < y < 52:
                col = rgb('#f4f6f8') if u < 0 else rgb('#a8b0b8')               # the chrome side spear
            c.px(x, y, col)
    # the windscreen, near the top (the car points away from us), and the dash
    for y in range(12, 17):
        for x in range(int(cx - 14), int(cx + 15)):
            u = (x - cx) / 14
            col = rgb('#8ab0c8') if (x - y) % 7 > 1 else rgb('#d4e8f4')
            if y == 16:
                col = rgb('#2a2a30')
            c.px(x, y, col)
    c.rect(int(cx - 15), 11, int(cx + 15), 11, CHROME.hi)
    # the cockpit: the seats, the wheel, the folded top behind
    for y in range(17, 38):
        for x in range(int(cx - 14), int(cx + 15)):
            col = rgb('#f4ece0') if (x // 3) % 2 else rgb('#e8d8c4')            # tuck-and-roll
            if y in (17, 26, 27):
                col = rgb('#c8b8a0')
            c.px(x, y, col)
    for y in range(18, 26):                                                     # the front seat's back, pink piping
        c.px(int(cx - 14), y, P[1]); c.px(int(cx + 14), y, P[1])
    for k in range(0, 14):                                                      # the wheel
        a = k / 14 * math.pi * 2
        c.px(int(cx - 7 + math.cos(a) * 4.5), int(20 + math.sin(a) * 2.5), rgb('#f4f0e8') if k < 7 else rgb('#2a2a2e'))
    c.part(rows(int(cx - 15), 38, int(cx + 15), 42), Mat('#f6f2ea', hi='#ffffff', lo='#c0b8aa'), hi='t', lo='b')   # the top, folded
    # the boot lid and its chrome strip
    for y in range(43, 52):
        c.px(int(cx), y, CHROME.hi); c.px(int(cx) + 1, y, CHROME.lo)
    # the fins: up and back at each rear corner, with bullet lamps
    for side in (-1, 1):
        fx = cx + side * 17
        for y in range(40, 58):
            for d in range(0, 3):
                x = int(fx + side * (d - 1))
                c.px(x, y, P[4] if (side < 0 and d == 0) else P[3] if d == 1 else P[1])
        for (ly, col) in ((52, '#ff3a2a'), (53, '#ff7a5a'), (54, '#c01a1a')):
            c.px(int(fx), ly, rgb(col)); c.px(int(fx) - side, ly, rgb(col))
    # the rear face, toward us: bumper, plate, lamps
    for y in range(58, 66):
        for x in range(1, 41):
            u = (x - cx) / 20
            if y < 61:
                col = P[1] if abs(u) < 0.92 else P[0]
                if y == 58:
                    col = P[3]
            else:
                col = CHROME.hi if y == 61 else CHROME.base if y < 64 else CHROME.lo   # the wraparound bumper
                if abs(u) > 0.96:
                    continue
            c.px(x, y, col)
    for side in (-1, 1):                                                        # the tail lamps on its rear face
        x0 = int(cx + side * 15)
        c.rect(min(x0, x0 + side * 3), 59, max(x0, x0 + side * 3), 60, rgb('#e02a2a'))
        c.px(x0, 59, rgb('#ff8a7a'))
    c.rect(int(cx) - 5, 58, int(cx) + 5, 62, rgb('#f2e6a0'))                    # the plate (its number too small to
    for x in range(int(cx) - 3, int(cx) + 4, 2):                                # read: dots, not letters running off it)
        c.rect(x, 59, x, 61, rgb('#8a2a1a'))
    for side in (-1, 1):                                                        # whitewall tyres, just showing
        x0 = int(cx + side * 18)
        for y in (6, 7, 8, 9, 46, 47, 48, 49):
            c.px(x0 + side, y, rgb('#1a1a1e'))
            c.px(x0 + side * 2, y, rgb('#e8e8e4') if y in (7, 8, 47, 48) else rgb('#2a2a2e'))
    return c


# ══════════ the sign ══════════

def sign_post():
    """The motel's pole sign, by day (the page lights its neon after dark): a tall steel post on a concrete footing, and
    at its top a great board in turquoise sheet metal with a cream border, SAGUARO across it in pink neon tubes and MOTEL
    in turquoise ones under; from its left an arrow of bulbs pointing down at the drive; under the board, a box with NO
    and VACANCY in red tubes. 64 wide, 124 tall; its foot the middle of the post's bottom row (x 42).

    Returns the canvas, the box of each part of neon (for the page), and the bulbs' places."""
    c = Cv(64, 124)
    P = 42                                                                       # the post's middle
    # the post and its footing
    for y in range(40, 120):
        for x in range(P - 2, P + 3):
            u = (x - P + 2) / 4
            c.px(x, y, STEEL.hi if u < 0.25 else STEEL.base if u < 0.7 else STEEL.lo)
        if y % 16 == 0:
            c.rect(P - 2, y, P + 2, y, rgb('#7a5a3a'))                          # rust at its joints
    c.part(rows(P - 6, 117, P + 6, 123), Mat('#b8b0a4', hi='#dad4ca', lo='#7a746a'), hi='t', lo='b')   # the footing
    # the board
    bx0, by0, bx1, by1 = 18, 0, 63, 40
    for y in range(by0, by1 + 1):
        for x in range(bx0, bx1 + 1):
            edge = x - bx0 < 2 or bx1 - x < 2 or y - by0 < 2 or by1 - y < 2
            if edge:
                col = rgb('#f8ecd0') if (x - bx0 < 1 or y - by0 < 1) else rgb('#e4d0a8') if not (bx1 - x < 1 or by1 - y < 1) else rgb('#a88a5a')
            else:
                col = rgb('#3a8a8a') if (y + x // 6) % 9 else rgb('#347e7e')
                if noise(x, y, 4, 60) > 0.5:
                    col = rgb('#5aa49a')                                        # the paint chalked by the sun
                if (x - bx0) > 30 and (y - by0) > 30 and hsh(x, y, 61) % 5 == 0:
                    col = rgb('#8a5a3a')                                        # rust weeping from a rivet
            c.px(x, y, col)
    # its parts' tubes, unlit glass (the page lights them)
    parts = {}
    tube = lambda base: (rgb(base), tint(rgb(base), 0.35))

    def write(text, x, y, k, colour, name, dead=False):
        t = Cv(64, 124)
        neon_text(t, x, y, text, colour[0], colour[1])
        n = 0
        for yy in range(124):
            for xx in range(64):
                col = t.get(xx, yy)
                if col:
                    # dull glass by day; the NO's tubes plain grey glass, dead (only the page's light makes them red)
                    c.px(xx, yy, (rgb('#6e6e78') if col == colour[1] else rgb('#4c4c56')) if dead else mix(col, rgb('#d8d0c4'), 0.45))
                    n += 1
        parts[name] = [x - 1, y - 1, neon_w(text) + 2, 7 * k + 2]
    write('SAGUARO', *NEON_AT['name'], 1, tube('#ff4a9a'), 'name')
    write('MOTEL', 26, 16, 1, tube('#3af0e0'), 'motel')
    # the arrow: a band of yellow sheet metal sweeping out of the board's left side and round, down toward the drive,
    # ending in a big head; a red stripe down its middle where the bulbs sit
    def bend(t):
        """The arrow's middle line, t from 0 (at the board) to 1 (the head's root)."""
        ang = math.pi * 0.5 * t
        return 20 - 11 * math.sin(ang), 22 + 30 * (1 - math.cos(ang)) * 1.0 + 8 * t
    pts = [bend(k / 80) for k in range(81)]
    for y in range(18, 72):
        for x in range(0, 22):
            d = min(math.hypot(x - px, y - py) for px, py in pts)
            if d < 3.2:
                col = rgb('#f6cc48') if d < 1.2 else rgb('#e8b030') if d < 2.4 else rgb('#a87014')
                if x < min(p[0] for p in pts if abs(p[1] - y) < 1.5) - 1.5 if any(abs(p[1] - y) < 1.5 for p in pts) else False:
                    col = rgb('#ffe07a')
                c.px(x, y, col)
    hx, hy = pts[-1]
    for y in range(int(hy) - 1, int(hy) + 11):
        k = y - int(hy) + 1
        hw = 6 - k * 0.55
        for x in range(int(hx - hw), int(hx + hw) + 1):
            col = rgb('#f6cc48') if x < hx - 1 else rgb('#e8b030') if x < hx + 2 else rgb('#a87014')
            if k == 0:
                col = rgb('#ffe07a')
            c.px(x, y, col)
    # the bulbs: along a band under the words, and down the arrow's middle
    bulbs = []
    for x in range(22, 61, 4):
        bulbs.append([x, 30])
    for k in range(0, 81, 9):
        px, py = pts[k]
        bulbs.append([int(round(px)) - 1, int(round(py))])
    for k in range(3):
        bulbs.append([int(hx) - 1, int(hy) + 2 + k * 3])
    for b in bulbs:
        c.px(b[0], b[1], rgb('#fff8d8')); c.px(b[0] + 1, b[1], rgb('#c8b080'))
    # the vacancy box, under the board on the post
    vx0, vy0, vx1, vy1 = 17, 46, 63, 66
    c.part(rows(vx0, vy0, vx1, vy1), Mat('#2a2a30', hi='#5a5a66', lo='#121216'), hi='tl', lo='rb')
    c.rect(vx0 + 2, vy0 + 2, vx1 - 2, vy1 - 2, rgb('#1e1e24'))
    write('NO', *NEON_AT['no'], 1, tube('#ff3a2a'), 'no', dead=True)
    write('VACANCY', *NEON_AT['vacancy'], 1, tube('#ff5a3a'), 'vacancy')
    return c, parts, bulbs


# The neon's letters: the sign's own five-wide ones, but four wide for the long words (SAGUARO and VACANCY ran from
# one edge of their boards to the other), so each sits inside its board with a dot or two to spare.
NARROW = {
    'S': '0111 1000 1000 0110 0001 0001 1110', 'A': '0110 1001 1001 1111 1001 1001 1001', 'G': '0111 1000 1000 1011 1001 1001 0111',
    'U': '1001 1001 1001 1001 1001 1001 0110', 'R': '1110 1001 1001 1110 1010 1001 1001', 'O': '0110 1001 1001 1001 1001 1001 0110',
    'V': '1001 1001 1001 1001 1001 0110 0110', 'C': '0111 1000 1000 1000 1000 1000 0111', 'N': '1001 1101 1101 1011 1011 1001 1001',
    'Y': '1001 1001 1001 0110 0010 0010 0010',
}
NARROW_WORDS = ('SAGUARO', 'VACANCY')
NEON_AT = {'name': (23, 5), 'motel': (26, 16), 'no': (35, 48), 'vacancy': (23, 57)}


def neon_w(text):
    return len(text) * 5 - 1 if text in NARROW_WORDS else mc.sign_width(text, 1)


def neon_text(c, x, y, text, col, core):
    if text not in NARROW_WORDS:
        mc.sign(c, x, y, text, 1, col, core=core)
        return
    for ch in text:
        for r, ln in enumerate(NARROW[ch].split()):
            for i, b in enumerate(ln):
                if b == '1':
                    c.px(x + i, y + r, col)
        x += 5


def neon_layer(which):
    """The sign's neon tubes as they are when lit, for the page to lay over the sign after dark (each part its own
    picture, so the page can flicker and switch each): the same places as sign_post() draws them."""
    c = Cv(64, 124)
    cols = {'name': ('#ff4a9a', '#ffd0e8'), 'motel': ('#3af0e0', '#e0fff8'), 'no': ('#ff3a2a', '#ffd0c0'), 'vacancy': ('#ff5a3a', '#ffe0c8')}
    if which == 'cactus':
        for (x, y) in ((57, 17), (57, 18), (57, 19), (57, 20), (57, 21), (57, 22), (55, 19), (55, 18), (56, 20), (59, 18), (59, 17), (58, 19)):
            c.px(x, y, rgb('#7affa0'))
        return c
    text = {'name': 'SAGUARO', 'motel': 'MOTEL', 'no': 'NO', 'vacancy': 'VACANCY'}[which]
    x, y = NEON_AT[which]
    base, core = cols[which]
    neon_text(c, x, y, text, rgb(base), rgb(core))
    for yy in range(124):                                                        # the hot core of each tube
        for xx in range(64):
            col = c.get(xx, yy)
            if col and hsh(xx, yy, 3) % 3 == 0:
                c.px(xx, yy, mix(col, rgb('#ffffff'), 0.45))
    return c
