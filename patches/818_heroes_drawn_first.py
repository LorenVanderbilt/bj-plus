NAME = "heroes-drawn-first"
DESCRIPTION = "The heroes are drawn first each frame, so their sprites are written before the picture starts (no tearing on busy screens); ordinary objects skip hero-big-art's draw hook"

# The heroes' sprites are written first each frame, before the picture starts, so Blue no longer tears on busy
# screens.
#
# On a busy screen by the lava cave's goal, Blue tore for a frame at a time when he was high on the screen: a strip of
# him a few lines tall shifted sideways. The game writes its sprites each frame while the picture is already being
# drawn. The front group's objects go in their sorted order (+0x28, highest first), each taking the next sprites up
# from the group's first (0x1002E4). Blue (0x80) comes after the fire, the goal stalk and the other 0xFD objects, so on
# busy frames his writes landed on lines 14-32, and when he was that high the beam caught his columns half written.
# That was measured on the slow_goal recording.
#
# So the front group is drawn in three passes, set up as the group starts (GROUP_START). The heroes' run of the list
# goes first, into HERO_ROOM sprites from HEROES_FROM. Then come the objects before them in the list, from the group's
# own first sprite up to HEROES_FROM. Last come the objects after them, from HEROES_FROM + HERO_ROOM on. That last pass
# is the game's own, so the group's end word is its real end, as drown-in-front and sold-out-stamp expect. Each part
# keeps its order and its place in the sprite numbers, so what's in front of what is unchanged. Only the heroes'
# writing moves earlier, and the objects before them wait only as long as the heroes take to draw. Moving the heroes
# to the start of the list put them behind everything in the group, such as the leaves he climbs past and the fire.
# Drawing the heroes and everything after them first left the objects before them torn instead, such as a bird at the
# top of the screen.
#
# The sprite numbers have to stay put from frame to frame. The objects after the heroes are written late, after the
# picture has started, so a sprite that held part of Blue last frame and another object this frame showed Blue's old
# column chained onto him at the top of the picture, as a second Blue beside him. So the heroes always get ROOM
# sprites, and whatever they don't use is cleared in the vblank right after them. HEROES_FROM moves only when the
# objects before the heroes come within 4 sprites of it, and then to their end + MARGIN, with anything beyond clipped
# for that frame. It also moves down when the group would reach CEILING, since the gap and the heroes' room push
# everything after them up. When CEILING forces it down, it goes DROP further so it needn't move again every frame.
# ROOM is HERO_ROOM while player 2 has been drawn in the last P2_HOLD frames, and ONE_ROOM otherwise. The split is
# made whenever a hero is drawn, since switching it on and off would renumber things too. Sprites used last frame
# that nothing uses now are cleared by the game's end-of-pass clearing: each pass's end-last-frame word is raised to
# cover whatever a move of HEROES_FROM left behind.
#
# hero-big-art's draw hook (DRAW_SITE, in the drawing routine) used to run for every object drawn, though only the
# heroes, an enemy a hero carries and Red need it. That cost 3-4% of a busy frame. The game's own two instructions are
# put back there, and the objects that need the hook are drawn through it one at a time by `one`. It does what the
# loop does for an entry and returns through the loop's after-object step, 0xA3FE, which drown-in-front's lava cover
# and hero-big-art's big frames both use. The heroes' pass is always drawn that way. While a hero carries an enemy
# (CARRYING), the rest of the front group is drawn object by object too. While Red may be about, every group is: that
# is when hero-big-art has him noted (RED_OBJ), or when an object other than the heroes took a player 2 frame in the
# animation step (STEP_SITES) within the last RED_HOLD frames. Then it's as slow as before, but only then.
# drown-in-front's step after each object (AFTER_OBJECT) only notes a burning hero's sprites, so the game's own
# instructions are back there too, and `one` returns through drown-in-front's step instead. hero-big-art's two uses of
# the loop's return address (BIG_RETURN) now name that step, so its big frames are drawn only through `one`.
#
# An object wider than the sprites left before a pass's limit sent the game to the group's end (OUT_OF_ROOM) from
# inside the loop, which then went on with the next object after the end's clearing had set the sprite counter, d1, to
# 0. The game's own groups never ran out, but the before part does when the goal's bells crowd in ahead of Blue. The
# next object then went to sprites 0-3, and the pass's end at 4 had every sprite from there round to sprite 4 cleared,
# so the level's layers vanished for the frame. Now such an object is skipped, with an rts back into the loop, as the
# loop's step after an object expects, and narrower objects after it may still fit.
GROUP_START = 0xA3BC         # jsr <drown-in-front's grp_start> - the drawing loop, starting a group (a0 = its
                             # descriptor + 8, d2 / d0 its list's first / last entry, d1 its first sprite)
DRAW_GROUP = 0xA3AA          # the drawing loop, from a0 = a group descriptor (list's first and last entry, first
                             # sprite, limit, end last frame - words)
GROUP_END = 0xA406           # the drawing loop, after the last object: clears its sprites up from d1 to the end
                             # last frame, then rts
FRONT = 0x1002E0             # the front group's descriptor
LIST = 0x100500
HEROES = (0x4000, 0x4080)    # player 1's and player 2's hero objects (offsets from 0x100000)
RAM = 0x10D5C0               # spare RAM: +0 the heroes' descriptor, +10 the before part's (5 words each, the end
HERO_DESC, BEFORE_DESC = RAM, RAM + 10   # last frame at +8), +20 HEROES_FROM last frame (0: not split), +22 the
OLD_FROM, HS, HE, START, END, FIRST = (RAM + 20, RAM + 22, RAM + 24,   # heroes' first and last entry, +26 / +28
                                       RAM + 26, RAM + 28, RAM + 30)   # the list's, +30 the group's first sprite
HERO_ROOM = 12               # sprites for the heroes' run with two players, used or not (Blue's big art is 3-6 wide)
ONE_ROOM = 6                 # with one, when player 2's hero hasn't been drawn for P2_HOLD frames
P2_HOLD = 600
SLACK = 2                    # sprites the after part may grow by from frame to frame before it reaches CEILING
DROP = 6                     # how much further HEROES_FROM goes when CEILING pushes it down, short of the before part
MARGIN = 16                  # sprites the objects before the heroes may grow by before HEROES_FROM moves
DRAW_SITE = 0xA428           # in the drawing routine: hero-big-art's jsr <its draw hook> ; nop - the game's own
GAME_DRAW = bytes.fromhex("36280008 2A733000".replace(" ", ""))   # move.w 8(a0),d3 ; move.l (a3,d3.w),a5
STEP_SITES = [0x43520, 0x4354E]   # the animation step: hero-big-art's jsr <its step hook> ; nop
AFTER_OBJECT = 0xA3FE        # the loop's step after each object: drown-in-front's jmp <its step> ; nop
GAME_AFTER = bytes.fromhex("302E0290 51C8FFD4".replace(" ", ""))   # move.w 656(a6),d0 ; dbf d0,0xA3D8
BIG_RETURN = [bytes.fromhex("0CAF0000A3FE0008"), bytes.fromhex("4EF90000A3FE")]   # in hero-big-art's draw hook:
                                                     # cmpi.l #0xA3FE,8(sp) ; jmp 0xA3FE (its restore)
CARRYING = [0x107004, 0x107404]   # a byte per player: carrying an enemy
RED_OBJ = 0x10EA50           # hero-big-art: the object noted as Red (a long; 0 = none)
DROWN_START = 0x10EB8E       # drown-in-front's RAM+14: where the object being drawn starts (its lava cover's)
RED_HOLD = 30                # frames after an object other than a hero took a player 2 frame
P2_DRAWN = 0x1040A8          # player 2's hero's drawn byte (+0x28)
RAM2 = 0x10D5B0              # more spare RAM: +0 a word, `one`'s end-last-frame (nothing to clear), +2 Red seen
ONE_PREV, RED_SEEN, FLAGS = RAM2, RAM2 + 2, RAM2 + 3   # (a countdown byte), +3 this frame: bit 0 Red may be about,
                                                       # bit 1 a hero carries an enemy (now or last frame), bit 2
                                                       # one does now
ROOM, P2_SEEN = RAM2 + 4, RAM2 + 6   # words: the heroes' room this frame; frames left counting player 2 as playing
OUT_OF_ROOM = 0xA440         # the drawing routine: bcs <the group's end> when an object is wider than the room left
OBJECT_DONE = 0xA424         # an rts: back into the loop, for the next object
CEILING = 312                # the group stays below this; sprites from 312 on belong to pause-menu's box,
                             # hud-crumble's flecks and sold-out-stamp's stamps. At 300, a goal's crowd of about 96
                             # sprites from 200 (the bells, the rings, Blue and a few enemies) didn't fit with the
                             # heroes' room and the gap, HEROES_FROM moved nearly every frame, and Blue and the top bell
                             # flickered


def apply(rom):
    assert rom.u16(GROUP_START) == 0x4EB9
    before = rom.u32(GROUP_START + 2)
    assert rom.u16(DRAW_SITE) == 0x4EB9 and rom.u16(DRAW_SITE + 6) == 0x4E71
    draw_hook = rom.u32(DRAW_SITE + 2)
    assert rom.u16(AFTER_OBJECT) == 0x4EF9 and rom.u16(AFTER_OBJECT + 6) == 0x4E71   # jmp ; nop
    drown_step = rom.u32(AFTER_OBJECT + 2)
    code = rom.place_code("""
    jsr 0x%(before)X
    cmpa.l #0x%(front)X+8,%%a0            | the front group: split (below)
    beq 40f
    btst #0,0x%(flags)X                 | another group, or the before part's pass: object by object while Red may
    bne 50f                             | be about, or (the before part) a hero carries an enemy
    cmpa.l #0x%(before_desc)X+8,%%a0
    bne 99f
    btst #1,0x%(flags)X
    beq 99f
50: addq.l #4,%%sp                      | (not back into the loop)
| entries d2 to d0, object by object from sprite d1, then the clearing up to the end-last-frame word (a0) - out of
| the drawing routine
51: cmp.w %%d0,%%d2
    bhi 52f
    movem.l %%d0/%%d2/%%a0,-(%%sp)
    move.w %%d2,%%d4
    bsr one
    movem.l (%%sp)+,%%d0/%%d2/%%a0
    addq.w #2,%%d2
    bra 51b
52: bra 70f
| the front group, once a frame: this frame's flags
40: movem.l %%d3-%%d7/%%a1/%%a3-%%a5,-(%%sp)
    move.b 0x%(flags)X,%%d3
    andi.b #4,%%d3
    lsr.b #1,%%d3                       | bit 1: carried last frame (bit 2 then)
    tst.b 0x%(carry1)X
    bne 41f
    tst.b 0x%(carry2)X
    beq 43f
41: ori.b #6,%%d3                       | carried now: bits 1 and 2
43: tst.l 0x%(red_obj)X
    bne 44f
    tst.b 0x%(red_seen)X
    beq 45f
    subq.b #1,0x%(red_seen)X
44: bset #0,%%d3
45: move.b %%d3,0x%(flags)X
    lea 0x%(list)X,%%a1
    lea (%%a1,%%d2.w),%%a3              | the first hero drawn, if any (0x4000 and 0x4080 both 0x4000 without bit 7)
    move.w %%d0,%%d3
    sub.w %%d2,%%d3
    lsr.w #1,%%d3                       | (the list's last entry is d0 itself: d3 + 1 entries)
    move.w #0xFF7F,%%d6
    move.w #0x%(h1)X,%%d7
1:  move.w (%%a3)+,%%d5
    and.w %%d6,%%d5
    cmp.w %%d7,%%d5
    dbeq %%d3,1b
    bne 3f
    move.w -2(%%a3),%%d5
    tst.b 0x28(%%a6,%%d5.w)
    bne 2f
    subq.w #1,%%d3                      | (not being drawn: on)
    bcc 1b
    bra 3f
2:  move.l %%a3,%%d4
    sub.l %%a1,%%d4
    subq.w #2,%%d4
    bra 10f
| no hero: drawn as it was, in one pass (object by object while Red may be about or an enemy is carried)
3:
    move.w 0x%(front)X+8,0x%(before_desc)X+8   | (a split next frame: the before part as big as all this)
    clr.w 0x%(old_from)X
    movem.l (%%sp)+,%%d3-%%d7/%%a1/%%a3-%%a5
    tst.b 0x%(flags)X
    bne 50b
    rts
| the heroes' run of the list: d3 to d7
10: move.w %%d4,%%d3
    move.w %%d4,%%d7
11: cmp.w %%d0,%%d7
    bcc 12f
    move.w %%d7,%%d4
    addq.w #2,%%d4
    bsr 80f
    bne 12f
    move.w %%d4,%%d7
    bra 11b
12: move.w #%(one_room)d,%%d6          | the heroes' room: two heroes' while player 2 was drawn lately
    move.w 0x%(p2_seen)X,%%d5
    beq 120f
    cmpi.w #%(p2_hold)d,%%d5            | (more: not set yet)
    bhi 120f
    subq.w #1,0x%(p2_seen)X
    move.w #%(hero_room)d,%%d6
120:tst.b 0x%(p2_drawn)X
    beq 121f
    move.w #%(p2_hold)d,0x%(p2_seen)X
    move.w #%(hero_room)d,%%d6
121:move.w %%d6,0x%(room)X
    move.w %%d3,0x%(hs)X
    move.w %%d7,0x%(he)X
    move.w %%d2,0x%(start)X
    move.w %%d0,0x%(end)X
    move.w %%d1,0x%(first)X
| d5 the limit, d4 the group's end last frame, d3 the before part's
    move.w 0x%(front)X+6,%%d5
    move.w 0x%(front)X+8,%%d4
    cmpi.w #381,%%d4
    bls 13f
    move.w %%d5,%%d4
    move.w %%d4,0x%(front)X+8
13: move.w 0x%(before_desc)X+8,%%d3
    cmp.w %%d1,%%d3
    bcs 14f
    cmp.w %%d5,%%d3
    bls 15f
14: move.w %%d4,%%d3                    | (not set yet: as big as the whole group)
15: cmp.w %%d3,%%d4                     | the after part clears up to whichever ended later
    bcc 16f
    move.w %%d3,0x%(front)X+8
| d6 HEROES_FROM: as last frame while the before part still fits under it; else the before part's end last frame
| + MARGIN, room left above, not below the group's first
| d7: as high as it may go - the group ending below CEILING, given what the after part used last frame
16: move.w #%(ceiling)d-%(slack)d,%%d7
    sub.w 0x%(room)X,%%d7
    move.w 0x%(old_from)X,%%d6
    cmp.w %%d1,%%d6
    bcs 160f                            | (not set: worked out afresh)
    move.w %%d4,%%d0
    sub.w %%d6,%%d0
    sub.w 0x%(room)X,%%d0
    ble 151f
    sub.w %%d0,%%d7
151:cmp.w %%d7,%%d6
    bgt 160f
    move.w %%d3,%%d0
    addq.w #4,%%d0
    cmp.w %%d6,%%d0
    bls 18f
160:move.w %%d3,%%d6
    addi.w #%(margin)d,%%d6
    cmp.w %%d7,%%d6
    ble 17f
    move.w %%d7,%%d6                    | held down by CEILING: DROP further, so it needn't move again each frame as
    subi.w #%(drop)d,%%d6               | the after part changes, but not within 4 of the before part's end
    move.w %%d3,%%d0
    addq.w #4,%%d0
    cmp.w %%d0,%%d6
    bge 161f
    move.w %%d0,%%d6
161:cmp.w %%d7,%%d6
    ble 17f
    move.w %%d7,%%d6
17: cmp.w %%d1,%%d6
    bge 18f
    move.w %%d1,%%d6
| the before part clears from its end to its end last frame - or to the group's if HEROES_FROM rose (the heroes'
| and the after part's sprites then) - and not past HEROES_FROM
18: cmp.w 0x%(old_from)X,%%d6
    bls 19f
    cmp.w %%d4,%%d3
    bcc 19f
    move.w %%d4,%%d3
19: cmp.w %%d6,%%d3
    bls 20f
    move.w %%d6,%%d3
20: move.w %%d3,0x%(before_desc)X+8
    move.w %%d6,0x%(old_from)X
| the heroes, from HEROES_FROM, one at a time through hero-big-art's hook; then the rest of their room cleared
    move.w %%d6,%%d1
    add.w 0x%(room)X,%%d6
    move.w %%d6,0x%(limit)X(%%a6)
    move.w %%d6,0x%(hero_desc)X+8
    move.w 0x%(hs)X,%%d2
24: movem.l %%d2,-(%%sp)
    move.w %%d2,%%d4
    bsr one
    movem.l (%%sp)+,%%d2
    addq.w #2,%%d2
    cmp.w 0x%(he)X,%%d2
    bls 24b
    lea 0x%(hero_desc)X+8,%%a0
    bsr 70f
| what's before them, from the group's first sprite up to HEROES_FROM
    lea 0x%(before_desc)X,%%a0
    move.w 0x%(hs)X,%%d0
    move.w 0x%(start)X,%%d2
    cmp.w %%d2,%%d0
    bls 21f
    move.w %%d2,(%%a0)
    subq.w #2,%%d0
    move.w %%d0,2(%%a0)
    move.w 0x%(first)X,4(%%a0)
    move.w 0x%(old_from)X,6(%%a0)
    jsr 0x%(draw)X
    bra 22f
21: move.w 0x%(first)X,%%d1             | none: just the clearing (the loop would read an entry anyway)
    lea 0x%(before_desc)X+8,%%a0
    bsr 70f
| what's after them: the game's own pass, after the heroes' HERO_ROOM
22: move.w 0x%(front)X+6,0x%(limit)X(%%a6)
    move.w 0x%(old_from)X,%%d1
    add.w 0x%(room)X,%%d1
    move.w 0x%(end)X,%%d0
    move.w %%d0,0x%(end_word)X(%%a6)
    move.w 0x%(he)X,%%d2
    lea 0x%(front)X+8,%%a0
    movem.l (%%sp)+,%%d3-%%d7/%%a1/%%a3-%%a5
    cmp.w %%d0,%%d2
    bcc 23f
    addq.w #2,%%d2
    tst.b 0x%(flags)X
    bne 50b
    move.l %%a0,0x%(prev)X(%%a6)
    lea 0x3C0002,%%a2
    rts
23: addq.l #4,%%sp                      | none: just the clearing, then out of the drawing routine
70: move.l %%a0,0x%(prev)X(%%a6)        | (a0: the end-last-frame word)
    lea 0x3C0002,%%a2
    move.w #1,2(%%a2)
    jmp 0x%(group_end)X
| entry d4 drawn by itself through hero-big-art's draw hook, as the loop draws an entry (d1: its first sprite, then
| the next free one; most registers used): its after-object step (0xA3FE) ends a one-entry group whose clearing
| finds nothing
one:
    lea 0x%(list)X+2,%%a4
    adda.w %%d4,%%a4                    | (past the entry, as the loop leaves it: drown-in-front reads -2(a4))
    move.w -2(%%a4),%%d3
    lea (%%a6,%%d3.w),%%a0
    move.b 0x28(%%a0),%%d2
    beq 9f
    move.w %%d1,0x%(drown_start)X
    clr.w 0x%(count)X(%%a6)
    move.l #0x%(one_prev)X,0x%(prev)X(%%a6)
    clr.w 0x%(one_prev)X
    lea 0x60772,%%a3
    lea 0x3C0002,%%a2
    move.w #1,2(%%a2)
    pea 9f(%%pc)
    pea 0x%(after_object)X
    addq.b #2,%%d2
    bcc 8f
    bne 7f
    jmp 0xB244
7:  jmp 0xB0A0
8:  moveq #0,%%d3
    jsr 0x%(draw_hook)X
    jmp 0x%(draw_rest)X
9:  rts
| is entry d4 a hero being drawn? Z set if so (d5 used)
80: move.w (%%a1,%%d4.w),%%d5
    cmpi.w #0x%(h1)X,%%d5
    beq 81f
    cmpi.w #0x%(h2)X,%%d5
    bne 82f
81: tst.b 0x28(%%a6,%%d5.w)
    beq 82f
    moveq #0,%%d5
    rts
82: moveq #1,%%d5
99: rts
""" % {"before": before, "front": FRONT, "list": LIST, "h1": HEROES[0], "h2": HEROES[1],
       "hero_room": HERO_ROOM, "one_room": ONE_ROOM, "room": ROOM, "p2_seen": P2_SEEN, "p2_drawn": P2_DRAWN,
       "p2_hold": P2_HOLD, "slack": SLACK, "drop": DROP, "hero_desc": HERO_DESC, "before_desc": BEFORE_DESC, "old_from": OLD_FROM, "hs": HS, "he": HE,
       "start": START, "end": END, "first": FIRST, "margin": MARGIN, "ceiling": CEILING, "draw": DRAW_GROUP,
       "group_end": GROUP_END, "limit": 662, "prev": 668, "end_word": 658, "count": 656,
       "flags": FLAGS, "carry1": CARRYING[0], "carry2": CARRYING[1], "red_obj": RED_OBJ, "red_seen": RED_SEEN,
       "drown_start": DROWN_START, "one_prev": ONE_PREV, "after_object": drown_step, "draw_hook": draw_hook,
       "draw_rest": DRAW_SITE + 8},
        why="the front group drawn heroes first: their sprites written in the vblank")
    rom.write(GROUP_START + 2, code.to_bytes(4, "big"), expect=before.to_bytes(4, "big"),
              why="the front group starting: the heroes drawn first")
    rom.write(DRAW_SITE, GAME_DRAW, expect=bytes(rom.data[DRAW_SITE:DRAW_SITE + 8]),
              why="drawing: the game's own instructions back (hero-big-art's hook only for the objects that need it)")
    rom.write(AFTER_OBJECT, GAME_AFTER, expect=bytes(rom.data[AFTER_OBJECT:AFTER_OBJECT + 8]),
              why="drawing loop: the game's own step after each object back (drown-in-front's only through `one`)")
    rom.write(OUT_OF_ROOM, bytes([0x65, (OBJECT_DONE - OUT_OF_ROOM - 2) & 0xFF]), expect=bytes.fromhex("65C4"),
              why="drawing: an object with no room left skipped (not the group's end mid-loop)")
    assert rom.u16(OBJECT_DONE) == 0x4E75
    for pat in BIG_RETURN:
        at = bytes(rom.data).find(pat)
        assert at > 0 and bytes(rom.data).find(pat, at + 1) < 0, pat.hex()
        k = len(pat) - 6 if len(pat) == 8 else 2
        rom.write(at + k, drown_step.to_bytes(4, "big"), expect=AFTER_OBJECT.to_bytes(4, "big"),
                  why="hero-big-art: the loop's return it looks for / goes back to is `one`'s (drown-in-front's step)")
    step = rom.u32(STEP_SITES[0] + 2)
    watch = rom.place_code("""
| the animation step: an object other than a hero taking a player 2 frame (0x800-0xFFF) may be Red
    cmpi.w #0x800,%%d0
    bcs 1f
    cmpi.w #0x1000,%%d0
    bcc 1f
    cmpa.l #0x%(h1)X+0x100000,%%a5
    beq 1f
    cmpa.l #0x%(h2)X+0x100000,%%a5
    beq 1f
    move.b #%(hold)d,0x%(red_seen)X
1:  jmp 0x%(step)X
""" % {"h1": HEROES[0], "h2": HEROES[1], "hold": RED_HOLD, "red_seen": RED_SEEN, "step": step},
        why="animation step: Red may be about (a player 2 frame on another object)")
    for site in STEP_SITES:
        rom.write(site + 2, watch.to_bytes(4, "big"), expect=step.to_bytes(4, "big"),
                  why="animation step: watched for Red")
