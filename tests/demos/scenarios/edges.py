"""Boundary conditions deliberately kept separate from ordinary movement and weapon demos."""

from cases import Case
from formats import (
    CROUCH,
    DUKE,
    FIRE,
    HOLO,
    HOLSTER,
    JET,
    JUMP,
    MEDKIT,
    NIGHT,
    PCROUCH,
    PFIRE,
    PJUMP,
    PS,
    RR,
    STEROID,
    USE,
    Room,
    Sector,
    Wall,
    inp,
    key,
    pweapon,
    strip,
    weapon,
)


def edges(g):
    ps = g == PS
    walk = 83 if ps else 1210
    jump, duck, fire = (PJUMP, PCROUCH, PFIRE) if ps else (JUMP, CROUCH, FIRE)

    def make(n, desc, r, s, goal, **kw):
        return Case(g, n, "edge cases", desc, r, s, kw, tuple(goal.split()))

    yield make(
        "angle-seam",
        "Turn one step from 2047 past angle zero",
        Room(angle=2047),
        inp(11) + inp(1, a=2) + inp(15),
        "angle.start=2047 angle.end<10",
    )
    yield make(
        "diagonal-cap",
        "Hold both velocity axes against a corner at high speed",
        Room([Sector(x2=2500, y2=2500)]),
        inp(20) + inp(83, walk * 2, walk * 2),
        "x.max<2500 y.max<2500 x.end>1750 y.end>1750",
    )
    yield make(
        "jump-duck",
        "Press crouch and jump together, then release only crouch",
        Room(),
        inp(18) + inp(12, b=jump | duck) + inp(15, b=jump) + inp(51),
        "z.range>3500",
    )
    r = strip([-2048, 1180, 2780, 8900])
    r.sectors[1].ceil = -10000 if ps else -8704
    yield make(
        "low-tunnel",
        "Duck under a lintel, try standing inside it and crawl out",
        r,
        inp(15) + inp(25, walk, b=duck) + inp(15) + inp(47, walk, b=duck) + inp(20),
        "sector.max=2 hp.min>0",
    )
    if ps:
        r = strip([-2048, 3000, 6000, 9000, 13000])
        for i, sec in enumerate(r.sectors):
            sec.floor = i * 76000
        for x in [250, 1100, 2090]:
            r.spr(5, x=x, tag=14)
        yield make(
            "fatal-fall",
            "Take three drops while weakened by venom and die on landing",
            r,
            inp(48, walk) + inp(62) + (inp(36, walk) + inp(67)) * 2,
            "sector.max=3 z.max>220000 hp.min<=0",
        )
    else:
        r = strip([-2048, 1024, 4700])
        r.sectors[1].floor = 505000
        yield make(
            "fatal-fall",
            "Go over a lethal drop and leave input idle after landing",
            r,
            inp(14) + inp(30, walk) + inp(207),
            "z.max>485000 hp.min<=0",
        )
    r = strip([-2048, 1000, 1600, 9800])
    r.walls[0, 1] = Wall(flags=1)
    r.start = (2300, 0)
    r.startsect = 2
    yield make(
        "one-sided-wall",
        "Reach a blocking wall from its open side, reverse and stop against it",
        r,
        inp(16) + inp(46, -walk) + inp(50, walk),
        "sector.min=0 sector.end=0 x.end<1010",
    )
    r = Room([Sector(x1=-3000, x2=4500, y1=-3500, y2=3500)])
    for y in [-720, 720]:
        r.spr(5 if ps else (1232 if g == DUKE else 74), x=1800, y=y, flags=257, size=24)
    yield make(
        "sprite-gap",
        "Pass exactly between two blocking props without lateral drift",
        r,
        inp(60, walk),
        "x.max>2400 y.range=0",
    )
    r = strip([-2048, 1450, 8192])
    r.sectors[1].floor = 74400
    yield make(
        "fall-fire",
        "Fire in midair and continue attacking on landing",
        r.spr(5, x=140, tag=28) if ps else r,
        inp(44) + inp(25, walk) + inp(48, b=fire) + inp(92),
        "ammo1.spent>0 z.range>68000 hp.min<" + ("800" if ps else "100"),
    )
    if not ps:
        r = Room().spr(40, x=330)
        yield make(
            "weapon-held",
            "Keep the weapon selector down during a pickup, then release it and fire",
            r.spr(28, x=1260),
            inp(38, 875, b=weapon(1)) + inp(45) + key(FIRE, 40),
            "ammo1.gain>0 weapon.has2=1 ammo2.spent>0",
        )
        yield make(
            "pistol-mid-holster",
            "Holster during a pistol shot, draw the weapon and fire again",
            Room(),
            inp(51) + key(FIRE, 2) + key(HOLSTER, 41) + key(HOLSTER, 39) + key(FIRE, 32) + key(FIRE, 40),
            "ammo1.spent>=2",
        )
        yield make(
            "trigger-blocked",
            "Hold fire against a muzzle-height wall while backing out",
            Room([Sector(x2=600)]),
            inp(50) + inp(48, b=FIRE) + inp(27, -walk, b=FIRE),
            "ammo1.spent>0 x.min<-1200",
        )
        r = Room().spr(23, x=180)
        r.sectors[0].x2 = 1040
        for sk in [1, 4]:
            yield make(
                "blast-skill-" + str(sk),
                "Apply the same explosion at difficulty " + str(sk),
                r,
                inp(53) + key(FIRE, 48),
                "hp.min<100 x.min<0",
                skill=sk,
            )
        r = Room().spr(55, x=140)
        yield make(
            "stimulant-repeat",
            "Try to activate the same timed stimulant again before it expires",
            r,
            inp(38) + key(STEROID, 85) + key(STEROID, 13) + inp(375),
            (
                "p_114.max=400 p_114.end=0"
                if g == DUKE
                else "p_304.max=400 p_304.end=0"
                if g == RR
                else "p_30e.max=400 p_30e.end=0"
            ),
        )
        for span, n in [(1638, "delta-block"), (2520, "sync-buffer")]:
            s = inp(span - 3) + inp(3, walk) + inp(4, walk, b=JUMP) + inp(26, walk) + inp(41)
            yield make(
                n,
                "Begin a running jump across the " + str(span) + "-input boundary",
                Room(),
                s,
                "x.at%d=0 x.end>1700 z.range>4000" % (span - 3),
            )
        r = Room().spr(1680 if g == DUKE else 4162, x=2430)
        yield make(
            "damage-interrupt",
            "Use the medkit while exchanging shots, then try it after depletion",
            r.spr(53, x=270),
            inp(75) + key(MEDKIT, 7) * 5 + key(FIRE, 6) * 8 + key(MEDKIT, 15) * 8,
            "hp.min<100 hp.gain>0",
        )
        r = strip([-2048, 1250, 2150, 9500])
        r.sectors[1].ceil = 0
        r.sectors[1].tag = 20
        yield make(
            "door-held",
            "Keep the use key held while opening the door",
            r,
            inp(17) + inp(10, walk) + inp(90, b=USE) + inp(56, walk),
            "ceil1.min<-30000 sector.end=2",
        )
        if g == DUKE:
            yield make(
                "night-expire",
                "Leave night vision running until the goggles switch off",
                Room().spr(59, x=140),
                inp(48) + key(NIGHT, 1680),
                "u_15a.max=1 u_15a.end=0",
            )
            yield make(
                "medkit-full",
                "Try a first-aid kit at full health",
                Room().spr(53, x=225),
                inp(38) + key(MEDKIT, 28),
                "p_c4.max=100 p_c4.end=100 hp.min=100",
            )
            yield make(
                "unprotected-slime",
                "Cross the same toxic surface without protective boots",
                Room([Sector(ft=200)]),
                inp(70) + inp(75, 540),
                "hp.min<100",
            )
        else:
            r = Room().spr(51, x=200).spr(57, x=420).spr(53, x=670)
            yield make(
                "food-full",
                "Attempt beer, food and whiskey at full health",
                r,
                inp(36) + key(HOLO, 18) + key(JET, 18) + key(MEDKIT, 40),
                "hp.min=100 sp0_stat.distinct>=2 sp1_stat.distinct>=2",
            )
            r = Room().spr(25, x=235).spr(43, x=440).spr(5317, x=2260)
            yield make(
                "saw-alternate",
                "Use both saw modes on a single target",
                r,
                inp(48) + key(FIRE, 35) + key(weapon(6), 32) + inp(50, 670, b=FIRE),
                "weapon.has6=1 weapon.has11=1 ammo6.spent>0 sp2_hp.spent>0",
            )
    else:
        yield make(
            "zero-frame-fire",
            "Issue fire with no elapsed game time, then fire in a normal input record",
            Room().spr(5, x=240, tag=28),
            inp(66) + inp(8, b=PFIRE, frames=0) + inp(15) + inp(20, b=PFIRE),
            "ammo1.at81=6 ammo1.spent>0",
        )
        yield make(
            "seven-frame-turn",
            "Batch seven ticks of movement and turning in one record",
            Room(),
            inp(5) + inp(1, 85, b=PJUMP, a=3, frames=7) + inp(45),
            "x.max>360 angle.max>=21 z.range>4000",
        )
        yield make(
            "empty-aim",
            "Request a ranged weapon during a melee attack while unarmed",
            Room(),
            inp(22, b=PFIRE) + key(pweapon(5), 46),
            "weapon.max=0",
        )
        for tag, item, n in [
            (18, 0, "heart"),
            (19, 1, "amulet"),
            (20, 3, "hand"),
            (21, 4, "eye"),
            (22, 2, "torch"),
            (23, 5, "mask"),
        ]:
            r = Room().spr(5, x=420, tag=tag)
            if tag == 18:
                r.spr(5, x=180, tag=14)
            yield make(
                "no-magic-" + n,
                "Honor a recorded " + n + " action with zero magic and check the DOS counter",
                r,
                inp(16, 66) + inp(21) + inp(1, item=item) + inp(60),
                f"magic.max=0 magic.end={-([500, 1000, 100, 500, 400, 200][item])} u_{24 + item:x}.max=1 u_{24 + item:x}.end=0",
            )
        yield make(
            "underwater-air-out",
            "Stay underwater past the last available breath",
            Room().spr(5, x=210, tag=80),
            inp(1220),
            "air.min=0 hp.min=0",
        )
        yield make(
            "ammo-no-gun",
            "Gather ammunition without a gun, then try to equip it",
            Room().spr(5, tag=6, x=340, hi=24),
            inp(24) + key(pweapon(1), 26) + inp(35, b=PFIRE),
            "weapon.max=0 ammo1.max>0 ammo1.spent=0",
        )
        r = Room([Sector(x2=12500)])
        for i in range(10):
            r.spr(5, x=490 + i * 780, tag=49)
        r.spr(5, x=8300, tag=20).spr(5, x=9070, tag=20)
        yield make(
            "item-twice",
            "Collect and use two severed hands with a full magic meter",
            r,
            inp(125, 78) + inp(1, item=3) + inp(23) + inp(1, item=3) + inp(32),
            "u_1b.max=2 u_1b.end=0 magic.spent=1000 magic.end=0",
        )
