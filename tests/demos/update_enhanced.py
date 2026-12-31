"""Review a complete capture. Only --apply replaces enhanced signatures and EDM files."""

import argparse
import csv
import os
import tempfile
from pathlib import Path

import build
import frozen
import suites
from enhanced import cases, edm, trace
from kit import BASE
from reference import require


def report_folder(name):
    root = (BASE / "reports").resolve()
    path = Path(name)
    folder = (root / path if path.name == str(path) else path).resolve()
    require(folder.parent == root and folder.name.startswith("capture-") and folder.is_dir(),
            "Use a capture directory from tests/demos/_work/reports")
    return folder


def read_capture(folder):
    """Validate the entire selection before considering even one change."""
    meta = trace.decode((folder / "summary.json").read_bytes())
    require(meta["mode"] == "capture" and meta["suite"] == "enhanced" and meta["fast"],
            "Expected a fast-forward enhanced capture")
    keys = meta["capture_ids"]
    recipes = suites.recipes()
    require(keys and keys == sorted(set(keys)) and set(keys) <= recipes.keys(),
            "Unknown, empty or duplicate capture selection")
    require(meta["status"] == {"captured": len(keys)}, "Capture is incomplete or failed")
    require(meta["baseline"] == trace.revision(), "Enhanced baseline changed since capture. Capture again.")
    require(meta["baseline"] is not None or set(keys) == set(recipes),
            "The initial capture must include all enhanced cases")
    require(meta["builds"]["ports"] == build.verify("ports"), "FBuild changed since capture")
    with (folder / "results.csv").open(encoding="utf-8", newline="") as f:
        results = list(csv.DictReader(f))
    require(sorted(r["test"] for r in results) == keys and
            all(r["status"] == "captured" and r["suite"] == "enhanced" for r in results),
            "Missing or unsuccessful capture results")
    updates, recordings = {}, {}
    for result in results:
        key = result["test"]
        first, second = trace.decode((folder / key / "candidate.json").read_bytes())
        trace.validate(first)
        trace.validate(second)
        require(first == second and first["ticks"] == int(result["observations"]),
                (key, "Repeated captures differ or have the wrong length"))
        entry = recipes[key]
        commands, _, identity = cases.inputs(entry)
        require(first["inputs"] == identity, (key, "Recipe changed since capture"))
        data = (folder / key / edm.OUTPUT).read_bytes()
        edm.verify(entry, commands, data, first)
        recordings[key] = data
        updates[key] = first
    return meta["baseline"], updates, recordings


def atomic_write(dest, content):
    dest.parent.mkdir(parents=True, exist_ok=True)
    pending = None
    try:
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as out:
            pending = Path(out.name)
            out.write(content)
        os.replace(pending, dest)
    finally:
        if pending:
            pending.unlink(missing_ok=True)


def replace(previous, content, recordings=None):
    # Only catalog IDs determine destinations. Never copy arbitrary files or
    # paths from a report. Roll back replaced EDMs if any later write fails.
    require(previous == trace.revision(), "Another update changed the baseline")
    saved = {}
    try:
        for key, data in (recordings or {}).items():
            dest = edm.path(key)
            saved[dest] = dest.read_bytes() if dest.exists() else None
            atomic_write(dest, data)
        require(previous == trace.revision(), "Another update changed the baseline")
        atomic_write(trace.EXPECTED, content)
        trace.references.cache_clear()
    except BaseException:
        for dest, original in saved.items():
            if original is None:
                dest.unlink(missing_ok=True)
            elif not dest.exists() or dest.read_bytes() != original:
                atomic_write(dest, original)
        raise


def update(name, apply=False):
    frozen.verify()
    previous, updates, recordings = read_capture(report_folder(name))
    current = trace.parse(trace.EXPECTED.read_bytes()) if previous else {}
    changes = {k: r for k, r in updates.items() if current.get(k) != r}
    files = {k: data for k, data in recordings.items()
             if not edm.path(k).is_file() or edm.path(k).read_bytes() != data}
    for key in sorted(set(changes) | set(files)):
        row = updates[key]
        if key in current:
            diff = [field for field in ("inputs", "edm", "ticks", "state", "rng", "blocks")
                    if current[key].get(field) != row.get(field)]
            reason = ", ".join(diff) or "Restore EDM file"
            print(f"{key}  {reason}  {trace.compare(current[key], row)[2]}")
        else:
            print(f"{key}  new  {row['ticks']} updates")
    content = trace.encode({**current, **changes})
    trace.parse(content)
    changed = len(changes.keys() | files.keys())
    if changed and apply:
        replace(previous, content, files)
    print(f"{changed} changed out of {len(updates)} captured, {len(files)} EDM files. " +
          ("Updated enhanced references." if apply and changed else "No files changed."))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", help="Directory name printed by run.py capture")
    parser.add_argument("--apply", action="store_true", help="Apply the reviewed differences")
    args = parser.parse_args()
    try:
        update(args.capture, args.apply)
    except (KeyError, OSError, TypeError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
