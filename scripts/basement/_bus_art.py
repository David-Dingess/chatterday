"""The bus: what every stop on its route shares (a file starting with _ is not a fit-out: the basement script skips it).

Out of the house's front door is the front yard (scripts/basement/street.py, the fit-out 'street'), and at its kerb the
bus stop. The bus goes to every outdoor scene that says it is on the route. Such a scene:

    import importlib.util as _iu, os as _os
    _s = _iu.spec_from_file_location('bus_art', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_bus_art.py'))
    bus = _iu.module_from_spec(_s); _s.loader.exec_module(bus)

    STOP = (40, 300)                        # the foot of its own bus stop's pole, somewhere at the edge of the scene
    EXIT = bus.exit_at(*STOP)               # its way out IS that stop: the box to click, and where riders stand beside it
    ...
    def draw(mc, L):
        ...
        bus.route(L)                        # on the route (things.bus), and home is the front yard's stop (things.back)
        sign = bus.stop(mc)                 # the pole and its sign: stand it with its foot at STOP, in front of whoever
        put(at(sign, *STOP), over=STOP[1])  # walks behind it, and block its foot (mc.block(x - 2, y - 2, x + 2, y))

The page does the rest (client/src/components/Clubhouse.tsx): a click on the stop opens the bus's menu (home, or any
other stop), whoever leaves is seen walking to the stop, and whoever arrives is stood at EXIT's foot.

Each function here returns a canvas of its own (mc.Cv), drawn in the house style: lit from the top left, a lit edge and
a shaded one on every part, the outline put on when it is placed."""
import math

HOME = 'street'
HOME_STOP = (456, 206)                           # where riders stand at the front yard's stop, on the near pavement
HOME_POLE = (474, 203)                           # the foot of that stop's pole
SAY = 'The bus stop: home, or on to somewhere else'


def exit_at(x, y, side='right', face='down'):
    """The way out of a scene whose bus stop's pole has its foot at (x, y): the box a click on the stop means (the pole
    and its sign), and where riders stand, beside it (on the `side` given: 'left' or 'right' of the pole)."""
    dx = 16 if side == 'right' else -16
    return dict(rect=[x - 9, y - 44, 18, 46], foot=dict(x=x + dx, y=y + 2), face=face)


def route(L):
    """Puts a scene on the bus route: things.bus, and its way home (the front yard's stop)."""
    L['things']['bus'] = True
    L['things']['back'] = dict(to=HOME, foot=dict(x=HOME_STOP[0], y=HOME_STOP[1]), face='down', say=SAY)


def stop(mc):
    """A bus stop: a galvanised pole in a yellow-banded foot, a blue plate at the top with a white bus on it, and a
    small white timetable in a frame lower down. 15 wide, 46 tall; its foot is the middle of its bottom row."""
    rgb, Mat, Cv, rows = mc.rgb, mc.Mat, mc.Cv, mc.rows
    c = Cv(15, 46)
    steel = Mat('#a8adb4', hi='#dfe3e8', lo='#5f646b')
    c.part(rows(6, 12, 8, 45), steel, hi='l', lo='r')
    c.rect(6, 40, 8, 41, rgb('#f2c230')); c.rect(6, 42, 8, 43, rgb('#22222a'))      # the band at its foot
    c.rect(5, 44, 9, 45, rgb('#6a6e76')); c.rect(5, 44, 9, 44, rgb('#9a9ea6'))      # its base plate
    blue = Mat('#2f62d8', hi='#6a96f6', lo='#1b3c94')
    c.part([(0, 2, 12), (13, 2, 12)] + rows(1, 1, 13, 12), blue, hi='tl', lo='rb')    # the plate
    w, k, y0 = rgb('#f4f6f9'), rgb('#1b3c94'), 3
    c.rect(3, y0, 11, y0 + 5, w)                                                       # the bus on it: body,
    c.rect(4, y0 + 1, 6, y0 + 2, k); c.rect(8, y0 + 1, 10, y0 + 2, k)                # two windows,
    c.px(4, y0 + 6, w); c.px(5, y0 + 6, k); c.px(9, y0 + 6, k); c.px(10, y0 + 6, w)  # wheels
    c.px(3, y0, blue.base); c.px(11, y0, blue.base)
    c.rect(3, y0 + 8, 11, y0 + 8, rgb('#ffd84a'))                                     # a yellow line under it
    frame = Mat('#3a3d50', hi='#5a5e78', lo='#22222a')
    c.part(rows(3, 20, 11, 31), frame, hi='tl', lo='rb')                             # the timetable, in its frame
    c.rect(4, 21, 10, 30, rgb('#f4f1e6'))
    for y in range(22, 30, 2):
        c.rect(5, y, 9 - (y // 2) % 2, y, rgb('#8a8a92'))
    c.px(5, 22, rgb('#c23b3b'))
    return c


def shelter(mc):
    """The front yard's bus shelter, seen from the front and a little above: two steel posts on base plates, a tinted
    glass back (a sheen across it, its frame and the joints between its panes) with the route map behind a frame, a
    curved roof whose top we see, lit along its front edge, with a light under it, and a slatted wooden bench on steel
    legs. 66 wide, 64 tall (its roof about one and a half people high); its foot is the middle of its bottom row. Returns
    it and where the bench's seat is, from its top-left corner (for whoever sits waiting)."""
    rgb, Mat, Cv, rows, mix = mc.rgb, mc.Mat, mc.Cv, mc.rows, mc.mix
    c = Cv(66, 64)
    steel = Mat('#7f848b', hi='#c3c7cc', lo='#4a4e56')
    glass, sheen, deep = rgb('#9fc4d8'), rgb('#d6ecf6'), rgb('#7aa4bc')
    for y in range(13, 54):                                                           # the glass back, in three panes
        for x in range(5, 61):
            col = glass if (x + y) % 2 or y % 3 else mix(glass, deep, 0.5)
            if y > 46:
                col = mix(col, deep, 0.5)                                             # (the pavement's shade low on it)
            if (x - y) % 23 in (0, 1, 2) and 16 < y < 46:
                col = sheen                                                           # a sheen across it
            if x in (23, 42):
                col = steel.lo if x == 42 else steel.base                             # the joints between the panes
            c.px(x, y, col)
    c.rect(5, 13, 60, 13, steel.lo)                                                   # the frame along its top and foot
    c.rect(5, 53, 60, 53, steel.base)
    c.part(rows(25, 18, 40, 36), Mat('#4a4e56', hi='#8a8e96', lo='#2a2c32'), hi='tl', lo='rb')   # the route map's frame
    c.part(rows(26, 19, 39, 35), Mat('#f4f1e6', hi='#ffffff', lo='#bdb9ab'), hi='tl', lo='rb')    # and the map
    for i, col in enumerate(('#c23b3b', '#2f62d8', '#3f8a3c', '#e8a020')):
        for x in range(27, 39):
            c.px(x, 22 + i * 3 + (1 if (x + i) % 5 == 0 else 0), rgb(col))
        c.px(28 + i * 3, 22 + i * 3, rgb('#22222a'))
    c.rect(27, 33, 33, 33, rgb('#8a8a92')); c.px(36, 33, rgb('#c23b3b'))              # its timetable lines
    roof = Mat('#3a5a8a', hi='#6a8ac0', lo='#22385a')
    # the roof: its top seen from above (lit toward the front edge), then its front edge, curving down to the posts
    c.part([(0, 6, 59), (1, 3, 62), (2, 2, 63), (3, 1, 64), (4, 0, 65), (5, 0, 65), (6, 0, 65)], Mat('#4a6a9a', hi='#7a9ad0', lo='#3a5a8a'), hi='t', lo='')
    for x in range(4, 62, 6):
        c.px(x, 3, rgb('#5a7aaa'))                                                    # its ribs
    c.part([(7, 0, 65), (8, 0, 65), (9, 1, 64), (10, 2, 63), (11, 3, 62)], roof, hi='t', lo='b')
    c.rect(2, 7, 50, 7, rgb('#9ab8e0'))                                               # the light along its front edge
    c.rect(26, 12, 39, 12, rgb('#fff6d8')); c.rect(26, 11, 39, 11, rgb('#c8ccd2'))   # the strip light under it
    for x in (2, 61):                                                                 # the posts, on their plates
        c.part(rows(x, 11, x + 2, 62), steel, hi='l', lo='r')
        c.rect(x - 1, 62, x + 3, 63, steel.lo); c.rect(x - 1, 62, x + 3, 62, steel.base)
    wood = Mat('#a37747', hi='#c79a66', lo='#6f4d2c')
    c.part(rows(8, 38, 57, 40), wood, hi='t', lo='b')                                 # the bench: its back rail,
    c.part(rows(8, 44, 57, 48), wood, hi='t', lo='b')                                 # its seat, in slats,
    for x in range(14, 57, 8):
        c.rect(x, 44, x, 48, wood.lo)
    c.rect(8, 49, 57, 49, mix(wood.lo, rgb('#202028'), 0.5))                          # (its shadow under the front)
    for x in (11, 53):                                                                # and its legs
        c.rect(x, 41, x + 1, 43, steel.lo)
        c.rect(x, 50, x + 1, 62, steel.lo); c.px(x, 50, steel.hi)
    return c, (33, 48)


def _inside(pts, x, y):
    px, py, hit = x + 0.5, y + 0.5, False
    for i in range(len(pts)):
        (x0, y0), (x1, y1) = pts[i], pts[i - 1]
        if (y0 > py) != (y1 > py) and px < x0 + (py - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


BUS_W, BUS_H = 150, 72
DOOR = (21, 17, 14, 41)                          # the bus's front doors, from its top-left corner: x, y, width, height
LAMP = 51                                        # the row its headlight is on


def bus(mc, body='#e9e4d8', band='#2f62d8'):
    """The bus itself, side on, its nose to the left, seen as everything here is: from the side and a little above. A
    cream city bus with a blue band along its skirt, at the size of the people who ride it (a person stands to about
    two thirds of its side): the strip of its roof we see from above, the air conditioning on it, the light along the
    roof's edge, a raked windscreen round the nose, the folding doors (DOOR), a row of tinted windows in their frames,
    the lit destination board (the 42, home), the panels' seams and rivets and a sheen down them, the shadow along the
    sill, the engine grille, two wheels in their arches, the lamps (the headlight on row LAMP), the bumpers, a mirror.
    BUS_W x BUS_H; the road is its bottom row. The page drives it."""
    rgb, Mat, Cv, rows, mix, shade, tint, ellipse = mc.rgb, mc.Mat, mc.Cv, mc.rows, mc.mix, mc.shade, mc.tint, mc.ellipse
    c = Cv(BUS_W - 2, BUS_H - 2)
    D = 6                                                                             # (the side, below the roof's strip)
    cream = Mat(body, hi=tint(rgb(body), 0.6), lo=shade(rgb(body), 0.28))
    blue = Mat(band, hi=tint(rgb(band), 0.3), lo=shade(rgb(band), 0.35))
    glass = [rgb(x) for x in ('#1e2a3a', '#2e3e52', '#4a6482', '#9ab8d4')]
    side = [(2, 52 + D), (2, 14 + D), (5, 6 + D), (10, 4 + D), (145, 4 + D), (147, 7 + D), (147, 53 + D), (144, 55 + D), (4, 55 + D)]
    # the roof, seen from above: a strip, lit toward the front, the far edge darker
    for y in range(0, D + 4):
        for x in range(max(2, 10 - y), 146 + min(1, y // 4)):
            u = (x - 2) / 145
            col = mix(cream.hi, cream.base, 0.25 + 0.55 * u) if y > 0 else cream.lo
            if y == D + 3:
                col = tint(cream.hi, 0.25)                                            # the roof's edge, catching the light
            elif y == D + 2:
                col = mix(col, cream.lo, 0.25)
            c.px(x, y, col)
    dots = {(x, y) for y in range(D + 4, 56 + D) for x in range(0, 148) if _inside(side, x, y)}
    for (x, y) in dots:                                                               # the side
        t = (y - D - 4) / 52
        col = mix(cream.base, cream.lo, max(0, t - 0.55) * 1.4)
        if (x - y // 2) % 37 in (0, 1, 2) and y < 38 + D:
            col = mix(col, cream.hi, 0.45)                                            # a sheen down the panels
        if (x + 1, y) not in dots:
            col = cream.lo
        elif (x - 1, y) not in dots:
            col = cream.hi
        c.px(x, y, col)
    for y in range(40 + D, 56 + D):                                                   # the band along the skirt
        for x in range(2, 148):
            if (x, y) in dots:
                col = blue.hi if y == 40 + D else blue.lo if y >= 53 + D else blue.base
                if y > 48 + D and y < 53 + D:
                    col = mix(blue.base, blue.lo, 0.5)
                c.px(x, y, col)
    c.rect(3, 39 + D, 146, 39 + D, rgb('#f2c230'))                                    # a yellow pinstripe over it
    for x in range(40, 146, 25):                                                      # the panels' seams and rivets
        c.rect(x, 34 + D, x, 52 + D, cream.lo if x < 132 else blue.lo)
        for y in range(36 + D, 52 + D, 4):
            c.px(x + 2, y, cream.hi if y < 40 + D else blue.hi)
    c.part(rows(46, 0, 96, 3), Mat('#c3c7cc', hi='#eef0f3', lo='#7f848b'), hi='t', lo='rb')   # the air conditioning, on the roof
    for x in range(49, 94, 5):
        c.px(x, 1, rgb('#5f646b')); c.px(x, 2, rgb('#7f848b'))
    c.rect(46, 4, 96, 4, shade(cream.base, 0.2))                                      # (its shadow on the roof)

    def pane(pts, dark=False):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            for x in range(int(min(xs)), int(max(xs)) + 1):
                if _inside(pts, x, y):
                    k = 1 if dark else 2
                    if (x - y) % 11 in (0, 1) and not dark:
                        k = 3
                    if y >= max(ys) - 1 or y == min(ys):
                        k = 0
                    c.px(x, y, glass[k])
    pane([(3, 14 + D), (6, 7 + D), (14, 7 + D), (15, 36 + D), (3, 36 + D)])          # the windscreen
    c.rect(19, 9 + D, 35, 52 + D, rgb('#22262e'))                                     # the doors: two leaves of glass
    for x0 in (20, 28):
        pane([(x0, 10 + D), (x0 + 6, 10 + D), (x0 + 6, 50 + D), (x0, 50 + D)])
        c.rect(x0, 30 + D, x0 + 6, 30 + D, rgb('#5a5e68'))
    c.rect(27, 9 + D, 27, 52 + D, rgb('#101216'))
    c.rect(38, 8 + D, 92, 12 + D, rgb('#141418'))                                     # the destination board
    amber = rgb('#ffb22e')
    for x, y in ((41, 9), (41, 10), (41, 11), (42, 11), (43, 9), (43, 10), (43, 11), (43, 12), (45, 9), (46, 9), (47, 10), (46, 11), (45, 12), (46, 12), (47, 12)):
        c.px(x, y + D, amber)                                                         # 42
    for x in range(51, 90):
        if (x * 7) % 5 < 3 and x % 6 != 0:
            c.px(x, 10 + D, amber)
    for x0 in range(39, 140, 20):                                                     # the windows, framed
        x1 = min(x0 + 16, 141)
        c.rect(x0 - 1, 14 + D, x1 + 1, 14 + D, cream.lo)
        pane([(x0, 15 + D), (x1, 15 + D), (x1, 32 + D), (x0, 32 + D)])
        c.rect(x0 - 1, 33 + D, x1 + 1, 33 + D, cream.hi)                              # the sill under each, lit
        c.rect(x0 - 1, 34 + D, x1 + 1, 34 + D, shade(cream.base, 0.18))
    for x in range(132, 145, 2):                                                      # the engine grille
        c.rect(x, 42 + D, x, 50 + D, blue.lo)
    c.rect(4, 55 + D, 143, 55 + D, rgb('#141418'))                                    # the shadow along the sill
    c.rect(1, 44 + D, 3, 47 + D, rgb('#fff6c8')); c.px(1, 45 + D, rgb('#ffffff'))    # the headlight
    c.rect(145, 42 + D, 147, 47 + D, rgb('#e5484d')); c.px(146, 43 + D, rgb('#ffb0a0'))   # the tail light
    c.rect(0, 52 + D, 7, 55 + D, rgb('#4a4e56')); c.rect(0, 52 + D, 7, 52 + D, rgb('#8a8e96'))      # the bumpers
    c.rect(141, 52 + D, 147, 55 + D, rgb('#4a4e56')); c.rect(141, 52 + D, 147, 52 + D, rgb('#8a8e96'))
    for x in range(0, 5):                                                             # the wing mirror on its arm
        c.px(x, 22 + D, rgb('#22222a'))
    c.rect(0, 22 + D, 1, 27 + D, rgb('#22222a')); c.px(0, 23 + D, rgb('#5a5e68'))
    for cx in (33, 116):                                                              # the wheels, in their arches
        cy, r = 55 + D, 8
        for y, x0, x1 in ellipse(cx, cy, r + 1.6, r + 1.6):
            if y <= cy:
                for x in range(x0, x1 + 1):
                    c.px(x, y, rgb('#121216'))
        c.part(ellipse(cx, cy, r, r), Mat('#26262c', hi='#4e4e58', lo='#101014'), hi='t', lo='b')
        c.part(ellipse(cx, cy, r * 0.5, r * 0.5), Mat('#b8bdc4', hi='#eef0f3', lo='#6a6e76'), hi='tl', lo='rb')
        c.px(cx, cy, rgb('#4a4e58'))
        for a in range(0, 360, 72):
            c.px(round(cx + r * 0.32 * math.cos(math.radians(a))), round(cy + r * 0.32 * math.sin(math.radians(a))), rgb('#8a8e96'))
    out = Cv(BUS_W, BUS_H)                                                            # (a dot in all round, for the outline)
    out.paste(c, 1, 1)
    return out
