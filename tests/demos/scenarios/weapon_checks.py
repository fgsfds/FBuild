"""Weapon timing, damage, inventory depletion and scripted shot counts."""

from cases import Case
from formats import DUKE, FIRE, NAM, WW2GI, Room, Sector, inp, key, weapon
from reference import require


def create_script(folder):
    """Apply the tiny fixture to a private copy. DOS cannot nest GAME.CON's includes."""
    marker = b"gamevar WEAPON7_FLAGS 1 0"
    source = (folder / "GAME.CON").read_bytes()
    require(source.count(marker) == 1, "Expected WWII GI's original Colt definition")
    declaration = (folder / "BURST.CON").read_bytes()
    with (folder / "TEST.CON").open("xb") as f:
        f.write(source.replace(marker, marker + b"\r\n" + declaration))


def weapons(g):
    if g == DUKE:
        # DOS has numbered slots but no Last Weapon / Alt Weapon. The port
        # also plays an equivalent stream using its own shortcut commands.
        pickup = inp(8) + inp(10, 1150) + inp(44)
        yield Case(
            g, "last-after-pickup", "weapons", "Return to the pistol and then to a newly picked up shotgun",
            Room().spr(28, x=440),
            pickup + key(weapon(1), 43) + key(FIRE, 20) + key(weapon(2), 62) + key(FIRE, 35),
            goals=("weapon.at62=2", "weapon.at63=1", "weapon.at128=2", "ammo1.spent=1", "ammo2.spent=1"),
            shortcuts=((63, 13), (128, 13)),
        )
        yield Case(
            g, "alternate-after-pickup", "weapons", "Fire both the expander and the shrinker after pickup",
            Room().spr(45, x=440).spr(25, x=190),
            pickup + key(weapon(6), 43) + key(FIRE, 30) + key(weapon(6), 42) + key(FIRE, 40),
            goals=("weapon.at62=6", "weapon.at63=11", "weapon.at138=6", "ammo11.spent=1", "ammo6.spent=1"),
            shortcuts=((63, 12), (138, 12)),
        )
        yield Case(
            g, "last-empty", "weapons", "An empty pistol cannot be selected after automatically switching to the boot",
            Room(), inp(40) + key(FIRE, 1) * 230 + inp(90) + key(FIRE, 60),
            goals=("ammo1.spent=48", "weapon.at397=0", "weapon.end=0"),
            shortcuts=((540, 13),),
        )
        yield Case(
            g, "alternate-empty", "weapons", "After expander depletion, keep the shrinker when its alternate is empty",
            Room().spr(45, x=440).spr(25, x=190),
            pickup + key(weapon(6), 30) + inp(101, b=FIRE) + inp(125) + key(FIRE, 58),
            goals=("weapon.at192=11", "weapon.at193=6", "weapon.end=6", "ammo11.end=0", "ammo6.spent>0"),
            shortcuts=((63, 12), (260, 12), (284, 13)),
        )
    if g == NAM:
        yield Case(
            g, "sniper-interrupt", "weapons", "Request the M16 during the sniper rifle's firing cycle",
            Room().spr(32, x=245), inp(85) + inp(22, b=FIRE) + key(weapon(1), 55) + inp(33, b=FIRE) + inp(55),
            goals=("ammo11.spent=1", "weapon.at115=11", "weapon.at116=1", "ammo1.spent>0"),
        )
        yield Case(
            g, "sniper-depleted", "weapons", "Exhaust every sniper round and keep firing after the automatic switch",
            Room().spr(32, x=245), inp(85) + inp(620, b=FIRE) + inp(100),
            goals=("ammo11.spent=20", "ammo11.at676=1", "ammo11.at677=0", "weapon.at677=1", "ammo1.spent>0"),
        )
        yield Case(
            g, "airstrike-infantry", "actors", "Follow a falling bomb through impact and damage to nearby infantry",
            Room().spr(29, x=2200, z=-12000, size=40).spr(1680, x=2200, y=485, angle=512, size=40),
            inp(79) + inp(60, b=FIRE) + inp(125),
            goals=("sp3_pic.at19=51", "sp3_z.at19=-21419", "sp3_z.at36=-1055",
                   "sp0_pic.at37=1890", "sp1_hp.at36=55", "sp1_hp.at37=-31", "hp.at38=44"),
        )
    if g == WW2GI:
        for burst in (1, 2):
            for target in (False, True):
                room = Room([Sector(x2=14000)]).spr(36, x=300).spr(61, x=218)
                if target:
                    room.spr(1680, x=4210, angle=0, size=40)
                yield Case(
                    g, f"colt-{burst}-" + ("damage" if target else "reload"), "weapons",
                    f"Check {burst} Colt impact(s) per shot, ammunition and damage through a reload",
                    room, inp(55) + key(weapon(7), 38) + key(FIRE, 9) * 13
                    + inp(36) + key(FIRE, 9) * 5 + inp(75),
                    goals=(f"tile2595.at97={burst}", "ammo7.at96=24", "ammo7.at97=23",
                           "ammo7.at207=12", "ammo7.at262=12", "ammo7.at263=11", "ammo7.end=7")
                    + ((f"sp2_hp.at97={34 if burst == 1 else 12}",) if target
                       else ("tile2595.at104=0", f"tile2595.at263={burst}", f"tile2595.max={burst}")),
                    script="gamevar WEAPON7_SHOTSPERBURST 2 0" if burst == 2 else "",
                )
