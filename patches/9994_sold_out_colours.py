NAME = "sold-out-colours"
DESCRIPTION = "Fairy shop: the SOLD OUT sign's own colours (the paper's browns), loaded while the shop is up"

# sold-out-stamp draws the sign in palette ART_PALETTE (0x4B, empty in the shop) when its art has colours of its own
# (art/shop/sold_out.png). Its routine runs each frame of the shop's loops (LOOP_SITES, jsr <it>); the call now
# writes the palette first - every frame, so nothing else in the shop can leave it out.
LOOP_SITES = [0x1F86E, 0x1F8D2]   # jsr <sold-out-stamp's frame routine> ; nop


def apply(rom):
    from png_tiles import rgb_to_neo
    stamp = rom.other_patch("sold-out-stamp")
    colours = stamp.art_colours()[0]
    words = [0x8000] + [rgb_to_neo(c) for c in colours[1:]] + [0] * (16 - len(colours))
    target = rom.u32(LOOP_SITES[0] + 2)
    for at in LOOP_SITES:
        assert rom.u16(at) == 0x4EB9 and rom.u32(at + 2) == target
    code = rom.place_code("""
    movem.l %%d0/%%a0-%%a1,-(%%sp)
    lea colours(%%pc),%%a0
    lea 0x400000+0x%(palette)X*32,%%a1
    moveq #15,%%d0
1:  move.w (%%a0)+,(%%a1)+
    dbf %%d0,1b
    movem.l (%%sp)+,%%d0/%%a0-%%a1
    jmp 0x%(target)X
colours:
    .word %(words)s
""" % {"palette": stamp.ART_PALETTE, "target": target, "words": ",".join("0x%04X" % w for w in words)},
        why="fairy shop: the SOLD OUT sign's colours")
    for at in LOOP_SITES:
        rom.write(at + 2, code.to_bytes(4, "big"), expect=target.to_bytes(4, "big"),
                  why="fairy shop, each frame: the SOLD OUT sign's colours first")
