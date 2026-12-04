NAME = "alpha-splash"
DESCRIPTION = "After the eyecatcher, Alpha Denshi's logo on a white screen"

# After the eyecatcher, a white screen shows Alpha Denshi's logo in the middle for HOLD frames, before the attract
# starts. It shows whenever the BIOS has just played its eyecatcher, however often that is. It fades in, in
# FADE_STEPS steps of FADE_FRAMES frames, in one of the styles below (STYLE), and out more quickly, everything at
# once in steps of OUT_FRAMES:
#   1. the whole screen comes up from black: the backdrop's white and the triangle's red rise from black together,
#      while the letters stay black throughout, and it all goes back down to black;
#   2. the white screen is there at once and the logo fades in on it: the letters darken from white to black and the
#      triangle reddens from white, then they fade back to white and it cuts to the title;
#   3. as 2, but the triangle comes first, its outline and its red, then after PAUSE_STEPS more steps the letters
#      ink in beside it. The triangle is the tiles in columns up to TRIANGLE_COLUMN; they're drawn in their own
#      palette (TRIANGLE_PALETTE, set up as the logo's) so they fade apart from the letters;
#   4. as 2, but the triangle's red comes first, alone, then after PAUSE_STEPS more steps all the black, the
#      triangle's outline and the letters, inks in together.
#
# The logo is the one on the title: 16 fix tiles in palette 8 (LOGO: column, row and tile, from the title's fix
# layer), white letters with a small red triangle. The tiles use two of the palette's colours, entry 11 for the white
# and entry 13 for the red, so the splash sets entry 11 to black, keeps the red, and makes the backdrop colour
# white, stepping them for the fades. The title loads palette 8 again when it comes up.
#
# The BIOS starts the attract through the game's USER entry with request 2, whose call to the attract (ATTRACT_CALL,
# jsr 0x10674) now comes here first. The attract's every pass comes this way, but the eyecatcher plays only before
# some: at power-on alone on the home console BIOSes we tried, before each pass on the arcade ones. The mode byte
# doesn't tell the two apart for certain (a cartridge can set it), so we look for what the eyecatcher leaves in video
# memory. It fills the first sprites' tiles with EYECATCHER_TILE (at EYECATCHER_VRAM), and the game's own attract
# leaves them 0. The splash clears them.
ATTRACT_CALL = 0x944E           # jsr 0x10674, in the USER entry's request 2 (the attract)
EYECATCHER_VRAM = (0x40, 0x80)  # the first tiles of sprites 1 and 2
EYECATCHER_TILE = 0x5FFF
HOLD = 50                      # frames at full brightness
FADE_STEPS, FADE_FRAMES = 8, 4
OUT_FRAMES = 4                  # frames a step of the fade out: everything at once, straight back to the start
END_FRAMES = 12                 # frames the screen stays plain after the fade out
TO_BLACK = True                 # then the white fades down to black (FADE_STEPS steps of DOWN_FRAMES): the title comes
DOWN_FRAMES = 2                 # up from black, so the splash ends as a scene does instead of cutting
SOUND = 0xC9                    # Ball Clang (docs/sfx_labels.csv), played as the fade in reaches SOUND_STEP
SOUND_STEP = "letters"          # the step of the fade in it plays at (0 = as it starts), or "letters": as the
                                # letters start to ink in (styles 3 and 4)
SOUND_PORT = 0x320000           # the sound CPU's command port, written directly: the game's sound queue is only sent
                                # from its main loop, which is held up until the splash ends
EXIT = "black"                  # "white": the logo fades out to white, then (TO_BLACK) the white to black;
                                # "black": the whole screen, logo and all, fades straight to black (OUT_FRAMES a step)
STYLE = 4
PAUSE_STEPS = 4                 # styles 3 and 4: steps between the first fade and the second
FRAME = 0x100206                # the game's frame counter, counted in the vblank
WATCHDOG = 0x300001
# The BIOS reads the inputs and the coins in SYSTEM_IO, which the game calls from its frame loop, or from the vblank
# when IO_IN_VBLANK is set. The frame loop is held up by the splash, so the splash calls it: without it, a coin put in
# during the splash wasn't counted.
SYSTEM_IO = 0xC0044A
IO_IN_VBLANK = 0x10F000
BLANK = 0x0520                  # a blank fix cell (palette 0)
LOGO_PALETTE = 8
TRIANGLE_PALETTE = 9            # free until the title loads its own
TRIANGLE_COLUMN = 18            # the triangle is in columns 16-18, the letters LPHA from 19
INK, RED = 11, 13               # the logo's colour entries in the palette
BLACK, LOGO_RED, WHITE = 0x0000, 0xCF00, 0x7FFF
BACKDROP = 0x401FFE
ROW_SHIFT = -8                  # the title has it at rows 22-24; here rows 14-16, the screen's middle
LOGO = ([(18, 22, 0xDC6)] + [(17 + i, 23, 0xDC7 + i) for i in range(7)] +
        [(16 + i, 24, 0xDD6 + i) for i in range(8)])
# Under the logo, "(c) 1990" inks in black once the logo is in (COPY_PAUSE steps after it, then FADE_STEPS steps).
# It's the title's own font, tile 0x500 plus the character, with the copyright sign at 0x7B as on the title. Its
# letters are shaded in entries 1-4 with an outline in entry 10, so in its own palette (COPY_PALETTE) the shades
# fade to black together while the outline stays the backdrop's colour, out of sight.
COPY_TEXT = "\x7B 1990"         # 0x7B: the title's copyright sign
COPY_AT = (17, 26)              # column, row on the title's layout: centred under the logo, a row below it
COPY_PALETTE = 10               # free until the title loads its own
COPY_SHADES, COPY_OUTLINE = (1, 2, 3, 4), 10
COPY_PAUSE = 2


def apply(rom):
    assert rom.u16(ATTRACT_CALL) == 0x4EB9 and rom.u32(ATTRACT_CALL + 2) == 0x10674
    text = [(COPY_AT[0] + i, COPY_AT[1], 0x500 + ord(ch)) for i, ch in enumerate(COPY_TEXT) if ch != " "]
    cells = "".join("    move.w #0x%X,0x3C0000\n    move.w #0x%X,0x3C0002\n"
                    % (0x7000 + col * 32 + row + ROW_SHIFT, COPY_PALETTE << 12 | tile) for col, row, tile in text)
    cells += "".join("    move.w #0x%X,0x3C0000\n    move.w #0x%X,0x3C0002\n"
                    % (0x7000 + col * 32 + row + ROW_SHIFT,
                       (TRIANGLE_PALETTE if col <= TRIANGLE_COLUMN else LOGO_PALETTE) << 12 | tile)
                    for col, row, tile in LOGO)
    clear = "".join("    move.w #0x%X,0x3C0000\n    move.w #0x%X,0x3C0002\n"
                    % (0x7000 + col * 32 + row + ROW_SHIFT, BLANK) for col, row, tile in LOGO + text)
    palette = 0x400000 + LOGO_PALETTE * 32
    triangle_palette = 0x400000 + TRIANGLE_PALETTE * 32
    from png_tiles import neo_to_rgb, rgb_to_neo
    black, white, red = (0, 0, 0), neo_to_rgb(WHITE), neo_to_rgb(LOGO_RED)
    full = (white, black, black, red)               # the backdrop, the triangle's outline, the letters, its red

    def fade(c0, c1):
        """The steps from colours c0 to c1, both included."""
        return [tuple(tuple(a + (b - a) * k // FADE_STEPS for a, b in zip(x, y)) for x, y in zip(c0, c1))
                for k in range(FADE_STEPS + 1)]
    if STYLE == 1:
        states = fade((black, black, black, black), full)
    elif STYLE == 2:
        states = fade((white, white, white, white), full)
    else:
        first = (white, black, white, red) if STYLE == 3 else (white, white, white, red)
        states = fade((white, white, white, white), first) + [first] * PAUSE_STEPS + fade(first, full)[1:]
    sound_step = FADE_STEPS + PAUSE_STEPS + 1 if SOUND_STEP == "letters" else SOUND_STEP
    states = [state + (state[0],) for state in states]      # the copyright's ink, the backdrop's until it comes in
    logo = full + (white,)
    full += (black,)
    states += [logo] * COPY_PAUSE + fade(logo, full)[1:]
    steps = [tuple(rgb_to_neo(c) for c in state) for state in states]
    end = (black,) * 5 if EXIT == "black" else states[0]
    out = [tuple(rgb_to_neo(c) for c in state) for state in fade(full, end)[1:]]
    end_frames = 0 if EXIT == "black" else END_FRAMES
    if EXIT == "white" and TO_BLACK and states[0][0] != black:
        down = [tuple(rgb_to_neo(c) for c in state)
                for state in fade(states[0], (black,) * 5)[1:]]
    else:
        down = []
    down_table = "".join("    .word 0x%X,0x%X,0x%X,0x%X,0x%X\n" % step for step in down) or "    .word 0\n"
    table = "".join("    .word 0x%X,0x%X,0x%X,0x%X,0x%X\n" % step for step in steps)
    out_table = "".join("    .word 0x%X,0x%X,0x%X,0x%X,0x%X\n" % step for step in out)
    copy_palette = 0x400000 + COPY_PALETTE * 32
    copy = "".join("    move.w 8(%%a0),0x%X\n" % (copy_palette + 2 * n) for n in COPY_SHADES)
    copy += "    move.w (%%a0),0x%X\n" % (copy_palette + 2 * COPY_OUTLINE)
    look = "".join("    move.w #0x%X,0x3C0000\n    nop\n    nop\n    move.w 0x3C0002,%%d0\n    cmp.w #0x%X,%%d0\n"
                   "    beq 1f\n    moveq #1,%%d1\n1:\n" % (at, EYECATCHER_TILE) for at in EYECATCHER_VRAM)
    forget = "".join("    move.w #0x%X,0x3C0000\n    move.w #0,0x3C0002\n" % at for at in EYECATCHER_VRAM)
    code = rom.place_code("""
| request 2, before the attract: the splash, if the eyecatcher has just played
    movem.l %%d0-%%d7/%%a0-%%a6,-(%%sp)
    move.w %%sr,-(%%sp)                 | (no interrupts: they move the video memory address)
    or.w #0x0700,%%sr
    moveq #0,%%d1
%(look)s    move.w (%%sp)+,%%sr
    tst.w %%d1
    bne 9f
%(forget)s    move.w #1,0x3C0004                  | every sprite hidden (height 0)
    move.w #0x8200,0x3C0000
    move.w #381,%%d0
1:  move.w #0,0x3C0002
    dbf %%d0,1b
    move.w #0x7000,0x3C0000             | the fix layer cleared
    move.w #40*32-1,%%d0
2:  move.w #0x%(blank)X,0x3C0002
    dbf %%d0,2b
    lea fade(%%pc),%%a0                 | the start's colours, then the logo drawn
    bsr colours
%(cells)s    moveq #%(steps)d-1,%%d6             | in: a step every FADE_FRAMES
5:  moveq #%(fade_frames)d,%%d7
    bsr wait
    lea 10(%%a0),%%a0
    bsr colours
    cmp.w #%(steps)d-%(sound_step)d,%%d6     | the chime
    bne 4f
    move.b #0x%(sound)X,0x%(port)X
4:  dbf %%d6,5b
    move.w #%(hold)d,%%d7                | held
    bsr wait
    lea fade_out(%%pc),%%a0             | out: everything at once, a step every OUT_FRAMES
    moveq #%(out_steps)d-1,%%d6
6:  bsr colours
    moveq #%(out_frames)d,%%d7
    bsr wait
    lea 10(%%a0),%%a0
    dbf %%d6,6b
    moveq #%(end_frames)d,%%d7          | the plain screen held a moment
    beq 7f
    bsr wait
7:
    lea fade_down(%%pc),%%a0            | then down to black, if TO_BLACK
    moveq #%(down_steps)d-1,%%d6
    bmi 7f
8:  bsr colours
    moveq #%(down_frames)d,%%d7
    bsr wait
    lea 10(%%a0),%%a0
    dbf %%d6,8b
7:
%(clear)s    move.w #0,0x%(backdrop)X
9:  movem.l (%%sp)+,%%d0-%%d7/%%a0-%%a6
    jmp 0x10674
| d7 frames waited, the watchdog kicked meanwhile
wait:
    subq.w #1,%%d7
1:  move.w 0x%(frame)X,%%d0
2:  move.b %%d0,0x%(watchdog)X
    cmp.w 0x%(frame)X,%%d0
    beq 2b
    tst.b 0x%(io_in_vblank)X            | the BIOS's once-a-frame call (coins, Start), as the frame loop makes it
    bne 3f
    movem.l %%d0-%%d7/%%a0-%%a6,-(%%sp)
    jsr 0x%(system_io)X
    movem.l (%%sp)+,%%d0-%%d7/%%a0-%%a6
3:  dbf %%d7,1b
    rts
| the backdrop, the triangle's outline, the letters, the triangle's red and the copyright from the step at a0
colours:
    move.w (%%a0),0x%(backdrop)X
    move.w 2(%%a0),0x%(tri_ink)X
    move.w 4(%%a0),0x%(ink)X
    move.w 6(%%a0),0x%(tri_red)X
%(copy)s    rts
fade:
%(table)sfade_out:
%(out_table)sfade_down:
%(down_table)s""" % {"look": look, "forget": forget, "blank": BLANK, "black": BLACK, "ink": palette + 2 * INK,
       "red": LOGO_RED, "red_at": palette + 2 * RED,
       "tri_ink": triangle_palette + 2 * INK, "tri_red": triangle_palette + 2 * RED, "white": WHITE,
       "backdrop": BACKDROP, "cells": cells, "clear": clear, "hold": HOLD, "steps": len(steps) - 1,
       "out_steps": len(out), "out_frames": OUT_FRAMES, "end_frames": end_frames,
       "down_steps": len(down), "down_frames": DOWN_FRAMES, "sound": SOUND, "sound_step": sound_step,
       "port": SOUND_PORT, "copy": copy, "down_table": down_table,
       "out_table": out_table, "fade_frames": FADE_FRAMES, "table": table,
       "frame": FRAME, "watchdog": WATCHDOG, "io_in_vblank": IO_IN_VBLANK,
       "system_io": SYSTEM_IO},
        why="alpha-splash: Alpha Denshi's logo after the eyecatcher")
    rom.write(ATTRACT_CALL + 2, code.to_bytes(4, "big"), expect=(0x10674).to_bytes(4, "big"),
              why="the attract's start: the splash first")
