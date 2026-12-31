"""Measure native EDM playback against independent gameplay signatures."""

import json
import struct

import blood_actions
import catalog
import controls
from formats import PS, RA
from kit import sha
from live import environment
from ordinary import blood_game, blood_settings, files, install, power_game
from porttrace import BTICK, HEADER, STRIDE, event, layout, convert, goals
from reference import require
from . import cases, edm, red_edm, trace


def stage_demo(entry, folder, commands, capture, *, filename=edm.OUTPUT):
    key = "/".join(entry[:3])
    if capture:
        data = (folder / "record" / filename).read_bytes()
        edm.validate(entry, commands, data)
    else:
        data = edm.path(key).read_bytes()
        edm.verify(entry, commands, data, trace.references()[key])
    (folder / edm.OUTPUT).write_bytes(data)
    return data


def power(entry, stage, folder, commands, maps, capture):
    def configure(work):
        args = install(stage, work, "pcexhumed")
        # Training and campaign level 1 start with different life counts.
        for filename, data in maps.items():
            with (work / filename).open("xb") as out:
                out.write(data)
        (work / "config" / "pcexhumed_autoexec.cfg").write_text("cl_vanilla 1\n", encoding="ascii")
        return args + ["-nosound"]

    if capture:
        writer, live = folder / "record", folder / "enhanced"
        writer.mkdir()
        live.mkdir()
        (writer / "polls.bin").write_bytes(commands)
        recorded, events = files(writer, configure(writer) + ["-record", edm.OUTPUT],
                                 environment(CC_RATE=100, CC_TRAINING=1, CC_ENHANCED=1, CC_VANILLA_PREF=1))
        ordinary = power_game(stage, live, commands, maps, vanilla=False)
        require(event(events, "end", 0)[-1] == "record", "PowerSlave writer did not close")

    data = stage_demo(entry, folder, commands, capture)
    raw, lines = files(folder, configure(folder) + ["-playback", edm.OUTPUT],
                       environment(CC_RATE=100, CC_ENHANCED=1, CC_VANILLA_PREF=1))
    start, end = event(lines, "start", 0), event(lines, "end", 0)
    packets = list(edm.power_packets(data))
    count = len(packets)
    require(start[2:6] == [edm.OUTPUT, "0", "0", "1"] and end[2:4] == [str(count)]*2
            and end[-1] == "edm-eof" and len(raw) == count*STRIDE, ("PowerSlave EDM boundaries", start, end))
    require(controls.numbers(lines, "packet") == [(0, i, 1, *p) for i, p in enumerate(packets, 1)],
            "PowerSlave EDM decoded commands differ")
    if capture:
        require([p[3:] for p in controls.numbers(events, "packet")] == packets,
                "PowerSlave EDM writer changed commands")
        require(len(ordinary) == len(recorded) == len(raw), "PowerSlave tick count changed")
    if entry[2] == "packet-item":
        before, after = (HEADER.unpack_from(raw, n*STRIDE) for n in (48, 49))
        require((before[36], before[40], after[36], after[40]) == (100, 1, 0, 0),
                "The first update of the burst must spend the item and magic")
    if entry[2] == "weapon-cycle":
        require([HEADER.unpack_from(raw, (n-1)*STRIDE)[10] for n in (60, 107, 151, 195, 239)]
                == [2, 0, 2, 0, 2], "Weapon history, forward wrap or reverse wrap failed")
    if entry[2] == "weapon-guard":
        require([HEADER.unpack_from(raw, (n-1)*STRIDE)[10] for n in (1, 66, 113, 209)] == [0, 4, 0, 0],
                "Cycling while firing or without ammunition changed weapons")
    # Preserve the original gameplay signatures. Check bPlayback separately
    # and use the packet for the live controller axis while alive. The
    # simulated horizon is independently included in every state sample.
    replay = bytearray(raw)
    died = None
    for i in range(0, len(raw), STRIDE):
        h = HEADER.unpack_from(raw, i)
        require(h[56] == 1 and h[2] == i//STRIDE+1, ("Not an EDM update", i//STRIDE+1))
        struct.pack_into("<i", replay, i+56*4, 0)
        if died is not None:
            require(h[53] == HEADER.unpack_from(raw, i-STRIDE)[58], ("Wrong death camera", h[1]))
        elif h[4] <= 0:
            died = h[1]
        else:
            struct.pack_into("<i", replay, i+58*4, h[53])
    require(died == edm.DEATH_TICK.get(entry[2]), ("Unexpected death tick", died))
    if capture:
        streams = zip(build_samples(replay), build_samples(recorded), build_samples(ordinary), strict=True)
        for i, (play, write, direct) in enumerate(streams, 1):
            require(play == write == direct, ("PowerSlave EDM, writer and live play diverged", i))
    return build_samples(replay)


def blood_profile(entry, playback, *, writer=False):
    game, _, _, row = entry
    # Start the reader with opposite preferences so leaked settings cannot
    # make a recording appear to work. Inspect effective options at tick 1.
    config = f"[Game Options]\nVanillaMode = {int(playback or writer)}\nAutosave = 0\nRestoreLastSave = 0\n"
    if game == "blood":
        balance = row.get("balance", 0)
        config += f"WeaponsV10x = {1-balance if playback else balance}\n"
        return config, None
    values = row["profile"]
    if playback:
        values = tuple(int(not v) for v in values)
    config += "".join(f"{k} = {v}\n" for k, v in zip(cases.PROFILE, values[:-1], strict=True))
    return config, values[-1]


def launched_blood(entry, stage, folder, commands, maps, capture):
    game, _, name, row = entry
    app = edm.PORT[game]
    count = len(commands)//blood_actions.QUEUED.size
    balance = row.get("balance", 0)
    profile = row.get("profile")
    if capture:
        for subdir in ("enhanced", "record"):
            config, fast = blood_profile(entry, False, writer=subdir == "record")
            work = folder / subdir
            work.mkdir()
            record = edm.OUTPUT if subdir == "record" else None
            _, lines = blood_game(stage, work, app, commands, maps["level.bin"], config,
                                  vanilla=False, balance=balance, fast=fast, record=record, restart=name == "refill")
            if profile:
                require(controls.only(lines, "settings") == profile, ("NotBlood options", subdir))
    stage_demo(entry, folder, commands, capture)
    config, fast = blood_profile(entry, True)
    args = install(stage, folder, app, config)
    blood_settings(folder, fast)
    env = environment(CC_RATE=400, CC_READBACK=1, CC_PLAYER=1, CC_ENHANCED=1, CC_VANILLA_PREF=1,
                      CC_WEAPONS=balance)
    raw, lines = files(folder, args + ["-playback", edm.OUTPUT], env)
    if capture:
        for filename in ("port-trace.bin", "decoded.bin", "player.bin", "angles.bin", "actors.bin"):
            actual = (folder / filename).read_bytes()
            for subdir in ("enhanced", "record"):
                require(actual == (folder / subdir / filename).read_bytes(),
                        (filename, "Blood EDM replay diverged from", subdir))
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

    if name == "last-weapon":
        require([player(t)[0] for t in (137, 138, 144, 179, 180, 186)] == [2, 0, 1, 1, 0, 2],
                "Last Weapon must return to the previously equipped weapon")
    if name == "last-empty":
        require(player(194)[0] == 2 and player(201)[2] == 0
                and all(player(t)[0] == 1 for t in range(201, count+1)),
                "Last Weapon equipped an empty flare pistol")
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


def red(entry, stage, wd, commands, capture):
    game, _, name, row = entry
    ticks = len(commands) // controls.COMMAND.size
    control = (game, "gameplay", "native-edm-"+name, dict(row, ticks=ticks, fixture=red_edm.label(game, name)))
    recorded = None
    if capture:
        writer = wd / "record"
        writer.mkdir()
        recorded, lines = controls.launch(control, stage, writer, commands=commands)
        controls.check_recording(control, writer, recorded, lines)
        live = wd / "enhanced"
        live.mkdir()
        ordinary, events = controls.launch(control, stage, live, vanilla=False, commands=commands)
        require(len(ordinary) == len(recorded) and controls.only(events, "newgame")[3] == 4
                and not (live / controls.EDM).exists(), "Expected unrecorded enhanced play")
        mismatch = controls.compare_state(ordinary, recorded, ticks, native=True)
        require(not mismatch, ("Native EDM diverged from ordinary enhanced play", mismatch))

    stage_demo(entry, wd, commands, capture, filename=controls.EDM)
    raw, events = controls.launch(control, stage, wd, read=wd / edm.OUTPUT)
    status, played, detail = controls.check_playback(control, raw, events, recorded)
    require(status == "pass" and played == ticks, (status, played, detail))
    controls.check_commands(control, raw, commands)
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
    # The original signatures use MODE_GAME (4). Check that the actual
    # reader selected MODE_DEMO (2) before normalizing only this field.
    playback = bytearray(raw)
    for pos in range(0, len(raw), STRIDE):
        after = HEADER.unpack_from(raw, pos)
        require(after[55] == 2 and after[56] == 1, ("Rednukem playback mode or auto-aim", after[1]))
        if capture:
            before = HEADER.unpack_from(recorded, pos)
            require(before[55] == 4 and before[56] == after[56], ("Recording mode or auto-aim", after[1]))
        struct.pack_into("<i", playback, pos+55*4, 4)
    return build_samples(playback)


def observe(entry, stage, wd, *, capture=False):
    commands, maps, identity = cases.inputs(entry)
    if entry[0] in ("blood", "notblood"):
        samples = launched_blood(entry, stage, wd, commands, maps, capture)
    elif entry[0] == PS:
        samples = power(entry, stage, wd, commands, maps, capture)
    else:
        samples = red(entry, stage, wd, commands, capture)
    result = trace.measure(identity, samples)
    if entry[2] == "single-tick":
        require(result["ticks"] == 1, "The sole input must update the game exactly once")
    result["edm"] = sha((wd / edm.OUTPUT).read_bytes())
    return result


def check(mode, entry, stage, wd):
    key = "/".join(entry[:3])
    if mode == "audit":
        commands, _, identity = cases.inputs(entry)
        expected = trace.references().get(key)
        require(expected and expected["inputs"] == identity, (key, "Missing or stale enhanced input reference"))
        edm.verify(entry, commands, edm.path(key).read_bytes(), expected)
        return "checked", 0, ""
    first = observe(entry, stage, wd, capture=mode == "capture")
    (wd / "observed.json").write_text(json.dumps(first, indent=2) + "\n")
    if mode != "capture":
        return trace.compare(trace.references().get(key), first)

    # Repeat the entire launch (including the recording stage) with a new
    # profile. A varying result is never eligible to become the reference.
    second_dir = wd / "repeat"
    second_dir.mkdir()
    second = observe(entry, stage, second_dir, capture=True)
    (second_dir / "observed.json").write_text(json.dumps(second, indent=2) + "\n")
    status, count, detail = trace.compare(first, second)
    if status != "pass":
        return "unstable", count, detail
    (wd / "candidate.json").write_text(json.dumps([first, second], indent=2) + "\n")
    return "captured", count, ""
