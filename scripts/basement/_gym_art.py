"""The home gym's kit, for scripts/basement/gym.py (a file starting with _ is not a fit-out: the basement script skips it).
Each function draws onto a canvas it is given (mc.Cv, the whole room's size, as mc.put hands one over), in the house
style: lit from the top left, a lit edge and a shaded one on every part, texture in the material.

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here."""
import math

mc = rgb = mix = shade = tint = Mat = Cv = rows = ellipse = hsh = noise = None
STEEL = BLACK = CHROME = RUBBER = PLY = None


def setup(m):
    global mc, rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise, STEEL, BLACK, CHROME, RUBBER, PLY
    mc = m
    rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise = m.rgb, m.mix, m.shade, m.tint, m.Mat, m.Cv, m.rows, m.ellipse, m.hsh, m.noise
    STEEL = Mat('#2c2e34', hi='#5a5e68', lo='#141519')          # powder-coated black steel
    BLACK = Mat('#1e1f24', hi='#3e4048', lo='#0c0c10')
    CHROME = Mat('#b4bcc6', hi='#f2f6fa', lo='#5c6470')
    RUBBER = Mat('#26272c', hi='#44464e', lo='#111216')
    PLY = Mat('#c89a5c', hi='#e8c48a', lo='#8c6436')


def line(c, x0, y0, x1, y1, col, every=1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(0, int(n) + 1, every):
        c.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), col)


# A small lettering, three dots by five, for labels, plates and posters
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
    '.': '0 0 0 0 1', ' ': '0 0 0 0 0', '-': '000 000 111 000 000', ':': '0 1 0 1 0', "'": '1 1 0 0 0', '!': '1 1 1 0 1',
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


def disc(c, cx, cy, r, mat, ry=None, rim=True):
    """A round thing seen face on (a plate, a clock, a speaker), lit from the top left: a lit rim at the top left, a
    shaded one at the bottom right, the face in between."""
    ry = ry or r
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            d = ((x - cx) / r) ** 2 + ((y - cy) / ry) ** 2
            if d > 1:
                continue
            col = mat.base
            if rim and d > 0.62:
                a = (x - cx) * 0.7 + (y - cy)
                col = mat.hi if a < -0.2 * r else mat.lo if a > 0.2 * r else mat.base
            c.px(x, y, col)


def box3(c, x0, top, x1, bot, depth, top_mat, front_mat, anchor=None):
    """A box seen from above and in front: its top (depth rows of it), then its front face down to the floor."""
    c.part(rows(x0, top, x1, top + depth - 1), top_mat, hi='tl', lo='r', anchor=anchor)
    c.part(rows(x0, top + depth, x1, bot), front_mat, hi='l', lo='rb', anchor=anchor)
    c.rect(x0 + 1, top + depth - 1, x1 - 1, top + depth - 1, top_mat.hi)
    c.rect(x0 + 1, top + depth, x1 - 1, top + depth, front_mat.lo)


def post(c, x, y0, y1, mat=None, holes=True, w=4):
    """A square steel upright, w wide, from y0 (its top) to y1 (its foot): its lit face, its shaded side, and the row of
    numbered holes down its front that racks have."""
    mat = mat or STEEL
    c.rect(x, y0, x + w - 1, y1, mat.base)
    c.rect(x, y0, x, y1, mat.hi)
    c.rect(x + w - 1, y0, x + w - 1, y1, mat.lo)
    c.rect(x, y0, x + w - 1, y0, tint(mat.hi, 0.2))
    if holes and w >= 4:
        for y in range(y0 + 4, y1 - 2, 4):
            c.px(x + w // 2, y, rgb('#08080a'))
            c.px(x + w // 2 - 1, y, shade(mat.base, 0.3))


def beam(c, x0, x1, y, mat=None, h=3):
    """A horizontal steel tube, h tall."""
    mat = mat or STEEL
    c.rect(x0, y, x1, y + h - 1, mat.base)
    c.rect(x0, y, x1, y, mat.hi)
    c.rect(x0, y + h - 1, x1, y + h - 1, mat.lo)


# ══════════ plates, dumbbells, kettlebells ══════════

PLATE_COLS = {45: '#2f5fd0', 35: '#e8c22a', 25: '#2e9a4a', 10: '#e8e4dc', 5: '#d8382e'}
PLATE_R = {45: 10, 35: 9, 25: 8, 10: 6, 5: 4}


def plate(c, cx, cy, lb, bumper=True, r=None):
    """A plate seen face on: coloured rubber, a raised lip, the steel hub and its hole, the weight cast in."""
    r = r or PLATE_R[lb]
    col = rgb(PLATE_COLS[lb])
    m = Mat(col, hi=tint(col, 0.35), lo=shade(col, 0.4))
    disc(c, cx, cy, r, m)
    if r >= 6:
        for y in range(int(cy - r), int(cy + r) + 1):           # the raised lip: a ring a little in from the edge
            for x in range(int(cx - r), int(cx + r) + 1):
                d = math.hypot(x - cx, y - cy)
                if r - 2.6 < d < r - 1.6:
                    c.px(x, y, shade(col, 0.18) if (x - cx) + (y - cy) > 0 else tint(col, 0.12))
    hub = 2 if r >= 6 else 1
    disc(c, cx, cy, hub + 0.6, CHROME, rim=False)
    c.px(int(cx), int(cy), rgb('#101014'))
    if r >= 9:
        c.px(int(cx) - 1, int(cy) - 1, CHROME.hi)


def plate_edge(c, x, y0, y1, lb):
    """A plate seen edge on, standing (on a tree, or leant against the wall): a narrow upright strip."""
    col = rgb(PLATE_COLS[lb])
    c.rect(x, y0, x + 2, y1, col)
    c.rect(x, y0, x, y1, tint(col, 0.3))
    c.rect(x + 2, y0, x + 2, y1, shade(col, 0.4))
    c.px(x + 1, y0, tint(col, 0.2)); c.px(x + 1, y1, shade(col, 0.3))


def dumbbell(c, x, y, head_w, head_h, gap, kind='hex', col=None):
    """A dumbbell lying on a rack, seen from in front and above: two heads (hex rubber, round chrome, or coated) with
    the knurled chrome handle between. (x, y) is the top left of the left head."""
    if kind == 'hex':
        m = RUBBER
    elif kind == 'chrome':
        m = CHROME
    else:
        cc = rgb(col)
        m = Mat(cc, hi=tint(cc, 0.3), lo=shade(cc, 0.35))
    hx = x + head_w + gap
    for x0 in (x, hx):
        c.part(rows(x0, y, x0 + head_w - 1, y + head_h - 1), m, hi='tl', lo='rb')
        if kind == 'hex' and head_h >= 5:
            c.rect(x0 + 1, y + head_h // 2, x0 + head_w - 2, y + head_h // 2, shade(m.base, 0.25))    # the hex's facet
            c.px(x0 + 1, y + 1, tint(m.hi, 0.2))
    hy = y + head_h // 2 - (1 if head_h >= 4 else 0)
    c.rect(x + head_w, hy, hx - 1, hy + (1 if head_h >= 4 else 0), CHROME.base)
    c.rect(x + head_w, hy, hx - 1, hy, CHROME.hi)
    for k in range(x + head_w + 1, hx - 1, 2):
        c.px(k, hy + (1 if head_h >= 4 else 0), CHROME.lo)


def kettlebell(c, cx, foot, r, col):
    """A competition kettlebell: one size, its colour saying its weight: the round bell, the flat at its foot, the handle's
    loop over the top, the weight on a flat face."""
    cc = rgb(col)
    m = Mat(cc, hi=tint(cc, 0.35), lo=shade(cc, 0.42))
    cy = foot - r
    disc(c, cx, cy, r, m)
    c.rect(cx - r + 2, foot, cx + r - 2, foot, shade(cc, 0.5))                # its flat foot
    # the handle: a loop of steel over the top
    hr = max(3, r - 2)
    for a in range(0, 181, 6):
        t = math.radians(a)
        px, py = cx - hr * math.cos(t), cy - r + 1 - (hr * 0.9) * math.sin(t)
        c.px(round(px), round(py), shade(cc, 0.25))
        c.px(round(px), round(py) - 1, m.hi if a < 90 else m.base)
    c.px(cx - r + 2, cy - 2, tint(cc, 0.6))                                    # the glint
    if r >= 5:
        c.rect(cx - 2, cy + 1, cx + 2, cy + 3, tint(cc, 0.1))                 # the flat face where its weight is cast
        c.px(cx - 1, cy + 2, shade(cc, 0.3)); c.px(cx + 1, cy + 2, shade(cc, 0.3))


# ══════════ on the walls ══════════

def strip_light(c, cx, y, w=60):
    """A hard white strip light: two bare tubes in a white steel batten, glaring."""
    x0, x1 = cx - w // 2, cx + w // 2
    c.part(rows(x0, y, x1, y + 5), Mat('#d8dce2', hi='#ffffff', lo='#8a909a'), hi='t', lo='b')
    c.rect(x0 + 2, y + 2, x1 - 2, y + 2, rgb('#ffffff'))
    c.rect(x0 + 2, y + 4, x1 - 2, y + 4, rgb('#f4fbff'))
    c.rect(x0 + 2, y + 3, x1 - 2, y + 3, rgb('#cfe6f4'))
    for ex in (x0 + 1, x1 - 1):
        c.rect(ex, y + 1, ex, y + 4, rgb('#9aa0a8'))


def pace_clock(c, cx, cy, r=12):
    """A swimmer's pace clock: a white face in a black rim, sixty ticks with every five longer, red numbers at the
    quarters. (Its hands are the page's: they go round with the real time.)"""
    disc(c, cx, cy, r + 2, Mat('#1a1a1e', hi='#4a4a52', lo='#060608'))
    disc(c, cx, cy, r, Mat('#f4f2ea', hi='#ffffff', lo='#c8c4b8'), rim=False)
    for k in range(60):
        a = k / 60 * 2 * math.pi
        long_ = k % 5 == 0
        for d in ((r - 3, r - 1) if long_ else (r - 1, r - 1)):
            c.px(round(cx + math.sin(a) * d), round(cy - math.cos(a) * d), rgb('#c82020') if k % 15 == 0 else rgb('#2a2a30'))
    c.rect(cx - 3, cy + 4, cx + 3, cy + 4, rgb('#9a2020'))                    # a little red maker's band


def whiteboard(c, x, y, w, h):
    """The board of personal records: an aluminium frame, the white board with its ghosts of old writing, the title in
    red marker and three columns ruled off (the page writes the house records in them), the tray with markers and an
    eraser along its foot."""
    frame = Mat('#aab2bc', hi='#e4eaf0', lo='#5e6670')
    c.part(rows(x, y, x + w - 1, y + h - 1), frame, hi='tl', lo='rb')
    for yy in range(y + 2, y + h - 2):
        for xx in range(x + 2, x + w - 2):
            col = rgb('#f4f6f8')
            n = mc.noise(xx, yy, 9, 71)
            if n > 0.55:
                col = mix(col, rgb('#b8c4d4'), 0.18)                         # the ghost of old writing, half rubbed out
            if (xx - x) + (yy - y) < 14 and (xx + yy) % 3 == 0:
                col = rgb('#ffffff')                                          # the light's sheen in the top left
            c.px(xx, yy, col)
    red, blue, black = rgb('#d02a2a'), rgb('#2a52c0'), rgb('#22242a')
    title = 'PERSONAL RECORDS'
    tiny(c, x + w // 2 - tiny_w(title) // 2, y + 4, title, red)
    c.rect(x + 4, y + 11, x + w - 5, y + 11, red)
    cw = (w - 8) // 3
    for k, head in enumerate(('BENCH', 'BAG', 'MILES')):
        hx = x + 4 + k * cw
        tiny(c, hx + cw // 2 - tiny_w(head) // 2, y + 14, head, blue)
        if k:
            c.rect(hx - 1, y + 14, hx - 1, y + h - 8, rgb('#9aa6b8'))
    # the tray, the markers in it, an eraser
    c.rect(x + 3, y + h - 1, x + w - 4, y + h + 1, frame.base)
    c.rect(x + 3, y + h - 1, x + w - 4, y + h - 1, frame.hi)
    c.rect(x + 3, y + h + 1, x + w - 4, y + h + 1, frame.lo)
    for k, col in enumerate(('#d02a2a', '#2a52c0', '#22242a', '#2a9a4a')):
        mx = x + 8 + k * 7
        c.rect(mx, y + h - 2, mx + 5, y + h - 2, rgb(col)); c.px(mx + 5, y + h - 2, rgb('#f0f0f0'))
    c.rect(x + w - 18, y + h - 4, x + w - 8, y + h - 2, rgb('#3a3a40')); c.rect(x + w - 18, y + h - 2, x + w - 8, y + h - 2, rgb('#e8dcc4'))


def poster(c, x, y, w, h, kind):
    """A motivational poster, taped up: a picture and a line of big type under it (the jokes are the page's, on a click)."""
    c.rect(x, y, x + w - 1, y + h - 1, rgb('#101014'))
    ix0, iy0, ix1, iy1 = x + 2, y + 2, x + w - 3, y + h - 10
    if kind == 'cat':
        for yy in range(iy0, iy1 + 1):                                        # a pale blue studio backdrop
            for xx in range(ix0, ix1 + 1):
                c.px(xx, yy, mix(rgb('#a8c8e8'), rgb('#6888b8'), (yy - iy0) / (iy1 - iy0)))
        c.rect(ix0 + 1, iy0 + 3, ix1 - 1, iy0 + 3, rgb('#d8dce4'))             # the bar
        cx = (ix0 + ix1) // 2
        c.rect(cx - 3, iy0 + 4, cx - 2, iy0 + 7, rgb('#e89a3a')); c.rect(cx + 2, iy0 + 4, cx + 3, iy0 + 7, rgb('#e89a3a'))   # its paws up
        c.part(rows(cx - 4, iy0 + 7, cx + 4, iy0 + 15), Mat('#e89a3a', hi='#f8c070', lo='#a8641e'), hi='tl', lo='rb')
        c.px(cx - 2, iy0 + 9, rgb('#20160e')); c.px(cx + 2, iy0 + 9, rgb('#20160e'))
        c.px(cx - 4, iy0 + 6, rgb('#e89a3a')); c.px(cx + 4, iy0 + 6, rgb('#e89a3a'))      # its ears
        c.rect(cx, iy0 + 16, cx, iy0 + 19, rgb('#c8803a'))                    # its tail, hanging
        tiny(c, x + w // 2 - tiny_w('HANG') // 2, iy1 + 2, 'HANG', rgb('#f4f0e4'))
    else:
        for yy in range(iy0, iy1 + 1):                                        # a sunrise over a mountain
            for xx in range(ix0, ix1 + 1):
                t = (yy - iy0) / (iy1 - iy0)
                col = mix(rgb('#f8c860'), rgb('#e0603a'), t)
                ridge = iy1 - 2 - abs((xx - (ix0 + ix1) / 2)) * 0.9 + (3 if xx > (ix0 + ix1) / 2 + 4 else 0)
                if yy > ridge:
                    col = mix(rgb('#3a2a4a'), rgb('#1a1428'), t)
                c.px(xx, yy, col)
        disc(c, (ix0 + ix1) // 2 + 3, iy0 + 6, 3, Mat('#fff0c0', hi='#ffffff', lo='#f8d080'), rim=False)
        tiny(c, x + w // 2 - tiny_w('PAIN') // 2, iy1 + 2, 'PAIN', rgb('#f4f0e4'))
    for tx, ty in ((x, y), (x + w - 3, y), (x, y + h - 3), (x + w - 3, y + h - 3)):
        c.rect(tx, ty, tx + 2, ty + 2, rgb('#e8e0b8'))                        # the tape at its corners


def mirror(c, x0, y0, x1, y1, lights, things):
    """The wall of mirror: a thin aluminium edge round it, and in the glass the room seen back, dim and cool: the strip
    lights along the ceiling, the far wall with its door, the black floor running away, and the kit standing in front of
    it (things: (kind, x, width, height) to stand in the glass), each with its shape and a lit edge where the strip light
    catches it, with streaks of sheen across it all and a few smudges low down where people lean on it."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            t = (y - y0) / (y1 - y0)
            if t < 0.16:
                col = mix(rgb('#2a3038'), rgb('#3a4450'), t / 0.16)
            elif t < 0.55:
                col = mix(rgb('#4a5664'), rgb('#3c4652'), (t - 0.16) / 0.39)
                if (y - y0) % 8 == 0:
                    col = shade(col, 0.08)
            else:
                u = (t - 0.55) / 0.45
                col = mix(rgb('#1e2228'), rgb('#141820'), u)
                if hsh(x, y, 81) % 23 == 0:
                    col = tint(col, 0.1)
                if (x - (x0 + x1) // 2) % max(6, int(40 * (1 - u) + 10)) == 0:
                    col = tint(col, 0.04)
            c.px(x, y, col)
    for lx in lights:
        if x0 + 6 < lx < x1 - 6:
            c.rect(lx - 18, y0 + 4, lx + 18, y0 + 5, rgb('#e8f4ff'))
            c.rect(lx - 18, y0 + 6, lx + 18, y0 + 6, rgb('#8aa0b4'))
            for y in range(y0 + 7, y0 + 18):
                for x in range(lx - 22, lx + 23):
                    if x0 <= x <= x1:
                        c.px(x, y, mix(c.get(x, y), rgb('#aac8e0'), 0.12 * (1 - (y - y0 - 7) / 11) * (1 - abs(x - lx) / 23)))
    dx = x0 + 22
    c.rect(dx, y0 + 18, dx + 16, int(y0 + (y1 - y0) * 0.55), rgb('#2e3640'))
    c.rect(dx + 1, y0 + 19, dx + 15, int(y0 + (y1 - y0) * 0.55), rgb('#3e4a58'))
    c.rect(dx + 1, y0 + 19, dx + 1, int(y0 + (y1 - y0) * 0.55), rgb('#52606e'))
    c.px(dx + 3, y0 + 34, rgb('#9aa8b8'))
    # a poster on the far wall: a framed picture, dim
    px0 = x1 - 40
    c.rect(px0, y0 + 20, px0 + 12, y0 + 36, rgb('#20242a'))
    c.rect(px0 + 1, y0 + 21, px0 + 11, y0 + 29, rgb('#6a5a4a')); c.rect(px0 + 1, y0 + 25, px0 + 11, y0 + 29, rgb('#3a3448'))
    c.rect(px0 + 2, y0 + 31, px0 + 10, y0 + 32, rgb('#8a8a90'))
    fy = int(y0 + (y1 - y0) * 0.55)
    dark, lit, mid = rgb('#181c22'), rgb('#56667a'), rgb('#2a3038')
    for kind, kx, kw, kh in things:
        base_y = fy + 18
        top = base_y - kh
        if kind in ('posts', 'rack'):
            bot = y1 if kind == 'rack' else base_y
            for px_ in (kx, kx + kw - 3):
                c.rect(px_, top, px_ + 2, bot, dark); c.rect(px_, top, px_, bot, lit)
                for hy in range(top + 3, bot - 1, 4):
                    c.px(px_ + 1, hy, rgb('#0c0e12'))
            c.rect(kx, top, kx + kw - 1, top + 1, dark); c.rect(kx, top, kx + kw - 1, top, lit)
            if kind == 'rack':                                                   # plates on its storage horn, and a band
                for k in range(3):
                    cx, cy, r = kx - 3 - k * 3, top + 30, 7 - k
                    for yy in range(cy - r, cy + r + 1):
                        for xx in range(cx - 2, cx + 1):
                            c.px(xx, yy, rgb('#22304a') if xx > cx - 2 else rgb('#3a4e6e'))
                for yy in range(top + 2, top + 18):
                    c.px(kx + kw // 2, yy, rgb('#5a2a2a'))
        elif kind == 'bag':
            cx = kx + kw // 2
            for yy in range(top - 12, top):
                c.px(cx, yy, rgb('#4a5664') if yy % 3 else rgb('#2a3038'))
            for yy in range(top, base_y - 4):
                for xx in range(kx, kx + kw):
                    t = (xx - kx) / (kw - 1)
                    if (yy - top < 2 or base_y - 5 - yy < 2) and (xx == kx or xx == kx + kw - 1):
                        continue                                                 # its rounded ends
                    col = mix(rgb('#5a3038'), rgb('#1e1014'), t) if t > 0.3 else rgb('#6a3a42') if t > 0.12 else rgb('#4a2830')
                    if (yy - top) in (12, 13):
                        col = mix(rgb('#6a6e74'), rgb('#2a2c30'), t)               # its band
                    c.px(xx, yy, col)
        elif kind == 'box':
            c.rect(kx, top, kx + kw - 1, top + 3, rgb('#5a4a3a'))
            c.rect(kx, top + 4, kx + kw - 1, base_y, rgb('#3a2e24'))
            c.rect(kx, top, kx + kw - 1, top, rgb('#7a6650')); c.rect(kx, top + 4, kx + kw - 1, top + 4, rgb('#22180f'))
            c.rect(kx + kw // 2 - 3, top + 7, kx + kw // 2 + 3, top + 8, rgb('#1a1410'))
        elif kind == 'bench':
            c.rect(kx, top, kx + kw - 1, top + 3, mid); c.rect(kx, top, kx + kw - 1, top, lit)
            for lx in (kx + 2, kx + kw - 4):
                c.rect(lx, top + 4, lx + 1, base_y, dark)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            s = (x - x0) + (y - y0) * 0.6
            k = 0
            for band, wd in ((40, 10), (58, 3), (150, 14), (172, 4)):
                if band <= s % 230 < band + wd:
                    k = 0.13 if wd > 5 else 0.08
            if k:
                c.px(x, y, mix(c.get(x, y), rgb('#e8f4ff'), k))
    for sx, sy in ((x0 + 60, y1 - 10), (x0 + 64, y1 - 12), (x1 - 70, y1 - 9), (x0 + 130, y1 - 14)):
        for k in range(5):
            c.px(sx + k % 3, sy + k // 3, mix(c.get(sx + k % 3, sy + k // 3), rgb('#7a8a9a'), 0.3))
    edge = Mat('#9aa4ae', hi='#e0e8ee', lo='#4e5660')
    c.rect(x0 - 2, y0 - 2, x1 + 2, y0 - 1, edge.hi); c.rect(x0 - 2, y1 + 1, x1 + 2, y1 + 2, edge.lo)
    c.rect(x0 - 2, y0 - 2, x0 - 1, y1 + 2, edge.hi); c.rect(x1 + 1, y0 - 2, x1 + 2, y1 + 2, edge.lo)
    for cx in range(x0 + 20, x1 - 10, 60):
        for cy in (y0 - 2, y1 + 1):
            c.rect(cx, cy, cx + 3, cy + 1, rgb('#d8dee4'))


def fan_cage(c, cx, cy, r):
    """The big wall fan, everything but its blades (the page turns those): the bracket off the wall, the motor behind,
    the black wire cage of rings and spokes over it, the badge on its hub."""
    # the bracket and the motor behind the cage
    c.part(rows(cx - 4, cy + r - 2, cx + 4, cy + r + 10), STEEL, hi='tl', lo='rb')
    c.part(rows(cx - 12, cy + r + 8, cx + 12, cy + r + 11), STEEL, hi='t', lo='b')
    disc(c, cx, cy, r * 0.55, Mat('#24262c', hi='#4a4e58', lo='#101114'))
    # the cage: its outer ring, inner rings, spokes
    wire = rgb('#3a3c44')
    lit = rgb('#8a8e98')
    for y in range(int(cy - r) - 2, int(cy + r) + 3):
        for x in range(int(cx - r) - 2, int(cx + r) + 3):
            d = math.hypot(x - cx, y - cy)
            if r - 1.2 <= d <= r + 1.2:
                c.px(x, y, lit if (x - cx) + (y - cy) < -r * 0.3 else wire if (x - cx) + (y - cy) < r * 0.5 else rgb('#1a1a20'))
            elif any(abs(d - rr) < 0.5 for rr in (r * 0.75, r * 0.5)):
                c.px(x, y, wire)
    for k in range(16):
        a = k / 16 * 2 * math.pi
        for d in range(int(r * 0.3), int(r)):
            c.px(round(cx + math.cos(a) * d), round(cy + math.sin(a) * d), wire)
    disc(c, cx, cy, 4, Mat('#c8ccd4', hi='#f4f6fa', lo='#6a707a'))
    c.px(cx, cy, rgb('#d82a2a'))


def fan_blades(r):
    """The fan's three blades, for the page to turn (a sheet of their own, (2r+1) square, the hub at its middle)."""
    n = 2 * r + 1
    c = Cv(n, n)
    for y in range(n):
        for x in range(n):
            dx, dy = x - r, y - r
            d = math.hypot(dx, dy)
            if d < 4.5 or d > r - 1.5:
                continue
            a = math.atan2(dy, dx)
            for k in range(3):
                b = (a - k * 2 * math.pi / 3 + math.pi) % (2 * math.pi) - math.pi
                width = 0.5 - 0.18 * (d / r)
                if -width < b < width * 0.8:
                    t = (b + width) / (width * 1.8)
                    col = mix(rgb('#b8c0cc'), rgb('#5a6270'), t)
                    if d > r - 3:
                        col = shade(col, 0.2)
                    c.px(x, y, col)
    return c


def boombox(c, x, y):
    """A boombox on its shelf: silver, two speaker cones in black grilles, the cassette deck between with its window and
    keys, a tuning dial, the handle over the top, the aerial up at an angle."""
    w, h = 42, 16
    silver = Mat('#b8bec6', hi='#eef2f6', lo='#6a727c')
    c.part(rows(x, y, x + w - 1, y + h - 1), silver, hi='tl', lo='rb')
    for sx in (x + 8, x + w - 9):                                              # the speakers
        disc(c, sx, y + 9, 6, Mat('#1a1a1e', hi='#4a4a52', lo='#060608'))
        disc(c, sx, y + 9, 3.5, Mat('#2c2c32', hi='#5a5a64', lo='#121216'))
        c.px(sx - 1, y + 8, rgb('#8a8a94'))
    c.rect(x + 16, y + 3, x + w - 17, y + 12, rgb('#3a3e46'))                 # the deck
    c.rect(x + 17, y + 4, x + w - 18, y + 7, rgb('#1a1c22'))
    c.rect(x + 18, y + 5, x + w - 19, y + 5, rgb('#6a7280'))                  # the cassette's window
    for k in range(4):
        c.rect(x + 17 + k * 2, y + 9, x + 17 + k * 2, y + 11, rgb('#d0d4da'))
    c.px(x + w - 18, y + 10, rgb('#ff3a2a'))                                  # the record light
    c.rect(x + 10, y - 3, x + w - 11, y - 3, silver.lo)                       # the handle
    c.rect(x + 10, y - 3, x + 10, y - 1, silver.lo); c.rect(x + w - 11, y - 3, x + w - 11, y - 1, silver.lo)
    c.rect(x + 11, y - 4, x + w - 12, y - 4, silver.hi)
    line(c, x + w - 4, y, x + w + 6, y - 12, rgb('#c8ccd4'))                  # the aerial
    c.px(x + w + 6, y - 13, rgb('#eef2f6'))


def towel_rail(c, x, y, w):
    """A chrome rail on the wall with towels over it: a white one, a navy one, one in stripes."""
    c.rect(x, y, x + w - 1, y + 1, CHROME.base); c.rect(x, y, x + w - 1, y, CHROME.hi)
    for bx in (x, x + w - 3):
        c.rect(bx, y - 2, bx + 2, y + 3, CHROME.lo); c.px(bx, y - 2, CHROME.hi)
    towels = (('#f2f0ea', '#c8c4b8', None), ('#2a3a6a', '#16203e', None), ('#e8e0d0', '#b8a890', '#d0402a'))
    tw = (w - 6) // 3
    for k, (a, b, stripe) in enumerate(towels):
        tx = x + 2 + k * (tw + 1)
        drop = 18 + (k * 5) % 7
        for yy in range(y + 1, y + drop):
            for xx in range(tx, tx + tw - 1):
                col = rgb(a)
                if xx == tx or yy == y + drop - 1:
                    col = rgb(b) if xx != tx else tint(rgb(a), 0.1)
                elif xx == tx + tw - 2:
                    col = rgb(b)
                elif (xx + yy) % 2 == 0:
                    col = shade(col, 0.05)                                     # the terry's nap
                if stripe and (yy - y) % 6 in (3, 4):
                    col = rgb(stripe)
                c.px(xx, yy, col)
        c.rect(tx, y - 1, tx + tw - 2, y, tint(rgb(a), 0.15))                  # the fold over the rail


def water_cooler(c, x, foot):
    """The water cooler: a white cabinet, the blue jug upside down on top (its water lit through), the red and blue taps
    over a drip tray, a stack of paper cones beside."""
    w = 20
    body = Mat('#e8eaee', hi='#ffffff', lo='#9aa0aa')
    top = foot - 34
    box3(c, x, top, x + w - 1, foot, 4, body, body)
    c.rect(x + 2, top + 10, x + w - 3, top + 18, rgb('#c8ccd4'))                # the recess for the taps
    c.rect(x + 3, top + 11, x + w - 4, top + 17, rgb('#8a909a'))
    c.rect(x + 5, top + 12, x + 7, top + 14, rgb('#3a6ad8')); c.rect(x + w - 8, top + 12, x + w - 6, top + 14, rgb('#d83a3a'))
    c.rect(x + 4, top + 17, x + w - 5, top + 18, rgb('#5a606a'))                # the drip tray
    for k in range(x + 5, x + w - 5, 2):
        c.px(k, top + 17, rgb('#9aa0aa'))
    c.rect(x + 3, top + 24, x + w - 4, top + 24, body.lo)                       # a seam in the cabinet
    # the jug
    jx0, jx1 = x + 3, x + w - 4
    for yy in range(top - 22, top + 1):
        for xx in range(jx0, jx1 + 1):
            t = (xx - jx0) / (jx1 - jx0)
            neck = yy > top - 4
            if neck and not (jx0 + 4 <= xx <= jx1 - 4):
                continue
            if yy < top - 20 and not (jx0 + 1 <= xx <= jx1 - 1):
                continue
            col = mix(rgb('#7ac4f0'), rgb('#2a78c0'), t)
            if 0.18 < t < 0.3:
                col = tint(col, 0.5)
            if (yy - top + 22) in (6, 13):
                col = shade(col, 0.2)                                           # its moulded rings
            if yy < top - 18:
                col = mix(col, rgb('#d8f0ff'), 0.4)                             # the air at the top (it is nearly full)
            c.px(xx, yy, col)
    # the paper cones in their holder on the side
    c.rect(x + w, top + 6, x + w + 3, top + 20, rgb('#c8ccd4'))
    c.rect(x + w + 1, top + 4, x + w + 2, top + 6, rgb('#f8f8f4'))


def scale(c, x, y):
    """A bathroom scale on the floor: a glass top on a white base, two foot pads, the little display."""
    box3(c, x, y, x + 15, y + 9, 7, Mat('#d8e4ec', hi='#ffffff', lo='#9aaab8'), Mat('#b8c0c8', hi='#d8dee4', lo='#6a7280'))
    c.rect(x + 2, y + 2, x + 6, y + 5, rgb('#c0ccd8')); c.rect(x + 9, y + 2, x + 13, y + 5, rgb('#c0ccd8'))
    c.rect(x + 6, y + 1, x + 9, y + 1, rgb('#1a2a1a')); c.rect(x + 7, y + 1, x + 8, y + 1, rgb('#6aff8a'))


def chalk_bowl(c, cx, foot):
    """The chalk bowl on its pedestal: a steel stand, a wide bowl, a block of chalk in a drift of white powder, dust down
    the stand and round its foot."""
    post(c, cx - 1, foot - 18, foot, holes=False, w=3)
    c.part(rows(cx - 6, foot - 2, cx + 6, foot), STEEL, hi='t', lo='b')
    c.part(ellipse(cx, foot - 21, 9, 4), Mat('#9aa2aa', hi='#d8dee4', lo='#5a626a'), hi='tl', lo='rb')
    c.part(ellipse(cx, foot - 22, 7, 2.4), Mat('#f4f4f0', hi='#ffffff', lo='#c8c8c0'), hi='tl', lo='rb')
    c.rect(cx - 2, foot - 25, cx + 2, foot - 23, rgb('#ffffff')); c.rect(cx + 2, foot - 24, cx + 2, foot - 23, rgb('#c8c8c0'))
    for k in range(6):
        c.px(cx - 5 + (k * 7) % 11, foot - 16 + (k * 5) % 14, rgb('#d8d8d4'))


def plate_tree(c, cx, foot, load):
    """A plate tree: an upright on a weighted foot, three pegs a side, plates on them (seen side on, their edges, the
    front one's face where it shows)."""
    post(c, cx - 2, foot - 46, foot - 2, holes=False)
    c.part(rows(cx - 12, foot - 3, cx + 12, foot), STEEL, hi='t', lo='b')
    for k, (dy, lb_l, lb_r) in enumerate(load):
        py = foot - 12 - dy
        c.rect(cx - 9, py, cx - 3, py, CHROME.base); c.rect(cx + 2, py, cx + 8, py, CHROME.base)
        if lb_l:
            r = PLATE_R[lb_l]
            for j in range(2):
                plate_edge(c, cx - 9 + j * 3, py - r, py + r, lb_l)
        if lb_r:
            r = PLATE_R[lb_r]
            plate(c, cx + 7, py, lb_r)


# ══════════ the big pieces ══════════

def dumbbell_rack(c, x0, x1, foot):
    """A two-tier dumbbell rack, small to silly: pink and teal neoprene ones, then black hex from 10 to 100, and at the
    end on the floor the silly one (a cartoon of a dumbbell in chrome with 500 on it)."""
    top_t, top_b = foot - 30, foot - 16                                       # the back (upper) shelf and the front (lower)
    # the frame: end uprights, two sloped shelves of steel, a lip on each
    for ux in (x0, x1 - 4):
        post(c, ux, foot - 34, foot, holes=False)
    for sy in (top_t, top_b):
        c.part(rows(x0 + 2, sy, x1 - 3, sy + 3), Mat('#3a3c44', hi='#6a6e78', lo='#1a1b20'), hi='t', lo='b')
        c.rect(x0 + 2, sy + 4, x1 - 3, sy + 5, shade(STEEL.base, 0.2))
    c.rect(x0 + 3, foot - 2, x1 - 4, foot - 1, STEEL.lo)
    # neoprene ones on the top shelf, hex on both
    x = x0 + 5
    for col in ('#e86ab0', '#e86ab0', '#3ac8c0', '#3ac8c0', '#f0c030', '#f0c030'):
        dumbbell(c, x, top_t - 3, 2, 3, 4, 'coat', col)
        x += 9
    sizes = [(3, 4, 5), (3, 5, 6), (4, 5, 6), (4, 6, 6), (5, 6, 7)]
    for hw, hh, g in sizes:
        dumbbell(c, x, top_t - hh, hw, hh, g, 'hex')
        x += hw * 2 + g + 2
    x = x0 + 5
    for hw, hh, g in [(5, 7, 7), (5, 7, 7), (6, 8, 7), (6, 8, 7), (7, 9, 8), (7, 9, 8)]:
        if x + hw * 2 + g > x1 - 5:
            break
        dumbbell(c, x, top_b - hh + 1, hw, hh, g, 'hex')
        x += hw * 2 + g + 2


def silly_dumbbell(c, x, foot):
    """The silly one: a huge chrome dumbbell on the floor at the end of the rack, two great round heads, 500 on each."""
    for hx in (x, x + 20):
        disc(c, hx + 6, foot - 9, 8, CHROME)
        disc(c, hx + 6, foot - 9, 5, Mat('#9aa4b0', hi='#e8eef4', lo='#5a6470'), rim=False)
        tiny(c, hx + 1, foot - 11, '500', rgb('#2a3038'))
    c.rect(x + 13, foot - 11, x + 25, foot - 7, CHROME.base)
    c.rect(x + 13, foot - 11, x + 25, foot - 11, CHROME.hi); c.rect(x + 13, foot - 7, x + 25, foot - 7, CHROME.lo)
    for k in range(x + 14, x + 25, 2):
        c.px(k, foot - 9, CHROME.lo)


def pullup_station(c, x0, x1, foot, top):
    """A free-standing pull-up station: two black uprights on splayed feet, a knurled bar across the top with chalk on
    it, and a pair of dip handles halfway up."""
    for px_ in (x0, x1 - 4):
        post(c, px_, top, foot - 2)
        c.part(rows(px_ - 5, foot - 3, px_ + 8, foot), STEEL, hi='t', lo='b')
        c.rect(px_ - 5, foot, px_ + 8, foot, rgb('#0a0a0c'))
    c.rect(x0 + 2, top + 2, x1 - 3, top + 4, CHROME.base)
    c.rect(x0 + 2, top + 2, x1 - 3, top + 2, CHROME.hi); c.rect(x0 + 2, top + 4, x1 - 3, top + 4, CHROME.lo)
    for k in range(x0 + 6, x1 - 6, 2):
        c.px(k, top + 3, CHROME.lo)
    for k in range(x0 + 10, x0 + 16):
        c.px(k, top + 3, rgb('#f4f4f0'))                                       # chalk where the hands go
    for k in range(x1 - 18, x1 - 12):
        c.px(k, top + 3, rgb('#f4f4f0'))
    for px_, d in ((x0 + 4, 1), (x1 - 8, -1)):                                   # the dip handles
        c.rect(px_, top + 26, px_ + 4 * d if d > 0 else px_, top + 27, STEEL.base)
        c.rect(min(px_, px_ + 4 * d), top + 26, max(px_, px_ + 4 * d), top + 26, STEEL.hi)


def plyo_box(c, x, foot, w, h, depth, label):
    """A plywood plyo box: its top, its front with the dark ply edges and a hand hole, the height stencilled on."""
    top = foot - h - depth
    box3(c, x, top, x + w - 1, foot, depth, Mat(PLY.base, hi=PLY.hi, lo=PLY.lo, pat=mc.grain(83, depth=0.08)),
         Mat(shade(PLY.base, 0.1), hi=PLY.base, lo=PLY.lo, pat=mc.grain(84, depth=0.1)), anchor=(0, 0))
    c.rect(x, top + depth, x + w - 1, top + depth, rgb('#4a3018'))
    for ex in (x, x + w - 1):
        c.rect(ex, top, ex, foot, rgb('#6a4a28'))                              # the ply's layered edge
    hx = x + w // 2
    c.rect(hx - 3, top + depth + 3, hx + 3, top + depth + 4, rgb('#2a1a0c'))   # the hand hole
    tiny(c, hx - tiny_w(label) // 2, foot - 8, label, rgb('#2a1a0c'))


def wall_bench(c, x0, x1, seat_y):
    """A long padded bench along the wall: black vinyl on a steel frame, stitched along its edge, a split here and there
    mended with tape."""
    vinyl = Mat('#2a2a30', hi='#5a5a66', lo='#121216')
    c.part(rows(x0, seat_y, x1, seat_y + 5), vinyl, hi='tl', lo='r')
    c.rect(x0 + 1, seat_y + 1, x1 - 1, seat_y + 1, tint(vinyl.hi, 0.15))
    for k in range(x0 + 2, x1 - 1, 3):
        c.px(k, seat_y + 4, shade(vinyl.base, 0.3))                              # the stitching
    c.part(rows(x0, seat_y + 6, x1, seat_y + 9), Mat('#1c1c22', hi='#3a3a44', lo='#0a0a0e'), hi='t', lo='b')
    c.rect(x0 + 40, seat_y + 2, x0 + 46, seat_y + 3, rgb('#b8b8b0'))             # duct tape over a split
    for lx in (x0 + 3, x1 - 6, (x0 + x1) // 2 - 1):
        c.rect(lx, seat_y + 10, lx + 3, seat_y + 15, STEEL.base); c.rect(lx, seat_y + 10, lx, seat_y + 15, STEEL.hi)
    c.rect(x0 + 3, seat_y + 13, x1 - 3, seat_y + 13, STEEL.lo)


def flat_bench(c, x0, x1, top):
    """The flat bench in the rack: a black pad piped in red on a steel spine, an upright at each end on flat feet."""
    pad = Mat('#26262c', hi='#55555f', lo='#101014', pat=mc.weave(91, 0.04))
    c.part(rows(x0, top, x1, top + 6), pad, hi='tl', lo='rb', anchor=(0, 0))
    c.rect(x0 + 1, top + 1, x1 - 2, top + 1, tint(pad.hi, 0.12))
    c.rect(x0, top + 7, x1, top + 7, rgb('#c02a2a'))                             # the piping
    c.part(rows(x0 + 1, top + 8, x1 - 1, top + 10), Mat('#1a1a20', hi='#3a3a42', lo='#08080a'), hi='t', lo='b')
    c.rect(x0 + 6, top + 11, x1 - 6, top + 12, STEEL.base); c.rect(x0 + 6, top + 11, x1 - 6, top + 11, STEEL.hi)
    for lx in (x0 + 4, x1 - 8):
        post(c, lx, top + 11, top + 17, holes=False)
        c.part(rows(lx - 4, top + 17, lx + 7, top + 19), STEEL, hi='t', lo='b')


def rack_post(c, x, foot, top):
    """One upright of the power rack, its holes numbered at the side every so often."""
    post(c, x, top, foot - 2, w=5)
    c.part(rows(x - 2, foot - 2, x + 6, foot), STEEL, hi='t', lo='b')
    for k, y in enumerate(range(top + 8, foot - 8, 16)):
        c.px(x - 1, y, rgb('#e8e4d8'))                                         # the hole numbers' little white marks


def j_hook(c, x, y):
    """A J-hook: the steel bracket on the upright, the cup lined in yellow plastic that the bar rests in."""
    c.rect(x - 6, y, x, y + 2, STEEL.base); c.rect(x - 6, y, x, y, STEEL.hi)
    c.rect(x - 7, y - 3, x - 6, y + 2, STEEL.base); c.px(x - 7, y - 3, STEEL.hi)
    c.rect(x - 5, y - 1, x - 1, y - 1, rgb('#f0c020'))


def heavy_bag(sw=16, sh=34):
    """The heavy bag, for the page to swing: red leather, a cylinder lit down its left, stitched seams round it, the
    straps up to the ring at its top and the chain to the hook (a sheet of its own: the chain's top is at its top middle)."""
    chain = 12
    c = Cv(sw + 4, sh + chain + 2)
    cx = (sw + 4) // 2
    for y in range(0, chain - 4):                                                # the chain: links alternating
        if y % 4 < 3:
            col = rgb('#c8ccd4') if y % 4 == 0 else rgb('#7a808a')
            c.px(cx - (1 if (y // 4) % 2 else 0), y, col); c.px(cx + (0 if (y // 4) % 2 else 1), y, shade(col, 0.2))
    for k in range(4):                                                            # the four straps to the ring
        line(c, cx, chain - 4, 2 + k * (sw // 3), chain + 3, rgb('#3a2a22'))
    c.rect(cx - 1, chain - 5, cx + 1, chain - 3, rgb('#c8ccd4'))
    leather = Mat('#b8242a', hi='#e05a50', lo='#5a1014')
    x0, x1 = 2, sw + 1
    y0, y1 = chain + 2, chain + sh
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            t = (x - x0) / (x1 - x0)
            if (y == y0 or y == y1) and (x == x0 or x == x1):
                continue
            col = leather.base
            if t < 0.12:
                col = mix(leather.base, leather.hi, 0.4)
            elif 0.18 < t < 0.34:
                col = leather.hi
            elif t > 0.7:
                col = mix(leather.base, leather.lo, (t - 0.7) / 0.3)
            if y in (y0, y0 + 1):
                col = shade(col, 0.25) if y == y0 + 1 else tint(col, 0.2)          # the top cap
            if (y - y0) in (6, sh - 6) and x % 2 == 0:
                col = shade(col, 0.35)                                            # the stitched seams
            if y >= y1 - 1:
                col = shade(col, 0.3)
            if hsh(x, y, 92) % 17 == 0 and 0.1 < t < 0.8:
                col = shade(col, 0.08)                                            # scuffs where it has been hit
            c.px(x, y, col)
    # a band round the middle, white, with its name
    by = y0 + sh // 2 - 3
    for y in range(by, by + 7):
        for x in range(x0 + 1, x1):
            t = (x - x0) / (x1 - x0)
            col = mix(rgb('#f4f0e8'), rgb('#8a8478'), max(0, t - 0.55) / 0.45) if t > 0.55 else rgb('#f4f0e8')
            if 0.18 < t < 0.34:
                col = rgb('#ffffff')
            c.px(x, y, col)
    tiny(c, x0 + 2, by + 1, 'BOX', rgb('#1a1a20'))
    return c


def speed_bag(c_w=14, c_h=12):
    """The speed bag: a little teardrop of tan leather hanging from its swivel (a sheet of its own; the page shakes it
    when it is hit)."""
    c = Cv(c_w, c_h)
    cx = c_w // 2
    c.rect(cx - 1, 0, cx + 1, 1, rgb('#c8ccd4'))
    for y in range(2, c_h):
        r = [2, 3, 4, 5, 5, 5, 5, 4, 3, 2][min(9, y - 2)]
        for x in range(cx - r, cx + r + 1):
            t = (x - cx + r) / (2 * r)
            col = mix(rgb('#e8b070'), rgb('#8a5428'), t) if t > 0.4 else rgb('#f4c890') if t > 0.15 else rgb('#d8a060')
            c.px(x, y, col)
    return c


def bag_stand(c, x0, x1, foot, back, top):
    """The heavy bag's stand: an A-frame of black tube at each end (front leg to the floor at `foot`, back leg to
    `back`), a beam across the top with the hook in it, sandbags over the feet, and the speed bag's round board out on
    the right."""
    for ax in (x0, x1 - 4):
        line(c, ax + 2, top, ax + 2, foot - 1, STEEL.base)
        line(c, ax + 1, top, ax + 1, foot - 1, STEEL.hi)
        line(c, ax + 3, top, ax + 3, foot - 1, STEEL.lo)
        line(c, ax + 2, top + 2, ax + 9, back, STEEL.lo)                          # the back leg, going away from us
        line(c, ax + 3, top + 2, ax + 10, back, STEEL.base)
        c.part(rows(ax - 3, foot - 2, ax + 7, foot), STEEL, hi='t', lo='b')
        # a sandbag over the foot, to keep it down
        c.part(rows(ax - 4, foot - 6, ax + 8, foot - 1), Mat('#4a5a3a', hi='#6a7a52', lo='#2a3420'), hi='tl', lo='rb')
        c.rect(ax - 2, foot - 4, ax + 6, foot - 4, rgb('#2a3420'))
    beam(c, x0, x1 - 1, top - 3, h=4)
    c.part(rows(x0 - 2, top - 5, x0 + 5, top + 1), STEEL, hi='tl', lo='rb')
    c.part(rows(x1 - 6, top - 5, x1 + 1, top + 1), STEEL, hi='tl', lo='rb')


def speed_board(c, x, y):
    """The speed bag's board: a round of wood on a steel arm off the stand, seen from a little below its edge."""
    beam(c, x - 10, x, y + 2, h=3)
    c.part(ellipse(x + 10, y + 1, 12, 3), Mat('#8a5a30', hi='#b8844c', lo='#4a2c14'), hi='t', lo='b')
    c.rect(x - 1, y + 4, x + 21, y + 5, rgb('#3a2414'))
    c.rect(x + 9, y + 4, x + 11, y + 6, CHROME.base)


def treadmill(c, x0, x1, deck_top, deck_bot):
    """The treadmill, its runner facing left, seen from above and in front: the deck's top (a grey step either side of
    the black belt, the belt's grip; the page runs its slats along it), its front face with a red stripe, the rear
    roller's end cap; the motor hood at the front (left), the console up on its two arms with the screen (the page lights
    it) and the safety key on its cord, and the far handrail (the near one is drawn in front of the runner: near_rail)."""
    gray = Mat('#4a4e58', hi='#7a808c', lo='#24262c')
    hood = Mat('#2c3038', hi='#5c626e', lo='#121418')
    top_b = deck_bot - 6                                                          # where the top ends and the front face starts
    c.part(rows(x0 + 14, deck_top, x1, deck_top + 2), gray, hi='tl', lo='r')       # the far step
    for y in range(deck_top + 3, top_b - 2):                                      # the belt
        for x in range(x0 + 16, x1 - 1):
            col = rgb('#1a1b20') if hsh(x, y, 93) % 4 else rgb('#24262c')
            if y == deck_top + 3:
                col = rgb('#0c0c10')
            c.px(x, y, col)
    c.part(rows(x0 + 14, top_b - 2, x1, top_b), gray, hi='t', lo='rb')              # the near step
    c.rect(x0 + 16, top_b - 2, x1 - 2, top_b - 2, tint(gray.hi, 0.1))
    c.part(rows(x0 + 14, top_b + 1, x1, deck_bot), Mat('#2a2c32', hi='#4a4e58', lo='#101114'), hi='l', lo='rb')
    c.rect(x0 + 16, top_b + 3, x1 - 3, top_b + 3, rgb('#d0402a'))                   # a red stripe down its side
    c.rect(x1 - 1, deck_top + 3, x1 - 1, top_b - 3, rgb('#9aa2ae'))                 # the rear roller's end cap
    c.rect(x1, deck_top + 1, x1, deck_bot, rgb('#08080a'))
    for fx in (x0 + 18, x1 - 5):                                                  # its feet
        c.rect(fx, deck_bot + 1, fx + 3, deck_bot + 2, rgb('#101114'))
    # the motor hood at the front, a box with its top lit
    c.part(rows(x0, deck_top - 3, x0 + 16, deck_top + 3), Mat('#3a3e48', hi='#6a707c', lo='#1e2026'), hi='tl', lo='r')
    c.part(rows(x0, deck_top + 4, x0 + 16, deck_bot), hood, hi='l', lo='rb')
    for k in range(x0 + 3, x0 + 15, 3):
        c.rect(k, deck_top + 7, k, deck_bot - 3, rgb('#0c0e12'))                    # its vents
    # the console on its two arms
    for ax in (x0 + 3, x0 + 12):
        c.rect(ax, deck_top - 30, ax + 2, deck_top - 2, gray.base)
        c.rect(ax, deck_top - 30, ax, deck_top - 2, gray.hi)
        c.rect(ax + 2, deck_top - 30, ax + 2, deck_top - 2, gray.lo)
    c.part(rows(x0 - 6, deck_top - 44, x0 + 22, deck_top - 41), Mat('#3a3e48', hi='#6a707c', lo='#1e2026'), hi='tl', lo='r')
    c.part(rows(x0 - 6, deck_top - 40, x0 + 22, deck_top - 29), hood, hi='l', lo='rb')
    c.rect(x0 - 4, deck_top - 39, x0 + 18, deck_top - 32, rgb('#0a1018'))           # the screen (the page lights it)
    for k, col in enumerate(('#e83a3a', '#3ac83a', '#f0c030', '#3a8ad8')):
        c.rect(x0 - 3 + k * 5, deck_top - 31, x0 - 1 + k * 5, deck_top - 30, rgb(col))
    c.px(x0 + 20, deck_top - 31, rgb('#e83a3a'))                                     # the safety key, its red clip
    line(c, x0 + 20, deck_top - 30, x0 + 26, deck_top - 18, rgb('#e83a3a'))
    # the far handrail, out from the console behind the runner
    c.rect(x0 + 12, deck_top - 24, x0 + 46, deck_top - 23, CHROME.base)
    c.rect(x0 + 12, deck_top - 24, x0 + 46, deck_top - 24, CHROME.hi)
    c.rect(x0 + 45, deck_top - 23, x0 + 46, deck_top, CHROME.lo)


def treadmill_near_rail(c, x0, deck_top, deck_bot):
    """The treadmill's near handrail, at waist height in front of whoever runs on it, with its pulse grip."""
    y = deck_bot - 22
    c.rect(x0 + 8, y, x0 + 48, y + 1, CHROME.base)
    c.rect(x0 + 8, y, x0 + 48, y, CHROME.hi)
    c.rect(x0 + 8, y + 1, x0 + 48, y + 1, CHROME.lo)
    c.rect(x0 + 47, y, x0 + 48, deck_bot - 7, CHROME.base)
    c.rect(x0 + 47, y, x0 + 47, deck_bot - 7, CHROME.hi)
    c.rect(x0 + 16, y - 1, x0 + 26, y + 2, rgb('#1a1c22'))
    c.rect(x0 + 17, y - 1, x0 + 25, y - 1, rgb('#9aa2ae'))


def rower(c, x0, x1, foot):
    """A rowing machine facing right, seen from above and a little in front: the long monorail (its lit top, its front
    face) on its legs, the footplates with straps (their tops showing), the flywheel's round cage with its damper lever and
    the chain to the handle, the monitor up on its arm."""
    rail = Mat('#9aa2ae', hi='#e0e6ec', lo='#4e5660')
    ry = foot - 10
    c.part(rows(x0, ry - 2, x1 - 18, ry), Mat('#c8d0d8', hi='#f4f8fc', lo='#8a929e'), hi='tl', lo='r')   # the rail's top
    c.part(rows(x0, ry + 1, x1 - 18, ry + 3), rail, hi='l', lo='rb')
    for k in range(x0 + 4, x1 - 20, 6):
        c.px(k, ry - 1, rgb('#aab2bc'))
    box3(c, x0 - 2, foot - 6, x0 + 8, foot, 2, Mat('#4a4e58', hi='#7a808c', lo='#24262c'), STEEL)       # the back legs
    c.rect(x0 + 2, ry + 4, x0 + 4, foot - 6, STEEL.base)
    fx = x1 - 10
    disc(c, fx, foot - 12, 11, Mat('#22242a', hi='#4a4e58', lo='#0c0c10'))
    c.part(ellipse(fx - 1, foot - 22, 8, 2), Mat('#3a3e48', hi='#6a707c', lo='#1a1c22'), hi='t', lo='b')  # the top of its cage
    for k in range(10):
        a = k / 10 * 2 * math.pi
        for d in range(3, 9):
            c.px(round(fx + math.cos(a) * d), round(foot - 12 + math.sin(a) * d * 0.95), rgb('#0e0f12'))
    disc(c, fx, foot - 12, 3, Mat('#c8ccd4', hi='#f4f6fa', lo='#6a707a'))
    c.rect(fx - 1, foot - 25, fx + 4, foot - 24, rgb('#e8a030'))
    box3(c, fx - 10, foot - 4, fx + 10, foot, 2, Mat('#4a4e58', hi='#7a808c', lo='#24262c'), STEEL)
    for k in range(2):                                                                 # the footplates, tops showing
        px_ = x1 - 33 + k * 5
        c.part(rows(px_, ry - 10, px_ + 3, ry - 9), Mat('#5a5e68', hi='#8a8e98', lo='#3a3c44'), hi='t', lo='')
        c.rect(px_, ry - 8, px_ + 3, ry - 1, rgb('#2a2c32')); c.rect(px_, ry - 8, px_, ry - 1, rgb('#4a4e58'))
        c.rect(px_ - 1, ry - 6, px_ + 4, ry - 5, rgb('#c83a2a')); c.rect(px_ - 1, ry - 6, px_ + 4, ry - 6, rgb('#e8604a'))
    c.rect(x1 - 24, ry - 15, x1 - 18, ry - 13, rgb('#1a1a1e')); c.rect(x1 - 24, ry - 15, x1 - 18, ry - 15, rgb('#5a5a62'))
    line(c, x1 - 18, ry - 14, fx - 4, foot - 14, rgb('#7a808a'))
    line(c, fx - 2, foot - 22, fx - 8, foot - 38, STEEL.hi)
    line(c, fx - 1, foot - 22, fx - 7, foot - 38, STEEL.base)
    c.part(rows(fx - 13, foot - 47, fx - 2, foot - 46), Mat('#4a4e58', hi='#7a808c', lo='#24262c'), hi='t', lo='')
    c.part(rows(fx - 13, foot - 45, fx - 2, foot - 38), STEEL, hi='l', lo='rb')
    c.rect(fx - 11, foot - 44, fx - 4, foot - 40, rgb('#8ab888'))
    c.rect(fx - 10, foot - 43, fx - 7, foot - 43, rgb('#2a3a2a'))


def rower_seat(c, x, y):
    """The rower's seat on its rollers on the rail: its padded top lit, its front edge in shade."""
    c.part(rows(x - 6, y - 1, x + 6, y + 1), Mat('#3a3a42', hi='#6a6a76', lo='#1e1e24'), hi='tl', lo='r')
    c.part(rows(x - 6, y + 2, x + 6, y + 3), Mat('#1e1e24', hi='#3a3a44', lo='#0a0a0e'), hi='', lo='b')
    c.rect(x - 4, y + 4, x + 4, y + 5, rgb('#7a808a'))


def spin_bike(c, x0, foot, faces_right=True):
    """A spin bike facing right, from above and a little in front: flat feet with their tops lit, the frame up to the
    bars and the saddle (its top showing), the heavy chrome flywheel under a red guard, the crank, the little console."""
    fr = Mat('#2a2c34', hi='#5a5e6a', lo='#121318')
    top = Mat('#4a4e58', hi='#7a808c', lo='#24262c')
    fx = x0 + 28
    box3(c, x0, foot - 4, x0 + 12, foot, 2, top, fr)
    box3(c, x0 + 22, foot - 4, x0 + 36, foot, 2, top, fr)
    for (a, b) in (((x0 + 6, foot - 4), (x0 + 12, foot - 16)), ((x0 + 12, foot - 16), (x0 + 26, foot - 22)), ((x0 + 26, foot - 22), (x0 + 28, foot - 4))):
        line(c, a[0], a[1], b[0], b[1], fr.base); line(c, a[0] + 1, a[1], b[0] + 1, b[1], fr.lo)
        line(c, a[0] - 1, a[1], b[0] - 1, b[1], fr.hi)
    disc(c, fx, foot - 11, 8, CHROME)
    disc(c, fx, foot - 11, 2, fr, rim=False)
    c.part([(foot - 21, fx - 6, fx + 4), (foot - 20, fx - 8, fx + 7), (foot - 19, fx - 9, fx + 8)], Mat('#f05a4a', hi='#ff8a7a', lo='#c8302a'), hi='t', lo='')
    c.part([(foot - 18, fx - 9, fx + 8)] + rows(fx - 9, foot - 17, fx - 7, foot - 12), Mat('#c8302a', hi='#f05a4a', lo='#7a1814'), hi='tl', lo='rb')
    c.rect(x0 + 11, foot - 26, x0 + 12, foot - 16, CHROME.base); c.px(x0 + 11, foot - 26, CHROME.hi)
    c.part([(foot - 30, x0 + 7, x0 + 13), (foot - 29, x0 + 5, x0 + 16)], Mat('#4a4a54', hi='#7a7a86', lo='#2a2a30'), hi='t', lo='')   # the saddle's top
    c.part([(foot - 28, x0 + 5, x0 + 16), (foot - 27, x0 + 7, x0 + 12)], Mat('#1a1a20', hi='#3a3a44', lo='#08080a'), hi='', lo='b')
    c.rect(x0 + 26, foot - 32, x0 + 27, foot - 22, fr.base); c.px(x0 + 26, foot - 32, fr.hi)
    c.rect(x0 + 22, foot - 35, x0 + 33, foot - 34, rgb('#5a5a64')); c.rect(x0 + 22, foot - 33, x0 + 33, foot - 32, rgb('#1a1a20'))   # the bars, their tops lit
    c.rect(x0 + 21, foot - 35, x0 + 22, foot - 32, rgb('#2a2a30')); c.rect(x0 + 33, foot - 35, x0 + 34, foot - 32, rgb('#2a2a30'))
    c.part(rows(x0 + 31, foot - 39, x0 + 35, foot - 38), Mat('#3a3a44', hi='#6a6a76', lo='#1a1a20'), hi='t', lo='')
    c.rect(x0 + 31, foot - 37, x0 + 35, foot - 35, rgb('#1a1a20')); c.rect(x0 + 32, foot - 37, x0 + 34, foot - 36, rgb('#5ad0f0'))
    c.rect(x0 + 24, foot - 25, x0 + 26, foot - 24, rgb('#d83a2a')); c.px(x0 + 24, foot - 25, rgb('#ff7a6a'))


def yoga_mat(c, x0, y0, x1, y1, col, rolled=0):
    """A yoga mat lying flat: a muted colour, a criss-cross grip you can see, a lit near edge and a dark one where it
    meets the floor, its far corner curling up, and (rolled > 0) that many dots of it still rolled up at its right end, a
    fat cylinder lit along its top."""
    cc = rgb(col)
    lo, hi = shade(cc, 0.32), tint(cc, 0.22)
    xr = x1 - rolled if rolled else x1
    for y in range(y0, y1 + 1):
        for x in range(x0, xr + 1):
            u, v = x - x0, y - y0
            col_ = cc
            if (u + v) % 6 == 0 or (u - v) % 6 == 0:
                col_ = shade(cc, 0.16)                                           # the grip pattern, criss-cross
            elif (u + v) % 6 == 3:
                col_ = tint(cc, 0.05)
            if y == y0:
                col_ = shade(cc, 0.12)
            elif y == y1:
                col_ = hi                                                        # the near edge, lit
            if x == x0:
                col_ = tint(cc, 0.12)
            c.px(x, y, col_)
    c.rect(x0, y1 + 1, xr, y1 + 1, lo)                                           # its thickness
    c.rect(x0 + 1, y1 + 2, xr, y1 + 2, rgb('#0e0e12'))                            # and its shadow on the rubber
    # the far left corner, curling up off the floor
    c.rect(x0, y0 - 1, x0 + 3, y0 - 1, hi); c.px(x0, y0 - 2, hi); c.rect(x0 + 1, y0 - 2, x0 + 2, y0 - 2, lo)
    if rolled:
        r = (y1 - y0 + 4) // 2 + 1
        cx, cy = xr + r - 1, (y0 + y1) // 2 - 1
        for y in range(y0 - 3, y1 + 4):
            for x in range(xr - 1, x1 + 3):
                d = ((x - cx) / (r * 0.9)) ** 2 + ((y - cy) / (r + 1)) ** 2
                if d <= 1:
                    t = (y - (cy - r)) / (2 * r + 2)
                    col_ = mix(tint(cc, 0.3), shade(cc, 0.45), t)
                    if abs(((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 - r * 0.5) < 0.7:
                        col_ = shade(cc, 0.35)                                   # the spiral of the roll, seen at its end
                    c.px(x, y, col_)
        c.rect(xr - 1, y1 + 3, x1 + 2, y1 + 4, rgb('#0e0e12'))


def foam_roller(c, x0, x1, y):
    """A foam roller lying on the floor: a cylinder on its side, ridged, blue and black."""
    for x in range(x0, x1 + 1):
        for yy in range(y, y + 7):
            t = (yy - y) / 6
            col = mix(rgb('#5aa0e8'), rgb('#1a3a7a'), t) if (x // 3) % 2 == 0 else mix(rgb('#3a3e48'), rgb('#101216'), t)
            if yy == y + 1:
                col = tint(col, 0.35)
            c.px(x, yy, col)
    for yy in range(y, y + 7):                                                       # its round end
        c.px(x1 + 1, yy, rgb('#3a6ab0') if 1 <= yy - y <= 5 else rgb('#1a3a7a'))


def mat_basket(c, x, foot):
    """A wire basket of rolled-up mats and a couple of resistance bands."""
    for k, col in enumerate(('#8a4ac8', '#3ab0a0', '#e86a8a', '#5a6a3a')):
        mx = x + 3 + k * 6
        cc = rgb(col)
        c.part(rows(mx, foot - 30 + (k % 2) * 3, mx + 5, foot - 4), Mat(cc, hi=tint(cc, 0.3), lo=shade(cc, 0.4)), hi='tl', lo='rb')
        c.part(ellipse(mx + 2.5, foot - 30 + (k % 2) * 3, 2.5, 1.5), Mat(shade(cc, 0.2), hi=tint(cc, 0.1), lo=shade(cc, 0.5)), hi='tl', lo='rb')
    wire = rgb('#6a707a')
    c.rect(x, foot - 14, x + 28, foot - 14, rgb('#9aa2ae'))
    for xx in range(x, x + 29, 3):
        c.rect(xx, foot - 14, xx, foot, wire)
    for yy in range(foot - 14, foot + 1, 4):
        c.rect(x, yy, x + 28, yy, wire)
    c.rect(x, foot, x + 28, foot, rgb('#2a2c30'))


def gym_bag(c, x, foot):
    """A holdall dumped on the floor: navy with a stripe, its handles flopped over, a water bottle beside it."""
    m = Mat('#2a3a6a', hi='#4a5a8a', lo='#141e3a')
    c.part([(foot - 11, x + 4, x + 20), (foot - 12, x + 6, x + 18)] + rows(x + 1, foot - 10, x + 23, foot), m, hi='tl', lo='rb')
    c.rect(x + 2, foot - 5, x + 22, foot - 5, rgb('#e8e4dc'))
    for hx in (x + 8, x + 14):
        c.rect(hx, foot - 15, hx + 1, foot - 12, rgb('#1a1a20'))
    c.rect(x + 8, foot - 15, x + 15, foot - 15, rgb('#1a1a20'))
    c.rect(x + 4, foot - 8, x + 20, foot - 8, rgb('#c8ccd4'))                         # the zip
    bx = x + 27
    c.part(rows(bx, foot - 11, bx + 4, foot), Mat('#d8f0ff', hi='#ffffff', lo='#7ab0d8'), hi='tl', lo='rb')
    c.rect(bx + 1, foot - 13, bx + 3, foot - 12, rgb('#e83a7a'))
    c.rect(bx + 1, foot - 7, bx + 3, foot - 3, rgb('#a8d8f8'))


# ══════════ the rest of the floor ══════════

def floor_logo(c, cx, cy, rx, ry, cur):
    """The gym's mark painted on the rubber in the middle of the floor: an orange ring, and a white dumbbell across it
    (a handle, a pair of plates at each end), the paint scuffed only here and there round its edges."""
    def painted(x, y, paint, k=0.78):
        under = cur(x, y)
        if not under:
            return
        edge = hsh(x, y, 102) % 11 == 0
        c.px(x, y, mix(under, paint, 0.45 if edge else k))
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if 0.74 < d <= 1:
                painted(x, y, rgb('#e8702a'))
    white = rgb('#ecebe4')
    for y in range(cy - 1, cy + 2):                                              # the handle
        for x in range(cx - 13, cx + 14):
            painted(x, y, white)
    for sgn in (-1, 1):
        for (off, w, h) in ((14, 4, 8), (19, 3, 6)):                            # the big plate, then the small one outside it
            x0 = cx + sgn * off - (w - 1 if sgn < 0 else 0)
            for y in range(cy - h, cy + h + 1):
                for x in range(x0, x0 + w):
                    painted(x, y, white)
        x_end = cx + sgn * 23
        for y in range(cy - 1, cy + 2):
            painted(x_end, y, white)                                             # the sleeve's end


def battle_ropes(c, x0, x1, y0, y1):
    """Two battle ropes run out from their anchor across the turf, lying in slack waves: thick black rope, twisted,
    taped handles at their ends."""
    c.part(rows(x0 - 4, y0 - 2, x0 + 4, y1 + 3), Mat('#3a3c44', hi='#6a6e78', lo='#16171b'), hi='tl', lo='rb')
    c.rect(x0 - 1, y0 + 2, x0 + 1, y1 - 1, rgb('#9aa2ae'))
    for k, yy in enumerate((y0, y1)):
        for x in range(x0 + 4, x1 + 1):
            t = (x - x0) / (x1 - x0)
            y = yy + round(3 * math.sin(t * math.pi * 4 + k * 1.3) * (0.4 + 0.6 * t))
            for d in range(3):
                col = rgb('#2a2a30') if d == 1 else rgb('#4a4a54') if d == 0 else rgb('#121216')
                if (x + d + k) % 4 == 0:
                    col = shade(col, 0.25)                                               # the twist in it
                c.px(x, y + d, col)
        ey = yy + round(3 * math.sin(math.pi * 4 + k * 1.3))
        c.rect(x1 + 1, ey, x1 + 6, ey + 2, rgb('#d8d4c8'))                                # the taped handle
        c.rect(x1 + 1, ey + 2, x1 + 6, ey + 2, rgb('#9a968a'))


def med_ball_rack(c, x0, foot):
    """A rack of medicine balls, two tiers, and a slam ball on the floor beside it."""
    cols = (('#c83a2a', 6), ('#e8b030', 6), ('#2a6ac0', 7), ('#3a9a4a', 7))
    w = 46
    for ux in (x0, x0 + w - 3):
        post(c, ux, foot - 30, foot, holes=False, w=3)
    for k, sy in enumerate((foot - 18, foot - 3)):
        c.rect(x0 + 2, sy, x0 + w - 3, sy + 1, STEEL.base); c.rect(x0 + 2, sy, x0 + w - 3, sy, STEEL.hi)
        for j in range(2):
            col, r = cols[k * 2 + j]
            bx = x0 + 11 + j * 22
            cc = rgb(col)
            disc(c, bx, sy - r, r, Mat(cc, hi=tint(cc, 0.35), lo=shade(cc, 0.45)))
            c.rect(bx - r + 1, sy - r, bx + r - 1, sy - r, shade(cc, 0.3))                # its seam
            c.px(bx - r // 2, sy - r - r // 2, tint(cc, 0.6))
    disc(c, x0 + w + 8, foot - 6, 6, Mat('#26262c', hi='#55555f', lo='#0c0c10'))
    c.rect(x0 + w + 4, foot - 6, x0 + w + 12, foot - 6, rgb('#0c0c10'))


def incline_bench(c, x, foot):
    """An adjustable bench, its back raised: the seat pad, the back pad up at an angle behind it (to the right, as it
    faces left), the ladder of holes it is set in, its wheel and handle."""
    pad = Mat('#26262c', hi='#55555f', lo='#101014')
    c.part(rows(x, foot - 13, x + 14, foot - 10), pad, hi='tl', lo='rb')                  # the seat
    c.rect(x, foot - 9, x + 14, foot - 9, rgb('#c02a2a'))
    for k in range(14):                                                                  # the back, sloping up to the right
        bx, by = x + 14 + k, foot - 12 - k
        c.rect(bx, by, bx + 3, by + 3, pad.base)
        c.px(bx, by, pad.hi); c.px(bx + 3, by + 3, pad.lo)
    c.rect(x + 2, foot - 8, x + 28, foot - 7, STEEL.base); c.rect(x + 2, foot - 8, x + 28, foot - 8, STEEL.hi)
    for k in range(0, 9, 3):
        c.px(x + 18 + k, foot - 9 - k, rgb('#0a0a0c'))
    for lx in (x + 2, x + 24):
        c.rect(lx, foot - 6, lx + 2, foot - 1, STEEL.base); c.px(lx, foot - 6, STEEL.hi)
        c.rect(lx - 3, foot - 1, lx + 5, foot, STEEL.lo)
    disc(c, x + 30, foot - 2, 2, Mat('#3a3a40', hi='#6a6a72', lo='#141418'))
    c.rect(x - 4, foot - 4, x, foot - 3, STEEL.base)


def pedestal_fan(c, x, foot):
    """A pedestal fan on a round foot, its head turned toward the treadmill: a wire cage with the blades behind."""
    c.part(ellipse(x, foot - 1, 7, 2), STEEL, hi='t', lo='b')
    c.rect(x - 1, foot - 28, x, foot - 2, CHROME.base); c.rect(x - 1, foot - 28, x - 1, foot - 2, CHROME.hi)
    cx, cy = x - 2, foot - 36
    for y in range(cy - 9, cy + 10):
        for xx in range(cx - 6, cx + 7):
            d = ((xx - cx) / 6) ** 2 + ((y - cy) / 9) ** 2
            if d <= 1:
                col = rgb('#3a3c44') if d > 0.8 else rgb('#9aa8b8') if (y + xx) % 5 == 0 else rgb('#5a6270')
                if d < 0.08:
                    col = rgb('#d8dce2')
                if (y - cy) % 3 == 0 and d <= 0.8:
                    col = rgb('#2a2c32')
                c.px(xx, y, col)
    c.rect(cx + 6, cy - 3, cx + 9, cy + 3, rgb('#2a2c32')); c.px(cx + 7, cy - 2, rgb('#5a5e68'))
    c.px(cx + 8, cy + 1, rgb('#3ad83a'))


def leaning_plates(c, x, foot):
    """A few plates stood on edge against the wall, leaning back, largest at the back."""
    for k, lb in enumerate((45, 45, 35, 25)):
        r = PLATE_R[lb]
        px_ = x + k * 4
        plate_edge(c, px_, foot - 2 * r, foot - 1, lb)
        c.px(px_ + 1, foot - r, rgb('#c8ccd4'))
