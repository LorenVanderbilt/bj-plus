NAME = "fm-reload-click"
DESCRIPTION = "Sound: no click when an FM sound effect ends and the music's voice is loaded back onto its channel"

# When an FM sound effect ends, the sound driver loads the music's voice back onto the channel the effect borrowed,
# without a click.
#
# The driver's voice loader (0xEAA2) writes each operator's six registers from the voice record, the total
# level among them (TL_CALL, call 0xEAF3). The voice's level on a carrier is only a base: the volume code at 0xDC02
# writes the carriers' real levels afterwards, or 0x7F to silence them, and every caller of the loader (0xCE3B at
# reset, 0xD888 for a voice command, 0xDE11 when an effect ends) does one or the other. Meanwhile the carrier sounded
# at the voice's raw level, often 0, the loudest. After an effect such as sound 0xC9 (Ball Clang), the channel was
# still in its release, so it gave a loud click about half a millisecond long. In the game the music covers it, but
# on the Alpha splash's silence it could be heard.
#
# Now the loader writes 0x7F to the carriers. Which operators are carriers comes from the volume code's own table
# (CARRIERS: how many for each algorithm, taken from 0x4C down in steps of 4, so the operator at +C, then +8, +4
# and +0). The loader goes through the operators at +0, +8, +4 and +C with B counting 4 down to 1, so B's rank in
# the volume code's order is B with 2 and 3 swapped. The new code goes in free space in the driver (FREE, 0xFF and
# never read).
TL_CALL = 0xEAB2               # call 0xEAF3: ld d,(iy+0) ; jr WRITE
WRITE = 0xEB10                 # writes D to the register at (hl) for this channel, then steps hl and iy
CARRIERS = 0xDC42              # carriers for each algorithm: 1, 1, 1, 1, 2, 3, 3, 4
FREE = 0xCB00                  # in 0xCA12-0xCBA2, 0xFF and never read
CODE = bytes.fromhex(
    "e5"          # push hl
    "dd7e1d"      # ld a,(ix+0x1D)   the algorithm
    "e607"        # and 7
    "2142dc"      # ld hl,CARRIERS
    "85"          # add a,l
    "6f"          # ld l,a
    "6e"          # ld l,(hl)        how many carriers
    "78"          # ld a,b           this operator's rank in the volume code's order: B, with 2 and 3 swapped
    "fe02"        # cp 2
    "2004"        # jr nz,+4
    "3e03"        # ld a,3
    "1806"        # jr +6
    "fe03"        # cp 3
    "2002"        # jr nz,+2
    "3e02"        # ld a,2
    "3d"          # dec a
    "bd"          # cp l             carry: a carrier
    "e1"          # pop hl
    "fd5600"      # ld d,(iy+0)      the voice's level, as before
    "3002"        # jr nc,+2
    "167f"        # ld d,0x7F        silent, for a carrier
    "c310eb")     # jp WRITE


def apply(rom):
    assert rom.sound[CARRIERS:CARRIERS + 8] == bytes([1, 1, 1, 1, 2, 3, 3, 4])
    assert rom.sound[WRITE] == 0x3A and rom.sound[0xEAF3:0xEAF6] == bytes.fromhex("fd5600")
    rom.write_sound(FREE, CODE, expect=b"\xFF" * len(CODE), why="fm-reload-click: a voice's carriers loaded silent")
    rom.write_sound(TL_CALL, bytes([0xCD]) + FREE.to_bytes(2, "little"), expect=bytes.fromhex("cdf3ea"),
                    why="the voice loader's level write goes through fm-reload-click")
