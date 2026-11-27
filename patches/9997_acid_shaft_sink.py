NAME = "acid-shaft-sink"
DESCRIPTION = "Mechanical City: all its acid sinks Blue - around a shaft he fell straight through it, and in one pit it burned him like lava"

# All of Mechanical City's acid now sinks Blue the same way.
#
# Blue sinks in the acid because of its second row of cells, which have collision type 6 (attribute bits 4-7) under
# a surface row of type 0. Where a shaft or pillar goes down into the acid, the front layer's cells are the shaft's
# (palette SHAFT_PALETTE) all the way down, with no collision, and the acid in front of it is drawn as objects. Landing
# there, he fell through the acid and off the bottom of the screen, so the same jump sank him or not depending on
# where he came down. Now a shaft cell takes type 6 when an acid cell of type 6 is beside it in the same row, up to
# two cells away since the shafts are two cells wide. Only the acid's sinking row matches, so the shafts above the
# acid keep their cells.
#
# One pit in Mechanical City 1 (area 0x12, block 15) had lava's collision, BURN, on three of its surface cells, so
# Blue burned and hopped out as he does in lava. Those cells are type 0 now, like the acid's surface everywhere else,
# and the acid cells under them type 6.
MAP_TABLES = {0x11: 0x95252,     # the front layers of the areas with acid (AREA 0x103005 -> its map table, read
              0x12: 0x9826C,     # from 0x100238 in saves there)
              0x1C: 0xA2ACA}
ACID_PALETTE = 0x98
SHAFT_PALETTE = 0xB5
SINK = 6
BURN = 3


def kind(cell):
    return (cell[0] >> 4) & 15


def blocks(rom, table):
    block = 1                                   # (block 0 is a header)
    while True:
        entries = [rom.u32(table + 16 * block + 4 * q) for q in range(4)]
        if not all(0x60000 <= p < 0x100000 for p in entries):
            return
        yield block
        block += 1


def apply(rom):
    changed_cells = 0
    for area, table in MAP_TABLES.items():
        for block in blocks(rom, table):
            g = rom.map_block(table, block)
            new = [row[:] for row in g]
            for r in range(16):
                for c in range(16):
                    attr, tile = g[r][c]
                    if attr >> 8 == ACID_PALETTE and kind(g[r][c]) == BURN:
                        new[r][c] = (attr & ~0xF0, tile)
                        below = g[r + 1][c] if r < 15 else None
                        assert below and below[0] >> 8 == ACID_PALETTE, "acid-shaft-sink: no acid under a burning cell"
                        new[r + 1][c] = ((below[0] & ~0xF0) | (SINK << 4), below[1])
            g2 = [row[:] for row in new]
            for r in range(16):
                for c in range(16):
                    attr, tile = g2[r][c]
                    if attr >> 8 != SHAFT_PALETTE or kind(g2[r][c]):
                        continue
                    near = [g2[r][k] for k in (c - 2, c - 1, c + 1, c + 2) if 0 <= k < 16]
                    if any(n[0] >> 8 == ACID_PALETTE and kind(n) == SINK for n in near):
                        new[r][c] = ((attr & ~0xF0) | (SINK << 4), tile)
            if new == g:
                continue
            for q in range(4):
                r0, c0 = (8 if q & 1 else 0), (8 if q & 2 else 0)
                old_cells = [g[r0 + i // 8][c0 + i % 8] for i in range(64)]
                cells = [new[r0 + i // 8][c0 + i % 8] for i in range(64)]
                if cells != old_cells:
                    changed_cells += sum(a != b for a, b in zip(cells, old_cells))
                    rom.put_map_quarter(table, block, q, cells,
                                        why="acid-shaft-sink: area 0x%X block %d: the acid sinks" % (area, block))
    rom.log.append("  acid-shaft-sink: %d cell(s) of the acid (or a shaft in it) given its sinking collision" % changed_cells)
