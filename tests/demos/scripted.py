"""Frame-synchronized DOS keyboard replays. These games have no FBuild comparison yet."""

import csv
import json
import shutil
import struct

from kit import BASE, EXPECTED, FIXTURES, sha, sha_file
from live import environment, launch, link_or_copy, stage_files
from reference import require
from scenarios.keys import cases, plan
from scenarios.room import X, Y, box, far, near

GAMES = ("wh1", "wh2", "tw")
SPEEDS = (13400, 21300, 26800)


def entries():
    with (EXPECTED / "scripted.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    expected = {(g, s, c) for g in GAMES for s in (*cases, "level") for c in SPEEDS}
    require(
        len(rows) == len(expected)
        and {(r["game"], r["scenario"], int(r["cycles"])) for r in rows} == expected,
        "Incomplete keyboard replay matrix",
    )
    for row in rows:
        yield row["game"], "scripted", row["scenario"] + "/" + row["cycles"], row


def stage(g, folder):
    data = json.loads((EXPECTED / "scripted-files.json").read_text())[g]
    stage_files(g, folder, data)


def room_file(g):
    return FIXTURES / "scripted" / g / "ROOM.MAP"


def audit(row):
    g, case, cycles = row["game"], row["scenario"], int(row["cycles"])
    path = FIXTURES / "scripted" / g / "plans.json"
    cfg = json.loads(path.read_text(encoding="utf-8"))[f"{case}/{cycles}"]
    require(
        json.dumps(cfg, sort_keys=True) == json.dumps(plan(g, case, cycles), sort_keys=True),
        "Keyboard fixture differs from generator",
    )
    expected = {k: cfg[k] for k in ("keys", "watches", "room", "cycles")}
    expected["frames"] = cfg["n"]
    require(
        sha(json.dumps(expected, sort_keys=True).encode()) == row["keys_sha256"], "Keyboard plan changed"
    )
    require(cfg["n"] == int(row["frames"]) and cycles in SPEEDS, "Invalid profile")
    require(all(0 <= a < b <= cfg["n"] for a, b, _ in cfg["keys"]), "Input outside recording")
    if cfg["room"]:
        room = room_file(g).read_bytes()
        require(room == box(g) and sha(room) == row["map_sha256"], "Room changed")
    else:
        files = json.loads((EXPECTED / "scripted-files.json").read_text())[g]
        require(files[map_name(g)] == row["map_sha256"], "Wrong opening map")
    for k in ("state_sha256", "frame_checksums_sha256", "timing_sha256", "map_sha256", "keys_sha256"):
        require(len(bytes.fromhex(row[k])) == 32, k)
    if g == "tw":
        require(
            int(row["native_rows"]) > 50 and len(bytes.fromhex(row["native_sha256"])) == 32,
            "Missing TekWar log",
        )
    return cfg


def map_name(g):
    return "SUBWAY0.MAP" if g == "tw" else "LEVEL1.MAP"


ground = {"wh1": -12288, "wh2": -16384, "tw": -8704}


def readtrace(wd):
    with (wd / "watch.csv").open() as f:
        reader = csv.reader(f)
        header = next(reader)
        data = [tuple(map(int, r)) for r in reader]
    assert len(set(header)) == len(header)
    assert all(len(s) == len(header) and i == s[0] for i, s in enumerate(data))
    return data


def tek(wd):
    # DEBUG uses buffered output. Ignore the incomplete final line in a bounded test.
    lines = (wd / "guest/DEBUG.000").read_text().splitlines(keepends=True)
    r = []
    assert "HEALTH RSEED" in lines[0]
    for s in lines[2:]:
        if not s.endswith("\n"):
            continue
        fields = s.split()
        if len(fields) != 10 or fields[0] != "0":
            continue
        fields[3] = int(fields[3], 16)
        record = list(map(int, fields))
        assert record[1] == 3 * len(r)
        r.append(record)
    assert len(r) > 50
    return r


def runcheck(g, case, trace, tw):
    z0 = ground[g]
    point = (X, Y, z0)
    seq = [s[1:4] for s in trace]
    assert seq[:20] == [point] * 20, ("spawn", seq[0])
    assert all(v[1] == Y for v in seq)
    steps = [p[0] for p in seq]
    heights = [p[2] for p in seq]
    if g != "tw":
        assert all(f[4] == 0 and f[8] == 0 and f[9] == f[10] == 100 for f in trace)
    else:
        assert all(v[8] == 1000 for v in tw)
    final = point
    if case == "walls":
        east, west = far - 129, near + 129
        final = (west, Y, z0)
        assert max(steps) == east and min(steps) == west
        assert steps.index(east) < steps.index(west) and steps.count(east) >= 10
        assert len(set(heights)) == 1
        if tw:
            assert min(s[5] for s in tw) == west and max(s[5] for s in tw) == east
    else:
        assert len(set(steps)) == 1
        if case == "idle":
            assert all(p == point for p in seq)
        elif case == "jump":
            assert min(heights) < z0 - 3000
            assert next(h for h in heights if h != z0) < z0
            if tw:
                assert any(v[3] & 1 for v in tw) and min(v[7] for v in tw) == -13939
        elif case == "crouch":
            assert max(heights) > z0 + 3000
            assert next(h for h in heights if h != z0) > z0
            if tw:
                assert any(v[3] & 2 for v in tw) and max(v[7] for v in tw) == -2302
        else:
            raise ValueError(case)
    assert seq[-24:] == [final] * 24, ("end", final, seq[-1])


def verify(row, cfg, wd):
    g, case = row["game"], row["scenario"]
    with (wd / "timing.csv").open() as stream:
        timing = list(csv.DictReader(stream))
    require(
        len(timing) == cfg["n"]
        and all(
            (int(v["frame"]), int(v["cycles"]), v["skipped"], v["auto"]) == (j, cfg["cycles"], "0", "0")
            for j, v in enumerate(timing)
        ),
        "Emulator timing drift",
    )
    with (wd / "frames.csv").open() as stream:
        frames = list(csv.DictReader(stream))
    require(
        len(frames) == cfg["n"]
        and all(int(v["frame"]) == j and len(v["crc"]) == 8 for j, v in enumerate(frames)),
        "Video samples lost",
    )
    data = readtrace(wd)
    require(len(data) == cfg["n"], "State samples lost")
    t = 700 if g == "tw" else 1870
    start = int(row["start_x"]), int(row["start_y"])
    require(data[t - 15][1:3] == start, "Unexpected starting point")
    with (wd / "hits.csv").open() as stream:
        require(
            any((int(v["x"]), int(v["y"])) == start for v in csv.DictReader(stream)), "Spawn not found"
        )
    native = []
    if g == "tw":
        native = tek(wd)
        require(
            len(native) == int(row["native_rows"])
            and tuple(native[0][5:7]) == start
            and native[0][9] == 17,
            "Incorrect TekWar starting state or log length",
        )
        require(sha_file(wd / "guest/DEBUG.000") == row["native_sha256"], "TekWar DEBUG output changed")
    if cfg["room"]:
        if native:
            require(native[0][7] == -10752, "Unexpected TekWar starting height")
        runcheck(g, case, data[t - 30 :], native)
    else:
        require(
            data[-1][1:3] != start and len({v[1:3] for v in data[t:]}) >= 5,
            "Opening map movement missing",
        )
        if native:
            require(
                tuple(native[-1][5:7]) != start
                and native[-1][4] != native[0][4]
                and len({v[9] for v in native}) > 10,
                "TekWar turn or random state missing",
            )
        else:
            require(data[-1][4] != data[t - 15][4], "Turn missing")
    require(
        data[-1][1:4] == tuple(int(row[c]) for c in ("end_x", "end_y", "end_z")), "Final position changed"
    )
    for file, key in (
        ("watch.csv", "state"),
        ("frames.csv", "frame_checksums"),
        ("timing.csv", "timing"),
    ):
        require(sha_file(wd / file) == row[key + "_sha256"], file + " differs from DOS reference")
    return len(data)


def replay(row, stage, wd):
    g = row["game"]
    cfg = audit(row)
    guest = wd / "guest"
    guest.mkdir()
    name = map_name(g)
    for path in stage.iterdir():
        if cfg["room"] and path.name == name:
            continue
        dest = guest / path.name
        if path.suffix.lower() in (".art", ".iso", ".map", ".smk", ".386") or path.name in (
            "SONGS",
            "TEKDEM.DAT",
            "JOESND",
            "F_SONGS",
            "W_SONGS",
            "SOUNDS",
        ):
            link_or_copy(path, dest)
        else:
            shutil.copyfile(path, dest)
    if cfg["room"]:
        shutil.copyfile(room_file(g), guest / name)
    require(sha_file(guest / name) == row["map_sha256"], "Wrong map")
    version, x, y = struct.unpack_from("<iii", (guest / name).read_bytes())
    require(
        (version, x, y) == (7 if g == "wh2" else 6, int(row["start_x"]), int(row["start_y"])),
        "Map header",
    )
    boot = guest / ("PLAY.BAT" if g == "tw" else "START.BAT")
    program = {"wh1": "WH.EXE", "wh2": "WH2.EXE", "tw": "TEKWAR.EXE SUBWAY0.MAP DEBUG"}[g]
    boot.write_text("@echo off\n" + program + "\npause\n", encoding="ascii")
    lines = [f"coord {x} {y}", f"seek {(700 if g == 'tw' else 1870) - 55}"]
    lines += [f"key {a} {b} {k}" for a, b, k in cfg["keys"]]
    lines += [f"watch {v:x}" for v in cfg["watches"]]
    (wd / "probe.txt").write_text("\n".join(lines) + "\n", encoding="ascii")
    args = [BASE / "scripted/clockhead.exe", boot, str(cfg["n"])]
    launch(wd, args, environment(DOS_CYCLES=cfg["cycles"], DOS_CPU="dynamic"), timeout=180)
    return verify(row, cfg, wd)
