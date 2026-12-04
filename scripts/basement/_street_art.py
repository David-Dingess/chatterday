"""The front yard and street's own kit, for scripts/basement/street.py (a file starting with _ is not a fit-out: the
basement script skips it). Each function returns a canvas of its own (mc.Cv), drawn in the house style: lit from the top
left, a lit edge and a shaded one on every part, texture in the material, the outline put on when it is placed.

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
    return [shade(b, 2 * k), shade(b, k), b, tint(b, k), tint(b, 2 * k)]


# ───────────────────────── the basketball hoop ─────────────────────────

HOOP_W, HOOP_H = 50, 104
HOOP_RIM = (24.5, 30)                    # the middle of the rim, from the hoop's top-left corner
NET_W, NET_H = 20, 17                    # one frame of net.png: the front of the rim and the net under it
NET_AT = (15, 27)                        # where a frame of net.png goes, from the hoop's top-left corner


def hoop():
    """A portable basketball hoop, its backboard to the street: a black water-filled base on two wheels (its top
    lit, the fill cap, the maker's name), a steel pole rising from its back, the backboard on its arm (a white acrylic
    face in a black frame with the red shooter's square, a pad along its foot) and the orange rim on its bracket. The
    net (and the front of the rim) are the page's, so it can swish: net.png."""
    c = Cv(HOOP_W, HOOP_H)
    steel = Mat('#5a5e68', hi='#9aa0ac', lo='#30333a')
    # the pole: up from the back of the base to behind the board, with its height-adjuster collar
    c.part(rows(23, 26, 26, 92), steel, hi='l', lo='r')
    for y in range(30, 92, 9):
        c.px(24, y, tint(steel.hi, 0.2))
    c.part(rows(21, 60, 28, 64), Mat('#22242a', hi='#4a4e58', lo='#121316'), hi='tl', lo='rb')
    c.rect(22, 61, 23, 61, rgb('#c23b3b'))                                            # its red lever
    # the arm out to the board (seen past the board's foot)
    c.part(rows(20, 26, 29, 29), steel, hi='t', lo='b')
    # the backboard: an acrylic face in a black frame, a sheen across it, the shooter's square in red
    frame = Mat('#1e2026', hi='#4a4e58', lo='#0c0d10')
    c.part(rows(1, 0, 48, 25), frame, hi='tl', lo='rb')
    face = [rgb(x) for x in ('#c9d6de', '#dde8ee', '#eef4f7', '#ffffff')]
    for y in range(2, 23):
        for x in range(3, 47):
            k = 2 if (x + y) % 9 else 1
            if 4 < (x - y * 0.8) % 26 < 7:
                k = 3                                                                 # a sheen across the acrylic
            if y > 18:
                k = min(k, 1)                                                         # (its foot, in the pad's shade)
            c.px(x, y, face[k])
    red = rgb('#d8342c')
    c.rect(16, 10, 33, 10, red); c.rect(16, 10, 16, 21, red); c.rect(33, 10, 33, 21, red)    # the shooter's square
    c.rect(3, 2, 46, 2, red); c.rect(3, 22, 46, 22, red); c.rect(3, 2, 3, 22, red); c.rect(46, 2, 46, 22, red)   # the border
    c.rect(17, 11, 32, 11, tint(red, 0.4))
    c.part(rows(2, 23, 47, 26), Mat('#262830', hi='#50545e', lo='#101114'), hi='t', lo='b')         # the pad along its foot
    for x in range(6, 46, 8):
        c.px(x, 24, rgb('#3a3d46'))
    c.rect(20, 3, 29, 3, rgb('#22242a'))                                              # the maker's strip
    for x in range(21, 29, 2):
        c.px(x, 3, rgb('#e8e8e8'))
    # the rim: an orange hoop on its bracket, sticking out toward the street (its near half is the page's: net.png)
    c.part(rows(22, 26, 27, 28), Mat('#c8461c', hi='#f2701e', lo='#7a2a10'), hi='t', lo='b')       # the bracket
    rim_ring(c, HOOP_RIM[0], HOOP_RIM[1], far=True)
    # the base: a black tank, its top seen from above (lit), the fill cap, the maker's name in grey, two wheels
    tank = Mat('#2a2c32', hi='#565a64', lo='#141518')
    c.part([(86, 12, 37), (87, 10, 39)] + rows(9, 88, 40, 91), Mat('#3a3d46', hi='#6a6e7a', lo='#2a2c32'), hi='t', lo='')   # its top
    c.part(mc.ellipse(15, 89, 3, 1.4), Mat('#4a4e58', hi='#8a8e9a', lo='#22242a'), hi='t', lo='b')                     # the fill cap
    c.part(rows(8, 92, 41, 101), tank, hi='l', lo='rb')
    for x in range(14, 36, 3):
        c.rect(x, 95, x + 1, 95, rgb('#7a7e88'))                                      # its name, in grey
    c.rect(9, 99, 40, 99, shade(tank.base, 0.2))
    for wx in (6, 39):                                                                # the wheels at its front corners
        c.part(mc.ellipse(wx + 2, 99, 2.6, 2.6), Mat('#1a1a1e', hi='#3a3a42', lo='#0a0a0c'), hi='tl', lo='rb')
        c.px(wx + 2, 99, rgb('#8a8e96'))
    # the net hanging still, and the near half of the rim (the page lays the same over it, with the ball between, and
    # swaps in the swish)
    n = Cv(NET_W, NET_H)
    n.a[...] = net_sheet().a[:, :NET_W]
    c.paste(n, NET_AT[0], NET_AT[1])
    return c


RIM_RX, RIM_RY = 8, 3


def rim_ring(c, cx, cy, far):
    """Half the rim, a ring of orange rod seen from above and in front: the far half (behind the net, lit along its top)
    or the near half (in front of it, its underside in shade). Two dots thick, so it reads as a rod."""
    rim = [rgb(x) for x in ('#7a2410', '#c8461c', '#ee6a24', '#ffa05a')]
    for i in range(96):
        a = i / 96 * 2 * math.pi
        s = math.sin(a)
        if (s < 0) != far:
            continue
        x, y = round(cx + RIM_RX * math.cos(a)), round(cy + RIM_RY * s)
        lit = math.cos(a) < 0.3
        if far:
            c.px(x, y, rim[3] if lit else rim[2]); c.px(x, y + 1, rim[1])
        else:
            c.px(x, y, rim[2] if lit else rim[1]); c.px(x, y + 1, rim[0])


def net_sheet():
    """The near half of the rim and the net hanging from it, three ways: still, the swish (the net thrown back and
    stretched as the ball goes through), and settling (swinging). Each NET_W x NET_H; laid at NET_AT on the hoop."""
    sheet = Cv(NET_W * 3, NET_H)
    cord, shad, deep = rgb('#f6f6f0'), rgb('#c4c4bc'), rgb('#8a8a84')
    rx, ry = HOOP_RIM[0] - NET_AT[0], HOOP_RIM[1] - NET_AT[1]                         # the rim's middle, in the frame
    for f in range(3):
        c = Cv(NET_W, NET_H)
        top, bot = int(ry) + 1, NET_H - 1 if f == 1 else NET_H - 3
        for y in range(top, bot + 1):
            t = (y - top) / max(1, bot - top)
            half = RIM_RX - 0.5 - (3.2 if f != 1 else 4.6) * t
            sway = round(1.5 * t * t) if f == 2 else 0
            lo, hi = rx - half + sway, rx + half + sway
            for x in range(int(math.floor(lo)), int(math.ceil(hi)) + 1):
                u = x - rx - sway
                # the cords: two sets of diagonals crossing in diamonds
                if (round(u + y * 0.9)) % 3 == 0 or (round(-u + y * 0.9)) % 3 == 0:
                    c.px(x, y, cord if u < -1 else shad if u < 3 else deep)
            c.px(round(lo), y, cord); c.px(round(hi), y, deep)
        if f == 1:                                                                    # thrown back: the foot snapped tight
            c.rect(round(rx) - 3, bot, round(rx) + 3, bot, shad)
        for x in range(round(rx) - 6, round(rx) + 7, 2):                              # the hooks the net hangs from
            c.px(x, top, shad)
        rim_ring(c, rx, ry, far=False)
        sheet.paste(c, f * NET_W, 0)
    return sheet


BALL = 9                                                                              # one frame of ball.png (a 7-dot ball and its outline)


def ball_sheet():
    """The basketball, spinning: four frames of a 7-dot orange ball, lit at the top left, its black seams turning."""
    sheet = Cv(BALL * 4, BALL)
    skin = [rgb(x) for x in ('#8a3a12', '#c8561c', '#e87428', '#f69a4a', '#ffc68a')]
    ink = rgb('#2a1408')
    for f in range(4):
        ox = f * BALL
        cx, cy, r = 4.0, 4.0, 3.5
        for y in range(BALL):
            for x in range(BALL):
                dx, dy = x - cx, y - cy
                d = math.hypot(dx, dy)
                if d > r:
                    continue
                v = -(dx * 0.6 + dy * 0.8) / r + ((hsh(x, y, 9) & 3) - 1.5) * 0.06
                k = 4 if v > 0.75 else 3 if v > 0.25 else 2 if v > -0.35 else 1 if v > -0.8 else 0
                col = skin[k]
                # the seams: one round the middle turning with the frame, and a curved one either side
                a = f * math.pi / 4
                u = dx * math.cos(a) + dy * math.sin(a)
                w = -dx * math.sin(a) + dy * math.cos(a)
                if abs(u) < 0.5 or abs(abs(w) - (2.4 - 0.25 * u * u)) < 0.45:
                    col = ink if k < 3 else shade(skin[1], 0.4)
                sheet.px(ox + x, y, col)
        sheet.px(ox + 3, 2, skin[4])
    return sheet


# ───────────────────────── the mailbox ─────────────────────────

FLAG_W, FLAG_H = 7, 9


def mailbox():
    """The mailbox at the end of the path: a black steel box on a white-painted post, side on, its door at the street
    end with the latch, the house number in white on its side, a brace under it. The flag is the page's (flag.png:
    up if there is post I have not taken in)."""
    c = Cv(22, 32)
    post = Mat('#e9e4d8', hi='#ffffff', lo='#a9a393')
    c.part(rows(9, 12, 12, 31), post, hi='l', lo='r')
    c.rect(9, 30, 12, 31, shade(post.base, 0.2))
    c.part(rows(4, 13, 17, 14), post, hi='t', lo='b')                                 # the arm the box sits on
    line(c, 10, 21, 5, 15, post.lo); line(c, 11, 21, 6, 15, post.base)               # and its brace
    box = Mat('#2a2d38', hi='#5a6070', lo='#14151b')
    c.part([(2, 4, 17), (3, 3, 18), (4, 2, 19)] + rows(2, 5, 19, 12), box, hi='t', lo='rb')
    c.rect(4, 3, 16, 3, rgb('#7a8294'))                                               # the curve of its top, catching the light
    c.part([(3, 2, 3), (4, 1, 3)] + rows(1, 5, 3, 12), Mat('#3a3e4c', hi='#6a7284', lo='#22242e'), hi='tl', lo='b')   # the door
    c.px(1, 8, rgb('#c9ced6')); c.px(0, 8, rgb('#9aa0ac'))                            # its latch
    # the house number, 42, in white
    for x, y in ((8, 6), (8, 7), (8, 8), (9, 8), (10, 6), (10, 7), (10, 8), (10, 9), (10, 10),
                 (12, 6), (13, 6), (14, 6), (14, 7), (13, 8), (12, 9), (12, 10), (13, 10), (14, 10)):
        c.px(x, y, rgb('#f4f1e6'))
    c.rect(5, 12, 18, 12, rgb('#0c0d12'))
    return c


def flag_sheet():
    """The mailbox's red flag: up (there is post) and down (taken in)."""
    c = Cv(FLAG_W * 2, FLAG_H)
    red = Mat('#d8342c', hi='#ff6a4a', lo='#8a1a14')
    arm = rgb('#8a8e96')
    c.rect(1, 3, 1, 8, arm)                                                            # up: the arm stood upright,
    c.part(rows(1, 0, 5, 3), red, hi='t', lo='rb')                                     # the flag at the top
    c.rect(FLAG_W + 0, 7, FLAG_W + 5, 7, arm)                                          # down: lying along the side
    c.part(rows(FLAG_W + 3, 6, FLAG_W + 6, 8), red, hi='t', lo='rb')
    return c


# ───────────────────────── seats and things on the lawn ─────────────────────────

def lawn_chair(web=('#3f8a3c', '#f2efe6')):
    """A folding aluminium lawn chair, facing us: a frame of bright tube, its back and seat woven of plastic webbing in
    two colours (the straps over and under each other), the arms flat on top, the legs splayed in an X under it."""
    c = Cv(24, 28)
    tube = Mat('#c9ced6', hi='#f4f6f9', lo='#7a808a')
    a, b = rgb(web[0]), rgb(web[1])
    # the legs, crossed under the seat (behind it, drawn first)
    line(c, 3, 19, 20, 27, tube.lo); line(c, 20, 19, 3, 27, tube.base)
    # the back: webbing in a frame
    c.part(rows(4, 0, 19, 13), Mat('#c9ced6'), hi='', lo='')
    for y in range(1, 13):
        for x in range(5, 19):
            vertical = (x - 5) // 3 % 2 == 0
            horiz = (y - 1) // 3 % 2 == 0
            over = (((x - 5) // 3) + ((y - 1) // 3)) % 2
            col = a if (horiz if over else vertical) else b
            if (x - 5) % 3 == 2 or (y - 1) % 3 == 2:
                col = shade(col, 0.22)                                                 # where one strap goes under the next
            c.px(x, y, col)
    c.rect(4, 0, 19, 0, tube.hi); c.rect(4, 0, 4, 13, tube.hi); c.rect(19, 0, 19, 13, tube.lo)
    # the seat, seen from above and in front
    for y in range(14, 19):
        for x in range(4, 20):
            col = a if ((x - 4) // 3 + (y - 14) // 2) % 2 else b
            if y == 18:
                col = shade(col, 0.25)
            c.px(x, y, col)
    c.rect(3, 19, 20, 19, tube.base); c.rect(3, 20, 20, 20, tube.lo)                  # the front rail
    for ax in (1, 20):                                                                # the arms
        c.part(rows(ax, 9, ax + 2, 10), tube, hi='t', lo='b')
        c.rect(ax + (0 if ax == 1 else 2), 11, ax + (0 if ax == 1 else 2), 19, tube.lo if ax > 10 else tube.base)
    for fx in (2, 20):
        c.rect(fx, 26, fx + 1, 27, rgb('#3a3d46'))                                    # rubber feet
    return c


def side_table():
    """A little folding wooden table between the chairs: a pitcher of lemonade (lemon slices in it, beaded with cold),
    two glasses, a bowl of chips."""
    c = Cv(20, 20)
    teak = Mat('#a07040', hi='#c8945a', lo='#6a4424')
    c.part(rows(1, 8, 18, 12), teak, hi='tl', lo='b')
    for x in range(2, 18, 4):
        c.rect(x, 9, x, 11, teak.lo)
    c.rect(1, 13, 18, 13, shade(teak.base, 0.3))
    line(c, 3, 14, 16, 19, teak.lo); line(c, 16, 14, 3, 19, teak.base)                # the folding legs
    # the pitcher
    glass = Mat('#f2e27a', hi='#fff6c0', lo='#c8b040')
    c.part(rows(4, 1, 9, 9), glass, hi='l', lo='r')
    c.rect(4, 1, 9, 1, rgb('#f4f6f9')); c.px(5, 3, rgb('#ffffff'))
    c.rect(10, 3, 11, 3, rgb('#d8dce2')); c.rect(11, 4, 11, 6, rgb('#d8dce2')); c.rect(10, 7, 11, 7, rgb('#d8dce2'))   # its handle
    c.px(6, 5, rgb('#f6f0a0')); c.px(7, 6, rgb('#e8d040')); c.px(6, 7, rgb('#f6f0a0'))    # a lemon slice
    # two glasses
    for gx in (12, 15):
        c.part(rows(gx, 5, gx + 2, 9), Mat('#f6e88a', hi='#fffad0', lo='#c8b44a'), hi='l', lo='r')
        c.px(gx, 5, rgb('#ffffff'))
    # a bowl of chips
    c.part(mc.ellipse(14.5, 10, 2.5, 1.2), Mat('#e8a040', hi='#f6c870', lo='#b07020'), hi='t', lo='b')
    return c


def sprinkler():
    """An oscillating lawn sprinkler: a green plastic sled on the grass, and across it the aluminium tube with its row of
    jets, turned by the little motor in the yellow housing at one end. Its water is the page's."""
    c = Cv(22, 9)
    sled = Mat('#2f8a4a', hi='#5ab06a', lo='#1a5a2e')
    c.part([(5, 1, 20), (6, 0, 21), (7, 1, 20)], sled, hi='t', lo='b')
    c.part(rows(0, 4, 3, 7), Mat('#f2c230', hi='#ffe06a', lo='#a8801a'), hi='tl', lo='rb')    # the motor
    c.part(rows(3, 3, 20, 4), Mat('#c9ced6', hi='#f4f6f9', lo='#7a808a'), hi='t', lo='b')   # the tube
    for x in range(5, 20, 2):
        c.px(x, 3, rgb('#4a4e58'))                                                    # its jets
    c.rect(19, 2, 21, 5, sled.base)                                                    # the far bearing
    return c



def bucket():
    """A galvanised bucket left upturned on the lawn for the winter where the sprinkler was: its rim at the foot, its
    ridges catching the light, the handle lying flat beside it."""
    c = Cv(22, 9)
    zinc = Mat('#a8adb4', hi='#dfe3e8', lo='#5f646b')
    c.part([(1, 8, 13), (2, 7, 14)] + rows(6, 3, 15, 6), zinc, hi='tl', lo='rb')
    c.part(rows(5, 7, 16, 8), Mat('#8a8e96', hi='#c3c7cc', lo='#4a4e56'), hi='t', lo='b')       # the rim
    for x in (8, 11, 14):
        c.rect(x, 3, x, 6, zinc.hi if x < 11 else zinc.lo)                                  # its ridges
    line(c, 17, 7, 20, 4, rgb('#6a6e76')); c.px(21, 4, rgb('#6a6e76'))                     # the handle
    return c


# ───────────────────────── the street furniture ─────────────────────────

def hydrant():
    """A fire hydrant: a squat red one with a domed bonnet, a pentagon nut on top, two hose caps on chains and the
    big pumper cap facing the street, bolted to its flange."""
    c = Cv(13, 17)
    m = Mat('#c8302a', hi='#f2604a', lo='#7a1a14')
    c.part(rows(5, 0, 7, 1), Mat('#a8adb4', hi='#dfe3e8', lo='#5f646b'), hi='t', lo='b')    # the nut
    c.part([(2, 4, 8), (3, 3, 9)] + rows(2, 4, 10, 5), m, hi='tl', lo='rb')                  # the bonnet
    c.part(rows(3, 6, 9, 13), m, hi='l', lo='r')                                             # the barrel
    c.rect(2, 6, 10, 6, m.lo)
    for x in (0, 11):                                                                         # the hose caps either side
        c.part(rows(x, 8, x + 1, 10), Mat('#e8e2d0', hi='#ffffff', lo='#a8a290'), hi='t', lo='b')
    c.part(mc.ellipse(6, 10, 2.2, 2), Mat('#e8e2d0', hi='#ffffff', lo='#a8a290'), hi='tl', lo='rb')   # the pumper cap
    c.px(6, 10, rgb('#8a8478'))
    c.px(3, 11, rgb('#d8d2c0')); c.px(9, 11, rgb('#d8d2c0'))                                 # the chains
    c.part(rows(1, 14, 11, 16), m, hi='t', lo='b')                                           # the flange
    for x in (2, 6, 10):
        c.px(x, 15, rgb('#5a1010'))
    return c


def streetlamp(tall=86):
    """A street lamp: a fluted cast-iron post painted dark green on a stepped base, a ladder rest near the top, and a
    lantern on top: a glass acorn globe under a domed cap with a finial. Returns it and where the globe's middle is."""
    c = Cv(17, tall)
    iron = Mat('#2a4a3a', hi='#4a7a5e', lo='#15281e')
    cx = 8
    c.part(rows(4, tall - 7, 12, tall - 1), iron, hi='tl', lo='rb')                   # the base
    c.part(rows(5, tall - 11, 11, tall - 8), iron, hi='tl', lo='rb')
    c.rect(4, tall - 5, 12, tall - 5, iron.lo)
    c.part(rows(cx - 1, 22, cx + 1, tall - 12), iron, hi='l', lo='r')                 # the post, fluted
    for y in range(24, tall - 12, 4):
        c.px(cx, y, iron.base)
    c.part(rows(cx - 4, 26, cx + 4, 27), iron, hi='t', lo='b')                        # the ladder rest
    c.part(rows(cx - 2, 18, cx + 2, 21), iron, hi='tl', lo='rb')                      # the collar under the lantern
    # the acorn globe
    glass = [rgb(x) for x in ('#e8c070', '#f6dc98', '#fff2c8', '#fffbe8')]
    for y in range(6, 18):
        t = (y - 6) / 11
        half = 3.2 + 1.6 * math.sin(t * math.pi * 0.85)
        for x in range(int(round(cx - half)), int(round(cx + half)) + 1):
            u = (x - cx) / max(1, half)
            k = 3 if u < -0.3 and t < 0.6 else 2 if u < 0.4 else 1 if u < 0.8 else 0
            c.px(x, y, glass[k])
    c.part([(1, cx - 1, cx + 1), (2, cx - 3, cx + 3), (3, cx - 4, cx + 4), (4, cx - 5, cx + 5), (5, cx - 5, cx + 5)], iron, hi='t', lo='b')   # the cap
    c.px(cx, 0, iron.hi)
    c.globe = (cx, 11)
    return c


def drain():
    """A storm drain in the kerb: the slot in the kerb's face, and its iron grate in the gutter."""
    c = Cv(22, 8)
    c.rect(1, 0, 20, 2, rgb('#1a1a1e'))                                                # the slot under the kerb's lip
    c.rect(1, 0, 20, 0, rgb('#0c0c10'))
    grate = Mat('#3a3a40', hi='#6a6a72', lo='#1a1a1e')
    c.part(rows(2, 3, 19, 7), grate, hi='t', lo='b')
    for x in range(4, 19, 3):
        c.rect(x, 4, x, 6, rgb('#0e0e12'))
    return c


def car_rear(body='#b8282a'):
    """The car parked in the drive, nose in, seen from behind and above, as everything here is: the bonnet far up the
    drive, the windscreen past the roof, the roof lit along its left, the doors' shoulders either side of the glass,
    the rear window sloping down to the boot, the tail lights wrapped round its corners, the plate, the bumper, the
    tyres under its sills and the wing mirrors standing out from its sides."""
    w, h = 42, 64
    c = Cv(w, h)
    b = tones(body, 0.14)
    glass = [rgb(x) for x in ('#16202c', '#24324a', '#3c5470', '#7a98b8', '#b8d0e4')]

    def body_span(y):
        """How far in from the sides the body is on row y: rounded at the bonnet's front corners and the back's."""
        if y < 5:
            return 6 - y
        if y > h - 8:
            return 1 + (y - (h - 8)) // 3
        return 1
    # the body's shape: the bonnet and the shoulders, lit down the left, in shade down the right
    for y in range(0, h - 4):
        i = body_span(y)
        for x in range(i, w - i):
            u = (x - i) / max(1, w - 2 * i - 1)
            k = 3 if u < 0.1 else 1 if u > 0.88 else 2
            if y < 2:
                k = 4 if u < 0.6 else 3
            c.px(x, y, b[k])
    for x in range(8, w - 8):                                                          # the bonnet's crease and its sheen
        c.px(x, 7, b[1] if x % 2 else b[2])
    c.rect(9, 3, 20, 3, b[4])
    # the greenhouse: windscreen, roof, rear window, narrower than the body
    for y in range(10, 18):                                                            # the windscreen, glimpsed past the roof
        i = 7 + (17 - y) // 3
        for x in range(i, w - i):
            c.px(x, y, glass[1] if (x - y) % 9 > 1 else glass[3])
    roof = Mat(b[2], hi=b[4], lo=b[1])
    c.part([(18, 9, w - 10), (19, 8, w - 9)] + rows(7, 20, w - 8, 31), roof, hi='tl', lo='r')
    c.rect(10, 21, 22, 21, tint(b[4], 0.3))                                            # the sun on it
    c.rect(w - 9, 21, w - 9, 31, b[0])
    for y in range(32, 43):                                                            # the rear window, sloping down
        i = 7 - (y - 32) // 4
        for x in range(i, w - i):
            g = glass[2] if (x + y) % 11 > 2 else glass[4]
            if x > w - i - 4:
                g = glass[1]
            c.px(x, y, g)
        c.px(i - 1, y, b[3]); c.px(w - i, y, b[0])
    c.rect(8, 32, w - 9, 32, glass[0])
    c.rect(15, 33, 26, 33, rgb('#d83a3a'))                                             # the high brake light
    for x in (2, w - 3):                                                               # the side glass, edge on
        c.rect(x, 18, x, 40, glass[3] if x == 2 else glass[0])
    # the boot and the back
    c.part(rows(3, 43, w - 4, 49), Mat(b[2], hi=b[4], lo=b[1]), hi='t', lo='r')
    c.rect(4, 50, w - 5, 50, b[0])                                                     # the boot lid's edge
    c.part(rows(2, 51, w - 3, 57), Mat(b[1], hi=b[3], lo=b[0]), hi='t', lo='rb')
    for x0, x1 in ((2, 9), (w - 10, w - 3)):                                           # the tail lights, round the corners
        c.part(rows(x0, 51, x1, 54), Mat('#c8202a', hi='#ff6a60', lo='#7a0a10'), hi='t', lo='b')
        c.rect(x0 + 1, 52, x0 + 3, 52, rgb('#ffc0b0'))
        c.rect(x0, 55, x1, 55, rgb('#f2a03a'))                                         # the indicators
    c.part(rows(16, 52, 25, 55), Mat('#f4f1e6', hi='#ffffff', lo='#b9b3a3'), hi='t', lo='b')   # the plate
    for x in range(17, 25, 2):
        c.px(x, 53, rgb('#2f4a8a'))
    c.part([(58, 2, w - 3), (59, 1, w - 2), (60, 2, w - 3)], Mat('#2a2c32', hi='#55585f', lo='#141518'), hi='t', lo='b')   # the bumper
    c.px(8, 61, rgb('#6a6e76')); c.px(9, 61, rgb('#3a3d44'))                           # the exhaust
    for x0 in (2, w - 9):                                                              # the tyres under it
        c.rect(x0, 59, x0 + 6, 63, rgb('#141418'))
        c.rect(x0 + 1, 61, x0 + 5, 61, rgb('#2a2a30'))
    for mx in (0, w - 3):                                                              # the wing mirrors
        c.part(rows(mx, 14, mx + 2, 17), Mat(b[2], hi=b[4], lo=b[0]), hi='t', lo='b')
    return c


def bike():
    """A kid's bike dropped on the grass, lying on its side: two wheels with their spokes and knobbly tyres, a red frame,
    the handlebars twisted round with streamers on the grips, the saddle, a bell."""
    c = Cv(36, 16)
    tyre, spoke = rgb('#22222a'), rgb('#b8bdc4')
    for cx in (7, 28):
        for i in range(48):
            a = i / 48 * 2 * math.pi
            c.px(round(cx + 6 * math.cos(a)), round(8 + 4.2 * math.sin(a)), tyre)
            c.px(round(cx + 5 * math.cos(a)), round(8 + 3.4 * math.sin(a)), rgb('#3a3a44') if i % 4 else rgb('#55555f'))
        for k in range(6):
            a = k / 6 * math.pi
            line(c, round(cx - 4 * math.cos(a)), round(8 - 2.6 * math.sin(a)), round(cx + 4 * math.cos(a)), round(8 + 2.6 * math.sin(a)), spoke)
        c.px(cx, 8, rgb('#5a5e66'))
    red = rgb('#d8342c'); lo = rgb('#8a1a14')
    line(c, 7, 8, 17, 5, red); line(c, 17, 5, 28, 8, red); line(c, 17, 5, 22, 3, red); line(c, 12, 4, 17, 5, lo)
    line(c, 7, 8, 12, 4, red); line(c, 7, 9, 17, 6, lo)
    c.rect(10, 2, 14, 3, rgb('#22222a')); c.rect(10, 2, 12, 2, rgb('#4a4a54'))          # the saddle
    line(c, 22, 3, 25, 1, rgb('#c9ced6')); line(c, 25, 1, 21, 0, rgb('#c9ced6'))       # the bars
    c.px(20, 0, rgb('#f07ab0')); c.px(19, 1, rgb('#7ad0e8')); c.px(26, 2, rgb('#f07ab0')); c.px(27, 3, rgb('#7ad0e8'))   # streamers
    c.px(24, 2, rgb('#f2c230'))                                                        # the bell
    return c


# ───────────────────────── the traffic (the page drives it) ─────────────────────────

CAR_W, CAR_H = 94, 41                                                              # (each car 92 by 40, a dot in from its cell's edges for the outline)
CAR_TOP = 4                                                                        # rows of roof and bonnet seen from above, over its side
CAR_LAMP = 24                                                                       # the row its headlight is on


def _inside(pts, x, y):
    px, py, hit = x + 0.5, y + 0.5, False
    for i in range(len(pts)):
        (x0, y0), (x1, y1) = pts[i], pts[i - 1]
        if (y0 > py) != (y1 > py) and px < x0 + (py - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def _fill(c, pts, mat):
    """A shape (a polygon) in a material, lit along its top and left edges, shaded along its right and bottom, and a
    little darker toward its foot (a car's sides curve under). Returns the set of its dots."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    dots = {(x, y) for y in range(int(min(ys)), int(max(ys)) + 1) for x in range(int(min(xs)), int(max(xs)) + 1) if _inside(pts, x, y)}
    y0, y1 = min(ys), max(ys)
    for (x, y) in dots:
        col = mat.base
        if (x, y - 1) not in dots:
            col = mat.hi
        elif (x, y + 1) not in dots or (x + 1, y) not in dots:
            col = mat.lo
        elif (x - 1, y) not in dots:
            col = mix(mat.base, mat.hi, 0.5)
        elif (y - y0) / max(1, y1 - y0) > 0.72:
            col = mix(mat.base, mat.lo, 0.45)
        elif (x - y * 2) % 31 in (0, 1, 2) and (y - y0) / max(1, y1 - y0) < 0.6:
            col = mix(mat.base, mat.hi, 0.4)                                           # a sheen down the panels
        elif hsh(x, y, 940) % 17 == 0:
            col = mix(mat.base, mat.lo, 0.15)                                          # (the paint's own grain)
        c.px(x, y, col)
    return dots


def _glass(c, pts, dark=False):
    """A window: tinted glass, the sky caught in it in slanting streaks, darker at its foot."""
    g = [rgb(x) for x in ('#1e2a3a', '#2e3e52', '#4a6482', '#9ab8d4')]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        for x in range(int(min(xs)), int(max(xs)) + 1):
            if _inside(pts, x, y):
                k = 1 if dark else 2
                if (x - y) % 11 in (0, 1) and not dark:
                    k = 3
                if y >= max(ys) - 1:
                    k = 0
                c.px(x, y, g[k])


def _wheel(c, cx, cy, r):
    """A wheel in its arch: the arch's dark, the tyre, the hub lit at the top left, its nuts."""
    for y, x0, x1 in ellipse(cx, cy, r + 1.6, r + 1.6):
        if y <= cy:
            for x in range(x0, x1 + 1):
                c.px(x, y, rgb('#121216'))
    c.part(ellipse(cx, cy, r, r), Mat('#26262c', hi='#4e4e58', lo='#101014'), hi='t', lo='b')
    c.part(ellipse(cx, cy, r * 0.5, r * 0.5), Mat('#b8bdc4', hi='#eef0f3', lo='#6a6e76'), hi='tl', lo='rb')
    c.px(cx, cy, rgb('#4a4e58'))
    for a in range(0, 360, 72):
        c.px(round(cx + r * 0.32 * math.cos(math.radians(a))), round(cy + r * 0.32 * math.sin(math.radians(a))), rgb('#8a8e96'))


def cars_sheet():
    """The cars that go by, side on, their noses to the left (the page turns round the ones going the other way): a
    red saloon, a teal hatchback, a cream pickup with its load bed, and a yellow taxi with its roof sign and chequered
    band. Each CAR_W x CAR_H, its tyres on the bottom row: long and low, lit along the top, the glass catching the sky,
    door seams and handles, a mirror, the lamps at each end, the bumpers and the sills' shadow."""
    sheet = Cv(CAR_W * 4, CAR_H)
    saloon = [(2, 25), (2, 20), (5, 17), (25, 15), (34, 6), (61, 5), (71, 14), (87, 15), (90, 18), (90, 27), (87, 30), (4, 30)]
    hatch = [(2, 25), (2, 20), (5, 17), (23, 15), (32, 6), (72, 5), (81, 8), (88, 15), (90, 18), (90, 27), (87, 30), (4, 30)]
    pickup = [(2, 25), (2, 19), (5, 16), (21, 15), (29, 5), (47, 5), (49, 15), (90, 15), (90, 28), (87, 30), (4, 30)]
    for k, (kind, body) in enumerate((('saloon', '#c42a2a'), ('hatch', '#2a8a8a'), ('pickup', '#e6dcc0'), ('taxi', '#f2c230'))):
        c = Cv(CAR_W, CAR_H)
        m = Mat(body, hi=tint(rgb(body), 0.45), lo=shade(rgb(body), 0.32))
        shape = pickup if kind == 'pickup' else hatch if kind == 'hatch' else saloon
        _fill(c, shape, m)
        if kind == 'pickup':
            _glass(c, [(25, 14), (31, 7), (45, 7), (45, 14)])
            c.rect(49, 15, 89, 16, shade(m.base, 0.5))                                         # the bed, open, its rail
            c.rect(49, 14, 89, 14, m.hi)
            c.rect(88, 15, 89, 27, m.lo)                                                       # the tailgate
            c.part(rows(56, 11, 68, 14), Mat('#8a6a46', hi='#b08a5a', lo='#5a4430'), hi='t', lo='b')   # a crate in the back
            seams = (47,)
        elif kind == 'hatch':
            _glass(c, [(27, 15), (34, 8), (49, 8), (49, 15)]); _glass(c, [(51, 8), (68, 8), (68, 15), (51, 15)])
            _glass(c, [(70, 8), (78, 9), (82, 14), (70, 15)], dark=True)
            seams = (50, 69)
        else:
            _glass(c, [(29, 15), (36, 8), (48, 8), (48, 15)]); _glass(c, [(50, 8), (60, 8), (67, 15), (50, 15)])
            seams = (49, 68)
        for sx in seams:                                                                       # the doors' seams and pillars
            c.rect(sx, 7, sx, 27, m.lo)
        for hx in ((40, 60) if kind != 'pickup' else (38,)):
            c.rect(hx, 19, hx + 3, 19, rgb('#22242a')); c.rect(hx, 18, hx + 3, 18, tint(m.base, 0.5))   # the handles
        c.rect(5, 18, 86, 18, tint(m.base, 0.3))                                               # the shoulder crease, lit
        c.rect(5, 19, 86, 19, shade(m.base, 0.12))
        if kind == 'taxi':
            c.part(rows(41, 1, 52, 4), Mat('#f4f1e6', hi='#ffffff', lo='#b9b3a3'), hi='t', lo='b')       # the roof sign
            c.rect(43, 2, 50, 3, rgb('#22242a')); c.rect(44, 2, 44, 3, rgb('#f2c230')); c.rect(47, 2, 48, 2, rgb('#f2c230'))
            for x in range(5, 87, 3):
                c.px(x, 22, rgb('#22242a')); c.px(x + 1, 23, rgb('#22242a'))                  # the chequered band
        c.part(rows(25, 12, 28, 14), Mat(m.base, hi=m.hi, lo=m.lo), hi='t', lo='b')            # the wing mirror
        c.rect(1, 19, 3, 22, rgb('#fff6c8')); c.px(1, 20, rgb('#ffffff'))                     # the headlight
        c.rect(88, 18, 90, 22, rgb('#e5484d')); c.px(89, 19, rgb('#ffb0a0'))                  # the tail light
        c.rect(0, 25, 6, 28, rgb('#4a4e56')); c.rect(0, 25, 6, 25, rgb('#8a8e96'))            # the bumpers
        c.rect(85, 25, 91, 28, rgb('#4a4e56')); c.rect(85, 25, 91, 25, rgb('#8a8e96'))
        c.rect(8, 29, 84, 29, shade(m.base, 0.45))                                             # the sill, in shadow
        _wheel(c, 19, 29, 6)
        _wheel(c, 72, 29, 6)
        # seen a little from above: over the side, the strip of the roof, the bonnet and the boot (and the glass of the
        # sloping screens), lit toward the front, a light line along the near edge where the top turns down into the side
        top = Cv(CAR_W, CAR_H)
        top.paste(c, 0, CAR_TOP)
        for x in range(CAR_W):
            col_y = next((y for y in range(CAR_H) if top.get(x, y)), None)
            if col_y is None or col_y > CAR_H - 12:
                continue
            first = top.get(x, col_y)
            on_glass = first in [rgb(g) for g in ('#1e2a3a', '#2e3e52', '#4a6482', '#9ab8d4')]
            for d in range(1, CAR_TOP + 1):
                u = x / CAR_W
                if on_glass:
                    col = mix(rgb('#7a98b8'), rgb('#b8d0e4'), 1 - d / CAR_TOP)
                else:
                    col = mix(m.hi, m.base, 0.15 + 0.5 * u)
                    if d == CAR_TOP:
                        col = shade(col, 0.15)                                         # (its far edge)
                top.px(x, col_y - d, col)
            if not on_glass:
                top.px(x, col_y, tint(m.hi, 0.3))                                      # the edge, catching the light
        sheet.paste(top, k * CAR_W + 1, 0)
    return sheet
