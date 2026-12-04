"""The city park's furniture and kit, for scripts/basement/park.py (a file starting with _ is not a fit-out: the basement
script skips it). Each function returns a canvas of its own (mc.Cv), drawn in the house style: lit from the top left, a
lit edge and a shaded one on every part, texture in the material, the outline put on when it is placed.

The sprite sheets the page moves (ducks, pigeons, the roundabout's top, the seesaw's plank, a swing's seat) are here too:
the page (client/src/basement/park.tsx) knows their cell sizes from the layout (things.sheets).

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here."""
import math

mc = rgb = mix = shade = tint = Mat = Cv = rows = ellipse = hsh = noise = None
IRON = GREENWOOD = STONE = None


def setup(m):
    global mc, rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise, IRON, GREENWOOD, STONE
    mc = m
    rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise = m.rgb, m.mix, m.shade, m.tint, m.Mat, m.Cv, m.rows, m.ellipse, m.hsh, m.noise
    IRON = Mat('#2a3430', hi='#566a62', lo='#141a18')                      # park iron, painted near-black green
    GREENWOOD = Mat('#3f7a4a', hi='#6aa874', lo='#24502e')                 # the benches' slats, park green
    STONE = Mat('#a8a294', hi='#d2ccbc', lo='#76705f')                     # pale sandstone


def line(c, x0, y0, x1, y1, col, every=1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(0, int(n) + 1, every):
        c.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), col)


def thick(c, x0, y0, x1, y1, w, mat):
    """A rod from one point to another, w dots thick, lit along its upper side."""
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(int(n) + 1):
        x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
        for k in range(w):
            col = mat.hi if k == 0 else mat.lo if k == w - 1 else mat.base
            c.px(round(x), round(y) + k, col)


def tones(base, k=0.16):
    b = rgb(base) if isinstance(base, str) else base
    return [shade(b, 2.4 * k), shade(b, k), b, tint(b, k), tint(b, 2.2 * k)]


# ───────────────────────── seats ─────────────────────────

def bench(w=46):
    """A park bench seen from in front and a little above: cast-iron ends with scrolled arms and feet, three green slats
    for the back on their iron, the seat's three slats seen from above, a brass plaque on the middle of the back. w x 26;
    its foot the middle of the bottom row. Whoever sits on it sits facing us, feet at its foot less 3."""
    c = Cv(w, 26)
    g = GREENWOOD
    for y0 in (0, 4, 8):                                                       # the back: three slats
        c.part(rows(3, y0, w - 4, y0 + 2), g, hi='t', lo='b')
        for x in range(6, w - 5, 7):
            c.px(x, y0 + 1, shade(g.base, 0.12))                               # the grain
    for x in (5, w - 6):                                                       # the iron uprights behind the back
        c.rect(x, 0, x, 11, IRON.lo)
    c.part(rows(w // 2 - 3, 4, w // 2 + 2, 6), Mat('#c8a040', hi='#f0d070', lo='#8a6a20'), hi='tl', lo='rb')   # the plaque
    c.px(w // 2 - 1, 5, rgb('#6a4a18')); c.px(w // 2 + 1, 5, rgb('#6a4a18'))
    c.rect(3, 11, w - 4, 12, shade(g.lo, 0.3))                                 # the shadow of the back on the seat
    for k, y0 in enumerate((13, 15, 17)):                                      # the seat: three slats, seen from above
        c.part(rows(1, y0, w - 2, y0 + 1), Mat(tint(g.base, 0.06 * (2 - k)), hi=g.hi, lo=g.lo), hi='t', lo='')
    c.rect(1, 19, w - 2, 19, g.lo)                                             # the seat's front edge
    c.rect(2, 20, w - 3, 20, shade(g.lo, 0.35))
    for x0, d in ((0, 1), (w - 5, -1)):                                        # the iron ends: arm scroll, leg, foot
        c.part(rows(x0, 8, x0 + 4, 10), IRON, hi='t', lo='b')                  # the arm
        c.px(x0 + (4 if d > 0 else 0), 11, IRON.base); c.px(x0 + (4 if d > 0 else 0), 12, IRON.hi)   # its scroll
        c.part(rows(x0 + 1, 11, x0 + 3, 23), IRON, hi='l', lo='r')             # the leg
        c.part(rows(x0, 23, x0 + 4, 25), IRON, hi='t', lo='b')                 # the claw foot
        c.px(x0 + 2, 15, IRON.hi)
    return c


def picnic_table():
    """A picnic table of weathered pine, seen from in front and above. The far bench (its seat's top, its front edge in
    shade, two stout legs), the table top (five planks running along it, each lit along its far edge, knots and a carved
    heart, then the top's front edge face in shade), the A-legs splayed under it with a cross brace, and the near bench
    (its seat's top lit at the back, its front face, its legs). Returns (behind, front): the far bench and the top (people
    on the far bench sit behind the top, facing us) and the near bench (people on it sit with their backs to us, in front
    of the top, behind the bench). 60 x 36, the near bench's feet on the bottom row."""
    wd = Mat('#a88458', hi='#d0aa78', lo='#6e5434')
    old = Mat('#9a7a52', hi='#c49e70', lo='#64492c')
    face = shade(wd.base, 0.3)
    far, near = Cv(60, 36), Cv(60, 36)
    for x in (7, 50):                                                          # the far bench's legs
        far.part(rows(x, 6, x + 2, 11), shade_mat(old, 0.3), hi='l', lo='r')
    far.part(rows(4, 2, 55, 4), old, hi='t', lo='')                            # the far bench: its seat, its front edge
    far.rect(4, 5, 55, 5, shade(old.base, 0.3))
    for x in (12, 46):                                                         # the A-legs under the top, splayed, a brace
        for y in range(24, 33):
            dx = (y - 24) // 3
            far.px(x - dx, y, wd.hi); far.px(x - dx + 1, y, wd.base); far.px(x - dx + 2, y, wd.lo)
            far.px(x + 4 + dx, y, wd.base); far.px(x + 5 + dx, y, wd.lo)
    far.rect(12, 28, 50, 28, shade(wd.base, 0.15)); far.rect(12, 29, 50, 29, shade(wd.lo, 0.2))
    for k, y0 in enumerate((9, 12, 15, 18)):                                   # the top's five planks: lit far edges, joints
        far.part(rows(0, y0, 59, y0 + 2), Mat(tint(wd.base, 0.04 * (3 - k)), hi=wd.hi, lo=wd.base), hi='t', lo='')
        far.rect(0, y0 + 2, 59, y0 + 2, shade(wd.base, 0.16))
    far.part(rows(0, 21, 59, 22), wd, hi='t', lo='')
    for x in range(1, 59):                                                     # a little grain along the planks
        for y in range(10, 22):
            if hsh(x // 5, y, 905) % 9 == 0 and x % 5 == 0:
                far.px(x, y, shade(wd.base, 0.12))
    for k in range(4):
        x, y = 6 + hsh(k, 1, 900) % 46, 10 + hsh(k, 2, 900) % 11
        far.px(x, y, wd.lo); far.px(x + 1, y, shade(wd.lo, 0.2))
    for (dx, dy) in ((0, 0), (2, 0), (-1, 1), (0, 1), (1, 1), (2, 1), (3, 1), (0, 2), (1, 2), (2, 2), (1, 3)):
        far.px(40 + dx, 13 + dy, shade(wd.base, 0.28))                        # a carved heart
    far.rect(0, 23, 59, 24, face); far.rect(0, 25, 59, 25, shade(face, 0.25))   # the top's front edge, in shade
    near.part(rows(2, 27, 57, 29), old, hi='t', lo='')                         # the near bench: its seat, lit at the back
    near.rect(3, 27, 56, 27, tint(old.hi, 0.1))
    near.rect(2, 30, 57, 31, shade(old.base, 0.3))
    for x in (7, 50):
        near.part(rows(x, 32, x + 2, 35), shade_mat(old, 0.3), hi='l', lo='r')
    return far, near


def shade_mat(m, k=0.22):
    return Mat(shade(m.base, k), hi=shade(m.hi, k), lo=shade(m.lo, k))


# ───────────────────────── lamps, bins, the drinking fountain, the noticeboard ─────────────────────────

def lamp(tall=60):
    """An old park lamp: a fluted iron post on a stepped plinth, a ladder bar across near the top, and a four-paned
    lantern under a pointed cap, its glass warm. Returns it and where the glass's middle is (from its top-left)."""
    c = Cv(17, tall)
    cx = 8
    c.part(rows(4, tall - 6, 12, tall - 1), IRON, hi='tl', lo='rb')            # the plinth
    c.part(rows(5, tall - 10, 11, tall - 7), IRON, hi='tl', lo='rb')
    c.rect(4, tall - 4, 12, tall - 4, IRON.lo)
    c.part(rows(cx - 1, 20, cx + 1, tall - 11), IRON, hi='l', lo='r')         # the post, fluted
    for y in range(22, tall - 11, 4):
        c.px(cx, y, IRON.base)
    c.part(rows(cx - 2, tall - 20, cx + 2, tall - 17), IRON, hi='tl', lo='rb')  # a collar part way up
    c.part(rows(cx - 6, 22, cx + 6, 23), IRON, hi='t', lo='b')                 # the ladder bar
    c.px(cx - 6, 24, IRON.base); c.px(cx + 6, 24, IRON.base)
    glass = [rgb(x) for x in ('#d8a850', '#f2d088', '#fff0c0', '#fffbe8')]
    for y in range(8, 18):                                                     # the lantern: four panes, wider at the top
        half = 5 - (y - 8) * 0.22
        for x in range(int(round(cx - half)), int(round(cx + half)) + 1):
            u = (x - cx) / max(1, half)
            k = 3 if u < -0.2 and y < 13 else 2 if u < 0.35 else 1 if u < 0.75 else 0
            if x == cx:
                k = 0                                                          # the frame between the panes
            c.px(x, y, glass[k])
    c.rect(cx - 5, 8, cx + 5, 8, IRON.base); c.rect(cx - 4, 18, cx + 4, 19, IRON.base)
    c.part([(3, cx - 1, cx + 1), (4, cx - 3, cx + 3), (5, cx - 5, cx + 5), (6, cx - 6, cx + 6), (7, cx - 6, cx + 6)], IRON, hi='t', lo='b')   # the cap
    c.rect(cx, 0, cx, 2, IRON.hi); c.px(cx, 1, IRON.base)
    c.glass = (cx, 13)
    return c


def bin_():
    """A park litter bin: a green slatted drum on its post, a lid with a hole, a band round it."""
    c = Cv(13, 20)
    g = Mat('#2e5e3a', hi='#5a9064', lo='#173a20')
    c.part(rows(1, 3, 11, 15), g, hi='l', lo='r')
    for x in range(2, 11, 2):
        c.rect(x, 4, x, 14, shade(g.base, 0.18))                               # the slats
    c.part(rows(1, 8, 11, 9), Mat('#c8a040', hi='#f0d070', lo='#8a6a20'), hi='t', lo='b')    # a brass band
    c.part([(0, 2, 10), (1, 1, 11), (2, 0, 12)], IRON, hi='t', lo='b')         # the lid
    c.rect(4, 1, 8, 1, rgb('#0a0c0c'))                                         # its hole
    c.part(rows(5, 16, 7, 19), IRON, hi='l', lo='r')                           # the post
    return c


def drinking_fountain():
    """A drinking fountain: a fluted stone pedestal, a bronze bowl on top with its spout, a step for the small ones."""
    c = Cv(16, 24)
    st = STONE
    c.part(rows(1, 20, 14, 23), st, hi='tl', lo='rb')                          # the step
    c.part(rows(4, 8, 11, 19), st, hi='l', lo='r')                             # the pedestal
    for x in (6, 9):
        c.rect(x, 9, x, 18, shade(st.base, 0.15))
    bronze = Mat('#7a6a3a', hi='#c8b060', lo='#4a3a18')
    c.part(ellipse(7.5, 6, 7, 3), bronze, hi='t', lo='b')                      # the bowl
    c.part(ellipse(7.5, 5.5, 5, 1.6), Mat('#3a6a7a', hi='#9ad0dc', lo='#1e3a44'), hi='b', lo='t')
    c.rect(7, 2, 8, 4, bronze.base); c.px(7, 2, bronze.hi)                     # the spout
    c.px(8, 1, rgb('#bfe4ec'))
    return c


def noticeboard():
    """The park's noticeboard: two oak posts, a little shingled roof, a green-painted frame round a cork face with notices
    pinned all over it (white, yellow, pink and blue). 40 x 46."""
    c = Cv(40, 46)
    oak = Mat('#6a4a2e', hi='#8e6a46', lo='#3e2a1a')
    for px_ in (4, 33):
        c.part(rows(px_, 12, px_ + 2, 45), oak, hi='l', lo='r')
    c.part(rows(3, 9, 36, 33), Mat('#2e5e3a', hi='#5a9064', lo='#173a20'), hi='tl', lo='rb')   # the frame
    cork = [rgb(x) for x in ('#a8784a', '#b8885a', '#c89a68')]
    for y in range(12, 31):
        for x in range(6, 34):
            c.px(x, y, cork[hsh(x, y, 910) % 3])
    papers = ((7, 13, 9, 8, '#f4f1e6'), (17, 13, 8, 10, '#f6e27a'), (26, 14, 7, 7, '#f4b8c8'), (8, 22, 7, 8, '#bcd6f0'),
              (16, 24, 9, 6, '#f4f1e6'), (26, 22, 7, 8, '#f4f1e6'))
    for (x, y, w, h, col) in papers:
        p = Mat(col, hi=tint(rgb(col), 0.5), lo=shade(rgb(col), 0.2))
        c.part(rows(x, y, x + w - 1, y + h - 1), p, hi='tl', lo='rb')
        for yy in range(y + 2, y + h - 1, 2):
            c.rect(x + 1, yy, x + w - 2 - (yy * 3) % 3, yy, shade(rgb(col), 0.45))   # lines of writing
        c.px(x + w // 2, y, rgb('#d8342a'))                                    # a pin
    shingle = Mat('#5a3a2a', hi='#8a5a40', lo='#3a2418')
    c.part([(0, 12, 27), (1, 9, 30), (2, 6, 33), (3, 3, 36), (4, 1, 38), (5, 0, 39), (6, 0, 39), (7, 0, 39)], shingle, hi='t', lo='b')
    for y in (3, 5, 7):
        for x in range(1 + (y % 2) * 2, 39, 4):
            c.px(x, y, shingle.lo)
    # (no PARK under it: the letters hung in the air below the frame and ran into a post, 2026-11-24; the gates say it)
    return c


# ───────────────────────── the hot-dog cart ─────────────────────────

def cart(season):
    """The hot-dog and lemonade cart: a steel cart on two spoked wheels and a stand, a red and white striped umbrella on
    its pole (furled in the cold), the vendor in his paper hat behind it, the grill's lid, mustard and ketchup, a glass jar
    of lemonade with lemons floating in it, a menu board on the front: HOT DOGS / LEMONADE. Returns it (70 x 80)."""
    cold = season in ('winter', 'snow')
    c = Cv(70, 80)
    steel = Mat('#c3c7cc', hi='#eef0f3', lo='#7f848b')
    red = Mat('#c8302a', hi='#ec6050', lo='#8a1c18')
    # the umbrella's pole
    c.part(rows(34, 6, 35, 46), Mat('#d8d8dc', hi='#ffffff', lo='#8a8a92'), hi='l', lo='r')
    # the vendor, behind the cart: shoulders in a striped shirt, his face, a paper hat
    skin = Mat('#e8b090', hi='#f8d0b0', lo='#b07858')
    c.part(rows(46, 34, 61, 44), Mat('#f4f1e6', hi='#ffffff', lo='#b8b2a2'), hi='tl', lo='rb')
    for x in range(47, 61, 3):
        c.rect(x, 35, x, 44, rgb('#c8302a'))
    c.part(rows(50, 24, 57, 33), skin, hi='tl', lo='rb')
    c.px(52, 28, rgb('#2a1a14')); c.px(55, 28, rgb('#2a1a14'))                 # his eyes
    c.rect(52, 31, 55, 31, rgb('#8a4a3a'))                                     # a smile, a moustache over it
    c.rect(51, 30, 56, 30, rgb('#4a2a1a'))
    c.part([(19, 50, 57), (20, 49, 58), (21, 49, 58), (22, 49, 58), (23, 49, 58)], Mat('#f8f8f4', hi='#ffffff', lo='#c8c8c0'), hi='t', lo='b')   # the paper hat
    c.rect(49, 22, 58, 22, rgb('#c8302a'))
    # the cart: its top (the grill lid, condiments, the jar), its front panel, the wheels
    c.part(rows(4, 42, 65, 47), steel, hi='t', lo='')                         # the top, seen from above
    c.part(rows(8, 40, 26, 44), Mat('#9aa0a8', hi='#dfe3e8', lo='#5f646b'), hi='tl', lo='rb')   # the grill's lid
    c.rect(16, 39, 18, 39, rgb('#2a2a30'))
    for (x, col) in ((30, '#f2c230'), (33, '#c8302a')):                        # mustard, ketchup
        c.part(rows(x, 34, x + 2, 41), Mat(col, hi=tint(rgb(col), 0.4), lo=shade(rgb(col), 0.3)), hi='l', lo='r')
        c.px(x + 1, 33, rgb(col))
    jar = Mat('#f6e27a', hi='#fffbd0', lo='#c8a830')
    c.part(rows(38, 27, 46, 41), jar, hi='l', lo='r')                         # the lemonade, in its jar
    c.rect(38, 27, 46, 28, rgb('#e8eef2')); c.rect(39, 26, 45, 26, rgb('#9aa0a8'))
    for (x, y) in ((40, 31), (43, 35), (41, 38)):
        c.rect(x, y, x + 1, y + 1, rgb('#f2d020')); c.px(x, y, rgb('#fff6a0'))
    c.rect(44, 40, 46, 41, rgb('#9aa0a8')); c.px(46, 42, rgb('#7f848b'))      # its tap
    c.part(rows(3, 48, 66, 66), red, hi='t', lo='rb')                         # the front panel
    c.rect(3, 48, 66, 48, steel.hi); c.rect(3, 49, 66, 49, steel.base)
    # the menu board, deep enough for a dot of board clear round both lines (they ran into its edges and each other,
    # 2026-11-24)
    c.part(rows(8, 50, 61, 64), Mat('#f4f1e6', hi='#ffffff', lo='#c8c2b0'), hi='tl', lo='rb')
    mc.sign(c, 35 - mc.sign_width('HOT DOGS') // 2, 52, 'HOT DOGS', 1, rgb('#c8302a'))
    lem = 'LEMONADE'
    # (a second line, small: drawn dot by dot so it fits)
    tiny = {'L': ['10', '10', '11'], 'E': ['11', '11', '11'], 'M': ['111', '111', '101'], 'O': ['11', '11', '11'], 'N': ['11', '11', '11'],
            'A': ['11', '11', '11'], 'D': ['11', '11', '11']}
    x = 35 - (sum(len(tiny[ch][0]) + 1 for ch in lem) - 1) // 2
    for ch in lem:
        g = tiny[ch]
        for r, ln in enumerate(g):
            for i, b in enumerate(ln):
                if b == '1':
                    c.px(x + i, 60 + r, rgb('#c89010'))
        x += len(g[0]) + 1
    c.rect(4, 65, 65, 66, shade(red.lo, 0.2))
    for wx in (14, 56):                                                        # the wheels: spoked, in steel rims
        c.part(ellipse(wx, 69, 8, 8), Mat('#2a2a30', hi='#5a5a66', lo='#121216'), hi='t', lo='b')
        c.part(ellipse(wx, 69, 5.5, 5.5), Mat('#d8d8dc', hi='#ffffff', lo='#8a8a92'), hi='tl', lo='rb')
        for a in range(0, 360, 45):
            c.px(round(wx + 4 * math.cos(math.radians(a))), round(69 + 4 * math.sin(math.radians(a))), rgb('#5a5a66'))
        c.rect(wx - 1, 68, wx + 1, 70, rgb('#3a3a42'))
    c.part(rows(33, 66, 36, 77), steel, hi='l', lo='r')                       # the stand at the middle
    c.rect(31, 77, 38, 78, steel.lo)
    # the umbrella: red and white panels from the crown, seen from below and in front; furled in the cold
    if cold:
        for y in range(4, 26):
            half = 1 + (y - 4) * 0.12
            for x in range(int(round(34.5 - half)), int(round(34.5 + half)) + 1):
                c.px(x, y, red.base if (y // 3) % 2 else rgb('#f4f1e6'))
        c.rect(33, 14, 36, 15, red.lo)                                         # its strap
        c.px(34, 3, steel.hi)
    else:
        for y in range(0, 22):
            t = y / 21
            half = 3 + 31 * math.sin(t * math.pi / 2) ** 0.8
            for x in range(int(round(34.5 - half)), int(round(34.5 + half)) + 1):
                ang = math.atan2(max(0.5, y + 4), x - 34.5)
                panel = int(ang / (math.pi / 8)) % 2
                col = red.base if panel else rgb('#f4f1e6')
                u = (x - 34.5) / half
                if u < -0.5 and y < 14:
                    col = tint(col, 0.15)
                elif u > 0.55:
                    col = shade(col, 0.18)
                if y > 17:
                    col = shade(col, 0.1)
                c.px(x, y, col)
        for x in range(1, 69):                                                 # the scalloped valance round its rim
            d = (x % 6)
            for yy in range(22, 24 + (1 if 1 < d < 5 else 0)):
                c.px(x, yy, red.base if (x // 6) % 2 else rgb('#f4f1e6'))
            c.px(x, 22, shade(c.get(x, 22) or red.base, 0.1))
        c.px(34, 0, rgb('#ffffff')); c.px(35, 0, steel.base)
    return c


# ───────────────────────── the kite stand, the flagpole ─────────────────────────

def kite_stand():
    """The kites' stand on the big lawn: a painted wooden rack (two posts, a cross bar with pegs the kites hang on, a box
    of spools at its foot) under a sign, KITES. The kites on it are the page's (taken ones are gone). 46 x 50; pegs at
    KITE_PEGS from its top-left."""
    c = Cv(46, 50)
    wd = Mat('#3a7aa8', hi='#6aaad0', lo='#1e4a70')                            # painted sky blue
    for px_ in (3, 40):
        c.part(rows(px_, 6, px_ + 2, 49), wd, hi='l', lo='r')
    c.part(rows(1, 3, 44, 11), Mat('#f4f1e6', hi='#ffffff', lo='#bdb9ab'), hi='tl', lo='rb')    # the sign
    mc.sign(c, 23 - mc.sign_width('KITES') // 2, 4, 'KITES', 1, rgb('#c8302a'))
    c.part(rows(2, 16, 43, 18), wd, hi='t', lo='b')                            # the bar the kites hang from
    for x in KITE_PEG_XS:
        c.rect(x, 19, x, 20, rgb('#2a2a30'))
    box = Mat('#a8784a', hi='#d0a070', lo='#6e4a2a')                           # the box of spools at the foot
    c.part(rows(8, 40, 37, 49), box, hi='tl', lo='rb')
    c.rect(9, 44, 36, 44, box.lo)
    for k, x in enumerate(range(11, 36, 6)):
        col = rgb(('#c8302a', '#2f62d8', '#f2c230', '#3aa84a', '#f06aa8')[k % 5])
        c.part(ellipse(x + 1.5, 39, 2.5, 1.6), Mat('#e8d8b0', hi='#fff6e0', lo='#a89870'), hi='t', lo='b')
        c.px(x + 1, 38, col); c.px(x + 2, 39, col)
    return c


KITE_PEG_XS = (9, 18, 27, 36)
KITE_PEG_Y = 20


def flagpole(tall=76):
    """A white flagpole on a stone plinth, a gilt ball on top and the halyard down its side (the flag is the page's).
    Returns it and the top of the flag's hoist (from its top-left)."""
    c = Cv(14, tall)
    c.part(rows(1, tall - 8, 12, tall - 1), STONE, hi='tl', lo='rb')
    c.part(rows(3, tall - 11, 10, tall - 9), STONE, hi='tl', lo='rb')
    c.part(rows(6, 4, 7, tall - 12), Mat('#f4f4f0', hi='#ffffff', lo='#a8a8a2'), hi='l', lo='r')
    c.part(ellipse(6.5, 2, 2.2, 2.2), Mat('#e8b830', hi='#fff0a0', lo='#9a7010'), hi='tl', lo='rb')
    for y in range(6, tall - 14):
        if y % 3:
            c.px(8, y, rgb('#8a8a92'))
    c.rect(8, tall - 22, 9, tall - 21, rgb('#5a5a62'))                         # the cleat
    c.hoist = (8, 6)
    return c


# ───────────────────────── the fountain ─────────────────────────

def fountain_column(season):
    """The fountain's middle: a stone pedestal rising out of the basin, a wide lower bowl, a slimmer stem, an upper bowl
    and a pineapple finial; water sheeting off the bowls' lips (still in the cold: icicles instead). 40 x 54; its foot
    the middle of the bottom row (the water's line)."""
    cold = season in ('winter', 'snow')
    c = Cv(40, 54)
    st = Mat('#b0a898', hi='#dcd6c6', lo='#7a7262')
    cx = 20
    c.part(rows(cx - 5, 34, cx + 5, 53), st, hi='l', lo='r')                   # the pedestal
    c.rect(cx - 6, 50, cx + 6, 53, st.lo)
    c.part(rows(cx - 7, 46, cx + 7, 49), st, hi='tl', lo='rb')                 # its collar
    c.part(ellipse(cx, 31, 18, 5), st, hi='t', lo='b')                         # the lower bowl: its rim seen from above
    c.part(ellipse(cx, 30.5, 15, 3.4), Mat('#5a8aa0', hi='#a8d4e0', lo='#2e5a6e') if not cold else Mat('#c8dce8', hi='#f4faff', lo='#8aa4b8'), hi='b', lo='t')
    for y in range(34, 40):                                                    # its underside, curving in
        half = 17 - (y - 34) * 1.9
        for x in range(int(round(cx - half)), int(round(cx + half)) + 1):
            u = (x - cx) / max(1, half)
            c.px(x, y, st.hi if u < -0.55 else st.lo if u > 0.4 else st.base)
    c.part(rows(cx - 2, 16, cx + 2, 29), st, hi='l', lo='r')                   # the stem
    c.part(ellipse(cx, 15, 9, 3), st, hi='t', lo='b')                          # the upper bowl
    c.part(ellipse(cx, 14.5, 7, 1.8), Mat('#5a8aa0', hi='#a8d4e0', lo='#2e5a6e') if not cold else Mat('#c8dce8', hi='#f4faff', lo='#8aa4b8'), hi='b', lo='t')
    for y in range(17, 21):
        half = 8 - (y - 17) * 1.6
        for x in range(int(round(cx - half)), int(round(cx + half)) + 1):
            u = (x - cx) / max(1, half)
            c.px(x, y, st.hi if u < -0.5 else st.lo if u > 0.4 else st.base)
    c.part(ellipse(cx, 8, 3, 4), Mat('#b8a868', hi='#e8d8a0', lo='#7a6a38'), hi='tl', lo='rb')   # the pineapple
    for y in range(6, 11, 2):
        c.px(cx - 1, y, rgb('#7a6a38')); c.px(cx + 1, y + 1, rgb('#7a6a38'))
    for k in range(5):
        c.px(cx - 2 + k, 3 - (1 if k in (1, 3) else 0) - (2 if k == 2 else 0), rgb('#6a8a4a'))
    c.px(cx, 2, rgb('#8aaa5a'))
    if cold:
        for x in range(cx - 16, cx + 17, 3):                                   # icicles off the lower bowl's lip
            for k in range(1 + hsh(x, 1, 920) % 3):
                c.px(x, 36 + k, rgb('#e8f2fa') if k == 0 else rgb('#b8cce0'))
        for x in range(cx - 8, cx + 9, 3):
            c.px(x, 18, rgb('#e8f2fa')); c.px(x, 19, rgb('#b8cce0'))
    return c


# ───────────────────────── the pond's things ─────────────────────────

def reeds(seed=0, tall=16, cattails=True):
    """A clump of reeds: blades of different heights leaning a little, lighter at their tips, two or three cattails on
    stalks. Turned by the season by the caller (S.wither)."""
    c = Cv(15, tall + 4)
    g = [rgb(x) for x in ('#24502a', '#356a34', '#4a8a40', '#6aa850', '#94c46a')]
    for k in range(9):
        lean = (hsh(k, seed, 930) % 9 - 4) * 0.4
        L = tall * (0.55 + (hsh(k, seed, 931) % 45) / 100)
        x0 = 3 + (k * 9) // 8
        for i in range(int(L)):
            t = i / L
            x = x0 + round(lean * t * t * 2)
            c.px(x, tall + 3 - i, g[min(4, 1 + int(t * 3.4))] if k % 3 else g[min(3, int(t * 3))])
    if cattails:
        for k in range(2 + seed % 2):
            x = 4 + hsh(k, seed, 932) % 7
            top = 1 + hsh(k, seed, 933) % 4
            for y in range(top + 5, tall + 2):
                c.px(x, y, g[2])
            c.part(rows(x - 1, top, x + 1, top + 4), Mat('#6a3e22', hi='#9a6a40', lo='#3e2210'), hi='l', lo='r')
            c.px(x, top - 1, g[3])
    return c


def duck_house():
    """A little duck house on a post: a red-roofed box with a round door and a ramp down to the water."""
    c = Cv(20, 26)
    wd = Mat('#c8a878', hi='#ecd0a0', lo='#8a7048')
    c.part(rows(9, 16, 11, 25), Mat('#6a4a30', hi='#8a6a48', lo='#3e2a1a'), hi='l', lo='r')   # the post
    c.part(rows(3, 7, 16, 16), wd, hi='tl', lo='rb')                          # the box
    c.part(ellipse(9.5, 12.5, 2.5, 3), Mat('#2a1a10', hi='#4a3020', lo='#140a04'), hi='t', lo='b')   # the door
    roof = Mat('#b8342a', hi='#e8604a', lo='#7a1c14')
    c.part([(1, 9, 10), (2, 7, 12), (3, 5, 14), (4, 3, 16), (5, 1, 18), (6, 0, 19), (7, 0, 19)], roof, hi='tl', lo='rb')
    for k in range(8):                                                         # the ramp, slatted
        c.px(12 + k, 16 + k, wd.lo); c.px(13 + k, 16 + k, wd.base)
    return c


def willow(season, var=0):
    """A weeping willow on the island: a short leaning trunk, its limbs arching out and the long strands hanging down in
    curtains, lit on the left. Green in spring and summer (fresh yellow-green in spring), yellow in the fall, bare golden
    twigs in the cold. 84 x 80; the foot of its trunk the middle of the bottom row."""
    c = Cv(84, 80)
    fine = Cv(84, 80)
    cx, foot = 42, 79
    bark = mc.BARK
    for y in range(44, foot + 1):                                              # the trunk, leaning a little
        k = foot - y
        half = 3.5 + (1.5 if k < 3 else 0)
        mid = cx + (foot - y) * 0.08
        for x in range(int(round(mid - half)), int(round(mid + half)) + 1):
            u = (x - mid + half) / (2 * half)
            col = bark[2] if u < 0.25 else bark[0] if u > 0.7 else bark[1]
            if hsh(x, y // 3, 940) % 5 == 0:
                col = bark[0]
            c.px(x, y, col)
    pal = dict(summer=('#24502a', '#356a34', '#4a8a40', '#6aa850', '#94c46a'), spring=('#3a6a2a', '#5a8a30', '#7aaa3a', '#a0c850', '#c8e070'),
               fall=('#7a6a1a', '#9a8a20', '#c0a828', '#dcc440', '#f0dc70'))
    cold = season in ('winter', 'snow')
    leaf = [rgb(x) for x in pal.get(season, pal['summer'])]
    twig = [rgb(x) for x in ('#6a5a2a', '#8a7a3a', '#a89448')]
    # the limbs, arching out from the top of the trunk
    tops = []
    for k, (ang, ln) in enumerate(((-2.5, 26), (-2.1, 30), (-1.7, 24), (-1.3, 28), (-0.9, 30), (-0.55, 24))):
        x, y = cx + 0.5, 46.0
        for i in range(ln):
            a = ang + i * 0.03 * (1 if ang < -1.57 else -1)
            x += math.cos(a); y += math.sin(a) * 0.9
            c.px(round(x), round(y), bark[1] if i < ln * 0.6 else bark[2])
            if i < ln * 0.4:
                c.px(round(x), round(y) + 1, bark[0])
        tops.append((x, y))
    # the strands: hanging curtains from along the crown
    for s in range(70):
        x0 = 6 + hsh(s, var, 941) % 72
        dxc = (x0 - cx) / 38
        y0 = 8 + abs(dxc) ** 1.6 * 16 + hsh(s, var, 942) % 6
        ln = 34 + hsh(s, var, 943) % 24 - abs(dxc) * 10
        sway = ((hsh(s, var, 944) % 5) - 2) * 0.05
        for i in range(int(ln)):
            x = x0 + dxc * i * 0.18 + sway * i
            y = y0 + i
            if y >= foot - 4:
                break
            xi, yi = round(x), round(y)
            if cold:
                if i % 2 == 0:
                    fine.px(xi, yi, twig[(s + i // 6) % 3])
                continue
            side = dxc * 0.6 + (i / ln) * 0.5
            k = 4 if side < -0.35 else 3 if side < 0.05 else 2 if side < 0.4 else 1
            if (i + s) % 5 == 0:
                k = max(0, k - 1)
            c.px(xi, yi, leaf[k])
            if i % 3 == 0:
                c.px(xi + 1, yi, leaf[max(0, k - 1)])
    if not cold:
        # the crown's mass over the strands' tops
        for k, (dx, dy, rx, ry) in enumerate(((-18, 18, 16, 9), (0, 12, 20, 10), (18, 18, 16, 9), (-30, 26, 10, 7), (30, 26, 10, 7))):
            mc.clump(c, cx + dx, dy, rx, ry, leaf, 950 + k + var * 7)
    c.fine = fine
    return c


# ───────────────────────── the railings and the gate ─────────────────────────

def railing(c, x0, x1, y, tall=22):
    """A run of park railings along y (their foot): a low stone kerb, square iron bars with spear tops, two rails
    through them, a post with a ball every 40 dots."""
    for x in range(x0, x1 + 1):                                                # the stone kerb they stand in
        for yy in range(y - 2, y + 1):
            col = STONE.hi if yy == y - 2 else STONE.base if yy == y - 1 else STONE.lo
            if (x - x0) % 24 == 0 and yy > y - 2:
                col = shade(col, 0.2)
            c.px(x, yy, col)
    for x in range(x0 + 2, x1 - 1, 4):                                         # the bars
        for yy in range(y - tall + 2, y - 2):
            c.px(x, yy, IRON.hi if yy < y - tall + 4 else IRON.base); c.px(x + 1, yy, IRON.lo)
        c.px(x, y - tall, IRON.hi); c.rect(x - 1, y - tall + 1, x + 1, y - tall + 1, IRON.base); c.px(x + 1, y - tall + 1, IRON.lo)   # spear tops
    for ry in (y - tall + 5, y - 6):                                           # the rails
        for x in range(x0, x1 + 1):
            c.px(x, ry, IRON.hi); c.px(x, ry + 1, IRON.lo)
    for x in range(x0 + 1, x1 - 2, 40):                                        # posts with a ball on top
        c.part(rows(x, y - tall + 1, x + 2, y - 2), IRON, hi='l', lo='r')
        c.part(ellipse(x + 1, y - tall - 1, 2, 2), IRON, hi='tl', lo='rb')


def pier(tall=40):
    """A stone gate pier: a square shaft of dressed stone in courses, a moulded cap and a lantern on it. 14 wide; it
    reaches 5 above its top row (the lantern's cap)."""
    c = Cv(14, tall, up=6)
    st = STONE
    c.part(rows(1, 10, 12, tall - 1), st, hi='l', lo='r')
    for y in range(14, tall - 1, 6):
        c.rect(2, y, 11, y, shade(st.base, 0.18))
        c.rect(2, y + 1, 11, y + 1, tint(st.base, 0.08))
    c.part(rows(0, 7, 13, 10), st, hi='t', lo='b')                             # the cap
    glass = [rgb(x) for x in ('#d8a850', '#f2d088', '#fff0c0', '#fffbe8')]    # a lantern on it
    for y in range(-4, 5):
        half = 3 - abs(y) * 0.15
        for x in range(int(round(6.5 - half)), int(round(6.5 + half)) + 1):
            u = (x - 6.5) / half
            c.px(x, y + 1, glass[3 if u < -0.2 else 2 if u < 0.4 else 1])
    c.rect(3, 6, 10, 6, IRON.base)
    c.part([(-6 + 1, 5, 8), (-5 + 1, 3, 10), (-4 + 1, 2, 11)], IRON, hi='t', lo='b')
    c.px(6, -6 + 1, IRON.hi)
    c.glass = (6, 1)
    return c


def gate_leaf(w=14, tall=26, flip=False):
    """One leaf of the iron gate, swung open against the railing: bars, a scroll at the top, its hinge side."""
    c = Cv(w, tall + 4)
    for x in range(1, w, 3):
        h = tall - 4 + round(3 * math.sin(math.pi * x / w))
        for y in range(tall + 3 - h, tall + 2):
            c.px(x, y, IRON.base); c.px(x + 1, y, IRON.lo)
        c.px(x, tall + 2 - h, IRON.hi)
    for ry in (8, tall - 2):
        c.rect(0, ry, w - 1, ry, IRON.hi); c.rect(0, ry + 1, w - 1, ry + 1, IRON.lo)
    c.part(rows(0, 2, 1, tall + 2), IRON, hi='l', lo='r')
    return c.flipped() if flip else c


def arch(w):
    """The iron arch over the gate: two curved bands with scrolls between, a plate in the middle, CITY PARK."""
    c = Cv(w, 19)
    for x in range(w):
        t = x / (w - 1)
        y = round(11 - 7 * math.sin(math.pi * t))
        c.px(x, y, IRON.hi); c.px(x, y + 1, IRON.base); c.px(x, y + 2, IRON.lo)
        y2 = y + 7
        c.px(x, y2, IRON.base); c.px(x, y2 + 1, IRON.lo)
        if x % 6 == 3 and 2 < x < w - 3:
            for k in range(1, 6):
                c.px(x + (1 if k in (2, 3) else 0), y + 2 + k, IRON.base)
    txt = 'PARK'
    tw = mc.sign_width(txt)
    # the plaque, a dot deeper over and under PARK (its letters ran into both edges, 2026-11-24)
    c.part(rows(w // 2 - tw // 2 - 3, 0, w // 2 + tw // 2 + 3, 10), Mat('#2e5e3a', hi='#5a9064', lo='#173a20'), hi='tl', lo='rb')
    mc.sign(c, w // 2 - tw // 2, 2, txt, 1, rgb('#f0d070'))
    return c


# ───────────────────────── the playground ─────────────────────────

def swing_frame(span, tall=52):
    """The swing set, seen from in front: an A-frame of steel tube painted red at each end, the top bar across, a ring
    and shackle for each swing's chains (where they hang is the caller's). span: from one A's apex to the other."""
    w = span + 26
    c = Cv(w, tall + 1)
    red = Mat('#c8342a', hi='#f06450', lo='#8a1e18')
    blue = Mat('#2f62d8', hi='#6a96f6', lo='#1b3c94')
    for ax in (13, 13 + span):
        for d in (-1, 1):                                                      # the two legs of the A, splayed
            for y in range(4, tall + 1):
                x = ax + d * (y - 4) * 0.22
                c.px(round(x) - 1, y, red.hi); c.px(round(x), y, red.base); c.px(round(x) + 1, y, red.lo)
            c.rect(round(ax + d * (tall - 4) * 0.22) - 2, tall - 1, round(ax + d * (tall - 4) * 0.22) + 2, tall, shade(red.lo, 0.3))
        c.rect(ax - 7, tall - 18, ax + 7, tall - 17, red.base)                 # a brace across the A
        c.rect(ax - 7, tall - 16, ax + 7, tall - 16, red.lo)
    c.part(rows(11, 2, 15 + span, 5), blue, hi='t', lo='b')                    # the top bar
    for ax in (13, 13 + span):
        c.part(ellipse(ax, 3.5, 3, 3), red, hi='tl', lo='rb')                  # the joints
    return c


def slide():
    """The slide: a ladder with red rails up the back to a little platform with a hoop over it, the shiny steel chute
    coming down toward us, its lip at the bottom. 34 x 78; the chute's foot is at SLIDE_FOOT from its top-left."""
    c = Cv(34, 78)
    red = Mat('#c8342a', hi='#f06450', lo='#8a1e18')
    yel = Mat('#f2c230', hi='#ffe070', lo='#b08810')
    steel = Mat('#c3c7cc', hi='#f4f6f9', lo='#7f848b')
    for x in (6, 22):                                                          # the ladder's rails, going up to the platform
        c.part(rows(x, 2, x + 1, 30), red, hi='l', lo='r')
    for y in range(6, 30, 4):                                                  # its rungs
        c.rect(8, y, 21, y, yel.base); c.rect(8, y + 1, 21, y + 1, yel.lo)
    c.part(rows(4, 24, 25, 28), yel, hi='t', lo='b')                           # the platform
    for k in range(9):                                                         # the hoop over it
        a = math.pi * k / 8
        c.px(round(14.5 - 11 * math.cos(a)), round(20 - 10 * math.sin(a)), red.base)
        c.px(round(14.5 - 11 * math.cos(a)), round(21 - 10 * math.sin(a)), red.lo)
    for y in range(28, 72):                                                    # the chute: a steel trough toward us
        t = (y - 28) / 44
        x0 = round(7 + t * 4)
        for x in range(x0, x0 + 14):
            u = (x - x0) / 13
            col = steel.hi if 0.25 < u < 0.4 else steel.base if u < 0.85 else steel.lo
            if u < 0.08 or u > 0.92:
                col = red.base if u < 0.08 else red.lo                         # its raised sides
            if (y + x) % 11 == 0 and 0.1 < u < 0.9:
                col = tint(col, 0.3)
            c.px(x, y, col)
    for y in range(68, 74):                                                    # the lip at the bottom, flattening out
        c.rect(11, y, 25, y, steel.base if y < 72 else steel.lo)
    for x in (12, 23):                                                         # its legs at the bottom end
        c.part(rows(x, 74, x + 1, 77), red, hi='l', lo='r')
    for x in (7, 21):                                                          # and under the platform
        c.part(rows(x, 29, x + 1, 77), shade_mat(red, 0.3), hi='l', lo='r')
    return c


SLIDE_FOOT = (18, 74)


def seesaw_base():
    """The seesaw's fulcrum: a sturdy red A-frame of steel tube, braced across, a grey steel bearing block on top with the
    axle's end showing (the plank is the page's), its feet bolted to a concrete pad. 24 x 16; its foot the middle of the
    bottom row, the axle at (12, 3)."""
    c = Cv(24, 16)
    red = Mat('#c8342a', hi='#f06450', lo='#8a1e18')
    steel = Mat('#9aa0a8', hi='#dfe3e8', lo='#5f646b')
    c.part(rows(2, 13, 21, 15), Mat('#a8a49a', hi='#d0ccc2', lo='#76726a'), hi='t', lo='b')     # the concrete pad
    for d in (-1, 1):                                                          # the legs, splayed, lit on the left
        for y in range(4, 14):
            x = 11.5 + d * (1 + (y - 4) * 0.75)
            c.px(round(x) - 1, y, red.hi if d < 0 else red.base)
            c.px(round(x), y, red.base if d < 0 else red.lo)
            c.px(round(x) + 1, y, red.lo)
        c.rect(round(11.5 + d * 7.75) - 1, 13, round(11.5 + d * 7.75) + 1, 13, IRON.lo)   # the bolts at its feet
    c.rect(7, 9, 16, 9, red.base); c.rect(7, 10, 16, 10, red.lo)               # the brace across
    c.part(rows(8, 1, 15, 5), steel, hi='tl', lo='rb')                         # the bearing block
    c.part(ellipse(11.5, 3, 1.6, 1.6), Mat('#5f646b', hi='#c3c7cc', lo='#3a3e46'), hi='tl', lo='rb')
    return c


def seesaw_sheet(n=9, L=72):
    """The seesaw's plank, tilted: n frames from its left end down (frame 0) to its right end down (frame n-1). A yellow
    plank with a red handle near each end and a rubber pad under each end. Each frame L x 24, the pivot at (L/2, 12)."""
    H = 24
    sheet = Cv(L * n, H)
    yel = Mat('#f2c230', hi='#ffe070', lo='#b08810')
    red = Mat('#c8342a', hi='#f06450', lo='#8a1e18')
    for f in range(n):
        tilt = (f - (n - 1) / 2) / ((n - 1) / 2)                              # -1 left end down .. 1 right end down
        c = Cv(L, H)
        for x in range(2, L - 2):
            u = (x - L / 2) / (L / 2 - 2)
            yy = round(12 - u * (-tilt) * 7)                                   # (the left end low when tilt is -1)
            c.px(x, yy - 1, yel.hi); c.px(x, yy, yel.base); c.px(x, yy + 1, yel.lo)
            c.px(x, yy + 2, shade(yel.lo, 0.3))
        for end in (-1, 1):                                                    # the handles, and the pads under the ends
            u = end * 0.78
            hx = round(L / 2 + u * (L / 2 - 2))
            hy = round(12 - u * (-tilt) * 7)
            c.rect(hx, hy - 6, hx + 1, hy - 2, red.base); c.px(hx, hy - 6, red.hi)
            c.rect(hx - 2, hy - 7, hx + 3, hy - 7, red.base); c.rect(hx - 2, hy - 8, hx + 3, hy - 8, red.hi)
            ex = round(L / 2 + end * (L / 2 - 4))
            ey = round(12 - end * (-tilt) * 7)
            c.rect(ex - 1, ey + 3, ex + 1, ey + 4, rgb('#2a2a30'))
        c.part(ellipse(L / 2, 12, 2.5, 2), Mat('#9aa0a8', hi='#dfe3e8', lo='#5f646b'), hi='tl', lo='rb')
        a = c.a
        a = mc.outline(_pad(a))[1:-1, 1:-1]
        sheet.a[:, f * L:(f + 1) * L] = a
    return sheet


def _pad(a):
    import numpy as np
    return np.pad(a, ((1, 1), (1, 1), (0, 0)))


def roundabout_sheet(n=12, R=22):
    """The roundabout's top, turning: a round deck of steel seen from above and in front (flattened), painted in four
    quarters (red, yellow, blue, green), a raised hub, and a bent tube handle over each quarter. n frames through a
    quarter turn (it looks the same every quarter). Each frame (2R + 6) x (R + 16); its middle at (R + 3, R // 2 + 12)."""
    K = 0.42
    fw, fh = 2 * R + 6, R + 16
    cx, cy = R + 3, R // 2 + 12
    sheet = Cv(fw * n, fh)
    cols = [Mat('#c8342a', hi='#f06450', lo='#8a1e18'), Mat('#f2c230', hi='#ffe070', lo='#b08810'),
            Mat('#2f62d8', hi='#6a96f6', lo='#1b3c94'), Mat('#3aa84a', hi='#7ad07a', lo='#1e6a2a')]
    steel = Mat('#c3c7cc', hi='#f4f6f9', lo='#7f848b')
    for f in range(n):
        rot = (math.pi / 2) * f / n
        c = Cv(fw, fh)
        for y in range(fh):                                                    # the deck's rim (a thickness under its edge)
            for x in range(fw):
                dx, dy = (x - cx) / R, (y - cy - 2) / (R * K)
                if dx * dx + dy * dy <= 1 and y > cy:
                    c.px(x, y, rgb('#5a5e66') if y > cy + 1 else rgb('#7f848b'))
        for y in range(fh):                                                    # the deck
            for x in range(fw):
                dx, dy = (x - cx) / R, (y - cy) / (R * K)
                d = dx * dx + dy * dy
                if d > 1:
                    continue
                ang = math.atan2(dy, dx) - rot
                q = int(((ang % (2 * math.pi)) / (math.pi / 2))) % 4
                m = cols[q]
                col = m.base
                if d > 0.86:
                    col = m.lo if dy > 0 else m.hi                             # its rim, lit at the back
                elif (round(math.hypot(dx, dy) * 9)) % 3 == 0:
                    col = shade(m.base, 0.08)                                  # the tread in the steel
                if abs(((ang + math.pi / 4) % (math.pi / 2)) - math.pi / 4) < 0.05:
                    col = rgb('#3a3a42')                                       # the seams between quarters
                c.px(x, y, col)
        c.part(ellipse(cx, cy, 4, 2.2), steel, hi='tl', lo='rb')               # the hub
        for q in range(4):                                                     # the handles: a bent tube from rim to hub
            a = rot + q * math.pi / 2 + math.pi / 4
            pts = []
            for k in range(9):
                t = k / 8
                r = 0.85 - t * 0.6
                x = cx + math.cos(a) * r * R
                y = cy + math.sin(a) * r * R * K - math.sin(t * math.pi) * 6 - 3
                pts.append((x, y))
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                line(c, x0, y0, x1, y1, steel.base)
                line(c, x0, y0 + 1, x1, y1 + 1, steel.lo)
            for (x, y) in (pts[0], pts[-1]):
                c.px(round(x), round(y) + 2, steel.lo); c.px(round(x), round(y) + 3, steel.lo)
        a = mc.outline(_pad(c.a))[1:-1, 1:-1]
        sheet.a[:, f * fw:(f + 1) * fw] = a
    return sheet, (fw, fh, n, cx, cy)


def swing_seat():
    """A swing's seat: a black rubber strap with its two shackles. 16 x 5."""
    c = Cv(16, 5)
    rub = Mat('#2a2a30', hi='#5a5a66', lo='#121216')
    c.part([(1, 2, 13), (2, 1, 14), (3, 1, 14)], rub, hi='t', lo='b')
    for x in (1, 14):
        c.rect(x, 0, x, 1, rgb('#9aa0a8'))
    a = mc.outline(_pad(c.a))[1:-1, 1:-1]
    out = Cv(16, 5)
    out.a = a
    return out


# ───────────────────────── the birds ─────────────────────────

DUCK = (18, 14)          # a duck's cell
DUCK_KINDS = ('drake', 'hen', 'white', 'duckling', 'swan')


def ducks_sheet():
    """The birds on the pond, each facing right in two frames (paddling): a mallard drake (green head, white collar,
    chestnut breast, grey flank, curled tail), a mallard hen (mottled brown, a blue flash on her wing), a white farm duck
    (orange bill), a duckling (yellow and brown fluff), and the swan (twice the cell: white, the S of its neck, an orange
    bill with a black knob). Rows: drake, hen, white, duckling; the swan on the right in a cell of its own (36 x 28).
    Each bird sits on the water's line: a dot of shade under it."""
    W_, H_ = DUCK
    sheet = Cv(W_ * 2 + 36 * 2, H_ * 4 + 2)
    out = mc.outline

    def body(c, ox, oy, f, back, flank, belly, head, neck=None, bill='#e8a020', speck=None, scale=1.0, tail=None, wingflash=None):
        bob = f % 2
        cx, cy = ox + 8, oy + 9 + bob * 0                                       # the body's middle
        for y in range(oy + 4, oy + 13):
            for x in range(ox + 1, ox + 16):
                dx, dy = (x - cx) / 7.0, (y - cy) / 3.6
                if dx * dx + dy * dy > 1 or y > oy + 11:
                    continue
                col = rgb(flank)
                if dy < -0.35:
                    col = rgb(back)
                if dx > 0.45 and dy > -0.4:
                    col = rgb(belly)                                           # the breast, toward the front
                if speck and (x * 3 + y * 5) % 4 == 0:
                    col = mix(col, rgb(speck), 0.5)
                if dy < -0.6:
                    col = tint(col, 0.18)
                elif dy > 0.55:
                    col = shade(col, 0.2)
                c.px(x, y, col)
        if wingflash:
            c.px(ox + 6, oy + 8, rgb(wingflash)); c.px(ox + 7, oy + 8, rgb(wingflash))
        if tail:
            c.px(ox + 1, oy + 6, rgb(tail)); c.px(ox + 2, oy + 5, rgb(tail))
        # the head and neck
        hx, hy = ox + 13, oy + 3 + bob
        if neck:
            c.rect(ox + 13, oy + 6, ox + 14, oy + 7, rgb(neck))
        for (dx, dy) in ((0, 0), (1, 0), (-1, 1), (0, 1), (1, 1), (2, 1), (-1, 2), (0, 2), (1, 2), (2, 2), (0, 3), (1, 3)):
            c.px(hx + dx, hy + dy, rgb(head))
        c.px(hx, hy, tint(rgb(head), 0.3))
        c.px(hx + 1, hy + 1, rgb('#101014'))                                   # its eye
        c.rect(hx + 3, hy + 2, hx + 4, hy + 2, rgb(bill)); c.px(hx + 3, hy + 3, shade(rgb(bill), 0.25))
        for x in range(ox + 3, ox + 14):                                       # its shade on the water
            c.px(x, oy + 12, rgb('#1a3a40'))

    for f in range(2):
        ox = f * W_
        body(sheet, ox, 0, f, '#7a7a74', '#a8a8a2', '#8a4a2a', '#1e6a3a', neck='#f4f4f0', bill='#e8c040', tail='#1e2a30')
        body(sheet, ox, H_, f, '#6a4a2a', '#9a7a52', '#a8885a', '#7a5a38', bill='#d88a30', speck='#4a3018', wingflash='#2f62d8')
        body(sheet, ox, 2 * H_, f, '#e8e6de', '#f8f8f4', '#ffffff', '#f8f8f4', bill='#f08a20')
        # a duckling: small and round, yellow with brown on its back
        oy = 3 * H_
        for y in range(oy + 6, oy + 12):
            for x in range(ox + 5, ox + 13):
                dx, dy = (x - ox - 9) / 4.0, (y - oy - 9) / 2.6
                if dx * dx + dy * dy <= 1:
                    col = rgb('#f2d050') if dy > -0.3 else rgb('#8a6a30')
                    if dy > 0.5:
                        col = rgb('#d0a830')
                    sheet.px(x, y, col)
        hx, hy = ox + 11, oy + 4 + f
        for (dx, dy) in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 1)):
            sheet.px(hx + dx, hy + dy, rgb('#f2d050'))
        sheet.px(hx, hy, rgb('#8a6a30'))
        sheet.px(hx + 1, hy + 1, rgb('#101014')); sheet.px(hx + 3, hy + 1, rgb('#e89020'))
        for x in range(ox + 6, ox + 12):
            sheet.px(x, oy + 12, rgb('#1a3a40'))
        # the swan, in its own big cell
        sx, sy = W_ * 2 + f * 36, 0
        for y in range(sy + 12, sy + 26):
            for x in range(sx + 2, sx + 30):
                dx, dy = (x - sx - 15) / 13.0, (y - sy - 20) / 5.0
                if dx * dx + dy * dy > 1 or y > sy + 24:
                    continue
                col = rgb('#f8f8f4')
                if dy < -0.5:
                    col = rgb('#ffffff')
                elif dy > 0.5 or dx < -0.75:
                    col = rgb('#c8ccd4')
                if dx < -0.3 and dy < 0 and (x + y) % 3 == 0:
                    col = rgb('#e6e8ec')                                       # its raised wing feathers
                sheet.px(x, y, col)
        for y in range(sy + 16, sy + 19):                                      # the tail
            sheet.px(sx + 1 + (y - sy - 16), y, rgb('#e6e8ec'))
        neck = [(26, 19), (27, 17), (27, 15), (27, 13), (26, 11), (25, 9), (25, 7), (26, 5), (27, 4 + f)]
        for (nx, ny) in neck:
            sheet.rect(sx + nx, sy + ny, sx + nx + 1, sy + ny + 1, rgb('#f8f8f4'))
            sheet.px(sx + nx + 1, sy + ny + 1, rgb('#c8ccd4'))
        hx, hy = sx + 27, sy + 3 + f
        sheet.rect(hx, hy, hx + 2, hy + 2, rgb('#ffffff'))
        sheet.rect(hx + 3, hy + 1, hx + 5, hy + 2, rgb('#f08a20')); sheet.px(hx + 3, hy, rgb('#1a1a20'))
        sheet.px(hx + 1, hy + 1, rgb('#101014'))
        for x in range(sx + 4, sx + 29):
            sheet.px(x, sy + 25, rgb('#1a3a40'))
    sheet.a[...] = out(_pad(sheet.a))[1:-1, 1:-1]
    return sheet


PIGEON = (10, 9)


def pigeon_sheet():
    """A pigeon, facing right: standing, pecking, and two frames of flight (wings up, wings down). Grey with a darker head,
    a green-purple sheen on the neck, two dark bars on the wing, pink feet. Each cell PIGEON."""
    W_, H_ = PIGEON
    sheet = Cv(W_ * 4, H_)
    grey, dark, light = rgb('#8a8e9a'), rgb('#5a5e6a'), rgb('#b4b8c2')
    sheen = (rgb('#5a8a6a'), rgb('#8a5a8a'))
    for f in range(4):
        ox = f * W_
        c = sheet
        if f < 2:
            peck = f == 1
            for y in range(3, 7):                                              # the body
                for x in range(1, 8):
                    dx, dy = (x - 4) / 3.2, (y - 5) / 1.8
                    if dx * dx + dy * dy <= 1:
                        c.px(ox + x, y, light if dy < -0.3 else grey)
            c.px(ox + 3, 5, dark); c.px(ox + 4, 5, dark)                       # the wing bars
            c.px(ox + 1, 4, dark); c.px(ox + 0, 4, dark)                       # the tail
            hx, hy = (7, 4) if peck else (6, 1)
            c.rect(ox + hx, hy, ox + hx + 1, hy + 1, dark)
            c.px(ox + hx - (0 if peck else 1), hy + 2, sheen[0]); c.px(ox + hx, hy + 2, sheen[1])
            c.px(ox + hx + 2, hy + 1, rgb('#3a3a42'))                          # the beak
            c.px(ox + hx + 1, hy, rgb('#f08a20'))                              # the eye
            c.px(ox + 3, 7, rgb('#e88a8a')); c.px(ox + 5, 7, rgb('#e88a8a'))   # the feet
            c.px(ox + 3, 8, rgb('#40303a')); c.px(ox + 5, 8, rgb('#40303a'))   # its shadow
            c.px(ox + 4, 8, rgb('#40303a'))
        else:
            up = f == 2
            for x in range(2, 8):
                c.px(ox + x, 4, grey); c.px(ox + x, 5, light if x < 5 else grey)
            c.rect(ox + 7, 3, ox + 8, 4, dark); c.px(ox + 9, 4, rgb('#3a3a42'))
            c.px(ox + 1, 4, dark)
            for k in range(4):
                if up:
                    c.px(ox + 3 + k // 2, 3 - k, light); c.px(ox + 4 + k // 2, 3 - k, grey)
                else:
                    c.px(ox + 3 + k // 2, 6 + k // 2, grey); c.px(ox + 4 + k // 2, 6 + k // 2, dark)
    sheet.a[...] = mc.outline(_pad(sheet.a))[1:-1, 1:-1]
    return sheet
