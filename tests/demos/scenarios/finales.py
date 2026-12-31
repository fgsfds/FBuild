"""Episode-ending encounters, proximity triggers and rescue objectives."""

from cases import Case
from formats import (
    DUKE, FIRE, MEDKIT, NAM, NWINTER, PS, RA, RR, VACA, WW2GI, Room, Wall, inp, strip,
)
from scenarios.progression import finish


def arena(pic, pal, distance, width, start=-1700, before=1700, after=1750):
    # An ordinary blocking two-sided wall keeps a large actor in the far
    # sector while allowing projectiles to cross in either direction.
    room = strip([start, distance-before, distance+after], y1=-width, y2=width, ceil=-52000)
    room.walls[0, 1] = room.walls[1, 3] = Wall(flags=1)
    return room.spr(pic, x=distance, angle=0, pal=pal, size=40)


def scripted(g):
    for enter in (False, True):
        name = "statue-exit" if enter else "statue-outside"
        exit_tick = 111 if g == NAM else 119
        end = finish(exit_tick, 0, 1) if enter else ("mode.max=0", "nextlevel.end=0")
        yield Case(
            g, name, "progression",
            "Enter the invisible exit trigger" if enter else "Stop outside the invisible exit trigger",
            Room().spr(753, x=4500), inp(32) + inp(64, 1550 if enter else 275) + inp(220),
            goals=("sp0_pic.start=753", "sp0_flags.at17=257", "sp0_flags.at18=32768",
                   "x.max>1428" if enter else "x.max<1428", "hp.end=100", *end),
        )
    if g == WW2GI:
        for pal in (0, 12):
            end = finish(352, 0, 1) if pal else ("mode.max=0", "nextlevel.end=0")
            yield Case(
                g, "rescue-" + ("exit" if pal else "ordinary"), "progression",
                "Rescue the last prisoner and wait for the timer" if pal else "Visit a prisoner with no exit timer",
                Room().spr(3430, x=2750, angle=1024, pal=pal), inp(42) + inp(14, 1200) + inp(430),
                goals=("sp0_pic.start=3430", f"sp0_pal.start={16 if pal else 0}", "sp0_hp.end=80",
                       "hp.end=100", *end),
            )


def finales(g):
    if g == PS:
        for reach in (False, True):
            yield Case(
                g, "sarcophagus-burst" if reach else "sarcophagus-short", "progression",
                "Reach the exit on the last update of a seven-step packet" if reach
                else "Stop one update short of the exit",
                Room().spr(5, x=1300, tag=60), inp(12) + inp(1, 77, frames=7 if reach else 6),
                goals=("input.end=13", "sp0_stat.at18=960",
                       f"tick.end={19 if reach else 18}", f"sp0_stat.end={1024 if reach else 960}"),
            )
        return
    if g in (NAM, WW2GI):
        yield from scripted(g)
    if g in (RR, RA):
        yield from redneck(g)
        return
    # Actor, episode, map, initial HP, lethal hit, loss of collision and
    # first exit tick. Episode and map numbers are zero-based.
    for label, pic, episode, level, health, lethal, release, done in {
        DUKE: (("battlelord", 2630, 0, 4, 4500, 262, 306, 357),
               ("cycloid", 2760, 2, 8, 4500, 262, 305, 356),
               ("queen", 4740, 3, 9, 6000, 323, 372, 423)),
        VACA: (("island", 2760, 2, 6, 4500, 262, 305, 356),),
        NWINTER: (("bot-walk", 2000, 1, 6, 2500, 318, 318, 369),
                  ("bot-fly", 2045, 1, 6, 2500, 347, 347, 398)),
        NAM: (("officer", 2000, 0, 0, 55, 39, 39, 90),),
        WW2GI: (("officer", 2000, 0, 0, 55, 45, 72, 123),),
    }[g]:
        officer = g in (NAM, WW2GI)
        close = label == "bot-walk"
        room = arena(pic, 10 if officer else 0, 6400 if close else 8500, 1750 if close else 1050)
        if not officer:
            room.spr(29, x=260).spr(54, x=199).spr(100, x=175).spr(100, x=183)
            for i in range(11):
                room.spr(42, x=205+i)
        removed = officer or g == NWINTER
        yield Case(
            g, label + "-finale", "bosses", "Defeat the designated officer and wait for the scripted exit"
            if officer else f"Defeat the {label.replace('-', ' ')} boss and complete the episode",
            room, inp(8 if close else 37) + inp(550, b=FIRE) + inp(230),
            dict(episode=episode, level=level, skill=1),
            (f"sp0_pic.start={pic}", f"sp0_hp.start={health}", f"sp0_pal.start={10 if officer else 0}",
             f"sp0_hp.at{lethal-1}>0", f"sp0_hp.at{lethal}<=0", "sp0_flags.start=257",
             f"sp0_stat.at{release}=1024" if removed else f"sp0_flags.at{release}=0",
             "ammo1.spent>0" if officer else "ammo7.spent>0", "hp.end>0", *finish(done, level, level+1)),
        )


def redneck(g):
    # The Queen can request the exit again on subsequent ticks in DOS.
    # Finish on the first transition. Mama uses her final palette and a
    # separate 150-tick timer before going back to the start of the episode.
    pic, pal, lethal, done, destination = (
        (5635, 34, 1255, 1305, 7) if g == RR else (8705, 32, 742, 892, 0)
    )
    room = arena(pic, pal, 8200, 1024, -2048, 1650, 1840)
    for i in range(13):
        room.spr(23, x=264+i)
    room.spr(36, x=210).spr(53, x=222)
    for i in range(8):
        room.spr(52, x=244+i)
    seq = inp(38)
    for i in range(done-38):
        seq += inp(1, b=FIRE | (MEDKIT if i % 33 == 0 else 0))
    yield Case(
        g, "queen-finale" if g == RR else "mama-finale", "bosses",
        "Kill the Queen and stop on the first exit" if g == RR else "Defeat the final Mama and wait for the exit",
        room, seq, dict(episode=1, level=6, skill=1),
        (f"sp0_pic.start={pic}", f"sp0_pal.start={pal}", "sp0_hp.max=3000", "sp0_stat.at32=1",
         f"sp0_hp.at{lethal-1}>0", f"sp0_hp.at{lethal}<=0", "ammo5.spent>0", "hp.end>0",
         *finish(done, 6, destination)),
    )
