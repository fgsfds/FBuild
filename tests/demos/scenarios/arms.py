from cases import Case, coop_weapon
from formats import (
    DUKE,
    FIRE,
    HOLSTER,
    KICK,
    PFIRE,
    PS,
    RA,
    RR,
    Room,
    Sector,
    Sprite,
    inp,
    key,
    pweapon,
    weapon,
)


def guns(g):
    if g == DUKE:
        return (
            (2, 28, "shotgun"),
            (3, 22, "chaingun"),
            (4, 23, "rpg"),
            (5, 26, "pipebomb"),
            (6, 25, "shrinker"),
            (7, 29, "devastator"),
            (8, 27, "tripbomb"),
            (9, 24, "freezethrower"),
            (11, 45, "expander"),
        )
    if g == PS:
        return (
            (1, 28, "magnum"),
            (2, 29, "m60"),
            (3, 30, "flamethrower"),
            (4, 27, "grenade"),
            (5, 32, "cobra-staff"),
            (6, 33, "eye-of-ra"),
        )
    return (
        (2, 28, "shotgun"),
        (3, 22, "rifle"),
        (4, 47, "dynamite"),
        (5, 23, "crossbow"),
        (6, 43, "throwsaw"),
        (7, 29, "alien-blaster"),
        (8, 27, "powder-keg"),
        (9, 24, "teat-gun"),
        (11, 25, "buzzsaw"),
        (12, 3437, "bowling-ball"),
    ) + (((16, 14, "chicken-crossbow"),) if g == RA else ())


def weapons(g):
    ps = g == PS
    v = 78 if ps else 1150
    fire = PFIRE if ps else FIRE

    def make(n, d, r, s, goal, group="weapons", **kw):
        return Case(g, n, group, d, r, s + inp(48), kw, tuple(goal.split()))

    for slot, pic, n in guns(g):
        r = Room()
        moment = inp(8) + inp(10, v) + inp(44)
        trigger = inp(60, b=fire)
        goal = f"weapon.has{slot}=1 ammo{slot}.spent>0"
        if ps:
            if slot == 6:
                r.spr(5, x=2650, tag=100)
                trigger = inp(80, b=fire, target=0)
            if slot == 4:
                trigger = inp(9, b=fire) + inp(90)
            r.spr(5, x=680, tag=pic)
        else:
            r.spr(pic, x=440)
            if n == "tripbomb":
                r.sectors[0].x2 = 1072
                moment = inp(8) + inp(14, v) + inp(45)
                goal += " tile2566.max>0"
            if n == "expander":
                r.spr(25, x=190)
                moment += key(weapon(6), 30)
            if n == "throwsaw":
                r.spr(25, x=180)
                moment += inp(20)
            if n == "chicken-crossbow":
                r.spr(23, x=150)
                moment += key(weapon(5), 44)
            if n == "bowling-ball":
                moment += key(weapon(8), 28)
            if n == "buzzsaw":
                r.spr(5317, x=1430)
                moment += key(weapon(6), 40)
                trigger = inp(52, 635, b=FIRE)
                goal = "weapon.has11=1 sp1_hp.spent>0"
            if n in ("dynamite", "pipebomb"):
                trigger = inp(11, b=FIRE) + inp(60) + inp(14, b=FIRE) + inp(45)
                if n == "dynamite":
                    moment += key(weapon(4), 44)
                    trigger = inp(7, b=FIRE) + inp(32) + inp(18, b=FIRE) + inp(62)
                goal += " weapon.has10=1"
            if n == "teat-gun":
                goal += " ammo9.max>1"
        q = make("fire-" + n, "Pick up and use the " + n.replace("-", " "), r, moment + trigger, goal)
        yield coop_weapon(q, False) if n == "chicken-crossbow" else q
    if not ps:
        yield make(
            "pistol-rapid",
            "Repeated trigger pulls, magazine reload and continued fire",
            Room(),
            inp(40) + (key(FIRE, 3) * 102),
            "ammo1.spent>=13",
        )
        yield make(
            "pistol-empty",
            "Fire the starting pistol to depletion and switch away",
            Room(),
            inp(40) + (key(FIRE, 1) * 725),
            "ammo1.end=0 weapon.has0=1",
        )
        yield make(
            "pistol-hold",
            "Hold the pistol trigger for two seconds",
            Room(),
            inp(18) + inp(54, b=FIRE),
            "ammo1.spent>0",
        )
        yield make(
            "strafe-fire",
            "Fire while strafing past a target",
            Room().spr(1680 if g == DUKE else 4162, x=3500),
            inp(20) + inp(40, y=700, b=FIRE) + inp(30, y=-700, b=FIRE),
            "y.max>600 ammo1.spent>0",
        )
        if g == DUKE:
            yield make(
                "kick",
                "Use a quick melee attack against an enemy at close range",
                Room().spr(1680 if g == DUKE else 4162, x=620),
                inp(15) + key(KICK, 25) * 4,
                "sp0_hp.spent>0",
            )
        yield make(
            "melee",
            "Switch to the starting melee weapon, then attack",
            Room().spr(1680 if g == DUKE else 5317, x=1250),
            inp(39) + key(weapon(0), 31) + key(weapon(0), 24) + inp(76, 580, b=FIRE),
            "weapon.has0=1 sp0_hp.spent>0",
        )
        yield make(
            "weapon-swap",
            "Collect a shotgun, return to pistol, then reselect shotgun",
            Room().spr(28, x=320),
            inp(45) + key(weapon(1), 43) + key(weapon(2), 35) + key(FIRE, 24),
            "weapon.at40=2 weapon.at80=1 weapon.at112=2 ammo2.spent>0",
        )
        yield make(
            "empty-selector",
            "Attempt to select a weapon the player lacks",
            Room(),
            inp(18) + key(weapon(7), 28) + key(FIRE, 16),
            "weapon.max=1 ammo1.spent>0",
        )
        yield make(
            "holster",
            "Holster then draw the pistol and fire",
            Room(),
            inp(46) + key(HOLSTER, 44) + key(HOLSTER, 46) + inp(17, b=FIRE),
            "ammo1.spent>0 "
            + (
                "u_15b.at80=1 u_15b.end=0"
                if g == DUKE
                else "u_33a.at80=1 u_33a.end=0"
                if g == RR
                else "u_344.at80=1 u_344.end=0"
            ),
        )
        yield make(
            "next-prev",
            "Cycle through available weapon slots in both directions",
            Room().spr(28, x=310).spr(22, x=490),
            inp(46) + key(12 << 8, 40) + key(11 << 8, 40),
            "weapon.distinct>=2",
        )
        yield make(
            "ammo-limit",
            "Collect repeated pistol ammo until the inventory saturates",
            Room([Sector(x2=14200)], [Sprite(40, x=640 * i) for i in range(1, 19)]),
            inp(12) + inp(139, 1400),
            "ammo1.max=200" if g == DUKE else "ammo1.max=156",
            "limits",
        )
        yield make(
            "point-blank-blast",
            "Fire an explosive at the nearest wall to measure splash damage",
            Room([Sector(x2=1344)]).spr(23, x=320),
            inp(40) + inp(9, 900) + inp(9) + key(FIRE, 44),
            "hp.min<100 ammo%d.spent>0" % (4 if g == DUKE else 5),
            "damage",
        )
        yield make(
            "shotgun-spread",
            "Fire at two nearby enemies straddling the crosshair",
            Room()
            .spr(28, x=280)
            .spr(1680 if g == DUKE else 4162, x=2800, y=-200)
            .spr(1680 if g == DUKE else 4162, x=2800, y=200),
            inp(42) + key(FIRE, 34) * 4,
            "ammo2.spent>0 sp1_hp.spent>0",
            "combat",
        )
        yield make(
            "autoaim-height",
            "Test upward aim assistance against an elevated enemy",
            Room().spr(1880 if g == DUKE else 4916, x=3096, z=-20480),
            inp(20) + key(FIRE, 8) * 16,
            "ammo1.spent>0 sp0_z.range>100 sp0_hp.spent>0",
            "combat",
        )
        if g == DUKE:
            for slot, pic, label in [(6, 25, "shrink"), (9, 24, "freeze"), (11, 45, "grow")]:
                r = Room().spr(1680, x=2560).spr(pic, x=240)
                seq = inp(42)
                if slot == 11:
                    r.spr(25, x=140)
                    seq += key(weapon(6), 28)
                yield make(
                    label + "-trooper",
                    label.capitalize() + " a living trooper",
                    r,
                    seq + inp(76, b=FIRE),
                    "ammo%d.spent>0 " % slot + ("sp0_pal.has1=1" if slot == 9 else "sp0_size.range>3"),
                    "combat",
                )
            yield make(
                "remote-pair",
                "Throw two pipe bombs, switch back to the detonator and trigger",
                Room().spr(26, x=200).spr(26, x=340),
                inp(36)
                + inp(7, b=FIRE)
                + inp(33)
                + key(weapon(5), 35)
                + inp(8, b=FIRE)
                + inp(34)
                + key(FIRE, 46),
                "weapon.has10=1 tile26.max>=2 ammo5.spent>=2",
            )
            yield make(
                "tripwire",
                "Plant a bomb, arm its laser, then cross the beam",
                Room([Sector(x2=1152)]).spr(27, x=200),
                inp(20) + inp(11, 1200) + inp(18) + key(FIRE, 62) + inp(23, y=900),
                "tile2566.max>0 tile2567.max>0",
            )
            yield make(
                "bounce-freeze",
                "Fire a freezer projectile between close walls",
                Room([Sector(x1=-1440, x2=2250)]).spr(24, x=300),
                inp(58) + inp(8, b=FIRE) + inp(63),
                "tile1641.max>0 ammo9.spent>0",
            )
        if g == RA:
            yield make(
                "sling-blade",
                "Select the alternate melee blade and swing at a nearby attacker",
                Room().spr(4162, x=1200),
                inp(46) + key(weapon(0), 42) + key(weapon(0), 44) + inp(41, 560, b=FIRE),
                "weapon.has15=1 sp0_hp.spent>0",
            )
    else:
        yield make(
            "machete",
            "Strike a nearby Anubis with the default melee weapon",
            Room().spr(5, tag=100, x=550),
            inp(20) + inp(64, b=PFIRE, target=0),
            "weapon.start=0 sp0_pic.distinct>1",
        )
        yield make(
            "magnum-empty",
            "Run out of Magnum ammunition and switch to the blade",
            Room().spr(5, x=260, tag=28),
            inp(53) + inp(154, b=PFIRE),
            "ammo1.spent>=6 weapon.end=0",
        )
        yield make(
            "machine-gun-reload",
            "Fire a long burst through the M-60 belt and reload",
            Room().spr(5, x=200, tag=29).spr(5, x=360, tag=8, hi=120),
            inp(55) + inp(210, b=PFIRE),
            "ammo2.spent>=30",
        )
        yield make(
            "grenade-cook",
            "Hold a live grenade through the fuse and measure self damage",
            Room().spr(5, x=200, tag=27),
            inp(50) + inp(198, b=PFIRE),
            "hp.min<800 ammo4.spent>0",
            "damage",
        )
        yield make(
            "weapon-swap",
            "Collect Magnum and M-60, then select the Magnum and fire",
            Room().spr(5, tag=28, x=500).spr(5, tag=29, x=1580),
            inp(15) + inp(23, v) + inp(34) + key(pweapon(1), 34) + inp(39, b=PFIRE),
            "weapon.has2=1 weapon.has1=1 ammo1.spent>0",
        )
        yield make(
            "empty-selector",
            "Attempt to equip the Eye of Ra with no weapons collected",
            Room(),
            inp(12) + key(pweapon(6), 30) + inp(36, b=PFIRE),
            "weapon.max=0",
        )
        yield make(
            "autoaim-target",
            "Track a moving lion with a recorded target index and fire",
            Room().spr(5, tag=102, x=3300, y=380).spr(5, x=240, tag=28),
            inp(38) + inp(52, b=PFIRE, target=0),
            "ammo1.spent>0 sp0_x.range>100",
            "combat",
        )
        yield make(
            "magnum-limit",
            "Collect speed loaders to reach the ammunition cap",
            Room(sprites=[Sprite(5, x=i * 600, tag=6, hi=80) for i in range(1, 11)]),
            inp(80, 85),
            "ammo1.max>=200",
            "limits",
        )
        yield make(
            "flame-close",
            "Fire a flame stream at a nearby enemy",
            Room().spr(5, tag=101, x=1900).spr(5, x=150, tag=30),
            inp(32) + inp(60, b=PFIRE, target=0),
            "ammo3.spent>1 sp0_pic.distinct>1",
            "combat",
        )
