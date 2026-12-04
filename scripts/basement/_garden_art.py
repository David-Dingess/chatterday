"""The Japanese garden's kit, for scripts/basement/garden.py (a file starting with _ is not a fit-out: the basement script
skips it). Each function returns a canvas of its own (mc.Cv), drawn in the house style: lit from the top left, a lit edge
and a shaded one on every part, texture in the material, the outline put on when it is placed. What changes with the
season (the cherry, the maples, the azaleas) takes the season's name; snow on top of things is laid on when a piece is
placed (garden.py's put), not here.

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here."""
import math
import numpy as np

mc = rgb = mix = shade = tint = Mat = Cv = rows = ellipse = hsh = noise = None
STONE = WOOD = DARKWOOD = VERMILION = CHERRY_BARK = None


def setup(m):
    global mc, rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise
    global STONE, WOOD, DARKWOOD, VERMILION, CHERRY_BARK
    mc = m
    rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise = m.rgb, m.mix, m.shade, m.tint, m.Mat, m.Cv, m.rows, m.ellipse, m.hsh, m.noise
    STONE = Mat('#8e8c86', hi='#bcb9b0', lo='#5e5c58')
    WOOD = Mat('#8a5e3c', hi='#b0805a', lo='#5a3a24')
    DARKWOOD = Mat('#4a3022', hi='#6a4a34', lo='#2a1a12')
    VERMILION = Mat('#c8442c', hi='#ec7050', lo='#8a2618')
    CHERRY_BARK = Mat('#5a3e3a', hi='#82625a', lo='#32221e')


def line(c, x0, y0, x1, y1, col, every=1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(0, int(n) + 1, every):
        c.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), col)


def thick(c, x0, y0, x1, y1, w, mat):
    """A limb or a pole from (x0, y0) to (x1, y1), w across, lit on its left, shaded on its right."""
    n = max(abs(x1 - x0), abs(y1 - y0), 1) * 2
    for i in range(int(n) + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        ww = w[0] + (w[1] - w[0]) * t if isinstance(w, tuple) else w
        h = ww / 2
        for k in range(int(math.floor(-h)), int(math.ceil(h)) + 1):
            if abs(k) > h + 0.01:
                continue
            u = (k + h) / max(1, 2 * h)
            col = mat.hi if u < 0.3 else mat.lo if u > 0.72 else mat.base
            c.px(round(x + k), round(y), col)


def tones(base, k=0.16):
    """Five tones of one colour, darkest first."""
    b = rgb(base) if isinstance(base, str) else base
    return [shade(b, 2.4 * k), shade(b, k), b, tint(b, k), tint(b, 2.2 * k)]


GRANITE = ('#46464a', '#5e5e60', '#78776f', '#94928a', '#b2afa6', '#cfccc2')
MOSS = dict(summer=('#24401e', '#2e5224', '#3c662c', '#4e7c34', '#66943e'),
            spring=('#2a4a20', '#36602a', '#468032', '#5c9a3c', '#7cb44a'),
            fall=('#343e1e', '#445024', '#56642a', '#6a7832', '#82903c'),
            winter=('#2e3a26', '#3a4a2c', '#4a5a34', '#5a6a3c', '#6e7c48'),
            snow=('#b9c8dc', '#d2deec', '#e6eef7', '#f4f8fc', '#ffffff'))


def moss(season):
    return [rgb(c) for c in MOSS.get(season, MOSS['summer'])]


# ── leaves by the season ──
LEAVES = dict(
    cherry=dict(spring=('#b0406a', '#d0648c', '#ea8cb0', '#f8b8d0', '#ffe4ee'),
                summer=('#244a22', '#30602a', '#3e7432', '#52883c', '#6aa04a'),
                fall=('#8a2a16', '#b44a1e', '#d8702a', '#eca23c', '#f6c85a')),
    maple=dict(spring=('#4a6a22', '#668a2e', '#86a83a', '#a6c450', '#c8dc72'),
               summer=('#1e4220', '#28562a', '#346a32', '#46823c', '#5c9a48'),
               fall=('#6a1014', '#9a1c1a', '#c8301e', '#e8562a', '#f6903c')),
    redmaple=dict(spring=('#5a1a24', '#7a2632', '#9a3a40', '#bc5a52', '#d88068'),
                  summer=('#3a141e', '#521c28', '#6a2834', '#843a42', '#a05452'),
                  fall=('#7a1010', '#a8181a', '#d0281e', '#ee4a26', '#ff8a40')),
    pine=dict(summer=('#122a1a', '#1a3a22', '#244c2a', '#305e32', '#40723c')),
    azalea=dict(summer=('#1c3a1c', '#264c24', '#32602c', '#447634', '#5a8c40'),
                fall=('#3a2a1a', '#5a3420', '#7a4a26', '#5a6a2e', '#7a8a3a'),
                winter=('#1a2e1c', '#223a22', '#2c4a2a', '#3a5a32', '#4a6a3a')),
)


def leaves(kind, season):
    t = LEAVES[kind]
    s = season if season in t else 'winter' if season in ('winter', 'snow') and 'winter' in t else 'summer'
    return [rgb(c) for c in t[s]]


def bare(season):
    return season in ('winter', 'snow')


def pad(c, cx, cy, rx, ry, t, seed=1, needles=False, dots=False):
    """A mass of leaves (or a pine's cloud of needles), lit from the top left: a ragged edge, clusters inside it, a dark
    underside. needles: short horizontal strokes; dots: fine leaves picked out one by one (a maple)."""
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            dx, dy = (x - cx) / rx, (y - cy) / ry
            d = dx * dx + dy * dy
            if d > 1 + ((hsh(x, y, seed) & 7) - 4) * 0.03:
                continue
            side = dx * 0.45 + dy * 0.85
            if needles:
                g = ((hsh(x // 3, y, seed + 1) & 15) - 7.5) / 18
            elif dots:
                g = ((hsh(x, y, seed + 1) & 15) - 7.5) / 13
            else:
                g = ((hsh(x // 2, (y + (x // 2) % 2) // 2, seed + 1) & 15) - 7.5) / 20
            v = -side + g
            i = 0 if v < -0.62 else 1 if v < -0.2 else 2 if v < 0.28 else 3 if v < 0.7 else 4
            if d > 0.74 and side > 0.3:
                i = 0
            if needles and dy > 0.45:
                i = min(i, 1)
            c.px(x, y, t[i])


def twigs(c, cx, cy, rx, ry, col, seed, n=10):
    """Bare twigs fanning out inside where a mass of leaves is in summer."""
    for k in range(n):
        a = (hsh(k, 1, seed) % 628) / 100
        r = 0.45 + (hsh(k, 2, seed) % 50) / 100
        x1, y1 = cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r * 0.9 - 1
        line(c, round(cx), round(cy), round(x1), round(y1), col)
        if k % 2 == 0:
            a2 = a + 0.6
            line(c, round(x1), round(y1), round(x1 + math.cos(a2) * 3), round(y1 + math.sin(a2) * 2 - 1), col)




def cherry(season):
    """The cherry tree by the wall: a dark trunk with its bands, forking low into spreading limbs, its head in loose
    rounded masses: in blossom in the spring, deep green in summer, orange and gold in the fall, bare in the winter.
    116 x 84; the foot of its trunk is the middle of the bottom row."""
    c = Cv(116, 84)
    cx, foot = 58, 83
    limbs = [((58, 60), (36, 36), (5, 3)), ((58, 60), (80, 30), (5, 3)), ((58, 62), (58, 24), (4, 2)), ((44, 46), (20, 40), (3, 2)),
             ((74, 42), (98, 40), (3, 2)), ((36, 38), (40, 16), (3, 2)), ((80, 32), (76, 12), (3, 2))]
    masses = [(36, 22, 20, 13), (60, 14, 22, 12), (84, 20, 20, 13), (18, 36, 15, 11), (100, 36, 14, 11), (46, 36, 20, 12),
              (74, 36, 20, 12), (60, 44, 18, 8)]
    thick(c, cx, foot, cx - 1, 58, (8, 6), CHERRY_BARK)
    for k in range(foot - 2, foot + 1):                                        # the roots spreading
        c.rect(cx - 6 - (k - foot + 2), k, cx + 5 + (k - foot + 2), k, CHERRY_BARK.base)
        c.px(cx - 6 - (k - foot + 2), k, CHERRY_BARK.hi)
    for y in range(60, foot - 2, 3):                                           # the bands across the bark
        c.rect(cx - 3, y, cx + 2, y, CHERRY_BARK.lo)
    for (a, b, w) in limbs:
        thick(c, a[0], a[1], b[0], b[1], w, CHERRY_BARK)
    if bare(season):
        for k, (x, y, rx, ry) in enumerate(masses):
            twigs(c, x, y + 2, rx, ry, CHERRY_BARK.lo if k % 2 else CHERRY_BARK.base, 700 + k, 12)
        return c
    t = leaves('cherry', season)
    for k, (x, y, rx, ry) in enumerate(masses):
        pad(c, x, y, rx, ry, t, seed=710 + k)
    if season == 'spring':                                                    # the blossom picked out, and a few fresh leaves
        for k in range(160):
            x, y = 2 + hsh(k, 1, 720) % 112, 2 + hsh(k, 2, 720) % 52
            if c.get(x, y) and c.get(x, y) in t[2:]:
                c.px(x, y, rgb('#fff6fa') if k % 3 else rgb('#7aa84a'))
    elif season == 'fall':
        for k in range(60):
            x, y = 2 + hsh(k, 1, 721) % 112, 2 + hsh(k, 2, 721) % 52
            if c.get(x, y):
                c.px(x, y, rgb('#a8341a') if k % 2 else rgb('#f8d872'))
    return c


def maple(season, red=False, var=0):
    """A Japanese maple: low and wide, its limbs fanning out from a short grey trunk into tiers of fine leaves. Green in
    spring and summer (or the deep red one), scarlet and orange in the fall, bare in winter. 72 x 54; foot bottom middle."""
    c = Cv(72, 54)
    cx, foot = 36, 53
    bark = Mat('#5a5048', hi='#847a6e', lo='#363028')
    thick(c, cx, foot, cx + 1, 38, (5, 4), bark)
    limbs = [((36, 40), (14, 26), (3, 1)), ((36, 40), (58, 24), (3, 1)), ((37, 38), (30, 12), (2, 1)), ((37, 38), (46, 14), (2, 1)),
             ((24, 32), (6, 32), (2, 1)), ((50, 30), (66, 32), (2, 1))]
    tiers = [(16, 26, 15, 8), (56, 24, 15, 8), (36, 14, 18, 8), (8, 33, 8, 5), (64, 33, 8, 5), (36, 28, 16, 7), (24, 18, 10, 6), (48, 18, 10, 6)]
    for (a, b, w) in limbs:
        thick(c, a[0] + var % 3 - 1, a[1], b[0], b[1], w, bark)
    if bare(season):
        for k, (x, y, rx, ry) in enumerate(tiers):
            twigs(c, x, y + 1, rx, ry, bark.lo if k % 2 else bark.base, 730 + k + var * 9, 9)
        return c
    t = leaves('redmaple' if red else 'maple', season)
    for k, (x, y, rx, ry) in enumerate(tiers):
        pad(c, x, y, rx, ry, t, seed=740 + k + var * 11, dots=True)
    if season == 'spring' and not red:                                        # red tips on the new leaves
        for k in range(40):
            x, y = 2 + hsh(k, 1, 750 + var) % 68, 4 + hsh(k, 2, 750 + var) % 32
            if c.get(x, y):
                c.px(x, y, rgb('#c8503a'))
    return c


def pine(var=0):
    """A black pine trained in clouds: a twisting trunk leaning out over the water, its boughs cut back to flat pads of
    dark needles, lit along their tops. Evergreen. 78 x 60; its foot is (24, 59)."""
    c = Cv(78, 60)
    bark = Mat('#4a3a30', hi='#76604e', lo='#281c16')
    pts = [(24, 59), (22, 50), (26, 40), (36, 32), (48, 28), (58, 22)]
    for (a, b) in zip(pts, pts[1:]):
        thick(c, a[0], a[1], b[0], b[1], (7, 5) if a[1] > 45 else (5, 4), bark)
    for y in range(34, 58, 3):                                                # the plates of its bark
        x = 22 + (2 if y < 46 else 0)
        c.px(x + hsh(y, 1, 760) % 4, y, bark.lo)
    for (a, b) in (((30, 36), (12, 24)), ((44, 30), (40, 14)), ((52, 26), (70, 30)), ((26, 46), (10, 42)), ((56, 24), (64, 10))):
        thick(c, a[0], a[1], b[0], b[1], (3, 2), bark)
    t = leaves('pine', 'summer')
    for k, (x, y, rx, ry) in enumerate(((12, 21, 11, 5), (40, 11, 13, 6), (70, 27, 8, 4), (9, 39, 9, 4), (64, 8, 9, 4), (56, 18, 9, 4))):
        pad(c, x, y, rx, ry, t, seed=770 + k + var, needles=True)
    return c


def azalea(season, w=20, h=12, seed=0, flower='#e04a8a'):
    """A clipped azalea: a low rounded mound, dense small leaves; in the spring smothered in flowers."""
    c = Cv(w + 2, h + 2)
    t = leaves('azalea', season)
    pad(c, w / 2 + 0.5, h / 2 + 1, w / 2, h / 2, t, seed=780 + seed, dots=True)
    if season == 'spring':
        f = rgb(flower)
        for k in range(w * h // 3):
            x, y = 1 + hsh(k, 1, 790 + seed) % w, 1 + hsh(k, 2, 790 + seed) % h
            if c.get(x, y) and c.get(x + 1, y) and y < h - 1:
                c.px(x, y, tint(f, 0.4) if k % 4 == 0 else f)
                c.px(x + 1, y, f)
    return c


def lantern():
    """A stone lantern (a kasuga): a hexagonal foot, a post with a ring cut round it, a platform, the fire box with its
    window (dim by day; the page lights it at night), a broad roof with upturned corners and the jewel on top; moss in
    its joints. 17 x 34; foot bottom middle. Returns it and where the window is."""
    c = Cv(17, 34)
    st = Mat(GRANITE[3], hi=GRANITE[5], lo=GRANITE[1])
    mz = rgb('#5a7a3a')
    c.part(rows(2, 29, 14, 33), st, hi='tl', lo='rb')                         # the foot
    c.rect(3, 31, 13, 31, rgb(GRANITE[2]))
    c.part(rows(6, 19, 10, 28), st, hi='l', lo='r')                            # the post
    c.rect(6, 23, 10, 23, st.lo); c.rect(6, 24, 10, 24, st.hi)
    c.part(rows(3, 16, 13, 18), st, hi='t', lo='b')                            # the platform
    c.part(rows(4, 9, 12, 15), st, hi='tl', lo='rb')                           # the fire box
    c.rect(6, 10, 10, 14, rgb('#2a2018'))
    c.rect(7, 11, 9, 14, rgb('#7a5428')); c.px(8, 12, rgb('#a87838'))
    c.part([(8, 1, 15), (7, 2, 14), (6, 3, 13), (5, 5, 11)], st, hi='t', lo='b')   # the roof
    c.px(0, 8, st.base); c.px(16, 8, st.lo); c.px(0, 7, st.hi); c.px(16, 7, st.base)
    c.rect(1, 9, 15, 9, shade(st.lo, 0.2))
    c.part(rows(7, 2, 9, 4), st, hi='tl', lo='rb'); c.px(8, 1, st.hi); c.px(8, 0, st.base)   # the jewel
    for (x, y) in ((3, 32), (12, 30), (6, 27), (10, 20), (4, 17), (12, 8), (3, 8)):
        c.px(x, y, mz)
    return c, (8, 12)


def yukimi():
    """A snow-viewing lantern by the water: a wide umbrella of a roof on three curved legs, a low fire box. 26 x 20; its
    foot is the bottom middle. Returns it and where the window is."""
    c = Cv(26, 20)
    st = Mat(GRANITE[3], hi=GRANITE[5], lo=GRANITE[1])
    for lx, to in ((6, 9), (13, 13), (20, 17)):                               # the legs
        for y in range(12, 20):
            x = round(lx + (to - lx) * (19 - y) / 8 * 0.5)
            c.px(x, y, st.base); c.px(x + 1, y, st.lo)
            if y == 12:
                c.px(x, y, st.hi)
    c.part(rows(9, 8, 17, 12), st, hi='tl', lo='rb')                           # the fire box
    c.rect(11, 9, 15, 11, rgb('#2a2018')); c.rect(12, 9, 14, 11, rgb('#7a5428'))
    c.part([(1, 7, 18), (2, 4, 21), (3, 2, 23), (4, 1, 24), (5, 0, 25), (6, 1, 24), (7, 3, 22)], st, hi='t', lo='b')   # the roof
    c.rect(2, 7, 23, 7, shade(st.lo, 0.2))
    c.part(rows(12, 0, 14, 1), st, hi='tl', lo='rb')
    c.px(4, 4, rgb('#5a7a3a')); c.px(19, 3, rgb('#5a7a3a'))
    return c, (13, 10)


def basin():
    """The stone wash basin (a tsukubai) and what goes with it: a low round stone hollowed to hold water, a bamboo spout
    dripping into it on its two crossed stakes, a bamboo ladle laid across the top, the flat stone one kneels on in front.
    30 x 22; foot bottom middle."""
    c = Cv(30, 22)
    st = Mat(GRANITE[2], hi=GRANITE[4], lo=GRANITE[0])
    c.part(ellipse(15, 15, 9, 6), st, hi='tl', lo='rb')                      # the stone, from above
    c.part(rows(6, 15, 24, 19), st, hi='', lo='b')                             # its side
    c.part(ellipse(15, 15, 9, 6) , st, hi='tl', lo='rb')
    c.part(ellipse(15, 14, 5, 3), Mat('#3a6470', hi='#7aaab0', lo='#22424a'), hi='b', lo='t')   # the water in it
    c.px(13, 13, rgb('#c8e4e8'))
    c.rect(6, 18, 24, 19, st.lo)
    bam = Mat('#9aa04a', hi='#c8c870', lo='#5a6028')
    thick(c, 27, 4, 18, 11, 2, bam)                                            # the spout
    c.px(18, 12, rgb('#a8d0d8')); c.px(18, 13, rgb('#d0ecf0'))
    for x0, x1 in ((24, 29), (29, 24)):                                        # its stakes
        line(c, x0, 2, x1, 13, bam.lo)
    c.px(26, 7, rgb('#2a2018'))
    thick(c, 7, 12, 19, 10, 1, Mat('#c8b070', hi='#e8d498', lo='#8a7440'))      # the ladle's handle, and its cup
    c.part(rows(5, 11, 8, 13), Mat('#c8b070', hi='#e8d498', lo='#8a7440'), hi='tl', lo='rb')
    c.part(rows(9, 19, 21, 21), Mat(GRANITE[3], hi=GRANITE[5], lo=GRANITE[1]), hi='t', lo='b')   # the kneeling stone
    return c


def ema_rack():
    """The rack for the wishing plaques: two posts and a little gabled roof of shingles over three rails, each with its
    row of pegs. 50 x 44; foot bottom middle. The plaques are the page's (they change)."""
    c = Cv(50, 44)
    wd = Mat('#7a5a3a', hi='#a8845a', lo='#4a321e')
    for px_ in (3, 44):
        c.part(rows(px_, 6, px_ + 3, 43), wd, hi='l', lo='r')
    c.part([(0, 21, 28), (1, 17, 32), (2, 13, 36), (3, 9, 40), (4, 5, 44), (5, 2, 47), (6, 0, 49)], Mat('#5a4a3a', hi='#8a7660', lo='#3a2e22'), hi='t', lo='')
    for y in range(1, 7):                                                     # the shingles
        for x in range(0, 50):
            if c.get(x, y) and (x + y * 3) % 5 == 0:
                c.px(x, y, rgb('#3a2e22'))
    c.rect(0, 7, 49, 8, rgb('#2e2218')); c.rect(1, 7, 48, 7, rgb('#6a5440'))   # its eave
    for ry in (14, 24, 34):
        c.part(rows(3, ry, 47, ry + 1), wd, hi='t', lo='b')
        for x in range(7, 44, 5):
            c.px(x, ry + 2, rgb('#2a1a10'))
    c.rect(24, 1, 25, 3, rgb('#c8342a'))                                     # a red tassel at the gable
    return c


def ema_sheet():
    """The plaques the page hangs on the rack, three ways: a pale wood pentagon on a red cord, a few marks of ink, one with a
    little red sun. 3 frames of 8 x 9."""
    c = Cv(24, 9)
    wd = Mat('#e0c08a', hi='#f6e0b0', lo='#a8865a')
    for k in range(3):
        x0 = k * 8
        c.px(x0 + 3, 0, rgb('#c8342a')); c.px(x0 + 4, 0, rgb('#c8342a')); c.px(x0 + 2, 1, rgb('#c8342a')); c.px(x0 + 5, 1, rgb('#c8342a'))
        c.part([(2, x0 + 2, x0 + 5), (3, x0 + 1, x0 + 6)] + rows(x0 + 0, 4, x0 + 7, 8), wd, hi='tl', lo='rb')
        ink = rgb('#2a1a14')
        for i, y in enumerate((5, 6, 7)):
            if (k + i) % 3 != 2:
                c.rect(x0 + 2, y, x0 + 2 + (hsh(k, i, 800) % 3) + 1, y, ink)
        if k == 2:
            c.px(x0 + 5, 5, rgb('#d8302a')); c.px(x0 + 5, 6, rgb('#d8302a'))
    return c


def bell():
    """The gate's bronze bell: a small temple bell, its shoulder lit, a band and bosses round it. 11 x 13 (it hangs from
    the middle of its top row)."""
    c = Cv(11, 13)
    br = Mat('#9a7a3a', hi='#d8b460', lo='#5a4218')
    c.part([(0, 4, 6), (1, 3, 7), (2, 2, 8)] + rows(1, 3, 9, 10) + [(11, 0, 10), (12, 0, 10)], br, hi='tl', lo='rb')
    c.rect(1, 6, 9, 6, br.lo); c.rect(1, 7, 9, 7, br.hi)
    for x in (3, 5, 7):
        c.px(x, 4, br.hi); c.px(x, 9, br.lo)
    c.rect(2, 12, 8, 12, shade(br.lo, 0.3))
    return c


def tube_sheet():
    """The deer-scarer's bamboo tube, swung about its pivot: 7 frames, its open (cut) end on the right, from resting with its
    closed end down on the knocking stone (0) through filling (1-4) to tipped and spilling (5, 6). Each 44 x 28, the pivot
    at (22, 14). Outlined dark so it stands off the grove behind it."""
    angles = (-14, -9, -3, 4, 12, 30, 36)
    FWD, FH = 44, 28
    c = Cv(FWD * len(angles), FH)
    bam = [rgb(x) for x in ('#3e4a16', '#6e7e26', '#a0ac40', '#ccd070', '#f0eaa8')]
    ink = rgb('#1e2410')
    for f, ang in enumerate(angles):
        a = math.radians(ang)
        ca, sa = math.cos(a), math.sin(a)
        ox, oy = f * FWD + 22, 14
        t = Cv(FWD, FH)
        for s10 in range(-180, 171):                                          # along it, from the open end (-18) to the closed (+17)
            s = s10 / 10
            for w10 in range(-30, 31):
                w = w10 / 10
                # the open end is cut at a slant: shorter on the top side
                if s < -17 + (w + 3) * 0.7:
                    continue
                x, y = 22 - s * ca - w * sa, oy - s * sa + w * ca
                u = (w + 3) / 6
                col = bam[4] if u < 0.16 else bam[3] if u < 0.4 else bam[2] if u < 0.72 else bam[1]
                if abs(s - 6) < 0.6 or abs(s + 7) < 0.6:
                    col = bam[1] if u > 0.3 else bam[3]                       # its nodes
                if abs(s - 16.5) < 0.6:
                    col = bam[0]                                              # the closed end
                t.px(round(x), round(y), col)
        # the cut end shows the hollow
        hx, hy = 22 + 17 * ca, oy + 17 * sa
        for k in range(-1, 2):
            t.px(round(hx - k * sa), round(hy + k * ca), bam[0])
        # the dark edge round it
        m = t.a[..., 3] > 0
        edge = np.zeros_like(m)
        edge[1:, :] |= m[:-1, :]; edge[:-1, :] |= m[1:, :]; edge[:, 1:] |= m[:, :-1]; edge[:, :-1] |= m[:, 1:]
        edge &= ~m
        ys, xs = np.nonzero(edge)
        for y, x in zip(ys, xs):
            t.px(int(x), int(y), ink)
        if f >= 5:                                                            # spilling
            for k in range(6):
                t.px(round(hx) - 1 + k % 2, round(hy) + 2 + k, rgb('#d8f0f4') if k % 2 else rgb('#88c0d0'))
        t.rect(21, oy - 1, 23, oy + 1, rgb('#2a2418'))                        # the peg it swings on
        t.px(22, oy, rgb('#6a5a38'))
        c.paste(t, f * FWD, 0)
    return c, (FWD, FH, len(angles))


def rake():
    """The bamboo rake, leaned on its post (the page draws it while nobody has it): a long pale handle and a wooden head
    with its teeth. 9 x 34; its foot bottom middle."""
    c = Cv(9, 34)
    hd = Mat('#c8b07a', hi='#ece0b0', lo='#8a7448')
    thick(c, 6, 0, 3, 30, 2, hd)
    head = Mat('#8a6440', hi='#b08a60', lo='#5a3e24')
    c.part(rows(0, 28, 8, 30), head, hi='t', lo='b')
    for x in range(0, 9, 2):
        c.px(x, 31, head.lo); c.px(x, 32, head.lo)
    c.px(0, 33, head.lo); c.px(8, 33, head.lo)
    return c


def rake_head():
    """The rake as it is drawn through the gravel, seen from above: its head across the stroke, the handle going back.
    15 x 7, the head's middle at (7, 1)."""
    c = Cv(15, 7)
    head = Mat('#8a6440', hi='#b08a60', lo='#5a3e24')
    c.part(rows(0, 0, 14, 2), head, hi='t', lo='b')
    for x in range(1, 15, 3):
        c.px(x, 3, head.lo)
    thick(c, 7, 2, 7, 6, 2, Mat('#c8b07a', hi='#ece0b0', lo='#8a7448'))
    return c


def rake_post():
    """The post the rake leans on, with the smoothing board hung on a peg. 14 x 30; foot bottom middle."""
    c = Cv(14, 30)
    c.part(rows(5, 4, 8, 29), DARKWOOD, hi='l', lo='r')
    c.part(rows(4, 2, 9, 4), DARKWOOD, hi='t', lo='b')
    c.px(9, 9, rgb('#2a1a10')); c.px(10, 9, rgb('#2a1a10'))
    board = Mat('#b08a5a', hi='#d4b080', lo='#7a5a36')
    c.part(rows(9, 10, 13, 23), board, hi='tl', lo='rb')                       # the smoothing board, flat side out
    c.rect(10, 11, 12, 11, board.hi)
    c.rect(10, 22, 12, 22, board.lo)
    return c


def koi_food():
    """A small wooden box of koi food on a stand by the water's edge. 12 x 16; foot bottom middle."""
    c = Cv(12, 16)
    c.part(rows(5, 7, 6, 15), DARKWOOD, hi='l', lo='r')
    box = Mat('#a8784a', hi='#d0a070', lo='#6a4a2a')
    c.part(rows(0, 2, 11, 7), box, hi='tl', lo='rb')
    c.part(rows(1, 3, 10, 4), Mat('#6a4a2a', hi='#7a5a36', lo='#4a321c'), hi='', lo='')
    for x in range(2, 10, 2):
        c.px(x, 3, rgb('#c89a50')); c.px(x + 1, 4, rgb('#a87a3a'))
    c.rect(3, 6, 8, 6, rgb('#d8342a'))
    return c


def bench(w):
    """A plain garden bench of weathered cedar for the shore, seen from in front: a thick plank seat on two stone feet, a
    low back rail. w x 22; foot bottom middle. Whoever sits sits facing us."""
    c = Cv(w, 22)
    wd = Mat('#8a6a4a', hi='#b49470', lo='#5a4430')
    c.part(rows(2, 0, w - 3, 3), wd, hi='t', lo='b')                           # the back rail
    for x in (6, w - 9):
        c.part(rows(x, 3, x + 2, 9), wd, hi='l', lo='r')
    c.part(rows(0, 9, w - 1, 13), wd, hi='t', lo='b')                          # the seat plank, its top seen
    for x in range(4, w - 3, 9):
        c.px(x, 11, wd.lo)
    c.part(rows(1, 14, w - 2, 15), Mat(wd.lo, lo=shade(wd.lo, 0.3)), hi='', lo='b')
    st = Mat(GRANITE[3], hi=GRANITE[5], lo=GRANITE[1])
    for x in (4, w - 11):
        c.part(rows(x, 16, x + 6, 21), st, hi='tl', lo='rb')
    return c


def boulder(w, h, seed=0, mossy=0.0, season='summer'):
    """A rounded garden stone, lit from the top left, a crack or two, moss settled on its top if asked."""
    c = Cv(w, h)
    g = [rgb(x) for x in GRANITE]
    mz = moss(season)
    cx, cy = (w - 1) / 2, h * 0.6
    for y in range(h):
        for x in range(w):
            dx, dy = (x - cx) / (w / 2), (y - cy) / (h * 0.6) if y < cy else (y - cy) / (h * 0.4 + 0.01)
            d = dx * dx + dy * dy + noise(x, y, 4, seed) * 0.12
            if d > 1:
                continue
            side = dx * 0.55 + (y / h - 0.5) * 1.2
            v = -side + noise(x, y, 3, seed + 1) * 0.25
            k = 5 if v > 0.75 else 4 if v > 0.35 else 3 if v > -0.1 else 2 if v > -0.55 else 1
            if d > 0.82 and side > 0.2:
                k = 1
            if y >= h - 2:
                k = min(k, 1)
            col = g[k]
            if hsh(x, y, seed + 9) % 17 == 0:
                col = g[max(0, k - 2)]
            if mossy and y < cy and noise(x, y, 4, seed + 3) > 0.25 - mossy:
                col = mz[min(4, 1 + (k + 1) // 2)]
            c.px(x, y, col)
    return c
