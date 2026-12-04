"""The batting cages' own kit, for scripts/basement/cages.py (a file starting with _ is not a fit-out: the basement script
skips it). Each function returns a canvas of its own (mc.Cv) drawn in the house style: lit from the top left, a lit edge
and a shaded one on every part, the outline put on when it is placed. The sheets at the bottom (the machine's arm, the
bat, the ball, the token) are pictures for the page (client/src/basement/cages.tsx), which moves them.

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


def mat(col, k=0.3):
    b = rgb(col)
    return Mat(b, hi=tint(b, k), lo=shade(b, k + 0.05))


def word(c, x, y, text, col, k=1, edge=None):
    mc.sign(c, x, y, text, k, rgb(col) if isinstance(col, str) else col, edge=edge)


# a 3 x 5 font for the small print (the snack menu, the token machine's price)
TINY = {
    'A': '010 101 111 101 101', 'B': '110 101 110 101 110', 'C': '011 100 100 100 011', 'D': '110 101 101 101 110',
    'E': '111 100 110 100 111', 'F': '111 100 110 100 100', 'G': '011 100 101 101 011', 'H': '101 101 111 101 101',
    'I': '111 010 010 010 111', 'K': '101 101 110 101 101', 'L': '100 100 100 100 111', 'M': '101 111 111 101 101',
    'N': '110 101 101 101 101', 'O': '010 101 101 101 010', 'P': '110 101 110 100 100', 'R': '110 101 110 101 101',
    'S': '011 100 010 001 110', 'T': '111 010 010 010 010', 'U': '101 101 101 101 111', 'W': '101 101 111 111 101',
    'Y': '101 101 010 010 010', 'Z': '111 001 010 100 111', 'J': '001 001 001 101 010', 'V': '101 101 101 101 010',
    '0': '111 101 101 101 111', '1': '010 110 010 010 111', '2': '110 001 010 100 111', '3': '110 001 010 001 110',
    '4': '101 101 111 001 001', '5': '111 100 110 001 110', '6': '011 100 111 101 111', '7': '111 001 010 010 010',
    '8': '111 101 111 101 111', '9': '111 101 111 001 110', '$': '011 110 010 011 110', '.': '000 000 000 000 010',
    ' ': '000 000 000 000 000', '-': '000 000 111 000 000', '!': '010 010 010 000 010', '/': '001 001 010 100 100',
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


# ───────────────────────── in the cages ─────────────────────────

MACH_W, MACH_H = 30, 34
PIVOT = (21, 9)                     # the arm's hub, from the machine's top-left


def machine():
    """The pitching machine, an arm machine of the old kind, seen from the front and a little above: a squat olive
    housing on a steel stand with two wheels, the motor's cowl at its back, a wire hopper on top heaped with balls and a
    chute down from it to the hub of the arm on the right (the arm itself is the page's: see arm_sheet), a dial and a
    red switch on its face, the maker's plate. MACH_W x MACH_H; its foot is the middle of its bottom row."""
    c = Cv(MACH_W, MACH_H)
    olive = Mat('#5e6e3a', hi='#8ea05a', lo='#3a4626')
    steel = Mat('#9aa0a8', hi='#d6dae0', lo='#5a5e68')
    dark = rgb('#22242a')
    # the stand: splayed legs and a cross bar, two little wheels at the front
    for lx, dx in ((5, -1), (23, 1)):
        for k in range(9):
            c.px(lx + (dx * k) // 4, 24 + k, steel.lo if k % 3 else steel.base)
            c.px(lx + 1 + (dx * k) // 4, 24 + k, steel.base)
    c.rect(6, 28, 23, 28, steel.lo); c.rect(6, 27, 23, 27, steel.base)
    for wx in (3, 25):
        c.part(ellipse(wx, 31, 2.2, 2.2), Mat('#2a2a30', hi='#56565e', lo='#141418'), hi='t', lo='b')
        c.px(wx, 31, rgb('#9aa0a8'))
    # the housing: its top seen from above, its face toward us
    c.part(rows(3, 12, 25, 14), Mat(olive.hi, hi=tint(olive.hi, 0.25), lo=olive.base), hi='t', lo='')
    c.part(rows(3, 15, 25, 25), olive, hi='l', lo='rb')
    c.rect(4, 15, 24, 15, tint(olive.base, 0.15))
    for y in range(17, 25, 2):                                                       # louvres down its side
        c.rect(20, y, 23, y, olive.lo)
    c.part(rows(6, 17, 11, 21), Mat('#e8e2c8', hi='#ffffff', lo='#a8a288'), hi='tl', lo='rb')   # the speed dial
    line(c, 8, 20, 10, 18, rgb('#c8282c'))
    c.px(8, 19, dark)
    c.part(rows(13, 18, 15, 20), Mat('#d8282e', hi='#ff6a5a', lo='#8a1a14'), hi='tl', lo='rb')  # the switch
    c.rect(6, 23, 12, 23, rgb('#c8b878')); c.px(7, 23, rgb('#8a7a48')); c.px(10, 23, rgb('#8a7a48'))   # the maker's plate
    # the motor's cowl, behind and to the left
    c.part([(9, 2, 9), (10, 1, 10)] + rows(1, 11, 10, 13), steel, hi='tl', lo='b')
    for x in range(2, 10, 2):
        c.px(x, 11, steel.lo)
    # the hopper: a wire basket, heaped with balls, a chute down to the hub
    wire = rgb('#3a3d46')
    c.rect(6, 1, 18, 1, wire); c.rect(7, 9, 17, 9, wire)
    for k, x in enumerate(range(6, 19, 3)):
        line(c, x, 1, x + (1 if x < 12 else -1), 9, wire)
    for k in range(14):                                                              # the balls heaped in it
        bx, by = 7 + (hsh(k, 1, 800) % 11), 0 + (hsh(k, 2, 800) % 7)
        c.px(bx, by, rgb('#f4f2ea')); c.px(bx + 1, by, rgb('#dedad0'))
        c.px(bx, by + 1, rgb('#cfcac0'))
        if k % 3 == 0:
            c.px(bx + 1, by + 1, rgb('#c8282c'))
    c.rect(18, 7, 20, 7, steel.base); c.rect(18, 8, 20, 8, steel.lo)                 # the chute to the hub
    # the hub the arm turns on: a drum on the right of the housing
    c.part(ellipse(PIVOT[0], PIVOT[1] + 3, 4, 4), Mat('#3a3d46', hi='#6a6e78', lo='#1a1c22'), hi='tl', lo='rb')
    c.part(ellipse(PIVOT[0], PIVOT[1] + 3, 1.8, 1.8), steel, hi='tl', lo='rb')
    return c


ARM_N, ARM_CELL = 16, 32


def arm_sheet():
    """The machine's arm, at ARM_N angles (frame k: the arm's tip at k / ARM_N of a turn, 0 pointing at the batter, a
    quarter straight up, a half straight back), each ARM_CELL square with the hub at its middle. The arm turns in the
    line of the pitch, so it is seen end on: pointing at us it is short and below the hub, straight up it is long. A
    steel bar, lit along one side, and the cup at its tip that holds the ball."""
    sheet = Cv(ARM_CELL * ARM_N, ARM_CELL)
    steel = rgb('#b8bdc4'); hi = rgb('#eef0f3'); lo = rgb('#5a5e68'); cup = rgb('#2a2c32')
    L = 13
    for k in range(ARM_N):
        a = 2 * math.pi * k / ARM_N
        ox, oy = k * ARM_CELL + ARM_CELL // 2, ARM_CELL // 2
        tx = ox + 1.5 * math.cos(a) + 2.2 * math.sin(a) * 0.4
        ty = oy + L * 0.55 * math.cos(a) - L * math.sin(a)
        n = max(2, int(math.hypot(tx - ox, ty - oy) * 2))
        for i in range(n + 1):
            u = i / n
            x, y = ox + (tx - ox) * u, oy + (ty - oy) * u
            sheet.px(round(x), round(y), steel)
            sheet.px(round(x) + 1, round(y), lo)
            sheet.px(round(x) - 1, round(y), hi if u > 0.1 else steel)
        # the cup at its tip, and a stub of the counterweight behind the hub
        sheet.rect(round(tx) - 1, round(ty) - 1, round(tx) + 1, round(ty) + 1, cup)
        sheet.px(round(tx) - 1, round(ty) - 1, rgb('#6a6e78'))
        bx, by = ox - (tx - ox) * 0.25, oy - (ty - oy) * 0.25
        sheet.rect(round(bx) - 1, round(by) - 1, round(bx) + 1, round(by) + 1, rgb('#3a3d46'))
        sheet.px(ox, oy, rgb('#e8e2c0'))
    return sheet


SCREEN_W, SCREEN_H = 28, 21


def l_screen():
    """The L-screen in front of the machine: a steel frame of square tube, dark green netting in it (the mesh drawn dot
    by dot), a black pad along its top, and the notch cut out of its top right where the arm throws over it. Its foot
    rails rest on the turf."""
    c = Cv(SCREEN_W, SCREEN_H)
    steel = Mat('#8a9098', hi='#c8ccd2', lo='#4a4e58')
    net = rgb('#2a4030'); net2 = rgb('#3c5a42')
    notch = (17, 0, 27, 8)
    for y in range(3, SCREEN_H - 3):
        for x in range(2, SCREEN_W - 2):
            if notch[0] <= x <= notch[2] and y <= notch[3] + 1:
                continue
            if (x + y) % 3 == 0 or (x - y) % 3 == 0:
                c.px(x, y, net if (x + y) % 6 else net2)
    # the frame: its posts, its top (with the notch) and the rails at its foot
    c.part(rows(0, 0, 2, SCREEN_H - 2), steel, hi='l', lo='r')
    c.part(rows(SCREEN_W - 3, 9, SCREEN_W - 1, SCREEN_H - 2), steel, hi='l', lo='r')
    c.part(rows(15, 0, 17, 10), steel, hi='l', lo='r')
    c.part(rows(0, 0, 17, 2), Mat('#2a2a30', hi='#5a5a64', lo='#141418'), hi='t', lo='b')        # the pad
    c.part(rows(15, 8, SCREEN_W - 1, 10), Mat('#2a2a30', hi='#5a5a64', lo='#141418'), hi='t', lo='b')
    c.part(rows(0, SCREEN_H - 3, SCREEN_W - 1, SCREEN_H - 2), steel, hi='t', lo='b')
    c.rect(1, SCREEN_H - 1, SCREEN_W - 2, SCREEN_H - 1, shade(steel.lo, 0.3))
    # a ball stuck in the net, and the scuffs where they hit it
    c.part(ellipse(8, 12, 1.4, 1.4), Mat('#f4f2ea', hi='#ffffff', lo='#bdb8ac'), hi='tl', lo='rb')
    for k in range(5):
        c.px(4 + hsh(k, 1, 810) % 10, 5 + hsh(k, 2, 810) % 10, rgb('#5a7058'))
    return c


def home_run_sign():
    """The HOME RUN target at the back of a cage, high on the net: a red board edged in white, the words in white with a
    shadow, a bullseye at each end, and the dents of every ball that has found it. 54 x 15."""
    c = Cv(54, 15)
    red = Mat('#c8282c', hi='#f05a4a', lo='#7a1414')
    c.part(rows(0, 0, 53, 14), Mat('#f4f2ea', hi='#ffffff', lo='#b8b4a8'), hi='tl', lo='rb')
    c.part(rows(1, 1, 52, 13), red, hi='tl', lo='rb')
    t = Cv(54, 15)
    mc.sign(t, 4, 4, 'HOME RUN', 1, rgb('#5a0c0c'))
    c.paste(t, 1, 1)
    mc.sign(c, 4, 4, 'HOME RUN', 1, rgb('#ffffff'))
    for x in range(5, 51, 6):                                                            # dents
        if hsh(x, 3, 820) % 3 == 0:
            c.px(x, 2 + hsh(x, 4, 820) % 11, red.lo)
    return c


PAD_W, PAD_H = 19, 23


def backstop_pad():
    """The padded backstop behind the plate, hung low on the near net: green vinyl buttoned in panels, the strike zone
    painted on it long ago and worn half away by the balls, scuffs in the middle of it, the straps it hangs by."""
    c = Cv(PAD_W, PAD_H)
    g = Mat('#2e5a3a', hi='#4e8a5a', lo='#1a3622')
    c.part(rows(0, 2, PAD_W - 1, PAD_H - 1), g, hi='tl', lo='rb')
    for y in (8, 15):
        c.rect(1, y, PAD_W - 2, y, g.lo); c.rect(1, y + 1, PAD_W - 2, y + 1, tint(g.base, 0.08))
    for x in (2, PAD_W - 3):
        c.rect(x, 0, x, 2, rgb('#1a1a20'))                                                # the straps
    zone = rgb('#d8dccc')
    for y in range(5, 19):
        for x in range(4, 15):
            if (x in (4, 14) or y in (5, 18)) and hsh(x, y, 830) % 4:
                c.px(x, y, mix(zone, g.base, 0.35 + 0.3 * (hsh(x, y, 831) % 2)))
    for k in range(7):                                                                  # the scuffs, mostly in the middle
        x, y = 6 + hsh(k, 1, 832) % 7, 8 + hsh(k, 2, 832) % 8
        c.px(x, y, rgb('#8a9a7e')); c.px(x + 1, y, rgb('#6a7a5e'))
    return c


def speed_board(text, colour):
    """The board over a cage's door: a black box on two stubby legs, a row of bulbs round its edge (dark until the page
    lights them), the speed in amber. Returns it and where each bulb is (from its top-left)."""
    w = mc.sign_width(text) + 10
    c = Cv(w, 19)
    box = Mat('#1c1c22', hi='#3a3a44', lo='#0c0c10')
    c.part(rows(0, 0, w - 1, 14), box, hi='tl', lo='rb')
    c.rect(1, 1, w - 2, 1, rgb('#4a4a54'))
    bulbs = []
    for x in range(2, w - 2, 3):
        bulbs += [(x, 2), (w - 1 - x, 12)]
    for y in range(5, 11, 3):
        bulbs += [(1, y), (w - 2, y)]
    for (x, y) in bulbs:
        c.px(x, y, rgb('#6a5a3a'))
    t = Cv(w, 19)
    mc.sign(t, 5, 4, text, 1, rgb(colour))
    for y in range(19):
        for x in range(w):
            col = t.get(x, y)
            if col:
                c.px(x, y, col if y > 4 else tint(col, 0.3))
    for lx in (4, w - 6):
        c.part(rows(lx, 15, lx + 1, 18), Mat('#5a5e68', hi='#9aa0a8', lo='#3a3d46'), hi='l', lo='r')
    return c, bulbs


def ball_bucket(full=True):
    """An orange five-gallon bucket of balls, a white handle over it."""
    c = Cv(13, 14)
    o = Mat('#e8762a', hi='#ffa050', lo='#a84c14')
    c.part([(3, 1, 11)] + rows(1, 4, 11, 12) + [(13, 2, 10)], o, hi='l', lo='rb')
    c.rect(1, 6, 11, 6, o.lo); c.rect(1, 10, 11, 10, o.lo)
    c.part(rows(1, 2, 11, 3), Mat('#c85a1a', hi='#e8762a', lo='#8a3a10'), hi='t', lo='')
    if full:
        for k, (bx, by) in enumerate(((2, 1), (5, 0), (8, 1), (4, 2), (7, 2), (10, 2))):
            c.px(bx, by, rgb('#f4f2ea')); c.px(bx + 1, by, rgb('#dcd8ce'))
            if k % 2:
                c.px(bx, by + 1, rgb('#c8282c'))
    line(c, 1, 3, 6, 0, rgb('#d8dce2')); line(c, 6, 0, 11, 3, rgb('#d8dce2'))
    return c


def rake():
    """A field rake left leaning on the net: a long wooden handle and a steel head with its tines."""
    c = Cv(9, 30)
    for k in range(26):
        c.px(4 + k // 9, k, rgb('#c8a066')); c.px(5 + k // 9, k, rgb('#8a6a3a'))
    c.rect(0, 26, 8, 27, rgb('#8a9098')); c.rect(0, 26, 8, 26, rgb('#c8ccd2'))
    for x in range(0, 9, 2):
        c.rect(x, 28, x, 29, rgb('#5a5e68'))
    return c


# ───────────────────────── round the cages ─────────────────────────

def token_machine():
    """The token machine: a tall red cabinet, a brass token lit on its head, $1 on its little screen, a bill slot with its
    green arrow, a coin slot, a steel tray at the foot where the tokens drop. Returns it, and where the tray is."""
    c = Cv(22, 40)
    red = Mat('#c8282c', hi='#f05a4a', lo='#7a1414')
    steel = Mat('#a8adb4', hi='#e2e6ea', lo='#5f646b')
    c.part(rows(1, 3, 20, 39), red, hi='l', lo='rb')
    c.part(rows(0, 0, 21, 3), Mat('#2a2a30', hi='#5a5a64', lo='#141418'), hi='t', lo='b')     # its top
    c.part(rows(1, 5, 20, 12), Mat('#fff2b0', hi='#ffffff', lo='#e8c040'), hi='t', lo='b')    # the lit head
    # (no lettering: TOKEN and 4/$1 ran off the head and the panel, 2026-11-24; a token says it)
    gold = Mat('#e8b830', hi='#fff0a0', lo='#9a7014')
    c.part(ellipse(10.5, 8.5, 3.4, 3.0), gold, hi='tl', lo='rb')                         # a big brass token on the lit head
    c.part(ellipse(10.5, 8.5, 1.6, 1.3), Mat('#c89a20', hi='#9a7014', lo='#fff0a0'), hi='tl', lo='rb')
    for x in (3, 4, 16, 17):                                                          # a sparkle either side of it
        c.px(x, 8, rgb('#e8a020'))
    c.px(4, 7, rgb('#e8a020')); c.px(17, 9, rgb('#e8a020'))
    c.rect(2, 12, 19, 12, rgb('#c8a030'))
    c.part(rows(3, 15, 16, 21), Mat('#1c1c22', hi='#3a3a44', lo='#0c0c10'), hi='tl', lo='rb')  # the panel: the price
    tiny(c, 6, 16, '$1', '#7aff8a')
    c.part(rows(4, 23, 15, 26), steel, hi='tl', lo='rb')                                   # the bill slot
    c.rect(5, 24, 14, 24, rgb('#1a1a20'))
    c.px(9, 25, rgb('#3aff6a')); c.px(10, 25, rgb('#3aff6a'))
    c.part(rows(12, 28, 15, 30), steel, hi='tl', lo='rb'); c.rect(13, 29, 14, 29, rgb('#1a1a20'))   # the coin slot
    c.part(rows(4, 32, 15, 36), Mat('#5f646b', hi='#a8adb4', lo='#2a2c32'), hi='t', lo='b')   # the tray
    c.rect(5, 33, 14, 35, rgb('#26282e')); c.px(7, 35, rgb('#d8b048'))
    c.rect(2, 38, 19, 39, red.lo)
    c.part(rows(17, 22, 19, 30), Mat('#d8dce2', hi='#ffffff', lo='#8a8e96'), hi='l', lo='r')   # its chrome handle
    return c, (10, 34)


def bat_rack():
    """A rack by the cages: a wooden frame with a shelf of helmets on top (red, blue, black: ear flaps, a vent, the light
    on the shell) and bats standing in its slots below, aluminium and wood, their grips taped."""
    c = Cv(40, 40)
    wood = Mat('#a37747', hi='#c79a66', lo='#6f4d2c')
    # the bats, standing in the slots (behind the front rail)
    bats = [('#c8ccd4', '#1a1a20'), ('#c8a066', '#2a2a30'), ('#2f62d8', '#1a1a20'), ('#d8282e', '#1a1a20'), ('#c8ccd4', '#c8282c'),
            ('#2a2a30', '#d8d8de'), ('#c8a066', '#1a1a20')]
    for k, (body, grip) in enumerate(bats):
        bx = 4 + k * 5
        top = 16 + (hsh(k, 1, 840) % 3)
        lean = 1 if k % 2 else 0
        for y in range(top, 38):
            u = (y - top) / (38 - top)
            wdt = 2 if u < 0.55 else 1
            x = bx + (lean if y < top + 8 else 0)
            col = rgb(body) if u < 0.6 else rgb(grip)
            c.px(x, y, tint(col, 0.35) if wdt == 2 else col)
            if wdt == 2:
                c.px(x + 1, y, shade(col, 0.2))
        c.rect(bx, top - 1, bx + 1, top - 1, tint(rgb(body), 0.5))
    # the frame: two posts, the shelf, a rail across the bats, the foot
    for lx in (0, 37):
        c.part(rows(lx, 8, lx + 2, 39), wood, hi='l', lo='r')
    c.part(rows(0, 13, 39, 15), wood, hi='t', lo='b')
    c.part(rows(1, 27, 38, 28), wood, hi='t', lo='b')
    c.part(rows(1, 37, 38, 39), wood, hi='t', lo='b')
    # the helmets on the shelf
    for k, (col, hx) in enumerate((('#c8282c', 6), ('#2f62d8', 16), ('#1c1c22', 26), ('#c8282c', 33))):
        m = Mat(col, hi=tint(rgb(col), 0.45), lo=shade(rgb(col), 0.35))
        c.part(ellipse(hx, 9, 4.4, 4), m, hi='tl', lo='rb')
        c.rect(hx - 4, 11, hx + 4, 12, m.lo)
        c.px(hx - 2, 7, tint(rgb(col), 0.7)); c.px(hx - 1, 6, tint(rgb(col), 0.6))
        c.rect(hx + 1, 9, hx + 2, 9, shade(rgb(col), 0.5))                               # the vent
        if k < 3:
            c.rect(hx - 5, 10, hx - 4, 12, m.base)                                        # the ear flap
    return c


SNACK_W, SNACK_H = 96, 84


def snack_stand():
    """The snack shack: its roof seen from above (red and white striped tin), a cream boarded front under it, the serving
    window with a striped awning, the counter with cups and a napkin box on it, the popcorn machine glowing inside, the
    SNACKS sign over it, the menu board beside it, a door at the end, a lamp. Returns it, the window, the door's lamp."""
    w, h = SNACK_W, SNACK_H
    c = Cv(w, h)
    # the roof: its top seen from above, red and white stripes running back, lit toward its front edge
    for y in range(0, 26):
        for x in range(0, w):
            stripe = (x // 8) % 2
            col = rgb('#c8282c') if stripe else rgb('#f2efe6')
            col = shade(col, 0.22 * (1 - y / 26))
            if x % 8 in (0, 7):
                col = shade(col, 0.12)                                                    # the seams of the tin
            if y == 25:
                col = tint(col, 0.3)
            c.px(x, y, col)
    c.rect(0, 26, w - 1, 28, rgb('#6a2a22')); c.rect(0, 26, w - 1, 26, rgb('#a84a3a'))   # the fascia
    # the front: cream boards
    boards = Mat('#e8dcc0', hi='#fff4dc', lo='#b8a888')
    c.part(rows(1, 29, w - 2, h - 1), boards, hi='l', lo='rb')
    for y in range(32, h - 1, 4):
        c.rect(2, y, w - 3, y, shade(boards.base, 0.12))
        for x in range(4, w - 3):
            if hsh(x, y, 850) % 29 == 0:
                c.px(x, y - 1, shade(boards.base, 0.07))
    c.rect(1, h - 4, w - 2, h - 1, rgb('#8a7a5a')); c.rect(1, h - 4, w - 2, h - 4, rgb('#a89878'))   # the kick board
    # the SNACKS sign over the window
    c.part(rows(12, 31, 62, 41), Mat('#1f4aa8', hi='#4a76d8', lo='#102a6a'), hi='tl', lo='rb')
    mc.sign(c, 19, 33, 'SNACKS', 1, rgb('#ffd84a'))
    # the serving window: the dark inside, the popcorn machine glowing in it, a striped awning over it
    win = (10, 48, 54, 22)
    wx, wy, ww, wh = win
    for y in range(wy, wy + wh):
        for x in range(wx, wx + ww):
            c.px(x, y, mix(rgb('#3a2a22'), rgb('#6a4a32'), (y - wy) / wh))
    c.part(rows(wx + 4, wy + 4, wx + 16, wy + 18), Mat('#d8282e', hi='#ff6a5a', lo='#8a1a14'), hi='tl', lo='rb')
    c.part(rows(wx + 5, wy + 5, wx + 15, wy + 12), Mat('#fff0a0', hi='#ffffff', lo='#e8c040'), hi='t', lo='')
    for k in range(12):
        c.px(wx + 6 + hsh(k, 1, 851) % 9, wy + 8 + hsh(k, 2, 851) % 4, rgb('#fffbe8'))
    c.part(rows(wx + 24, wy + 3, wx + 40, wy + 10), Mat('#3a3d46', hi='#6a6e78', lo='#1a1c22'), hi='tl', lo='rb')  # the drinks fountain
    for k in range(4):
        c.rect(wx + 26 + k * 4, wy + 5, wx + 27 + k * 4, wy + 8, rgb(('#d8282e', '#2f62d8', '#f2c230', '#2e9a48')[k]))
    c.rect(wx + 44, wy + 2, wx + 51, wy + 12, rgb('#2a1e16'))                         # somebody's shadow at the back
    # the awning over it, striped, its scalloped edge
    for y in range(wy - 6, wy):
        for x in range(wx - 3, wx + ww + 3):
            stripe = ((x - wx) // 5) % 2
            col = rgb('#2e7a48') if stripe else rgb('#f2efe6')
            col = shade(col, 0.15 * (y - wy + 6) / 6)
            c.px(x, y, col)
    for x in range(wx - 3, wx + ww + 3):
        if (x - wx) % 5 in (1, 2, 3):
            c.px(x, wy, rgb('#2e7a48') if ((x - wx) // 5) % 2 else rgb('#d8d4ca'))
    # the counter, and what is on it
    c.part(rows(wx - 2, wy + wh, wx + ww + 1, wy + wh + 3), Mat('#c8a066', hi='#e8c896', lo='#8a6a3a'), hi='t', lo='b')
    for k, cx in enumerate((wx + 4, wx + 9)):
        c.part(rows(cx, wy + wh - 5, cx + 3, wy + wh - 1), Mat(('#d8282e', '#f2efe6')[k], hi='#ffffff', lo='#8a8a8a'), hi='l', lo='r')
        c.px(cx + 2, wy + wh - 7, rgb('#f2efe6')); c.px(cx + 2, wy + wh - 6, rgb('#f2efe6'))
    c.part(rows(wx + 34, wy + wh - 4, wx + 40, wy + wh - 1), Mat('#c8ccd4', hi='#eef0f3', lo='#7f848b'), hi='tl', lo='rb')   # napkins
    c.rect(wx + 36, wy + wh - 5, wx + 38, wy + wh - 5, rgb('#ffffff'))
    c.part(rows(wx + 44, wy + wh - 6, wx + 50, wy + wh - 1), Mat('#e8c040', hi='#fff0a0', lo='#a8801a'), hi='tl', lo='rb')   # a tub of popcorn
    for k in range(6):
        c.px(wx + 44 + k, wy + wh - 7 - (k % 2), rgb('#fffbe8'))
    # the menu board on the right, and the door at the end
    c.part(rows(66, 31, 93, 59), Mat('#1c2a22', hi='#3a4a40', lo='#0c140e'), hi='tl', lo='rb')
    c.rect(66, 31, 93, 31, rgb('#8a6a3a'))
    # (four lines a clear dot apart: five were run together, 2026-11-24)
    for k, (name, price) in enumerate((('DOGS', '3'), ('CORN', '2'), ('SODA', '2'), ('SEED', '1'))):
        tiny(c, 68, 34 + k * 6, name, '#f2efe6')
        tiny(c, 88, 34 + k * 6, price, '#ffd84a')
    c.part(rows(70, 64, 90, h - 5), Mat('#3a6a8a', hi='#5a8aaa', lo='#22445a'), hi='tl', lo='rb')   # the door
    c.rect(72, 66, 88, 70, rgb('#a8c8d8')); c.rect(72, 66, 79, 67, rgb('#dcecf4'))
    c.px(86, 74, rgb('#e8c040'))
    c.part(rows(64, 62, 67, 66), Mat('#3a3a40', hi='#6a6a70', lo='#1a1a20'), hi='tl', lo='rb')    # the lamp by the door
    c.rect(65, 64, 66, 65, rgb('#fff2c0'))
    return c, win, (65, 64)


BOARD_W, BOARD_H = 94, 92


def scoreboard():
    """The scoreboard: a deep green board in a white frame on two steel posts, a hood over it with three lamps aimed down
    at it, BATTING CAGES across its head in yellow, a black panel under that for the page to write the batters and the
    records on, and a ball painted in the corner. Returns it and the panel (from its top-left)."""
    w, h = BOARD_W, BOARD_H
    c = Cv(w, h)
    steel = Mat('#9aa0a8', hi='#d6dae0', lo='#5a5e68')
    for lx in (14, w - 17):
        c.part(rows(lx, 50, lx + 2, h - 1), steel, hi='l', lo='r')
        c.part(rows(lx - 2, h - 3, lx + 4, h - 1), Mat('#a8a59c', hi='#cfccc3', lo='#77746c'), hi='t', lo='rb')
    for yy in range(70, h - 4, 8):                                                    # a ladder up the left post
        c.rect(18, yy, 20, yy, steel.lo)
    c.rect(20, 60, 20, h - 4, steel.lo)
    c.part(rows(0, 6, w - 1, 66), Mat('#f2efe6', hi='#ffffff', lo='#b8b4a8'), hi='tl', lo='rb')
    c.part(rows(2, 8, w - 3, 64), Mat('#1e5a36', hi='#3a8a56', lo='#0e3a20'), hi='tl', lo='rb')
    mc.sign(c, 9, 11, 'BATTING CAGES', 1, rgb('#0e3a20'))
    mc.sign(c, 8, 10, 'BATTING CAGES', 1, rgb('#ffd84a'))
    panel = (5, 20, w - 10, 42)
    c.part(rows(panel[0] - 1, panel[1] - 1, panel[0] + panel[2], panel[1] + panel[3]), Mat('#101214', hi='#2a2e34', lo='#060708'), hi='tl', lo='rb')
    # the hood over it and its lamps
    c.part(rows(4, 0, w - 5, 4), Mat('#3a3d46', hi='#6a6e78', lo='#1a1c22'), hi='t', lo='b')
    for lx in (16, w // 2 - 3, w - 22):
        c.part(rows(lx, 3, lx + 5, 6), Mat('#2a2c32', hi='#5a5e68', lo='#141418'), hi='t', lo='b')
        c.rect(lx + 1, 6, lx + 4, 6, rgb('#fff6d8'))
    return c, panel


def drinking_fountain():
    """A steel drinking fountain on a pedestal: the bowl seen from above, the spout and its button."""
    c = Cv(12, 24)
    steel = Mat('#b8bdc4', hi='#eef0f3', lo='#6a6e76')
    c.part(rows(4, 8, 7, 23), steel, hi='l', lo='r')
    c.part([(0, 2, 9)] + rows(1, 1, 10, 5) + [(6, 2, 9)], steel, hi='tl', lo='rb')
    c.part(ellipse(5.5, 3, 3.5, 1.6), Mat('#7a8088', hi='#a8adb4', lo='#4a4e56'), hi='b', lo='t')
    c.px(6, 2, rgb('#8ac8e8')); c.px(5, 3, rgb('#dcf0fa'))
    c.rect(9, 6, 10, 7, rgb('#3a3d46'))
    c.rect(2, 22, 9, 23, shade(steel.lo, 0.2))
    return c


def seed_bag():
    """A torn packet of sunflower seeds dropped under a bench."""
    c = Cv(6, 5)
    c.rect(0, 0, 5, 4, rgb('#f2c230')); c.rect(0, 0, 5, 0, rgb('#c8282c')); c.px(2, 2, rgb('#3a2a1a'))
    return c


# ───────────────────────── sheets for the page ─────────────────────────

BAT_N, BAT_CELL = 16, 36
BAT_LEN = 15


def bat_sheet():
    """The bat, BAT_N ways round (frame k points k / BAT_N of a turn clockwise from straight up the picture), each
    BAT_CELL square with the knob at its middle: an aluminium barrel three dots thick catching the light along one side,
    the black grip taped to the knob, the end cap, and a dark edge all round so it reads against anybody's hair."""
    sheet = Cv(BAT_CELL * BAT_N, BAT_CELL)
    barrel = [rgb(x) for x in ('#5a5e68', '#9aa0a8', '#d0d4dc', '#ffffff')]
    grip = rgb('#1c1c22'); grip2 = rgb('#3a3a44'); ink = rgb('#1a1424')
    for k in range(BAT_N):
        a = 2 * math.pi * k / BAT_N
        ox, oy = k * BAT_CELL + BAT_CELL // 2, BAT_CELL // 2
        dx, dy = math.sin(a), -math.cos(a)
        nx, ny = -dy, dx
        cell = Cv(BAT_CELL, BAT_CELL)
        for i in range(0, BAT_LEN * 4 + 1):
            u = i / 4
            r = 0.5 if u < 6 else 0.5 + min(1.0, (u - 6) / 4) * 0.9
            x, y = BAT_CELL // 2 + dx * u, BAT_CELL // 2 + dy * u
            for j in (-1.5, -1, -0.5, 0, 0.5, 1, 1.5):
                if abs(j) > r:
                    continue
                px, py = round(x + nx * j), round(y + ny * j)
                if u < 6:
                    col = grip if j <= 0 else grip2
                else:
                    lit = -(nx + ny) * j
                    col = barrel[3] if lit > 0.6 else barrel[2] if lit > -0.2 else barrel[1]
                    if u > BAT_LEN - 0.6:
                        col = barrel[0]
                cell.px(px, py, col)
        cell.px(BAT_CELL // 2, BAT_CELL // 2, rgb('#2a2a30'))
        a2 = cell.a
        solid = a2[..., 3] > 0
        for yy in range(BAT_CELL):
            for xx in range(BAT_CELL):
                if solid[yy, xx]:
                    sheet.px(k * BAT_CELL + xx, yy, tuple(int(v) for v in a2[yy, xx, :3]))
                elif any(0 <= yy + ddy < BAT_CELL and 0 <= xx + ddx < BAT_CELL and solid[yy + ddy, xx + ddx] for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    sheet.px(k * BAT_CELL + xx, yy, ink)
    return sheet


BALL_SIZES = (3, 4, 5, 6, 7)
BALL_CELL = 8


def ball_sheet():
    """The ball at five sizes (3 to 7 dots across: far off, then nearer and nearer), white leather lit at the top left,
    shaded at the bottom right, the red stitches across it."""
    sheet = Cv(BALL_CELL * len(BALL_SIZES), BALL_CELL)
    for k, s in enumerate(BALL_SIZES):
        ox = k * BALL_CELL + (BALL_CELL - s) // 2
        oy = (BALL_CELL - s) // 2
        r = s / 2
        cx, cy = ox + r - 0.5, oy + r - 0.5
        for y in range(oy, oy + s):
            for x in range(ox, ox + s):
                d = math.hypot(x - cx, y - cy)
                if d > r - 0.15 and s > 3:
                    continue
                if s == 3 and (x - ox, y - oy) in ((0, 0), (2, 0), (0, 2), (2, 2)):
                    continue
                lit = (cx - x) + (cy - y)
                col = rgb('#ffffff') if lit > r * 0.6 else rgb('#f2f0e8') if lit > -r * 0.3 else rgb('#c8c4b8')
                sheet.px(x, y, col)
        if s >= 5:
            for j in range(s - 2):
                sheet.px(ox + 1 + j, round(oy + 1 + 0.6 * abs(j - (s - 3) / 2)), rgb('#d8282e') if j % 2 == 0 else rgb('#f2f0e8'))
        elif s == 4:
            sheet.px(ox + 1, oy + 1, rgb('#d8282e'))
    return sheet


TOKEN_N, TOKEN_CELL = 4, 7


def token_sheet():
    """A brass token turning over as it drops: face on, edge on and between."""
    sheet = Cv(TOKEN_CELL * TOKEN_N, TOKEN_CELL)
    brass = [rgb(x) for x in ('#8a6a1a', '#c8a030', '#f0d060', '#fff4b0')]
    for k, wdt in enumerate((2.6, 1.6, 0.6, 1.6)):
        cx, cy = k * TOKEN_CELL + 3, 3
        for y in range(7):
            for x in range(k * TOKEN_CELL, (k + 1) * TOKEN_CELL):
                dx, dy = (x - cx) / max(0.6, wdt), (y - cy) / 2.6
                if dx * dx + dy * dy <= 1.05:
                    lit = -dx - dy
                    sheet.px(x, y, brass[3] if lit > 0.8 else brass[2] if lit > -0.2 else brass[1] if lit > -0.9 else brass[0])
        if wdt > 2:
            sheet.px(cx, cy, brass[0])
    return sheet


def rules_board():
    """An A-frame chalkboard on the concourse: RULES in chalk, the rules under it as lines of chalk, a wooden frame and
    its splayed legs."""
    c = Cv(30, 30)
    wood = Mat('#a37747', hi='#c79a66', lo='#6f4d2c')
    c.part(rows(1, 0, 28, 23), wood, hi='tl', lo='rb')
    c.part(rows(3, 2, 26, 21), Mat('#2a3430', hi='#3a4844', lo='#1a2220'), hi='tl', lo='rb')
    tiny(c, 4, 3, 'RULES', '#f2efe6')
    c.rect(4, 9, 22, 9, rgb('#6a7a74'))
    # the rules themselves in chalk too small to read (HELMET and 1 A GO ran into the frame, 2026-11-24)
    for k, (x0, n) in enumerate(((4, 5), (4, 4), (6, 4), (4, 3))):
        y = 11 + k * 3
        x = x0
        for j in range(n):
            ln = 2 + (j * 7 + k * 3) % 4
            if x + ln > 25:
                break
            c.rect(x, y, x + ln - 1, y, rgb('#d8e8f0') if k % 2 == 0 else rgb('#f8d8a0'))
            x += ln + 2
    for lx, dx in ((3, -1), (25, 1)):
        for k in range(7):
            c.px(lx + (dx * k) // 3, 23 + k, wood.lo)
            c.px(lx + 1 + (dx * k) // 3, 23 + k, wood.base)
    return c


def gumball():
    """A gumball machine on its red stand: the glass globe full of coloured balls, lit across its top, the chrome
    handle and the little door."""
    c = Cv(14, 28)
    red = Mat('#c8282c', hi='#f05a4a', lo='#7a1414')
    c.part(ellipse(6.5, 6.5, 6, 6), Mat('#cfe6f0', hi='#ffffff', lo='#8ab0c4'), hi='tl', lo='rb')
    for k in range(26):
        x, y = 2 + hsh(k, 1, 860) % 10, 3 + hsh(k, 2, 860) % 9
        if (x - 6.5) ** 2 + (y - 6.5) ** 2 < 26:
            c.px(x, y, rgb(('#e83a3a', '#3a8ae8', '#f2d21e', '#3ac85a', '#f08a2a', '#ffffff')[k % 6]))
    c.px(3, 3, rgb('#ffffff')); c.px(4, 2, rgb('#ffffff'))
    c.part(rows(2, 12, 11, 17), red, hi='tl', lo='rb')
    c.rect(5, 14, 8, 15, rgb('#d8dce2')); c.px(5, 14, rgb('#ffffff'))
    c.part(rows(5, 18, 8, 25), red, hi='l', lo='r')
    c.part(rows(2, 25, 11, 27), red, hi='t', lo='b')
    return c


def vending():
    """A drinks machine: a tall blue cabinet, the lit front with rows of cans behind the glass, the coin panel, the slot
    the cans drop into; its top seen from above."""
    c = Cv(20, 36)
    blue = Mat('#1f4aa8', hi='#4a76d8', lo='#102a6a')
    c.part(rows(0, 0, 19, 2), Mat('#2a2e3a', hi='#5a6070', lo='#14161c'), hi='t', lo='b')
    c.part(rows(0, 3, 19, 35), blue, hi='l', lo='rb')
    c.part(rows(2, 5, 13, 26), Mat('#dcecf8', hi='#ffffff', lo='#9ab8d0'), hi='tl', lo='rb')
    cans = ('#d8282e', '#2e9a48', '#f2c230', '#f07a1e', '#c8ccd4')
    for r_ in range(4):
        for k in range(4):
            col = rgb(cans[(r_ + k) % len(cans)])
            c.rect(3 + k * 3, 7 + r_ * 5, 4 + k * 3, 9 + r_ * 5, col)
            c.px(3 + k * 3, 7 + r_ * 5, tint(col, 0.4))
        c.rect(3, 10 + r_ * 5, 12, 10 + r_ * 5, rgb('#8aa0b4'))
    c.part(rows(15, 6, 18, 18), Mat('#2a2e3a', hi='#5a6070', lo='#14161c'), hi='tl', lo='rb')
    c.rect(16, 8, 17, 8, rgb('#7aff8a')); c.rect(16, 11, 17, 12, rgb('#c8ccd4')); c.px(16, 15, rgb('#d8282e'))
    c.part(rows(3, 28, 13, 32), Mat('#14161c', hi='#3a3e4a', lo='#08090c'), hi='t', lo='b')
    c.rect(1, 34, 18, 35, blue.lo)
    return c


def kit_bag():
    """A long bat bag dropped on the concrete: black, a red zip along its top, two bat handles poking out of its end."""
    c = Cv(26, 9)
    k = Mat('#2a2a32', hi='#4a4a56', lo='#141418')
    c.part([(1, 3, 21)] + rows(2, 2, 22, 7) + [(8, 3, 21)], k, hi='t', lo='rb')
    c.rect(4, 3, 20, 3, rgb('#c8282c'))
    c.part(rows(8, 4, 13, 6), Mat('#c8282c', hi='#f05a4a', lo='#7a1414'), hi='t', lo='b')
    for y, col in ((3, '#c8ccd4'), (5, '#c8a066')):
        c.rect(23, y, 25, y, rgb(col)); c.rect(23, y + 1, 25, y + 1, shade(rgb(col), 0.35))
    return c


def bat_lying():
    """A wooden bat left lying on the ground."""
    c = Cv(22, 4)
    wood = rgb('#c8a066')
    for x in range(22):
        wdt = 1 if x < 7 else 2
        c.px(x, 1, tint(wood, 0.3) if x > 6 else rgb('#2a2a30'))
        if wdt == 2:
            c.px(x, 2, shade(wood, 0.2))
    c.px(0, 2, rgb('#2a2a30'))
    return c
