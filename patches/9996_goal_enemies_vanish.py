NAME = "goal-enemies-vanish"
DESCRIPTION = "Goal: the enemies blink out as the HUD crumbles (no points, no sound)"

# At a goal, the enemies on screen blink out as the HUD crumbles.
#
# The enemies used to carry on through the goal's tally. A bazooka lizard (kind 0x109) kept bobbing in a corner,
# rumbling (sound 0x44) and flickering its trail of parts. Now every live enemy object is freed the way the game
# frees an object, by clearing +0x28, from the frame hud-crumble starts and for as long as it runs. That is when a
# hero grabs the goal (GOAL_STATE). An enemy is any kind (+0x2E) from 0x100 to 0x1FF, the range the touch kill takes
# as enemies. They give no points and make no sound. Parts of an enemy that are objects of their own, such as the
# lizard's trail, free themselves once their owner is gone. An enemy Blue is carrying is left alone: grabbing the
# goal throws it (vine-drop), and it flies off on its own, so it runs CARRIED_CODE or THROWN_CODE.
#
# The check runs at the HUD's turn each frame (HUD_ENTRY), ahead of stage-wipe, hud-crumble and hud, because
# hud-crumble leaves without returning while it crumbles.
HUD_ENTRY = 0x4E4B8            # jsr <the HUD's frame code> ; nop
CRUMBLE = 0x10E8D0             # hud-crumble's step (0 = not crumbling)
HEROES = [0x104068, 0x1040E8]  # each hero's state byte
GOAL_STATE = 45
OBJECTS = range(0x104100, 0x106000, 0x80)   # every object slot after the two heroes'
DRAWN = 0x28                   # nonzero: the object is in use
KIND = 0x2E
ENEMIES = (0x100, 0x200)
CODE = 0x04                    # the object's code (a long)
CARRIED_CODE = 0x466B6         # an enemy held over a hero's head
THROWN_CODE = 0x46942          # ... and thrown


def apply(rom):
    assert rom.u16(HUD_ENTRY) == 0x4EB9 and rom.u16(HUD_ENTRY + 6) == 0x4E71
    before = rom.u32(HUD_ENTRY + 2)
    code = rom.place_code("""
    tst.w 0x%(crumble)X                 | the HUD crumbling, or a hero grabbing the goal: the enemies go
    bne 1f
    cmpi.b #%(goal)d,0x%(hero1)X
    beq 1f
    cmpi.b #%(goal)d,0x%(hero2)X
    bne 9f
1:  movem.l %%d0-%%d1/%%a0,-(%%sp)
    lea 0x%(first)X,%%a0
    move.w #%(count)d-1,%%d1
2:  tst.b %(drawn)d(%%a0)
    beq 3f
    move.w %(kind)d(%%a0),%%d0
    cmpi.w #0x%(lo)X,%%d0
    bcs 3f
    cmpi.w #0x%(hi)X,%%d0
    bcc 3f
    cmpi.l #0x%(carried)X,%(code)d(%%a0)   | (not one being carried or thrown)
    beq 3f
    cmpi.l #0x%(thrown)X,%(code)d(%%a0)
    beq 3f
    clr.b %(drawn)d(%%a0)               | freed, as the game frees an object
3:  lea 0x80(%%a0),%%a0
    dbf %%d1,2b
    movem.l (%%sp)+,%%d0-%%d1/%%a0
9:  jmp 0x%(before)X
""" % {"before": before, "crumble": CRUMBLE, "goal": GOAL_STATE, "hero1": HEROES[0], "hero2": HEROES[1],
       "first": OBJECTS[0], "count": len(OBJECTS), "drawn": DRAWN, "kind": KIND, "lo": ENEMIES[0], "hi": ENEMIES[1],
       "code": CODE, "carried": CARRIED_CODE, "thrown": THROWN_CODE},
        why="goal: the enemies blink out as the HUD crumbles")
    rom.write(HUD_ENTRY + 2, code.to_bytes(4, "big"), expect=before.to_bytes(4, "big"),
              why="the HUD's turn: at a goal, the enemies freed")
