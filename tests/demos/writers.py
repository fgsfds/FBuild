"""Exercise the public DOS writers against already verified gameplay."""

import struct

import blood
import blood_actions
import catalog
import controls
import ordinary
import ports
from enhanced import cases, edm, replay as gameplay, trace
from formats import DUKE_GAMES, RA, RR
from live import environment
from porttrace import check_part
from reference import require

DMO = "OUTPUT.DMO"
DEM = "OUTPUT.DEM"


def entries(game):
    # Compact gameplay runs are playback-only. Keep one precision case
    # and one stateful case under the actual recorder on every test run.
    if game in edm.PORT:
        samples = ("fractional-turns", "weapon-cycle", "weapon-guard") if game == "ps" else ("last-weapon", "refill")
        for sample in samples:
            yield game, "recording", "edm-" + sample, dict(writer="edm", case=sample)
    if game == "notblood":
        # The ordinary refill case already covers 1,025 commands. Exercise
        # both exact flushes and the pending tail of the 20-byte NED writer.
        for count in (1023, 1024, 2048, 2049):
            yield game, "recording", f"edm-inputs-{count}", dict(writer="ned", case="collision", count=count)
    if game in (*DUKE_GAMES, RR, RA):
        # The last input follows the 2,520-command DMO refill.
        yield game, "recording", "dos-refill", dict(writer="dmo", case="final-refill")
    if game in ("blood", "notblood"):
        for label, name in (("one", "ONE.DEM"), ("shot", "SHOT.DEM"), ("refill", "EDGE1025.DEM")):
            yield game, "recording", "dos-" + label, dict(writer="dem", case=name)


def check(mode, entry, stage, wd):
    game, _, _, info = entry
    name = info["case"]
    if info["writer"] in ("edm", "ned"):
        recipe = next(e for e in cases.entries(game) if e[2] == name)
        if mode == "audit":
            return gameplay.check(mode, recipe, None, None)
        if info["writer"] == "ned":
            return notblood_boundary(recipe, stage, wd, info["count"])
        result = gameplay.observe(recipe, stage, wd, capture=True)
        return trace.compare(trace.references()["/".join(recipe[:3])], result)
    if info["writer"] == "dmo":
        source = controls.source(entry)
    else:
        source = "blood", "blood", name, blood.reference(name)
    catalog.audit(source)
    if mode == "audit":
        return "checked", 0, ""
    replay = wd / "replay"
    replay.mkdir()
    if info["writer"] == "dmo":
        return red(entry, source, stage, wd, replay)
    return blood_writer(game, source, stage, wd, replay)


def notblood_boundary(recipe, stage, wd, count):
    # Reuse a verified map and prefix. Each boundary has a distinct final
    # command, including Last Weapon and both signed fixed-point axes.
    commands, maps, _ = cases.inputs(recipe)
    packet = blood_actions.QUEUED
    prefix = commands[:(count-1)*packet.size].ljust((count-1)*packet.size, b"\0")
    last = packet.pack(32, 127, -65536-count, -257, 0, 1 << 15, 0, 0, 32768+count)
    samples = gameplay.launched_blood(recipe, stage, wd, prefix + last, maps, capture=True)
    require(sum(1 for _ in samples) == count, "Wrong NotBlood flush boundary")
    return "pass", count, ""


def red(entry, source, stage, wd, replay):
    raw, lines = controls.launch(entry, stage, wd)
    ticks = source[3]["ticks"]
    require(controls.only(lines, "closed") == (ticks, 0, 1), "Rednukem did not finalize the DMO")
    data = (wd / DMO).read_bytes()
    expected = catalog.native_files(source)[0]
    # FBuild starts with mouse aiming on, the DOS authoring tool uses off.
    # Check the writer's explicit default and all other game options.
    aim = 674 if entry[0] in DUKE_GAMES else 542
    require(data[:26] == expected[:26] and data[aim] == 1, "Incorrect DMO header or aiming preference")
    # Only the newly written file may be present on the replay search path.
    args, env = ports.prepare(source, stage, replay)
    (replay / "TEST.DMO").unlink()
    (replay / DMO).write_bytes(data)
    args[-1] = DMO + ":0"
    played, events = ordinary.files(replay, args, env)
    status, detail = check_part(source, 0, source[2], played, events, filename=DMO, recorded=data)
    if status != "pass":
        return status, ticks, detail
    require(len(raw) == len(played), "Wrong DMO writer length")
    return controls.compare_state(raw, played, ticks, native=True) or ("pass", ticks, "")


def blood_writer(game, source, stage, wd, replay):
    _, _, name, ref = source
    app = "nblood" if game == "blood" else "notblood"
    demo = blood.recording(name)
    commands = b"".join(blood_actions.QUEUED.pack(*c) for c in blood_actions.legacy_inputs(demo))
    config = "[Game Options]\nVanillaMode = 0\nAutosave = 0\nRestoreLastSave = 0\n"
    ordinary.blood_game(stage, wd, app, commands, demo[38:411], config, vanilla=True, record=DEM)
    data = (wd / DEM).read_bytes()
    count = int(ref["inputs"])
    require(data[:6] == b"DEM\x1a\x15\x01" and struct.unpack_from("<II", data, 10) == (count, 1)
            and len(data) == 411 + count*blood_actions.COMMAND.size, "Wrong DOS DEM version, count or size")
    blood_actions.check_queue([name], [data], commands)
    args = ordinary.install(stage, replay, app, config)
    (replay / DEM).write_bytes(data)
    raw, lines = ordinary.files(replay, args + ["-nodemo", "-playback", DEM],
                                environment(CC_RATE=400, CC_READBACK=1, CC_PLAYER=1))
    requested = "blood", "reported", name, dict(ref, demo=name, requested=name)
    return ports.check_blood(requested, replay, raw, lines)
