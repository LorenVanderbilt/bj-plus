NAME = "jerk-centred"
DESCRIPTION = "Continue screen: the princess's YOU JERK centred in her speech bubble"

# The princess's line when the player doesn't continue is centred in her speech bubble.
#
# Her lines all start at the bubble's top left, which suits the longer ones. The text area is 12 columns wide from
# column 22 and 4 rows tall from row 4. YOU JERK is one line of 8 letters, so it now starts at AT. The Japanese line
# in the same place (REGION is 0) starts where it did.
START_CALL = 0x348CA           # jsr 0x2152C: starts typing the text at A0 at the fix address D0 (0x72C4)
START_TEXT = 0x2152C
REGION = 0x10FD83              # BIOS: 0 = Japan
AT = 0x7000 + 24 * 32 + 5      # column 24, row 5


def apply(rom):
    code = rom.place_code("""
    tst.b 0x%(region)X
    beq 1f
    move.w #0x%(at)X,%%d0
1:  jmp 0x%(start)X
""" % {"region": REGION, "at": AT, "start": START_TEXT}, why="jerk-centred: where the line starts")
    rom.write(START_CALL, b"\x4E\xB9" + code.to_bytes(4, "big"), expect=b"\x4E\xB9" + START_TEXT.to_bytes(4, "big"),
              why="jerk-centred: the line's start")
