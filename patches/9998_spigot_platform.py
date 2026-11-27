NAME = "spigot-platform"
DESCRIPTION = "Mechanical City: the fireball spigot in the acid has a top Blue can stand on (it fires as before)"

# The fireball spigot in Mechanical City's acid gets a top Blue can stand on.
#
# The spigot (object kind 0x3D8, code 0x319D0, frame FRAME) fires three fireballs 16 frames apart, then rests for
# 96 frames. Blue fell straight through it because its frame's hitbox was empty. With a top, he can use it as a step
# while it rests.
#
# HITBOXES maps each frame to a pointer. At the pointer is an outer box (y offset, height, x offset and width, in
# 1/128 px, read at 0xB688), then a list of inner boxes ending in 0. The words before the pointer hold each box's
# collision type, which 0x5E078 reads when the hero looks for something to land on. The pistons' frames use type 1,
# a top to stand on. The spigot's outer box was all zeros, so nothing ever touched it.
#
# The spigot's frame gets a new hitbox of type STAND. Its offsets were found by trying them out with saves of Blue on
# the spigot (spigot_stand) rather than worked out. With TOP at 1 he stands on the cap's top, and with BOX_X at 21 he
# steps off its left side as he passes its edge. On the right he steps off about 10 px in from the edge whatever the
# width; at a BOX_W of 36 or more he couldn't walk off it at all.
#
# The fireballs are objects of their own, so the spigot fires as before, and standing on it while it fires gets him
# hit.
HITBOXES = 0x64772
FRAME = 0x2524
TOP = 1                       # at 22 he stood 21 px above the cap
BOX_H, BOX_X, BOX_W = 16, 21, 30   # at a BOX_X of 0 he walked 22 px past its left edge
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
