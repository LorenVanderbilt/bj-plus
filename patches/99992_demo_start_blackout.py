NAME = "demo-start-blackout"
DESCRIPTION = "Attract demo: Start goes black at once and the title appears whole (it was taken down a piece a frame)"

# Pressing Start during the attract demo turns the screen black in one frame, and the title appears whole.
#
# Start in the demo runs START_GAME, which on the home console takes the demo down and goes back to the title. The
# demo was taken down a piece per frame (the background, then the scenery, then the sprites, the HUD's frame last on
# black), which looked broken. screen-blackout covers the other screen changes but not this one. Now, when START_GAME
# is entered from the demo (DEMO_FLAG set), it waits for a vblank and calls screen-blackout's blackout, which makes
# every colour black and holds the palette loads that follow until the new screen is complete. The demo's other way
# out, when its time runs out, already went black at once.
#
# The hook replaces START_GAME's second instruction (HOOK, move.b #2,0x10FDAF), which the new code makes first.
# blackout's address is read from screen-blackout's code: its jump table's first entry, title_end, starts with
# jsr 0xE856 and then bsr blackout.
HOOK = 0x10CEE                 # move.b #2,0x10FDAF (8 bytes), in START_GAME (0x10CE8)
DEMO_FLAG = 0x1002C9           # nonzero while the attract demo runs (0x2C9(a6); START_GAME clears it next)
DEMO_IN = 0x106E0              # screen-blackout's hook here: jsr <its code + 48>
VBLANK_WAIT = 0xE856


def apply(rom):
    assert rom.data[HOOK:HOOK + 8] == bytes.fromhex("13FC00020010FDAF")
    assert rom.u16(DEMO_IN) == 0x4EB9
    table = rom.u32(DEMO_IN + 2) - 48
    assert rom.u16(table) == 0x6000
    title_end = table + 2 + int.from_bytes(rom.data[table + 2:table + 4], "big", signed=True)
    assert rom.u16(title_end) == 0x4EB9 and rom.u32(title_end + 2) == VBLANK_WAIT and rom.u16(title_end + 6) == 0x6100
    blackout = title_end + 8 + int.from_bytes(rom.data[title_end + 8:title_end + 10], "big", signed=True)
    code = rom.place_code("""
    move.b #2,0x10FDAF                  | (the instruction this replaces)
    tst.b 0x%(demo)X
    beq 1f
    jsr 0x%(wait)X                      | at a vblank: all of it at once
    jsr 0x%(blackout)X
1:  rts
""" % {"demo": DEMO_FLAG, "wait": VBLANK_WAIT, "blackout": blackout}, why="demo-start-blackout: black at once")
    rom.write(HOOK, b"\x4E\xB9" + code.to_bytes(4, "big") + b"\x4E\x71", expect=bytes.fromhex("13FC00020010FDAF"),
              why="START_GAME: from the demo, black at once")
