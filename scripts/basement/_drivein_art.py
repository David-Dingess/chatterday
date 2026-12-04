"""The drive-in's own kit, for scripts/basement/drivein.py (a file starting with _ is not a fit-out: the basement script
skips it). Each function returns a canvas of its own (mc.Cv), drawn in the house style: lit from the top left, a lit edge
and a shaded one on every part, texture in the material, the outline put on when it is placed.

The cars are seen as the car in the front yard's drive is (scripts/basement/_street_art.py car_rear): from behind and
above, so a car parked nose-in to the screen shows its boot and tail lights to us and its bonnet far up the picture; one
backed in (the wagon, the pickup: tailgates to the screen) shows us its grille and headlamps. Each car function returns
the canvas and a dict of what the scene needs from it, all from its top-left corner: `seats` (feet, as (x, y)), `lamps`
(the headlamps, and which way they shine: -1 up the picture, 1 down), `over` (a canvas the same size holding what sits in
front of whoever is sat in it, or None).

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here."""
import math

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
    return [shade(b, 2.2 * k), shade(b, k), b, tint(b, k), tint(b, 2.2 * k)]


def mat(col, k=0.3):
    b = rgb(col) if isinstance(col, str) else col
    return Mat(b, hi=tint(b, k), lo=shade(b, k + 0.05))


TINY = {
    'A': '010 101 111 101 101', 'B': '110 101 110 101 110', 'C': '011 100 100 100 011', 'D': '110 101 101 101 110',
    'E': '111 100 110 100 111', 'F': '111 100 110 100 100', 'G': '011 100 101 101 011', 'H': '101 101 111 101 101',
    'I': '111 010 010 010 111', 'K': '101 101 110 101 101', 'L': '100 100 100 100 111', 'M': '101 111 111 101 101',
    'N': '110 101 101 101 101', 'O': '010 101 101 101 010', 'P': '110 101 110 100 100', 'R': '110 101 110 101 101',
    'S': '011 100 010 001 110', 'T': '111 010 010 010 010', 'U': '101 101 101 101 111', 'W': '101 101 111 111 101',
    'Y': '101 101 010 010 010', 'Z': '111 001 010 100 111', 'J': '001 001 001 101 010', 'V': '101 101 101 101 010',
    'Q': '010 101 101 110 011', 'X': '101 101 010 101 101',
    '0': '111 101 101 101 111', '1': '010 110 010 010 111', '2': '110 001 010 100 111', '3': '110 001 010 001 110',
    '4': '101 101 111 001 001', '5': '111 100 110 001 110', '6': '011 100 111 101 111', '7': '111 001 010 010 010',
    '8': '111 101 111 101 111', '9': '111 101 111 001 110', '$': '011 110 010 011 110', '.': '000 000 000 000 010',
    ' ': '000 000 000 000 000', '-': '000 000 111 000 000', '!': '010 010 010 000 010', '/': '001 001 010 100 100',
    "'": '010 010 000 000 000', '?': '110 001 010 000 010', '&': '010 101 010 101 011', 'c': '000 011 100 100 011',
}


def tiny(c, x, y, text, col):
    col = rgb(col) if isinstance(col, str) else col
    for ch in text:
        for r, ln in enumerate(TINY[ch].split()):
            for i, b in enumerate(ln):
                if b == '1':
                    c.px(x + i, y + r, col)
        x += 4


def tiny_w(text):
    return len(text) * 4 - 1


def word(c, x, y, text, col, k=1, edge=None, core=None):
    mc.sign(c, x, y, text, k, rgb(col) if isinstance(col, str) else col, core=core, edge=edge)


GLASS = None


def _glass():
    global GLASS
    if GLASS is None:
        GLASS = [rgb(x) for x in ('#141c28', '#22304a', '#3a5272', '#7896b6', '#b8d0e4')]
    return GLASS


def glass_rows(c, y0, y1, inset, w, steep=False, dark=False):
    """A window seen from above and behind: tinted glass with the sky caught in slanting streaks, its frame's dark line
    along the top, darker toward the near side. `inset(y)` is how far in from each side it is on row y."""
    g = _glass()
    for y in range(y0, y1 + 1):
        i = inset(y)
        for x in range(i, w - i):
            k = 1 if dark else 2
            if not dark and (x - y * (2 if steep else 1)) % 11 in (0, 1):
                k = 4 if (x - y) % 22 < 11 else 3
            if x >= w - i - 3:
                k = max(0, k - 1)
            if y == y0:
                k = 0
            c.px(x, y, g[k])


def body_rows(c, y0, y1, w, b, inset=lambda y: 0, sheen=True):
    """Painted metal over rows y0..y1: lit down its left edge, in shade down its right, the paint catching the light in a
    slanting sheen, its own grain."""
    for y in range(y0, y1 + 1):
        i = inset(y)
        for x in range(i, w - i):
            u = (x - i) / max(1, w - 2 * i - 1)
            k = 3 if u < 0.1 else 1 if u > 0.88 else 2
            if sheen and k == 2 and (x - y * 2) % 29 in (0, 1, 2) and u < 0.7:
                k = 3
            col = b[k]
            if k == 2 and hsh(x, y, 700) % 19 == 0:
                col = mix(col, b[1], 0.3)
            c.px(x, y, col)


def tyres(c, w, y, wide=False):
    """The tyres under its sills, and the shadow between them."""
    tw = 8 if wide else 7
    for x0 in (1, w - 1 - tw):
        c.rect(x0, y, x0 + tw - 1, y + 4, rgb('#141418'))
        c.rect(x0 + 1, y + 2, x0 + tw - 2, y + 2, rgb('#2a2a30'))
        c.rect(x0 + 1, y, x0 + tw - 2, y, rgb('#34343c'))


def chrome_bumper(c, x0, x1, y, chrome=True):
    m = Mat('#c9ced6', hi='#ffffff', lo='#6a707a') if chrome else Mat('#2a2c32', hi='#55585f', lo='#141518')
    c.part([(y, x0 + 1, x1 - 1), (y + 1, x0, x1), (y + 2, x0 + 1, x1 - 1)], m, hi='t', lo='b')
    if chrome:
        c.rect(x0 + 3, y + 1, x0 + 8, y + 1, rgb('#ffffff'))


def plate(c, x, y, col='#2f4a8a'):
    c.part(rows(x, y, x + 9, y + 3), Mat('#f4f1e6', hi='#ffffff', lo='#b9b3a3'), hi='t', lo='b')
    for xx in range(x + 1, x + 9, 2):
        c.px(xx, y + 2, rgb(col))
    c.rect(x + 1, y + 1, x + 8, y + 1, rgb('#d8d2c0'))


# ───────────────────────── the cars ─────────────────────────

def saloon(body, roof=None, w=44, h=64, fins=False, stripes=None, scoop=False, chrome=True, spoiler=False):
    """A saloon parked nose-in: its bonnet far up the picture, the windscreen glimpsed past the roof, the roof (in a
    second colour, if given) lit along its left, the rear window sloping down to the boot, the tail lights and the plate,
    the bumper, the tyres under its sills, the wing mirrors standing out. `fins`: a fifties car's tail fins along its rear
    wings with bullet lamps in them; `stripes`: two racing stripes down its middle; `scoop` on the bonnet."""
    c = Cv(w, h)
    b = tones(body, 0.14)
    rf = tones(roof, 0.14) if roof else b

    def span(y):
        if y < 5:
            return 5 - y
        if y > h - 9:
            return 1 + (y - (h - 9)) // 3
        return 1
    body_rows(c, 0, h - 6, w, b, span)
    c.rect(9, 2, 22, 2, b[4])                                                            # the sun on the bonnet's nose
    for x in range(8, w - 8):
        c.px(x, 8, b[1] if x % 2 else b[2])                                              # the bonnet's crease
    if scoop:
        c.part(rows(w // 2 - 5, 2, w // 2 + 4, 6), Mat(b[1], hi=b[3], lo=b[0]), hi='t', lo='b')
        c.rect(w // 2 - 4, 3, w // 2 + 3, 3, rgb('#101014'))
    # the greenhouse
    glass_rows(c, 10, 17, lambda y: 7 + (17 - y) // 3, w)
    rm = Mat(rf[2], hi=rf[4], lo=rf[1])
    c.part([(18, 9, w - 10), (19, 8, w - 9)] + rows(7, 20, w - 8, 31), rm, hi='tl', lo='r')
    c.rect(10, 21, 22, 21, tint(rf[4], 0.3))
    c.rect(w - 9, 21, w - 9, 31, rf[0])
    glass_rows(c, 32, 42, lambda y: 7 - (y - 32) // 4, w, steep=True)
    for y in range(32, 43):
        i = 7 - (y - 32) // 4
        c.px(i - 1, y, b[3]); c.px(w - i, y, b[0])
    c.rect(w // 2 - 6, 33, w // 2 + 5, 33, rgb('#d83a3a') if not chrome else rgb('#4a5262'))
    if stripes:
        s = tones(stripes, 0.12)
        for sx in (w // 2 - 6, w // 2 + 2):
            for y in range(0, h - 9):
                if 10 <= y <= 17 or 32 <= y <= 42:
                    continue
                for x in (sx, sx + 1, sx + 2, sx + 3):
                    if c.get(x, y) is not None:
                        c.px(x, y, s[3] if x == sx else s[1] if x == sx + 3 else s[2])
    # the boot and the back
    c.part(rows(3, 43, w - 4, 49), Mat(b[2], hi=b[4], lo=b[1]), hi='t', lo='r')
    if stripes:
        s = tones(stripes, 0.12)
        for sx in (w // 2 - 6, w // 2 + 2):
            c.rect(sx, 44, sx + 3, 49, s[2]); c.rect(sx, 44, sx + 3, 44, s[3])
    c.rect(4, 50, w - 5, 50, b[0])
    c.part(rows(2, 51, w - 3, 57), Mat(b[1], hi=b[3], lo=b[0]), hi='t', lo='rb')
    if spoiler:
        c.part(rows(3, 46, w - 4, 48), Mat('#1a1a1e', hi='#4a4a54', lo='#0a0a0c'), hi='t', lo='b')
        c.rect(6, 49, 7, 50, rgb('#1a1a1e')); c.rect(w - 8, 49, w - 7, 50, rgb('#1a1a1e'))
    if fins:
        fm = Mat(b[3], hi=b[4], lo=b[1])
        for side in (0, 1):
            for y in range(30, 56):
                k = (y - 30) / 25
                fw = 1 + round(k * 2)
                x0 = 0 if side == 0 else w - 1 - fw
                for x in range(x0, x0 + fw + 1):
                    c.px(x, y, fm.hi if (x == x0 and side == 0) else fm.lo if (x == x0 + fw and side == 1) else fm.base)
            cx_ = 2 if side == 0 else w - 3
            c.part(rows(cx_ - 1, 49, cx_ + 1, 55), Mat('#d8202a', hi='#ff8070', lo='#7a0a10'), hi='t', lo='b')   # a bullet lamp
            c.px(cx_, 50, rgb('#ffd0c0'))
            c.rect(cx_ - 1, 30, cx_ + 1, 30, rgb('#e8ecf2'))                                       # the fin's chrome tip
        lights = ((4, 51, 9, 54), (w - 10, 51, w - 5, 54))
    else:
        lights = ((2, 51, 9, 54), (w - 10, 51, w - 3, 54))
    for x0, y0, x1, y1 in lights:
        c.part(rows(x0, y0, x1, y1), Mat('#c8202a', hi='#ff6a60', lo='#7a0a10'), hi='t', lo='b')
        c.rect(x0 + 1, y0 + 1, x0 + 3, y0 + 1, rgb('#ffc0b0'))
        if not fins:
            c.rect(x0, y1 + 1, x1, y1 + 1, rgb('#f2a03a'))
    plate(c, w // 2 - 5, 52)
    if chrome:
        c.rect(4, 50, w - 5, 50, rgb('#d8dde4'))                                       # a chrome strip along the boot lid
    chrome_bumper(c, 1, w - 2, h - 6, chrome)
    c.px(8, h - 3, rgb('#6a6e76')); c.px(9, h - 3, rgb('#3a3d44'))                     # the exhaust
    tyres(c, w, h - 5, wide=bool(stripes))
    for mx in (0, w - 3):                                                              # the wing mirrors
        c.part(rows(mx, 14, mx + 2, 17), Mat(b[2], hi=b[4], lo=b[0]), hi='t', lo='b')
    for x in (3, w - 4):                                                               # the headlamps, glimpsed at the front corners
        c.px(x, 1, rgb('#fff6d8')); c.px(x, 2, rgb('#c8c0a0'))
    info = dict(seats=[(w // 2 - 9, 13), (w // 2 + 9, 13)], lamps=[[3, 1], [w - 4, 1]], dir=-1, over=None, hood=(0, 10))
    return c, info


def hatch(body, w=40, h=58):
    """A little hatchback parked nose-in: a short bonnet, a steep hatch of glass to its tail, a roof spoiler over it, the
    wiper parked on the glass, chunky tail lights up its back corners."""
    c = Cv(w, h)
    b = tones(body, 0.14)

    def span(y):
        if y < 5:
            return 5 - y
        if y > h - 9:
            return 1 + (y - (h - 9)) // 3
        return 1
    body_rows(c, 0, h - 6, w, b, span)
    c.rect(8, 2, 18, 2, b[4])
    for x in range(8, w - 8):
        c.px(x, 7, b[1] if x % 2 else b[2])
    glass_rows(c, 9, 15, lambda y: 7 + (15 - y) // 3, w)
    rm = Mat(b[2], hi=b[4], lo=b[1])
    c.part([(16, 9, w - 10), (17, 8, w - 9)] + rows(7, 18, w - 8, 28), rm, hi='tl', lo='r')
    c.rect(10, 19, 20, 19, tint(b[4], 0.3))
    for x in range(9, w - 9, 3):                                                       # roof bars
        c.px(x, 23, b[1])
    c.part(rows(6, 29, w - 7, 31), Mat('#22242a', hi='#4a4e58', lo='#101014'), hi='t', lo='b')   # the spoiler
    glass_rows(c, 32, 43, lambda y: 6, w, steep=True)
    line(c, w // 2, 43, w // 2 + 8, 37, rgb('#101014'))                                # the wiper
    c.part(rows(3, 44, w - 4, 51), Mat(b[1], hi=b[3], lo=b[0]), hi='t', lo='rb')
    for x0 in (2, w - 7):                                                              # tail lights up the corners
        c.part(rows(x0, 36, x0 + 4, 50), Mat('#c8202a', hi='#ff6a60', lo='#7a0a10'), hi='tl', lo='rb')
        c.rect(x0 + 1, 37, x0 + 1, 40, rgb('#ffc0b0'))
        c.rect(x0, 46, x0 + 4, 47, rgb('#f2a03a'))
    plate(c, w // 2 - 5, 46)
    c.part([(h - 6, 2, w - 3), (h - 5, 1, w - 2), (h - 4, 2, w - 3)], Mat('#2a2c32', hi='#55585f', lo='#141518'), hi='t', lo='b')
    tyres(c, w, h - 5)
    for mx in (0, w - 3):
        c.part(rows(mx, 12, mx + 2, 15), Mat(b[2], hi=b[4], lo=b[0]), hi='t', lo='b')
    for x in (3, w - 4):
        c.px(x, 1, rgb('#fff6d8')); c.px(x, 2, rgb('#c8c0a0'))
    return c, dict(seats=[(w // 2 - 8, 11), (w // 2 + 8, 11)], lamps=[[3, 1], [w - 4, 1]], dir=-1, over=None, hood=(0, 9))


def convertible(body, leather='#c8b48a', w=44, h=64):
    """A convertible with its top down, parked nose-in: the long bonnet, a low windscreen in a chrome frame, the
    steering wheel and the dash, the front bench (whose back stands in front of whoever sits in it: the `over` canvas),
    the back seat, the folded hood under its boot cover, the tail lights, chrome."""
    c = Cv(w, h)
    over = Cv(w, h)
    b = tones(body, 0.14)
    lt = tones(leather, 0.14)

    def span(y):
        if y < 5:
            return 5 - y
        if y > h - 9:
            return 1 + (y - (h - 9)) // 3
        return 1
    body_rows(c, 0, h - 6, w, b, span)
    c.rect(9, 2, 22, 2, b[4])
    for x in range(8, w - 8):
        c.px(x, 9, b[1] if x % 2 else b[2])
    c.part(rows(w // 2 - 1, 1, w // 2, 4), Mat('#e8ecf2', hi='#ffffff', lo='#8a909a'), hi='t', lo='b')   # the bonnet ornament
    # the windscreen: low, raked, in a chrome frame
    glass_rows(c, 12, 15, lambda y: 6, w)
    c.rect(5, 11, w - 6, 11, rgb('#e8ecf2')); c.rect(5, 12, 5, 15, rgb('#c9ced6')); c.rect(w - 6, 12, w - 6, 15, rgb('#8a909a'))
    # the cabin, open to the sky: the dash, the wheel, the floor, the seats
    cab0, cab1 = 16, 40
    for y in range(cab0, cab1 + 1):
        for x in range(4, w - 4):
            c.px(x, y, rgb('#2a2026') if (x + y) % 3 else rgb('#241a20'))
    c.part(rows(4, 16, w - 5, 17), Mat('#3a2a30', hi='#5a4048', lo='#1a1216'), hi='t', lo='b')  # the dash
    for k in range(3):
        c.px(10 + k * 3, 17, rgb('#f2d878'))                                            # its dials
    for y, x0, x1 in ellipse(13, 21, 4.5, 2.2):                                         # the steering wheel
        c.px(x0, y, rgb('#1a1418')); c.px(x1, y, rgb('#1a1418'))
    c.rect(9, 19, 17, 19, rgb('#1a1418')); c.rect(9, 23, 17, 23, rgb('#3a3036')); c.px(13, 21, rgb('#c9ced6'))
    seat = Mat(lt[2], hi=lt[4], lo=lt[1])
    c.part(rows(5, 21, w - 6, 25), seat, hi='t', lo='b')                                # the front bench's cushion
    for x in range(8, w - 6, 5):
        c.rect(x, 22, x, 25, lt[1])                                                     # its pleats
    c.part(rows(5, 34, w - 6, 37), seat, hi='t', lo='b')                                # the back seat
    for x in range(8, w - 6, 5):
        c.rect(x, 35, x, 37, lt[1])

    def back(cv):                                                                       # the front bench's back (in front of its sitters)
        cv.part([(26, 6, w - 7)] + rows(5, 27, w - 6, 31), Mat(lt[3], hi=lt[4], lo=lt[1]), hi='t', lo='b')
        for x in range(8, w - 6, 5):
            cv.rect(x, 28, x, 31, lt[2])
        cv.rect(5, 32, w - 6, 32, shade(lt[1], 0.3))
        for y in range(16, 41):                                                         # the doors' tops, either side of the cabin
            cv.px(2, y, b[3]); cv.px(3, y, b[2]); cv.px(w - 3, y, b[0]); cv.px(w - 4, y, b[1])
        cv.rect(2, 16, 2, 40, rgb('#e8ecf2'))                                           # (a chrome strip along the near one)
        cv.rect(w - 3, 16, w - 3, 40, rgb('#8a909a'))
    back(over)
    # the boot cover over the folded hood, the boot, the back
    c.part(rows(4, 41, w - 5, 45), Mat('#e8e0c8', hi='#fffbe8', lo='#a8a088'), hi='t', lo='b')
    for x in range(6, w - 5, 4):
        c.px(x, 43, rgb('#c8c0a8'))
    c.part(rows(3, 46, w - 4, 50), Mat(b[2], hi=b[4], lo=b[1]), hi='t', lo='r')
    c.part(rows(2, 51, w - 3, 57), Mat(b[1], hi=b[3], lo=b[0]), hi='t', lo='rb')
    for x0, x1 in ((2, 9), (w - 10, w - 3)):
        c.part(rows(x0, 51, x1, 54), Mat('#c8202a', hi='#ff6a60', lo='#7a0a10'), hi='t', lo='b')
        c.rect(x0 + 1, 52, x0 + 3, 52, rgb('#ffc0b0'))
    plate(c, w // 2 - 5, 52)
    c.rect(4, 50, w - 5, 50, rgb('#d8dde4'))
    chrome_bumper(c, 1, w - 2, h - 6)
    tyres(c, w, h - 5)
    for mx in (0, w - 3):
        c.part(rows(mx, 12, mx + 2, 15), Mat(b[2], hi=b[4], lo=b[0]), hi='t', lo='b')
    for x in (3, w - 4):
        c.px(x, 1, rgb('#fff6d8')); c.px(x, 2, rgb('#c8c0a0'))
    return c, dict(seats=[(w // 2 - 9, 12), (w // 2 + 9, 12)], inside=[(w // 2 - 9, 30), (w // 2 + 9, 30)], lamps=[[3, 1], [w - 4, 1]],
                   dir=-1, over=over, hood=(0, 10))


def _front(c, w, y, b, chrome=True, round_lamps=True):
    """The front of a car backed in, facing us: its grille, the headlamps either side, the bumper, the tyres."""
    c.part(rows(2, y, w - 3, y + 6), Mat(b[1], hi=b[3], lo=b[0]), hi='t', lo='rb')
    g0, g1 = 11, w - 12
    c.part(rows(g0, y + 1, g1, y + 5), Mat('#c9ced6', hi='#ffffff', lo='#6a707a'), hi='tl', lo='rb')
    for x in range(g0 + 1, g1, 2):
        c.rect(x, y + 2, x, y + 4, rgb('#3a3e46'))
    lamps = []
    for lx in (6, w - 7):
        if round_lamps:
            c.part(ellipse(lx, y + 3, 2.6, 2.6), Mat('#fff6d8', hi='#ffffff', lo='#c8b878'), hi='tl', lo='rb')
            c.px(lx, y, rgb('#e8ecf2'))
        else:
            c.part(rows(lx - 3, y + 2, lx + 3, y + 4), Mat('#fff6d8', hi='#ffffff', lo='#c8b878'), hi='t', lo='b')
        lamps.append([lx, y + 3])
    chrome_bumper(c, 1, w - 2, y + 7, chrome)
    tyres(c, w, y + 8)
    return lamps


def pickup(body, w=44, h=70):
    """A pickup backed in, its bed to the screen: the tailgate's top rail at the far end, the bed (its ribbed floor, the
    wheel arches standing in it, a cool box) with two lawn chairs in it, their backs to us (the `over` canvas, in front of
    whoever sits in them); the cab's little back window, its roof, the windscreen toward us, the bonnet, the grille and
    the round headlamps."""
    c = Cv(w, h)
    over = Cv(w, h)
    b = tones(body, 0.15)

    def span(y):
        if y > h - 8:
            return 1 + (y - (h - 8)) // 3
        return 0
    body_rows(c, 0, h - 9, w, b, span)
    # the bed
    for y in range(3, 28):
        for x in range(4, w - 4):
            col = rgb('#3a3a42') if (x - 4) % 4 == 0 else rgb('#4e4e58') if (x - 4) % 4 == 1 else rgb('#44444e')
            if y < 6:
                col = shade(col, 0.25)
            c.px(x, y, col)
    for x0 in (4, w - 10):                                                             # the wheel arches in the bed
        c.part(rows(x0, 13, x0 + 5, 21), Mat(b[1], hi=b[3], lo=b[0]), hi='t', lo='rb')
    c.part(rows(0, 0, w - 1, 2), Mat(b[3], hi=b[4], lo=b[1]), hi='t', lo='b')          # the tailgate's top rail
    c.rect(w // 2 - 4, 1, w // 2 + 3, 1, rgb('#c9ced6'))
    for x in (0, 1, 2, 3):                                                             # the bed's sides, their rails lit
        for y in range(3, 28):
            c.px(x, y, b[3] if x == 0 else b[2])
    for x in (w - 4, w - 3, w - 2, w - 1):
        for y in range(3, 28):
            c.px(x, y, b[1] if x == w - 1 else b[2])
    # the cab
    c.part(rows(3, 28, w - 4, 30), Mat(b[2], hi=b[4], lo=b[1]), hi='t', lo='b')
    glass_rows(c, 30, 32, lambda y: 12, w, dark=True)
    c.part([(33, 6, w - 7), (34, 5, w - 6)] + rows(5, 35, w - 6, 42), Mat(b[2], hi=b[4], lo=b[1]), hi='tl', lo='r')
    c.rect(8, 35, 18, 35, tint(b[4], 0.3))
    glass_rows(c, 43, 49, lambda y: 5 - (y - 43) // 3, w)
    c.rect(4, 49, w - 5, 49, rgb('#1a1a20'))
    for x in range(8, w - 8):
        c.px(x, 56, b[1] if x % 2 else b[2])                                           # the bonnet's crease
    c.rect(10, 51, 24, 51, b[4])
    lamps = _front(c, w, h - 16, b)
    for mx in (0, w - 3):
        c.part(rows(mx, 42, mx + 2, 45), Mat(b[2], hi=b[4], lo=b[0]), hi='t', lo='b')
    # a cool box in the bed's corner, a blanket over the other wheel arch
    c.part(rows(17, 4, 26, 8), Mat('#2f62d8', hi='#6a96f6', lo='#1b3c94'), hi='t', lo='b')
    c.rect(17, 4, 26, 4, rgb('#f4f6f9')); c.rect(20, 6, 23, 6, rgb('#f4f6f9'))
    # the two lawn chairs: their seats (behind their sitters), their backs (in front)
    seats = []
    for cx in (11, w - 12):
        web(c, cx - 7, 13, 14, 5, ('#d84a3a', '#f2efe6'))
        seats.append((cx, 21))

        def back(cv, cx=cx):
            chair_back(cv, cx - 7, 17, 14, 8, ('#d84a3a', '#f2efe6'))
        back(over)
    return c, dict(seats=seats, lamps=lamps, dir=1, over=over, bed=(3, 27))


def wagon(body, wood='#a8743e', w=46, h=76):
    """An estate car backed in with its tailgate down toward the screen: the tailgate lying flat at the far end (its
    inside lit, chrome hinges), the load space heaped with a patchwork quilt and pillows, the wood-panelled sides of a
    'woodie', the long roof with its rack, the windscreen toward us, the bonnet, the grille and round headlamps."""
    c = Cv(w, h)
    b = tones(body, 0.14)
    wd = tones(wood, 0.16)

    def span(y):
        if y > h - 8:
            return 1 + (y - (h - 8)) // 3
        return 0
    body_rows(c, 8, h - 9, w, b, span)
    # the tailgate, down
    c.part(rows(2, 0, w - 3, 6), Mat('#d8cfb8', hi='#f4efe0', lo='#9a9280'), hi='t', lo='b')
    for x in range(5, w - 5, 6):
        c.rect(x, 1, x, 5, rgb('#c0b8a0'))
    c.rect(2, 7, w - 3, 7, rgb('#3a3a40'))
    for hx in (8, w - 9):
        c.rect(hx, 6, hx + 2, 8, rgb('#e8ecf2'))
    # the load space: a patchwork quilt, pillows, a thermos
    quilt = [rgb(x) for x in ('#d84a3a', '#f2c230', '#3a7ad8', '#f2efe6', '#3f8a3c', '#e87ab0')]
    for y in range(9, 29):
        for x in range(4, w - 4):
            q = quilt[((x - 4) // 6 + (y - 9) // 5 * 2 + hsh((x - 4) // 6, (y - 9) // 5, 701)) % len(quilt)]
            if (x - 4) % 6 == 0 or (y - 9) % 5 == 0:
                q = shade(q, 0.25)
            if noise(x, y, 6, 702) > 0.4:
                q = shade(q, 0.12)
            elif noise(x, y, 6, 702) < -0.45:
                q = tint(q, 0.12)
            c.px(x, y, q)
    for px_ in (8, 24):
        c.part(rows(px_, 21, px_ + 11, 27), Mat('#f4f1e6', hi='#ffffff', lo='#c0bba8'), hi='tl', lo='rb')
        c.rect(px_ + 2, 23, px_ + 9, 23, rgb('#e0dccb'))
    c.part(rows(w - 10, 11, w - 7, 18), Mat('#c8282c', hi='#ff6a5a', lo='#7a1414'), hi='l', lo='r')   # the thermos
    c.rect(w - 10, 10, w - 7, 10, rgb('#e8ecf2'))
    # the sides: wood panels in a light frame
    for x0 in (0, w - 4):
        for y in range(8, h - 18):
            for x in range(x0, x0 + 4):
                k = 3 if x == x0 and x0 == 0 else 1 if x == x0 + 3 and x0 > 0 else 2
                col = wd[k]
                if (y + x * 3) % 9 == 0:
                    col = wd[1]
                c.px(x, y, col)
        c.rect(x0, 8, x0 + 3, 8, rgb('#e8dcc0'))
    # the roof and its rack
    c.part([(29, 5, w - 6)] + rows(4, 30, w - 5, 50), Mat(b[2], hi=b[4], lo=b[1]), hi='tl', lo='r')
    c.rect(7, 31, 20, 31, tint(b[4], 0.3))
    for ry in (33, 41, 49):
        c.part(rows(5, ry, w - 6, ry + 1), Mat('#a8743e', hi='#d8a468', lo='#6e4624'), hi='t', lo='b')
    for rx in (6, w - 8):
        c.rect(rx, 32, rx + 1, 50, rgb('#c9ced6'))
    glass_rows(c, 51, 56, lambda y: 5 - (y - 51) // 3, w)
    c.rect(4, 56, w - 5, 56, rgb('#1a1a20'))
    for x in range(8, w - 8):
        c.px(x, 62, b[1] if x % 2 else b[2])
    lamps = _front(c, w, h - 16, b)
    for mx in (0, w - 3):
        c.part(rows(mx, 50, mx + 2, 53), Mat(b[2], hi=b[4], lo=b[0]), hi='t', lo='b')
    return c, dict(seats=[(w // 2 - 10, 5), (w // 2 + 10, 5)], lamps=lamps, dir=1, over=None, gate=(0, 7))


def van(body, top='#f2ecd8', w=46, h=70):
    """A split-screen camper van parked nose-in: the top of its V-front and the two panes of its windscreen at the far
    end, the long cream roof with a rack and a rolled-up blanket on it (sit up there), the two-tone back: its little
    window, the engine lid's louvres, round tail lamps, the spare on the door, the bumper."""
    c = Cv(w, h)
    b = tones(body, 0.14)
    t = tones(top, 0.1)

    def span(y):
        if y < 4:
            return 4 - y
        if y > h - 8:
            return 1 + (y - (h - 8)) // 3
        return 1
    body_rows(c, 0, h - 6, w, b, span)
    # the front: its V and the split windscreen
    for y in range(1, 7):
        for x in range(5, w - 5):
            c.px(x, y, t[3] if y < 3 else t[2])
    glass_rows(c, 2, 6, lambda y: 7, w)
    c.rect(w // 2, 2, w // 2, 6, t[1])
    # the roof
    c.part(rows(3, 7, w - 4, 42), Mat(t[2], hi=t[4], lo=t[1]), hi='tl', lo='r')
    for y in range(9, 42, 3):
        c.rect(5, y, w - 6, y, t[1] if y % 2 else mix(t[1], t[2], 0.5))                 # its ribs
    c.rect(6, 9, 18, 9, t[4])
    for rx in (6, w - 8):
        c.rect(rx, 10, rx + 1, 24, rgb('#c9ced6'))
    for ry in (11, 23):
        c.rect(6, ry, w - 7, ry, rgb('#a8adb4'))
    # a blanket spread on the roof for sitting on
    for y in range(26, 37):
        for x in range(8, w - 8):
            col = rgb('#c84a3a') if ((x - 8) // 3 + (y - 26) // 3) % 2 else rgb('#f2e8d0')
            if y == 36 or x == w - 9:
                col = shade(col, 0.25)
            c.px(x, y, col)
    # the back
    c.part(rows(2, 43, w - 3, 46), Mat(t[2], hi=t[4], lo=t[1]), hi='t', lo='r')
    glass_rows(c, 44, 48, lambda y: 10, w)
    c.part(rows(2, 49, w - 3, h - 8), Mat(b[1], hi=b[3], lo=b[0]), hi='t', lo='rb')
    for y in range(52, 58, 2):                                                         # the engine lid's louvres
        c.rect(w // 2 - 9, y, w // 2 + 8, y, b[0]); c.rect(w // 2 - 9, y + 1, w // 2 + 8, y + 1, b[3])
    c.part(ellipse(w // 2, 50, 3, 2), Mat('#e8ecf2', hi='#ffffff', lo='#8a909a'), hi='tl', lo='rb')   # the badge
    for lx in (5, w - 6):
        c.part(ellipse(lx, 53, 2, 2.5), Mat('#c8202a', hi='#ff6a60', lo='#7a0a10'), hi='tl', lo='rb')
        c.px(lx - 1, 52, rgb('#ffc0b0'))
    plate(c, w // 2 - 5, 59)
    chrome_bumper(c, 1, w - 2, h - 6)
    tyres(c, w, h - 5)
    for mx in (0, w - 3):
        c.part(rows(mx, 8, mx + 2, 11), Mat(b[2], hi=b[4], lo=b[0]), hi='t', lo='b')
    for x in (4, w - 5):
        c.px(x, 1, rgb('#fff6d8'))
    return c, dict(seats=[(w // 2 - 9, 34), (w // 2 + 9, 34)], lamps=[[4, 1], [w - 5, 1]], dir=-1, over=None, roof=(7, 42))


# ───────────────────────── by the cars ─────────────────────────

def web(c, x0, y0, w, h, cols):
    """Plastic webbing seen from above (a lawn chair's seat): straps over and under each other in two colours."""
    a, b = rgb(cols[0]), rgb(cols[1])
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            col = a if ((x - x0) // 3 + (y - y0) // 2) % 2 else b
            if y == y0 + h - 1:
                col = shade(col, 0.25)
            c.px(x, y, col)
    c.rect(x0, y0 + h, x0 + w - 1, y0 + h, rgb('#7a808a'))


def chair_back(c, x0, y0, w, h, cols):
    """A lawn chair's back seen from behind: woven straps in a frame of bright tube, its arms either side."""
    tube = Mat('#c9ced6', hi='#f4f6f9', lo='#7a808a')
    a, b = shade(rgb(cols[0]), 0.12), shade(rgb(cols[1]), 0.12)
    for y in range(y0 + 1, y0 + h):
        for x in range(x0 + 1, x0 + w - 1):
            vertical = (x - x0) // 3 % 2 == 0
            horiz = (y - y0) // 3 % 2 == 0
            over = (((x - x0) // 3) + ((y - y0) // 3)) % 2
            col = a if (horiz if over else vertical) else b
            if (x - x0) % 3 == 2 or (y - y0) % 3 == 2:
                col = shade(col, 0.22)
            c.px(x, y, col)
    c.rect(x0, y0, x0 + w - 1, y0, tube.hi)
    c.rect(x0, y0, x0, y0 + h, tube.hi); c.rect(x0 + w - 1, y0, x0 + w - 1, y0 + h, tube.lo)
    c.rect(x0, y0 + h, x0 + w - 1, y0 + h, tube.lo)


def lawn_chair_back(cols=('#3f8a3c', '#f2efe6')):
    """A folding lawn chair seen from behind, its sitter facing up the picture: the seat (behind them) and the legs under
    it, then the back (in front of them, the second canvas). 22 by 26; its sitter's feet are at (11, 14)."""
    w, h = 22, 26
    seat, back = Cv(w, h), Cv(w, h)
    tube = Mat('#c9ced6', hi='#f4f6f9', lo='#7a808a')
    line(seat, 2, 8, 19, 20, tube.lo); line(seat, 19, 8, 2, 20, tube.base)            # the crossed legs, seen past the seat
    web(seat, 3, 4, 16, 6, cols)
    for fx in (1, 19):
        seat.rect(fx, 21, fx + 1, 22, rgb('#3a3d46'))
    chair_back(back, 3, 10, 16, 10, cols)
    for ax in (0, 19):                                                                  # the arms, and the frame down to the feet
        back.part(rows(ax, 9, ax + 2, 10), tube, hi='t', lo='b')
        back.rect(ax + 1, 11, ax + 1, 22, tube.lo if ax else tube.base)
    for fx in (0, 20):
        back.rect(fx, 23, fx + 1, 24, rgb('#3a3d46'))
    return seat, back, (11, 14)


def speaker_post():
    """A speaker post: a grey steel pole on a concrete foot, its junction head at the top, and the two window speakers
    hung either side on their hooks (grilles, chrome rims, their curly leads), a number plate. 16 by 32; its foot is the
    middle of its bottom row."""
    c = Cv(16, 32)
    steel = Mat('#8a9098', hi='#c8ced6', lo='#4a5058')
    c.part(rows(7, 6, 8, 29), steel, hi='l', lo='r')
    c.part(rows(5, 1, 10, 6), Mat('#6a7078', hi='#a8aeb6', lo='#3a4048'), hi='tl', lo='rb')
    c.rect(6, 3, 9, 3, rgb('#f2c230'))                                                  # its yellow band
    for sx in (0, 11):                                                                  # the speakers on their hooks
        c.part(rows(sx, 7, sx + 4, 13), Mat('#5a6068', hi='#9aa0a8', lo='#2a3038'), hi='tl', lo='rb')
        c.rect(sx, 7, sx + 4, 7, rgb('#d8dde4'))
        for y in (9, 11):
            for x in range(sx + 1, sx + 4, 2):
                c.px(x, y, rgb('#1a1e24'))
        c.px(sx + 2 if sx else sx + 2, 6, rgb('#3a4048'))
        lead = sx + 2
        for y in range(14, 22):
            c.px(lead + (1 if y % 3 == 0 else 0 if y % 3 == 1 else -1), y, rgb('#2a2e34'))
    c.part(rows(4, 28, 11, 31), Mat('#b8b4aa', hi='#d8d4ca', lo='#8a867c'), hi='t', lo='b')   # the concrete foot
    return c


def swing_set():
    """A swing set seen from the front: an A-frame of green tube at each end, the top bar, the hangers for two swings (the page
    draws their chains and black strap seats, so they can swing), a worn dip in the ground under each. 78 by 60; its feet are along its bottom row. Returns it and the
    swings' seats (the middle of each, from its top-left)."""
    w, h = 78, 60
    c = Cv(w, h)
    tube = Mat('#2f8a5a', hi='#5ac08a', lo='#1a5a38')
    for x0 in (6, w - 7):                                                               # the A-frames
        line(c, x0, 4, x0 - 5, h - 1, tube.hi); line(c, x0 + 1, 4, x0 - 4, h - 1, tube.base)
        line(c, x0, 4, x0 + 5, h - 1, tube.base); line(c, x0 + 1, 4, x0 + 6, h - 1, tube.lo)
        c.rect(x0 - 3, 30, x0 + 4, 30, tube.lo)
    c.part(rows(2, 2, w - 3, 5), tube, hi='t', lo='b')                                  # the top bar
    c.rect(4, 3, 20, 3, tint(tube.hi, 0.3))
    seats = []
    for sx in (24, w - 25):
        for cx in (sx - 7, sx + 7):
            c.rect(cx - 1, 5, cx + 1, 6, rgb('#4a4e56'))                               # the hangers (the page draws the chains and seat, swinging)
        seats.append((sx, 47))
    return c, seats


def slide():
    """A playground slide seen from the front and a little above: the ladder up its back, the platform with a hoop of rail,
    the shining steel chute running down toward us, its lip at the foot. 30 by 56; its foot is its bottom row."""
    w, h = 30, 56
    c = Cv(w, h)
    red = Mat('#d8342c', hi='#ff6a5a', lo='#8a1a14')
    steel = Mat('#c9ced6', hi='#f4f6f9', lo='#7a808a')
    for lx in (8, 21):                                                                  # the ladder's rails, behind
        c.part(rows(lx, 0, lx + 1, 22), red, hi='l', lo='r')
    for y in range(2, 22, 4):
        c.rect(9, y, 21, y, rgb('#8a1a14'))
    c.part(rows(6, 18, 23, 22), Mat('#f2c230', hi='#fff0a0', lo='#a8801a'), hi='t', lo='b')     # the platform
    for y in range(22, h - 2):                                                           # the chute, widening toward us
        k = (y - 22) / (h - 24)
        x0, x1 = round(8 - 2 * k), round(21 + 2 * k)
        for x in range(x0, x1 + 1):
            col = steel.base
            if x in (x0, x1):
                col = red.base if x == x0 else red.lo
            elif x == x0 + 1:
                col = steel.hi
            elif x == x1 - 1:
                col = steel.lo
            elif (x - y // 2) % 7 == 0:
                col = tint(steel.base, 0.4)
            c.px(x, y, col)
    c.part(rows(4, h - 3, 25, h - 1), steel, hi='t', lo='b')                            # the lip
    for lx in (5, 24):
        c.rect(lx, 22, lx, h - 1, red.lo)
    return c


def merry_go_round():
    """A roundabout seen from above and in front: a painted disc in four colours with its rim, the hand rails rising from
    the hub, its shadow under the rim. 40 by 22."""
    w, h = 40, 22
    c = Cv(w, h)
    cols = [rgb(x) for x in ('#d8342c', '#f2c230', '#2f62d8', '#3f8a3c')]
    cx, cy, rx, ry = 20, 13, 19, 7
    for y in range(cy - ry, cy + ry + 1):
        for x in range(cx - rx, cx + rx + 1):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if d > 1:
                continue
            a = math.atan2((y - cy) * rx / ry, x - cx)
            col = cols[int(((a + math.pi) / (2 * math.pi)) * 8) % 4]
            if d > 0.82:
                col = shade(col, 0.25) if y > cy else tint(col, 0.2)
            c.px(x, y, col)
    c.part(rows(cx - rx + 1, cy + ry, cx + rx - 1, cy + ry + 2), Mat('#8a9098', hi='#c8ced6', lo='#4a5058'), hi='t', lo='b')
    steel = rgb('#c9ced6')
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        ex, ey = cx + math.cos(a) * 14, cy + math.sin(a) * 5
        line(c, cx, cy - 6, round(ex), round(ey) - 4, steel)
        line(c, round(ex), round(ey) - 4, round(ex), round(ey), rgb('#8a9098'))
    c.part(rows(cx - 1, cy - 7, cx + 1, cy), Mat('#c9ced6', hi='#ffffff', lo='#6a707a'), hi='l', lo='r')
    return c


def spring_rider():
    """A spring rider: a red horse with a yellow mane and handles, on its coiled spring. 16 by 22."""
    c = Cv(16, 22)
    for y in range(14, 21):
        c.rect(5, y, 10, y, rgb('#c9ced6') if y % 2 else rgb('#6a707a'))
    c.part(rows(3, 20, 12, 21), Mat('#8a9098', hi='#c8ced6', lo='#4a5058'), hi='t', lo='b')
    horse = Mat('#d8342c', hi='#ff6a5a', lo='#8a1a14')
    c.part(rows(3, 8, 13, 13), horse, hi='tl', lo='rb')                                # its body
    c.part(rows(10, 2, 14, 8), horse, hi='tl', lo='rb')                                # its head
    c.px(13, 4, rgb('#1a1a1e'))
    c.rect(9, 2, 9, 8, rgb('#f2c230')); c.rect(8, 3, 8, 6, rgb('#f2c230'))            # its mane
    c.rect(1, 9, 2, 11, rgb('#f2c230'))                                                # its tail
    c.rect(11, 6, 12, 6, rgb('#e8ecf2'))                                               # a handle
    return c


def lamp_post(h=50):
    """A lot lamp: a dark green pole on a concrete foot, a hooded lamp on an arm, its glass. Returns it and where its
    light is, from its top-left."""
    w = 12
    c = Cv(w, h)
    pole = Mat('#2e4a3a', hi='#4e7a62', lo='#16261e')
    c.part(rows(5, 10, 6, h - 4), pole, hi='l', lo='r')
    c.part(rows(4, h - 9, 7, h - 6), pole, hi='l', lo='r')                              # a collar low on it
    # the lantern: a cap, four panes of warm glass in a dark frame, a finial
    c.part([(1, 5, 6), (2, 3, 8), (3, 2, 9)], pole, hi='t', lo='b')
    c.px(5, 0, pole.hi); c.px(6, 0, pole.lo)
    for y in range(4, 9):
        for x in range(2, 10):
            col = rgb('#fff2c0') if x in (3, 4) else rgb('#f2d890') if x < 8 else rgb('#c8a860')
            if x in (2, 5, 9):
                col = pole.lo if x != 2 else pole.base
            c.px(x, y, col)
    c.part(rows(2, 9, 9, 9), pole, hi='t', lo='b')
    c.part(rows(3, h - 4, 8, h - 1), Mat('#b8b4aa', hi='#d8d4ca', lo='#8a867c'), hi='t', lo='b')
    return c, (6, 6)


# ───────────────────────── the buildings ─────────────────────────

def kiosk():
    """The ticket kiosk: a little white hut under a red hip roof seen from above, a sliding window lit warm with the
    ticket-seller in it (a striped shirt, a paper hat), TICKETS over it, a lamp, a price card, a striped barrier arm out
    to its left across the way in, on its post. 52 by 46; its foot is its bottom row. Returns it, the window (x, y, w, h)
    and where the seller's head is."""
    w, h = 62, 46
    c = Cv(w, h)
    x0 = 30                                                                            # the hut's left edge (the arm is out to the left)
    roof = Mat('#c8282c', hi='#ff5a4a', lo='#7a1414')
    c.part([(0, x0 + 6, w - 7), (1, x0 + 4, w - 5), (2, x0 + 2, w - 3), (3, x0 + 1, w - 2), (4, x0, w - 1), (5, x0, w - 1)], roof, hi='t', lo='b')
    for x in range(x0 + 3, w - 2, 3):
        c.px(x, 3, roof.lo)
    c.rect(x0, 6, w - 1, 6, rgb('#5a0a0a'))
    wall = Mat('#f2ecdc', hi='#ffffff', lo='#b8b0a0')
    c.part(rows(x0 + 1, 7, w - 2, h - 2), wall, hi='l', lo='r')
    for y in range(9, h - 2, 3):
        c.rect(x0 + 2, y, w - 3, y, rgb('#e2dcc8'))                                     # its boards
    tiny(c, x0 + 2, 8, 'TICKETS', '#c8282c')
    # the window, its seller
    wx, wy, ww, wh = x0 + 4, 15, 24, 14
    c.part(rows(wx - 1, wy - 1, wx + ww, wy + wh), Mat('#3a2a20', hi='#6a4a32', lo='#1a120c'), hi='tl', lo='rb')
    for y in range(wy, wy + wh):
        for x in range(wx, wx + ww):
            c.px(x, y, mix(rgb('#ffd890'), rgb('#e8a858'), (y - wy) / wh))
    hx, hy = wx + 11, wy + 6
    c.part(rows(hx - 4, hy + 3, hx + 4, wy + wh - 1), Mat('#e8e0d0', hi='#ffffff', lo='#b0a890'), hi='t', lo='b')   # the shirt
    for x in range(hx - 4, hx + 5, 2):
        c.rect(x, hy + 4, x, wy + wh - 1, rgb('#c8282c'))
    c.part(ellipse(hx, hy, 3, 3), Mat('#f0c8a0', hi='#ffe0c0', lo='#c89870'), hi='tl', lo='rb')
    c.rect(hx - 3, hy - 4, hx + 3, hy - 3, rgb('#f4f1e6')); c.rect(hx - 3, hy - 3, hx + 3, hy - 3, rgb('#c8282c'))   # the paper hat
    c.px(hx - 1, hy, rgb('#2a1a14')); c.px(hx + 1, hy, rgb('#2a1a14'))
    c.rect(wx + ww // 2 + 5, wy, wx + ww // 2 + 5, wy + wh - 1, rgb('#8a6a4a'))       # the slide's frame
    c.part(rows(wx - 2, wy + wh, wx + ww + 1, wy + wh + 1), Mat('#a8adb4', hi='#dfe3e8', lo='#5f646b'), hi='t', lo='b')   # the sill
    c.part(rows(wx + 2, wy + wh + 3, wx + 10, wy + wh + 10), Mat('#f4f1e6', hi='#ffffff', lo='#b8b0a0'), hi='t', lo='b')   # the price card
    tiny(c, wx + 3, wy + wh + 5, '$5', '#2a2a30')
    c.rect(x0 + 1, h - 2, w - 2, h - 1, rgb('#8a8278'))
    # the barrier arm, on its post
    c.part(rows(x0 - 4, 24, x0 - 1, h - 1), Mat('#4a4e56', hi='#8a8e96', lo='#22242a'), hi='l', lo='r')
    for x in range(0, x0 - 3):
        for y in (25, 26, 27):
            col = rgb('#d8282e') if (x // 4) % 2 else rgb('#f4f1e6')
            if y == 27:
                col = shade(col, 0.25)
            c.px(x, y, col)
    c.px(0, 24, rgb('#d8282e'))
    return c, (wx, wy, ww, wh), (hx, hy)


def marquee():
    """The marquee at the gate: two steel posts, the sign on them: a red header shaped like a flag with DRIVE-IN in
    cream letters, bulbs all round it, and under it the white letter board in its frame with three runs of track for the
    changeable letters (the page puts the letters up). 104 by 98; its feet are its bottom row. Returns it, the board's
    letter area (x, y, w, h), and the bulbs (from its top-left)."""
    w, h = 104, 98
    c = Cv(w, h)
    steel = Mat('#5a6068', hi='#9aa0a8', lo='#2a3038')
    for px_ in (12, w - 15):
        c.part(rows(px_, 40, px_ + 3, h - 1), steel, hi='l', lo='r')
        c.rect(px_ - 1, h - 3, px_ + 4, h - 1, rgb('#8a867c'))
    # the header: a red flag shape, cream letters, a gold edge
    red = Mat('#c8282c', hi='#ff5a4a', lo='#7a1414')
    shape = [(y, 4 + max(0, 6 - y) // 2, w - 5 - max(0, 6 - y) // 2) for y in range(0, 24)]
    c.part(shape, red, hi='t', lo='b')
    for y in range(0, 24):
        x0_, x1_ = shape[y][1], shape[y][2]
        c.px(x0_, y, rgb('#f2c230')); c.px(x1_, y, rgb('#a8801a'))
    c.rect(shape[0][1], 0, shape[0][2], 0, rgb('#f2c230'))
    # DRIVE IN in two words a little closer than a space apart, so the dark edge round the letters clears the gold
    dw, iw = mc.sign_width('DRIVE', 2), mc.sign_width('IN', 2)
    lx = w // 2 - (dw + 6 + iw) // 2
    word(c, lx, 5, 'DRIVE', rgb('#fff2c8'), 2, edge=rgb('#5a0a0a'))
    word(c, lx + dw + 6, 5, 'IN', rgb('#fff2c8'), 2, edge=rgb('#5a0a0a'))
    c.rect(6, 23, w - 7, 23, rgb('#a8801a'))
    bulbs = []
    for x in range(8, w - 7, 6):
        bulbs.append((x, 1)); bulbs.append((x, 21))
    for x, y in bulbs:
        c.px(x, y, rgb('#fff6c8')); c.px(x, y + 1, rgb('#c8b478'))
    # the letter board: a white field, three tracks, a dark steel frame
    bx0, by0, bx1, by1 = 2, 25, w - 3, 62
    c.part(rows(bx0, by0, bx1, by1), Mat('#3a3e46', hi='#6a6e78', lo='#1a1c22'), hi='tl', lo='rb')
    for y in range(by0 + 2, by1 - 1):
        for x in range(bx0 + 2, bx1 - 1):
            col = rgb('#f4f1e6')
            if (y - by0 - 2) % 12 in (0, 11):
                col = rgb('#c8c2b0')                                                    # the tracks the letters slide in
            elif hsh(x, y, 710) % 23 == 0:
                col = rgb('#e8e2d0')
            c.px(x, y, col)
    for x in range(bx0 + 2, bx1 - 1):                                                   # a weather streak down from the frame
        if hsh(x, 0, 711) % 7 == 0:
            for y in range(by0 + 2, by0 + 2 + hsh(x, 1, 711) % 8):
                c.px(x, y, rgb('#d8d2c0'))
    c.rect(bx0 + 2, by1 - 2, bx1 - 2, by1 - 2, rgb('#b8b2a0'))
    # struts from the posts to the board
    for px_ in (12, w - 15):
        c.part(rows(px_ - 2, 63, px_ + 5, 65), steel, hi='t', lo='b')
    return c, (bx0 + 3, by0 + 3, bx1 - bx0 - 5, by1 - by0 - 5), bulbs


def concession():
    """The snack bar and, at its left end, the projection booth, seen from the front and above. The snack bar: a flat
    roof of tar and gravel behind its parapet (an air-conditioning box, vent stacks), its neon sign standing on the
    parapet's front (SNACK BAR, the tubes drawn unlit: the page lights them), a striped awning over three windows: the
    popcorn machine heaped and lit in the first, the counter and its server in the second, the drinks fridge in the
    third; a stainless counter with napkins and ketchup along under them; a menu board; the restrooms' doors at the right.
    The booth: a raised box with a little window high up (the projector's lamp behind it), film cans by its door, and
    its port on the far side, where the beam goes out (`port`). 190 by 96: its feet are its bottom row. Returns it and a
    dict of where things are on it, from its top-left."""
    w, h = 190, 96
    c = Cv(w, h)
    info = {}
    B0 = 46                                                                             # where the snack bar starts (the booth is left of it)
    TOP = 22                                                                            # the snack bar's roof line
    FACE = 42                                                                           # where its front wall starts
    # ── the booth ──
    bw0, bw1, btop = 2, 50, 0
    roof = Mat('#5a5e66', hi='#8a8e96', lo='#3a3d44')
    c.part(rows(bw0, btop, bw1, btop + 12), roof, hi='t', lo='b')
    for y in range(btop + 2, btop + 12):
        for x in range(bw0 + 1, bw1):
            if hsh(x, y, 720) % 5 == 0:
                c.px(x, y, shade(roof.base, 0.15))
    c.rect(bw0, btop, bw1, btop, rgb('#aab0b8'))
    c.part(rows(bw0 + 30, btop + 3, bw0 + 35, btop + 9), Mat('#7a7e86', hi='#b8bcc4', lo='#4a4e56'), hi='tl', lo='rb')   # a vent
    info['port'] = (bw0 + 18, btop + 1)
    c.part(rows(bw0 + 14, btop, bw0 + 22, btop + 2), Mat('#2a2a30', hi='#4a4a54', lo='#101014'), hi='t', lo='b')   # the port's hood
    wall = Mat('#e8dcc0', hi='#fff6e0', lo='#a8987a')
    c.part(rows(bw0, btop + 13, bw1, h - 1), wall, hi='l', lo='r')
    for y in range(btop + 15, h - 1, 4):
        for x in range(bw0 + 1, bw1):
            c.px(x, y, mix(wall.base, wall.lo, 0.35) if (x + (y // 4) * 6) % 12 else wall.lo)     # its block courses
    c.rect(bw0, btop + 13, bw1, btop + 14, rgb('#6a5a48'))
    # its window, high up, lit by the projector's lamp
    ww0, wy0 = bw0 + 10, btop + 20
    c.part(rows(ww0 - 1, wy0 - 1, ww0 + 18, wy0 + 9), Mat('#3a3e46', hi='#6a6e78', lo='#1a1c22'), hi='tl', lo='rb')
    for y in range(wy0, wy0 + 9):
        for x in range(ww0, ww0 + 18):
            c.px(x, y, mix(rgb('#ffe0a0'), rgb('#c88848'), (y - wy0) / 9))
    c.part(rows(ww0 + 3, wy0 + 3, ww0 + 9, wy0 + 8), Mat('#4a4e56', hi='#8a8e96', lo='#22242a'), hi='t', lo='b')   # the projector
    c.part(ellipse(ww0 + 5, wy0 + 2, 2.5, 2.5), Mat('#3a3e46', hi='#7a7e86', lo='#1a1c22'), hi='tl', lo='rb')       # its reels
    c.part(ellipse(ww0 + 9, wy0 + 2, 2.5, 2.5), Mat('#3a3e46', hi='#7a7e86', lo='#1a1c22'), hi='tl', lo='rb')
    c.rect(ww0 + 9, wy0 + 4, ww0 + 17, wy0 + 5, rgb('#fffbe8'))                          # its lamp's light, out of the side
    c.rect(ww0 + 9, wy0, ww0 + 9, wy0 + 8, rgb('#2a2e36'))
    info['booth_win'] = (ww0, wy0, 18, 9)
    tiny(c, bw0 + 3, btop + 34, 'PROJECTION', '#6a4a32')
    # its door and the film cans by it
    dx0 = bw0 + 22
    c.part(rows(dx0, h - 30, dx0 + 14, h - 2), Mat('#3a5a7a', hi='#6a8ab0', lo='#22384e'), hi='tl', lo='rb')
    c.rect(dx0 + 2, h - 27, dx0 + 12, h - 27, rgb('#22384e')); c.px(dx0 + 11, h - 15, rgb('#f2c230'))
    for k, (fx, fy) in enumerate(((bw0 + 4, h - 6), (bw0 + 4, h - 10), (bw0 + 5, h - 14), (bw0 + 13, h - 6))):
        c.part(ellipse(fx + 3, fy + 1, 3.5, 2), Mat('#8a9098', hi='#d8dde4', lo='#4a5058'), hi='t', lo='b')
        c.part(rows(fx, fy + 1, fx + 7, fy + 3), Mat('#6a7078', hi='#a8aeb6', lo='#3a4048'), hi='t', lo='b')
        c.px(fx + 3, fy, rgb('#3a3e46'))
    # ── the snack bar ──
    gravel = [rgb(x) for x in ('#6a6660', '#7a766e', '#8a867c', '#5a5650')]
    for y in range(TOP, FACE - 3):
        for x in range(B0, w):
            col = gravel[hsh(x, y, 721) % 4]
            if noise(x, y, 9, 722) > 0.4:
                col = shade(col, 0.1)
            c.px(x, y, col)
    c.part(rows(B0, TOP - 2, w - 1, TOP), Mat('#e8dcc0', hi='#fff6e0', lo='#a8987a'), hi='t', lo='b')   # the parapet, far
    c.part(rows(B0, FACE - 4, w - 1, FACE - 1), Mat('#e8dcc0', hi='#fff6e0', lo='#a8987a'), hi='t', lo='b')   # and near
    c.rect(w - 2, TOP - 2, w - 1, FACE - 1, rgb('#a8987a'))
    c.part(rows(B0 + 96, TOP + 3, B0 + 120, TOP + 12), Mat('#a8adb4', hi='#dfe3e8', lo='#5f646b'), hi='tl', lo='rb')   # the AC box
    for x in range(B0 + 98, B0 + 119, 2):
        c.rect(x, TOP + 5, x, TOP + 10, rgb('#6a6e76'))
    c.part(ellipse(B0 + 128, TOP + 8, 3, 2), Mat('#8a9098', hi='#c8ced6', lo='#4a5058'), hi='tl', lo='rb')        # vent stacks
    c.part(ellipse(B0 + 136, TOP + 6, 2, 1.5), Mat('#8a9098', hi='#c8ced6', lo='#4a5058'), hi='tl', lo='rb')
    # the neon sign on the parapet: a dark box on legs, the letters in tube (unlit)
    sx0, sy0, sw, sh = B0 + 12, 2, 78, 22
    c.part(rows(sx0, sy0, sx0 + sw, sy0 + sh), Mat('#2a2236', hi='#4a3e5a', lo='#141018'), hi='tl', lo='rb')
    for lx in (sx0 + 8, sx0 + sw - 9):
        c.rect(lx, sy0 + sh + 1, lx + 1, FACE - 4, rgb('#3a3e46'))
    tx = sx0 + sw // 2 - mc.sign_width('SNACK BAR', 1) // 2

    def tubes(cv, ox, oy, lit):
        """The sign's tubes: SNACK BAR, an underline with a star at each end, OPEN (lit: as they glow at night)."""
        word(cv, tx - ox, sy0 + 4 - oy, 'SNACK BAR', rgb('#ff7ad0') if lit else rgb('#c890a8'), 1, core=rgb('#ffe4f6') if lit else None)
        for x in range(sx0 + 6, sx0 + sw - 5):
            cv.px(x - ox, sy0 + 14 - oy, rgb('#8affff') if lit else rgb('#80c8c8'))
        st = rgb('#fff6a0') if lit else rgb('#e8e0a0')
        for stx in (sx0 + 4, sx0 + sw - 4):
            for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1), (0, 0)):
                cv.px(stx + dx - ox, sy0 + 14 + dy - oy, st)
        tiny(cv, sx0 + sw // 2 - tiny_w('OPEN') // 2 - ox, sy0 + 17 - oy, 'OPEN', '#b8ff90' if lit else '#a8c890')
    tubes(c, 0, 0, False)
    lit = Cv(sw + 1, sh + 1)
    tubes(lit, sx0, sy0, True)
    info['neon_lit'] = lit
    info['neon'] = (sx0, sy0, sw, sh)
    info['neon_text'] = (tx, sy0 + 4)
    # the front wall: painted block, a turquoise band, the awning
    fw = Mat('#f2e6c8', hi='#fffbe8', lo='#b8a888')
    c.part(rows(B0, FACE, w - 1, h - 1), fw, hi='', lo='r')
    for y in range(FACE + 2, h - 1, 4):
        for x in range(B0, w - 1):
            if (x + (y // 4) * 8) % 16 == 0 or y % 4 == 0:
                c.px(x, y, mix(fw.base, fw.lo, 0.3))
    for y in range(h - 14, h - 9):
        c.rect(B0, y, w - 2, y, rgb('#2a9a9a') if y < h - 10 else rgb('#1a6a6a'))
    c.rect(B0, h - 14, w - 2, h - 14, rgb('#6ad0d0'))
    c.rect(B0, h - 2, w - 2, h - 1, rgb('#8a8278'))
    # the awning, in red and white stripes, its scalloped edge
    aw0, aw1, ay0, ay1 = B0 + 2, B0 + 106, FACE + 1, FACE + 9
    for y in range(ay0, ay1 + 1):
        for x in range(aw0, aw1 + 1):
            col = rgb('#d8282e') if ((x - aw0) // 6) % 2 == 0 else rgb('#f4f1e6')
            col = shade(col, 0.22 * (1 - (y - ay0) / (ay1 - ay0))) if y < ay0 + 3 else col
            c.px(x, y, col)
    for x in range(aw0, aw1 + 1):
        k = (x - aw0) % 6
        if k in (0, 5):
            continue
        col = rgb('#d8282e') if ((x - aw0) // 6) % 2 == 0 else rgb('#f4f1e6')
        c.px(x, ay1 + 1, shade(col, 0.15))
        if k in (2, 3):
            c.px(x, ay1 + 2, shade(col, 0.3))
    # the three windows under it
    wins = []
    for k in range(3):
        wx = aw0 + 4 + k * 34
        wy, ww, wh = ay1 + 4, 28, 20
        c.part(rows(wx - 2, wy - 1, wx + ww + 1, wy + wh), Mat('#c9ced6', hi='#f4f6f9', lo='#7a808a'), hi='tl', lo='rb')
        for y in range(wy, wy + wh):
            for x in range(wx, wx + ww):
                c.px(x, y, mix(rgb('#ffe8b0'), rgb('#d8a060'), (y - wy) / wh))
        wins.append((wx, wy, ww, wh))
    info['windows'] = wins
    # the popcorn machine in the first window
    px0, py0 = wins[0][0] + 3, wins[0][1] + 1
    c.part(rows(px0, py0, px0 + 21, py0 + 2), Mat('#d8282e', hi='#ff6a5a', lo='#8a1a14'), hi='t', lo='b')
    c.part(rows(px0, py0 + 15, px0 + 21, py0 + 18), Mat('#d8282e', hi='#ff6a5a', lo='#8a1a14'), hi='t', lo='b')
    for y in range(py0 + 3, py0 + 15):
        for x in range(px0, px0 + 22):
            col = rgb('#e0f0f4')
            if y > py0 + 8:
                col = rgb('#fff2c0') if hsh(x, y, 723) % 3 else rgb('#ffffff') if hsh(x, y, 724) % 2 else rgb('#f0c860')
            if x in (px0, px0 + 21):
                col = rgb('#d8b040')
            c.px(x, y, col)
    c.part(rows(px0 + 7, py0 + 3, px0 + 14, py0 + 7), Mat('#9aa0a8', hi='#dfe3e8', lo='#5a5e68'), hi='tl', lo='rb')   # the kettle
    info['popcorn'] = (px0, py0 + 3, 22, 14)
    # the server in the middle window, a menu above the counter
    sx_, sy_ = wins[1][0] + 14, wins[1][1] + 8
    c.part(rows(sx_ - 6, sy_ + 4, sx_ + 6, wins[1][1] + 19), Mat('#e8e0d0', hi='#ffffff', lo='#b0a890'), hi='t', lo='b')
    c.rect(sx_ - 6, sy_ + 6, sx_ + 6, sy_ + 6, rgb('#d8282e'))
    c.part(ellipse(sx_, sy_, 3.5, 3.5), Mat('#c89870', hi='#e8b890', lo='#8a6040'), hi='tl', lo='rb')
    c.rect(sx_ - 4, sy_ - 5, sx_ + 4, sy_ - 3, rgb('#f4f1e6')); c.rect(sx_ - 4, sy_ - 3, sx_ + 4, sy_ - 3, rgb('#d8282e'))
    c.px(sx_ - 1, sy_, rgb('#2a1a14')); c.px(sx_ + 1, sy_, rgb('#2a1a14'))
    for k in range(4):                                                                  # hot dogs turning on rollers, behind
        c.rect(wins[1][0] + 2, wins[1][1] + 3 + k * 2, wins[1][0] + 8, wins[1][1] + 3 + k * 2, rgb('#c86a3a'))
    info['server'] = (sx_, sy_)
    # the drinks fridge in the third
    fx0, fy0 = wins[2][0] + 3, wins[2][1] + 1
    c.part(rows(fx0, fy0, fx0 + 21, fy0 + 18), Mat('#3a3e46', hi='#6a6e78', lo='#1a1c22'), hi='tl', lo='rb')
    for k, y in enumerate(range(fy0 + 2, fy0 + 17, 5)):
        c.rect(fx0 + 2, y + 4, fx0 + 19, y + 4, rgb('#9aa0a8'))
        for x in range(fx0 + 3, fx0 + 19, 3):
            col = rgb(('#d8282e', '#3a7ad8', '#f2c230', '#3f8a3c', '#e87a2a')[(x // 3 + k) % 5])
            c.rect(x, y, x + 1, y + 3, col); c.px(x, y, tint(col, 0.4))
    c.rect(fx0 + 1, fy0 + 1, fx0 + 1, fy0 + 17, rgb('#c8e8f8'))
    info['fridge'] = (fx0, fy0, 22, 19)
    # the counter along under them: stainless, napkins, ketchup and mustard, straws
    cy_ = wins[0][1] + 20
    c.part(rows(aw0, cy_, aw1, cy_ + 3), Mat('#c9ced6', hi='#f4f6f9', lo='#7a808a'), hi='t', lo='b')
    c.rect(aw0 + 2, cy_ + 1, aw0 + 30, cy_ + 1, rgb('#ffffff'))
    for kx, col in ((aw0 + 40, '#d8282e'), (aw0 + 44, '#f2c230')):
        c.part(rows(kx, cy_ - 6, kx + 2, cy_ - 1), Mat(col), hi='l', lo='r')
        c.px(kx + 1, cy_ - 7, rgb(col))
    c.part(rows(aw0 + 50, cy_ - 5, aw0 + 56, cy_ - 1), Mat('#a8adb4', hi='#dfe3e8', lo='#5f646b'), hi='tl', lo='rb')   # the napkins
    c.rect(aw0 + 52, cy_ - 6, aw0 + 54, cy_ - 6, rgb('#ffffff'))
    for k in range(5):
        c.px(aw0 + 61 + k, cy_ - 4 - k % 2, rgb(('#d8282e', '#f4f1e6')[k % 2]))      # straws in a cup
    c.part(rows(aw0 + 60, cy_ - 3, aw0 + 66, cy_ - 1), Mat('#f4f1e6'), hi='l', lo='r')
    info['counter'] = (aw0, cy_)
    # the menu board, right of the awning
    mx0, my0 = aw1 + 5, FACE + 3
    c.part(rows(mx0, my0, mx0 + 31, my0 + 31), Mat('#3a2a1e', hi='#6a4a32', lo='#1a120c'), hi='tl', lo='rb')
    for y in range(my0 + 2, my0 + 30):
        for x in range(mx0 + 2, mx0 + 30):
            c.px(x, y, rgb('#1e2a24') if (x + y) % 5 else rgb('#24302a'))
    for k, (item, price) in enumerate((('CHIPS', '2'), ('DOG', '2'), ('SODA', '1'), ('CANDY', '1'))):   # (a row of space between lines)
        tiny(c, mx0 + 3, my0 + 4 + k * 6, item, '#e8e4d8')
        tiny(c, mx0 + 25, my0 + 4 + k * 6, price, '#8ad0ff')
    info['menu'] = (mx0, my0, 32, 32)
    # a stack of crates and a mop bucket at the end, under the menu
    for k, (cx_, cy2) in enumerate(((w - 30, h - 10), (w - 16, h - 10))):
        c.part(rows(cx_, cy2, cx_ + 12, cy2 + 8), Mat('#b88a52', hi='#d8aa72', lo='#7a5430'), hi='t', lo='rb')
        c.rect(cx_ + 1, cy2 + 4, cx_ + 11, cy2 + 4, rgb('#8a6440'))
    info['face'] = FACE
    info['b0'] = B0
    info['awning'] = (aw0, ay0, aw1 - aw0 + 1, ay1 - ay0 + 1)
    return c, info


def popcorn_bits(c, x0, y0, x1, y1, n, seed):
    """Spilt popcorn and its paper boxes about the gravel."""
    for k in range(n):
        x, y = x0 + hsh(k, 1, seed) % (x1 - x0), y0 + hsh(k, 2, seed) % (y1 - y0)
        c.px(x, y, rgb('#fff6d8')); c.px(x + 1, y, rgb('#f2d878'))
