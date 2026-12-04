"""The library: the basement fitted out as an old wood-panelled library.

The back wall is bookshelves from floor to ceiling in three cases (hundreds of spines in every colour and thickness,
some leaning, gaps, stacks lying flat, a marble bust, a skull, a ship in a bottle, an owl, an hourglass), a rolling
ladder on a brass rail along the left-hand case (the page draws it where it last rolled to), and in the middle a big
stone fireplace: an arched opening (the page lights the fire in it), a stone mantel with a bracket clock, candlesticks
and a pair of china dogs, and a portrait over it under a brass picture light. On the left a tall leaded window with
velvet curtains and a window seat under it (the page shows the real hour's sky in it, and the weather); in the corner
a palm in a blue-and-white pot and a brass floor lamp. On the right, between the cases, a grandfather clock (the page
swings its pendulum and sets its hands to the real time); the last bay of the middle case is a secret door (the page
swings it open on the reading nook behind it).

On the floor, dark oak parquet laid in chevrons and three Persian rugs: by the fire a pair of wingback chairs, a
footstool and the cat asleep on a cushion; in the middle the chess table with its two chairs (the page draws the
position on its board) and the brass plaque of the standings on its stand; down the left the long reading table with
green banker's lamps, chairs either side; on the right the card catalogue, a reading chair under a standing lamp, the
globe on its stand (the page turns it) and the drinks trolley with the decanter. A lectern with the great dictionary,
and books stacked on the floor here and there.

The chess, the books, the secret door, the globe and the ladder are client/src/basement/library.tsx and
server/basement/library.ts."""
import importlib.util
import math
import os

import numpy as np

_s = importlib.util.spec_from_file_location('library_art', os.path.join(os.path.dirname(os.path.abspath(__file__)), '_library_art.py'))
art = importlib.util.module_from_spec(_s)
_s.loader.exec_module(art)

TITLE = 'The library'
BLURB = 'A fire, deep chairs, and a chess table'
ORDER = 60
VIGNETTE = 0.44

ROWS = [(12, 22), (25, 35), (38, 48), (51, 61), (64, 74)]   # each shelf's inside: the underside of the one over it, and the one it stands on
CASES = [(114, [114, 174, 234]), (328, [328, 370, 412, 450]), (482, [482, 518])]   # each case: its uprights (each 3 wide)
WINDOW = (62, 14, 40, 68)          # the glass: x, y, width, height (its top a round arch)
FIREBOX = (260, 63, 45, 32)        # the fire's opening: x, y, width, height (its top a flat arch)
DOOR = (415, 12, 35, 84)           # the secret door: the last bay of the middle case
SECRET = (400, 38)                 # the book that sits proud of the others: its left, and the top of its shelf
RAIL = (116, 216, 27)              # the ladder's rail: the ladder's left edge from, to; the rail's height
CLOCK = (455, 478)                 # the grandfather clock: its sides
DIAL = (466.5, 40, 7)
PIVOT = (466.5, 55)
GLASS = (462, 57, 10, 28)
CHESS = (258, 302, 196)            # the chess table: left, right, the top's far edge
BOARD = (264, 198, 32, 16)
GLOBE = (414, 226)                 # the globe sheet's top left


def draw(mc, L):
    rgb, mix, shade, tint, Mat, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.base
    WALL, FLOOR_END, W = mc.WALL, mc.FLOOR_END, mc.W
    hsh, noise = mc.hsh, mc.noise
    art.setup(mc)
    T = L['things']
    b = base
    oak, doak, brass, iron = art.OAK, art.DARK_OAK, art.BRASS, art.IRON

    def side_chair(ax, y, faces_right, mat, frame=None, nails='#e2c36a'):
        """An armchair seen from the side, 24 wide and 30 tall, its sitter in it side on (as mc.side_chair, but with only
        the lowest dots of its near side drawn in front of them: the side panel under the cushion's front, its nails and
        legs. The back, the seat, the near arm and the top of the side stay behind, so the sitter's head, shoulders, chest
        and lap show over the arm, sat in the chair rather than buried in it)."""
        frame = frame or Mat('#3a2214', hi='#5a3620', lo='#24140a')
        bx = ax if faces_right else ax + 17
        sx0, sx1 = ax + 7, ax + 16
        sheen = tint(mat.hi, 0.3)
        deep = shade(mat.lo, 0.4)
        wv = mc.weave(11, 0.05)

        def behind(c):
            c.part([(y - 2, bx + 1, bx + 4), (y - 1, bx, bx + 5)] + mc.rows(bx, y, bx + 6, y + 24), Mat(mat.base, hi=mat.hi, lo=mat.lo, pat=wv), hi='tl', lo='rb', anchor=(0, 0))
            for by in (y + 3, y + 8, y + 13):
                c.rect(bx + 2, by, bx + 3, by, mat.lo); c.px(bx + 2, by - 1, mat.hi)
            c.part([(y + 15, sx0, sx1 - 1)] + mc.rows(sx0, y + 16, sx1, y + 19), Mat(mat.hi, hi=sheen, lo=mat.base), hi='t', lo='rb')
            c.rect(sx0 + 1, y + 16, sx0 + 4, y + 16, tint(sheen, 0.3))
            # the near arm and the top of the side: behind the sitter, their lap and hands over it
            c.part([(y + 8, ax + 4, ax + 19), (y + 9, ax + 3, ax + 20)] + mc.rows(ax + 2, y + 10, ax + 21, y + 13) + [(y + 14, ax + 3, ax + 20)], mat, hi='t', lo='b')
            c.rect(ax + 4, y + 9, ax + 19, y + 9, sheen)
            c.rect(ax + 5, y + 10, ax + 12, y + 10, tint(mat.base, 0.12))
            fx = ax + 18 if faces_right else ax + 4
            c.rect(fx, y + 11, fx + 1, y + 12, mat.lo); c.px(fx, y + 11, mat.hi)
            c.part(mc.rows(ax + 2, y + 15, ax + 21, y + 17), Mat(mat.lo, hi=mat.base, lo=deep, pat=wv), hi='t', lo='', anchor=(0, 0))
            for lx in (ax + 2, ax + 20):
                c.rect(lx, y + 25, lx + 1, y + 28, frame.lo)
        mc.drop(ax + 1, ax + 22, y + 29, 0.3, 2)
        mc.put(mc.base, behind, shadow=True)

        def near(c):
            c.part(mc.rows(ax + 2, y + 18, ax + 21, y + 24), Mat(mat.lo, hi=mat.base, lo=deep, pat=wv), hi='', lo='rb', anchor=(0, 0))
            if nails:
                for x in range(ax + 3, ax + 21, 2):
                    c.px(x, y + 23, rgb(nails))
            for lx in (ax + 3, ax + 19):
                c.rect(lx, y + 25, lx + 1, y + 28, frame.base); c.px(lx, y + 25, frame.hi); c.rect(lx + 1, y + 26, lx + 1, y + 28, frame.lo)
        mc.put_over(near, y + 31)
        mc.block(ax, y + 4, ax + 23, y + 28)
        x = ax + (8 if faces_right else 15)
        L['seats'].append(dict(x=x, y=y + 29, ax=ax + 12 + (24 if faces_right else -24), ay=y + 30, pose='side', flip=faces_right, hit=[ax, y, 24, 30]))

    def in_stairs(x, y):
        return (6 <= x <= 45 and 150 <= y <= 230) or (37 <= x <= 42 and 148 <= y <= 149)

    # ═════════════ the floor: dark oak parquet in chevrons ═════════════
    tones = [rgb('#54341e'), rgb('#462a16'), rgb('#5e3c24'), rgb('#4e301a'), rgb('#58361c')]
    for y in range(WALL, FLOOR_END + 1):
        for x in range(6, 522):
            if in_stairs(x, y):
                continue
            i, lx = x // 16, x % 16
            off = lx if i % 2 == 0 else 15 - lx
            s = y + off // 2
            r = s // 5
            col = tones[hsh(i, r, 101) % 5]
            if hsh(x // 4 + r * 7, (s % 5) + i * 3, 103) % 5 == 0:
                col = shade(col, 0.09)                               # the grain, in short streaks along each block
            elif hsh(x // 3 + r * 5, s % 5, 104) % 11 == 0:
                col = tint(col, 0.07)
            if s % 5 == 0:
                col = shade(col, 0.34)                               # the joint
            elif s % 5 == 1:
                col = tint(col, 0.05)
            if lx == 0:
                col = shade(col, 0.3)                                # the seam down the middle of each chevron
            lump = noise(x, y, 34, 105)
            col = tint(col, 0.07 * lump) if lump > 0 else shade(col, -0.1 * lump)    # waxed, and worn where people walk
            if y < WALL + 7:
                col = shade(col, 0.42 - 0.06 * (y - WALL))           # the wall's shadow along its foot
            b.px(x, y, col)

    # ═════════════ the rugs ═════════════
    def lat_hearth(x, y):
        cx, cy = abs(x - 280), abs(y - 129)
        if abs(cx / 40 + cy / 13 - 1) < 0.05:
            return 2
        if cx / 40 + cy / 13 < 1:
            return 1 if (x + y) % 4 == 0 else 0
        u, v = (x - 194 + y) % 10, (x - 194 - y) % 10
        return 2 if (u, v) == (5, 5) else 1 if u == 0 else 0
    mc.rug(194, 110, 366, 148, rgb('#6e1c1a'), rgb('#d8a84a'), rgb('#1e2a46'), lat_hearth, 111)

    def lat_chess(x, y):
        cx, cy = abs(x - 280), abs(y - 212)
        if abs(cx / 52 + cy / 28 - 1) < 0.03 or abs(cx / 36 + cy / 19 - 1) < 0.04:
            return 2
        if cx / 36 + cy / 19 < 1:
            return 1 if (x - y) % 5 == 0 else 0
        u, v = (x - 204 + y - 172) % 14, (x - 204 - y + 172) % 14
        if (u, v) == (7, 7):
            return 2
        return 1 if u == 0 or v == 0 else 0
    mc.rug(204, 172, 356, 252, rgb('#1e3a34'), rgb('#d8b060'), rgb('#6a1a1c'), lat_chess, 112)

    def lat_read(x, y):
        u, v = (x - 48) % 12, (y - 232) % 12
        if (u, v) == (6, 6):
            return 2
        return 1 if (u + v) % 12 == 0 or (u - v) % 12 == 0 else 0
    mc.rug(48, 230, 202, 318, rgb('#1c2648'), rgb('#c89a48'), rgb('#6a1e22'), lat_read, 113)

    # ═════════════ the back wall: panelling, green damask above the dado ═════════════
    green = rgb('#1c3426')
    for y in range(4, WALL):
        for x in range(6, 522):
            if y < 8:
                col = mix(rgb('#1a0e08'), rgb('#3a2414'), (y - 4) / 4)          # the cornice's shadow under the ceiling
            elif y <= 10:
                col = [rgb('#6a4226'), rgb('#8e5e36'), rgb('#432814')][y - 8]  # the picture rail
            elif y < 58:
                # damask: a lozenge motif a shade lighter on the green, and the faint sheen of the paper
                u, v = x % 14 - 7, (y - 11 + (7 if (x // 14) % 2 else 0)) % 20 - 10
                d = abs(u) / 6 + abs(v) / 9
                col = green
                if d < 1 and (d > 0.72 or (abs(u) < 2 and abs(v) < 3)):
                    col = tint(green, 0.12)
                if (x + y) % 2:
                    col = shade(col, 0.04)
            elif y < 61:
                col = [rgb('#8e5e36'), rgb('#6a4226'), rgb('#432814')][y - 58]  # the dado rail
            elif y < 92:
                # raised panels: a frame round each, its top and left lit, the field proud in the middle
                px0 = (x - 6) % 30
                py = y - 61
                col = oak.base
                if px0 in (0, 1) or py in (0, 1) or py >= 29:
                    col = oak.lo if px0 == 1 or py == 1 else oak.base     # the stiles and rails
                elif px0 == 2 or py == 2:
                    col = shade(oak.base, 0.3)                           # the shadow at the field's top and left
                elif px0 == 29 or py == 28:
                    col = oak.hi
                elif px0 == 3 or py == 3:
                    col = oak.hi
                if hsh(x, y // 3, 106) % 9 == 0:
                    col = shade(col, 0.08)
            else:
                col = [rgb('#2c180c'), rgb('#4a2c18'), rgb('#6a4226'), rgb('#2c180c')][y - 92]   # the skirting
            b.px(x, y, col)

    # ═════════════ the bookcases ═════════════
    def case(x0, ups, seed, keeps):
        x1 = ups[-1] + 2
        # the back of each shelf, dark, darker under the shelf over it
        for (top, bot) in ROWS:
            for y in range(top, bot + 1):
                for x in range(x0, x1 + 1):
                    col = mix(rgb('#1e120a'), rgb('#2e1c10'), (y - top) / (bot - top))
                    if (x + y * 3) % 7 == 0:
                        col = shade(col, 0.15)
                    b.px(x, y, col)
        # the books, bay by bay
        for k in range(len(ups) - 1):
            bx0, bx1 = ups[k] + 3, ups[k + 1] - 1
            for r, (top, bot) in enumerate(ROWS):
                if (x0, k, r) == (328, 1, 2):
                    pass
                art.fill_books(b, bx0, bx1, top + 1, bot, seed + k * 17 + r * 5, keeps.get((k, r), ()))
                for x in range(bx0, bx1 + 1):                        # the shelf over them casts its shadow on their tops
                    for y in (top, top + 1):
                        if b.get(x, y):
                            b.px(x, y, shade(b.get(x, y), 0.4 if y == top else 0.18))
        # the shelves' fronts: oak, the edge lit, a shadow under each
        for (top, bot) in ROWS:
            for x in range(x0, x1 + 1):
                b.px(x, bot + 1, tint(oak.hi, 0.1)); b.px(x, bot + 2, oak.base)
                b.px(x, top - 1, oak.lo) if top > 12 else None
        # the cornice along the top: a lit moulding, a row of dentils, the shadow under
        for x in range(x0 - 2, x1 + 3):
            b.px(x, 5, oak.lo); b.px(x, 6, oak.hi); b.px(x, 7, oak.base)
            b.px(x, 8, oak.hi if x % 3 else oak.lo); b.px(x, 9, oak.base if x % 3 else oak.lo)
            b.px(x, 10, oak.lo); b.px(x, 11, shade(oak.lo, 0.4))
        # the uprights, fluted, lit down the left
        for u in ups:
            for y in range(5, 78):
                b.px(u, y, oak.hi); b.px(u + 1, y, oak.base if y % 6 else oak.lo); b.px(u + 2, y, oak.lo)
            b.px(u + 3, 12, shade(b.get(u + 3, 12) or oak.lo, 0.2))
        # the cupboards along the foot: a ledge, then panelled doors with brass knobs
        for x in range(x0 - 1, x1 + 2):
            b.px(x, 76, tint(oak.hi, 0.2)); b.px(x, 77, oak.hi); b.px(x, 78, oak.base); b.px(x, 79, oak.lo)
            for y in range(80, 96):
                b.px(x, y, oak.base if y < 93 else doak.lo)
            b.px(x, 93, doak.base); b.px(x, 92, oak.lo)
        for k in range(len(ups) - 1):
            bx0, bx1 = ups[k], ups[k + 1] + 2
            mid = (bx0 + bx1) // 2
            for d0, d1 in ((bx0 + 2, mid - 1), (mid + 1, bx1 - 2)):
                if d1 - d0 < 6:
                    continue
                for y in range(81, 91):
                    for x in range(d0, d1 + 1):
                        edge = x in (d0, d1) or y in (81, 90)
                        inset = x in (d0 + 2, d1 - 2) or y in (83, 88)
                        col = oak.hi if (x == d0 or y == 81) else oak.lo if (x == d1 or y == 90) else \
                            shade(oak.base, 0.18) if inset and (x == d0 + 2 or y == 83) else tint(oak.base, 0.1) if inset else oak.base
                        if not edge and not inset and hsh(x, y // 2, 107) % 7 == 0:
                            col = shade(col, 0.08)
                        b.px(x, y, col)
                kx = d1 - 2 if d0 < mid else d0 + 2
                b.px(kx, 86, brass.hi); b.px(kx, 87, brass.lo)
            b.rect(mid, 81, mid, 90, doak.lo)
        # a drop shadow on the floor along the foot
        mc.drop(x0, x1, 96, 0.4, 3)

    keepsA = {(0, 0): ((134, 146),), (1, 2): ((195, 212),), (0, 3): ((156, 164),), (1, 4): ((214, 222),)}
    keepsB = {(0, 1): ((344, 356),), (1, 3): ((388, 396),), (0, 4): ((340, 350),), (1, 2): ((SECRET[0] - 1, SECRET[0] + 4),), (2, 0): ((428, 436),)}
    keepsC = {(0, 1): ((496, 506),), (0, 3): ((486, 494),)}
    case(114, CASES[0][1], 120, keepsA)
    case(328, CASES[1][1], 140, keepsB)
    case(482, CASES[2][1], 160, keepsC)
    # the ornaments in the gaps left for them
    art.bust(b, 140, ROWS[0][1])
    art.ship_bottle(b, 196, ROWS[2][1])
    art.hourglass(b, 160, ROWS[3][1])
    art.candlestick(b, 218, ROWS[4][1], 7)
    art.skull(b, 350, ROWS[1][1])
    art.owl(b, 392, ROWS[3][1])
    art.small_globe(b, 345, ROWS[4][1])
    art.vase(b, 432, ROWS[0][1])
    art.vase(b, 501, ROWS[1][1])
    art.candlestick(b, 490, ROWS[3][1], 7)
    # the book that sits proud of the others: red calf, gold-tooled, a dot taller and pulled out a touch
    sx, stop = SECRET[0], SECRET[1]
    art.spine(b, sx, 4, stop + 1, ROWS[2][1], '#a8281e', 9)
    for y in range(stop + 1, ROWS[2][1] + 1):
        b.px(sx + 4, y, rgb('#2a0c08'))                                   # its shadow on the next
    b.px(sx + 1, stop + 5, rgb('#f8d878')); b.px(sx + 2, stop + 5, rgb('#f8d878')); b.px(sx + 1, stop + 7, rgb('#f8d878'))
    T['secret'] = [sx - 2, stop - 1, 9, ROWS[2][1] - stop + 4]

    # the secret door is the last bay of the middle case: the page draws it over what is behind it (the nook)
    dx0, dy0, dw, dh = DOOR
    door_img = b.a[dy0:dy0 + dh, dx0:dx0 + dw].copy()

    def nook(c):
        """Behind the door: a narrow recess panelled in dark green, a sconce with a candle lit in it, a little shelf of
        favourites, and an armchair just fitting."""
        for y in range(dy0, dy0 + dh):
            for x in range(dx0, dx0 + dw):
                t = (y - dy0) / dh
                col = mix(rgb('#1a3020'), rgb('#0e1a12'), t * 0.5)
                if (x - dx0) % 7 == 0:
                    col = shade(col, 0.25)
                elif (x - dx0) % 7 == 1:
                    col = tint(col, 0.06)
                d = math.hypot((x - (dx0 + 17)) / 22, (y - (dy0 + 24)) / 26)
                col = mix(col, rgb('#ffcf7a'), max(0, 0.45 * (1 - d)))   # the candle's light
                if x < dx0 + 3:
                    col = shade(col, 0.45)                               # the reveal, in shadow
                elif x > dx0 + dw - 3:
                    col = shade(col, 0.2)
                c.px(x, y, col)
        # the sconce and its candle
        c.part(mc.rows(dx0 + 15, dy0 + 20, dx0 + 19, dy0 + 22), brass, hi='t', lo='b')
        c.rect(dx0 + 17, dy0 + 13, dx0 + 17, dy0 + 19, rgb('#f2ead0'))
        c.px(dx0 + 17, dy0 + 11, rgb('#fff6c0')); c.px(dx0 + 17, dy0 + 12, rgb('#ffb040'))
        # a little shelf of favourites
        c.rect(dx0 + 4, dy0 + 38, dx0 + dw - 5, dy0 + 39, oak.hi); c.rect(dx0 + 4, dy0 + 40, dx0 + dw - 5, dy0 + 40, oak.lo)
        art.fill_books(c, dx0 + 5, dx0 + dw - 6, dy0 + 28, dy0 + 37, 177)
        # the armchair, just fitting, facing out
        chair = Mat('#7a5a2a', hi='#a8803e', lo='#4a3416')
        c.part([(dy0 + 47, dx0 + 8, dx0 + 26)] + mc.rows(dx0 + 7, dy0 + 48, dx0 + 27, dy0 + 66), chair, hi='t', lo='rb')
        for by in (dy0 + 52, dy0 + 58):
            for bx in range(dx0 + 11, dx0 + 25, 4):
                c.px(bx, by, chair.lo); c.px(bx, by - 1, chair.hi)
        c.part(mc.rows(dx0 + 4, dy0 + 60, dx0 + 8, dy0 + 76) + mc.rows(dx0 + 26, dy0 + 60, dx0 + 30, dy0 + 76), chair, hi='tl', lo='rb')
        c.part(mc.rows(dx0 + 9, dy0 + 66, dx0 + 25, dy0 + 72), Mat(tint(chair.base, 0.1), hi=tint(chair.hi, 0.2), lo=chair.base), hi='t', lo='b')
        c.part(mc.rows(dx0 + 9, dy0 + 73, dx0 + 25, dy0 + 78), Mat(chair.lo, hi=chair.base, lo=shade(chair.lo, 0.3)), hi='t', lo='b')
        for lx in (dx0 + 6, dx0 + 27):
            c.rect(lx, dy0 + 77, lx + 1, dy0 + dh - 1, doak.lo)
        c.rect(dx0 + 3, dy0 + dh - 1, dx0 + dw - 3, dy0 + dh - 1, shade(rgb('#0e1a12'), 0.3))
    nc = mc.Cv(W, mc.H)
    nook(nc)
    nook_img = nc.a[dy0:dy0 + dh, dx0:dx0 + dw].copy()
    # a hairline round the door where it meets the case (only somebody looking would see it)
    for y in range(dy0, dy0 + dh):
        b.px(dx0 - 1, y, shade(b.get(dx0 - 1, y), 0.25))

    # ═════════════ the window, its curtains and the seat under it ═════════════
    gx, gy, gw, gh = WINDOW
    acx, acy, ar = gx + (gw - 1) / 2, gy + 20, 20

    def in_glass(x, y):
        if not (gx <= x < gx + gw and gy <= y < gy + gh):
            return False
        return y >= acy or (x - acx) ** 2 + (y - acy) ** 2 <= ar * ar

    def window(c):
        stone = Mat('#8a7a64', hi='#b8a888', lo='#5a4c3a')
        # the stone surround, the arch's voussoirs
        for y in range(gy - 4, gy + gh + 2):
            for x in range(gx - 4, gx + gw + 4):
                inside_arch = y >= acy or (x - acx) ** 2 + (y - acy) ** 2 <= (ar + 4) ** 2
                if not inside_arch or in_glass(x, y):
                    continue
                ang = math.atan2(y - acy, x - acx)
                blk = int((ang + math.pi) / 0.32) if y < acy else (y - acy) // 7
                col = stone.base if blk % 2 else tint(stone.base, 0.06)
                if x < gx - 2 or (y < acy and (x - acx) ** 2 + (y - acy) ** 2 > (ar + 3) ** 2):
                    col = stone.hi
                if x > gx + gw + 1:
                    col = stone.lo
                c.px(x, y, col)
        # the glass: a day sky (the page shows the real one), panes of old glass each a touch different
        for y in range(gy, gy + gh):
            for x in range(gx, gx + gw):
                if not in_glass(x, y):
                    continue
                t = (y - gy) / gh
                col = mix(rgb('#8cb4d8'), rgb('#d4e4ea'), t)
                pane = hsh((x + y) // 8, (x - y) // 8, 108) % 4
                col = shade(col, 0.04 * pane) if pane < 3 else tint(col, 0.06)
                if y > gy + gh - 9:
                    col = mix(col, rgb('#3a5a2a'), 0.75 if hsh(x, 0, 109) % 3 or y > gy + gh - 6 else 0.3)   # the lawn at the top of the window well
                c.px(x, y, col)
        leads(c, gx, gy)
        # the sill
        c.part(mc.rows(gx - 5, gy + gh, gx + gw + 4, gy + gh + 3), stone, hi='t', lo='b')
    def leads(c, ox, oy, solid=True):
        """The lead cames in diamonds, the mullion and the transom, drawn with the window's top-left at (ox, oy)."""
        lead, lead_hi = rgb('#34343c'), rgb('#6a6a74')
        for y in range(gy, gy + gh):
            for x in range(gx, gx + gw):
                if not in_glass(x, y):
                    continue
                if (x - y) % 8 == 0 or (x + y) % 8 == 0:
                    c.px(x - gx + ox, y - gy + oy, lead if (x + y) % 2 else lead_hi)
                if x in (gx + 19, gx + 20) or y in (gy + 36, gy + 37):
                    c.px(x - gx + ox, y - gy + oy, oak.hi if (x == gx + 19 or y == gy + 36) else oak.lo)
                if x in (gx, gx + gw - 1) or (y >= acy and False):
                    c.px(x - gx + ox, y - gy + oy, shade(lead, 0.3))
    mc.put(base, window, edge=False)
    # the leads alone, for the page to lay over the sky it draws
    lc = mc.Cv(gw, gh)
    leads(lc, 0, 0)
    for y in range(gh):
        for x in range(gw):
            if not in_glass(x + gx, y + gy):
                lc.a[y, x, 3] = 0
    T['window'] = [gx, gy, gw, gh, ar]

    # the curtains: green velvet on a brass pole, tied back
    def curtains(c):
        vel = Mat('#2a5a3a', hi='#4a8a5a', lo='#142e1c')
        c.rect(gx - 12, 9, gx + gw + 11, 10, brass.base); c.rect(gx - 12, 9, gx + gw + 11, 9, brass.hi)
        c.part(mc.ellipse(gx - 13, 9.5, 2, 2), brass, hi='tl', lo='rb'); c.part(mc.ellipse(gx + gw + 12, 9.5, 2, 2), brass, hi='tl', lo='rb')
        for side in (0, 1):
            for y in range(11, 92):
                # gathered at the tie-back two thirds down, falling in folds
                tie = 58
                wdt = 9 if y < tie - 10 else 9 - min(5, (y - (tie - 10)) * 0.5) if y < tie else 5 + min(6, (y - tie) * 0.35)
                wdt = int(wdt)
                for i in range(wdt):
                    x = gx - 11 + i if side == 0 else gx + gw + 10 - i
                    fold = (i + (y // 30)) % 4
                    col = vel.hi if fold == 0 else vel.base if fold in (1, 3) else vel.lo
                    if i == wdt - 1:
                        col = shade(vel.lo, 0.2)
                    if y > 88:
                        col = shade(col, 0.15)
                    c.px(x, y, col)
            tx = gx - 8 if side == 0 else gx + gw + 6
            c.rect(tx - 1, 56, tx + 3, 58, rgb('#d8a84a')); c.px(tx, 56, rgb('#f8d888'))      # the tasselled tie-back
            c.rect(tx + 1, 59, tx + 1, 64, rgb('#c8983a')); c.rect(tx, 63, tx + 2, 65, rgb('#d8a84a'))
    mc.put(base, curtains)

    # the window seat: a panelled box with a velvet cushion, bolsters at its ends
    def window_seat(c):
        x0, x1 = 52, 112
        c.part(mc.rows(x0, 90, x1, 98), Mat('#6a4226', hi='#8e5e36', lo='#432814'), hi='t', lo='')
        c.part(mc.rows(x0, 99, x1, 110), oak, hi='tl', lo='rb')
        for px0 in range(x0 + 3, x1 - 6, 15):
            c.part(mc.rows(px0, 101, px0 + 11, 107), Mat(oak.base, hi=shade(oak.base, 0.25), lo=oak.hi), hi='tl', lo='rb')
        vel = Mat('#7a1a22', hi='#a83440', lo='#4a0c12')
        c.part([(89, x0 + 7, x1 - 7)] + mc.rows(x0 + 6, 90, x1 - 6, 97), vel, hi='t', lo='b')
        c.rect(x0 + 8, 90, x1 - 8, 90, tint(vel.hi, 0.2))
        for bx in range(x0 + 12, x1 - 8, 8):
            c.px(bx, 93, vel.lo); c.px(bx, 92, vel.hi)
        for ex in (x0, x1 - 6):
            c.part(mc.rows(ex, 86, ex + 6, 97), vel, hi='tl', lo='rb')
            c.rect(ex + 1, 86, ex + 5, 86, tint(vel.hi, 0.2)); c.rect(ex + 3, 87, ex + 3, 96, shade(vel.base, 0.15))
            c.px(ex + 3, 91, rgb('#d8a84a'))
        # a cushion leaning in the corner, gold and green
        c.part(mc.rows(x1 - 20, 84, x1 - 9, 94), Mat('#c89a3a', hi='#f0c860', lo='#7a5a1a'), hi='tl', lo='rb')
        c.rect(x1 - 17, 87, x1 - 12, 91, rgb('#2a5a3a'))
    mc.drop(52, 112, 111, 0.4, 3)
    mc.put(base, window_seat, shadow=True)
    mc.block(52, 90, 112, 110)
    T['windowSeat'] = []
    for sx_ in (70, 94):
        L['seats'].append(dict(x=sx_, y=106, ax=sx_, ay=120, pose='front', flip=False, hit=[sx_ - 12, 74, 24, 36]))
        T['windowSeat'].append(len(L['seats']) - 1)
    mc.light(acx, 104, 46, 26, '#cfe2ff', 0.1)

    # ═════════════ the left of the window: a map, a sconce; the palm in the corner; a floor lamp ═════════════
    def old_map(c):
        x0, y0, x1, y1 = 12, 18, 46, 50
        c.part(mc.rows(x0, y0, x1, y1), Mat('#8a6a2a', hi='#d8b860', lo='#5a4214'), hi='tl', lo='rb')
        for y in range(y0 + 2, y1 - 1):
            for x in range(x0 + 2, x1 - 1):
                n = noise(x * 2, y * 2, 7, 110) + 0.4 * noise(x * 2, y * 2, 3, 111)
                col = rgb('#d8c49a') if n > 0.12 else rgb('#a8b8a0')                 # land, sea
                if 0.1 < n < 0.16:
                    col = rgb('#6a5a3a')
                if (x - x0) % 6 == 0 or (y - y0) % 6 == 0:
                    col = mix(col, rgb('#8a7a5a'), 0.35)
                col = shade(col, 0.1 * ((x - x0) + (y - y0)) / 40)                      # browned with age at one corner
                c.px(x, y, col)
        c.px(x0 + 6, y0 + 6, rgb('#a83020')); c.px(x1 - 8, y1 - 9, rgb('#a83020'))     # two red dots: here be something
        for k in range(5):                                                                 # a compass rose in the corner
            c.px(x1 - 6, y0 + 4 + k - 2, rgb('#4a3a22')); c.px(x1 - 6 + k - 2, y0 + 4, rgb('#4a3a22'))
    mc.put(base, old_map)

    def sconce(c, sx_, sy_):
        c.part(mc.rows(sx_ - 2, sy_, sx_ + 2, sy_ + 6), brass, hi='tl', lo='rb')
        c.rect(sx_, sy_ - 4, sx_, sy_ - 1, brass.base)
        c.part([(sy_ - 10, sx_ - 2, sx_ + 2), (sy_ - 9, sx_ - 3, sx_ + 3), (sy_ - 8, sx_ - 3, sx_ + 3), (sy_ - 7, sx_ - 4, sx_ + 4), (sy_ - 6, sx_ - 4, sx_ + 4), (sy_ - 5, sx_ - 4, sx_ + 4)],
               Mat('#f8e0a8', hi='#fff8e0', lo='#d8a860'), hi='t', lo='b')
    mc.put(base, lambda c: sconce(c, 29, 62))
    mc.light(29, 54, 22, 26, '#ffd08a', 0.16)
    for y in range(40, 96):
        for x in range(8, 52):
            d = ((x - 29) / 22) ** 2 + ((y - 64) / 26) ** 2
            if d < 1 and b.get(x, y):
                b.px(x, y, mix(b.get(x, y), rgb('#ffd8a0'), 0.18 * (1 - d)))
    mc.light(29, 70, 30, 24, '#ffd08a', 0.08)

    def palm(c):
        pot = Mat('#e8eef4', hi='#ffffff', lo='#9aa8b8')
        px_, py_ = 24, 140
        c.part([(py_ - 14, px_ - 9, px_ + 9), (py_ - 13, px_ - 10, px_ + 10)] + mc.rows(px_ - 9, py_ - 12, px_ + 9, py_ - 3) + [(py_ - 2, px_ - 8, px_ + 8), (py_ - 1, px_ - 7, px_ + 7)], pot, hi='tl', lo='rb')
        for x in range(px_ - 8, px_ + 9):                                    # blue-and-white: a band and a willow pattern
            c.px(x, py_ - 12, rgb('#2a4a8a')); c.px(x, py_ - 4, rgb('#2a4a8a'))
            if (x + 1) % 4 == 0:
                c.px(x, py_ - 9, rgb('#4a6aaa')); c.px(x + 1, py_ - 8, rgb('#4a6aaa'))
            if x % 5 == 0:
                c.px(x, py_ - 6, rgb('#3a5a9a'))
        c.rect(px_ - 8, py_ - 14, px_ + 8, py_ - 14, rgb('#3a2a1a'))         # the soil
        leaf = Mat('#3a7a3a', hi='#6aaa4a', lo='#1e4a24')
        for k, (ang, ln) in enumerate([(-2.2, 30), (-1.9, 38), (-1.6, 42), (-1.3, 36), (-1.0, 28), (-2.5, 22), (-0.7, 22), (-1.75, 26), (-1.45, 30)]):
            for j in range(ln):
                t = j / ln
                a = ang + 0.5 * t * t * (1 if ang > -1.6 else -1)
                x = px_ + math.cos(a) * j * 0.55
                y = py_ - 15 + math.sin(a) * j * 0.85 + t * t * 10
                wdt = max(0, 2.6 * math.sin(math.pi * min(1, t * 1.15)))
                for i in range(-int(wdt), int(wdt) + 1):
                    col = leaf.hi if i < 0 else leaf.base if i == 0 else leaf.lo
                    if abs(i) == int(wdt) and int(wdt):
                        col = shade(col, 0.15)
                    c.px(int(round(x + i * 0.7)), int(round(y + i * 0.3)), col)
            c.rect(px_, py_ - 18, px_, py_ - 14, rgb('#5a4a2a'))
    mc.drop(14, 34, 141, 0.4, 3)
    mc.put_over(palm, 141, shadow=True)
    mc.block(14, 126, 34, 140)

    def floor_lamp(c, lx, top, foot, shade_col='#f4dca0'):
        c.part(mc.rows(lx - 4, foot - 2, lx + 4, foot), brass, hi='tl', lo='rb')
        c.rect(lx, top + 9, lx, foot - 3, brass.base); c.rect(lx + 1, top + 9, lx + 1, foot - 3, brass.lo)
        for y in range(top + 14, foot - 3, 9):
            c.rect(lx - 1, y, lx + 2, y, brass.hi)
        sm = Mat(shade_col, hi='#fff8e4', lo='#d89a50')
        c.part([(top, lx - 3, lx + 4), (top + 1, lx - 4, lx + 5), (top + 2, lx - 4, lx + 5), (top + 3, lx - 5, lx + 6), (top + 4, lx - 5, lx + 6),
                (top + 5, lx - 6, lx + 7), (top + 6, lx - 6, lx + 7), (top + 7, lx - 7, lx + 8)], sm, hi='t', lo='b')
        for x in range(lx - 7, lx + 9):                                     # the fringe
            if x % 2:
                c.px(x, top + 8, rgb('#c88a3a'))
        c.rect(lx - 1, top + 3, lx + 2, top + 5, rgb('#fffbe8'))
    mc.put_over(lambda c: floor_lamp(c, 46, 100, 136), 137, shadow=True)
    mc.block(42, 132, 50, 136)
    mc.light(47, 110, 44, 34, '#ffd28a', 0.2)
    mc.pool(47, 132, 44, 18, '#ffcf80', 0.24)

    # ═════════════ the fireplace ═════════════
    fx0, fy0, fw, fh = FIREBOX
    cx_f = fx0 + fw // 2

    def in_fire(x, y):
        """Inside the opening, (x, y) from its top left: a flat arch over straight sides."""
        if not (0 <= x < fw and 0 <= y < fh):
            return False
        if y >= 6:
            return True
        return ((x - (fw - 1) / 2) / (fw / 2 + 0.5)) ** 2 + ((y - 6) / 6.5) ** 2 <= 1

    def chimney(c):
        stone = rgb('#a89c86')
        for y in range(4, WALL):
            for x in range(238, 327):
                row = (y - 4) // 8
                off = 9 if row % 2 else 0
                bw = 18 + hsh(row, 0, 112) % 5
                bx, by = (x - 238 + off) % bw, (y - 4) % 8
                blk = hsh((x - 238 + off) // bw, row, 113)
                col = mix(stone, rgb('#c2b49a') if blk % 3 == 0 else rgb('#968a74') if blk % 3 == 1 else stone, 0.6)
                n = noise(x, y, 5, 114)
                col = tint(col, 0.05 * n) if n > 0 else shade(col, -0.07 * n)
                if by == 7 or bx == bw - 1:
                    col = rgb('#4e4438')                                   # mortar
                elif by == 0 or bx == 0:
                    col = tint(col, 0.14)
                elif by == 6 or bx == bw - 2:
                    col = shade(col, 0.14)
                elif hsh(x, y, 115) % 17 == 0:
                    col = shade(col, 0.1)                                  # tooling marks
                if x <= 239:
                    col = tint(col, 0.22) if x == 238 else tint(col, 0.1)  # the breast's lit edge
                elif x >= 325:
                    col = shade(col, 0.4 if x == 326 else 0.25)
                # the fire's warmth on the stone round it, soot above the opening
                dfire = math.hypot((x - cx_f) / 48, (y - (fy0 + fh)) / 34)
                if dfire < 1:
                    col = mix(col, rgb('#ffa858'), 0.26 * (1 - dfire))
                if fx0 - 2 <= x <= fx0 + fw + 1 and fy0 - 14 <= y < fy0 and abs(x - cx_f) < 24 - (fy0 - y):
                    col = shade(col, 0.25 * (1 - (fy0 - y) / 14))
                c.px(x, y, col)
        # the surround: pilasters and a lintel of smooth stone either side of the opening, a keystone
        dressed = Mat('#c8baa0', hi='#e8dcc0', lo='#8a7c66')
        for px0 in (fx0 - 9, fx0 + fw + 1):
            c.part(mc.rows(px0, fy0 - 4, px0 + 7, WALL - 1), dressed, hi='tl', lo='rb')
            c.rect(px0 + 2, fy0, px0 + 2, WALL - 4, shade(dressed.base, 0.15)); c.rect(px0 + 5, fy0, px0 + 5, WALL - 4, shade(dressed.base, 0.15))  # fluting
            c.part(mc.rows(px0 - 1, WALL - 4, px0 + 8, WALL - 1), dressed, hi='t', lo='rb')
        c.part(mc.rows(fx0 - 9, fy0 - 7, fx0 + fw + 8, fy0 - 1), dressed, hi='t', lo='b')
        c.part([(fy0 - 9, cx_f - 3, cx_f + 3)] + mc.rows(cx_f - 4, fy0 - 8, cx_f + 4, fy0 + 1), dressed, hi='tl', lo='rb')   # keystone
        # the opening itself (the page's fire covers it): a still frame of the fire
        for y in range(fh):
            for x in range(fw):
                if not in_fire(x, y):
                    continue
                c.px(fx0 + x, fy0 + y, rgb('#000000'))
        tmp = mc.Cv(fw, fh)
        art.fire_frame(tmp, 0, 0, fw, fh, in_fire, 2, still=True)
        for y in range(fh):
            for x in range(fw):
                v = tmp.get(x, y)
                if v:
                    c.px(fx0 + x, fy0 + y, v)
        # the mantel: a stone shelf on corbels
        c.part(mc.rows(234, 49, 330, 51), Mat('#d8cab0', hi='#f2e8d2', lo='#a8987e'), hi='t', lo='')
        c.part(mc.rows(235, 52, 329, 55), dressed, hi='l', lo='rb')
        c.rect(236, 53, 328, 53, tint(dressed.base, 0.12))
        for kx in (240, 318):
            c.part([(56, kx, kx + 6), (57, kx, kx + 6), (58, kx + 1, kx + 5), (59, kx + 1, kx + 5), (60, kx + 2, kx + 4)], dressed, hi='tl', lo='rb')
    mc.put(base, chimney, edge=False)
    for x in range(234, 331):                                            # the mantel's shadow on the stone under it
        b.px(x, 56, shade(b.get(x, 56), 0.35)); b.px(x, 57, shade(b.get(x, 57), 0.15))

    # the hearth: a stone slab on the floor, a brass fender along it, the fire irons
    def hearth(c):
        slab = Mat('#9a8e78', hi='#c8bca2', lo='#5e5444')
        c.part(mc.rows(242, 96, 322, 103), slab, hi='t', lo='')
        for x in range(244, 322, 20):
            c.rect(x, 96, x, 103, shade(slab.base, 0.25))
        for y in range(96, 104):
            for x in range(242, 323):
                d = math.hypot((x - cx_f) / 40, (y - 96) / 10)
                if d < 1:
                    c.px(x, y, mix(c.get(x, y), rgb('#ffb060'), 0.3 * (1 - d)))
        c.part(mc.rows(242, 104, 322, 106), Mat(slab.lo, hi=slab.base, lo=shade(slab.lo, 0.3)), hi='t', lo='b')
        # the fender: a low brass rail on little feet
        c.rect(254, 99, 310, 99, brass.hi); c.rect(254, 100, 310, 100, brass.lo)
        for x in (254, 282, 310):
            c.rect(x, 101, x, 102, brass.base)
        # the fire irons in their stand
        ix = 248
        c.part(mc.rows(ix - 3, 100, ix + 3, 102), iron, hi='t', lo='b')
        c.rect(ix, 74, ix, 100, iron.base)
        for k, tx in enumerate((ix - 2, ix + 2)):
            c.rect(tx, 76, tx, 98, iron.hi if k == 0 else iron.lo)
        c.rect(ix - 3, 74, ix + 3, 75, brass.base); c.px(ix, 72, brass.hi); c.px(ix, 73, brass.base)
        c.rect(ix + 1, 96, ix + 3, 99, rgb('#5a4a3a'))                   # the brush
        # a basket of logs on the other side
        lx_ = 312
        c.part(mc.rows(lx_, 88, lx_ + 9, 100), Mat('#8a6a3a', hi='#b8945a', lo='#5a4220'), hi='tl', lo='rb')
        for y in range(89, 100, 2):
            c.rect(lx_ + 1, y, lx_ + 8, y, rgb('#6a4e28'))
        for k, (ly, l0, l1) in enumerate(((85, lx_ + 1, lx_ + 7), (87, lx_ + 3, lx_ + 9), (84, lx_ + 4, lx_ + 8))):
            c.part(mc.rows(l0, ly, l1, ly + 2), Mat('#7a5a3a', hi='#a8845a', lo='#4a3420'), hi='t', lo='b')
            c.px(l1, ly + 1, rgb('#d8b888'))
    mc.put(base, hearth, shadow=True)
    mc.block(242, 96, 322, 106)
    T['fire'] = [cx_f, fy0 + fh]
    T['firebox'] = [fx0, fy0, fw, fh]
    mc.light(cx_f, fy0 + fh + 24, 150, 74, '#ff9a48', 0.3)
    mc.pool(cx_f, 120, 110, 40, '#ff9a48', 0.24)

    # the portrait over the mantel, under a brass picture light
    def portrait(c):
        x0, y0, x1, y1 = 264, 10, 300, 39
        gilt = Mat('#b8902a', hi='#f2d070', lo='#6a4a10')
        c.part(mc.rows(x0, y0, x1, y1), gilt, hi='tl', lo='rb')
        for x in range(x0 + 1, x1):                                          # the carving along the frame
            if x % 3 == 0:
                c.px(x, y0 + 1, gilt.lo); c.px(x, y1 - 1, gilt.hi)
        for y in range(y0 + 1, y1):
            if y % 3 == 0:
                c.px(x0 + 1, y, gilt.lo); c.px(x1 - 1, y, gilt.hi)
        cx, cy = (x0 + x1) // 2, 22
        for y in range(y0 + 3, y1 - 2):
            for x in range(x0 + 3, x1 - 2):
                d = math.hypot((x - cx) / 18, (y - 16) / 18)
                c.px(x, y, mix(rgb('#5a4228'), rgb('#1e140c'), min(1, d)))   # the dark ground, lit behind his head
        # his coat and cravat
        coat = Mat('#1e1a20', hi='#3a3440', lo='#0e0c10')
        c.part([(30, cx - 6, cx + 6), (31, cx - 9, cx + 9)] + mc.rows(cx - 11, 32, cx + 11, y1 - 3), coat, hi='t', lo='')
        c.part([(29, cx - 2, cx + 2), (30, cx - 3, cx + 3), (31, cx - 2, cx + 2), (32, cx - 1, cx + 1), (33, cx - 1, cx + 1)], Mat('#f2ead8', hi='#ffffff', lo='#b8ae98'), hi='t', lo='b')
        c.px(cx, 31, rgb('#a8281e'))                                          # a ruby pin
        c.rect(cx - 5, 32, cx - 3, 35, shade(coat.base, 0.2)); c.rect(cx + 3, 32, cx + 5, 35, shade(coat.base, 0.2))   # lapels
        # his face: florid, bald on top, white mutton-chop whiskers, a monocle
        skin = Mat('#e0a888', hi='#f8c8a8', lo='#a86a50')
        c.part(mc.ellipse(cx, cy, 5.5, 6.5), skin, hi='tl', lo='rb')
        c.px(cx - 2, cy - 1, rgb('#2a1a14')); c.px(cx + 2, cy - 1, rgb('#2a1a14'))
        c.px(cx - 2, cy - 2, rgb('#c8c0b0')); c.px(cx - 3, cy - 2, rgb('#c8c0b0')); c.px(cx + 2, cy - 2, rgb('#c8c0b0')); c.px(cx + 3, cy - 2, rgb('#c8c0b0'))
        c.rect(cx - 1, cy + 3, cx + 1, cy + 3, rgb('#8a4a3a'))               # a stern mouth
        c.px(cx, cy + 1, skin.lo)
        c.px(cx - 4, cy + 1, rgb('#e88a78')); c.px(cx + 4, cy + 1, rgb('#e88a78'))
        whisk = rgb('#f2eee6')
        for (wx, wy) in ((cx - 6, cy), (cx - 6, cy + 1), (cx - 6, cy + 2), (cx - 5, cy + 3), (cx - 5, cy + 4), (cx - 4, cy + 5), (cx - 6, cy + 3), (cx - 7, cy + 2),
                         (cx + 6, cy), (cx + 6, cy + 1), (cx + 6, cy + 2), (cx + 5, cy + 3), (cx + 5, cy + 4), (cx + 4, cy + 5), (cx + 6, cy + 3), (cx + 7, cy + 2),
                         (cx - 6, cy - 2), (cx - 6, cy - 3), (cx + 6, cy - 2), (cx + 6, cy - 3)):
            c.px(wx, wy, whisk if (wx + wy) % 2 else rgb('#d8d0c4'))
        c.px(cx - 3, cy - 6, skin.hi); c.px(cx - 2, cy - 6, tint(skin.hi, 0.3))   # the shine on his pate
        for a in range(12):                                                    # the monocle, and its cord
            t = a / 12 * 2 * math.pi
            c.px(int(round(cx + 2 + 1.6 * math.cos(t))), int(round(cy - 1 + 1.6 * math.sin(t))), rgb('#e8c860'))
        c.px(cx + 3, cy - 2, rgb('#ffffff'))
        for y in range(cy + 1, cy + 9):
            c.px(cx + 4 + (y - cy) // 3, y, rgb('#2a2018'))
        # the little brass plate on the frame
        c.rect(cx - 5, y1 - 1, cx + 5, y1, rgb('#e8c860')); c.rect(cx - 3, y1, cx + 3, y1, rgb('#8a6a20'))
        # the picture light
        c.part(mc.rows(cx - 9, 6, cx + 9, 8), brass, hi='t', lo='b')
        c.rect(cx, 4, cx, 5, brass.lo)
    mc.put(base, portrait)
    for y in range(9, 40):                                                   # the picture light's glow down the canvas
        for x in range(264, 301):
            d = abs(x - 282) / 26 + (y - 8) / 40
            if d < 1:
                b.px(x, y, mix(b.get(x, y), rgb('#ffe2a8'), 0.14 * (1 - d)))
    mc.light(282, 20, 30, 18, '#ffe2a8', 0.14)
    T['portrait'] = [264, 6, 37, 34]

    # on the mantel: the bracket clock in the middle, candlesticks at the ends, a pair of china dogs, two books
    def mantel_things(c):
        # the bracket clock
        case_ = Mat('#4a2414', hi='#7a3e22', lo='#2a120a')
        c.part([(40, 279, 285), (41, 277, 287)] + mc.rows(276, 42, 288, 48), case_, hi='tl', lo='rb')
        c.part(mc.rows(275, 48, 289, 49), Mat('#5a3018', hi='#8a4e2a', lo='#2e160a'), hi='t', lo='b')
        c.part(mc.ellipse(282, 44, 3.4, 3.2), Mat('#f2ead2', hi='#ffffff', lo='#c8bea0'), hi='tl', lo='rb')
        c.rect(282, 42, 282, 44, rgb('#1a1410')); c.rect(282, 44, 284, 44, rgb('#1a1410'))
        c.px(282, 39, brass.hi); c.px(281, 40, brass.base); c.px(283, 40, brass.base)
        for kx in (276, 288):
            c.px(kx, 48, brass.base)
        # candlesticks
        for kx in (245, 319):
            art.candlestick(c, kx, 48, 11)
        # the china dogs, facing each other
        for kx, flip in ((258, 1), (306, -1)):
            china = Mat('#f2eee6', hi='#ffffff', lo='#b8b0a4')
            c.part(mc.rows(kx - 2, 43, kx + 2, 48), china, hi='tl', lo='rb')
            c.part(mc.rows(kx - 1 + flip, 40, kx + 1 + flip, 43), china, hi='tl', lo='rb')
            c.px(kx + flip * 2, 41, rgb('#1a1410'))
            c.px(kx - flip, 44, rgb('#c86a2a')); c.px(kx, 46, rgb('#c86a2a')); c.px(kx - flip, 40, rgb('#c86a2a'))
            c.px(kx + flip, 47, rgb('#e8c860'))
        # two books lying, a third leaning on them
        art.lying(c, 293, 9, 47, '#2c4a6c', 3)
        art.lying(c, 294, 7, 45, '#7a1e1e', 4)
        art.spine(c, 268, 3, 39, 48, '#1e3a2a', 5, lean=2)
    mc.put(base, mantel_things)
    T['mantelClock'] = [274, 38, 16, 12]

    # ═════════════ the grandfather clock ═════════════
    def grandfather(c):
        cx0, cx1 = CLOCK
        mid = (cx0 + cx1) / 2
        mahog = Mat('#5a2414', hi='#8a3e22', lo='#32120a', pat=mc.grain(116, along='y', depth=0.1))
        # the hood: a swan-neck pediment with a brass finial
        c.part([(24, cx0 + 3, cx1 - 3), (25, cx0 + 1, cx1 - 1)] + mc.rows(cx0, 26, cx1, 52), mahog, hi='tl', lo='rb', anchor=(cx0, 20))
        for x in range(cx0 + 1, cx1):
            dd = abs(x - mid)
            if dd > 3:
                y = int(26 - 3.5 * math.sin((x - cx0) / (cx1 - cx0) * math.pi))
                c.px(x, y, mahog.hi); c.px(x, y + 1, mahog.lo)
        c.part(mc.ellipse(mid, 20, 1.6, 1.6), brass, hi='tl', lo='rb'); c.rect(int(mid), 21, int(mid), 23, brass.base)
        c.px(cx0 + 1, 23, brass.hi); c.px(cx1 - 1, 23, brass.hi)
        # columns either side of the dial
        for px0 in (cx0 + 1, cx1 - 2):
            c.rect(px0, 30, px0 + 1, 50, mahog.hi if px0 < mid else mahog.lo)
            c.px(px0, 30, brass.hi); c.px(px0, 50, brass.hi); c.px(px0 + 1, 50, brass.base)
        # the dial: brass spandrels in the corners, a silvered ring, a moon over the top (the page sets the hands)
        dx_, dy_, dr = DIAL
        c.part(mc.rows(cx0 + 3, 31, cx1 - 3, 49), Mat('#c8a040', hi='#f2d478', lo='#7a5a18'), hi='tl', lo='rb')
        c.part(mc.ellipse(dx_, dy_, dr + 0.6, dr + 0.6), Mat('#f2ead6', hi='#ffffff', lo='#c8bea4'), hi='tl', lo='rb')
        for k in range(12):
            a = k / 12 * 2 * math.pi
            c.px(int(round(dx_ + (dr - 1) * math.sin(a))), int(round(dy_ - (dr - 1) * math.cos(a))), rgb('#2a2018'))
        c.rect(int(dx_), int(dy_) - 5, int(dx_), int(dy_), rgb('#1a1410'))          # (the page sets the hands)
        c.rect(int(dx_) - 3, int(dy_) - 2, int(dx_), int(dy_) - 2, rgb('#1a1410'))
        c.px(int(dx_), int(dy_), brass.hi)
        # the trunk, its glass door showing the pendulum
        c.part(mc.rows(cx0 + 2, 53, cx1 - 2, 88), mahog, hi='l', lo='rb', anchor=(cx0, 20))
        c.rect(cx0 + 2, 52, cx1 - 2, 52, shade(mahog.lo, 0.3))
        gx_, gy_, gw_, gh_ = GLASS
        c.part(mc.rows(gx_ - 1, gy_ - 1, gx_ + gw_, gy_ + gh_), Mat('#3a1a0c', hi='#6a3a1e', lo='#1e0a04'), hi='tl', lo='rb')
        for y in range(gy_, gy_ + gh_):
            for x in range(gx_, gx_ + gw_):
                c.px(x, y, mix(rgb('#1a100a'), rgb('#2e1e12'), (y - gy_) / gh_))
        px_, py_ = PIVOT
        c.rect(int(px_), py_, int(px_), py_ + 20, rgb('#b8a060'))
        c.part(mc.ellipse(px_, py_ + 22, 3, 3), brass, hi='tl', lo='rb')
        c.rect(gx_ + 1, gy_ + 1, gx_ + 1, gy_ + 9, rgb('#5a4a3a'))                  # a glint down the glass
        # the base: a raised panel, bracket feet
        c.part(mc.rows(cx0, 88, cx1, 102), mahog, hi='tl', lo='rb', anchor=(cx0, 20))
        c.part(mc.rows(cx0 + 4, 91, cx1 - 4, 99), Mat(mahog.base, hi=shade(mahog.base, 0.25), lo=mahog.hi), hi='tl', lo='rb')
        c.rect(cx0 - 1, 88, cx1 + 1, 88, mahog.hi)
        for fxx in (cx0, cx1 - 3):
            c.part(mc.rows(fxx, 103, fxx + 3, 104), Mat('#3a160a', hi='#5a2a14', lo='#1e0a04'), hi='t', lo='b')
    mc.drop(CLOCK[0], CLOCK[1], 105, 0.45, 3)
    mc.put(base, grandfather, shadow=True)
    mc.block(CLOCK[0], 96, CLOCK[1], 104)
    T['clock'] = dict(dial=list(DIAL), pivot=list(PIVOT), len=22, bob=3, glass=list(GLASS), box=[CLOCK[0] - 1, 18, CLOCK[1] - CLOCK[0] + 3, 88])

    # ═════════════ the ladder's brass rail along the left-hand case ═════════════
    def rail(c):
        ry = RAIL[2]
        for x in range(RAIL[0] - 2, RAIL[1] + art.LW + 3):
            c.px(x, ry, brass.hi); c.px(x, ry + 1, brass.lo)
        for x in (RAIL[0] - 2, (RAIL[0] + RAIL[1] + art.LW) // 2, RAIL[1] + art.LW + 2):
            c.rect(x, ry - 2, x + 1, ry + 3, brass.base); c.px(x, ry - 2, brass.hi)
    mc.put(base, rail)
    T['ladder'] = dict(x0=RAIL[0], x1=RAIL[1], top=RAIL[2] - 1, size=[art.LW, art.LH], foot=RAIL[2] - 1 + art.LH)

    # ═════════════ by the fire: the wingback chairs, the footstool, the cat ═════════════
    wing = Mat('#6a1a1c', hi='#9a3030', lo='#3a0a0c')
    n0 = len(L['seats'])
    side_chair(206, 108, True, wing)
    side_chair(334, 108, False, wing)
    T['wingbacks'] = [n0, n0 + 1]
    # the wings: side on, a panel standing forward from the back, one outline with it: its top edge falls away from the
    # back's top (y 106) to the front, the front corner rounded, and the front edge runs straight down into the arm (y 116)
    # (they used to start two rows over the back and bulge out at the top, which stood up off the chair like a spike)
    TOP = [106, 106, 107, 107, 108, 109]                                 # the wing's top, column by column out from the back
    def wings(c):
        for (bx, d) in ((212, 1), (351, -1)):                            # (from each back's front column: x 212 and 351)
            for i, top in enumerate(TOP):
                x = bx + i * d
                for y in range(top, 117):
                    col = wing.base
                    if i == len(TOP) - 1 or (i == len(TOP) - 2 and y == top):
                        col = wing.lo if d > 0 else wing.hi            # the front edge, lit or in shade as the chair is
                    if y == top:
                        col = tint(wing.hi, 0.15)                       # the top, catching the firelight
                    elif i == 0 and y > 109:
                        col = shade(wing.base, 0.12)                    # the fold where the wing meets the back
                    c.px(x, y, col)
    mc.put(base, wings)

    def footstool(c):
        leather = Mat('#4a2414', hi='#7a3e22', lo='#2a120a')
        c.part([(127, 262, 284)] + mc.rows(261, 128, 285, 131), Mat('#6a3418', hi='#9a5430', lo='#4a2414'), hi='t', lo='')
        for bx in range(265, 284, 5):
            c.px(bx, 129, leather.lo); c.px(bx, 128, tint(leather.hi, 0.2))
        c.part(mc.rows(261, 132, 285, 136), leather, hi='t', lo='rb')
        for x in range(262, 285, 2):
            c.px(x, 135, rgb('#d8b048'))
        for lx in (263, 282):
            c.rect(lx, 137, lx + 1, 139, rgb('#2a140a')); c.px(lx, 137, rgb('#5a3018'))
    mc.drop(261, 285, 140, 0.35, 2)
    mc.put(base, footstool, shadow=True)
    mc.block(261, 127, 285, 139)

    # the cushion by the hearth: the cat asleep on it is the house's own pet drawing (TuhTuh's sheet, laid on by the page)
    kx, ky = 306, 116

    def cushion(c):
        vel = Mat('#2a4a7a', hi='#4a6aa8', lo='#142848')
        c.part(mc.ellipse(kx, ky, 10, 3.6), vel, hi='tl', lo='rb')
        for (tx, ty) in ((kx - 10, ky + 1), (kx + 10, ky + 1), (kx - 8, ky + 3), (kx + 8, ky + 3)):
            c.px(tx, ty, rgb('#e8c060')); c.px(tx, ty + 1, rgb('#a88030'))
        c.px(kx - 4, ky - 1, vel.hi); c.px(kx - 3, ky - 2, tint(vel.hi, 0.3))
    mc.drop(kx - 9, kx + 9, ky + 4, 0.35, 2)
    mc.put(base, cushion)
    T['cat'] = dict(box=[kx - 11, ky - 9, 23, 14], at=[kx, ky], foot=[kx - 2, ky + 18])
    mc.block(kx - 9, ky - 2, kx + 9, ky + 3)
    mc.light(cx_f, 124, 100, 36, '#ffa050', 0.12)

    # ═════════════ the chess table, its two chairs, the plaque ═════════════
    chess_leather = Mat('#1e4a34', hi='#33704e', lo='#0e2a1a')
    n0 = len(L['seats'])
    side_chair(232, 190, True, chess_leather)
    side_chair(304, 190, False, chess_leather)
    chess_seats = [n0, n0 + 1]
    L['seats'][n0]['ax'], L['seats'][n0]['ay'] = 244, 240
    L['seats'][n0 + 1]['ax'], L['seats'][n0 + 1]['ay'] = 316, 240
    t0, t1, ttop = CHESS

    mini_board = []

    def chess_table(c):
        wal = Mat('#4a2814', hi='#7a4a26', lo='#2a140a', pat=mc.grain(117, depth=0.1))
        c.part(mc.rows(t0, ttop, t1, ttop + 18), wal, hi='t', lo='', anchor=(t0, ttop))
        c.rect(t0 + 2, ttop + 1, t1 - 2, ttop + 1, tint(wal.hi, 0.15))
        # the inlaid board, with a satinwood stringing round it (the page lays the pieces on it)
        bx, by, bw, bh = BOARD
        c.rect(bx - 2, by - 1, bx + bw + 1, by + bh, rgb('#e8d098'))
        c.rect(bx - 1, by, bx + bw, by + bh - 1, rgb('#2a1408'))
        for r in range(8):
            for f in range(8):
                light = (r + f) % 2 == 0
                c.rect(bx + f * 4, by + r * 2, bx + f * 4 + 3, by + r * 2 + 1, rgb('#d8b478') if light else rgb('#5a2e14'))
                c.px(bx + f * 4, by + r * 2, rgb('#ead0a0') if light else rgb('#6e3c1c'))
        mini_board.append(c.a[by - 3:by + bh, bx:bx + bw].copy())       # (the empty board, for the page to set the men on)
        # the starting position, small (the page draws the game as it stands)
        for f in range(8):
            for r, col in ((0, '#1e1410'), (1, '#1e1410'), (6, '#f8f0dc'), (7, '#f8f0dc')):
                x, y = bx + f * 4 + 1, by + r * 2
                c.rect(x, y - 1, x + 1, y + 1, rgb(col))
                c.px(x, y - 2 if r in (0, 7) and f in (3, 4) else y - 1, rgb(col))
        # the apron, a drawer with a brass pull; the pedestal on three claw feet
        c.part(mc.rows(t0 + 1, ttop + 19, t1 - 1, ttop + 22), Mat(wal.lo, hi=wal.base, lo=shade(wal.lo, 0.3)), hi='t', lo='b')
        c.rect(278, ttop + 20, 282, ttop + 20, brass.hi)
        c.part(mc.rows(276, ttop + 23, 284, ttop + 31), wal, hi='l', lo='r')
        c.rect(275, ttop + 26, 285, ttop + 27, wal.hi)
        for (fx_, d) in ((266, -1), (280, 0), (294, 1)):
            c.part(mc.rows(min(fx_, 280) - (0 if d else 2), ttop + 32, max(fx_, 280) + (0 if d else 2), ttop + 34), Mat(wal.base, hi=wal.hi, lo=wal.lo), hi='t', lo='b')
            c.px(fx_ + 2 * d, ttop + 34, brass.base)
    mc.drop(262, 298, ttop + 35, 0.4, 2)
    mc.put_over(chess_table, ttop + 35, shadow=True)
    mc.block(t0, ttop + 16, t1, ttop + 34)
    T['chess'] = dict(seats=chess_seats, table=[t0 - 2, ttop - 6, t1 - t0 + 5, 42], board=list(BOARD), z=ttop + 35)
    mc.light(280, 206, 70, 40, '#ffd8a0', 0.1)

    # the brass plaque of the standings, on a little oak stand
    def plaque(c):
        c.part(mc.rows(352, 208, 386, 222), Mat('#4a2814', hi='#7a4a26', lo='#2a140a'), hi='tl', lo='rb')
        c.part(mc.rows(354, 210, 384, 220), Mat('#c9a13a', hi='#f4d886', lo='#8a6a1a'), hi='tl', lo='rb')
        for y in (212, 215, 218):
            c.rect(357, y, 381, y, rgb('#a8842a'))
        c.px(355, 211, rgb('#fff0b0')); c.px(383, 219, rgb('#7a5a12'))
        c.part(mc.rows(366, 223, 372, 236), Mat('#4a2814', hi='#7a4a26', lo='#2a140a'), hi='l', lo='r')
        c.part(mc.rows(360, 237, 378, 239), Mat('#4a2814', hi='#7a4a26', lo='#2a140a'), hi='t', lo='b')
    mc.drop(360, 378, 240, 0.35, 2)
    mc.put_over(plaque, 240, shadow=True)
    mc.block(360, 232, 378, 239)
    T['plaque'] = dict(box=[350, 206, 38, 34], plate=[355, 210, 29, 11], foot=[369, 250])

    # ═════════════ the reading table, its lamps, its chairs ═════════════
    rx0, rx1, rtop = 62, 188, 254
    green_leather = Mat('#24442e', hi='#3a6646', lo='#122418')
    far = [84, 125, 166]

    def far_chair(c, sx_):
        back = Mat('#24442e', hi='#3a6646', lo='#122418', pat=mc.weave(118, 0.05))
        c.part([(228, sx_ - 6, sx_ + 6), (229, sx_ - 8, sx_ + 8)] + mc.rows(sx_ - 9, 230, sx_ + 9, 252), back, hi='tl', lo='rb', anchor=(0, 0))
        for y in range(231, 252, 5):
            for x in range(sx_ - 6, sx_ + 7, 4):
                c.px(x, y, back.lo); c.px(x, y - 1, back.hi)
        for x in range(sx_ - 8, sx_ + 9, 2):
            c.px(x, 251, rgb('#d8b048'))
        c.rect(sx_ - 10, 229, sx_ - 10, 252, doak.base); c.rect(sx_ + 10, 229, sx_ + 10, 252, doak.lo)
    for sx_ in far:
        mc.put(base, lambda c, sx_=sx_: far_chair(c, sx_))
        L['seats'].append(dict(x=sx_, y=262, ax=sx_, ay=222, pose='front', flip=False, hit=[sx_ - 11, 222, 22, 40]))
        mc.block(sx_ - 9, 238, sx_ + 9, 253)
    T['reading'] = list(range(len(L['seats']) - 3, len(L['seats'])))

    def reading_table(c):
        top = Mat('#5a3418', hi='#8a5428', lo='#341c0a', pat=mc.grain(119, depth=0.1))
        c.part(mc.rows(rx0, rtop, rx1, rtop + 11), top, hi='t', lo='', anchor=(rx0, rtop))
        # the leather writing surface, tooled in gold
        c.rect(rx0 + 5, rtop + 2, rx1 - 5, rtop + 9, green_leather.base)
        c.rect(rx0 + 6, rtop + 3, rx1 - 6, rtop + 3, rgb('#b89838')); c.rect(rx0 + 6, rtop + 8, rx1 - 6, rtop + 8, rgb('#8a6a20'))
        for y in range(rtop + 4, rtop + 8):
            for x in range(rx0 + 6, rx1 - 5):
                if (x + y) % 3 == 0:
                    c.px(x, y, shade(green_leather.base, 0.08))
        c.part(mc.rows(rx0 + 1, rtop + 12, rx1 - 1, rtop + 16), Mat(top.lo, hi=top.base, lo=shade(top.lo, 0.35)), hi='t', lo='b')
        for x in range(rx0 + 20, rx1 - 10, 32):
            c.rect(x, rtop + 14, x + 4, rtop + 14, brass.hi)
        for lx in (rx0 + 2, rx1 - 5):                                           # turned legs
            for y in range(rtop + 17, rtop + 30):
                wdt = 1 if (y - rtop) % 5 in (0, 1) else 2
                c.rect(lx + 1 - (wdt - 1), y, lx + 2 + (wdt - 1), y, top.base)
                c.px(lx + 1 - (wdt - 1), y, top.hi)
        # what is on it: two banker's lamps, open books, a stack, an inkwell and a quill, a magnifying glass
        for lx in (100, 152):
            c.part(mc.rows(lx - 4, rtop + 4, lx + 4, rtop + 6), brass, hi='t', lo='b')
            c.rect(lx, rtop - 4, lx, rtop + 3, brass.base); c.px(lx + 1, rtop - 4, brass.lo)
            gl = Mat('#1e7a46', hi='#5ad08a', lo='#0a3a1e')
            c.part([(rtop - 10, lx - 5, lx + 5), (rtop - 9, lx - 6, lx + 6), (rtop - 8, lx - 7, lx + 7), (rtop - 7, lx - 7, lx + 7)], gl, hi='t', lo='b')
            c.rect(lx - 6, rtop - 6, lx + 6, rtop - 6, rgb('#fff2c0'))          # the light under the shade
            c.rect(lx - 3, rtop - 9, lx + 2, rtop - 9, tint(gl.hi, 0.3))
            c.rect(lx - 2, rtop - 5, lx - 2, rtop - 3, brass.lo)               # the pull chain
        for ox in (78, 126, 168):                                               # open books on the leather
            c.rect(ox - 6, rtop + 4, ox - 1, rtop + 8, rgb('#f2ead8')); c.rect(ox, rtop + 4, ox + 5, rtop + 8, rgb('#e2d8c0'))
            c.rect(ox - 1, rtop + 4, ox, rtop + 8, rgb('#a8987a'))
            for y in (rtop + 5, rtop + 7):
                c.rect(ox - 5, y, ox - 2, y, rgb('#9a8e78')); c.rect(ox + 1, y, ox + 4, y, rgb('#9a8e78'))
        art.lying(c, 112, 9, rtop + 5, '#7a1e1e', 21); art.lying(c, 113, 8, rtop + 3, '#2c4a6c', 22); art.lying(c, 112, 9, rtop + 1, '#a8844c', 23)
        c.part(mc.rows(141, rtop + 4, 144, rtop + 7), Mat('#1e1e2a', hi='#4a4a5a', lo='#0e0e14'), hi='tl', lo='rb')
        for k in range(6):
            c.px(144 + k, rtop + 3 - k // 2, rgb('#f2f0e8') if k > 1 else rgb('#c8c0b0'))   # the quill
        for a in range(10):
            t = a / 10 * 2 * math.pi
            c.px(int(round(181 + 2 * math.cos(t))), int(round(rtop + 5 + 1.6 * math.sin(t))), brass.base)
        c.rect(183, rtop + 7, 185, rtop + 8, rgb('#3a2010'))
        for lx in (100, 152):                                                   # the pool of light each lamp throws on the table
            for y in range(rtop, rtop + 12):
                for x in range(lx - 24, lx + 25):
                    d = ((x - lx) / 24) ** 2 + ((y - rtop - 5) / 7) ** 2
                    if d < 1 and c.get(x, y):
                        c.px(x, y, mix(c.get(x, y), rgb('#ffe6a8'), 0.32 * (1 - d)))
    mc.drop(rx0 + 1, rx1 - 1, rtop + 30, 0.4, 3)
    mc.put_over(reading_table, rtop + 30, shadow=True)
    mc.block(rx0, rtop + 2, rx1, rtop + 29)
    for lx in (100, 152):
        mc.light(lx, rtop - 2, 46, 26, '#ffe2a0', 0.24)
        mc.pool(lx, rtop + 28, 44, 14, '#ffe0a0', 0.2)
    # the near chairs, their backs to us: a leather seat behind the sitter, a shaped and buttoned back in front of them
    def near_seat(c, sx_, y):
        c.part([(y - 10, sx_ - 9, sx_ + 9)] + mc.rows(sx_ - 11, y - 9, sx_ + 11, y - 3), Mat(green_leather.hi, hi=tint(green_leather.hi, 0.2), lo=green_leather.base), hi='t', lo='b')
        c.rect(sx_ - 8, y - 9, sx_ + 8, y - 9, tint(green_leather.hi, 0.3))

    def near_back(c, sx_, y):
        frame = Mat('#4a2414', hi='#7a3e22', lo='#2a120a')
        c.part([(y - 4, sx_ - 6, sx_ + 6), (y - 3, sx_ - 8, sx_ + 8), (y - 2, sx_ - 9, sx_ + 9)] + mc.rows(sx_ - 10, y - 1, sx_ + 10, y + 9), frame, hi='tl', lo='rb')
        lea = Mat(green_leather.base, hi=green_leather.hi, lo=green_leather.lo, pat=mc.weave(125, 0.05))
        c.part([(y - 2, sx_ - 6, sx_ + 6), (y - 1, sx_ - 8, sx_ + 8)] + mc.rows(sx_ - 8, y, sx_ + 8, y + 7), lea, hi='t', lo='b', anchor=(0, 0))
        for by in (y + 1, y + 5):
            for bx in range(sx_ - 6 + (2 if by == y + 5 else 0), sx_ + 7, 4):
                c.px(bx, by, green_leather.lo); c.px(bx, by - 1, tint(green_leather.hi, 0.2))
        for x in range(sx_ - 8, sx_ + 9, 2):
            c.px(x, y + 8, rgb('#d8b048'))
        c.rect(sx_ - 10, y + 10, sx_ + 10, y + 11, frame.lo)
        for lx in (sx_ - 9, sx_ + 8):
            c.rect(lx, y + 12, lx + 1, y + 15, frame.base); c.px(lx, y + 12, frame.hi); c.px(lx + 1, y + 15, shade(frame.lo, 0.3))
    for sx_ in far:
        cy_ = rtop + 38
        mc.put(base, lambda c, sx_=sx_, cy_=cy_: near_seat(c, sx_, cy_), shadow=True)
        mc.drop(sx_ - 10, sx_ + 10, cy_ + 16, 0.35, 2)
        mc.put_over(lambda c, sx_=sx_, cy_=cy_: near_back(c, sx_, cy_), cy_ + 15)
        mc.block(sx_ - 11, cy_ - 10, sx_ + 11, cy_ + 15)
        L['seats'].append(dict(x=sx_, y=cy_ + 2, ax=sx_, ay=cy_ + 26, pose='back', flip=False, hit=[sx_ - 12, cy_ - 30, 24, 46]))
        T['reading'].append(len(L['seats']) - 1)

    def lat_small(x, y):
        u, v = (x - 120) % 8, (y - 150) % 8
        return 2 if (u, v) == (4, 4) else 1 if (u + v) % 8 == 0 else 0
    mc.rug(122, 150, 198, 190, rgb('#6a3a14'), rgb('#1e3a34'), rgb('#c8983a'), lat_small, 127)
    # ═════════════ the lectern with the great dictionary ═════════════
    def lectern(c):
        lx, ly = 160, 146
        o = Mat('#5a3418', hi='#8a5428', lo='#341c0a')
        c.part([(ly + 6, lx - 12, lx + 12)] + mc.rows(lx - 13, ly + 7, lx + 13, ly + 12), o, hi='t', lo='b')
        c.rect(lx - 11, ly, lx - 1, ly + 7, rgb('#f2ead8')); c.rect(lx + 1, ly, lx + 11, ly + 7, rgb('#e6dcc4'))
        c.rect(lx, ly - 1, lx, ly + 7, rgb('#a8987a'))
        c.px(lx - 11, ly, rgb('#d8ccb0')); c.px(lx + 11, ly, rgb('#d8ccb0'))
        for y in range(ly + 1, ly + 7, 2):
            c.rect(lx - 9, y, lx - 2, y, rgb('#a89a80')); c.rect(lx + 2, y, lx + 9, y, rgb('#a89a80'))
        c.rect(lx - 12, ly + 1, lx - 12, ly + 7, rgb('#6a1a1a')); c.rect(lx + 12, ly + 1, lx + 12, ly + 7, rgb('#6a1a1a'))   # the binding
        c.rect(lx + 3, ly + 7, lx + 3, ly + 14, rgb('#c8282a'))                  # a ribbon marker
        c.part(mc.rows(lx - 2, ly + 13, lx + 2, ly + 30), o, hi='l', lo='r')
        for y in (ly + 16, ly + 22):
            c.rect(lx - 3, y, lx + 3, y, o.hi)
        c.part(mc.rows(lx - 9, ly + 31, lx + 9, ly + 33), o, hi='t', lo='b')
    mc.drop(151, 169, 180, 0.4, 2)
    mc.put_over(lectern, 180, shadow=True)
    mc.block(151, 170, 169, 179)
    T['dictionary'] = [146, 142, 28, 40]

    # ═════════════ the right: the card catalogue, a reading chair under a lamp, the globe, the drinks trolley ═════════════
    def catalogue(c):
        x0, x1, top = 484, 516, 116
        o = Mat('#6a4226', hi='#8e5e36', lo='#432814', pat=mc.grain(120, depth=0.08))
        c.part(mc.rows(x0 - 1, top, x1 + 1, top + 5), o, hi='t', lo='', anchor=(x0, top))
        c.part(mc.rows(x0, top + 6, x1, top + 42), o, hi='l', lo='rb', anchor=(x0, top))
        for r in range(6):
            for k in range(4):
                dx0_, dy0_ = x0 + 2 + k * 8, top + 8 + r * 5
                c.part(mc.rows(dx0_, dy0_, dx0_ + 6, dy0_ + 3), Mat('#7a5030', hi='#a87444', lo='#4a2c16'), hi='tl', lo='rb')
                c.rect(dx0_ + 2, dy0_ + 1, dx0_ + 4, dy0_ + 1, rgb('#f2ead0') if hsh(r, k, 121) % 5 else rgb('#d8c8a0'))   # the label in its brass holder
                c.px(dx0_ + 1, dy0_ + 1, brass.base); c.px(dx0_ + 5, dy0_ + 1, brass.base)
                c.px(dx0_ + 3, dy0_ + 2, brass.hi)
        # one drawer left pulled out a little, cards showing
        dx0_, dy0_ = x0 + 2 + 2 * 8, top + 8 + 2 * 5
        c.rect(dx0_ + 1, dy0_ - 2, dx0_ + 5, dy0_ - 1, rgb('#f2ead8')); c.px(dx0_ + 2, dy0_ - 2, rgb('#c8bca0'))
        for lx in (x0 + 1, x1 - 2):
            c.rect(lx, top + 43, lx + 1, top + 46, doak.lo)
        # a pot of pencils and a little lamp on top
        c.rect(x0 + 4, top - 4, x0 + 7, top + 1, rgb('#2a4a6a')); c.px(x0 + 5, top - 6, rgb('#e8c040')); c.px(x0 + 6, top - 7, rgb('#e8c040')); c.px(x0 + 4, top - 5, rgb('#c84a3a'))
    mc.drop(484, 516, 163, 0.4, 3)
    mc.put_over(catalogue, 163, shadow=True)
    mc.block(484, 128, 516, 162)
    T['catalogue'] = [482, 108, 37, 56]

    def lat_corner(x, y):
        u, v = (x - 398) % 10, (y - 180) % 10
        if (u, v) == (5, 5):
            return 2
        return 1 if u == v or u == 10 - v else 0
    mc.rug(398, 180, 518, 264, rgb('#5a1a2a'), rgb('#d8b060'), rgb('#1e3a34'), lat_corner, 126)
    n0 = len(L['seats'])
    side_chair(470, 190, False, Mat('#6a3a1e', hi='#9a5a30', lo='#3e2010'))

    def wine_table(c):
        o = Mat('#5a2a14', hi='#8a4a26', lo='#341608')
        tx, ty = 450, 204
        c.part(mc.ellipse(tx, ty, 8, 3), o, hi='tl', lo='rb')
        c.rect(tx - 1, ty + 3, tx + 1, ty + 13, o.base); c.px(tx - 1, ty + 4, o.hi)
        c.rect(tx - 5, ty + 13, tx + 5, ty + 14, o.lo); c.px(tx - 5, ty + 13, o.hi)
        c.part(mc.ellipse(tx - 3, ty - 1, 2.4, 1.2), Mat('#f2f0ea', hi='#ffffff', lo='#c8c4b8'), hi='t', lo='b')   # a teacup on its saucer
        c.rect(tx - 4, ty - 3, tx - 2, ty - 2, rgb('#f2f0ea')); c.px(tx - 3, ty - 3, rgb('#8a5a2a')); c.px(tx - 1, ty - 3, rgb('#c8c4b8'))
        art.lying(c, tx + 1, 6, ty - 1, '#2c4a6c', 41); art.lying(c, tx + 2, 5, ty - 3, '#7a1e1e', 42)
        c.rect(tx + 3, ty - 6, tx + 4, ty - 4, rgb('#e8e0c8'))            # reading glasses folded on top
    mc.drop(444, 456, 219, 0.35, 2)
    mc.put_over(wine_table, 219, shadow=True)
    mc.block(443, 210, 457, 218)
    T['armchair'] = n0
    mc.put_over(lambda c: floor_lamp(c, 507, 166, 222), 223, shadow=True)
    mc.block(502, 214, 512, 222)
    mc.light(507, 186, 54, 42, '#ffd28a', 0.22)
    mc.pool(500, 216, 52, 22, '#ffcf80', 0.26)
    # a pile of books on the floor by it
    def pile(c, x0, y0, n, seed):
        for j in range(n):
            ww = 10 - hsh(j, seed, 122) % 3
            art.lying(c, x0 + hsh(j, seed, 123) % 3, ww, y0 - 2 * j, art.SPINES[hsh(j, seed, 124) % len(art.SPINES)], seed + j)
    mc.put_over(lambda c: pile(c, 486, 240, 5, 7), 241, shadow=True)
    mc.block(486, 232, 498, 240)

    # the globe on its stand (the page turns it)
    gx0, gy0 = GLOBE

    def globe_stand(c):
        m = Mat('#5a2a14', hi='#8a4a26', lo='#341608')
        gcx = gx0 + 12
        c.part(mc.ellipse(gcx, gy0 + 23, 6, 1.6), brass, hi='t', lo='b')
        c.part(mc.rows(gcx - 2, gy0 + 24, gcx + 2, gy0 + 32), m, hi='l', lo='r')
        c.rect(gcx - 3, gy0 + 27, gcx + 3, gy0 + 28, m.hi)
        for d in (-1, 0, 1):
            for k in range(5):
                c.px(gcx + d * (2 + k * 2), gy0 + 33 + k // 2, m.base if k < 4 else m.lo)
                c.px(gcx + d * (2 + k * 2) + (1 if d >= 0 else -1), gy0 + 33 + k // 2, m.lo if d > 0 else m.base)
            c.px(gcx + d * 11, gy0 + 35, brass.base)
    mc.drop(gx0 + 2, gx0 + 22, gy0 + 36, 0.4, 2)
    mc.put_over(globe_stand, gy0 + 36, shadow=True)
    gs = art.globe_sheet()
    globe_img = gs[:, 0:art.GW].copy()
    def globe_ball(c):
        for y in range(art.GH):
            for x in range(art.GW):
                if globe_img[y, x, 3]:
                    c.px(gx0 + x, gy0 + y, tuple(int(v) for v in globe_img[y, x, :3]))
    mc.put_over(globe_ball, gy0 + 36)
    mc.block(gx0 + 2, gy0 + 28, gx0 + 22, gy0 + 35)
    T['globe'] = dict(at=[gx0, gy0], box=[gx0 - 2, gy0 - 2, art.GW + 4, 40], foot=[gx0 + 12, gy0 + 46], z=gy0 + 36)

    # the drinks trolley: brass, two trays, the decanter and glasses on top
    def trolley(c):
        x0, x1, top = 452, 500, 274
        c.part(mc.rows(x0, top, x1, top + 8), Mat('#3a2010', hi='#5a3418', lo='#241208'), hi='', lo='')
        for x in range(x0, x1 + 1):
            c.px(x, top, brass.hi); c.px(x, top + 8, brass.base); c.px(x, top + 9, brass.lo)
        for y in range(top, top + 9):
            c.px(x0, y, brass.hi); c.px(x1, y, brass.lo)
        # the decanter: cut glass, amber whisky in it, its stopper
        dcx = 464
        for y in range(top - 9, top + 5):
            half = 1 if y < top - 6 else 3 if y < top - 4 else 4
            for x in range(dcx - half, dcx + half + 1):
                col = rgb('#d88a2a') if y > top - 3 else rgb('#e8eef4')
                if x == dcx - half:
                    col = tint(col, 0.4)
                elif x == dcx + half:
                    col = shade(col, 0.3)
                elif (x + y) % 3 == 0:
                    col = tint(col, 0.15)
                c.px(x, y, col)
        c.part(mc.ellipse(dcx, top - 11, 2, 1.6), Mat('#e8eef4', hi='#ffffff', lo='#a8b8c8'), hi='tl', lo='rb')
        # tumblers
        for tx in (476, 483, 490):
            c.rect(tx, top + 1, tx + 3, top + 5, rgb('#d8e4ec')); c.rect(tx, top + 1, tx, top + 5, rgb('#ffffff')); c.rect(tx + 3, top + 1, tx + 3, top + 5, rgb('#98a8b8'))
            c.rect(tx + 1, top + 4, tx + 2, top + 5, rgb('#d8902a')) if tx == 476 else None
        # a soda siphon
        c.rect(496, top - 6, 498, top + 5, rgb('#3a6a9a')); c.px(496, top - 6, rgb('#8ab8e0')); c.rect(495, top - 8, 499, top - 7, rgb('#c8ccd4'))
        # the legs, the lower tray with bottles lying on it, the wheels
        for lx in (x0, x1):
            c.rect(lx, top + 10, lx, top + 26, brass.base)
        c.rect(x0, top + 18, x1, top + 18, brass.hi); c.rect(x0, top + 19, x1, top + 21, rgb('#3a2010')); c.rect(x0, top + 22, x1, top + 22, brass.lo)
        for bx, col in ((458, '#2a5a2a'), (472, '#5a1a1a'), (486, '#d8c8a0')):
            c.rect(bx, top + 15, bx + 10, top + 17, rgb(col)); c.rect(bx + 11, top + 16, bx + 13, top + 16, rgb(col)); c.px(bx + 1, top + 15, tint(rgb(col), 0.4))
        for wx in (x0 - 1, x1 - 2):
            c.part(mc.ellipse(wx + 1.5, top + 28, 2, 2), Mat('#2a2a2a', hi='#5a5a5a', lo='#0a0a0a'), hi='tl', lo='rb')
    mc.drop(452, 500, 305, 0.4, 2)
    mc.put_over(trolley, 304, shadow=True)
    mc.block(452, 286, 500, 304)
    L['spots'] = [['fridge', 450, 258, 52, 48]]

    # ═════════════ books stacked on the floor here and there ═════════════
    for (px_, py_, n, sd) in ((194, 140, 4, 31), (372, 160, 6, 32), (36, 306, 3, 33), (214, 312, 5, 34), (410, 306, 4, 35)):
        mc.put_over(lambda c, px_=px_, py_=py_, n=n, sd=sd: pile(c, px_, py_, n, sd), py_ + 1, shadow=True)
        mc.block(px_, py_ - 2 * n + 2, px_ + 11, py_ + 1)

    # ═════════════ the rest ═════════════
    T['shelves'] = [[114, 12, 123, 65], [328, 12, 87, 65], [482, 12, 39, 65]]
    T['hiddenDoor'] = list(DOOR)
    # the reading nook: one seat, behind the secret door (only sat in while it is open: the page sends people there)
    L['seats'].append(dict(x=DOOR[0] + 17, y=98, ax=DOOR[0] + 17, ay=112, pose='front', flip=False, only=True, hit=[DOOR[0] + 17, 98, 0, 0]))
    T['nook'] = len(L['seats']) - 1
    T['status'] = 'In the library'
    T['sheets'] = dict(fire=[fw, fh, art.FIRE_FRAMES], globe=[art.GW, art.GH, art.GFRAMES], ladder=[art.LW, art.LH])

    fsheet = mc.Cv(fw * art.FIRE_FRAMES, fh)
    for f in range(art.FIRE_FRAMES):
        art.fire_frame(fsheet, f * fw, 0, fw, fh, in_fire, f)
    EXTRA['fire'] = fsheet.a
    EXTRA['globe'] = gs
    EXTRA['ladder'] = art.ladder()
    EXTRA['leads'] = lc.a
    EXTRA['door'] = door_img
    EXTRA['nook'] = nook_img
    EXTRA['miniboard'] = mini_board[0]
    EXTRA['men'] = art.men_sheet()
    EXTRA['board'] = art.big_board()
    T['sheets']['men'] = [art.MW, art.MH]
    T['sheets']['board'] = [art.BW, art.BSQ, art.BFR]

    L['stands'] += [dict(x=132, y=196, face='right'), dict(x=196, y=168, face='down'), dict(x=384, y=184, face='left'),
                    dict(x=412, y=132, face='up'), dict(x=300, y=290, face='up'), dict(x=250, y=300, face='left'),
                    dict(x=370, y=286, face='left'), dict(x=440, y=196, face='left'), dict(x=180, y=120, face='up')]


EXTRA = {}
