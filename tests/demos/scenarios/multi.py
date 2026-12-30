"""Two independent, interleaved native input streams."""

from cases import Case
from formats import DUKE, FIRE, PS, USE, Room, inp, key


def versus(g):
    if g == PS:
        return

    def match(n, desc, a, b, goal, coop=1, ff=1, dist=2420):
        r = Room().spr(1405 if g == DUKE else 3845, x=dist, angle=1024, tag=coop, z=-9728)
        return Case(
            g,
            n,
            "multiplayer",
            desc,
            r,
            a,
            dict(peer=b, coop=coop, ffire=ff),
            tuple(("sp0_stat.start=10 sp0_hp.start=100 " + goal).split()),
        )

    shots = inp(43) + key(FIRE, 8) * 29 + inp(85)
    for ff in (1, 0):
        yield match(
            "friendly-fire-" + ("on" if ff else "off"),
            "Shoot a co-op partner with friendly fire " + ("enabled" if ff else "disabled"),
            shots,
            inp(361),
            "ammo1.spent>=7 " + ("sp0_hp.min<=0" if ff else "sp0_hp.min=100"),
            ff=ff,
        )
    yield match(
        "duel", "Exchange pistol fire in a deathmatch", shots, shots, "hp.min<100 sp0_hp.min<100", 0
    )
    yield match(
        "coop-respawn",
        "The second player respawns and walks after dying in co-op",
        shots,
        inp(340) + key(USE, 35) * 5 + inp(41, -970),
        "sp0_hp.min<=0 sp0_hp.end>0 sp0_x.range>800",
    )
    yield match(
        "match-respawn",
        "Respawn in deathmatch and move again",
        inp(340) + key(USE, 35) * 5 + inp(41, 970),
        shots,
        "hp.min<=0 hp.end>0 x.range>800",
        0,
    )
    yield match(
        "coop-strafe",
        "The second player strafes behind a stationary partner",
        inp(130),
        inp(15) + inp(37, -1610, 900) + inp(25, -1410),
        "sp0_x.range>2900 sp0_y.range>1050 hp.end=100",
    )
