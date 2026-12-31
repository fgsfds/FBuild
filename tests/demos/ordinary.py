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
        for label, vanilla in (("vanilla", True), ("enhanced", False)):
            yield game, "controls", label + "-weapon-buttons", dict(ordinary="ONE.DEM", buttons=vanilla)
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
    ports.write_config(folder, app, settings)
    return args


def blood_settings(folder, fast):
    settings = "cl_autoaim 1\ncl_weaponswitch 1\n"
    if fast is not None:
        settings += f"cl_weaponfastswitch {fast}\n"
    (folder / "config" / "autoexec.cfg").write_text(settings, encoding="ascii")


def blood_game(stage, folder, app, commands, level, config, *, vanilla, balance=0, fast=None, record=None, restart=False):
    args = install(stage, folder, app, config)
    (folder / "commands.bin").write_bytes(commands)
    (folder / "level.bin").write_bytes(level)
    blood_settings(folder, fast)
    count = len(commands)//blood_actions.QUEUED.size
    env = environment(CC_TICKS=count, CC_PLAYER=1, CC_READBACK=1, CC_BLOOD_GAME=1, CC_RATE=400,
                      CC_VANILLA_PREF=int(not vanilla if record else vanilla), CC_ENHANCED=int(not vanilla),
                      CC_WEAPONS=balance,
                      CC_WRITER=int(bool(record)))
    args += ["-record", record] if record else ["-nodemo"]
    raw, lines = files(folder, args, env)
    require((folder / "decoded.bin").read_bytes() == commands, "Incorrect Blood input queue")
    # In the refill fixture the dead player restarts on the final input.
    # The writer closes during that update and restores the saved preference.
    auto = controls.numbers(lines, "autoclosed")
    if record:
        require(auto == ([(count,)] if restart else []), ("Unexpected Blood recorder close", auto))
    require(event(lines, "effects", 0)[-1] == str(int(not vanilla if auto else vanilla)),
            "Unexpected Blood rules during gameplay")
    return raw, lines


def power_polls(demo):
    for frames, x, y, buttons, angle, look, item, target, h, i in playback.vcr_controls(demo):
        yield frames, angle, x, y, buttons, target, look, item, h, i


def power_game(stage, folder, commands, maps, *, vanilla):
    args = install(stage, folder, "pcexhumed")
    for name, data in maps.items():
        with (folder / name).open("xb") as f:
            f.write(data)
    (folder / "polls.bin").write_bytes(commands)
    (folder / "config" / "pcexhumed_autoexec.cfg").write_text(f"cl_vanilla {int(vanilla)}\n", encoding="ascii")
    polls = list(POWER_COMMAND.iter_unpack(commands))
    env = environment(CC_RATE=100, CC_POWER_GAME=1, CC_TRAINING=1, CC_ENHANCED=int(not vanilla),
                      CC_VANILLA_PREF=int(vanilla), CC_TICKS=len(polls), CC_CONTROL="play")
    raw, lines = files(folder, args + ["-nosound", "-nodemo"], env)
    start, end = event(lines, "start", 0), event(lines, "end", 0)
    expected = sum(p[0] for p in polls)
    require(start[2:6] == ["polls.bin", "0", str(len(polls)), "1"]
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
            require(actual == (x, y, buttons & 0xffff, delta, horizon, item, target, h, i),
                    ("PowerSlave command", n, actual))
            delta = 0
        for _ in range(frames):
            head = HEADER.unpack_from(raw, ticks * STRIDE)
            require(head[2] == n and head[56] == 0, ("PowerSlave used VCR", ticks+1))
            ticks += 1
    return raw


def weapon_buttons(stage, folder, app, level, vanilla):
    config = f"[Game Options]\nVanillaMode = {int(vanilla)}\nAutosave = 0\n"
    args = install(stage, folder, app, config)
    (folder / "level.bin").write_bytes(level)
    env = environment(CC_BLOOD_GAME=1, CC_BUTTONS=1, CC_TICKS=1, CC_RATE=400,
                      CC_VANILLA_PREF=int(vanilla), CC_ENHANCED=int(not vanilla))
    _, events = files(folder, args + ["-nodemo"], env)
    # Alt Weapon requests the shared TNT selector only from an explosive.
    expected = [(0, w, 0, 6 if w != 1 else 0, 0) for w in (1, 6, 11, 12)]
    # Last Weapon is a high key bit in EDM, a numbered selection in DOS.
    for current, previous in ((6, 1), (1, 1), (1, 0), (1, 6)):
        expected.append((1, current, previous, int(vanilla and current == 6), int(not vanilla)))
    actual = controls.numbers(events, "weapon")
    require(actual == expected, ("Blood weapon shortcuts", actual))
    return "pass", len(actual), ""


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
    if "buttons" in row:
        return weapon_buttons(stage, wd, app, demo[38:411], row["buttons"])
    raw, lines = blood_game(stage, wd, app, commands, demo[38:411], config, vanilla=True)
    count = blood.compare_trace(raw, [name], ref)
    blood_actions.validate_group([name], [ref], (wd / "player.bin").read_bytes(), lines)
    return "pass", count, ""
