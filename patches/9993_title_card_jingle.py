NAME = "title-card-jingle"
DESCRIPTION = "Stage title card: its jingle plays to the end (snare roll and all) before the stage music; a button press stops it and the iris opens with the stage music"

# The stage title card's jingle now plays to the end of its snare roll before the stage music starts.
#
# A stage starts with its title card and jingle (track 0x22, queued as the card appears). The jingle reaches the end
# of its snare roll after about 185 frames and has rung out by about 205. The original card held for 189 frames before
# the stage music cut in. stage-wipe held it for TITLE_HOLD frames (105) and started the stage music as its iris
# ended, about 169 frames after the jingle began, in the middle of the roll.
#
# Now the card is held for HOLD_FRAMES, so the iris opens with the snare roll and ends on its last hit, when the stage
# music starts as before. The level builds in the 30 or so frames between, with the card's text on black. The jingle
# may overlap the iris but never the stage's play.
#
# A button press still ends the card at once, and now it also stops the jingle with PLAY_MUSIC and 0xFFFF, the way
# the game stops music. The level builds under the card's text as always, and the stage music starts with the iris
# instead of at its end. SKIPPED records the press. It's checked as play starts, at STARTS, stage-wipe's start, which
# still sees its own MUSIC_DUE first.
HOLD = 0x13A98                 # move.w #frames,d7 ; the card's hold (stage-wipe: 105)
ROLL = 162                     # frames from the jingle's start to its snare roll (in the game: a hit at 150-155, a
                               # gap, the roll 162-188, a last hit ringing out to ~194)
TO_IRIS = 157 - 128            # frames from the card's end to the iris's start, measured (options_level: jingle at 528,
                               # the iris from 685 to 720 with the card held 128)
LEAD = 6                       # frames the iris starts before the roll; its 30
                               # frames end late in the roll's last hit (~191), when the stage music starts
HOLD_FRAMES = ROLL - LEAD - TO_IRIS   # 127
BUTTON_END = 0x13B1C           # jsr <the card's end>, after a button press (the timed-out end is at 0x13AFA)
STARTS = 0x11552               # jsr <stage-wipe's start>: play starts after the title card (0x11618: after a death)
PLAY_MUSIC = 0x152FE           # d0 = track, 0xFFFF stops the music
STAGE_MUSIC = 0x151CE          # stops the sound and starts the stage's music
MUSIC_DUE = 0x10EA66           # stage-wipe's: the stage music still to start
SKIPPED = 0x10EA67             # spare RAM (a byte): the card was ended with a button


def apply(rom):
    assert rom.u16(HOLD) == 0x3E3C
    old_hold = rom.u16(HOLD + 2)
    assert rom.u16(BUTTON_END) == 0x4EB9 and rom.u16(STARTS) == 0x4EB9
    card_end, start = rom.u32(BUTTON_END + 2), rom.u32(STARTS + 2)
    code = rom.place_code("""
    bra.w pressed                       | (+0)
| play starts after the title card: after a press, the stage music now, with the iris
started:
    jsr 0x%(start)X
    tst.b 0x%(skipped)X
    beq 9f
    clr.b 0x%(skipped)X
    tst.b 0x%(due)X
    beq 9f
    clr.b 0x%(due)X
    movem.l %%d0-%%d7/%%a0-%%a6,-(%%sp)
    lea 0x100000,%%a6
    jsr 0x%(stage_music)X
    movem.l (%%sp)+,%%d0-%%d7/%%a0-%%a6
9:  rts
| a button ended the title card: the jingle stops
pressed:
    movem.l %%d0-%%d7/%%a0-%%a6,-(%%sp)
    lea 0x100000,%%a6
    move.w #0xFFFF,%%d0
    jsr 0x%(play)X
    st 0x%(skipped)X
    movem.l (%%sp)+,%%d0-%%d7/%%a0-%%a6
    jmp 0x%(card_end)X
""" % {"start": start, "skipped": SKIPPED, "due": MUSIC_DUE, "stage_music": STAGE_MUSIC, "play": PLAY_MUSIC,
       "card_end": card_end}, why="title card: the jingle to its end, or stopped by a press")
    rom.write(HOLD + 2, HOLD_FRAMES.to_bytes(2, "big"), expect=old_hold.to_bytes(2, "big"),
              why="title card: held %d frames, so its jingle rings out by the iris's end" % HOLD_FRAMES)
    rom.write(BUTTON_END + 2, code.to_bytes(4, "big"), expect=card_end.to_bytes(4, "big"),
              why="title card ended by a button: the jingle stops")
    rom.write(STARTS + 2, (code + 4).to_bytes(4, "big"), expect=start.to_bytes(4, "big"),
              why="play starts after the title card: after a press, the stage music with the iris")
