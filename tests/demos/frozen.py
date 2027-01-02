"""Read-only checks on the frozen DOS and Gearbox World Tour suites."""

import hashlib
import json
from collections import defaultdict
from pathlib import Path

from kit import PACKAGE, sha_file
from reference import require


def inventory(root):
    # Lock both paths and bytes, including files not exercised by a filtered
    # run. Group small generated rooms by game to keep the lock easy to review.
    groups = defaultdict(list)
    for directory in ("fixtures", "expected"):
        for p in (root / directory).rglob("*"):
            if not p.is_file():
                continue
            rel = p.relative_to(root)
            group = rel if directory == "expected" else rel.parent
            if len(group.parts) > 3:
                group = Path(*group.parts[:3])
            groups[group.as_posix()].append((rel.as_posix(), sha_file(p)))
    return {name: {"files": len(files), "sha256": hashlib.sha256(
        json.dumps(sorted(files), separators=(",", ":")).encode()).hexdigest()}
        for name, files in sorted(groups.items())}


def verify_dos(root=PACKAGE):
    locked = json.loads((root / "dos.lock.json").read_text(encoding="utf-8"))
    actual = inventory(root)
    changed = sorted(k for k in locked.keys() | actual.keys() if locked.get(k) != actual.get(k))
    require(locked and not changed, "Frozen DOS data differs in " + ", ".join(changed)
            + ". Restore the original files. Enhanced captures cannot replace DOS data.")


def verify_worldtour(root=PACKAGE):
    # World Tour has no DOS demo format. Its original, Gearbox-verified EDMs
    # and per-room observations are immutable, including during filtered runs.
    locked = json.loads((root / "worldtour.lock.json").read_text(encoding="utf-8"))
    folder = root / "worldtour"
    actual = {p.relative_to(folder).as_posix(): sha_file(p) for p in folder.rglob("*") if p.is_file()}
    changed = sorted(k for k in locked.keys() | actual.keys() if locked.get(k) != actual.get(k))
    require({"gearbox.json", "gearbox-inputs.json"} <= locked.keys()
            and any(k.endswith(".edm") for k in locked) and not changed,
            "Frozen World Tour data differs in " + ", ".join(changed)
            + ". Restore the original EDMs and Gearbox references. Do not recapture them.")


def verify(root=PACKAGE):
    verify_dos(root)
    verify_worldtour(root)
