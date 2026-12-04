"""The recording studio: the basement fitted out as a studio in two halves, either side of a glass partition.

The control room (left, with the stairs): dark walnut boards and a rug, the back wall in slatted walnut with a warm LED
strip along the soffit, a gig poster, three gold records (the page names whose they are), the tape rack (the page fills
its slots with the tracks bounced to it), a narrow poster and a rack of outboard gear with lit meters. In the middle the
big console: a meter bridge (the page lights its meters with the beat), two screens on it (an arrangement, the mixer),
sixteen channel strips of knobs and faders and a master section; near-field monitors on stands either side (the page
moves their cones), the producer's chair in front of it, the couch along the back of the room with a lava lamp beside
it, a mini fridge for drinks in the corner.

The live room (right), through the partition's wide window and its doorway (the ON AIR light hangs high on its back
wall over the guitar combo: the page lights it while the beat plays): a pale maple floor, acoustic foam and wooden diffusers on the walls, a drum kit
on a rug (the drummer sits behind it), a guitar combo with an electric guitar on its stand, a bass rig with the bass on
its stand, a keyboard on its X stand with a stool, a vocal mic with a pop shield and a music stand, two gobos, and cables
across the floor to a stage box.

The beat machine itself, and everything that moves, is client/src/basement/studio.tsx and server/basement/studio.ts."""

TITLE = 'Recording studio'
BLURB = 'A beat everybody programs together'
ORDER = 55

PX0, PX1 = 324, 333                  # the partition: its two edges
VIGNETTE = 0.3
PEND, STUB = 234, 290                # the glass partition runs from the back wall to PEND; the doorway; a stub from STUB
CONSOLE = (110, 254, 116, 180)       # the console: x0, x1, the meter bridge's top, its front
CHAIR = (182, 197)                   # the producer's chair: the sitter's feet
KIT = (420, 141)                     # the drummer's feet (the kit in front of them)
KEYS = (356, 412, 262)               # the keyboard: x0, x1, the top of its keys
MIC = (478, 232)                     # the singer's feet (the mic to their left)


def draw(mc, L):
    import math
    rgb, mix, shade, tint, Mat, base = mc.rgb, mc.mix, mc.shade, mc.tint, mc.Mat, mc.base
    WALL, FLOOR_END, W = mc.WALL, mc.FLOOR_END, mc.W
    hsh = mc.hsh
    T = L['things']

    walnut = Mat('#4a2c1a', hi='#6e4428', lo='#2a160c')
    walnut_g = Mat('#4a2c1a', hi='#6e4428', lo='#2a160c', pat=mc.grain(3, depth=0.12))
    steel = Mat('#8a8e98', hi='#c8ccd4', lo='#4a4e58')
    black = Mat('#1e1c22', hi='#3c3a44', lo='#0a090c')
    chrome = Mat('#aeb8c6', hi='#eef2f6', lo='#5f6a7a')

    def in_stairs(x, y):
        return 6 <= x <= 43 and 148 <= y <= 226

    def box3(c, x0, top, x1, bot, depth, top_mat, front_mat, anchor=None):
        """A box seen from above and in front: its top, then its front face down to the floor."""
        c.part(mc.rows(x0, top, x1, top + depth - 1), top_mat, hi='tl', lo='r', anchor=anchor)
        c.part(mc.rows(x0, top + depth, x1, bot), front_mat, hi='l', lo='rb', anchor=anchor)
        c.rect(x0 + 1, top + depth - 1, x1 - 1, top + depth - 1, top_mat.hi)
        c.rect(x0 + 1, top + depth, x1 - 1, top + depth, front_mat.lo)

    def disc(c, cx, cy, r, col, ry=None, lit=0.3):
        """A round thing seen face on, lit from the top left."""
        ry = ry or r
        col = rgb(col) if isinstance(col, str) else col
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - r) - 1, int(cx + r) + 2):
                d = ((x - cx) / r) ** 2 + ((y - cy) / ry) ** 2
                if d > 1.0:
                    continue
                l = -((x - cx) / r + (y - cy) / ry) / 2
                c.px(x, y, tint(col, lit * l) if l > 0.2 else shade(col, -lit * 1.4 * l) if l < -0.2 else col)

    # ════════════════════════ the floors ════════════════════════
    # the control room: dark walnut boards, each a little different, with grain; the live room: pale maple, narrower
    dark_boards = [rgb('#4a3020'), rgb('#432a1c'), rgb('#503424')]
    maple = [rgb('#8e6440'), rgb('#86603c'), rgb('#966c46')]
    for y in range(WALL, FLOOR_END + 1):
        for x in range(6, 522):
            if in_stairs(x, y):
                continue
            if x < PX0:
                row = (y - WALL) // 9
                off = (row * 29) % 52
                plank = (x + off) // 52 + row * 7
                c = dark_boards[(plank * 5 + row) % 3]
                g = math.sin((x + plank * 13) / 9.0 + row * 1.7) + 0.5 * math.sin(x / 3.1 + plank)
                if g > 1.15:
                    c = shade(c, 0.12)
                elif g < -1.25:
                    c = tint(c, 0.06)
                if (y - WALL) % 9 == 8 or (x + off) % 52 == 0:
                    c = shade(c, 0.42)
                elif (y - WALL) % 9 == 0:
                    c = tint(c, 0.07)
            else:
                row = (y - WALL) // 7
                off = (row * 17) % 44
                plank = (x + off) // 44 + row * 5
                c = maple[(plank * 7 + row) % 3]
                g = math.sin((x + plank * 11) / 7.0 + row * 2.1) + 0.5 * math.sin(x / 2.7 + plank * 3)
                if g > 1.2:
                    c = shade(c, 0.1)
                elif g < -1.3:
                    c = tint(c, 0.08)
                if (y - WALL) % 7 == 6 or (x + off) % 44 == 0:
                    c = shade(c, 0.32)
                elif (y - WALL) % 7 == 0:
                    c = tint(c, 0.08)
            lump = mc.noise(x, y, 30, 77)
            c = shade(c, 0.08 * -lump) if lump < 0 else tint(c, 0.04 * lump)
            if y < WALL + 6:
                c = shade(c, 0.4 - 0.06 * (y - WALL))
            if x < 10 or x > 517:
                c = shade(c, 0.2)
            base.px(x, y, c)

    # ════════════════════════ the back wall ════════════════════════
    felt = rgb('#1a1418')
    for y in range(4, WALL):
        for x in range(6, 522):
            if x < PX0:
                # slatted walnut over black felt: slats 4 wide, a gap of felt between, a rail at 64
                s = (x - 6) % 6
                if y < 12:
                    c = rgb('#141018')
                elif y >= WALL - 6:
                    c = walnut.lo if y == WALL - 6 else shade(walnut.base, 0.25) if y > WALL - 3 else walnut.base     # the skirting
                    if y == WALL - 5:
                        c = tint(walnut.hi, 0.1)
                elif y in (62, 63, 64):
                    c = tint(walnut.hi, 0.12) if y == 62 else walnut.base if y == 63 else walnut.lo                # the rail
                elif s >= 4:
                    c = felt if s == 4 else shade(felt, 0.2)
                else:
                    tone = hsh((x - 6) // 6, 0, 5) % 3
                    c = [walnut.base, tint(walnut.base, 0.06), shade(walnut.base, 0.08)][tone]
                    if s == 0:
                        c = tint(c, 0.14)
                    elif s == 3:
                        c = shade(c, 0.18)
                    if mc.grain(7, along='y', depth=0.1, knots=False)(x, y, c, walnut) != c:
                        c = shade(c, 0.07)
                if 12 <= y < 22:
                    c = shade(c, 0.45 - 0.04 * (y - 12))               # under the soffit
                elif y == 65:
                    c = shade(c, 0.25)
            elif x <= PX1:
                c = rgb('#2a2230')                                      # (the partition, drawn below)
            else:
                # the live room: acoustic foam in squares, the wedges turned each way in turn
                if y < 12:
                    c = rgb('#141018')
                elif y >= WALL - 4:
                    c = rgb('#2a2430') if y == WALL - 4 else rgb('#1a1620')
                else:
                    u, v = (x - 334) % 24, (y - 12) % 24
                    tile = ((x - 334) // 24 + (y - 12) // 24) % 2
                    k = (u if tile else v) % 4                            # the ridges run across or down
                    col = rgb('#3a3c4c') if tile else rgb('#34364a')
                    c = tint(col, 0.14) if k == 0 else col if k == 1 else shade(col, 0.18) if k == 2 else shade(col, 0.34)
                    if u == 23 or v == 23:
                        c = rgb('#1c1c26')
                    if hsh(x, y, 9) % 13 == 0:
                        c = shade(c, 0.1)
                    if 12 <= y < 22:
                        c = shade(c, 0.45 - 0.04 * (y - 12))
            base.px(x, y, c)
    for x in range(6, 522):                                              # the soffit's edge, and the LED strip under it
        base.px(x, 10, rgb('#2a2232'))
        t = (x - 6) / 516
        led = mix(rgb('#ff5ab4'), rgb('#ffa04a'), min(1, t * 2)) if x < PX0 else mix(rgb('#7a5aff'), rgb('#3ad6ff'), (x - 334) / 188)
        base.px(x, 11, tint(led, 0.35))
        base.px(x, 12, led)
        base.px(x, 13, mix(base.get(x, 13), led, 0.5))
        for k in range(14, 30):
            cur = base.get(x, k)
            base.px(x, k, mix(cur, led, 0.28 * (1 - (k - 14) / 16) ** 2))
    T['leds'] = [[6, 12, PX0 - 1, '#ff7a8a'], [334, 12, 521, '#6a8aff']]

    # the partition meets the back wall: a post up it, to the ceiling
    def post(c):
        p = Mat('#2a2230', hi='#4a4056', lo='#161220')
        c.part(mc.rows(PX0 - 1, 4, PX1 + 1, WALL - 1), p, hi='l', lo='r')
        c.rect(PX0, 4, PX1, 9, rgb('#0e0a14'))
    mc.put(base, post)

    # ── a bass trap in each live-room corner (foam, cut across) ──
    def trap(c, x0, flip):
        for y in range(14, WALL - 4):
            w = 14
            for k in range(w):
                x = x0 + (k if not flip else -k)
                ridge = (k + y) % 4
                col = rgb('#2c2e3a')
                c.px(x, y, tint(col, 0.12) if ridge == 0 else shade(col, 0.22) if ridge == 2 else col)
    mc.put(base, lambda c: trap(c, 334, False), edge=False)
    mc.put(base, lambda c: trap(c, 521, True), edge=False)

    # ── wooden diffusers on the live room's wall (quadratic wells: blocks of wood at stepped depths) ──
    def diffuser(c, x0, y0, n=7, size=5):
        frame = Mat('#8a5a32', hi='#b07a48', lo='#5a3a1e')
        w = n * size + 3
        c.part(mc.rows(x0, y0, x0 + w, y0 + w), frame, hi='tl', lo='rb')
        for i in range(n):
            for j in range(n):
                depth = (i * i + j * j) % n                              # the QRD sequence: how deep each well is
                col = mix(rgb('#d8a468'), rgb('#4a2a14'), depth / (n - 1))
                bx, by = x0 + 2 + i * size, y0 + 2 + j * size
                c.rect(bx, by, bx + size - 2, by + size - 2, col)
                c.rect(bx, by, bx + size - 2, by, tint(col, 0.2))
                c.rect(bx + size - 2, by + 1, bx + size - 2, by + size - 2, shade(col, 0.25))
    mc.put(base, lambda c: diffuser(c, 404, 18), shadow=False)
    mc.put(base, lambda c: diffuser(c, 468, 18, 5, 5), shadow=False)
    mc.put(base, lambda c: diffuser(c, 382, 22, 5, 4), shadow=False)

    # ════════════════════════ the control room's wall ════════════════════════
    # ── a gig poster: a big sun over a road, the band's name in red ──
    def poster(c, x0, y0, w, h, kind):
        c.rect(x0 - 1, y0 - 1, x0 + w, y0 + h, rgb('#0c0a10'))
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                t = (y - y0) / h
                if kind == 0:
                    col = mix(rgb('#f2a24a'), rgb('#7a2a5a'), t)
                    d = math.hypot(x - (x0 + w / 2), y - (y0 + h * 0.46))
                    if d < w * 0.3:
                        col = rgb('#ffe08a') if (y - y0) % 3 else rgb('#f2a24a')
                    if y > y0 + h * 0.58:
                        col = rgb('#2a1430')
                        if abs(x - x0 - w / 2 + 0.5) < 0.32 * (y - y0 - h * 0.58) + 0.6:
                            col = rgb('#f2d88a')                         # the road, off to the horizon
                else:
                    col = mix(rgb('#1a3a5a'), rgb('#0e1a2a'), t)
                    if (x - x0 + y // 2) % 7 == 0 and y < y0 + h * 0.6:
                        col = rgb('#3ad6c8')
                    if abs(x - x0 - w / 2) < 3 and y0 + h * 0.2 < y < y0 + h * 0.7:
                        col = rgb('#f2f2e8') if (y - y0) % 2 else rgb('#c8c8c0')    # a mic, in silhouette
                c.px(x, y, col)
        if kind == 0:                                                    # the band's name, across the sky over the sun
            mc.sign(c, x0 + (w - mc.sign_width('DUSK', 1)) // 2, y0 + 3, 'DUSK', 1, rgb('#3a1238'))
        for k in range(3):                                               # the tape at its corners
            c.px(x0 + (0 if k else w - 1), y0, rgb('#e8e0c8'))
    mc.put(base, lambda c: poster(c, 14, 22, 30, 42, 0), shadow=False)
    mc.put(base, lambda c: poster(c, 248, 24, 18, 32, 1), shadow=False)

    # ── three gold records (and a platinum one), framed: the page says whose ──
    GOLD = []

    def record(c, x0, y0, plat):
        fr = Mat('#141218', hi='#3a3842', lo='#060508')
        c.part(mc.rows(x0, y0, x0 + 25, y0 + 33), fr, hi='tl', lo='rb')
        c.rect(x0 + 2, y0 + 2, x0 + 23, y0 + 31, rgb('#e8e2d2'))         # the mount
        c.rect(x0 + 2, y0 + 2, x0 + 23, y0 + 2, rgb('#b8b2a2'))
        disc_col = rgb('#c8cbd2') if plat else rgb('#e2b23a')
        cx, cy, r = x0 + 13, y0 + 13, 9
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                d = math.hypot(x - cx + 0.5, y - cy + 0.5)
                if d > r:
                    continue
                col = disc_col
                if int(d) % 2 == 0 and d > 3.5:
                    col = shade(col, 0.16)                                # the grooves
                l = -((x - cx) + (y - cy)) / (2 * r)
                if l > 0.25 and (x - cx) * 2 + (y - cy) > -r:
                    col = tint(col, 0.35)
                if d < 3.2:
                    col = rgb('#c83a3a') if not plat else rgb('#2a4a8a')  # the label
                if d < 0.9:
                    col = rgb('#1a1418')
                c.px(x, y, col)
        c.rect(x0 + 6, y0 + 25, x0 + 19, y0 + 28, rgb('#1a1418'))        # the plaque under it
        c.rect(x0 + 7, y0 + 26, x0 + 18, y0 + 26, rgb('#c8a050'))
        c.rect(x0 + 8, y0 + 27, x0 + 15, y0 + 27, rgb('#8a7040'))
        GOLD.append([x0, y0, 26, 34])
    for k, gx in enumerate((58, 87, 116)):
        mc.put(base, lambda c, gx=gx, k=k: record(c, gx, 20, k == 1))
    for k, gx in enumerate((58, 87, 116)):                                # a little spot on each
        for y in range(16, 60):
            for x in range(gx - 4, gx + 30):
                d = ((x - gx - 13) / 22) ** 2 + ((y - 34) / 26) ** 2
                if d < 1 and base.get(x, y):
                    base.px(x, y, mix(base.get(x, y), rgb('#ffd890'), 0.16 * (1 - d)))
    T['gold'] = [56, 18, 90, 38]
    T['goldDiscs'] = [[g[0] + 13, g[1] + 13] for g in GOLD]
    mc.light(101, 36, 60, 26, '#ffd890', 0.1)

    # ── the tape rack: a walnut cabinet, two shelves of six cassettes (the page puts the tapes in), its name plate ──
    TR = (152, 16, 92, 58)                                               # x, y, w, h
    SLOTS = []

    def tape_rack(c):
        x0, y0, w, h = TR
        c.part(mc.rows(x0, y0, x0 + w - 1, y0 + h - 1), walnut_g, hi='tl', lo='rb', anchor=(0, 0))
        c.rect(x0 + 3, y0 + 3, x0 + w - 4, y0 + 10, rgb('#2a1a10'))      # the name plate's recess
        txt = 'TAPES'
        tw = mc.sign_width(txt, 1)
        c.rect(x0 + w // 2 - tw // 2 - 3, y0 + 3, x0 + w // 2 + tw // 2 + 3, y0 + 11, rgb('#c8a050'))
        c.rect(x0 + w // 2 - tw // 2 - 3, y0 + 11, x0 + w // 2 + tw // 2 + 3, y0 + 11, rgb('#7a5a20'))
        mc.sign(c, x0 + w // 2 - tw // 2, y0 + 4, txt, 1, rgb('#2a1a08'))
        for r in range(2):
            sy = y0 + 14 + r * 21
            c.rect(x0 + 3, sy, x0 + w - 4, sy + 16, rgb('#1a0e08'))      # the cubby, deep in shade
            c.rect(x0 + 3, sy, x0 + w - 4, sy + 1, rgb('#0a0604'))
            c.rect(x0 + 2, sy + 17, x0 + w - 3, sy + 18, walnut.hi)      # the shelf's lip, catching the light
            c.rect(x0 + 2, sy + 19, x0 + w - 3, sy + 19, walnut.lo)
            for k in range(6):
                sx = x0 + 5 + k * 14
                SLOTS.append([sx, sy + 5, 13, 10])
                c.rect(sx + 1, sy + 14, sx + 11, sy + 15, rgb('#2a1a10'))  # a groove for each tape to stand in
                c.px(sx + 6, sy + 13, rgb('#3a2414'))
    mc.put(base, tape_rack)
    T['tapeRack'] = [TR[0] - 2, TR[1] - 2, TR[2] + 4, TR[3] + 4]
    T['tapeSlots'] = SLOTS
    mc.light(198, 46, 46, 26, '#ffcc88', 0.08)

    # ════════════════════════ the partition: glass to PEND, the doorway, a stub ════════════════════════
    frame = Mat('#2a2230', hi='#544a62', lo='#120e18')

    def partition(c):
        pw = PX1 - PX0
        for y in range(WALL - 2, PEND + 1):
            glass = WALL + 8 <= y <= PEND - 12
            mull = glass and (y - WALL - 8) % 42 in (0, 1)
            for x in range(PX0, PX1 + 1):
                k = x - PX0
                if not glass or k in (0, pw) or mull:
                    col = frame.hi if k == 0 else frame.lo if k == pw else frame.base
                    if (not glass or mull) and k in (1, 2):
                        col = tint(frame.base, 0.12)
                    if mull and (y - WALL - 8) % 42 == 1:
                        col = shade(col, 0.3)
                elif k in (1, pw - 1):
                    col = rgb('#0e0a14')                                 # the seal round the glass
                else:
                    col = mix(rgb('#6ab4d4'), rgb('#2a5a7a'), (y - WALL) / (PEND - WALL))
                    if (y + k * 3) % 23 in (0, 1, 2) or (y - k * 2) % 41 == 0:
                        col = tint(col, 0.55)                            # glints down the glass
                    elif k == 2:
                        col = tint(col, 0.25)
                    elif k == pw - 2:
                        col = shade(col, 0.2)
                c.px(x, y, col)
        # its end, cut away: the face of the wall at the doorway (a jamb), and the stub below
        c.part(mc.rows(PX0, PEND + 1, PX1, PEND + 8), Mat('#3a3044', hi='#5a4e68', lo='#1a1420'), hi='t', lo='rb')
        c.rect(PX0, PEND + 1, PX1, PEND + 1, rgb('#6a5c7a'))
        for y in range(STUB, FLOOR_END + 1):
            for x in range(PX0, PX1 + 1):
                k = x - PX0
                c.px(x, y, frame.hi if k == 0 else frame.lo if k == pw else frame.base if (y // 3) % 5 else tint(frame.base, 0.06))
        c.rect(PX0, STUB, PX1, STUB, rgb('#6a5c7a'))
    mc.put(base, partition, edge=False)
    for y in range(WALL, PEND + 9):                                        # its shadow on the live room's floor
        for x in (PX1 + 1, PX1 + 2):
            base.px(x, y, shade(base.get(x, y), 0.3 if x == PX1 + 1 else 0.14))
    for y in range(STUB, FLOOR_END + 1):
        for x in (PX1 + 1, PX1 + 2):
            base.px(x, y, shade(base.get(x, y), 0.3 if x == PX1 + 1 else 0.14))
    for y in range(WALL + 8, PEND - 11):                                   # light through the glass, falling on the control room's floor
        for x in range(PX0 - 26, PX0):
            k = (PX0 - x) / 26
            if (y - WALL) % 31 < 26:
                base.px(x, y, mix(base.get(x, y), rgb('#8ac8e8'), 0.07 * (1 - k)))
    mc.block(PX0, WALL, PX1, PEND + 8)
    mc.block(PX0, STUB, PX1, FLOOR_END)
    T['glass'] = [PX0 + 2, WALL + 8, PX1 - PX0 - 3, PEND - 12 - WALL - 8]
    # a blue LED strip along the foot of the glass, each side
    for y in range(WALL + 8, PEND - 11):
        base.px(PX0 - 1, y, mix(base.get(PX0 - 1, y), rgb('#5ab8ff'), 0.6))

    # ── the ON AIR light, hung high on the live room's back wall over the guitar combo (unlit here: the page lights it
    #    while the beat plays) ──
    OA = (334, 26, 44, 12)

    def onair(c, lit):
        x0, y0, w, h = OA
        cx = x0 + w // 2
        for y in range(y0 - 8, y0):                                       # its two chains, up to the ceiling
            for x in (x0 + 6, x0 + w - 7):
                c.px(x, y, rgb('#8a8e98') if y % 2 else rgb('#4a4e58'))
        c.part(mc.rows(x0, y0, x0 + w - 1, y0 + h - 1), Mat('#1a1418', hi='#3a3440', lo='#0a080c'), hi='tl', lo='rb')
        c.rect(x0 + 2, y0 + 2, x0 + w - 3, y0 + h - 3, rgb('#e83a2a') if lit else rgb('#4a1410'))
        if lit:
            c.rect(x0 + 2, y0 + 2, x0 + w - 3, y0 + 2, rgb('#ff7a5a'))
        tw = mc.sign_width('ON AIR', 1)
        mc.sign(c, cx - tw // 2, y0 + 3, 'ON AIR', 1, rgb('#fff2d8') if lit else rgb('#7a2a20'))
    mc.put(base, lambda c: onair(c, False), shadow=False)
    T['onair'] = [OA[0], OA[1] - 8, OA[2], OA[3] + 8]
    lit_sign = mc.Cv(OA[2], OA[3] + 8)
    mc_tmp = mc.Cv(W, mc.H)
    onair(mc_tmp, True)
    lit_sign.a[...] = mc_tmp.a[OA[1] - 8:OA[1] + OA[3], OA[0]:OA[0] + OA[2]]
    EXTRA['onair'] = lit_sign.a

    # ════════════════════════ the control room ════════════════════════
    # ── the rug under the console, the chair and the couch ──
    def lat(x, y):
        u, v = (x - 98 + y - 180) % 16, (x - 98 - y + 180) % 16
        cx, cy = abs(x - 184), abs(y - 248)
        if abs(cx / 46 + cy / 40 - 1) < 0.03 or abs(cx / 30 + cy / 26 - 1) < 0.04:
            return 2                                                     # the medallion in the middle
        if cx / 30 + cy / 26 < 1:
            return 1 if (u + v) % 4 == 0 else 0
        if (u, v) == (8, 8):
            return 2
        return 1 if u == 0 or v == 0 else 0
    mc.rug(98, 180, 270, 316, rgb('#6a1e1c'), rgb('#d8a84a'), rgb('#1e2a4a'), lat, 81)

    # ── the outboard rack against the back wall, its units lit ──
    RK = (272, 30, 318, 112)                                             # x0, y0 (its top), x1, its foot
    RACKM = []

    def rack(c):
        x0, y0, x1, y1 = RK
        box3(c, x0, y0, x1, y1, 4, Mat('#2a2830', hi='#4a4852', lo='#141218'), black)
        c.rect(x0 + 2, y0 + 5, x0 + 3, y1 - 2, rgb('#5a5866'))            # the rails, with their holes
        c.rect(x1 - 3, y0 + 5, x1 - 2, y1 - 2, rgb('#5a5866'))
        for y in range(y0 + 6, y1 - 2, 3):
            c.px(x0 + 2, y, rgb('#1a1820')); c.px(x1 - 2, y, rgb('#1a1820'))
        y = y0 + 6
        units = ['comp', 'eq', 'pre', 'patch', 'comp2', 'reverb', 'blank', 'power']
        hts = {'comp': 12, 'eq': 9, 'pre': 8, 'patch': 7, 'comp2': 10, 'reverb': 8, 'blank': 6, 'power': 6}
        for u in units:
            h = hts[u]
            face = {'comp': '#b8b4a8', 'eq': '#3a4a6a', 'pre': '#8a2a22', 'patch': '#1a1a1e', 'comp2': '#1e1e24',
                    'reverb': '#d8d4c8', 'blank': '#2a2a30', 'power': '#1a1a1e'}[u]
            m = Mat(face)
            c.part(mc.rows(x0 + 5, y, x1 - 5, y + h - 2), m, hi='t', lo='b')
            c.px(x0 + 6, y + 1, rgb('#9a9aa2')); c.px(x1 - 6, y + 1, rgb('#9a9aa2'))       # the rack screws
            if u in ('comp', 'comp2'):                                    # two VU meters, lit amber
                for k in range(2):
                    mx = x0 + 9 + k * 12
                    c.rect(mx, y + 2, mx + 9, y + h - 4, rgb('#ffcf6a') if u == 'comp' else rgb('#ffb04a'))
                    c.rect(mx, y + 2, mx + 9, y + 2, rgb('#fff0c0'))
                    c.rect(mx, y + h - 4, mx + 9, y + h - 4, shade(rgb('#ffcf6a'), 0.3))
                    RACKM.append([mx, y + 2, 10, h - 5])
                for k in range(3):
                    disc(c, x0 + 35 + k * 3 - (1 if k == 2 else 0), y + h // 2 - 1, 1.2, '#2a2a30' if u == 'comp' else '#c8c8d0')
            elif u == 'eq':
                for k in range(8):
                    for r in range(2):
                        c.px(x0 + 8 + k * 4, y + 2 + r * 3, rgb('#e8e8f0') if (k + r) % 3 else rgb('#f2c23a'))
                        c.px(x0 + 9 + k * 4, y + 2 + r * 3, rgb('#6a7a9a'))
            elif u == 'pre':
                for k in range(4):
                    disc(c, x0 + 10 + k * 8, y + 3, 1.6, '#e8e0d0')
                    c.px(x0 + 13 + k * 8, y + 2, rgb('#5aff6a') if k != 2 else rgb('#ff4a3a'))
            elif u == 'patch':
                for k in range(16):
                    c.px(x0 + 8 + k * 2, y + 1, rgb('#4a4a52')); c.px(x0 + 8 + k * 2, y + 4, rgb('#4a4a52'))
                for k, col in ((2, '#e83a3a'), (5, '#3a8ae8'), (9, '#f2d23a'), (12, '#3ac85a')):
                    c.rect(x0 + 8 + k * 2, y + 1, x0 + 8 + k * 2, y + 6, rgb(col))     # patch cords looping down
            elif u == 'reverb':
                c.rect(x0 + 9, y + 1, x0 + 22, y + 4, rgb('#0a1a10'))
                for k in range(5):
                    c.px(x0 + 10 + k * 2, y + 2, rgb('#5aff8a')); c.px(x0 + 11 + k * 2, y + 3, rgb('#3ac86a'))
                for k in range(3):
                    disc(c, x0 + 27 + k * 5, y + 3, 1.5, '#3a3a42')
            elif u == 'power':
                c.rect(x0 + 9, y + 1, x0 + 16, y + 3, rgb('#3ad6ff'))
                c.px(x1 - 10, y + 2, rgb('#ff3a3a'))
            y += h
        c.rect(x0 + 1, y1 - 1, x1 - 1, y1, rgb('#0a090c'))
    mc.put(base, rack, shadow=True)
    mc.drop(RK[0], RK[2], RK[3] + 1, 0.4, 3)
    mc.block(RK[0], WALL, RK[2], RK[3])
    T['rackMeters'] = RACKM
    mc.light(295, 60, 34, 40, '#ffb04a', 0.12)

    # ── a tall plant by the wall, in a ceramic pot ──
    def plant(c, px, py):
        pot = Mat('#d8cfc0', hi='#f4ece0', lo='#9a9080')
        c.part([(py - 12, px - 6, px + 6)] + mc.rows(px - 6, py - 11, px + 6, py - 9) + mc.rows(px - 5, py - 8, px + 5, py - 3) + mc.rows(px - 4, py - 2, px + 4, py), pot, hi='tl', lo='rb')
        c.rect(px - 5, py - 12, px + 5, py - 12, rgb('#3a2418'))
        rng = [(-3, -40, 0), (2, -46, 1), (6, -34, 0), (-6, -30, 1), (0, -36, 0), (4, -28, 1)]
        for k, (dx, top, lean) in enumerate(rng):
            for y in range(py + top, py - 11):
                t = (y - py - top) / max(1, -top - 11)
                x = px + dx + int((1 - t) * (2 if lean else -2))
                w = 1 if t < 0.15 else 2
                for j in range(w):
                    col = rgb('#3a8a4a') if j == 0 else rgb('#1f5a2e')
                    if (y + k) % 5 == 0:
                        col = rgb('#c8c85a')                             # the yellow edge of a snake plant's leaf
                    c.px(x + j, y, col)
    mc.put(base, lambda c: plant(c, 56, 118), shadow=True)
    mc.block(48, WALL, 64, 118)

    # ── the console ──
    cx0, cx1, ctop, cfront = CONSOLE
    METERS = []
    FADERS = []

    def screens(c):
        for k, (sx0, sx1) in enumerate(((128, 178), (186, 236))):
            sy0, sy1 = 88, 116
            c.part(mc.rows(sx0, sy0, sx1, sy1), Mat('#16161c', hi='#3a3a44', lo='#08080c'), hi='tl', lo='rb')
            gx0, gy0, gx1, gy1 = sx0 + 2, sy0 + 2, sx1 - 2, sy1 - 3
            c.rect(gx0, gy0, gx1, gy1, rgb('#141a26'))
            if k == 0:                                                   # an arrangement: tracks of coloured clips
                c.rect(gx0, gy0, gx1, gy0 + 1, rgb('#2a3448'))
                for t in range(6):
                    ty = gy0 + 3 + t * 3
                    col = rgb(['#ff6a3a', '#ffc23a', '#5ad6ff', '#c86aff', '#5aff8a', '#ff5ab4'][t])
                    c.rect(gx0, ty, gx0 + 4, ty + 1, shade(col, 0.4))
                    x = gx0 + 6
                    while x < gx1 - 1:
                        h = hsh(x, t, 4)
                        ln = 3 + h % 9
                        if h % 4:
                            c.rect(x, ty, min(gx1 - 1, x + ln), ty + 1, col)
                            c.px(x, ty, tint(col, 0.4))
                        x += ln + 1 + (h >> 4) % 3
                for x in range(gx0 + 6, gx1, 8):
                    c.px(x, gy0, rgb('#5a6478'))
            else:                                                        # the mixer: faders and a waveform
                for x in range(gx0, gx1 + 1):
                    a = abs(math.sin(x * 0.9) * math.sin(x * 0.13)) * 5
                    for y in range(int(gy0 + 7 - a), int(gy0 + 7 + a) + 1):
                        c.px(x, y, rgb('#3ad6a8'))
                for k2 in range(10):
                    fx = gx0 + 2 + k2 * 4
                    c.rect(fx, gy0 + 15, fx, gy1 - 1, rgb('#3a4458'))
                    fy = gy0 + 16 + (hsh(k2, 1, 3) % 5)
                    c.rect(fx - 1, fy, fx + 1, fy + 1, rgb('#d8dce8'))
            c.rect(sx0 + (sx1 - sx0) // 2 - 2, sy1 + 1, sx0 + (sx1 - sx0) // 2 + 2, sy1 + 3, rgb('#2a2a30'))   # its foot
        T['screen'] = [130, 90, 47, 23]

    def console(c):
        # the end cheeks in walnut, the meter bridge, the sloped desk, the armrest, the knee panel
        bridge = Mat('#24222a', hi='#44424e', lo='#121016')
        c.part(mc.rows(cx0 + 4, ctop, cx1 - 4, ctop + 11), bridge, hi='t', lo='b')
        for k in range(16):                                              # a meter for each channel, unlit (the page lights them)
            mx = cx0 + 9 + k * 7
            c.rect(mx, ctop + 2, mx + 3, ctop + 9, rgb('#0a0a0e'))
            for j in range(4):
                c.px(mx + 1, ctop + 3 + j * 2, rgb('#2a3a2a') if j > 0 else rgb('#3a2a2a'))
            METERS.append([mx, ctop + 2, 4, 8])
        for k in range(2):                                               # the master meters, bigger
            mx = cx0 + 123 + k * 8
            c.rect(mx, ctop + 2, mx + 5, ctop + 9, rgb('#0a0a0e'))
            METERS.append([mx, ctop + 2, 6, 8])
        desk = Mat('#3a3844', hi='#5a5866', lo='#1e1c24')
        c.part(mc.rows(cx0 + 2, ctop + 12, cx1 - 2, cfront - 18), desk, hi='t', lo='')
        c.rect(cx0 + 2, ctop + 12, cx1 - 2, ctop + 12, tint(desk.hi, 0.2))
        top = ctop + 14
        caps = ['#e83a3a', '#f2c23a', '#3ac85a', '#3a8ae8']
        for k in range(16):
            sx = cx0 + 8 + k * 7
            c.rect(sx + 5, top, sx + 5, cfront - 19, shade(desk.base, 0.25))       # the line between strips
            for r in range(4):                                           # four knobs down each strip
                ky = top + 1 + r * 4
                c.rect(sx + 1, ky, sx + 3, ky + 2, rgb('#16141a'))
                c.px(sx + 1, ky, rgb(caps[r]))
                c.px(sx + 2, ky, tint(rgb(caps[r]), 0.4))
                c.px(sx + 3, ky + 2, rgb('#0a090c'))
            c.rect(sx + 1, top + 17, sx + 2, top + 18, rgb('#c8c4b8'))  # mute
            c.rect(sx + 3, top + 17, sx + 4, top + 18, rgb('#e8c84a') if k % 5 == 2 else rgb('#8a8678'))    # solo
            c.rect(sx + 2, top + 21, sx + 2, cfront - 20, rgb('#0a090c'))   # the fader's slot
            fy = top + 22 + (hsh(k, 5, 2) % 6)
            c.rect(sx + 1, fy, sx + 4, fy + 2, rgb('#d8dce8'))
            c.rect(sx + 1, fy + 1, sx + 4, fy + 1, rgb('#8a8e98'))
            c.rect(sx + 1, fy + 2, sx + 4, fy + 2, rgb('#3a3e48'))
            FADERS.append([sx + 1, top + 21, 4, cfront - 20 - top - 21])
        # the master section: big knobs, the transport, two big faders
        mx0 = cx0 + 121
        c.rect(mx0, top, cx1 - 6, cfront - 19, rgb('#2a2832'))
        for r in range(2):
            for k in range(3):
                disc(c, mx0 + 4 + k * 6, top + 3 + r * 6, 2.2, '#c8ccd4')
                c.px(mx0 + 4 + k * 6, top + 2 + r * 6, rgb('#1a1a20'))
        for k, col in enumerate(('#3ac85a', '#e8e8f0', '#e83a3a')):     # play, stop, record
            c.rect(mx0 + 2 + k * 6, top + 15, mx0 + 5 + k * 6, top + 17, rgb(col))
            c.rect(mx0 + 2 + k * 6, top + 18, mx0 + 5 + k * 6, top + 18, shade(rgb(col), 0.5))
        for k in range(2):
            fx = mx0 + 5 + k * 8
            c.rect(fx, top + 21, fx, cfront - 20, rgb('#0a090c'))
            c.rect(fx - 2, top + 23, fx + 2, top + 25, rgb('#e83a3a') if k else rgb('#d8dce8'))
        # the armrest: padded leather, lit along its top
        arm = Mat('#2a1e1a', hi='#5a4234', lo='#140c0a')
        c.part(mc.rows(cx0 + 1, cfront - 17, cx1 - 1, cfront - 12), arm, hi='t', lo='b')
        c.rect(cx0 + 6, cfront - 16, cx1 - 6, cfront - 16, tint(arm.hi, 0.2))
        for x in range(cx0 + 4, cx1 - 3, 6):
            c.px(x, cfront - 14, arm.lo)
        # the front, down to the floor: dark, with its LED strip under the armrest (lit by the page)
        c.part(mc.rows(cx0 + 2, cfront - 11, cx1 - 2, cfront), Mat('#1a1820', hi='#2a2830', lo='#0a090c'), hi='', lo='b')
        c.rect(cx0 + 3, cfront - 11, cx1 - 3, cfront - 11, rgb('#ff5ab4'))
        c.rect(cx0 + 3, cfront - 10, cx1 - 3, cfront - 10, shade(rgb('#ff5ab4'), 0.5))
        for x in range(cx0 + 8, cx1 - 6, 24):                             # its panels
            c.rect(x, cfront - 7, x + 18, cfront - 7, rgb('#2a2830'))
        # the walnut end cheeks
        for ex in (cx0 - 3, cx1 - 2):
            c.part([(ctop - 2, ex + 1, ex + 4)] + mc.rows(ex, ctop - 1, ex + 5, cfront), walnut_g, hi='tl', lo='rb', anchor=(0, 0))
            c.rect(ex + 1, ctop + 11, ex + 4, ctop + 11, walnut.lo)
    mc.put(base, screens, shadow=False)
    mc.put(base, console, shadow=True)
    mc.drop(cx0 - 3, cx1 + 3, cfront + 1, 0.42, 3)
    mc.block(cx0 - 3, ctop - 4, cx1 + 3, cfront)
    T['console'] = [cx0 - 3, 86, cx1 - cx0 + 7, cfront - 86]
    T['meters'] = METERS
    T['faders'] = FADERS
    mc.light((cx0 + cx1) // 2, 104, 80, 30, '#5a8aff', 0.12)
    mc.light((cx0 + cx1) // 2, cfront - 8, 80, 14, '#ff5ab4', 0.1)

    # ── the near-field monitors on their stands, either side of the console, toed in ──
    SPK = []

    def monitor(c, x0, toe):
        y0 = 104
        cab = Mat('#1a1a1e', hi='#3a3a42', lo='#08080a')
        c.part(mc.rows(x0, y0, x0 + 17, y0 + 27), cab, hi='tl', lo='rb')
        c.rect(x0 + 1, y0 + 1, x0 + 16, y0 + 2, rgb('#2a2a32'))          # its top, lit
        wx, wy = x0 + 9, y0 + 18
        for y in range(wy - 7, wy + 8):                                  # the woofer: a yellow kevlar cone in its surround
            for x in range(wx - 7, wx + 8):
                d = math.hypot(x - wx, y - wy)
                if d <= 7:
                    col = rgb('#0e0e10') if d > 6 else rgb('#d8b23a') if d > 2 else rgb('#2a2a30')
                    if 2 < d <= 6 and (x - wx) + (y - wy) < -3:
                        col = tint(col, 0.3)
                    c.px(x, y, col)
        for y in range(y0 + 4, y0 + 10):                                  # the tweeter
            for x in range(wx - 3, wx + 4):
                d = math.hypot(x - wx, y - y0 - 7)
                if d <= 3:
                    c.px(x, y, rgb('#0e0e10') if d > 2.2 else rgb('#c8ccd4') if d < 1 else rgb('#4a4a52'))
        c.px(x0 + 15, y0 + 25, rgb('#3aff6a'))                             # its power light
        SPK.append([wx, wy, 7])
        # the stand: a column to a heavy base
        c.rect(x0 + 7, y0 + 28, x0 + 10, 168, rgb('#2a2a30'))
        c.rect(x0 + 7, y0 + 28, x0 + 7, 168, rgb('#4a4a52'))
        c.part(mc.rows(x0 + 1, 168, x0 + 16, 171), Mat('#2a2a30', hi='#4a4a52', lo='#0e0e12'), hi='t', lo='b')
    for x0 in (86, 262):
        mc.put_over(lambda c, x0=x0: monitor(c, x0, 0), 172, shadow=True)
        mc.block(x0 + 1, 160, x0 + 16, 171)
    T['speakers'] = SPK

    # ── the producer's chair: a black mesh office chair, its back to us ──
    chx, chy = CHAIR

    def chair_seat(c):
        c.part(mc.ellipse(chx, chy - 6, 10, 4), Mat('#26242c', hi='#3a3842', lo='#121016'), hi='t', lo='b')
    mc.put(base, chair_seat)

    def chair_back(c):
        mesh = Mat('#1e1c24', hi='#4a4656', lo='#0c0a10')
        c.part([(chy - 20, chx - 7, chx + 7), (chy - 19, chx - 8, chx + 8)] + mc.rows(chx - 9, chy - 18, chx + 9, chy - 6) + [(chy - 5, chx - 8, chx + 8)], mesh, hi='tl', lo='rb')
        for y in range(chy - 18, chy - 6):
            for x in range(chx - 7, chx + 8):
                if (x + y) % 2 == 0:
                    c.px(x, y, rgb('#2c2a34'))                            # the mesh
        c.rect(chx - 9, chy - 13, chx - 9, chy - 9, rgb('#5a5866'))       # the arm pads, each side
        c.rect(chx + 9, chy - 13, chx + 9, chy - 9, rgb('#2a2830'))
        c.rect(chx - 1, chy - 4, chx + 1, chy + 3, rgb('#8a8e98'))        # the gas lift
        c.px(chx - 1, chy - 4, rgb('#c8ccd4'))
        for dx, dy in ((-8, 4), (8, 4), (-5, 6), (5, 6), (0, 7)):          # five star legs on castors
            for t in range(9):
                c.px(chx + int(dx * t / 8), chy + 2 + int((dy - 2) * t / 8), rgb('#2a2830'))
            c.rect(chx + dx - 1, chy + dy, chx + dx + 1, chy + dy + 1, rgb('#0e0c12'))
    mc.put_over(chair_back, chy + 8)
    mc.drop(chx - 9, chx + 9, chy + 8, 0.3, 2)
    L['seats'].append(dict(x=chx, y=chy, ax=chx + 26, ay=chy + 8, pose='back', flip=False, hit=[chx - 12, chy - 40, 24, 50]))
    T['chair'] = len(L['seats']) - 1

    # ── the couch along the back of the room, for whoever is listening ──
    leather = Mat('#5a2a1e', hi='#7a3e2c', lo='#341610')
    n0 = len(L['seats'])
    mc.back_bench(140, 292, 3, leather, gap=26)
    T['couch'] = list(range(n0, len(L['seats'])))

    # ── the lava lamp on a little round table beside it ──
    LX, LY = 238, 300                                                    # the table's foot

    def lava(c):
        top = Mat('#2a2228', hi='#4a3e48', lo='#140e12')
        c.part(mc.ellipse(LX, LY - 18, 9, 3), top, hi='tl', lo='rb')
        c.rect(LX - 1, LY - 15, LX + 1, LY - 2, rgb('#1a1418'))
        c.rect(LX - 1, LY - 15, LX - 1, LY - 2, rgb('#3a3038'))
        c.part(mc.ellipse(LX, LY - 1, 6, 2), top, hi='t', lo='b')
        # the lamp: a gold base, the glass (filled by the page's moving wax), a gold cap
        gold = Mat('#c8962a', hi='#f2d27a', lo='#7a5a12')
        c.part([(LY - 26, LX - 3, LX + 3), (LY - 25, LX - 4, LX + 4)] + mc.rows(LX - 4, LY - 24, LX + 4, LY - 20), gold, hi='tl', lo='rb')
        for y in range(LY - 44, LY - 26):
            t = (y - (LY - 44)) / 18
            hw = 2 + int(t * 2.2)
            for x in range(LX - hw, LX + hw + 1):
                col = mix(rgb('#ff7a2a'), rgb('#c82a5a'), t)
                if x == LX - hw + 1:
                    col = tint(col, 0.35)
                elif x == LX + hw:
                    col = shade(col, 0.2)
                c.px(x, y, col)
        c.part([(LY - 49, LX - 1, LX + 1), (LY - 48, LX - 2, LX + 2)] + mc.rows(LX - 2, LY - 47, LX + 2, LY - 45), gold, hi='tl', lo='rb')
    mc.put_over(lava, LY, shadow=True)
    mc.block(LX - 9, LY - 8, LX + 9, LY)
    T['lava'] = [LX - 4, LY - 44, 9, 18]
    mc.light(LX, LY - 34, 40, 30, '#ff7a3a', 0.2)

    # ── the mini fridge in the corner, with the drinks ──
    FX, FY = 14, 318                                                     # its front's left, its foot

    def fridge(c):
        body = Mat('#2a2a30', hi='#4a4a54', lo='#121216')
        box3(c, FX, FY - 36, FX + 26, FY, 6, Mat('#3a3a42', hi='#5a5a66', lo='#1e1e24'), body)
        c.rect(FX + 22, FY - 26, FX + 23, FY - 12, rgb('#8a8e98'))       # the handle
        c.px(FX + 22, FY - 26, rgb('#c8ccd4'))
        for k, col in enumerate(('#e83a3a', '#3ad6ff', '#f2c23a')):     # stickers on the door
            c.rect(FX + 4 + k * 5, FY - 22 + (k % 2) * 4, FX + 7 + k * 5, FY - 19 + (k % 2) * 4, rgb(col))
        mc.sign(c, FX + 3, FY - 10, 'ICE', 1, rgb('#8a8e9a'))
        for k, (dx, col, h) in enumerate(((4, '#3a8a3a', 6), (9, '#c8a050', 5), (15, '#e8e8f0', 7), (20, '#c82a2a', 4))):   # cans and bottles on top
            c.rect(FX + dx, FY - 35 - h, FX + dx + 2, FY - 35, rgb(col))
            c.px(FX + dx, FY - 35 - h, tint(rgb(col), 0.5))
    mc.put_over(fridge, FY, shadow=True)
    mc.block(FX, FY - 30, FX + 26, FY)
    L['spots'] = [['fridge', FX, FY - 42, 27, 42]]



    # ── a pad sampler on its own little stand by the glass: sixteen rubber pads, a screen, a jog wheel ──
    def sampler(c):
        x0, x1, y0 = 274, 304, 190
        for lx in (x0 + 4, x1 - 4):                                         # the stand's legs
            c.rect(lx, y0 + 18, lx + 1, y0 + 34, rgb('#2a2a30'))
            c.px(lx, y0 + 18, rgb('#5a5a66'))
        c.rect(x0 + 2, y0 + 30, x1 - 2, y0 + 31, rgb('#2a2a30'))
        box3(c, x0, y0, x1, y0 + 18, 14, Mat('#3a3a42', hi='#5a5a66', lo='#1e1e24'), Mat('#24242a', hi='#3a3a42', lo='#101014'))
        c.rect(x0 + 2, y0 + 2, x0 + 13, y0 + 5, rgb('#2a6a5a'))            # its screen
        c.rect(x0 + 3, y0 + 3, x0 + 10, y0 + 3, rgb('#8affd8'))
        disc(c, x0 + 9, y0 + 9, 2.5, '#8a8e98')                              # the jog wheel
        for r in range(4):
            for k in range(4):
                px_, py_ = x0 + 16 + k * 4, y0 + 1 + r * 3
                col = rgb('#c8c4bc') if (r, k) not in ((1, 2), (3, 0)) else rgb('#ff8a5a')
                c.rect(px_, py_, px_ + 2, py_ + 1, col)
                c.px(px_ + 2, py_ + 1, shade(col, 0.3))
    mc.put_over(sampler, 225, shadow=True)
    mc.drop(274, 304, 225, 0.3, 2)
    mc.block(274, 204, 304, 225)
    mc.light(288, 194, 18, 10, '#8affd8', 0.08)

    # ── a low table in front of the couch: a mug, a pair of headphones, a notebook of lyrics ──
    def coffee(c):
        x0, x1, y0 = 158, 206, 244
        box3(c, x0, y0, x1, y0 + 12, 7, walnut_g, Mat(walnut.lo, hi=walnut.base, lo=shade(walnut.lo, 0.4)), anchor=(0, 0))
        c.rect(x0 + 3, y0 + 2, x0 + 13, y0 + 5, rgb('#f2ece0'))          # the notebook, open
        c.rect(x0 + 8, y0 + 2, x0 + 8, y0 + 5, rgb('#b8b2a2'))
        for k in range(2):
            c.rect(x0 + 4, y0 + 3 + k * 2, x0 + 7, y0 + 3 + k * 2, rgb('#6a6a7a'))
        c.rect(x0 + 18, y0 + 1, x0 + 21, y0 + 4, rgb('#e8e0d0')); c.rect(x0 + 18, y0 + 1, x0 + 21, y0 + 1, rgb('#4a2a1a'))   # the mug
        c.px(x0 + 22, y0 + 2, rgb('#e8e0d0'))
        for t in range(12):                                                # the headphones: a band, two cups
            ang = math.pi * t / 11
            c.px(x0 + 34 + int(6 * math.cos(ang)), y0 + 4 - int(3 * math.sin(ang)), rgb('#1a1a1e'))
        c.rect(x0 + 26, y0 + 3, x0 + 29, y0 + 6, rgb('#2a2a30')); c.rect(x0 + 39, y0 + 3, x0 + 42, y0 + 6, rgb('#2a2a30'))
        c.px(x0 + 27, y0 + 4, rgb('#e83a3a'))
    mc.put_over(coffee, 257, shadow=True)
    mc.drop(158, 206, 257, 0.3, 2)
    mc.block(158, 248, 206, 256)

    # ── a tripod floor lamp in the corner by the stairs, its shade glowing ──
    def floor_lamp(c, lx, ly):
        wood = Mat('#6a4a2a', hi='#9a6e42', lo='#3a2614')
        for t in range(40):
            c.px(lx - t // 5, ly - 40 + t, wood.base); c.px(lx + t // 5, ly - 40 + t, wood.lo); c.px(lx, ly - 40 + t * 3 // 4, wood.hi)
        for y in range(ly - 58, ly - 38):
            t = (y - (ly - 58)) / 20
            hw = int(7 + t * 4)
            for x in range(lx - hw, lx + hw + 1):
                col = mix(rgb('#ffe8b8'), rgb('#e8a858'), abs(x - lx) / hw)
                if y in (ly - 58, ly - 39):
                    col = rgb('#c88a4a')
                c.px(x, y, col)
    mc.put_over(lambda c: floor_lamp(c, 72, 296), 297, shadow=True)
    mc.block(64, 288, 80, 297)
    mc.pool(72, 296, 42, 16, '#ffd090', 0.22)
    mc.light(72, 250, 46, 40, '#ffc880', 0.2)

    # ── a low cabinet by the glass: the turntable on it, a crate of records beside ──
    def deck(c):
        x0, x1, y0, y1 = 270, 316, 288, 318
        box3(c, x0, y0, x1, y1, 9, walnut_g, Mat(walnut.base, hi=walnut.hi, lo=walnut.lo, pat=mc.grain(9, along='y')), anchor=(0, 0))
        for k in range(4):                                                  # records on edge in the cabinet's cubbies
            c.rect(x0 + 3 + k * 11, y0 + 11, x0 + 11 + k * 11, y1 - 3, rgb('#1a0e08'))
            for j in range(4):
                c.rect(x0 + 4 + k * 11 + j * 2, y0 + 13, x0 + 4 + k * 11 + j * 2, y1 - 3, rgb(['#e8e0c8', '#c83a2a', '#2a5a8a', '#f2c23a'][(j + k) % 4]))
        c.part(mc.rows(x0 + 4, y0 - 6, x0 + 30, y0 + 6), Mat('#2a2830', hi='#4a4852', lo='#141218'), hi='tl', lo='rb')   # the turntable
        for y in range(y0 - 5, y0 + 6):
            for x in range(x0 + 6, x0 + 21):
                d = ((x - x0 - 13) / 7.5) ** 2 + ((y - y0) / 5.5) ** 2
                if d <= 1:
                    c.px(x, y, rgb('#0e0c10') if d > 0.12 else rgb('#c83a3a'))
                    if 0.3 < d < 0.36:
                        c.px(x, y, rgb('#3a3640'))
        c.rect(x0 + 25, y0 - 4, x0 + 25, y0 + 3, rgb('#c8ccd4'))            # the tone arm
        c.px(x0 + 24, y0 + 3, rgb('#c8ccd4'))
    mc.put_over(deck, 319, shadow=True)
    mc.block(270, 282, 316, 319)

    # ════════════════════════ the live room ════════════════════════

    # ── the drum rug ──
    def dlat(x, y):
        u, v = (x - 386 + y - 106) % 12, (x - 386 - y + 106) % 12
        return 2 if (u, v) == (6, 6) else 1 if u == 0 or v == 0 else 0
    mc.rug(384, 106, 458, 176, rgb('#1e2e52'), rgb('#c8a050'), rgb('#5a1a22'), dlat, 91)


    # ── a small rug where the singer stands ──
    def vlat(x, y):
        u, v = (x - 446) % 10, (y - 216) % 10
        return 2 if (u, v) == (5, 5) else 1 if (u + v) % 10 == 0 else 0
    mc.rug(446, 218, 500, 254, rgb('#2a4a3a'), rgb('#d8b85a'), rgb('#5a2a1a'), vlat, 93)

    # ── cables across the floor: from the amps, the kit's mics and the keyboard to the stage box by the glass ──
    SB = (338, 186)

    def cable(pts, col):
        col = rgb(col)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            n = int(max(abs(bx - ax), abs(by - ay)) * 1.5) + 1
            for i in range(n + 1):
                t = i / n
                x = ax + (bx - ax) * t + 2.5 * math.sin(t * math.pi * 2 + ax * 0.1)
                y = ay + (by - ay) * t + 1.5 * math.sin(t * math.pi * 3 + by * 0.1)
                base.px(int(x), int(y), col)
                base.px(int(x), int(y) + 1, shade(base.get(int(x), int(y) + 1) or col, 0.35))
    cable([(356, 110), (352, 150), (SB[0] + 4, SB[1])], '#1a1a1e')
    cable([(470, 112), (462, 176), (420, 196), (SB[0] + 6, SB[1] + 2)], '#e86a2a')
    cable([(420, 170), (390, 186), (SB[0] + 8, SB[1] + 1)], '#2a2a30')
    cable([(384, 262), (360, 230), (SB[0] + 5, SB[1] + 6)], '#3a6ac8')
    cable([(466, 236), (430, 226), (380, 206), (SB[0] + 8, SB[1] + 4)], '#1a1a1e')

    def stagebox(c):
        box3(c, SB[0], SB[1] - 6, SB[0] + 14, SB[1] + 6, 3, Mat('#5a5a62', hi='#8a8a94', lo='#2a2a30'), Mat('#3a3a42', hi='#5a5a62', lo='#1a1a1e'))
        for k in range(4):
            c.px(SB[0] + 3 + k * 3, SB[1] + 1, rgb('#0a0a0c')); c.px(SB[0] + 3 + k * 3, SB[1] + 3, rgb('#0a0a0c'))
    mc.put(base, stagebox, shadow=True)

    # ── the guitar combo amp, an electric guitar on its stand in front of it ──
    def combo(c):
        x0, y0, x1, y1 = 338, 64, 372, 104
        tol = Mat('#1e1c1e', hi='#3e3a3e', lo='#0c0a0c')
        box3(c, x0, y0, x1, y1, 4, Mat('#2a282a', hi='#4a464a', lo='#141214'), tol)
        c.rect(x0 + 2, y0 + 5, x1 - 2, y0 + 10, rgb('#c8b890'))           # the control panel, cream
        for k in range(6):
            disc(c, x0 + 6 + k * 5, y0 + 8, 1.4, '#1a1418')
        c.px(x1 - 4, y0 + 7, rgb('#ff3a2a'))                              # the jewel light, lit
        for y in range(y0 + 12, y1 - 2):                                 # the grille cloth: a tweedy weave
            for x in range(x0 + 2, x1 - 1):
                col = rgb('#a88a5a') if (x + y) % 3 else rgb('#7a6040')
                if (x - y) % 5 == 0:
                    col = rgb('#c8a870')
                c.px(x, y, col)
        c.rect(x0 + 12, y0 + 14, x0 + 22, y0 + 16, rgb('#e8e0d0'))       # the logo plate
        c.rect(x0 + 13, y0 + 15, x0 + 21, y0 + 15, rgb('#8a2a22'))
        c.rect(x0 + 1, y1, x1 - 1, y1, rgb('#0a090a'))
    mc.put(base, combo, shadow=True)
    mc.drop(338, 372, 105, 0.38, 3)
    mc.block(338, WALL, 372, 104)
    mc.light(368, 71, 12, 8, '#ff5a3a', 0.12)

    def guitar(c, gx, gy, body_col, bass):
        """An electric guitar upright on an A-frame stand: (gx, gy) the foot of the stand."""
        stand = Mat('#2a2a30', hi='#5a5a66', lo='#0e0e12')
        for t in range(14):                                               # the stand's legs, splayed
            c.px(gx - 6 + t // 3, gy - t // 2, stand.base); c.px(gx + 6 - t // 3, gy - t // 2, stand.base)
        col = rgb(body_col)
        bt = gy - 22                                                     # the body's top
        for y in range(bt, gy - 3):
            t = (y - bt) / 19
            hw = 5.5 + 2.2 * math.sin(t * math.pi) - (1.6 if 0.3 < t < 0.55 else 0)
            for x in range(int(gx - hw), int(gx + hw) + 1):
                d = abs(x - gx) / hw
                c2 = mix(col, rgb('#1a0a04'), d ** 3 * 0.8) if not bass else shade(col, d * 0.3)     # sunburst, dark at the edge
                if x < gx - hw + 1.5:
                    c2 = tint(c2, 0.25)
                c.px(x, y, c2)
        c.rect(gx - 3, bt + 4, gx + 2, bt + 12, rgb('#f2ece0') if not bass else rgb('#1a1418'))    # the pickguard
        for k in range(2 if bass else 3):                                 # pickups
            c.rect(gx - 2, bt + 6 + k * 3, gx + 1, bt + 6 + k * 3, rgb('#1a1418') if not bass else rgb('#4a4650'))
        c.rect(gx - 1, bt + 15, gx + 1, bt + 15, rgb('#c8ccd4'))           # the bridge
        for k in range(2):
            c.px(gx + 3 + k * 2, bt + 14 + k * 2, rgb('#e8e0d0'))           # knobs
        nl = 26 if bass else 22
        c.rect(gx - 1, bt - nl, gx + 1, bt, rgb('#c8945a'))               # the neck, maple
        c.rect(gx - 1, bt - nl, gx - 1, bt, rgb('#e8b878'))
        for y in range(bt - nl, bt, 3):
            c.px(gx, y, rgb('#d8d8d8'))                                    # frets
        c.part(mc.rows(gx - 2, bt - nl - 8, gx + 2, bt - nl - 1), Mat('#c8945a', hi='#e8b878', lo='#8a5a2a'), hi='tl', lo='rb')
        for k in range(4 if bass else 3):
            c.px(gx - 3, bt - nl - 7 + k * 2, rgb('#c8ccd4'))               # tuners
        c.rect(gx - 5, gy - 6, gx + 5, gy - 5, stand.hi)                   # the stand's cradle
    mc.put_over(lambda c: guitar(c, 383, 114, '#e8a03a', False), 115, shadow=True)
    mc.block(377, 104, 389, 115)

    # ── the bass rig: a 4x10 cab, the head on top; the bass on its stand ──
    def bassrig(c):
        x0, x1, y1 = 476, 516, 108
        cab = Mat('#1a1a1c', hi='#3a3a3e', lo='#0a0a0c')
        box3(c, x0, y1 - 40, x1, y1, 3, Mat('#2a2a2e', hi='#4a4a50', lo='#141416'), cab)
        for k in range(4):                                                # four tens behind the grille
            sx, sy = x0 + 11 + (k % 2) * 19, y1 - 28 + (k // 2) * 17
            for y in range(sy - 7, sy + 8):
                for x in range(sx - 7, sx + 8):
                    d = math.hypot(x - sx, y - sy)
                    if d <= 7:
                        c.px(x, y, rgb('#2a2a30') if d > 6 else rgb('#141418') if d > 2 else rgb('#3a3a42'))
        for y in range(y1 - 37, y1 - 1, 2):                                # the grille's mesh over them
            for x in range(x0 + 2, x1 - 1, 2):
                c.px(x, y, shade(c.get(x, y) or rgb('#1a1a1c'), 0.3))
        head = Mat('#16161a', hi='#3a3a42', lo='#08080a')
        box3(c, x0 + 1, y1 - 54, x1 - 1, y1 - 41, 3, Mat('#2a2a30', hi='#4a4a52', lo='#141418'), head)
        c.rect(x0 + 3, y1 - 50, x1 - 3, y1 - 44, rgb('#a8acb4'))          # its face plate, brushed
        for k in range(7):
            disc(c, x0 + 7 + k * 5, y1 - 47, 1.4, '#1a1a1e')
        c.px(x1 - 5, y1 - 48, rgb('#3aff6a'))
        c.rect(x0 + 18, y1 - 20, x1 - 19, y1 - 19, rgb('#a8acb4'))         # the maker's badge, between the speakers
        c.px(x0 + 18, y1 - 20, rgb('#e8ecf0'))
    mc.put(base, bassrig, shadow=True)
    mc.drop(476, 516, 109, 0.38, 3)
    mc.block(476, WALL, 516, 108)
    mc.put_over(lambda c: guitar(c, 466, 122, '#2a5aa8', True), 123, shadow=True)
    mc.block(460, 110, 472, 123)

    # ── the drum kit: the drummer sits behind it, facing us ──
    kx, ky = KIT
    DR = {}

    def stool(c):
        c.part(mc.ellipse(kx, ky - 4, 6, 2), Mat('#1a1418', hi='#3a3440', lo='#0a080c'), hi='t', lo='b')
        c.rect(kx - 1, ky - 2, kx + 1, ky + 2, rgb('#8a8e98'))
    mc.put(base, stool)

    def shell(c, cx, cy, r, ry, depth, wrap):
        """A drum seen from above and in front: its batter head (an ellipse), the shell's wrap below, chrome lugs."""
        wrap = rgb(wrap)
        for y in range(cy, cy + depth + 1):
            hw = r * math.sqrt(max(0, 1 - 0)) if y > cy else r
            for x in range(int(cx - r), int(cx + r) + 1):
                t = (x - cx) / r
                col = tint(wrap, 0.35 * (1 - abs(t + 0.4))) if t < -0.1 else shade(wrap, 0.4 * t) if t > 0.3 else wrap
                if (y - cy) % 5 == 2 and abs(t) < 0.95 and int(x - cx) % 4 == 0:
                    col = rgb('#e8ecf2')                                  # the lugs
                c.px(x, y, col)
        c.rect(int(cx - r), cy + depth, int(cx + r), cy + depth, rgb('#c8ccd4'))     # the bottom hoop
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                d = ((x - cx) / r) ** 2 + ((y - cy) / ry) ** 2
                if d <= 1:
                    col = rgb('#ece6d8') if d < 0.72 else rgb('#c8ccd4') if d > 0.84 else rgb('#d8d2c4')
                    if d < 0.72 and (x - cx) < -r * 0.3 and (y - cy) < 0:
                        col = rgb('#fbf8f0')
                    c.px(x, y, col)

    def cymbal(c, cx, cy, r, stand_to):
        for y in range(cy + 2, stand_to):
            c.px(cx, y, rgb('#8a8e98')); c.px(cx + 1, y, rgb('#4a4e58'))
        for t in range(6):                                                # the tripod's feet
            c.px(cx - t, stand_to - 1 + t // 3, rgb('#4a4e58')); c.px(cx + 1 + t, stand_to - 1 + t // 3, rgb('#4a4e58'))
        for y in range(cy - 3, cy + 4):
            for x in range(cx - r, cx + r + 1):
                d = ((x - cx) / r) ** 2 + ((y - cy) / 2.6) ** 2
                if d <= 1:
                    ring = int(math.hypot((x - cx), (y - cy) * r / 2.6)) % 3
                    col = rgb('#e8c050') if ring == 0 else rgb('#c89a2a') if ring == 1 else rgb('#a87a1a')
                    if (x - cx) < -r * 0.2 and y <= cy:
                        col = tint(col, 0.3)
                    c.px(x, y, col)
        c.px(cx, cy, rgb('#3a3a42'))

    def kit(c):
        # behind: the ride and crash on their stands, the rack toms; then the snare and the hi-hat, the floor tom, the kick
        cymbal(c, 452, 120, 10, 164)
        cymbal(c, 394, 114, 9, 150)
        shell(c, 410, 140, 7, 3, 6, '#8a1a2a')                             # rack toms on the kick
        shell(c, 428, 140, 8, 3, 7, '#8a1a2a')
        cymbal(c, 386, 136, 7, 170)                                        # the hi-hat (its top cymbal)
        c.rect(380, 138, 392, 138, rgb('#a87a1a'))                          # (and the bottom one)
        shell(c, 398, 150, 7, 3, 5, '#8a1a2a')                             # the snare, on its stand
        for y in range(158, 170):
            c.px(398, y, rgb('#8a8e98'))
        shell(c, 447, 148, 9, 3, 14, '#8a1a2a')                            # the floor tom, on legs
        for lx in (440, 454):
            c.rect(lx, 162, lx, 170, rgb('#8a8e98'))
        # the kick drum, its front head to us: a port hole and the band's name
        bx, by, r = 419, 157, 12
        for y in range(by - r, by + r + 1):
            for x in range(bx - r - 1, bx + r + 2):
                d = math.hypot((x - bx) * 0.95, y - by)
                if d > r + 0.5:
                    continue
                if d > r - 1.5:
                    col = rgb('#8a1a2a') if d > r - 0.5 else rgb('#c8ccd4')   # the hoop, the counterhoop's chrome
                else:
                    col = rgb('#1a1418')
                    if d < r - 3:
                        col = rgb('#241c22')
                    if (x - bx) < -4 and (y - by) < -2 and d < r - 3:
                        col = rgb('#3a2e36')
                c.px(x, y, col)
        disc(c, bx + 4, by + 4, 2.6, '#0a080a', lit=0.0)                  # the port
        mc.sign(c, bx - 7, by - 4, 'JAM', 1, rgb('#e8c050'))
        for dx in (-9, 9):                                                # its spurs
            c.rect(bx + dx, by + 10, bx + dx, by + 14, rgb('#8a8e98'))
        c.rect(bx - 3, by + 11, bx + 3, by + 14, rgb('#2a2a30'))          # the pedal
    mc.put_over(kit, 172, shadow=True)
    mc.block(380, 110, 458, 172)
    L['seats'].append(dict(x=kx, y=ky, ax=372, ay=180, pose='front', flip=False, hit=[396, 108, 50, 64]))
    T['drums'] = dict(seat=len(L['seats']) - 1, kit=[378, 104, 84, 70], kick=[419, 157], snare=[398, 150], hat=[386, 136],
                      crash=[394, 114], ride=[452, 120], tom=[410, 140], floor=[447, 148])
    mc.light(420, 132, 50, 36, '#ffd8a0', 0.1)

    # ── a pendant over the kit, warm ──
    def pendant(c, px, py):
        for y in range(4, py - 4):
            c.px(px, y, rgb('#1a1418'))
        c.part([(py - 4, px - 2, px + 2), (py - 3, px - 4, px + 4)] + mc.rows(px - 6, py - 2, px + 6, py), Mat('#2a2228', hi='#5a4a56', lo='#100c10'), hi='tl', lo='rb')
        c.rect(px - 4, py + 1, px + 4, py + 1, rgb('#ffe0a0'))
    mc.put(base, lambda c: pendant(c, 420, 30), edge=False)

    # ── the keyboard on its X stand, a stool behind it (the player faces it, up the room) ──
    k0, k1, kt = KEYS

    def keyboard(c):
        # the stand: two X legs
        for lx in (k0 + 6, k1 - 6):
            for t in range(18):
                c.px(lx - 6 + t * 12 // 17, kt + 13 + t * 12 // 17, rgb('#2a2a30'))
                c.px(lx + 6 - t * 12 // 17, kt + 13 + t * 12 // 17, rgb('#4a4a52'))
        body = Mat('#24222a', hi='#4a4852', lo='#0e0c12')
        c.part(mc.rows(k0, kt - 6, k1, kt + 12), body, hi='tl', lo='rb')
        c.rect(k0 + 2, kt - 5, k1 - 2, kt - 1, rgb('#16141a'))             # the panel behind the keys
        c.rect(k0 + 4, kt - 4, k0 + 14, kt - 2, rgb('#3a8a6a'))           # its screen
        c.rect(k0 + 5, kt - 3, k0 + 11, kt - 3, rgb('#8affc8'))
        for k in range(6):
            disc(c, k0 + 20 + k * 5, kt - 3, 1.2, '#c8ccd4')
        c.rect(k1 - 10, kt - 4, k1 - 4, kt - 2, rgb('#e83a3a'))
        # the keys, from above: white keys down to the front, black keys at the back
        for x in range(k0 + 2, k1 - 1):
            for y in range(kt, kt + 10):
                col = rgb('#f2ece0') if (x - k0 - 2) % 3 != 2 else rgb('#9a9488')
                if y == kt + 9:
                    col = rgb('#c8c2b4')
                c.px(x, y, col)
        for x in range(k0 + 2, k1 - 1):
            w = (x - k0 - 2) // 3                                          # which white key
            if w % 7 in (0, 1, 3, 4, 5) and (x - k0 - 2) % 3 == 2:
                c.rect(x - 1, kt, x + 1, kt + 5, rgb('#16141a'))
                c.px(x - 1, kt, rgb('#3a3840'))
    mc.put(base, keyboard, shadow=True)
    mc.drop(k0, k1, kt + 13, 0.3, 2)
    mc.block(k0, kt - 6, k1, kt + 14)
    T['keys'] = dict(board=[k0, kt - 6, k1 - k0 + 1, 22])

    def kstool(c):
        sx, sy = (k0 + k1) // 2, kt + 36
        c.part(mc.ellipse(sx, sy - 9, 6, 2), Mat('#1a1418', hi='#3a3440', lo='#0a080c'), hi='t', lo='b')
        for dx in (-4, 4):
            c.rect(sx + dx, sy - 7, sx + dx, sy, rgb('#8a8e98'))
        c.rect(sx - 4, sy - 3, sx + 4, sy - 3, rgb('#5a5e68'))
    mc.put_over(kstool, kt + 37)
    L['seats'].append(dict(x=(k0 + k1) // 2, y=kt + 34, ax=(k0 + k1) // 2, ay=kt + 52, pose='back', flip=False, hit=[k0, kt - 6, k1 - k0, 48]))
    T['keys']['seat'] = len(L['seats']) - 1

    # ── the vocal mic with its pop shield, a music stand, the singer's spot (facing the mic, to their left) ──
    mx, my = MIC

    def mic(c):
        sx = mx - 13                                                       # the stand's foot, to the singer's left
        for t in range(7):                                                # tripod
            c.px(sx - t, my + t // 3, rgb('#2a2a30')); c.px(sx + t, my + t // 3, rgb('#2a2a30'))
        c.rect(sx, my - 26, sx, my, rgb('#5a5e68'))
        c.rect(sx + 1, my - 26, sx + 1, my, rgb('#2a2a30'))
        for t in range(9):                                                # the boom, up and out to the singer
            c.px(sx + t, my - 26 - t // 2, rgb('#3a3a42'))
        hx, hy = sx + 8, my - 30                                          # the mic itself: a big condenser, on its shock mount
        c.part(mc.rows(hx - 1, hy - 4, hx + 2, hy + 3), Mat('#c8ccd4', hi='#f2f4f8', lo='#6a6e78'), hi='tl', lo='rb')
        c.rect(hx - 1, hy - 3, hx + 2, hy - 1, rgb('#8a8e98'))
        for y in range(hy - 6, hy + 6):
            c.px(hx - 2, y, rgb('#3a3a42')); c.px(hx + 3, y, rgb('#3a3a42'))
        # the pop shield: a disc of black mesh on a gooseneck, between the mic and the singer, seen nearly edge on
        px_ = hx + 5
        for y in range(hy - 6, hy + 7):
            for x in range(px_ - 2, px_ + 3):
                d = ((x - px_) / 2.5) ** 2 + ((y - hy) / 6.5) ** 2
                if d <= 1:
                    c.px(x, y, rgb('#4a4a56') if d > 0.6 else rgb('#1a1a22') if (x + y) % 2 else rgb('#2a2a34'))
        for t in range(6):
            c.px(sx + 4 + t // 2, my - 22 + t, rgb('#2a2a30'))
        # headphones hung on the stand
        for y in range(my - 18, my - 12):
            c.px(sx - 2, y, rgb('#1a1a1e'))
        c.rect(sx - 4, my - 13, sx - 2, my - 9, rgb('#1a1a1e')); c.rect(sx - 3, my - 12, sx - 3, my - 10, rgb('#5a5a66'))
    mc.put_over(mic, my + 2, shadow=True)
    mc.block(mx - 20, my - 6, mx - 6, my + 2)

    def music_stand(c):
        sx, sy = mx + 18, my - 22
        for t in range(6):
            c.px(sx - t, sy + 22 + t // 3, rgb('#2a2a30')); c.px(sx + t, sy + 22 + t // 3, rgb('#2a2a30'))
        c.rect(sx, sy + 6, sx, sy + 22, rgb('#3a3a42'))
        c.part(mc.rows(sx - 8, sy - 4, sx + 8, sy + 6), Mat('#1a1a1e', hi='#3a3a42', lo='#08080a'), hi='tl', lo='rb')
        c.rect(sx - 7, sy - 8, sx + 6, sy + 4, rgb('#f4eee0'))           # the lyric sheet on it
        for k in range(5):
            c.rect(sx - 6, sy - 6 + k * 2, sx - 6 + 4 + hsh(k, 2, 1) % 8, sy - 6 + k * 2, rgb('#7a7468'))
    mc.put_over(music_stand, my + 2, shadow=True)
    mc.block(mx + 12, my - 4, mx + 24, my + 2)
    L['seats'].append(dict(x=mx, y=my, ax=mx, ay=my + 18, pose='stand', flip=False, face='left', hit=[mx - 22, my - 46, 34, 50]))
    T['mic'] = dict(seat=len(L['seats']) - 1, head=[mx - 5, my - 30])
    mc.light(mx - 2, my - 20, 30, 24, '#ffd8a0', 0.08)


    # ── the small things left about: drumsticks on the rug, a tambourine, a coiled lead, a pick, a coffee on the cab ──
    def bits(c):
        for t in range(14):                                                  # two sticks, crossed, on the drum rug
            c.px(392 + t, 170 - t // 4, rgb('#e8c890') if t < 12 else rgb('#f8ecd0'))
            c.px(394 + t, 167 + t // 5, rgb('#d8b880') if t < 12 else rgb('#f8ecd0'))
        for t in range(24):                                                  # a tambourine by the singer's rug
            a = t / 24 * math.pi * 2
            x, y = 412 + int(5 * math.cos(a)), 238 + int(3 * math.sin(a))
            c.px(x, y, rgb('#c89a5a'))
            if t % 4 == 0:
                c.px(x, y, rgb('#e8ecf2'))
        c.part(mc.ellipse(412, 238, 3, 1.5), Mat('#f2ece0', hi='#ffffff', lo='#c8c2b4'), hi='t', lo='b')
        for r, col in ((7, '#1a1a1e'), (5, '#2a2a30'), (3, '#1a1a1e')):      # a coiled lead by the stage box
            for t in range(40):
                a = t / 40 * math.pi * 2
                c.px(360 + int(r * math.cos(a)), 300 + int(r * 0.5 * math.sin(a)), rgb(col))
        c.rect(352, 300, 353, 301, rgb('#c8ccd4'))
        c.px(408, 232, rgb('#e83a3a')); c.px(409, 232, rgb('#e83a3a')); c.px(408, 233, rgb('#a82a2a'))   # a pick
        c.rect(506, 63, 509, 67, rgb('#e8e0d0')); c.rect(506, 63, 509, 63, rgb('#3a2014'))              # a coffee on the bass head
        c.rect(352, 314, 366, 315, rgb('#e8d84a')); c.rect(360, 312, 361, 317, rgb('#e8d84a'))         # spike tape on the boards
        c.rect(452, 190, 462, 191, rgb('#e8d84a'))
    mc.put(base, bits, edge=False)

    # ── two gobos: padded panels on wheels, one behind the singer, one by the keys ──
    def gobo(c, x0, y0, w, h):
        fr = Mat('#6a4a2a', hi='#9a6e42', lo='#3a2614')
        c.part(mc.rows(x0, y0, x0 + w - 1, y0 + h - 1), fr, hi='tl', lo='rb')
        for y in range(y0 + 2, y0 + h - 2):
            for x in range(x0 + 2, x0 + w - 2):
                col = rgb('#3a3c4c') if (x + y) % 2 else rgb('#34364a')
                if x == x0 + 2 or y == y0 + 2:
                    col = rgb('#1e1e28')
                c.px(x, y, col)
        for wx in (x0 + 2, x0 + w - 4):
            c.rect(wx, y0 + h, wx + 2, y0 + h + 2, rgb('#1a1a1e'))
    mc.put_over(lambda c: gobo(c, 498, 186, 18, 40), 228, shadow=True)
    mc.block(498, 214, 516, 228)
    mc.put_over(lambda c: gobo(c, 424, 250, 34, 30), 282, shadow=True)
    mc.block(424, 268, 458, 282)

    # ── a floor wedge and a road case by the keys ──
    def wedge(c):
        x0, y0 = 470, 290
        c.part([(y0 + k, x0 + 1, x0 + 22) for k in range(4)], Mat('#2a2a30', hi='#4a4a52', lo='#141418'), hi='t', lo='b')
        c.part(mc.rows(x0, y0 + 4, x0 + 23, y0 + 14), Mat('#1a1a1e', hi='#3a3a42', lo='#0a0a0c'), hi='tl', lo='rb')
        for y in range(y0 + 6, y0 + 13, 2):
            c.rect(x0 + 2, y, x0 + 21, y, rgb('#2a2a32'))
    mc.put_over(wedge, 305, shadow=True)
    mc.block(470, 294, 494, 305)

    def roadcase(c):
        x0, y0, x1, y1 = 488, 300, 516, 322
        box3(c, x0, y0, x1, y1, 6, Mat('#2a2a30', hi='#4a4a54', lo='#141418'), Mat('#1e1e24', hi='#3a3a42', lo='#0a0a0e'))
        for cx_ in (x0, x1 - 3):
            for cy_ in (y0, y1 - 3):
                c.rect(cx_, cy_, cx_ + 3, cy_ + 3, rgb('#c8ccd4'))         # the corners, steel
        c.rect(x0 + 10, y0 + 10, x0 + 18, y0 + 11, rgb('#8a8e98'))         # its latch
        c.rect(x0 + 4, y0 + 14, x0 + 22, y0 + 18, rgb('#e8e0c8'))          # gaffer tape, written on
        c.rect(x0 + 6, y0 + 16, x0 + 16, y0 + 16, rgb('#3a3a42'))
    mc.put_over(roadcase, 323, shadow=True)
    mc.block(488, 306, 516, 323)


    mc.pool(420, 150, 56, 26, '#ffd8a0', 0.14)                               # under the pendant
    mc.pool(LX, LY, 30, 12, '#ff8a4a', 0.2)                                  # the lava lamp's glow
    mc.pool(182, 186, 90, 18, '#8aaaff', 0.08)                               # the screens' light in front of the console
    mc.pool(mx - 4, my + 4, 30, 10, '#ffd8a0', 0.1)

    # ── where to stand about ──
    L['stands'] += [dict(x=80, y=196, face='right'), dict(x=296, y=254, face='left'), dict(x=110, y=268, face='up'),
                    dict(x=296, y=290, face='left'), dict(x=362, y=200, face='right'), dict(x=440, y=212, face='up'),
                    dict(x=400, y=316, face='up'), dict(x=60, y=250, face='right')]

    T['status'] = 'In the studio'
    T['sheets'] = dict(tapes=[TAPE_W, TAPE_H, len(TAPE_COLS)])
    mc.light(160, 60, 120, 50, '#ffc890', 0.06)


# ── pictures for the page: the ON AIR sign lit, and the cassettes for the tape rack ──
EXTRA = {}
TAPE_W, TAPE_H = 13, 10
TAPE_COLS = ['#e8e0c8', '#e85a3a', '#3a8ae8', '#f2c23a', '#3ac87a', '#c86ae8', '#1e1e24', '#ff8ac8']


def _tapes():
    import importlib.util
    import os
    import numpy as np
    here = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location('mk_studio', os.path.join(here, '..', 'pixelkit.py'))
    mk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mk)
    rgb, mix = mk.rgb, mk.mix
    sh = lambda c, t: mix(c, (20, 14, 40), t)
    ti = lambda c, t: mix(c, (255, 244, 220), t)
    c = mk.Cv(TAPE_W * len(TAPE_COLS), TAPE_H)
    for k, col in enumerate(TAPE_COLS):
        x0 = k * TAPE_W
        body = rgb('#2a2830') if col != '#1e1e24' else rgb('#c8ccd4')
        for y in range(TAPE_H):
            for x in range(TAPE_W):
                cc = body
                if x == 0 or y == 0:
                    cc = ti(body, 0.3)
                elif x == TAPE_W - 1 or y == TAPE_H - 1:
                    cc = sh(body, 0.4)
                c.px(x0 + x, y, cc)
        lab = rgb(col)
        for y in range(1, 7):                                              # the label, across its top two thirds
            for x in range(1, TAPE_W - 1):
                c.px(x0 + x, y, lab if y > 1 else ti(lab, 0.4))
        for x in range(2, TAPE_W - 2):                                     # a line written on the label
            c.px(x0 + x, 2, sh(lab, 0.5) if x < 9 else lab)
        c.rect(x0 + 3, 4, x0 + 9, 6, rgb('#16141a'))                       # the window, two reels in it
        c.px(x0 + 4, 5, rgb('#e8e0d0')); c.px(x0 + 8, 5, rgb('#e8e0d0'))
        c.rect(x0 + 4, 7, x0 + 8, 8, sh(body, 0.2))                         # the head opening at its foot
    return c.a


EXTRA['tapes'] = _tapes()
