"""Record and replay real native streams, or drive a port's normal single-player input."""

import json
import struct

import blood_actions
import catalog
import controls
from ordinary import blood_game, files, install, power_game
import recording
from formats import PS, RA
from live import environment, link_or_copy
from porttrace import BTICK, HEADER, STRIDE, event, layout, convert, goals
from reference import require
from . import cases, trace


def launched_blood(entry, stage, folder, commands, maps):
    g, _, name, row = entry
    count = len(commands)//blood_actions.QUEUED.size
    native = g == "blood"
    profile = row.get("profile")
    balance = row.get("balance", 0)
    config = f"[Game Options]\nVanillaMode = {int(native)}\nAutosave = 0\nRestoreLastSave = 0\n"
    if native:
        config += f"WeaponsV10x = {1-balance}\n"
        app = "nblood"
        args = install(stage, folder, app, config)
        (folder / "commands.bin").write_bytes(commands)
        (folder / "level.bin").write_bytes(maps["level.bin"])
        options = dict(CC_TICKS=count, CC_ENHANCED=1, CC_WEAPONS=balance, CC_VANILLA_PREF=1, CC_RATE=400)
        # Make a real v109 DEM from the isolated map profile. Reopen it using
        # a new process with the opposite vanilla and weapon preferences.
        _, lines = files(folder, args + ["-record", "OUTPUT.DEM"], environment(CC_RECORD=964, **options))
        output = folder / "OUTPUT.DEM"
        raw = output.read_bytes()
        require(len(raw) == recording.HEADER + count*recording.WIDTH and raw[:6] == b"EDM\x1a\x6d\0"
                and struct.unpack_from("<II", raw, 10) == (count, 1), "Native Blood DEM header")
        require(controls.only(lines, "closed") == (count, recording.HEADER, 1), "Unfinished Blood recording")
        for i, cmd in enumerate(blood_actions.QUEUED.iter_unpack(commands)):
            pos = recording.HEADER + i*recording.WIDTH
            require(recording.decode(raw[pos:pos+recording.WIDTH]) == cmd, ("Stored DEM command", i+1))
        live = folder / "enhanced"
        live.mkdir()
        pref = f"[Game Options]\nVanillaMode = 0\nWeaponsV10x = {balance}\n"
        blood_game(stage, live, app, commands, maps["level.bin"], pref, vanilla=False, balance=balance)
        folder = folder / "replay"
        folder.mkdir()
        args = install(stage, folder, app, config)
        link_or_copy(output, folder / "OUTPUT.DEM")
        env = environment(CC_PLAYER=1, CC_READBACK=1, **options)
        raw, lines = files(folder, args + ["-playback", "OUTPUT.DEM"], env)
        for filename in ("port-trace.bin", "decoded.bin", "player.bin", "angles.bin", "actors.bin"):
            require((live / filename).read_bytes() == (folder / filename).read_bytes(),
                    (filename, "Native DEM diverged from ordinary enhanced play"))
    else:
        # NotBlood's native recorder forces DOS rules.
        config += "".join(f"{k} = {v}\n" for k, v in zip(cases.PROFILE, profile[:-1], strict=True))
        raw, lines = blood_game(stage, folder, "notblood", commands, maps["level.bin"], config,
                                vanilla=False, fast=profile[-1])
    start, end = event(lines, "start", 0), event(lines, "end", 0)
    episode, level = struct.unpack_from("<ii", maps["level.bin"], 2)
    require(tuple(map(int, (start[7], start[3], start[4], start[5]))) == (episode, level, count, 1)
            and tuple(map(int, end[2:4])) == (count, count), ("Blood scene or command count", start, end))
    require(event(lines, "effects", 0)[-1] == "0", "Enhanced Blood replay used vanilla rules")
    if profile:
        require(controls.only(lines, "settings") == profile, ("Inactive NotBlood options", profile, lines[:4]))
    require((folder / "decoded.bin").read_bytes() == commands, "Blood command queue differs from input")
    angles = (folder / "angles.bin").read_bytes()
    detail = (folder / "player.bin").read_bytes()
    actors = (folder / "actors.bin").read_bytes()
    pos = 0
    require(len(raw) == BTICK.size*count and len(angles) == 20*count and len(detail) == blood_actions.PLAYER.size*count,
            "Incomplete enhanced Blood trace")

    def player(tick):
        return blood_actions.PLAYER.unpack_from(detail, (tick - 1)*blood_actions.PLAYER.size)

    if name == "last-shot":
        require(count == 140 and player(139)[2] == 9 and player(140)[2] == 8,
                "The last native input must consume one flare")
    if name in ("fast-switch", "normal-switch"):
        require(player(138)[0] == 0 and player(144)[0] == (2 if profile[-1] else 1),
                "Next Weapon during a switch must respect fast switching")
    if name.startswith("napalm-"):
        require(player(108)[5] == 54 and player(109)[5] == (53 if balance else 42),
                "Napalm alt-fire ammunition cost")
    if name.startswith("voodoo-"):
        require(player(115)[10] == 100 and player(116)[10] == (80 if balance else 0),
                "Voodoo alt-fire ammunition cost")
    for i, (segment, tick, rng, hp, x, y, z) in enumerate(BTICK.iter_unpack(raw)):
        require((segment, tick) == (0, i+1) and hp >= 0, ("Blood player or schedule", i+1))
        k = blood_actions.PLAYER.size
        num, = struct.unpack_from("<i", actors, pos)
        end = pos + 4 + num*36
        require(0 < num <= 16384 and end <= len(actors), ("Invalid actor list", i+1))
        state = struct.pack("<4i", hp, x, y, z) + detail[i*k:(i+1)*k] + angles[i*20:(i+1)*20]
        yield state + actors[pos:end], rng
        pos = end
    require(pos == len(actors), "Extra actor samples")


def build_samples(raw):
    """Ignore display cadence, file position and wall clocks. Include geometry,
    sprites, inventory and the secondary data for the watched actors and walls.
    """
    require(len(raw) % STRIDE == 0, "Truncated game trace")
    for i in range(0, len(raw), STRIDE):
        header = HEADER.unpack_from(raw, i)
        require(header[:2] == (0, i//STRIDE+1), ("Wrong gameplay tick", i//STRIDE+1))
        yield raw[i+16:i+44] + raw[i+64:i+248] + raw[i+256:i+STRIDE], header[11]


def red(entry, stage, wd, commands):
    game, _, name, row = entry
    ticks = len(commands) // controls.COMMAND.size
    control = (game, "gameplay", "native-edm-"+name, dict(row, ticks=ticks))
    raw, lines = controls.launch(control, stage, wd, commands=commands)
    status, played, detail = controls.native(control, stage, wd, raw, lines)
    require(status == "pass" and played == ticks, (status, played, detail))
    live = wd / "enhanced"
    live.mkdir()
    ordinary, events = controls.launch(control, stage, live, vanilla=False, commands=commands)
    require(len(ordinary) == len(raw) and controls.only(events, "newgame")[3] == 4
            and not (live / controls.EDM).exists(), "Expected unrecorded enhanced play")
    mismatch = controls.compare_state(ordinary, raw, ticks, native=True)
    require(not mismatch, ("Native EDM diverged from ordinary enhanced play", mismatch))
    if "death" in row:
        health = [HEADER.unpack_from(raw, i)[4] for i in range(0, len(raw), STRIDE)]
        require(all(hp > 0 for hp in health[:-1]) and health[-1] <= 0, ("Expected death", ticks, health[-1]))
    # In addition to the updateable trajectory, retain the independent
    # assertions for weapon history, ammunition, damage and vehicle count.
    vehicle = game == RA and row.get("issue") == 372
    if vehicle or row.get("shortcut") or "single" in row:
        case = name[:-1]+"1" if vehicle else row["case"]
        if row.get("single") is False:
            case = case.replace("colt-1-", "colt-2-")
        q = catalog.authored(game)[case]
        keys, fields = layout(game, q)
        observed = [tuple(convert(h, fields, raw, i*STRIDE, game)) for i, h in enumerate(HEADER.iter_unpack(raw))]
        errors = goals(q, keys, observed, catalog.baselines(game)[case]["observed"])
        require(not errors, ("Gameplay assertion", errors))
    return build_samples(raw)


def observe(entry, stage, wd):
    commands, maps, identity = cases.inputs(entry)
    if entry[0] in ("blood", "notblood"):
        samples = launched_blood(entry, stage, wd, commands, maps)
    elif entry[0] == PS:
        samples = build_samples(power_game(stage, wd, commands, maps, vanilla=False))
    else:
        samples = red(entry, stage, wd, commands)
    return trace.measure(identity, samples)


def check(mode, entry, stage, wd):
    key = "/".join(entry[:3])
    if mode == "audit":
        _, _, identity = cases.inputs(entry)
        expected = trace.references().get(key)
        require(expected and expected["inputs"] == identity, (key, "Missing or stale enhanced input reference"))
        return "checked", 0, ""
    first = observe(entry, stage, wd)
    (wd / "observed.json").write_text(json.dumps(first, indent=2) + "\n")
    if mode != "capture":
        return trace.compare(trace.references().get(key), first)

    # Repeat the entire launch (including the recording stage) with a new
    # profile. A varying result is never eligible to become the reference.
    second_dir = wd / "repeat"
    second_dir.mkdir()
    second = observe(entry, stage, second_dir)
    (second_dir / "observed.json").write_text(json.dumps(second, indent=2) + "\n")
    status, count, detail = trace.compare(first, second)
    if status != "pass":
        return "unstable", count, detail
    (wd / "candidate.json").write_text(json.dumps([first, second], indent=2) + "\n")
    return "captured", count, ""
