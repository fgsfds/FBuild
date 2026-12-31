from cases import Case
from formats import PFIRE, PS, PUSE, Room, Sector, Wall, inp, key, strip


def temple(g):
    if g != PS:
        return

    def make(n, desc, r, seq, goal, group="machinery"):
        return Case(g, n, group, desc, r, inp(12) + seq + inp(30), {}, tuple(goal.split()))

    def door(t=1, hi=20, delay=False):
        r = strip([-2048, 830, 1720, 8400])
        s = r.sectors[1]
        s.tag = 8000 + t
        s.hi = hi
        s.floor = s.ceil = -32768 if t == 2 else 0
        if delay:
            r.sectors[0].tag = 21
            r.sectors[0].hi = hi
        return r

    press = key(PUSE, 27)
    go = inp(54, 81)
    for tag, n, goal in [(1, "ceiling", "ceil1.min<-29000"), (2, "floor", "floor1.max>-2500")]:
        yield make(
            "door-" + n,
            "Use a " + n + " door and walk through it",
            door(tag),
            press + go,
            goal + " sector.max=2",
        )
        yield make(
            "door-" + n + "-close",
            "Wait for a " + n + " door to close automatically",
            door(tag),
            press + inp(130),
            goal + (" ceil1.end=0" if tag == 1 else " floor1.end=-32768"),
        )
    for i, n in enumerate(["power", "time", "war", "earth"]):
        r = door(1, (1 << i) * 1000 + 23).spr(5, x=190, tag=45 + i)
        yield make(
            "unlock-" + n,
            "Collect the " + n + " key and use the locked door",
            r,
            press + go,
            "keys.max>0 ceil1.min<-29000 sector.end=2",
            "keys",
        )
    yield make(
        "key-missing",
        "Try a locked door without a key",
        door(1, 1023),
        press + go,
        "keys.max=0 ceil1.max=0 ceil1.min=0 sector.max=0",
        "keys",
    )
    yield make(
        "key-wrong",
        "Try a door while holding a different key",
        door(1, 1023).spr(5, x=220, tag=48),
        press + go,
        "keys.max>0 ceil1.min=0 sector.max=0",
        "keys",
    )
    yield make(
        "pressure-pad",
        "Enter a pressure pad and walk through its door",
        door(24, 20, True),
        inp(30) + go,
        "ceil1.min<-27000 sector.max=2",
        "switches",
    )
    r = door(24)
    r.walls[0, 1] = Wall(tag=7, hi=20)
    yield make(
        "wall-door",
        "Use a wall switch to open a channel-linked door",
        r,
        press + go,
        "ceil1.min<-28000 sector.max=2",
        "switches",
    )
    for tag, n in [(7, "lift-down"), (10, "lift-up"), (6, "single-lift")]:
        r = strip([-2048, 1460, 3780, 9800])
        s = r.sectors[1]
        s.tag = 4000 + tag
        s.hi = 51
        if tag == 6:
            s.floor = r.sectors[2].floor = 12800
        else:
            r.sectors[2].floor = 12800 if tag == 7 else -12800
        yield make(
            n,
            "Step onto a platform and ride to the next elevation",
            r,
            inp(26, 85) + inp(75) + inp(58, 76),
            "floor1.range>10000 z.range>8400 sector.max=2",
        )
    for t, name in [(95, "floor"), (97, "ceiling")]:
        r = Room().spr(5, tag=t, hi=4)
        yield make(
            "bob-" + name,
            "Observe a vertically oscillating " + name,
            r,
            inp(140),
            ("floor" if t == 95 else "ceil") + ".range>500",
        )
    for a, n, goal in [(0, "east", "x.max>1050"), (512, "south", "y.max>1050")]:
        yield make(
            "current-" + n,
            "Follow a current to the " + n,
            Room().spr(5, x=3140, tag=3089, angle=a),
            inp(136),
            goal,
        )
    r = strip([-2048, 1380, 8192])
    r.sectors[1].tag = 8033
    r.sectors[1].hi = 12
    r.sectors[1].ceil = -27968
    yield make(
        "crusher",
        "Enter a sector with an active crusher and wait inside",
        r,
        inp(34, 79) + inp(124),
        "ceil1.range>13000 hp.min<800",
        "traps",
    )
    r = Room().spr(5, x=2400, tag=96, hi=80)
    yield make("lava", "Take damage from a lava floor", r, inp(50, 76), "hp.min<800", "traps")
    for t, n in [(77, "arrow"), (71, "fireball")]:
        r = Room([Sector(tag=21, hi=22)]).spr(5, x=3900, z=-7090, tag=t, hi=22, angle=1024)
        yield make(
            "trap-" + n,
            "Trigger a " + n + " trap by stepping on a plate",
            r,
            inp(210),
            "hp.min<800",
            "traps",
        )
    for t, n in [(76, "cauldron"), (90, "drum")]:
        r = Room().spr(5, x=2200, tag=t, hi=3, flags=257, size=64).spr(5, x=200, tag=29)
        yield make(
            "break-" + n,
            "Shoot a " + n + " with sustained M-60 fire",
            r,
            inp(48) + inp(19, b=PFIRE, target=0) + inp(52),
            "ammo2.spent>0 " + ("sp0_stat.has1024=1" if t == 76 else "sp0_flags.has32768=1"),
            "scenery",
        )
    r = (
        Room()
        .spr(5, x=1830, tag=76, hi=1, flags=257, size=64)
        .spr(5, x=2140, y=205, tag=75, hi=2, flags=257, size=64)
        .spr(5, x=275, tag=29)
    )
    yield make(
        "chain-reaction",
        "Detonate a cauldron next to an explosive target",
        r,
        inp(45) + inp(96, b=PFIRE, target=0),
        "sp0_stat.distinct>1 sp1_stat.distinct>1",
        "scenery",
    )
    r = Room([Sector(x2=14200, y1=-5500, y2=5500)]).spr(5, tag=101, x=3400)
    yield Case(
        g,
        "curse-transform",
        "combat",
        "Receive a mummy curse, attack while transformed and return to normal",
        r,
        inp(610) + inp(92, b=PFIRE) + inp(90),
        {},
        ("weapon.has7=1", "weapon.end=0", "anim.has13=1", "hp.end>0"),
    )
    yield Case(
        g,
        "curse-walk",
        "combat",
        "Move and turn while mummified before using the curse attack",
        r,
        inp(383) + inp(39, -67, 40, a=-5) + inp(90, b=PFIRE) + inp(95),
        {},
        ("weapon.at400=7", "x.min<-340", "angle.range>200", "weapon.end=0"),
    )
    r = (
        Room([Sector(x2=14200, y1=-5500, y2=5500)])
        .spr(5, tag=101, x=3400, y=-555)
        .spr(5, tag=101, x=3710, y=555)
    )
    yield Case(
        g,
        "curse-death",
        "combat",
        "Remain cursed under sustained attack from two mummies",
        r,
        inp(643),
        {},
        ("weapon.has7=1", "hp.min=0"),
    )
