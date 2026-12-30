"""PowerSlave VCR packet timing and persisted inventory."""

from cases import Case
from formats import PFIRE, PJUMP, PS, Room, inp


def vcr(g):
    if g != PS:
        return
    for frames in (3, 5, 6):
        room = Room().spr(5, x=2200, tag=76, hi=3, flags=257, size=64).spr(5, x=200, tag=29)
        seq = (inp(48) + inp(2, a=22, b=PJUMP, item=1, frames=0)
               + inp(2, 28, -4, b=PFIRE, a=1, h=-3, target=0, frames=frames)
               + inp(1, 24, 12, b=PFIRE, a=-2, h=2, frames=frames) + inp(49))
        yield Case(
            g, f"packet-{frames}", "playback",
            f"Skip repeated zero-frame packets, then move, turn and hold fire for {frames} steps per packet",
            room, seq, goals=("input.at48=48", "input.at49=51", f"input.at{49+frames}=52",
                              f"tick.end={97+3*frames}", f"x.end={80*frames}", "angle.end=0"),
        )
    for health, item, ammo, cost in ((420, 0, 9, 500), (760, 2, 43, 100)):
        # VCR records both the selected slot and the player's current weapon.
        # A fresh map restores full health regardless of the serialized value.
        gear = {0: 7, 1: 2, 2: 9, 3: item, 4: health, 15: 700, 16+item: 2,
                25: 11, 26: ammo, 33: 2, 40: 2}
        room = (Room().spr(5, x=2200, tag=76, hi=3, flags=257, size=64)
                .spr(5, x=3150, y=200, tag=90, hi=5, flags=257, size=64))
        seq = (inp(45) + inp(1, b=PFIRE, target=0, item=item, frames=3)
               + inp(1, 2, 5, b=PFIRE, a=2, h=7, target=1, frames=5)
               + inp(1, 3, -4, b=PFIRE, a=-3, h=-5, frames=6) + inp(39))
        yield Case(
            g, "gear-heart" if item == 0 else "gear-torch", "playback",
            "Load inventory, use an item once, switch targets and destroy a cauldron with the M60",
            room, seq, dict(level=1, gear=gear),
            ("hp.start=800", "weapon.start=2", "magic.start=700", f"magic.spent={cost}",
             f"u_{24+item:x}.start=2", f"u_{24+item:x}.end=1", "ammo2.spent=6", "sp0_stat.end=1024"),
        )
    room = Room().spr(5, x=925, tag=49).spr(5, x=1705, tag=22)
    seq = (inp(8) + inp(27, 79) + inp(14) + inp(3, 90, a=-12, frames=0)
           + inp(1, y=13, b=PFIRE, target=0, item=2, frames=5)
           + inp(1, 3, 12, a=1, b=PFIRE, frames=6) + inp(46))
    yield Case(
        g, "packet-item", "playback", "Pick up a torch, skip three polls and consume it once during a five-step packet",
        room, seq, goals=("input.at50=53", "u_1a.max=1", "u_1a.end=0", "magic.spent=100", "angle.end=24"),
    )
