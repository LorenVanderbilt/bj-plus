NAME = "mech-gears-smooth"
DESCRIPTION = "Mechanical City 2: the gears turn in 8 frames, not 4 - steps half the size (AES set's added tiles)"

import math

# Mechanical City 2's gears turn in 8 frames instead of 4, so they move in half the steps.
#
# The gears are cells of the level's front layer (MAP_TABLE, palette 0x99) that the hardware animates through 4
# tiles: attribute bit 2 makes it swap the tile number's low 2 bits on every clock step (mech-anim-speed's FAST
# frames). The 4 frames turn a gear by one tooth, about 3 px at its middle per step, which looked jerky. Those cells
# now animate through 8 tiles with attribute bit 3, which swaps the low 3 bits, so each original frame is followed by
# an in-between half a step on.
#
# The in-betweens are made from the frame before them, treating each row of a gear as a turning cylinder as wide as
# the row: a pixel at x shows the cylinder at angle asin((x - middle) / radius), and the in-between shows what was
# TURN[gear] / 2 radians behind it (TURN, fitted to the 4 frames: the angle one step turns).
#
# Cells of collision type F (attribute bits 4-7), the gears' tops, take their walkable shape from SHAPES, one byte per
# tile number, read at SHAPE_LOOKUP. The new tile numbers would read past its end, and Blue sank halfway into the
# gears, so the lookup first turns a new tile back into its original, from a list of the pairs.
#
# On the same clock, 8 frames make a tooth take twice as long: the gears turn at half the speed.
#
# The new tiles are in the AES set's added space.
MAP_TABLE = 0x95252             # Mechanical City 2's front layer (its first block, 0, is a header)
PALETTE = 0x99
SHAPE_LOOKUP = 0x101D2          # lea SHAPES,a1 ; moveq #0,d1 ; move.b (a1,d0.w),d1  (d0 = the cell's tile)
SHAPES = 0xB19A0
# Each gear: its 4-frame tiles (the first of each group of 4) as laid out in the map, rows of columns, and its turn.
# (The long gear's middle row repeats in the map, as tall as each gear is.)
GEARS = {
    "wide": ([[0x1A64, 0x1A74, 0x1A80, 0x1A90, 0x1AA0, 0x1AB0],
              [0x1A6C, 0x1A7C, 0x1A88, 0x1A98, 0x1AA8, 0x1AB8]], -0.06),
    "wide's shaft": ([[0x1950, 0x1954], [0x1958, 0x195C]], -0.10),
    "wide, turning the other way": ([[0x1880, 0x1890, 0x18A0, 0x18B0, 0x1960, 0x1964],
                                     [0x1888, 0x1898, 0x18A8, 0x18B8, 0x1968, 0x196C]], 0.06),
    "its shaft": ([[0x1970, 0x1974], [0x1978, 0x197C]], 0.10),
    "long": ([[0x1840, 0x1844, 0x1858, 0x185C, 0x1870, 0x1874, 0x18C8, 0x18CC, 0x18E0, 0x18E4, 0x18F8, 0x18FC],
              [0x1848, 0x184C, 0x1860, 0x1864, 0x1878, 0x187C, 0x18D0, 0x18D4, 0x18E8, 0x18EC, 0x1940, 0x1944],
              [0x1850, 0x1854, 0x1868, 0x186C, 0x18C0, 0x18C4, 0x18D8, 0x18DC, 0x18F0, 0x18F4, 0x1948, 0x194C]], -0.04),
}


def frames(rom, rows):
    """The gear's 4 frames as pictures, pixels[y][x]."""
    pics = []
    for k in range(4):
        pic = [[0] * (16 * len(rows[0])) for _ in range(16 * len(rows))]
        for r, row in enumerate(rows):
            for c, t in enumerate(row):
                px = rom.sprite_tile(t | k)
                for y in range(16):
                    pic[16 * r + y][16 * c:16 * c + 16] = px[y]
        pics.append(pic)
    return pics


def turned(pic, angle):
    """pic with each row turned by angle on a cylinder as wide as the row's drawn pixels."""
    out = []
    for row in pic:
        xs = [x for x, v in enumerate(row) if v]
        if not xs:
            out.append(row[:])
            continue
        x0, x1 = xs[0], xs[-1] + 1
        middle, radius = (x0 + x1) / 2, (x1 - x0) / 2
        new = row[:]
        for x in range(x0, x1):
            a = math.asin(max(-1.0, min(1.0, (x + 0.5 - middle) / radius))) - angle
            if -math.pi / 2 <= a <= math.pi / 2:
                new[x] = row[min(max(int(math.floor(middle + radius * math.sin(a))), x0), x1 - 1)]
        out.append(new)
    return out


def apply(rom):
    new = {}                                     # a 4-frame group's first tile -> its 8-frame run's first tile
    for name, (rows, turn) in GEARS.items():
        pics = frames(rom, rows)
        eight = []
        for k in range(4):
            eight += [pics[k], turned(pics[k], turn / 2)]
        for r, row in enumerate(rows):
            for c, t in enumerate(row):
                tiles = [[line[16 * c:16 * c + 16] for line in pic[16 * r:16 * r + 16]] for pic in eight]
                new[t] = rom.add_aes_tile_run(tiles, why="mech-gears-smooth: %s, tile 0x%X in 8 frames" % (name, t))
    for block in range(1, 64):
        entries = [rom.u32(MAP_TABLE + 16 * block + 4 * q) for q in range(4)]
        if not all(0x60000 <= p < 0x100000 for p in entries):
            break
        for q, p in enumerate(entries):
            cells = rom.map_quarter(p)
            changed = [(attr & ~0xC | 0x8, new[tile & ~3]) if attr >> 8 == PALETTE and attr & 4 and (tile & ~3) in new
                       else (attr, tile) for attr, tile in cells]
            if changed != cells:
                rom.put_map_quarter(MAP_TABLE, block, q, changed, why="mech-gears-smooth: block %d's gears" % block)
    pairs = "".join("    .word 0x%X,0x%X\n" % (n, t) for t, n in new.items())
    shape = rom.place_code("""
    cmp.w #0x6000,%%d0                  | a tile of the added space: the original's shape
    bcs 9f
    move.w %%d0,%%d4
    and.w #0xFFF8,%%d4
    lea pairs(%%pc),%%a1
1:  tst.w (%%a1)
    beq 9f
    cmp.w (%%a1)+,%%d4
    beq 2f
    addq.l #2,%%a1
    bra 1b
2:  move.w (%%a1),%%d0
9:  lea 0x%(shapes)X,%%a1
    rts
pairs:
%(pairs)s    .word 0
""" % {"shapes": SHAPES, "pairs": pairs}, why="collision: the 8-frame gears' tiles take their originals' shapes")
    rom.write(SHAPE_LOOKUP, bytes.fromhex("4EB9") + shape.to_bytes(4, "big"), expect=bytes.fromhex("43F9") + SHAPES.to_bytes(4, "big"),
              why="collision shapes: the 8-frame gears' tiles as their originals")
