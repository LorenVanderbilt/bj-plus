NAME = "goal-enemies-vanish"
DESCRIPTION = "Goal: the enemies blink out as the HUD crumbles (no points, no sound)"

# At a goal the enemies went on as before: the user's goal_live (2026-11-25) had a bazooka lizard (kind 0x109) bobbing
# in the corner through the tally, rumbling (sound 0x44) and flickering its trail of parts. Now, from the frame
# hud-crumble starts (a hero grabbing the goal: GOAL_STATE) and while it runs, every live enemy object (kind, +0x2E,
# 0x100-0x1FF, the range the touch kill takes as enemies) is freed as the game frees an object (+0x28 cleared): gone
# that frame, no points, no sound. Parts of an enemy that are objects of their own (the lizard's trail) free
# themselves once their owner is gone.
#
# It runs at the HUD's turn each frame (HUD_ENTRY), before what's there (stage-wipe, hud-crumble, hud: while
# crumbling, hud-crumble leaves without returning).
HUD_ENTRY = 0x4E4B8            # jsr <the HUD's frame code> ; nop
CRUMBLE = 0x10E8D0             # hud-crumble's step (0 = not crumbling)
HEROES = [0x104068, 0x1040E8]  # each hero's state byte
GOAL_STATE = 45
OBJECTS = range(0x104100, 0x106000, 0x80)   # every object slot after the two heroes'
DRAWN = 0x28                   # nonzero: the object is in use
KIND = 0x2E
ENEMIES = (0x100, 0x200)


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
    clr.b %(drawn)d(%%a0)               | freed, as the game frees an object
3:  lea 0x80(%%a0),%%a0
    dbf %%d1,2b
    movem.l (%%sp)+,%%d0-%%d1/%%a0
9:  jmp 0x%(before)X
""" % {"before": before, "crumble": CRUMBLE, "goal": GOAL_STATE, "hero1": HEROES[0], "hero2": HEROES[1],
       "first": OBJECTS[0], "count": len(OBJECTS), "drawn": DRAWN, "kind": KIND, "lo": ENEMIES[0], "hi": ENEMIES[1]},
        why="goal: the enemies blink out as the HUD crumbles")
    rom.write(HUD_ENTRY + 2, code.to_bytes(4, "big"), expect=before.to_bytes(4, "big"),
              why="the HUD's turn: at a goal, the enemies freed")
