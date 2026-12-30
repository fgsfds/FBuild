"""Replay native DMO, VCR and DEM files with the instrumented DOSBox Pure build."""

import re
import shutil

import blood
import blood_actions
import catalog
from formats import DUKE, DUKE_ADDONS, NAM, PS, RA, WW2GI
from kit import BASE, GAMES, asset, home, sha
from live import environment, launch, link_or_copy, native_data
from reference import (
    check_consumption,
    core,
    display_frames,
    emit,
    observation_keys,
    packets,
    power_key_tick,
    require,
    scenario_check,
    verify_report_signatures,
)
from sequences import parts, playlist
from states import Trace, regions
from verify import channel


def stage(g, d):
    native_data(g, d, True)
    if g == "blood":
        return blood.stage(d, True)
    for f in home(g).iterdir():
        if f.is_file() and (
            f.name.upper()
            in (
                GAMES[g].exe,
                GAMES[g].archive,
                "DOS4GW.EXE",
                "TABLES.DAT",
                "PALETTE.DAT",
                "LOOKUP.DAT",
                "DUKE.RTS",
                "REDNECK.RTS",
                "STATUS.MSK",
                "CDROM.INI",
                "PS.LID",
                "PWRSLAVE.LID",
                "DIG.INI",
            )
            or f.suffix.lower() in (".con", ".dig")
        ):
            if not (d / f.name).exists():
                shutil.copyfile(f, d / f.name)
    base = DUKE if g in DUKE_ADDONS else g
    if g in DUKE_ADDONS and (home(DUKE) / "CDROM.INI").is_file():
        shutil.copyfile(home(DUKE) / "CDROM.INI", d / "CDROM.INI")
    cfg = {DUKE: "DUKE3D.CFG", NAM: "NAM.CFG", WW2GI: "WW2GI.CFG", PS: "SETUP.CFG"}.get(base, "REDNECK.CFG")
    s = asset(base, cfg).decode("latin1").replace("\r", "")
    for k, v in [
        ("ScreenMode", 1),
        ("ScreenWidth", 320),
        ("ScreenHeight", 200),
        ("SoundToggle", 0),
        ("MusicToggle", 0),
        ("ScreenSize", 8),
        ("BlasterInterrupt", 7),
        ("MixRate", 11025),
    ]:
        s = re.sub("(?m)^" + k + r" = .*", k + " = " + str(v), s)
    (d / cfg).write_text(s, encoding="latin1")


def execute(wd, game, program, args, frames, speed, watch, timeout=300):
    start = game / "START.BAT"
    start.write_text(f"@echo off\n{program} {args}\npause\n", encoding="ascii")
    (wd / "observe.txt").write_text(watch, encoding="ascii")
    launch(
        wd,
        [BASE / "dos/dosrunner.exe", start, str(frames)],
        environment(DOS_CYCLES=speed),
        timeout=timeout,
    )


def replay_blood(entry, game, wd):
    _, kind, name, row = entry
    names = blood.names(name, kind, row)
    files, refs, aim = blood.playback_files(name, kind, row)
    single = len(names) == 1
    if single and "requested" not in row:
        files = {"ONE.DEM": files["BLOOD000.DEM"]}
    for filename, data in files.items():
        (game / filename).write_bytes(blood.shortmap(data))
    args = "-quick -nocd" + (" -noaim" if not aim else "") + (" -playback ONE.DEM" if single else "")
    slow = {"TEST096.DEM", "TEST097.DEM", "TEST098.DEM", "TEST111.DEM", "TEST117.DEM", "TEST118.DEM"}
    cycles = 26800 if not single or names[0] in slow or kind == "batches" else 13400
    frames = 164000 + int(row["inputs"]) * 3 + len(names) * 2000
    watch = f"5 {len(names)} 0 0\n"
    watch += "".join("%x %x\n" % region for region in blood_actions.WATCH)
    execute(wd, game, "BLOOD.EXE", args, frames, cycles, watch, 1200 if not single else 540)
    blood_actions.validate_group(names, refs, (wd / "player.bin").read_bytes())
    ends = [
        line.split() for line in (wd / "ticks.txt").read_text().splitlines() if line.startswith("END ")
    ]
    require(len(ends) == len(refs), "Blood recording count")
    for name, ref, line in zip(names, refs, ends, strict=True):
        require(
            [int(line[2]), int(line[3], 16), *map(int, line[4:])]
            == [int(ref["inputs"]), int(ref["seed"], 16), *(int(ref[c]) for c in ("hp", "x", "y", "z"))],
            (name, "Blood end state", line),
        )
    return blood.compare_trace((wd / "trace.bin").read_bytes(), names, row)


def check_sequence(g, ref, trace):
    original = {q.name: q for q in parts(g, ref['sequence'])}
    start = 0
    for n in ref["steps"]:
        q = catalog.authored(g)[n]
        item = catalog.baselines(g)[n]
        # Some versions finish up to two updates of their final time slice after EOF.
        extra = 0
        while start < len(trace) and g != PS and trace[start].left > 0x7FFFFFFF:
            extra += 1
            require(
                extra <= 2 and trace[start].left == 2**32 - extra, (g, n, "unexpected underflow", start)
            )
            start += 1
        end = start + item["ticks"]
        require(end <= len(trace), (n, "truncated sequence"))
        segment = [trace[i] for i in range(start, end)]
        for step in segment:
            step.tick -= start
            step.input -= start
        check_consumption(g, q.files()[0], segment)
        require(scenario_check(q, segment) == item["observed"], (n, "sequence assertions"))
        # Retain the original sequence hash alongside the stricter exit assertions.
        keys = observation_keys(original[n])
        text = "".join(",".join(map(str, core(frame, keys, b""))) + "\n" for frame in segment)
        require(sha(text.encode("ascii")) == item["sequence_sha256"], (n, "sequence state"))
        start = end
    require(start == len(trace), "Unexpected sequence tail")
    return ref["verified_ticks"]


def watch_regions(samples):
    # The DOS observer concatenates up to 96 reads of at most 4 KiB each.
    # Split large wall arrays without changing the logical trace layout.
    reads = [(base+i, min(4096, n-i)) for base, n in samples for i in range(0, n, 4096)]
    require(len(reads) <= 96, "DOS observer region limit")
    return "".join("%x %x\n" % r for r in reads)


def replay(entry, stage, wd):
    g, kind, name, ref = entry
    game = wd / "game"
    game.mkdir()
    for f in stage.iterdir():
        if f.suffix.lower() == ".cfg":
            shutil.copyfile(f, game / f.name)
        else:
            link_or_copy(f, game / f.name)
    if g == "blood":
        return replay_blood(entry, game, wd)

    demo, files = catalog.native_files(entry)
    files[catalog.demo_name(g)] = demo
    for filename, blob in files.items():
        with (game / filename).open("xb") as output:
            output.write(blob)
    q = catalog.dos_case(entry)
    samples = q.samples() if q else regions(g, catalog.stock_map(entry))
    ticks = packets(g, demo) // (int.from_bytes(demo[10:12], "little") if g != PS else 1)
    timeline = 0
    if kind == "sequences":
        _, _, args, timeline = playlist(g, name)
        frames = 37000 if g == PS else 31000
    else:
        args = (
            "/nosound /playback" if g == PS else "/ns /nm " + ("/ni " if g == RA else "") + "/dTEST.DMO"
        )
        frames = 6000 + ticks * 28 if g == PS else 6600 + ticks * 4
        if kind == "retail":
            frames = 270000 if g == PS else 34000
        elif kind == "reported":
            frames = 18000 if g == PS else 25000 + ticks * 6
    if q and q.script:
        from scenarios.weapon_checks import create_script
        create_script(game)
        args = "/xTEST.CON " + args
    if g in DUKE_ADDONS:
        archive = GAMES[g].archive
        args = f"/g{archive} /x{archive[:-4]}.CON {args}"
    watch = f"{GAMES[g].dos_id} {ticks} {int('frames' in ref)} {timeline}\n" + watch_regions(samples)
    execute(wd, game, GAMES[g].exe, args, frames, 26800 if g == PS else 13400, watch)
    if "frames" in ref:
        events = (wd / "ticks.txt").read_text(encoding="ascii").splitlines()
        require(display_frames(events) == ref["frames"], (name, "DOS frame timing changed"))
    trace = Trace(g, wd, catalog.stock_map(entry), q)
    if kind == "sequences":
        return check_sequence(g, ref, trace)
    if q and q.focus:
        require(
            all(
                frame.id == len(q.room.sprites) - 1 and frame.spr == frame.sprite(frame.id)
                for frame in trace
            ),
            "Incorrect co-op viewpoint",
        )
    check_consumption(g, demo, trace)
    if "angles" in ref:
        require([r.angle for r in trace] == ref["angles"], "Unexpected DOS turn sequence")
    if "power_key_tick" in ref:
        first = power_key_tick(channel(frame, "keys") for frame in trace)
        require(first == ref["power_key_tick"], ("Power Key pickup", first, ref["power_key_tick"]))
    require(scenario_check(q, trace) == ref["observed"], "Unexpected scenario measurements")
    ticks, world = emit(q, trace)
    require(sha(ticks) == ref["ticks_sha256"], "DOS state changed")
    verify_report_signatures(g, ticks, ref)
    if q:
        require(sha(world) == ref["world_sha256"], "DOS world changed")
    return len(trace)
