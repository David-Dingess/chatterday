"""The gas station's own kit, for scripts/basement/gasstation.py (a file starting with _ is not a fit-out: the basement
script skips it). Each function returns a canvas of its own (mc.Cv), drawn in the house style: lit from the top left, a
lit edge and a shaded one on every part, texture in the material; the outline is put on when it is placed. They are drawn
in their own colours, as if by day: the scene lays the night's light over everything at the end (gasstation.py relight).

    import: spec_from_file_location on this file, then art.setup(mc) once before using anything here."""
import importlib.util as _iu
import math
import os as _os

mc = rgb = mix = shade = tint = Mat = Cv = rows = ellipse = hsh = noise = None

_s = _iu.spec_from_file_location('diner_art', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_diner_art.py'))
_d = _iu.module_from_spec(_s)
_s.loader.exec_module(_d)
TINY = _d.TINY


def setup(m):
    global mc, rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise
    mc = m
    rgb, mix, shade, tint, Mat, Cv, rows, ellipse, hsh, noise = m.rgb, m.mix, m.shade, m.tint, m.Mat, m.Cv, m.rows, m.ellipse, m.hsh, m.noise
    _d.setup(m)


# (a V that does not read as a U at this size)
OWN = {'V': '101 101 101 010 010'}


def tiny(c, x, y, text, col):
    """Three-by-five letters (the diner's, each checked at size; a V of our own)."""
    col = rgb(col) if isinstance(col, str) else col
    for ch in text:
        for r, ln in enumerate((OWN.get(ch) or TINY[ch]).split()):
            for i, b in enumerate(ln):
                if b == '1':
                    c.px(x + i, y + r, col)
        x += 4


def tiny_w(text):
    return len(text) * 4 - 1


def line(c, x0, y0, x1, y1, col, every=1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(0, int(n) + 1, every):
        c.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), col)


_M = None


def mats():
    global _M
    if _M is None:
        _M = dict(
            steel=Mat('#a8b0ba', hi='#dde3ea', lo='#5e6670'),
            dark=Mat('#3a3e48', hi='#5e6472', lo='#1e2028'),
            white=Mat('#e8eaee', hi='#ffffff', lo='#a4a8b2'),
            red=Mat('#d02a2a', hi='#ff5a4a', lo='#7a1414'),
            blue=Mat('#2a5ab8', hi='#5a8ae8', lo='#16306a'),
            yellow=Mat('#f2c230', hi='#ffe27a', lo='#a87a10'),
            green=Mat('#2e7a4a', hi='#4fa86a', lo='#184a2c'),
            conc=Mat('#a8a498', hi='#c8c4b8', lo='#6e6a62'),
            black=Mat('#26262c', hi='#4a4a54', lo='#121216'),
            glass=Mat('#bcd8e4', hi='#ffffff', lo='#7a9aaa'),
        )
    return _M


# ══════════ the forecourt ══════════

PUMP_W, PUMP_H = 26, 42
DISPLAYS = ((3, 11, 9, 6), (14, 11, 9, 6))         # the two sides' readouts on the dispenser's face: x, y, w, h (the page fills them)


def pump(nums=(1, 2)):
    """A dispenser seen from the front and a little above: a steel plinth on the island, a white cabinet with the
    brand's red band, a lit red header with a white stripe and GAS, two black readouts side by side (one for each side's
    hose: the page lights them and writes the dollars over the pump), the grade buttons, a card reader, the pump
    numbers on yellow plates (`nums`, left and right); a holster on each flank, empty (the page draws the nozzles, hung
    up or out on their hoses). PUMP_W x PUMP_H; its foot is the middle of its bottom row."""
    m = mats()
    c = Cv(PUMP_W, PUMP_H)
    w = PUMP_W
    c.part(rows(3, 0, w - 4, 2), Mat('#c8ccd4', hi='#f2f4f8', lo='#8a8e98'), hi='t', lo='b')        # its top, from above
    c.part(rows(2, 3, w - 3, 9), Mat('#d82a2a', hi='#ff6a5a', lo='#8a1414'), hi='tl', lo='rb')      # the header, lit
    tiny(c, w // 2 - 5, 4, 'GAS', '#fff4e0')
    c.rect(3, 9, w - 4, 9, rgb('#ffd23a'))
    c.part(rows(2, 10, w - 3, 35), Mat('#e6e8ec', hi='#ffffff', lo='#9ea2ac'), hi='tl', lo='rb')    # the face
    for y in range(11, 35):
        if (y * 3) % 17 == 0:
            c.rect(3, y, w - 4, y, rgb('#eef0f4'))
    for (x, y, dw, dh) in DISPLAYS:                                                                # the readouts
        c.part(rows(x - 1, y - 1, x + dw, y + dh), m['steel'], hi='tl', lo='rb')
        c.rect(x, y, x + dw - 1, y + dh - 1, rgb('#101814'))
        c.rect(x + 1, y + 1, x + dw - 2, y + 1, rgb('#1c2a22'))
    for k, col in enumerate(('#3a9a4a', '#e0a020', '#c8262e')):                                   # the grade buttons
        for x0 in (4, 15):
            c.rect(x0 + k * 3, 19, x0 + k * 3 + 1, 20, rgb(col)); c.px(x0 + k * 3, 19, tint(rgb(col), 0.4))
    c.rect(2, 22, w - 3, 24, rgb('#d02a2a')); c.rect(2, 22, w - 3, 22, rgb('#ff6a5a')); c.rect(2, 24, w - 3, 24, rgb('#8a1414'))
    c.part(rows(10, 26, 15, 31), m['dark'], hi='tl', lo='rb')                                     # the card reader
    c.rect(11, 27, 14, 27, rgb('#5ae06a')); c.rect(11, 29, 14, 29, rgb('#101014'))
    for x0, n in ((3, nums[0]), (18, nums[1])):                                                     # the pump numbers
        c.rect(x0, 26, x0 + 4, 32, rgb('#f2c230')); c.rect(x0, 26, x0 + 4, 26, rgb('#ffe27a'))
        tiny(c, x0 + 1, 27, str(n), '#1a1a20')
    c.px(19, 34, rgb('#b8b4a8')); c.px(20, 33, rgb('#c8c4b8'))
    for hx in (0, w - 2):                                                                          # the holsters
        c.part(rows(hx, 13, hx + 1, 21), m['dark'], hi='l', lo='r')
    c.part(rows(1, 36, w - 2, PUMP_H - 1), m['steel'], hi='t', lo='rb')                          # the plinth, scuffed
    for x in range(3, w - 3, 3):
        c.px(x, 38, rgb('#7a828c'))
    c.rect(3, PUMP_H - 2, w - 4, PUMP_H - 2, rgb('#4a525c'))
    return c


# where on the dispenser each side's hose leaves it (its top corners) and its holster is
HOSE = ((1, 12), (PUMP_W - 2, 12))
HOLSTER = ((0, 14), (PUMP_W - 2, 14))


def nozzles():
    """The nozzle, for the page: [hung in its holster (left side, right side), held out]: 6 x 9 each, on a sheet 18 x 9.
    Black rubber grip, a steel spout, the green boot of the vapour seal."""
    c = Cv(18, 9)
    for k, flip in enumerate((False, True)):
        t = Cv(6, 9)
        t.part(rows(1, 0, 4, 5), Mat('#26262c', hi='#4a4a54', lo='#121216'), hi='tl', lo='rb')    # the grip
        t.rect(2, 1, 2, 4, rgb('#5a5a66'))
        t.part(rows(1, 6, 3, 7), Mat('#3a9a4a', hi='#6ac87a', lo='#1e5a2a'), hi='t', lo='b')     # the boot
        t.rect(2, 8, 2, 8, rgb('#b8c0ca'))                                                        # the spout's tip
        c.paste(t.flipped() if flip else t, k * 6, 0)
    t = Cv(6, 9)
    t.part(rows(0, 1, 3, 4), Mat('#26262c', hi='#4a4a54', lo='#121216'), hi='tl', lo='rb')
    t.rect(1, 5, 2, 7, rgb('#3a3a44'))                                                            # the trigger guard
    t.part(rows(4, 1, 5, 2), Mat('#3a9a4a', hi='#6ac87a', lo='#1e5a2a'), hi='t', lo='b')
    c.paste(t, 12, 0)
    return c


def island(w, h):
    """A pump island: a raised concrete kerb, its edges painted yellow, seen from above and in front (its top, then its
    front face), a steel bollard at each end, a squeegee bucket and a paper-towel box on a post, a bin."""
    m = mats()
    c = Cv(w, h)
    top = h - 5
    for y in range(0, top):
        for x in range(0, w):
            col = rgb('#b8b4a8') if (x + y) % 3 else rgb('#aeaa9e')
            if hsh(x, y, 401) % 13 == 0:
                col = shade(col, 0.1)
            if x < 2 or x >= w - 2 or y < 2:
                col = rgb('#f2c230') if (x + y) % 2 else rgb('#e8b820')
            if x == 0 or y == 0:
                col = rgb('#ffe27a')
            c.px(x, y, col)
    for y in range(top, h):
        for x in range(0, w):
            col = rgb('#e0b020') if y == top else rgb('#c8981a') if y < h - 1 else rgb('#6a5010')
            if (x // 4 + y) % 7 == 0 and y > top:
                col = shade(col, 0.12)                                                    # chipped paint
            c.px(x, y, col)
    return c


def bollard():
    """A steel bollard, filled and painted yellow, a black band; 6 x 16."""
    c = Cv(6, 16)
    c.part(ellipse(2.5, 1.5, 2.6, 1.4), Mat('#ffe27a', hi='#fff4c0', lo='#c89a20'), hi='t', lo='b')
    c.part(rows(0, 2, 5, 15), Mat('#f2c230', hi='#ffe27a', lo='#a87a10'), hi='l', lo='r')
    c.rect(0, 6, 5, 7, rgb('#26262c')); c.rect(0, 6, 1, 6, rgb('#4a4a54'))
    c.rect(1, 12, 1, 13, rgb('#c89a20'))
    return c


def bucket():
    """The squeegee bucket on its stand by the pump: blue, the squeegee's handle up out of it; 8 x 14."""
    c = Cv(9, 15)
    c.part(rows(4, 0, 4, 6), Mat('#2a2a30', hi='#5a5a66', lo='#121216'), hi='l', lo='r')       # the handle
    c.part(rows(2, 1, 6, 2), Mat('#26262c', hi='#4a4a54', lo='#121216'), hi='t', lo='b')       # its rubber blade
    c.part(rows(1, 6, 7, 12), Mat('#2a6ac8', hi='#6aa0f0', lo='#163e80'), hi='tl', lo='rb')
    c.rect(2, 7, 6, 7, rgb('#2a4a6a'))                                                          # the water in it
    c.rect(1, 13, 7, 14, rgb('#3a3e48'))
    return c


def towels():
    """A paper-towel box on a post, by the pump: 7 x 22."""
    c = Cv(7, 22)
    c.part(rows(0, 0, 6, 8), Mat('#3a3e48', hi='#6a7080', lo='#1e2028'), hi='tl', lo='rb')
    c.rect(1, 7, 5, 9, rgb('#f2f0ea')); c.px(3, 10, rgb('#e8e4da'))                          # a towel hanging out
    c.part(rows(2, 9, 4, 21), Mat('#a8b0ba', hi='#dde3ea', lo='#5e6670'), hi='l', lo='r')
    return c


def bin_():
    """A bin at the island: a steel drum in a red housing, its domed lid, its push flap; 14 x 18."""
    c = Cv(14, 18)
    c.part(ellipse(6.5, 2.5, 6.6, 2.4), Mat('#3a3e48', hi='#6a7080', lo='#1e2028'), hi='t', lo='b')
    c.rect(4, 3, 9, 3, rgb('#121216'))
    c.part(rows(0, 4, 13, 17), Mat('#c8262e', hi='#f0545a', lo='#7a1018'), hi='l', lo='r')
    for y in (7, 15):
        c.rect(1, y, 12, y, rgb('#9a1a22'))
    c.part(rows(3, 9, 10, 12), Mat('#1a1418', hi='#3a3440', lo='#0a080c'), hi='b', lo='t')   # its push flap (no lettering)
    c.rect(3, 9, 10, 9, rgb('#e8e4dc'))
    return c


def column(h):
    """A canopy column: square steel clad in white, a red band near the foot, a steel shoe; 9 wide, h tall."""
    c = Cv(9, h)
    c.part(rows(0, 0, 8, h - 1), Mat('#dfe2e8', hi='#ffffff', lo='#8e929c'), hi='l', lo='r')
    for x in range(1, 8):
        c.px(x, 0, rgb('#b8bcc4'))
    c.rect(2, 0, 2, h - 6, rgb('#f6f8fa'))
    c.rect(0, h - 12, 8, h - 9, rgb('#d02a2a')); c.rect(0, h - 12, 8, h - 12, rgb('#ff6a5a')); c.rect(7, h - 12, 8, h - 9, rgb('#8a1414'))
    c.rect(0, h - 4, 8, h - 1, rgb('#6a727c')); c.rect(0, h - 4, 8, h - 4, rgb('#a8b0ba'))
    return c


def air_machine():
    """The air and vacuum machine at the forecourt's edge, seen from the front and a little above: two red steel
    cabinets on one plinth (AIR, with its gauge and its coiled black hose; VAC, with its fat ribbed hose hung
    on a hook at its side), coin slots, a little lamp on top. 44 x 40."""
    m = mats()
    w, h = 44, 40
    c = Cv(w, h)
    c.part(rows(0, h - 4, w - 1, h - 1), m['conc'], hi='t', lo='b')
    for k, x0 in enumerate((1, 21)):
        c.part(rows(x0, 3, x0 + 18, h - 5), Mat('#c82a2a', hi='#f05a4a', lo='#7a1414'), hi='tl', lo='rb')
        c.part(rows(x0 + 1, 0, x0 + 17, 2), Mat('#e04a3a', hi='#ff8a7a', lo='#a01a1a'), hi='t', lo='b')
        word, price = ('AIR', '75C') if k == 0 else ('VAC', '1.50')
        c.rect(x0 + 2, 5, x0 + 16, 11, rgb('#f4f0e6'))
        tiny(c, x0 + 9 - tiny_w(word) // 2, 6, word, '#c82a2a')
        c.rect(x0 + 3, 13, x0 + 15, 19, rgb('#1a1a20'))                               # the coin meter: amber bars, no figures
        for j in range(4):
            c.rect(x0 + 5 + j * 3, 15, x0 + 6 + j * 3, 17, rgb('#ffd23a') if j < 2 + k else rgb('#4a3a10'))
        c.rect(x0 + 14, 22, x0 + 15, 25, rgb('#2a2a30')); c.px(x0 + 14, 22, rgb('#c8ccd4'))     # the coin slot
        c.rect(x0 + 2, h - 8, x0 + 16, h - 7, rgb('#8a1414'))
    # the air gauge and the coiled hose
    c.part(ellipse(6, 23, 2.6, 2.6), Mat('#e8eaee', hi='#ffffff', lo='#a4a8b2'), hi='tl', lo='rb')
    c.px(6, 23, rgb('#c82a2a')); c.px(7, 22, rgb('#26262c'))
    for k in range(3):
        for a in range(0, 360, 20):
            x = round(10 + (3.5 + k * 0.6) * math.cos(math.radians(a)))
            y = round(30 + (2.4 + k * 0.4) * math.sin(math.radians(a)))
            c.px(x, y, rgb('#26262c') if (a // 20 + k) % 3 else rgb('#4a4a54'))
    # the vacuum's ribbed hose, hung on its hook at the side
    c.rect(40, 16, 43, 17, rgb('#5a5e68'))
    for y in range(18, h - 5):
        x = 41 + (1 if y > 27 else 0)
        c.px(x, y, rgb('#2a2a30') if y % 2 else rgb('#5a5a66')); c.px(x + 1, y, rgb('#1a1a20') if y % 2 else rgb('#3a3a44'))
    c.part(rows(19, 0, 22, 2), Mat('#fff4c8', hi='#ffffff', lo='#e0c890'), hi='t', lo='b')     # the lamp
    return c


def dumpster():
    """A green steel dumpster seen from above and in front: its two black plastic lids (one propped a crack), the front
    face with its ribs, the side pockets for the forks, rust at the seams, a faded WASTE stencil, on little wheels. 46 x 34."""
    w, h = 46, 34
    c = Cv(w, h)
    green = Mat('#2e6a44', hi='#4f9a68', lo='#163a26')
    # the lids, seen from above: black plastic, ribbed, sloping toward us
    for y in range(0, 12):
        for x in range(1, w - 1):
            col = rgb('#2a2c32') if (x // 3) % 2 else rgb('#323540')
            if y == 0:
                col = rgb('#4a4e5a')
            if x in (22, 23):
                col = rgb('#16161c')                                                    # where the two lids meet
            if y == 11:
                col = rgb('#1a1a20')
            c.px(x, y, col)
    for x in range(2, 21):
        c.px(x, 1, rgb('#5a5e6a'))                                                      # their lit back edges
    for x in range(25, w - 2):
        c.px(x, 1, rgb('#5a5e6a'))
    # the front face: ribs, the fork pockets, rust
    c.part(rows(0, 12, w - 1, h - 5), green, hi='tl', lo='rb')
    for x in range(4, w - 3, 7):
        c.rect(x, 13, x, h - 7, green.lo); c.rect(x + 1, 13, x + 1, h - 7, green.hi)
    c.rect(1, 14, w - 2, 15, shade(green.base, 0.25))
    for x0 in (3, w - 12):
        c.part(rows(x0, 20, x0 + 8, 23), Mat('#24282e', hi='#3a3e48', lo='#101216'), hi='t', lo='b')
    for k in range(40):
        x, y = 1 + hsh(k, 1, 403) % (w - 2), 16 + hsh(k, 2, 403) % (h - 22)
        if hsh(k, 3, 403) % 3 == 0:
            c.px(x, y, rgb('#7a4a22')); c.px(x, y + 1, rgb('#5a3418'))                  # rust
    tiny(c, 13, 25, 'WASTE', '#9ac8a8')
    # its wheels
    for x0 in (3, w - 8):
        c.part(rows(x0, h - 4, x0 + 4, h - 1), Mat('#26262c', hi='#4a4a54', lo='#121216'), hi='t', lo='b')
    return c


CAT_W, CAT_H = 16, 12


def cat_sheet():
    """The black cat on the dumpster's lid, for the page: three frames, 16 x 12 each, in a row: sat as a loaf with her
    tail curled round (eyes open, green), the tail's tip lifted, and eyes shut in a slow blink (being stroked: she purrs).
    """
    c = Cv(CAT_W * 3, CAT_H)
    fur = Mat('#24222a', hi='#4a4656', lo='#121016')
    for k in range(3):
        t = Cv(CAT_W, CAT_H)
        t.part(ellipse(8, 8, 6.5, 3.6), fur, hi='tl', lo='rb')                      # the loaf
        t.part(ellipse(4, 4.5, 3.4, 3), fur, hi='tl', lo='rb')                       # the head
        t.px(1, 1, fur.base); t.px(2, 2, fur.base); t.px(1, 2, fur.hi)               # her ears
        t.px(6, 1, fur.base); t.px(5, 2, fur.base); t.px(6, 2, fur.lo)
        t.px(1, 1, rgb('#6a4a5a'))
        if k == 2:
            t.px(3, 4, rgb('#5a566a')); t.px(5, 4, rgb('#5a566a'))                   # eyes shut
        else:
            t.px(3, 4, rgb('#9af06a')); t.px(5, 4, rgb('#9af06a'))
        t.px(4, 6, rgb('#d88a9a'))                                                    # her nose
        if k == 1:                                                                    # the tail, its tip up
            for (x, y) in ((14, 9), (15, 8), (15, 7), (15, 6), (14, 5)):
                t.px(x, y, fur.base)
        else:                                                                         # the tail, curled round her front
            for x in range(6, 15):
                t.px(x, 11, fur.lo if x % 3 else fur.base)
            t.px(14, 10, fur.base)
        t.px(10, 6, fur.hi); t.px(11, 6, fur.hi)
        c.paste(t, k * CAT_W, 0)
    return c


def propane_cage():
    """The propane exchange: a steel mesh cage on the pavement, its door padlocked, white and blue tanks stood in it on
    two shelves, the sign on top (PROPANE). 38 x 40."""
    w, h = 38, 40
    c = Cv(w, h)
    c.part(rows(0, 0, w - 1, 8), Mat('#2a5ab8', hi='#5a8ae8', lo='#16306a'), hi='tl', lo='rb')
    tiny(c, (w - tiny_w('PROPANE')) // 2, 2, 'PROPANE', '#f4f0e6')
    # the tanks inside, two rows (a few tanks white, a few blue), seen through the mesh
    c.rect(1, 9, w - 2, h - 2, rgb('#2a2c34'))
    for row, ty in enumerate((21, 36)):
        for k in range(4):
            tx = 3 + k * 8 + (row * 2)
            col = Mat('#eef0f4', hi='#ffffff', lo='#a4a8b2') if (k + row) % 3 else Mat('#3a6ac8', hi='#7aa0ea', lo='#1e3e80')
            c.part(rows(tx, ty - 9, tx + 6, ty), col, hi='l', lo='r')
            c.part(ellipse(tx + 3, ty - 10, 3.2, 1.4), col, hi='t', lo='b')
            c.rect(tx + 2, ty - 13, tx + 4, ty - 12, rgb('#c8a040'))                    # the valve collar
        c.rect(1, ty + 1, w - 2, ty + 1, rgb('#8a929c'))                                # the shelf
    # the mesh over it all, and the frame
    for y in range(7, h):
        for x in range(0, w):
            edge = x in (0, w - 1, w // 2) or y in (7, h - 1)
            if edge:
                c.px(x, y, rgb('#c8d0d8') if x == 0 or y == 7 else rgb('#6a727c'))
            elif (x + y) % 4 == 0 or (x - y) % 4 == 0:
                cur = c.get(x, y) or (0, 0, 0)
                c.px(x, y, mix(cur, rgb('#b8c0ca'), 0.65))
    c.part(rows(w // 2 + 2, 22, w // 2 + 4, 26), Mat('#c8a040', hi='#f0d070', lo='#8a6a20'), hi='tl', lo='rb')    # the padlock
    c.rect(w // 2 + 3, 20, w // 2 + 3, 21, rgb('#8a929c'))
    return c


def ice_chest():
    """The ice chest: a white chest freezer on the pavement, seen from above and in front, ICE in big blue letters on its
    face with frost drawn round them, its lid's hasp padlocked, a puddle under its drain. 42 x 28."""
    w, h = 42, 28
    c = Cv(w, h)
    c.part(rows(1, 0, w - 2, 7), Mat('#eef2f6', hi='#ffffff', lo='#b4bcc6'), hi='t', lo='b')         # the lid's top
    c.rect(2, 2, w - 3, 2, rgb('#dfe6ee'))
    c.part(rows(0, 8, w - 1, h - 3), Mat('#e4eaf0', hi='#ffffff', lo='#98a2ae'), hi='tl', lo='rb')    # the face
    c.rect(0, 8, w - 1, 8, rgb('#8a96a4'))
    for (x, y, lt) in ((5, 12, 'I'), (16, 12, 'C'), (27, 12, 'E')):                                   # ICE, big
        for r, ln in enumerate(TINY[lt].split()):
            for i, b in enumerate(ln):
                if b == '1':
                    c.rect(x + i * 3, y + r * 2, x + i * 3 + 2, y + r * 2 + 1, rgb('#2a6ac8'))
                    c.px(x + i * 3, y + r * 2, rgb('#6aa0f0'))
    for x in range(2, w - 2, 3):                                                                     # frost along the top
        c.px(x, 9, rgb('#cfe8ff')); c.px(x + 1, 10, rgb('#e8f4ff'))
    c.part(rows(w // 2 - 2, 5, w // 2 + 1, 9), Mat('#c8a040', hi='#f0d070', lo='#8a6a20'), hi='tl', lo='rb')   # the hasp and lock
    c.rect(1, h - 2, w - 2, h - 1, rgb('#4a525c'))
    return c


def payphone():
    """A pay phone on its post, under a little steel hood with a handset sign on it: the handset in its cradle (its
    coiled cord), the keypad, the coin slot, a lit card in the hood. 22 x 50; its foot is the middle of its bottom row."""
    m = mats()
    w, h = 24, 50
    c = Cv(w, h)
    hood = Mat('#a8b0ba', hi='#dde3ea', lo='#5e6670')
    c.part([(0, 2, w - 3), (1, 1, w - 2), (2, 0, w - 1)], hood, hi='t', lo='b')
    c.part(rows(0, 3, w - 1, 30), hood, hi='tl', lo='rb')
    c.rect(1, 4, w - 2, 10, rgb('#1e3a7a'))
    c.ascii(['.#######.', '##.....##', '#.......#', '#.......#'], {'#': rgb('#f4f0e6')}, ox=w // 2 - 4, oy=5)   # a handset, the sign for a phone
    c.rect(2, 11, w - 3, 29, rgb('#1a1e26'))
    c.part(rows(5, 12, 16, 27), m['steel'], hi='tl', lo='rb')                       # the phone
    c.part(rows(6, 13, 8, 25), Mat('#26262c', hi='#4a4a54', lo='#121216'), hi='l', lo='r')   # the handset
    c.rect(5, 13, 9, 13, rgb('#3a3a44')); c.rect(5, 25, 9, 25, rgb('#3a3a44'))
    for r in range(4):                                                               # the keypad
        for k in range(3):
            c.px(11 + k * 2, 13 + r * 2, rgb('#3a3a44') if (r + k) % 2 else rgb('#5a5a66'))
    c.rect(11, 22, 15, 22, rgb('#1a1a20'))                                          # the coin slot
    c.rect(12, 24, 14, 25, rgb('#4a525c'))                                          # the coin return
    for y in range(26, 31):                                                          # the coiled cord
        c.px(7 + (y % 2), y, rgb('#3a3a44'))
    c.rect(3, 11, w - 4, 11, rgb('#fff4c8'))                                        # the little lamp in the hood
    c.part(rows(10, 31, 13, h - 3), m['steel'], hi='l', lo='r')
    c.part(rows(7, h - 2, 16, h - 1), Mat('#6a6e76', hi='#a8acb4', lo='#3a3e46'), hi='t', lo='b')
    return c


def board():
    """The board by the door: an A-frame chalkboard on the pavement, its timber frame, the slate (the page writes the
    $20.00 CLUB on it), its legs. 30 x 34."""
    w, h = 30, 34
    c = Cv(w, h)
    wood = Mat('#8a5a34', hi='#b07a4a', lo='#56361c')
    c.part(rows(0, 0, w - 1, 27), wood, hi='tl', lo='rb')
    for y in range(2, 26):
        for x in range(2, w - 2):
            col = rgb('#1e2a24') if (x * 7 + y * 3) % 11 else rgb('#24302a')
            if hsh(x, y, 405) % 29 == 0:
                col = rgb('#3a4640')                                                  # old chalk, rubbed out
            c.px(x, y, col)
    c.rect(2, 26, w - 3, 26, rgb('#c8c4b4'))                                          # the chalk ledge
    c.px(6, 25, rgb('#f4f0e6')); c.px(7, 25, rgb('#f4f0e6')); c.px(20, 25, rgb('#f2a0b0'))
    for x0 in (2, w - 5):
        c.part(rows(x0, 28, x0 + 2, h - 1), wood, hi='l', lo='r')
    return c


def bench():
    """A bench against the shop's front: a steel frame painted green, wooden slats in its seat and back. 44 x 31; whoever
    sits has their feet 29 below its top (as on the sofa)."""
    w, h = 44, 31
    c = Cv(w, h)
    wood = Mat('#a06a3c', hi='#c88e58', lo='#6a4422')
    frame = Mat('#2e5a3e', hi='#4f8a62', lo='#16301e')
    for k, y in enumerate((1, 6)):                                                    # the back's two slats
        c.part(rows(2, y, w - 3, y + 3), wood, hi='t', lo='b')
        for x in range(5, w - 4, 9):
            c.px(x, y + 1, wood.lo)
    for x in (1, w - 4):                                                             # the frame's ends
        c.part(rows(x, 0, x + 2, 28), frame, hi='l', lo='r')
    c.part(rows(1, 13, w - 2, 15), wood, hi='t', lo='b')                              # the seat: three slats seen from above
    c.part(rows(1, 16, w - 2, 18), Mat('#965f34', hi='#b8824c', lo='#5e3a1c'), hi='t', lo='b')
    c.part(rows(1, 19, w - 2, 20), wood, hi='t', lo='b')
    c.rect(2, 21, w - 3, 21, rgb('#2a1c12'))                                          # the dark under its front
    for x in (3, w - 6):
        c.rect(x, 22, x + 1, h - 2, frame.lo); c.px(x, 22, frame.hi)
        c.rect(x - 1, h - 1, x + 2, h - 1, frame.lo)
    c.rect(4, 26, w - 5, 26, frame.base)                                              # the stretcher
    return c


def plastic_chair():
    """A white plastic patio chair, gone grey with weather, facing us: its slatted back, the seat, the splayed legs; a
    coffee can by it full of cigarette ends. 24 x 31; feet 29 below its top."""
    w, h = 24, 31
    c = Cv(w, h)
    pl = Mat('#dcdcd4', hi='#f6f6f0', lo='#9a9a92')
    c.part([(0, 5, 18), (1, 3, 20)] + rows(2, 2, 21, 12), pl, hi='t', lo='b')        # the back, its top curved
    for x in range(6, 19, 3):
        c.rect(x, 4, x, 10, rgb('#8a8a84'))                                           # its slats
    c.part(rows(1, 13, 22, 19), pl, hi='t', lo='b')                                  # the seat
    c.rect(3, 14, 12, 14, rgb('#ffffff'))
    c.part(rows(0, 9, 2, 17), pl, hi='l', lo='r'); c.part(rows(21, 9, 23, 17), pl, hi='l', lo='r')     # the arms
    for (x0, x1) in ((2, 0), (20, 22)):                                               # the legs, splayed
        line(c, x0, 20, x1, h - 1, rgb('#b4b4ac'))
        line(c, x0 + 1, 20, x1 + 1, h - 1, rgb('#8a8a84'))
    return c


def ashcan():
    """A coffee can full of cigarette ends: 6 x 7."""
    c = Cv(6, 7)
    c.part(rows(0, 1, 5, 6), Mat('#c8262e', hi='#f05a5a', lo='#7a1018'), hi='l', lo='r')
    c.rect(0, 0, 5, 0, rgb('#8a8e98'))
    for x in (1, 3, 4):
        c.px(x, 0, rgb('#f2ecd8'))
    c.px(2, 0, rgb('#d8a060'))
    c.rect(0, 3, 5, 3, rgb('#f2c230'))
    return c


PICKUP_W, PICKUP_H = 58, 76
TAILGATE_Y = 56                                     # the tailgate's top, from the pickup's top


def pickup():
    """An old pickup parked nose to the highway, its back to us: seen from above and behind, the strip of its cab's roof
    and the bonnet beyond it, the back window, the bed (a spare tyre and a tarp in it), the tailgate let down to sit on,
    the tail lights, the bumper, the plate, the tyres. Two-tone: faded teal over cream. PICKUP_W x PICKUP_H; its foot is
    the middle of its bottom row."""
    w, h = PICKUP_W, PICKUP_H
    c = Cv(w, h)
    teal = Mat('#3a8a8a', hi='#6ac0bc', lo='#1e5252')
    cream = Mat('#e6dcc0', hi='#fff8e4', lo='#a89c7c')
    dark = rgb('#16181e')
    # the bonnet and the cab's roof, far away up the picture (seen from above)
    c.part([(0, 12, w - 13), (1, 10, w - 11)] + rows(9, 2, w - 10, 9), teal, hi='t', lo='b')
    c.rect(14, 3, w - 15, 3, teal.hi)
    c.part(rows(6, 10, w - 7, 19), Mat('#e6dcc0', hi='#fff8e4', lo='#a89c7c'), hi='tl', lo='rb')     # the cab's roof
    c.rect(8, 11, w - 9, 11, cream.hi)
    # the back of the cab: its window (the dark inside, a seat back, a dangling air freshener)
    c.part(rows(5, 20, w - 6, 29), teal, hi='tl', lo='rb')
    c.rect(9, 21, w - 10, 27, rgb('#1a2630'))
    c.rect(10, 22, w - 11, 22, rgb('#3a4e5a'))
    for x in range(12, w - 12):
        if (x - 12) % 13 < 2:
            c.px(x, 23, rgb('#5a7080'))
    c.px(30, 24, rgb('#5ae06a')); c.px(30, 25, rgb('#3aa04a'))
    c.rect(26, 26, 33, 27, rgb('#4a3a2a'))                                          # the seat's back
    # the bed: its floor (ribbed), its sides' tops, a spare tyre and a folded tarp
    c.part(rows(2, 30, 5, TAILGATE_Y - 1), teal, hi='l', lo='r')
    c.part(rows(w - 6, 30, w - 3, TAILGATE_Y - 1), teal, hi='l', lo='r')
    for y in range(30, TAILGATE_Y):
        for x in range(6, w - 6):
            c.px(x, y, rgb('#2a2e36') if (x - 6) % 5 else rgb('#3a404a'))
    for y, x0, x1 in ellipse(17, 41, 8, 5.5):
        for x in range(x0, x1 + 1):
            c.px(x, y, rgb('#1e1e24'))
    for y, x0, x1 in ellipse(17, 41, 4, 2.6):
        for x in range(x0, x1 + 1):
            c.px(x, y, rgb('#8a8e96'))
    c.px(16, 40, rgb('#c8ccd4'))
    c.part(rows(30, 36, 47, 46), Mat('#3a5a8a', hi='#6a8ac0', lo='#22385a'), hi='tl', lo='rb')      # the tarp
    for x in range(32, 46, 4):
        c.px(x, 41, rgb('#2a4468'))
    c.rect(6, TAILGATE_Y - 2, w - 7, TAILGATE_Y - 1, rgb('#14161c'))
    # the tailgate, let down: its inside (cream, ribbed) seen from above, chains to the bed's sides
    c.part(rows(3, TAILGATE_Y, w - 4, TAILGATE_Y + 5), cream, hi='t', lo='b')
    for x in range(6, w - 6, 6):
        c.rect(x, TAILGATE_Y + 1, x, TAILGATE_Y + 4, cream.lo)
    line(c, 4, TAILGATE_Y - 6, 4, TAILGATE_Y, rgb('#8a929c'))
    line(c, w - 5, TAILGATE_Y - 6, w - 5, TAILGATE_Y, rgb('#8a929c'))
    # the tail lights, the bumper, the plate
    for x0 in (0, w - 4):
        c.part(rows(x0, 32, x0 + 3, 44), Mat('#c82a2a', hi='#ff6a5a', lo='#6a1010'), hi='tl', lo='rb')
        c.rect(x0 + 1, 40, x0 + 2, 41, rgb('#f4f0e6'))
    c.part(rows(0, TAILGATE_Y + 6, w - 1, TAILGATE_Y + 10), Mat('#b8c0ca', hi='#f2f6fa', lo='#5e6670'), hi='t', lo='b')
    c.part(rows(22, TAILGATE_Y + 7, 35, TAILGATE_Y + 10), Mat('#f4f0e6', hi='#ffffff', lo='#bcb8aa'), hi='tl', lo='rb')
    c.rect(23, TAILGATE_Y + 7, 34, TAILGATE_Y + 7, rgb('#c82a2a'))                   # the plate: a red band, its number as
    for x in range(24, 34, 2):                                                       # dark dots (too small to read: no letters)
        c.rect(x, TAILGATE_Y + 8, x, TAILGATE_Y + 9, rgb('#2a3a6a'))
    # the tyres, under its corners
    for x0 in (1, w - 10):
        c.part(rows(x0, TAILGATE_Y + 11, x0 + 8, h - 1), Mat('#26262c', hi='#4a4a54', lo='#121216'), hi='t', lo='b')
        for x in range(x0 + 1, x0 + 8, 2):
            c.px(x, TAILGATE_Y + 12, rgb('#3a3a44'))
    c.rect(10, TAILGATE_Y + 11, w - 11, TAILGATE_Y + 13, dark)                       # the dark under the truck
    return c


def price_sign():
    """The tall price sign by the road: two steel legs, a red-and-white brand panel on top (SUNNY), and under it the
    price board, three rows of red LED digits in a black face (REG, PLUS, DSL) and the 9/10 after each, a little roof
    over it all. Returns the canvas (48 x 94; its foot is the middle of its bottom row) and, from its top-left, the
    box round each LED digit [x, y, w, h], for the page (one of them flickers)."""
    w, h = 48, 94
    c = Cv(w, h)
    m = mats()
    # the legs, down to their concrete footing
    for x0 in (12, w - 15):
        c.part(rows(x0, 50, x0 + 2, h - 6), m['steel'], hi='l', lo='r')
    c.part(rows(8, h - 6, w - 9, h - 1), m['conc'], hi='t', lo='b')
    # a little roof over the panel
    c.part([(0, 2, w - 3), (1, 1, w - 2), (2, 0, w - 1)], Mat('#3a3e48', hi='#6a7080', lo='#1e2028'), hi='t', lo='b')
    # the brand panel: white, a red band, SUNNY in red, GAS under it in blue
    c.part(rows(0, 3, w - 1, 18), Mat('#f4f4f2', hi='#ffffff', lo='#b4b4b0'), hi='tl', lo='rb')
    c.rect(1, 4, w - 2, 5, rgb('#d02a2a'))
    mc.sign(c, (w - mc.sign_width('SUNNY', 1)) // 2, 8, 'SUNNY', 1, rgb('#d02a2a'))
    # the price board: black, three rows
    c.part(rows(0, 19, w - 1, 49), Mat('#2a2c34', hi='#4a4e5a', lo='#14161c'), hi='tl', lo='rb')
    digits = []
    for r, (lab, price) in enumerate((('REG', '349'), ('PLUS', '379'), ('DSL', '419'))):
        y = 21 + r * 9
        c.rect(2, y, w - 3, y + 7, rgb('#0c0c10'))
        tiny(c, 3, y + 1, lab, '#e8e8e8')
        x = 21
        for k, ch in enumerate(price):
            # seven-segment-ish: the digit in red, its unlit segments a dark red under it
            c.rect(x, y + 1, x + 3, y + 6, rgb('#3a0c0c'))
            for rr, ln in enumerate(TINY[ch].split()):
                for i, b in enumerate(ln):
                    if b == '1':
                        c.px(x + i, y + 1 + rr, rgb('#ff3a2a'))
            digits.append([x, y + 1, 3, 5])
            if k == 0:
                c.px(x + 4, y + 6, rgb('#ff3a2a'))                                  # the decimal point
                x += 6
            else:
                x += 5
        tiny(c, x + 1, y + 1, '9', '#c8281e')                                       # and nine tenths, the 9 dimmer
    return c, digits


def street_lamp():
    """A street lamp on the pavement: a tall grey pole, its arm out over the road and the cobra-head lamp at its end
    (the sodium glass underneath); 40 x 96, its foot at x 6 of its bottom row."""
    w, h = 40, 96
    c = Cv(w, h)
    m = mats()
    c.part(rows(4, 10, 7, h - 3), m['steel'], hi='l', lo='r')
    c.part(rows(2, h - 3, 9, h - 1), Mat('#6a6e76', hi='#a8acb4', lo='#3a3e46'), hi='t', lo='b')
    for x in range(6, 30):
        y = 10 - int(4 * math.sin((x - 6) / 24 * math.pi / 2))
        c.px(x, y, rgb('#a8b0ba')); c.px(x, y + 1, rgb('#5e6670'))
    c.part([(4, 26, 37), (5, 25, 39), (6, 25, 39), (7, 26, 38)], Mat('#8a929c', hi='#c8ccd4', lo='#4a525c'), hi='t', lo='b')
    c.rect(28, 8, 37, 8, rgb('#ffd890')); c.rect(29, 9, 36, 9, rgb('#ffb04a'))
    return c


def street_lamp_foot():
    return 6


# ══════════ the shop ══════════

def fridge_door(w, h, seed):
    """One glass door of the drinks wall, lit from within: its steel frame, the glass (a sheen across it), and behind it
    five shelves of bottles and cans, each shelf its own run of colours; the handle down its edge. w x h."""
    c = Cv(w, h)
    frame = Mat('#b8c0ca', hi='#eef2f6', lo='#5e6670')
    c.part(rows(0, 0, w - 1, h - 1), frame, hi='tl', lo='rb')
    inner = rgb('#e8f4ff')
    kinds = [['#c8262e', '#f4f0e6'], ['#2a5ab8', '#e8e8e8'], ['#3a9a4a', '#f2e040'], ['#f2a020', '#3a2a1a'], ['#8a2ab8', '#e8e8e8'],
             ['#1a1a20', '#c8262e'], ['#f4f0e6', '#2a8ac8'], ['#5ad0f0', '#ffffff'], ['#e8d040', '#2a5a2a']]
    for y in range(2, h - 2):
        for x in range(2, w - 2):
            c.px(x, y, mix(inner, rgb('#c8dce8'), (y - 2) / (h - 4) * 0.4))
    shelf_h = (h - 6) // 5
    for s in range(5):
        sy = 3 + s * shelf_h
        kind = kinds[hsh(s, seed, 410) % len(kinds)]
        tall = 2 + (hsh(s, seed, 411) % 3)
        for x in range(3, w - 3, 3):
            k2 = kind if hsh(x // 6, s, seed + 412) % 4 else kinds[hsh(x, s, seed + 413) % len(kinds)]
            top = sy + shelf_h - 2 - (shelf_h - 3) + (tall % 2)
            for y in range(top, sy + shelf_h - 1):
                col = rgb(k2[0]) if (y - top) % 4 != 1 else rgb(k2[1])
                c.px(x, y, col)
                c.px(x + 1, y, shade(col, 0.25))
            c.px(x, top - 1, rgb('#c8ccd4'))                                         # the caps
        c.rect(2, sy + shelf_h - 1, w - 3, sy + shelf_h - 1, rgb('#8a929c'))        # the shelf's edge, a price strip
        for x in range(3, w - 3, 5):
            c.px(x, sy + shelf_h - 1, rgb('#f2e040'))
    for y in range(2, h - 2):                                                       # the sheen on the glass
        for x in range(2, w - 2):
            if (x - y // 2) % 19 in (0, 1):
                c.px(x, y, mix(c.get(x, y), rgb('#ffffff'), 0.5))
    c.rect(w - 4, h // 3, w - 3, h // 3 + 14, rgb('#dde3ea')); c.rect(w - 3, h // 3, w - 3, h // 3 + 14, rgb('#5e6670'))
    return c


def slushie():
    """The slushie machine on the back counter: three clear drums side by side (blue raspberry, cherry, lime: the page
    turns the slush in them), a lit header (SLUSH), the taps under each drum, the drip tray, a stack of cups beside it
    with straws in a cup. 40 x 44; its foot is the middle of its bottom row. Returns it and each drum's window (from its
    top-left: x, y, w, h) and each tap (x, y)."""
    w, h = 40, 44
    c = Cv(w, h)
    body = Mat('#e8eaee', hi='#ffffff', lo='#9ea2ac')
    c.part(rows(0, 0, w - 1, 8), Mat('#2a5ab8', hi='#5a8ae8', lo='#16306a'), hi='tl', lo='rb')
    mc.sign(c, 6, 1, 'SLUSH', 1, rgb('#ffffff'))
    c.rect(1, 8, w - 2, 8, rgb('#6ad0ff'))
    drums, taps = [], []
    cols = (('#2a7cf0', '#7ab8ff'), ('#e0263c', '#ff7a8a'), ('#4ccc3a', '#a8f08a'))
    for k, (col, hi) in enumerate(cols):
        x0 = 1 + k * 13
        c.part(rows(x0, 9, x0 + 11, 30), Mat('#dfeef6', hi='#ffffff', lo='#8aa8b8'), hi='tl', lo='rb')
        for y in range(11, 29):
            for x in range(x0 + 1, x0 + 11):
                cc = rgb(col)
                if y < 13:
                    cc = mix(cc, rgb('#ffffff'), 0.35)                               # the slush's frosty top
                if (x + y * 2) % 7 == 0:
                    cc = rgb(hi)
                c.px(x, y, cc)
        c.rect(x0 + 1, 11, x0 + 1, 28, rgb('#ffffff'))                              # the drum's glint
        c.rect(x0 + 10, 11, x0 + 10, 28, shade(rgb(col), 0.3))
        drums.append([x0 + 2, 12, 8, 16])
        # the tap under it
        c.part(rows(x0 + 4, 31, x0 + 7, 33), Mat('#26262c', hi='#4a4a54', lo='#121216'), hi='t', lo='b')
        c.rect(x0 + 5, 34, x0 + 6, 35, rgb('#3a3a44'))
        taps.append([x0 + 5, 35])
    c.part(rows(0, 30, w - 1, h - 1), body, hi='t', lo='rb')
    for k in range(3):
        x0 = 1 + k * 13
        c.part(rows(x0 + 4, 31, x0 + 7, 33), Mat('#26262c', hi='#4a4a54', lo='#121216'), hi='t', lo='b')
        c.rect(x0 + 5, 34, x0 + 6, 35, rgb('#3a3a44'))
    c.rect(1, h - 5, w - 2, h - 4, rgb('#5e6670'))                                    # the drip tray
    for x in range(2, w - 2, 2):
        c.px(x, h - 5, rgb('#8a929c'))
    return c, drums, taps


def cups():
    """A stack of slushie cups and a cup of straws: 10 x 20."""
    c = Cv(10, 20)
    for k in range(6):
        c.part(rows(0, 6 + k * 2, 5, 7 + k * 2), Mat('#f4f0e6', hi='#ffffff', lo='#bcb8aa'), hi='t', lo='rb')
        c.px(2, 7 + k * 2, rgb('#2a7cf0'))
    c.part(rows(6, 10, 9, 19), Mat('#c8262e', hi='#f05a5a', lo='#7a1018'), hi='l', lo='r')
    for k, col in enumerate(('#f2c230', '#2a7cf0', '#4ccc3a', '#ffffff')):
        c.rect(6 + k % 4, 2 + k, 6 + k % 4, 10, rgb(col))
    return c


def coffee_station():
    """The coffee: a black brewer with two pots on their warmers (regular, decaf: orange), an airpot, a tower of cups,
    the creamers in a bowl, a sign (COFFEE). 34 x 40."""
    w, h = 34, 40
    c = Cv(w, h)
    blk = Mat('#2a2a30', hi='#4a4a54', lo='#121216')
    c.part(rows(0, 0, 26, 8), blk, hi='tl', lo='rb')
    tiny(c, 2, 2, 'COFFEE', '#f2c230')
    c.part(rows(0, 9, 3, 30), blk, hi='l', lo='r')
    c.part(rows(18, 9, 21, 30), blk, hi='l', lo='r')
    for k, x0 in enumerate((4, 11)):
        c.part(rows(x0, 9, x0 + 6, 12), blk, hi='t', lo='b')                         # the brew basket
        pot = Mat('#dfeef6', hi='#ffffff', lo='#8aa8b8')
        c.part(rows(x0, 15, x0 + 6, 25), pot, hi='l', lo='r')
        c.rect(x0 + 1, 18 + k, x0 + 5, 25, rgb('#3a1a0a'))                           # coffee in it
        c.rect(x0, 15, x0 + 6, 16, rgb('#f2a020') if k else rgb('#1a1a20'))         # (orange: decaf)
        c.rect(x0 - 1, 26, x0 + 7, 27, rgb('#c8262e'))                               # the warmer, lit
    c.part(rows(0, 28, 21, 31), blk, hi='t', lo='b')
    # the airpot and the cups
    c.part(rows(23, 12, 28, 26), Mat('#8a929c', hi='#c8ccd4', lo='#4a525c'), hi='l', lo='r')
    c.part(rows(22, 10, 29, 12), blk, hi='t', lo='b')
    c.rect(24, 22, 27, 22, rgb('#1a1a20'))
    for k in range(4):
        c.part(rows(30, 18 + k * 3, 33, 20 + k * 3), Mat('#f4f0e6', hi='#ffffff', lo='#bcb8aa'), hi='t', lo='rb')
    c.rect(30, 20, 33, 20, rgb('#7a4a22'))
    c.part(rows(23, 28, 32, 31), Mat('#e8e4da', hi='#ffffff', lo='#a8a49a'), hi='t', lo='b')     # the creamers' bowl
    for x in range(24, 32, 2):
        c.px(x, 28, rgb('#ffffff')); c.px(x + 1, 28, rgb('#f2c230'))
    c.rect(0, h - 8, w - 1, h - 1, (0, 0, 0)) if False else None
    return c


def roller():
    """The hot-dog roller on the counter: a steel box, a sneeze guard of glass on top, eight steel rollers and six hot
    dogs on them, some gone very dark (they have been turning since 2019). 28 x 14. Returns it and the rollers' box
    (x, y, w, h) for the page to turn."""
    w, h = 28, 14
    c = Cv(w, h)
    c.part(rows(0, 6, w - 1, h - 1), Mat('#a8b0ba', hi='#dde3ea', lo='#5e6670'), hi='t', lo='rb')
    c.rect(2, 10, w - 3, 11, rgb('#3a3e48'))
    c.rect(3, 12, 6, 12, rgb('#c8262e')); c.rect(21, 12, 24, 12, rgb('#c8262e'))       # its dials
    for y in range(6, 10):
        for x in range(1, w - 1):
            c.px(x, y, rgb('#d8dee6') if (y + x // 2) % 2 else rgb('#a8b0ba'))       # the rollers
    dogs = ((3, '#b8582a'), (7, '#8a3a1a'), (11, '#5a2410'), (15, '#c8642e'), (19, '#3a1a0c'), (23, '#9a4420'))
    for x, col in dogs:
        c.part(rows(x - 1, 6, x + 1, 9), Mat(col, hi=tint(rgb(col), 0.3), lo=shade(rgb(col), 0.3)), hi='l', lo='r')
    # the sneeze guard: glass on two posts, its top edge lit
    for y in range(0, 6):
        for x in range(1, w - 1):
            if y == 0:
                c.px(x, y, rgb('#eef8ff'))
            elif (x - y) % 9 == 0:
                c.px(x, y, rgb('#dff2fa'))
    c.rect(1, 0, 1, 6, rgb('#8a929c')); c.rect(w - 2, 0, w - 2, 6, rgb('#8a929c'))
    return c, [1, 6, w - 2, 4]


def cigarettes(w, h):
    """The wall behind the counter: the cigarette rack (rows of packs in their brands' colours, in a black frame with a
    price strip under each row), the lottery case under it (a row of scratch-off rolls behind clear plastic, numbered),
    a sign (LOTTO). w x h."""
    c = Cv(w, h)
    c.part(rows(0, 0, w - 1, h - 1), Mat('#2a2a30', hi='#4a4a54', lo='#121216'), hi='tl', lo='rb')
    packs = [('#f4f4f2', '#c8262e'), ('#c8262e', '#f4f4f2'), ('#f4f4f2', '#2a5ab8'), ('#1a1a20', '#c8a040'), ('#3a8a4a', '#f4f4f2'),
             ('#f2c230', '#1a1a20'), ('#2a5ab8', '#f4f4f2'), ('#8a2ab8', '#f4f4f2'), ('#e86a20', '#f4f4f2')]
    ry = 2
    row = 0
    while ry + 6 < h - 16:
        for x in range(2, w - 3, 4):
            a, b = packs[hsh(x // 4, row, 420) % len(packs)]
            c.rect(x, ry, x + 2, ry + 4, rgb(a)); c.rect(x, ry, x + 2, ry + 1, rgb(b)); c.px(x + 2, ry + 4, shade(rgb(a), 0.3))
        c.rect(1, ry + 5, w - 2, ry + 5, rgb('#e8e4da'))
        for x in range(3, w - 3, 8):
            c.px(x, ry + 5, rgb('#c8262e'))
        ry += 7
        row += 1
    # the lottery case
    ly = h - 15
    c.part(rows(1, ly, w - 2, h - 2), Mat('#3a3e48', hi='#6a7080', lo='#1e2028'), hi='tl', lo='rb')
    tiny(c, 3, ly + 1, 'LOTTO', '#ffd23a')
    for k, x in enumerate(range(3, w - 5, 6)):
        col = ('#f2c230', '#5ad0f0', '#f07ad0', '#5ae06a', '#ff9a2a', '#c8a0ff')[k % 6]
        c.rect(x, ly + 7, x + 4, h - 4, rgb(col))
        c.rect(x, ly + 7, x + 4, ly + 7, tint(rgb(col), 0.4))
        c.px(x + 2, ly + 9, rgb('#1a1a20')); c.px(x + 1, ly + 11, rgb('#ffffff'))
    for x in range(2, w - 2):
        if (x - ly) % 13 == 0:
            for y in range(ly + 6, h - 3):
                cur = c.get(x, y)
                if cur:
                    c.px(x, y, mix(cur, rgb('#ffffff'), 0.4))
    return c


def gondola(w, shelves=4, seed=0):
    """A double-sided aisle of shelving, seen from in front and above: its top (more stock seen from above), four
    shelves of snacks on its face (chips' bright bags, candy in rows, cans, boxes, a motor-oil end), price strips, the
    kick plate; the end panels in steel. w x 36: its foot is its bottom row."""
    h = 6 + 7 * shelves + 2
    c = Cv(w, h)
    steel = Mat('#c8ccd4', hi='#eef0f4', lo='#7a808a')
    # its top, seen from above: the stock on the top shelf
    for y in range(0, 6):
        for x in range(0, w):
            col = rgb('#dfe2e8') if y in (0, 5) else rgb('#b8bcc4')
            c.px(x, y, col)
    for x in range(3, w - 3, 5):
        col = ('#f2c230', '#c8262e', '#2a7cf0', '#e86a20', '#3a9a4a')[hsh(x, 1 + seed, 430) % 5]
        c.rect(x, 1, x + 3, 4, rgb(col)); c.rect(x, 1, x + 3, 1, tint(rgb(col), 0.35))
    # the face: four shelves
    goods = [('#f2c230', '#c8262e', 5, 6), ('#c8262e', '#f4f0e6', 4, 6), ('#2a7cf0', '#f4f0e6', 4, 5), ('#3a9a4a', '#f2c230', 5, 6),
             ('#e86a20', '#2a2a30', 4, 6), ('#8a2ab8', '#f2c230', 3, 5), ('#f4f0e6', '#2a5ab8', 3, 5), ('#6a3a1a', '#f2c230', 4, 4)]
    for s in range(shelves):
        sy = 6 + s * 7
        c.rect(0, sy, w - 1, sy + 6, rgb('#3a3e48'))                                 # the back of the shelf
        x = 4
        while x < w - 5:
            a, b, bw, bh = goods[hsh(x // 9 + seed * 7, s, 431) % len(goods)]
            if x + bw > w - 5:
                break
            top = sy + 6 - bh
            c.rect(x, top, x + bw - 1, sy + 5, rgb(a))
            c.rect(x, top, x + bw - 1, top, tint(rgb(a), 0.35))
            c.rect(x + 1, top + 2, x + bw - 2, top + 2, rgb(b))
            c.rect(x + bw - 1, top + 1, x + bw - 1, sy + 5, shade(rgb(a), 0.3))
            x += bw + (1 if hsh(x, s + seed, 432) % 3 else 0)
        c.rect(0, sy + 6, w - 1, sy + 6, rgb('#dfe2e8'))                             # the shelf's lip, its price strip
        for xx in range(5, w - 5, 9):
            c.rect(xx, sy + 6, xx + 2, sy + 6, rgb('#f2e040'))
    c.rect(0, h - 2, w - 1, h - 1, rgb('#2a2c34'))                                        # the kick plate
    for x0 in (0, w - 3):
        c.part(rows(x0, 0, x0 + 2, h - 1), steel, hi='l', lo='r')
    return c


def mags():
    """The magazine rack by the door: a steel rack, three tiers of magazines leaning in it, their covers bright (a
    face, a car, a fish, a headline in big letters). 30 x 30."""
    w, h = 30, 30
    c = Cv(w, h)
    steel = Mat('#a8b0ba', hi='#dde3ea', lo='#5e6670')
    for t in range(3):
        ty = 2 + t * 9
        for k in range(4):
            x = 2 + k * 7
            col = ('#f2c230', '#c8262e', '#2a7cf0', '#f4f0e6', '#3a9a4a', '#f07ad0')[hsh(k, t, 440) % 6]
            c.part(rows(x, ty, x + 5, ty + 7), Mat(col, hi=tint(rgb(col), 0.35), lo=shade(rgb(col), 0.3)), hi='tl', lo='rb')
            c.rect(x + 1, ty + 1, x + 4, ty + 1, rgb('#1a1a20') if col != '#1a1a20' else rgb('#ffffff'))
            c.rect(x + 2, ty + 3, x + 4, ty + 5, rgb(('#e0b08a', '#8a929c', '#3a6a8a')[hsh(k, t, 441) % 3]))
        c.part(rows(0, ty + 7, w - 1, ty + 8), steel, hi='t', lo='b')
    for x in (0, w - 2):
        c.part(rows(x, 0, x + 1, h - 1), steel, hi='l', lo='r')
    return c


def mop_bucket():
    """A yellow mop bucket on castors with its wringer, the mop stood in it. 16 x 30."""
    w, h = 16, 30
    c = Cv(w, h)
    c.part(rows(7, 0, 8, 18), Mat('#8a6a3a', hi='#b08a5a', lo='#5a4020'), hi='l', lo='r')    # the mop's handle
    c.part(rows(1, 14, 14, h - 4), Mat('#f2c230', hi='#ffe27a', lo='#a87a10'), hi='tl', lo='rb')
    c.rect(2, 15, 13, 16, rgb('#6a7a5a'))                                            # the grey water
    c.part(rows(3, 12, 12, 14), Mat('#3a3e48', hi='#6a7080', lo='#1e2028'), hi='t', lo='b')   # the wringer
    for x in range(5, 11):
        c.px(x, 17 + (x % 2), rgb('#e8e4da'))                                        # the mop's strands
    for x in (2, 12):
        c.part(rows(x, h - 3, x + 2, h - 1), Mat('#26262c', hi='#4a4a54', lo='#121216'), hi='t', lo='b')
    return c


def wet_sign():
    """The yellow wet-floor sign: an A-frame, the little man slipping, CAUTION. 14 x 24."""
    w, h = 14, 24
    c = Cv(w, h)
    y = Mat('#f2c230', hi='#ffe27a', lo='#a87a10')
    c.part([(0, 5, 8), (1, 4, 9)] + [(r, 3 - (r - 2) // 8, 10 + (r - 2) // 8) for r in range(2, h)], y, hi='tl', lo='rb')
    c.rect(3, 4, 10, 5, rgb('#1a1a20'))
    tiny(c, 4, 4, '!', '#f2c230') if False else None
    # the slipping man
    for (x, yy) in ((7, 9), (6, 10), (7, 10), (6, 11), (5, 12), (8, 12), (4, 13), (9, 14), (5, 15), (6, 15), (7, 15), (8, 15), (9, 15), (10, 15)):
        c.px(x, yy, rgb('#1a1a20'))
    c.rect(3, 18, 10, 19, rgb('#1a1a20'))
    return c


def mirror():
    """The security mirror in the corner: a convex dome on a bracket, the shop bent round in it. 16 x 14."""
    c = Cv(16, 14)
    c.rect(7, 0, 8, 2, rgb('#5e6670'))
    pts = ellipse(8, 8, 7, 5.5)
    for y, x0, x1 in pts:
        for x in range(x0, x1 + 1):
            d = math.hypot((x - 8) / 7, (y - 8) / 5.5)
            col = mix(rgb('#c8d8e0'), rgb('#5a6a78'), d)
            if y > 9 and (x + y) % 3 == 0:
                col = rgb('#c8262e') if x % 4 == 0 else rgb('#f2c230')              # the shop's aisles, bent round
            if y == 6 and abs(x - 8) < 4:
                col = rgb('#eef4f8')
            c.px(x, y, col)
    for y, x0, x1 in pts:
        c.px(x0, y, rgb('#2a2a30')); c.px(x1, y, rgb('#2a2a30'))
    return c


def register():
    """The till: a black register with its green-lit screen, the receipt printer, a card reader on a stalk. 18 x 14."""
    c = Cv(18, 14)
    blk = Mat('#2a2a30', hi='#4a4a54', lo='#121216')
    c.part(rows(0, 6, 13, 13), blk, hi='tl', lo='rb')
    c.part(rows(2, 0, 11, 5), blk, hi='tl', lo='rb')
    c.rect(3, 1, 10, 4, rgb('#1a3a1a')); c.rect(4, 2, 9, 2, rgb('#7aff8a')); c.rect(4, 3, 7, 3, rgb('#4ac85a'))
    for x in range(1, 12, 2):
        c.px(x, 8, rgb('#5a5a66')); c.px(x, 10, rgb('#5a5a66'))
    c.part(rows(14, 4, 17, 9), blk, hi='tl', lo='rb')
    c.rect(15, 5, 16, 6, rgb('#5ad0f0'))
    c.rect(15, 10, 16, 13, rgb('#3a3a44'))
    return c


def candy_rack():
    """The candy rack on the counter's front, by the till: three rows of bars in their wrappers. 22 x 12."""
    c = Cv(22, 12)
    c.part(rows(0, 0, 21, 11), Mat('#3a3e48', hi='#6a7080', lo='#1e2028'), hi='tl', lo='rb')
    for r in range(3):
        for x in range(2, 20, 3):
            col = ('#c8262e', '#f2c230', '#6a3a1a', '#2a7cf0', '#f4f0e6', '#e86a20', '#3a9a4a')[hsh(x, r, 450) % 7]
            c.rect(x, 1 + r * 4, x + 1, 3 + r * 4, rgb(col)); c.px(x, 1 + r * 4, tint(rgb(col), 0.4))
    return c


# ══════════ the highway (for the page) ══════════

def traffic_sheet():
    """What goes by on the highway at night, for the page, small and seen as everything here is, from above and a little
    in front: [a car going left, a car going right, a lorry going left, a lorry going right], each in a 64 x 16 cell (the
    car at the left of its cell). The strip of roof seen from above, lit along its near edge; the windows; the side, lit
    at the top and shaded to the sill; the wheels; headlights bright at the front, red tail lights at the back, amber
    marker lamps along a lorry's trailer, its cab window lit."""
    cw, ch = 64, 16
    c = Cv(cw, ch * 4)
    for k in range(4):
        t = Cv(cw, ch)
        if k < 2:                                                                     # a car, nose to the left
            body = Mat('#3a4660', hi='#5a6a8a', lo='#1e2436')
            t.part([(3, 8, 16), (4, 7, 17), (5, 7, 17)], Mat('#4a5674', hi='#7a8aaa', lo='#2a3248'), hi='t', lo='b')   # its roof, from above
            t.part([(6, 6, 18), (7, 5, 19)], Mat('#1a2230', hi='#3a4a62', lo='#10141c'), hi='t', lo='b')          # the windows
            t.px(9, 6, rgb('#6a7a96')); t.px(14, 6, rgb('#6a7a96'))
            t.part([(7, 1, 4), (8, 0, 5)] + [(8, 20, 23)], Mat('#4a5674', hi='#7a8aaa', lo='#2a3248'), hi='t', lo='b')   # bonnet and boot, from above
            t.part(rows(0, 9, 23, 12), body, hi='t', lo='b')                          # the side
            t.rect(1, 9, 22, 9, body.hi)
            t.rect(12, 10, 12, 11, body.lo)                                            # the doors' seam
            for wx in (5, 18):
                t.part(ellipse(wx, 13, 2.2, 2.2), Mat('#16161c', hi='#3a3a44', lo='#0a0a0c'), hi='t', lo='b')
                t.px(wx, 13, rgb('#6a6e76'))
            t.rect(0, 10, 0, 11, rgb('#fff8d8')); t.px(1, 10, rgb('#fff8d8'))          # its headlight
            t.rect(23, 10, 23, 11, rgb('#ff3a2a'))                                     # its tail light
        else:                                                                         # a lorry: the cab at the left, the trailer behind
            cab = Mat('#5a3a30', hi='#8a5a48', lo='#2e1c16')
            t.part([(3, 2, 9), (4, 1, 10)], Mat('#6a4a3e', hi='#9a7060', lo='#3a2620'), hi='t', lo='b')            # the cab's roof
            t.part(rows(1, 5, 10, 12), cab, hi='tl', lo='b')
            t.rect(2, 6, 6, 8, rgb('#e8c870')); t.rect(2, 6, 6, 6, rgb('#fff0b0'))     # the lit cab window
            t.rect(8, 7, 9, 11, cab.lo)                                                # its door
            t.rect(0, 10, 1, 11, rgb('#fff8d8'))
            t.part(rows(13, 0, 61, 2), Mat('#8a8e98', hi='#b4b8c2', lo='#5a5e68'), hi='t', lo='b')               # the trailer's roof
            for y in range(3, 12):                                                     # its side: ribbed, lit at the top
                for x in range(13, 62):
                    col = rgb('#6a6e78') if (x - 13) % 6 else rgb('#4a4e58')
                    if (x - 13) % 6 == 1:
                        col = rgb('#7a7e88')
                    if y == 3:
                        col = rgb('#9aa0aa')
                    elif y >= 10:
                        col = rgb('#3a3e48')
                    t.px(x, y, col)
            for x in range(16, 61, 8):
                t.px(x, 3, rgb('#ffb02a'))                                             # the marker lamps
            t.rect(61, 8, 61, 11, rgb('#ff3a2a'))                                      # the tail light
            t.rect(13, 12, 61, 12, rgb('#14161e'))
            for wx in (5, 20, 48, 54):
                t.part(ellipse(wx, 13.5, 2.2, 2.2), Mat('#16161c', hi='#3a3a44', lo='#0a0a0c'), hi='t', lo='b')
                t.px(wx, 13, rgb('#6a6e76'))
        c.paste(t.flipped() if k % 2 else t, 0, k * ch)
    return c

def atm():
    """A cash machine in the shop's corner: a grey steel cabinet, its screen lit blue, the keypad, the card slot lit
    green, the slot for the notes, ATM on its brow, a surcharge sticker. 20 x 36."""
    w, h = 20, 36
    c = Cv(w, h)
    c.part(rows(0, 0, w - 1, h - 1), Mat('#6a707c', hi='#a4aab6', lo='#3a3e48'), hi='tl', lo='rb')
    c.rect(1, 1, w - 2, 6, rgb('#2a5ab8')); tiny(c, 4, 1, 'ATM', '#ffffff')
    c.rect(3, 8, w - 4, 16, rgb('#1a1e26')); c.rect(4, 9, w - 5, 15, rgb('#3a8ae0'))
    c.rect(5, 10, 12, 10, rgb('#c8e8ff')); c.rect(5, 12, 10, 12, rgb('#8ac0f0')); c.rect(5, 14, 13, 14, rgb('#8ac0f0'))
    for r in range(3):
        for k in range(3):
            c.px(5 + k * 2, 19 + r * 2, rgb('#d8dce2'))
    c.rect(12, 19, 15, 19, rgb('#5ae06a')); c.rect(12, 22, 15, 23, rgb('#1a1a20'))
    c.rect(4, 27, 15, 28, rgb('#1a1a20'))
    c.rect(3, 30, 8, 32, rgb('#f2c230'))
    return c


def freezer():
    """The ice-cream chest freezer: white, its sliding glass lids on top lit from inside (tubs and boxes and bars seen
    through them), ICE CREAM on its front in blue. 48 x 22."""
    w, h = 48, 22
    c = Cv(w, h)
    c.part(rows(0, 0, w - 1, 11), Mat('#e8eef4', hi='#ffffff', lo='#a4acb8'), hi='tl', lo='rb')
    for k in range(2):
        x0 = 2 + k * 22
        c.rect(x0, 2, x0 + 20, 9, rgb('#cfe8f8'))
        for x in range(x0 + 1, x0 + 20, 3):
            col = ('#f2c230', '#c8262e', '#2a7cf0', '#f4f0e6', '#8a4a2a', '#f07ad0')[hsh(x, k, 460) % 6]
            c.rect(x, 3 + (x % 2), x + 1, 8, rgb(col))
        for x in range(x0, x0 + 21):
            if (x - 2) % 9 in (0, 1):
                c.px(x, 2 + (x % 3), rgb('#ffffff'))
        c.rect(x0, 9, x0 + 20, 9, rgb('#8aa8c0'))
    c.part(rows(0, 12, w - 1, h - 1), Mat('#dfe6ee', hi='#ffffff', lo='#98a2ae'), hi='t', lo='rb')
    tiny(c, 6, 14, 'ICE CREAM', '#2a5ab8')
    c.rect(1, h - 2, w - 2, h - 1, rgb('#4a525c'))
    return c


def soda_stack():
    """Cases of soda stacked on a pallet by the door: a pyramid of twelve-packs in their colours. 40 x 22."""
    w, h = 40, 22
    c = Cv(w, h)
    c.part(rows(0, h - 3, w - 1, h - 1), Mat('#a07a4a', hi='#c89a64', lo='#6a4a28'), hi='t', lo='b')
    for r, (n, x0) in enumerate(((4, 0), (3, 5), (2, 10))):
        for k in range(n):
            x, y = x0 + k * 10, h - 9 - r * 6
            col = ('#c8262e', '#2a5ab8', '#3a9a4a', '#f2c230')[(k + r) % 4]
            c.part(rows(x, y, x + 9, y + 5), Mat(col, hi=tint(rgb(col), 0.35), lo=shade(rgb(col), 0.35)), hi='tl', lo='rb')
            c.rect(x + 2, y + 2, x + 7, y + 2, rgb('#f4f0e6'))
    return c


def firewood():
    """A rack of firewood bundles in their netting, with a sign (WOOD): 26 x 26."""
    w, h = 26, 26
    c = Cv(w, h)
    c.part(rows(0, 0, w - 1, 6), Mat('#2a6a3a', hi='#4f9a62', lo='#16301e'), hi='tl', lo='rb')
    tiny(c, (w - tiny_w('WOOD')) // 2, 1, 'WOOD', '#f4f0e6')
    for r in range(3):
        for k in range(3):
            x, y = 1 + k * 8, 7 + r * 6
            c.part(rows(x, y, x + 7, y + 5), Mat('#8a5a34', hi='#b07a4a', lo='#56361c'), hi='tl', lo='rb')
            for (dx, dy) in ((1, 1), (4, 2), (2, 4), (6, 3)):
                c.px(x + dx, y + dy, rgb('#d8b080'))
            c.rect(x, y + 3, x + 7, y + 3, rgb('#e8d8a0'))
    for x in (0, w - 1):
        c.rect(x, 6, x, h - 1, rgb('#3a3e48'))
    return c


def washer():
    """A display of windscreen-washer jugs: blue jugs on a little steel rack. 18 x 16."""
    c = Cv(18, 16)
    for k in range(3):
        x = 1 + k * 6
        c.part(rows(x, 2, x + 4, 12), Mat('#3a8ae0', hi='#8ac0ff', lo='#1a4a9a'), hi='tl', lo='rb')
        c.rect(x + 3, 0, x + 4, 1, rgb('#f2c230'))
        c.rect(x + 1, 6, x + 3, 8, rgb('#f4f0e6'))
    c.part(rows(0, 13, 17, 15), Mat('#a8b0ba', hi='#dde3ea', lo='#5e6670'), hi='t', lo='b')
    return c


def cone():
    """A traffic cone, orange with a white band: 9 x 13."""
    c = Cv(9, 13)
    c.part([(r, 4 - r // 3, 4 + r // 3) for r in range(0, 11)], Mat('#ff7a1a', hi='#ffb06a', lo='#b84a0a'), hi='tl', lo='rb')
    c.rect(3, 5, 5, 6, rgb('#f4f4f0'))
    c.part(rows(0, 11, 8, 12), Mat('#2a2a30', hi='#4a4a54', lo='#121216'), hi='t', lo='b')
    return c
