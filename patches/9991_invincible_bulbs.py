NAME = "invincible-bulbs"
DESCRIPTION = "Invincible (bamboo shoot): touching a flower bulb opens it, as an attack would (no attacking while invincible)"

# Touching a flower bulb while invincible now opens it.
#
# A bulb (object kinds BULBS, each one per thing it can hold) opens when its code finds bit 7 or 4 of its hit flags
# (+0x30) set by an attack. Powered up, in form 2, Blue can't attack, and touching an object only kills enemies:
# KILL, called for each object he touches, refuses every kind outside 0x100-0x1FF. So he ran straight through bulbs.
# KILL now first sets the attack's flag on a bulb he touches, so it opens as if hit, and then refuses it as before.
KILL = 0x42C72                 # move.w 0x2E(a0),d0 ; cmpi.w #0x110,d0 (a0 = the object touched)
BULBS = range(0x22C, 0x240)
HIT_FLAGS = 0x30


def apply(rom):
    assert rom.data[KILL:KILL + 8] == bytes.fromhex("3028002E0C400110")
    code = rom.place_code("""
    move.w 0x2E(%%a0),%%d0
    cmp.w #0x%(first)X,%%d0             | a flower bulb: hit, as by an attack
    bcs 1f
    cmp.w #0x%(end)X,%%d0
    bcc 1f
    bset #7,0x%(flags)X(%%a0)
1:  cmpi.w #0x110,%%d0                  | (as before)
    jmp 0x%(back)X
""" % {"first": BULBS[0], "end": BULBS[-1] + 1, "flags": HIT_FLAGS, "back": KILL + 8},
        why="invincible: touching a flower bulb opens it")
    rom.write(KILL, bytes.fromhex("4EF9") + code.to_bytes(4, "big") + bytes.fromhex("4E71"),
              expect=bytes.fromhex("3028002E0C400110"), why="the touch kill: flower bulbs open")
