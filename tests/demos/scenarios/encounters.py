"""Focused controls for edition-specific actors, drops and level geometry."""

from cases import Case
from formats import DUKE_ADDONS, FIRE, NAM, NWINTER, RA, RR, USE, VACA, WW2GI, Room, inp, key, strip


def strengthen(q):
    """Add checks to shipped scenarios without changing their inputs or maps."""
    g, name = q.g, q.name
    if name in ("exit", "exit-timed"):
        q.goals += ("mode.start=0", "mode.end=8", "nextlevel.start=0", "nextlevel.end=1")
    if ((g == RA and name == "ai-tornado") or
        (g == NWINTER and name in ("ai-battlelord", "ai-battlelord-guard", "ai-overlord", "ai-cycloid-emperor"))):
        q.group = "inactive"
        q.description = "Check that this inherited actor has no attack script in this edition"
        q.goals += ("sp0_hp.min=-1", "sp0_hp.max=-1", "hp.min=100", "sp0_x.range=0", "sp0_y.range=0")
    if g == RR and name == "ai-tornado":
        q.goals += ("sp0_x.range>4000", "sp0_y.range>4000", "hp.min<100")
    if g == NWINTER and name == "campaign-e2l7":
        q.watch = (450, 453, 454)
        for i in q.watch:
            q.goals += (f"sp{i}_pic.start=3805", f"sp{i}_stat.max=0", f"sp{i}_x.range=0", f"sp{i}_y.range=0")
    if g == NAM and name == "sniper-rifle":
        q.goals += ("ammo11.at87=20", "ammo11.at88=19", "ammo11.at119=18", "ammo11.at150=17")
    if g == NAM and name == "airstrike":
        q.goals += ("sp2_pic.at19=51", "sp2_z.at19=-22256", "sp2_z.at32=-1143",
                    "sp0_pic.at33=1890", "hp.at34=36")
    if g == WW2GI and name == "colt-1911":
        q.goals += ("tile2595.at120=0", "tile2595.at121=1", "tile2595.max=1", "ammo7.spent=7")
    return q


def encounters(g):
    if g not in DUKE_ADDONS:
        return
    opts = dict(episode=DUKE_ADDONS[g])
    if g == NWINTER:
        for pic in (3797, 3805, 3821):
            yield Case(
                g, f"scenery-{pic}", "scenery", f"Approach and shoot decoration {pic} without waking a Duke 64 actor",
                Room().spr(pic, x=3550, size=40, flags=257),
                inp(85) + inp(42, 1200) + inp(62, b=FIRE) + inp(89), opts,
                (f"sp0_pic.start={pic}", "sp0_pic.range=0", "sp0_stat.max=0", "sp0_hp.end=-1",
                 "sp0_x.range=0", "ammo1.spent>0", "hp.end=100"),
            )
    for pic, name, health, dead in (
        ((3800, "uzi-elf", 50, 115), (4000, "gun-elf", 75, 104))
        if g == NWINTER else ((2120, "island-dragon", 50, 102),)
    ):
        yield Case(
            g, f"defeat-{name}", "actors", f"Take damage from the {name.replace('-', ' ')}, kill it and wait for the corpse",
            Room().spr(pic, x=2800, size=40).spr(28, x=210),
            inp(76) + inp(285, b=FIRE) + inp(240), opts,
            (f"sp0_hp.start={health}", "hp.at76<100", "ammo2.spent>0", "sp0_hp.at80<0",
             f"sp0_flags.at{dead}=0", "sp0_hp.end=0", "hp.end>0"),
        )
    if g == VACA:
        for delay, passes in ((8, True), (19, False)):
            room = strip([-2048, 2140, 3840, 9500])
            door = room.sectors[1]
            door.tag, door.extra, door.ceil = 20, 768, 0
            room.spr(3400, x=1570).spr(2, x=2620, tag=71)
            room.spr(134, x=592, z=-7400, angle=1024, flags=400, tag=71)
            yield Case(
                g, "ball-through-door" if passes else "ball-blocked", "scenery",
                "Push a beach ball through a closing door" if passes else "Push the ball after the same door shuts",
                room, inp(24) + key(USE, 58) + key(USE, delay) + inp(54, 1640) + inp(135), opts,
                ("ceil1.min<-30000", "ceil1.end=0", "sp2_pic.distinct=2", "sector.max=0", "x.end<2140")
                + (("sp0_sector.at111=1", "ceil1.at111=-4096", "sp0_sector.at119=2", "sp0_x.end>3800")
                   if passes else ("sp0_sector.max=0", "sp0_x.min<0")),
            )
