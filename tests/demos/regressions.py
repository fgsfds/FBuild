"""Focused startup and engine regressions with the private Windows observer."""
import argparse
import struct
import zipfile
import tempfile
from pathlib import Path

import background
import build
import kit
import live
import ports

CASES = ("266", "297-vaca", "297-nwinter", "256", "187", "223", "rr", "ra")


def check(data, work, case):
    work.mkdir()
    if case.startswith("297-"):
        data = work / "addon"
        ports.stage(case.split("-")[1], data)
    if case in ("rr", "ra"):
        data = work / "redneck"
        ports.stage(case, data)
    if case == "duke64":
        data = work / "rom"
        data.mkdir()
        live.link_or_copy(kit.LOCAL / "duke64" / "duke.n64", data / "duke.n64")
    args = ports.runtime(data, work, "rednukem")
    config = ports.CONFIG.format(width=640, height=480)
    env = live.environment(CC_REGRESSION=case)
    if case == "duke64":
        # Duke 64 requires OpenGL. Keep the window on the private desktop.
        env.pop("SDL_VIDEODRIVER")
        config = config.replace("ScreenBPP = 8", "ScreenBPP = 32")
    ports.write_config(work, "rednukem", config)
    args += ["-nodemo"]
    if case.startswith("297-"):
        args += ["-addon", "3" if case == "297-vaca" else "2"]
    else:
        group = {"rr": "REDNECK.GRP", "ra": "REDNECK.GRP", "duke64": "duke.n64"}
        args += ["-gamegrp", group.get(case, "DUKE3D.GRP")]
    if case == "223":
        def art(width, color):
            return struct.pack("<4i2hI", 1, 1, 12000, 12000, width, 1, 0) + bytes([color]) * width

        with zipfile.ZipFile(work / "tiles.zip", "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("tiles099.art", art(128, 1))
            archive.writestr("packed_00.art", art(8, 2))
        (work / "loose_00.art").write_bytes(art(8, 2))
        args += ["-grp", "tiles.zip"]
    live.launch(work, args, env, timeout=30)
    if b"Regression passed" not in (work / "stdout.txt").read_bytes():
        raise AssertionError(f"Observer did not run issue {case}")
    if case == "187":
        config = (work / "config" / "rednukem.cfg").read_text(errors="replace")
        if 'MouseButton0 = ""' not in config:
            raise AssertionError("Mouse unbind did not persist")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.worker:
        build.verify("ports")
        report = Path(tempfile.mkdtemp(prefix="regressions-", dir=kit.BASE))
        print(report, flush=True)
        return background.launch([], report, worker=Path(__file__).resolve())
    key, folder = args.worker
    background.check_desktop(key)
    report = Path(folder)
    failed = False
    with (report / "runner.log").open("w", encoding="utf-8") as log, tempfile.TemporaryDirectory(dir=report) as tmp:
        data = Path(tmp) / "duke"
        ports.stage("duke", data)
        cases = CASES
        if (kit.LOCAL / "duke64" / "duke.n64").is_file():
            cases += ("duke64",)
        else:
            print("SKIP duke64 (missing local/duke64/duke.n64)", file=log)
        for case in cases:
            work = Path(tmp) / case
            try:
                check(data, work, case)
            except (AssertionError, RuntimeError, OSError) as exc:
                failed = True
                print("FAIL", case, exc, file=log)
                if (work / "stdout.txt").exists():
                    print((work / "stdout.txt").read_text(errors="replace")[-600:], file=log)
            else:
                print("PASS", case, file=log)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
