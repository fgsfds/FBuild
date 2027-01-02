"""Run fast-forward FBuild checks against frozen DOS or renewable enhanced references."""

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
import demo_paths
import frozen
import ordinary
import scripted
import suites
import writers
from enhanced import edm, replay, trace
from kit import BASE

SETS = (*suites.DOS, *suites.ENHANCED)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode",
        choices=("audit", "dos", "ports", "capture"),
        nargs="?",
        default="ports",
        help="ports runs FBuild, audit checks files, dos verifies originals, capture repeats enhanced gameplay.",
    )
    parser.add_argument("--suite", choices=("dos", "enhanced", "both"),
                        help="Choose a reference set. Default runs both in FBuild.")
    parser.add_argument("--games", "--game", nargs="+", choices=suites.ALL)
    parser.add_argument(
        "--blood-port", choices=("nblood", "notblood", "both"), default="both",
        help="Blood defaults to both ports. Select notblood to run only NotBlood.",
    )
    parser.add_argument("--sets", nargs="+", choices=SETS)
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
    if args.fast and args.mode not in ("ports", "capture"):
        parser.error("--fast applies to port playback only")
    args.fast = args.mode in ("ports", "capture")
    if not __debug__:
        parser.error("Use Python without -O. The checks require assertions.")
    if args.mode == "capture":
        if args.suite not in (None, "enhanced") or args.sets not in (None, ["gameplay"]):
            parser.error("Capture accepts only enhanced gameplay cases")
        args.suite, args.sets = "enhanced", ["gameplay"]
    if args.mode == "dos":
        if (args.suite not in (None, "dos") or args.blood_port == "notblood"
                or args.games and "notblood" in args.games):
            parser.error("A DOS process can verify only the original DOS recordings")
        args.suite = "dos"
    args.suite = args.suite or "both"
    allowed = {"dos": suites.DOS, "enhanced": suites.ENHANCED, "both": SETS}[args.suite]
    if args.sets and set(args.sets) - set(allowed):
        parser.error("The requested sets are outside the selected suite")
    if args.fast and args.sets and "scripted" in args.sets:
        parser.error("Use audit or dos to select keyboard recordings")
    args.sets = args.sets or allowed

    if args.blood_port == "notblood":
        if args.games not in (None, ["blood"], ["notblood"]):
            parser.error("Use --games to combine NotBlood with other games")
        args.games = ["notblood"]
    chosen = list(args.games or [g for g in (suites.PORTS if args.fast else suites.ALL) if g != "notblood"])
    if len(set(chosen)) != len(chosen):
        parser.error("Duplicate game")
    if args.blood_port == "nblood" and "notblood" in chosen:
        parser.error("Conflicting Blood ports")
    if args.blood_port == "both" and "blood" in chosen and "notblood" not in chosen and args.mode != "dos":
        chosen.insert(chosen.index("blood")+1, "notblood")
    if args.fast and set(chosen) & set(scripted.GAMES):
        parser.error("No FBuild playback for Witchaven or TekWar. Use audit to inspect their fixtures.")
    selected = {}
    for g in chosen:
        shared = not (args.mode == "audit" and g == "notblood" and "blood" in chosen)
        items = list(suites.entries(g, args.suite, shared=shared))
        keys = ["/".join(e[:3]) for e in items]
        if len(keys) != len(set(keys)):
            parser.error(f"Duplicate {g} identifiers")
        matches = {
            k: e
            for k, e in zip(keys, items)
            if e[1] in args.sets
            and (expr.search(k) or g == "notblood" and args.blood_port == "notblood"
                 and expr.search(k.removeprefix("not")))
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
        if mode in ("ports", "capture"):
            raise ValueError(f"No FBuild playback for {g}")
        scripted.stage(g, stage)
    elif mode in ("ports", "audit", "capture"):
        import ports

        ports.stage("blood" if g == "notblood" else g, stage)
    else:
        import dos

        dos.stage(g, stage)


def play(args, entry, stage, wd):
    g, kind, _, info = entry
    if kind == "gameplay":
        return replay.check(args.mode, entry, stage, wd)
    if kind == "recording" and "writer" in info:
        return writers.check(args.mode, entry, stage, wd)
    if kind == "controls" and "startup" in info:
        return demo_paths.check(args.mode, entry, stage, wd)
    if kind == "controls" and "ordinary" in info:
        return ordinary.check(args.mode, entry, stage, wd)
    entry = suites.source(entry)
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

        return ports.replay(entry, stage, wd, "notblood" if g == "notblood" else "nblood")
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
                if status == "captured":
                    dest = report / key
                    dest.mkdir(parents=True)
                    shutil.copyfile(wd / "candidate.json", dest / "candidate.json")
                    if not args.keep:
                        shutil.copyfile(wd / edm.OUTPUT, dest / edm.OUTPUT)
            finally:
                if args.keep:
                    dest = report / key
                    dest.mkdir(parents=True, exist_ok=True)
                    for name in (
                        *(("DATA.VCR", edm.OUTPUT, writers.DEM, writers.DMO)
                          if entry[1] in ("recording", "gameplay") else ()),
                        "observed.json",
                        "actors.bin",
                        "angles.bin",
                        "level.bin",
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
                    for subdir in ("replay", "uninterrupted", "vanilla", "enhanced", "repeat",
                                   "record", "repeat/replay", "repeat/enhanced", "repeat/record"):
                        for name in ("decoded.bin", "port-trace.bin", "port-events.txt", "stdout.txt", "rules-error.txt",
                                     "actors.bin", "angles.bin", "player.bin", "observed.json", edm.OUTPUT,
                                     "commands.bin", "polls.bin", "level.bin"):
                            path = wd / subdir / name
                            if path.is_file():
                                (dest / subdir).mkdir(parents=True, exist_ok=True)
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
        "suite": args.suite,
        "fast": args.fast,
        "jobs": args.jobs,
        "with_data": args.with_data or mode != "audit",
        "selection": {g: len(v) for g, v in chosen.items()},
        "builds": {},
    }
    if mode in ("ports", "capture") and ("blood" in chosen or "notblood" in chosen):
        meta["blood_port"] = (args.blood_port if "blood" in chosen and "notblood" in chosen else
                              "notblood" if "notblood" in chosen else "nblood")
    if mode == "capture":
        meta["baseline"] = trace.revision()
        meta["capture_ids"] = sorted(key for items in chosen.values() for key in items)
    totals = {"dos": Counter(), "enhanced": Counter()}
    observations = Counter()
    states = Counter()

    def record(writer, row):
        key, status, count, *_ = row
        which = suites.suite(key.split("/")[1])
        writer.writerow([*row, which])
        states[status] += 1
        totals[which][status] += 1
        observations[which] += count

    last_progress = time.monotonic()
    label = {"ports": "FBuild (fast-forward)", "audit": "Offline audit", "dos": "DOS reference",
             "capture": "Enhanced capture (two fast-forward runs per case)"}[mode]
    if mode == "ports" and args.blood_port == "notblood":
        label = "FBuild NotBlood (fast-forward)"
    print(f"{label}, {total} checks. Results: {report}", flush=True)
    with (report / "results.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["test", "status", "observations", "seconds", "details", "suite"])
        for g, items in chosen.items():
            subtotals = Counter()
            with tempfile.TemporaryDirectory(prefix=g + "-", dir=BASE) as tmp:
                work = Path(tmp)
                stage = work / "stage"
                if meta["with_data"]:
                    target = "scripted" if g in scripted.GAMES else "ports" if args.fast else mode
                    try:
                        if mode != "audit" and target not in meta["builds"]:
                            meta["builds"][target] = build.verify(target)
                        setup(g, mode, stage)
                    except Exception as exc:
                        print(f"{g} unavailable: {exc}", flush=True)
                        with (report / "errors.log").open("a", encoding="utf-8") as log:
                            log.write(g + "\n" + traceback.format_exc() + "\n")
                        for key in items:
                            record(writer, [key, "blocked", 0, 0, str(exc)])
                        continue
                with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
                    jobs = [pool.submit(run_one, args, e, stage, work, report) for e in items.values()]
                    for i, job in enumerate(concurrent.futures.as_completed(jobs), 1):
                        row = job.result()
                        record(writer, row)
                        stream.flush()
                        subtotals[row[1]] += 1
                        if row[1] == "error" and subtotals["error"] <= 3:
                            print(row[0], row[-1], flush=True)
                        if i % 50 == 0 or i == len(items) or time.monotonic() - last_progress >= 30:
                            print(g, i, "/", len(items), dict(subtotals), flush=True)
                            last_progress = time.monotonic()
    meta["suites"] = {s: dict(status=dict(results), observations=observations[s])
                      for s, results in totals.items() if results}
    count = sum(observations.values())
    meta.update(status=dict(states), observations=count)
    for s, results in meta["suites"].items():
        print(s, results["status"], "observations", results["observations"], flush=True)
    (report / "summary.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("Total", sum(states.values()), dict(states), "observations", count, flush=True)
    if states["blocked"] or states["error"] or sum(states.values()) != total:
        return 2
    if mode == "capture":
        return int(states["captured"] != total)
    return int(states["pass"] + states["checked"] != total)


def main():
    args, chosen = arguments()
    if args.list:
        for items in chosen.values():
            for key in items:
                print(key)
        return 0
    if not args.worker:
        try:
            frozen.verify()
            if args.mode == "audit":
                import worldtour
                worldtour.audit_fixtures(worldtour.CASES)
            if args.mode == "audit" and "gameplay" in args.sets:
                recipes = suites.recipes()
                edm.inventory(recipes)
                retired = trace.references().keys() - recipes.keys()
                if retired:
                    raise ValueError(f"Unknown enhanced references: {sorted(retired)}")
        except (OSError, ValueError) as exc:
            print(exc, file=sys.stderr)
            return 2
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
    prefix = "notblood" if args.mode == "ports" and args.blood_port == "notblood" else args.mode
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
