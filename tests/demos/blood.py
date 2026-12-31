"""NotBlood validation inputs, DOS aliases, playback groups and state checks."""

import csv
import json
import re
import struct
from functools import lru_cache

import blood_964
import blood_actions
from kit import EXPECTED, FIXTURES, asset, ile, sha
from reference import require

INPUTS = FIXTURES / "blood"


@lru_cache(maxsize=144)
def recording(name):
    if name == blood_964.DEMO:
        return blood_964.recording()
    if name in (*blood_actions.NEW, blood_actions.NO_AIM):
        return blood_actions.recording(name)
    return (INPUTS / name).read_bytes()


def reference(name):
    if name in (*blood_actions.NEW, blood_actions.NO_AIM):
        return blood_actions.manifest()["demos"][name]
    return blood_964.reference() if name == blood_964.DEMO else manifest()[name]


@lru_cache(maxsize=1)
def levels():
    digests = json.loads((EXPECTED / "blood-levels.json").read_text(encoding="utf-8"))
    names = ["TESTE1M4.MAP", *(f"TESTE2M{i}.MAP" for i in range(2, 23))]
    require(set(digests) == {"TEST.INI", *names}, "Missing Blood level or INI")
    files = {}
    for name, digest in digests.items():
        blob = (INPUTS / name).read_bytes()
        require(sha(blob) == digest, (name, "wrong Blood validation data"))
        files[name] = blob
    return files.pop("TEST.INI"), files


def stage(folder, dos):
    """Use the same validation levels for both engines, with private DOS aliases."""
    ini, maps = levels()
    for name, data in maps.items():
        stem = name[:-4]
        if dos:
            # Only the temporary DOS copy needs the 8.3 alias.
            alias = "T" + stem[4:]
            ini = re.sub(rb"\b" + stem.encode() + rb"\b", alias.encode(), ini, flags=re.I)
        else:
            alias = stem
        (folder / (alias + ".MAP")).write_bytes(data)
    (folder / "BLOOD.INI").write_bytes(ini)
    if not dos:
        return
    cfg = asset("blood", "DEFAULT.CFG").decode("latin1").replace("\r", "")
    for k, v in [
        ("ScreenMode", 0),
        ("ScreenWidth", 320),
        ("ScreenHeight", 200),
        ("FXDevice", -1),
        ("MusicDevice", -1),
    ]:
        cfg = re.sub("(?m)^" + k + r" = .*", k + " = " + str(v), cfg)
    (folder / "BLOOD.CFG").write_text(cfg, encoding="latin1")


def shortmap(blob):
    b = bytearray(blob)
    m = b[48:64].split(b"\0")[0]
    if m.lower().startswith(b"test"):
        b[48 : 48 + len(m)] = b"t" + m[4:] + b"\0" * 3
    return bytes(b)


@lru_cache(maxsize=1)
def manifest():
    with (EXPECTED / "blood-expected.csv").open(newline="") as f:
        return {r["demo"]: r for r in csv.DictReader(f)}


def playlist_manifest():
    with (EXPECTED / "blood-pairs.csv").open(newline="") as f:
        return list(csv.DictReader(f))


def batches():
    """The 'end' index is exclusive, like a Python slice."""
    with (EXPECTED / "blood-batches.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    cursor = 0
    for row in rows:
        first, end = int(row["first"]), int(row["end"])
        if first != cursor or not 1 <= end - first <= 5 or int(row["demos"]) != end - first:
            raise ValueError(("Invalid batch boundary", first, end))
        cursor = end
    if cursor != 144:
        raise ValueError(("Incomplete set of Blood batches", cursor))
    return rows


def reported():
    yield "blood", "reported", "964-e1m1-prefix", blood_964.reference()
    # #508 supplies no recording. Request the same demo with and without
    # an attract list. With both present, DOS 1.21 plays BLOOD000 first.
    target = "TEST046.DEM"
    other = "TEST019.DEM"
    yield "blood", "reported", "explicit-playback", dict(manifest()[target], issue=508, requested=target)
    yield (
        "blood",
        "reported",
        "attract-priority",
        dict(manifest()[other], issue=508, requested=target, competing=other),
    )


def playback_files(label, kind, row):
    demos = names(label, kind, row)
    blobs, refs, aim = inputs(demos, row)
    if "requested" in row:
        requested = row["requested"]
        req = manifest()[requested]
        (target,), _, target_aim = inputs([requested], req)
        require(target_aim == aim, "Mismatched auto-aim profiles")
        files = {"ONE.DEM": target}
        if "competing" in row:
            require(
                row["competing"] == row["demo"] and req["inputs"] != row["inputs"],
                "Cannot distinguish explicit and automatic playback",
            )
            files["BLOOD000.DEM"] = blobs[0]
        else:
            require(requested == row["demo"], "Wrong explicit playback control")
    else:
        files = {f"BLOOD{i:03}.DEM": b for i, b in enumerate(blobs)}
    return files, refs, aim


def names(label, kind, row):
    if kind == "reported":
        return [row["demo"]]
    if kind == "blood":
        return [label]
    if kind == "sequences":
        if "steps" in row:
            require(row == blood_actions.manifest()["playlists"].get(label), "Unexpected Blood playlist")
            return row["steps"]
        if row["first"] != "TEST046.DEM":
            raise ValueError("Unexpected control demo")
        return [row["first"], row["second"]]
    if kind == "batches":
        return [f"TEST{i:03}.DEM" for i in range(int(row["first"]), int(row["end"]))]
    raise ValueError(kind)


def inputs(demos, report):
    refs = [reference(n) for n in demos]
    blobs = [recording(n) for n in demos]
    aim = int(report.get("autoaim", refs[-1]["aim"]))
    for n, record, blob in zip(demos, refs, blobs, strict=True):
        if sha(blob) != record["sha256"] or sha(shortmap(blob)) != record["dos_input_sha256"]:
            raise ValueError((n, "fixture changed"))
        if n != "TEST046.DEM" and aim != int(record["aim"]):
            raise ValueError((n, "incompatible auto-aim profile"))
        if ile(blob, 10) != int(record["inputs"]) or len(blob) < 411 + 22 * int(record["inputs"]):
            raise ValueError((n, "demo length"))
    if int(report["inputs"]) != sum(int(r["inputs"]) for r in refs):
        raise ValueError((demos, "input total"))
    return blobs, refs, aim


def entries():
    rows = manifest()
    expected = [f"TEST{i:03}.DEM" for i in range(144)]
    require(list(rows) == expected, "Blood recordings missing or out of order")
    require(
        [n for n, r in rows.items() if r["changed"] == "yes"] == ["TEST097.DEM", "TEST117.DEM"],
        "Unexpected Blood replacements",
    )
    require(
        sorted(p.name for p in INPUTS.glob("*.DEM")) == expected, "Unexpected set of Blood recordings"
    )
    for demo, row in rows.items():
        yield "blood", "blood", demo, row
    for row in playlist_manifest():
        yield "blood", "sequences", row["first"] + "+" + row["second"], row
    for row in batches():
        first, last = int(row["first"]), int(row["end"]) - 1
        yield "blood", "batches", f"TEST{first:03}-TEST{last:03}", row


def without_seed(raw):
    """Digest the input counter, player health and position independently of the RNG."""
    data = bytearray(raw)
    require(len(data) % 28 == 0, "Misaligned Blood trace")
    for i in range(8, 12):
        data[i::28] = bytes(len(data) // 28)
    return sha(data)


class Difference(ValueError):
    def __init__(self, status, details):
        super().__init__(details)
        self.status = status


def compare_trace(raw, demos, row):
    """Each sample is captured before the Blood update, including the last input."""
    pos = 0
    issues = {}
    for ordinal, demo in enumerate(demos):
        ref = reference(demo)
        count = int(ref["inputs"])
        size = 28 * count
        chunk = bytearray(raw[pos : pos + size])
        require(len(chunk) == size, (demo, "truncated"))
        # The per-demo reference was recorded as the first in its process.
        require(chunk[::28] == bytes([ordinal]) * count, (demo, "wrong recording order"))
        chunk[::28] = bytes(count)
        if sha(chunk) != ref["trace_sha256"]:
            issues[demo] = "rng" if without_seed(chunk) == ref["player_sha256"] else "state"
            pos += size
            continue
        end = struct.unpack_from("<IIIiiii", chunk, size - 28)
        expected = (0, count, int(ref["seed"], 16), *(int(ref[k]) for k in ("hp", "x", "y", "z")))
        require(end == expected, (demo, "unexpected end state", end, expected))
        pos += size
    require(pos == len(raw), "Blood group length")
    if issues:
        raise Difference("state" if "state" in issues.values() else "rng", str(issues))
    require(sha(raw) == row["trace_sha256"], "Blood group trace mismatch")
    return pos // 28
