#!/usr/bin/env python3
"""Draws the scenes' music players (the boombox on the beach, the calliope at the carnival...) and says where they go.

    python scripts/make-players.py              writes the sheet and the list
    python scripts/make-players.py --preview    also lays each one into its scene's preview, art/players-<id>.png

Every scene has a music player of its own that plays the scene's station (shared/stations.ts) on the house's Player
(client/src/components/Music.tsx clickRadio). Some scenes had one drawn in their own picture already (the diner's
jukebox, the motel's radio, the gym's boombox, the speakeasy's gramophone on the stage, the studio's record player, the
drive-in's window speakers): those are only given a spot to click and notes to float. The rest are drawn here, with the
clubhouse's own tools (scripts/make-clubhouse.py: its materials, light from the top left, the dark outline), one dot to
a pixel like the scenes, and laid over the scene by the page (client/src/components/ScenePlayer.tsx), sorted by the y of
their foot like people and furniture. Each is drawn twice side by side: still, and playing (lights up, cones out); the
page swaps between the two to the beat while the Player plays.

Written: client/src/basement/players.png (the sheet, drawn 4 times over like the scenes' pictures, so it stays crisp)
and client/src/basement/players-list.ts (where each picture is on the sheet, and each scene's player: what, where,
the spot to click, where the notes rise from, and the floor it stands on, which the page takes out of the walkable
floor). Not a .gen.ts: that name means a scene's layout to client/src/basement/index.ts.
"""
import importlib.util
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
spec = importlib.util.spec_from_file_location('mc', os.path.join(HERE, 'make-clubhouse.py'))
mc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mc)
Cv, Mat, rgb, mix, shade, tint, ellipse = mc.Cv, mc.Mat, mc.rgb, mc.mix, mc.shade, mc.tint, mc.ellipse
UP = 4                                          # the sheet is drawn this many times over

BLACK = Mat('#2b2a33', hi='#4a4956', lo='#18171e')
CHROME = Mat('#b8bcc8', hi='#eef0f6', lo='#7c8090')
STEEL = Mat('#6e7280', hi='#9aa0ae', lo='#4a4d58')
RED = Mat('#c8323a', hi='#ec5a5a', lo='#8a1e2a')
GOLD = Mat('#d8a63a', hi='#ffe27a', lo='#9a6a1e')
BRASS = Mat('#c89a3a', hi='#f6d878', lo='#8a6020')
WALNUT = Mat('#6a4026', hi='#8e5a36', lo='#462818')
OAK = Mat('#9a6a3a', hi='#c08c52', lo='#6a4424')
CREAM = Mat('#efe4c8', hi='#fffaea', lo='#c8b898')
TEAL = Mat('#3aa6a0', hi='#6ad2c6', lo='#24706e')
CLOTH = Mat('#b89a6a', hi='#d4b886', lo='#8a7048')
ORANGE = Mat('#e0762a', hi='#ffa050', lo='#a24e18')


def R(x0, y0, x1, y1):
    return [(y, x0, x1) for y in range(y0, y1 + 1)]


def disc(c, cx, cy, r, col, ry=None):
    for y, a, b in ellipse(cx, cy, r, ry or r):
        for x in range(a, b + 1):
            c.px(x, y, col)


def speaker(c, cx, cy, r, on):
    """A round speaker: rim, cone, dust cap; pushed out (lit) while it plays."""
    disc(c, cx, cy, r, STEEL.lo)
    disc(c, cx, cy, r - 1, rgb('#3a3a46') if not on else rgb('#4a4a58'))
    disc(c, cx, cy, max(1, r - 2 - (0 if on else 1)), rgb('#24242c'))
    c.px(cx, cy, CHROME.hi if on else CHROME.base)
    c.px(cx - r + 1, cy - 1, CHROME.hi)


# ───────────────────────── the players ─────────────────────────

def boombox(c, on, body=BLACK, trim=RED):
    """A boombox stood on the ground: 22 x 13, the handle over the top."""
    c.part(R(5, 0, 16, 0) + R(5, 1, 5, 2) + R(16, 1, 16, 2), CHROME)                     # the handle
    c.part(R(0, 3, 21, 12), body)
    c.part(R(1, 3, 20, 4), Mat(trim.base, hi=trim.hi, lo=trim.lo))                       # the stripe along the top
    speaker(c, 4, 8, 3 + (1 if on else 0) * 0, on)
    speaker(c, 17, 8, 3, on)
    c.part(R(8, 6, 13, 10), Mat('#1c1c22', hi='#3a3a46', lo='#101014'))                   # the cassette deck
    c.rect(9, 7, 12, 8, rgb('#c8c0a8'))
    c.px(10, 7, rgb('#3a3020')); c.px(11, 7, rgb('#3a3020'))
    for k, col in enumerate(('#e05050', '#e0c040', '#50c060')):                          # buttons / level lights
        c.px(9 + k, 5, rgb(col) if on and k < 3 else rgb('#5a5a66'))
    c.px(20, 1, CHROME.base); c.px(21, 0, CHROME.hi)                                     # the aerial's tip


def transistor(c, on, body=TEAL):
    """A little portable radio: 13 x 11, strap handle, grille and dial."""
    c.part(R(3, 0, 9, 0) + R(2, 1, 2, 2) + R(10, 1, 10, 2), Mat('#5a3a22', hi='#7a5230', lo='#3a2414'))
    c.part(R(0, 3, 12, 10), body)
    c.part(R(1, 4, 7, 9), CREAM)                                                         # the grille
    for y in range(5, 9, 1):
        for x in range(2, 7):
            if (x + y) % 2 == 0:
                c.px(x, y, CREAM.lo)
    disc(c, 10, 6, 1, CHROME.base)                                                       # the dial
    c.px(10, 6, rgb('#ffd860') if on else CHROME.lo)
    c.px(9, 9, GOLD.hi if on else GOLD.base); c.px(11, 9, GOLD.base)


def cathedral(c, on, wood=WALNUT):
    """A wooden table radio with an arched top (a 'cathedral' set): 13 x 15."""
    spans = []
    for y in range(0, 15):
        if y < 4:
            half = [3, 5, 6, 6][y]
            spans.append((y, 6 - half, 6 + half))
        else:
            spans.append((y, 0, 12))
    c.part(spans, wood)
    arch = []                                                                            # the cloth grille in its arch
    for y in range(3, 9):
        half = [2, 3, 4, 4, 4, 4][y - 3]
        arch.append((y, 6 - half, 6 + half))
    c.part(arch, CLOTH)
    for y in range(4, 9):
        c.px(4, y, wood.lo); c.px(8, y, wood.lo); c.px(6, y, wood.lo)                    # the fretwork
    c.rect(3, 10, 9, 11, rgb('#e8d8a0') if on else rgb('#b8a878'))                         # the lit dial
    c.px(6, 10, rgb('#c03020'))
    c.px(2, 13, GOLD.base); c.px(10, 13, GOLD.base)                                       # the knobs


def console(c, on):
    """A wooden floor-standing radio cabinet (the lodge's): 22 x 26, on short legs."""
    c.part(R(0, 0, 21, 21), WALNUT)
    c.part(R(1, 0, 20, 1), Mat(WALNUT.hi, hi=tint(WALNUT.hi, 0.2), lo=WALNUT.base))       # the lid
    c.part(R(3, 4, 18, 7), Mat('#3a2a1a', hi='#5a4228', lo='#24180e'))                     # the dial window
    c.rect(4, 5, 17, 6, rgb('#f0d890') if on else rgb('#a8946a'))
    for x in range(5, 17, 3):
        c.px(x, 5, rgb('#6a4a20'))
    c.px(9 if on else 7, 5, rgb('#c03020')); c.px(9 if on else 7, 6, rgb('#c03020'))
    c.part(R(3, 10, 18, 19), CLOTH)                                                       # the speaker cloth
    for x in range(5, 18, 3):
        c.rect(x, 10, x, 19, WALNUT.base)                                                 # its wooden bars
    c.px(5, 8, GOLD.hi); c.px(16, 8, GOLD.hi)                                              # the knobs
    for x in (1, 19):
        c.part(R(x, 22, x + 1, 25), WALNUT)                                                # the legs


def gramophone(c, on):
    """A gramophone on its box: 17 x 20, its brass horn's bell turned towards us, up and to the left."""
    c.part(R(3, 13, 15, 19), OAK)                                                         # the box
    c.part(R(3, 12, 15, 12), Mat(OAK.hi, hi=tint(OAK.hi, 0.2), lo=OAK.base))
    c.px(16, 15, BRASS.base); c.px(16, 16, BRASS.hi)                                       # the crank
    disc(c, 9, 11, 5, rgb('#1a1a20'), 1)                                                   # the record, flat
    c.px(9, 11, RED.base)
    c.px(6 if on else 12, 11, rgb('#5a5a6a'))                                              # its shine goes round
    c.part(R(13, 7, 13, 10) + R(10, 6, 13, 6), BRASS)                                      # the neck, up from the arm
    disc(c, 6, 5, 5, BRASS.lo, 5)                                                          # the bell
    disc(c, 6, 5, 4, BRASS.base, 4)
    disc(c, 5, 4, 3, BRASS.hi, 3)
    disc(c, 7, 6, 2, rgb('#4a3010'), 2)                                                    # down its throat
    c.px(7, 6, rgb('#22160a'))
    for k in range(0, 8, 2):                                                               # the petals' seams
        dx, dy = [(0, -4), (4, 0), (0, 4), (-4, 0), (3, -3), (3, 3), (-3, 3), (-3, -3)][k]
        c.px(6 + dx, 5 + dy, BRASS.lo)


def calliope(c, on):
    """The carnival's calliope wagon: 44 x 38, brass whistles on a red and gold wagon with spoked wheels."""
    c.part(R(4, 0, 39, 2), Mat('#f0d070', hi='#fff2b0', lo='#b89030'))                     # the canopy's gold edge
    for x in range(4, 40):                                                                  # its red and cream scallops
        c.px(x, 3, RED.base if (x // 4) % 2 else CREAM.base)
        if x % 4 == 1:
            c.px(x, 4, RED.lo if (x // 4) % 2 else CREAM.lo)
    c.part(R(5, 5, 6, 13) + R(37, 5, 38, 13), GOLD)                                         # the posts
    for k, x in enumerate(range(9, 35, 3)):                                                # the whistles, tallest in the middle
        top = 5 + abs(k - 4) + (k % 2)
        c.part(R(x, top + 1, x + 1, 14), BRASS)
        c.px(x, top, BRASS.hi if not on or k % 2 else rgb('#fff6d0')); c.px(x + 1, top, BRASS.base)
        c.px(x, top + 3, BRASS.lo); c.px(x + 1, top + 3, BRASS.lo)                          # the mouth
    c.part(R(2, 15, 41, 28), RED)                                                          # the wagon's body
    c.part(R(2, 15, 41, 16), GOLD)                                                         # its gold rails
    c.part(R(2, 28, 41, 28), GOLD)
    c.part(R(8, 18, 35, 25), Mat('#7a1a24', hi='#a02a34', lo='#561018'))                   # the panel
    for k, x in enumerate(range(11, 34, 4)):                                               # its stars / bulbs
        lit = on and (k % 2 == 0)
        c.px(x, 21, rgb('#fff2a0') if lit else GOLD.hi)
        c.px(x - 1, 21, GOLD.base); c.px(x + 1, 21, GOLD.base); c.px(x, 20, GOLD.base); c.px(x, 22, GOLD.base)
    for x in range(3, 41, 4):
        c.px(x, 26 + (x // 4) % 2, GOLD.base)
    for cx in (10, 33):                                                                    # spoked wheels
        disc(c, cx, 31, 6, rgb('#3a2414'))
        disc(c, cx, 31, 5, GOLD.base)
        disc(c, cx, 31, 4, RED.lo)
        for dx, dy in ((0, -4), (0, 4), (-4, 0), (4, 0), (-3, -3), (3, 3), (-3, 3), (3, -3)):
            c.px(cx + dx // 1, 31 + dy, GOLD.hi)
            c.px(cx + dx // 2, 31 + dy // 2, GOLD.base)
        c.px(cx, 31, GOLD.hi)
    c.part(R(40, 25, 43, 26), Mat('#5a3a22'))                                              # the tongue


def jukebox(c, on):
    """A neon jukebox (the arcade's): 20 x 31, arched top, bubble tubes, chrome grille."""
    spans = []
    for y in range(0, 31):
        half = 10 if y > 4 else [5, 7, 8, 9, 10][y]
        spans.append((y, 10 - half, 9 + half))
    c.part(spans, Mat('#4a2a5a', hi='#6a4a80', lo='#2a1838'))
    neon = [rgb('#ff4aa8'), rgb('#4af0ff'), rgb('#ffe04a')]
    for y in range(1, 26):                                                                 # the bubble tubes up each side
        k = (y // 3 + (1 if on else 0)) % 3
        col = neon[k] if on else mix(neon[k], rgb('#4a2a5a'), 0.45)
        c.px(1 if y > 4 else 10 - [5, 7, 8, 9, 10][y] + 1, y, col)
        c.px(18 if y > 4 else 9 + [5, 7, 8, 9, 10][y] - 1, y, col)
    c.part(R(4, 3, 15, 10), Mat('#1a1030', hi='#2a2048', lo='#100a20'))                    # the window, records inside
    for x in range(5, 15, 2):
        c.rect(x, 5, x, 9, rgb('#c8c0e0') if on else rgb('#8a84a0'))
    c.px(9 if on else 11, 4, rgb('#ffe04a'))
    c.part(R(4, 13, 15, 14), CHROME)                                                       # the selection strip
    for x in range(5, 15, 2):
        c.px(x, 13, rgb('#ff4aa8') if on else rgb('#a07090'))
    c.part(R(4, 17, 15, 26), CHROME)                                                       # the grille
    for y in range(18, 26, 2):
        c.rect(5, y, 14, y, CHROME.lo)
    c.part(R(2, 28, 17, 30), Mat('#2a1838', hi='#4a2a5a', lo='#180c22'))                   # the plinth


def pa(c, on):
    """Two horn loudspeakers on a bracket, as on a ballpark's light pole: 21 x 12, their mouths turned out and to us."""
    c.part(R(9, 0, 11, 11), STEEL)                                                         # the bracket
    c.part(R(6, 5, 14, 6), STEEL)
    GREY = Mat('#c8ccd4', hi='#f0f2f6', lo='#8a909c')
    for side in (-1, 1):
        cx = 10 + side * 7
        c.part(R(min(cx, 10 + side * 3), 4, max(cx, 10 + side * 3), 7), GREY)              # the throat
        disc(c, cx, 5, 3, GREY.lo, 5)                                                       # the flare, seen end on
        disc(c, cx, 5, 2, GREY.base, 4)
        disc(c, cx + side, 5, 1, rgb('#5a5a6a') if on else rgb('#2a2a34'), 3)               # its mouth
        c.px(cx - 2, 1, GREY.hi)


def turntable(c, on):
    """The rooftop's record player on a crate, a speaker each side: 28 x 20."""
    for x0 in (0, 22):                                                                     # the speakers
        c.part(R(x0, 4, x0 + 5, 19), Mat('#3a2a22', hi='#5a4232', lo='#22160e'))
        speaker(c, x0 + 3, 9, 2, on)
        speaker(c, x0 + 3, 15, 2, on)
    c.part(R(7, 11, 20, 19), OAK)                                                           # the crate
    for x in range(8, 20, 3):
        c.px(x, 14, OAK.lo); c.px(x, 17, OAK.lo)
    c.part(R(7, 6, 20, 10), Mat('#2a2a32', hi='#4a4a56', lo='#18181e'))                    # the deck
    disc(c, 12, 8, 4, rgb('#141418'), 2)                                                    # the record
    c.px(12, 8, ORANGE.base)
    c.px(10 if on else 14, 7, rgb('#5a5a6a'))
    c.part(R(17, 6, 17, 9), CHROME)                                                         # the tone arm
    c.px(16, 9, CHROME.hi)
    c.px(19, 7, rgb('#50e070') if on else rgb('#3a5a40'))                                   # the power light


KINDS = {
    # kind: (draw, width, height, the dot the notes rise from (in the picture))
    'boombox': (boombox, 22, 13, (11, 2)),
    'boombox_red': (lambda c, on: boombox(c, on, body=Mat('#c8323a', hi='#ec5a5a', lo='#8a1e2a'), trim=Mat('#e8e8ee', hi='#ffffff', lo='#a8a8b0')), 22, 13, (11, 2)),
    'boombox_silver': (lambda c, on: boombox(c, on, body=Mat('#a8acb8', hi='#d8dce4', lo='#6c7080'), trim=Mat('#3a6ad0', hi='#6a9af0', lo='#24448a')), 22, 13, (11, 2)),
    'transistor': (transistor, 13, 11, (6, 1)),
    'transistor_red': (lambda c, on: transistor(c, on, body=Mat('#c8423a', hi='#ec6a5a', lo='#8a2a22')), 13, 11, (6, 1)),
    'transistor_wood': (lambda c, on: transistor(c, on, body=OAK), 13, 11, (6, 1)),
    'cathedral': (cathedral, 13, 15, (6, 0)),
    'console': (console, 22, 26, (11, 0)),
    'gramophone': (gramophone, 17, 20, (4, 0)),
    'calliope': (calliope, 44, 38, (21, 4)),
    'jukebox': (jukebox, 20, 31, (10, 0)),
    'pa': (pa, 21, 12, (10, 0)),
    'turntable': (turntable, 28, 20, (13, 4)),
}

# ───────────────────────── where they go ─────────────────────────
# Each scene: what (a kind above, drawn here, or 'baked': drawn in the scene's own picture already), at (the picture's
# top left, in the scene's dots), z (the y it sorts at: its foot; on a table or up a pole, just above the table's or the
# pole's own z in the scene's .gen.ts `over`, or the table is drawn over it), name (what the menu and the pointer call it), and
# for 'baked' ones hot (the box to click) and notes (where they rise from). block: the floor it takes from people,
# [x0, y0, x1, y1], or None when it stands where nobody walks (on a table, up a pole). hot: false when the scene's own
# code already has a spot to click for it (diner, motel, gym), so only its notes are added (or not: noted=True when the
# scene already floats notes off it).
PLACES = {
    'street':     dict(kind='boombox_red', at=(262, 166), name='The boombox', block=(262, 172, 284, 179)),
    'gokart':     dict(kind='pa', at=(6, 112), z=217, name='The loudspeakers', block=None),
    'cages':      dict(kind='pa', at=(4, 146), z=253, name='The loudspeakers', block=None),
    'archery':    dict(kind='cathedral', at=(391, 117), z=153, name='The radio', block=None),
    'tennis':     dict(kind='boombox_silver', at=(156, 232), name='The boombox', block=(156, 238, 178, 245)),
    'carnival':   dict(kind='calliope', at=(8, 140), name='The calliope', block=(9, 152, 51, 178)),
    'arcade':     dict(kind='jukebox', at=(214, 146), name='The jukebox', block=(214, 166, 234, 177)),
    'beach':      dict(kind='boombox', at=(288, 182), name='The boombox', block=(288, 188, 310, 195)),
    'drivein':    dict(kind='baked', name='The car speaker', hot=[(70, 128, 15, 31), (150, 128, 13, 31), (231, 128, 15, 31), (331, 128, 14, 31)],
                       notes=[(77, 128), (156, 128), (238, 128), (338, 128)]),
    'diner':      dict(kind='baked', name='The jukebox', hot=None, noted=True),
    'rooftop':    dict(kind='turntable', at=(328, 168), name='The record player', block=(328, 178, 356, 188)),
    'overlook':   dict(kind='transistor_red', at=(294, 222), z=243, name='The radio', block=None),
    'springs':    dict(kind='transistor_wood', at=(55, 110), z=150, name='The radio', block=None),
    'gasstation': dict(kind='transistor', at=(284, 138), name='The radio', block=(284, 143, 297, 149)),
    'motel':      dict(kind='baked', name='The radio', hot=None, noted=True),
    'garden':     dict(kind='transistor_wood', at=(148, 104), z=118, name='The radio', block=None),
    'lodge':      dict(kind='console', at=(372, 80), name='The radio', block=(372, 96, 394, 106)),
    'river':      dict(kind='boombox_red', at=(24, 122), z=147, name='The boombox', block=None),
    'park':       dict(kind='transistor', at=(44, 99), z=112, name='The radio', block=None),
    'speakeasy':  dict(kind='baked', name='The gramophone', hot=[(274, 68, 26, 30)], notes=[(282, 72)]),
    'studio':     dict(kind='baked', name='The record player', hot=[(272, 280, 28, 14)], notes=[(284, 280)]),
    'library':    dict(kind='gramophone', at=(197, 58), z=80, name='The gramophone', block=None),
    'gym':        dict(kind='baked', name='The boombox', hot=None, notes=[(480, 66)]),
    'soccer':     dict(kind='pa', at=(138, 228), z=290, name='The loudspeakers', block=None),
}


def sprite(kind, on):
    """Still or playing, outlined, with the line of shade under its foot that the scenes' furniture has."""
    draw, w, h, _ = KINDS[kind]
    c = Cv(w + 2, h + 3)
    t = Cv(w, h)
    draw(t, on)
    c.paste(t, 1, 1)
    a = mc.outline(c.a)
    if kind != 'pa':
        for x in range(w + 2):
            col = np.nonzero(a[:, x, 3])[0]
            if len(col) and col.max() >= h:                                  # (a column that reaches the floor)
                a[col.max() + 1, x] = (20, 14, 40, 90)
    return a


def main():
    cells, x = {}, 0
    pics = []
    for kind, (_, w, h, notes) in KINDS.items():
        a, b = sprite(kind, False), sprite(kind, True)
        cells[kind] = dict(x=x, w=w + 2, h=h + 3, notes=[notes[0] + 1, notes[1] + 1])
        pics.append((x, a, b))
        x += (w + 2) * 2 + 1
    height = max(p[1].shape[0] for p in pics)
    sheet = np.zeros((height, x, 4), np.uint8)
    for x0, a, b in pics:
        sheet[:a.shape[0], x0:x0 + a.shape[1]] = a
        sheet[:b.shape[0], x0 + a.shape[1]:x0 + a.shape[1] * 2] = b
    Image.fromarray(sheet).resize((sheet.shape[1] * UP, sheet.shape[0] * UP), Image.NEAREST).save(os.path.join(ROOT, 'client', 'src', 'basement', 'players.png'))
    places = {}
    for sid, p in PLACES.items():
        q = dict(kind=p['kind'], name=p['name'])
        if p['kind'] == 'baked':
            q['hot'] = [list(r) for r in p['hot']] if p.get('hot') else None
            q['notes'] = [list(n) for n in p['notes']] if p.get('notes') else None
            q['noted'] = bool(p.get('noted'))
        else:
            cell = cells[p['kind']]
            ax, ay = p['at']
            q['at'] = [ax - 1, ay - 1]                                     # (the outline's dot round it)
            q['z'] = p.get('z', ay + cell['h'] - 3)
            q['notes'] = [[ax - 1 + cell['notes'][0], ay - 1 + cell['notes'][1]]]
            q['block'] = list(p['block']) if p.get('block') else None
        places[sid] = q
    with open(os.path.join(ROOT, 'client', 'src', 'basement', 'players-list.ts'), 'w', encoding='utf8', newline='\n') as f:
        f.write('// Written by scripts/make-players.py: do not edit. Where each music player is on players.png (UP times over),\n')
        f.write('// and where each scene has its own (client/src/components/ScenePlayer.tsx).\n')
        f.write(f'export const UP = {UP};\n')
        f.write(f'export const SHEET = {json.dumps(dict(w=x, h=height))};\n')
        f.write('export const CELLS: Record<string, { x: number; w: number; h: number; notes: number[] }> = ' + json.dumps(cells) + ';\n')
        f.write('export type Place = { kind: string; name: string; at?: number[]; z?: number; notes?: number[][] | null; block?: number[] | null; hot?: number[][] | null; noted?: boolean };\n')
        f.write('export const PLACES: Record<string, Place> = ' + json.dumps(places) + ';\n')
    print(f'players.png: {len(cells)} kinds, {x} x {height}; {len(places)} scenes')
    if '--preview' in sys.argv:
        preview(cells, sheet)


def preview(cells, sheet):
    """Each scene's preview picture (art/basement-<id>.png, two times over) with its player laid in, still and playing
    side by side, and a close-up, to look at."""
    for sid, p in PLACES.items():
        src = os.path.join(ROOT, 'art', f'basement-{sid}.png')
        im = Image.open(src).convert('RGBA')
        k = im.size[0] // 528
        if p['kind'] != 'baked':
            cell = cells[p['kind']]
            ax, ay = p['at']
            for on in (0, 1):
                crop = sheet[:cell['h'], cell['x'] + cell['w'] * on:cell['x'] + cell['w'] * (on + 1)]
                spr = Image.fromarray(crop).resize((cell['w'] * k, cell['h'] * k), Image.NEAREST)
                frame = im.copy()
                frame.alpha_composite(spr, ((ax - 1) * k, (ay - 1) * k))
                if on == 0:
                    still = frame
                else:
                    lit = frame
            out = still
        else:
            out = im
            lit = im
        x0, y0 = (p['at'] if p['kind'] != 'baked' else (p['hot'] or [(200, 100, 0, 0)])[0][:2]) if p['kind'] != 'baked' or p.get('hot') else (200, 100)
        box = (max(0, (x0 - 60) * k), max(0, (y0 - 50) * k), min(im.size[0], (x0 + 80) * k), min(im.size[1], (y0 + 60) * k))
        close = Image.new('RGBA', ((box[2] - box[0]) * 4 + 8, (box[3] - box[1]) * 2), (0, 0, 0, 255))
        close.paste(out.crop(box).resize(((box[2] - box[0]) * 2, (box[3] - box[1]) * 2), Image.NEAREST), (0, 0))
        close.paste(lit.crop(box).resize(((box[2] - box[0]) * 2, (box[3] - box[1]) * 2), Image.NEAREST), ((box[2] - box[0]) * 2 + 8, 0))
        close.save(os.path.join(sys.argv[sys.argv.index('--preview') + 1] if len(sys.argv) > sys.argv.index('--preview') + 1 else os.path.join(ROOT, 'art'), f'players-{sid}.png'))


if __name__ == '__main__':
    main()
