"""The archery range's kit, for scripts/basement/archery.py (a file starting with _ is not a fit-out: the basement script
skips it). Each function returns a canvas of its own (mc.Cv), drawn in the house style: lit from the top left, a lit edge
and a shaded one on every part, texture in every material, the outline put on when it is placed.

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
    return [shade(b, 2.4 * k), shade(b, k), b, tint(b, k), tint(b, 2.2 * k)]


TINY = {
    'A': '010 101 111 101 101', 'B': '110 101 110 101 110', 'C': '011 100 100 100 011', 'D': '110 101 101 101 110',
    'E': '111 100 110 100 111', 'F': '111 100 110 100 100', 'G': '011 100 101 101 011', 'H': '101 101 111 101 101',
    'I': '111 010 010 010 111', 'K': '101 101 110 101 101', 'L': '100 100 100 100 111', 'M': '101 111 111 101 101',
    'N': '110 101 101 101 101', 'O': '010 101 101 101 010', 'P': '110 101 110 100 100', 'R': '110 101 110 101 101',
    'S': '011 100 010 001 110', 'T': '111 010 010 010 010', 'U': '101 101 101 101 111', 'W': '101 101 111 111 101',
    'Y': '101 101 010 010 010', 'V': '101 101 101 101 010', 'X': '101 101 010 101 101',
    '0': '111 101 101 101 111', '1': '010 110 010 010 111', '2': '110 001 010 100 111', '3': '110 001 010 001 110',
    '4': '101 101 111 001 001', '5': '111 100 110 001 110', '6': '011 100 111 101 111', '7': '111 001 010 010 010',
    '8': '111 101 111 101 111', '9': '111 101 111 001 110', '.': '000 000 000 000 010', ' ': '000 000 000 000 000',
    '-': '000 000 111 000 000', '!': '010 010 010 000 010', '/': '001 001 010 100 100', "'": '010 010 000 000 000',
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


WOOD = ('#a37747', '#c79a66', '#6f4d2c')          # a weathered pine: base, lit, shaded
STEEL = ('#9aa0a8', '#d6dae0', '#5a5e68')


def wood(k=0.0):
    return Mat(shade(rgb(WOOD[0]), k), hi=shade(rgb(WOOD[1]), k), lo=shade(rgb(WOOD[2]), k))


# ───────────────────────── the targets ─────────────────────────

RINGS = ('#f6f2e4', '#f6f2e4', '#26262c', '#26262c', '#2f8ad8', '#2f8ad8', '#e0383a', '#e0383a', '#ffd21e', '#ffd21e')
FACE_R = 9                                         # the face's radius on a boss, in the picture's dots
BOSS_W, BOSS_H = 34, 46
BOSS_FACE = (17, 16)                               # the face's middle, from the boss's top-left


def face(c, cx, cy, r=FACE_R, ry=None, worn=0):
    """A paper target face: rings white, black, blue, red and gold from the outside in (the X a dot in the middle), the
    thin line between each pair, the paper a little shaded on its right and lower side (it curls), pin holes."""
    ry = ry or r
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            d = math.hypot((x - cx) / r, (y - cy) / ry)
            if d > 1.0:
                continue
            band = min(9, int(d * 10))
            col = rgb(RINGS[9 - band])
            if band % 2 == 1 and d * 10 - band > 0.72 and band < 9:
                col = shade(col, 0.22) if band != 3 else tint(col, 0.25)             # the line within each colour
            if (x - cx) + (y - cy) > r * 0.6:
                col = shade(col, 0.1)                                              # the paper curling away from the light
            if worn and hsh(x, y, worn) % 23 == 0 and d > 0.15:
                col = shade(col, 0.35)                                             # holes from arrows long pulled
            c.px(x, y, col)
    c.px(round(cx), round(cy), rgb('#f4a800'))


def boss():
    """A round straw boss on its stand, seen from in front and a little above: three legs of sawn pine (two splayed at
    the front, one behind holding it tilted back), the boss a coil of pressed straw bound in its sacking, lit round its
    upper left, the paper face pinned in the middle. BOSS_W x BOSS_H; its foot is the middle of its bottom row; the face's
    middle is BOSS_FACE."""
    c = Cv(BOSS_W, BOSS_H)
    lw = wood(0.05)
    cx, cy = BOSS_FACE
    line(c, cx, cy - 4, cx + 1, cy + 22, lw.lo)                                    # the back leg, in shade behind
    line(c, cx + 1, cy - 4, cx + 2, cy + 22, shade(lw.lo, 0.2))
    for (x0, x1) in ((cx - 7, cx - 13), (cx + 7, cx + 12)):                        # the front legs, splayed
        for i in range(0, BOSS_H - (cy + 6)):
            t = i / (BOSS_H - cy - 7)
            x = round(x0 + (x1 - x0) * t)
            y = cy + 6 + i
            c.px(x, y, lw.hi); c.px(x + 1, y, lw.base); c.px(x + 2, y, lw.lo)
    c.rect(cx - 11, BOSS_H - 10, cx + 10, BOSS_H - 10, lw.lo)                     # a brace across
    c.rect(cx - 11, BOSS_H - 11, cx + 10, BOSS_H - 11, lw.base)
    c.px(cx - 14, BOSS_H - 1, lw.lo); c.px(cx + 13, BOSS_H - 1, lw.lo)
    # the boss: a disc of coiled straw, the coils' rings round its face, straw sticking out of the edge
    straw = tones('#d6b25a', 0.13)
    R, Ry = 15.5, 14.5
    for y in range(int(cy - Ry) - 1, int(cy + Ry) + 2):
        for x in range(int(cx - R) - 1, int(cx + R) + 2):
            d = math.hypot((x - cx) / R, (y - cy) / Ry)
            if d > 1.0 + (0.06 if hsh(x, y, 11) % 4 == 0 else 0):
                continue
            coil = (d * R) % 2.4
            i = 2 if coil > 0.9 else 1
            lx, ly = (x - cx) / R, (y - cy) / Ry
            if lx + ly < -0.8 and d > 0.7:
                i = 4 if d > 0.88 else 3                                           # lit round its upper left
            elif lx + ly > 0.9 and d > 0.75:
                i = 0                                                              # in shade low on the right
            if hsh(x, y, 12) % 7 == 0:
                i = max(0, min(4, i + (1 if hsh(x, y, 13) % 2 else -1)))
            c.px(x, y, straw[i])
    for k in range(10):                                                            # the twine binding the coils
        a = k * math.pi / 5 + 0.3
        for d in range(11, 15):
            c.px(round(cx + math.cos(a) * d * R / 15), round(cy + math.sin(a) * d * Ry / 15), rgb('#8a6a3a'))
    face(c, cx, cy, FACE_R, FACE_R - 0.5, worn=7)
    for px_, py_ in ((cx - 7, cy - 7), (cx + 7, cy - 7), (cx - 7, cy + 7), (cx + 7, cy + 7)):
        c.px(px_, py_, rgb('#c8ccd4'))                                             # the pins holding the face
    return c


def bale(c, x, y, w=17, seed=0, top=True):
    """A straw bale on its side, its foot's middle at (x, y): its top (if seen) lit, the cut face of the straw, two
    twines round it, the odd straw sticking out."""
    straw = tones('#d8b25a', 0.13)
    x0, x1 = x - w // 2, x + w // 2
    h = 10
    for yy in range(y - h + 1, y + 1):
        for xx in range(x0, x1 + 1):
            up = top and yy <= y - h + 3
            i = (4 if yy == y - h + 1 else 3) if up else 2
            if xx == x0:
                i = min(4, i + 1)
            elif xx == x1:
                i = 1
            if yy == y:
                i = 0
            if not up and hsh(xx, yy, 5 + seed) % 4 == 0:
                i = max(0, i - 1)                                                  # the cut ends of the straw
            if not up and hsh(xx, yy // 2, 9 + seed) % 9 == 0:
                i = min(4, i + 1)
            if up and hsh(xx // 2, yy, 6 + seed) % 5 == 0:
                i = 2
            c.px(xx, yy, straw[i])
    for tx in (x0 + w // 3, x1 - w // 3):
        for yy in range(y - h + 1, y + 1):
            c.px(tx, yy, rgb('#3a6a9a') if yy > y - h + 3 else rgb('#5a8aba'))
    if hsh(x, y, 7 + seed) % 2:
        c.px(x0 - 1, y - 4, straw[3]); c.px(x0 - 2, y - 5, straw[2])               # stray straws
    if hsh(x, y, 8 + seed) % 3 == 0:
        c.px(x1 + 1, y - 2, straw[1])


def ground_quiver(colour='#d8282e'):
    """A ground quiver: a steel stake with a ring at hip height, a bundle of arrows stood in the ring, their fletchings
    in the lane's colour and white, a bow hook bent out of the top. 12 wide, 26 tall; its foot the middle of its bottom."""
    c = Cv(12, 26)
    st = Mat(*STEEL)
    c.part(rows(5, 8, 6, 25), st, hi='l', lo='r')
    c.part([(9, 2, 9), (10, 1, 10), (11, 2, 9)], st, hi='t', lo='b')                   # the ring (seen from above)
    c.rect(3, 10, 8, 10, rgb('#2a2e36'))
    c.rect(4, 3, 4, 7, st.base); c.rect(3, 2, 4, 2, st.hi)                           # the hook
    fl = tones(colour, 0.15)
    for k, dx in enumerate((2, 4, 6, 8, 3, 7)):                                     # the arrows, leaning a little apart
        top = 1 + (k * 3) % 4
        for y in range(top, 12):
            c.px(dx + (1 if y < 5 and k % 2 else 0) - (1 if y < 4 and dx < 5 else 0), y, rgb('#d9b98a') if y > 5 else rgb('#a07a48'))
        c.px(dx, top, fl[3] if k % 3 else rgb('#f4f4ee')); c.px(dx, top + 1, fl[2]); c.px(dx, top + 2, fl[1] if k % 2 else rgb('#f4f4ee'))
    c.rect(4, 24, 7, 25, rgb('#4a3a28'))                                            # where it goes into the ground
    return c


def bow_stand(limb='#2a2a30'):
    """A bow stand: two cross-legged pine uprights, a rest along the top, a recurve laid on it (black limbs, the riser
    in wood, the string slack below). 22 wide, 24 tall; its foot the middle of its bottom row."""
    c = Cv(22, 24)
    lw = wood(0.0)
    for (x0, x1) in ((3, 9), (18, 12)):
        line(c, x0, 23, x1, 6, lw.lo); line(c, x0 + 1, 23, x1 + 1, 6, lw.base)
        line(c, x1, 23, x0 + (1 if x0 < x1 else -1), 6, lw.lo)
    c.part(rows(2, 7, 19, 8), lw, hi='t', lo='b')                                   # the rest
    # the bow, lying along the rest: the limbs curving down at each end, then flicking out (recurve)
    lm = rgb(limb)
    for x in range(1, 21):
        u = (x - 10.5) / 10
        y = 5 + round(3 * u * u) - (1 if abs(u) > 0.9 else 0)
        c.px(x, y, lm); c.px(x, y - 1, tint(lm, 0.35))
    c.part(rows(8, 4, 13, 6), Mat('#7a4a2a', hi='#a8703c', lo='#4a2a16'), hi='t', lo='b')   # the riser and grip
    c.rect(10, 4, 11, 4, rgb('#e8c040'))                                             # the sight's pin
    line(c, 1, 6, 20, 6, rgb('#f2efe6'))                                             # the string
    return c


def bow_rack():
    """A bow rack: a pine A-frame with pegs, five recurves hung up by their strings, in black, wood, blue and red, each
    limb curving and its tip flicking out. 46 wide, 38 tall; its foot the middle of its bottom row."""
    c = Cv(46, 38)
    lw = wood(0.0)
    for x in (3, 41):
        c.part(rows(x, 2, x + 2, 37), lw, hi='l', lo='r')
    c.part(rows(1, 3, 44, 5), lw, hi='t', lo='b')                                    # the top rail with its pegs
    c.part(rows(3, 30, 43, 31), wood(0.1), hi='t', lo='b')                           # the bottom rail
    limbs = ('#2a2a30', '#8a5a30', '#2a4a9a', '#2a2a30', '#a8302a')
    for k, col in enumerate(limbs):
        x = 9 + k * 7
        c.rect(x, 2, x, 3, rgb('#d8d4c8'))                                           # its peg
        lm = rgb(col)
        for y in range(5, 30):
            u = (y - 17.5) / 12.5
            bx = x - round(3.2 * (1 - u * u)) + (1 if abs(u) > 0.88 else 0)
            c.px(bx, y, lm); c.px(bx + 1, y, shade(lm, 0.3))
            if y in (6, 7):
                c.px(bx - 1, y, tint(lm, 0.3))
        c.part(rows(x - 5, 14, x - 3, 21), Mat('#7a4a2a', hi='#a8703c', lo='#4a2a16'), hi='l', lo='r')   # the riser
        c.px(x - 4, 16, rgb('#e8c040'))
        line(c, x, 5, x, 29, rgb('#f2efe6'))                                         # the string, hung on the peg
        c.px(x, 17, rgb('#d8282e'))                                                   # its nocking point
    c.rect(2, 36, 5, 37, shade(lw.lo, 0.2)); c.rect(40, 36, 44, 37, shade(lw.lo, 0.2))
    return c


def barrel():
    """An oak barrel stood up, full of arrows: the staves lit down the left, two iron hoops, its top rim; the arrows
    stood in it every which way, fletched in red, yellow, blue and white. 20 wide, 32 tall; its foot the middle of its
    bottom row."""
    c = Cv(20, 32)
    st = tones('#8a5a32', 0.15)
    for y in range(13, 32):
        bulge = 1 if 18 <= y <= 26 else 0
        for x in range(2 - bulge, 18 + bulge):
            u = (x - 1) / 17
            i = 3 if u < 0.2 else 2 if u < 0.7 else 1
            if (x - 1) % 4 == 0:
                i = max(0, i - 1)                                                    # the joints between staves
            if y == 31:
                i = 0
            c.px(x, y, st[i])
    for hy in (15, 28):
        for x in range(1, 19):
            c.px(x, hy, rgb('#4a4a52') if x > 4 else rgb('#7a7a84')); c.px(x, hy + 1, rgb('#2a2a30'))
    c.part([(11, 3, 16), (12, 2, 17), (13, 2, 17)], Mat(st[2], hi=st[4], lo=st[0]), hi='t', lo='b')   # the rim
    c.rect(4, 12, 15, 13, rgb('#2a1a10'))                                            # the dark inside
    cols = ('#d8282e', '#f2c230', '#2f62d8', '#f4f4ee', '#2e9a48')
    for k in range(11):                                                              # the arrows
        bx = 4 + (k * 5) % 12
        lean = ((k * 7) % 5 - 2) * 0.35
        top = 1 + (k * 3) % 5
        for y in range(top, 13):
            c.px(round(bx + lean * (13 - y) / 3), y, rgb('#d9b98a') if (y + k) % 5 else rgb('#b8946a'))
        fx = round(bx + lean * (13 - top) / 3)
        f = tones(cols[k % 5], 0.15)
        c.px(fx, top, f[3]); c.px(fx, top + 1, f[2]); c.px(fx - 1, top + 1, f[1]); c.px(fx, top + 2, f[1])
    return c


def plates_rack():
    """The steel plates' frame: two posts on splayed feet and a beam across, five chains hanging from it (the plates
    themselves are plate.png, the page's: they ring and swing). 70 wide, 32 tall; its foot the middle of its bottom row.
    Returns it, and where each plate's hanging point is (from its top-left)."""
    c = Cv(70, 32)
    st = Mat('#5a5e68', hi='#8a8e98', lo='#2a2d34')
    for x in (3, 64):
        c.part(rows(x, 3, x + 2, 31), st, hi='l', lo='r')
        c.rect(x - 3, 31, x + 5, 31, st.lo); c.rect(x - 2, 30, x + 4, 30, st.base)
    c.part(rows(1, 2, 68, 5), st, hi='t', lo='b')                                    # the beam
    for x in range(4, 67, 6):
        c.px(x, 3, rgb('#a8502a'))                                                   # rust in a line along it
    hangs = []
    for k in range(5):
        x = 11 + k * 12
        for y in range(6, 11):
            c.px(x, y, rgb('#3a3d46') if y % 2 else rgb('#8a8e98'))                  # the chain
        hangs.append((x, 11))
    return c, hangs


PLATE_CELL = (12, 13)


def plate_sheet():
    """One steel plate (frame 0), and the same struck (frame 1: a bright flash where the arrow hit): a disc of mild
    steel shot grey and dull, a fleck of the last paint, its tab at the top with the chain's last link. Each cell is
    PLATE_CELL; it hangs from the middle of its top row."""
    w, h = PLATE_CELL
    c = Cv(w * 2, h)
    for f in range(2):
        ox = f * w
        c.rect(ox + 5, 0, ox + 6, 2, rgb('#3a3d46'))
        stl = tones('#a8adb4' if f == 0 else '#e8ecf0', 0.14)
        for y in range(2, h):
            for x in range(w):
                d = math.hypot(x - 5.5, y - 7.2)
                if d > 5.2:
                    continue
                i = 3 if (x - 5.5) + (y - 7) < -3 else 1 if (x - 5.5) + (y - 7) > 3.5 else 2
                if hsh(x, y, 40) % 6 == 0:
                    i = max(0, i - 1)                                                 # pocked where it has been hit
                c.px(ox + x, y, stl[i])
        c.px(ox + 7, 9, rgb('#e86a2a') if f == 0 else rgb('#ffffff'))
        if f:
            for (dx, dy) in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (2, -2), (-2, 2)):
                c.px(ox + 6 + dx, 7 + dy, rgb('#fffbe0'))
    return c


def deer():
    """The foam deer: a life-size buck in moulded foam, broadside and facing left, its coat in browns with a pale belly
    and a white throat patch, the scoring rings moulded faintly behind its shoulder, the black nose and eye, short antlers,
    standing on a steel base with a stake at each end. Foam patched with tape where it has been shot. 40 wide, 32 tall;
    its foot the middle of its bottom row. Returns it and the middle of its vital rings (from its top-left)."""
    c = Cv(40, 32)
    coat = tones('#a06a3a', 0.15)
    pale = tones('#d8b48a', 0.12)
    # the body: a long oval, the rump, chest
    for y in range(8, 24):
        for x in range(6, 34):
            d = ((x - 21) / 13.5) ** 2 + ((y - 15.5) / 7.2) ** 2
            if d > 1:
                continue
            i = 3 if y < 11 else 1 if y > 20 else 2
            if (x - 21) + (y - 15) < -12:
                i = 4
            if y > 20 and 12 < x < 30:
                c.px(x, y, pale[1 if y > 22 else 2]); continue                      # the pale belly
            if hsh(x, y, 50) % 9 == 0:
                i = max(0, i - 1)
            c.px(x, y, coat[i])
    # the neck and head, up and to the left
    for y in range(2, 14):
        for x in range(2, 14):
            neck = abs((x - 9) - (y - 8) * 0.4) < 3.2 and 5 <= y <= 14
            head = ((x - 6) / 4.2) ** 2 + ((y - 5) / 2.6) ** 2 <= 1
            if neck or head:
                c.px(x, y, coat[3] if y < 7 or x < 6 else coat[2])
    c.rect(1, 5, 2, 6, rgb('#1a1418'))                                              # the nose
    c.px(6, 4, rgb('#1a1418')); c.px(6, 3, rgb('#5a4a3a'))                         # the eye
    c.rect(8, 9, 10, 11, pale[4])                                                    # the white throat patch
    for (x0, y0) in ((7, 2), (9, 2)):                                                # the antlers
        line(c, x0, y0, x0 + 1, y0 - 2, rgb('#e2d2b0')); c.px(x0 + 2, y0 - 2, rgb('#c8b48a')); c.px(x0 - 1, y0 - 1, rgb('#c8b48a'))
    c.rect(10, 1, 11, 2, coat[1])                                                    # its ear
    c.rect(34, 12, 35, 15, pale[4]); c.px(34, 11, coat[2])                          # its tail
    # the legs
    for lx in (10, 13, 28, 31):
        c.part(rows(lx, 22, lx + 1, 28), Mat(coat[1], hi=coat[2], lo=coat[0]), hi='l', lo='r')
        c.rect(lx, 28, lx + 1, 28, rgb('#2a2026'))
    # the vital rings, moulded faintly behind the shoulder; a strip of tape over an old hole
    vx, vy = 14, 15
    for a in range(36):
        t = a * math.pi / 18
        for r in (2.2, 4.4):
            c.tint(round(vx + math.cos(t) * r), round(vy + math.sin(t) * r * 0.9), (60, 30, 16), 0.35)
    c.rect(24, 12, 27, 13, rgb('#c8c4b4')); c.px(24, 12, rgb('#e8e4d8'))
    # the base
    st = Mat('#5a5e68', hi='#8a8e98', lo='#2a2d34')
    c.part(rows(7, 29, 34, 30), st, hi='t', lo='b')
    c.rect(6, 31, 8, 31, st.lo); c.rect(33, 31, 35, 31, st.lo)
    return c, (vx, vy)


def scarecrow():
    """The scarecrow, stood well down the range for the brave: a pine post and crossbar, a sacking head stitched with a
    face (and a wonky smile), straw out of the neck and the cuffs, an old plaid shirt, patched overalls tied at the
    knee, two arrows already stuck in his shirt. The apple on his head is apple.png too (the page's: it gets shot off).
    26 wide, 50 tall; its foot the middle of its bottom row. Returns it and where the apple sits (its foot's middle,
    from the top-left)."""
    c = Cv(26, 50)
    lw = wood(0.1)
    c.part(rows(12, 8, 13, 49), lw, hi='l', lo='r')                                  # the post
    c.part(rows(1, 18, 24, 19), lw, hi='t', lo='b')                                  # the crossbar
    sack = tones('#c8a46a', 0.13)
    for y in range(4, 15):                                                           # the head, a stuffed sack
        for x in range(7, 19):
            d = ((x - 12.5) / 5.6) ** 2 + ((y - 9.5) / 5.4) ** 2
            if d > 1:
                continue
            i = 3 if (x - 12.5) + (y - 9.5) < -4 else 1 if (x - 12.5) + (y - 9.5) > 4 else 2
            if (x + y) % 3 == 0:
                i = max(0, i - 1)                                                    # the weave of the sacking
            c.px(x, y, sack[i])
    c.rect(10, 8, 10, 8, rgb('#1a1418')); c.rect(15, 8, 15, 8, rgb('#1a1418'))      # button eyes
    c.px(10, 7, rgb('#6a5a4a')); c.px(15, 7, rgb('#6a5a4a'))
    for x, y in ((9, 11), (10, 12), (11, 12), (12, 12), (13, 12), (14, 12), (15, 11), (16, 10)):
        c.px(x, y, rgb('#5a2a1a'))                                                   # the stitched smile
    for x in (10, 12, 14):
        c.px(x, 13, rgb('#8a5a3a'))
    c.rect(9, 14, 16, 14, rgb('#8a6a2a'))                                            # the twine at the neck
    straw = tones('#e8c860', 0.12)
    for x in (8, 10, 15, 17):
        c.px(x, 15, straw[3]); c.px(x + (1 if x > 12 else -1), 16, straw[2])
    shirt = tones('#b8302a', 0.15)
    for y in range(15, 31):                                                          # the shirt, arms out along the bar
        for x in range(1, 25):
            arm = 16 <= y <= 21
            body = 6 <= x <= 19
            if not (arm or body) or (y > 21 and not (6 + (y - 22) // 4 <= x <= 19 - (y - 22) // 4)):
                continue
            plaid = ((x // 2) % 3 == 0) or ((y // 2) % 3 == 0)
            i = 3 if y < 18 else 1 if y > 27 else 2
            if x < 3 or x > 22:
                i = min(i, 2)
            col = shirt[i] if not plaid else shade(shirt[i], 0.35)
            if (x // 2) % 3 == 0 and (y // 2) % 3 == 0:
                col = rgb('#2a2026')
            c.px(x, y, col)
    for x, y in ((0, 17), (0, 19), (1, 20), (24, 17), (25, 18), (24, 20)):          # straw out of the cuffs
        c.px(x, y, straw[2 + (x + y) % 2])
    denim = tones('#3a5a8a', 0.15)
    for y in range(29, 42):                                                          # the overalls, legs hanging empty
        for x in range(7, 19):
            if y > 34 and 12 <= x <= 13:
                continue
            c.px(x, y, denim[3 if x < 9 else 1 if x > 16 else 2])
    c.rect(9, 29, 10, 33, denim[1]); c.rect(15, 29, 16, 33, denim[1])              # the bib's straps
    c.rect(9, 33, 9, 33, rgb('#e8c040')); c.rect(16, 33, 16, 33, rgb('#e8c040'))
    c.rect(14, 36, 17, 39, rgb('#8a5a3a')); c.px(14, 36, rgb('#a87a4a'))            # a patch
    for x in (8, 17):
        c.px(x, 42, straw[3]); c.px(x + 1, 43, straw[2])
    for (ax, ay, dx) in ((8, 24, -1), (17, 22, 1)):                                  # two arrows in his shirt
        for i in range(5):
            c.px(ax + dx * i, ay + i // 2, rgb('#d9b98a'))
        c.px(ax + dx * 5, ay + 2, rgb('#f2c230')); c.px(ax + dx * 5, ay + 3, rgb('#d8282e'))
    return c, (12, 4)


APPLE = (7, 7)


def apple():
    """A red apple, lit on its upper left, a stalk and a leaf. APPLE; its foot the middle of its bottom row."""
    c = Cv(*APPLE)
    r = tones('#d8282e', 0.15)
    for y in range(1, 7):
        for x in range(0, 7):
            d = ((x - 3) / 3.3) ** 2 + ((y - 3.9) / 3.0) ** 2
            if d > 1:
                continue
            c.px(x, y, r[4] if (x - 3) + (y - 4) < -3 else r[3] if (x - 3) + (y - 4) < -1 else r[1] if (x - 3) + (y - 4) > 2 else r[2])
    c.px(3, 1, rgb('#4a2a14')); c.px(3, 0, rgb('#4a2a14')); c.px(4, 0, rgb('#4f9e47')); c.px(5, 0, rgb('#74c45e'))
    return c


# ───────────────────────── the flags ─────────────────────────

def flagpole(h=46):
    """A slim white flagpole with a gilt ball on top and a pine stake for its foot. 5 wide, h tall; its foot the middle of
    its bottom row. The flag (flag.png, the page's) hangs from its top on the right, where `top` says."""
    c = Cv(5, h)
    p = Mat('#e8e8e0', hi='#ffffff', lo='#9a9a94')
    c.part(rows(2, 2, 2, h - 3), p, hi='l', lo='r')
    c.px(1, 2, p.hi); c.px(3, h - 6, p.lo)
    c.part([(0, 1, 3), (1, 1, 3)], Mat('#e8c040', hi='#fff0a0', lo='#a07a10'), hi='tl', lo='rb')
    c.part(rows(1, h - 4, 3, h - 1), wood(0.1), hi='l', lo='r')
    c.top = (3, 3)
    return c


FLAG_CELL = (18, 12)
FLAG_N = 4                                          # strengths, one a range of the wind (archery-logic.ts windRange): calm, light, fresh, strong
FLAG_F = 6                                          # frames of its flapping: one loop round (the last runs on into the first)


def flag_sheet():
    """The flag on a pole's top, blowing to the right: rows of FLAG_N strengths (limp, stirring, out, straight out), each
    FLAG_F frames of its flapping. Bright orange with a white band (seen against the woods), lit along the top of each
    ripple, in shade in the troughs. Each cell FLAG_CELL; the pole's top is at (0, 1) of it. The page flips it for a wind
    to the left."""
    w, h = FLAG_CELL
    c = Cv(w * FLAG_F, h * FLAG_N)
    col = tones('#ff7a1a', 0.15)
    band = tones('#f4f4ee', 0.1)
    for s in range(FLAG_N):
        ang = math.radians((78, 50, 24, 5)[s])                # how far it hangs below level
        length = (9, 12, 14, 15)[s]
        amp = (0.4, 0.7, 0.9, 0.8)[s]
        for f in range(FLAG_F):
            ox, oy = f * w, s * h
            best = {}
            steps = length * 4
            for ii in range(steps + 1):
                i = ii / 4
                ph = i * 0.85 - f * (2 * math.pi / FLAG_F)
                wave = math.sin(ph) * amp * min(1.0, i / 3)
                lit = math.cos(ph)
                wide = 5.0 - 1.2 * i / length                  # (narrower towards its fly end)
                for jj in range(int(wide * 4) + 1):
                    j = jj / 4
                    # along the flag (i) and down it (j), turned down by its droop, rippled across
                    x = 1 + i * math.cos(ang) - (j + wave) * math.sin(ang) + (wide - 1) * math.sin(ang) * 0.5
                    y = 1 + i * math.sin(ang) + (j + wave) * math.cos(ang)
                    xi, yi = int(x), int(y)
                    if not (0 <= xi < w and 0 <= yi < h):
                        continue
                    k = 3 if lit > 0.45 else 1 if lit < -0.45 else 2
                    if j < 0.6:
                        k = min(4, k + 1)                     # its top edge catching the light
                    if j > wide - 0.7 or i > length - 0.6:
                        k = max(0, k - 1)
                    tone = band if wide * 0.36 <= j <= wide * 0.62 else col
                    best[(xi, yi)] = tone[k]
            for (xi, yi), cc in best.items():
                c.px(ox + xi, oy + yi, cc)
            c.px(ox, oy + 1, rgb('#9a9a94')); c.px(ox, oy + 2, rgb('#9a9a94'))
    return c


# ───────────────────────── the bow in an archer's hands ─────────────────────────

BOW_CELL = (28, 64)
BOW_FOOT = (14, 62)                                 # where the archer's feet are, in a cell
BOW_N = 4                                           # held down at the side, raised, half drawn, full draw


def bow_sheet():
    """The recurve in an archer's hands, seen from behind them as they face up the range: (0) held down at their left
    side, the string towards them; (1) raised at arm's length in front, the arrow nocked; (2) half drawn; (3) at full
    draw, the string back to the right of their chin, the arrow's point at the bow. The riser in walnut with a sight on
    an arm, the limbs black, the tips flicking forward, the string white. Each cell BOW_CELL; the archer's feet at
    BOW_FOOT."""
    w, h = BOW_CELL
    c = Cv(w * BOW_N, h)
    fx, fy = BOW_FOOT
    limb = rgb('#24242a'); limb_hi = rgb('#5a5a66')
    riser = Mat('#7a4a2a', hi='#b07a44', lo='#4a2a16')
    string = rgb('#f2efe6')
    shaft = rgb('#d9b98a')
    for f in range(BOW_N):
        ox = f * w
        if f == 0:
            gx, gy, half, bend = fx - 9, fy - 22, 17, 0        # the grip; half the bow's length; how far it is drawn
        else:
            gx, gy, half, bend = fx - 4, fy - 33, 19, (0, 0, 3, 6)[f]
        tips = []
        for sgn in (-1, 1):                                    # the limbs, from the riser out to the tips
            for i in range(0, half + 1):
                u = i / half
                x = gx - 2.6 * u * u * (1 + bend * 0.12) + (1.2 if u > 0.9 else 0)
                y = gy + sgn * i
                c.px(ox + round(x), round(y), limb if i > 5 else riser.base)
                if sgn < 0 and i > 5:
                    c.px(ox + round(x) - 1, round(y), limb_hi)
            tips.append((gx - 2.6 * (1 + bend * 0.12) + 1.2, gy + sgn * half))
        c.part(rows(ox + gx - 1, gy - 5, ox + gx + 1, gy + 5), riser, hi='l', lo='r')
        c.rect(ox + gx + 2, gy - 4, ox + gx + 4, gy - 4, rgb('#3a3d46')); c.px(ox + gx + 4, gy - 5, rgb('#ffd21e'))   # the sight on its arm
        # the string: from tip to tip, drawn back to the nock
        nx = gx + 1 + bend * 1.3
        (tx0, ty0), (tx1, ty1) = tips
        line(c, ox + round(tx0) + 1, round(ty0), ox + round(nx), gy, string)
        line(c, ox + round(nx), gy, ox + round(tx1) + 1, round(ty1), string)
        if f >= 1:                                             # the arrow, nocked, pointing away up the range: from the
            ax0, ay0 = round(nx), gy + 1                       # nock at the string, foreshortened, up past the riser
            ax1, ay1 = round(gx) + 1, gy - 6 - f
            line(c, ox + ax0, ay0, ox + ax1, ay1, shaft)
            c.px(ox + ax1, ay1 - 1, rgb('#c8ccd4'))
            c.px(ox + ax0, ay0, rgb('#d8282e')); c.px(ox + ax0 + 1, ay0, rgb('#f2c230')); c.px(ox + ax0, ay0 + 1, rgb('#f2c230'))
    return c


# ───────────────────────── round the range ─────────────────────────

def chalkboard():
    """The scorer's chalkboard on its easel: a big slate in a pine frame (the page writes the records on it), a chalk
    ledge with chalk and a duster, the easel's legs splayed, a heading chalked across the top. 52 wide, 52 tall; its foot
    the middle of its bottom row. Returns it and the slate's writing area [x, y, w, h] (from its top-left)."""
    c = Cv(52, 52)
    lw = wood(0.0)
    for (x0, x1) in ((8, 3), (43, 48)):
        line(c, x0, 2, x1, 51, lw.lo); line(c, x0 + 1, 2, x1 + 1, 51, lw.base); line(c, x0 + 2, 2, x1 + 2, 51, lw.hi if x0 < 20 else lw.lo)
    line(c, 26, 6, 27, 49, shade(lw.lo, 0.25))                                       # the back leg
    c.part(rows(2, 1, 49, 38), lw, hi='tl', lo='rb')                                 # the frame
    slate = tones('#2a3a34', 0.12)
    for y in range(4, 35):
        for x in range(5, 47):
            i = 2
            if hsh(x // 3, y // 2, 60) % 7 == 0:
                i = 3                                                                 # old chalk smeared
            if noise(x, y, 8, 61) > 0.45:
                i = 1
            c.px(x, y, slate[i])
    tiny(c, 26 - tiny_w('SCORES') // 2, 6, 'SCORES', '#e8e4d4')
    line(c, 8, 12, 43, 12, rgb('#a8b0a8'), 2)
    c.part(rows(3, 39, 48, 40), wood(0.15), hi='t', lo='b')                           # the chalk ledge
    c.rect(12, 38, 15, 38, rgb('#f4f4ee')); c.rect(20, 38, 21, 38, rgb('#f2c4d4'))  # chalk
    c.part(rows(34, 37, 40, 38), Mat('#5a4a3a', hi='#8a7a6a', lo='#3a2a1a'), hi='t', lo='b')   # the duster
    return c, (6, 14, 40, 20)


def table():
    """A folding table under the tent: a white top seen from above (scorecards, a pencil, a tin of pins, a lantern's
    place), steel legs. 34 wide, 18 tall; its foot the middle of its bottom row."""
    c = Cv(34, 18)
    top = Mat('#e8e6de', hi='#fafaf4', lo='#b8b6ae')
    c.part(rows(1, 0, 32, 8), top, hi='tl', lo='rb')
    c.rect(1, 9, 32, 10, rgb('#9a988f'))
    for lx in (3, 30):
        c.part(rows(lx, 11, lx + 1, 17), Mat(*STEEL), hi='l', lo='r')
    for (x0, y0, col) in ((4, 2, '#f8f4e0'), (10, 3, '#f8f4e0'), (7, 1, '#fffef8')):
        c.rect(x0, y0, x0 + 5, y0 + 3, rgb(col))                                     # the scorecards
        c.rect(x0 + 1, y0 + 1, x0 + 4, y0 + 1, rgb('#8a9ab8')); c.rect(x0 + 1, y0 + 2, x0 + 3, y0 + 2, rgb('#8a9ab8'))
    line(c, 17, 6, 22, 4, rgb('#f2c230')); c.px(17, 6, rgb('#3a3a40'))             # a pencil
    c.part(rows(25, 2, 28, 5), Mat('#c8ccd4', hi='#ffffff', lo='#7a7e88'), hi='tl', lo='rb')   # the tin of pins
    return c


def tent_bench(w=46):
    """A plain pine bench seen from the front, for under the tent: a thick seat, its front edge lit, legs at each end. w
    wide, 12 tall; its foot the middle of its bottom row."""
    c = Cv(w, 12)
    lw = wood(0.0)
    c.part(rows(0, 0, w - 1, 4), lw, hi='t', lo='b')
    for x in range(6, w - 4, 9):
        c.px(x, 2, lw.lo)                                                            # the grain
    c.rect(0, 5, w - 1, 5, shade(lw.lo, 0.2))
    for lx in (2, w - 5):
        c.part(rows(lx, 6, lx + 2, 11), lw, hi='l', lo='r')
    return c


def back_bench(w=54):
    """A pine bench seen from behind, its sitters facing up the range: (seat, back): the seat's planks seen from above
    (behind them), and the backrest of two rails on posts in front of them. The back is put in front of the sitters."""
    lw = wood(0.0)
    seat = Cv(w, 9)
    for k, y in enumerate((0, 3, 6)):
        seat.part(rows(0, y, w - 1, y + 1), lw if k else wood(-0.05), hi='t', lo='b')
    for x in range(4, w - 2, 11):
        seat.px(x, 1, lw.lo); seat.px(x + 5, 4, lw.lo)
    back = Cv(w, 16)
    back.part(rows(0, 0, w - 1, 2), lw, hi='t', lo='b')
    back.part(rows(0, 5, w - 1, 7), wood(0.08), hi='t', lo='b')
    for x in range(8, w - 6, 13):
        back.px(x, 1, lw.lo); back.px(x + 4, 6, shade(lw.lo, 0.1))
    for lx in (2, w - 5):
        back.part(rows(lx, 0, lx + 2, 15), wood(0.12), hi='l', lo='r')
    for lx in (w // 2 - 1,):
        back.part(rows(lx, 0, lx + 2, 8), wood(0.12), hi='l', lo='r')
    return seat, back


def lane_sign(n, colour):
    """A lane's number on a square board on a stake, in the lane's colour. 11 wide, 20 tall; foot the middle of its
    bottom row."""
    c = Cv(11, 20)
    c.part(rows(5, 9, 6, 19), wood(0.1), hi='l', lo='r')
    col = tones(colour, 0.15)
    c.part(rows(0, 0, 10, 9), Mat(col[2], hi=col[4], lo=col[0]), hi='tl', lo='rb')
    tiny(c, 4, 2, str(n), '#ffffff')
    return c


def dist_stake(text):
    """A white distance stake: a peg with a board on it, the metres in black. Its width fits the text; 15 tall; foot the
    middle of its bottom row."""
    # (a dot of board clear round the figures: they ran into its edges, 2026-11-24)
    w = tiny_w(text) + 6
    c = Cv(w, 15)
    c.part(rows(w // 2 - 1, 9, w // 2, 14), wood(0.1), hi='l', lo='r')
    c.part(rows(0, 0, w - 1, 8), Mat('#f4f2ea', hi='#ffffff', lo='#b8b4a8'), hi='tl', lo='rb')
    tiny(c, 3, 2, text, '#22222a')
    return c


def range_lamp():
    """A range lamp: a short green post at the shooting line with a lamp head tilted up the range, its lens lit. 10 wide,
    18 tall; foot the middle of its bottom row. Returns it and the lens (from its top-left)."""
    c = Cv(10, 18)
    g = Mat('#2f5a44', hi='#4a7a5e', lo='#1d3a2c')
    c.part(rows(4, 6, 5, 17), g, hi='l', lo='r')
    c.part(rows(1, 1, 8, 6), g, hi='tl', lo='rb')
    c.rect(2, 1, 7, 2, rgb('#fffbe0')); c.rect(3, 1, 5, 1, rgb('#ffffff'))
    c.rect(2, 16, 7, 17, shade(g.lo, 0.2))
    return c, (5, 2)


def sign_rules():
    """The range's rules on a board on two legs: a red heading and lines of small print. 34 wide, 30 tall."""
    c = Cv(34, 30)
    for lx in (5, 27):
        c.part(rows(lx, 18, lx + 1, 29), wood(0.1), hi='l', lo='r')
    c.part(rows(0, 0, 33, 19), Mat('#f4f2ea', hi='#ffffff', lo='#b8b4a8'), hi='tl', lo='rb')
    c.rect(1, 1, 32, 7, rgb('#c8282c'))
    tiny(c, 17 - tiny_w('RANGE') // 2, 2, 'RANGE', '#ffffff')                     # (a dot clear of the band all round)
    for k, y in enumerate((10, 13, 16)):
        c.rect(3, y, 30 - (k * 5) % 9, y, rgb('#6a6a74'))
        c.px(3, y, rgb('#c8282c'))
    return c


def straw_pile():
    """Loose straw in a heap, as from a split bale: tufts and stalks, lit on top."""
    c = Cv(22, 9)
    s = tones('#d8b25a', 0.13)
    for y in range(9):
        for x in range(22):
            d = ((x - 11) / 11) ** 2 + ((y - 8) / 7.5) ** 2
            if d > 1 or hsh(x, y, 70) % 5 == 0 and d > 0.7:
                continue
            c.px(x, y, s[4 if y < 3 else 3 if y < 5 else 2 if hsh(x, y, 71) % 3 else 1])
    return c


def wheelbarrow():
    """A wheelbarrow of fresh bales' straw, its tray in green steel seen from above, the wheel in front, handles back."""
    c = Cv(30, 18)
    g = Mat('#2e7a4a', hi='#4a9a64', lo='#1a4a2c')
    c.part([(3, 6, 25), (4, 5, 26)] + rows(5, 5, 26, 12) + [(13, 7, 24)], g, hi='tl', lo='rb')
    s = tones('#e0bc64', 0.12)
    for y in range(2, 10):
        for x in range(7, 25):
            if hsh(x, y, 72) % 3 and abs(x - 16) < 9 - abs(y - 6) // 2:
                c.px(x, y, s[3 if y < 5 else 2 if (x + y) % 3 else 1])
    c.part(rows(0, 11, 4, 12), Mat('#3a3d46', hi='#6a6e78', lo='#1a1c22'), hi='t', lo='b')   # the handles
    c.part(ellipse(28, 13, 1.8, 3.4), Mat('#2a2a30', hi='#5a5a66', lo='#141418'), hi='l', lo='r')   # the wheel
    c.rect(9, 14, 10, 17, rgb('#3a3d46')); c.rect(21, 14, 22, 17, rgb('#3a3d46'))
    return c
