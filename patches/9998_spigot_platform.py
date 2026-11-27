NAME = "spigot-platform"
DESCRIPTION = "Mechanical City: the fireball spigot in the acid has a top Blue can stand on (it fires as before)"

# The spigot in Mechanical City's acid (object kind 0x3D8, code 0x319D0, frame FRAME) fires three fireballs 16 frames
# apart, then rests 96 frames. Blue fell straight through it: its frame's hitbox is empty. The user, 2026-11-26: let
# him use it as a step while it rests.
#
# A frame's hitbox (HITBOXES: frame -> a pointer) is an outer box - y offset, height, x offset, width, in 1/128 px
# (0xB688) - then a 0-ended list of inner boxes, and before the pointer each box's collision type, read by 0x5E078
# as the hero looks for something to land on (the pistons' frames: type 1, a top to stand on; the spigot's outer box
# is all 0s, so nothing ever touches it). The spigot's frame gets a new hitbox, type STAND. Its offsets were found by
# trying them with the user's saves on top of it (spigot_stand) rather than worked out: with TOP 1 he stands on the
# cap's top, and with BOX_X 21 he steps off its left side as he passes its edge. On the right he steps off about
# 10 px in from its edge whatever the width (BOX_W 36 and over, he couldn't walk off it at all).
#
# Its fireballs are objects of their own, so it fires as before - standing on it then gets him hit.
HITBOXES = 0x64772
FRAME = 0x2524
TOP = 1                       # (at 22 he stood 21 px above the cap)
BOX_H, BOX_X, BOX_W = 16, 21, 30   # (at BOX_X 0 he walked 22 px past its left edge)
STAND = 1


def apply(rom):
    old = rom.u32(HITBOXES + FRAME)
    assert rom.data[old:old + 8] == bytes(8), "spigot-platform: the spigot's hitbox isn't empty"
    words = [0, STAND,                                        # its type (before the pointer)
             (-TOP * 128) & 0xFFFF, BOX_H * 128, BOX_X * 128, BOX_W * 128, 0]
    data = b"".join(w.to_bytes(2, "big") for w in words)
    at = rom.alloc(len(data))
    rom.data[at:at + len(data)] = data
    rom.write(HITBOXES + FRAME, (at + 4).to_bytes(4, "big"), expect=old.to_bytes(4, "big"),
              why="spigot-platform: the spigot's frame has a top to stand on")
