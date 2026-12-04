"""The home gym: the basement fitted out as a proper garage gym.

Black rubber tiles flecked with colour, a lifting platform of oak boards and thick rubber under the power rack, a strip
of green turf along the front for the sled. The back wall painted charcoal with an orange stripe, hard white strip
lights along its top, and across the middle of it a wall of mirror that gives the room back, dim and cool (the strip
lights, the far wall, the kit in front of it). On the wall: the whiteboard of personal records (the page writes the
house records in it), two motivational posters (a click reads them), a pace clock over the stairs (the page turns its
hands), a towel rail, the big wall fan (the page spins it), a boombox on a shelf (the house's music player).

Along the wall: the dumbbell rack, small to silly (the silly one on the floor at its end), kettlebells by size, a
pull-up station, plyo boxes, a padded bench along the wall to get your breath on, the water cooler (drinks), the
bathroom scale, a basket of rolled-up mats. On the floor: the power rack with the flat bench in it (the bar and its
plates are the page's, so it can go up and down) and the chalk bowl beside it; the heavy bag's stand (the bag hangs
from it and is the page's, to swing) with the speed bag's board out on its right; the treadmill; a rowing machine; a
spin bike; two yoga mats and a foam roller; the sled on the turf.

The three games, the bar, the bag, the belt, the fan and the clock are client/src/basement/gym.tsx and
server/basement/gym.ts."""
import importlib.util as _iu
import os as _os

import numpy as np

TITLE = 'The gym'
BLURB = 'The bench, the heavy bag, the treadmill: PRs on the board'
ORDER = 65
VIGNETTE = 0.18
EXTRA = {}


def _load(name):
    s = _iu.spec_from_file_location(name, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_%s.py' % name))
    m = _iu.module_from_spec(s)
    s.loader.exec_module(m)
    return m


art = _load('gym_art')

# ── where everything is ──
LIGHTS = (92, 210, 328, 446)                     # the strip lights along the top of the back wall (their middles)
CLOCK = (25, 46, 11)                             # the pace clock over the stairs: middle, radius
BOARD = (46, 16, 78, 60)                         # the whiteboard of records: x, y, width, height
POSTERS = ((129, 24, 22, 34, 'cat'), (380, 22, 24, 34, 'pain'))
MIRROR = (158, 16, 372, 90)                      # the glass: x0, y0, x1, y1
TOWEL = (410, 40, 34)                            # the towel rail: x, y, width
FAN = (484, 28, 21)                              # the wall fan: middle, radius
SHELF = (456, 88, 516)                           # the boombox's shelf: x0, y, x1
PLATFORM = (60, 138, 198, 220)                   # the lifting platform: x0, y0, x1, y1

LIFTER = (138, 184)                              # whoever lies on the bench: their feet (they lie head to the left)
BENCH = (110, 166, 172)                          # the flat bench: its pad from x0 to x1, its top
BAR_X = 140                                      # the bar crosses the rack front to back here
BAR = dict(x=BAR_X, far=170, near=204, rack=40, lock=34, chest=21)    # its ends' depth, and heights: on the hooks, locked out, on the chest
RACK = dict(front=150, back=92, far=170, near=206, h=58)              # the rack's uprights: their x, the depths of their feet, how tall
SPOTTER = (104, 192)                             # the spotter, at the head of the bench, facing along it

STAND = dict(x0=234, x1=306, foot=206, back=186, top=144)             # the heavy bag's stand
HANG = (254, 144)                                # the bag's chain hangs from here
BOXER = (276, 198)                               # whoever is on the bag: their feet (they face left, at the bag)
SPEED = (308, 148)                               # the speed bag's board

TREAD = dict(x0=384, x1=466, top=170, bot=188)   # the treadmill: its x, its deck's top and its foot
RUNNER = (432, 184)                              # the runner's feet, half way along the belt
BELT = (414, 452)                                # where the runner is drawn at the front of the belt and at its back
THROWN = (484, 204)                              # where they land when the belt throws them off the back

ROWER = dict(x0=60, x1=142, foot=300)
BIKE = (160, 300)
MATS = ((206, 278, 268, 290, '#6e5a80', 12), (206, 302, 262, 314, '#4a7a72', 0))
PULL = (256, 126)                                # under the pull-up bar
PLYO = (282, 126)                                # the big plyo box's left edge and foot
WALLBENCH = (338, 404, 104)                      # the bench along the wall: x0, x1, its seat's top
COOLER = (410, 124)
SCALE = (436, 114)
BASKET = (458, 126)
TURF = (346, 296, 516, 326)                      # the turf strip along the front: x0, y0, x1, y1


def draw(mc, L):
    import math
    rgb, mix, shade, tint, Mat, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.base
    WALL, FLOOR_END = mc.WALL, mc.FLOOR_END
    hsh = mc.hsh
    T = L['things']
    T['status'] = 'In the gym'
    art.setup(mc)
    a = art

    def in_stairs(x, y):
        return 6 <= x <= 43 and 148 <= y <= 226

    # ── the floor: black rubber tiles, flecked; the lifting platform; the turf ──
    tile_w, tile_h = 32, 24
    flecks = [(rgb('#64666e'), 6), (rgb('#4a7ac0'), 41), (rgb('#d04a32'), 67), (rgb('#e0dcd0'), 53), (rgb('#3a9a6a'), 89)]
    for y in range(WALL, FLOOR_END + 1):
        for x in range(6, 522):
            if in_stairs(x, y):
                continue
            tx, ty = (x - 6) // tile_w, (y - WALL) // tile_h
            jx, jy = (x - 6) % tile_w, (y - WALL) % tile_h
            col = rgb('#2e3036')
            v = hsh(tx, ty, 77) % 5
            col = shade(col, 0.03 * v) if v < 3 else tint(col, 0.02 * (v - 2))
            lump = mc.noise(x, y, 11, 78)
            col = tint(col, 0.04 * lump) if lump > 0 else shade(col, -0.05 * lump)
            h = hsh(x, y, 79)
            for fc, n in flecks:
                if h % n == 0:
                    col = mix(col, fc, 0.55)
                    break
            if jx == 0 or jy == 0:
                col = rgb('#131418')                                                # the seam between tiles
            elif jx == 1 or jy == 1:
                col = tint(col, 0.08)                                               # its lit lip
            if y < WALL + 6:
                col = shade(col, 0.4 - 0.06 * (y - WALL))
            base.px(x, y, col)
    # the lifting platform: oak boards up the middle, thick black rubber either side, a steel edge round it all
    px0, py0, px1, py1 = PLATFORM
    oak = Mat('#b88a52', hi='#d8aa70', lo='#7a5a32', pat=mc.grain(85, depth=0.12))
    for y in range(py0, py1 + 1):
        for x in range(px0, px1 + 1):
            if x < px0 + 30 or x > px1 - 30:
                col = rgb('#34363c') if (x + y * 3) % 7 else rgb('#42444a')         # the rubber: a fine stipple
                if (x - px0) % 30 == 29 or (x - px0) == 0:
                    col = rgb('#16161a')
            else:
                col = oak.pat(x - px0, y - py0, oak.base, oak)
                if (y - py0) % 11 == 0:
                    col = shade(oak.base, 0.3)                                      # the joins between the boards
                elif (y - py0) % 11 == 1:
                    col = tint(col, 0.12)
                if hsh(x // 3, y // 2, 86) % 41 == 0:
                    col = mix(col, rgb('#f4f2ea'), 0.5)                             # chalk dust
            base.px(x, y, col)
    for x in range(px0 - 1, px1 + 2):
        base.px(x, py0 - 1, rgb('#9aa2ae')); base.px(x, py1 + 1, rgb('#4a505a')); base.px(x, py1 + 2, rgb('#0e0e12'))
    for y in range(py0 - 1, py1 + 2):
        base.px(px0 - 1, y, rgb('#8a929e')); base.px(px1 + 1, y, rgb('#4a505a'))
    # the turf strip along the front: green, its pile in streaks, white lines every so often
    tx0, ty0, tx1, ty1 = TURF
    for y in range(ty0, ty1 + 1):
        for x in range(tx0, tx1 + 1):
            col = rgb('#3a8a3e')
            if (x * 3 + y) % 5 == 0 or hsh(x, y, 87) % 6 == 0:
                col = shade(col, 0.16)
            elif hsh(x, y, 88) % 7 == 0:
                col = tint(col, 0.14)
            if (x - tx0) % 34 in (0, 1) and ty0 + 2 < y < ty1 - 1:
                col = rgb('#e8ece4') if (x - tx0) % 34 == 0 else rgb('#b8c0b0')
            if y in (ty0 + 2, ty1 - 2) and x > tx0 + 1:
                col = rgb('#e8ece4')
            if y == ty0:
                col = shade(col, 0.3)
            base.px(x, y, col)
    tl = '10 20 30 40'.split()
    for k, n in enumerate(tl):
        a.tiny(base, tx0 + 34 * (k + 1) + 3, ty0 + 4, n, rgb('#e8ece4'))

    # ── the back wall: the shell's blocks painted charcoal, an orange stripe, the joists dark over it ──
    for y in range(4, WALL):
        for x in range(6, 522):
            cur = base.get(x, y) or (128, 128, 128)
            lum = (cur[0] * 0.3 + cur[1] * 0.59 + cur[2] * 0.11) / 160.0
            if 16 <= y <= 31:
                lum = 0.9 + (0.1 if (x // 16 + (y - 4) // 8) % 2 else 0) if (y - 4) % 8 != 7 else 0.72    # (over where the pipes were)
            paint = rgb('#3a3e48')
            col = tuple(max(0, min(255, int(v * lum))) for v in paint)
            if 76 <= y <= 81:
                col = mix(col, rgb('#e8702a'), 0.85 if y not in (76, 81) else 0.6)
            elif y == 82:
                col = shade(col, 0.2)
            if y < 12:
                col = shade(col, 0.5 - 0.03 * (y - 4))
            if y >= WALL - 4:
                col = shade(col, 0.2 + 0.05 * (y - WALL + 4))
            base.px(x, y, col)
    base.rect(6, 4, 521, 5, rgb('#121318'))
    for x in range(14, 522, 32):
        base.rect(x, 4, x + 3, 7, rgb('#2a2018')); base.px(x, 4, rgb('#4a3a2a'))
    a.tiny(base, 50, 85, 'RERACK YOUR WEIGHTS', rgb('#c8c4b8'))
    # the strip lights, their glare on the wall under them
    for lx in LIGHTS:
        for y in range(10, 60):
            for x in range(lx - 50, lx + 51):
                if 6 <= x < 522 and base.get(x, y):
                    k = 0.22 * (1 - (y - 10) / 50) * (1 - abs(x - lx) / 51)
                    base.px(x, y, mix(base.get(x, y), rgb('#dceaf4'), k))
        mc.put(base, lambda c, lx=lx: a.strip_light(c, lx, 6, 58))
        mc.light(lx, 150, 110, 80, '#eef6ff', 0.12)
        mc.pool(lx, 168, 120, 84, '#c8dcf0', 0.2)
    # the warm corners: an old cage lamp over the stairs, and the light from the garage door at the far right
    def cage_lamp(c, x=40, y=60):
        c.rect(x - 1, y - 8, x + 1, y - 6, rgb('#2a2a30'))
        c.part(mc.rows(x - 4, y - 5, x + 4, y - 3), Mat('#3a3a40', hi='#6a6a72', lo='#1a1a1e'), hi='t', lo='b')
        art.disc(c, x, y + 1, 4, Mat('#ffd890', hi='#fff4d0', lo='#e8a040'), rim=False)
        for k in (-3, 0, 3):
            c.rect(x + k, y - 2, x + k, y + 5, rgb('#2a2a30'))
        c.rect(x - 4, y + 5, x + 4, y + 5, rgb('#2a2a30'))
    for y in range(36, 96):
        for x in range(6, 90):
            d = ((x - 40) / 46) ** 2 + ((y - 62) / 30) ** 2
            if d < 1 and base.get(x, y):
                base.px(x, y, mix(base.get(x, y), rgb('#ffb060'), 0.2 * (1 - d)))
    mc.put(base, cage_lamp)
    mc.light(40, 64, 50, 36, '#ffb868', 0.22)
    mc.light(60, 280, 90, 60, '#ffb060', 0.1)
    mc.light(500, 280, 80, 70, '#ffb868', 0.12)
    mc.pool(40, 300, 80, 40, '#ffb060', 0.08)
    mc.pool(500, 290, 70, 50, '#ffb868', 0.08)

    # ── on the wall ──
    mc.put(base, lambda c: a.pace_clock(c, CLOCK[0], CLOCK[1], CLOCK[2]))
    T['clock'] = list(CLOCK)
    bx, by, bw, bh = BOARD
    mc.put(base, lambda c: a.whiteboard(c, bx, by, bw, bh))
    T['board'] = [bx + 4, by + 21, bw - 8, bh - 28]
    T['boardHit'] = [bx, by, bw, bh + 2]
    T['posters'] = []
    for (x, y, w, h, kind) in POSTERS:
        mc.put(base, lambda c, x=x, y=y, w=w, h=h, kind=kind: a.poster(c, x, y, w, h, kind))
        T['posters'].append([x, y, w, h])
    mx0, my0, mx1, my1 = MIRROR
    glass_things = [('rack', 162, 22, 56), ('posts', 236, 42, 30), ('box', 286, 26, 14), ('bag', 254, 18, 40),
                    ('bench', 338, 34, 12), ('posts', 318, 6, 44)]
    mc.put(base, lambda c: a.mirror(c, mx0, my0, mx1, my1, LIGHTS, glass_things), edge=False)
    T['mirror'] = [mx0, my0, mx1 - mx0 + 1, my1 - my0 + 1]
    mc.put(base, lambda c: a.towel_rail(c, TOWEL[0], TOWEL[1], TOWEL[2]))
    fx, fy, fr = FAN
    mc.put(base, lambda c: a.fan_cage(c, fx, fy, fr))
    EXTRA['fan'] = a.fan_blades(fr - 2).a
    T['fan'] = [fx, fy, fr - 2]
    s0, sy, s1 = SHELF

    def shelf(c):
        c.part(mc.rows(s0, sy, s1, sy + 2), Mat('#7a5a38', hi='#a07a52', lo='#4a3420', pat=mc.grain(89, depth=0.1)), hi='t', lo='b', anchor=(0, 0))
        for bxx in (s0 + 6, s1 - 8):
            c.rect(bxx, sy + 3, bxx + 1, sy + 6, rgb('#2a2a30')); c.rect(bxx, sy + 6, bxx + 4, sy + 6, rgb('#2a2a30'))
        a.boombox(c, s0 + 6, sy - 16)
        c.rect(s0 + 52, sy - 7, s0 + 56, sy - 1, rgb('#e8e4dc')); c.rect(s0 + 52, sy - 7, s0 + 56, sy - 7, rgb('#3a8ad8'))    # a tub of protein
        c.rect(s0 + 52, sy - 4, s0 + 56, sy - 4, rgb('#3a8ad8'))
    mc.put(base, shelf)
    T['radio'] = [s0 + 4, sy - 22, 48, 22]
    mc.light(s0 + 26, sy - 8, 20, 10, '#ff5a3a', 0.04)

    # ── along the wall: dumbbells, kettlebells, the pull-up station, plyo boxes, the bench, the cooler, the scale ──
    mc.put(base, lambda c: a.dumbbell_rack(c, 46, 134, 128), shadow=True)
    mc.drop(46, 134, 129, 0.35, 3)
    mc.block(46, WALL, 134, 128)
    mc.put(base, lambda c: a.silly_dumbbell(c, 137, 128), shadow=True)
    mc.drop(137, 170, 129, 0.35, 2)
    mc.block(137, WALL, 170, 128)
    T['silly'] = [137, 110, 34, 19]
    bells = [(4, '#e86ab0'), (5, '#3a7ad8'), (6, '#f0c030'), (6, '#8a4ac8'), (7, '#2a9a4a'), (8, '#e88a2a'), (9, '#d83a2a')]

    def kettles(c):
        x = 178
        for r, col in bells:
            a.kettlebell(c, x + r, 127, r, col)
            x += 2 * r + 3
    mc.put(base, kettles, shadow=True)
    mc.block(176, WALL, 236, 127)
    pu0, pu1 = PULL[0] - 20, PULL[0] + 20
    mc.put(base, lambda c: a.pullup_station(c, pu0, pu1, 130, 70), shadow=True)
    mc.block(pu0 - 5, WALL, pu0 + 4, 130)
    mc.block(pu1 - 5, WALL, pu1 + 4, 130)
    mc.block(pu0 + 4, WALL, pu1 - 5, 118)
    L['seats'].append(dict(x=PULL[0], y=PULL[1], ax=PULL[0], ay=PULL[1] + 14, pose='stand', flip=False, face='down', hit=[pu0, 66, 40, 62]))
    T['pullup'] = dict(seat=len(L['seats']) - 1, bar=70)

    px_, pf = PLYO
    mc.put(base, lambda c: a.plyo_box(c, px_ + 30, pf, 18, 9, 5, '12'), shadow=True)
    mc.put(base, lambda c: a.plyo_box(c, px_, pf, 28, 16, 7, '24'), shadow=True)
    mc.drop(px_, px_ + 48, pf + 1, 0.3, 2)
    mc.block(px_, WALL, px_ + 48, pf)
    L['seats'].append(dict(x=px_ + 14, y=pf + 2, ax=px_ + 14, ay=pf + 14, pose='stand', flip=False, face='down', hit=[px_, pf - 24, 28, 26]))
    T['plyo'] = dict(seat=len(L['seats']) - 1, lift=pf + 2 - (pf - 16 - 7 + 3))

    w0, w1, wy = WALLBENCH
    mc.put(base, lambda c: a.wall_bench(c, w0, w1, wy), shadow=True)
    mc.drop(w0, w1, wy + 16, 0.3, 2)
    mc.block(w0, WALL, w1, wy + 15)
    T['wallBench'] = []
    for k in range(3):
        sx = w0 + 11 + k * 22
        L['seats'].append(dict(x=sx, y=wy + 16, ax=sx, ay=wy + 30, pose='front', flip=False, hit=[sx - 11, wy - 18, 22, 34]))
        T['wallBench'].append(len(L['seats']) - 1)

    cx_, cf = COOLER
    mc.put(base, lambda c: a.water_cooler(c, cx_, cf), shadow=True)
    mc.drop(cx_, cx_ + 22, cf + 1, 0.35, 2)
    mc.block(cx_, WALL, cx_ + 23, cf)
    L['spots'] = [['fridge', cx_, cf - 58, 24, 58]]
    sx_, sy_ = SCALE
    mc.put(base, lambda c: a.scale(c, sx_, sy_), shadow=True)
    T['scale'] = [sx_ - 2, sy_ - 4, 20, 16]
    mc.block(sx_, sy_, sx_ + 15, sy_ + 9)
    mc.put(base, lambda c: a.mat_basket(c, BASKET[0], BASKET[1]), shadow=True)
    mc.drop(BASKET[0], BASKET[0] + 28, BASKET[1] + 1, 0.3, 2)
    mc.block(BASKET[0], WALL, BASKET[0] + 28, BASKET[1])

    # ── the power rack, the bench in it, the chalk bowl ──
    R = RACK
    bench_x0, bench_x1, bench_top = BENCH
    hook = R['h'] - 30                                                                 # (the J-hooks are at the bar's rack height)

    def rack_back(c):
        # the far pair of uprights and the top beams between them, behind whoever lies on the bench
        for x in (R['back'], R['front']):
            a.rack_post(c, x, R['far'], R['far'] - R['h'])
        a.beam(c, R['back'], R['front'] + 4, R['far'] - R['h'], h=4)
        # storage horns on the back upright with plates on them, and bands hanging from the top
        for k, lb in enumerate((45, 45, 25)):
            a.plate_edge(c, R['back'] - 6 - k * 3, R['far'] - 30 - a.PLATE_R[lb], R['far'] - 30 + a.PLATE_R[lb], lb)
        c.rect(R['back'] - 14, R['far'] - 31, R['back'] - 1, R['far'] - 30, a.CHROME.base)
        for k, col in enumerate(('#d83a2a', '#2a9a4a', '#1a1a20')):
            bxx = R['back'] + 10 + k * 5
            for y in range(R['far'] - R['h'] + 4, R['far'] - R['h'] + 22 + k * 3):
                c.px(bxx, y, rgb(col)); c.px(bxx + 2, y, shade(rgb(col), 0.3))
            c.rect(bxx, R['far'] - R['h'] + 22 + k * 3, bxx + 2, R['far'] - R['h'] + 22 + k * 3, rgb(col))
        a.j_hook(c, R['front'], R['far'] - BAR['rack'])
        # the top beams running from the back of the rack to the front, either side (seen end on, a short way up)
        for x in (R['back'], R['front']):
            c.rect(x, R['far'] - R['h'], x + 4, R['far'] - R['h'] + 1, a.STEEL.hi)
    mc.put(base, rack_back, shadow=True)
    mc.put(base, lambda c: a.flat_bench(c, bench_x0, bench_x1, bench_top), shadow=True)
    mc.drop(bench_x0 - 4, bench_x1 + 4, bench_top + 20, 0.3, 2)

    def rack_front(c):
        for x in (R['back'], R['front']):
            a.rack_post(c, x, R['near'], R['near'] - R['h'])
        a.beam(c, R['back'], R['front'] + 4, R['near'] - R['h'], h=4)
        # the pull-up bar across the front, knurled
        c.rect(R['back'] + 4, R['near'] - R['h'] - 4, R['front'], R['near'] - R['h'] - 3, a.CHROME.base)
        c.rect(R['back'] + 4, R['near'] - R['h'] - 4, R['front'], R['near'] - R['h'] - 4, a.CHROME.hi)
        a.j_hook(c, R['front'], R['near'] - BAR['rack'])
        # the safety arms, low, running back toward the far uprights
        for x in (R['back'], R['front']):
            c.rect(x + 1, R['near'] - 16, x + 3, R['near'] - 14, rgb('#e8b020'))
        # the rack's feet joined along the floor
        c.rect(R['back'], R['near'] - 2, R['front'] + 4, R['near'] - 1, a.STEEL.lo)
    mc.put_over(rack_front, R['near'] + 1, shadow=True)
    mc.block(R['back'] - 16, R['far'] - 6, R['front'] + 6, R['near'])
    T['rackFront'] = R['near'] + 1

    ckx, ckf = 182, 166
    mc.put(base, lambda c: a.chalk_bowl(c, ckx, ckf), shadow=True)
    mc.block(ckx - 8, ckf - 10, ckx + 8, ckf)
    T['chalk'] = [ckx - 10, ckf - 30, 20, 32]
    mc.put(base, lambda c: a.plate_tree(c, 186, 214, [(0, 45, 45), (14, 25, 35), (28, 10, 25)]), shadow=True)
    mc.block(174, 186, 198, 214)

    # the bench press: whoever lies on the bench, and their spotter at its head (both only the game's: no hit)
    L['seats'].append(dict(x=LIFTER[0], y=LIFTER[1], ax=LIFTER[0], ay=R['near'] + 12, pose='stand', flip=False, face='right', only=True, hit=[LIFTER[0], LIFTER[1], 0, 0]))
    lift_seat = len(L['seats']) - 1
    L['seats'].append(dict(x=SPOTTER[0], y=SPOTTER[1], ax=SPOTTER[0], ay=R['near'] + 12, pose='stand', flip=False, face='right', only=True, hit=[SPOTTER[0], SPOTTER[1], 0, 0]))
    T['bench'] = dict(seat=lift_seat, spot=len(L['seats']) - 1, lifter=list(LIFTER), bar=BAR, box=[bench_x0 - 4, R['far'] - R['h'], bench_x1 - bench_x0 + 8, R['near'] - R['far'] + R['h']],
                      spotBox=[R['back'] - 4, R['near'] - 50, 20, 52])

    # ── the heavy bag's stand, the speed bag's board ──
    S = STAND
    mc.put(base, lambda c: a.bag_stand(c, S['x0'], S['x1'], S['foot'], S['back'], S['top']), shadow=True)
    mc.put(base, lambda c: a.speed_board(c, SPEED[0], SPEED[1]))
    mc.drop(S['x0'] - 4, S['x1'] + 4, S['foot'] + 1, 0.3, 2)
    for y in range(S['foot'] - 14, S['foot'] - 2):                                     # the bag's shadow on the floor under it
        for x in range(HANG[0] - 14, HANG[0] + 15):
            d = ((x - HANG[0]) / 14) ** 2 + ((y - S['foot'] + 8) / 6) ** 2
            if d < 1:
                base.px(x, y, shade(base.get(x, y), 0.3 * (1 - d)))
    mc.block(S['x0'] - 4, S['back'] - 2, S['x1'] + 6, S['foot'])
    bag = a.heavy_bag()
    EXTRA['bag'] = bag.a
    spd = a.speed_bag()
    EXTRA['speedbag'] = spd.a
    L['seats'].append(dict(x=BOXER[0], y=BOXER[1], ax=BOXER[0] + 2, ay=S['foot'] + 12, pose='stand', flip=False, face='left', only=True, hit=[BOXER[0], BOXER[1], 0, 0]))
    T['bag'] = dict(seat=len(L['seats']) - 1, hang=list(HANG), size=[bag.w, bag.h], box=[HANG[0] - 14, HANG[1] - 4, 28, 84])
    T['speed'] = dict(at=[SPEED[0] + 10, SPEED[1] + 5], size=[spd.w, spd.h], box=[SPEED[0] - 2, SPEED[1] - 4, 26, 26])

    # ── the treadmill (the near handrail in front of the runner) ──
    D = TREAD
    mc.put(base, lambda c: a.treadmill(c, D['x0'], D['x1'], D['top'], D['bot']), shadow=True)
    mc.drop(D['x0'], D['x1'], D['bot'] + 5, 0.35, 3)
    mc.put_over(lambda c: a.treadmill_near_rail(c, D['x0'], D['top'], D['bot']), D['bot'] + 2)
    mc.block(D['x0'] - 6, D['top'] - 6, D['x1'] + 1, D['bot'])
    L['seats'].append(dict(x=RUNNER[0], y=RUNNER[1], ax=RUNNER[0], ay=D['bot'] + 14, pose='stand', flip=False, face='left', only=True, hit=[RUNNER[0], RUNNER[1], 0, 0]))
    T['tread'] = dict(seat=len(L['seats']) - 1, belt=[D['x0'] + 16, D['top'] + 4, D['x1'] - D['x0'] - 17, D['bot'] - D['top'] - 13],
                      front=BELT[0], back=BELT[1], off=list(THROWN), screen=[D['x0'] - 4, D['top'] - 39, 23, 8],
                      box=[D['x0'] - 6, D['top'] - 44, D['x1'] - D['x0'] + 8, D['bot'] - D['top'] + 46])

    # ── the rower, the spin bike, the mats and the roller, the sled on the turf ──
    W = ROWER
    mc.put(base, lambda c: a.rower(c, W['x0'], W['x1'], W['foot']), shadow=True)
    rsx = W['x0'] + 26
    mc.put(base, lambda c: a.rower_seat(c, rsx, W['foot'] - 13), shadow=True)
    mc.drop(W['x0'], W['x1'], W['foot'] + 1, 0.3, 2)
    mc.block(W['x0'] - 2, W['foot'] - 20, W['x1'], W['foot'])
    L['seats'].append(dict(x=rsx, y=W['foot'], ax=rsx - 4, ay=W['foot'] + 14, pose='side', flip=True, hit=[W['x0'], W['foot'] - 40, W['x1'] - W['x0'], 42]))
    T['rower'] = dict(seat=len(L['seats']) - 1)
    bkx, bkf = BIKE
    mc.put(base, lambda c: a.spin_bike(c, bkx, bkf), shadow=True)
    mc.drop(bkx, bkx + 36, bkf + 1, 0.3, 2)
    mc.block(bkx - 2, bkf - 22, bkx + 38, bkf)
    L['seats'].append(dict(x=bkx + 10, y=bkf, ax=bkx + 6, ay=bkf + 14, pose='side', flip=True, hit=[bkx, bkf - 44, 38, 46]))
    T['bike'] = dict(seat=len(L['seats']) - 1, crank=[bkx + 18, bkf - 11], lift=17)
    T['mats'] = []
    for (x0, y0, x1, y1, col, rl) in MATS:
        mc.put(base, lambda c, x0=x0, y0=y0, x1=x1, y1=y1, col=col, rl=rl: a.yoga_mat(c, x0, y0, x1, y1, col, rl), edge=False)
        mc.block(x0 + 6, y0, x1 - 6, y1)
        L['seats'].append(dict(x=(x0 + x1 - rl) // 2 + 2, y=y1 + 1, ax=(x0 + x1) // 2, ay=y1 + 10, pose='stand', flip=False, face='down', hit=[x0, y0 - 6, x1 - x0, y1 - y0 + 8]))
        T['mats'].append(len(L['seats']) - 1)
    mc.put(base, lambda c: a.foam_roller(c, 266, 288, 306), shadow=True)
    mc.block(266, 306, 289, 312)

    def sled(c, x=478, foot=318):
        """A push sled on the turf: a steel sled with two tall uprights to push on, plates on its peg."""
        c.part(mc.rows(x, foot - 4, x + 30, foot), a.STEEL, hi='t', lo='b')
        c.rect(x - 2, foot - 1, x + 32, foot, rgb('#9aa2ae'))
        for ux in (x + 4, x + 22):
            a.post(c, ux, foot - 34, foot - 4, holes=False)
            c.rect(ux - 1, foot - 34, ux + 4, foot - 33, rgb('#1a1a1e'))
        c.rect(x + 13, foot - 12, x + 15, foot - 4, a.CHROME.base)
        a.plate(c, x + 14, foot - 10, 45)
    mc.put(base, sled, shadow=True)
    mc.block(474, 284, 512, 318)
    mc.put(base, lambda c: a.gym_bag(c, 446, 292), shadow=True)
    mc.block(446, 280, 480, 292)

    # the bike's near crank and pedal, drawn over the rider's legs
    def crank(c):
        cx, cy = bkx + 18, bkf - 11
        c.rect(cx - 1, cy - 1, cx + 1, cy + 1, rgb('#9aa2ae'))
        a.line(c, cx, cy, cx + 4, cy + 5, rgb('#3a3c44'))
        c.rect(cx + 2, cy + 5, cx + 7, cy + 6, rgb('#1a1a20')); c.rect(cx + 2, cy + 5, cx + 7, cy + 5, rgb('#5a5a64'))
    mc.put_over(crank, bkf + 1)

    # ── the floor's mark in the middle, the ropes on the turf, the med balls, the incline bench, the fan on its stand ──
    mc.put(base, lambda c: a.floor_logo(c, 326, 246, 36, 16, base.get), edge=False)
    mc.put(base, lambda c: a.battle_ropes(c, 356, 446, 311, 319), edge=False)
    mc.block(350, 306, 360, 322)
    mc.put(base, lambda c: a.med_ball_rack(c, 296, 324), shadow=True)
    mc.drop(296, 356, 325, 0.3, 2)
    mc.block(294, 294, 360, 324)
    ibx, ibf = 342, 186
    mc.put(base, lambda c: a.incline_bench(c, ibx, ibf), shadow=True)
    mc.drop(ibx - 4, ibx + 32, ibf + 1, 0.3, 2)
    mc.block(ibx - 4, ibf - 16, ibx + 32, ibf)
    L['seats'].append(dict(x=ibx + 8, y=ibf, ax=ibx - 12, ay=ibf + 8, pose='side', flip=False, hit=[ibx - 2, ibf - 34, 34, 36]))
    T['incline'] = len(L['seats']) - 1

    def floor_bells(c):
        a.dumbbell(c, ibx + 4, ibf + 3, 4, 6, 6, 'hex')
        a.dumbbell(c, ibx + 24, ibf + 1, 4, 6, 6, 'hex')
    mc.put(base, floor_bells, shadow=True)
    mc.block(ibx + 2, ibf, ibx + 46, ibf + 9)
    mc.put(base, lambda c: a.pedestal_fan(c, 498, 180), shadow=True)
    mc.block(490, 168, 506, 180)
    mc.put(base, lambda c: a.leaning_plates(c, 214, 128), shadow=True)

    # ── where to stand about ──
    L['stands'] += [dict(x=60, y=246, face='right'), dict(x=212, y=236, face='up'), dict(x=380, y=226, face='left'),
                    dict(x=420, y=250, face='up'), dict(x=200, y=140, face='up'), dict(x=470, y=226, face='left'),
                    dict(x=330, y=150, face='left'), dict(x=410, y=300, face='left')]
    # the bar on the rack, as the page draws it: its shaft (running from the far end down to the near end, a little
    # aslant so it reads as a barbell), and the plates on it seen nearly edge on, one to a 12 x 24 cell: 45, 35, 25, 10, 5
    # (each 10 dots wide with an empty dot either side: shown zoomed, a plate never picks up the edge of the one next to it)
    def outlined(a):
        """The dark outline round a picture, without it wrapping round from one edge to the other (outline rolls the
        picture a dot each way: the bar, touching its top and bottom edges, had its outline come out in the opposite
        corners, dark dots on the floor by the near plate): drawn on a copy with a blank dot all round, then cut back."""
        return mc.outline(np.pad(a, ((1, 1), (1, 1), (0, 0))))[1:-1, 1:-1]
    sh = mc.Cv(16, 37)
    for k in range(37):
        t = k / 36
        x = 1 + round(12 * t)
        sleeve = t < 0.2 or t > 0.8
        c0, c1 = (a.CHROME.hi, a.CHROME.lo) if sleeve else ((rgb('#d8dee6'), rgb('#7a828e')) if k % 3 else (rgb('#aab2bc'), rgb('#5a626e')))
        sh.px(x, k, c0); sh.px(x + 1, k, c1)
        if sleeve:
            sh.px(x + 2, k, shade(a.CHROME.lo, 0.2))
    for t in (0.2, 0.8):
        k = round(36 * t); x = 1 + round(12 * t)
        sh.rect(x - 1, k - 1, x + 3, k, rgb('#3a3e46')); sh.rect(x - 1, k - 1, x + 3, k - 1, rgb('#9aa2ae'))
    EXTRA['shaft'] = outlined(sh.a)
    ps = mc.Cv(12 * 5, 24)
    for k_, lb in enumerate((45, 35, 25, 10, 5)):
        r = a.PLATE_R[lb]; col = rgb(a.PLATE_COLS[lb]); cx = 12 * k_ + 6
        for y in range(12 - r, 13 + r):
            for x in range(cx - 3, cx + 4):
                if ((x - cx) / 3.2) ** 2 + ((y - 12) / (r + 0.5)) ** 2 <= 1:
                    ps.px(x, y, tint(col, 0.35) if x < cx - 1 else shade(col, 0.4) if x > cx + 1 else col)
        ps.rect(cx, 11, cx, 13, a.CHROME.hi)
    EXTRA['plates'] = outlined(ps.a)
    T['sheets'] = dict(fan=(fr - 2) * 2 + 1, shaft=[16, 37], plates=[12, 24])
