"""The speakeasy: out on the bus, down a back alley at night. Along the bottom, the alley: wet cobbles shining under its
one lamp, a brick wall cut low (the club behind it, seen cut away from above and in front like the house's own rooms),
a plain steel door with a sliding peephole (the page draws it, opening for whoever comes or goes), a dumpster with a
cat on it, bins and soda crates, the next building's fire escape, and at the alley's mouth the bus stop on the road.

Behind the door, the club: deep red damask over dark panelling, brass and green glass lamps, a chandelier; the long
bar with its brass rail and a mirrored wall of bottles, the barman, stools (the drinks); a small stage under velvet
curtains with an upright piano, a double bass, a drum kit and a gramophone with a great horn (the house's music
player); the roulette table with its wheel and croupier; the blackjack table with its dealer and his shoe; three slot
machines glowing in a row; the cashier's cage with racks of chips and the high rollers' board; two velvet booths.

The page: client/src/basement/speakeasy.tsx; the server: server/basement/speakeasy.ts; the rules and numbers both use:
speakeasy-logic.ts. SHELL = False: no basement, its own ground. No seasons: always night down here."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'The speakeasy'
BLURB = 'Behind the alley door: roulette, blackjack, slots, play chips'
ORDER = 1280
SHELL = False
VIGNETTE = 0.16
GROUND = (6, 70, 522, 300)                       # where feet may go: the club's floor, the doorway, the alley to the gutter
EXTRA = {}


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


bus = _load('bus_art')
art = _load('speakeasy_art')

# ── where everything is ──
BACK = 64                                        # the foot of the back wall: the floor starts here
RW = 482                                         # the club's right-hand wall (the next building beyond it)
FRONT = (234, 248)                               # the club's front wall, cut low: its top, and its foot (the alley)
DOOR = (330, 356)                                # the doorway in it (the steel door's frame)
ALLEY = (249, 300)
KERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333
STOP = (22, 296)                                 # the foot of the bus stop's pole
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (38, 298): the bus stands over x -6..144
BAR = (8, 152, 82, 106)                          # the bar: x0, x1, its top's back edge, the foot of its front
STAGE = (160, 306, 68, 108)                      # the stage: x0, x1, its boards' back edge, the foot of its front
CAGE = (316, 398, 108)                           # the cashier's cage: x0, x1, the foot of its front
SLOTS = (417, 443, 469)                          # the slot machines' middles
SLOT_FOOT = 94
ROUL = (12, 152, 156, 196)                       # the roulette table: x0, x1, top, foot
BJ = (258, 148, 58, 36)                          # the blackjack table: middle x, its straight edge's y, half across, depth
BOOTHS = ((368, 423), (426, 481))                # the booths: x0, x1
BOOTH_Y = (138, 200)                             # their top (the back's top) and foot
LAMP = (343, 192)                                # the alley lamp's bulb


def draw(mc, L):
    rgb, Cv, base = mc.rgb, mc.Cv, mc.base
    W, H = mc.W, mc.H
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    art.setup(mc)
    T = L['things']

    def occlude(a, over):
        m = a[..., 3] > 0
        if not m.any():
            return
        ys, xs = np.nonzero(m)
        x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
        for c0 in range(x0, x1 + 1, 200):                       # (in strips: the sheet they are packed on is 256 wide)
            c1 = min(x1, c0 + 199)
            if (a[y0:y1 + 1, c0:c1 + 1, 3] > 0).any():
                mc.occluders.append((a[y0:y1 + 1, c0:c1 + 1].copy(), dict(x=c0, y=y0, w=c1 - c0 + 1, h=y1 - y0 + 1, z=over)))

    def put(draw_, over=None, shadow=False, edge=True, split=None):
        """mc.put / mc.put_over for a scene with no walls (outlined on a canvas one dot bigger all round). split=(y, z):
        its rows from y down are also laid over whoever is in front of it up to z (a stool's front and its column in
        front of whoever sits on it; a table's near edge in front of whoever sits beside it)."""
        t = Cv(W, H)
        draw_(t)
        a = np.pad(t.a, ((1, 1), (1, 1), (0, 0)))
        a = (mc.outline(a) if edge else a)[1:-1, 1:-1]
        m = a[..., 3] > 0
        if not m.any():
            return None
        if shadow:
            mc.foot_shadow(m)
        ys, xs = np.nonzero(m)
        x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
        if over is None:
            base.a[m] = a[m]
        else:
            occlude(a, over)
        if split:
            f = a.copy()
            f[:split[0]] = 0
            occlude(f, split[1])
        return (x0, y0, x1, y1)

    def at(cv, x, y):
        return lambda c: c.paste(cv, x - cv.w // 2, y - cv.h + 1)

    def at_tl(cv, x, y):
        return lambda c: c.paste(cv, x, y)

    def shadow(cx, cy, rx, ry, k=0.3, col=(14, 6, 8)):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if d <= 1 and (d < 0.7 or (x + y) % 2 == 0) and 0 <= x < W and 0 <= y < H:
                    base.px(x, y, mc.mix(base.get(x, y) or (0, 0, 0), col, k))

    ctx = dict(put=put, at=at, at_tl=at_tl, shadow=shadow)
    base.a[..., :3] = (20, 10, 12)
    base.a[..., 3] = 255
    draw_alley(mc, L, ctx)
    draw_neighbour(mc, L, ctx)
    draw_back_wall(mc, L, ctx)
    draw_floor(mc, L, ctx)
    draw_bar(mc, L, ctx)
    draw_stage(mc, L, ctx)
    draw_cage(mc, L, ctx)
    draw_slots(mc, L, ctx)
    draw_roulette(mc, L, ctx)
    draw_blackjack(mc, L, ctx)
    draw_booths(mc, L, ctx)
    draw_front(mc, L, ctx)
    draw_alley_things(mc, L, ctx)
    draw_stop(mc, L, ctx)
    draw_lamps(mc, L, ctx)
    T['busLane'] = BUS_LANE
    T['status'] = 'At the speakeasy'
    T['bg'] = '#120a0c'
    dc, dw, dh = art.door_frames()
    cc, cw, ch = art.cat_frames()
    EXTRA['door'] = dc.a
    EXTRA['cat'] = cc.a
    T['sheets'] = dict(door=[dw, dh, 3], cat=[cw, ch, 4])
    L['stands'] += [dict(x=180, y=124, face='down'), dict(x=330, y=128, face='left'), dict(x=170, y=214, face='down'),
                    dict(x=300, y=220, face='left'), dict(x=440, y=214, face='up'), dict(x=40, y=224, face='right'),
                    dict(x=200, y=274, face='down'), dict(x=420, y=280, face='left'), dict(x=100, y=282, face='right'),
                    dict(x=330, y=290, face='up')]


# ══════════ the alley: cobbles, the kerb, the road ══════════

def cobble(mc, x, y):
    """Wet cobbles at night: rounded setts in offset rows, each its own blue-grey, lit on its top-left, a dark joint
    round it; the water in the joints."""
    rgb, shade, tint, hsh, noise = mc.rgb, mc.shade, mc.tint, mc.hsh, mc.noise
    row = (y - ALLEY[0]) // 5
    off = 4 if row % 2 else 0
    cx = (x + off) // 8
    u, v = (x + off) % 8, (y - ALLEY[0]) % 5
    tone = hsh(cx, row, 811) % 5
    col = rgb(('#3a3e4a', '#363a46', '#42465a', '#3e3a44', '#343844')[tone])
    if u == 7 or v == 4:
        col = rgb('#16181e')                                                     # the joint
        if hsh(x, y, 812) % 3 == 0:
            col = rgb('#2a3442')                                                 # water standing in it
    elif u == 0 or v == 0:
        col = tint(col, 0.18)
    elif u == 6 or v == 3:
        col = shade(col, 0.2)
    if noise(x, y, 7, 813) > 0.45 and not (u == 7 or v == 4):
        col = mc.mix(col, rgb('#5a6a80'), 0.3)                                   # the wet sheen
    return col


def draw_alley(mc, L, ctx):
    rgb, mix, shade, tint, hsh, noise = mc.rgb, mc.mix, mc.shade, mc.tint, mc.hsh, mc.noise
    a = mc.base.a
    tar = [rgb(x) for x in ('#181a20', '#1e2028', '#24262e', '#2a2c34', '#32343c')]
    for y in range(ALLEY[0], mc.H):
        for x in range(mc.W):
            if y <= ALLEY[1]:
                col = cobble(mc, x, y)
                if y < ALLEY[0] + 3:
                    col = shade(col, 0.45 - 0.12 * (y - ALLEY[0]))                 # in the wall's shadow
            elif y <= KERB[1]:
                kk = y - KERB[0]
                col = rgb(('#8a8e98', '#6a6e78', '#4a4e58', '#2a2c34')[kk])
                if x % 40 == 0 and kk > 0:
                    col = shade(col, 0.3)
            else:
                h = hsh(x, y, 821) % 100
                kk = 2 if h < 60 else 1 if h < 80 else 3 if h < 93 else 0 if h < 97 else 4
                col = tar[kk]
                if noise(x, y, 9, 822) > 0.35:
                    col = mix(col, rgb('#3a4458'), 0.35)                          # wet patches
                if y < ROAD[0] + 3:
                    col = shade(col, 0.4)
                if ROAD[0] + 13 < y < ROAD[0] + 16 and x % 30 < 16:
                    col = mix(col, rgb('#c8b040'), 0.45)
            a[y, x, :3] = col
    # the drain down the middle of the alley: a gutter of flat stones, a grate
    for x in range(mc.W):
        for y in (274, 275):
            a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.25 if y == 274 else 0.1)
    gx, gy = 250, 272
    for y in range(gy, gy + 6):
        for x in range(gx, gx + 14):
            a[y, x, :3] = rgb('#0a0a0e') if (x - gx) % 3 == 0 else rgb('#4a4e58') if y == gy else rgb('#2a2c34')
    T = L['things']
    T['grate'] = [gx + 7, gy + 2]
    # puddles: dark, still, the lamp in them
    for (px, py, rx, ry) in ((352, 266, 20, 5), (150, 288, 18, 4), (420, 292, 26, 4), (230, 262, 14, 3)):
        for y in range(py - ry, py + ry + 1):
            for x in range(px - rx, px + rx + 1):
                d = ((x - px) / rx) ** 2 + ((y - py) / ry) ** 2 + 0.25 * noise(x, y, 4, 823)
                if d < 1 and 0 <= x < mc.W:
                    col = mix(rgb('#141820'), rgb('#2a3246'), 0.5 + 0.5 * math.sin(x * 0.3))
                    if d > 0.8:
                        col = rgb('#4a5468')
                    lx = LAMP[0] + (px - LAMP[0]) * 0.15
                    dx = abs(x - lx + 0.8 * math.sin(y * 1.7))
                    if dx < 2.5 and 300 < px < 400 and (dx < 1 or (x + y) % 2):
                        col = mix(col, rgb('#ffd88a'), 0.55 - dx * 0.15)          # the lamp's reflection, broken by ripples
                    a[y, x, :3] = col
    # litter: a sodden newspaper, a cigarette end or two, a dropped playing card
    for y in range(282, 290):
        for x in range(96, 110):
            if (x - 96) + (y - 282) * 0.4 < 13 and (x - 96) > (y - 282) * 0.4 - 1:
                a[y, x, :3] = mix(rgb('#b8b4a4'), rgb('#6a6a64'), 0.3 if (x + y) % 5 else 0.6)
    for x in range(98, 107, 2):
        a[284, x, :3] = rgb('#4a4a48')
        a[286, x + 1, :3] = rgb('#4a4a48')
    for (cx_, cy_) in ((180, 268), (300, 292), (460, 284)):
        a[cy_, cx_:cx_ + 3, :3] = rgb('#e8e4d8'); a[cy_, cx_ + 3, :3] = rgb('#c86a2a')
    a[262:266, 404:407, :3] = rgb('#f4f0e6'); a[263, 405, :3] = rgb('#c8262e'); a[265, 404:407, :3] = rgb('#a8a49a')
    # the bus stop's box on the road
    yel = rgb('#c8a838')
    fx = EXIT['foot']['x']
    sx0, sx1 = max(1, fx - 38), fx + 132
    for x in range(sx0, sx1 + 1):
        for y in (ROAD[0] + 4, ROAD[0] + 5):
            if hsh(x, y, 824) % 4:
                a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), yel, 0.6)
    t = mc.Cv(mc.W, mc.H)
    mc.sign(t, (sx0 + sx1) // 2 - 16, ROAD[0] + 17, 'BUS STOP', 1, yel)
    for y, x in zip(*np.nonzero(t.a[..., 3] > 0)):
        if hsh(x, y, 825) % 5:
            a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), yel, 0.6)


# ══════════ the building next door, and its fire escape ══════════

def brick(mc, x, y, x0, y0, seed=0, warm=0.0):
    rgb, shade, tint, hsh = mc.rgb, mc.shade, mc.tint, mc.hsh
    row = (y - y0) // 4
    off = 4 if row % 2 else 0
    bx, by = (x - x0 + off) % 9, (y - y0) % 4
    tone = hsh((x - x0 + off) // 9, row, 831 + seed) % 5
    col = rgb(('#6a2a1e', '#5a2218', '#7a3424', '#4e1e16', '#64281c')[tone])
    if by == 3 or bx == 8:
        col = rgb('#2a1e1c')
    elif by == 0:
        col = tint(col, 0.12)
    elif bx == 7:
        col = shade(col, 0.15)
    if warm:
        col = mc.mix(col, rgb('#ffb060'), warm * 0.35)
    return col


def draw_neighbour(mc, L, ctx):
    """The next building, along the right: its flat roof from above (tar and gravel, a vent, the parapet), then its face
    toward us in old brick, two windows (one lit, a blind half down), and the iron fire escape bolted to it: two
    landings of grating with rails, the stair between them, a drop ladder hung over the alley."""
    rgb, mix, shade, tint, hsh, noise = mc.rgb, mc.mix, mc.shade, mc.tint, mc.hsh, mc.noise
    put = ctx['put']
    a = mc.base.a
    T = L['things']
    x0, face = RW, 128
    for y in range(0, FRONT[1] + 1):
        for x in range(x0, mc.W):
            if x < x0 + 6:                                                     # the club's own side wall, its top
                col = rgb('#2a1a14') if x in (x0, x0 + 5) else rgb('#4a2e22') if x == x0 + 1 else rgb('#3a241a')
            elif y < face - 4:                                                 # the roof
                col = rgb('#2a2a30') if hsh(x, y, 841) % 4 else rgb('#3a3a42')
                if hsh(x, y, 842) % 23 == 0:
                    col = rgb('#5a5a62')
                if y < 4 or x > mc.W - 3:
                    col = rgb('#4a3a36')
            elif y < face:                                                     # the parapet's coping
                col = rgb('#8a8a88') if y == face - 4 else rgb('#6a6a6a') if y < face - 1 else rgb('#2a2a2a')
            else:
                col = brick(mc, x, y, x0, face, 1)
                col = shade(col, 0.25 + 0.2 * (1 - (y - face) / (FRONT[1] - face)))
            a[y, x, :3] = col
    # a vent on the roof
    def vent(c):
        c.part(mc.rows(498, 40, 516, 56), mc.Mat('#7a7e86', hi='#b8bcc4', lo='#4a4e56'), hi='tl', lo='rb')
        for y in range(43, 55, 3):
            c.rect(500, y, 514, y, rgb('#3a3e46'))
        c.part(mc.rows(502, 34, 512, 39), mc.Mat('#6a6e76', hi='#a8acb4', lo='#3a3e46'), hi='t', lo='b')
    put(vent, shadow=True)

    def roof_things(c):
        # a chimney stack (its smoke drawn by the page), a skylight, a TV aerial, a pigeon on the parapet
        c.part(mc.rows(492, 70, 504, 92), mc.Mat('#7a3424', hi='#a85a3a', lo='#4a1e14'), hi='tl', lo='rb')
        for y in range(73, 92, 4):
            c.rect(492, y, 504, y, mc.rgb('#3a1a12'))
        c.part(mc.rows(491, 66, 505, 69), mc.Mat('#8a8a88', hi='#c8c8c4', lo='#4a4a48'), hi='t', lo='b')
        c.part(mc.rows(494, 63, 497, 66), mc.Mat('#b86a3a', hi='#e89a6a', lo='#6a3a1a'), hi='tl', lo='rb')
        c.part(mc.rows(500, 64, 503, 66), mc.Mat('#b86a3a', hi='#e89a6a', lo='#6a3a1a'), hi='tl', lo='rb')
        c.part(mc.rows(506, 100, 522, 114), mc.Mat('#5a6a78', hi='#9ab0c0', lo='#2a3440'), hi='tl', lo='rb')
        for x in range(508, 522, 4):
            c.rect(x, 102, x + 2, 112, mc.rgb('#1a2430'))
            c.px(x, 102, mc.rgb('#6a8aa0'))
        art.line(c, 512, 6, 512, 30, art.IRON.hi)
        for k, w_ in enumerate((10, 7, 4)):
            c.rect(512 - w_, 9 + k * 5, 512 + w_, 9 + k * 5, art.IRON.hi)
        c.part(mc.ellipse(500, 122, 3, 2), mc.Mat('#8a8a98', hi='#c8c8d4', lo='#4a4a58'), hi='tl', lo='rb')   # the pigeon
        c.part(mc.ellipse(497, 120, 1.6, 1.6), mc.Mat('#6a6a7a', hi='#9a9aa8', lo='#3a3a48'), hi='t', lo='b')
        c.px(496, 120, mc.rgb('#e8a03a')); c.px(496, 119, mc.rgb('#1a1a20'))
    put(roof_things, shadow=True)
    T['smoke'] = [498, 62]
    # windows: one dark, one lit with a blind half down
    for (wy, lit) in ((150, False), (196, True)):
        for y in range(wy, wy + 22):
            for x in range(496, 518):
                if x in (496, 517) or y in (wy, wy + 21):
                    col = rgb('#8a8478')
                elif lit:
                    col = rgb('#f0c070') if y > wy + 9 else rgb('#c8a060') if y > wy + 8 else rgb('#d8c8a0')
                    if x == 507:
                        col = rgb('#5a4028')
                else:
                    col = rgb('#1a1e2a') if (x + y) % 7 else rgb('#2a3040')
                    if x == 507 or y == wy + 11:
                        col = rgb('#5a5448')
                a[y, x, :3] = col
        a[wy + 22, 495:519, :3] = rgb('#a8a294')                                # the sill
    mc.light(507, 210, 26, 22, '#ffc070', 0.22)
    # the fire escape
    iron = mc.Mat('#2a2a32', hi='#5a5a66', lo='#0e0e12')

    def esc(c):
        for ly in (176, 222):
            c.part(mc.rows(486, ly, mc.W - 1, ly + 3), iron, hi='t', lo='b')       # the landing's grating
            for x in range(487, mc.W - 1, 2):
                c.px(x, ly + 1, rgb('#0a0a0e'))
            for x in range(486, mc.W, 6):                                         # its rail
                c.rect(x, ly - 9, x, ly - 1, iron.hi)
            c.rect(486, ly - 10, mc.W - 1, ly - 10, iron.hi); c.rect(486, ly - 9, mc.W - 1, ly - 9, iron.lo)
            c.rect(486, ly - 5, mc.W - 1, ly - 5, iron.base)
        for k in range(12):                                                       # the stair between them
            y = 180 + k * 4
            x = 490 + k * 2
            c.rect(x, y, x + 8, y, iron.hi); c.rect(x, y + 1, x + 8, y + 1, iron.lo)
        mc_line = art.line
        mc_line(c, 488, 180, 512, 224, iron.base); mc_line(c, 497, 178, 521, 222, iron.base)
        for x in (492, 498):                                                      # the drop ladder, hung up
            c.rect(x, 226, x, 246, iron.hi)
        for y in range(228, 246, 3):
            c.rect(492, y, 498, y, iron.base)
    put(esc)
    mc.block(RW, 0, mc.W, FRONT[1])


# ══════════ the back wall: damask over panelling ══════════

def draw_back_wall(mc, L, ctx):
    rgb, mix, shade, tint, hsh, noise = mc.rgb, mc.mix, mc.shade, mc.tint, mc.hsh, mc.noise
    put, at = ctx['put'], ctx['at']
    a = mc.base.a
    red, red2, gold = rgb('#6a1420'), rgb('#561018'), rgb('#a8803a')
    for y in range(0, BACK):
        for x in range(0, RW):
            if x < 6:
                col = rgb('#2a1a14') if x in (0, 5) else rgb('#3a241a')            # the left wall's top
            elif y < 6:                                                            # the cornice
                col = rgb(('#1a0c08', '#5a2e1c', '#8a4e2c', '#6a3a22', '#3a1e12', '#200e08')[y])
            elif y < 40:                                                           # the damask
                u, v = (x - 6) % 16, (y - 6) % 20
                du, dv = abs(u - 8), abs(v - 10)
                motif = (du * 1.3 + dv) < 7 and not (du * 1.3 + dv) < 4.5
                if du == 0 and dv < 9:
                    motif = True
                col = red2 if motif else red
                if motif and (u + v) % 5 == 0:
                    col = mix(red2, gold, 0.25)
                if u == 0 and v % 2 == 0:
                    col = mix(red, gold, 0.18)                                     # a fine gilt stripe
                col = shade(col, 0.3 * max(0, 1 - (y - 6) / 10))                    # shadow under the cornice
            elif y < 43:                                                           # the dado rail
                col = rgb(('#8a4e2c', '#5a2e1c', '#2a140c')[y - 40])
            else:                                                                  # the wainscot: raised panels
                u = (x - 6) % 30
                v = y - 43
                col = rgb('#3a1e12')
                if 3 <= u <= 26 and 3 <= v <= 16:
                    col = rgb('#4a2818')
                    if u == 3 or v == 3:
                        col = rgb('#6a3a22')
                    elif u == 26 or v == 16:
                        col = rgb('#26120a')
                    elif noise(x * 0.3, y * 2, 3, 851) > 0.4:
                        col = rgb('#42220f')
                if v >= 18:
                    col = rgb(('#5a2e1c', '#2a140c', '#1a0a06')[min(2, v - 18)])      # the skirting
            a[y, x, :3] = col
    # the sconces on the wall between things
    sc = art.sconce()
    T = L['things']
    T['sconces'] = []
    for sx in (156, 311, 402, 482 - 6):
        if sx > 470:
            continue
        put(at(sc, sx, 34))
        mc.light(sx, 30, 22, 18, '#ffc070', 0.28)
        T['sconces'].append([sx, 24])


# ══════════ the floor: dark parquet, a casino carpet under the tables ══════════

CARPET = (10, 136, 342, 230)                     # x0, y0, x1, y1


def draw_floor(mc, L, ctx):
    rgb, mix, shade, tint, hsh, noise = mc.rgb, mc.mix, mc.shade, mc.tint, mc.hsh, mc.noise
    a = mc.base.a
    cx0, cy0, cx1, cy1 = CARPET
    for y in range(BACK, FRONT[0]):
        for x in range(6, RW):
            if cx0 <= x <= cx1 and cy0 <= y <= cy1:
                dx, dy = min(x - cx0, cx1 - x), min(y - cy0, cy1 - y)
                d = min(dx, dy)
                if d < 2:
                    col = rgb('#1a0a08')
                elif d < 4:
                    col = rgb('#c89a3a') if (x + y) % 2 else rgb('#a87a2a')            # its gold border
                elif d < 7:
                    col = rgb('#1a0c10') if (x // 3 + y // 3) % 2 else rgb('#2a1218')
                elif d < 8:
                    col = rgb('#8a6a2a')
                else:
                    u, v = (x - cx0) % 18, (y - cy0) % 12
                    col = rgb('#5a0e18')
                    if abs(abs(u - 9) * 0.66 - abs(v - 6)) < 0.6:
                        col = rgb('#8a6a2a')                                             # a lattice of gold lozenges
                    elif abs(u - 9) * 0.66 + abs(v - 6) < 2:
                        col = rgb('#2a4a6a')                                             # a sapphire in each
                    elif (u + v) % 4 == 0:
                        col = rgb('#4a0a12')
                    if hsh(x, y, 861) % 13 == 0:
                        col = shade(col, 0.15)
                a[y, x, :3] = col
                continue
            # herringbone parquet, dark stained, waxed
            u = x % 16
            v = y + (u if u < 8 else 15 - u)
            plank = (v // 6, x // 8)
            k = hsh(plank[0], plank[1], 862) % 4
            col = rgb(('#3a2014', '#44261a', '#4e2c1c', '#341c10')[k])
            if v % 6 == 0 or u in (0, 8):
                col = rgb('#1e0e08')
            elif v % 6 == 1:
                col = tint(col, 0.08)
            elif noise(x * 0.5, v * 1.5, 3, 863) > 0.45:
                col = shade(col, 0.12)
            if y < BACK + 6:
                col = shade(col, 0.4 - 0.06 * (y - BACK))                                # in the wall's shadow
            a[y, x, :3] = col


# ══════════ the bar ══════════

def draw_bar(mc, L, ctx):
    rgb, mix, shade, tint = mc.rgb, mc.mix, mc.shade, mc.tint
    put, at, at_tl = ctx['put'], ctx['at'], ctx['at_tl']
    T = L['things']
    x0, x1, top, foot = BAR
    bb = art.back_bar(x1 - x0 - 4, BACK - 4)
    put(at_tl(bb, x0 + 2, 2))
    # the barman stands behind the counter (the page draws him, as people are drawn: speakeasy.tsx)
    T.setdefault('staff', {})['barman'] = [82, top + 8]
    counter = art.bar_counter(x1 - x0 + 1, top_h=12, face_h=foot - top - 11)
    put(at_tl(counter, x0, top), over=foot, shadow=True)
    mc.drop(x0, x1, foot + 1, 0.4, 3)
    mc.block(x0, top - 2, x1, foot)

    def things(c):
        c.paste(art.register(), x1 - 26, top - 10)
        for k, tx in enumerate((22, 30, 58, 112, 120)):
            art.teacup(c, x0 + tx, top + 6 + (k % 2) * 2, ('#f4f0e8', '#e8f0f4', '#f4e8ec')[k % 3])
        # a cocktail shaker, a bowl of lemons, a soda siphon
        c.part(mc.rows(x0 + 44, top - 4, x0 + 47, top + 6), mc.Mat('#b8bcc8', hi='#eef0f6', lo='#6a6e7a'), hi='l', lo='r')
        c.part(mc.rows(x0 + 45, top - 6, x0 + 46, top - 5), mc.Mat('#b8bcc8', hi='#eef0f6', lo='#6a6e7a'), hi='t', lo='b')
        c.part(mc.ellipse(x0 + 72, top + 5, 6, 3), mc.Mat('#c8dce0', hi='#ffffff', lo='#7a8a90'), hi='t', lo='b')
        for dx in (-3, 0, 3, -1, 2):
            c.part(mc.ellipse(x0 + 72 + dx, top + 3 - (1 if dx in (-1, 2) else 0), 1.6, 1.3), mc.Mat('#f2d23a', hi='#fff48a', lo='#b89a1a'), hi='t', lo='b')
        c.part(mc.rows(x0 + 92, top - 8, x0 + 96, top + 6), mc.Mat('#3a7ab8', hi='#8ac8f0', lo='#1a3a6a'), hi='l', lo='r')
        c.part(mc.rows(x0 + 93, top - 11, x0 + 98, top - 9), mc.Mat('#b8bcc8', hi='#eef0f6', lo='#6a6e7a'), hi='t', lo='b')
    put(things, over=foot)
    L['spots'] = [['fridge', x0, top - 16, x1 - x0 + 1, foot - top + 16]]
    T['bar'] = [x0, top - 16, x1 - x0 + 1, foot - top + 16]
    # stools along its front: whoever sits faces the bar
    st = art.stool()
    T['stools'] = []
    for sx in (24, 50, 76, 102, 128):
        put(at(st, sx, foot + 22), shadow=True, split=(foot + 5, foot + 22))   # (its seat's front and its column over the sitter)
        mc.block(sx - 5, foot + 12, sx + 5, foot + 22)
        T['stools'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=foot + 14, ax=sx, ay=foot + 32, pose='back', flip=False, hit=[sx - 9, foot - 18, 18, 42]))
    mc.light((x0 + x1) // 2, top + 4, 90, 26, '#ffcc80', 0.22)


# ══════════ the stage ══════════

def draw_stage(mc, L, ctx):
    rgb = mc.rgb
    put, at, at_tl = ctx['put'], ctx['at'], ctx['at_tl']
    T = L['things']
    x0, x1, top, foot = STAGE
    put(at_tl(art.stage_back(x1 - x0 + 1, BACK + 2), x0, 0), edge=False)
    put(at_tl(art.stage_platform(x1 - x0 + 1, foot - top - 7, 7), x0, top), shadow=True)
    mc.drop(x0, x1, foot + 1, 0.4, 3)
    put(at(art.piano(), x0 + 26, top + 26), shadow=True)
    put(at(art.double_bass(), x0 + 60, top + 30), shadow=True)
    put(at(art.drum_kit(), x0 + 88, top + 24), shadow=True)
    T['drums'] = [x0 + 68, top - 10, 40, 34]
    put(at(art.mic_stand(), x0 + 112, top + 36), shadow=True)
    gram = art.gramophone()                                                    # (only to look at)
    gx, gy = x1 - 18, top + 36
    put(at(gram, gx, gy), shadow=True)
    mc.block(x0, top - 4, x1, foot)
    for fx in range(x0 + 8, x1 - 6, 16):
        mc.light(fx, foot - 8, 10, 8, '#fff0b0', 0.2)
    mc.light((x0 + x1) // 2, top + 14, 80, 34, '#ffb060', 0.2)
    T['stage'] = [x0, top, x1 - x0, foot - top]


# ══════════ the cashier's cage ══════════

def draw_cage(mc, L, ctx):
    put, at, at_tl = ctx['put'], ctx['at'], ctx['at_tl']
    T = L['things']
    x0, x1, foot = CAGE
    h = foot - 24
    cv, board, win = art.cage(x1 - x0 + 1, h)
    put(at_tl(cv, x0, 24), shadow=True)
    T.setdefault('staff', {})['cashier'] = [x0 + win[0] + win[2] // 2, 24 + win[1] + win[3] + 6]     # (the page draws her)
    put(at_tl(art.cage_front(x1 - x0 + 1, h, win), x0, 24), edge=False, over=foot)                    # the bars in front of her
    mc.drop(x0, x1, foot + 1, 0.4, 3)
    mc.block(x0, BACK, x1, foot)
    T['cage'] = [x0, 24, x1 - x0 + 1, foot - 24]
    T['board'] = [x0 + board[0], 24 + board[1], board[2], board[3]]
    T['bell'] = [x0 + win[0] + 5, 24 + win[1] + win[3] - 5]
    T['cageFoot'] = [x0 + win[0] + win[2] // 2, foot + 14]
    mc.light(x0 + win[0] + win[2] // 2, 24 + win[1] + 10, 30, 22, '#ffd890', 0.24)


# ══════════ the slot machines ══════════

def draw_slots(mc, L, ctx):
    put, at = ctx['put'], ctx['at']
    T = L['things']
    st = art.stool()
    T['slots'] = []
    for k, sx in enumerate(SLOTS):
        m = art.slot_machine(k)
        put(at(m, sx, SLOT_FOOT), shadow=True)
        left, top = sx - m.w // 2, SLOT_FOOT - m.h + 1
        mc.block(sx - 12, BACK, sx + 12, SLOT_FOOT)
        put(at(st, sx - 2, SLOT_FOOT + 24), shadow=True, split=(SLOT_FOOT + 7, SLOT_FOOT + 24))
        mc.block(sx - 7, SLOT_FOOT + 14, sx + 3, SLOT_FOOT + 24)
        seat = len(L['seats'])
        L['seats'].append(dict(x=sx - 2, y=SLOT_FOOT + 16, ax=sx - 2, ay=SLOT_FOOT + 32, pose='back', flip=False, hit=[sx - 12, top, 24, SLOT_FOOT + 26 - top]))
        T['slots'].append(dict(box=[left, top, m.w, m.h], reels=[left + 6, top + 14, 11, 7], light=[left + 11, top + 2], cup=[left + 11, top + 42], seat=seat))
        mc.light(sx, SLOT_FOOT - 30, 18, 26, ('#ff7a7a', '#7ab8ff', '#8affa0')[k], 0.22)


# ══════════ roulette ══════════

def draw_roulette(mc, L, ctx):
    put, at, at_tl, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['shadow']
    T = L['things']
    x0, x1, top, foot = ROUL
    tv, wheel, lay = art.roulette_table(x1 - x0 + 1, foot - top + 1)
    T.setdefault('staff', {})['croupier'] = [x0 + wheel[0] + 2, top + 3]          # behind the wheel (the page draws him)
    mc.block(x0 + wheel[0] - 6, top - 8, x0 + wheel[0] + 8, top)
    shadow((x0 + x1) // 2, foot + 1, (x1 - x0) // 2, 3, 0.4)
    put(at_tl(tv, x0, top), over=foot)
    mc.block(x0, top + 2, x1, foot)
    seats = []
    for (sx, sy, face) in ((76, top - 4, 'down'), (106, top - 4, 'down'), (136, top - 4, 'down'),
                           (34, foot + 14, 'up'), (66, foot + 14, 'up'), (98, foot + 14, 'up'), (130, foot + 14, 'up'), (160, foot + 2, 'left')):
        seats.append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=sy, ax=sx, ay=sy, pose='stand', flip=False, face=face, only=True, hit=[0, 0, 0, 0]))
    T['roulette'] = dict(table=[x0, top - 6, x1 - x0 + 1, foot - top + 6], wheel=[x0 + wheel[0], top + wheel[1], wheel[2], wheel[3]],
                         layout=[x0 + lay[0], top + lay[1], lay[2], lay[3]], spots=seats)


# ══════════ blackjack ══════════

def draw_blackjack(mc, L, ctx):
    put, at, at_tl, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['shadow']
    T = L['things']
    cx, ty, rx, ry = BJ
    T.setdefault('staff', {})['dealer'] = [cx, ty + 4]                            # behind the table's straight edge (the page draws him)
    mc.block(cx - 8, ty - 8, cx + 8, ty)
    tv, shoe, circles = art.bj_table(rx, ry)
    shadow(cx, ty + ry + 6, rx - 6, 4, 0.4)
    put(at_tl(tv, cx - rx, ty), over=ty + 12)                      # (whoever sits round its curve is in front of it)
    mc.block(cx - rx, ty + 2, cx + rx, ty + ry + 6)
    st = art.stool()
    seats = []
    for k, a in enumerate((162, 126, 90, 54, 18)):
        sx = round(cx + (rx + 13) * math.cos(math.radians(a)))
        sy = round(ty + (ry + 15) * math.sin(math.radians(a)))
        put(at(st, sx, sy + 8), over=sy - 1, shadow=True, split=(sy - 9, sy + 8))   # (in front of the table; its seat's front over the sitter)
        mc.block(sx - 5, sy - 2, sx + 5, sy + 8)
        seats.append(len(L['seats']))
        pose = 'side' if k in (0, 4) else 'back'
        ax = sx + (-14 if k == 0 else 14 if k == 4 else 0)
        L['seats'].append(dict(x=sx, y=sy, ax=ax, ay=sy + 18 if k not in (0, 4) else sy + 10, pose=pose, flip=(k == 0), hit=[sx - 9, sy - 30, 18, 40]))
    T['bj'] = dict(table=[cx - rx, ty - 30, 2 * rx + 1, tv.h + 30], shoe=[cx - rx + shoe[0], ty + shoe[1]],
                   circles=[[cx - rx + x, ty + y] for x, y in circles], seats=seats, dealer=[cx, ty - 28], felt=[cx, ty, rx, ry])


# ══════════ the booths ══════════

def draw_booths(mc, L, ctx):
    put, at_tl, shadow = ctx['put'], ctx['at_tl'], ctx['shadow']
    T = L['things']
    T['booths'] = []
    y0, y1 = BOOTH_Y
    for (x0, x1) in BOOTHS:
        w, h = x1 - x0 + 1, y1 - y0 + 1
        shadow((x0 + x1) // 2, y1 + 1, w // 2, 3, 0.4)
        put(at_tl(art.booth(w, h, 'body'), x0, y0))
        # the table, in front of whoever sits either side of it: they sit far enough out (against the booth's sides)
        # that only their knees go under its top, never their faces (2026-11-24: a face behind the table)
        put(at_tl(art.booth(w, h, 'table'), x0, y0), over=y1 - 4)
        mc.block(x0, y0, x1, y1 - 2)
        lx = (x0 + x1) // 2
        mc.light(lx, y0 + 24, 26, 18, '#c8ffb0', 0.18)
        for (sx, flip) in ((x0 + 4, True), (x1 - 4, False)):         # (a face reaches 12 dots ahead of a sitter's middle)
            for sy in (y0 + 30, y0 + 48):
                T['booths'].append(len(L['seats']))
                L['seats'].append(dict(x=sx, y=sy, ax=sx + (6 if flip else -6), ay=y1 + 10, pose='side', flip=flip, hit=[sx - 9, sy - 30, 18, 34]))


# ══════════ the front wall, cut low, and the door ══════════

def draw_front(mc, L, ctx):
    rgb, mix, shade, tint, hsh = mc.rgb, mc.mix, mc.shade, mc.tint, mc.hsh
    put = ctx['put']
    T = L['things']
    a = mc.base.a
    y0, y1 = FRONT
    for y in range(y0, y1 + 1):
        for x in range(0, RW):
            if DOOR[0] + 2 <= x <= DOOR[1] - 2:
                # the threshold: a worn stone step, the room's light spilling over it
                col = rgb('#6a6458') if y < y0 + 3 else rgb('#4a463e') if (x + y) % 3 else rgb('#544e44')
                if y == y1:
                    col = rgb('#2a2620')
                a[y, x, :3] = col
                continue
            d = abs(x - LAMP[0])
            warm = max(0.0, 1 - d / 120)
            if y < y0 + 4:                                                       # the wall's top: its coping
                col = rgb(('#8a6a5a', '#7a5a4a', '#5a3e32', '#2a1a14')[y - y0])
                col = mix(col, rgb('#ffb060'), warm * 0.2)
            else:
                col = brick(mc, x, y, 0, y0 + 4, 3, warm)
                col = shade(col, 0.15)
            if y == y1:
                col = rgb('#140c0a')
            a[y, x, :3] = col
    mc.block(0, y0 - 2, DOOR[0] - 1, y1)
    mc.block(DOOR[1] + 1, y0 - 2, RW, y1)
    # the piers either side of the door, rising to a lintel, the lamp on its gooseneck over it
    p0, p1 = DOOR[0] - 8, DOOR[1] + 8
    ptop = FRONT[1] - 48

    def piers(c):
        for (xa, xb) in ((p0, DOOR[0] + 1), (DOOR[1] - 1, p1)):
            for y in range(ptop, y1 + 1):
                for x in range(xa, xb + 1):
                    col = brick(mc, x, y, xa, ptop, 5, max(0.0, 1 - abs(x - LAMP[0]) / 40))
                    if x == xa:
                        col = tint(col, 0.15)
                    elif x == xb:
                        col = shade(col, 0.3)
                    c.px(x, y, col)
        c.part(mc.rows(p0 - 2, ptop - 6, p1 + 2, ptop - 1), mc.Mat('#7a6a5a', hi='#b8a48a', lo='#3a2e26'), hi='tl', lo='rb')   # the lintel
        c.rect(p0, ptop - 6, p1, ptop - 6, rgb('#d8c4a4'))
        # the frame: a steel jamb inside the brick
        for x in (DOOR[0] + 1, DOOR[1] - 1):
            c.rect(x, ptop, x, y1, rgb('#5a5e66'))
        c.rect(DOOR[0] + 1, ptop, DOOR[1] - 1, ptop, rgb('#5a5e66'))
        c.paste(art.lamp(), LAMP[0] - 9, ptop - 18)
        c.rect(LAMP[0] + 3, ptop - 18, LAMP[0] + 12, ptop - 17, art.IRON.base)
        c.rect(LAMP[0] + 12, ptop - 17, LAMP[0] + 12, ptop - 6, art.IRON.base)
    put(piers, over=y1)
    # inside the doorway, before the page draws the door: the dark of a hall, warm at the floor
    for y in range(ptop + 1, y0):
        for x in range(DOOR[0] + 2, DOOR[1] - 1):
            pass
    T['peep'] = dict(frame=[DOOR[0], y1 - 47], box=[DOOR[0] - 2, y1 - 50, DOOR[1] - DOOR[0] + 5, 54], inside=[(DOOR[0] + DOOR[1]) // 2, y0 - 10],
                     outside=[(DOOR[0] + DOOR[1]) // 2, y1 + 12], z=y1)
    mc.light(LAMP[0], LAMP[1] + 30, 70, 46, '#ffd080', 0.32)
    mc.light(LAMP[0], y1 + 14, 60, 18, '#ffc870', 0.22)


# ══════════ the alley's things ══════════

def draw_alley_things(mc, L, ctx):
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    y1 = FRONT[1]
    dx, dy = 436, y1 + 26
    shadow(dx, dy + 1, 22, 3, 0.45)
    put(at(art.dumpster(), dx, dy), over=dy)
    mc.block(dx - 22, y1, dx + 22, dy)
    T['cat'] = [dx - 6, dy - 26]
    for k, (tx, lid) in enumerate(((470, True), (490, False))):
        shadow(tx, y1 + 22, 8, 2, 0.45)
        put(at(art.trash_can(lid), tx, y1 + 22), over=y1 + 22)
        mc.block(tx - 8, y1 + 2, tx + 8, y1 + 22)
    shadow(394, y1 + 25, 11, 2, 0.45)
    put(at(art.crates(), 394, y1 + 25), over=y1 + 25)
    mc.block(383, y1 + 2, 405, y1 + 25)
    # an upturned crate by the door to sit on
    def seatcrate(c):
        c.part(mc.rows(294, y1 + 14, 310, y1 + 24), mc.Mat('#a8784a', hi='#d8a870', lo='#6a4422'), hi='tl', lo='rb')
        c.rect(295, y1 + 18, 309, y1 + 18, mc.rgb('#6a4422'))
        for x in range(297, 309, 4):                                              # its slats and the gaps between them
            c.rect(x, y1 + 19, x, y1 + 23, mc.rgb('#6a4422'))
        c.rect(300, y1 + 16, 304, y1 + 16, mc.rgb('#3a2414'))                    # a hand hole
    shadow(302, y1 + 25, 9, 2, 0.45)
    put(seatcrate, shadow=True)
    mc.block(294, y1 + 14, 310, y1 + 24)
    T['crate'] = len(L['seats'])
    L['seats'].append(dict(x=302, y=y1 + 18, ax=302, ay=y1 + 32, pose='front', flip=False, hit=[292, y1 - 12, 20, 38]))


def draw_stop(mc, L, ctx):
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 30, STOP[0] + 2, STOP[1])
    bus.route(L)
    mc.light(STOP[0] + 12, STOP[1] - 8, 30, 18, '#c8d8ff', 0.16)


# ══════════ the lamps over the tables, the chandelier ══════════

def draw_lamps(mc, L, ctx):
    put, at = ctx['put'], ctx['at']
    T = L['things']
    rgb = mc.rgb
    ch = art.chandelier()
    cx, cy = 174, 126
    for y in range(cy - 56, cy - 24):                                          # its chain, up into the dark over the room
        if y > cy - 40 or y % 2 == 0:
            mc.base.px(cx, y, mc.mix(mc.base.get(cx, y), rgb('#8a6a2a') if y % 3 == 0 else rgb('#2a1e10'), 0.85 if y > cy - 40 else 0.5))
    put(at(ch, cx, cy), over=146)
    mc.light(cx, cy, 90, 50, '#ffe0a0', 0.2)
    T['chandelier'] = [cx, cy - 12]
    T['lamps'] = [[82, 168], [BJ[0], 160], [cx, cy], [80, 92], [230, 90], [440, 160], [397, 160]]
