"""DMO level transitions, including failure to complete a timed exit."""

from cases import Case
from formats import DUKE, DUKE_ADDONS, FIRE, JUMP, RA, RR, USE, Room, Sector, inp, key, strip


def finish(tick, source, destination):
    return (
        "mode.start=0", f"mode.at{tick - 1}=0", f"mode.at{tick}=8", "mode.end=8",
        f"nextlevel.at{tick - 1}={source}", f"nextlevel.at{tick}={destination}",
        f"nextlevel.end={destination}",
    )


def progression(g):
    if g in (DUKE, RR, RA):
        yield Case(
            g, "normal-eof", "progression", "Consume a final jump and turn without leaving the level",
            Room(), inp(26) + inp(1, 728, a=14, b=JUMP),
            goals=("angle.at26=0", "angle.at27=28", "mode.max=0", "nextlevel.max=0"),
        )
    if g in (DUKE, *DUKE_ADDONS):
        for secret in (0, 1):
            target = 5 if secret else 1
            room = Room([Sector(x2=760)]).spr(
                142, x=702, z=-7900, pal=secret, tag=6, angle=1024, flags=400
            )
            yield Case(
                g, "button-secret" if secret else "button-normal", "progression",
                f"Punch the exit button and select map {target + 1}",
                room, inp(30) + key(USE, 180), dict(episode=DUKE_ADDONS.get(g, 0)),
                ("sp0_pic.start=142", "sp0_pic.at70=145", *finish(87, 0, target)),
            )
    if g in (RR, RA):
        for matches in (True, False):
            room = strip([-2048, 800, 1600, 8700, 13000])
            door = room.sectors[1]
            door.ceil, door.extra, door.tag = 0, 768, 20
            room.sectors[3].tag = -2
            room.spr(60, x=205, tag=100 if matches else 101).spr(34, x=1300, tag=1)
            goals = (
                ("ceil1.min<-27000", "sector.end=3", "tag3.end=0", *finish(397, 0, 1))
                if matches else ("ceil1.range=0", "sector.max=0", "mode.max=0", "nextlevel.end=0")
            )
            yield Case(
                g, "lock-timed-exit" if matches else "lock-wrong-key", "progression",
                "Pick up a key, try a matching lock and reach the timed exit" if matches
                else "Pick up a different key and fail to open the same locked door",
                room, inp(31) + key(USE, 78) + inp(127, 1730) + inp(340),
                goals=("sp0_stat.at7=1024", *goals),
            )
        room = strip([-2048, 1600, 4500])
        room.sectors[1].tag = -2
        room.sectors[1].floor = 505000
        yield Case(
            g, "death-during-exit", "progression", "Die on landing while the exit timer is running",
            room, inp(16) + inp(40, 1360) + inp(412),
            goals=("sector.end=1", "tag1.end=0", "hp.at60>0", "hp.end=0", "mode.max=0", "nextlevel.end=0"),
        )
    if g == DUKE:
        room = Room([Sector(x2=13200, ceil=-50000)]).spr(2710, x=8400, angle=0, size=40)
        room.spr(29, x=260).spr(54, x=199).spr(100, x=175).spr(100, x=183)
        for i in range(11):
            room.spr(42, x=205+i)
        yield Case(
            g, "overlord-finale", "bosses", "Kill the Overlord in the episode finale and finish the death animation",
            room, inp(55) + inp(470, b=FIRE) + inp(350), dict(episode=1, level=8, skill=1),
            ("sp0_hp.start=4500", "sp0_hp.min<0", "sp0_flags.start=257", "sp0_flags.at345=0",
             "hp.end>0", "ammo7.spent>0", *finish(396, 8, 9)),
        )
    if g == RR:
        room = Room([Sector(x2=14200, ceil=-50000)]).spr(5015, x=10100, size=40, angle=0)
        room.spr(29, x=240)
        for i in range(7):
            room.spr(29, x=255+i)
        for i in range(4):
            room.spr(100, x=220+i)
        room.spr(54, x=220)
        yield Case(
            g, "boss-finale", "bosses", "Defeat the sewer boss and wait for its removal and the exit",
            room, inp(58) + inp(665, b=FIRE) + inp(250), dict(skill=1),
            ("sp0_hp.start=2500", "sp0_hp.min<0", "sp0_stat.at374=1024",
             "hp.end>0", "ammo7.spent>0", *finish(375, 0, 1)),
        )
