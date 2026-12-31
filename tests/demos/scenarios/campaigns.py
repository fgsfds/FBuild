"""Longer runs on the original campaign levels. Only the inputs are generated."""

from cases import Case
from formats import CROUCH, DUKE, FIRE, JUMP, KICK, NWINTER, USE, inp, key
from scenarios.progression import finish


def vent():
    # Open the first two doors, cross the pit and shoot the enforcer.
    fight = (
        inp(8) + key(USE, 18) + inp(27, 0, 1650) + inp(27, -1770, 660) + inp(7)
        + inp(20, 0, 1740) + inp(12, 0, 1740, b=JUMP) + inp(20, -1680)
        + inp(5, a=53) + key(USE, 10) + inp(6, a=-35) + inp(46, 0, 1710, b=FIRE)
        + inp(79, b=FIRE) + inp(12, 100, 1320, b=JUMP | FIRE) + inp(48, b=FIRE)
    )
    # Jump between the crates, break the grate and crawl down the duct.
    duct = (
        inp(11, 1400, -300, b=JUMP) + inp(24) + inp(13, 940, b=JUMP)
        + inp(8, 1880, 95) + inp(21, 1890, 310, b=JUMP) + inp(8, a=-6)
        + inp(9, -580) + inp(9) + inp(7, 0, 1550, b=FIRE)
        + inp(19, 0, 1860, b=JUMP | FIRE) + inp(39, 0, 1460, b=CROUCH | FIRE)
        + inp(9, -1480, a=49, b=CROUCH) + inp(60, -1750, b=CROUCH)
    )
    # The palette-one switch is disabled in single player.
    attempt = (
        inp(6, b=CROUCH) + inp(1, b=CROUCH | USE) + inp(17, b=CROUCH)
        + inp(19, -1730, -250, b=CROUCH) + inp(15, -1170, 1060, b=CROUCH) + inp(10)
    )
    return Case(
        DUKE, "route-e4l8", "routes", "Fight across the loading bay and try the disabled vent switch",
        None, fight + duct + attempt, dict(episode=3, level=7, skill=1),
        ("sp7_pic.at145=860", "sp7_pic.at146=861", "sp718_hp.at255=5", "sp718_hp.at256=-4",
         "weapon.at294=2", "sector.at488=252", "sector.distinct=16", "sector.end=260",
         "sp315_flags.max=0", "sp315_pic.start=138", "sp315_pic.end=138", "weapon.at524=5",
         "hp.min=80", "hp.end=100", "mode.max=0", "nextlevel.end=7"),
        watch=(7, 315, 718),
    )


def winter():
    # Jump over the first obstacle and use the wall switch to leave the entrance.
    entry = (
        inp(4) + inp(4, a=24) + inp(21, -536, -1720) + inp(16, 0, -1720) + inp(49, 0, -1720, b=JUMP)
        + inp(20, 1720) + inp(36, 0, 1680) + inp(11) + inp(8, a=32) + inp(25, 1760) + inp(16)
        + inp(8, a=32) + inp(33, -100, 1610) + inp(4) + key(USE, 12) + inp(8, a=-32)
        + inp(29, 0, -1640, b=FIRE) + inp(28, 1740, -70, b=FIRE) + inp(46, 1740, b=JUMP) + inp(14)
        + key(USE, 19)
    )
    # Shoot the guards and kick down the wooden slats protecting the yellow key.
    yellow = (
        inp(16, 1670, b=FIRE) + inp(9, 1620, b=FIRE, a=-29) + inp(18, b=FIRE)
        + inp(34, 0, -1720, b=FIRE) + inp(12, b=FIRE) + inp(10, a=51) + inp(16, b=FIRE)
        + inp(67, 0, 1610, b=FIRE) + inp(18, 0, 1620, b=FIRE) + inp(8, a=-32) + inp(42, 1610, b=FIRE)
        + inp(9) + inp(8, a=32) + inp(42, 0, 1660, b=KICK) + inp(13)
    )
    # Use the yellow reader, open the door and cross the street.
    street = (
        inp(11, 0, -1580, a=47) + inp(22, 0, -1580) + inp(58, 1720) + inp(10) + inp(39, 80, -1670)
        + inp(10, a=33) + key(USE, 24) + inp(5, 1580, a=-14) + inp(7, 1640) + inp(1, 1670, b=USE)
        + inp(24, 1640) + inp(17, 0, -1710)
    )
    # Push through the revolving door, clear the elevator and ride upstairs.
    lift = (
        inp(8, 0, -1750, a=-32) + inp(77, 0, -1780) + inp(81, -1730, -520, b=JUMP) + inp(42, 0, -1750)
        + inp(8, a=32) + inp(14, 1750) + inp(1, 1750, b=USE) + inp(57, 1720, 110) + inp(7)
        + inp(14, 0, -1750, a=-18) + inp(17, -830, -1700) + inp(34, 0, -1780) + inp(29, 950, -1420)
        + inp(11) + inp(7, 1570, -165, a=36) + inp(14, 1600) + inp(1, 1600, b=USE) + inp(10)
        + inp(19, 1590) + inp(10, 0, -1550) + inp(24, 1690, b=FIRE) + inp(19, b=FIRE)
        + inp(31, 1500, -120) + key(USE, 60)
    )
    # Land on the pressure plate and jump out through the window.
    trigger = (
        inp(10, 1300) + inp(21, 0, 1540) + inp(11, -1660, 200, a=46) + inp(10, -1740)
        + inp(18, -1660, -395, b=FIRE) + inp(14, -1770) + inp(12, -540, 1570, b=JUMP)
        + inp(3, -520, 1580) + inp(14, -1500) + inp(7, a=-36, b=KICK)
        + inp(13, 0, 1530, b=KICK | FIRE) + inp(20, 0, 1560, b=JUMP | FIRE) + inp(15, 0, 1760, b=FIRE)
    )
    # Shoot the barrel from a distance and jump onto the roof through the new opening.
    roof = (
        inp(7, -1660, 365, b=FIRE) + inp(8, -1660, 365, a=27, b=FIRE) + inp(53, -1660, 365, b=FIRE)
        + inp(7, -1300) + inp(12) + inp(20, 0, 815, b=JUMP) + inp(16)
        + inp(12, 1410, 310, b=JUMP, a=-34) + inp(21, 1430, 190) + inp(31, 1660, 215, b=FIRE)
        + inp(17, 1040, 1420, b=FIRE) + inp(6, 425, 1500) + inp(7, 0, 420) + inp(12, -1310, a=39)
        + inp(36, -1520) + inp(10)
    )
    # Take the red key and a second chaingun before leaving the room.
    red = (
        inp(8, -390, 1350) + inp(8, -1490, -466) + inp(7) + inp(17, 0, 1500) + inp(10)
        + inp(18, 0, -1570) + inp(4, 1660, -900) + inp(42, 1680, 20, b=FIRE) + inp(9)
    )
    # Use the red reader, jump through the corner opening and climb to the exit.
    escape = (
        inp(9, 0, -1700, a=29) + inp(13, 0, -1750) + inp(110, -1520, -970, b=FIRE)
        + inp(18, -1550, -1170) + inp(10) + inp(11, -1480, -1340) + inp(18, 0, -1530) + inp(6, a=-24)
        + key(USE, 36) + inp(21, 0, -1590, a=24) + inp(12) + inp(8, -692, -1660) + inp(15)
        + inp(7, b=JUMP) + inp(5, 0, 1730, b=JUMP) + inp(26) + inp(16, -1680, b=JUMP)
    )
    seq = (entry + yellow + street + lift + trigger + roof + red + escape)
    return Case(
        NWINTER, "route-e2l1", "routes", "Use both keys, open the damaged building and complete E2L1",
        None, seq, dict(episode=1, level=0, skill=1),
        ("sp588_pic.at896=130", "sp588_pic.at897=131", "sector.at1560=334", "sector.at1668=356",
         "weapon.at1675=3", "sp74_pic.at1699=8", "sp74_stat.at1699=6", "sp74_stat.at1700=1024",
         "hp.min=8", "sector.at1950=349", "sector.has345=1", "sector.has358=1",
         "sector.at2020=346", "ammo3.gain=100", "ammo3.spent=76", "ammo3.end=24",
         "sp0_pic.at2332=130", "sp0_pic.at2333=131", "sector.at2458=399", "sector.distinct=84",
         "sector.end=363", "hp.end=16", *finish(2466, 0, 1)),
        watch=(0, 588, 74),
    )
