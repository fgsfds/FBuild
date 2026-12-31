from cases import Case
from formats import DUKE, FIRE, PS, RA, Room, Sector, Wall, inp, key, strip


def scenery(g):
    if g == PS:
        return
    dk = g == DUKE

    def make(n, desc, r, s, goal, group="scenery"):
        return Case(g, n, group, desc, r, inp(53) + s + inp(55), {}, tuple(goal.split()))

    shots = key(FIRE, 11) * 6
    for dt, n in (
        [
            (1238, "barrel"),
            (954, "bottle"),
            (981, "hydrant"),
            (556, "chair"),
            (916, "extinguisher"),
            (563, "fountain"),
            (569, "toilet"),
            (342, "panel"),
        ]
        if dk
        else [(1282, "bottle")]
        + (
            [(1824, "glass-prop"), (2123, "window"), (8099, "linked-prop"), (8679, "sign")]
            if g == RA
            else []
        )
    ):
        r = Room().spr(
            dt,
            x=1920,
            z=-7700 if n not in ("barrel", "chair") else 0,
            flags=257 | (128 if n not in ("barrel", "chair") else 0),
            size=52,
        )
        yield make(
            "shoot-" + n,
            "Shoot a " + n.replace("-", " ") + " with a pistol",
            r,
            shots,
            "ammo1.spent>0 sp0_object.distinct>1"
            if n != "barrel"
            else "ammo1.spent>0 sp0_stat.has1024=1",
        )
    r = strip([-2048, 1810, 8192])
    for e in [(0, 1), (1, 3)]:
        r.walls[e] = Wall(over=503 if dk else 1056, flags=1 | 16 | 64)
    yield make(
        "break-glass",
        "Shoot a glass partition and run through the opening",
        r,
        shots + inp(65, 1240),
        "wflag1.distinct>=2 sector.max=1",
    )
    if g == RA:
        for tile, broken in [(7633, 5028), (7634, 5042)]:
            r = Room().spr(tile, x=2060, flags=257, size=48)
            yield make(
                "barrel-" + str(tile),
                "Break an expansion barrel and verify the exploded state",
                r,
                shots,
                f"sp0_pic.has{broken}=1",
            )
    if dk:
        r = Room().spr(1238, x=910, flags=257, size=48).spr(1238, x=1100, y=380, flags=257, size=48)
        yield make(
            "barrel-chain",
            "Shoot one of two exploding barrels to trigger a chain reaction",
            r,
            key(FIRE, 15),
            "sp0_stat.has1024=1 sp1_stat.has1024=1",
        )
        r = Room().spr(1238, x=640, flags=257, size=48)
        yield make(
            "barrel-knockback",
            "Break a barrel at close range and observe blast impulse",
            r,
            shots,
            "hp.min<100 x.min<-32",
            "damage",
        )
    else:
        r = (
            Room()
            .spr(1282, x=1230, z=-7700, flags=385, size=40)
            .spr(1284, x=1920, z=-7700, flags=385, size=40)
        )
        yield make(
            "bottle-row",
            "Shoot through a row of glass bottles",
            r,
            shots,
            "sp0_object.distinct>1 sp1_object.distinct>1",
        )
    for tile, n in (
        [(1212, "vending-machine")] if dk else [(1291, "vending-machine"), (1294, "cola-machine")]
    ):
        r = Room([Sector(x2=1620)])
        r.walls[0, 1] = Wall(pic=tile)
        yield make("wall-" + n, "Shoot a wall-mounted " + n, r, shots, "wall1.distinct>1")
    r = Room([Sector(x2=1040)]).spr(23, x=225)
    yield make(
        "recoil",
        "Fire one explosive round toward a nearby wall from rest",
        r,
        key(FIRE, 48),
        "x.min<-120 hp.min<100",
        "damage",
    )
    r = Room().spr(1682 if dk else 4162, x=1800 if dk else 2950).spr(23, x=200)
    yield make(
        "projectile-enemy",
        "Strike an enemy with a rocket or explosive bolt",
        r,
        inp(12, b=FIRE) + inp(43),
        "sp0_hp.spent>0 ammo%d.spent>0" % (4 if dk else 5),
        "combat",
    )
    r = strip([-2048, 1580, 7500])
    r.walls[0, 1] = Wall(flags=64)
    r.walls[1, 3] = Wall(flags=64)
    r.spr(1680 if dk else 4162, x=5100)
    yield make(
        "bullet-block",
        "Shoot at an enemy behind a hitscan-blocking line",
        r,
        key(FIRE, 12) * 3,
        "sp0_hp.spent=0 ammo1.spent>0",
        "combat",
    )
    r = Room([Sector(x2=1510)]).spr(23, x=250).spr(1680 if dk else 4162, x=1320, y=490)
    yield make(
        "splash-side",
        "Catch an off-axis enemy in a wall explosion",
        r,
        inp(14, b=FIRE) + inp(9),
        "hp.min<100 sp1_hp.spent>0",
        "combat",
    )
