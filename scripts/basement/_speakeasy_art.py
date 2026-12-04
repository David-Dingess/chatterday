"""The speakeasy's kit, for scripts/basement/speakeasy.py (a file starting with _ is not a fit-out: the basement script
skips it). Each function returns a canvas of its own (mc.Cv), drawn in the house style: lit from the top left, a lit
edge and a shaded one on every part, texture in the material, the outline put on when it is placed.

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here."""
import math

mc = rgb = mix = shade = tint = Mat = Cv = rows = ellipse = hsh = noise = None
MAHOG = WALNUT = BRASS = VELVET = FELT = IRON = LEATHER = EBONY = GILT = None


def setup(m):
    global mc, rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise
    global MAHOG, WALNUT, BRASS, VELVET, FELT, IRON, LEATHER, EBONY, GILT
    mc = m
    rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise = m.rgb, m.mix, m.shade, m.tint, m.Mat, m.Cv, m.rows, m.ellipse, m.hsh, m.noise
    MAHOG = Mat('#6a2a1a', hi='#9a4a2a', lo='#3a140c')
    WALNUT = Mat('#4a2c1c', hi='#7a4e30', lo='#26140a')
    BRASS = Mat('#c9a13a', hi='#f6dc84', lo='#7a5a12')
    VELVET = Mat('#8a1424', hi='#c83a48', lo='#4a0610')
    FELT = Mat('#1e6a3a', hi='#3a9a5a', lo='#0e3a1e')
    IRON = Mat('#34343c', hi='#62626e', lo='#18181e')
    LEATHER = Mat('#7a1e1e', hi='#b8443a', lo='#420a0a')
    EBONY = Mat('#1e1a20', hi='#4a4450', lo='#0a080c')
    GILT = Mat('#d8b04a', hi='#fff0a0', lo='#8a6418')


def line(c, x0, y0, x1, y1, col, every=1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(0, int(n) + 1, every):
        c.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), col)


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
    '.': '0 0 0 0 1', ' ': '00 00 00 00 00', '-': '000 000 111 000 000', ':': '0 1 0 1 0', "'": '1 1 0 0 0',
    '$': '011 110 010 011 110', '&': '010 101 010 101 011', '!': '1 1 1 0 1',
}


def tiny_w(s):
    return sum(len(TINY[ch].split()[0]) + 1 for ch in s) - 1


def tiny(c, x, y, s, col, shadow=None):
    if shadow is not None:
        tiny(c, x + 1, y + 1, s, shadow)
    for ch in s:
        g = TINY[ch].split()
        for r, ln in enumerate(g):
            for k, bit in enumerate(ln):
                if bit == '1':
                    c.px(x + k, y + r, col)
        x += len(g[0]) + 1


def grain(c, x0, y0, x1, y1, seed, depth=0.14):
    """Wood grain over what is drawn there: long streaks along x, a knot now and then."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            cur = c.get(x, y)
            if not cur:
                continue
            n = noise(x * 0.25, y * 3, 3, seed)
            if n > 0.35:
                c.px(x, y, shade(cur, depth * (n - 0.2)))
            elif n < -0.5:
                c.px(x, y, tint(cur, depth * 0.6))


# ══════════ people who work here (as round-headed as anybody who comes in) ══════════

SKINS = ('#e8b48a', '#c88a5a', '#8a5a3a', '#f0c8a0')


def staff(kind, skin=0):
    """One of the house's people, standing, seen from the front: the big round head everybody here has, slicked hair,
    a white shirt with sleeve garters, a waistcoat and a bow tie. kind: 'barman' (moustache, a towel over his
    shoulder), 'croupier' (a green eyeshade, the rake held up), 'dealer' (a green eyeshade, a red waistcoat), 'cashier'
    (a woman: bobbed hair, a string of pearls). 22 x 34; its foot is the middle of the bottom row."""
    c = Cv(22, 34)
    sk = Mat(SKINS[skin], hi=tint(rgb(SKINS[skin]), 0.3), lo=shade(rgb(SKINS[skin]), 0.25))
    shirt = Mat('#ece6da', hi='#ffffff', lo='#b4ac9e')
    vest = {'barman': Mat('#2a2a34', hi='#4a4a5a', lo='#141418'), 'croupier': Mat('#1e2a22', hi='#3a4e40', lo='#0e1610'),
            'dealer': Mat('#7a1a1e', hi='#a83a3a', lo='#4a0a0e'), 'cashier': Mat('#2a1e3a', hi='#4a3a62', lo='#160e20')}[kind]
    trousers = Mat('#1e1e26', hi='#3a3a46', lo='#0c0c10')
    # legs and shoes
    c.part(rows(7, 27, 10, 31), trousers, hi='l', lo='r'); c.part(rows(12, 27, 15, 31), trousers, hi='l', lo='r')
    c.part(rows(6, 32, 10, 33), EBONY, hi='t', lo='b'); c.part(rows(12, 32, 16, 33), EBONY, hi='t', lo='b')
    if kind == 'cashier':                                                    # a long skirt instead
        c.part(rows(6, 22, 16, 32), Mat('#3a2a52', hi='#5a4a7a', lo='#1e142e'), hi='tl', lo='rb')
    # the body: shirt sleeves, waistcoat
    c.part(rows(5, 16, 17, 26), shirt, hi='tl', lo='rb')
    c.part(rows(3, 17, 5, 25), shirt, hi='l', lo='r'); c.part(rows(17, 17, 19, 25), shirt, hi='l', lo='r')
    c.rect(3, 20, 5, 20, rgb('#c8262e')); c.rect(17, 20, 19, 20, rgb('#c8262e'))            # sleeve garters
    c.part(rows(3, 26, 5, 27), sk, hi='t', lo='b'); c.part(rows(17, 26, 19, 27), sk, hi='t', lo='b')   # hands
    c.part([(17, 7, 9), (18, 6, 9), (19, 6, 10)] + rows(6, 20, 10, 26), vest, hi='tl', lo='rb')
    c.part([(17, 13, 15), (18, 13, 16), (19, 12, 16)] + rows(12, 20, 16, 26), vest, hi='tl', lo='rb')
    for y in (21, 23, 25):
        c.px(11, y, rgb('#d8b04a'))                                          # buttons (the shirt shows between)
    c.rect(9, 16, 13, 17, rgb('#1a1a20') if kind != 'dealer' else rgb('#1a1a20'))       # the bow tie
    c.px(11, 16, rgb('#3a3a46')); c.px(8, 16, rgb('#1a1a20')); c.px(14, 16, rgb('#1a1a20'))
    if kind == 'cashier':
        c.rect(9, 16, 13, 17, sk.base)
        for x in range(8, 15, 2):
            c.px(x, 18, rgb('#f4f0e8'))                                      # pearls
    # the head
    c.part(ellipse(11, 8, 8.2, 7.6), sk, hi='tl', lo='rb')
    c.px(2, 9, sk.lo); c.px(20, 9, sk.lo)                                    # ears
    eye = rgb('#1a1010')
    c.rect(7, 9, 8, 10, eye); c.rect(14, 9, 15, 10, eye)
    c.px(7, 9, rgb('#ffffff'))
    c.px(14, 9, rgb('#ffffff'))
    if kind == 'barman':
        hair = Mat('#2a1a10', hi='#5a3a22', lo='#140a04')
        c.part([(1, 6, 16), (2, 4, 18), (3, 3, 19), (4, 3, 19), (5, 3, 6), (5, 14, 19)], hair, hi='t', lo='b')
        c.rect(7, 4, 15, 4, hair.hi)                                         # slicked, with a parting
        c.rect(8, 12, 14, 13, hair.base); c.px(7, 13, hair.base); c.px(15, 13, hair.base)   # a handlebar moustache
        c.part(rows(15, 15, 19, 18), Mat('#f4f0e6', hi='#ffffff', lo='#c0b8a8'), hi='t', lo='b')   # the towel on his shoulder
    elif kind in ('croupier', 'dealer'):
        hair = Mat('#5a3a1e', hi='#8a5a30', lo='#2a1a0a') if kind == 'dealer' else Mat('#a8a8a8', hi='#d8d8d8', lo='#6a6a70')
        c.part([(2, 4, 18), (3, 3, 19), (4, 3, 19), (5, 3, 5), (5, 17, 19)], hair, hi='t', lo='b')
        shade_ = Mat('#2a9a5a', hi='#7ae0a0', lo='#0e5a2a')
        c.part([(4, 2, 20), (5, 1, 21), (6, 2, 20)], shade_, hi='t', lo='b')        # the eyeshade's brim
        c.rect(3, 3, 19, 3, rgb('#1a1a20'))                                         # its band
        c.rect(9, 13, 13, 13, shade(sk.base, 0.3))
        if kind == 'croupier':
            c.rect(8, 12, 14, 12, hair.base)                                        # a grey moustache
    else:
        hair = Mat('#1a1214', hi='#4a3a3e', lo='#0a0608')
        c.part([(0, 5, 17), (1, 3, 19), (2, 2, 20), (3, 2, 20), (4, 2, 20), (5, 2, 7), (5, 13, 20), (6, 2, 5), (6, 18, 20)]
               + rows(2, 7, 4, 13) + rows(18, 7, 20, 13), hair, hi='t', lo='b')     # a sleek bob
        c.rect(10, 1, 13, 1, hair.hi)
        c.rect(5, 2, 7, 3, rgb('#d8b04a'))                                          # a gold clip
        c.rect(10, 13, 12, 13, rgb('#b8262e'))                                      # red lips
    return c


# ══════════ the bar ══════════

BOTTLES = ('#b8862a', '#3a7a3a', '#d8e4e0', '#8a2a1e', '#c8a040', '#2a4a6a', '#6a3a1a', '#e8d8b0', '#4a8a5a', '#a83a5a')


def bottle(c, x, y, k):
    """A bottle standing with its foot at (x, y): 4 wide, 9 to 12 tall, by kind k."""
    col = rgb(BOTTLES[k % len(BOTTLES)])
    tall = 9 + (k * 7) % 4
    neck = 3 + k % 2
    body = tall - neck
    for yy in range(y - body + 1, y + 1):
        c.px(x, yy, tint(col, 0.35)); c.px(x + 1, yy, col); c.px(x + 2, yy, col); c.px(x + 3, yy, shade(col, 0.35))
    for yy in range(y - tall + 1, y - body + 1):
        c.px(x + 1, yy, col); c.px(x + 2, yy, shade(col, 0.25))
    c.px(x + 1, y - tall, rgb('#c9a13a') if k % 3 else rgb('#2a1a10')); c.px(x + 2, y - tall, rgb('#8a6a2a'))
    if body > 5:                                                              # the label
        ly = y - body + 3
        lab = rgb(('#f4ecd8', '#e8d4a0', '#f0f0f0', '#1a1a20')[k % 4])
        c.rect(x, ly, x + 3, ly + 2, lab); c.px(x + 3, ly + 1, shade(lab, 0.3))
        c.px(x + 1, ly + 1, rgb('#8a1a1a') if k % 2 else rgb('#2a2a6a'))
    c.px(x, y - body + 1, tint(col, 0.6))                                     # the glint


def back_bar(w, h):
    """The back bar on the wall: a mahogany frame with a carved crest, a long mirror (smoky, the room's lamps in it, a
    sheen across it), three glass shelves of bottles in every colour, and cupboards under them. w x h."""
    c = Cv(w, h)
    c.part(rows(0, 6, w - 1, h - 1), MAHOG, hi='tl', lo='rb')
    # the crest along the top: a broken pediment with a gilt fan
    mid = w // 2
    c.part([(0, mid - 14, mid + 14), (1, mid - 18, mid + 18), (2, mid - 22, mid + 22), (3, mid - 26, mid + 26), (4, 2, w - 3), (5, 0, w - 1)], MAHOG, hi='t', lo='b')
    for k in range(-3, 4):
        line(c, mid, 5, mid + k * 4, 1, GILT.base)
    c.part(ellipse(mid, 4, 3, 2), GILT, hi='t', lo='b')
    c.rect(2, 6, w - 3, 6, GILT.base); c.rect(2, 7, w - 3, 7, GILT.lo)
    # the mirror
    mx0, mx1, my0, my1 = 4, w - 5, 9, h - 16
    for y in range(my0, my1 + 1):
        for x in range(mx0, mx1 + 1):
            u = (x - mx0) / (mx1 - mx0)
            col = mix(rgb('#3a3036'), rgb('#5a4a4a'), 0.5 + 0.5 * math.sin(u * 7 + y * 0.1))
            if (x - y * 0.6) % 46 < 6:
                col = tint(col, 0.18)                                             # the sheen in long slants
            if noise(x, y, 4, 701) > 0.6:
                col = shade(col, 0.15)                                            # the silvering spotted with age
            c.px(x, y, col)
    for lx in range(mx0 + 18, mx1, 52):                                           # the lamps' reflections
        for y in range(my0 + 2, my0 + 8):
            for x in range(lx - 3, lx + 4):
                d = abs(x - lx) + abs(y - my0 - 4)
                if d < 4:
                    c.px(x, y, mix(c.get(x, y), rgb('#ffe2a0'), 0.7 - d * 0.15))
    # pilasters dividing the mirror, with gilt capitals
    for px_ in range(mx0, mx1 + 2, (mx1 - mx0) // 3):
        px_ = min(px_, mx1 - 2)
        c.part(rows(px_, my0, px_ + 2, my1), MAHOG, hi='l', lo='r')
        c.rect(px_ - 1, my0, px_ + 3, my0 + 1, GILT.base)
    # three glass shelves, and bottles on them
    sh = [my0 + 12, my0 + 25, my1 - 1]
    k = 0
    for sy in sh:
        x = mx0 + 2
        while x < mx1 - 5:
            if hsh(x, sy, 702) % 9 == 0:
                x += 3
                continue
            bottle(c, x, sy - 1, (hsh(x, sy, 703) % 10))
            x += 5
            k += 1
        c.rect(mx0, sy, mx1, sy, rgb('#c8dce0')); c.rect(mx0, sy + 1, mx1, sy + 1, rgb('#4a5a5e'))
    # the cupboards under: panelled doors, brass pulls
    cy0 = h - 15
    c.part(rows(0, cy0, w - 1, h - 1), MAHOG, hi='t', lo='b')
    c.rect(0, cy0, w - 1, cy0, GILT.base)
    n = max(1, (w - 4) // 22)
    dw = (w - 4) / n
    for i in range(n):
        x0 = int(2 + i * dw)
        x1 = int(2 + (i + 1) * dw) - 2
        c.part(rows(x0 + 1, cy0 + 3, x1 - 1, h - 3), Mat('#5a2416', hi='#8a3e24', lo='#30100a'), hi='tl', lo='rb')
        c.rect(x0 + 3, cy0 + 5, x1 - 3, h - 5, MAHOG.lo)
        c.rect(x0 + 4, cy0 + 6, x1 - 4, h - 6, MAHOG.base)
        c.px((x0 + x1) // 2, cy0 + 8, BRASS.hi); c.px((x0 + x1) // 2 + 1, cy0 + 8, BRASS.lo)
    return c


def bar_counter(w, top_h=12, face_h=13):
    """The bar itself: a long top of polished mahogany seen from above (the lamps' light along it, rings of old
    glasses), a thick bullnose edge, a panelled front with gilt beading and a brass foot rail on brackets. w wide."""
    h = top_h + face_h
    c = Cv(w, h)
    c.part(rows(0, 0, w - 1, top_h - 1), Mat('#7a3220', hi='#c06a40', lo='#4a1a10'), hi='tl', lo='')
    for y in range(1, top_h - 1):
        for x in range(1, w - 1):
            cur = c.get(x, y)
            n = noise(x * 0.2, y * 2.5, 4, 711)
            col = shade(cur, 0.12) if n > 0.4 else tint(cur, 0.06) if n < -0.4 else cur
            if y == 3 and (x // 5) % 9 < 6:
                col = tint(col, 0.22)                                         # the sheen of the polish
            c.px(x, y, col)
    for rx in range(14, w - 10, 37):                                          # rings from glasses
        ry = 5 + (rx // 37) % 3
        for t in range(0, 360, 30):
            c.tint(rx + round(2.5 * math.cos(math.radians(t))), ry + round(1.4 * math.sin(math.radians(t))), (30, 10, 8), 0.25)
    c.rect(0, top_h, w - 1, top_h + 1, rgb('#4a1a10')); c.rect(0, top_h, w - 1, top_h, rgb('#d08a5a'))
    fy0 = top_h + 2
    c.part(rows(0, fy0, w - 1, h - 1), MAHOG, hi='t', lo='b')
    c.rect(0, fy0, w - 1, fy0, GILT.base)
    for x0 in range(3, w - 14, 20):                                           # raised panels
        c.part(rows(x0 + 1, fy0 + 2, x0 + 16, h - 3), Mat('#5a2416', hi='#8a3e24', lo='#30100a'), hi='tl', lo='rb')
        c.rect(x0 + 3, fy0 + 4, x0 + 14, h - 5, MAHOG.base)
        c.rect(x0 + 3, fy0 + 4, x0 + 14, fy0 + 4, MAHOG.hi)
    for y in range(h - 5, h - 2):                                             # the brass foot rail
        for x in range(1, w - 1):
            c.px(x, y, BRASS.hi if y == h - 5 else BRASS.base if y == h - 4 else BRASS.lo)
    for bx in range(6, w - 4, 24):
        c.rect(bx, h - 2, bx + 1, h - 1, BRASS.lo)
    return c


def teacup(c, x, y, col='#f4f0e8'):
    """A teacup on its saucer (the gin is served in teacups here). Foot at (x, y), 6 wide."""
    cc = rgb(col)
    c.rect(x - 3, y, x + 3, y, rgb('#d8d0c0')); c.px(x + 3, y, rgb('#a8a090'))
    c.rect(x - 2, y - 3, x + 1, y - 1, cc); c.rect(x - 2, y - 3, x + 1, y - 3, rgb('#a87a40'))
    c.px(x + 2, y - 2, cc); c.px(x - 2, y - 1, tint(cc, 0.3)); c.px(x + 1, y - 1, shade(cc, 0.2))
    c.px(x - 1, y - 2, rgb('#3a6ab8'))


def stool():
    """A bar stool: a buttoned red leather seat seen from a little above, on a brass column with a foot ring and a
    weighted foot. 14 x 22; its foot is the middle of the bottom row."""
    c = Cv(14, 22)
    c.part(rows(5, 6, 8, 20), BRASS, hi='l', lo='r')
    c.part(rows(2, 13, 11, 14), BRASS, hi='t', lo='b')
    c.part(ellipse(7, 20, 5, 1.6), EBONY, hi='t', lo='b')
    c.part(ellipse(7, 3, 6.5, 3.2), LEATHER, hi='t', lo='b')
    c.rect(1, 5, 12, 5, shade(LEATHER.base, 0.2))
    c.rect(4, 2, 8, 2, LEATHER.hi)
    c.px(7, 3, shade(LEATHER.base, 0.4))
    return c


def register():
    """A brass cash register, ornate, its keys and the sale flag up. 18 x 16."""
    c = Cv(18, 16)
    c.part(rows(1, 6, 16, 15), BRASS, hi='tl', lo='rb')
    c.part([(0, 5, 12), (1, 3, 14), (2, 3, 14), (3, 3, 14), (4, 3, 14), (5, 3, 14)], BRASS, hi='t', lo='b')
    c.rect(5, 1, 12, 4, rgb('#1a1410'))                                      # the sale flag up (a red tab, no lettering)
    c.rect(6, 2, 11, 3, rgb('#c8262e')); c.rect(6, 2, 11, 2, rgb('#f05a5a'))
    for y in (8, 10, 12):
        for x in range(3, 15, 2):
            c.px(x, y, rgb('#f4f0e6') if (x + y) % 4 else rgb('#2a2a2a'))
    for y in range(6, 16, 3):
        c.px(1, y, BRASS.hi)
    c.part(rows(13, 13, 17, 15), BRASS, hi='t', lo='b')                     # the crank
    return c


# ══════════ the stage ══════════

def curtain_px(x, y, x0, w, top, h):
    """Deep red velvet drapes: tall folds, each lit on its left and shaded on its right, darker toward the floor."""
    k = (x - x0) % 9
    base = rgb('#8a1424')
    col = tint(base, 0.18) if k < 2 else base if k < 5 else shade(base, 0.25) if k < 7 else shade(base, 0.45)
    col = shade(col, 0.2 * (y - top) / h)
    if hsh(x, y, 721) % 37 == 0:
        col = tint(col, 0.1)
    return col


def stage_back(w, h):
    """The back of the stage: velvet curtains, tied back at the sides with gold rope over a gold-fringed pelmet, and
    between them a dark backdrop with a gilt sunburst; a proscenium of carved mahogany. w x h."""
    c = Cv(w, h)
    for y in range(0, h):
        for x in range(0, w):
            c.px(x, y, curtain_px(x, y, 0, w, 0, h))
    # the backdrop between the open drapes: dark, a sunburst of gilt rays
    bx0, bx1 = w // 4 + 2, w - w // 4 - 2
    for y in range(10, h):
        lo = int(bx0 - (y - 10) * 0.35)
        hi_ = int(bx1 + (y - 10) * 0.35)
        for x in range(max(0, lo), min(w, hi_ + 1)):
            c.px(x, y, rgb('#1a0e14') if (x + y) % 3 else rgb('#22121a'))
    cx, cy = w // 2, h - 6
    for a in range(200, 341, 10):
        r0, r1 = 8, 26
        for r in range(r0, r1):
            x = cx + round(r * math.cos(math.radians(a)))
            y = cy + round(r * 0.8 * math.sin(math.radians(a)))
            if 0 <= y < h:
                c.tint(x, y, rgb('#d8b04a'), 0.6 - 0.015 * r)
    c.part(ellipse(cx, cy, 7, 5), GILT, hi='t', lo='b')
    # the drapes' edges catching the light, and their gold rope tie-backs
    for x in (int(bx0 - (h - 10) * 0.35) - 1, int(bx1 + (h - 10) * 0.35) + 1):
        pass
    for sx, d in ((bx0 - 6, -1), (bx1 + 6, 1)):
        ty = h // 2 + 4
        for k in range(5):
            c.px(sx + d * k, ty + (k % 2), GILT.hi if k % 2 else GILT.base)
        c.part(ellipse(sx + d * 5, ty + 3, 1.5, 2.5), GILT, hi='t', lo='b')
    # the pelmet: swagged velvet with a gold fringe
    for x in range(w):
        sag = 3 + round(2 * abs(math.sin(x * math.pi / (w / 4))))
        for y in range(0, 6 + sag):
            col = rgb('#6a0a18') if y < 2 else rgb('#a81e30') if y < 4 else rgb('#8a1424')
            c.px(x, y, col)
        c.px(x, 6 + sag, GILT.hi if x % 2 else GILT.base)
        if x % 2 == 0:
            c.px(x, 7 + sag, GILT.lo)
    return c


def stage_platform(w, top_h, face_h):
    """The stage: dark-stained boards seen from above (worn paler where the band stands), its front a black skirt with
    a row of footlights in brass cups. w x (top_h + face_h)."""
    h = top_h + face_h
    c = Cv(w, h)
    for y in range(top_h):
        for x in range(w):
            plank = y // 5
            off = (plank * 23) % 40
            k = (x + off) % 40
            col = rgb('#4a2a18') if plank % 2 else rgb('#54301c')
            if y % 5 == 4:
                col = rgb('#26140a')
            elif k == 0:
                col = rgb('#2e180c')
            elif noise(x * 0.3, y * 2, 4, 731 + plank) > 0.35:
                col = shade(col, 0.15)
            if y == 0:
                col = shade(col, 0.35)
            c.px(x, y, col)
    c.rect(0, top_h, w - 1, top_h, rgb('#a87a50')); c.rect(0, top_h + 1, w - 1, top_h + 1, rgb('#6a4428'))
    c.part(rows(0, top_h + 2, w - 1, h - 1), Mat('#1a1214', hi='#3a2a30', lo='#0a0608'), hi='t', lo='b')
    for x in range(8, w - 6, 16):                                         # footlights
        c.part(rows(x - 2, top_h + 3, x + 2, top_h + 5), BRASS, hi='t', lo='b')
        c.rect(x - 1, top_h + 3, x + 1, top_h + 3, rgb('#fff4c8'))
    return c


def piano():
    """An upright piano in black lacquer, seen from the front and a little above: its lid's top, the music desk with
    a sheet on it, the keys (white and black), carved legs, brass pedals, a little bench before it. 40 x 34."""
    c = Cv(40, 34)
    lac = Mat('#1e1a22', hi='#5a5260', lo='#08060a')
    c.part(rows(1, 0, 38, 4), Mat('#2a2430', hi='#6a6276', lo='#121016'), hi='tl', lo='rb')      # the lid, from above
    c.part(rows(1, 5, 38, 24), lac, hi='tl', lo='rb')
    for y in range(6, 24):
        if (y * 3) % 17 == 0:
            c.rect(3, y, 36, y, tint(lac.base, 0.08))
    c.rect(4, 7, 35, 15, rgb('#141016'))
    c.rect(5, 8, 34, 14, rgb('#2a2228'))
    c.rect(15, 8, 25, 14, rgb('#f0e8d4')); c.rect(15, 8, 25, 8, rgb('#ffffff'))            # sheet music
    for y in (10, 12):
        for x in range(16, 25):
            if (x + y) % 3:
                c.px(x, y, rgb('#6a6060'))
    c.rect(2, 18, 37, 21, rgb('#f8f4ea'))                                                   # the keys
    for x in range(2, 38, 3):
        c.px(x, 21, rgb('#a8a090'))
    for x in range(3, 37, 3):
        if x % 21 not in (9, 18):
            c.rect(x, 18, x + 1, 19, rgb('#141016'))
    c.rect(2, 17, 37, 17, rgb('#3a3240'))
    c.rect(1, 22, 38, 22, lac.hi)
    c.part(rows(3, 24, 6, 33), lac, hi='l', lo='r'); c.part(rows(33, 24, 36, 33), lac, hi='l', lo='r')
    c.rect(16, 29, 18, 30, BRASS.base); c.rect(21, 29, 23, 30, BRASS.base)
    c.px(16, 29, BRASS.hi); c.px(21, 29, BRASS.hi)
    return c


def drum_kit():
    """A jazz drum kit: the bass drum with a painted head (a moon over palms, the band's name), a snare, a tom, a hi-hat
    and a cymbal on their stands, seen from the front. 40 x 34."""
    c = Cv(40, 34)
    chrome = Mat('#b8bcc8', hi='#eef0f6', lo='#6a6e7a')
    shell = Mat('#c8262e', hi='#f05a5a', lo='#7a0e14')
    # stands behind
    line(c, 6, 33, 6, 6, chrome.lo); line(c, 34, 33, 34, 4, chrome.lo)
    for y, col in ((5, GILT.hi), (6, GILT.lo), (8, GILT.base), (9, GILT.lo)):            # the hi-hat: two thin cymbals
        c.rect(1, y, 11, y, col)
    c.px(6, 4, GILT.hi)
    c.part(ellipse(34, 3, 7, 2), Mat('#d8b04a', hi='#fff0a0', lo='#8a6418'), hi='t', lo='b')    # ride cymbal
    # the bass drum
    c.part(ellipse(20, 22, 11, 11), shell, hi='tl', lo='rb')
    c.part(ellipse(20, 22, 9, 9), Mat('#f0e8d4', hi='#ffffff', lo='#c0b498'), hi='tl', lo='rb')
    c.part(ellipse(23, 18, 3, 3), Mat('#f2d26a', hi='#fff4b0', lo='#c8a030'), hi='tl', lo='rb')   # the moon
    for dx in (-5, -3):
        line(c, 20 + dx, 30, 20 + dx + 1, 22, rgb('#2a4a2a'))
        c.px(20 + dx + 1, 21, rgb('#3a6a3a')); c.px(20 + dx, 21, rgb('#3a6a3a')); c.px(20 + dx + 2, 21, rgb('#3a6a3a'))
    for x in range(14, 27):                                                         # a scroll of red under the palms (no lettering)
        c.px(x, 27 + (1 if 17 < x < 24 else 0), rgb('#8a1424'))
    for a in range(0, 360, 45):
        c.px(20 + round(10 * math.cos(math.radians(a))), 22 + round(10 * math.sin(math.radians(a))), chrome.hi)
    # the snare and a tom
    c.part(rows(28, 16, 38, 20), chrome, hi='tl', lo='rb'); c.part(ellipse(33, 15, 5.5, 1.6), Mat('#f0e8d4', hi='#ffffff', lo='#c0b498'), hi='t', lo='b')
    c.part(rows(13, 7, 21, 11), shell, hi='tl', lo='rb'); c.part(ellipse(17, 6, 4.5, 1.5), Mat('#f0e8d4', hi='#ffffff', lo='#c0b498'), hi='t', lo='b')
    line(c, 32, 21, 30, 33, chrome.lo); line(c, 34, 21, 36, 33, chrome.lo)
    c.rect(36, 13, 38, 13, rgb('#c8a070')); c.rect(37, 12, 39, 12, rgb('#c8a070'))           # sticks on the snare
    return c


def double_bass():
    """A double bass on its spike, leaning on the wall behind: a big varnished body (taller than a person sat down)
    with f-holes and a bridge, the black fingerboard up its long neck, the scroll and its pegs. 22 x 54."""
    c = Cv(22, 54)
    var = Mat('#b8602a', hi='#f0a05a', lo='#6a2a0a')
    prof = [(22, 5), (23, 6), (24, 7), (25, 8), (26, 8), (27, 8), (28, 8), (29, 7), (30, 6), (31, 6), (32, 6), (33, 7), (34, 8), (35, 9),
            (36, 9), (37, 10), (38, 10), (39, 10), (40, 10), (41, 10), (42, 10), (43, 9), (44, 9), (45, 8), (46, 7), (47, 5)]
    c.part([(y, 11 - w_, 11 + w_) for y, w_ in prof], var, hi='tl', lo='rb')
    for y in range(24, 47):
        for x in range(2, 21):
            if c.get(x, y) and noise(x * 0.4, y, 3, 711) > 0.45:
                c.px(x, y, shade(c.get(x, y), 0.12))                                # the flame of the maple
    for fx in (6, 16):                                                              # f-holes
        for y in range(33, 40):
            c.px(fx + (1 if y in (33, 39) else 0), y, rgb('#1a0a04'))
    c.part(rows(10, 2, 12, 38), EBONY, hi='l', lo='r')                              # the fingerboard
    c.part(rows(9, 0, 13, 4), var, hi='tl', lo='rb')                                # the scroll and pegbox
    for y in (1, 3):
        c.px(8, y, BRASS.hi); c.px(14, y, BRASS.hi)
    c.part(rows(8, 41, 14, 42), EBONY, hi='t', lo='b')                              # the tailpiece
    c.rect(8, 37, 14, 37, rgb('#e8d8b0'))                                           # the bridge
    for x in (10, 11, 12):
        line(c, x, 4, x, 41, rgb('#e0d8c8'), 2)
    c.rect(11, 48, 11, 53, rgb('#8a8e98'))                                          # the spike
    return c


def mic_stand():
    """A big old ribbon microphone on a chrome stand. 8 x 34."""
    c = Cv(8, 34)
    chrome = Mat('#b8bcc8', hi='#eef0f6', lo='#6a6e7a')
    c.part(rows(3, 8, 4, 32), chrome, hi='l', lo='r')
    c.part(ellipse(4, 33, 3.5, 1), chrome, hi='t', lo='b')
    c.part([(0, 2, 5), (1, 1, 6), (2, 1, 6), (3, 1, 6), (4, 1, 6), (5, 1, 6), (6, 2, 5)], chrome, hi='tl', lo='rb')
    for y in (2, 4):
        c.rect(2, y, 5, y, rgb('#4a4e58'))
    return c


def gramophone():
    """The gramophone on its cabinet: a walnut box with a record turning on it, the tone arm, and a great flared brass
    horn coming up and out to the left, its bell seen into. 30 x 34; its foot is the middle of the bottom row."""
    c = Cv(30, 34)
    # the cabinet on short legs
    c.part(rows(12, 22, 29, 31), WALNUT, hi='tl', lo='rb')
    c.rect(14, 25, 27, 29, shade(WALNUT.base, 0.2)); c.rect(14, 25, 27, 25, WALNUT.lo)
    c.px(28, 27, BRASS.hi)                                                                  # the crank
    c.rect(29, 26, 29, 28, BRASS.base)
    c.rect(13, 32, 14, 33, WALNUT.lo); c.rect(27, 32, 28, 33, WALNUT.lo)
    c.part(ellipse(21, 21, 7, 2), Mat('#1a1418', hi='#4a4050', lo='#08060a'), hi='t', lo='b')   # the record
    c.px(21, 21, rgb('#c8262e'))
    # the tone arm, up to the horn's throat
    line(c, 26, 20, 22, 14, BRASS.base); line(c, 22, 14, 18, 12, BRASS.lo)
    # the horn: a cone widening up and to the left, its bell open toward us
    for t in range(0, 26):
        u = t / 25
        cx = 18 - u * 10
        cy = 12 - u * 4
        r = 1 + u * u * 8.5
        for a in range(0, 360, 8):
            x = cx + r * math.cos(math.radians(a)) * 0.6
            y = cy + r * math.sin(math.radians(a))
            col = BRASS.hi if a < 160 and a > 60 else BRASS.lo if 200 < a < 330 else BRASS.base
            if t == 25:
                col = GILT.hi if a < 200 else GILT.lo
            c.px(round(x), round(y), col)
    # into the bell: the dark throat
    for y in range(-2, 18):
        for x in range(0, 16):
            d = ((x - 8.2) / 4.3) ** 2 + ((y - 7.8) / 7.4) ** 2
            if d < 1:
                c.px(x, y, mix(rgb('#3a2408'), rgb('#a8801e'), min(1, d * 1.2)))
    for y in range(0, 18):
        c.tint(4, y, rgb('#fff0a0'), 0.4)
    return c


# ══════════ the cashier's cage ══════════

def cage(w, h):
    """The cashier's cage: a mahogany booth against the wall, its roof seen from above, a gilt sign (CASHIER) on its
    frieze; on the left a slate board (the high rollers, chalked up: the page writes the names); on the right a brass
    grille of bars over the window, the cashier behind it among racks of chips in their colours, a brass bell and a
    ledger on the sill. w x h. Returns it, and where (from its top-left) the board's slate and the window are."""
    c = Cv(w, h)
    roof = 6
    c.part(rows(0, 0, w - 1, roof - 1), Mat('#5a2416', hi='#8a3e24', lo='#30100a'), hi='tl', lo='')     # its roof, from above
    for x in range(1, w - 1, 4):
        c.px(x, 2, shade(rgb('#5a2416'), 0.2))
    c.part(rows(0, roof, w - 1, h - 1), MAHOG, hi='tl', lo='rb')
    # the frieze and its sign
    c.rect(0, roof, w - 1, roof, GILT.hi); c.rect(0, roof + 9, w - 1, roof + 9, GILT.base)
    c.rect(1, roof + 1, w - 2, roof + 8, rgb('#2a0e08'))
    tw = tiny_w('CASHIER')
    tiny(c, (w - tw) // 2, roof + 2, 'CASHIER', GILT.hi, shadow=rgb('#120604'))
    # the board, on the left
    bx0, by0, bx1, by1 = 3, roof + 13, w // 2 - 6, h - 20
    c.part(rows(bx0 - 2, by0 - 2, bx1 + 2, by1 + 2), GILT, hi='tl', lo='rb')
    for y in range(by0, by1 + 1):
        for x in range(bx0, bx1 + 1):
            col = rgb('#1e2622') if hsh(x, y, 741) % 7 else rgb('#2a322e')
            if noise(x, y, 5, 742) > 0.5:
                col = tint(col, 0.06)                                         # old chalk rubbed in
            c.px(x, y, col)
    # the window on the right: the room behind (racks of chips), then the bars
    wx0, wy0, wx1, wy1 = w // 2 - 1, roof + 13, w - 4, h - 20
    for y in range(wy0, wy1 + 1):
        for x in range(wx0, wx1 + 1):
            c.px(x, y, rgb('#2a1a14') if (x + y) % 5 else rgb('#24160f'))
    for ry in (wy0 + 4, wy0 + 12):                                            # shelves of chip racks
        c.rect(wx0, ry + 4, wx1, ry + 4, WALNUT.hi)
        for k, x in enumerate(range(wx0 + 1, wx1 - 2, 3)):
            col = rgb(('#e8e4dc', '#c8262e', '#2a8a4a', '#1a1a22', '#6a3ac8', '#e8a020')[(k + ry) % 6])
            c.rect(x, ry, x + 1, ry + 3, col); c.px(x, ry, tint(col, 0.4)); c.px(x + 1, ry + 3, shade(col, 0.4))
    # the arch over the window
    for x in range(wx0, wx1 + 1):
        u = (x - wx0) / (wx1 - wx0)
        top = wy0 + round(4 * (1 - math.sin(u * math.pi)))
        for y in range(wy0 - 1, top):
            c.px(x, y, MAHOG.base)
        c.px(x, top, GILT.base)
    return c, (bx0, by0, bx1 - bx0 + 1, by1 - by0 + 1), (wx0, wy0, wx1 - wx0 + 1, wy1 - wy0 + 1)


def cage_front(w, h, win):
    """What stands in front of the cashier in the cage's window: the brass bars, the sill with its counter, the bell,
    the slot under the grille, the ledger. w x h, the same frame as cage()."""
    c = Cv(w, h)
    wx0, wy0, ww, wh = win
    for x in range(wx0 + 2, wx0 + ww - 1, 5):                                 # the bars (thin: the cashier shows between)
        for y in range(wy0 + 3, wy0 + wh - 4):
            c.px(x, y, BRASS.hi if y % 9 else GILT.hi); c.px(x + 1, y, BRASS.lo)
    c.rect(wx0, wy0 + 10, wx0 + ww - 1, wy0 + 10, BRASS.base)
    sy = wy0 + wh - 4
    c.part(rows(wx0 - 2, sy, wx0 + ww + 1, sy + 3), Mat('#7a3220', hi='#c06a40', lo='#4a1a10'), hi='t', lo='b')   # the sill
    c.rect(wx0 + 8, sy - 3, wx0 + ww - 9, sy - 1, rgb('#0e0806'))             # the slot under the bars
    c.part(ellipse(wx0 + 5, sy - 1, 2.5, 2), BRASS, hi='tl', lo='rb')         # the bell
    c.px(wx0 + 5, sy - 3, BRASS.hi)
    c.part(rows(wx0 + ww - 9, sy - 1, wx0 + ww - 3, sy), Mat('#2a4a2a', hi='#4a7a4a', lo='#142a14'), hi='t', lo='b')   # the ledger
    c.rect(wx0 + ww - 8, sy - 1, wx0 + ww - 4, sy - 1, rgb('#f0e8d4'))
    # lower panelling below the window
    c.part(rows(0, h - 18, w - 1, h - 1), MAHOG, hi='t', lo='b')
    c.rect(0, h - 18, w - 1, h - 18, GILT.base)
    for x0 in range(3, w - 12, 18):
        c.part(rows(x0, h - 15, x0 + 14, h - 4), Mat('#5a2416', hi='#8a3e24', lo='#30100a'), hi='tl', lo='rb')
        c.rect(x0 + 2, h - 13, x0 + 12, h - 6, MAHOG.base)
    return c


# ══════════ the slot machines ══════════

def slot_machine(k):
    """A slot machine from the twenties: a cast front in gilt and enamel (a different colour each), a domed light on top,
    a crest, the reel window with three reels in it (the page draws them turning), the pay table on the glass under it,
    the coin slot, the jackpot window, the payout cup, and the handle down its right side with a red ball. 26 x 52."""
    w, h = 26, 52
    c = Cv(w, h)
    enamel = [Mat('#a81e2e', hi='#e0505a', lo='#5a0a14'), Mat('#1e5a8a', hi='#4a8ac8', lo='#0a2a4a'), Mat('#2a7a3a', hi='#5ab86a', lo='#0e3a1a')][k % 3]
    wood = WALNUT
    # the cabinet's sides and the plinth
    c.part(rows(1, 30, 21, 47), wood, hi='tl', lo='rb')
    c.part(rows(0, 47, 22, 51), wood, hi='t', lo='b')
    c.rect(2, 49, 20, 49, wood.lo)
    # the cast front
    c.part([(6, 6, 16), (7, 4, 18), (8, 3, 19)] + rows(2, 9, 20, 44), GILT, hi='tl', lo='rb')
    c.part(rows(4, 11, 18, 42), enamel, hi='tl', lo='rb')
    # the crest at its top, and the light
    c.part(ellipse(11, 5, 4, 4), GILT, hi='tl', lo='rb')
    c.part(ellipse(11, 2, 3, 2.4), Mat('#f8e8b0', hi='#ffffff', lo='#c8a860'), hi='tl', lo='rb')       # the dome light (lit by the page)
    c.px(10, 1, rgb('#ffffff'))
    # the reel window: three slots, dark until the page draws the reels
    c.part(rows(5, 13, 17, 21), Mat('#f4f0e6', hi='#ffffff', lo='#a8a090'), hi='tl', lo='rb')
    for x in (5, 9, 13):
        c.rect(x + 1, 14, x + 3, 20, rgb('#fbf8f0'))
        c.rect(x + 1, 17, x + 3, 17, rgb('#e8e0d0'))
    c.rect(5, 17, 17, 17, rgb('#c8262e'))                                     # the pay line
    c.rect(4, 12, 18, 12, GILT.lo); c.rect(4, 22, 18, 22, GILT.hi)
    # the pay table on the glass
    c.part(rows(5, 24, 17, 31), Mat('#f0e4c0', hi='#fff8e0', lo='#a89870'), hi='tl', lo='rb')
    for y in (25, 27, 29):
        c.rect(6, y, 9, y, rgb('#c8262e') if y == 25 else rgb('#2a4a8a'))
        c.rect(12, y, 16, y, rgb('#4a3a2a'))
    tiny(c, 7, 24, '7', rgb('#c8262e')) if False else None
    # the coin slot, the jackpot window, the payout cup
    c.rect(9, 33, 13, 33, rgb('#1a1410')); c.rect(9, 34, 13, 34, GILT.hi)
    c.part(rows(6, 36, 16, 38), Mat('#2a1a14', hi='#4a3a2a', lo='#100806'), hi='t', lo='b')
    for x in range(7, 16, 2):
        c.px(x, 37, BRASS.hi)
    c.part([(41, 5, 17), (42, 5, 17), (43, 6, 16)], Mat('#b8bcc8', hi='#eef0f6', lo='#6a6e7a'), hi='t', lo='b')
    c.rect(7, 41, 15, 41, rgb('#2a2a30'))
    # the handle down its right side
    c.part(rows(20, 18, 22, 24), Mat('#b8bcc8', hi='#eef0f6', lo='#6a6e7a'), hi='tl', lo='rb')
    c.part(rows(23, 10, 24, 22), Mat('#b8bcc8', hi='#eef0f6', lo='#6a6e7a'), hi='l', lo='r')
    c.part(ellipse(23.5, 8, 2.4, 2.4), Mat('#d82a2a', hi='#ff7a6a', lo='#7a0a0a'), hi='tl', lo='rb')
    c.px(23, 7, rgb('#ffd0c0'))
    return c


# ══════════ the tables ══════════

RED_NUMS = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}


def roulette_table(w, h):
    """The roulette table: a mahogany rail round green felt, the wheel sunk in its bowl at the left end (the page turns
    it), and the layout printed on the felt: the zero, the numbers in three rows of twelve, red and black, the dozens
    and the even-money boxes along the front. w x h (the top, seen from above, and its skirt). Returns it, the wheel's
    middle and the layout's box (from its top-left)."""
    c = Cv(w, h)
    skirt = 8
    th = h - skirt
    # the skirt and legs
    c.part(rows(3, th - 2, w - 4, h - 1), MAHOG, hi='t', lo='b')
    for x in range(6, w - 6, 14):
        c.rect(x, th + 1, x, h - 2, MAHOG.hi)
    c.rect(3, th + 2, w - 4, th + 2, GILT.base)
    # the top: a rounded slab, the padded rail round it, felt inside
    r = th // 2
    pts = []
    for y in range(th):
        dy = abs(y - (th - 1) / 2)
        inset = r - math.sqrt(max(0, r * r - dy * dy))
        pts.append((y, int(inset), int(w - 1 - inset)))
    c.part(pts, Mat('#4a1a10', hi='#a85030', lo='#2a0a06'), hi='tl', lo='rb')
    inner = []
    for y in range(3, th - 3):
        dy = abs(y - (th - 1) / 2)
        rr = r - 3
        if dy > rr:
            continue
        inset = r - math.sqrt(max(0, rr * rr - dy * dy))
        inner.append((y, int(inset), int(w - 1 - inset)))
    c.part(inner, FELT, hi='tl', lo='rb')
    for (y, x0, x1) in inner:
        for x in range(x0 + 1, x1):
            if hsh(x, y, 751) % 11 == 0:
                c.px(x, y, shade(FELT.base, 0.08))
    # the wheel's bowl at the left end
    wx, wy = r + 3, (th - 1) // 2
    c.part(ellipse(wx, wy, r - 1, (th - 4) / 2), Mat('#5a2a14', hi='#a8603a', lo='#2a0e06'), hi='tl', lo='rb')
    ring_r, ring_ry = r - 4, (th - 10) / 2
    # the well the wheel turns in: only a dark hollow here, a little bigger than the wheel (the page draws the wheel
    # itself, turning, over it: nothing of a second, still wheel to show round its edge)
    for y in range(int(wy - ring_ry - 3), int(wy + ring_ry + 4)):
        for x in range(int(wx - ring_r - 3), int(wx + ring_r + 4)):
            d = ((x + 0.5 - (wx + 0.5)) / (ring_r + 1.5)) ** 2 + ((y + 0.5 - (wy + 0.5)) / (ring_ry + 1.5)) ** 2
            if d <= 1:
                c.px(x, y, rgb('#1a0a06') if d > 0.8 else rgb('#24100a'))
    # the layout: zero, then 12 columns x 3 rows, then the dozens, then the even money
    lx0 = wx + r + 4
    lx1 = w - 8
    ly0 = 4
    ly1 = th - 5
    cw = (lx1 - lx0 - 6) / 12
    rh = (ly1 - ly0 - 6) / 3
    line_col = rgb('#e8e4d4')
    zx1 = lx0 + 5
    for y in range(ly0, ly0 + round(rh * 3) + 1):
        c.px(lx0, y, line_col)
        for x in range(lx0 + 1, zx1):
            c.px(x, y, rgb('#2a9a4a'))
    for i in range(12):
        for j in range(3):
            n = i * 3 + (3 - j)
            x0 = zx1 + round(i * cw)
            x1 = zx1 + round((i + 1) * cw)
            y0 = ly0 + round(j * rh)
            y1 = ly0 + round((j + 1) * rh)
            col = rgb('#b81e26') if n in RED_NUMS else rgb('#1a1418')
            for y in range(y0 + 1, y1):
                for x in range(x0 + 1, x1):
                    c.px(x, y, col)
            c.px(x0 + 1, y0 + 1, tint(col, 0.3))
            for x in range(x0, x1 + 1):
                c.px(x, y0, line_col); c.px(x, y1, line_col)
            for y in range(y0, y1 + 1):
                c.px(x0, y, line_col); c.px(x1, y, line_col)
    # dozens and even money: boxes along the front, outlined
    y0 = ly0 + round(3 * rh) + 1
    y1 = ly1 + 1
    for i in range(3):
        x0 = zx1 + round(i * 4 * cw)
        x1 = zx1 + round((i + 1) * 4 * cw)
        for x in range(x0, x1 + 1):
            c.px(x, y1, line_col)
        for y in range(y0, y1 + 1):
            c.px(x0, y, line_col); c.px(x1, y, line_col)
        for k in range(i + 1):
            c.px(x0 + (x1 - x0) // 2 - i + k * 2, y0 + 2, line_col)
    c.part(ellipse(zx1 + round(5 * cw), y0 + 3, 1.6, 1.2), Mat('#c8262e', hi='#f05a5a', lo='#7a0a0a'), hi='t', lo='b')
    c.part(ellipse(zx1 + round(7 * cw), y0 + 3, 1.6, 1.2), Mat('#1a1418', hi='#4a4048', lo='#000000'), hi='t', lo='b')
    return c, (wx, wy, ring_r, ring_ry), (lx0, ly0, lx1 - lx0, ly1 - ly0)


def bj_table(rx, ry):
    """The blackjack table: a half moon, its straight edge to the dealer, a black leather rail round its curve, green
    felt printed with BLACKJACK PAYS 3 TO 2 in an arc in gold, the five betting circles, the dealer's chip tray in its
    well, the discard holder on the left and the shoe on the right. (2 rx + 1) x (ry + 10). Returns it, and the shoe's
    mouth and each circle's middle (from its top-left)."""
    w, h = 2 * rx + 1, ry + 10
    c = Cv(w, h)
    cx = rx
    # the skirt under the curve: the top's own half moon, dropped by its depth
    sk = []
    for y in range(0, ry + 8):
        yy = min(y, ry)
        hw = rx * math.sqrt(max(0, 1 - (yy / ry) ** 2)) - 1
        if y > ry:
            hw = rx * math.sqrt(max(0, 1 - ((y - 7) / ry) ** 2)) - 1 if y - 7 <= ry else 0
        if hw > 0:
            sk.append((y + 2, int(cx - hw), int(cx + hw)))
    c.part(sk, MAHOG, hi='', lo='b')
    for (y, x0, x1) in sk:
        for x in range(x0, x1 + 1):
            if (x - cx) % 12 == 0:
                c.px(x, y, MAHOG.hi)
    # the top: half an ellipse
    top = []
    for y in range(0, ry + 1):
        hw = rx * math.sqrt(max(0, 1 - (y / ry) ** 2))
        top.append((y, int(cx - hw), int(cx + hw)))
    c.part(top, Mat('#1a1418', hi='#4a4048', lo='#08060a'), hi='tl', lo='rb')        # the leather rail
    felt = []
    for y in range(1, ry - 3):
        hw = (rx - 5) * math.sqrt(max(0, 1 - (y / (ry - 4)) ** 2))
        if hw > 1:
            felt.append((y, int(cx - hw), int(cx + hw)))
    c.part(felt, FELT, hi='t', lo='rb')
    for (y, x0, x1) in felt:
        for x in range(x0 + 1, x1):
            if hsh(x, y, 761) % 11 == 0:
                c.px(x, y, shade(FELT.base, 0.08))
    for y in range(0, ry + 1, 2):                                             # the rail's stitching
        hw = (rx - 2) * math.sqrt(max(0, 1 - (y / (ry - 1)) ** 2)) if y < ry - 1 else 0
        if hw > 2:
            c.px(int(cx - hw), y, rgb('#5a5060')); c.px(int(cx + hw), y, rgb('#5a5060'))
    c.rect(1, 0, w - 2, 0, GILT.base)                                          # brass edge on the dealer's side
    # the arc of gold words, the circles
    for a in range(30, 151, 3):
        x = cx + (rx - 18) * math.cos(math.radians(a)) * -1
        y = (ry - 14) * math.sin(math.radians(a)) * 0.82
        if 60 < a < 120 and a % 6 == 0:
            continue
        c.px(round(x), round(y), GILT.base if a % 6 else GILT.lo)
    circles = []
    for a in (162, 126, 90, 54, 18):
        x = cx + (rx - 11) * math.cos(math.radians(a))
        y = (ry - 9) * math.sin(math.radians(a))
        circles.append((round(x), round(y)))
        for t in range(0, 360, 20):
            c.px(round(x + 3.2 * math.cos(math.radians(t))), round(y + 2.2 * math.sin(math.radians(t))), rgb('#e8e4d4'))
    # the chip tray, sunk in the felt by the dealer
    tx0, tx1 = cx - 16, cx + 16
    c.part(rows(tx0, 2, tx1, 6), Mat('#2a1a14', hi='#4a3a2a', lo='#100806'), hi='t', lo='b')
    for k, x in enumerate(range(tx0 + 1, tx1, 3)):
        col = rgb(('#e8e4dc', '#c8262e', '#2a8a4a', '#1a1a22', '#6a3ac8')[k % 5])
        c.rect(x, 3, x + 1, 5, col); c.px(x, 3, tint(col, 0.4))
    # the discard holder, the shoe
    c.part(rows(cx - 34, 2, cx - 26, 8), Mat('#c8dce0', hi='#ffffff', lo='#7a8a90'), hi='tl', lo='rb')
    c.rect(cx - 33, 4, cx - 27, 7, rgb('#8a1a1e'))
    shoe = Mat('#7a1a1e', hi='#b83a3a', lo='#3a0a0e')
    c.part(rows(cx + 25, 1, cx + 36, 8), shoe, hi='tl', lo='rb')
    c.part(rows(cx + 25, 1, cx + 36, 2), Mat('#1a1418', hi='#4a4048', lo='#000000'), hi='t', lo='b')
    c.rect(cx + 25, 4, cx + 27, 7, rgb('#f4f0e6'))                             # the next card, at its mouth
    c.px(cx + 25, 4, rgb('#c8262e'))
    return c, (cx + 26, 5), circles


def booth(w, h, part='all'):
    """A booth: a U of high-backed velvet banquettes, buttoned, round a little marble table with a green glass lamp on
    it, seen from the front and a little above; open at the front. w x h."""
    c = Cv(w, h)
    back_h = 14
    bw = 11
    if part == 'table':
        return booth_table(c, w, h, back_h, bw)
    # the back (along the top), its velvet face toward us
    c.part(rows(0, 0, w - 1, 3), MAHOG, hi='tl', lo='rb')
    c.part(rows(1, 4, w - 2, back_h), VELVET, hi='tl', lo='rb')
    for y in range(6, back_h, 4):
        for x in range(4 + (y // 4) % 2 * 3, w - 3, 6):
            c.px(x, y, shade(VELVET.base, 0.45)); c.px(x, y - 1, tint(VELVET.base, 0.2))
    # the side banquettes: their seats from above, their tall outer backs
    for side in (0, 1):
        x0 = 0 if side == 0 else w - bw
        x1 = x0 + bw - 1
        bk0, bk1 = (x0, x0 + 3) if side == 0 else (x1 - 3, x1)
        c.part(rows(bk0, 0, bk1, h - 1), MAHOG, hi='tl', lo='rb')
        sx0, sx1 = (bk1 + 1, x1) if side == 0 else (x0, bk0 - 1)
        c.part(rows(sx0, back_h + 1, sx1, h - 6), VELVET, hi='tl', lo='rb')
        for y in range(back_h + 4, h - 7, 5):
            c.px((sx0 + sx1) // 2, y, shade(VELVET.base, 0.45))
        c.part(rows(sx0, h - 5, sx1, h - 1), Mat('#5a0a14', hi='#8a1e2a', lo='#2a0408'), hi='t', lo='b')   # the seat's front
    if part == 'body':
        return c
    return booth_table(c, w, h, back_h, bw)


def booth_table(c, w, h, back_h, bw):
    # the table: a marble top on a brass column
    tx0, tx1 = bw + 3, w - bw - 4
    ty0, ty1 = back_h + 4, h - 12
    c.part(rows(tx0 + (tx1 - tx0) // 2 - 1, ty1, tx0 + (tx1 - tx0) // 2 + 1, h - 3), BRASS, hi='l', lo='r')
    c.part(rows(tx0 + 2, h - 3, tx1 - 2, h - 2), BRASS, hi='t', lo='b')
    tx0, tx1 = tx0 + 3, tx1 - 3
    c.part(rows(tx0, ty0 + 2, tx1, ty1 - 2), Mat('#5a2416', hi='#a8603a', lo='#2a0e08'), hi='tl', lo='rb')
    for y in range(ty0 + 3, ty1 - 2):
        for x in range(tx0 + 1, tx1):
            if noise(x * 0.3, y * 2, 3, 771 + w) > 0.4:
                c.px(x, y, rgb('#4a1c10'))
    c.rect(tx0, ty1 - 1, tx1, ty1 - 1, GILT.base); c.rect(tx0, ty1, tx1, ty1, rgb('#2a0e08'))
    # the lamp: a brass stem, a green glass shade, glowing under it
    lx = (tx0 + tx1) // 2
    c.part(rows(lx, ty0 - 5, lx, ty0 + 2), BRASS, hi='l', lo='r')
    c.part([(ty0 - 8, lx - 1, lx + 1), (ty0 - 7, lx - 3, lx + 3), (ty0 - 6, lx - 4, lx + 4), (ty0 - 5, lx - 4, lx + 4)],
           Mat('#2a8a4a', hi='#7ae0a0', lo='#0e4a22'), hi='t', lo='b')
    c.rect(lx - 3, ty0 - 4, lx + 3, ty0 - 4, rgb('#fff4c8'))
    c.part(ellipse(lx, ty0 + 2, 2.5, 1), BRASS, hi='t', lo='b')
    teacup(c, tx0 + 4, ty1 - 4, '#f4f0e8')
    teacup(c, tx1 - 4, ty0 + 9, '#e8f0f4')
    c.part(rows(tx0 + 3, ty0 + 14, tx0 + 9, ty0 + 17), Mat('#e8e2d0', hi='#ffffff', lo='#a8a090'), hi='tl', lo='rb')   # a deck of cards
    c.rect(tx0 + 3, ty0 + 14, tx0 + 9, ty0 + 14, rgb('#c8262e'))
    return c


def chandelier():
    """A brass chandelier: two tiers of arms with candle bulbs in little glass shades, crystal drops hanging, a crystal
    ball at the foot. 44 x 26; its middle top is where the chain meets it."""
    w, h = 44, 26
    c = Cv(w, h)
    cx = w // 2
    c.part(rows(cx - 1, 0, cx + 1, 18), BRASS, hi='l', lo='r')
    c.part(ellipse(cx, 6, 4, 2.5), BRASS, hi='tl', lo='rb')
    c.part(ellipse(cx, 16, 6, 3), BRASS, hi='tl', lo='rb')
    for k, (r, y) in enumerate(((20, 14), (12, 8))):
        for side in (-1, 1):
            for t in range(0, r + 1):
                x = cx + side * t
                yy = y + 2 - round(2 * math.sin(t / r * math.pi))
                c.px(x, yy, BRASS.hi if t % 3 else BRASS.base); c.px(x, yy + 1, BRASS.lo)
        for side in (-1, 1):
            for j in (r // 2, r):
                x = cx + side * j
                c.part(rows(x - 1, y - 3, x + 1, y + 1), Mat('#fff4d8', hi='#ffffff', lo='#e8c890'), hi='t', lo='b')
                c.px(x, y - 4, rgb('#fff8a0'))
                c.px(x, y + 3, rgb('#e0f0ff')); c.px(x, y + 4, rgb('#a8c8e8'))
    for t in range(-18, 19, 3):                                                  # a swag of crystal drops
        y = 18 + round(3 * math.cos(t / 18 * math.pi / 2))
        c.px(cx + t, y, rgb('#e8f4ff') if t % 2 else rgb('#a8c8e8'))
    c.part(ellipse(cx, 22, 2.5, 3), Mat('#d8ecff', hi='#ffffff', lo='#7aa0c8'), hi='tl', lo='rb')
    return c


def pendant():
    """A lamp over a table: a long flat shade in green cased glass, white inside, brass caps at its ends. 30 x 6."""
    c = Cv(30, 6)
    c.part([(0, 3, 26), (1, 1, 28), (2, 0, 29), (3, 0, 29)], Mat('#1e7a3e', hi='#6ad890', lo='#0a3a1a'), hi='t', lo='b')
    c.rect(1, 4, 28, 4, rgb('#fff4c8')); c.rect(3, 5, 26, 5, rgb('#ffe8a0'))
    c.rect(0, 2, 1, 3, BRASS.base); c.rect(28, 2, 29, 3, BRASS.base)
    return c


def sconce():
    """A wall light: a brass back plate and arm, a tulip of amber glass. 8 x 12."""
    c = Cv(8, 12)
    c.part(rows(3, 4, 4, 11), BRASS, hi='l', lo='r')
    c.part(ellipse(3.5, 10, 2, 1.5), BRASS, hi='t', lo='b')
    c.part([(0, 2, 5), (1, 1, 6), (2, 1, 6), (3, 1, 6), (4, 2, 5)], Mat('#f0a83a', hi='#fff0b0', lo='#a8601a'), hi='tl', lo='rb')
    c.px(3, 0, rgb('#ffffff'))
    return c


def palm():
    """A potted palm in a brass urn. 18 x 34."""
    c = Cv(18, 34)
    c.part([(24, 4, 13), (25, 3, 14)] + rows(4, 26, 13, 31) + [(32, 5, 12), (33, 6, 11)], BRASS, hi='tl', lo='rb')
    c.rect(4, 27, 13, 27, GILT.hi)
    lh = Mat('#3a8a3a', hi='#7acb6a', lo='#1a4a1e')
    for k, (dx, dy) in enumerate(((-8, -14), (8, -15), (-7, -6), (7, -5), (-2, -20), (3, -19), (0, -10))):
        for t in range(0, 12):
            u = t / 11
            x = 9 + dx * u
            y = 24 + dy * u + 5 * u * u * (1 if abs(dx) > 5 else 0.3)
            col = lh.hi if t % 3 == 0 else lh.base
            c.px(round(x), round(y), col)
            if t > 3:
                c.px(round(x + (1 if dx > 0 else -1)), round(y + 1), lh.lo)
                c.px(round(x), round(y - 1), lh.base if t % 2 else lh.hi)
    line(c, 9, 24, 9, 16, rgb('#6a4a2a'))
    return c


# ══════════ the alley ══════════

def dumpster():
    """A dented green dumpster, its lid half open, a bag spilling, rust down its side, on casters. 44 x 30."""
    c = Cv(44, 30)
    g = Mat('#2a5a3a', hi='#4a8a5a', lo='#123020')
    c.part(rows(0, 6, 41, 26), g, hi='tl', lo='rb')
    c.part([(4, 2, 40), (5, 1, 41)], Mat('#1e3a28', hi='#3a6a48', lo='#0a1a10'), hi='t', lo='b')     # the lid's lip
    c.part(rows(1, 0, 40, 3), Mat('#203a2a', hi='#3e6a4e', lo='#0c1c12'), hi='tl', lo='rb')          # the lid, from above
    for x in range(4, 40, 9):
        line(c, x, 7, x, 25, shade(g.base, 0.25)); line(c, x + 1, 7, x + 1, 25, tint(g.base, 0.1))
    for y in range(8, 26):
        for x in range(1, 41):
            if noise(x, y, 4, 781) > 0.55:
                c.px(x, y, mix(c.get(x, y), rgb('#8a4a1a'), 0.55))                   # rust
    c.part(ellipse(30, 14, 3, 2), g, hi='', lo='b')                                  # a dent
    c.rect(14, 15, 26, 18, rgb('#e8e4d4')); tiny(c, 15, 14, 'NO', rgb('#2a2a30')) if False else None
    c.rect(14, 15, 26, 18, rgb('#c8c0a8')); c.rect(15, 16, 25, 17, rgb('#d8d0b8'))   # a faded notice
    for x in (3, 37):
        c.part(ellipse(x + 1, 28, 2, 1.8), IRON, hi='t', lo='b')
    bag = Mat('#1a1a20', hi='#4a4a58', lo='#08080c')
    c.part(ellipse(10, 3, 6, 3.5), bag, hi='tl', lo='rb')                             # a bag on top, the lid up on it
    c.px(10, 0, bag.hi); c.px(8, 1, bag.hi)
    return c


def trash_can(lid=True):
    """A galvanised bin, ribbed, its lid on (or off, leaning). 16 x 22."""
    c = Cv(16, 22)
    zn = Mat('#8a8e96', hi='#c8ccd4', lo='#4a4e56')
    c.part(rows(1, 4, 14, 21), zn, hi='tl', lo='rb')
    for y in (8, 14, 19):
        c.rect(1, y, 14, y, zn.hi); c.rect(1, y + 1, 14, y + 1, zn.lo)
    if lid:
        c.part(ellipse(7.5, 3, 7.5, 2.5), zn, hi='tl', lo='rb')
        c.part(rows(6, 0, 9, 1), zn, hi='t', lo='b')
    else:
        c.part(ellipse(7.5, 4, 6.5, 2), Mat('#2a2a30', hi='#4a4a54', lo='#121216'), hi='', lo='')
        c.rect(3, 3, 6, 4, rgb('#6a5a3a')); c.rect(9, 3, 11, 3, rgb('#e8e4dc'))
    for y in range(5, 21):
        for x in range(1, 15):
            if noise(x, y, 3, 791) > 0.6:
                c.tint(x, y, rgb('#5a4a2a'), 0.35)
    return c


def crates():
    """Two wooden crates stacked (stamped, one with empty bottles showing), 22 x 24."""
    c = Cv(22, 24)
    wd = Mat('#a8784a', hi='#d8a870', lo='#6a4422')
    c.part(rows(0, 11, 21, 23), wd, hi='tl', lo='rb')
    c.part(rows(3, 0, 19, 10), wd, hi='tl', lo='rb')
    for y in (15, 19):
        c.rect(1, y, 20, y, wd.lo)
    c.rect(4, 3, 18, 7, rgb('#3a2a1a'))
    for x in range(5, 18, 3):
        c.rect(x, 2, x + 1, 6, rgb('#3a7a3a')); c.px(x, 1, rgb('#5aa05a'))
    c.rect(6, 12, 15, 13, rgb('#7a4a22')); c.px(6, 12, rgb('#c89860'))           # a stencilled band (worn off) and a hand hole
    c.rect(8, 21, 13, 21, rgb('#3a2414'))
    return c


def door_frames():
    """The steel door, as the page draws it (door.png): three frames side by side, each 30 x 48 (its foot the middle
    of its bottom row): 0 shut, 1 shut with the peephole slid open (two eyes looking out), 2 swung open inward (seen
    on its edge, against the jamb, the warm room behind)."""
    W_, H_ = 30, 48
    c = Cv(W_ * 3, H_)
    steel = Mat('#4a4e56', hi='#7a7e88', lo='#24262c')
    for f in range(3):
        ox = f * W_
        if f < 2:
            c.part(rows(ox + 2, 2, ox + 27, H_ - 1), steel, hi='tl', lo='rb')
            for y in range(4, H_ - 2):
                for x in range(ox + 3, ox + 27):
                    if noise(x, y, 3, 801) > 0.5:
                        c.px(x, y, mix(c.get(x, y), rgb('#6a3a1a'), 0.4))               # rust blooms
            for y in (5, H_ - 5):
                for x in range(ox + 4, ox + 26, 3):
                    c.px(x, y, steel.hi); c.px(x, y + 1, steel.lo)                      # rivets
            c.part(rows(ox + 22, 24, ox + 24, 28), Mat('#8a8e98', hi='#d8dce4', lo='#4a4e56'), hi='tl', lo='rb')  # the handle
            c.rect(ox + 21, 30, ox + 23, 31, rgb('#1a1a20'))                            # the lock
            # the peephole's hatch at eye height
            c.part(rows(ox + 9, 12, ox + 20, 18), Mat('#3a3e46', hi='#6a6e78', lo='#1a1c22'), hi='tl', lo='rb')
            if f == 0:
                c.rect(ox + 11, 14, ox + 18, 16, rgb('#2a2c32')); c.rect(ox + 11, 14, ox + 18, 14, rgb('#5a5e68'))
            else:
                c.rect(ox + 10, 13, ox + 19, 17, rgb('#2a1408'))
                c.rect(ox + 11, 14, ox + 18, 16, rgb('#e8b07a'))                        # a face behind it,
                c.rect(ox + 12, 15, ox + 13, 15, rgb('#1a0a04')); c.rect(ox + 16, 15, ox + 17, 15, rgb('#1a0a04'))   # eyes,
                c.rect(ox + 11, 14, ox + 18, 14, rgb('#3a2010'))                        # the brows, knitted
                c.rect(ox + 9, 11, ox + 20, 11, rgb('#7a7e88'))                         # the hatch slid up
            c.rect(ox + 10, 36, ox + 19, 38, rgb('#c8bc98')); tiny(c, ox + 10, 36, '', rgb('#000000'))
            c.rect(ox + 10, 36, ox + 19, 36, rgb('#e8dcb8'))                            # a brass kick plate's name card (blank)
        else:
            # open: the room's warm light in the doorway, the door's thick edge against the right jamb
            for y in range(2, H_):
                for x in range(ox + 2, ox + 26):
                    c.px(x, y, mix(rgb('#6a3a1e'), rgb('#e8a858'), max(0, 1 - (H_ - y) / 46) * 0.6))
            c.part(rows(ox + 24, 0, ox + 28, H_ - 1), steel, hi='l', lo='r')
            c.rect(ox + 24, 24, ox + 24, 28, rgb('#8a8e98'))
    return c, W_, H_


CAT_TONES = dict(k='#141118', d='#221e28', m='#322c3a', l='#4a4454', h='#6c6480', c='#575164', w='#a29cae', p='#a8606e',
                 P='#e8909e', E='#c8dc40', e='#86a42a', G='#eaff9a', g='#b8e060', x='#08070a', W='#ffffff', f='#f4f0e8', r='#6a1424')
CAT_SIT = [                                           # sitting, facing us: ears up, eyes on you, the tail wrapped round the paws
    '....k.........k.....',
    '...khk.......kmk....',
    '...klpk.....kpmk....',
    '...klppllllmppdk....',
    '...klhlllllmmmdk....',
    '...klWxElllWxEdk....',
    '...klexelllexedk....',
    '.ww.klllcPcmmdk.ww..',
    '..w.kllcdmdcmdk..w..',
    '....kdlcwwcmmdk.....',
    '...kllmcwwcmmmdk....',
    '...klmmmcwcmmmmdk...',
    '..klmmmmcwmmmmmmdk..',
    '..klmmmdmcmmmmmmdk..',
    '..klmmmdmmdmmmmmmdk.',
    '..kkkmmwwmwwmmmmmdk.',
    '.khhkllllllllllllldk',
    '..kddkkkkdddmmmmddk.',
]
CAT_TAIL_UP = [
    '....k.........k.....',
    '...khk.......kmk..k.',
    '...klpk.....kpmk.kmk',
    '...klppllllmppdk.kmk',
    '...klhlllllmmmdk..km',
    '...klWxElllWxEdk..km',
    '...klexelllexedk..km',
    '.ww.klllcPcmmdk.wwkm',
    '..w.kllcdmdcmdk..km.',
    '....kdlcwwcmmdk..km.',
    '...kllmcwwcmmmdk.km.',
    '...klmmmcwcmmmmdkkm.',
    '..klmmmmcwmmmmmmdmk.',
    '..klmmmdmcmmmmmmdk..',
    '..klmmmdmmdmmmmmmdk.',
    '..klmmmwwmwwmmmmmdk.',
    '..klmmmmmmmmmmmmmdk.',
    '...kddkkkkkkkkkkdk..',
]
CAT_LOOK = [r.replace('WxE', 'GWx').replace('exe', 'ggx') for r in CAT_SIT[:7]] + CAT_SIT[7:]
CAT_HISS = [                                          # arched and bristling, side on, ears flat, mouth open on its fangs
    '...............k.k..',
    '..............kmkmk.',
    '..............kmhmk.',
    '.........kkkk..kmmk.',
    '.......kkhhhhkkkmdk.',
    '......khllllllhmmdk.',
    '.....khllllllllmmdk.',
    '..k.khlllllllllmmdk.',
    '.kpkhllllllllmmmmk..',
    'khlllllkmmmmmmmmdk..',
    'klGxllkmmmmmmmmmdk..',
    'kPlllldkmmdkkmmmdk..',
    'kffrrfkkmmdk.kmmdk..',
    '.kfffk.kmmdk.kmmdk..',
    '..kkk..kmmdk.kmmdk..',
    '.......kmmdk.kmmdk..',
    '.......klmdk.klmdk..',
    '.......kkkkk.kkkkk..',
]


def cat_frames():
    """The alley cat on the dumpster's lid (cat.png): four frames, each 20 x 18 (its foot the middle of its bottom row),
    drawn a dot at a time: a black cat lit blue-grey from the top left, a pale tuft on its chest, green-gold eyes with
    slit pupils and a glint, pink in its ears, whiskers. 0 sitting, the tail wrapped round its paws; 1 its tail up and
    flicking; 2 looking round, its eyes shining in the lamplight; 3 arched side on, bristling, hissing."""
    W_, H_ = 20, 18
    c = Cv(W_ * 4, H_)
    tones = {k: rgb(v) for k, v in CAT_TONES.items()}
    for f, art_ in enumerate((CAT_SIT, CAT_TAIL_UP, CAT_LOOK, CAT_HISS)):
        c.ascii(art_, tones, ox=f * W_)
    return c, W_, H_


def lamp():
    """The alley's one lamp, on a gooseneck arm over the door: an enamel shade (green outside, white in) with a bare bulb
    and a wire cage. 22 x 14; the arm comes in from its right."""
    c = Cv(22, 14)
    c.part(rows(12, 0, 21, 1), IRON, hi='t', lo='b')
    line(c, 12, 1, 9, 4, IRON.base)
    c.part([(4, 6, 12), (5, 4, 14), (6, 3, 15), (7, 2, 16), (8, 1, 17)], Mat('#2a5a3a', hi='#5a9a6a', lo='#0e2a18'), hi='t', lo='b')
    c.rect(2, 9, 16, 9, rgb('#f4f0e6'))
    c.part(ellipse(9, 11, 2.5, 2), Mat('#fff8d0', hi='#ffffff', lo='#ffd870'), hi='t', lo='b')
    for x in (7, 9, 11):
        c.px(x, 12, IRON.lo)
    return c
