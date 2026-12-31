"""Fixed input recipes for the port-specific gameplay replays.

Reuse maps and commands by name, never a DOS *answer*. The independent
FBuild reference records the exact command stream, map and settings as well
as simulation output. Changing any of them requires a reviewed capture.
"""

import json

import blood
import blood_actions
import catalog
import controls
import ordinary
import playback
from formats import DUKE_ADDONS, PS, WW2GI
from kit import sha
from reference import require

# Use only the authored test rooms for Rednukem. Its EDMs include an
# initial map snapshot, unlike the input-only recordings in the other ports.
SHARED = ("turn-in-flight", "switch-solo", "lean-right", "shoot-bottle")
RED = {
    "duke": ("ai-trooper-shooting", "barrel-knockback", "submerged-rocket",
             "last-after-pickup", "alternate-after-pickup", "last-empty", "alternate-empty",
             "forcefield-32", "forcefield-8192"),
    "rr": ("fire-dynamite", "drink-beer", "whiskey-beer", "saw-alternate", "fire-powder-keg"),
    "ra": ("bike-slot-0", "boat-slot-0", "bike-slot-1", "boat-slot-1", "rock-impact", "fire-shotgun"),
    "nam": ("airstrike", "sniper-rifle", "sniper-interrupt", "sniper-depleted"),
    "ww2gi": ("colt-default-reload", "colt-single-reload", "colt-default-damage", "colt-single-damage"),
    "vaca": ("beach-ball", "ball-through-door", "ball-blocked", "island-dragon"),
    "nwinter": ("gun-elf", "uzi-elf", "snowball", "defeat-gun-elf"),
}
# The native recorder closes when the player dies. Include the lethal
# update, and require it to be the first such update on every capture.
DEATH_TICKS = {("nam", "airstrike"): 45, ("nwinter", "gun-elf"): 174, ("nwinter", "uzi-elf"): 128}
POWER = ("turn-in-flight", "ai-anubis", "fire-grenade", "grenade-cook", "fire-m60",
         "machine-gun-reload", "fire-magnum", "item-twice", "key-power", "trap-fireball",
         "pan-horizon", "submerged-flame", "fall-large", "pressure-pad", "fractional-turns",
         "one-packet-7", "packet-item", "weapon-cycle", "weapon-guard", "ammo-no-gun")
BLOOD = {
    "turnback": "TURNBACK.DEM", "alt-fire": "ALTFIRE.DEM", "switch": "SWITCH.DEM",
    "recoil": "RECOIL.DEM", "shot": "SHOT.DEM", "quarter-turns": "TURNBACK.DEM",
    "refill": "EDGE1025.DEM", "last-shot": "SHOT.DEM",
    "last-weapon": "SWITCH.DEM", "last-empty": "ALTFIRE.DEM", "single-tick": "ONE.DEM",
}
# Five Game Options followed by the console variable cl_weaponfastswitch.
PROFILE = ("WeaponsVer", "EnemyBehavior", "ProjectilesBehavior", "PlayerModSpeed", "QuadDamagePowerup")
DEFAULT = (0, 1, 0, 0, 0, 0)
MUTATORS = {
    "normal-switch": ("SWITCH.DEM", DEFAULT),
    "fast-switch": ("SWITCH.DEM", (0, 1, 0, 0, 0, 1)),
    "fast-player": ("TURNBACK.DEM", (0, 1, 0, 2, 0, 0)),
    "enhanced-weapons": ("ALTFIRE.DEM", (1, 1, 0, 0, 0, 0)),
    "original-weapons": ("ALTFIRE.DEM", (2, 1, 0, 0, 0, 0)),
    "encounter": ("TEST084.DEM", DEFAULT),
    "enemy-behavior": ("TEST084.DEM", (0, 2, 0, 0, 0, 0)),
    "projectiles-raze": ("TEST084.DEM", (0, 1, 2, 0, 0, 0)),
    "collision": ("TEST110.DEM", DEFAULT),
    "projectiles": ("TEST110.DEM", (0, 1, 1, 0, 0, 0)),
    "combined": ("SWITCH.DEM", (1, 2, 1, 2, 1, 1)),
}


def entries(game):
    def emit(name, source=None, **options):
        return game, "gameplay", name, dict(case=source or name, **options)

    if game in RED:
        yield emit("single-tick", "walk-stop")
        yield emit("fractional-aim", "turn-in-flight")
        for name in (*SHARED, *RED[game]):
            if game == WW2GI and name.startswith("colt-"):
                # Enhanced WWII GI fires twice by default. Force a single
                # impact in its paired case with a private CON override.
                yield emit(name, "colt-1-" + name.split("-")[-1], single="-single-" in name)
                continue
            options = {}
            if name in ("last-after-pickup", "alternate-after-pickup", "last-empty", "alternate-empty"):
                options.update(shortcut=True, issue=1018)
            if (game, name) in DEATH_TICKS:
                options["death"] = DEATH_TICKS[game, name]
            if "-slot-" in name:
                options["issue"] = 372
            if name.startswith("forcefield-"):
                options["walls"] = int(name.split("-")[1])
            yield emit(name, **options)
    elif game == PS:
        yield emit("single-tick", "one-packet-1")
        for name in POWER:
            if name == "fractional-turns":
                yield emit(name, "walk-stop", issue=965)
            elif name == "weapon-cycle":
                yield emit(name, "fire-m60")
            elif name == "weapon-guard":
                yield emit(name, "fire-grenade")
            else:
                yield emit(name)
    elif game in ("blood", "notblood"):
        for name, demo in BLOOD.items():
            yield emit(name, demo, **({"profile": DEFAULT} if game == "notblood" else {}))
        if game == "notblood":
            for name, (demo, profile) in MUTATORS.items():
                yield emit(name, demo, profile=profile)
        else:
            for weapon, demo in (("napalm", "TEST110.DEM"), ("voodoo", "TEST084.DEM")):
                yield emit(weapon + "-alt", demo, balance=0)
                yield emit(weapon + "-v10x", demo, balance=1)


def blood_commands(entry, raw):
    # Use unsnapped inputs in addition to DOS-width ones. All of these values
    # survive native recording. Rounding them as a DOS stream is a regression.
    commands = list(blood_actions.legacy_inputs(raw))
    name = entry[2]
    if name in ("last-weapon", "last-empty"):
        # Use the native high bit instead of DOS numbered selections. The
        # empty flare pistol must be ignored once alt-fire consumes its ammo.
        for tick in ((138, 180) if name == "last-weapon" else (215,)):
            c = commands[tick-1]
            commands[tick-1] = (*c[:5], 1 << 15, c[6], 0, c[8])
    if name == "last-shot":
        # End on the exact update that consumes the flare.
        commands = commands[:140]
    if name in ("encounter", "enemy-behavior", "projectiles-raze", "collision", "projectiles"):
        commands = commands[:1200]
    if name in ("normal-switch", "fast-switch"):
        # Request another weapon while the one chosen at tick 138 is lowering.
        commands[139] = (*commands[139][:5], 1 << 6, *commands[139][6:])
    if name.startswith(("napalm-", "voodoo-")):
        commands = commands[:106 if name.startswith("napalm-") else 82]
        commands += [(32, 0, 0, 0, 8, 0, 0, 0, 0)] * 3 + [(32, 0, 0, 0, 0, 0, 0, 0, 0)] * 60
    if name == "quarter-turns":
        for i in range(136, 168):
            cmd = list(commands[i])
            cmd[2] = (-1 if i & 1 else 1) * (65536 + 113*i)
            cmd[8] = (-1 if i & 1 else 1) * (32768 + i)
            commands[i] = tuple(cmd)
    return b"".join(blood_actions.QUEUED.pack(*row) for row in commands)


def power_polls(name, demo):
    if name == "fractional-turns":
        # Turns accumulate across empty polls. The two active polls retain
        # fractions that the DOS VCR format cannot encode.
        for frames, delta, look in ((0, 32768, 0), (1, 65536, 4096), (0, -8192, 0),
                                    (2, -65536, -16384), (1, 24576, 0), (1, 0, 0)):
            yield (frames, delta, 0, 0, 0, -1, 92*65536+look, -1, 0, 0)
        return
    if name in ("weapon-cycle", "weapon-guard"):
        # The high bits drive GetLocalInput during capture only. The low
        # bits specify the independently expected command on disk.
        polls = list(ordinary.power_polls(demo))
        last, forward, back = 1, 2, 3
        if name == "weapon-cycle":
            polls = polls[:61] + [polls[-1]]*178
            actions = {68: (last, 1), 112: (forward, 3), 156: (forward, 1), 200: (back, 3)}
        else:
            # No previous weapon, busy throwing, then no grenades left.
            actions = {2: (last, 0), 66: (back, 0), 139: (last, 0), 162: (forward, 0), 185: (back, 0)}
        for tick, (action, expected) in actions.items():
            c = polls[tick-1]
            polls[tick-1] = (*c[:4], c[4] | (action << 16) | (expected << 13), *c[5:])
        yield from polls
        return
    yield from ordinary.power_polls(demo)


def inputs(entry):
    """Return the bytes the real game will consume and an input identity."""
    game, _, name, row = entry
    case = row["case"]
    if game in ("blood", "notblood"):
        raw = blood.recording(case)
        require(sha(raw) == blood.reference(case)["sha256"], (case, "modified command source"))
        commands = blood_commands(entry, raw)
        maps = {"level.bin": raw[38:411]}
    else:
        q = catalog.authored(game)[case]
        require(q.room and not q.render and q.options.get("episode", 0) == DUKE_ADDONS.get(game, 0)
                and set(q.options) <= {"episode"}, (game, case, "requires a dedicated start profile"))
        demo, maps = catalog.native_files((game, "custom", case, catalog.baselines(game)[case]))
        if row.get("single"):
            maps["BURST.CON"] = controls.SINGLE_SHOT
        if game == PS:
            commands = b"".join(ordinary.POWER_COMMAND.pack(*c) for c in power_polls(name, demo))
        else:
            seq = playback.shortcut_inputs(q) if row.get("shortcut") else q.seq
            commands = controls.command_bytes(seq, row.get("death", len(seq)))
            if name == "single-tick":
                # Make the sole input distinguishable from both a neutral
                # start and a legacy command rounded to whole angles.
                commands = controls.COMMAND.pack(40, -16, 0, 98305, -49153)
            if name == "fractional-aim":
                # Cross the default snapshot at tick 60, then end on a
                # nonzero command. A DMO would quantize both axes.
                packets = list(controls.COMMAND.iter_unpack(commands))
                for tick in (1, 59, 60, 61, len(packets)):
                    x, y, bits, turn, look = packets[tick-1]
                    delta = (-1 if tick & 1 else 1) * (32768 + tick)
                    packets[tick-1] = x, y, bits, turn + delta, look - delta
                commands = b"".join(controls.COMMAND.pack(*p) for p in packets)
    require(commands, (game, name, "no inputs"))
    identity = dict(id="/".join(entry[:3]), settings=row, commands=sha(commands),
                    files={k: sha(v) for k, v in maps.items()})
    return commands, maps, sha(json.dumps(identity, sort_keys=True).encode())
