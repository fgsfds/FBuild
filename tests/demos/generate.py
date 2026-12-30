"""Regenerate authored fixtures in a separate directory for byte-by-byte inspection."""

import argparse
import json
import re
from pathlib import Path

import blood_actions
import catalog
import scripted
from kit import BASE, FIXTURES
from scenarios.keys import plan
from scenarios.room import box

GAMES = (*catalog.COUNTS, "blood", *scripted.GAMES)


def generated_files(games, pattern):
    for game in games:
        if game == "blood":
            for name in blood_actions.NEW:
                if pattern.search(f"blood/blood/{name}"):
                    yield Path("blood/actions") / name, blood_actions.generate(name)
            continue
        if game in scripted.GAMES:
            rows = [e for e in scripted.entries() if e[0] == game]
            if not any(pattern.search("/".join(e[:3])) for e in rows):
                continue
            # All profiles for a game live in the same file.
            plans = {name: plan(game, row["scenario"], int(row["cycles"])) for _, _, name, row in rows}
            folder = Path("scripted") / game
            yield folder / "ROOM.MAP", box(game)
            yield folder / "plans.json", (json.dumps(plans, indent=2, sort_keys=True) + "\n").encode()
            continue
        for entry in catalog.entries(game):
            _, kind, name, _ = entry
            if kind not in ("custom", "sequences") or not pattern.search("/".join(entry[:3])):
                continue
            folder = catalog.fixture_dir(game, kind, name).relative_to(FIXTURES)
            demo, files = catalog.native_files(entry, regenerate=True)
            if kind == "custom":
                files[catalog.demo_name(game)] = demo
            for filename, data in files.items():
                yield folder / filename, data


def export(root, games, pattern):
    if root.exists() or not root.resolve().is_relative_to(BASE.resolve()):
        raise ValueError("Use a new directory under tests/demos/_work")
    counts = {}
    for relative, data in generated_files(games, pattern):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(data)
        counts[path.suffix] = counts.get(path.suffix, 0) + 1
    if not counts:
        raise ValueError("No matching authored recordings")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=BASE / "regenerated", help="New directory under tests/demos/_work"
    )
    parser.add_argument("--games", nargs="+", choices=GAMES, default=GAMES)
    parser.add_argument("--match", type=re.compile, default=re.compile(".*"), help="Filter game/set/name")
    args = parser.parse_args()
    if len(set(args.games)) != len(args.games):
        parser.error("Select each game only once")
    dest = args.output.resolve()
    try:
        counts = export(dest, args.games, args.match)
    except ValueError as exc:
        parser.error(str(exc))
    print(f"Wrote {counts} to {dest}")
