"""Timed keyboard plans for the original Witchaven and TekWar executables."""

players = {"wh1": 0x1BCC54, "wh2": 0x208654}
keys = {
    "wh1": dict(forward=273, backward=274, jump=120, crouch=99),
    "wh2": dict(forward=273, backward=274, jump=97, crouch=122),
    "tw": dict(forward=119, backward=115, jump=32, crouch=306),
}
cases = {
    "idle": (400, []),
    "walls": (990, [(0, 310, "forward"), (420, 380, "backward")]),
    "jump": (530, [(0, 12, "jump")]),
    "crouch": (530, [(0, 155, "crouch")]),
}


def plan(g, case, cycles):
    if case == "level":
        return action(g, cycles)
    t = 700 if g == "tw" else 1870
    length, acts = cases[case]
    if g == "tw":
        startup = []
        loc = [0x3C59D4, 0x3C59D8, 0x3C59DC, 0x1F6F58, 0x1F6F98]
    else:
        startup = (
            [(v, v + 6, 13) for v in (400, 520, 640, 760, 880, 1000)]
            if g == "wh1"
            else [(300, 306, 32), (440, 446, 32)] + [(v, v + 6, 13) for v in (610, 740, 870, 1000)]
        )
        p = players[g]
        hp = 0x141 if g == "wh1" else 0x191
        loc = [p + x for x in [0, 4, 8, 12, 16, 24, 28, 32, hp, hp + 4]]
    return dict(
        n=t + length,
        keys=startup + [(t + pos, t + pos + duration, keys[g][k]) for pos, duration, k in acts],
        room=True,
        cycles=cycles,
        watches=loc,
    )


def action(g, speed):
    p = plan(g, "idle", speed)
    p["room"] = False
    t = 700 if g == "tw" else 1870
    p["keys"] += [
        (t, t + 90, keys[g]["forward"]),
        (t + 180, t + 222, 275),
        (t + 260, t + 350, keys[g]["forward"]),
        (t + 380, t + 424, 46 if g == "tw" else 306),
    ]
    p["n"] = t + 550
    return p
