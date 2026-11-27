NAME = "title-start-sound"
DESCRIPTION = "Title screen (home console): a sound effect when Start opens the menu"

# On the home console's title, pressing Start to open the menu plays a sound.
#
# Start reaches the game through the BIOS's PLAYER_START entry (0x9478: lea 0x100000,a6 ; jsr <title-menu's
# start_pressed> ; rts). The call now comes here first, and the sound plays only when the press opened title-menu's
# menu, that is when MENU_OPEN went from 0 to 1. A Start in the attract demo, one in the open menu, a player joining
# a game and a Start that ends the story cinema all stay quiet; menu sounds will be their own change. The arcade has
# no Start sound, because there Start begins the game at once.
PLAYER_START_CALL = 0x947E   # jsr <title-menu's start_pressed> (in the BIOS's PLAYER_START entry)
SYSTEM_MODE = 0x10FD82       # BIOS: 0 the home console
MENU_OPEN = 0x10E902         # title-menu's: the menu is open
QUEUE_SOUND = 0xA27A         # the game's sound queue (d0 = command)
START_SOUND = 0xC1           # Credit (docs/sfx_labels.csv)

def apply(rom):
    assert rom.u16(PLAYER_START_CALL) == 0x4EB9
    call = rom.u32(PLAYER_START_CALL + 2)
    code = rom.place_code("""
    move.b 0x%(menu_open)X,-(%%sp)      | before: the menu open
    jsr 0x%(call)X
    move.b (%%sp)+,%%d0
    tst.b 0x%(mode)X                    | home console only
    bne 9f
    tst.b %%d0                          | the menu just opened
    bne 9f
    tst.b 0x%(menu_open)X
    beq 9f
    movem.l %%d0-%%d7/%%a0-%%a6,-(%%sp)
    lea 0x100000,%%a6
    move.w #0x%(sound)X,%%d0
    jsr 0x%(queue)X
    movem.l (%%sp)+,%%d0-%%d7/%%a0-%%a6
9:  rts
""" % {"menu_open": MENU_OPEN, "call": call, "mode": SYSTEM_MODE, "sound": START_SOUND, "queue": QUEUE_SOUND},
        why="title: a sound for Start")
    rom.write(PLAYER_START_CALL + 2, code.to_bytes(4, "big"), expect=call.to_bytes(4, "big"),
              why="PLAYER_START: a sound for Start on the title")
