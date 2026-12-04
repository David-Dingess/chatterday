"""The all-night diner: out on the bus. A chrome-and-neon roadside diner, cut away and seen from above and in front like
the house's own rooms: its back wall across the top (the menu board, the kitchen pass with its heat lamps, order wheel
and bell, the wall clock, the coffee machine, the shelves of sundae glasses, the Regulars board, neon tube along the top,
two big windows onto the night over the booths), the back counter under it with the flat-top grill, the toaster and the
pie case; the long counter with nine chrome stools; the black-and-white checker floor; red vinyl booths, two under the
windows and four free-standing in a row; the jukebox glowing in the corner, the coat stand and the gumball machine by the
door. Its front wall is cut down to a stub of fluted steel with a red stripe, with the door in it. Outside, along the
bottom, the wet pavement and the kerb, the newspaper box, and the bus stop on the road; on the right, a strip of the lot
with the tall DINER sign on its pole and a pay phone.

Sit at the counter or in a booth and order from the menu; somebody can go behind the counter and work the grill (the
page: client/src/basement/diner.tsx; the server: server/basement/diner.ts; the numbers both use: diner-logic.ts). The
jukebox is the house's music player. SHELL = False: no basement, its own ground. No seasons (it is indoors, and the lot
is asphalt): the page lays the night over the outside and over the windows, and the rain when it is wet."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'The diner'
BLURB = 'Open all night: booths, the counter, the jukebox'
ORDER = 1180
SHELL = False
VIGNETTE = 0.1
GROUND = (4, 86, 526, 300)                       # where feet may go: the diner's floor, the lot, the pavement to the gutter
EXTRA = {}


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


bus = _load('bus_art')
art = _load('diner_art')
yard = _load('yard_art')

# ── where everything is ──
IX1 = 452                                        # the diner's inside runs from x 4 to here; its right wall, then the lot
RWALL = (452, 459)
LOT = 460
WF = 84                                          # the foot of the back wall (the floor starts here)
BC = (44, 330, 62, 74, 92)                       # the back counter: x0, x1, its top's far edge, its front's top, its foot
FC = (4, 300, 108, 118, 134)                     # the front counter, the same
SY = 146                                         # where the stool sitters' feet are
STOOLS = [22 + 30 * k for k in range(9)]
COOK = (197, 120)                                # the cook at the grill (feet behind the counter), facing up
GRILL = (150, 244)
LED = (250, 77, 76, 13)                          # the grill's board in the back counter's front: x, y, w, h                               # the flat-top's x span, set in the back counter
PASS = (148, 246, 14, 54)                        # the kitchen pass: x0, x1, y0, its shelf
FRONT = (262, 270)                               # the front wall's stub: its top and its foot
DOOR = (66, 94)                                  # the door in it
WALK = (271, 300)
KERB = (301, 304)
ROAD = (305, 333)
BUS_LANE = 333
STOP = (24, 296)                                 # the foot of the bus stop's pole
EXIT = bus.exit_at(*STOP, side='right', face='down')      # riders wait at (40, 298): the bus stands over x 0..146
TOP_BOOTHS = [(366, 110), (422, 110)]            # (the table's middle, the sitters' feet) for the booths under the windows
LOW_BOOTHS = [(226, 236), (282, 236), (338, 236), (394, 236)]
WINDOWS = [(340, 12, 392, 62), (398, 12, 448, 62)]
SIGN_FOOT = (494, 292)


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H = mc.W, mc.H
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    art.setup(mc)
    yard.setup(mc)
    T = L['things']

    def put(draw_, over=None, shadow=False, edge=True):
        """mc.put / mc.put_over for a scene with no walls (outlined on a canvas one dot bigger all round)."""
        t = Cv(W, H)
        draw_(t)
        a = np.pad(t.a, ((1, 1), (1, 1), (0, 0)))
        a = (mc.outline(a) if edge else a)[1:-1, 1:-1]
        m = a[..., 3] > 0
        if not m.any():
            return
        if shadow:
            mc.foot_shadow(m)
        if over is None:
            base.a[m] = a[m]
            return
        ys, xs = np.nonzero(m)
        x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
        for c0 in range(x0, x1 + 1, 200):                       # (in strips: the sheet they are packed on is 256 wide)
            c1 = min(x1, c0 + 199)
            if (a[y0:y1 + 1, c0:c1 + 1, 3] > 0).any():
                mc.occluders.append((a[y0:y1 + 1, c0:c1 + 1].copy(), dict(x=c0, y=y0, w=c1 - c0 + 1, h=y1 - y0 + 1, z=over)))

    def at(cv, x, y):
        return lambda c: c.paste(cv, x - cv.w // 2, y - cv.h + 1)

    def at_tl(cv, x, y):
        return lambda c: c.paste(cv, x, y)

    def shadow(cx, cy, rx, ry, k=0.32, seed=1):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + mc.noise(x, y, 9, seed) * 0.25
                if d <= 1 and (d < 0.74 or (x + y) % 2 == 0) and 0 <= x < W and 0 <= y < H and base.get(x, y):
                    base.px(x, y, mix(base.get(x, y), (14, 12, 22), k))

    ctx = dict(put=put, at=at, at_tl=at_tl, shadow=shadow)
    base.a[..., 3] = 255
    draw_floor(mc, L)
    draw_outside(mc, L, ctx)
    draw_wall(mc, L, ctx)
    draw_back_counter(mc, L, ctx)
    draw_front_counter(mc, L, ctx)
    draw_booths(mc, L, ctx)
    draw_floor_things(mc, L, ctx)
    draw_front(mc, L, ctx)
    draw_lot(mc, L, ctx)
    walk_blocks(mc, L)
    EXTRA['plates'] = art.plates_sheet().a
    EXTRA['grill'] = art.grill_sheet().a
    T['plateCell'] = list(art.plate_cell())
    T['dishes'] = list(art.DISHES)
    T['grillKinds'] = list(art.GRILL_KINDS)
    T['busLane'] = BUS_LANE
    T['status'] = 'At the diner'
    T['bg'] = 'var(--diner-bg, #2a2630)'


# ══════════ the floor: black and white checker, polished ══════════

def draw_floor(mc, L):
    rgb, mix, shade, tint, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.base
    a = base.a
    white, black = rgb('#d8d2c2'), rgb('#3a3640')
    for y in range(WF, FRONT[1] + 1):
        for x in range(4, IX1):
            tx, ty = (x - 4) // 12, (y - WF) // 9
            u, v = (x - 4) % 12, (y - WF) % 9
            dark = (tx + ty) % 2 == 1
            col = black if dark else white
            # each tile a little different, its top-left lip catching the light, its foot in shade; grout between
            k = (mc.hsh(tx, ty, 71) % 7) * 0.012
            col = shade(col, k) if dark else shade(col, k * 0.6)
            if u == 0 or v == 0:
                col = rgb('#8a867c') if not dark else rgb('#4a4850')
            elif u == 1 or v == 1:
                col = tint(col, 0.14 if dark else 0.05)
            elif u == 11 or v == 8:
                col = shade(col, 0.1)
            # polish: a soft sheen across it, scuffs, a fleck now and then
            sh = mc.noise(x, y, 30, 72)
            if sh > 0.3:
                col = tint(col, (sh - 0.3) * (0.2 if dark else 0.06))
            if mc.hsh(x, y, 73) % 37 == 0:
                col = shade(col, 0.08) if not dark else tint(col, 0.08)
            if (x * 3 - y * 2) % 151 == 0 and mc.hsh(x // 30, y // 30, 74) % 3 == 0:
                col = shade(col, 0.1)                                        # a heel scuff
            if y < WF + 4:
                col = shade(col, 0.3 - 0.07 * (y - WF))                       # under the back counter's lip
            a[y, x, :3] = col


# ══════════ the back wall ══════════

def draw_wall(mc, L, ctx):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    put, shadow = ctx['put'], ctx['shadow']
    T = L['things']
    m = art.mats()
    a = base.a
    cream, mint = rgb('#efe4c8'), rgb('#9ad8c8')
    for y in range(0, WF):
        for x in range(0, IX1 + 8):
            if y < 4:
                col = rgb('#1a1620') if y < 3 else rgb('#2e2834')                     # the cut ceiling
            elif y < 8:
                col = (rgb('#c8cfd8'), rgb('#eef2f6'), rgb('#9aa2ac'), rgb('#5e6670'))[y - 4]   # a chrome crown strip
            elif y < 56:
                # cream enamel panels, their seams every 32 lit on the left and shaded on the right, faintly mottled
                px_ = (x - 4) % 32
                col = cream
                n = mc.noise(x, y, 14, 75) * 0.025
                col = tint(col, n) if n > 0 else shade(col, -n)
                if px_ == 0:
                    col = shade(cream, 0.22)
                elif px_ == 1:
                    col = tint(cream, 0.2)
                elif px_ == 31:
                    col = shade(cream, 0.08)
                if y in (8, 9):
                    col = shade(col, 0.18 - 0.08 * (y - 8))
                if mc.hsh(x, y, 76) % 53 == 0:
                    col = shade(col, 0.05)
            elif y < 60:
                col = (rgb('#f04a52'), rgb('#c8262e'), rgb('#c8262e'), rgb('#7a1018'))[y - 56]      # the red stripe
            elif y < 62:
                col = (rgb('#eef2f6'), rgb('#8a929c'))[y - 60]                                    # a chrome strip under it
            else:
                # mint tiles below, small and square, grouted
                u, v = (x - 4) % 6, (y - 62) % 6
                col = mint if (mc.hsh((x - 4) // 6, (y - 62) // 6, 77) % 5) else tint(mint, 0.08)
                if u == 0 or v == 0:
                    col = rgb('#d8d2c2')
                elif u == 1 or v == 1:
                    col = tint(col, 0.15)
                elif u == 5 or v == 5:
                    col = shade(col, 0.12)
                if y >= WF - 4:
                    col = shade(col, 0.1 + 0.05 * (y - WF + 4))
            a[y, x, :3] = col
    # the neon tube along the top of the wall: pink, on little standoffs, the glow on the enamel under it
    for x in range(6, IX1 - 2):
        a[9, x, :3] = rgb('#ff6ab4'); a[10, x, :3] = rgb('#ff9ad0') if x % 9 else rgb('#ffffff')
        a[11, x, :3] = rgb('#c8287a')
        for y in range(12, 18):
            a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), rgb('#ff6ab4'), 0.2 * (1 - (y - 12) / 6))
        if x % 40 == 20:
            a[12, x, :3] = rgb('#8a929c')
    T['neonTube'] = [6, 9, IX1 - 8, 3]

    # ── the Regulars board: a black felt letter board in a chrome frame (the page puts the names on it) ──
    def board(c):
        c.part(mc.rows(4, 16, 40, 58), m['chrome'], hi='tl', lo='rb')
        for y in range(18, 57):
            for x in range(6, 39):
                c.px(x, y, rgb('#1e1e24') if (y % 2) else rgb('#26262e'))              # the felt's ribs
        art.tiny(c, 22 - art.tiny_w('THE') // 2, 19, 'THE', '#f4f0e6')
        art.tiny(c, 7, 25, 'REGULARS', '#ffd23a')
        c.rect(7, 31, 37, 31, rgb('#c8262e'))
    put(board)
    T['regulars'] = [6, 33, 33, 23]
    T['regularsBox'] = [4, 16, 37, 43]

    # ── the menu board: black, white letters on its grooves, prices in yellow ──
    MX0, MY0, MX1, MY1 = 42, 13, 140, 48

    def menu(c):
        c.part(mc.rows(MX0, MY0, MX1, MY1), Mat('#5a3a20', hi='#8a5a34', lo='#2a1608'), hi='tl', lo='rb')
        for y in range(MY0 + 2, MY1 - 1):
            for x in range(MX0 + 2, MX1 - 1):
                c.px(x, y, rgb('#1c1c22') if y % 2 else rgb('#222228'))
        art.tiny(c, (MX0 + MX1) // 2 - art.tiny_w('MENU') // 2, MY0 + 2, 'MENU', '#ff6a74')
        c.rect(MX0 + 6, MY0 + 4, MX0 + 36, MY0 + 4, rgb('#5a5a62')); c.rect(MX1 - 36, MY0 + 4, MX1 - 6, MY0 + 4, rgb('#5a5a62'))
        items = [('BURGER', '4.25'), ('FRIES', '1.50'), ('SHAKE', '2.75'), ('WAFFLE', '3.50'),
                 ('PIE', '2.25'), ('COFFEE', '.75'), ('CHEESE', '2.95'), ('SUNDAE', '3.25')]
        for k, (name, price) in enumerate(items):
            col, row = k // 4, k % 4
            x = MX0 + 4 + col * 49
            y = MY0 + 8 + row * 6
            art.tiny(c, x, y, name, '#f2eee4')
            art.tiny(c, x + 43 - art.tiny_w(price), y, price, '#ffd23a')
        c.rect(MX0 + 49, MY0 + 9, MX0 + 49, MY1 - 3, rgb('#3a3a42'))
    put(menu)
    T['menu'] = [MX0, MY0, MX1 - MX0 + 1, MY1 - MY0 + 1]

    # ── the kitchen pass: a hatch through to the kitchen, steel all round, heat lamps hung in it, the order wheel at
    #    its top with tickets clipped on, the shelf in front with the bell; the kitchen's steel and a hanging pan beyond ──
    px0, px1, py0, shelf = PASS

    def hatch(c):
        c.part(mc.rows(px0 - 3, py0 - 3, px1 + 3, shelf + 1), m['steel'], hi='tl', lo='rb')
        for y in range(py0, shelf):
            for x in range(px0, px1 + 1):
                t = (y - py0) / (shelf - py0)
                col = mix(rgb('#5a5450'), rgb('#3a3634'), t)
                if (x - px0) % 26 == 0:
                    col = shade(col, 0.2)                                          # the kitchen's steel panels
                if y > shelf - 14 and (x * 2 + y) % 23 == 0:
                    col = tint(col, 0.15)
                c.px(x, y, col)
        # the kitchen beyond: a range hood, a rack of pans, a hanging ladle
        c.part(mc.rows(px0 + 8, py0 + 1, px0 + 50, py0 + 6), Mat('#8a929c', hi='#c8cfd8', lo='#4a525c'), hi='t', lo='b')
        for k, hx in enumerate(range(px0 + 60, px1 - 8, 10)):
            c.rect(hx, py0 + 2, hx, py0 + 8, rgb('#6a6e76'))
            c.part(mc.ellipse(hx, py0 + 11, 3.5, 2.5), Mat('#3a3a42', hi='#5a5a66', lo='#1a1a20'), hi='tl', lo='rb')
        # the order wheel: a chrome ring at the top of the hatch, tickets clipped round it
        wx, wy = (px0 + px1) // 2, py0 + 4
        c.part(mc.ellipse(wx, wy, 13, 3), m['chrome'], hi='t', lo='b')
        c.part(mc.ellipse(wx, wy, 10, 2), Mat('#4a4a52', hi='#6a6a74', lo='#2a2a30'), hi='t', lo='b')
        for k in range(7):
            tx = wx - 12 + k * 4
            c.rect(tx, wy + 2, tx + 2, wy + 8 + (k % 3), rgb('#f6f2e4'))
            c.px(tx, wy + 4, rgb('#c8262e')); c.rect(tx, wy + 6, tx + 1, wy + 6, rgb('#8a8a92'))
        # the heat lamps: two red-shaded lamps on cords, glowing
        for lx in (px0 + 22, px1 - 22):
            c.rect(lx, py0, lx, py0 + 14, rgb('#2a2a30'))
            c.part([(py0 + 15, lx - 3, lx + 3), (py0 + 16, lx - 4, lx + 4), (py0 + 17, lx - 5, lx + 5), (py0 + 18, lx - 5, lx + 5)],
                   Mat('#c8262e', hi='#f0545a', lo='#7a1018'), hi='t', lo='b')
            c.rect(lx - 3, py0 + 19, lx + 3, py0 + 19, rgb('#ffb04a')); c.rect(lx - 2, py0 + 20, lx + 2, py0 + 20, rgb('#ffe08a'))
        # the shelf: a steel ledge, plates waiting under the lamps
        c.part(mc.rows(px0 - 4, shelf - 2, px1 + 4, shelf + 2), m['chrome'], hi='t', lo='b')
        for k, sx in enumerate((px0 + 14, px0 + 30)):
            c.part(mc.ellipse(sx, shelf - 3, 6, 1.6), Mat('#f4f2ec', hi='#ffffff', lo='#bcb8ae'), hi='t', lo='b')
            c.rect(sx - 3, shelf - 5, sx + 3, shelf - 4, rgb('#d8902a') if k == 0 else rgb('#e8b050'))
            c.px(sx - 2, shelf - 6, rgb('#f4c060'))
        # the bell on the shelf
        bx = px1 - 14
        c.part([(shelf - 7, bx - 1, bx + 1), (shelf - 6, bx - 3, bx + 3), (shelf - 5, bx - 4, bx + 4), (shelf - 4, bx - 4, bx + 4)],
               Mat('#d8b040', hi='#fff0a0', lo='#8a6a10'), hi='tl', lo='rb')
        c.rect(bx, shelf - 8, bx, shelf - 8, rgb('#5a5a62'))
        c.rect(bx - 5, shelf - 3, bx + 5, shelf - 3, rgb('#3a3a42'))
        # 'ORDER UP' on a plate over it
        art.tiny(c, px0 + 2, py0 - 9, 'PICK UP', '#2a2a30') if False else None
    mc.pool((px0 + px1) // 2, shelf + 4, 50, 8, '#ffb050', 0.25)
    put(hatch)
    T['bell'] = [px1 - 20, shelf - 10, 13, 9]
    T['wheel'] = [(px0 + px1) // 2 - 14, py0, 28, 12]
    T['heat'] = [[px0 + 22, py0 + 20], [px1 - 22, py0 + 20]]
    mc.light((px0 + px1) // 2, shelf - 2, 60, 12, '#ffb050', 0.3)
    # the teal neon round the hatch
    for x in range(px0 - 6, px1 + 7):
        for y in (py0 - 6, ):
            a[y, x, :3] = rgb('#5ae8d8'); a[y + 1, x, :3] = rgb('#2aa898')
    for y in range(py0 - 6, shelf - 4):
        for x in (px0 - 6, px1 + 6):
            a[y, x, :3] = rgb('#5ae8d8'); a[y, x + 1, :3] = rgb('#2aa898')
    T['neonPass'] = [px0 - 6, py0 - 6, px1 - px0 + 14, shelf - py0 + 2]

    # ── the clock: a big chrome-rimmed wall clock (the page turns its hands) ──
    CX, CY, CR = 266, 22, 10

    def clock(c):
        c.part(mc.ellipse(CX, CY, CR, CR), m['chrome'], hi='tl', lo='rb')
        c.part(mc.ellipse(CX, CY, CR - 2, CR - 2), Mat('#fbf8ee', hi='#ffffff', lo='#d8d2c0'), hi='tl', lo='rb')
        for k in range(12):
            ang = k * math.pi / 6
            c.px(round(CX + (CR - 3.5) * math.sin(ang)), round(CY - (CR - 3.5) * math.cos(ang)), rgb('#2a2a30') if k % 3 else rgb('#c8262e'))
        art.tiny(c, CX - 5, CY + 2, 'EAT', '#c8262e') if False else None
    put(clock)
    T['clock'] = [CX, CY, CR - 2]

    # ── the shelves of sundae glasses and the Regulars' mugs ──
    def shelves(c):
        for sy in (34, 50):
            c.part(mc.rows(292, sy, 332, sy + 2), m['chrome'], hi='t', lo='b')
            c.rect(293, sy + 3, 331, sy + 3, shade(rgb('#efe4c8'), 0.25))
            for x in (294, 330):
                c.rect(x, sy + 3, x, sy + 5, rgb('#8a929c'))
        for k in range(6):                                                    # tulip sundae glasses, upside down
            gx = 295 + k * 6
            c.rect(gx + 1, 32, gx + 2, 33, rgb('#cfe6f0'))
            c.rect(gx, 26, gx + 3, 31, rgb('#dff2f8')); c.px(gx, 26, rgb('#ffffff')); c.rect(gx + 3, 27, gx + 3, 31, rgb('#8ab0c0'))
            c.rect(gx + 1, 25, gx + 2, 25, rgb('#cfe6f0'))
        for k in range(5):                                                    # banana-split boats and shake glasses
            gx = 295 + k * 7
            if k % 2:
                c.rect(gx, 43, gx + 2, 49, rgb('#dff2f8')); c.rect(gx + 2, 44, gx + 2, 49, rgb('#8ab0c0')); c.px(gx, 43, rgb('#ffffff'))
            else:
                c.rect(gx, 47, gx + 4, 49, rgb('#dff2f8')); c.rect(gx, 46, gx + 4, 46, rgb('#ffffff')); c.rect(gx + 4, 47, gx + 4, 49, rgb('#8ab0c0'))
    put(shelves)

    # ── the windows: two big panes in chrome frames, the lot and the road outside by day (the page lays the night on) ──
    for (x0, y0, x1, y1) in WINDOWS:
        def win(c, x0=x0, y0=y0, x1=x1, y1=y1):
            c.part(mc.rows(x0 - 2, y0 - 2, x1 + 2, y1 + 3), m['chrome'], hi='tl', lo='rb')
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    c.px(x, y, day_view(mc, x, y, y0, y1))
            c.rect(x0, (y0 + y1) // 2 - 6, x1, (y0 + y1) // 2 - 6, m['chrome'].base)     # the transom bar
            c.rect(x0, (y0 + y1) // 2 - 5, x1, (y0 + y1) // 2 - 5, m['chrome'].lo)
            c.part(mc.rows(x0 - 3, y1 + 3, x1 + 3, y1 + 5), m['chrome'], hi='t', lo='b')     # the sill
        put(win)
    T['windows'] = [[x0, y0, x1 - x0 + 1, y1 - y0 + 1] for (x0, y0, x1, y1) in WINDOWS]
    # teal neon under the sills
    for x in range(338, 451):
        a[70, x, :3] = rgb('#5ae8d8'); a[71, x, :3] = rgb('#2aa898')
        for y in range(72, 77):
            a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), rgb('#5ae8d8'), 0.18 * (1 - (y - 72) / 5))
    EXTRA['night'] = night_layer(mc)

    # ── pendant lamps over the counter and the booths: milk-glass globes on long cords ──
    lamps = [(366, 44), (422, 44)]
    for (lx, ly) in lamps:
        def lamp(c, lx=lx, ly=ly):
            c.rect(lx, 4, lx, ly - 5, rgb('#2a2a30'))
            c.part([(ly - 4, lx - 1, lx + 1), (ly - 3, lx - 2, lx + 2)], m['chrome'], hi='t', lo='b')
            c.part(mc.ellipse(lx, ly + 1, 4.5, 3.6), Mat('#fff4d8', hi='#ffffff', lo='#e8c890'), hi='tl', lo='rb')
            c.px(lx - 2, ly - 1, rgb('#ffffff'))
        put(lamp)
        mc.light(lx, ly + 2, 26, 22, '#ffe0a0', 0.28)
    T['lamps'] = [[lx, ly + 1] for lx, ly in lamps]


def day_view(mc, x, y, y0, y1):
    """Through the windows by day: a pale sky, the tree line across the road, the road and its far kerb, the lot."""
    rgb, mix, shade, tint = mc.rgb, mc.mix, mc.shade, mc.tint
    h = y - y0
    hor = y0 + 26 + round(math.sin(x * 0.11) * 1.5 + math.sin(x * 0.037) * 3)
    if y < hor:
        col = mix(rgb('#a8d0ee'), rgb('#e0eef6'), h / 26)
        if mc.noise(x, y, 12, 81) > 0.45 and h < 18:
            col = tint(col, 0.35)                                                 # a cloud
    elif y < y0 + 34:
        g = mc.GREENS if hasattr(mc, 'GREENS') else None
        col = rgb('#4a7a4a') if (x + y) % 3 else rgb('#3a6a3e')
        if mc.noise(x, y, 5, 82) > 0.2:
            col = rgb('#5a8a52')
    elif y < y0 + 36:
        col = rgb('#9a968c')
    elif y < y0 + 44:
        col = rgb('#4a4a52') if (x + y) % 5 else rgb('#54545c')
        if y == y0 + 40 and x % 10 < 5:
            col = rgb('#e8e4d8')
    else:
        col = rgb('#5a5a62') if (x * 3 + y) % 7 else rgb('#64646c')
    # reflections on the glass: a pale streak across it
    if (x - y * 2) % 37 in (0, 1, 2):
        col = tint(col, 0.25)
    return col


def night_view(mc, x, y, y0, y1):
    """Through the windows at two in the morning: the night sky and a few stars, the dark tree line, a street lamp's pool
    on the far side of the road, the wet road catching the diner's own light."""
    rgb, mix, shade, tint = mc.rgb, mc.mix, mc.shade, mc.tint
    h = y - y0
    hor = y0 + 26 + round(math.sin(x * 0.11) * 1.5 + math.sin(x * 0.037) * 3)
    if y < hor:
        col = mix(rgb('#0a0c20'), rgb('#1e1c3a'), h / 26)
        if mc.hsh(x, y, 83) % 61 == 0:
            col = rgb('#e8ecff') if mc.hsh(x, y, 84) % 3 else rgb('#a8b0d8')
    elif y < y0 + 34:
        col = rgb('#0e1612') if (x + y) % 3 else rgb('#121c16')
    elif y < y0 + 36:
        col = rgb('#3a3830')
    elif y < y0 + 44:
        col = rgb('#16161c') if (x + y) % 5 else rgb('#1c1c24')
        if y == y0 + 40 and x % 10 < 5:
            col = rgb('#6a665e')
    else:
        col = rgb('#1a1a22')
        if (x * 3 + y) % 7 == 0:
            col = rgb('#2a2630')
    # the lamp across the road: a pole and a pool of sodium light
    lx = 418
    if abs(x - lx) <= 0 and y0 + 8 <= y < y0 + 36:
        col = rgb('#3a3a44')
    d = math.hypot((x - lx) / 22, (y - (y0 + 38)) / 8)
    if d < 1 and y >= y0 + 30:
        col = mix(col, rgb('#ffb050'), 0.45 * (1 - d))
    if abs(x - lx) <= 2 and y == y0 + 8:
        col = rgb('#ffe0a0')
    # the room's own light, reflected in the glass
    if (x - y * 2) % 37 in (0, 1):
        col = mix(col, rgb('#ffd8a0'), 0.12)
    return col


def night_layer(mc):
    """The night, for the page to lay over the picture after dark: the windows' panes at night, and the neon's colours
    and the diner's light caught on the wet pavement and the lot (drawn bright: the page lays it on with the night's
    strength)."""
    rgb, mix = mc.rgb, mc.mix
    W, H = mc.W, mc.H
    a = np.zeros((H, W, 4), np.uint8)
    for (x0, y0, x1, y1) in WINDOWS:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if y in ((y0 + y1) // 2 - 6, (y0 + y1) // 2 - 5):
                    continue
                a[y, x, :3] = night_view(mc, x, y, y0, y1)
                a[y, x, 3] = 255
    return a


# ══════════ the back counter: the grill, the toaster, the pie case, the coffee machine ══════════

def draw_back_counter(mc, L, ctx):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    put = ctx['put']
    T = L['things']
    m = art.mats()
    x0, x1, top, ftop, foot = BC
    gx0, gx1 = GRILL

    def counter(c):
        # its top: brushed steel, lit along the front edge; its front: steel doors and drawers with chrome pulls
        for y in range(top, ftop):
            for x in range(x0, x1 + 1):
                col = rgb('#b4bcc6') if (y + (x // 3) % 2) % 2 else rgb('#aab2bc')
                if y == top:
                    col = rgb('#7a828c')
                if y == ftop - 1:
                    col = rgb('#eef2f6')
                c.px(x, y, col)
        for y in range(ftop, foot + 1):
            for x in range(x0, x1 + 1):
                u = (x - x0) % 28
                col = rgb('#a0a8b2')
                if u == 0:
                    col = rgb('#5a626c')
                elif u == 1:
                    col = rgb('#d8dee6')
                elif (x - y) % 19 < 2:
                    col = rgb('#b8c0ca')
                if y == ftop:
                    col = rgb('#6a727c')
                if y >= foot - 2:
                    col = rgb('#3a3e46')                                             # its kick plate
                c.px(x, y, col)
        for x in range(x0 + 10, x1 - 6, 28):
            c.rect(x, ftop + 4, x + 8, ftop + 4, rgb('#eef2f6')); c.rect(x, ftop + 5, x + 8, ftop + 5, rgb('#5a626c'))
        # the flat-top: a black steel griddle set in, a splash guard behind, the grease trough in front, its knobs
        for y in range(top - 2, ftop):
            for x in range(gx0, gx1 + 1):
                col = rgb('#2a2a30') if (x + y * 3) % 7 else rgb('#323238')
                if y < top:
                    col = rgb('#8a929c') if y == top - 2 else rgb('#5a626c')            # the splash guard's lip
                elif y >= ftop - 2:
                    col = rgb('#5a5650') if y == ftop - 2 else rgb('#3a3632')            # the grease trough
                elif mc.noise(x, y, 6, 85) > 0.35:
                    col = rgb('#3a3634')                                             # seasoned patches
                if top <= y < ftop - 2 and (x - y * 3) % 23 in (0, 1):
                    col = mix(col, rgb('#8a8a94'), 0.35)                             # the sheen on the steel
                if y == top:
                    col = mix(col, rgb('#ff7a2a'), 0.35)                             # the burners' glow at its back
                c.px(x, y, col)
        for x in (gx0, gx1):
            c.rect(x, top - 2, x, ftop - 1, rgb('#8a929c'))
        for k, kx in enumerate(range(gx0 + 10, gx1 - 4, 18)):
            c.part(mc.ellipse(kx, ftop + 7, 2.2, 2.2), m['black'], hi='tl', lo='rb')
            c.px(kx, ftop + 6, rgb('#c8262e'))
        c.rect(gx0 + 2, ftop + 12, gx1 - 2, ftop + 12, rgb('#5a626c'))
        # the grill's board, let into the counter's front beside it: a black LED panel in a chrome frame (the page lights
        # the cook's time and points on it for everybody, and the best shift when nobody is cooking)
        c.part(mc.rows(LED[0] - 2, LED[1] - 2, LED[0] + LED[2] + 1, LED[1] + LED[3] + 1), m['chrome'], hi='tl', lo='rb')
        for y in range(LED[1], LED[1] + LED[3]):
            for x in range(LED[0], LED[0] + LED[2]):
                c.px(x, y, rgb('#0c0a0e') if (x + y) % 2 else rgb('#141016'))
        art.tiny(c, LED[0] - 1, LED[1] - 8, 'THE GRILL', '#3a3e46') if False else None
        art.tiny(c, gx1 - 26, ftop + 13, 'GRILL', '#2a2e36') if False else None
        # the toaster
        c.part(mc.rows(50, 52, 66, top + 6), Mat('#d8dce2', hi='#ffffff', lo='#8a909a'), hi='tl', lo='rb')
        c.rect(53, 52, 56, 53, rgb('#2a2a30')); c.rect(59, 52, 62, 53, rgb('#2a2a30'))
        c.rect(54, 51, 55, 51, rgb('#d8a050')); c.rect(60, 51, 61, 51, rgb('#c89040'))     # toast in it
        c.rect(65, 58, 66, 59, rgb('#2a2a30'))
        # a stack of plates and a tray of cups
        for k in range(5):
            c.part(mc.ellipse(76, top + 4 - k * 2, 6, 1.6), Mat('#f4f2ec', hi='#ffffff', lo='#bcb8ae'), hi='t', lo='b')
        for k in range(3):
            c.part(mc.rows(84 + k * 5, top + 1, 87 + k * 5, top + 6), Mat('#f2f0ea', hi='#ffffff', lo='#b4b0a6'), hi='l', lo='r')
            c.rect(84 + k * 5, top + 3, 87 + k * 5, top + 3, rgb('#c8262e'))
        # the pie case: a glass case on a chrome base, three tiers of pies and a cake
        c.part(mc.rows(100, 49, 138, top + 7), m['chrome'], hi='tl', lo='rb')
        for y in range(51, top + 5):
            for x in range(102, 137):
                col = rgb('#dff0f4') if (x - y) % 13 > 1 else rgb('#ffffff')
                c.px(x, y, mix(col, rgb('#c8dce4'), 0.4))
        for sy in (59, 68):
            c.rect(102, sy, 136, sy, rgb('#b8c0ca'))
        pies = [('#e0a050', '#b81a30'), ('#e0a050', '#f0d040'), ('#f2ead2', '#4a2a14'), ('#e0a050', '#6a3a8a')]
        for k, (crust, fill) in enumerate(pies * 2):
            if k > 5:
                break
            row, col = k // 3, k % 3
            px_, py_ = 108 + col * 11, 58 + row * 9
            c.part(mc.ellipse(px_, py_, 4.5, 1.8), Mat(crust, hi=tint(rgb(crust), 0.25), lo=shade(rgb(crust), 0.25)), hi='t', lo='b')
            c.rect(px_ - 3, py_ - 1, px_ - 1, py_ - 1, rgb(fill))                                 # a slice out, the filling showing
            c.px(px_ - 2, py_, rgb(fill))
        # the coffee machine: a tall chrome urn and a two-pot brewer, its warmers lit
        c.part(mc.rows(254, 30, 286, top + 6), m['chrome'], hi='tl', lo='rb')
        c.rect(256, 32, 284, 40, rgb('#2a2a30'))
        art.tiny(c, 258, 34, 'COFFEE', '#ffd23a')
        c.rect(256, 42, 284, 43, rgb('#8a929c'))
        for k, cx in enumerate((262, 278)):
            c.part(mc.rows(cx - 5, 46, cx + 5, 50), Mat('#2a2a30', hi='#4a4a54', lo='#121216'), hi='t', lo='b')      # the brew head
            pot = Mat('#e8f0f4', hi='#ffffff', lo='#8aa0ac')
            c.part(mc.rows(cx - 5, 52, cx + 4, 62), pot, hi='l', lo='r')                                 # the pot
            c.rect(cx - 4, 56 if k == 0 else 58, cx + 3, 62, rgb('#3a1a0a'))                             # coffee in it
            c.rect(cx - 5, 52, cx + 4, 52, rgb('#f2a020') if k == 1 else rgb('#2a2a30'))                 # (orange: decaf)
            c.rect(cx + 5, 54, cx + 6, 54, rgb('#2a2a30')); c.rect(cx + 6, 55, cx + 6, 59, rgb('#2a2a30'))
            c.rect(cx - 6, 63, cx + 5, 64, rgb('#c8262e'))                                                # the warmer, lit
        c.part(mc.rows(288, 40, 300, top + 6), m['chrome'], hi='tl', lo='rb')                         # the hot water urn
        c.part(mc.ellipse(294, 40, 6, 2), m['chrome'], hi='t', lo='b')
        c.rect(292, top + 2, 295, top + 2, rgb('#2a2a30'))
        # the milkshake mixer: green enamel, a steel can hung on its spindle
        c.part(mc.rows(306, 44, 316, 50), Mat('#5ac890', hi='#9af0c0', lo='#2a7a50'), hi='tl', lo='rb')
        c.part(mc.rows(309, 51, 313, top + 4), Mat('#5ac890', hi='#9af0c0', lo='#2a7a50'), hi='l', lo='r')
        c.part(mc.rows(316, 52, 321, 62), m['chrome'], hi='l', lo='r')
        c.part(mc.rows(305, top + 5, 318, top + 7), Mat('#5ac890', hi='#9af0c0', lo='#2a7a50'), hi='t', lo='b')
        # syrup bottles, a jar of cherries, a tub of sprinkles at the end
        for k, colr in enumerate(('#6a2a14', '#c8262e', '#f0d040')):
            bx = 322 + k * 3
            c.rect(bx, 56, bx + 1, 63, rgb(colr)); c.px(bx, 55, rgb('#f2f0ea'))
    put(counter)
    mc.drop(x0, x1, foot + 1, 0.35, 2)
    mc.block(x0, top, x1, foot)
    T['grill'] = [gx0, top, gx1 - gx0 + 1, ftop - top]
    T['led'] = list(LED)
    T['coffee'] = [[262, 50], [278, 50], [294, 38]]
    T['backCounter'] = [x0, top, x1 - x0 + 1, foot - top + 1]
    mc.light(270, 60, 30, 14, '#ff8a50', 0.18)


# ══════════ the front counter and its stools ══════════

def draw_front_counter(mc, L, ctx):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    put = ctx['put']
    T = L['things']
    m = art.mats()
    x0, x1, top, ftop, foot = FC

    def counter(c):
        # its top: pale aqua formica with the boomerangs on it, a chrome edge; its front: red vinyl tucked and rolled
        # in a chrome frame, a chrome foot rail on brackets, a kick plate
        for y in range(top, ftop):
            for x in range(x0, x1 + 1):
                col = rgb('#cfeae2')
                u, v = (x * 2 + y * 3) % 23, (x - y * 2) % 29
                if u == 0 and v < 6:
                    col = rgb('#e85a6a') if (x // 23) % 2 else rgb('#3a8aa8')         # boomerangs
                elif v == 0 and u < 4:
                    col = rgb('#f2b03a')
                elif mc.hsh(x, y, 86) % 13 == 0:
                    col = rgb('#b8d8ce')
                if y == top:
                    col = rgb('#8ab0a6')
                c.px(x, y, col)
        c.rect(x0, ftop - 2, x1, ftop - 2, rgb('#f2f6fa'))
        c.rect(x0, ftop - 1, x1, ftop - 1, rgb('#b8c0cc'))
        for y in range(ftop, foot + 1):
            for x in range(x0, x1 + 1):
                u = (x - x0) % 10
                col = rgb('#c8262e')
                if u == 0:
                    col = rgb('#7a1018')
                elif u == 1:
                    col = rgb('#e0444c')
                elif u in (2, 3):
                    col = rgb('#d8343c')
                elif u >= 8:
                    col = rgb('#a81a22')
                if y == ftop or y == ftop + 1:
                    col = rgb('#eef2f6') if y == ftop else rgb('#8a929c')
                if y >= foot - 4:
                    col = rgb('#c8cfd8') if y == foot - 4 else rgb('#8a929c') if y < foot - 1 else rgb('#3a3e46')
                if y == ftop + 2:
                    col = shade(col, 0.25)
                c.px(x, y, col)
        for x in range(x0 + 1, x1):                                              # the foot rail
            c.px(x, foot - 7, rgb('#f2f6fa')); c.px(x, foot - 6, rgb('#8a929c'))
        for x in range(x0 + 14, x1, 60):
            c.rect(x, foot - 5, x + 1, foot - 5, rgb('#5a626c'))
        # on it: napkin holders, salt and pepper, ketchup and mustard, sugar pourers, the register at the end
        for k, sx in enumerate(STOOLS):
            if k % 2:
                continue
            cx = sx + 15
            if cx > x1 - 30:
                continue
            c.part(mc.rows(cx - 3, top - 3, cx + 2, top + 3), m['chrome'], hi='tl', lo='rb')   # a napkin holder
            c.rect(cx - 2, top - 4, cx + 1, top - 4, rgb('#ffffff'))
            c.rect(cx + 4, top - 1, cx + 5, top + 3, rgb('#c8262e')); c.px(cx + 4, top - 2, rgb('#c8262e'))   # ketchup
            c.rect(cx + 7, top, cx + 8, top + 3, rgb('#f0c020')); c.px(cx + 7, top - 1, rgb('#f0c020'))       # mustard
            c.rect(cx - 7, top + 1, cx - 6, top + 3, rgb('#f2f0ea')); c.px(cx - 7, top, rgb('#8a929c'))        # salt
            c.rect(cx - 10, top + 1, cx - 9, top + 3, rgb('#3a3a42')); c.px(cx - 10, top, rgb('#8a929c'))      # pepper
        # the register
        c.part(mc.rows(276, top - 8, 296, top + 4), Mat('#c8cfd8', hi='#f2f6fa', lo='#6a727c'), hi='tl', lo='rb')
        c.rect(278, top - 6, 294, top - 3, rgb('#1a2a1a'))
        for x in range(280, 293, 3):
            c.rect(x, top - 5, x + 1, top - 4, rgb('#7aff8a'))
        for k in range(4):
            for j in range(2):
                c.px(279 + k * 4, top + j * 2, rgb('#2a2a30')); c.px(280 + k * 4, top + j * 2, rgb('#2a2a30'))
        # a flap at the counter's end: the hinge line
        c.rect(x1 - 1, top, x1 - 1, foot - 4, rgb('#5a626c'))
    put(counter, over=foot + 2)
    mc.drop(x0, x1, foot + 1, 0.4, 3)
    mc.block(x0, top, x1, foot)

    # the stools, and who sits on them
    T['stools'] = []
    T['plateAt'] = {}
    for k, x in enumerate(STOOLS):
        mc.drop(x - 4, x + 3, SY + 13, 0.3, 2)
        put(lambda c, x=x: art.stool(c, x, SY), over=SY + 12)
        mc.block(x - 5, SY - 6, x + 4, SY + 9)
        n = len(L['seats'])
        T['stools'].append(n)
        L['seats'].append(dict(x=x, y=SY, ax=x, ay=SY + 20, pose='back', flip=False, hit=[x - 12, top - 4, 24, SY + 14 - top + 4]))
        T['plateAt'][str(n)] = [x + 14, top + 8]                    # (on the counter just past their shoulder, where it shows)
    # the cook's place at the grill: behind the counter, facing it (only for whoever works it)
    T['cook'] = len(L['seats'])
    # (the aisle behind the counter is closed to everybody else: the cook comes in round the flap at its end, ax/ay)
    L['seats'].append(dict(x=COOK[0], y=COOK[1], ax=318, ay=102, pose='stand', flip=False, face='up', only=True, hit=[0, 0, 0, 0]))
    T['cookAt'] = list(COOK)
    T['flap'] = [x1 - 4, top - 2, 34, foot - top + 4]


# ══════════ the booths ══════════

def draw_booths(mc, L, ctx):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    put = ctx['put']
    T = L['things']
    m = art.mats()
    T['booths'] = []
    for row, (booths, far) in enumerate(((TOP_BOOTHS, WF), (LOW_BOOTHS, LOW_BOOTHS[0][1] - 26))):
        for (xc, y) in booths:
            booth(mc, L, put, xc, y, far, row == 0)


def booth(mc, L, put, xc, y, far, against_wall):
    """A two-seat booth seen from above and in front: two benches facing each other across a table, side on. Each bench
    is red vinyl, tucked and rolled, with a tall back on the outside (its top a chrome-capped edge running back from us,
    its near end a panel facing us), the seat cushion inside it; the table between, aqua formica with a chrome band, on
    a chrome pedestal, the napkins, the sugar and the ketchup at its far end with the little jukebox selector. Whoever
    sits is near the booth's open end, facing the other across the table (side on), their back to the bench's back:
    the table and the backs are behind them, the benches' near ends in front (they hide their legs)."""
    rgb, mix, shade, tint, Mat = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat
    m = art.mats()
    T = L['things']
    red = m['red']
    ch = m['chrome']
    HB, HS, HT = 28, 12, 20                     # the heights of the back, the seat, the table
    near = y + 4                                 # where the booth's near end stands
    lx, rx = xc - 18, xc + 18                    # the sitters
    left_back = (xc - 28, xc - 23)               # each bench's back, its x span
    right_back = (xc + 22, xc + 27)
    tx0, tx1 = xc - 11, xc + 11
    ty0, ty1 = far - HT + (0 if against_wall else 1), near - 6 - HT

    def behind(c):
        # the backs: chrome caps running from the far end toward us, the rolls of the inner face under them
        for (bx0, bx1), inner_right in ((left_back, True), (right_back, False)):
            for yy in range(far - HB, near - HB + 1):
                for x in range(bx0, bx1 + 1):
                    c.px(x, yy, ch.hi if x == bx0 else ch.lo if x == bx1 else ch.base if (x + yy) % 9 else tint(ch.base, 0.2))
            ix0, ix1 = (bx1 + 1, bx1 + 3) if inner_right else (bx0 - 3, bx0 - 1)
            for yy in range(far - HB + 1, near - HB + 8):
                for x in range(ix0, ix1 + 1):
                    k = (yy - far) % 5
                    col = red.lo if k == 0 else red.base if k > 2 else red.hi
                    if x == (ix1 if inner_right else ix0):
                        col = shade(col, 0.2)
                    c.px(x, yy, shade(col, 0.18 * (near - yy) / max(1, near - far)))
        # the seat cushions: their tops running back, lit at the front edge, a seam every so often
        for (sx0, sx1) in ((left_back[1] + 4, xc - 11), (xc + 11, right_back[0] - 4)):
            for yy in range(far - HS, near - HS):
                for x in range(sx0, sx1 + 1):
                    u = (x - sx0) % 4
                    col = red.hi if yy == near - HS - 1 else red.base if u else red.lo
                    if (yy - far) % 9 == 0:
                        col = shade(col, 0.12)
                    c.px(x, yy, shade(col, 0.12 * (near - yy) / max(1, near - far)))
        # the table: aqua formica with boomerangs, a chrome band round it, its near edge lit
        for yy in range(ty0, ty1 + 1):
            for x in range(tx0, tx1 + 1):
                col = rgb('#9ad8cc')
                u, v = (x * 2 + yy * 3) % 19, (x - yy * 2) % 23
                if u == 0 and v < 5:
                    col = rgb('#e85a6a') if (x // 19) % 2 else rgb('#3a8aa8')
                elif v == 0 and u < 3:
                    col = rgb('#f2b03a')
                elif mc.hsh(x, yy, 87) % 11 == 0:
                    col = rgb('#b4e4da')
                if x == tx0 or yy == ty0:
                    col = ch.hi
                elif x == tx1:
                    col = ch.lo
                c.px(x, yy, col)
        for x in range(tx0, tx1 + 1):
            c.px(x, ty1 + 1, rgb('#f2f6fa')); c.px(x, ty1 + 2, rgb('#8a929c')); c.px(x, ty1 + 3, rgb('#3a3e46'))
        # at its far end: the jukebox selector (chrome, its title cards lit), napkins, sugar, ketchup
        c.part(mc.rows(xc - 6, ty0 + 1, xc + 5, ty0 + 5), ch, hi='tl', lo='rb')
        c.rect(xc - 5, ty0 + 2, xc + 4, ty0 + 3, rgb('#f6ecc8'))
        c.px(xc - 4, ty0 + 2, rgb('#c23b3b')); c.px(xc + 2, ty0 + 3, rgb('#3a5aa0'))
        c.rect(xc - 5, ty0 + 5, xc + 4, ty0 + 5, rgb('#ff9a3a'))
        c.rect(xc - 10, ty0 + 2, xc - 8, ty0 + 5, rgb('#f2f0ea')); c.px(xc - 9, ty0 + 1, rgb('#8a929c'))      # sugar
        c.rect(xc + 7, ty0 + 2, xc + 8, ty0 + 5, rgb('#c8262e')); c.px(xc + 7, ty0 + 1, rgb('#c8262e'))       # ketchup
        c.rect(xc + 9, ty0 + 3, xc + 10, ty0 + 5, rgb('#f0c020'))
        # the pedestal and its foot
        c.rect(xc - 1, ty1 + 4, xc - 1, near - 7, ch.hi); c.rect(xc, ty1 + 4, xc, near - 7, ch.lo)
        c.rect(xc - 5, near - 7, xc + 4, near - 7, ch.base); c.rect(xc - 4, near - 6, xc + 3, near - 6, rgb('#3a3e46'))
    put(behind, over=far + 1)

    def front(c):
        # the benches' near ends: red panels in a chrome frame facing us, from the seat's front edge down to the floor,
        # and the backs' near ends, tall, up to their caps
        for (bx0, bx1) in ((left_back[0], xc - 11), (xc + 11, right_back[1])):
            for yy in range(near - HS, near + 1):
                for x in range(bx0, bx1 + 1):
                    col = red.base
                    if (x - bx0) % 4 == 0:
                        col = red.lo
                    elif (x - bx0) % 4 == 1:
                        col = red.hi
                    if yy == near - HS:
                        col = rgb('#f2f6fa')
                    elif yy == near - HS + 1:
                        col = rgb('#8a929c')
                    if yy >= near - 1:
                        col = rgb('#3a3e46') if yy == near else ch.lo
                    if x in (bx0, bx1):
                        col = ch.base if x == bx0 else ch.lo
                    c.px(x, yy, col)
        for (bx0, bx1) in (left_back, right_back):
            for yy in range(near - HB, near + 1):
                for x in range(bx0, bx1 + 1):
                    col = (red.hi if x == bx0 + 1 else red.base) if bx0 < x < bx1 else ch.base if x == bx0 else ch.lo
                    if (yy - near) % 6 == 0 and bx0 < x < bx1:
                        col = red.lo
                    if yy == near - HB:
                        col = ch.hi
                    if yy >= near - 1:
                        col = rgb('#3a3e46') if yy == near else ch.lo
                    c.px(x, yy, col)
    put(front, over=y + 6)
    mc.drop(left_back[0], right_back[1], near + 1, 0.4, 2)
    mc.block(left_back[0], far, right_back[1], near)
    seats = []
    for sx, flip in ((lx, True), (rx, False)):
        n = len(L['seats'])
        seats.append(n)
        L['seats'].append(dict(x=sx, y=y, ax=sx, ay=near + 9, pose='side', flip=flip, hit=[sx - 11, near - 42, 22, 44]))
        T['plateAt'][str(n)] = [xc - 3, ty1 - 4] if flip else [xc + 3, ty1 + 1]     # (drawn over the sitters: staggered, so both show)
    T['booths'].append(dict(seats=seats, table=[tx0, ty0, tx1 - tx0 + 1, ty1 - ty0 + 4], z=y + 1))


# ══════════ the floor's things: the jukebox, the coat stand, the gumball machine ══════════

def draw_floor_things(mc, L, ctx):
    rgb, mix, shade, Mat, base = mc.rgb, mc.mix, mc.shade, mc.Mat, mc.base
    put, at, shadow = ctx['put'], ctx['at'], ctx['shadow']
    T = L['things']
    # the jukebox, in the corner by the door, glowing on the floor round it
    jb = art.jukebox()
    jx, jf = 22, 236
    mc.pool(jx, jf + 2, 30, 10, '#ffa040', 0.35)
    shadow(jx + 2, jf + 1, 14, 2.4, 0.35, seed=90)
    put(at(jb, jx, jf), over=jf)
    mc.block(jx - 14, jf - 10, jx + 13, jf)
    T['jukebox'] = [jx - 14, jf - jb.h + 1, jb.w, jb.h]
    mc.light(jx, jf - 30, 30, 26, '#ff9a40', 0.35)
    # the coat stand by the door
    cs = art.coat_stand()
    cx, cf = 55, 254
    shadow(cx + 2, cf + 1, 8, 1.8, 0.3, seed=91)
    put(at(cs, cx, cf), over=cf)
    mc.block(cx - 4, cf - 3, cx + 4, cf)
    T['coats'] = [cx - cs.w // 2, cf - cs.h + 1, cs.w, cs.h]
    # the gumball machine the other side of the door
    gb, mouth = art.gumball()
    gx, gf = 112, 252
    shadow(gx + 2, gf + 1, 7, 1.8, 0.3, seed=92)
    put(at(gb, gx, gf), over=gf)
    mc.block(gx - 4, gf - 3, gx + 4, gf)
    T['gumball'] = dict(box=[gx - gb.w // 2, gf - gb.h + 1, gb.w, gb.h], mouth=[gx - gb.w // 2 + mouth[0], gf - gb.h + 1 + mouth[1]], foot=[gx + 17, gf + 3])          # (open floor beside it, clear of the front wall)
    # the soda cooler against the right wall (the drinks: a ['fridge'] spot, reached from the floor in front of it)
    co = art.soda_cooler()
    cx_, cf_ = 438, 196
    shadow(cx_ + 2, cf_ + 1, 12, 2, 0.35, seed=102)
    put(at(co, cx_, cf_), over=cf_)
    mc.block(cx_ - 11, cf_ - 6, cx_ + 11, cf_)
    L['spots'] = [['fridge', cx_ - co.w // 2, cf_ - co.h + 1, co.w, co.h]]
    mc.pool(cx_, cf_ + 4, 22, 6, '#d8f0ff', 0.25)
    mc.light(cx_, cf_ - 26, 18, 22, '#d8f0ff', 0.25)
    # a potted palm in the corner past the booths, and the sign by the door
    pl = yard.potted_plant(3, 'palm')
    shadow(440, 259, 9, 2, 0.3, seed=97)
    put(at(pl, 438, 258), over=258)
    mc.block(432, 252, 444, 258)
    ss = art.seat_sign()
    shadow(152, 251, 9, 1.6, 0.3, seed=98)
    put(at(ss, 150, 250), over=250)
    mc.block(144, 247, 156, 250)
    # the light on the floor: the counter's glow along its front, the booths' lamps, the windows' daylight
    mc.pool(150, 150, 150, 14, '#ffd8a0', 0.16)
    for (xc, y) in TOP_BOOTHS:
        mc.pool(xc, y + 12, 34, 9, '#ffe0a0', 0.18)
    for (xc, y) in LOW_BOOTHS:
        mc.pool(xc, y + 12, 30, 8, '#ffe0a0', 0.14)
    mc.pool(394, 130, 70, 16, '#e8f4ff', 0.12)
    # where people stand about
    L['stands'] += [dict(x=80, y=180, face='down'), dict(x=120, y=200, face='left'), dict(x=150, y=176, face='down'),
                    dict(x=88, y=214, face='right'), dict(x=180, y=184, face='down'), dict(x=316, y=178, face='down'),
                    dict(x=408, y=150, face='left'), dict(x=410, y=196, face='right'), dict(x=176, y=244, face='up'),
                    dict(x=480, y=270, face='left'), dict(x=200, y=292, face='up'), dict(x=320, y=290, face='up')]


# ══════════ the front wall's stub, the door ══════════

def draw_front(mc, L, ctx):
    rgb, mix, shade, tint, Mat, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.base
    put = ctx['put']
    T = L['things']
    m = art.mats()
    f0, f1 = FRONT
    d0, d1 = DOOR

    def wall(c):
        for x in range(0, RWALL[1] + 1):
            if d0 <= x <= d1:
                continue
            for y in range(f0, f1 + 1):
                if y <= f0 + 1:
                    col = rgb('#3a3640') if y == f0 else rgb('#5a5662')                # the wall's cut top
                elif y <= f0 + 3:
                    col = rgb('#eef2f6') if y == f0 + 2 else rgb('#b8c0cc')           # a chrome cap
                elif y <= f1 - 3:
                    u = x % 4
                    col = rgb('#c8262e') if y in (f0 + 5, f0 + 6) else (rgb('#d8dee6') if u == 0 else rgb('#a8b0ba') if u in (1, 2) else rgb('#7a828c'))   # fluted steel, a red band
                    if y == f0 + 4:
                        col = rgb('#8a929c')
                else:
                    col = rgb('#3a3e46') if y == f1 else rgb('#5a626c')
                c.px(x, y, col)
        # the door's frame stubs, chrome, and its threshold
        for x in (d0 - 2, d0 - 1, d1 + 1, d1 + 2):
            for y in range(f0 - 4, f1 + 1):
                c.px(x, y, m['chrome'].hi if x in (d0 - 2, d1 + 1) else m['chrome'].lo)
    put(wall, over=f1 + 1)
    for x in range(d0, d1 + 1):
        for y in range(f0 + 2, f1 + 1):
            base.px(x, y, rgb('#c8cfd8') if y == f0 + 2 else rgb('#8a929c') if y < f1 - 1 else rgb('#5a626c'))    # the threshold
    # the welcome mat outside, a rubber one, ribbed
    for y in range(f1 + 2, f1 + 13):
        for x in range(d0 + 1, d1):
            col = rgb('#2a2a30') if (y % 2) else rgb('#36363e')
            if y in (f1 + 2, f1 + 12) or x in (d0 + 1, d1 - 1):
                col = rgb('#1a1a20')
            base.px(x, y, col)
    art.tiny(base, d0 + 4, f1 + 5, 'DINER', '#c8262e')
    mc.block(0, f0, d0 - 3, f1)
    mc.block(d1 + 3, f0, RWALL[1], f1)
    T['door'] = [d0, f0, d1 - d0 + 1, f1 - f0 + 1]
    mc.light((d0 + d1) // 2, f1 + 10, 36, 14, '#ffd890', 0.3)
    # the building's right wall, cut: its top seen as a dark band with a chrome edge, down to the front
    for y in range(0, f1 + 1):
        for x in range(RWALL[0], RWALL[1] + 1):
            u = x - RWALL[0]
            col = rgb('#2e2a34') if 1 < u < 6 else rgb('#5a5662') if u == 1 else rgb('#16141a')
            if u == 0:
                col = rgb('#8a929c')
            base.px(x, y, col)
    mc.block(RWALL[0] - 1, 0, RWALL[1] + 1, f1)
    # the left wall's cut edge
    for y in range(0, f1 + 1):
        for x in range(0, 4):
            base.px(x, y, (rgb('#16141a'), rgb('#2e2a34'), rgb('#5a5662'), rgb('#8a929c'))[x])


# ══════════ outside: the pavement, the kerb, the road; the lot on the right ══════════

def draw_outside(mc, L, ctx):
    rgb, mix, shade, tint, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Cv, mc.base
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = base.a
    pave = [rgb(c) for c in ('#8a8880', '#94928a', '#9e9c94', '#828078')]
    tar = [rgb(c) for c in ('#26272c', '#2c2d33', '#33343a', '#3a3b42', '#43444b')]
    # the lot on the right, wet asphalt, from the top down to the pavement
    for y in range(0, WALK[0]):
        for x in range(LOT, W):
            h = hsh(x, y, 87) % 100
            kk = 2 if h < 60 else 1 if h < 78 else 3 if h < 92 else 0 if h < 97 else 4
            col = tar[kk]
            if noise(x, y, 16, 88) > 0.3:
                col = shade(col, 0.12)                                        # wet patches
            a[y, x, :3] = col
    for y in range(0, 22):                                                    # a hedge across the back of the lot
        for x in range(LOT, W):
            g = mc.noise(x, y, 4, 89)
            col = rgb('#2a4a2e') if g > 0.1 else rgb('#1e3a24') if g > -0.4 else rgb('#36583a')
            if y > 18:
                col = shade(col, 0.3)
            a[y, x, :3] = col
    for y in range(22, 25):
        for x in range(LOT, W):
            a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.3 - 0.1 * (y - 22))
    for py in (110, 180):                                                     # parking lines
        for x in range(LOT + 8, W):
            if hsh(x, py, 90) % 6:
                a[py, x, :3] = rgb('#c8c4b4'); a[py + 1, x, :3] = rgb('#9a968a')
    # puddles in the lot, the sky and the sign caught in them
    for kk, (ox, oy, rx, ry) in enumerate(((488, 150, 14, 4), (510, 236, 10, 3), (474, 60, 9, 3))):
        for y in range(int(oy - ry) - 1, int(oy + ry) + 2):
            for x in range(int(ox - rx) - 1, int(ox + rx) + 2):
                dd = ((x - ox) / rx) ** 2 + ((y - oy) / ry) ** 2 + noise(x, y, 3, 95 + kk) * 0.3
                if dd < 1 and 0 <= x < W:
                    cur = tuple(int(v) for v in a[y, x, :3])
                    col = mix(cur, rgb('#4a5468'), 0.6)
                    if (x - y) % 7 == 0:
                        col = mix(col, rgb('#c84a6a'), 0.4)
                    a[y, x, :3] = col
    # the pavement, the kerb, the road
    for y in range(WALK[0], H):
        for x in range(W):
            if y <= WALK[1]:
                sx = (x + (11 if (y - WALK[0]) // 15 else 0)) // 22
                col = pave[hsh(sx, (y - WALK[0]) // 15, 80) % 3]
                if (x + (11 if (y - WALK[0]) // 15 else 0)) % 22 == 0 or (y - WALK[0]) % 15 == 0:
                    col = rgb('#6e6c66')
                elif hsh(x, y, 81) % 11 == 0:
                    col = shade(col, 0.06)
                # wet: darker in its low patches, a sheen
                wet = noise(x, y, 11, 91)
                if wet > 0.2:
                    col = shade(col, 0.06 + 0.06 * min(1, (wet - 0.2) * 3))
                    if (x + y * 3) % 17 == 0:
                        col = tint(col, 0.12)                                  # a glint in the wet
                if y == WALK[0]:
                    col = shade(col, 0.35)
                elif y == WALK[1]:
                    col = shade(col, 0.1)
            elif y <= KERB[1]:
                kk = y - KERB[0]
                col = rgb(('#d6d3ca', '#bebab0', '#8e8a82', '#6e6a62')[kk])
                if x % 48 == 0 and kk > 0:
                    col = shade(col, 0.2)
                elif hsh(x, y, 83) % 13 == 0:
                    col = shade(col, 0.06)
            elif y <= ROAD[0] + 2:
                col = rgb('#2a2926') if y == ROAD[0] else rgb('#6a6860') if y == ROAD[0] + 1 else rgb('#545250')
                if x % 30 == 0:
                    col = shade(col, 0.15)
            else:
                h = hsh(x, y, 84) % 100
                kk = 2 if h < 64 else 1 if h < 80 else 3 if h < 92 else 0 if h < 97 else 4
                lump = noise(x, y, 22, 85)
                if lump > 0.35 and kk > 0:
                    kk -= 1
                elif lump < -0.4 and kk < 4:
                    kk += 1
                col = tar[kk]
                for wy in (BUS_LANE - 9, BUS_LANE - 3):
                    if abs(y - wy) <= 1 and hsh(x // 2, y, 86) % 3:
                        col = shade(col, 0.1)
            a[y, x, :3] = col
    # puddles on the pavement and in the gutter, catching the diner's warm light and the sign's red
    for kk, (ox, oy, rx, ry) in enumerate(((168, 290, 12, 3), (300, 294, 16, 3), (420, 288, 10, 2.5), (250, 303, 20, 1.5), (470, 303, 26, 1.5))):
        for y in range(int(oy - ry) - 1, int(oy + ry) + 2):
            for x in range(int(ox - rx) - 1, int(ox + rx) + 2):
                dd = ((x - ox) / rx) ** 2 + ((y - oy) / ry) ** 2 + noise(x, y, 3, 100 + kk) * 0.3
                if dd < 1 and 0 <= x < W and 0 <= y < H:
                    cur = tuple(int(v) for v in a[y, x, :3])
                    col = mix(cur, rgb('#3a3e4a'), 0.55)
                    if (x + y * 2) % 9 == 0:
                        col = mix(col, rgb('#ffd890'), 0.35)
                    a[y, x, :3] = col
    # the bus stop's box on the road, BUS STOP in it
    yel = rgb('#e8c43a')
    fx = EXIT['foot']['x']
    sx0, sx1 = max(1, fx - 38), fx + 132
    for x in range(sx0, sx1 + 1):
        for y in (ROAD[0] + 3, ROAD[0] + 4):
            if hsh(x, y, 87) % 6:
                a[y, x, :3] = yel if y == ROAD[0] + 3 else shade(yel, 0.2)
    for x in (sx0, sx1):
        for y in range(ROAD[0] + 3, ROAD[0] + 14):
            if hsh(x, y, 88) % 5:
                a[y, x, :3] = yel
    t = Cv(W, H)
    mc.sign(t, (sx0 + sx1) // 2 - 16, ROAD[0] + 8, 'BUS STOP', 1, yel)
    for y, x in zip(*np.nonzero(t.a[..., 3] > 0)):
        if hsh(x, y, 89) % 7:
            a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), yel, 0.85)
    for x in range(W):                                                         # the centre line
        if x % 26 < 14:
            for y in (ROAD[0] + 22, ROAD[0] + 23):
                if hsh(x, y, 96) % 5:
                    a[y, x, :3] = mix(tuple(int(v) for v in a[y, x, :3]), rgb('#e8e4d8'), 0.55)
    for gx_ in (236, 430):                                                     # drains in the gutter
        for y in range(ROAD[0], ROAD[0] + 5):
            for x in range(gx_, gx_ + 14):
                edge = x in (gx_, gx_ + 13) or y in (ROAD[0], ROAD[0] + 4)
                a[y, x, :3] = rgb('#1a1b20') if edge else rgb('#46484e') if (x - gx_) % 2 else rgb('#0e0f12')
    for y in range(WALK[1] - 4, WALK[1] + 1):                                  # tactile paving where riders wait
        for x in range(fx - 12, fx + 13):
            a[y, x, :3] = rgb('#b09060') if (x + y) % 2 else rgb('#987a4c')
            if x in (fx - 12, fx + 12):
                a[y, x, :3] = rgb('#6e6c66')


def draw_lot(mc, L, ctx):
    rgb, mix, shade, Mat, base = mc.rgb, mc.mix, mc.shade, mc.Mat, mc.base
    put, at, at_tl, shadow = ctx['put'], ctx['at'], ctx['at_tl'], ctx['shadow']
    T = L['things']
    # the tall sign on its pole
    sg, lit, bulbs, foot = art.pole_sign()
    x0, y0 = SIGN_FOOT[0] - foot[0], SIGN_FOOT[1] - foot[1]
    shadow(SIGN_FOOT[0] + 2, SIGN_FOOT[1] + 1, 7, 1.8, 0.35, seed=93)
    put(at_tl(sg, x0, y0), over=SIGN_FOOT[1])
    mc.block(SIGN_FOOT[0] - 5, SIGN_FOOT[1] - 3, SIGN_FOOT[0] + 5, SIGN_FOOT[1])
    full = np.zeros((mc.H, mc.W, 4), np.uint8)
    for yy in range(sg.h):
        for xx in range(sg.w):
            if lit.a[yy, xx, 3] and 0 <= x0 + xx < mc.W and 0 <= y0 + yy < mc.H:
                full[y0 + yy, x0 + xx] = lit.a[yy, xx]
    EXTRA['neon'] = full
    T['sign'] = dict(box=[x0, y0, sg.w, 70], bulbs=[[x0 + bx, y0 + by] for bx, by in bulbs])
    mc.light(x0 + sg.w // 2, y0 + 20, 50, 40, '#ff4a6a', 0.35)
    mc.light(SIGN_FOOT[0], 290, 40, 14, '#ff4a6a', 0.2)
    # a motorbike parked by the hedge, a bin by the diner's wall
    mb = art.motorbike()
    shadow(516, 141, 8, 2, 0.4, seed=99)
    put(at(mb, 514, 140), over=140)
    mc.block(506, 104, 522, 140)
    bn = mc.bin_('#3a6a8a', False)
    shadow(472, 101, 8, 2, 0.35, seed=100)
    put(at(bn, 470, 100), over=100)
    mc.block(463, 96, 477, 100)
    # the sign's red and the diner's warm light caught in the wet pavement under them
    a = mc.base.a
    for y in range(WALK[0] + 1, KERB[0]):
        for x in range(0, mc.W):
            if (x * 7 + y * 3) % 5 == 0:
                continue
            warm = max(0.0, 1 - abs(y - (WALK[0] + 10)) / 12) * (0.12 if 4 <= x < IX1 else 0)
            red = max(0.0, 1 - math.hypot((x - SIGN_FOOT[0]) / 26, (y - 290) / 10)) * 0.3
            if warm > 0 and (x // 3) % 4 == 0:
                warm *= 1.8                                                 # in streaks, as in water
            cur = tuple(int(v) for v in a[y, x, :3])
            if warm > 0:
                cur = mix(cur, rgb('#ffd890'), warm)
            if red > 0:
                cur = mix(cur, rgb('#ff3a5a'), red)
            a[y, x, :3] = cur
    # the pay phone on its post, at the edge of the lot
    ph = art.phone_booth()
    px_, pf = 474, 268
    shadow(px_ + 2, pf + 1, 8, 2, 0.35, seed=94)
    put(at(ph, px_, pf), over=pf)
    mc.block(px_ - 5, pf - 3, px_ + 5, pf)
    T['phone'] = dict(box=[px_ - ph.w // 2, pf - ph.h + 1, ph.w, ph.h], foot=[px_, pf + 8])
    mc.light(px_, pf - 36, 14, 10, '#c8e0ff', 0.2)
    # the newspaper box on the pavement, out of the bus's way
    nb = art.newsbox()
    nx, nf = 176, 290
    shadow(nx + 2, nf + 1, 9, 1.8, 0.35, seed=95)
    put(at(nb, nx, nf), over=nf)
    mc.block(nx - 7, nf - 3, nx + 7, nf)
    T['news'] = [nx - nb.w // 2, nf - nb.h + 1, nb.w, nb.h]
    # a fire hydrant on the pavement
    hy = art.hydrant()
    shadow(392, 293, 7, 1.6, 0.35, seed=101)
    put(at(hy, 390, 292), over=292)
    mc.block(385, 289, 395, 292)
    # the bus stop's pole
    pole = bus.stop(mc)
    shadow(STOP[0] + 2, STOP[1] + 1, 4, 1.5, 0.35, seed=96)
    put(at(pole, *STOP), over=STOP[1])
    mc.block(STOP[0] - 4, STOP[1] - 30, STOP[0] + 2, STOP[1])
    bus.route(L)
    mc.light(STOP[0] + 12, STOP[1] - 8, 40, 22, '#fff0c8', 0.3)          # (a light at the stop: the front's own spilling to it)
    T['stopLight'] = [STOP[0] + 12, STOP[1] - 14]
    # the light out of the diner's front onto the pavement, and the lot's own lamp
    mc.light(250, 280, 120, 14, '#ffd890', 0.2)
    T['outside'] = [[0, FRONT[1] + 1, mc.W, mc.H - FRONT[1] - 1], [LOT - 1, 0, mc.W - LOT + 1, FRONT[1] + 1]]


def walk_blocks(mc, L):
    """Where feet may go besides what stands about: nowhere behind the back counter or in the wall."""
    mc.block(0, 0, IX1, BC[4])
    mc.block(4, BC[4] + 1, FC[1] - 6, FC[2])                            # (the aisle behind the counter: staff only)
