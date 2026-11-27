NAME = "drown-in-front"
DESCRIPTION = "Drowning: the hero sinks into the water in front of it (the water line swallows him) instead of behind the waterfall; lava swallows him too"

# When the hero falls into a water pit (for example the first gap in Jungle 1, a waterfall), the game hides the hero
# object and spawns a sinking hero (object 0x3DE90, whose sprite y drops 1 px every 2 frames) and a splash (0x3DEC4).
# Both get slots in the "behind" draw group. The game draws objects in two groups, each a run of the object list at
# 0x100500 with a descriptor (list start and end offsets, first sprite, sprite limit, sprites used): 0x1002E0 is the
# front group (sprites from 133: enemies, items and so on) and 0x1002F0 the behind group (sprites 45-99). The level's
# front layer (ground, cliffs and the waterfall, as full-height sprite strips from the sprite in word 0x100246, 100
# here) sits between them, so the whole sink happened behind the water, and the game's splash was hidden too.
#
# Now, after the frame's objects are drawn (the gameplay loop's jsr 0xA3A0 at 0x1180A, the behind group), the sinking
# hero and the splash are drawn again with the game's drawing routine, after the front group's sprites and so in
# front of the front layer. Then "cover" sprites go over the sinking hero: copies of the front layer's strips across
# his width, from a water line down. They're whole tile rows of the strip, so they sit exactly on the layer's own
# pixels, animation attributes and all. The cover is invisible, the same water over the same water, except that it
# hides the hero below the line. The line is WATER_LINE px below where the sinking hero's sprites started (kept per
# sinking object while it lasts), rounded down to the strip's tile row. The front group's sprites-used count is
# raised past ours, so its next frame hides them.
#
# Touching lava is instant death: a burn hop (state 3), then state 33, in which the ordinary hero object hops up and
# falls off the bottom of the screen. It's in the front group, so in front of the lava. Hooks in the drawing loop
# note which sprites a hero in state 33 got this frame (GROUP_START, each group's first sprite, and OBJECT_DONE,
# after each object), and the same cover goes over them from LAVA_LINE px below where he was when the state began,
# so the lava surface swallows him.
#
# Beside a wall or cliff in the same layer as the liquid, the cover copies it too, so below the line the wall is drawn
# over him as the liquid is (the big art is wider than the original and hung over it). (Until 2026-11-24 the cover
# left the wall out and he was pushed sideways off it instead - unnatural, and turned round he was pulled into the
# cliff; the push's code is still there, unreached. Geysers keep the liquid-only cover.) Above the line, up to
# ABOVE_ROWS rows from his top, the cover copies only solid ground (collision not 0 nor a liquid's), so a wall or
# block beside him is drawn over the part of him that overhangs it (the user, 2026-11-26).
#
# In Mechanical City the acid in front of a shaft or pillar going down into it is drawn as objects; the layer's
# tiles there are the shaft's, which the cover would copy over the acid. Below the line a shaft's tile (palette
# SHAFT_PALETTE) is drawn as the acid's tile two columns along at the same height instead (the acid's tiles repeat
# every two columns). (Copying the acid objects themselves needed a search of the sprites each frame: too slow,
# and it lost them as they were renumbered.)

DRAW_BEHIND_CALL = 0x1180A   # jsr 0xA3A0 - the behind group (after the front group, 0x11804)
DRAW_BEHIND = 0xA3A0
DROWN_CODE = 0x3DE90         # the sinking hero
SPLASH_CODE = 0x3DEC4
GEYSER_CODE = 0x300FA        # Empire Marsh 1's geysers (their platforms are 0x30090): drawn in front of the water,
GEYSER_ROWS = 1              # ... which is drawn again over them from this many tile rows below its surface,
GEYSER_COVER_ROWS = 2        # ... this many rows (their column stretched down to a row past the line)
STALK_SHOWS = 46             # ... and only once its stalk shows (its top this far above the line: not just the dome)
BUBBLE_UP = 12               # geyser-foam's bubbles are drawn this many px above that line (straddling it); only
                             # their first two columns (a 48 px picture; the geyser's stalk is 32 px)
POOL_DOWN = 12               # px the sinking hero and splash are drawn lower in a flat pool (after the cover)
SPLASH_UP = 10               # ... the splash that much less (2 px lower in all)
WATER_LINE = 40              # px below the sinking hero's first sprite y
COVER_ROWS = 8               # tile rows of cover under the line (128 px: to the screen's bottom from a line as high
                             # as y 96 - at 5 (80 px) a hero sinking off the bottom showed below it, in lava)
LAVA_LINE = 40               # the same for a hero burning in lava (state 33): px below his first y in that state
FRAME = 0x100207
RAM = 0x10EB80               # +0 2 entries (object offset word, first y word), +8 a byte: entries seen this frame,
                             # +10 / +12 words: cover's arguments, +14 word: the drawing loop's next sprite,
                             # (+16 / +22: unused - the lava records moved to LAVA1 / LAVA2),
                             # +24 / +26 words and +28 4 bytes: cover's workspace (the liquid's palettes), +34..+45
                             # more of it: the entry (x2), each entry's sideways shift (+36 / +38), the liquid's
                             # ends (+40 / +42), the hero's first sprite (+44), +48 / +52 the sinking hero and his
                             # first sprite, +56 up to 4 x (object long, draw byte, pad) hidden from the behind group,
                             # +108 / +110 each entry's shift target (0x8000 = not worked out yet), +112 the geyser being covered, +116 a byte:
                             # the drawing's round (0: sinking heroes and splashes, then their covers; else geysers)
# Player 1 / 2 burning in lava: first sprite, end sprite (words), drawn this frame (byte). (They were RAM+16 /
# RAM+22, where player 2's flag shared a byte with the cover's workspace RAM+26: a cover over player 1 then
# looked like player 2 burning too, and a second cover over junk sprites took a whole frame - the game ran at
# half speed and the screen broke up.)
LAVA1, LAVA2 = RAM + 96, RAM + 102
BURNING = RAM + 16           # a byte: a hero burning in lava / sinking in acid this frame (worked out per group)
APPLIED = RAM + 118           # 2 bytes, per entry: a burning hero's shift added as he was drawn (see shift_now)
STRIPS = 0x10ED00             # 64 x 8 bytes: the front layer's strips, read once a frame for the cover (see strips)
FULL = 0x10EF60              # up to 24 x (sprite, y, x) words, then -1: the full-height strips among them (see strips)
HERO_TOP = 0x10EFFE           # a word: the covered hero's top (y) this cover
ABOVE = 0x10D5B8              # a word: rows of this strip's cover still above the line
ABOVE_ROWS = 4               # at most this many rows above the line
ACID_AREAS = (0x11, 0x12, 0x1C)   # Mechanical City's areas with acid pits (AREA, 0x103005) ...
ACID_PALETTE = 0x98          # ... the acid's palette in them, and a shaft's going down into it: below the line
PISTON_PALETTE = 0x8E        # Mechanical City's pistons' bodies (the layer's tiles; their heads are objects)
SHAFT_PALETTE = 0xB5         # the cover draws the acid two columns along instead (see pass 2)
NB_SPR, NB_Y = 0x10EFF4, 0x10EFF6   # words: that strip (0: none, -1: not looked for yet) and its y
HIDE = 0x10EF00              # up to 16 x (object long, draw byte, pad): objects hidden from the behind group's drawing
GROUP_START = 0xA3BC         # lea 0x3C0002,a2 - the drawing loop, starting a group (d1 = its first sprite)
OBJECT_DONE = 0xA3FE         # move.w 656(a6),d0 ; dbf d0,0xA3D8 - the drawing loop, after each object


def apply(rom):
    src = r"""
post:
    movem.l %d0-%d1/%a0-%a2,-(%sp)   | the game's own copies of the sinking hero and splash (the behind group) are
    lea 0x100000,%a6                 | skipped - only ours, in front, are drawn: their draw byte +0x28 cleared
    lea HIDE,%a2                     | for the behind group's drawing and put back after (up to 16 objects)
    move.w 0x2F0(%a6),%d1
14: cmp.w 0x2F2(%a6),%d1
    bhi 16f
    lea 0x500(%a6),%a0
    move.w (%a0,%d1.w),%d0
    lea (%a6,%d0.w),%a0
    tst.b 0x28(%a0)
    beq 15f
    move.l 4(%a0),%d0
    cmp.l #DROWN_CODE,%d0
    beq 17f
    cmp.l #GEYSER_CODE,%d0
    beq 17f
    cmp.l #FOAM_CODE,%d0
    beq 17f
    cmp.l #SPLASH_CODE,%d0
    bne 15f
17: lea HIDE+96,%a1
    cmp.l %a1,%a2
    bcc 15f
    move.l %a0,(%a2)+
    move.b 0x28(%a0),(%a2)+
    addq.l #1,%a2
    clr.b 0x28(%a0)
15: addq.w #2,%d1
    bra 14b
16: clr.l (%a2)
    movem.l (%sp)+,%d0-%d1/%a0-%a2
    jsr DRAW_BEHIND
    tst.l HIDE                       | nothing sinking and no hero burning in lava this frame: nothing to do
    bne 22f
    tst.b LAVA1+4
    bne 22f
    tst.b LAVA2+4
    bne 22f
    clr.l RAM                        | (nothing sinking: forget the sinking objects' entries and shifts - kept
    clr.l RAM+4                      | until the next one, a new sinking in the same object slot took the old
    clr.l RAM+36                     | one's first y, and its line, from an earlier drowning)
    clr.w APPLIED
    move.l #0x80008000,RAM+108
    rts
22: movem.l %d0-%d7/%a0-%a6,-(%sp)
    lea 0x100000,%a6
    clr.b RAM+94                     | the strips table: not read yet this frame
    lea HIDE,%a2                     | their draw bytes back
18: move.l (%a2)+,%d0
    beq 19f
    move.l %d0,%a0
    move.b (%a2),0x28(%a0)
    addq.l #2,%a2
    lea HIDE+96,%a1
    cmp.l %a1,%a2
    bcs 18b
19:
    clr.b RAM+8
    clr.b RAM+116                    | the sinking heroes and splashes first; the geysers on a second round
    clr.l RAM+48
    clr.l RAM+84
    move.w 0x2E8(%a6),%d1            | the next free sprite after the front group
    move.w 0x2E6(%a6),0x296(%a6)     | its sprite limit, for the drawing routine
    move.w 0x2F0(%a6),%d7            | the behind group's list entries
1:  cmp.w 0x2F2(%a6),%d7
    bhi 9f
    lea 0x500(%a6),%a0
    move.w (%a0,%d7.w),%d3
    lea (%a6,%d3.w),%a0
    tst.b 0x28(%a0)                  | not drawn
    beq 8f
    move.l 4(%a0),%d0
    cmp.l #GEYSER_CODE,%d0
    bne 5f
    tst.b RAM+116
    bne 2f
    bra 8f
5:  tst.b RAM+116
    bne 8f
    cmp.l #DROWN_CODE,%d0
    beq 2f
    cmp.l #SPLASH_CODE,%d0
    bne 8f
2:  move.w %d1,%d0                   | room for it and a cover?
    add.w #16,%d0
    cmp.w 0x2E6(%a6),%d0
    bcc 9f
    move.w %d7,-(%sp)
    move.l %a0,-(%sp)
    move.w %d1,-(%sp)
    bsr draw_obj
    move.w (%sp)+,%d6                | d6..d1-1: its sprites
    move.l (%sp)+,%a0
    cmp.l #GEYSER_CODE,4(%a0)
    bne 4f
    bsr geyser_cover                 | a geyser: the water over its foot
    bra 7f
4:  cmp.l #DROWN_CODE,4(%a0)
    bne 3f
    move.l %a0,RAM+48                | the sinking hero: covered below (after the splash is drawn too)
    move.w %d6,RAM+52
    bra 7f
3:  move.l %a0,RAM+84                | the splash: its sprites noted
    move.w %d6,RAM+88
    move.w %d1,RAM+90
7:  move.w (%sp)+,%d7
8:  addq.w #2,%d7
    bra 1b
9:  tst.b RAM+116
    bne 30f
    tst.l RAM+48                     | the cover over the sinking hero and the splash (their sprites, from his first)
    beq 10f
    move.l RAM+48,%a0
    move.w RAM+52,%d6
    move.w %d1,RAM+10
    move.w #WATER_LINE,RAM+12
    move.w RAM+10,-(%sp)             | where his and the splash's sprites end
    bsr cover
    move.w (%sp)+,%d3
    tst.b RAM+46
    bne 21f
    move.l RAM+84,%d0                | a waterfall (or lava pool ...): the splash drawn again, on top of the cover
    beq 12f
    move.l %d0,%a0
    move.w %d1,%d0
    add.w #8,%d0
    cmp.w 0x2E6(%a6),%d0
    bcc 12f
    bsr draw_obj
    bra 12f
21: move.w RAM+52,%d2                | a pool: he and the splash drawn POOL_DOWN px lower (he starts partly in the
    move.w #POOL_DOWN<<7,%a1         | water), the splash SPLASH_UP px less so its crown stays above the surface
    bsr shift_spr
    tst.l RAM+84                     | only if the splash was drawn this frame
    beq 12f
    move.w RAM+88,%d2
    move.w RAM+90,%d3
    move.w #-(SPLASH_UP<<7),%a1
    bsr shift_spr
12: clr.l RAM+48
    clr.l RAM+84
10: lea LAVA1,%a1                   | a hero burning in lava (state 33), drawn this frame: the lava's cover
    lea 0x104000,%a0
    moveq #1,%d7
20: tst.b 4(%a1)                   | this player's hero drawn burning this frame?
    beq 21f
    clr.b 4(%a1)
    tst.w 8(%a0)                     | (sinking in acid his object is frame 0, nothing - the sinking copy is
    beq 21f                          | covered as in water; covering it too made the frame too long)
    move.w %d1,%d0
    add.w #8,%d0
    cmp.w 0x2E6(%a6),%d0
    bcc 21f
    movem.l %d7/%a0-%a1,-(%sp)
    move.w (%a1),%d6
    move.w 2(%a1),RAM+10
    move.w #LAVA_LINE,RAM+12
    bsr cover
    movem.l (%sp)+,%d7/%a0-%a1
21: lea 6(%a1),%a1
    lea 0x80(%a0),%a0
    dbf %d7,20b
    st RAM+116                       | the geysers after those covers: a hero sinking beside one goes into the water
    move.w 0x2F0(%a6),%d7            | behind it, and his cover's surface rows don't cut across its stalk
    bra 1b
30: move.w 0x2F0(%a6),%d7            | last, the geysers' foam (geyser-foam) - over their covers
31: cmp.w 0x2F2(%a6),%d7
    bhi 39f
    lea 0x500(%a6),%a0
    move.w (%a0,%d7.w),%d3
    lea (%a6,%d3.w),%a0
    tst.b 0x28(%a0)
    beq 38f
    cmp.l #FOAM_CODE,4(%a0)
    bne 38f
    move.w %d1,%d0
    add.w #8,%d0
    cmp.w 0x2E6(%a6),%d0
    bcc 39f
    move.l 0x70(%a0),%a1             | (only with its geyser's line known, and its stalk showing: its top at
    move.w 0x7C(%a1),%d0             | least STALK_SHOWS px above the line)
    bmi 38f
    sub.w 0x7E(%a1),%d0
    and.w #511,%d0
    cmp.w #STALK_SHOWS,%d0
    bcs 38f
    move.w %d7,-(%sp)
    move.w %d1,-(%sp)
    move.l %a0,-(%sp)
    bsr draw_obj
    move.l (%sp)+,%a0
    move.w (%sp)+,%d2                | d2..d1-1: its sprites - on its geyser's line (BUBBLE_UP px above it)
    move.l 0x70(%a0),%a1
    move.w 0x7C(%a1),%d3
    bmi 37f                          | no line this frame
    sub.w #BUBBLE_UP,%d3
    neg.w %d3
    add.w #496,%d3
    and.w #511,%d3
    lsl.w #7,%d3                     | the y field
    move.w %d2,%d5                   | its first sprite: the 1st and 4th columns are hidden
36: cmp.w %d1,%d2
    bcc 37f
    move.w %d2,%d4                   | its 3rd column: a blank tile - the first two cover the stalk
    sub.w %d5,%d4
    cmp.w #2,%d4
    bne 33f
    move.w %d2,%d0
    lsl.w #6,%d0
    move.w %d0,0x3C0000
    move.w #BLANK_TILE,0x3C0002
33: move.w %d2,%d0
    add.w #0x8200,%d0
    bsr vread
    btst #6,%d0
    bne 35f
    and.w #0x7F,%d0
    or.w %d3,%d0
    move.w %d2,%d4
    add.w #0x8200,%d4
    move.w %d4,0x3C0000
    move.w %d0,0x3C0002
35: addq.w #1,%d2
    bra 36b
37: move.w (%sp)+,%d7
38: addq.w #2,%d7
    bra 31b
39: move.w %d1,0x2E8(%a6)            | the front group hides them next frame unless drawn again
    lea RAM,%a0                      | forget sinking objects that are gone
    btst #0,RAM+8
    bne 3f
    clr.l (%a0)
    clr.w RAM+36
3:  btst #1,RAM+8
    bne 4f
    clr.l 4(%a0)
    clr.w RAM+38
4:  movem.l (%sp)+,%d0-%d7/%a0-%a6
    rts

| the drawing loop, at the start of each group (in place of `lea 0x3C0002,a2` at 0xA3BC): d1 = its first sprite
grp_start:
    move.w %d1,RAM+14
    move.l %d0,-(%sp)                | (d0: the group's end, still the loop's)
    clr.b BURNING                    | a hero burning in lava / sinking in acid (state 33 / 37) this frame? The
    btst #0,0x6808(%a6)              | per-object hook only does its noting then (it runs for every object drawn,
    beq 1f                           | and busy screens slowed down)
    move.b 0x4068(%a6),%d0
    cmp.b #33,%d0
    beq 3f
    cmp.b #37,%d0
    beq 3f
1:  btst #1,0x6808(%a6)
    beq 2f
    move.b 0x40E8(%a6),%d0
    cmp.b #33,%d0
    beq 3f
    cmp.b #37,%d0
    bne 2f
3:  st BURNING
2:  move.l (%sp)+,%d0
    lea 0x3C0002,%a2
    rts

| the drawing loop, after each object (0xA3FE, in place of `move.w 656(a6),d0 ; dbf d0,0xA3D8`): d1 = the next
| free sprite. A hero in state 33 (burning in lava) has its sprites noted: RAM+14 (where it started) to d1.
after_obj:
    tst.b BURNING                    | fast path: nobody burning - straight on (the loop's own count, as its
    bne 7f                           | `dbf d0,0xA3D8`)
    move.w 656(%a6),%d0
    subq.w #1,%d0
    bcs 8f
    jmp 0xA3D8
8:  jmp 0xA406
7:  cmp.w #0x4000,-2(%a4)            | not a hero - just note where the next object's sprites start
    beq 4f
    cmp.w #0x4080,-2(%a4)
    beq 4f
    move.w %d1,RAM+14
    move.w 656(%a6),%d0
    dbf %d0,3f
    jmp 0xA406
4:  movem.l %d0/%a0-%a1,-(%sp)
    move.w -2(%a4),%d0
    lea LAVA1,%a1
    cmp.w #0x4000,%d0
    bne 5f
    btst #0,0x6808(%a6)              | (only a player in the game: with player 2 out, slot 0x4080 can be another
    beq 2f                           | object - one with 33 at +0x68 made a cover over junk sprites, which took a
    bra 1f                           | whole frame)
5:  lea LAVA2,%a1
    cmp.w #0x4080,%d0
    bne 2f
    btst #1,0x6808(%a6)
    beq 2f
1:  lea (%a6,%d0.w),%a0
    cmp.b #33,0x68(%a0)              | 33: burning in lava; 37: sinking in acid - the same cover
    beq 6f
    cmp.b #37,0x68(%a0)
    bne 2f
6:
    move.w RAM+14,(%a1)
    move.w %d1,2(%a1)
    move.b #1,4(%a1)                 | drawn this frame: post uses it and clears it
    bsr shift_now
2:  move.w %d1,RAM+14
    movem.l (%sp)+,%d0/%a0-%a1
    move.w 656(%a6),%d0
    dbf %d0,3f
    jmp 0xA406
3:  jmp 0xA3D8

| d0 = a burning hero (object offset), his sprites RAM+14..d1-1 just drawn: his entry's sideways shift (see the
| cover, 53) added to their x now, while the screen isn't being drawn - the cover's passes come partway down the
| screen, and a shift written then moved only what was below that line (his top drawn apart from the rest). The
| entry is marked (APPLIED) so the cover doesn't move him again.
shift_now:
    movem.l %d0/%d2-%d4/%a1,-(%sp)
    lea RAM,%a1
    moveq #0,%d4
    cmp.w (%a1),%d0
    beq 1f
    moveq #1,%d4
    cmp.w 4(%a1),%d0
    bne 9f
1:  lea APPLIED,%a1
    st (%a1,%d4.w)
    add.w %d4,%d4
    lea RAM+36,%a1
    move.w (%a1,%d4.w),%d2
    beq 9f
    move.w %sr,-(%sp)
    or.w #0x0700,%sr
    move.w RAM+14,%d3
2:  cmp.w %d1,%d3
    bcc 8f
    move.w %d3,%d0
    add.w #0x8200,%d0
    bsr vread
    btst #6,%d0                      | chained sprites follow their first
    bne 3f
    move.w %d3,%d0
    add.w #0x8400,%d0
    bsr vread
    lsr.w #7,%d0
    add.w %d2,%d0
    and.w #511,%d0
    lsl.w #7,%d0
    move.w %d3,%d4
    add.w #0x8400,%d4
    move.w %d4,0x3C0000
    move.w %d0,0x3C0002
3:  addq.w #1,%d3
    bra 2b
8:  move.w (%sp)+,%sr
9:  movem.l (%sp)+,%d0/%d2-%d4/%a1
    rts

| a0 = object, d1 = first sprite: the game's drawing routine (as its loop at 0xA3D8 calls it) -> d1 = next free
draw_obj:
    lea 0x3C0002,%a2
    move.w #1,2(%a2)
    lea 0x60772,%a3
    move.b 0x28(%a0),%d2
    pea 9f
    addq.b #2,%d2
    bcc 1f
    bne 2f
    jmp 0xB244
1:  jmp 0xA426
2:  jmp 0xB0A0
9:  rts

| sprites d2..d3-1 moved down by a1 (a y-field amount: px << 7); chained sprites follow their first
shift_spr:
    cmp.w %d3,%d2
    bcc 2f
    move.w %d2,%d0
    add.w #0x8200,%d0
    bsr vread
    btst #6,%d0
    bne 1f
    sub.w %a1,%d0
    move.w %d2,%d4
    add.w #0x8200,%d4
    move.w %d4,0x3C0000
    move.w %d0,0x3C0002
1:  addq.w #1,%d2
    bra shift_spr
2:  rts

| the front layer's strips (sprite word 0x246 up to the front group's first sprite, at most 64), read once a
| frame for the cover's passes - reading them in every pass took too long in busy levels (the game lost frames
| and the screen broke up): STRIPS + 8 * n = the strip's chain-head SCB3 word (a4), y (d6), x (d7). The full-height
| ones (the layer's columns; the rest are empty) are also listed at FULL: the geyser's passes walk only those
strips:
    tst.b RAM+94                     | already read this frame - by another geyser or the cover
    bne 10f
    st RAM+94
    movem.l %d0-%d2/%d6-%d7/%a0-%a1/%a4,-(%sp)
    lea STRIPS,%a0
    lea FULL,%a1
    move.w 0x246(%a6),%d2
    moveq #0,%d6
    moveq #0,%d7
    move.w %d7,%a4
1:  cmp.w 0x2E4(%a6),%d2
    bcc 9f
    cmp.l #STRIPS+8*64,%a0
    bcc 9f
    move.w %d2,%d0
    add.w #0x8200,%d0
    bsr vread
    btst #6,%d0
    bne 2f
    move.w %d0,%a4                   | a chain's first sprite: its y, size, x
    lsr.w #7,%d0
    neg.w %d0
    add.w #496,%d0
    and.w #511,%d0
    move.w %d0,%d6
    move.w %d2,%d0
    add.w #0x8400,%d0
    bsr vread
    lsr.w #7,%d0
    move.w %d0,%d7
    bra 3f
2:  add.w #16,%d7
    and.w #511,%d7
3:  move.w %a4,(%a0)+
    move.w %d6,(%a0)+
    move.w %d7,(%a0)+
    addq.l #2,%a0
    move.w %a4,%d0
    and.w #63,%d0
    cmp.w #32,%d0
    bcs 4f
    cmp.l #FULL+6*24,%a1
    bcc 4f
    move.w %d2,(%a1)+
    move.w %d6,(%a1)+
    move.w %d7,(%a1)+
4:  addq.w #1,%d2
    bra 1b
9:  move.w #-1,(%a1)
    movem.l (%sp)+,%d0-%d2/%d6-%d7/%a0-%a1/%a4
10: rts

| strip d2 from the table -> a4, d6, d7 (as the passes read them)
strip_at:
    move.l %a0,-(%sp)
    move.w %d2,%d0
    sub.w 0x246(%a6),%d0
    and.w #63,%d0
    lsl.w #3,%d0
    lea STRIPS,%a0
    add.w %d0,%a0
    move.w (%a0)+,%a4
    move.w (%a0)+,%d6
    move.w (%a0),%d7
    move.l (%sp)+,%a0
    rts

| the behind group's sprites (its first to its end this frame) across the hero (d3..d4) copied to sprites from d1
| on, their rows from his top (HERO_TOP) down to the line (d5); d1 moves past them (registers but d1/d3-d5 used)
behind_over:
    move.w 0x2F4(%a6),%d2
    moveq #0,%d7                     | d7 x, a3 y, a5 height of the sprite (a sticky one's from its chain's first)
1:  cmp.w 0x2F8(%a6),%d2
    bcc 9f
    move.w %d1,%d0
    cmp.w 0x2E6(%a6),%d0
    bcc 9f
    move.w %d2,%d0
    add.w #0x8200,%d0
    bsr vread
    btst #6,%d0
    beq 2f
    add.w #16,%d7
    and.w #511,%d7
    bra 3f
2:  move.w %d0,%a5
    lsr.w #7,%d0
    neg.w %d0
    add.w #496,%d0
    and.w #511,%d0
    move.w %d0,%a3
    move.w %d2,%d0
    add.w #0x8400,%d0
    bsr vread
    lsr.w #7,%d0
    move.w %d0,%d7
3:  move.w %a5,%d6                   | drawn, unshrunk, across him?
    and.w #63,%d6
    beq 8f
    cmp.w #32,%d6
    bhi 8f
    move.w %d7,%d0
    add.w #16,%d0
    cmp.w %d3,%d0
    bls 8f
    cmp.w %d4,%d7
    bcc 8f
    move.w %d2,%d0
    add.w #0x8000,%d0
    bsr vread
    and.w #0x0FFF,%d0
    cmp.w #0x0FFF,%d0
    bne 8f
    move.w HERO_TOP,%d0              | its rows from the first wholly below his top to the line's (a0: the first,
    sub.w %a3,%d0                    | d6: how many) - the layer's cover starts at the row his top is in, so these
    and.w #511,%d0                   | always lie under it (from the row his top was in, a piston's rod showed over
    add.w #15,%d0                    | its body above the layer's cover, blinking as it moved, the user, 2026-11-26)
    lsr.w #4,%d0
    move.w %d0,%a0
    move.w %d5,%d0
    sub.w %a3,%d0
    and.w #511,%d0
    add.w #15,%d0
    lsr.w #4,%d0
    cmp.w %d6,%d0
    bls 4f
    move.w %d6,%d0
4:  move.w %d0,%d6
    sub.w %a0,%d6
    ble 8f
    movem.l %d2-%d4/%d7/%a3/%a5,-(%sp)
    move.w %d2,%d0                   | tiles: its rows a0.. -> sprite d1's 0..
    lsl.w #6,%d0
    add.w %a0,%d0
    add.w %a0,%d0
    move.w %d0,%a2
    move.w %d1,%d0
    lsl.w #6,%d0
    move.w %d0,%a1
    move.w %d6,%d3
    subq.w #1,%d3
5:  move.w %a2,%d0
    bsr vread
    move.w %d0,%d4
    move.w %a2,%d0
    addq.w #1,%d0
    bsr vread
    move.w %a1,0x3C0000
    move.w %d4,0x3C0002
    move.w %d0,0x3C0002
    addq.w #2,%a2
    addq.w #2,%a1
    dbf %d3,5b
    move.w %d1,%d0                   | unshrunk; y = its + 16 * a0; x
    add.w #0x8000,%d0
    move.w %d0,0x3C0000
    move.w #0x0FFF,0x3C0002
    move.w %a0,%d0
    lsl.w #4,%d0
    add.w %a3,%d0
    move.w #496,%d4
    sub.w %d0,%d4
    and.w #511,%d4
    lsl.w #7,%d4
    or.w %d6,%d4
    move.w %d1,%d0
    add.w #0x8200,%d0
    move.w %d0,0x3C0000
    move.w %d4,0x3C0002
    move.w %d7,%d0
    lsl.w #7,%d0
    move.w %d1,%d4
    add.w #0x8400,%d4
    move.w %d4,0x3C0000
    move.w %d0,0x3C0002
    movem.l (%sp)+,%d2-%d4/%d7/%a3/%a5
    addq.w #1,%d1
8:  addq.w #1,%d2
    bra 1b
9:  rts

| the strip at x d0 (the table's) -> d0 its sprite, a0 its entry; d0 -1 (N set) if none
strip_x:
    movem.l %d1-%d2,-(%sp)
    and.w #511,%d0
    move.w %d0,%d1
    lea STRIPS,%a0
    move.w 0x246(%a6),%d2
1:  cmp.w 0x2E4(%a6),%d2
    bcc 2f
    cmp.l #STRIPS+8*64,%a0
    bcc 2f
    cmp.w 4(%a0),%d1
    beq 3f
    addq.l #8,%a0
    addq.w #1,%d2
    bra 1b
2:  moveq #-1,%d0
    bra 4f
3:  move.w %d2,%d0
4:  movem.l (%sp)+,%d1-%d2
    tst.w %d0
    rts

| a geyser (a0; its sprites d6..d1-1): the water drawn again over its foot, from GEYSER_ROWS tile rows below the
| water's surface under its middle - so it spouts from inside the water. Then pass 2 of the cover (d3..d4 its x
| range, d5 the line, RAM+28 the water's palettes; d1 moves past the cover's sprites).
geyser_cover:
    move.w %sr,-(%sp)
    or.w #0x0700,%sr
    move.w %d1,RAM+10
    move.w %d6,RAM+44
    move.w #GEYSER_COVER_ROWS,RAM+92
    move.l %a0,RAM+112               | (the geyser: its line is kept in it, +0x7C, and its top, +0x7E, for its
    move.w #-1,0x7C(%a0)             | bubbles)
    move.w #0x7FFF,%d3               | its x range: d3..d4, and its top y: d5
    moveq #0,%d4
    move.w %d6,%d0
    add.w #0x8200,%d0
    bsr vread
    lsr.w #7,%d0
    neg.w %d0
    add.w #496,%d0
    and.w #511,%d0
    move.w %d0,%d5
    move.w %d0,0x7E(%a0)
    move.w %d6,%d2
1:  cmp.w RAM+10,%d2
    bcc 3f
    move.w %d2,%d0
    add.w #0x8200,%d0
    bsr vread
    btst #6,%d0
    bne 2f
    move.w %d2,%d0
    add.w #0x8400,%d0
    bsr vread
    lsr.w #7,%d0
    move.w %d0,%d7
    bra 4f
2:  add.w #16,%d7
4:  cmp.w %d3,%d7
    bcc 5f
    move.w %d7,%d3
5:  move.w %d7,%d0
    add.w #16,%d0
    cmp.w %d4,%d0
    bls 6f
    move.w %d0,%d4
6:  addq.w #1,%d2
    bra 1b
3:  cmp.w #320,%d3                   | off screen, right of it: no cover - nor the search for its water
    bcs 30f
    cmp.w #448,%d3
    bcs 90f
30: bsr strips
    move.w %d3,%d0                   | the strip under its middle: its first non-empty cell below its top = the surface
    add.w %d4,%d0
    lsr.w #1,%d0
    move.w %d0,RAM+26
    lea FULL,%a4
7:  move.w (%a4)+,%d2
    bmi 90f
    move.w (%a4)+,%d6
    move.w (%a4)+,%d7
    move.w RAM+26,%d0
    sub.w %d7,%d0
    cmp.w #16,%d0
    bcc 7b
9:  move.w %d5,%d0                   | its top's row in that strip, then down up to 16 rows
    sub.w %d6,%d0
    and.w #511,%d0
    lsr.w #4,%d0
    moveq #15,%d7
10: move.w %d2,%d1
    lsl.w #6,%d1
    add.w %d0,%d1
    add.w %d0,%d1
    addq.w #1,%d1
    move.w %d0,-(%sp)
    move.w %d1,%d0
    bsr vread
    move.w %d0,%a1
    move.w (%sp)+,%d0
    move.w %a1,%d1
    and.w #0xF0,%d1
    bne 11f
    addq.w #1,%d0
    and.w #31,%d0
    dbf %d7,10b
    move.w RAM+10,%d1                | no water under it; d1 back past its sprites
    bra 90f
11: move.w %a1,%d1                   | the surface row's palette, and the row below's
    lsr.w #8,%d1
    move.l #-1,RAM+28
    move.b %d1,RAM+28
    move.w %d2,%d1
    lsl.w #6,%d1
    add.w %d0,%d1
    add.w %d0,%d1
    addq.w #3,%d1
    move.w %d0,-(%sp)
    move.w %d1,%d0
    bsr vread
    lsr.w #8,%d0
    move.b %d0,RAM+29
    move.w (%sp)+,%d0
    add.w #GEYSER_ROWS,%d0           | the line: that many rows below the surface row's top
    lsl.w #4,%d0
    add.w %d6,%d0
    and.w #511,%d0
    move.w %d0,%d5
    move.l RAM+112,%a1
    move.w %d5,0x7C(%a1)
    | its column stretched down to a row past the line (its 48 px texture continued): it bobs up and down, and its
    | foot showed above the line as it rose - now it always meets the water at the line
    move.w RAM+44,%d2
    moveq #0,%d7                     | d7 = rows added to the current chain, d6 = its height
20: cmp.w RAM+10,%d2
    bcc 29f
    move.w %d2,%d0
    add.w #0x8200,%d0
    bsr vread
    btst #6,%d0
    bne 23f
    move.w %d0,%a2                   | a chain's first sprite: how far its foot is above the line
    move.w %d0,%d6
    and.w #63,%d6
    lsr.w #7,%d0
    neg.w %d0
    add.w #496,%d0
    and.w #511,%d0
    move.w %d6,%d7
    lsl.w #4,%d7
    add.w %d0,%d7                    | its foot's y
    move.w %d5,%d0
    add.w #16,%d0
    sub.w %d7,%d0
    and.w #511,%d0
    moveq #0,%d7
    cmp.w #256,%d0                   | foot below that already
    bcc 23f
    add.w #15,%d0
    lsr.w #4,%d0
    move.w %d0,%d7
    move.w %d6,%d0
    add.w %d7,%d0
    cmp.w #32,%d0
    bls 21f
    moveq #32,%d7
    sub.w %d6,%d7
21: move.w %d2,%d0                   | its new height
    add.w #0x8200,%d0
    move.w %d0,0x3C0000
    move.w %a2,%d0
    add.w %d7,%d0
    move.w %d0,0x3C0002
23: tst.w %d7                        | its rows (this sprite of the chain), from its last (its ragged end) on: each
    beq 28f                          | a copy of the row 3 above - the column's texture repeats every 48 px, so the
    move.w %d2,%d0                   | stretch is seamless
    lsl.w #6,%d0
    add.w %d6,%d0
    add.w %d6,%d0
    subq.w #2,%d0
    move.w %d0,%a3                   | the row's tile word
    move.w %d7,-(%sp)
24: move.w %a3,%d0
    subq.w #6,%d0
    bsr vread
    move.w %d0,%a1                   | (3 rows up: its tile ...
    move.w %a3,%d0
    subq.w #5,%d0
    bsr vread
    move.w %d0,%a0                   | ... and attributes)
    move.w %a3,0x3C0000              | the modulo is 1: tile, then attributes
    move.w %a1,0x3C0002
    move.w %a0,0x3C0002
    addq.w #2,%a3
    subq.w #1,%d7
    bpl 24b                          | k + 1 rows: the ragged end and the k added
    move.w (%sp)+,%d7
28: addq.w #1,%d2
    bra 20b
29: move.w RAM+10,%d1
    bra pass2

| VRAM word at d0 -> d0 (reading doesn't move the address)
vread:
    move.w %d0,0x3C0000
    move.w 0x3C0002,%d0
    rts

| a0 = the sinking hero, d6..RAM+10 - 1 its sprites, RAM+12 the line's distance below their first y: cover
| sprites from d1 on (d1 moves past them)
cover:
    move.w %sr,-(%sp)
    or.w #0x0700,%sr                 | nothing else may move the VRAM address meanwhile
    move.w #COVER_ROWS,RAM+92
    move.w %d6,RAM+44                | his first sprite
    clr.b RAM+46
    move.w %d6,%d0                   | its first sprite's y
    add.w #0x8200,%d0
    bsr vread
    lsr.w #7,%d0
    neg.w %d0
    add.w #496,%d0
    and.w #511,%d0
    move.w %d0,%d5
    move.w %d0,HERO_TOP              | (his top now, for the rows above the line)
    move.l %a0,%d0                   | its entry: the first y seen
    sub.l #0x100000,%d0
    lea RAM,%a1
    moveq #0,%d2
1:  cmp.w (%a1),%d0
    beq 3f
    addq.l #4,%a1
    addq.w #1,%d2
    cmp.w #2,%d2
    bne 1b
    lea RAM,%a1                      | new: a free entry
    moveq #0,%d2
2:  tst.w (%a1)
    beq 4f
    addq.l #4,%a1
    addq.w #1,%d2
    cmp.w #2,%d2
    bne 2b
    bra 90f                          | no room: no cover
4:  move.w %d0,(%a1)
    move.w %d5,2(%a1)
    move.l %a0,-(%sp)                | its shift's target: not worked out yet
    lea RAM+108,%a0
    add.w %d2,%a0
    add.w %d2,%a0
    move.w #-0x8000,(%a0)
    move.l (%sp)+,%a0
3:  bset %d2,RAM+8
    add.w %d2,%d2
    move.w %d2,RAM+34                | his entry's shift: RAM+36 + this
    move.w 2(%a1),%d5
    add.w RAM+12,%d5                 | d5 = the water line (y)
    and.w #511,%d5
    | its x range: d3..d4
    move.w #0x7FFF,%d3
    moveq #0,%d4
    move.w %d6,%d2
5:  cmp.w RAM+10,%d2
    bcc 6f
    move.w %d2,%d0
    add.w #0x8200,%d0
    bsr vread
    btst #6,%d0
    bne 51f
    move.w %d2,%d0
    add.w #0x8400,%d0
    bsr vread
    lsr.w #7,%d0
    move.w %d0,%d7
    bra 52f
51: add.w #16,%d7
52: cmp.w %d3,%d7
    bcc 53f
    move.w %d7,%d3
53: move.w %d7,%d0
    add.w #16,%d0
    cmp.w %d4,%d0
    bls 54f
    move.w %d0,%d4
54: addq.w #1,%d2
    bra 5b
6:  bsr strips                     | the front layer's strips read once: a table for the passes below
    | pass 1: the liquid's palettes - those of the strip under the hero's middle, from the line down (a wall or
    | cliff beside him is in the same layer, but in other palettes: the cover leaves those out)
    move.w %d1,RAM+24
    move.l #-1,RAM+28                | up to 4 palettes (0xFF = none)
    move.w %d3,%d0
    add.w %d4,%d0
    lsr.w #1,%d0
    move.w %d0,RAM+26                | his middle x
    move.w 0x246(%a6),%d2
    moveq #0,%d6
    moveq #0,%d7
30: cmp.w 0x2E4(%a6),%d2
    bcc 39f
    bsr strip_at
32: move.w %a4,%d0
    and.w #63,%d0
    cmp.w #32,%d0
    bcs 38f
    move.w RAM+26,%d0                | under his middle?
    sub.w %d7,%d0
    cmp.w #16,%d0
    bcc 38f
    | the liquid's surface under his middle: the first non-empty cell (collision type not 0) from where he started,
    | down 8 rows; if the line (LINE px below where he started, rounded down a row) falls right on it, one row lower
    move.w %d5,%d1
    sub.w RAM+12,%d1                 | his first y
    moveq #7,%d0
    move.w %d0,%a3
60: move.w %d1,%d0
    sub.w %d6,%d0
    and.w #511,%d0
    lsr.w #4,%d0                     | the strip's row at that y
    move.w %d2,%a5
    lsl.w #6,%d2
    add.w %d0,%d2
    add.w %d0,%d2
    move.w %d0,-(%sp)
    move.w %d2,%d0
    addq.w #1,%d0
    bsr vread
    move.w %a5,%d2
    lsr.w #4,%d0
    and.w #15,%d0                    | (any solid-ish cell: water is type 12 or 15, and nothing else is under a
    bne 61f                          | drowning hero)
    addq.l #2,%sp
    add.w #16,%d1
    subq.w #1,%a3
    move.w %a3,%d0
    bpl 60b
    bra 62f
61: move.w (%sp)+,%d0                | found: if the line would fall on that row's top (the surface itself - he'd
    move.w %d5,%d1                   | seem to sink behind it), it goes one row deeper
    sub.w %d6,%d1
    and.w #511,%d1
    add.w #15,%d1
    lsr.w #4,%d1                     | the line's row
    cmp.w %d0,%d1
    beq 63f
    subq.w #1,%d1                    | (or the line falls inside that row - e.g. a lake whose surface he hits
    cmp.w %d0,%d1                    | higher up: rounding down, the cover started a row lower and a band of him
    bne 62f                          | showed under the drawn surface)
63: move.w %d0,%d5                   | the line: that row's top (its own tiles draw the surface; the cover copies only
    lsl.w #4,%d5                     | the liquid's pixels, so starting there hides him exactly below the surface)
    add.w %d6,%d5
    and.w #511,%d5
    move.w %d0,-(%sp)                | ... unless the row above is already the liquid (a waterfall's band): same
    move.w %d2,%d1                   | palette as the surface row
    lsl.w #6,%d1
    add.w %d0,%d1
    add.w %d0,%d1
    addq.w #1,%d1                    | the surface row's attribute word
    move.w %d1,%d0
    bsr vread
    move.w %d0,%a5
    move.w %d1,%d0
    subq.w #2,%d0                    | the row above (the strip wraps round at 32 rows; the surface is never row 0 here)
    bsr vread
    move.w %a5,%d1
    eor.w %d1,%d0
    and.w #0xFF00,%d0
    move.w %d0,%d1                   | 0 = same palette: keep the line
    move.w (%sp)+,%d0
    tst.w %d1
    beq 62f
    move.b #1,RAM+46                 | a pool: the line stays at its surface; see post for how it's drawn
62: move.w RAM+24,%d1                | d1 back
    move.w %d5,%d0                   | r0, as below
    sub.w %d6,%d0
    and.w #511,%d0
    add.w #15,%d0
    lsr.w #4,%d0
    cmp.w #32,%d0
    bcc 39f
    move.w %d2,%a5                   | its rows' palettes: a5 = the tile word address, a3 = rows left
    move.w %d2,%d1
    move.w %d0,-(%sp)
    lsl.w #6,%d1
    add.w %d0,%d1
    add.w %d0,%d1
    addq.w #1,%d1                    | the attribute word
    moveq #32,%d0
    sub.w (%sp)+,%d0
    cmp.w #COVER_ROWS,%d0
    bls 33f
    moveq #COVER_ROWS,%d0
33: move.w %d0,%a3
34: move.w %d1,%d0
    bsr vread
    lsr.w #8,%d0
    lea RAM+28,%a0
    moveq #3,%d2
35: cmp.b (%a0),%d0
    beq 37f
    cmp.b #0xFF,(%a0)
    bne 36f
    move.b %d0,(%a0)
    bra 37f
36: addq.l #1,%a0
    dbf %d2,35b
37: addq.w #2,%d1
    subq.w #1,%a3
    move.w %a3,%d0
    bne 34b
    move.w %a5,%d2
    bra 39f
38: addq.w #1,%d2
    bra 30b
39: move.w RAM+24,%d1                | d1 was borrowed
    | pass 1b: where the liquid ends either side of his middle at the line: the nearest strips (within 64 px)
    | whose tile at the line isn't in the liquid's palettes -> RAM+40 = left end, RAM+42 = right end
    move.w RAM+26,%d0
    sub.w #64,%d0
    move.w %d0,RAM+40
    add.w #128,%d0
    move.w %d0,RAM+42
    move.w 0x246(%a6),%d2
    moveq #0,%d6
    moveq #0,%d7
40: cmp.w 0x2E4(%a6),%d2
    bcc 49f
    bsr strip_at
42: move.w %a4,%d0
    and.w #63,%d0
    cmp.w #32,%d0
    bcs 48f
    move.w %d7,%d0                   | near him? (-80 < x - middle < 64)
    sub.w RAM+26,%d0
    cmp.w #-80,%d0
    ble 48f
    cmp.w #64,%d0
    bge 48f
    move.w %d5,%d0                   | its tile at the line
    sub.w %d6,%d0
    and.w #511,%d0
    add.w #15,%d0
    lsr.w #4,%d0
    cmp.w #32,%d0
    bcc 48f
    add.w %d0,%d0
    move.w %d2,%a5
    move.w %d2,-(%sp)
    lsl.w #6,%d2
    add.w %d2,%d0
    addq.w #1,%d0
    bsr vread
    move.w (%sp)+,%d2
    lsr.w #8,%d0
    lea RAM+28,%a0
    cmp.b (%a0)+,%d0
    beq 48f
    cmp.b (%a0)+,%d0
    beq 48f
    cmp.b (%a0)+,%d0
    beq 48f
    cmp.b (%a0)+,%d0
    beq 48f
    move.w %d7,%d0                   | not liquid: left of his middle -> the left end, right of it -> the right end
    add.w #16,%d0
    cmp.w RAM+26,%d0
    bgt 43f
    cmp.w RAM+40,%d0
    ble 48f
    move.w %d0,RAM+40
    bra 48f
43: cmp.w RAM+26,%d7
    ble 48f
    cmp.w RAM+42,%d7
    bge 48f
    move.w %d7,RAM+42
48: addq.w #1,%d2
    bra 40b
49: | the shift that keeps him over the liquid (not over a wall or cliff beside it), eased 2 px a frame - its target
    | worked out once per sinking (RAM+108 + entry: 0x8000 = not yet): recomputed every frame it flipped while he
    | hopped about in a burning liquid, and he zigzagged across the screen
    | - and it only ever grows, away from the wall: his sinking frames differ in width, and worked out on a narrow
    | one it left a wider one hanging over the cliff
    lea RAM+108,%a0
    add.w RAM+34,%a0
    moveq #0,%d0                     | (no push now: the cover draws the wall over him instead - a push pulled him
    bra 55f                          | into the cliff when he turned round before going under)
    move.w RAM+40,%d0
    sub.w %d3,%d0
    bgt 55f
    move.w %d4,%d0
    sub.w RAM+42,%d0
    ble 51f
    neg.w %d0
    bra 55f
51: moveq #0,%d0
55: cmp.w #-0x8000,(%a0)
    beq 57f
    tst.w (%a0)                      | grows only: from zero either way, then further from zero the same way
    beq 57f
    bmi 58f
    cmp.w (%a0),%d0
    ble 54f
    bra 57f
58: cmp.w (%a0),%d0
    bge 54f
57: move.w %d0,(%a0)
54: move.w (%a0),%d0
50: lea RAM+36,%a0                 | eased out: a quarter of the way left each frame (at least 1 px) - it drifts and
    add.w RAM+34,%a0                 | settles, as if the water carried him (2 px a frame then a stop felt pushed)
    move.w (%a0),%d2
    move.w %d1,-(%sp)                | (d1 is in use below)
    move.w %d0,%d1
    sub.w %d2,%d1
    beq 52f
    asr.w #2,%d1
    bne 51f
    moveq #1,%d1
    cmp.w %d2,%d0
    bgt 51f
    moveq #-1,%d1
51: add.w %d1,%d2
52: move.w (%sp)+,%d1
53: move.w %d2,(%a0)                 | d2 = the shift now: move his sprites (each chain's x) by it
    move.w RAM+34,%d0                | a burning hero's was added as he was drawn - see shift_now: not again
    lsr.w #1,%d0
    lea APPLIED,%a0
    tst.b (%a0,%d0.w)
    beq 56f
    clr.b (%a0,%d0.w)
    bra 59f
56: add.w %d2,%d3
    add.w %d2,%d4
    tst.w %d2
    beq 59f
    move.w %d2,%a2
    move.w RAM+44,%d2
54: cmp.w RAM+10,%d2
    bcc 59f
    move.w %d2,%d0
    add.w #0x8200,%d0
    bsr vread
    btst #6,%d0
    bne 55f
    move.w %d2,%d0
    add.w #0x8400,%d0
    bsr vread
    lsr.w #7,%d0
    add.w %a2,%d0
    and.w #511,%d0
    lsl.w #7,%d0
    move.w %d2,%d6
    add.w #0x8400,%d6
    move.w %d6,0x3C0000
    move.w %d0,0x3C0002
55: addq.w #1,%d2
    bra 54b
59:
pass2:
    tst.b RAM+116                    | a hero in the acid's areas: the behind group's sprites across him first, from
    bne 1f                           | his top to the line (Mechanical City's pistons: behind the layer, as he was
    move.b 0x3005(%a6),%d0           | before drown-in-front drew him in front of it - he hung over them, the user,
    cmp.b #ACID_AREA1,%d0            | 2026-11-26)
    beq 2f
    cmp.b #ACID_AREA2,%d0
    beq 2f
    cmp.b #ACID_AREA3,%d0
    bne 1f
2:  bsr behind_over
1:
    | pass 2: the front layer's strips (from sprite word 0x246 up to the front group's first sprite)
    lea FULL,%a4                     | only the full-height ones: the list made with the table
    moveq #0,%d0
10: move.w (%a4)+,%d2
    bmi 90f
    move.w (%a4)+,%d6                | strip y
    move.w (%a4)+,%d7                | strip x
    move.w %d7,%d0                   | across the hero? (x + 16 > d3 and x < d4)
    add.w #16,%d0
    cmp.w %d3,%d0
    bls 19f
    cmp.w %d4,%d7
    bcc 19f
    move.w %d5,%d0                   | the first row at or below the line: r0 = ((line - y) & 511 + 15) / 16
    sub.w %d6,%d0
    and.w #511,%d0
    add.w #15,%d0
    lsr.w #4,%d0
    cmp.w #32,%d0
    bcc 19f
    movem.l %d2-%d7,-(%sp)
    move.w %d0,%d3                   | d3 = r0
    moveq #32,%d4
    sub.w %d0,%d4
    cmp.w RAM+92,%d4
    bls 13f
    move.w RAM+92,%d4                | d4 = rows (COVER_ROWS, or GEYSER_COVER_ROWS)
13: clr.w ABOVE                      | a hero: from his top's row, up to ABOVE_ROWS rows above the line too, where
    tst.b RAM+116                    | only solid ground is copied - beside a wall or block he hung over its face
    bne 12f                          | (the user, 2026-11-26)
    move.w HERO_TOP,%d0
    sub.w %d6,%d0
    and.w #511,%d0
    lsr.w #4,%d0                     | his top's row
    neg.w %d0
    add.w %d3,%d0                    | rows above the line's
    ble 12f
    cmp.w #ABOVE_ROWS,%d0
    bls 11f
    moveq #ABOVE_ROWS,%d0
11: move.w %d0,ABOVE
    sub.w %d0,%d3
    add.w %d0,%d4
    moveq #32,%d0
    sub.w %d3,%d0
    cmp.w %d0,%d4
    bls 12f
    move.w %d0,%d4
12: clr.w NB_SPR                     | in the acid's areas: a strip of the acid two columns along (left, else right) -
    tst.b RAM+116                    | a shaft's tiles below the line are drawn as the acid there instead (the acid
    bne 79f                          | over a shaft is objects, the layer's tiles there the shaft's: copied, the
    move.b 0x3005(%a6),%d0           | shaft showed through, the user, 2026-11-26; the acid's tiles repeat every
    cmp.b #ACID_AREA1,%d0            | two columns). It's looked for at this strip's first shaft tile (most strips
    beq 78f                          | have none: looking for each made the frame too long)
    cmp.b #ACID_AREA2,%d0
    beq 78f
    cmp.b #ACID_AREA3,%d0
    bne 79f
78: move.w #-1,NB_SPR
79: | tiles: strip rows r0.. -> cover rows 0..
    move.w %d4,%d5
    subq.w #1,%d5
    move.w %d2,%d0                   | the strip's tile words start at sprite * 64 + 2 * r0
    lsl.w #6,%d0
    add.w %d3,%d0
    add.w %d3,%d0
    move.w %d0,%a5
    move.w %d1,%d0
    lsl.w #6,%d0
    move.w %d0,%a3
14: move.w %a5,%d0                   | the attributes first (above the line, a cell that isn't solid needn't have
    addq.w #1,%d0                    | its tile read)
    bsr vread
    move.w %d0,%a1
    tst.w ABOVE                      | above the line: solid ground only (collision not 0, nor the liquids' 6, 12,
    beq 16f                          | 15) - and Mechanical City's pistons (their bodies are the layer's, with no
    subq.w #1,ABOVE                  | collision: he hung over them, the user, 2026-11-26)
    move.w %d0,-(%sp)
    lsr.w #8,%d0
    cmp.w #PISTON_PALETTE,%d0
    movem.w (%sp)+,%d0               | (flags kept)
    beq 18f
    lsr.w #4,%d0
    and.w #15,%d0
    beq 17f
    cmp.w #6,%d0
    beq 17f
    cmp.w #12,%d0
    beq 17f
    cmp.w #15,%d0
    beq 17f
18: move.w %a5,%d0
    bsr vread
    move.w %d0,%a2
    bra 15f
17: move.w #BLANK_TILE,%a2
    move.w #0,%a1
    bra 15f
16: move.w %a5,%d0
    bsr vread
    move.w %d0,%a2
    move.w %a1,%d0
    tst.b RAM+116                    | a hero (the first round): every tile - a wall or cliff beside the liquid is
    bne 75f                          | drawn over him below the line too (the user, 2026-11-24: no push sideways)
    tst.w NB_SPR                     | ... but a shaft's tile in the acid: the acid's two columns along
    beq 15f
    lsr.w #8,%d0
    cmp.w #SHAFT_PALETTE,%d0
    bne 15f
    tst.w NB_SPR                     | (that strip found now, at this strip's first shaft tile)
    bpl 74f
    clr.w NB_SPR
    move.l %a0,-(%sp)
    move.w %d7,%d0
    sub.w #32,%d0
    bsr strip_x
    bpl 73f
    move.w %d7,%d0
    add.w #32,%d0
    bsr strip_x
    bmi 72f
73: move.w %d0,NB_SPR
    move.w 2(%a0),NB_Y
72: move.l (%sp)+,%a0
    tst.w NB_SPR
    beq 15f
74: move.w %d1,-(%sp)
    move.w %a5,%d0                   | this row's y -> that strip's row there
    move.w %d2,%d1
    lsl.w #6,%d1
    sub.w %d1,%d0
    lsr.w #1,%d0
    lsl.w #4,%d0
    add.w %d6,%d0
    sub.w NB_Y,%d0
    and.w #511,%d0
    lsr.w #4,%d0
    cmp.w #32,%d0
    bcc 76f
    move.w NB_SPR,%d1
    lsl.w #6,%d1
    add.w %d0,%d1
    add.w %d0,%d1
    move.w %d1,%d0
    addq.w #1,%d0
    bsr vread
    move.w %d0,%a0
    lsr.w #8,%d0
    cmp.w #ACID_PALETTE,%d0
    bne 76f
    move.w %d1,%d0
    bsr vread
    move.w %d0,%a2
    move.w %a0,%a1
76: move.w (%sp)+,%d1
    bra 15f
75:
    lsr.w #8,%d0                     | a geyser: the liquid's palette? else a blank tile (it stays in front of it)
    lea RAM+28,%a0
    cmp.b (%a0)+,%d0
    beq 15f
    cmp.b (%a0)+,%d0
    beq 15f
    cmp.b (%a0)+,%d0
    beq 15f
    cmp.b (%a0)+,%d0
    beq 15f
    move.w #BLANK_TILE,%a2
    move.w #0,%a1
15: move.w %a3,0x3C0000
    move.w %a2,0x3C0002              | the modulo is 1: tile, then attributes
    move.w %a1,0x3C0002
    addq.w #2,%a5
    addq.w #2,%a3
    dbf %d5,14b
    move.w %d2,%d0                   | its zoom
    add.w #0x8000,%d0
    bsr vread
    move.w %d0,%d5
    move.w %d1,%d0
    add.w #0x8000,%d0
    move.w %d0,0x3C0000
    move.w %d5,0x3C0002
    lsl.w #4,%d3                     | y: the strip's + 16 * r0
    add.w %d6,%d3
    move.w #496,%d0
    sub.w %d3,%d0
    and.w #511,%d0
    lsl.w #7,%d0
    or.w %d4,%d0
    move.w %d1,%d5
    add.w #0x8200,%d5
    move.w %d5,0x3C0000
    move.w %d0,0x3C0002
    move.w %d7,%d0                   | x
    lsl.w #7,%d0
    move.w %d1,%d5
    add.w #0x8400,%d5
    move.w %d5,0x3C0000
    move.w %d0,0x3C0002
    movem.l (%sp)+,%d2-%d7
    addq.w #1,%d1
    move.w %d1,%d0
    cmp.w 0x2E6(%a6),%d0
    bcc 90f
19: bra 10b
90: move.w (%sp)+,%sr
    rts
"""
    consts = {   # each name in the source above replaced - the longest first
        "DRAW_BEHIND": "0x%X" % DRAW_BEHIND,
        "DROWN_CODE": "0x%X" % DROWN_CODE,
        "SPLASH_CODE": "0x%X" % SPLASH_CODE,
        "GEYSER_CODE": "0x%X" % GEYSER_CODE,
        "GEYSER_ROWS": str(GEYSER_ROWS),
        "GEYSER_COVER_ROWS": str(GEYSER_COVER_ROWS),
        "BUBBLE_UP": str(BUBBLE_UP),
        "STALK_SHOWS": str(STALK_SHOWS),
        "WATER_LINE": str(WATER_LINE),
        "COVER_ROWS": str(COVER_ROWS),
        "SPLASH_UP": str(SPLASH_UP),
        "POOL_DOWN": str(POOL_DOWN),
        "RAM": "0x%X" % RAM,
        "STRIPS": "0x%X" % STRIPS,
        "FULL": "0x%X" % FULL,
        "HIDE": "0x%X" % HIDE,
        "HERO_TOP": "0x%X" % HERO_TOP,
        "ABOVE_ROWS": str(ABOVE_ROWS),
        "ABOVE": "0x%X" % ABOVE,

        "ACID_AREA1": "0x%X" % ACID_AREAS[0],
        "ACID_AREA2": "0x%X" % ACID_AREAS[1],
        "ACID_AREA3": "0x%X" % ACID_AREAS[2],
        "ACID_PALETTE": "0x%X" % ACID_PALETTE,
        "SHAFT_PALETTE": "0x%X" % SHAFT_PALETTE,
        "PISTON_PALETTE": "0x%X" % PISTON_PALETTE,
        "NB_SPR": "0x%X" % NB_SPR,
        "NB_Y": "0x%X" % NB_Y,
        "FOAM_CODE": "0x%X" % (getattr(rom, "geyser_foam_code", 0) or 1),   # geyser-foam sets it as it's applied; 1: none
        "LAVA1": "0x%X" % LAVA1,
        "APPLIED": "0x%X" % APPLIED,
        "LAVA2": "0x%X" % LAVA2,
        "BURNING": "0x%X" % BURNING,
        "LAVA_LINE": str(LAVA_LINE),
        "FRAME": "0x%X" % FRAME,
        "BLANK_TILE": "0x%X" % rom.add_sprite_tile([[0] * 16 for _ in range(16)], why="drowning: a blank tile"),
    }
    for k in sorted(consts, key=len, reverse=True):
        src = src.replace(k, consts[k])
    base = rom.place_code("    bra.w post\n    bra.w grp_start\n    bra.w after_obj\n" + src,
                          why="drowning: the sinking hero and splash in front of the water, a water line; lava too")
    post, grp_start, after_obj = base, base + 4, base + 8
    rom.write(GROUP_START, bytes.fromhex("4EB9") + grp_start.to_bytes(4, "big"),
              expect=bytes.fromhex("45F9003C0002"), why="drawing loop: note each group's first sprite")
    rom.write(OBJECT_DONE, bytes.fromhex("4EF9") + after_obj.to_bytes(4, "big") + bytes.fromhex("4E71"),
              expect=bytes.fromhex("302E029051C8FFD4"), why="drawing loop: note a burning hero's sprites")
    rom.write(DRAW_BEHIND_CALL, bytes.fromhex("4EB9") + post.to_bytes(4, "big"),
              expect=bytes.fromhex("4EB90000A3A0"), why="after the objects: draw a drowning hero in front of the water")
