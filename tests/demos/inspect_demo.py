"""Inspect a saved FBuild result and any existing matching reference trace."""

import argparse
import csv
import json
from itertools import zip_longest
from pathlib import Path

import blood_actions
import catalog
import suites
from kit import BASE
from porttrace import BTICK, HEADER, STRIDE, convert, layout, segments
from reference import core, observation_keys, require
from states import Trace


def find_run(mode, provided, key, filename):
    prefixes = ("notblood-", "ports-") if mode == "notblood" else (mode + "-",)
    reports = (BASE / "reports").resolve()
    if provided is not None:
        folder = (reports / provided).resolve()
        if folder.parent != reports or not folder.name.startswith(prefixes):
            raise ValueError(f"Select a {mode} run by its directory name in tests/demos/_work/reports")
        folders = [folder]
    else:
        folders = sorted((folder for prefix in prefixes for folder in reports.glob(prefix + "*")),
                         key=lambda path: path.name.partition("-")[2], reverse=True)
    for folder in folders:
        path = folder / key
        summary = folder / "summary.json"
        if not summary.is_file():
            continue
        if mode in ("ports", "notblood"):
            meta = json.loads(summary.read_text(encoding="utf-8"))
            if not meta.get("fast"):
                continue
            if mode == "notblood":
                # Older single-port reports used blood/... for both executables.
                if meta.get("blood_port") == "notblood":
                    if not path.exists():
                        path = folder / key.removeprefix("not")
                elif not (meta.get("blood_port") == "both" and key.startswith("notblood/")):
                    continue
            elif meta.get("blood_port") == "notblood" and key.startswith("blood/"):
                continue
        if not (path / filename).is_file():
            continue
        if mode == "dos" and result(key, path)["status"] != "pass":
            continue
        print(mode, folder)
        return path
    if mode == "dos":
        if provided is None:
            return None
        raise ValueError(f"No saved DOS trace for {key} in {provided}")
    raise ValueError(f"No retained fast-forward FBuild trace for {key}. Run this case with --keep.")


def result(key, path):
    report = path.parents[key.count("/")]
    with (report / "results.csv").open(encoding="utf-8", newline="") as stream:
        return next(r for r in csv.DictReader(stream) if r["test"] == path.relative_to(report).as_posix())


def show_result(key, port):
    row = result(key, port)
    basis = {"recording": "recorder output", "controls": "FBuild control",
             "gameplay": "enhanced gameplay"}.get(key.split("/")[1], "playback against DOS")
    print(f"{key} ({basis}) {row['status']} ({row['observations']} samples)")
    if row["details"]:
        print(row["details"])


def blood_rows(path, filename, detailed=False):
    samples = (path / filename).read_bytes()
    if detailed:
        details = (path / "player.bin").read_bytes()
        require(len(details) == len(samples) // BTICK.size * blood_actions.PLAYER.size,
                "Incomplete Blood player observations")
    for i, (segment, t, seed, hp, x, y, z) in enumerate(BTICK.iter_unpack(samples)):
        fields = dict(seed=seed, hp=hp, x=x, y=y, z=z)
        if detailed:
            weapon, *ammo, target, candidates = blood_actions.PLAYER.unpack_from(
                details, i * blood_actions.PLAYER.size
            )
            fields.update(weapon=weapon, target=target, candidates=candidates)
            fields.update((f"ammo{n}", v) for n, v in enumerate(ammo))
        yield segment + 1, t, fields


def dos_rows(entry, path, detailed=False):
    g, kind, name, row = entry
    if g == "blood":
        yield from blood_rows(path, "trace.bin", detailed)
        return
    data = Trace(g, path, catalog.stock_map(entry), catalog.dos_case(entry))
    start = 0
    for j, test in enumerate(row["steps"] if kind == "sequences" else [name], 1):
        q = catalog.authored(g).get(test)
        ticks = catalog.baselines(g)[test]["ticks"]
        # Ignore the same post-EOF slack as the sequence validator.
        while start < len(data) and g != "ps" and data[start].left > 0x7FFFFFFF:
            start += 1
        keys, fields = layout(g, q)
        extra = observation_keys(q)
        for t in range(1, ticks + 1):
            sample = data[start + t - 1]
            sample.tick -= start
            sample.input -= start
            values = core(sample, extra, b"")
            if g == "ps":
                # The port exposes the third DOS random state and a post-decrement counter.
                del values[9:11]
            items = dict(zip(keys, values, strict=True))
            items["left"] = sample.left - int(g == "ps")
            yield j, t, items
        start += ticks
    require(start == len(data), "Unexpected DOS trace length")


def port_rows(entry, path, detailed=False):
    g, kind, name, row = entry
    if g == "blood":
        yield from blood_rows(path, "port-trace.bin", detailed)
        return
    names = row["steps"] if kind == "sequences" else [name]
    for j, raw in enumerate(segments((path / "port-trace.bin").read_bytes()), 1):
        keys, fields = layout(g, catalog.authored(g).get(names[j - 1]))
        for offset in range(0, len(raw), STRIDE):
            header = HEADER.unpack_from(raw, offset)
            values = convert(header, fields, raw, offset, g)
            items = {
                k: "/".join(map(str, v)) if isinstance(v, tuple) else v
                for k, v in zip(keys, values, strict=True)
            }
            items["left"] = header[13]
            yield j, header[1], items


def difference(reference, observed):
    previous = None
    for a, b in zip_longest(reference, observed):
        if a != b:
            return previous, a, b
        previous = a
    return previous, None, None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id", help="One complete native test ID from run.py --list")
    parser.add_argument(
        "--dos", type=Path, help="DOS report folder name. Default uses latest retained trace"
    )
    parser.add_argument(
        "--ports", type=Path, help="FBuild report folder name. Default uses latest retained trace"
    )
    # Older commands requested this explicitly for #372. The original DOS
    # trace is now the reference for every vanilla case.
    parser.add_argument("--raw-dos", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--blood-port", choices=("nblood", "notblood"), default="nblood")
    args = parser.parse_args()
    key = args.id
    if args.blood_port == "notblood":
        if not key.startswith(("blood/", "notblood/")):
            parser.error("Select a Blood case for NotBlood")
        if key.startswith("blood/"):
            key = "not" + key
    game = key.split("/", 1)[0]
    if game not in suites.PORTS:
        parser.error("Use a native-demo game")
    entries = {"/".join(e[:3]): e for e in suites.entries(game)}
    if key not in entries:
        parser.error("Unknown recording")
    entry = entries[key]
    mode = "notblood" if game == "notblood" else "ports"
    if suites.suite(entry[1]) == "enhanced":
        show_result(key, find_run(mode, args.ports, key, "stdout.txt"))
        return
    port = find_run(mode, args.ports, key, "port-trace.bin")
    show_result(key, port)
    entry = suites.source(entry)
    g = entry[0]
    dos = find_run("dos", args.dos, "/".join(entry[:3]), "trace.bin")
    if dos is None:
        print(
            "Only the reference digests are available for this case. A per-step comparison needs an existing trace."
        )
        return
    detailed = g == "blood" and all((p / "player.bin").is_file() for p in (dos, port))
    if g == "blood" and not detailed:
        print("At least one trace predates weapon and target sampling. Comparing the common player fields.")
    prev, a, b = difference(dos_rows(entry, dos, detailed), port_rows(entry, port, detailed))
    if prev:
        print("Last equal sample", prev[0], prev[1])
    if not a and not b:
        print("All sampled fields and lengths agree.")
        return
    if not a or not b:
        print("Earlier end in", "FBuild" if not b else "DOS", "before segment and step", (a or b)[:2])
        return
    print("First difference at segment and step", a[:2], "in DOS,", b[:2], "in FBuild")
    if a[:2] == b[:2]:
        print("field             preceding            DOS              FBuild")
        for field, value in a[2].items():
            if b[2][field] != value:
                before = prev[2].get(field, "-") if prev else "-"
                print(f"{field:<18}{str(before):<21}{str(value):<17}{b[2][field]}")


if __name__ == "__main__":
    main()
