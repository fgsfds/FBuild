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
            for approach in ("ledge", "momentum", "vertical"):
                yield game, "controls", label + "-water-" + approach, dict(
                    ordinary="ONE.DEM", issue=1005, water=approach, vanilla=vanilla)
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


def blood_game(stage, folder, app, commands, level, config, *, vanilla, balance=0, fast=None, record=None, restart=False,
               water_start=0):
    args = install(stage, folder, app, config)
    (folder / "commands.bin").write_bytes(commands)
    (folder / "level.bin").write_bytes(level)
    blood_settings(folder, fast)
    count = len(commands)//blood_actions.QUEUED.size
    env = environment(CC_TICKS=count, CC_PLAYER=1, CC_READBACK=1, CC_BLOOD_GAME=1, CC_RATE=400,
                      CC_VANILLA_PREF=int(not vanilla if record else vanilla), CC_ENHANCED=int(not vanilla),
                      CC_WEAPONS=balance,
                      CC_WRITER=int(bool(record)), CC_WATER_START=water_start)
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


def water_jump(stage, wd, app, level, approach, vanilla):
    # At the ledge swimming into the underwater wall cancels forward speed.
    # Starting farther back lets the player reach the surface with momentum.
    start = -56600 if approach == "momentum" else -55080
    forward = {"ledge": 1024, "momentum": 2048, "vertical": 0}[approach]
    # Vanilla samples before ProcessFrame and exits on the last sample.
    # Queue one extra sample so both modes simulate exactly 60 frames.
    commands = b"".join(blood_actions.QUEUED.pack(
        0, forward if i >= 2 else 0, 0, 0, int(i >= 12), 0, 0, 0, 0) for i in range(60 + int(vanilla)))
    config = f"[Game Options]\nVanillaMode = {int(vanilla)}\nAutosave = 0\nWeaponsV10x = 0\n"
    _, lines = blood_game(stage, wd, app, commands, level, config, vanilla=vanilla, water_start=start)
    ticks = controls.numbers(lines, "water")
    require(len(ticks) == 60 and ticks[0][0] == 380, "Expected 60 frames starting above the pool")
    sectors = [t[0] for t in ticks]
    dive = sectors.index(383)
    surface = sectors.index(380, dive)
    _, x, _, vx, vz = ticks[surface]
    require(vz == -0x6aaaa and x < -54784, ("Missing surface jump", ticks[surface]))
    require(vx > 0 if approach == "momentum" else vx == 0, ("Wrong approach speed", vx))
    if approach == "momentum" or (approach == "ledge" and not vanilla):
        require(all(t[0] == 379 and t[1] > -54784 and t[4] == 0 for t in ticks[-5:]),
                ("Did not land in shallow water", ticks[-5:]))
    else:
        require(379 not in sectors and 383 in sectors[surface:], "Unexpected movement past the lip")
    return "pass", len(ticks), ""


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
    if "water" in row:
        return water_jump(stage, wd, app, demo[38:411], row["water"], row["vanilla"])
    if "buttons" in row:
        return weapon_buttons(stage, wd, app, demo[38:411], row["buttons"])
    raw, lines = blood_game(stage, wd, app, commands, demo[38:411], config, vanilla=True)
    count = blood.compare_trace(raw, [name], ref)
    blood_actions.validate_group([name], [ref], (wd / "player.bin").read_bytes(), lines)
    return "pass", count, ""
