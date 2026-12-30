"""Two-player command ordering and state at a complete DMO input-buffer refill."""

from cases import Case
from formats import AIM, DUKE_ADDONS, DUKE_GAMES, FIRE, JUMP, PS, USE, Room, inp, key


def pairs(g):
    if g == PS:
        return

    def match(name, description, first, second, goals, ff=1):
        room = Room().spr(1405 if g in DUKE_GAMES else 3845, x=2420, angle=1024, tag=1, z=-9728)
        options = dict(peer=second, coop=1, ffire=ff, episode=DUKE_ADDONS.get(g, 0))
        return Case(g, name, "multiplayer", description, room, first, options, goals)

    # 2,520 interleaved commands fit exactly 1,260 two-player ticks. End each
    # version on a different pair so a repeated, missing or swapped input fails.
    first = (inp(1256) + inp(1, b=JUMP) + inp(1, a=-13) + inp(1, 830, b=FIRE)
             + inp(1, y=-530, a=-9) + inp(1, 1190, a=23))
    second = (inp(1256) + inp(1, a=11) + inp(1, b=FIRE) + inp(1, -1234, a=21)
              + inp(1, 880, b=JUMP) + inp(1, y=1000, a=-16))
    for count, angle, other in ((1259, 2022, 1088), (1260, 2004, 1088), (1261, 2, 1056)):
        yield match(
            f"pair-{count}", f"End on distinct inputs for both players at tick {count}",
            first[:count], second[:count],
            (f"tick.end={count}", f"angle.end={angle}", f"other_angle.end={other}",
             "z.min<-10000", "other_x.min<2420", "other_ammo1.spent>0"),
        )

    for ff in (0, 1):
        status = "on" if ff else "off"
        yield match(
            "pair-respawn-" + status,
            f"Fire on a partner and request respawn on the first tick after refill, friendly fire {status}",
            inp(1070) + key(FIRE, 8) * 20 + inp(320),
            inp(1260) + key(USE, 35) * 6 + inp(43, -900),
            ("ammo1.spent>0", "other_hp.at1260=" + ("0" if ff else "100"),
             "other_hp.at1261=100", "other_x.range>250"),
            ff,
        )

    yield from second_player(g)


def second_player(g):
    tile = 1405 if g in DUKE_GAMES else 3845
    # Player two's inputs occupy the last slot of each interleaved buffer.
    # Use opposite aim modes and independently check both players' commands.
    for coop in (0, 1):
        room = Room().spr(tile, x=2420, angle=1024, tag=coop, z=-9728)
        if coop:
            first = inp(1070) + key(FIRE, 8)*20 + inp(310)
            second = inp(1260) + key(USE, 35)*5 + inp(36, -900, h=-5, b=AIM) + inp(46)
            goals = ("hp.at1260=0", "hp.at1261=100", "other_ammo1.spent>0", "x.range>1000",
                     "horizon.at1440=100", "horizon.at1441=97", "horizon.at1443=91")
            name = "peer-respawn"
            label = "Follow the second player through death and a respawn just after refill"
        else:
            first = inp(1258) + inp(1, a=-16, h=11) + inp(1, 930, a=11, b=JUMP) + inp(1, y=157, a=17)
            second = inp(1258) + inp(1, y=575, a=19, h=7, b=AIM) + inp(1, a=12, h=13, b=AIM | FIRE)
            second += inp(1, -860, a=-11, b=AIM | JUMP, h=-9)
            goals = ("angle.at1259=1062", "angle.at1260=1086", "angle.at1261=1064",
                     "other_angle.at1259=2016", "other_angle.at1260=2038", "other_angle.at1261=24",
                     "horizon.at1259=103", "horizon.at1260=109", "horizon.at1261=104",
                     "ammo1.at1259=48", "ammo1.at1261=47", "x.end<2420")
            name = "peer-duel"
            label = "Follow the second player through a deathmatch refill with independent mouse aim"
        yield Case(
            g, name, "multiplayer", label, room, first,
            dict(episode=DUKE_ADDONS.get(g, 0), coop=coop, peer=second, peer_aim=1),
            ("hp.start=100", *goals), focus=1,
        )
