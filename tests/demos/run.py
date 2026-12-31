"""Validate FBuild in fast-forward against the verified DOS expectations."""

import argparse
import concurrent.futures
import csv
import json
import re
import shutil
import sys
import tempfile
import time
import traceback
from collections import Counter
from datetime import datetime
from pathlib import Path

import build
import scripted
from kit import BASE, GAMES

ALL = (*GAMES, *scripted.GAMES)
SETS = ("custom", "retail", "blood", "sequences", "batches", "reported", "recording", "controls", "scripted")


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode",
        choices=("audit", "dos", "ports"),
        nargs="?",
        default="ports",
        help="Default runs FBuild in fast-forward. Use audit to check fixtures without playback.",
    )
    parser.add_argument("--games", "--game", nargs="+", choices=ALL)
    parser.add_argument(
        "--blood-port", choices=("nblood", "notblood"), default="nblood",
        help="Select notblood to run only its DOS-format Blood playback checks.",
    )
    parser.add_argument("--sets", nargs="+", choices=SETS, default=SETS)
    parser.add_argument("--issues", "--issue", type=int, nargs="+", help="Select upstream issue numbers")
    parser.add_argument("--match", default=".", help="Case-sensitive regex on game/set/name[/cycles]")
    parser.add_argument(
        "--with-data", action="store_true", help="Also stage and verify local game files during audit"
    )
    parser.add_argument("--list", action="store_true", help="Print selected IDs without running")
    parser.add_argument("--jobs", "-j", type=int, default=2)
    parser.add_argument(
        "--fast",
        action="store_true",
        help="Accepted for compatibility. FBuild playback is always accelerated.",
    )
    parser.add_argument("--keep", action="store_true", help="Retain local trace files and process logs")
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        expr = re.compile(args.match)
    except re.error as exc:
        parser.error(str(exc))
    if not 1 <= args.jobs <= 16:
        parser.error("Use 1 to 16 workers")
    if args.with_data and args.mode != "audit":
        parser.error("--with-data applies only to the offline audit")
    if args.keep and args.mode == "audit":
        parser.error("--keep requires live playback")
    if args.fast and args.mode != "ports":
        parser.error("--fast applies to port playback only")
    args.fast = args.mode == "ports"
    if not __debug__:
        parser.error("Use Python without -O. The checks require assertions.")
    if args.blood_port == "notblood":
        if args.mode != "ports" or args.games not in (None, ["blood"]):
            parser.error("NotBlood supports only FBuild playback of the blood fixtures")
        args.games = ["blood"]
    chosen = args.games or (tuple(GAMES) if args.mode == "ports" else ALL)
    if args.mode == "ports" and (set(chosen) & set(scripted.GAMES) or args.sets == ["scripted"]):
        parser.error("No FBuild playback for Witchaven or TekWar. Use audit to inspect their fixtures.")
    if len(set(chosen)) != len(chosen):
        parser.error("Duplicate game")
    selected = {}
    for g in chosen:
        items = []
        if g in scripted.GAMES:
            items = [e for e in scripted.entries() if e[0] == g]
        else:
            import catalog

            items = list(catalog.entries(g))
        keys = ["/".join(e[:3]) for e in items]
        if len(keys) != len(set(keys)):
            parser.error(f"Duplicate {g} identifiers")
        matches = {
            k: e
            for k, e in zip(keys, items)
            if not ((args.mode == "dos" or args.blood_port == "notblood") and e[1] in ("recording", "controls"))
            and e[1] in args.sets
            and expr.search(k)
            and (not args.issues or e[3].get("issue") in args.issues)
        }
        if matches:
            selected[g] = matches
    if args.issues:
        selected_issues = {e[3].get("issue") for group in selected.values() for e in group.values()}
        missing = sorted(set(args.issues) - selected_issues)
        if missing:
            parser.error(f"No matching tests for issue(s) {missing}")
    if not selected:
        parser.error("No matching tests.")
    return args, selected


def setup(g, mode, stage):
    if g in scripted.GAMES:
        if mode == "ports":
            raise ValueError(f"No FBuild playback for {g}")
        scripted.stage(g, stage)
    elif mode in ("ports", "audit"):
        import ports

        ports.stage(g, stage)
    else:
        import dos

        dos.stage(g, stage)


def play(args, entry, stage, wd):
    g, kind, n, info = entry
    if g in scripted.GAMES:
        if args.mode == "audit":
            scripted.audit(info)
            return ("checked", 0, "")
        if args.mode != "dos":
            raise ValueError(f"No FBuild playback for {g}")
        return ("pass", scripted.replay(info, stage, wd), "")
    import catalog

    catalog.audit(entry, installed=args.with_data)
    if args.mode == "audit":
        metadata_only = kind == "retail" and not args.with_data
        return ("checked", 0, "retail input checked during playback" if metadata_only else "")
    if args.mode == "ports":
        import ports

        return ports.replay(entry, stage, wd, args.blood_port)
    import dos

    return ("pass", dos.replay(entry, stage, wd), "")


def run_one(args, entry, stage, work, report):
    start = time.monotonic()
    key = "/".join(entry[:3])
    try:
        with tempfile.TemporaryDirectory(dir=work) as folder:
            wd = Path(folder)
            try:
                status, count, detail = play(args, entry, stage, wd)
            finally:
                if args.keep:
                    dest = report / key
                    dest.mkdir(parents=True, exist_ok=True)
                    for name in (
                        *(("DATA.VCR", "OUTPUT.DEM") if entry[1] == "recording" else ()),
                        "PROBE.DEM",
                        "rules-error.txt",
                        "player.bin",
                        "commands.bin",
                        "edemo001.edm",
                        "polls.bin",
                        "port-events.txt",
                        "decoded.bin",
                        "port-trace.bin",
                        "trace.bin",
                        "ticks.txt",
                        "stdout.txt",
                        "watch.csv",
                        "frames.csv",
                        "timing.csv",
                        "probe.txt",
                        "guest/DEBUG.000",
                    ):
                        path = wd / name
                        if path.is_file():
                            shutil.copyfile(path, dest / path.name)
                    for subdir in ("shortcuts", "replay", "uninterrupted", "vanilla", "enhanced"):
                        for name in ("decoded.bin", "port-trace.bin", "port-events.txt", "rules-error.txt", "stdout.txt"):
                            path = wd / subdir / name
                            if path.is_file():
                                (dest / subdir).mkdir(exist_ok=True)
                                shutil.copyfile(path, dest / subdir / name)
    except Exception as exc:
        status, count, detail = "error", 0, f"{type(exc).__name__}: {exc}"
        with (report / "errors.log").open("a", encoding="utf-8") as log:
            log.write(key + "\n" + traceback.format_exc() + "\n")
    return key, status, count, round(time.monotonic() - start, 3), detail


def run(args, chosen, report):
    total = sum(map(len, chosen.values()))
    mode = args.mode
    meta = {
        "mode": mode,
        "fast": args.fast,
        "jobs": args.jobs,
        "with_data": args.with_data or mode != "audit",
        "selection": {g: len(v) for g, v in chosen.items()},
        "builds": {},
    }
    if mode == "ports" and "blood" in chosen:
        meta["blood_port"] = args.blood_port
    states = Counter()
    last_progress = time.monotonic()
    count = 0
    label = {"ports": "FBuild (fast-forward)", "audit": "Offline audit", "dos": "DOS reference"}[mode]
    if args.blood_port == "notblood":
        label = "FBuild NotBlood (fast-forward)"
    print(f"{label}, {total} checks. Results: {report}", flush=True)
    with (report / "results.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["test", "status", "observations", "seconds", "details"])
        for g, items in chosen.items():
            subtotals = Counter()
            with tempfile.TemporaryDirectory(prefix=g + "-", dir=BASE) as tmp:
                work = Path(tmp)
                stage = work / "stage"
                if meta["with_data"]:
                    target = "scripted" if g in scripted.GAMES else mode
                    try:
                        if mode != "audit" and target not in meta["builds"]:
                            meta["builds"][target] = build.verify(target)
                        setup(g, mode, stage)
                    except Exception as exc:
                        print(f"{g} unavailable: {exc}", flush=True)
                        with (report / "errors.log").open("a", encoding="utf-8") as log:
                            log.write(g + "\n" + traceback.format_exc() + "\n")
                        for key in items:
                            writer.writerow([key, "blocked", 0, 0, str(exc)])
                        states["blocked"] += len(items)
                        continue
                with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
                    jobs = [pool.submit(run_one, args, e, stage, work, report) for e in items.values()]
                    for i, job in enumerate(concurrent.futures.as_completed(jobs), 1):
                        row = job.result()
                        writer.writerow(row)
                        stream.flush()
                        states[row[1]] += 1
                        subtotals[row[1]] += 1
                        count += row[2]
                        if row[1] == "error" and subtotals["error"] <= 3:
                            print(row[0], row[-1], flush=True)
                        if i % 50 == 0 or i == len(items) or time.monotonic() - last_progress >= 30:
                            print(g, i, "/", len(items), dict(subtotals), flush=True)
                            last_progress = time.monotonic()
    meta.update(status=dict(states), observations=count)
    (report / "summary.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("Total", sum(states.values()), dict(states), "observations", count, flush=True)
    if states["blocked"] or states["error"] or sum(states.values()) != total:
        return 2
    return int(states["pass"] + states["checked"] != total)


def main():
    args, chosen = arguments()
    if args.list:
        for items in chosen.values():
            for key in items:
                print(key)
        return 0
    if args.worker:
        import background

        name, path = args.worker
        background.check_desktop(name)
        report = Path(path).resolve()
        if report.parent != (BASE / "reports").resolve():
            raise ValueError("Invalid report folder")
        with (report / "runner.log").open("x", encoding="utf-8", buffering=1) as log:
            sys.stdout = sys.stderr = log
            try:
                return run(args, chosen, report)
            except Exception:
                traceback.print_exc()
                return 2
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    prefix = "notblood" if args.blood_port == "notblood" else args.mode
    report = BASE / "reports" / f"{prefix}-{stamp}"
    report.mkdir(parents=True, exist_ok=False)
    if args.mode == "audit":
        return run(args, chosen, report)
    if sys.platform != "win32":
        print("Playback needs Windows x64. The offline audit is cross-platform.", file=sys.stderr)
        return 2
    import background

    return background.launch(sys.argv[1:], report)


if __name__ == "__main__":
    sys.exit(main())
