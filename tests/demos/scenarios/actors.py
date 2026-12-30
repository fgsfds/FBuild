from cases import Case
from formats import (
    DUKE,
    FIRE,
    PFIRE,
    PS,
    PUSE,
    RA,
    RR,
    USE,
    Room,
    Sector,
    Sprite,
    inp,
    key,
    strip,
)

# Actors are instantiated by the DOS game's normal map loader.
DUKE_AI = {
    "trooper": 1680,
    "pig-cop": 2000,
    "enforcer": 2120,
    "octabrain": 1820,
    "assault-commander": 1920,
    "drone": 1880,
    "rotating-turret": 2360,
    "egg": 675,
    "slimer": 2370,
    "shark": 1550,
    "rat": 1267,
    "recon": 1960,
    "tank": 1975,
    "protector-drone": 4610,
    "organic-turret": 2420,
    "battlelord": 2630,
    "overlord": 2710,
    "cycloid-emperor": 2760,
    "alien-queen": 4740,
    "trooper-jetpack": 1725,
    "trooper-crouched": 1744,
    "trooper-shooting": 1715,
    "trooper-guard": 1682,
    "trooper-running": 1681,
    "trooper-toilet": 1741,
    "trooper-sitting": 1742,
    "enforcer-guard": 2121,
    "enforcer-spit": 2150,
    "enforcer-jump": 2165,
    "octabrain-guard": 1821,
    "pig-dive": 2045,
    "pig-guard": 2001,
    "commander-guard": 1921,
    "battlelord-guard": 2631,
    "queen-guard": 4741,
    "protector-hanging": 4670,
    "protector-jump": 4690,
    "protector-guard": 4611,
}
RR_AI = {
    "billy-ray": 4162,
    "billy-guard": 4163,
    "coot": 5376,
    "coot-guard": 5377,
    "bubba": 4504,
    "dog": 4260,
    "hulk": 4649,
    "hulk-guard": 4650,
    "minion": 5120,
    "mosquito": 4916,
    "pig": 4945,
    "pig-feeding": 4983,
    "hen": 4861,
    "cow": 5317,
    "vixen": 5635,
    "sheriff": 4352,
    "turd-boss": 5015,
    "tornado": 1930,
    "ufo": 5270,
    "pig-guard": 4946,
}
RA_AI = {
    "biker": 5995,
    "biker-riding": 5890,
    "biker-alternate": 5891,
    "cheerleader": 6658,
    "cheer-guard": 6659,
    "cheer-bomb": 6401,
    "rabbit": 7280,
    "elvis-bubba": 4770,
    "boat-minion": 7192,
    "boat-hulk": 7199,
    "boat-cheer": 7206,
    "mama": 8705,
    "rolling-rock": 8035,
    "rock-fragment": 8036,
    "deputy": 4357,
    "coot-band": 7030,
    "billy-band": 7035,
    "waco": 8612,
    "mama-cloud": 8663,
}
PS_AI = {
    "anubis": 100,
    "anubis-drum": 118,
    "mummy": 101,
    "lion": 102,
    "roach-red": 103,
    "roach-green": 104,
    "spider": 105,
    "fish": 106,
    "rex": 107,
    "magma": 108,
    "set": 111,
    "scorpion": 112,
    "queen": 113,
    "rat": 116,
    "rat-feeding": 115,
    "wasp": 117,
}


def enemies(g):
    ps = g == PS
    moblist = {
        DUKE: DUKE_AI,
        RR: RR_AI,
        RA: {**{k: v for k, v in RR_AI.items() if k != "turd-boss"}, "ufo": 5260, **RA_AI},
        PS: PS_AI,
    }[g]
    if g == RR:
        moblist = {**moblist, **{"ufo-" + str(k): 5266 + 4 * k for k in range(2, 6)}}
    bosses = {
        "battlelord-guard",
        "queen-guard",
        "battlelord",
        "overlord",
        "cycloid-emperor",
        "alien-queen",
        "sheriff",
        "turd-boss",
        "mama",
        "set",
        "rex",
        "magma",
        "scorpion",
        "queen",
    }
    for n, m in moblist.items():
        boss = n in bosses
        r = Room([Sector(x1=-4608, x2=9600, y1=-5120, y2=5120, ceil=-52000)])
        dist = 3992 if boss else 2450
        if n in (
            "rat",
            "hen",
            "pig",
            "pig-feeding",
            "rat-feeding",
            "egg",
            "cow",
            "slimer",
            "spider",
            "rabbit",
        ):
            dist = 1450
        if ps:
            r.spr(5, tag=m, x=dist, hi=12 if boss else 0, z=-9000 if n in ("wasp", "fish") else 0)
            if n == "fish":
                r.spr(5, tag=80, x=5400)
            r.spr(5, x=240, tag=28)
            seq = inp(85) + inp(67, b=PFIRE, target=0) + inp(36, y=45) + inp(54)
            goal = (
                "sp0_pic.distinct>=2 hp.min<800 ammo1.spent=0"
                if n == "fish"
                else "sp0_pic.distinct>=2 ammo1.spent>0"
            )
        else:
            high = n.startswith("ufo") or n in (
                "trooper-jetpack",
                "protector-hanging",
                "octabrain-guard",
                "mosquito",
                "ufo",
                "octabrain",
                "drone",
                "assault-commander",
                "recon",
                "organic-turret",
            )
            if n == "shark":
                r.sectors[0].tag = 2
            if n.startswith("boat-"):
                r.sectors[0].tag = 1
            r.spr(m, x=dist, z=-13500 if high else 0, size=40 if g == DUKE else 25)
            if n == "recon" or n.startswith("ufo"):
                for k, xy in enumerate([(2450, 0), (4500, 1400), (4500, -1400)]):
                    r.spr(6, *xy, tag=k, z=-14800)
            if n.endswith("-guard"):
                r.sectors = strip([-4608, 1140, 9600], y1=-5120, y2=5120, ceil=-52000).sectors
            if n in ("egg", "pig-feeding", "rat", "hen", "cow"):
                seq = inp(50) + inp(22, 480) + key(FIRE, 18) * 6 + inp(60)
            else:
                seq = inp(63) + key(FIRE, 12) * 6 + inp(24, y=780) + inp(60, b=FIRE) + inp(65)
            goal = (
                "sp0_activity.range>0 sp0_stat.at15=1"
                if n.startswith("ufo")
                else "sp0_activity.range>0 sp0_stat.has1=1"
            )
        yield Case(
            g,
            "ai-" + n,
            "bosses" if boss else "actors",
            "Encounter the " + n.replace("-", " ") + ", observe its behavior and engage",
            r,
            seq,
            {},
            tuple(goal.split()),
        )
    if not ps:
        mob = 1680 if g == DUKE else 4162
        for skill in (1, 2, 3, 4):
            r = Room(
                [Sector(x2=10500)],
                sprites=[Sprite(mob, x=3450 + 270 * i, y=-1400 + 900 * i, tag=i + 1) for i in range(4)],
            )
            yield Case(
                g,
                "skill-" + str(skill),
                "difficulty",
                "Spawn only actors allowed at difficulty " + str(skill),
                r,
                inp(42) + inp(36, b=FIRE) + inp(140),
                dict(skill=skill),
                ("enemycount.start=" + str(skill),),
            )
        r = Room().spr(mob, x=2360)
        yield Case(
            g,
            "no-monsters",
            "difficulty",
            "Disable enemies with the demo header and cross their spawn position",
            r,
            inp(21) + inp(53, 1100),
            dict(monsters=1),
            ("enemycount.max=0", "x.end>2500"),
        )
        r = Room().spr(mob, x=4200).spr(28, x=290)
        yield Case(
            g,
            "respawn-monster",
            "progression",
            "Shoot an enemy with respawns enabled and watch for its return",
            r,
            inp(46) + key(FIRE, 39) * 4 + inp(900),
            dict(respawn=1),
            (
                "enemycount.start=1",
                "enemycount.min=0",
                "enemycount.end>=1" if g == DUKE else "enemycount.end=0",
            ),
        )
        r = Room().spr(40, x=320)
        yield Case(
            g,
            "respawn-ammo",
            "progression",
            "Collect ammo, move away and wait for its respawn",
            r,
            inp(32) + inp(58, 1100) + inp(1090),
            dict(respawn_items=1),
            ("ammo1.max>48", "sp0_flags.has32768=1", "sp0_flags.end=0"),
        )
        r = (
            Room()
            .spr(1680 if g == DUKE else 4162, x=1500)
            .spr(2000 if g == DUKE else 5376, x=1700, y=650)
        )
        yield Case(
            g,
            "death-use",
            "progression",
            "Use the action key after dying in a single-player recording",
            r,
            inp(530) + key(USE, 46) * 4 + inp(66),
            {},
            ("hp.min<=0", "hp.end=0"),
        )
        r = Room().spr(mob, x=1300).spr(mob, x=1800, y=40)
        yield Case(
            g,
            "crossfire",
            "combat",
            "Line an enemy up with another shooter then move across their line of fire",
            r,
            inp(72) + inp(28, y=600) + inp(106),
            {},
            ("hp.min<100", "sp0_activity.range>0"),
        )
    else:
        r = Room().spr(5, x=1850, tag=100).spr(5, x=2200, y=600, tag=102)
        yield Case(
            g,
            "death-restart",
            "progression",
            "Take a lethal hit, request a new life and recover",
            r,
            inp(420) + key(PUSE, 30) * 6 + inp(76),
            {},
            ("hp.min<=0", "hp.end>0"),
        )
        yield Case(
            g,
            "crossfire",
            "combat",
            "Evade a mixed group of Anubis archers",
            Room(sprites=[Sprite(5, x=2700, y=y, tag=100) for y in (-920, 0, 920)]),
            inp(85) + inp(38, y=58) + inp(70),
            {},
            ("hp.min<800", "sp0_pic.distinct>1"),
        )
