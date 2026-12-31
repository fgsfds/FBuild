"""Combined input and pickup cases for the second group of fixed DOS recordings."""

from cases import Case
from formats import AIM, CROUCH, DUKE_ADDONS, JUMP, NAM, PCROUCH, PFIRE, PJUMP, PS, RA, RR, WW2GI, Room, inp


def combined(g):
    # Jump during a signed turn, cross zero in the opposite direction while
    # airborne and crouch on the landing. Relative look changes only in aim mode.
    ps = g == PS
    jump, crouch = (PJUMP, PCROUCH) if ps else (JUMP, CROUCH)
    speed, turn = (68, 7) if ps else (1060, 14)
    seq = (inp(24) + inp(9, speed, -speed, jump if ps else jump | AIM, -turn, 5)
           + inp(18, -speed, speed, 0, turn, -4) + inp(9, speed, 0, 0, -turn)
           + inp(14, b=crouch) + inp(45))
    yield Case(
        g, "turn-in-flight", "movement", "Reverse during a jump, cross angle zero and crouch on landing",
        Room(), seq, {} if ps else dict(episode=DUKE_ADDONS.get(g, 0)),
        ("angle.at33=1796", "angle.at42=0", "angle.at51=252", "angle.end=0",
         "x.range>300", "y.range>300", "z.range>3000", "hp.min>0"),
    )
    if ps:
        # A request during a zero-duration packet must not consume inventory.
        # Only one use is charged for the multi-tick packet between the two.
        seq = (inp(35) + inp(2, b=PFIRE, item=2, frames=0)
               + inp(1, 21, -14, a=-1, item=2, frames=7)
               + inp(3, b=PFIRE, item=2, frames=0) + inp(44))
        yield Case(
            g, "torch-skipped-polls", "inventory", "Skip five item presses around a single seven-tick use",
            Room(), seq, dict(level=1, gear={3: 2, 15: 700, 18: 3}),
            ("input.at35=35", "input.at36=38", "input.at42=38", "input.at43=42",
             "u_1a.start=3", "u_1a.end=2", "magic.spent=100", "x.end=147", "y.end=-98", "angle.end=2020"),
        )
        return

    # The original matrix enabled one timer at a time. Here the two pickups
    # share a room and both respawn, exactly one tick apart.
    amount = {RR: 6, RA: 6, NAM: 20, WW2GI: 28}.get(g, 12)
    yield Case(
        g, "respawn-both", "inventory", "Check both pickup timers and collect the returned ammunition",
        Room().spr(61, x=250).spr(40, x=375),
        inp(32) + inp(58, 1100) + inp(1090) + inp(69, -1200) + inp(32),
        dict(episode=DUKE_ADDONS.get(g, 0), respawn_items=1, respawn_inventory=1),
        ("sp0_flags.at7=32768", "sp1_flags.at8=32768", "sp0_flags.at774=32768",
         "sp0_flags.at775=0", "sp1_flags.at775=32768", "sp1_flags.at776=0",
         f"ammo1.at8={48+amount}", f"ammo1.end={48+amount*2}"),
    )


# Blood samples the player immediately before each command. Leave enough
# trailing neutral input for the last shot and weapon raise to be observable.
BLOOD_CASES = ("TURNBACK.DEM", "ALTFIRE.DEM", "SWITCH.DEM", "RECOIL.DEM")


def blood_demo(name):
    import struct

    from blood_actions import COMMAND, FOLDER

    original = (FOLDER.parent / "TEST118.DEM").read_bytes()
    data = bytearray(original[:411 + 119 * COMMAND.size])

    def add(steps, f=0, turn=0, s=0, buttons=0, keys=0, weapon=0, look=0):
        data.extend(COMMAND.pack(32, f, turn, s, buttons, keys, 0, weapon, look) * steps)

    add(18)
    if name == "TURNBACK.DEM":
        add(13, 4, -27, -2, buttons=1, look=7)
        add(13, -5, 27, 3, buttons=2, look=-7)
    elif name == "ALTFIRE.DEM":
        add(1, buttons=8)
        add(40)
        add(1, buttons=4)
    elif name == "SWITCH.DEM":
        add(1, weapon=1)
        add(16)
        add(1, buttons=4)
        add(24)
        add(1, weapon=2)
        add(21)
        add(1, buttons=4)
    elif name == "RECOIL.DEM":
        add(1, buttons=4)
        add(16, f=4, turn=-5, s=2, look=-9)
        add(16, f=-4, turn=5, s=-2, look=9)
        add(4, buttons=4)
    else:
        raise ValueError(name)
    add(48)
    struct.pack_into("<I", data, 10, (len(data) - 411) // COMMAND.size)
    return bytes(data)
