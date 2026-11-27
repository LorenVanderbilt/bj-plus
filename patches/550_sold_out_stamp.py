NAME = "sold-out-stamp"
DESCRIPTION = "Fairy shop: an item the player already has gets a SOLD OUT sign over its box (a torn, curled paper, inked)"

import os
import random

# The shop's items are objects in slots 9-17 (see shop-grid-cursor). +41 is the item (1-7, with 8 = EXIT) and +0 /
# +2 its y / x, which match one of GRID_Y / GRID_X and so give its box. Each frame of the shop's loops (LOOP_SITES,
# after shop-grid-cursor's routine), every item that every player in the shop already has gets the stamp drawn over
# its box. An item counts if its routine (from the shop's table, found as shop-sold-out-first does) is in SOLD.
#
# Each stamp is four chained sprites, one 16-pixel-tall column each, in slots from SLOT_BASE. That's far above what
# the shop's objects use, so the game's drawing loop never touches them. Once the shop has faded out (CLOSE_SITE),
# the drawing loop's last count in both lists is set to the top, so its next frame clears every sprite above what it
# draws, the stamps included.
#
# The sign is ART if it exists: since 2026-11-24 a torn, curled sheet of paper with SOLD OUT inked on it, for a
# fairy-tale look in greens and browns, lettered in Almendra Bold (an open-licence font) rendered at this size. It
# keeps the PNG's own colours, in palette ART_PALETTE, which is empty in the shop; sold-out-colours loads it there
# while the shop is up. Before that it was a red rubber stamp in fix palette 4 (art/shop/sold_out_red_stamp.png).
# Without ART it's drawn here:
# a frame and SOLD OUT in a bold 5x7 hand, tilted RISE pixels up to the right with each letter kept whole on its own
# step, and a few pixels missing from the frame for wear, red from fix palette 4, the hearts' palette, entry RED.
ART = "art/shop/sold_out.png"  # up to 64 x 48, colour 0 clear (up to 15 others), centred on each box; without it
                               # the stamp is drawn below at W x H
ART_PALETTE = 0x4B
W, H = 52, 16                  # the boxes inside their gold frames are 52 x 36
RISE = 3
WEAR = 0.07
PALETTE, RED = 4, 14            # (the stamp drawn here)
FONT = {
    "S": ["01111", "11000", "11000", "01110", "00011", "00011", "11110"],
    "O": ["01110", "11011", "11011", "11011", "11011", "11011", "01110"],
    "L": ["11000", "11000", "11000", "11000", "11000", "11000", "11111"],
    "D": ["11110", "11011", "11011", "11011", "11011", "11011", "11110"],
    "U": ["11011", "11011", "11011", "11011", "11011", "11011", "01110"],
    "T": ["11111", "01100", "01100", "01100", "01100", "01100", "01100"],
}
LOOP_SITES = [0x1F86E, 0x1F8D2]   # jsr <shop-grid-cursor's frame routine> ; nop
CLOSE_SITE = 0x1F8F4              # jsr <shop-grid-cursor's fade-out>
ITEMS = [0x104000 + n * 0x80 for n in range(9, 18)]
ACTIVE, ITEM = 0x28, 41
SHOP_TABLES, SHOP = 0x1FF90, 0x1078F6   # as in shop-sold-out-first: a table per shop, a routine per item
GRID_X = [0x5000, 0x7000]               # as in shop-grid-cursor: the items' x / y for each column / row
GRID_Y = [0xA800, 0x9000, 0x7800, 0x6000]
BOX_COLUMNS = [(38, 90), (101, 153)]    # the boxes' inner areas, screen x / y
BOX_ROWS = [(22, 58), (69, 106), (117, 154), (165, 201)]
SOLD = [   # (item routines, player byte, owned when "set" = nonzero / "two" = 2 / "full" = equal to the byte that
           # follows): shop-sold-out-first's list, plus nectar's own full-hearts check
    ((0x2028C, 0x20286), 0x20, "full", 0x11),     # nectar: SORRY, SOLD OUT! while hearts are full
    ((0x2038A, 0x20390, 0x20396), 0x15, "set"),   # flippers
    ((0x20458, 0x2045E), 0x13, "set"),            # ice shoes (spike)
    ((0x204C8,), 0x18, "set"),                    # light safe (either safe)
    ((0x20550,), 0x18, "two"),                    # super safe
    ((0x2069E, 0x206A6), 0x14, "set"),            # fern (spring)
    ((0x2070C,), 0x2A, "set"),                    # ocarina
]
PLAYERS = 0x106800                      # bits 0 / 1: player 1 / 2 in the game
BLOCKS = [0x107000, 0x107400]
SLOT_BASE, STAMPS = 352, 7              # sprite slots 352-379: up to 7 stamps of 4, above the rest so on top
LAST_COUNTS = [0x1002E8, 0x1002F8]      # last count of the drawing loop's lists at 0x1002E0 / 0x1002F0


def stamp():
    """H rows of W pixels, 1 = red: the frame tilted pixel by pixel, each letter whole on its own step."""
    rise = lambda x: RISE // 2 - round(RISE * x / (W - 1))     # rows to shift at column x, rising to the right
    out = [[0] * W for _ in range(H)]
    for x in range(1, W - 1):
        for y in (2, H - 2):
            if 0 <= y + rise(x) < H:
                out[y + rise(x)][x] = 1
    for y in range(2, H - 1):
        for x in (1, W - 2):
            out[y + rise(x)][x] = 1
    wear = random.Random(7)
    out = [[v if not v or wear.random() >= WEAR else 0 for v in row] for row in out]   # wear on the frame, not the letters
    text = "SOLD OUT"
    widths = [3 if c == " " else 5 for c in text]
    x, top = (W - sum(widths) - len(text) + 1) // 2, (H - 7) // 2
    for c, width in zip(text, widths):
        step = rise(x + width // 2)
        for r, row in enumerate(FONT.get(c, [])):
            for i, bit in enumerate(row):
                if bit == "1":
                    out[top + r + step][x + i] = 1
        x += width + 1
    return out


def art_colours():
    """ART's colours (index 0 clear, then its other colours, light to dark) and its pixels as those indices."""
    from png_tiles import read_rgba
    rows = read_rgba(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ART))
    colours = sorted({rgb for row in rows for rgb, a in row if a >= 128}, key=sum, reverse=True)
    assert len(colours) <= 15, "%s: %d colours (15 at most)" % (ART, len(colours))
    return [None] + colours, [[colours.index(rgb) + 1 if a >= 128 else 0 for rgb, a in row] for row in rows]


def art(rom):
    """The stamp's pixels as palette entries (0 = clear) and its palette: ART if it exists, else stamp()."""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ART)
    if os.path.exists(path):
        px = art_colours()[1]
        assert len(px) <= 48 and len(px[0]) <= 64, "%s: at most 64 x 48" % ART
        return px, ART_PALETTE
    return [[RED if v else 0 for v in row] for row in stamp()], PALETTE


def apply(rom):
    px, palette = art(rom)
    width, height = len(px[0]), len(px)
    cols, rows = (width + 15) // 16, (height + 15) // 16
    tiles = [[rom.add_sprite_tile([[px[r * 16 + y][c * 16 + x] if r * 16 + y < height and c * 16 + x < width else 0
                                    for x in range(16)] for y in range(16)],
                                  why="SOLD OUT stamp, column %d row %d" % (c, r)) for r in range(rows)]
             for c in range(cols)]
    loop = rom.u32(LOOP_SITES[0] + 2)
    for at in LOOP_SITES:
        assert rom.u16(at) == 0x4EB9 and rom.u32(at + 2) == loop, "expected shop-grid-cursor's call"
    close = rom.u32(CLOSE_SITE + 2)
    sold = ""
    for i, (routines, flag, when, *_) in enumerate(SOLD):
        sold += "".join("    cmpa.l #0x%X,%%a1\n    beq sold%d\n" % (r, i) for r in routines)
    tests = ""
    for i, (routines, flag, when, *other) in enumerate(SOLD):
        def has(block):
            if when == "full":
                return "    move.b 0x%X,%%d1\n    cmp.b 0x%X,%%d1\n    bne 8f\n" % (block + flag, block + other[0])
            return {"set": "    tst.b 0x%X\n    beq 8f\n", "two": "    cmpi.b #2,0x%X\n    bne 8f\n"}[when] % (block + flag)
        tests += "sold%d:\n" % i + "".join(
            "    btst #%d,0x%X\n    beq 1f\n%s1:\n" % (p, PLAYERS, has(BLOCKS[p])) for p in range(2)) + \
            "    bra stamp\n"
    columns = "".join("    move.w #%d,%%d4\n    bsr column\n" % n for n in range(cols))
    places = []
    for gx, (bx0, bx1) in zip(GRID_X, BOX_COLUMNS):
        for gy, (by0, by1) in zip(GRID_Y, BOX_ROWS):
            places.append((gx, gy, (bx0 + bx1 + 1) // 2 - width // 2, (by0 + by1 + 1) // 2 - height // 2))
    code = rom.place_code(r"""
    bra.w each_frame
    bra.w closed
| the shop has faded out: make the drawing loop's next frame clear every sprite above its own, the stamps too
closed:
    jsr 0x%(close)X
    move.w #%(top)d,0x%(last1)X
    move.w #%(top)d,0x%(last2)X
    rts
| each frame: stamp the items every player already has
each_frame:
    jsr 0x%(loop)X
    movem.l %%d0-%%d7/%%a0-%%a2,-(%%sp)
    move.w #1,0x3C0004
    moveq #0,%%d7                       | stamps drawn
    lea items(%%pc),%%a2
    moveq #%(n_items)d-1,%%d6
item:
    movea.l (%%a2)+,%%a0
    tst.b %(active)d(%%a0)
    beq 8f
    moveq #0,%%d0
    move.b %(item)d(%%a0),%%d0
    beq 8f
    cmpi.b #8,%%d0
    bcc 8f
    lea 0x%(tables)X,%%a1               | its routine, from the shop's table
    move.w 0x%(shop)X,%%d1
    lsl.w #2,%%d1
    movea.l (%%a1,%%d1.w),%%a1
    lsl.w #2,%%d0
    movea.l (%%a1,%%d0.w),%%a1
%(sold)s    bra 8f
%(tests)s
stamp:                                  | find the box matching its x / y
    lea places(%%pc),%%a1
    moveq #%(n_places)d-1,%%d0
2:  move.w (%%a1)+,%%d1
    move.w (%%a1)+,%%d2
    move.w (%%a1)+,%%d4
    move.w (%%a1)+,%%d5
    cmp.w 2(%%a0),%%d1
    bne 3f
    cmp.w 0(%%a0),%%d2
    beq 4f
3:  dbf %%d0,2b
    bra 8f
4:  cmpi.w #%(stamps)d,%%d7
    bcc 8f
    move.w %%d7,%%d3                    | its first sprite: SLOT_BASE + 4 * stamps so far
    lsl.w #2,%%d3
    add.w #%(base)d,%%d3
    move.w %%d4,%%d1                    | x, y (screen) -> SCB4, SCB3
    lsl.w #7,%%d1
    move.w #%(y_top)d,%%d2
    sub.w %%d5,%%d2
    lsl.w #7,%%d2
    addq.w #%(rows)d,%%d2                      | its height in tiles
    lea tiles(%%pc),%%a1
%(columns)s    addq.w #1,%%d7
8:  dbf %%d6,item
9:  cmpi.w #%(stamps)d,%%d7             | hide the stamps not drawn this frame
    bcc 10f
    move.w %%d7,%%d3
    lsl.w #2,%%d3
    add.w #%(base)d+0x8200,%%d3
    move.w %%d3,0x3C0000
    moveq #%(per)d-1,%%d0
5:  move.w #0,0x3C0002
    dbf %%d0,5b
    addq.w #1,%%d7
    bra 9b
10: movem.l (%%sp)+,%%d0-%%d7/%%a0-%%a2
    rts
| one column of a stamp: sprite d3 + d4, tile column d4 of a1, at x d1 / y d2 (first column; the rest chained)
column:
    move.w %%d3,%%d0
    add.w %%d4,%%d0
    move.w %%d0,%%d5
    lsl.w #6,%%d5                       | SCB1: the tiles and their attributes
    move.w %%d5,0x3C0000
    move.w %%d4,%%d5
    mulu #%(rows)d*4,%%d5
    lea 0(%%a1,%%d5.w),%%a0
    moveq #%(rows)d*2-1,%%d5
7:  move.w (%%a0)+,0x3C0002
    dbf %%d5,7b
    move.w %%d0,%%d5
    add.w #0x8000,%%d5                  | SCB2: full size
    move.w %%d5,0x3C0000
    move.w #0x0FFF,0x3C0002
    add.w #0x200,%%d5                   | SCB3: y and height, chained after the first
    move.w %%d5,0x3C0000
    move.w %%d2,%%d0
    tst.w %%d4
    beq 6f
    move.w #0x40,%%d0
6:  move.w %%d0,0x3C0002
    add.w #0x200,%%d5                   | SCB4: x
    move.w %%d5,0x3C0000
    move.w %%d1,0x3C0002
    rts
items:
    .long %(items)s
places:
    .word %(places)s
tiles:
    .word %(tiles)s
""" % {"close": close, "loop": loop, "top": 381, "last1": LAST_COUNTS[0], "last2": LAST_COUNTS[1],
       "n_items": len(ITEMS), "active": ACTIVE, "item": ITEM, "tables": SHOP_TABLES, "shop": SHOP,
       "sold": sold, "tests": tests, "n_places": len(places), "stamps": STAMPS, "base": SLOT_BASE,
       "y_top": 496, "columns": columns, "per": cols, "rows": rows,
       "items": ",".join("0x%X" % a for a in ITEMS),
       "places": ",".join("0x%X,0x%X,%d,%d" % p for p in places),
       "tiles": ",".join("0x%X,0x%X" % (t & 0xFFFF, palette << 8 | (t >> 16 & 15) << 4) for col in tiles for t in col)},
        why="fairy shop: SOLD OUT stamps")
    for at in LOOP_SITES:
        rom.write(at + 2, code.to_bytes(4, "big"), expect=loop.to_bytes(4, "big"),
                  why="fairy shop, each frame: the SOLD OUT stamps")
    rom.write(CLOSE_SITE + 2, (code + 4).to_bytes(4, "big"), expect=close.to_bytes(4, "big"),
              why="fairy shop faded out: the stamps cleared with the sprites above the drawing loop's")
