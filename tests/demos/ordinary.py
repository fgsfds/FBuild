"""Check the same inputs in ordinary single-player games, without a demo flag."""

import struct

import blood
import blood_actions
import catalog
import controls
import playback
import ports
from formats import PS
from live import environment
from porttrace import HEADER, STRIDE, convert, event, gameplay_digests, goals, layout
from reference import require

BLOOD_CASES = ("TURNBACK.DEM", "SWITCH.DEM", "ALTFIRE.DEM", "SHOT.DEM", "EDGE1025.DEM")
POWER_CASES = ("turn-in-flight", "fire-grenade", "grenade-cook", "machine-gun-reload", "ai-anubis",
               "fall-large", "trap-fireball", "fire-magnum", "pan-horizon", "pressure-pad")
POWER_COMMAND = struct.Struct("<10i")


def entries(game):
    if game in ("blood", "notblood"):
        for name in BLOOD_CASES:
            yield game, "controls", "vanilla-" + name[:-4].lower(), dict(ordinary=name)
    elif game == PS:
        for name in POWER_CASES:
            yield game, "controls", "vanilla-" + name, dict(ordinary=name)


def files(folder, args, env):
    error = ports.execute(folder, args, env)
    require(not error, error)
    lines = (folder / "port-events.txt").read_text().splitlines()
    return (folder / "port-trace.bin").read_bytes(), lines


def install(stage, folder, app, config=""):
    args = ports.runtime(stage, folder, app)
    settings = ports.CONFIG.format(width=640, height=480) + config
    (folder / (app + ".cfg")).write_text(settings, encoding="ascii")
    return args


def blood_game(stage, folder, app, commands, level, config, *, vanilla, balance=0, fast=None):
    args = install(stage, folder, app, config)
    (folder / "commands.bin").write_bytes(commands)
    (folder / "level.bin").write_bytes(level)
    settings = "cl_autoaim 1\ncl_weaponswitch 1\n"
    if fast is not None:
        settings += f"cl_weaponfastswitch {fast}\n"
    (folder / "autoexec.cfg").write_text(settings, encoding="ascii")
    count = len(commands)//blood_actions.QUEUED.size
    env = environment(CC_TICKS=count, CC_PLAYER=1, CC_READBACK=1, CC_BLOOD_GAME=1, CC_RATE=400,
                      CC_VANILLA_PREF=int(vanilla), CC_ENHANCED=int(not vanilla), CC_WEAPONS=balance)
    raw, lines = files(folder, args + ["-nodemo"], env)
    require((folder / "decoded.bin").read_bytes() == commands, "Incorrect Blood input queue")
    require(event(lines, "effects", 0)[-1] == str(int(vanilla)), "Unexpected Blood rules in ordinary play")
    return raw, lines


def power_polls(demo):
    for frames, x, y, buttons, angle, look, item, target, h, i in playback.vcr_controls(demo):
        yield frames, angle, x, y, buttons, target, look, item, h, i


def power_game(stage, folder, commands, maps, *, vanilla):
    args = install(stage, folder, "pcexhumed")
    for name, data in maps.items():
        with (folder / name).open("xb") as f:
            f.write(data)
    (folder / "commands.bin").write_bytes(commands)
    (folder / "pcexhumed_autoexec.cfg").write_text(f"cl_vanilla {int(vanilla)}\n", encoding="ascii")
    polls = list(POWER_COMMAND.iter_unpack(commands))
    env = environment(CC_RATE=100, CC_POWER_GAME=1, CC_ENHANCED=int(not vanilla),
                      CC_VANILLA_PREF=int(vanilla), CC_TICKS=len(polls), CC_CONTROL="play")
    raw, lines = files(folder, args + ["-nosound", "-0"], env)
    start, end = event(lines, "start", 0), event(lines, "end", 0)
    expected = sum(p[0] for p in polls)
    require(start[2:6] == ["commands.bin", "0", str(len(polls)), "1"]
            and end[2:4] == [str(expected), str(len(polls))] and end[-1] == "live",
            ("PowerSlave start or end", start, end))
    require(len(raw) == expected*STRIDE, "PowerSlave command count")
    events = controls.numbers(lines, "packet")
    require(len(events) == len(polls), "Missing PowerSlave poll")
    delta = ticks = 0
    for n, (frames, turn, x, y, buttons, target, horizon, item, h, i) in enumerate(polls, 1):
        delta += turn
        require(events[n-1][:3] == (0, n, frames), ("Wrong poll", n))
        if frames:
            actual = events[n-1][3:]
            if ticks:
                previous = HEADER.unpack_from(raw, (ticks-1) * STRIDE)
                if previous[4] <= 0:
                    # Dead players no longer control the camera. It follows the
                    # simulation's own tilt from the preceding update.
                    horizon = previous[58]
            require(actual == (x, y, buttons, delta, horizon, item, target, h, i),
                    ("PowerSlave command", n, actual))
            delta = 0
        for _ in range(frames):
            head = HEADER.unpack_from(raw, ticks * STRIDE)
            require(head[2] == n and head[56] == 0, ("PowerSlave used VCR", ticks+1))
            ticks += 1
    return raw


def check(mode, entry, stage, wd):
    """Compare direct simulation with independently verified DOS observations."""
    game, _, _, row = entry
    name = row["ordinary"]
    if game == PS:
        ref = catalog.baselines(game)[name]
        original = game, "custom", name, ref
        catalog.audit(original)
        if mode == "audit":
            return "checked", 0, ""
        demo, maps = catalog.native_files(original)
        commands = b"".join(POWER_COMMAND.pack(*p) for p in power_polls(demo))
        raw = power_game(stage, wd, commands, maps, vanilla=True)
        q = catalog.authored(game)[name]
        keys, fields = layout(game, q)
        rows = [tuple(convert(h, fields, raw, i*STRIDE, game)) for i, h in enumerate(HEADER.iter_unpack(raw))]
        require(len(rows) == ref["ticks"], "Wrong live PowerSlave length")
        errors = goals(q, keys, rows, ref["observed"])
        require(not errors, (name, errors))
        require(gameplay_digests(keys, rows) == ref["full"], (name, "Live state or RNG differs from DOS"))
        return "pass", len(rows), ""

    ref = blood.reference(name)
    catalog.audit(("blood", "blood", name, ref))
    if mode == "audit":
        return "checked", 0, ""
    demo = blood.recording(name)
    commands = b"".join(blood_actions.QUEUED.pack(*c) for c in blood_actions.legacy_inputs(demo))
    config = "[Game Options]\nVanillaMode = 1\nAutosave = 0\nRestoreLastSave = 0\nWeaponsV10x = 0\n"
    app = "nblood" if game == "blood" else "notblood"
    raw, lines = blood_game(stage, wd, app, commands, demo[38:411], config, vanilla=True)
    count = blood.compare_trace(raw, [name], ref)
    blood_actions.validate_group([name], [ref], (wd / "player.bin").read_bytes(), lines)
    return "pass", count, ""
