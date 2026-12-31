"""Run FBuild in fast-forward against the recorded DOS expectations."""

import subprocess
import time

import blood
import blood_actions
import catalog
import controls
import playback
import recording
from formats import DUKE_GAMES, PS, RA, RR, demo as make_demo
from kit import BASE, GAMES
from live import environment, link_or_copy, native_data
from porttrace import BTICK, STRIDE, compare
from reference import require

APPS = dict.fromkeys((*DUKE_GAMES, RR, RA), "rednukem")
APPS.update(blood="nblood", ps="pcexhumed")
CONFIG = """[Setup]
ForceSetup = 0
NoAutoLoad = 1
[Screen Setup]
ScreenMode = 0
ScreenWidth = {width}
ScreenHeight = {height}
ScreenBPP = 8
[Sound Setup]
SoundToggle = 0
MusicToggle = 0
"""


def stage(g, folder):
    native_data(g, folder, False)
    if g == "blood":
        blood.stage(folder, False)


def runtime(stage, wd, app):
    exe = app + ".exe"
    for path in stage.iterdir():
        link_or_copy(path, wd / path.name)
    for filename in [exe, app + ".pk3"] if app in ("nblood", "notblood", "pcexhumed") else [exe]:
        link_or_copy(BASE / "ports" / filename, wd / filename)
    # Keep both profiles and named recordings private to this process.
    return [str(wd / exe), "-profile", ".", "-demodir", ".", "-nosetup",
            "-noautoload", "-nologo", "-noinstancechecking"]


def write_config(wd, app, config):
    folder = wd / "config"
    folder.mkdir(exist_ok=True)
    (folder / (app + ".cfg")).write_text(config, encoding="ascii")


def prepare(entry, stage, wd, shortcuts=False, reopen=False, *, blood_port="nblood"):
    g, kind, name, row = entry
    app = blood_port if g == "blood" else APPS[g]
    args = runtime(stage, wd, app)
    size = (320, 200) if "frames" in row else (640, 480)
    config = CONFIG.format(width=size[0], height=size[1])
    # Challenge the format override with the opposite saved preference.
    if g == "blood" and kind == "recording":
        config += f"[Game Options]\nVanillaMode = 1\nWeaponsV10x = {int(not row.get('mixed'))}\n"
    elif app == "notblood" and kind == "batches":
        # Repeat the same DOS recordings with enhanced gameplay options enabled.
        config += ("[Game Options]\nVanillaMode = 0\nQuadDamagePowerup = 1\nWeaponsVer = 1\n"
                   "EnemyBehavior = 2\nProjectilesBehavior = 1\nPlayerModSpeed = 2\nRandomizerMode = 2\n")
    elif app == "notblood" and kind == "sequences":
        config += "[Game Options]\nVanillaMode = 2\n"  # legacy DOS Mouse + On setting
    write_config(wd, app, config)
    focus = 0
    extra = {}
    if kind == "recording":
        if row.get("mixed"):
            extra["CC_MIXED_DEMOS"] = 1
        if reopen:
            args += recording.playback(entry, wd)
            extra["CC_READBACK"] = 1
        else:
            args += recording.prepare(entry, wd)
        rate = 400 if g == "blood" else 100
        segments = len(recording.MIXED_DEMOS) if reopen and row.get("mixed") else 1
    elif g == "blood":
        names = blood.names(name, kind, row)
        if app == "notblood" and row.get("probe"):
            extra["CC_DOS_RECORD"] = 1
        extra["CC_PLAYER"] = 1
        extra["CC_READBACK"] = 1
        files, _, aim = blood.playback_files(name, kind, row)
        for filename, data in files.items():
            (wd / filename).write_bytes(data)
        if "requested" in row:
            args += ["-playback", "ONE.DEM"]
        if not aim:
            args.append("-noaim")
        segments = len(names)
        rate = 400
    else:
        demo, files = catalog.native_files(entry)
        if kind == "sequences":
            segments = len(row["steps"])
        else:
            files[catalog.demo_name(g)] = demo
            segments = 1
            if kind == "custom":
                q = catalog.authored(g)[name]
                focus = q.focus
                extra = {f"CC_SLOT{i}": slot for i, slot in enumerate(q.watch)}
                watched = playback.watched_wall(q)
                if watched is not None:
                    extra["CC_WALL"] = watched
                if q.render:
                    # RR rolls for thunder after the renderer sees a storm sky.
                    # Replay only the DOS clock, with the original 320x200 viewport.
                    frames = row["frames"]
                    extra["CC_FRAMES"] = len(frames)
                    files["frames.txt"] = "".join(f"{t} {r}\n" for t, r in frames).encode("ascii")
                    files["config/autoexec.cfg"] = b"r_usenewaspect 0\n"
                if shortcuts:
                    demo = make_demo(g, playback.shortcut_inputs(q), **q.options)
                    files[catalog.demo_name(g)] = demo
        for filename, raw in files.items():
            with (wd / filename).open("xb") as f:
                f.write(raw)
        if g == PS:
            args += ["-nosound"]
            if kind != "sequences" or name == "next":
                args += ["-playback", "DATA.VCR"]
            rate = 100
        else:
            args += ["-nosound", "-nomusic", "-gamegrp", GAMES[g].archive]
            if "BURST.CON" in files:
                from scenarios.weapon_checks import create_script
                create_script(wd)
                args += ["-con", "TEST.CON"]
            # CC_RATE > 1 enables Rednukem's untimed legacy demo profiler, including playlists.
            rate = 2
            if kind != "sequences":
                args += ["-playback", "TEST.DMO:0"]
    env = environment(
        CC_RATE=rate,
        CC_VANILLA_PREF=int(g == "blood" and (kind == "recording" or (app == "notblood" and kind == "sequences"))),
        CC_SEGMENTS=segments,
        CC_FOCUS=focus,
        CC_RECORD=row["issue"] if kind == "recording" and not reopen else 0,
        **extra,
    )
    return args, env


def execute(wd, args, env, *, rejection=None):
    trace = wd / "port-trace.bin"
    output = wd / "stdout.txt"
    last = 0
    change = time.monotonic()
    reason = ""
    with (
        output.open("wb") as log,
        subprocess.Popen(
            args,
            cwd=wd,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS,
        ) as proc,
    ):
        try:
            while proc.poll() is None:
                try:
                    proc.wait(timeout=0.2)
                except subprocess.TimeoutExpired:
                    pass
                if proc.poll() is not None:
                    break
                size = trace.stat().st_size if trace.exists() else 0
                if size != last:
                    last = size
                    change = time.monotonic()
                idle = time.monotonic() - change
                if idle > 1.2:
                    # Fatal errors can wait forever for a dialog on the non-interactive desktop.
                    with output.open("rb") as stream:
                        stream.seek(max(0, stream.seek(0, 2) - 16384))
                        tail = stream.read().lower()
                    if rejection and any(rejection.encode() in log.read_bytes() for log in (wd / "logs").glob("*.log")):
                        reason = "rejected"
                        break
                    if any(
                        text in tail for text in (b"fatal|", b"assertion failed", b"failed assertion")
                    ):
                        reason = "engine assertion or fatal error"
                        break
                if idle > 25 and env.get("CC_CONTROL"):
                    reason = "startup or playback control did not complete"
                    break
                if idle > 20 and (env.get("CC_RECORD", "0") != "0" or env.get("CC_READBACK")):
                    reason = "recording probe did not complete in 20 seconds"
                    break
                if idle > 150:
                    reason = "no new observations for 150 seconds"
                    break
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    if proc.returncode == 166 and (wd / "rules-error.txt").is_file():
        return (wd / "rules-error.txt").read_text(encoding="ascii").strip()
    if proc.returncode and not reason:
        reason = f"exit {proc.returncode}"
    return reason


def replay(entry, stage, wd, blood_port="nblood"):
    if entry[1] == "controls":
        return controls.replay(entry, stage, wd)
    status, count, detail = single(entry, stage, wd, blood_port=blood_port)
    g, kind, _, _ = entry
    if kind == "recording" and status == "pass" and entry[3]["issue"] in (964, 965):
        second = wd / "replay"
        second.mkdir()
        filename = "OUTPUT.EDM" if g == "blood" else "DATA.VCR"
        link_or_copy(wd / filename, second / filename)
        return single(entry, stage, second, reopen=True)
    return status, count, detail


def single(entry, stage, wd, shortcuts=False, reopen=False, *, blood_port="nblood"):
    args, env = prepare(entry, stage, wd, shortcuts, reopen, blood_port=blood_port)
    reason = execute(wd, args, env)
    trace = wd / "port-trace.bin"
    events = wd / "port-events.txt"
    raw = trace.read_bytes() if trace.is_file() else b""
    lines = events.read_text(errors="replace").splitlines() if events.is_file() else []
    size = BTICK.size if entry[0] == "blood" else STRIDE
    count = len(raw) // size
    if reason and entry[1] == "recording":
        return "aborted", 0, reason
    if reason:
        started = sum(line.startswith("start ") for line in lines)
        finished = sum(line.startswith("end ") for line in lines)
        missing = int(env["CC_SEGMENTS"]) - started
        return "aborted", count, f"{reason}, {finished} complete, {missing} unreached"
    if entry[1] == "recording":
        if reopen:
            return recording.readback(entry, wd, raw, lines)
        return recording.check(entry, wd, lines)
    require(trace.is_file() and lines, "No trace or events from instrumented binary")
    if entry[0] == "blood":
        if env.get("CC_DOS_RECORD"):
            probe = wd / "PROBE.DEM"
            data = probe.read_bytes() if probe.is_file() else b""
            if len(data) != 411 + 22 or data[:6] != b"DEM\x1a\x15\x01" or int.from_bytes(data[10:14], "little") != 1:
                return "header", count, "NotBlood did not record one DOS-compatible input"
        return check_blood(entry, wd, raw, lines)
    return compare(entry, raw, lines, shortcuts)


def check_blood(entry, wd, raw, lines):
    """Distinguish an explicit filename winning over attract mode from FIFO loss."""
    _, kind, label, row = entry
    count = len(raw) // BTICK.size
    if "competing" in row:
        # Keep the DOS expectation. Only report a selection difference if
        # the complete trace and queue match the other verified recording.
        target = row["requested"]
        other = blood.manifest()[target]
        if count == int(other["inputs"]):
            explicit = "blood", "reported", label, dict(other, requested=target)
            result = check_blood(explicit, wd, raw, lines)
            if result[0] != "pass":
                return result
            return ("selection", count,
                    f"FBuild played requested {target} ({count} inputs, verified). "
                    f"DOS chose attract {row['competing']} ({row['inputs']} inputs).")
    result = compare(entry, raw, lines)
    names = blood.names(label, kind, row)
    blobs, refs, _ = blood.inputs(names, row)
    try:
        blood_actions.check_queue(names, blobs, (wd / "decoded.bin").read_bytes())
    except (OSError, ValueError) as exc:
        return "schedule", count, str(exc)
    if result[0] == "pass":
        try:
            blood_actions.validate_group(names, refs, (wd / "player.bin").read_bytes(), lines)
        except (OSError, ValueError) as exc:
            return "assertion", count, str(exc)
    return result
