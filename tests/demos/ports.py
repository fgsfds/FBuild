"""Run FBuild in fast-forward against the recorded DOS expectations."""

import subprocess
import time

import blood
import catalog
from formats import PS
from kit import BASE, GAMES
from live import environment, link_or_copy, native_data
from porttrace import BTICK, STRIDE, compare
from reference import require

APPS = {"duke": "rednukem", "rr": "rednukem", "ra": "rednukem", "blood": "nblood", "ps": "pcexhumed"}
CONFIG = """[Setup]
ForceSetup = 0
NoAutoLoad = 1
[Screen Setup]
ScreenMode = 0
ScreenWidth = 640
ScreenHeight = 480
ScreenBPP = 8
[Sound Setup]
SoundToggle = 0
MusicToggle = 0
"""


def stage(g, folder):
    native_data(g, folder, False)
    if g == "blood":
        blood.stage(folder, False)


def prepare(entry, stage, wd):
    g, kind, name, row = entry
    app = APPS[g]
    exe = app + ".exe"
    for path in stage.iterdir():
        link_or_copy(path, wd / path.name)
    for filename in [exe, app + ".pk3"] if g in ("blood", PS) else [exe]:
        link_or_copy(BASE / "ports" / filename, wd / filename)
    (wd / (app + ".cfg")).write_text(CONFIG, encoding="ascii")
    args = [str(wd / exe), "-noinstancechecking", "-usecwd", "-nosetup", "-noautoload", "-quick"]
    focus = 0
    if g == "blood":
        args.remove("-noinstancechecking")
        names = blood.names(name, kind, row)
        inputs, _, aim = blood.inputs(names, row)
        for i, raw in enumerate(inputs):
            (wd / f"BLOOD{i:03}.DEM").write_bytes(raw)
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
                focus = catalog.authored(g)[name].focus
        for filename, raw in files.items():
            with (wd / filename).open("xb") as f:
                f.write(raw)
        if g == PS:
            args += ["-nosound"]
            if kind != "sequences" or name == "next":
                args.append("-playback")
            rate = 100
        else:
            args += ["-ns", "-nm", "-gamegrp", GAMES[g].archive]
            # CC_RATE > 1 enables Rednukem's untimed legacy demo profiler, including playlists.
            rate = 2
            if kind != "sequences":
                args.append("-dTEST.DMO:0")
    env = environment(CC_RATE=rate, CC_SEGMENTS=segments, CC_FOCUS=focus)
    return args, env


def execute(wd, args, env):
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
                    if any(
                        text in tail for text in (b"fatal|", b"assertion failed", b"failed assertion")
                    ):
                        reason = "engine assertion or fatal error"
                        break
                if idle > 150:
                    reason = "no new observations for 150 seconds"
                    break
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    if proc.returncode and not reason:
        reason = f"exit {proc.returncode}"
    return reason


def replay(entry, stage, wd):
    args, env = prepare(entry, stage, wd)
    reason = execute(wd, args, env)
    trace = wd / "port-trace.bin"
    events = wd / "port-events.txt"
    raw = trace.read_bytes() if trace.is_file() else b""
    lines = events.read_text(errors="replace").splitlines() if events.is_file() else []
    size = BTICK.size if entry[0] == "blood" else STRIDE
    count = len(raw) // size
    if reason:
        started = sum(line.startswith("start ") for line in lines)
        finished = sum(line.startswith("end ") for line in lines)
        missing = int(env["CC_SEGMENTS"]) - started
        return "aborted", count, f"{reason}, {finished} complete, {missing} unreached"
    require(raw and lines, "No trace or events from instrumented binary")
    return compare(entry, raw, lines)
