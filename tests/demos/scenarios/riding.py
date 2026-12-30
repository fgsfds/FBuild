"""Rides Again vehicle identity, transferred ammunition and moving rocks."""

from cases import Case, coop_weapon
from formats import FIRE, JUMP, LEFT, RA, USE, Room, Sector, inp, key


def vehicles(g):
    if g != RA:
        return
    for boat in (False, True):
        label, pic, slot, ammo = ("boat", 7233, 14, 20) if boat else ("bike", 7220, 13, 100)
        mounted, owned = ("u_3bd", "u_355") if boat else ("u_399", "u_354")

        def track():
            return (Room([Sector(x1=-3072, x2=17600, y1=-4700, y2=4700, tag=int(boat))])
                    .spr(40, x=-1700, y=-2100).spr(pic, x=630, angle=0, flags=257))

        for index in (0, 1):
            room = track()
            if not index:
                room.sprites.reverse()
            # The original executable treats slot zero as a cheat mount.
            # Retain that DOS reference, including the duplicate, for diagnosis.
            goals = []
            for i, tick in enumerate((33, 104, 175, 246, 317, 388)):
                on = 1 - i % 2
                goals.extend((
                    f"{mounted}.at{tick}={on}", f"{owned}.at{tick}={on}",
                    f"weapon.at{tick}={slot if on else 1}",
                    f"ammo{slot}.at{tick}={ammo if index else 0}",
                    f"tile{pic}.at{tick}={2 - index - on}",
                    f"reserve{pic}.at{tick}={ammo if not index or not on else 0}",
                ))
            yield Case(
                g, f"{label}-slot-{index}", "vehicles",
                f"Mount and dismount the same {label} three times starting in sprite slot {index}",
                room, inp(32) + key(USE, 70) * 6, goals=tuple(goals),
            )

        seq = (inp(32) + key(USE, 23) + inp(28, 1400, b=JUMP)
               + inp(10, 1150, b=JUMP | FIRE | LEFT, a=5) + key(USE, 26) + key(USE, 21) * 9)
        leave, rejoin, spent = (95, 122, 1) if boat else (166, 188, 5)
        q = Case(
            g, f"{label}-fire-and-retake", "vehicles",
            "Steer and fire, attempt to dismount at speed, then retake the vehicle with its remaining ammo",
            track(), seq,
            goals=(
                "p_3a9.at94>0", "angle.at94>0", *((f"p_3a9.at{leave-1}>0",) if not boat else ()),
                f"{mounted}.at{leave}=0", f"{owned}.at{leave}=0", f"tile{pic}.at{leave}=1",
                f"reserve{pic}.at{leave}={ammo-spent}", f"{mounted}.at{rejoin}=1",
                f"tile{pic}.at{rejoin}=0", f"ammo{slot}.at{rejoin}={ammo-spent}",
                f"{owned}.at{rejoin}=1", f"ammo{slot}.spent={spent}", f"tile{pic}.max=1",
            ),
        )
        yield q if boat else coop_weapon(q, True)

    room = Room([
        Sector(y1=-4096, y2=1180, extra=480, fs=2, fh=780, ceil=-51000),
        Sector(y1=1180, y2=4550, floor=17300, tag=801, ceil=-51000),
    ])
    room.spr(8035, x=1500, y=-1950, z=-4500, flags=257, angle=512, size=40)
    room.spr(1, x=3300, y=0, tag=24, angle=512)
    yield Case(
        g, "rock-impact", "actors", "Carry a rock downhill into the impact sector and split it in two",
        room, inp(181),
        goals=("sp0_y.range>3000", "sp0_z.range>17000", "tile8035.at218=1", "tile8035.at219=0",
               "tile8036.at218=0", "tile8036.at219=2", "sp0_stat.at219=1024"),
    )
