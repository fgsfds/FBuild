"""Unambiguous final inputs and a DOS counterpart for the mixed VCR recorder check."""

from cases import Case
from formats import DUKE_ADDONS, DUKE_GAMES, FIRE, JUMP, PFIRE, PJUMP, PS, RA, RR, Room, inp


def mixed_inputs():
    # The native recorder is fed fractional turns using two polls per tick.
    # These are the expected whole VCR turns after carrying the remainder.
    return (inp(2) + inp(1, 12, 4, a=1, h=2, b=PFIRE, target=0, item=2)
            + inp(1, -8, 7, b=PFIRE, target=1, h=-3)
            + inp(1, 0, -14, a=-1, b=PFIRE, target=1, h=4)
            + inp(1, -17, -1, a=-2, b=PJUMP, h=-4, item=0)
            + inp(1, 32, 11, a=2, b=PJUMP | PFIRE)
            + inp(3) + inp(1, -7, 17, a=3, b=PFIRE) + inp(1, a=-1, h=1))


def catchup_inputs():
    # A single poll can advance 2, 3 or 4 ticks. The VCR writer must emit one
    # one-step input per update. The last three groups change turn direction.
    return (inp(1, 12, -8, a=1) + inp(2, -14, 3, a=-2) + inp(3, 15, 2, a=2)
            + inp(4, 4, -16, a=-1) + inp(4, 10, 5, a=3))


def terminals(g):
    if g in (*DUKE_GAMES, RR, RA):
        seq = (inp(2440) + inp(14, 1170, b=FIRE) + inp(60)
               + inp(5, y=-700, a=6) + inp(1, a=-12, b=JUMP)
               + inp(1, 1370, a=17) + inp(15) + inp(1, -650, a=32, b=FIRE))
        yield Case(
            g, "final-refill", "playback", "Jump over the input refill and turn while firing on the very last tick",
            Room(), seq, dict(episode=DUKE_ADDONS[g]) if g in DUKE_ADDONS else {},
            ("tick.end=2537", "angle.at2519=60", "angle.at2520=36", "angle.at2521=70",
             "angle.at2536=70", "angle.end=134", "z.range>3000", "ammo1.spent>0",
             "mode.max=0", "nextlevel.max=0"),
        )
    if g == PS:
        yield Case(
            g, "catch-up", "playback", "Advance through five variable-length turns recorded as single ticks",
            None, catchup_inputs(), dict(level=1),
            ("tick.end=14", "angle.start=1540", "angle.at3=1524", "angle.at6=1548",
             "angle.at10=1532", "angle.end=1580", "x.end=31002", "y.end=20931"),
        )
        yield Case(
            g, "mixed-turns", "playback", "Combine short turns, movement, item requests, targets and fire",
            None, mixed_inputs(), dict(level=1),
            ("tick.end=12", "angle.distinct>=4", "x.range>10", "y.range>10"),
        )
