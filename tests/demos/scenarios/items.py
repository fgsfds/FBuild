from cases import Case
from formats import (
    CROUCH,
    DUKE,
    HOLO,
    INV,
    INVLEFT,
    INVRIGHT,
    JET,
    JUMP,
    MEDKIT,
    NIGHT,
    PFIRE,
    PS,
    RR,
    STEROID,
    Room,
    Sector,
    Sprite,
    inp,
    key,
    strip,
)


def pickups(g):
    ps = g == PS

    def make(n, desc, r, s, goal="sp0_stat.distinct>=2", group="inventory", **kw):
        return Case(g, n, group, desc, r, s + inp(40), kw, tuple(goal.split()))

    def drop(*items, depth=85504):
        r = strip([-2048, 1280, 15000])
        r.sectors[1].floor = depth
        for i, pic in enumerate(items):
            if ps:
                r.spr(5, tag=pic, x=3510 + i * 854)
            else:
                r.spr(pic, x=3510 + i * 854)
        return r

    fall = inp(18) + inp(26, 80 if ps else 1250) + inp(90)
    heal = fall + inp(34, 72 if ps else 1110) + inp(28)
    if not ps:
        for pic, ammo, label in (
            [
                (40, 1, "pistol"),
                (49, 2, "shotgun"),
                (41, 3, "chaingun"),
                (44, 4, "rocket"),
                (47, 5, "pipebombs"),
                (46, 6, "shrinker"),
                (42, 7, "devastator"),
                (37, 9, "freezer"),
                (45, 11, "expander"),
            ]
            if g == DUKE
            else [
                (40, 1, "pistol"),
                (49, 2, "shotgun"),
                (41, 3, "rifle"),
                (47, 4, "dynamite"),
                (43, 6, "sawblades"),
                (42, 7, "alien"),
                (32, 9, "teat-gun"),
            ]
        ):
            yield make(
                "ammo-" + label,
                "Collect " + label + " ammunition without firing",
                Room().spr(pic, x=1290),
                inp(14) + inp(30, 960),
                f"ammo{ammo}.gain>0",
                "ammunition",
            )
        yield make(
            "pistol-pickup",
            "Collect a second starting pistol",
            Room().spr(21, x=970),
            inp(24, 900),
            "ammo1.gain>0",
        )
        yield make(
            "boots",
            "Collect protective boots before crossing a floor",
            Room().spr(61, x=1200),
            inp(55, 810),
            "sp0_stat.distinct>=2 "
            + ("p_126.end=200" if g == DUKE else "p_318.end=2000" if g == RR else "p_322.end=2000"),
        )
        yield make(
            "scuba-kit",
            "Take a breathing apparatus and keep moving",
            Room().spr(56, x=925),
            inp(36, 920),
            "sp0_stat.distinct>=2 "
            + ("p_110.end=6400" if g == DUKE else "p_300.end=6400" if g == RR else "p_30a.end=6400"),
        )
        yield make(
            "stimulant",
            "Use " + ("steroids" if g == DUKE else "moonshine") + " and wait past expiration",
            Room().spr(55, x=200),
            inp(45) + key(STEROID, 2) + inp(30, 1040) + inp(451),
            "sp0_stat.distinct>=2 x.end>1100 "
            + (
                "p_114.max=400 p_114.end=0"
                if g == DUKE
                else "p_304.max=400 p_304.end=0"
                if g == RR
                else "p_30e.max=400 p_30e.end=0"
            ),
        )
        yield make(
            "medkit",
            "Use " + ("a medkit" if g == DUKE else "whiskey") + " after taking falling damage",
            drop(53),
            heal + key(MEDKIT, 32) + key(MEDKIT, 22),
            "hp.min<99 hp.gain>0",
        )
        yield make(
            "inventory-cycle",
            "Pick up three usable items, cycle both ways and use the selected item",
            Room().spr(55, x=350).spr(56, x=850).spr(53, x=1380),
            inp(16) + inp(27, 1100) + key(INVLEFT, 8) + key(INVRIGHT, 7) + key(INVLEFT, 8) + key(INV, 40),
            "sp0_stat.distinct>=2 sp1_stat.distinct>=2 sp2_stat.distinct>=2",
        )
        yield make(
            "stimulant-limit",
            "Attempt a second pickup with a full stimulant inventory",
            Room().spr(55, x=150).spr(55, x=1650),
            inp(42, 1000),
            "sp0_stat.distinct>=2 sp1_stat.end=1",
            "limits",
        )
        if g == DUKE:
            for n, pic in [("cola", 51), ("six-pack", 52)]:
                yield make(
                    "heal-" + n,
                    "Recover from a fall with a " + n,
                    drop(pic),
                    heal,
                    "hp.min<100 hp.gain>0",
                )
            yield make(
                "armor",
                "Pick up armor, then receive enemy fire",
                Room().spr(54, x=200).spr(1680, x=2870),
                inp(135),
                "sp0_stat.distinct>=2 hp.min<100",
            )
            yield make(
                "atomic-health",
                "Use atomic health above the normal cap",
                Room().spr(100, x=260),
                inp(36),
                "hp.max>100",
            )
            yield make(
                "atomic-cap",
                "Move through a row of atomic health pickups",
                Room(sprites=[Sprite(100, x=x) for x in range(150, 7000, 950)]),
                inp(100, 1090),
                "hp.max=200",
                "limits",
            )
            yield make(
                "night-vision",
                "Toggle night vision twice",
                Room().spr(59, x=260),
                inp(36) + key(NIGHT, 48) + key(NIGHT, 36),
                "u_15a.max=1 u_15a.end=0",
            )
            yield make(
                "hologram",
                "Activate a decoy, move away and deactivate it",
                Room().spr(1348, x=240),
                inp(37) + key(HOLO, 15) + inp(44, 1024) + key(HOLO, 18),
                "tile1405.max>1 tile1405.end=1",
            )
            yield make(
                "jetpack-flight",
                "Ascend with the jetpack, fly across the room and descend",
                Room([Sector(ceil=-68000)]).spr(57, x=230),
                inp(44) + key(JET, 14) + inp(40, 820, b=JUMP) + inp(31, y=610, b=CROUCH) + key(JET, 72),
                "z.min<-23000 x.end>1000",
            )
            yield make(
                "jetpack-expire",
                "Keep the jetpack running until the fuel runs out",
                Room([Sector(ceil=-65536)]).spr(57, x=220),
                inp(45) + key(JET, 20) + inp(30, b=JUMP) + inp(1715),
                "z.min<-18000 z.end>-12500",
                "limits",
            )
            yield make(
                "boots-slime",
                "Use boots on a harmful slime floor",
                Room([Sector(ft=200)]).spr(61, x=210),
                inp(70) + inp(75, 540),
                "p_126.spent>0 hp.min=100",
            )
        else:
            yield make(
                "drink-beer",
                "Use beer to heal after a fall",
                drop(51),
                heal + key(HOLO, 32),
                "hp.min<99 hp.gain>0 " + ("p_376.gain>0" if g == RR else "p_384.gain>0"),
                "food",
            )
            yield make(
                "eat-cowpie",
                "Use a cow pie after taking damage",
                drop(57),
                heal + key(JET, 30),
                "hp.min<99 hp.gain>0 " + ("p_378.gain>0" if g == RR else "p_386.gain>0"),
                "food",
            )
            yield make(
                "eat-pork",
                "Collect pork rinds after a hard landing",
                drop(52),
                heal,
                "hp.min<99 hp.gain>0",
                "food",
            )
            yield make(
                "eat-eclair",
                "Eat a large health pickup after a hard landing",
                drop(5595),
                heal,
                "hp.min<99 hp.gain>0",
                "food",
            )
            yield make(
                "whiskey-beer",
                "Alternate whiskey and beer while wounded",
                drop(53, 51, depth=117760),
                heal + key(HOLO, 18) + key(MEDKIT, 26) + key(HOLO, 42),
                "hp.min<90 hp.gain>10",
                "food",
            )
            yield make(
                "drink-limit",
                "Drink repeatedly after a long fall and a second fight",
                drop(53, 53, 51, depth=121600).spr(4162, x=10900, sec=1),
                heal + inp(26, 1080) + (key(MEDKIT, 10) + key(HOLO, 10)) * 15 + inp(110, 645),
                "hp.min<75 hp.gain>30 " + ("p_376.max>80" if g == RR else "p_384.max>80"),
                "food",
            )
            yield make(
                "yee-haw",
                "Use the shout twice with a cooldown interval",
                Room(),
                inp(38) + key(NIGHT, 140) + key(NIGHT, 42),
                "hp.end=100 " + ("p_389.max>115" if g == RR else "p_397.max>115"),
                "food",
            )
            yield make(
                "food-limit",
                "Eat several portions after a heavy fall and track the food meter",
                drop(52, 52, 52, 52, 52, 52, 52, 52, depth=122880)
                .spr(4162, x=12100, sec=1)
                .spr(4162, x=11400, y=2800, sec=1),
                fall + inp(163, 770),
                "hp.min<70 hp.gain>20 " + ("p_378.max>=30" if g == RR else "p_386.max>=30"),
                "food",
            )
            yield make(
                "key-pickup", "Take the first door key", Room().spr(60, x=660, tag=1), inp(27, 980)
            )

    else:
        for tag, ammo, label in [
            (6, 1, "speed-loader"),
            (8, 2, "belt"),
            (7, 3, "fuel"),
            (9, 4, "grenade"),
            (37, 5, "cobra"),
            (38, 6, "energy"),
        ]:
            yield make(
                "ammo-" + label,
                "Pick up " + label + " ammunition",
                Room().spr(5, x=1180, tag=tag, hi=30),
                inp(22, 80),
                f"ammo{ammo}.gain>0",
                "ammunition",
            )
        for tag, item, label in [
            (18, 0, "heart"),
            (19, 1, "amulet"),
            (20, 3, "severed-hand"),
            (21, 4, "unseen-eye"),
            (22, 2, "torch"),
            (23, 5, "sobek-mask"),
        ]:
            cost = (500, 1000, 100, 500, 400, 200)[item]
            r = Room([Sector(x2=12000)])
            for i in range(cost // 100):
                r.spr(5, x=925 + i * 780, tag=49)
            r.spr(5, x=925 + 780 * (cost // 100), tag=tag)
            if item == 0:
                r.spr(5, x=190, tag=14)
            yield make(
                "artifact-" + label,
                "Gain magic, pick up and activate the " + label.replace("-", " "),
                r,
                inp(8) + inp(17 + 10 * (cost // 100), 79) + inp(15) + inp(1, item=item) + inp(58),
                f"u_{24 + item:x}.max=1 u_{24 + item:x}.end=0 magic.spent={cost} magic.end=0 magic.min=0"
                + (" hp.gain=200" if item == 0 else ""),
                "artifacts",
            )
        for tag, label in enumerate(["power", "time", "war", "earth"], 45):
            yield make(
                "key-" + label,
                "Pick up the " + label + " key",
                Room().spr(5, x=1450, tag=tag),
                inp(30, 72),
                "keys.gain>0",
                "keys",
            )
        for tag, label in [(12, "berry"), (13, "blood-bowl")]:
            yield make(
                "heal-" + label,
                "Recover health after falling using a " + label,
                drop(tag),
                heal,
                "hp.min<800 hp.gain>0",
            )
        yield make(
            "venom-bowl",
            "Touch a venom bowl and take damage",
            Room().spr(5, x=1220, tag=14),
            inp(32, 65),
            "hp.min<800",
        )
        yield make(
            "magic", "Collect a magic essence", Room().spr(5, x=1260, tag=49), inp(24, 72), "magic.max>0"
        )
        yield make(
            "magic-limit",
            "Collect magic to the cap and try to pick up two more essences",
            Room([Sector(x2=13000)], sprites=[Sprite(5, x=730 * i, tag=49) for i in range(1, 13)]),
            inp(131, 78),
            "magic.max=1000",
            "limits",
        )
        yield make(
            "extra-life",
            "Collect an extra life with room in the life counter",
            Room().spr(5, x=1130, tag=25),
            inp(27, 64),
            "b_3_10.gain=1",
        )
        yield make(
            "scarab",
            "Activate a checkpoint scarab and move on",
            Room().spr(5, x=1180, tag=59),
            inp(36, 78),
            "x.end>2200 sp0_stat.has899=1",
            "progression",
        )
        yield make(
            "map-scroll",
            "Pick up a scroll while crossing the room",
            Room().spr(5, x=1420, tag=11),
            inp(33, 75),
        )
        yield make(
            "double-fire",
            "Use the severed hand while firing an M-60",
            Room(
                sprites=[Sprite(5, x=180, tag=29)] + [Sprite(5, x=800 * i, tag=49) for i in range(1, 6)]
            ).spr(5, x=4850, tag=20),
            inp(66, 77) + inp(22) + inp(1, item=3) + inp(46, b=PFIRE),
            "ammo2.spent>10 magic.spent=500 magic.min=0",
            "artifacts",
        )
