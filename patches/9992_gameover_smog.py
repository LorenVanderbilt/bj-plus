NAME = "gameover-smog"
DESCRIPTION = "Game over: the polluted land drifts by in layers - smoking towers, factories, a smog bank along the top"

import math
import os

# The game over scene becomes a polluted land drifting by in layers: smoking towers, factories and a smog bank.
#
# The GAME OVER scene of the smokestacks was one flat picture: set up, faded in at FADE_IN_CALL, its text typed, held,
# then faded out at FADE_OUT_CALL. It's now a world of layers drifting slowly from right to left, built from pieces in
# art/gameover_smog that were cut from the scene and completed. From back to front:
#   * the sky, a piece of its own, still, in the scene's picture layer (PICTURE, the map's sprites, redrawn with the
#     sky 5 tiles tall);
#   * a smog bank along the top: Strange Space's cloud floor (FLOOR) upside down in the smog's greens
#     (BANK_PALETTE), drifting, with each column bobbing on a wave;
#   * the ground in two bands (BANDS), the nearer one faster, shifted a column of tiles at a time like the bank;
#   * on the horizon, cooling towers puffing pale steam in bursts (STEAM, in STEAM_PALETTE, the smog's shades paled);
#   * a little closer, rows of factories with the odd square building;
#   * in front, tall towers puffing a stream of smog blown back (SMOKE), every other one with a square building;
#   * the rock, and the helmet, which stays still.
#
# Each layer's pieces repeat (LAYERS gives the pieces, a period and a speed), and each piece is a block of chained
# sprites set up once, so each frame only its first sprite's x changes, wrapping round. The puffs use the story's
# puff shapes and come from pools of sprite pairs: each grows with the hardware's shrink, rises, drifts back and ends.
# The scene's own objects (OBJECT_CODE: the rock's top, the head and the stack tops) are moved below the screen.
#
# The pieces were cut from a screenshot, so each of their tiles takes the scene's palettes (PALETTE_ROM), mapped to
# the nearest colours, and they fade with the scene. The bank's and the steam's colours are loaded once the screen
# isn't held black (screen-blackout's BLACK), and so are the cooling towers', in a palette borrowed for the scene
# (TOWER_PALETTE).
#
# The scene's work each frame (moving the layers and the puffs) runs only while it's fully shown: from the end of the
# fade-in (FADE_IN_CALL) to the start of the fade-out. Each frame it writes video memory into the first 20 or so lines
# of the picture, and on a real console that showed as bright dots on those lines while the screen was black or
# fading (tried on a BackBit: none with the work held off, dots mid-screen with it moved there). Over the scene
# itself they don't show. Its colours go through palette-timing's queue, so they're written first thing in the
# next vblank, as the rule for colours is. Everything runs in the game's vblank wait each frame (FRAME_LOOP) and is
# hidden as the scene fades
# out. Tiles and definitions come from the far ends (rom.from_end), so no other patch's move.
#
# The pieces are cut from the game's own picture, so they're kept locally, out of the repository. Without them the
# scene is left as it was.
FADE_IN_CALL = 0x236EE         # jsr <the scene's fade-in>
FADE_OUT_CALL = 0x23752        # jsr 0x15724 - the scene's fade-out
FRAME_LOOP = 0xE8AC            # jmp <the vblank wait's loop chain>: once a frame. Its end, 0xE8B2, only ends a
                               # whole wait, which can last many frames, and the world froze while the text held
BLACK = 0x10E600               # screen-blackout's: the screen is held black
OBJECT_CODE = 0x2347E          # the scene's own objects (rock top, head, stack tops)
OBJECTS = range(0x104000, 0x10C000, 0x80)
OFF_SCREEN = 0x1000            # an object's y word below the screen (on screen, 374 - this >> 7 = 342)
PICTURE = range(1, 22)         # the scene's picture layer (the map's sprites)
BOX = range(23, 44)            # the text box's layer, as tall as the screen (21 sprites on every line); at set-up
BOX_TOP, BOX_ROWS = 112, 7     # its rows from BOX_TOP are moved up and it starts there, BOX_ROWS tall. Its tiles
                               # above were covered parts of the picture, so the lines above are left free
ART = "art/gameover_smog/gameover %s.png"
PUFF_ART = ["art/gameover_smog/smog_puff%d.png" % n for n in (1, 2, 3)]   # the story's puffs in the smog's
                               # greens, touched up by hand
PALETTE_ROM = {0x9D: 0x63A0, 0xC2: 0x6840, 0x89: 0x6120, 0x9B: 0x6360}   # the scene's palettes in the ROM
SKY_PALETTE, GROUND_PALETTE, SMOG_PALETTE = 0x9D, 0x89, 0x9D
STEAM_PALETTE, BANK_PALETTE = 0x4B, 0x7E   # empty in this scene
TOWER_PALETTE = 0x4C           # unused in this scene: borrowed for the cooling towers' own colours (their blue lights
                               # and greys are in no one palette of the scene), given back after the fade-out
PIECE_PALETTES = {"smokestack": TOWER_PALETTE, "rock": 0x89, "helmet": 0x9B}   # the rest: the factories' (0xC2)
SAVED_PALETTE = 0x10E5D0       # (32 bytes: the borrowed palette's own colours meanwhile)
OBJECTS_SLOT = 133              # the scene's own objects' sprites, up to FIRST_SLOT
FIRST_SLOT = 160               # our sprites, back to front, from here (the scene's objects take 133 on)
# the layers, back to front: (pieces [(art, x in the period, baseline y, emits)], period px (0: still), speed in
# 1/256 px a frame); the smoke's sprites go between SMOKE_AFTER and the next
LAYERS = [
    ([("smokestack", 10, 84, "steam")], 90, 48),
    ([("factory row", 40, 91, None)], 120, 63),
    ([("single building", 100, 91, None)], 240, 63),
    ([("tower", 40, 100, "smoke"), ("single building", 40 + 19, 100, None), ("tower", 190, 100, "smoke")], 300, 96),
    ([("rock", 260, 99, None)], 480, 96),
    ([("helmet", 253, 113, None)], 0, 0),
]
SMOKE_AFTER = 3
SMOKE_LIFT = 4                 # px the tall towers' puffs start above the stack's top
# The scene starts with the tall towers already smoking: the puffs they'd have put out over a puff's life are worked
# out at build time (warm_puffs, from the layers' start and the same steps as the game's code) and copied in at the
# set-up, at once. Running the scene that many frames at the set-up instead held up the vblank on a real console.
WATCHDOG = 0x300001
# The puffs grow (and shrink away) through sizes drawn at build time (PUFF_SIZES, px), each puff shown at full scale
# in the drawn size nearest its own. The hardware's shrink dropped whole rows and columns, which broke up the puffs'
# edges as they grew.
PUFF_SIZES = [4, 7, 10, 13, 16, 19, 22, 25, 28, 32]
GROUND_Y = 79
BANDS = [(0, 16, 56), (16, 33, 96)]  # rows of the ground's art, speed
BANK_TOP, BANK_DRIFT, BANK_AMP, BANK_WAVES, BANK_ROLL = -8, 48, 3, 1.0, 64
FLOOR = [range(0x1E70, 0x1E76), range(0x1E68, 0x1E6E), range(0x1E60, 0x1E66)]   # top to bottom, before the flip
FLOOR_PALETTE = ["806B", "3FEE", "CFEE", "CFDD", "7FBB", "7FAA", "7F99", "FF88", "3F77", "CE77", "BE66", "CD66",
                 "BD55", "CC55", "BC44", "CB44"]
SMOG_LIGHT, SMOG_DARK = (106, 131, 74), (32, 57, 0)
# puffs (speeds in 1/32 px a frame, on top of the layer's they come from; sizes of 255): every / beat in frames
SMOKE = dict(pool=24, every=50, start=32, grow=6, life=320, fade=64, vx=(3, 8), vy=(4, 6), size=(255, 255))
# The smoke is a stream: a puff every 44 frames, each starting tiny at the stack's lip and growing
# slowly, so they overlap into one plume blown back. In its last `fade` frames a puff shrinks away instead of
# vanishing whole. A puff is 32 lines tall at any size, and the busiest lines held 65 sprites of the 96 before the
# stream, so it can't be much denser.
STEAM = dict(pool=8, beat=90, burst=(0, 9, 18), start=64, grow=4, life=300, fade=0, vx=(0, 0), vy=(3, 5),
             size=(128, 166))
RAM = 0x10E400                 # spare RAM, to 0x10E5FF (the attract cycle's start clears it)
ON, PAL_DUE, TICK, SEED = RAM, RAM + 1, RAM + 2, RAM + 4   # (ON and PAL_DUE side by side: tick tests both at once)
BANK_OFF, BANK_ROLL_AT, BANK_SHOWN = RAM + 8, RAM + 12, RAM + 14
LAYER_OFF = RAM + 16           # a long a layer (1/256 px, within its wrap)
BAND_RAM = RAM + 48            # 6 bytes a band: its offset (long, 1/256 px), the column shown (word)
PUFFS = RAM + 64               # 12 bytes a puff: x, y (words, 1/32 px), vx, vy (bytes: left / up), age (word), size,
PUFF = 12                      # target size, active, shape (bytes)


def root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def palette_colours(rom, p):
    from png_tiles import neo_to_rgb
    return [neo_to_rgb(rom.u16(PALETTE_ROM[p] + 2 * i)) for i in range(16)]


def nearest(c, cols):
    return min(range(1, len(cols)), key=lambda i: sum((a - b) ** 2 for a, b in zip(c, cols[i])))


def tiles_of(rom, rgba, palettes, why):
    """rgba (rows of (rgb, alpha)) in 16 x 16 tiles: ({(column, row): (tile, palette) or None}, columns, rows) - each
    tile in whichever of `palettes` ({number: colours}) is nearest its colours."""
    h, w = len(rgba), len(rgba[0])
    cols, rows = (w + 15) // 16, (h + 15) // 16
    out = {}
    for c in range(cols):
        for r in range(rows):
            cell = [[rgba[r * 16 + y][c * 16 + x] if r * 16 + y < h and c * 16 + x < w else ((0, 0, 0), 0)
                     for x in range(16)] for y in range(16)]
            used = {rgb for row in cell for rgb, a in row if a >= 128}
            if not used:
                out[c, r] = (rom.add_sprite_tile([[0] * 16 for _ in range(16)], why="game over: blank", share=True), 0)
                continue
            p = min(palettes, key=lambda q: sum(min(sum((a - b) ** 2 for a, b in zip(u, v)) for v in palettes[q][1:])
                                                for u in used))
            px = [[nearest(rgb, palettes[p]) if a >= 128 else 0 for rgb, a in row] for row in cell]
            out[c, r] = (rom.add_sprite_tile(px, why=why, share=True), p)
    return out, cols, rows


def puff_frames(rgba, cols):
    """A puff's art (32 x 32) drawn at each of PUFF_SIZES, centred in 32 x 32, as colour indices into cols: the shape
    where the art's pixels cover at least half of a pixel, each the colour of the art's pixel at its middle (the
    average of those it covers, if that one's clear)."""
    used = {nearest(rgb, cols) for row in rgba for rgb, a in row if a >= 128}
    frames = []
    for size in PUFF_SIZES:
        cells = {}
        for y in range(size):
            for x in range(size):
                y0, y1, x0, x1 = y * 32 / size, (y + 1) * 32 / size, x * 32 / size, (x + 1) * 32 / size
                total, rgb = 0.0, [0.0, 0.0, 0.0]
                for sy in range(int(y0), min(32, math.ceil(y1))):
                    for sx in range(int(x0), min(32, math.ceil(x1))):
                        w = (min(y1, sy + 1) - max(y0, sy)) * (min(x1, sx + 1) - max(x0, sx))
                        c, a = rgba[sy][sx]
                        if a >= 128:
                            total += w
                            rgb = [v + w * cv for v, cv in zip(rgb, c)]
                if total >= 0.5 * (32 / size) ** 2:
                    c, a = rgba[min(31, int((y + 0.5) * 32 / size))][min(31, int((x + 0.5) * 32 / size))]
                    if a < 128:
                        c = [v / total for v in rgb]
                    cells[x, y] = min(used, key=lambda i: sum((u - v) ** 2 for u, v in zip(c, cols[i])))
        off = (32 - size) // 2
        frames.append([[cells.get((x - off, y - off), 0) for x in range(32)] for y in range(32)])
    return frames


def warm_smoke(smokers, layer):
    """The tall towers' puffs as they'd be after a puff's life, as the pool's RAM (.word lines). The scene starts
    with every layer at offset 0 and the frame count at 1. A puff of age a came out a frames ago, when its tower
    was a * speed / 256 px further right; the same steps as `pool` then grow it, shrink it at the end and move it.
    Puffs whose tower was off the screen then, or that would have ended, are left out; the youngest fill the pool."""
    import random
    rnd = random.Random(1)
    _, period, speed = layer
    repeats = math.ceil((320 + max(w for _, w, _, _ in smokers)) / period) + 1
    wrap = period * repeats
    d = SMOKE
    puffs = []
    for x, w, y, phase in smokers:
        now = (x % wrap) - w + w // 2
        for age in range(1, d["life"]):
            if (1 - age + phase) % d["every"]:
                continue
            sx = now + age * speed // 256
            if not -8 <= sx <= 328:
                continue
            vx = speed // 8 + rnd.randint(*d["vx"])
            vy = rnd.randint(*d["vy"])
            px, py, size, alive = sx << 5, y << 5, d["start"], True
            for a in range(1, age + 1):
                if a >= d["life"]:
                    alive = False
                    break
                if a >= d["life"] - d["fade"]:
                    size -= 255 // d["fade"]
                    if size < 0:
                        alive = False
                        break
                else:
                    rest = d["size"][0] - size
                    if rest > 0:
                        size += (rest + (1 << d["grow"]) - 1) >> d["grow"]
                px -= vx
                py -= vy
                if px >> 5 < -24 or py >> 5 < -24:
                    alive = False
                    break
            if alive:
                puffs.append((age, px, py, vx, vy, size, rnd.randrange(3)))
    puffs.sort()
    out = []
    for age, px, py, vx, vy, size, shape in puffs[:d["pool"]]:
        out.append("    .word 0x%X,0x%X,0x%X,%d,0x%X,0x%X\n" % (px & 0xFFFF, py & 0xFFFF, vx << 8 | vy, age,
                                                            size << 8 | d["size"][0], 0xFF00 | shape))
    out += ["    .word 0,0,0,0,0,0\n"] * (d["pool"] - len(out))
    return "".join(out)


def crop(rgba):
    ys = [y for y, row in enumerate(rgba) if any(a >= 128 for _, a in row)]
    xs = [x for x in range(len(rgba[0])) if any(row[x][1] >= 128 for row in rgba)]
    return [row[xs[0]:xs[-1] + 1] for row in rgba[ys[0]:ys[-1] + 1]]


def words(seq):
    return ",".join("0x%X" % (w & 0xFFFF) for w in seq)


def apply(rom):
    from png_tiles import read_rgba, neo_to_rgb, rgb_to_neo
    if not os.path.exists(os.path.join(root(), ART % "sky")):
        rom.log.append("  gameover-smog: its pieces (art/gameover_smog, cut from the game's own picture: kept local) "
                       "aren't here - the game over scene left as it was")
        return
    assert rom.u16(FADE_IN_CALL) == 0x4EB9 and rom.u16(FADE_OUT_CALL) == 0x4EB9 and rom.u16(FRAME_LOOP) == 0x4EF9
    fade_in, fade_out, after = rom.u32(FADE_IN_CALL + 2), rom.u32(FADE_OUT_CALL + 2), rom.u32(FRAME_LOOP + 2)
    assert fade_out == 0x15724
    pals = {p: palette_colours(rom, p) for p in PALETTE_ROM}
    rom.from_end = True

    # the sky, into the picture layer: its rows of tiles in each column, 20 columns round
    sky = read_rgba(os.path.join(root(), ART % "sky"))
    sky_t, sky_cols, sky_rows = tiles_of(rom, sky, {SKY_PALETTE: pals[SKY_PALETTE]}, "game over: the sky")
    sky_words = []
    for k in range(len(PICTURE)):
        for r in range(sky_rows):
            t, p = sky_t[k % sky_cols, r]
            sky_words += [t, p << 8]

    # sprites, back to front: the bank, the steam, the ground's bands, then the layers (the smoke after SMOKE_AFTER)
    slot = FIRST_SLOT
    bank_first = slot
    slot += 21
    steam_first = slot
    slot += 2 * STEAM["pool"]
    band_first = slot
    slot += 21 * len(BANDS)
    art = {}
    for pieces, _, _ in LAYERS:
        for name, _, _, _ in pieces:
            if name not in art:
                art[name] = crop(read_rgba(os.path.join(root(), ART % name)))
    tower_cols = None
    piece_tiles = {}
    for name in sorted(art):
        p = PIECE_PALETTES.get(name, 0xC2)
        if p == TOWER_PALETTE:
            tower_cols = [None] + sorted({rgb for row in art[name] for rgb, a in row if a >= 128}, key=sum)
            assert len(tower_cols) <= 16, "gameover-smog: the %s has %d colours" % (name, len(tower_cols) - 1)
            cols = tower_cols
        else:
            cols = pals[p]
        piece_tiles[name] = tiles_of(rom, art[name], {p: cols}, "game over: the %s" % name)
    tower_words = [0x8000] + [rgb_to_neo(c) for c in tower_cols[1:]] + [0] * (16 - len(tower_cols))
    blocks, instances, layer_src = [], [], []
    smoke_first = None
    smokers = []
    for li, (pieces, period, speed) in enumerate(LAYERS):
        widest = max(len(art[n][0]) for n, _, _, _ in pieces)
        repeats = 1 if period == 0 else math.ceil((320 + widest) / period) + 1
        layer_src.append((speed, period * repeats))
        for r in range(repeats):
            for name, x, base, emits in pieces:
                t, cols, rows = piece_tiles[name]
                w, h = len(art[name][0]), len(art[name])
                y = base - h
                body = []
                for c in range(cols):
                    for rr in range(rows):
                        tp = t[c, rr]
                        body += [tp[0], tp[1] << 8] if tp else [0, 0]
                blocks.append("    .word %d,%d,%d,0x%X\n    .word %s\n" % (
                    slot, cols, rows, ((496 - y) & 0x1FF) << 7 | rows, words(body)))
                if emits == "smoke":
                    smokers.append((x + r * period, w, y + 2 - SMOKE_LIFT, (r * 37 + li * 11) & 255))
                instances.append("    .word %d,%d,%d,%d,%d,%d,%d,%d,0x%X\n" % (
                    li * 4, slot, x + r * period, w if period else 0, {None: 0, "smoke": 1, "steam": 2}[emits],
                    w // 2, y + 2 - (SMOKE_LIFT if emits == "smoke" else 0), (r * 37 + li * 11) & 255,
                    ((496 - y) & 0x1FF) << 7 | rows))
                slot += cols
        if li == SMOKE_AFTER:
            smoke_first = slot
            slot += 2 * SMOKE["pool"]
    assert slot <= 381, "gameover-smog: sprites to %d, past 380" % slot
    last_slot = slot

    # the ground's bands: each 21 sprites, its art's 20 columns round
    ground = read_rgba(os.path.join(root(), ART % "cracked ground"))
    band_src = []
    for b, (r0, r1, speed) in enumerate(BANDS):
        t, cols, rows = tiles_of(rom, ground[r0:r1], {GROUND_PALETTE: pals[GROUND_PALETTE]}, "game over: the ground")
        assert cols == 20
        col_words = []
        for c in range(20):
            for rr in range(rows):
                tp = t[c, rr]
                col_words += [tp[0], tp[1] << 8] if tp else [0, 0]
        band_src.append("    .word %d,%d,0x%X,%d\n    .word %s\n" % (
            band_first + 21 * b, rows, ((496 - (GROUND_Y + r0)) & 0x1FF) << 7 | rows, speed, words(col_words)))

    # the puffs: the story's puff shapes in the smog's greens (the steam: the same tiles, its palette those paled)
    green = pals[SMOG_PALETTE]
    puff_tiles, used = [], set()
    for path in PUFF_ART:
        rgba = read_rgba(os.path.join(root(), path))
        assert len(rgba) == 32 and len(rgba[0]) == 32, "%s: 32 x 32" % path
        for frame in puff_frames(rgba, green):
            for c in range(2):
                for r in range(2):
                    cell = [row[c * 16:c * 16 + 16] for row in frame[r * 16:r * 16 + 16]]
                    used |= {v for row in cell for v in row if v}
                    puff_tiles.append(rom.add_sprite_tile(cell, why="game over: a puff", share=True))
    steam_cols = list(green)
    for i in used:
        steam_cols[i] = tuple(int(v + (p - v) * 0.5) for v, p in zip(green[i], (200, 210, 170)))
    steam_words = [0x8000] + [rgb_to_neo(c) for c in steam_cols[1:]]
    lum = [sum(neo_to_rgb(int(w, 16))) for w in FLOOR_PALETTE]
    hi, lo = max(lum[1:]), min(lum[1:])
    bank_words = [0x8000] + [rgb_to_neo(tuple(int(round(a + (b - a) * (hi - lum[i]) / (hi - lo)))
                                              for a, b in zip(SMOG_LIGHT, SMOG_DARK))) for i in range(1, 16)]
    bank_tiles = [FLOOR[r][c] for c in range(6) for r in range(len(FLOOR))]
    bank_wave = [int(round(BANK_AMP * math.sin(2 * math.pi * k / 64))) for k in range(64)]
    rom.from_end = False

    def settings(d, first, ram, layer_speed):
        return ".word %d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d\n    .long 0x%X\n    .word %d,%d\n" % (
            d["life"], d["start"], d["grow"], layer_speed // 8 + d["vx"][0], d["vx"][1] - d["vx"][0] + 1,
            d["vy"][0], d["vy"][1] - d["vy"][0] + 1, d["size"][0], d["size"][1] - d["size"][0] + 1,
            {id(SMOKE): SMOG_PALETTE, id(STEAM): STEAM_PALETTE}[id(d)] << 8, first, d["pool"], ram,
            d["life"] - d["fade"], 255 // d["fade"] if d["fade"] else 0)

    warm = warm_smoke(smokers, LAYERS[SMOKE_AFTER])
    timing = rom.other_patch("palette-timing")
    code = rom.place_code(r"""
    bra.w setup                         | (+0)
    bra.w tick                          | (+4)
    bra.w finish                        | (+8)

| before the scene's fade-in: everything set up and drawn
setup:
    movem.l %%d0-%%d7/%%a0-%%a5,-(%%sp)
    lea 0x%(ram)X,%%a0                  | our RAM cleared
    move.w #%(ram_len)d/2-1,%%d0
0:  clr.w (%%a0)+
    dbf %%d0,0b
    move.b #0xFF,0x%(bank_shown)X
    move.w #0x1D3B,0x%(seed)X
    move.w #-1,0x%(band_ram)X+4
    move.w #-1,0x%(band_ram)X+10
    move.w %%sr,-(%%sp)
    or.w #0x0700,%%sr
    move.w #1,0x3C0004
    move.w #%(pic_first)d*64,%%d1       | the picture layer: the sky
    lea sky(%%pc),%%a0
    moveq #%(pic_n)d-1,%%d2
1:  move.w %%d1,0x3C0000
    moveq #%(sky_rows)d*2-1,%%d0
2:  move.w (%%a0)+,0x3C0002
    dbf %%d0,2b
    add.w #64,%%d1
    dbf %%d2,1b
    move.w #0x8200+%(box_first)d,0x3C0000   | the text box's layer: its rows from BOX_TOP moved up, it starts there
    move.w 0x3C0002,%%d0
    lsr.w #7,%%d0
    move.w #496,%%d1
    sub.w %%d0,%%d1                     | its y
    move.w #%(box_top)d,%%d0
    sub.w %%d1,%%d0
    andi.w #0x1FF,%%d0
    lsr.w #4,%%d0                       | the row at BOX_TOP
    add.w %%d0,%%d0
    move.w #%(box_first)d*64,%%d3
    moveq #%(box_n)d-1,%%d2
1:  moveq #0,%%d4
2:  move.w %%d3,%%d5                    | the word from row + d4 to d4
    add.w %%d0,%%d5
    add.w %%d4,%%d5
    move.w %%d5,0x3C0000
    move.w 0x3C0002,%%d6
    move.w %%d3,%%d5
    add.w %%d4,%%d5
    move.w %%d5,0x3C0000
    move.w %%d6,0x3C0002
    addq.w #1,%%d4
    cmpi.w #%(box_rows)d*2,%%d4
    bcs 2b
    add.w #64,%%d3
    dbf %%d2,1b
    move.w #0x8200+%(box_first)d,0x3C0000
    move.w #0x%(box_scb3)X,0x3C0002
    move.w #0x8200+%(pic_first)d,0x3C0000
    move.w #0x%(sky_scb3)X,0x3C0002     | its first sprite at the top, the sky's height (the rest chained)
    move.w #0x8000+%(first)d,0x3C0000   | the scene's new sprites: full size
    move.w #%(n_ours)d-1,%%d0
3:  move.w #0x0FFF,0x3C0002
    dbf %%d0,3b
    move.w #0x8200+%(first)d,0x3C0000   | and hidden till placed
    move.w #%(n_ours)d-1,%%d0
3:  move.w #0,0x3C0002
    dbf %%d0,3b
    lea bands(%%pc),%%a0                | the bands: their height and y, the rest chained
    moveq #%(n_bands)d-1,%%d7
4:  move.w (%%a0)+,%%d1
    move.w (%%a0)+,%%d3
    move.w (%%a0)+,%%d4
    addq.l #2,%%a0
    add.w #0x8200,%%d1
    move.w %%d1,0x3C0000
    move.w %%d4,0x3C0002
    moveq #19,%%d0
5:  move.w #0x40,0x3C0002
    dbf %%d0,5b
    mulu #80,%%d3                       | (past its columns' tiles: 20 x rows x 4 bytes)
    adda.w %%d3,%%a0
    dbf %%d7,4b
    lea blocks(%%pc),%%a0               | each piece: its tiles, its height and y, the rest chained
    move.w #%(n_blocks)d-1,%%d7
4:  move.w (%%a0)+,%%d1                 | first sprite
    move.w (%%a0)+,%%d2                 | columns
    move.w (%%a0)+,%%d3                 | rows
    move.w (%%a0)+,%%d4                 | SCB3
    move.w %%d1,%%d5
    lsl.w #6,%%d5
    move.w %%d2,%%d6
    subq.w #1,%%d6
5:  move.w %%d5,0x3C0000
    move.w %%d3,%%d0
    add.w %%d0,%%d0
    subq.w #1,%%d0
6:  move.w (%%a0)+,0x3C0002
    dbf %%d0,6b
    add.w #64,%%d5
    dbf %%d6,5b
    add.w #0x8200,%%d1
    move.w %%d1,0x3C0000
    move.w %%d4,0x3C0002
    subq.w #2,%%d2
    bmi 8f
7:  move.w #0x40,0x3C0002
    dbf %%d2,7b
8:  dbf %%d7,4b
    move.w (%%sp)+,%%sr
    move.w %%sr,-(%%sp)                 | the borrowed palette's own colours kept, read in the vblank (colour RAM
    or.w #0x0700,%%sr                   | touched while the picture is drawn streaks on a real console)
9:  move.w 0x3C0006,%%d0
    lsr.w #7,%%d0
    cmpi.w #0x1F0,%%d0
    bcs 9b
    lea 0x400000+%(tower_pal)d*32,%%a0
    lea 0x%(saved)X,%%a1
    moveq #15,%%d0
9:  move.w (%%a0)+,(%%a1)+
    dbf %%d0,9b
    move.w (%%sp)+,%%sr
    st 0x%(pal_due)X
    lea warm_puffs(%%pc),%%a0           | the towers' smoke as it would be by now
    lea 0x%(puffs)X,%%a1
    move.w #%(warm_words)d-1,%%d0
0:  move.w (%%a0)+,(%%a1)+
    dbf %%d0,0b
    move.w %%sr,-(%%sp)                 | the scene's own objects' sprites hidden now: the game moves them off the
    or.w #0x0700,%%sr                   | screen only a few frames into the fade-in, and they showed there till then
    move.w #1,0x3C0004
    move.w #0x8200+%(objects_slot)d,0x3C0000
    move.w #%(first)d-%(objects_slot)d-1,%%d0
0:  move.w #0,0x3C0002
    dbf %%d0,0b
    move.w (%%sp)+,%%sr
    bsr frame
    movem.l (%%sp)+,%%d0-%%d7/%%a0-%%a5
    jsr 0x%(fade_in)X                   | the scene faded in, then its work each frame starts
    st 0x%(on)X
    rts

| the scene faded out: the new sprites hidden, and off
finish:
    clr.b 0x%(on)X                      | its work each frame stops as it starts to fade out
    jsr 0x%(fade_out)X
    move.l %%d0,-(%%sp)
    move.w %%sr,-(%%sp)
    or.w #0x0700,%%sr
    move.w #1,0x3C0004
    move.w #0x8200+%(first)d,0x3C0000
    move.w #%(n_ours)d-1,%%d0
1:  move.w #0,0x3C0002
    dbf %%d0,1b
    move.w (%%sp)+,%%sr
    lea 0x%(saved)X,%%a0                | the borrowed palette given back
    lea 0x400000+%(tower_pal)d*32,%%a1
    bsr queue
    move.l (%%sp)+,%%d0
    rts

| 16 colours from a0 to the palette at a1, in palette-timing's queue: written first thing in the next vblank (or now,
| if the queue's full)
queue:
    move.w %%sr,-(%%sp)
    ori.w #0x0700,%%sr                  | (no vblank while the entry's half written)
    movem.l %%d0-%%d1/%%a2,-(%%sp)
    move.w 0x%(q_used)X,%%d0
    move.w %%d0,%%d1
    addi.w #6+32,%%d1
    cmpi.w #0x%(q_size)X,%%d1
    bhi 8f
    lea 0x%(q_start)X,%%a2
    adda.w %%d0,%%a2
    move.w %%d1,0x%(q_used)X
    move.l %%a1,(%%a2)+
    move.w #15,(%%a2)+
    moveq #15,%%d0
1:  move.w (%%a0)+,(%%a2)+
    dbf %%d0,1b
    bra 9f
8:  moveq #15,%%d0
2:  move.w (%%a0)+,(%%a1)+
    dbf %%d0,2b
9:  movem.l (%%sp)+,%%d0-%%d1/%%a2
    move.w (%%sp)+,%%sr
    rts

| the vblank wait, each frame: a frame (everything kept)
tick:
    tst.w 0x%(on)X                      | ON and PAL_DUE both clear: nothing to do (every frame of the game comes
    beq 9f                              | this way, so it costs no more than before)
    movem.l %%d0-%%d7/%%a0-%%a5,-(%%sp)
    tst.b 0x%(pal_due)X                 | (the bank's and the steam's colours, once the screen isn't held black)
    beq 1f
    tst.b 0x%(black)X
    bne 1f
    clr.b 0x%(pal_due)X
    lea bank_colours(%%pc),%%a0
    lea 0x400000+%(bank_pal)d*32,%%a1
    bsr queue
    lea steam_colours(%%pc),%%a0
    lea 0x400000+%(steam_pal)d*32,%%a1
    bsr queue
    lea tower_colours(%%pc),%%a0
    lea 0x400000+%(tower_pal)d*32,%%a1
    bsr queue
1:  tst.b 0x%(on)X
    beq 8f
    bsr frame
8:  movem.l (%%sp)+,%%d0-%%d7/%%a0-%%a5
9:  jmp 0x%(after)X

frame:
    addq.w #1,0x%(tick)X
    move.w 0x%(tick)X,%%d0              | the scene's own objects: below the screen (looked for every 32 frames,
    andi.w #31,%%d0                     | and at the set-up)
    cmpi.w #1,%%d0
    bne 2f
    lea 0x%(objects_first)X,%%a0
    move.w #%(objects_n)d-1,%%d0
0:  cmpi.l #0x%(object_code)X,4(%%a0)
    bne 1f
    move.w #0x%(off_screen)X,(%%a0)
1:  lea 0x80(%%a0),%%a0
    dbf %%d0,0b
2:  move.w %%sr,-(%%sp)
    or.w #0x0700,%%sr
    bsr bank                            | top to bottom, to stay ahead of the beam: the bank, the puffs, the
    move.w #1,0x3C0004                  | pieces, the ground
    lea smoke_set(%%pc),%%a4
    bsr pool
    lea steam_set(%%pc),%%a4
    bsr pool
    bsr pieces
    bsr ground
    move.w (%%sp)+,%%sr
    rts

| ---- the layers moved on; each piece's first sprite placed, and smoke or steam started
pieces:
    lea layers(%%pc),%%a1
    lea 0x%(layer_off)X,%%a2
    moveq #%(n_layers)d-1,%%d7
1:  move.w (%%a1)+,%%d0                 | speed
    move.w (%%a1)+,%%d1                 | wrap (px)
    beq 2f
    ext.l %%d0
    add.l %%d0,(%%a2)
    moveq #0,%%d2
    move.w %%d1,%%d2
    lsl.l #8,%%d2
    cmp.l (%%a2),%%d2
    bhi 2f
    sub.l %%d2,(%%a2)
2:  addq.l #4,%%a2
    dbf %%d7,1b
    lea instances(%%pc),%%a3
    move.w #%(n_inst)d-1,%%d7
3:  move.w (%%a3)+,%%d0                 | its layer (x 4)
    lea layers(%%pc),%%a1
    move.w 2(%%a1,%%d0.w),%%d1          | the layer's wrap
    lea 0x%(layer_off)X,%%a2
    move.l (%%a2,%%d0.w),%%d2
    lsr.l #8,%%d2                       | its offset (px)
    move.w (%%a3)+,%%d4                 | first sprite
    move.w (%%a3)+,%%d3                 | x in the layer
    tst.w %%d1
    beq 5f
    sub.w %%d2,%%d3                     | (x - offset) mod wrap
4:  tst.w %%d3
    bpl 5f
    add.w %%d1,%%d3
    bra 4b
5:  move.w (%%a3)+,%%d6                 | less its width: part way out on the left
    sub.w %%d6,%%d3
    move.w %%d4,%%d5
    add.w #0x8400,%%d5
    move.w %%d5,0x3C0000
    move.w %%d3,%%d5
    lsl.w #7,%%d5
    move.w %%d5,0x3C0002
    move.w 8(%%a3),%%d5                 | off the screen: no height (sprites on a line count wherever they are)
    tst.w %%d1
    beq 51f
    cmpi.w #320,%%d3
    bge 50f
    move.w %%d3,%%d0
    add.w %%d6,%%d0
    bgt 51f
50: moveq #0,%%d5
51: add.w #0x8200,%%d4
    move.w %%d4,0x3C0000
    move.w %%d5,0x3C0002
    move.w (%%a3)+,%%d5                 | emits
    add.w (%%a3)+,%%d3                  | d3 = where its puffs start, d2 = y
    move.w (%%a3)+,%%d2
    move.w (%%a3)+,%%d6                 | its phase
    addq.l #2,%%a3                      | (its SCB3)
    tst.w %%d5
    beq 8f
    cmpi.w #-8,%%d3
    blt 8f
    cmpi.w #328,%%d3
    bgt 8f
    add.w 0x%(tick)X,%%d6
    cmpi.w #1,%%d5
    bne 6f
    andi.l #0xFFFF,%%d6                 | smoke: every SMOKE['every'] frames
    divu #%(smoke_every)d,%%d6
    swap %%d6
    tst.w %%d6
    bne 8f
    lea smoke_set(%%pc),%%a4
    bra 7f
6:  andi.l #0xFFFF,%%d6                 | steam: bursts on the beat
    divu #%(beat)d,%%d6
    swap %%d6
%(burst_tests)s    bra 8f
65: lea steam_set(%%pc),%%a4
7:  movem.l %%d7/%%a3,-(%%sp)
    bsr new_puff
    movem.l (%%sp)+,%%d7/%%a3
8:  dbf %%d7,3b
    rts

| d0 = a random word
rand:
    move.w 0x%(seed)X,%%d0
    mulu #25173,%%d0
    add.w #13849,%%d0
    move.w %%d0,0x%(seed)X
    rts

| d0 = a random number from (a5)+ (a word) and (a5)+ more (a word: the span)
from_span:
    bsr rand
    andi.l #0xFFFF,%%d0
    move.w 2(%%a5),%%d1
    divu %%d1,%%d0
    swap %%d0
    add.w (%%a5),%%d0
    addq.l #4,%%a5
    rts

| a new puff at x d3, y d2 (px) from the pool a4 (its settings: life, start, grow, vx from / span, vy from / span,
| size from / span, attribute, first sprite, count, RAM, then when it starts to shrink and by how much a frame)
new_puff:
    movea.l 24(%%a4),%%a1
    moveq #0,%%d6
1:  tst.b 10(%%a1)
    beq 2f
    lea %(puff)d(%%a1),%%a1
    addq.w #1,%%d6
    cmp.w 22(%%a4),%%d6
    bcs 1b
    rts                                 | (none free)
2:  st 10(%%a1)
    lsl.w #5,%%d3
    move.w %%d3,(%%a1)
    lsl.w #5,%%d2
    move.w %%d2,2(%%a1)
    clr.w 6(%%a1)
    move.b 3(%%a4),8(%%a1)              | its start size
    lea 6(%%a4),%%a5
    bsr from_span
    move.b %%d0,4(%%a1)                 | vx
    bsr from_span
    move.b %%d0,5(%%a1)                 | vy
    bsr from_span
    cmpi.w #255,%%d0
    bls 3f
    move.w #255,%%d0
3:  move.b %%d0,9(%%a1)                 | its full size
    bsr rand
    lsr.w #6,%%d0
    andi.w #3,%%d0
    cmpi.w #3,%%d0
    bne 4f
    moveq #0,%%d0
4:  move.b %%d0,11(%%a1)
    mulu #%(frames)d*8,%%d0             | its tiles (its smallest size): SCB1 of its two sprites
    lea puff_tiles(%%pc),%%a2
    adda.w %%d0,%%a2
    move.w %%d6,%%d0
    add.w %%d0,%%d0
    add.w 20(%%a4),%%d0
    lsl.w #6,%%d0
    move.w 18(%%a4),%%d1                | attribute
    move.w %%d0,0x3C0000
    move.w (%%a2)+,0x3C0002
    move.w %%d1,0x3C0002
    move.w (%%a2)+,0x3C0002
    move.w %%d1,0x3C0002
    add.w #64,%%d0
    move.w %%d0,0x3C0000
    move.w (%%a2)+,0x3C0002
    move.w %%d1,0x3C0002
    move.w (%%a2)+,0x3C0002
    move.w %%d1,0x3C0002
    rts

| a pool's puffs (settings a4): grown, moved, placed - or ended and hidden
pool:
    movea.l 24(%%a4),%%a1
    move.w 20(%%a4),%%d5                | its sprite
    move.w 22(%%a4),%%d7
    subq.w #1,%%d7
1:  tst.b 10(%%a1)
    beq 8f
    addq.w #1,6(%%a1)                   | age
    move.w 6(%%a1),%%d0
    cmp.w (%%a4),%%d0
    bcc 7f
    cmp.w 28(%%a4),%%d0                 | its last frames: shrinking away
    bcs 4f
    move.b 8(%%a1),%%d0
    sub.b 31(%%a4),%%d0
    bcs 7f
    move.b %%d0,8(%%a1)
    bra 2f
4:  moveq #0,%%d0                       | grow towards its size: by (rest + 2^grow - 1) >> grow
    move.b 9(%%a1),%%d0
    moveq #0,%%d1
    move.b 8(%%a1),%%d1
    sub.w %%d1,%%d0
    ble 2f
    move.w 4(%%a4),%%d1
    moveq #1,%%d2
    lsl.w %%d1,%%d2
    subq.w #1,%%d2
    add.w %%d2,%%d0
    lsr.w %%d1,%%d0
    add.b %%d0,8(%%a1)
2:  moveq #0,%%d0                       | drift left, rise
    move.b 4(%%a1),%%d0
    sub.w %%d0,(%%a1)
    move.b 5(%%a1),%%d0
    sub.w %%d0,2(%%a1)
    move.w (%%a1),%%d3                  | x, y (px)
    asr.w #5,%%d3
    cmpi.w #-24,%%d3
    blt 7f
    move.w 2(%%a1),%%d4
    asr.w #5,%%d4
    cmpi.w #-24,%%d4
    blt 7f
    moveq #0,%%d1                       | its size: the drawn size nearest it, (size x (frames - 1) + 127) / 255
    move.b 8(%%a1),%%d1
    mulu #%(frames)d-1,%%d1
    addi.l #127,%%d1
    divu #255,%%d1
    moveq #0,%%d0
    move.b 11(%%a1),%%d0
    mulu #%(frames)d,%%d0
    add.w %%d1,%%d0
    lsl.w #3,%%d0
    lea puff_tiles(%%pc),%%a2
    adda.w %%d0,%%a2
    move.w %%d5,%%d0                    | SCB1 of its two sprites: those tiles
    lsl.w #6,%%d0
    move.w 18(%%a4),%%d1                | (attribute)
    move.w %%d0,0x3C0000
    move.w (%%a2)+,0x3C0002
    move.w %%d1,0x3C0002
    move.w (%%a2)+,0x3C0002
    move.w %%d1,0x3C0002
    add.w #64,%%d0
    move.w %%d0,0x3C0000
    move.w (%%a2)+,0x3C0002
    move.w %%d1,0x3C0002
    move.w (%%a2)+,0x3C0002
    move.w %%d1,0x3C0002
    subi.w #16,%%d3                     | x, y: its middle less half of 32
    subi.w #16,%%d4
    move.w #0x0FFF,%%d2                 | SCB2: full scale, both sprites
    move.w %%d5,%%d6
    add.w #0x8000,%%d6
    move.w %%d6,0x3C0000
    move.w %%d2,0x3C0002
    move.w %%d2,0x3C0002
    move.w #496,%%d0                    | SCB3: y and 2 tiles, the second chained
    sub.w %%d4,%%d0
    andi.w #0x1FF,%%d0
    lsl.w #7,%%d0
    addq.w #2,%%d0
    add.w #0x200,%%d6
    move.w %%d6,0x3C0000
    move.w %%d0,0x3C0002
    move.w #0x40,0x3C0002
    lsl.w #7,%%d3                       | SCB4: x
    add.w #0x200,%%d6
    move.w %%d6,0x3C0000
    move.w %%d3,0x3C0002
    bra 8f
7:  clr.b 10(%%a1)                      | ended: hidden
    move.w %%d5,%%d6
    add.w #0x8200,%%d6
    move.w %%d6,0x3C0000
    move.w #0,0x3C0002
8:  lea %(puff)d(%%a1),%%a1
    addq.w #2,%%d5
    dbf %%d7,1b
    rts

| ---- the ground's bands: each moved on, shifted a column of tiles at a time
ground:
    lea bands(%%pc),%%a0
    lea 0x%(band_ram)X,%%a2
    moveq #%(n_bands)d-1,%%d7
1:  move.w (%%a0)+,%%d4                 | first sprite
    move.w (%%a0)+,%%d3                 | rows
    addq.l #2,%%a0                      | (its SCB3, set up)
    move.w (%%a0)+,%%d0                 | speed
    ext.l %%d0
    add.l %%d0,(%%a2)
    cmpi.l #320*256,(%%a2)
    bcs 2f
    subi.l #320*256,(%%a2)
2:  move.l (%%a2),%%d0
    lsr.l #8,%%d0
    move.w %%d0,%%d5
    andi.w #15,%%d5                     | d5 = fine
    lsr.w #4,%%d0                       | d6 = the first sprite's column (0-19)
    move.w %%d0,%%d6
    cmp.w 4(%%a2),%%d6
    beq 5f
    move.w %%d6,4(%%a2)                 | a new column: every sprite's tiles
    move.w %%d4,%%d2
    lsl.w #6,%%d2
    moveq #20,%%d1
3:  move.w %%d2,0x3C0000
    move.w %%d6,%%d0
    mulu %%d3,%%d0
    lsl.w #2,%%d0
    lea (%%a0,%%d0.w),%%a1
    move.w %%d3,%%d0
    add.w %%d0,%%d0
    subq.w #1,%%d0
4:  move.w (%%a1)+,0x3C0002
    dbf %%d0,4b
    add.w #64,%%d2
    addq.w #1,%%d6
    cmpi.w #20,%%d6
    bcs 6f
    moveq #0,%%d6
6:  dbf %%d1,3b
5:  add.w #0x8400,%%d4                  | the first sprite's x (the rest chained)
    move.w %%d4,0x3C0000
    moveq #0,%%d0
    sub.w %%d5,%%d0
    lsl.w #7,%%d0
    move.w %%d0,0x3C0002
    mulu #80,%%d3                       | on to the next band
    adda.w %%d3,%%a0
    addq.l #6,%%a2
    dbf %%d7,1b
    rts

| ---- the bank: on by a frame, its sprites placed
bank:
    move.l 0x%(bank_off)X,%%d0
    addi.l #%(bank_drift)d,%%d0
    cmpi.l #96*256,%%d0                 | (the floor repeats every 96 px)
    bcs 0f
    subi.l #96*256,%%d0
0:  move.l %%d0,0x%(bank_off)X
    addi.w #%(bank_roll)d,0x%(bank_roll_at)X
    lsr.l #8,%%d0
    move.w %%d0,%%d5
    andi.w #15,%%d5                     | d5 = fine
    lsr.w #4,%%d0                       | d6 = the first sprite's column of tiles (0-5)
    move.w %%d0,%%d6
    cmp.b 0x%(bank_shown)X,%%d6
    beq 3f
    move.b %%d6,0x%(bank_shown)X        | (a new column: every sprite's tiles)
    move.w #1,0x3C0004
    move.w #%(bank_first)d*64,%%d4
    lea bank_tiles(%%pc),%%a2
    moveq #20,%%d2
    move.w %%d6,%%d1
1:  move.w %%d4,0x3C0000
    move.w %%d1,%%d0
    mulu #%(bank_rows)d*2,%%d0
    lea (%%a2,%%d0.w),%%a1
    moveq #%(bank_rows)d-1,%%d0
2:  move.w (%%a1)+,0x3C0002
    move.w #%(bank_attr)d,0x3C0002      | (flipped)
    dbf %%d0,2b
    addi.w #64,%%d4
    addq.w #1,%%d1
    cmpi.w #6,%%d1
    bcs 5f
    moveq #0,%%d1
5:  dbf %%d2,1b
3:  move.w #0x200,0x3C0004              | (SCB3 then SCB4, a sprite at a time)
    move.w #0x8200+%(bank_first)d,%%d4
    lea bank_wave(%%pc),%%a2
    moveq #0,%%d1
    sub.w %%d5,%%d1                     | d1 = x
    moveq #20,%%d2
4:  move.w %%d1,%%d0                    | the wave here: (x * kx) / 256 + roll / 256, of 64
    muls #%(bank_kx)d,%%d0
    asr.l #8,%%d0
    move.w 0x%(bank_roll_at)X,%%d3
    lsr.w #8,%%d3
    add.w %%d3,%%d0
    andi.w #63,%%d0
    move.b (%%a2,%%d0.w),%%d0
    ext.w %%d0
    addi.w #%(bank_top)d,%%d0           | y = top + the wave
    move.w #496,%%d3
    sub.w %%d0,%%d3
    andi.w #0x1FF,%%d3
    lsl.w #7,%%d3
    ori.w #%(bank_rows)d,%%d3           | its height
    move.w %%d4,0x3C0000
    move.w %%d3,0x3C0002                | SCB3
    move.w %%d1,%%d3
    lsl.w #7,%%d3
    move.w %%d3,0x3C0002                | SCB4 (x)
    addq.w #1,%%d4
    addi.w #16,%%d1
    dbf %%d2,4b
    rts

layers:
    .word %(layers)s
instances:
%(instances)sblocks:
%(blocks)sbands:
%(bands)ssky:
    .word %(sky)s
puff_tiles:
    .word %(puff_tiles)s
warm_puffs:
%(warm_puffs)s
smoke_set:
    %(smoke_set)ssteam_set:
    %(steam_set)sbank_colours:
    .word %(bank_colours)s
steam_colours:
    .word %(steam_colours)s
tower_colours:
    .word %(tower_colours)s
bank_tiles:
    .word %(bank_tiles)s
bank_wave:
    .byte %(bank_wave)s
    .even
""" % {"ram": RAM, "ram_len": PUFFS + PUFF * (SMOKE["pool"] + STEAM["pool"]) - RAM, "bank_shown": BANK_SHOWN,
       "seed": SEED, "band_ram": BAND_RAM, "pic_first": PICTURE[0], "pic_n": len(PICTURE),
       "box_first": BOX[0], "box_n": len(BOX),
       "box_top": BOX_TOP, "box_rows": BOX_ROWS, "box_scb3": ((496 - BOX_TOP) & 0x1FF) << 7 | BOX_ROWS,
       "sky_rows": sky_rows,
       "sky_scb3": (496 << 7) & 0xFFFF | sky_rows, "first": FIRST_SLOT, "n_ours": last_slot - FIRST_SLOT,
       "n_bands": len(BANDS), "n_blocks": len(blocks), "pal_due": PAL_DUE, "on": ON, "fade_in": fade_in,
       "fade_out": fade_out, "black": BLACK, "bank_pal": BANK_PALETTE, "steam_pal": STEAM_PALETTE, "after": after,
       "tick": TICK, "objects_first": OBJECTS[0], "objects_n": len(OBJECTS), "object_code": OBJECT_CODE,
       "off_screen": OFF_SCREEN, "layer_off": LAYER_OFF, "n_layers": len(LAYERS), "n_inst": len(instances),
       "smoke_every": SMOKE["every"], "beat": STEAM["beat"],
       "burst_tests": "".join("    cmpi.w #%d,%%d6\n    beq 65f\n" % b for b in STEAM["burst"]),
       "puff": PUFF, "layers": ",".join("%d,%d" % ls for ls in layer_src), "instances": "".join(instances),
       "blocks": "".join(blocks), "bands": "".join(band_src), "sky": words(sky_words),
       "puff_tiles": words(puff_tiles), "warm_puffs": warm, "warm_words": SMOKE["pool"] * PUFF // 2,
       "objects_slot": OBJECTS_SLOT, "puffs": PUFFS,
       "watchdog": WATCHDOG, "frames": len(PUFF_SIZES),
       "smoke_set": settings(SMOKE, smoke_first, PUFFS, LAYERS[SMOKE_AFTER][2]),
       "steam_set": settings(STEAM, steam_first, PUFFS + PUFF * SMOKE["pool"], LAYERS[0][2]),
       "bank_colours": words(bank_words), "tower_colours": words(tower_words), "tower_pal": TOWER_PALETTE,
       "saved": SAVED_PALETTE, "steam_colours": words(steam_words), "bank_tiles": words(bank_tiles),
       "bank_wave": ",".join(str(w & 0xFF) for w in bank_wave), "bank_off": BANK_OFF, "bank_drift": BANK_DRIFT,
       "bank_roll": BANK_ROLL, "bank_roll_at": BANK_ROLL_AT, "bank_first": bank_first, "bank_rows": len(FLOOR),
       "bank_attr": BANK_PALETTE << 8 | 2, "bank_kx": int(round(BANK_WAVES * 64 * 256 / 320)),
       "bank_top": BANK_TOP, "q_used": timing.USED, "q_start": timing.QUEUE, "q_size": timing.QUEUE_SIZE},
        why="game over: the polluted land in layers")
    rom.write(FADE_IN_CALL + 2, code.to_bytes(4, "big"), expect=fade_in.to_bytes(4, "big"),
              why="game over scene: its world set up before its fade-in")
    rom.write(FADE_OUT_CALL + 2, (code + 8).to_bytes(4, "big"), expect=fade_out.to_bytes(4, "big"),
              why="game over scene: its world hidden after its fade-out")
    rom.write(FRAME_LOOP + 2, (code + 4).to_bytes(4, "big"), expect=after.to_bytes(4, "big"),
              why="the vblank wait, each frame: the game over world's frame")
