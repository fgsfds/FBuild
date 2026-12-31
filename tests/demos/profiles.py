"""Exercise production Windows binaries with disposable profiles on a private desktop."""

import argparse
import shutil
import subprocess
import tempfile
import traceback
from pathlib import Path

import background
import kit
import live
import ports

GAMES = {"pcexhumed": "ps", "nblood": "blood", "notblood": "blood", "rednukem": "duke"}


def check(binary_dir, data, work, port, mode):
    work.mkdir()
    if mode == "invalid":
        blocked = work / "blocked"
        blocked.write_bytes(b"keep")
        result = subprocess.run(
            [str(binary_dir / (port + ".exe")), "-nosetup", "-noinstancechecking", "-profile", ".", "-logdir", "blocked"],
            cwd=work, env=live.environment(), capture_output=True, timeout=12, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        if result.returncode != 5 or blocked.read_bytes() != b"keep":
            raise AssertionError(f"Invalid log directory returned {result.returncode}")
        return
    for path in data.iterdir():
        live.link_or_copy(path, work / path.name)
    app_dir = work / "app"
    app_dir.mkdir()
    for filename in (port + ".exe", kit.PORT_PK3[port]):
        shutil.copyfile(binary_dir / filename, app_dir / filename)
    args = [str(app_dir / (port + ".exe")), "-nosetup", "-noautoload", "-nologo", "-noinstancechecking"]
    if mode == "portable":
        args.append("-portable")
    elif mode not in ("default", "profile"):
        args += ["-profile", "."]
    if port == "rednukem":
        args += ["-gamegrp", "DUKE3D.GRP"]
    if port == "pcexhumed" and mode != "audio":
        args.append("-nosound")

    root = app_dir if mode in ("default", "portable") else work
    if mode == "profile":
        args += ["-profile", "my profile"]
        root = work / "my profile"
    configs = root / "config"
    logs = root / "logs"
    config = configs / (port + ".cfg")
    if mode == "custom":
        configs = work / "custom settings"
        logs = work / "custom logs"
        config = work / "custom file.v2.cfg"
        args += ["-configdir", configs.name, "-logdir", logs.name, "-cfg", config.name]
    configs.mkdir(parents=True)
    config.write_text(ports.CONFIG.format(width=640, height=480), encoding="ascii")
    settings = config.with_name(config.stem + "_cvars.cfg")
    scripts = [settings, configs / "autoexec.cfg", configs / (port + "_autoexec.cfg")]
    scripts[0].write_text("echo settings_loaded\n", encoding="ascii")
    scripts[1].write_text("echo shared_loaded\n", encoding="ascii")
    scripts[2].write_text("quit\n", encoding="ascii")

    if mode == "audio":
        config.write_text(config.read_text().replace("SoundToggle = 0", "SoundToggle = 1")
                          .replace("[Sound Setup]", '[Sound Setup]\nOutputDevice = "FBuild missing device"'))
        scripts[0].write_text("snd_muteunfocused 1\nr_maxfps 144\nr_borderless 1\n")

    # These obsolete paths must never be read or rewritten.
    legacy = [work / name for name in (port + ".cfg", "settings.cfg", "autoexec.cfg", port + "_autoexec.cfg")]
    for path in legacy:
        path.write_bytes(b"quit\n")
    logfile = logs / (port + ".log")
    if mode == "missing_archive":
        if "-gamegrp" in args:
            args.remove("DUKE3D.GRP")
        else:
            args.append("-gamegrp")
        result = subprocess.run(args + ["missing-test.grp", "-listgames"], cwd=work,
                                env=live.environment(), capture_output=True, timeout=12,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode != 1 or b"Discovered games" in result.stdout:
            raise AssertionError("Missing explicit archive fell back to a discovered game")
        return
    if mode in ("remembered", "explicit", "missing"):
        campaign = "Previous.ini"
        shutil.copyfile(work / "BLOOD.INI", work / campaign)
        previous = "Missing.ini" if mode == "missing" else campaign
        config.write_text(config.read_text().replace("[Setup]", f'[Setup]\nLastINI = "{previous}"'))
        if mode == "explicit":
            args.extend(["-ini", "BLOOD.INI"])
        live.launch(work, args + ["-listgames"], live.environment(), timeout=12)
        report = (work / "stdout.txt").read_text(errors="replace").lower()
        expected = campaign.lower() if mode == "remembered" else "blood.ini"
        if not any(line.startswith("* ") and line.endswith(expected) for line in report.splitlines()):
            raise AssertionError(f"Expected {expected}: {report[-400:]}")
        return
    if mode in ("listgames", "diagnostics"):
        before = [p.read_bytes() for p in (config, *scripts)]
        live.launch(work, args + ["-" + mode], live.environment(), timeout=12)
        report = (work / "stdout.txt").read_text(errors="replace").lower()
        if "discovered games (* selected):" not in report or "\n* " not in report:
            raise AssertionError(f"Missing selection: {report[-400:]}")
        if mode == "diagnostics" and not all(field in report for field in
                ("configured renderer:", "audio output:", "save root:", "screenshots:")):
            raise AssertionError(f"Missing diagnostic fields: {report[-400:]}")
        if before != [p.read_bytes() for p in (config, *scripts)]:
            raise AssertionError("Reporting changed the configuration")
        return
    if mode in ("safe", "locked"):
        protected = [config, *scripts]
        if mode == "safe":
            config.write_bytes(b"[Screen Setup]\nScreenWidth = -1\n")
        before = [p.read_bytes() for p in protected]
        if mode == "locked":
            with Path(str(settings) + ".lock").open("wb"):
                live.launch(work, args, live.environment(), timeout=12)
        else:
            live.launch(work, args + ["-safe", "-diagnostics"], live.environment(), timeout=12)
            if "Configured renderer: Classic (8 bpp)" not in (work / "stdout.txt").read_text(errors="replace"):
                raise AssertionError("Safe mode did not request the classic renderer")
            # The quit command is in an autoexec that safe mode must skip.
            try:
                live.launch(work, args + ["-safe", "-nodemo"], live.environment(), timeout=4)
            except subprocess.TimeoutExpired:
                pass
            else:
                raise AssertionError("Safe mode exited through the startup script")
        log = logfile.read_text(errors="replace").lower()
        expected = "safe startup" if mode == "safe" else "settings are busy"
        if expected not in log or before != [p.read_bytes() for p in protected]:
            raise AssertionError(f"Missing {expected} or profile changed")
        if mode == "safe" and ("settings_loaded" in log or "shared_loaded" in log or "autoexec.cfg" in log):
            raise AssertionError("Executed a script in safe mode")
        return
    if mode == "busy":
        logs.mkdir()
        with logfile.open("wb") as stream:
            stream.write(b"keep")
            stream.flush()
            live.launch(work, args, live.environment(), timeout=12)
        secondary = list(logs.glob(port + "-*.log"))
        if logfile.read_bytes() != b"keep" or len(secondary) != 1:
            raise AssertionError("Expected a separate log for a second instance")
        logfile = secondary[0]
    else:
        live.launch(work, args, live.environment(), timeout=12)
    log = logfile.read_text(errors="replace").replace("\\", "/").lower()
    if mode == "audio":
        audio_log = log
        if port == "pcexhumed":
            # PCExhumed quits immediately from autoexec, before opening audio.
            # Reopen the generated profile and allow startup to reach the mixer.
            scripts[2].write_text("", encoding="ascii")
            try:
                live.launch(work, args + ["-nodemo"], live.environment(), timeout=5)
            except subprocess.TimeoutExpired:
                pass
            audio_log = logfile.read_text(errors="replace").lower()
        if "audio output fbuild missing device unavailable" not in audio_log or "using system default" not in audio_log:
            raise AssertionError("Missing audio device did not trigger the default output fallback")
        if "FBuild missing device" not in config.read_text(errors="replace"):
            raise AssertionError("Lost preferred audio device on fallback")
        generated = settings.read_text(errors="replace")
        for option in ('snd_muteunfocused "1"', 'r_maxfps "144"', 'r_borderless "1"'):
            if option not in generated:
                raise AssertionError(f"Lost setting {option}")
    cursor = -1
    for script in scripts:
        pos = log.find("executing " + script.as_posix().lower())
        if pos <= cursor:
            raise AssertionError(f"Missing or out of order: {script}")
        cursor = pos
    if (work / (port + ".log")).exists() or any(p.read_bytes() != b"quit\n" for p in legacy):
        raise AssertionError("Wrote to an obsolete profile location")
    if "unbindall" not in settings.read_text(errors="replace") or config.stat().st_size < 250:
        raise AssertionError("Expected generated bindings and main configuration")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bin", type=Path, default=kit.PACKAGE.parents[1] / "output",
                        help="Production executables and matching PK3 files (default: repo output/)")
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.worker:
        kit.BASE.mkdir(parents=True, exist_ok=True)
        report = Path(tempfile.mkdtemp(prefix="profile-tests-", dir=kit.BASE))
        print(report, flush=True)
        return background.launch(["--bin", str(args.bin.resolve())], report, worker=Path(__file__).resolve())
    key, folder = args.worker
    background.check_desktop(key)
    report = Path(folder)
    failed = 0
    with (report / "runner.log").open("w", encoding="utf-8") as out, tempfile.TemporaryDirectory(dir=report) as tmp:
        scratch = Path(tmp)
        for game in sorted(set(GAMES.values())):
            ports.stage(game, scratch / game)
        for port, game in GAMES.items():
            modes = ["audio", "default", "portable", "cwd", "profile", "custom", "busy", "invalid", "locked", "safe",
                     "listgames", "diagnostics"]
            if game == "blood":
                modes.extend(["remembered", "explicit", "missing"])
            else:
                modes.append("missing_archive")
            for mode in modes:
                name = f"{port} {mode}"
                try:
                    check(args.bin, scratch / game, scratch / name, port, mode)
                except (OSError, AssertionError, subprocess.TimeoutExpired, RuntimeError):
                    failed += 1
                    traceback.print_exc(file=out)
                    print("FAIL", name, file=out, flush=True)
                else:
                    print("PASS", name, file=out, flush=True)
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
