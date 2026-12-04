"""The boardwalk arcade: the carnival's second lot, on from its midway along the plank path (NOT on the bus route: its
way out is the path off its left edge, back to the carnival's BOARDWALK / ARCADE arch). A seaside boardwalk seen from
above like every scene: weathered planks running across, a white railing with the sea beyond it along the top (a far
pier with its pavilion and lamps; the page animates the water and sails a boat across it), gulls on the rail (the
page's: they fly off when clicked), coin-operated binoculars, benches facing the sea, old cast-iron lamps with strings
of bulbs between them, an ice-cream and lemonade kiosk (the drinks) with a café table under a parasol, the board of high
scores, sea oats and a rope fence along the dune at the bottom.

On the right, open to the boardwalk under its big lit FUNLAND ARCADE sign, the hall: a loud carpet, three skee-ball
lanes, the claw machine, two upright cabinets and a pinball table, a change machine, the prize counter with its clerk,
and the air hockey table in the middle of the floor.

What moves and changes is the page's (client/src/basement/arcade.tsx) and the server's (server/basement/arcade.ts);
the rules both need are in client/src/basement/arcade-logic.ts. SHELL = False: no basement, its own ground. At its
best after dark: every bulb a light, the neon and the screens glowing. No seasons: a summer boardwalk."""
import importlib.util as _iu
import math
import os as _os

import numpy as np

TITLE = 'Boardwalk arcade'
BLURB = 'Skee-ball, the claw, air hockey: on from the carnival'
ORDER = 1151
SHELL = False
VIGNETTE = 0.1
GROUND = (4, 60, 524, 294)                       # where feet may go: the boardwalk and the hall, not the sea or the dune
EXIT = dict(rect=[0, 150, 24, 44], foot=dict(x=14, y=172), face='left')       # the plank path back to the carnival
EXTRA = {}


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


camp = _load('camp_art')
art = _load('arcade_art')

SEA_Y = 44                                       # the sea comes down to here on the left (the railing below it)
HX0, HX1 = 244, 520                              # the hall's carpet, across
TOPW, FLOOR, HY1 = 18, 80, 251                   # the hall's parapet top, the foot of its back wall, its front edge
BENCH_Y = 92
SKEE_X, SKEE_FOOT = 248, 154
CLAW_AT = (348, 122)                             # the claw machine's foot, middle
UPRIGHTS = ((382, 104, '#2a8ae0', 'ROX', '#e8343a'), (405, 104, '#2ab85a', 'MAZE', '#2f7ae0'))
CHANGE_AT = (427, 96)
COUNTER = (442, 112)                             # the prize counter: its left end, its foot
HOCKEY = (380, 216)                              # the air hockey table: its middle, its foot
PINBALL = (478, 216)
KIOSK = (78, 272)
CAFE = (156, 266)
BOARD = (204, 246)
FACE_DY = 31                                     # how far below a hole's middle the feet stand (a face sits ~31 above the feet: at 34 the mouth hid under the painted shoulders)


def draw(mc, L):
    rgb, mix, shade, tint, Mat, Cv, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv, mc.base
    W, H = mc.W, mc.H
    L['outdoors'] = True
    L['view'] = [0, 0, W, H]
    camp.setup(mc)
    art.setup(mc)
    T = L['things']
    T['bulbs'] = []
    T['lamps'] = []
    T['windows'] = []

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
            mc.occluders.append((a[y0:y1 + 1, c0:c1 + 1].copy(), dict(x=c0, y=y0, w=c1 - c0 + 1, h=y1 - y0 + 1, z=over)))

    def at(cv, x, y):
        return lambda c: c.paste(cv, x - cv.w // 2, y - cv.h + 1)

    def shadow(cx, cy, rx, ry, k=0.32, seed=1):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + mc.noise(x, y, 9, seed) * 0.25
                if d <= 1 and (d < 0.74 or (x + y) % 2 == 0) and 0 <= x < W and 0 <= y < H:
                    base.px(x, y, mix(base.get(x, y), (14, 18, 30), k))

    def stand(cv, x, y, over=None, sh=True, block=True, k=0.3):
        """Something standing on the boards with the middle of its foot at (x, y): a shadow, and in the way."""
        if sh:
            shadow(x + 2, y + 1, cv.w * 0.45, 2.2, k, seed=x + y)
        put(at(cv, x, y), over=y if over is None else over)
        if block:
            mc.block(x - cv.w // 2 + 1, y - 3, x + cv.w // 2 - 1, y)

    K = dict(put=put, at=at, shadow=shadow, stand=stand)
    draw_ground(mc, L)
    sea_px = draw_sea(mc, L, K)
    draw_hall(mc, L, K)
    draw_machines(mc, L, K)
    draw_promenade(mc, L, K)
    draw_lamps(mc, L, K)
    walk_blocks(mc, L)
    # the sea as it is left showing (not under the pier, the sign or the railing): the page's moving water is cut to it
    a = base.a
    still = np.all(a[..., :3] == sea_px[..., :3], axis=-1) & (sea_px[..., 3] > 0)
    m = np.zeros((H, W, 4), np.uint8)
    m[still] = (255, 255, 255, 255)
    EXTRA['sea'] = m
    gs, (gw, gh, gn) = art.gull_sheet()
    EXTRA['gull'] = gs.a
    EXTRA['boat'] = art.boat().a
    T['sheets'] = dict(gull=[gw, gh, gn], boat=[22, 16])
    T['status'] = 'At the boardwalk arcade'
    T['bg'] = 'var(--arcade-bg, #1f3a4a)'
    T['back'] = dict(to='carnival', foot=dict(x=450, y=160), face='right', say='Back to the midway')


# ══════════ the boards: weathered planks running across, the dune along the bottom ══════════

def draw_ground(mc, L):
    rgb, mix, shade, tint = mc.rgb, mc.mix, mc.shade, mc.tint
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = mc.base.a
    a[..., 3] = 255
    # chevron boards, as on the old Atlantic City boardwalk: bands twelve dots deep running along the walk, the boards in
    # each laid at forty-five degrees, one way in one band and the other way in the next, sun-bleached and silvered
    boards = [rgb(c) for c in ('#b8a88e', '#c4b498', '#ab9c84', '#cdbea2', '#b2a28a', '#a69680')]
    for y in range(H):
        b, yy = y // 12, y % 12
        sg = 1 if b % 2 else -1
        for x in range(W):
            t = x + sg * yy + 600
            line, g = t // 5, t % 5
            col = boards[hsh(line, b, 39) % 6]
            if yy == 0:
                col = rgb('#4e463a')                                       # the seam where one band meets the next
            elif yy == 1:
                col = tint(col, 0.1)
            elif g == 0:
                col = rgb('#5e5548')                                       # the gaps between the boards
            elif g == 1:
                col = tint(col, 0.1)
            elif g == 4:
                col = shade(col, 0.08)
            elif hsh(line, (x - sg * yy) // 3, 40) % 6 == 0:
                col = shade(col, 0.07)                                     # grain, along each board
            if g == 2 and yy in (5, 6) and hsh(line, b, 41) % 2:
                col = rgb('#4a4540') if yy == 5 else rgb('#7a7268')        # nail heads
            weather = noise(x, y, 18, 42)
            if weather > 0.4:
                col = mix(col, rgb('#8e8a80'), 0.28)                       # silvered where the sun has had it
            elif weather < -0.45:
                col = mix(col, rgb('#d0bc98'), 0.2)
            a[y, x, :3] = col
    # what the boards have seen: sand blown across them, a spilt drink, chewing gum, an ice-cream drip, knots
    for k in range(240):
        x, y = 4 + hsh(k, 1, 43) % (W - 8), 60 + hsh(k, 2, 43) % 238
        kind = hsh(k, 3, 43) % 10
        if kind < 5:                                                       # sand, in a little drift along a gap
            for j in range(3 + hsh(k, 4, 43) % 4):
                xx = x + j
                if 0 <= xx < W:
                    a[y, xx, :3] = mix(tuple(int(v) for v in a[y, xx, :3]), rgb('#e8d8a8'), 0.6)
        elif kind < 7:
            a[y, x, :3] = rgb('#5a564e'); a[y, x + 1, :3] = rgb('#6a665e')             # a knot
        elif kind == 7:
            a[y, x, :3] = rgb('#d8d0e8'); a[y + 1, x, :3] = rgb('#b8b0c8')             # gum
        elif kind == 8:
            a[y, x, :3] = rgb('#ffd8e8'); a[y + 1, x, :3] = rgb('#f0b8d0')             # a drip of strawberry
        else:
            for dy in range(-1, 2):
                for dx in range(-3, 4):
                    if (dx / 3.5) ** 2 + dy * dy < 1:
                        a[y + dy, x + dx, :3] = shade(tuple(int(v) for v in a[y + dy, x + dx, :3]), 0.1)      # a damp mark
    # the dune along the bottom: the boardwalk's edge, then sand and sea oats behind a rope fence
    E = 297
    for x in range(W):
        for y in range(E, H):
            if y == E:
                col = rgb('#6a5a48')
            elif y == E + 1:
                col = rgb('#4a3e30')
            elif y == E + 2:
                col = rgb('#2a2620')
            else:
                n = noise(x, y, 14, 44)
                col = rgb('#e8d4a0') if n > 0.2 else rgb('#dcc690') if n > -0.25 else rgb('#d0b880')
                if hsh(x, y, 45) % 9 == 0:
                    col = shade(col, 0.08)
                elif hsh(x, y, 46) % 13 == 0:
                    col = tint(col, 0.1)
                if y < E + 6:
                    col = shade(col, 0.3 - 0.05 * (y - E - 3))             # in the boardwalk's shadow
            a[y, x, :3] = col
    for x in range(0, W, 22):                                              # the piles the boards stand on, at its edge
        for y in range(E, E + 4):
            a[y, x:x + 3, :3] = rgb('#5a4a38')
        a[E, x, :3] = rgb('#8a7a60')


# ══════════ the sea along the top, the pier far out, the railing ══════════

def draw_sea(mc, L, K):
    rgb, mix, shade, tint = mc.rgb, mc.mix, mc.shade, mc.tint
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = mc.base.a
    T = L['things']
    deep, mid, near = rgb('#1a5478'), rgb('#26709a'), rgb('#3a92aa')

    def sea_bottom(x):
        return SEA_Y if x < 238 else TOPW
    for x in range(W):
        yb = sea_bottom(x)
        for y in range(0, yb):
            v = y / 44
            col = mix(deep, mid, min(1, v * 1.3))
            if y > yb - 10:
                col = mix(col, near, (y - (yb - 10)) / 12)
            n = noise(x, y, 16, 50)
            if n > 0.35:
                col = tint(col, 0.06)
            elif n < -0.35:
                col = shade(col, 0.08)
            # the swell: long low crests running across, broken
            ph = (x * 0.09 + y * 1.25 + 3 * math.sin(x / 37.0)) % 6.0
            if ph < 0.7 and hsh(x // 3, y, 51) % 4:
                col = tint(col, 0.13)
            elif 0.7 <= ph < 1.3:
                col = shade(col, 0.06)
            if ph < 0.35 and hsh(x // 2, y, 55) % 5 == 0:
                col = rgb('#a8d8e8')                                       # a whitecap breaking
            elif hsh(x, y, 52) % 211 == 0:
                col = rgb('#cfe8f0')                                       # a glint
            a[y, x, :3] = col
    sea = a.copy()
    sea[..., 3] = 0
    for x in range(W):
        sea[0:sea_bottom(x), x, 3] = 255
    # the pier, far out along the top
    pr, plamps = art.pier()
    K['put'](lambda c: c.paste(pr, 8, -5))
    T['pierLamps'] = [[8 + x, -5 + y] for x, y in plamps if -5 + y >= 0]
    sea_px = sea.copy()
    # foam where the water meets the piles under the boardwalk's edge, and the piles themselves
    for x in range(0, 238):
        for y in range(SEA_Y - 4, SEA_Y):
            if (x % 16) in (5, 6, 7):
                a[y, x, :3] = rgb('#3a3028') if (x % 16) == 7 else rgb('#5a4a3a')
            elif abs((x % 16) - 6) <= 3 and y == SEA_Y - 4 and hsh(x, y, 53) % 3:
                a[y, x, :3] = rgb('#d8eef4')
            elif y >= SEA_Y - 2:
                a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.25 + 0.1 * (y - SEA_Y + 2))
    sea_px[SEA_Y - 4:SEA_Y, :238] = 0
    # the railing: white posts every 16 dots, a top rail and a middle one, the boardwalk's edge board under them
    rail = mc.Mat('#f4f1e6', hi='#ffffff', lo='#b4ae9e')

    def railing(c):
        c.part(mc.rows(0, SEA_Y, 237, SEA_Y + 3), mc.Mat('#8a7a64', hi='#a8987e', lo='#5a4a38'), hi='t', lo='b')   # the edge board
        for x in range(2, 237, 16):
            art.railing_post(c, x, SEA_Y - 10, SEA_Y + 2)
        c.part(mc.rows(0, SEA_Y - 10, 237, SEA_Y - 9), rail, hi='t', lo='b')               # the top rail
        c.part(mc.rows(0, SEA_Y - 4, 237, SEA_Y - 4), rail, hi='t', lo='b')                # the middle rail
        for x in range(0, 237):
            if mc.hsh(x, 1, 54) % 23 == 0:
                c.px(x, SEA_Y - 10, rgb('#d8d4c8'))                                         # the paint, flaking
    K['put'](railing)
    for x in range(0, 238):                                                                 # its shadow on the boards
        for y in (SEA_Y + 4, SEA_Y + 5):
            a[y, x, :3] = shade(tuple(int(v) for v in a[y, x, :3]), 0.3 if y == SEA_Y + 4 else 0.14)
    T['gulls'] = [[38, SEA_Y - 10], [146, SEA_Y - 10], [196, SEA_Y - 10]]
    T['sea'] = [0, 0, W, SEA_Y]
    return sea_px


# ══════════ the hall: its back wall, the parapet and the big sign, the carpet ══════════

def draw_hall(mc, L, K):
    rgb, mix, shade, tint, Mat = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat
    W, H, hsh, noise = mc.W, mc.H, mc.hsh, mc.noise
    a = mc.base.a
    T = L['things']
    # the carpet: deep indigo, loud: squiggles, triangles, rings and stars in pink, cyan and yellow
    for y in range(FLOOR, HY1 + 1):
        for x in range(HX0, HX1 + 1):
            col = rgb('#1c1448')
            tx, ty = x % 36, y % 36
            cell = hsh(x // 36, y // 36, 60)
            u = (x + cell) % 36, (y + cell // 7) % 36
            # a cyan squiggle across each tile
            sq = 18 + 5 * math.sin((u[0] + cell % 9) / 3.4)
            if abs(u[1] - sq) < 1.0:
                col = rgb('#3ad8e8')
            # a pink triangle
            elif 4 <= u[1] <= 11 and abs(u[0] - 8) <= (u[1] - 4) * 0.7 and (u[1] in (4, 11) or abs(abs(u[0] - 8) - (u[1] - 4) * 0.7) < 0.8):
                col = rgb('#ff4aa8')
            # a yellow ring
            elif abs(math.hypot(u[0] - 27, u[1] - 8) - 3.3) < 0.7:
                col = rgb('#ffd84a')
            # a purple zigzag
            elif 28 <= u[1] <= 30 and (u[0] + u[1] * 2) % 6 < 2 and u[0] < 20:
                col = rgb('#a86ae0')
            elif hsh(x, y, 61) % 53 == 0:
                col = rgb('#ffffff') if hsh(x, y, 62) % 2 else rgb('#6aff8a')        # a fleck
            elif hsh(x, y, 63) % 5 == 0:
                col = rgb('#241a58')
            # worn: paler down the middle where the feet go
            wear = math.exp(-((x - 380) / 110) ** 2 - ((y - 230) / 40) ** 2) * 0.25
            col = mix(col, rgb('#4a4070'), wear)
            if y < FLOOR + 5:
                col = shade(col, 0.4 - 0.08 * (y - FLOOR))                 # in the back wall's shadow
            a[y, x, :3] = col
    # the brass strip along the front edge and down the open side
    for x in range(HX0 - 2, HX1 + 1):
        a[HY1, x, :3] = rgb('#e8c84a'); a[HY1 + 1, x, :3] = rgb('#8a6a14')
        a[HY1 + 2, x, :3] = shade(tuple(int(v) for v in a[HY1 + 2, x, :3]), 0.3)
    for y in range(FLOOR, HY1 + 1):
        a[y, HX0 - 1, :3] = rgb('#e8c84a'); a[y, HX0 - 2, :3] = rgb('#8a6a14')

    # the back wall: dark teal panels, two neon tubes running along it, a black-and-white chequer at its foot
    def wall(c):
        for y in range(TOPW + 8, FLOOR):
            for x in range(HX0, 522):
                col = rgb('#1a3a4a')
                if (x - HX0) % 30 == 0:
                    col = rgb('#12283a')
                elif (x - HX0) % 30 == 1:
                    col = rgb('#2a5060')
                if y < TOPW + 12:
                    col = shade(col, 0.3)
                if FLOOR - 8 <= y < FLOOR:
                    col = rgb('#f0eee8') if ((x // 4) + (y // 4)) % 2 else rgb('#1c1c22')     # the chequer
                    if y == FLOOR - 8:
                        col = rgb('#c8ccd4')
                c.px(x, y, col)
        for x in range(HX0, 522):                                                       # the neon tubes, pink and cyan
            c.px(x, TOPW + 15, rgb('#ff6ab8') if x % 3 else rgb('#ffd0ea'))
            c.px(x, TOPW + 18, rgb('#4ae0f0') if x % 3 else rgb('#d0faff'))
        # the parapet along the top: white stucco, its cap lit, seen from above
        c.part(mc.rows(236, TOPW, 527, TOPW + 7), Mat('#f0ece0', hi='#ffffff', lo='#b8b2a0'), hi='t', lo='b')
        for x in range(236, 528, 12):
            c.px(x, TOPW + 3, rgb('#d8d2c0'))
        # the corner pillars: the back left one, and the right-hand wall's top all the way down
        c.part(mc.rows(236, TOPW, 243, FLOOR + 2), Mat('#e8e2d2', hi='#ffffff', lo='#a8a290'), hi='l', lo='r')
        c.part(mc.rows(521, TOPW, 527, HY1 + 2), Mat('#e8e2d2', hi='#ffffff', lo='#a8a290'), hi='l', lo='r')
        for y in range(TOPW + 10, HY1, 6):
            c.px(522, y, rgb('#ff6ab8') if (y // 6) % 2 else rgb('#4ae0f0'))           # bulbs down its edge
        # the front left pillar
        c.part(mc.rows(236, 226, 243, HY1 + 2), Mat('#e8e2d2', hi='#ffffff', lo='#a8a290'), hi='l', lo='r')
        c.part(mc.rows(235, 224, 244, 226), Mat('#f4f0e4', hi='#ffffff', lo='#b8b2a0'), hi='t', lo='b')
    K['put'](wall)
    T['windows'] += [[HX0, TOPW + 14, 522 - HX0, 6]]

    def dressing(c):
        art.neon_star(c, 327, 40, 5, '#ffd84a')                                       # a neon star between the skee-ball and the claw
        art.neon_star(c, 434, 36, 4, '#4ae0f0')
        art.word(c, 248, 28, 'PLAY', '#ff6ab8', 1, core='#ffd0ea')                    # PLAY in pink neon over the skee-ball
        art.word(c, 285, 28, 'WIN', '#4ae0f0', 1, core='#d0faff')
        c.paste(art.clock(), 372, 34)
        c.part(mc.rows(388, 33, 412, 43), Mat('#1c1c22', hi='#3a3a44', lo='#0a0a0e'), hi='tl', lo='rb')   # TOKENS, lit
        art.tiny(c, 389, 36, 'TOKENS', '#6aff8a')
    K['put'](dressing)
    T['windows'] += [[388, 34, 25, 9]]
    T['relit'] = [[246, 26, 58, 11], [320, 33, 15, 15], [428, 30, 13, 13], [387, 32, 27, 12], [440, 30, 80, 9]]      # neon and lit signs: as bright by night
    # the big sign over it all
    sg, sbulbs, words = art.big_sign()
    sx0, sy0 = 312, 0
    K['put'](lambda c: c.paste(sg, sx0, sy0))
    T['bulbs'] += [[sx0 + x, sy0 + y] for x, y in sbulbs]
    T['sign'] = dict(box=[sx0, sy0, sg.w, sg.h], words=[[sx0 + x, sy0 + y, w, h] for x, y, w, h in words])
    mc.light(sx0 + sg.w // 2, sy0 + 18, 80, 30, '#ff8a8a', 0.28)
    # inside: the hall's own lights over the floor (the night lets them through)
    for (cx, cy, rx, ry) in ((300, 140, 70, 60), (420, 150, 80, 60), (380, 220, 100, 36), (480, 110, 50, 40)):
        mc.light(cx, cy, rx, ry, '#f0e0ff', 0.12)
    mc.light(380, 60, 150, 26, '#ff9ad8', 0.14)                                  # the neon along the wall


# ══════════ the machines ══════════

def draw_machines(mc, L, K):
    rgb, mix, shade, tint, Mat, Cv = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv
    T = L['things']
    put, at, shadow, stand = K['put'], K['at'], K['shadow'], K['stand']
    # skee-ball: three lanes in a bank, the targets at the back
    bank, lanes = art.skee_bank(3)
    bx0, by0 = SKEE_X, SKEE_FOOT - bank.h + 1
    shadow(bx0 + bank.w // 2 + 3, SKEE_FOOT + 1, bank.w * 0.5, 2.5, 0.4, seed=200)
    put(lambda c: c.paste(bank, bx0, by0))
    mc.block(bx0, FLOOR - 4, bx0 + bank.w - 1, SKEE_FOOT)
    T['skee'] = []
    for k, ln in enumerate(lanes):
        sx = bx0 + ln['tray'][0]
        spot = len(L['seats'])
        L['seats'].append(dict(x=sx, y=SKEE_FOOT + 10, ax=sx, ay=SKEE_FOOT + 10, pose='stand', flip=False, face='up', only=True, hit=[0, 0, 0, 0]))
        T['skee'].append(dict(score=[bx0 + ln['score'][0], by0 + ln['score'][1], ln['score'][2], ln['score'][3]],
                              target=[bx0 + ln['target'][0], by0 + ln['target'][1], ln['target'][2], ln['target'][3]],
                              lane=[bx0 + ln['lane'][0], by0 + ln['lane'][1], ln['lane'][2], ln['lane'][3]],
                              box=[bx0 + k * art.SKEE_W, by0, art.SKEE_W + 2, bank.h], spot=spot))
        T['windows'].append([bx0 + ln['target'][0], by0 + ln['target'][1], ln['target'][2], 33])
        mc.light(sx, by0 + 30, 14, 26, '#a8c0ff', 0.16)
    # the claw machine
    cm, glass, chute = art.claw_machine()
    cx0, cy0 = CLAW_AT[0] - cm.w // 2, CLAW_AT[1] - cm.h + 1
    shadow(CLAW_AT[0] + 3, CLAW_AT[1] + 1, 17, 2.5, 0.4, seed=201)
    put(lambda c: c.paste(cm, cx0, cy0))
    mc.block(cx0, FLOOR - 4, cx0 + cm.w - 1, CLAW_AT[1])
    spot = len(L['seats'])
    L['seats'].append(dict(x=CLAW_AT[0], y=CLAW_AT[1] + 12, ax=CLAW_AT[0], ay=CLAW_AT[1] + 12, pose='stand', flip=False, face='up', only=True, hit=[0, 0, 0, 0]))
    T['claw'] = dict(box=[cx0, cy0, cm.w, cm.h], glass=[cx0 + glass[0], cy0 + glass[1], glass[2], glass[3]], chute=[cx0 + chute[0], cy0 + chute[1], chute[2], chute[3]],
                     spot=spot, z=CLAW_AT[1])
    T['windows'].append([cx0 + 1, cy0 + 1, cm.w - 2, 8])
    mc.light(CLAW_AT[0], cy0 + 30, 22, 30, '#ff8ad0', 0.24)
    # two upright cabinets
    T['uprights'] = []
    for k, (ux, uy, scr, name, stripe) in enumerate(UPRIGHTS):
        cab, screen = art.upright(scr, name, stripe)
        u0x, u0y = ux - cab.w // 2, uy - cab.h + 1
        shadow(ux + 2, uy + 1, 11, 2, 0.4, seed=210 + k)
        put(lambda c, cab=cab, u0x=u0x, u0y=u0y: c.paste(cab, u0x, u0y))
        mc.block(u0x, FLOOR - 4, u0x + cab.w - 1, uy)
        T['uprights'].append(dict(box=[u0x, u0y, cab.w, cab.h], screen=[u0x + screen[0], u0y + screen[1], screen[2], screen[3]], col=scr))
        mc.light(ux, u0y + 18, 14, 18, '#a8d8ff', 0.2)
    # the change machine
    ch = art.change_machine()
    c0x, c0y = CHANGE_AT[0] - ch.w // 2, CHANGE_AT[1] - ch.h + 1
    shadow(CHANGE_AT[0] + 2, CHANGE_AT[1] + 1, 9, 2, 0.4, seed=220)
    put(lambda c: c.paste(ch, c0x, c0y))
    mc.block(c0x, FLOOR - 4, c0x + ch.w - 1, CHANGE_AT[1])
    T['change'] = dict(box=[c0x, c0y, ch.w, ch.h])
    # the prize wall, the clerk, the counter
    pw = art.prize_wall(80, 46)
    put(lambda c: c.paste(pw, 440, TOPW + 12))
    # (the clerk is the page's: a real character drawn as people are, client/src/basement/npc.tsx, stood behind the
    # counter with their feet at things.counter.clerk; the counter is drawn in front of them)
    ctr, bell = art.counter(76)
    k0x, kfoot = COUNTER
    k0y = kfoot - ctr.h + 1
    shadow(k0x + ctr.w // 2 + 3, kfoot + 1, 40, 2.5, 0.4, seed=230)
    put(lambda c: c.paste(ctr, k0x, k0y), over=kfoot)
    mc.block(k0x, FLOOR - 4, k0x + ctr.w - 1, kfoot)
    T['counter'] = dict(box=[k0x, k0y - 26, ctr.w, ctr.h + 26], head=[k0x + 47, k0y - 26], wall=[440, TOPW + 12, 80, 46], spot=[k0x + 47, kfoot + 12],
                        clerk=[k0x + 47, kfoot - 10], z=kfoot - 10)
    mc.light(k0x + 40, k0y, 50, 30, '#fff0c0', 0.22)
    T['windows'].append([k0x + 1, k0y + 3, ctr.w - 2, 9])
    # the air hockey table, out on the floor
    ht, surf, sc = art.hockey_table()
    h0x, h0y = HOCKEY[0] - ht.w // 2, HOCKEY[1] - ht.h + 1
    shadow(HOCKEY[0] + 3, HOCKEY[1] + 1, 40, 3, 0.4, seed=240)
    put(lambda c: c.paste(ht, h0x, h0y), over=HOCKEY[1])
    mc.block(h0x + 1, h0y + 14, h0x + ht.w - 2, HOCKEY[1])
    ends = []
    for side, (x, face) in enumerate(((h0x - 9, 'right'), (h0x + ht.w + 8, 'left'))):
        ends.append(len(L['seats']))
        L['seats'].append(dict(x=x, y=HOCKEY[1] - 12, ax=x, ay=HOCKEY[1] - 12, pose='stand', flip=False, face=face, only=True, hit=[0, 0, 0, 0]))
    T['hockey'] = dict(box=[h0x, h0y, ht.w, ht.h], surf=[h0x + surf[0], h0y + surf[1], surf[2], surf[3]], score=[[h0x + x, h0y + y, w, h] for x, y, w, h in sc],
                       spots=ends, z=HOCKEY[1] + 1)
    mc.light(HOCKEY[0], h0y + 24, 46, 24, '#e0f0ff', 0.2)
    # the pinball table
    pb, pbart, pbfield = art.pinball()
    p0x, p0y = PINBALL[0] - pb.w // 2, PINBALL[1] - pb.h + 1
    shadow(PINBALL[0] + 2, PINBALL[1] + 1, 15, 2.5, 0.4, seed=250)
    put(lambda c: c.paste(pb, p0x, p0y), over=PINBALL[1])
    mc.block(p0x + 1, p0y + 24, p0x + pb.w - 2, PINBALL[1])
    T['pinball'] = dict(box=[p0x, p0y, pb.w, pb.h], art=[p0x + pbart[0], p0y + pbart[1], pbart[2], pbart[3]], field=[p0x + pbfield[0], p0y + pbfield[1], pbfield[2], pbfield[3]],
                        z=PINBALL[1] + 1, spot=[PINBALL[0], PINBALL[1] + 12])
    mc.light(PINBALL[0], p0y + 12, 16, 16, '#ffb0a0', 0.2)
    # a row of gumball machines by the right-hand wall, and a bench inside to watch from
    for k, (gx, gy, col) in enumerate(((500, 170, '#e8343a'), (512, 176, '#2f7ae0'))):
        g = gumball(mc, col)
        stand(g, gx, gy, k=0.35)
    seat, back = art.bench_back(52)
    bx, byy = 260, 206                                                               # watching the skee-ball, backs to us
    put(lambda c: c.paste(seat, bx, byy - 10), shadow=True)
    put(lambda c: c.paste(back, bx, byy - 4), over=byy + 24)
    mc.block(bx, byy - 9, bx + 51, byy + 22)
    T['hallBench'] = []
    for k in range(2):
        sx = bx + 13 + k * 26
        T['hallBench'].append(len(L['seats']))
        L['seats'].append(dict(x=sx, y=byy + 2, ax=sx, ay=byy - 22, pose='back', flip=False, hit=[sx - 13, byy - 26, 26, 50]))
    # where people stand about in the hall
    L['stands'] += [dict(x=300, y=176, face='up'), dict(x=340, y=150, face='up'), dict(x=440, y=150, face='up'), dict(x=320, y=236, face='right'),
                    dict(x=460, y=240, face='up'), dict(x=410, y=138, face='up')]


def gumball(mc, col):
    """A gumball machine on its stand: a glass globe of coloured gumballs, a red top, the coin mechanism, the chute."""
    rgb, Mat, Cv = mc.rgb, mc.Mat, mc.Cv
    c = Cv(12, 30)
    c.part(mc.ellipse(6, 6, 5.4, 5.4), Mat('#d8ecf4', hi='#ffffff', lo='#8aa8b8'), hi='tl', lo='rb')
    for k in range(14):
        x, y = 3 + mc.hsh(k, 1, 260) % 7, 3 + mc.hsh(k, 2, 260) % 7
        if (x - 6) ** 2 + (y - 6) ** 2 < 20:
            c.px(x, y, rgb(('#e8343a', '#ffd84a', '#2f7ae0', '#2eb85a', '#e8489a', '#f4f4ee')[k % 6]))
    c.px(4, 3, rgb('#ffffff'))
    c.part(mc.rows(3, 0, 8, 1), Mat(col, hi=mc.tint(rgb(col), 0.3), lo=mc.shade(rgb(col), 0.4)), hi='t', lo='b')
    c.part(mc.rows(2, 11, 9, 16), Mat(col, hi=mc.tint(rgb(col), 0.3), lo=mc.shade(rgb(col), 0.4)), hi='tl', lo='rb')
    c.rect(5, 13, 6, 14, rgb('#c8ccd4'))
    c.rect(5, 17, 6, 27, rgb('#5a5e68')); c.px(5, 17, rgb('#8a8e98'))
    c.part(mc.rows(2, 27, 9, 29), Mat('#3a3e46', hi='#5a5e68', lo='#1c1e22'), hi='t', lo='b')
    return c


# ══════════ the promenade: benches, binoculars, the kiosk and the café, the board, signs ══════════

def draw_promenade(mc, L, K):
    rgb, mix, shade, tint, Mat, Cv = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.Cv
    T = L['things']
    put, at, shadow, stand = K['put'], K['at'], K['shadow'], K['stand']
    # benches facing the sea, their sitters' backs to us
    T['benches'] = []
    for bx in (20, 124):
        seat, back = art.bench_back(52)
        put(lambda c, seat=seat, bx=bx: c.paste(seat, bx, BENCH_Y - 10), shadow=True)
        put(lambda c, back=back, bx=bx: c.paste(back, bx, BENCH_Y - 4), over=BENCH_Y + 24)
        mc.block(bx, BENCH_Y - 9, bx + 51, BENCH_Y + 22)
        for k in range(2):
            sx = bx + 13 + k * 26
            T['benches'].append(len(L['seats']))
            L['seats'].append(dict(x=sx, y=BENCH_Y + 2, ax=sx, ay=BENCH_Y - 22, pose='back', flip=False, hit=[sx - 13, BENCH_Y - 26, 26, 50]))
    # the binoculars at the rail, between the benches
    bn = art.binoculars()
    bnx, bny = 98, 70
    stand(bn, bnx, bny, k=0.35)
    T['binoculars'] = dict(box=[bnx - bn.w // 2, bny - bn.h + 1, bn.w, bn.h], spot=[bnx, bny + 10])
    # the kiosk: ice cream and lemonade (the drinks)
    ks, win, cone = art.kiosk()
    k0x, k0y = KIOSK[0] - ks.w // 2, KIOSK[1] - ks.h + 1
    shadow(KIOSK[0] + 4, KIOSK[1] + 1, 36, 3, 0.35, seed=300)
    put(lambda c: c.paste(ks, k0x, k0y), over=KIOSK[1])
    mc.block(k0x + 1, KIOSK[1] - 30, k0x + ks.w - 2, KIOSK[1])
    L['spots'] = [['cooler', k0x, k0y + 20, ks.w, ks.h - 20]]
    T['kiosk'] = dict(box=[k0x, k0y, ks.w, ks.h], win=[k0x + win[0], k0y + win[1], win[2], win[3]], cone=[k0x + cone[0], k0y + cone[1], cone[2], cone[3]], z=KIOSK[1] + 1)
    T['windows'].append([k0x + win[0], k0y + win[1], win[2], win[3] - 6])
    mc.light(KIOSK[0], k0y + 44, 40, 26, '#fff0c8', 0.26)
    T['lamps'].append([KIOSK[0], k0y + 4])
    # the café table under its parasol, a chair either side
    tb = art.bistro_table()
    cx_, cy_ = CAFE
    shadow(cx_ + 2, cy_ + 1, 10, 2.5, 0.35, seed=310)
    put(at(tb, cx_, cy_), over=cy_)
    mc.block(cx_ - 8, cy_ - 6, cx_ + 8, cy_)
    T['cafe'] = []
    for side in (-1, 1):
        x = cx_ + side * 17
        cv = chair(mc, side)
        shadow(x + 2, cy_ + 1, 6, 2, 0.3, seed=311 + side)
        put(at(cv, x, cy_ + 1), over=cy_ - 4)
        T['cafe'].append(len(L['seats']))
        L['seats'].append(dict(x=x, y=cy_ - 1, ax=x + side * 12, ay=cy_ + 2, pose='side', flip=side < 0, hit=[x - 8, cy_ - 30, 16, 32]))
    pa = art.parasol()
    # the parasol high over the table on its pole, in front of everybody (it is above their heads: it covers none)
    put(lambda c: c.rect(cx_, cy_ - 52, cx_ + 1, cy_ - 13, rgb('#e8e4d8')) or c.rect(cx_ + 1, cy_ - 52, cx_ + 1, cy_ - 13, rgb('#b8b4a6')), over=cy_)
    put(lambda c: c.paste(pa, cx_ - pa.w // 2, cy_ - 66), over=cy_ + 3)
    # the board of high scores
    sb, panel = art.scoreboard()
    b0x, b0y = BOARD[0] - sb.w // 2, BOARD[1] - sb.h + 1
    shadow(BOARD[0] + 3, BOARD[1] + 1, 28, 2.5, 0.35, seed=320)
    put(lambda c: c.paste(sb, b0x, b0y), over=BOARD[1])
    mc.block(b0x + 6, BOARD[1] - 3, b0x + sb.w - 7, BOARD[1])
    T['board'] = dict(panel=[b0x + panel[0], b0y + panel[1], panel[2], panel[3]], box=[b0x, b0y, sb.w, 40], z=BOARD[1] + 1)
    T['bulbs'] += [[b0x + x, b0y + 38] for x in range(2, sb.w - 1, 4)]
    mc.light(BOARD[0], b0y + 22, 34, 24, '#fff6e0', 0.18)
    # the way back: a finger-post at the path's mouth
    sp = art.sign_post(['MIDWAY', 'RIDES'], True)
    stand(sp, 34, 146, k=0.3)
    # a face-in-the-hole board for photos, a lifebuoy on the rail, an A-board pointing into the hall
    fb, holes = art.face_board()
    fbx, fby = 164, 184
    stand(fb, fbx, fby, k=0.3)
    hl = [[fbx - fb.w // 2 + hx, fby - fb.h + 1 + hy] for hx, hy in holes]
    T['faces'] = dict(box=[fbx - fb.w // 2, fby - fb.h + 1, fb.w, fb.h - 4], holes=hl, seats=[])
    for hx, hy in hl:                                                  # behind the board, a face in each hole
        T['faces']['seats'].append(len(L['seats']))
        L['seats'].append(dict(x=hx, y=hy + FACE_DY, ax=hx, ay=hy + FACE_DY, pose='stand', flip=False, face='down', hit=[hx - 9, hy - 10, 18, 20]))
    put(lambda c: c.paste(art.lifebuoy(), 64, SEA_Y - 11))
    stand(art.a_board(['PLAY', 'SKEE', 'BALL']), 206, 120, k=0.3)
    # by the rail: a rack of fishing rods for hire, a lifebuoy on its post, a bin
    stand(art.rod_rack(), 92, 150, k=0.3)
    stand(art.buoy_stand(), 112, 214, k=0.3)
    stand(art.trash_can('#2a6a5a'), 24, 232, k=0.3)
    # bins, planters, a bucket and spade someone has left
    stand(art.trash_can(), 228, 142, k=0.3)
    stand(art.trash_can('#2a4a8a'), 120, 236, k=0.3)
    stand(art.planter(), 10, 140, k=0.3)
    stand(art.planter(), 262, 292, k=0.3)
    stand(art.planter(), 186, 292, k=0.3)
    put(lambda c: c.paste(art.bucket(), 206, 278), shadow=True)
    # the dune: sea oats in clumps behind a rope fence on short posts
    for k in range(52):
        x = 4 + k * 10 + mc.hsh(k, 1, 330) % 8
        clump = sea_oats(mc, k)
        put(lambda c, cl=clump, x=x: c.paste(cl, x - cl.w // 2, 334 - cl.h - mc.hsh(k, 2, 330) % 6), edge=False)

    def fence(c):
        posts = list(range(10, 528, 36))
        for px_ in posts:
            c.part(mc.rows(px_, 304, px_ + 2, 318), Mat('#8a6a48', hi='#b08a60', lo='#5a4228'), hi='l', lo='r')
        for p0, p1 in zip(posts, posts[1:]):
            for x in range(p0 + 2, p1 + 1):
                t = (x - p0) / (p1 - p0)
                y = 307 + round(3 * 4 * t * (1 - t))
                c.px(x, y, rgb('#d8c8a0')); c.px(x, y + 1, rgb('#a89870'))
    put(fence, over=334)
    # where people stand about on the boards
    L['stands'] += [dict(x=60, y=124, face='up'), dict(x=100, y=180, face='right'), dict(x=216, y=176, face='right'),
                    dict(x=150, y=210, face='down'), dict(x=40, y=196, face='right'), dict(x=230, y=270, face='left'), dict(x=300, y=276, face='up'),
                    dict(x=420, y=274, face='up'), dict(x=500, y=270, face='left')]


def chair(mc, side):
    """A white café chair seen from the side, facing the table: the seat, the back on the far side, thin legs."""
    rgb, Mat, Cv = mc.rgb, mc.Mat, mc.Cv
    c = Cv(14, 26)
    iron = Mat('#f0ece0', hi='#ffffff', lo='#a8a290')
    back_x = 1 if side < 0 else 11
    c.part(mc.rows(back_x, 2, back_x + 1, 18), iron, hi='l', lo='r')
    for y in (4, 8, 12):
        c.rect(min(back_x, back_x + 1), y, back_x + 1, y, rgb('#c8c2b0'))
    c.part(mc.rows(1, 16, 12, 18), Mat('#e8343a', hi='#ff8a8a', lo='#8a1a14'), hi='t', lo='b')     # the seat's red cushion
    for lx in (2, 10):
        c.rect(lx, 19, lx, 25, rgb('#c8c2b0')); c.px(lx, 19, rgb('#ffffff'))
    return c


def sea_oats(mc, seed):
    """A clump of sea oats: grey-green blades, tall stems with their seed heads nodding."""
    rgb, Cv = mc.rgb, mc.Cv
    c = Cv(20, 30)
    for k in range(12):
        x0 = 3 + mc.hsh(seed, k, 340) % 14
        tall = 8 + mc.hsh(seed, k, 341) % 20
        lean = ((mc.hsh(seed, k, 342) % 5) - 2) * 0.25
        for j in range(tall):
            x = round(x0 + lean * j)
            y = 29 - j
            col = rgb('#7a9a5a') if j < tall * 0.3 else rgb('#9ab878') if j < tall * 0.7 else rgb('#c0c088')
            c.px(x, y, col)
            if j < tall * 0.5 and k % 3 == 0:
                c.px(x + 1, y, rgb('#5a7a42'))                                    # a broader blade, shaded
        if tall > 18:
            for j in range(5):
                c.px(round(x0 + lean * tall) + (1 if j % 2 else -1), 29 - tall + j, rgb('#e0d098') if j % 2 else rgb('#c8b478'))
    return c


# ══════════ the lamps and the strings of bulbs ══════════

def draw_lamps(mc, L, K):
    rgb, shade = mc.rgb, mc.shade
    T = L['things']
    put, at, shadow = K['put'], K['at'], K['shadow']
    posts = [(8, 70), (112, 70), (226, 74), (14, 296), (240, 296), (380, 296), (512, 296)]
    globes = []
    for k, (x, y) in enumerate(posts):
        lp, g = art.lamp_post(58)
        shadow(x + 2, y + 1, 4, 1.5, 0.35, seed=400 + k)
        put(at(lp, x, y), over=y)
        mc.block(x - 2, y - 2, x + 2, y)
        gx, gy = x - lp.w // 2 + g[0], y - lp.h + 1 + g[1]
        globes.append((gx, gy, y))
        T['lamps'].append([gx, gy])
        mc.light(gx, y - 4, 30, 16, '#fff0c8', 0.22)
    # the strings of bulbs: lamp to lamp along the rail, and along the bottom; from the hall's pillars
    G = globes
    spans = [(G[0], G[1], 8), (G[1], G[2], 8), (G[2], (240, 24, 80), 4), (G[4], G[5], 8), (G[5], G[6], 8),
             (G[4], (240, 226, 252), 10)]
    for k, ((x0, y0, z0), (x1, y1, z1), sag) in enumerate(spans):
        holder = []

        def string(c, x0=x0, y0=y0 + 3, x1=x1, y1=y1 + (3 if len(spans) else 0), sag=sag, holder=holder):
            holder.extend(camp.bulb_string(c, x0, y0, x1, y1, sag, every=8))
        put(string, over=max(z0, z1) + 2, edge=False)
        T['bulbs'] += [[bx, by] for bx, by in holder]
        for j, (bx, by) in enumerate(holder):
            if j % 4 == 1:
                mc.light(bx, by + 26, 16, 10, '#ffe0a0', 0.07)
    # a pool of light round the kiosk and the café table (the night shows these as holes in the dark)
    for (cx, cy, rx, ry) in ((110, 262, 70, 30),):
        mc.light(cx, cy, rx, ry, '#ffe8c0', 0.1)


def walk_blocks(mc, L):
    """Where feet may not go besides what stands about: the sea and the railing, the hall's back wall and its right-hand
    wall, the pillars. Exact to the cell (scripts/make-basement.py open_grid pads a block by 9 dots across, 1 above and 4
    below)."""
    mc.block(0, 0, 238, SEA_Y + 2)
    mc.block(236, 0, 527, FLOOR - 6)
    mc.block(523, 0, 527, HY1 + 2)
    mc.block(238, 228, 242, HY1 + 1)
