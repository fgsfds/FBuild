from cases import Case, coop_weapon
from formats import (
    CROUCH,
    DOWN,
    FIRE,
    JUMP,
    LEFT,
    RA,
    UP,
    USE,
    Room,
    Sector,
    inp,
    key,
    strip,
)


def vehicles(g):
    if g != RA:
        return
    for boat in (False, True):
        label = "boat" if boat else "bike"
        weapon_id = 14 if boat else 13
        veh = 7233 if boat else 7220
        ammo = 8460 if boat else 78

        def track(end=17600):
            return (
                Room([Sector(x1=-3072, x2=end, y1=-4700, y2=4700, tag=int(boat))])
                .spr(40, x=-1700, y=-2100)
                .spr(veh, x=630, angle=0, flags=257)
            )

        def drive(ticks, b=JUMP, vel=1800, turn=0):
            return inp(ticks, vel, b=b, a=turn)

        def make(n, description, tail, goal="", r=None):
            q = Case(
                g,
                label + "-" + n,
                "vehicles",
                label.capitalize() + ". " + description,
                r or track(),
                inp(32) + key(USE, 23) + tail + inp(70),
                {},
                tuple(
                    (
                        f"weapon.has{weapon_id}=1 ammo{weapon_id}.max>0 u_{957 if boat else 921:x}.has1=1 "
                        + goal
                    ).split()
                ),
            )
            return (
                coop_weapon(q, True)
                if not boat and n in ("ammo", "empty", "enemy", "gun", "drive-empty")
                else q
            )

        yield make("mount", "Mount, wait and dismount", inp(42) + key(USE, 45), "weapon.end=1")
        yield make(
            "accelerate", "Accelerate from a stationary start", drive(72), "x.max>3400 p_3a9.max>=65"
        )
        yield make(
            "brake",
            "Accelerate then apply brakes",
            drive(48) + drive(60, CROUCH, 0),
            "x.max>1700 p_3a9.at101>40 p_3a9.at151=0",
        )
        yield make(
            "reverse", "Engage reverse from a standstill", drive(30, UP, -1100), "x.min<-500 p_3a9.min<0"
        )
        yield make(
            "left",
            "Steer to the left under throttle",
            drive(30) + drive(26, DOWN | JUMP, 960, -10),
            "angle.max>600",
        )
        yield make(
            "right",
            "Steer to the right under throttle",
            drive(30) + drive(26, LEFT | JUMP, 960, 9),
            "angle.range>90",
        )
        yield make(
            "gun",
            "Fire the mounted weapon in motion",
            drive(36) + drive(72, FIRE | JUMP, 1170),
            f"ammo{weapon_id}.spent>0",
        )
        yield make(
            "empty",
            "Exhaust the mounted weapon and attempt more shots",
            inp(710, b=FIRE),
            f"ammo{weapon_id}.spent>0 ammo{weapon_id}.end=0",
        )
        yield make(
            "drive-empty",
            "Run the weapon dry then drive with no ammunition",
            inp(710, b=FIRE) + drive(54),
            f"ammo{weapon_id}.at760=0 ammo{weapon_id}.end=0 x.end>3000 p_3a9.at810>20",
        )
        yield make(
            "ammo",
            "Fire then collect vehicle ammunition",
            inp(62, b=FIRE) + drive(70),
            f"ammo{weapon_id}.spent>0 ammo{weapon_id}.max>{20 if boat else 100} sp2_stat.end=1024",
            track().spr(ammo, x=2850),
        )
        yield make(
            "wall",
            "Drive head-on into a solid boundary",
            drive(88, vel=2650),
            "x.max>2450 x.max<4400",
            track(4400),
        )
        yield make(
            "animal",
            "Drive into a pig crossing the path",
            drive(78, vel=2650),
            "sp2_hp.spent>0",
            track().spr(4945, x=3700),
        )
        yield make(
            "enemy",
            "Use vehicle weapons against Billy Ray",
            drive(63, JUMP | FIRE, 1440),
            f"ammo{weapon_id}.spent>0 sp2_hp.spent>0",
            track().spr(4162, x=5100),
        )
        r = strip([-2304, 2850, 9800])
        r.sectors[0].tag = int(boat)
        r.sectors[1].tag = int(not boat)
        r.spr(40, x=-1700, y=-2100).spr(veh, x=630, angle=0, flags=257)
        yield make("shore", "Cross the shoreline", drive(80), "sector.max=1", r)
        if not boat:
            r = strip([-2048, 2600, 5900, 16000])
            r.sectors[1].floor = -1800
            r.sectors[2].floor = 20000
            r.spr(40, x=-1700, y=-2100).spr(veh, x=630, angle=0, flags=257)
            yield make(
                "jump", "Ride off a raised ramp and land", drive(126), "sector.max=2 z.range>10000", r
            )
            yield make(
                "crash",
                "Collide at speed then try to dismount",
                drive(93, vel=2600) + key(USE, 65),
                "hp.min<100",
                track(9900),
            )
