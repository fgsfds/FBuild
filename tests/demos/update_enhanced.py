"""Review a complete capture. Only --apply writes enhanced/expected.json."""

import argparse
import csv
import os
import tempfile
from pathlib import Path

import build
import frozen
import suites
from enhanced import cases, trace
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
    updates = {}
    for result in results:
        key = result["test"]
        first, second = trace.decode((folder / key / "candidate.json").read_bytes())
        trace.validate(first)
        trace.validate(second)
        require(first == second and first["ticks"] == int(result["observations"]),
                (key, "Repeated captures differ or have the wrong length"))
        require(first["inputs"] == cases.inputs(recipes[key])[2], (key, "Recipe changed since capture"))
        updates[key] = first
    return meta["baseline"], updates


def replace(previous, content):
    # The destination is deliberately fixed. No option can redirect this
    # writer to a DOS fixture, an original observation or a lock file.
    dest = trace.EXPECTED
    pending = None
    try:
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as out:
            pending = Path(out.name)
            out.write(content)
        require(previous == trace.revision(), "Another update changed the baseline")
        os.replace(pending, dest)
        trace.references.cache_clear()
    finally:
        if pending:
            pending.unlink(missing_ok=True)


def update(name, apply=False):
    frozen.verify()
    previous, updates = read_capture(report_folder(name))
    current = trace.parse(trace.EXPECTED.read_bytes()) if previous else {}
    changes = {k: r for k, r in updates.items() if current.get(k) != r}
    for key in sorted(changes):
        row = changes[key]
        if key in current:
            diff = [field for field in ("inputs", "ticks", "state", "rng", "blocks") if current[key][field] != row[field]]
            reason = ", ".join(diff)
            print(f"{key}  {reason}  {trace.compare(current[key], row)[2]}")
        else:
            print(f"{key}  new  {row['ticks']} updates")
    content = trace.encode({**current, **changes})
    trace.parse(content)
    if changes and apply:
        replace(previous, content)
    print(f"{len(changes)} changed out of {len(updates)} captured. " +
          ("Updated enhanced/expected.json." if apply and changes else "No files changed."))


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
