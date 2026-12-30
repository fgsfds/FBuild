from cases import Case
from formats import DUKE, PS, USE, Room, Sector, inp, key, strip


def mechanisms(g):
    if g == PS:
        return
    duke = g == DUKE

    def make(n, desc, r, seq, goal, group="machinery"):
        return Case(g, n, group, desc, r, inp(19) + seq + inp(40), {}, tuple(goal.split()))

    use = key(USE, 80)
    go = inp(59, 1110)
    for tag, n in [(20, "ceiling"), (21, "floor"), (22, "split")]:

        def doorway():
            r = strip([-2048, 800, 1600, 8700])
            s = r.sectors[1]
            s.tag = tag
            s.extra = 768
            s.floor = s.ceil = {20: 0, 21: -32768, 22: -16384}[tag]
            return r

        goal = {20: "ceil1.min<-28672", 21: "floor1.max>-3072", 22: "ceil1.min<-28672 floor1.max>-3072"}[
            tag
        ]
        yield make(
            "door-" + n,
            "Open a " + n + " door and walk through",
            doorway(),
            use + go,
            goal + " sector.max=2",
        )
        end = {20: "ceil1.end=0", 21: "floor1.end=-32768", 22: "floor1.end=-16384 ceil1.end=-16384"}[tag]
        yield make(
            "door-" + n + "-close",
            "Open then close a " + n + " door from outside",
            doorway(),
            use + use,
            goal + " " + end,
        )
    for tag, n in [
        (16, "platform-down"),
        (17, "platform-up"),
        (18, "elevator-down"),
        (19, "elevator-up"),
    ]:
        r = strip([-2048, 2570, 9500])
        s = r.sectors[0]
        s.tag = tag
        s.extra = 384
        diff = 12288 if tag % 2 == 0 else -12288
        r.sectors[1].floor = diff
        r.sectors[1].ceil += diff
        yield make(
            n,
            "Ride a " + n.replace("-", " ") + " then walk off it",
            r,
            use + inp(77, 1080),
            f"floor.end={diff} sector.max=1 z.range>9800 "
            + (f"ceil.end={diff - 32768} ceil.range>11000" if tag >= 18 else "ceil.range=0"),
        )
    r = strip([-2048, 1200, 9300])
    r.sectors[1].tag = 32767
    yield make(
        "secret-return",
        "Enter a secret, back out and enter again",
        r,
        inp(32, 1100) + inp(35, -1060) + inp(30, 1060),
        "tag1.start=32767 tag1.end=0 sector.at60=1 sector.at87=0 sector.end=1",
        "progression",
    )
    r = Room([Sector(x2=3950), Sector(x1=7700, x2=13700)])
    r.spr(1, x=1050, tag=7, hi=25, angle=0).spr(1, x=9400, tag=7, hi=25, angle=512)
    yield make(
        "teleport",
        "Transport across the map and inherit the destination angle",
        r,
        inp(55),
        "sector.end=1 angle.end=512 x.end>7600",
    )
    r = strip([-2048, 1050, 3250, 7000])
    r.sectors.append(Sector(x1=8000, x2=14800))
    r.spr(1, x=1840, tag=7, hi=25, angle=0).spr(1, x=9770, tag=23, hi=25, angle=1024)
    yield make(
        "one-way",
        "Run across a one-way teleporter and stay at the destination",
        r,
        go,
        "sector.end=3 x.end>9300 angle.end=1024",
    )
    for angle, label, goal in [(0, "east", "sp1_x.max>2900"), (1536, "north", "sp1_y.min<-1500")]:
        r = Room([Sector(extra=480)]).spr(1, x=3300, tag=24, angle=angle).spr(40, x=1950)
        yield make(
            "conveyor-" + label, "Watch a conveyor carry an ammunition box " + label, r, inp(160), goal
        )
    r = Room([Sector(extra=480)]).spr(1, x=4100, tag=24, angle=0).spr(40, x=1700)
    yield make(
        "conveyor-resist",
        "Move against a conveyor then release movement",
        r,
        inp(48, -1750) + inp(160),
        "x.min<-500 sp1_x.max>2700",
    )
    switch = 134 if duke else 86

    def control(r, style=switch, tag=71, hi=0):
        return r.spr(style, x=592, z=-7400, flags=16 | 128 | 256, angle=1024, tag=tag, hi=hi, size=32)

    def target():
        r = strip([-2048, 1670, 3100, 8500])
        s = r.sectors[1]
        s.tag = 20
        s.extra = 768
        s.ceil = 0
        return r.spr(2, tag=71, x=2170)

    for style, n in [
        (switch, "switch"),
        (162 if duke else 121, "dip"),
        (1111 if duke else 125, "hand" if duke else "tech"),
    ]:
        if n == "tech":
            continue
        r = control(target(), style, hi=int(n == "dip"))
        yield make(
            n + "-door",
            "Use a " + n + " switch to open a remote door",
            r,
            use + inp(15, y=1100) + go,
            "sp1_pic.distinct>=2 ceil1.min<-27000 sector.max=2",
            "switches",
        )
    r = control(target())
    yield make(
        "switch-twice",
        "Toggle a door using two separate presses",
        r,
        use + use,
        "sp1_pic.distinct>=2 ceil1.min<-29000 ceil1.end=0",
        "switches",
    )
    r = control(target(), 162 if duke else 121, hi=1).spr(
        162 if duke else 121, x=600, y=-1750, z=-7400, flags=16 | 128 | 256, tag=71, hi=1
    )
    yield make(
        "dip-wrong",
        "Set a dip switch to the wrong value for its puzzle",
        r,
        use + go,
        "sp1_pic.distinct>=2 ceil1.range=0 sector.max=0",
        "switches",
    )
    r = control(target(), tag=72)
    yield make(
        "wrong-channel",
        "Flip a switch that is wired to a different channel",
        r,
        use + go,
        "sp1_pic.distinct>=2 ceil1.range=0 x.max<1670",
        "switches",
    )
    r = target().spr(3, x=500, tag=71, hi=1, angle=512)
    yield make(
        "pressure-pad",
        "Trigger the door by standing on a one-use pressure pad",
        r,
        inp(64) + go,
        "ceil1.min<-29000 sector.max=2",
        "switches",
    )
    r = control(Room()).spr(9, x=3740, tag=71, hi=1680 if duke else 4162)
    yield make(
        "spawn-switch",
        "Use a switch that brings an enemy into the room",
        r,
        use + inp(76),
        "sp0_pic.distinct>=2 enemycount.start=0 enemycount.max>0",
        "switches",
    )
    for tag, n, z in [
        (31, "floor", -12000),
        (32, "ceiling", -16384),
        (25, "crusher", -30000),
        (12, "light", -15000),
    ]:
        r = (
            control(Room([Sector(extra=128 if tag == 25 else 480)]))
            .spr(2, x=3340, tag=71)
            .spr(
                1,
                x=4300,
                z=z,
                tag=tag,
                hi=71 if tag == 12 else 64,
                angle=1536,
                shade=-20 if tag == 12 else 28,
            )
        )
        goal = {
            31: "floor.range>10000",
            32: "ceil.range>10000",
            25: "ceil.range>17000 hp.min<=0",
            12: "light.range>0",
        }[tag]
        yield make(
            "control-" + n,
            "Operate the " + n + " with a wired switch",
            r,
            use + inp(87),
            goal,
            "switches",
        )
    if duke:
        for got in (True, False):
            r = control(target(), 130)
            if got:
                r.spr(60, x=200, pal=0)
            yield make(
                "key-" + ("unlock" if got else "denied"),
                "Try the blue access panel " + ("with" if got else "without") + " the card",
                r,
                inp(15) + use + go,
                "ceil1.min<-27000 sector.end=2" if got else "ceil1.range=0 sector.end=0",
                "switches",
            )
    if not duke:
        return
    r = (
        Room()
        .spr(502, x=550, z=-6900, flags=16 | 128 | 256, hi=23)
        .spr(621 if duke else 1134, x=3500, y=800, z=-13800, tag=23, flags=257)
    )
    yield make(
        "camera",
        "View a linked camera then release the monitor",
        r,
        key(USE, 42) + inp(35, 1260) + key(USE, 13),
        "sp0_owner.distinct>=2 x.max>660",
        "switches",
    )
