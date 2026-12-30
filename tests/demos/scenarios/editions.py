"""Duke-compatible releases with their own campaign maps, scripts and weapon rules."""

from cases import Case
from formats import (
    CROUCH,
    DUKE_ADDONS,
    FIRE,
    JUMP,
    NAM,
    NWINTER,
    RUN,
    VACA,
    WW2GI,
    Room,
    Sector,
    inp,
    key,
    mapname,
    weapon,
)

# Caribbean replaces the enforcer tiles with island actors, and omits
# several Atomic enemies and the expander.
VACA_UNAVAILABLE = {
    "ai-enforcer", "ai-enforcer-spit", "ai-enforcer-jump",
    "fire-expander", "ammo-expander", "grow-trooper",
    "ai-alien-queen", "ai-queen-guard", "ai-trooper-sitting", "ai-enforcer-guard",
    "ai-tank", "ai-protector-drone", "ai-protector-guard", "ai-protector-hanging", "ai-protector-jump",
}
# These Duke pickups, effects and switch tiles have different functions in the military games.
DUKE_ONLY = {
    "ammo-devastator", "ammo-expander", "ammo-freezer", "ammo-rocket", "ammo-shrinker",
    "atomic-cap", "atomic-health", "bounce-freeze", "fire-devastator", "freeze-trooper",
    "grow-trooper", "hand-door", "hologram", "key-unlock", "scuba-air", "scuba-kit", "tripwire",
}
GI_UNAVAILABLE = {
    "jetpack-flight", "jetpack-expire",
    "boots", "boots-slime", "heal-cola", "heal-six-pack", "night-expire", "night-vision",
    "stimulant", "stimulant-repeat",
}
# Both games cover less ground per input. Preserve the original order of
# buttons and turns while giving each route enough speed to reach its target.
LONG_ROUTES = {
    "exit", "switch-door", "dip-door", "pressure-pad", "no-monsters", "secret-return", "sector-cross",
    "ledge-jump", "low-tunnel", "fall-fire", "strafe-left", "run-coast",
}
GI_ROUTES = {
    "walk-stop", "diagonal", "brake-reverse", "circle-strafe", "long-jump", "wall-slide", "slanted-wall",
    "corridor", "stairs-up", "stairs-down", "lean-left", "lean-right", "sector-return", "wade",
    "sprite-gap", "trigger-blocked", "exit-timed", "fatal-fall", "delta-block", "sync-buffer",
}


def faster(seq, percent):
    def axis(v):
        return max(-2420, min(2420, round(v * percent / 100)))

    return [(axis(x), axis(y), *rest) for x, y, *rest in seq]


# Only retain encounters that have a working actor at the original tile.
# Require movement or damage in addition to wake-up in the status lists.
SOLDIERS = {
    1680: "infantry",
    1744: "crouching-soldier",
    1715: "marksman",
    2000: "patrol",
    2001: "sentry",
    2120: "rifleman",
    2121: "rifleman-guard",
}


def encounter(q):
    tile = q.room.sprites[0].pic
    name = SOLDIERS.get(tile)
    goal = "hp.min<100"
    if q.g == NAM:
        if tile == 1682:
            name, goal = "infantry-guard", "sp0_x.range>500"
        elif tile == 2360:
            name = "rotating-turret"
        elif tile == 2165:
            name = "tank"
    if name:
        q.name = "ai-" + name
        q.description = "Engage the " + name.replace("-", " ")
        q.goals = ("sp0_stat.has1=1", goal)
        return q


def equipment(q):
    """Use the local names for weapon slots that used to hold Duke's equipment."""
    nam = q.g == NAM
    primary = "M16" if nam else "Thompson"
    secondary = "shotgun" if nam else "MP40"
    machine_gun = "M60" if nam else "BAR"
    launcher = "LAW" if nam else "bazooka"
    grenade = "M79" if nam else "grenade Garand"
    if q.name == "shrink-trooper":
        q.name = "grenade-impact"
        q.description = f"Fire the {grenade} at a soldier"
        # Release fire before the automatic switch can fire the primary weapon.
        q.room.sprites[0].x = 1900
        q.seq = inp(42) + inp(8, b=FIRE) + inp(115)
        q.goals = ("ammo6.spent>0", "ammo1.spent=0", "sp0_hp.spent>0")
    elif q.name == "shotgun-spread" and not nam:
        q.name = "mp40-targets"
    elif q.name == "armor" and not nam:
        q.name = "sniper-ammo-under-fire"
        q.description = "Collect ammunition for the sniper rifle under enemy fire"
        q.goals = ("ammo11.gain=5", "hp.min<100")
    elif q.name == "stimulant-limit" and not nam:
        q.name = "mortar-limit"
        q.description = "Try collecting another box of mortar shells at the carrying limit"
    elif q.name == "boots-slime":
        q.name = "flare-drain"
        q.description = "Cross a hazardous floor with trip flares in the boots inventory slot"
    elif q.name in ("heal-cola", "heal-six-pack"):
        q.name = "fall-" + ("bomb" if q.name == "heal-cola" else "medkit")
        q.description = "Check health after landing next to a " + q.name[5:]
    else:
        for old, new in (
            ("pistol", primary), ("sidearm", primary), ("shotgun", secondary),
            ("chaingun", machine_gun), ("rpg", launcher), ("shrinker", grenade),
            ("freezethrower", "flamethrower"), ("pipebombs", "grenade"),
            ("jetpack", "Huey"), ("stimulant", "tank"), ("steroids", "the tank"),
        ):
            q.name = q.name.replace(old, new.lower().replace(" ", "-"))
            q.description = q.description.replace(old, new)
    return q


def military(q):
    """Adapt a fresh case from the Duke generator. Each result gets its own DOS reference."""
    nam = q.g == NAM
    name = q.name
    if name.startswith("ai-"):
        return encounter(q)
    if name in DUKE_ONLY or (not nam and name in GI_UNAVAILABLE):
        return
    if name in LONG_ROUTES or (not nam and name in GI_ROUTES):
        q.seq = faster(q.seq, 155 if nam else 200)
        if name == "run-coast":
            q.seq[14:52] = inp(48 if nam else 61, x=1980, b=RUN)
        elif name == "brake-reverse":
            q.seq[14:14] = inp(3, x=2420)
    elif name == "coop-strafe" and not nam:
        q.options["peer"] = faster(q.options["peer"], 112)
    elif name == "ammo-limit":
        q.description = "Collect several magazines and check the starting weapon's ammo limit"
        q.goals = ("ammo1.max=180" if nam else "ammo1.max=168",)
    elif name in ("recoil", "blast-skill-1", "blast-skill-4"):
        q.description = "Fire a rocket against a nearby wall and take lethal blast damage"
        if name == "recoil":
            q.name = "rocket-point-blank"
        q.goals = ("ammo4.spent=1", "hp.min=0")
    elif name == "remote-pair":
        q.name = "grenade-pair"
        q.description = "Throw two timed grenades and take splash damage without a remote detonator"
        q.goals = ("weapon.has10=0", "tile26.max>=2", "ammo5.spent>=2", "hp.min<100")
    elif name == "fire-pipebomb":
        q.name = "grenade-switch"
        q.description = "Throw the last grenade and switch back to the starting weapon"
        q.goals = ("weapon.has5=1", "ammo5.spent=1", "weapon.has10=0", "weapon.end=1")
    elif name == "barrel-knockback":
        q.goals = ("hp.min<100", "x.min<0")
    elif name == "melee":
        q.room.sprites[0].x = 650
    elif name == "autoaim-height":
        q.description = "Fire at a soldier dropping from above the player"
        target = q.room.sprites[0]
        target.pic, target.x, target.z = 1680, 3400, -8192
    elif name == "projectile-enemy":
        target = q.room.sprites[0]
        target.pic, target.x = 1680, 3380
    elif name == "night-expire":
        q.seq += inp(2700)
    elif name == "medkit-full" and not nam:
        q.goals = ("p_c4.max=2", "p_c4.end=2", "hp.min=100")
    elif name == "boots":
        q.name = "trip-flare"
        q.description = "Pick up a set of trip flares"
        q.goals = ("p_126.end=30", "sp0_stat.distinct>=2")
    elif name == "death-use" and nam:
        q.room.spr(1680, x=1300, y=-700).spr(2000, x=1600, y=-1000)
    elif name == "solid-sprite" and not nam:
        q.room.sprites[0].pic = 140
        q.room.sprites[0].size = 64
    elif name == "respawn-monster":
        q.name = "respawn-flag"
        q.description = "Check the soldier remains down with the monster respawn flag set"
        q.seq += inp(1800)
        q.goals = ("enemycount.start=1", "enemycount.end=0", "ammo2.spent>0")
    elif name == "medkit" and not nam:
        q.room.sprites[0].x = 260
        q.seq = faster(q.seq, 200)
    elif name == "fire-expander":
        q.name = "sniper-rifle"
        q.description = "Collect the sniper rifle and fire several shots"
        q.room = Room().spr(32, x=245)
        q.seq = inp(85) + inp(70, b=FIRE) + inp(90)
    elif name == "fire-tripbomb":
        q.name = "plant-claymore" if nam else "plant-tnt"
        q.description = "Approach a wall and plant a charge"
        q.room = Room([Sector(x2=1530)]).spr(27, x=300)
        q.seq = inp(14) + inp(27, x=1760) + inp(32) + key(weapon(8), 44) + inp(48, b=FIRE) + inp(91)
        q.goals = ("weapon.has8=1", "ammo8.spent=1", "tile2566.max>0")
    return equipment(q)


def adapt(g, q):
    q.g = g
    if g in DUKE_ADDONS:
        if g == VACA and q.name in VACA_UNAVAILABLE:
            return
        if g == NWINTER and q.name in ("ai-pig-cop", "ai-pig-dive", "ai-pig-guard"):
            # Nuclear Winter moved the pig cops to make room for the boss.
            q.room.sprites[0].pic += 2
        q.options["episode"] = DUKE_ADDONS[g]
        return q
    return military(q)


# Each entry lists the episode, the number of distinct shipped maps and
# whether the episode is intended for deathmatch. Omit duplicate menu slots.
EPISODES = {
    NAM: ((0, 7, False), (1, 8, False), (2, 11, True), (3, 8, True)),
    WW2GI: ((0, 7, False), (1, 7, False), (2, 8, True), (3, 8, True)),
    VACA: ((2, 8, False), (1, 4, True)),
    NWINTER: ((1, 8, False),),
}


# Automatic pickups change the firing weapon before the player pulls the trigger.
FIRING_SLOT = {
    NAM: {"E1L2": 6, "E1L6": 2, "E1L7": 3, "E2L1": 3},
    WW2GI: {"E2L4": 3},
    VACA: {"VACADM2": 2},
    NWINTER: {"E2L6": 4, "E2L7": 2},
}
EMPTY_START = {NAM: {"E3L7", "E3L8", "E3L9", "E3L11"}, WW2GI: {"E4L1"}}


def campaign(g):
    # Keep the installed level intact. A second input stream exercises
    # multiplayer spawn points on the deathmatch maps.
    for episode, levels, deathmatch in EPISODES[g]:
        for level in range(levels):
            options = dict(episode=episode, level=level)
            level_id = mapname(g, episode, level).removesuffix(".MAP")
            if deathmatch:
                options["peer"] = inp(20) + inp(42, x=1230, a=-5) + inp(45, b=FIRE) + inp(33)
                group = "deathmatch"
                action = "Move both players, turn and fire"
                seq = inp(18) + inp(48, y=1250, a=7) + inp(42, b=FIRE) + inp(32)
            else:
                group = "campaign"
                action = "Advance, jump, turn and fire from a crouch"
                seq = (
                    inp(12) + inp(42, x=1250) + inp(18, b=JUMP, x=820)
                    + inp(32, y=1170, a=-8) + inp(38, b=CROUCH | FIRE) + inp(25)
                )
            goals = ("hp.start>0", "angle.range>150")
            if level_id in EMPTY_START.get(g, ()):
                action = "Move, turn and attempt to fire with no starting ammunition"
                goals += ("ammo1.max=0", "y.range>100")
            else:
                slot = FIRING_SLOT[g].get(level_id, 1)
                goals += (f"ammo{slot}.spent>0",)
            yield Case(g, group + "-" + level_id.lower(), group, f"{action} in {level_id}",
                       None, seq, options, goals)


# Test the actual tile scripts in the supplied CON files. Some tiles are
# shared with Duke, but have completely different behavior in these releases.
BATTLEFIELD = (
    ("field-medic", 1726, 0, "sp0_x.range>500", "sp0_hp.spent>0"),
    ("demolition", 1739, 0, "sp0_x.range>500", "sp0_hp.spent>0"),
    ("allied-soldier", 2149, 0, "sp0_x.range>500", "sp0_hp.spent>0"),
    ("air-mine", 58, -12000, "hp.min<100"),
    ("shrapnel", 1553, -12000, "sp0_z.range>500"),
    ("flame", 1889, 0, "hp.min<100"),
    ("napalm", 2200, 0, "hp.min<100"),
    ("mortar", 2700, 0, "hp.min<100"),
    ("projectile", 3796, -12000, "sp0_x.range>500"),
    ("smoke", 1551, -12000, "sp0_z.range>100"),
)
ACTORS = {
    VACA: (
        ("beach-bather", 1312, 0, "sp0_hp.spent>0"),
        ("island-dragon", 2120, 0, "hp.min<100", "sp0_hp.spent>0"),
        ("seagull", 2150, -12000, "sp0_x.range>500", "hp.min<100"),
        ("beach-babe", 2165, 0, "sp0_x.range>500"),
        ("gull-dropping", 1638, 0, "sp0_z.range>0"),
    ),
    NWINTER: (
        ("walking-santa", 2000, 0, "hp.min<100", "sp0_hp.spent>0"),
        ("flying-santa", 2045, -12000, "hp.min<100", "sp0_z.range>500"),
        ("uzi-elf", 3800, 0, "sp0_x.range>500", "hp.min<100"),
        ("uzi-guard", 3801, 0, "sp0_x.range>500", "hp.min<100"),
        ("gun-elf", 4000, 0, "sp0_hp.spent>0", "hp.min<100"),
        ("gun-guard", 4001, 0, "sp0_hp.spent>0", "hp.min<100"),
        ("snowman", 3841, 0, "sp0_hp.spent>0", "hp.min<100"),
        ("snowball", 3882, 0, "hp.min<100"),
        ("snowmaker", 3787, -12000, "tile3697.max>0"),
        ("snowflake", 3697, -12000, "sp0_z.range>0"),
    ),
    NAM: (
        *BATTLEFIELD,
        ("radioman", 1679, 0, "sp0_x.range>500", "sp0_hp.spent>0"),
        ("airstrike", 29, -12000, "hp.min<100"),
        ("rocket", 2680, -12000, "sp0_x.range>500"),
        ("claymore", 3644, 0, "hp.min<100"),
        ("claymore-blast", 3645, 0, "hp.min<100"),
        ("f105", 2675, -12000, "sp0_z.range>100"),
        ("huey-down", 3675, 0, "sp0_z.range>100"),
        ("ambush", 2725, 0, "hp.min<100", "sp0_hp.spent>0"),
    ),
    WW2GI: (
        *BATTLEFIELD,
        ("tank", 2166, 0, "sp0_hp.spent>0", "hp.min<100"),
        ("bomber", 34, -12000, "sp0_z.range>500"),
        ("paraplane", 69, -12000, "sp0_z.range>500"),
        ("airstrike", 2675, -12000, "hp.min<100"),
        ("rising-rocket", 3574, -12000, "sp0_z.range>500"),
        ("falling-rocket", 3575, -12000, "hp.min<100"),
        ("officer", 2762, 0, "hp.min<100", "sp0_x.range>500"),
        ("ss-trooper", 1950, 0, "hp.min<100", "sp0_x.range>500"),
        ("belt-feeder", 2117, 0, "sp0_hp.spent>0"),
        ("ducking-soldier", 2118, 0, "hp.min<100", "sp0_hp.spent>0"),
        ("running-soldier", 2119, 0, "sp0_hp.spent>0"),
        ("smoke-spawner", 307, 0, "sp0_z.range>0"),
        ("parachute-box", 1027, 0, "sp0_hp.spent>0"),
        ("break-window", 3339, 0, "sp0_hp.spent>0"),
    ),
}


def extra(g):
    yield from campaign(g)
    opts = {"episode": DUKE_ADDONS[g]} if g in DUKE_ADDONS else {}
    for name, tile, height, *goals in ACTORS[g]:
        room = Room().spr(tile, x=2200, z=height, size=40)
        seq = inp(80) + inp(60, b=FIRE) + inp(95)
        description = "Observe the " + name.replace("-", " ") + " before and after a burst of fire"
        yield Case(g, name, "actors", description, room, seq, opts, ("sp0_activity.range>0", *goals))
    if g == VACA:
        room = Room().spr(3400, x=2300)
        seq = inp(20) + inp(30, x=1350) + inp(110)
        yield Case(g, "beach-ball", "scenery", "Approach the ball and follow its bounce", room, seq, opts,
                   ("sp0_x.range>500", "sp0_z.range>100"))
    if g not in (NAM, WW2GI):
        return
    pickups = [
        ("mine", 38, "hp.min<100"),
        ("sniper-pickup", 32, "ammo11.gain>0"),
        ("grenade-pickup", 26, "ammo5.gain=1"),
        ("charge-pickup", 27, "ammo8.gain=1"),
    ]
    if g == NAM:
        pickups.extend([
            ("apers-mines", 48, "p_126.max=50"),
            ("mine-detector", 921, "p_126.max=100"),
            ("blue-team", 904, "p_110.max=60"),
        ])
    else:
        pickups.extend([
            ("mine-bundle", 48, "p_110.max=300"),
            ("small-medkit", 52, "p_c4.max=1"),
            ("colt-ammo", 61, "ammo7.gain=12"),
            ("sniper-ammo", 54, "ammo11.gain=5"),
            ("bazooka-rounds", 59, "ammo4.gain=3"),
        ])
        room = Room().spr(36, x=300)
        seq = inp(14) + inp(27, x=1760) + inp(32) + key(weapon(7), 44) + inp(48, b=FIRE) + inp(91)
        yield Case(g, "colt-1911", "weapons", "Pick up and fire the Colt 1911", room, seq,
                   goals=("weapon.has7=1", "ammo7.gain=12", "ammo7.spent>0"))
    for name, tile, goal in pickups:
        room = Room().spr(tile, x=450)
        seq = inp(14) + inp(31, x=1650) + inp(60)
        yield Case(g, name, "inventory", "Walk into the " + name.replace("-", " "), room, seq,
                   goals=("sp0_stat.distinct>=2", goal))
