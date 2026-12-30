from cases import Case
from formats import FIRE, PS, RA, Room, inp, key, strip


def exits(g):
    if g == PS:
        yield Case(
            g,
            "sarcophagus",
            "progression",
            "Reach the golden sarcophagus at the end of a level",
            Room().spr(5, x=1300, tag=60),
            inp(12) + inp(7, 77),
            {},
            ("sp0_stat.start=960", "sp0_stat.end=1024"),
        )
        yield Case(
            g,
            "sarcophagus-side",
            "progression",
            "Approach the exit from the side",
            Room().spr(5, x=1300, tag=60),
            inp(7) + inp(5, y=42) + inp(7, 82),
            {},
            ("y.max>100", "sp0_stat.start=960", "sp0_stat.end=1024"),
        )
        return
    if g == RA:
        yield Case(
            g,
            "disarmed",
            "progression",
            "Start El Peso with no pistol ammunition, then use the sling blade",
            Room(),
            inp(45) + inp(40, b=FIRE),
            dict(level=2),
            ("ammo1.max=0", "weapon.start=15"),
        )
        yield Case(
            g,
            "rearm",
            "progression",
            "Pick up a pistol after the disarmed start on El Peso",
            Room().spr(21, x=900),
            inp(24, 980) + inp(42) + key(FIRE, 54),
            dict(level=2),
            ("ammo1.start=0", "weapon.has1=1", "ammo1.spent>0"),
        )
    for tag, n in [(-1, "exit"), (-2, "exit-timed")]:
        r = strip([-2048, 1720, 7000])
        r.sectors[1].tag = tag
        yield Case(
            g,
            n,
            "progression",
            "Enter a " + ("timed " if tag == -2 else "") + "level exit",
            r,
            inp(16) + inp(45, 1060) + inp(244),
            {},
            ("sector.max=1", "tag1.end=0"),
        )
