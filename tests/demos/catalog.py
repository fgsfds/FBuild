"""Stable IDs, generated native demos and DOS-verified expectations."""

import json
import re
from functools import lru_cache

import blood
import blood_actions
import controls
import recording
from cli import suite
from formats import DUKE, PS, RA, RR
from kit import EXPECTED, FIXTURES, asset, sha
from reference import expected_ticks, packets, require
from sequences import parts, playlist
from verify import comparisons

# Number of authored scenarios and distinct retail recordings per release.
COUNTS = {
    "duke": (275, 3), "rr": (231, 3), "ra": (289, 2), "ps": (184, 1),
    "nam": (280, 0), "ww2gi": (275, 0), "vaca": (269, 1), "nwinter": (289, 3),
}

REPORTS = {
    PS: {"965-turn"},
    DUKE: {"678-e2l2", "678-e2l3", "986-e1l4", "986-e3l9", "986-e4l3", "986-e4l10"},
}


@lru_cache(maxsize=None)
def authored(g):
    cases = list(suite(games=[g]))
    table = {q.name: q for q in cases}
    require(len(cases) == len(table) == COUNTS[g][0], (g, "unexpected number of scenarios"))
    return table


@lru_cache(maxsize=None)
def baselines(g):
    with (EXPECTED / (g + ".jsonl")).open(encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    rows.extend(json.loads((EXPECTED / "combined.json").read_text(encoding="utf-8"))[g].values())
    table = {r["id"]: r for r in rows}
    expected = set(authored(g)) | {f"demo{i + 1}" for i in range(COUNTS[g][1])}
    expected |= REPORTS.get(g, set())
    require(len(rows) == len(table) and set(table) == expected, (g, "missing or duplicate DOS reference"))
    return table


def entries(g):
    """Original recordings only. Port-specific checks live in suites.py."""
    if g == "blood":
        tests = list(blood.entries())
        require(
            len(tests) == 222 and sum(e[1] == "sequences" for e in tests) == 15, "Incomplete Blood suite"
        )
        yield from tests
        yield from blood_actions.entries()
        yield from blood.reported()
        return
    for name, row in baselines(g).items():
        kind = "custom" if name in authored(g) else "retail"
        if name in REPORTS.get(g, ()):
            kind = "reported"
        elif kind == "custom":
            if g == RA and name.startswith(("bike-slot-", "boat-slot-")):
                row = dict(row, issue=372)
            elif authored(g)[name].shortcuts:
                row = dict(row, issue=1018)
        yield g, kind, name, row
    rows = [r for r in json.loads((EXPECTED / "sequences.json").read_text()) if r["game"] == g]
    require(sorted(r["sequence"] for r in rows) == ["loop", "next"], (g, "missing sequences"))
    for row in rows:
        yield g, "sequences", row["sequence"], row


def stock_map(entry):
    """Select the DOS sampling layout for a full level instead of a small test room."""
    g, kind, name, _ = entry
    return kind in ("retail", "reported") or (kind == "custom" and authored(g)[name].room is None)


def dos_case(entry):
    g, kind, name, _ = entry
    # The first (and fourth) DMO in a "next" playlist is the normal exit.
    # Keep its additional level address in the same DOS trace throughout.
    if kind == "sequences" and g != PS and name == "next":
        return authored(g)["exit"]
    return authored(g).get(name)


def demo_name(g):
    return "DATA.VCR" if g == PS else "TEST.DMO"


def fixture_dir(g, kind, name):
    return FIXTURES / ("cases" if kind == "custom" else kind) / g / name


def checked_files(directory, generated):
    """Use the recorded bytes for playback and check them against the scenario source."""
    result = {}
    for filename, blob in generated.items():
        path = directory / filename
        actual = path.read_bytes()
        require(actual == blob, (path, "fixture differs from generator"))
        result[filename] = actual
    return result


def native_files(entry, installed=True, *, regenerate=False):
    g, kind, name, expected = entry
    if kind == "sequences":
        first, files, args, n = playlist(g, name)
        if g == PS and name == "next":
            files["DATA.VCR"] = first
        require({k: sha(v) for k, v in files.items()} == expected["files"], (g, name, "playlist files"))
        if not regenerate:
            files = checked_files(fixture_dir(g, kind, name), files)
            if g == PS:
                first = files["DATA.VCR" if name == "next" else "DEMO.VCR"]
            else:
                first = files["DEMO1.DMO"]
        return first, files
    if kind == "custom":
        q = authored(g)[name]
        dem, maps = q.files()
        if not regenerate:
            maps = checked_files(fixture_dir(g, kind, name), {demo_name(g): dem, **maps})
            dem = maps.pop(demo_name(g))
        require({k: sha(v) for k, v in maps.items()} == expected["maps"], (g, name, "test map"))
        spec = json.dumps(q.src(), separators=(",", ":")).encode()
        require(sha(spec) == expected["spec_sha256"], (g, name, "scenario definition"))
        require(list(q.goals) == list(expected["observed"]), (g, name, "assertions"))
        frames = expected.get("frames")
        require(q.render == ("frames" in expected), (g, name, "unexpected or missing frame schedule"))
        if q.render:
            require(g == RR and frames and frames[0][0] == 0, (g, name, "initial frame"))
            previous = -1
            for tick, ratio in frames:
                require(previous < tick < expected["ticks"] and ratio in range(0, 65537, 16384),
                        (name, "DOS frame clock", tick, ratio))
                previous = tick
    elif kind == "reported":
        # Keep each issue attachment next to its own map overrides. The two
        # Final Confrontation demos use stock level names for different maps.
        directory = fixture_dir(g, kind, name)
        filename = expected["filename"]
        require(
            {p.name for p in directory.iterdir()} == {filename, *expected["maps"]},
            (name, "attachment files"),
        )
        dem = (directory / filename).read_bytes()
        maps = {k: (directory / k).read_bytes() for k in expected["maps"]}
        require({k: sha(v) for k, v in maps.items()} == expected["maps"], (name, "attachment map"))
        if g == PS:
            require(
                expected["issue"] == 965 and dem == recording.turn_demo() and not maps,
                (name, "turn recording"),
            )
        else:
            require(len(dem) >= 12, (name, "truncated Atomic header"))
            episode, level = dem[5] + 1, dem[6] + 1
            require(
                g == DUKE
                and dem[4] == 117
                and int.from_bytes(dem[10:12], "little") == expected["players"] == 1
                and (episode, level) == (expected["episode"], expected["level"])
                and name == f"{expected['issue']}-e{episode}l{level}",
                (name, "Atomic demo header"),
            )
            require(
                set(maps) == ({f"E{episode}L{level}.MAP"} if expected["issue"] == 678 else set()),
                (name, "map override"),
            )
    elif installed:
        dem = asset(g, "DEMO.VCR" if g == PS else name.upper() + ".DMO")
        maps = {}
    else:
        return None, {}
    require(sha(dem) == expected["demo_sha256"], (g, name, "recording changed"))
    require(
        packets(g, dem) == expected["packets"]
        and sum(1 for _ in expected_ticks(g, dem)) == expected["ticks"],
        (g, name, "packet/tick count"),
    )
    return dem, maps


def audit(entry, *, installed=False):
    g, kind, name, row = entry
    if kind == "recording":
        return recording.audit(entry)
    if kind == "controls":
        return controls.audit(entry)
    if g == "blood":
        blood.levels()
        blood.playback_files(name, kind, row)
        for key in (
            ("trace_sha256", "player_sha256") if kind in ("blood", "reported") else ("trace_sha256",)
        ):
            require(re.fullmatch("[0-9a-f]{64}", row[key]), "Blood checksum")
        return
    native_files(entry, installed=installed)
    if kind == "sequences":
        ordered = parts(g, name)
        count = 2 if g == PS else 4
        names = [ordered[i % len(ordered)].name for i in range(count)]
        require(names == row["steps"], (g, name, "sequence order"))
        require(
            sum(baselines(g)[n]["ticks"] for n in names) == row["verified_ticks"], "playlist duration"
        )
        for n in set(names):
            require(len(bytes.fromhex(baselines(g)[n]["sequence_sha256"])) == 32, "sequence hash")
        return
    require(row["ticks"] > 0 and row["packets"] > 0 and row["players"] in (1, 2), name)
    hashes = [row["demo_sha256"], row["ticks_sha256"], *row["full"], *row["prefix"]]
    if kind == "custom":
        hashes.append(row["world_sha256"])
        for clause, observed in row["observed"].items():
            op, value = re.search(r"(>=|<=|!=|=|>|<)(-?\d+)$", clause).groups()
            require(comparisons[op](observed, int(value)), (name, "invalid DOS expectation", clause))
    require(all(re.fullmatch("[0-9a-f]{64}", s) for s in hashes), (g, name, "missing reference"))
