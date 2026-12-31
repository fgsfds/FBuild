"""DOS command boundaries, game-mode switches and independent respawn settings."""

from cases import Case
from formats import (
    AIM, CENTER, DUKE, DUKE_ADDONS, DUKE_GAMES, FIRE, JUMP, NAM, PFIRE, PJUMP, PS, RA, RR, USE, WW2GI,
    Room, Sector, Wall, inp, key,
)


def vcr_edges():
    # Timeless records still carry inputs and advance the packet counter.
    # Neither the first nor the last simulation update need be at the file edge.
    for name, description, seq, goals in (
        ("leading", "Skip two initial attacks before the first update",
         inp(2, 88, b=PFIRE, frames=0) + inp(8) + inp(2, 35, b=PJUMP, frames=3) + inp(16),
         ("input.start=3", "input.end=28", "tick.end=30", "z.min=-10752", "x.end=210")),
        ("trailing", "Consume two final attacks without advancing time",
         inp(12) + inp(1, 55, a=5, frames=4) + inp(2, -88, b=PFIRE, frames=0),
         ("input.end=13", "tick.end=16", "x.end=220", "angle.end=80")),
        ("middle", "Apply only the one active packet among seven skipped polls",
         inp(3, b=PFIRE, frames=0) + inp(1, 68, a=10, frames=2) + inp(4, 33, 44, a=-8, frames=0),
         ("input.start=4", "input.end=4", "tick.end=2", "x.end=136", "angle.end=80")),
    ):
        yield Case(PS, "zero-" + name, "playback", description, Room(), seq, goals=goals)
    for frames in (1, 7):
        yield Case(
            PS, f"one-packet-{frames}", "playback", "Play a single packet through its last update",
            Room(), inp(1, 45, -70, a=33, b=PFIRE, frames=frames),
            goals=("input.end=1", f"tick.end={frames}", f"x.end={45*frames}",
                   f"y.end={-70*frames}", f"angle.end={132*frames}"),
        )


def dmo_edges(g):
    options = dict(episode=DUKE_ADDONS.get(g, 0))
    if g in DUKE_GAMES:
        # RR and Rides Again use a 1,024-input minimum for generated files.
        short = inp(1, 730, a=27, b=JUMP) + inp(1, -1000, -900, a=-7, b=FIRE)
        for length, angle in ((1, 54), (2, 40)):
            yield Case(
                g, f"short-{length}", "playback", "Start playback and end immediately after a turn",
                Room(), short[:length], options,
                (f"tick.end={length}", "angle.start=54", f"angle.end={angle}", "x.start>0"),
            )
    yield Case(
        g, "look-limits", "playback", "Toggle mouse aim, clip the horizon and release the aim button",
        Room(), inp(3, h=9) + inp(3, h=-13) + inp(3, b=AIM, h=15) + inp(2, b=AIM, h=-17)
        + inp(5, b=AIM, h=99) + inp(5, b=AIM, h=-87) + inp(3, h=-7) + inp(10) + inp(2, b=CENTER) + inp(22),
        dict(options, aim=1),
        ("horizon.start=127", "horizon.at6=100", "horizon.at9=115", "horizon.at11=97",
         "horizon.at16=299", "horizon.at21=79", "horizon.at25=100", "horizon.end=100"),
    )
    # A stored delta block carries 1,638 ten-byte commands. Two more file
    # boundaries fall on the 2,520-input refills. Distinguish every side of each.
    seq = (inp(1636) + inp(1, 250, a=-9) + inp(1, y=70, a=11, b=FIRE)
           + inp(1, -230, a=-2) + inp(879)
           + inp(1, 910, b=JUMP | AIM, a=13, h=29)
           + inp(1, 0, -510, b=AIM, a=-9, h=-3)
           + inp(1, -620, b=AIM | FIRE, a=5, h=11)
           + inp(2517) + inp(1, -440, a=-23, b=FIRE)
           + inp(1, 0, 720, a=8, b=JUMP) + inp(1, 850, a=22, b=AIM, h=-35))
    angles = ((1637, 2030), (1638, 4), (1639, 0), (2519, 26), (2520, 8),
              (2521, 18), (5039, 2020), (5040, 2036), (5041, 32))
    for length, horizon in ((2519, 114), (2520, 112), (2521, 117), (5041, 82)):
        yield Case(
            g, f"solo-{length}", "playback", f"End on a distinct movement and turn at input {length}",
            Room(), seq[:length], options,
            (f"tick.end={length}", *(f"angle.at{t}={a}" for t, a in angles if t <= length),
             f"horizon.end={horizon}", "ammo1.at2518=47", "mode.max=0", "nextlevel.max=0"),
        )


def spawns(g):
    # Tile 61 is inventory. Tile 40 is ammo. Leave both pickups alone until
    # their separate timers expire, then cross their original positions again.
    amount = {RR: 6, RA: 6, NAM: 20, WW2GI: 28}.get(g, 12)
    again = {NAM: 1216, WW2GI: 1208}.get(g, 1225)
    gear = {RR: "p_318.at7=2000", RA: "p_322.at7=2000", NAM: "p_126.at7=30"}.get(g, "p_126.at7=200")
    for inventory in (0, 1):
        label = "inventory" if inventory else "items"
        checks = (
            ("sp0_flags.at7=32768", "sp0_flags.at774=32768", "sp0_flags.at775=0",
             "sp1_stat.at8=1024", f"ammo1.end={48+amount}")
            if inventory else
            ("sp0_stat.at7=1024", "sp1_flags.at8=32768", "sp1_flags.at775=32768",
             "sp1_flags.at776=0", f"sp1_flags.at{again}=32768", f"ammo1.end={48+2*amount}")
        )
        if g != WW2GI:
            checks += (gear,)
        yield Case(
            g, f"respawn-only-{label}", "inventory", f"Allow only {label} to respawn and return for the refill",
            Room().spr(61, x=250).spr(40, x=375),
            inp(32) + inp(58, 1100) + inp(1090) + inp(69, -1200) + inp(10),
            dict(episode=DUKE_ADDONS.get(g, 0), respawn_items=1-inventory, respawn_inventory=inventory),
            ("sp0_pic.start=61", "sp1_pic.start=40", "ammo1.start=48", f"ammo1.at8={48+amount}", *checks),
        )


def switches(g):
    # Only the multiplayer switch is in reach. A shared tag links all three.
    duke = g in DUKE_GAMES
    tile, access = (138, 130) if duke else (90, 82)
    for mode in ("solo", "coop", "deathmatch"):
        room = Room()
        options = dict(episode=DUKE_ADDONS.get(g, 0))
        for pic, y, pal in ((tile, 0, 1), (tile, 1800, 0), (access, -1800, 21)):
            room.spr(pic, x=660, y=y, z=-7400, flags=400, pal=pal, angle=1024, tag=71, size=32)
        if mode != "solo":
            coop = int(mode == "coop")
            options.update(peer=inp(56), coop=coop)
            room.spr(1405 if duke else 3845, x=2500, angle=1024, tag=coop, z=-9728)
        active = int(mode == "deathmatch")
        checks = (
            f"sp0_flags.start={401*active}", f"sp0_tag.start={71*active}", f"sp0_size.start={32*active}",
            f"sp0_pal.start={1-active}", "sp1_flags.start=401", "sp1_tag.start=71",
            "sp2_flags.start=401", "sp2_pal.start=21", "sp2_tag.start=71",
        )
        for i, pic in enumerate((tile, tile, access)):
            checks += (f"sp{i}_pic.at15={pic}", f"sp{i}_pic.at16={pic+active}", f"sp{i}_pic.end={pic+active}")
        yield Case(
            g, "switch-" + mode, "switches", "Use a multiplayer switch beside a linked switch and a colored lock",
            room, inp(15) + key(USE, 40), options, checks,
        )


def forcefields():
    # Wall data uses eight 32-bit words per wall. The force field's extra
    # value lands in word 255 or 65,535, where a short delta index can look
    # like the terminator. The distant sector never affects the shot.
    for count in (32, 8192):
        sectors = [Sector(x1=-2048 + i*4096, x2=2048 + i*4096) for i in range(-7, 1)]
        if count == 8192:
            a, b, c, d = sectors[0].vertices()
            # Subdivide the two outer edges equally, preserving both portals.
            n = (count - 32) // 2
            top = [(a[0]+j, a[1]) for j in range(1, n+1)]
            bottom = [(c[0]-j, c[1]) for j in range(1, n+1)]
            sectors[0].poly = (a, *top, b, c, *bottom, d)
        room = Room(sectors=sectors, startsect=7, angle=1024)
        room.walls[7, 3] = Wall(over=663, flags=85)
        room.walls[6, 1] = Wall(over=663, flags=85)
        field = f"wextra{count-1}"
        yield Case(
            DUKE, f"forcefield-{count}", "combat", "Shoot the force field on the final wall",
            room, inp(12) + inp(28, b=FIRE) + inp(20),
            goals=(f"{field}.at36=-1", f"{field}.at37=1", f"{field}.at38=0", f"{field}.end=0",
                   f"{field}.distinct=3", "ammo1.spent=1", "sector.end=7", "hp.end=100"),
        )


def boundaries(g):
    if g == DUKE:
        yield from forcefields()
    if g == PS:
        yield from vcr_edges()
    else:
        yield from dmo_edges(g)
        yield from spawns(g)
        yield from switches(g)
