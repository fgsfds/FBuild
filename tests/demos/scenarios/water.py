"""Water entry, oxygen, movement and combat."""

from cases import Case
from formats import (
    CROUCH,
    DUKE,
    FIRE,
    JUMP,
    PCROUCH,
    PFIRE,
    PJUMP,
    PS,
    RR,
    Room,
    Sector,
    inp,
    key,
    strip,
)


def water(g):
    ps = g == PS
    v = 91 if ps else 1160
    up, down, fire = (PJUMP, PCROUCH, PFIRE) if ps else (JUMP, CROUCH, FIRE)

    def pool():
        r = Room([Sector(ceil=-48000, tag=0 if ps else 2)])
        if ps:
            r.spr(5, x=-1400, tag=80)
        return r

    def linked(bottom=False):
        if ps:
            r = Room(
                [
                    Sector(x1=-3000, x2=8192, y1=-3600, y2=3600),
                    Sector(x1=-2850, x2=8080, y1=-3510, y2=3510, ceil=0, floor=43008),
                ]
            )
            r.spr(5, x=-1500, sec=0, tag=98, hi=1).spr(5, x=-1400, sec=1, tag=99, hi=0)
        else:
            r = Room([Sector(x2=7100, tag=1), Sector(x1=9952, x2=19100, tag=2, ceil=-48896)])
            r.spr(1, x=1250, z=0, tag=7, hi=63).spr(1, x=13250, z=0, tag=7, hi=63)
        if bottom:
            r.startsect = 1
            if not ps:
                r.start = (12000, 0)
        return r

    def make(n, desc, seq, goal, r=None, group="water", **opts):
        return Case(g, n, group, desc, r or pool(), inp(12) + seq + inp(18), opts, tuple(goal.split()))

    yield make("swim-forward", "Swim forward from rest", inp(55, v), "x.max>720")
    yield make(
        "swim-strafe",
        "Strafe and turn while ascending",
        inp(35, y=v, a=5, b=up),
        "y.max>630 angle.max>85 z.range>2000",
    )
    yield make(
        "swim-depth",
        "Swim to the ceiling, then descend to the bed",
        inp(65, b=up) + inp(75, b=down),
        "z.range>19000 z.min<-23000",
    )
    yield make(
        "swim-reverse",
        "Reverse at depth and swim back",
        inp(28, v, b=up) + inp(60, -v, b=down),
        "x.max>520 x.end<0 z.range>4700",
    )
    yield make(
        "oxygen",
        "Wait for air to run out and take drowning damage",
        inp(605 if ps else 1160),
        "air.min=0 hp.min<800"
        if ps
        else "hp.min<100 " + ("p_b0.min=0" if g == DUKE else "p_c0.min=0" if g == RR else "p_ca.min=0"),
    )
    yield make(
        "dive",
        "Dive through the linked surface and move forward underwater",
        inp(50, b=down) + inp(34, v),
        "sector.has1=1 sector.end=1",
        linked(),
    )
    yield make(
        "surface",
        "Ascend through the surface into open air",
        (inp(138) if ps else []) + inp(85, b=up) + inp(23, v),
        "air.min<100 air.end=100 z.end<8000" if ps else "sector.has1=1 sector.end=0",
        linked(True),
    )
    yield make(
        "dive-return",
        "Dive, swim, come up for air and move away",
        inp(52, b=down) + inp(18, v) + inp(76, b=up) + inp(11, v),
        "z.max>40000 air.min<100 air.end=100 z.end<8000" if ps else "sector.has1=1 sector.end=0",
        linked(),
    )
    if ps:
        r = pool().spr(5, tag=49, x=210).spr(5, tag=49, x=510).spr(5, tag=23, x=720)
        yield make(
            "mask-air",
            "Use the mask of Sobek and monitor air for six breaths",
            inp(14, v) + inp(9) + inp(1, item=5) + inp(542),
            "hp.min=800 magic.spent=200 magic.min=0 air.end=100",
            r,
        )
        r = pool().spr(5, tag=93, x=920)
        yield make(
            "bubbles",
            "Swim past a bubble source and ascend",
            inp(30, v) + inp(22, b=up),
            "x.max>700 z.range>4700",
            r,
        )
        r = Room().spr(5, x=1900, tag=94, hi=20)
        yield make("wade", "Walk in shallow water", inp(49, v), "x.max>1000 z.max>1000", r)
        for tag, slot, n in [(28, 1, "magnum"), (30, 3, "flame"), (32, 5, "cobra")]:
            r = (
                Room([Sector(ceil=-48000)])
                .spr(5, x=2850, z=-6144, tag=106)
                .spr(5, x=270, tag=tag)
                .spr(5, x=-1400, tag=80)
            )
            yield make(
                "submerged-" + n,
                "Try to fire the " + n + " underwater at a fish",
                inp(120) + inp(87, b=fire, target=0),
                f"weapon.has{slot}=1 sp0_pic.distinct>1 ammo{slot}.spent"
                + ("=0" if slot in (1, 3) else ">0"),
                r,
                "combat",
            )
    else:
        r = pool().spr(56, x=190)
        yield make(
            "scuba-air",
            "Use scuba gear automatically through a full unassisted breath interval",
            inp(1180),
            "sp0_stat.distinct>=2 hp.min=100 "
            + (
                "p_110.spent>1000" if g == DUKE else "p_300.spent>1000" if g == RR else "p_30a.spent>1000"
            ),
            r,
        )
        r = strip([-2048, 1040, 3420, 8400])
        r.sectors[1].tag = 1
        yield make(
            "wade",
            "Wade from dry land into shallow water and back onto dry land",
            inp(80, v),
            "sector.has1=1 sector.end=2 z.range>3000",
            r,
        )
        yield make(
            "water-jump",
            "Jump from a shallow water surface and land again",
            inp(18) + inp(14, b=up) + inp(68),
            "z.range>4800",
            Room([Sector(tag=1)]),
        )
        yield make(
            "submerged-pistol",
            "Fire a sidearm while ascending underwater",
            inp(24) + inp(37, b=fire | up),
            "ammo1.spent>0 z.range>5500",
            pool(),
            "combat",
        )
        r = pool().spr(23, x=270)
        yield make(
            "submerged-rocket",
            "Fire an explosive projectile underwater",
            inp(36) + key(fire, 66),
            "ammo%d.spent>0" % (4 if g == DUKE else 5),
            r,
            "combat",
        )
