"""Original map routes and complete, deterministic small-map objectives."""

from cases import Case
from formats import (
    DUKE, DUKE_ADDONS, FIRE, JUMP, NAM, NWINTER, PFIRE, PJUMP, PS, PUSE,
    RA, RR, USE, VACA, WW2GI, Room, inp, key, strip,
)
from scenarios.campaigns import vent, winter
from scenarios.progression import finish


def objective(g):
    # Actor, extra delay after using the switch, death tick and exit tick.
    actor, delay, death, exit_tick = {
        DUKE: (1680, 16, 205, 326), NWINTER: (1680, 16, 205, 326),
        VACA: (2120, 7, 196, 326), NAM: (1680, 0, 105, 346),
        WW2GI: (1680, 0, 115, 382), RR: (4162, 0, 146, 316), RA: (4162, 0, 143, 319),
    }[g]
    rr = g in (RA, RR)
    card = g in (DUKE, VACA, NWINTER)
    room = strip([-2048, 800 if rr else 1670, 1600 if rr else 3100, 8450, 13500])
    door = room.sectors[1]
    door.tag, door.extra, door.ceil = 20, 768, 0
    room.sectors[3].tag = -1
    room.spr(actor, x=3700 if g in (DUKE, NWINTER) else 5250, size=25 if rr else 40)
    if rr:
        room.spr(60, x=205, tag=100).spr(34, x=1300, tag=1)
        goals = ("sp1_pic.start=60", "sp1_stat.at7=1024")
    else:
        switch = 130 if card else 134
        room.spr(2, tag=71, x=2170)
        room.spr(switch, x=592, z=-7400, flags=400, angle=1024, tag=71, size=32)
        goals = (f"sp2_pic.start={switch}", f"sp2_pic.at46={switch+1}")
        if card:
            room.spr(60, x=204)
            goals += ("sp3_stat.at7=1024",)
    room.spr(28, x=253)
    run = 177 if g in (DUKE, NWINTER, WW2GI) else 107
    seq = inp(34) + key(USE, 66+delay) + inp(123, b=FIRE) + inp(14) + inp(run, 1880, b=FIRE) + inp(149)
    return Case(
        g, "objective", "routes",
        "Unlock the door, kill the guard and reach the exit" if card or rr
        else "Operate the door switch, kill the guard and reach the exit",
        room, seq, dict(episode=DUKE_ADDONS.get(g, 0)),
        (*goals, "weapon.at7=2", "ceil1.start=0", "ceil1.min=-32768", "sector.distinct=4",
         f"sp0_hp.at{death-1}>0", f"sp0_hp.at{death}<0", "ammo2.spent>0",
         "hp.end>0", "sector.end=3", *finish(exit_tick, 0, 1)),
    )


def wakeups():
    # Both recordings start at the same spot in E2L5. Only the actor switch
    # changes. The fire animations and ammunition all activate before combat.
    for quiet in (0, 1):
        label = "-quiet" if quiet else ""
        if quiet:
            watch = (466, 463, 464)
            goals = ("sp466_flags.at8=0", "sp466_flags.at9=128", "sp464_flags.at25=0",
                     "sp464_flags.at26=128", "hp.min=100", "x.end=7603")
        else:
            watch = (302, 463, 132)
            goals = ("sp302_stat.at7=2", "sp302_stat.at8=1", "sp132_pic.start=4162",
                     "sp132_stat.at426=2", "sp132_stat.at427=1", "hp.at478=100", "hp.at479=81",
                     "hp.at701=72", "hp.at780=63", "hp.at939=44", "hp.end=44")
        yield Case(
            RR, "spawn-e2l5" + label, "routes", "Wait for the fires to start, approach the opening and shoot",
            None, inp(180) + inp(64, -1000, -80) + inp(17, b=USE) + inp(26, b=FIRE),
            dict(episode=1, level=4, monsters=quiet),
            ("sp463_pic.start=1495", "sp463_flags.at9=4", "sp463_flags.at10=132",
             "sector.start=929", "sector.distinct=1", "ammo1.spent=2", *goals),
            watch=watch, render=True,
        )


def routes(g):
    if g == RR:
        yield from wakeups()
    if g == DUKE:
        yield vent()
    if g == NWINTER:
        yield winter()
    if g != PS:
        yield objective(g)
    if g in (DUKE, NWINTER):
        pic, kill, drop, pickup, armor = (2000, 145, 145, 279, 75) if g == DUKE else (4000, 61, 285, 292, 100)
        yield Case(
            g, "pickup-drop", "actors", "Kill a guard, follow the dropped armor and collect it",
            Room().spr(pic, x=2320, angle=0, size=40).spr(28, x=200),
            inp(57) + inp(146, b=FIRE) + inp(65) + inp(38, 1160) + inp(60),
            dict(episode=DUKE_ADDONS.get(g, 0)),
            (f"sp0_hp.at{kill-1}>0", f"sp0_hp.at{kill}<0", f"tile54.at{drop-1}=0",
             f"tile54.at{drop}=1", f"tile54.at{pickup-1}=1", f"tile54.at{pickup}=0",
             f"p_116.at{pickup-1}=0", f"p_116.at{pickup}={armor}"),
        )
    if g in (DUKE, RR, WW2GI, NWINTER):
        level, watch, goals = {
            DUKE: (4, (372,), ("sector.start=187", "sector.end=186", "sp372_pic.start=28",
                                "sp372_stat.at27=1024", "weapon.at27=2", "ammo2.gain=20", "ammo2.spent=6")),
            RR: (4, (301,), ("sector.distinct=3", "sector.end=927", "sp301_pic.start=28",
                              "sp301_stat.at37=1024", "weapon.at37=2", "ammo2.gain=20", "ammo2.spent=10")),
            WW2GI: (3, (48,), ("sector.distinct=3", "sp48_pic.start=22", "sp48_stat.at55=1024",
                                "weapon.at55=3", "ammo3.gain=60", "ammo3.spent=34")),
            NWINTER: (1, (39, 40), ("sector.start=134", "sector.at262=108", "sector.end=109",
                                    "sp40_pic.start=3841", "sp40_hp.min=75", "sp39_pic.at63=2595",
                                    "sp39_stat.at63=4", "ammo1.spent=24")),
        }[g]
        seq = (inp(16) + inp(40, 1350, 500) + inp(25, b=FIRE) + key(USE, 18) + inp(70, y=-1220, b=JUMP)
               + inp(63, a=12, b=FIRE) + inp(24, b=USE) + inp(28, 1300, -500, b=JUMP)
               + inp(48, a=-5, b=FIRE) + inp(25))
        yield Case(
            g, f"route-e2l{level+1}", "routes",
            "Cross the snowfield while firing" if g == NWINTER else "Collect a weapon and fight across the level",
            None, seq, dict(episode=1, level=level), goals, watch=watch, render=(g == RR),
        )
    if g == RA:
        seq = (inp(12) + inp(7, a=40) + inp(1, a=32) + inp(65, 1650, -680, b=JUMP)
               + inp(51, 1600, b=USE) + inp(18) + inp(7, a=40) + inp(1, a=26)
               + inp(21, y=1100, b=JUMP) + inp(37) + key(USE, 13)*3 + inp(90, b=FIRE))
        yield Case(
            g, "route-e1l1", "routes", "Jump across the yard, approach the key and fire", None, seq,
            goals=("sector.distinct=4", "sector.at137=676", "sector.end=677", "sp716_pic.start=60",
                   "sp716_stat.at45=1", "ammo1.spent=5"), watch=(716,),
        )
    if g in (NAM, VACA):
        if g == NAM:
            episode, level, x, y, watch = 1, 2, 1153, -990, 595
            turn = inp(5, a=-40) + inp(1)
            goals = ("sector.at257=434", "sp595_pic.start=2000", "sp595_stat.at349=1",
                     "hp.min=3", "hp.end=10", "ammo1.spent=29")
        else:
            episode, level, x, y, watch = 2, 5, 506, -1433, 608
            turn = inp(4, a=-40) + inp(1, a=-38)
            goals = ("sector.distinct=3", "sp608_pic.start=1715", "sp608_pic.at112=1680",
                     "sp608_hp.start=30", "sp608_hp.at170=21", "hp.end=58", "ammo1.spent=38")
        seq = (inp(16) + turn + inp(29) + inp(84, x, y, b=JUMP | FIRE) + inp(55, b=FIRE)
               + key(USE, 32) + inp(50, x, y, b=FIRE) + inp(42, y=-970, a=6, b=FIRE)
               + inp(29, -x, -y) + key(USE, 64))
        yield Case(
            g, f"route-e{episode+1}l{level+1}", "routes", "Advance under fire and retreat on skill three",
            None, seq, dict(episode=episode, level=level, skill=3), goals, watch=(watch,),
        )
    if g == PS:
        for level, side, goals in (
            (2, 65, ("sector.distinct=7", "sector.start=95", "sector.at341=42", "sector.end=42")),
            (3, -65, ("ammo2.at124=0", "ammo2.at125=120", "hp.at234=800", "hp.at235=728")),
        ):
            seq = (inp(28) + inp(19, side, 58) + inp(24, a=-2) + inp(100, y=-86, b=PFIRE)
                   + inp(1, b=PUSE) + inp(64, y=-81, b=PJUMP | PFIRE) + inp(45, a=-2, b=PFIRE)
                   + inp(66, x=81) + inp(22))
            yield Case(
                g, f"route-level-{level}", "routes",
                "Traverse seven sectors" if level == 2 else "Pick up M60 ammo and take a hit",
                None, seq, dict(level=level), goals,
            )
