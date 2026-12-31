"""Versioned per-tick signatures for enhanced play. Never use them as DOS results."""

import hashlib
import json
import re
import struct
from functools import lru_cache
from pathlib import Path

from kit import sha
from reference import require

EXPECTED = Path(__file__).with_name("expected.json")
BLOCK = 128
VERSION = 1


def measure(identity, samples):
    """Keep state and RNG independent. A changed block locates the first affected interval."""
    state, rng = hashlib.sha256(), hashlib.sha256()
    blocks, window = [], hashlib.sha256()
    count = 0
    for count, (data, seed) in enumerate(samples, 1):
        b = struct.pack("<I", seed & 0xffffffff)
        state.update(data)
        rng.update(b)
        window.update(data)
        window.update(b)
        if count % BLOCK == 0:
            blocks.append(window.hexdigest()[:24])
            window = hashlib.sha256()
    require(count > 0, "No enhanced gameplay samples")
    if count % BLOCK:
        blocks.append(window.hexdigest()[:24])
    return dict(inputs=identity, ticks=count, state=state.hexdigest(), rng=rng.hexdigest(), blocks=blocks)


def validate(row):
    require(isinstance(row, dict) and set(row) - {"edm"} == {"inputs", "ticks", "state", "rng", "blocks"},
            "Unexpected enhanced fields")
    require(all(isinstance(row[k], str) and re.fullmatch("[0-9a-f]{64}", row[k])
                for k in ("inputs", "state", "rng", "edm") if k in row),
            "Invalid enhanced digest")
    require(type(row["ticks"]) is int and row["ticks"] > 0 and isinstance(row["blocks"], list)
            and len(row["blocks"]) == (row["ticks"] + BLOCK - 1)//BLOCK
            and all(isinstance(b, str) and re.fullmatch("[0-9a-f]{24}", b) for b in row["blocks"]),
            "Invalid trace length or blocks")


def decode(data):
    def unique(items):
        obj = dict(items)
        require(len(obj) == len(items), "Duplicate enhanced reference")
        return obj

    return json.loads(data, object_pairs_hook=unique)


def parse(data):
    obj = decode(data)
    require(isinstance(obj, dict) and set(obj) == {"version", "cases"}
            and type(obj["version"]) is int and obj["version"] == VERSION, "Enhanced reference version")
    require(isinstance(obj["cases"], dict), "Enhanced cases must be an object")
    for key, row in obj["cases"].items():
        require(re.fullmatch(r"[a-z0-9]+/gameplay/[a-z0-9-]+", key), ("Unexpected case", key))
        validate(row)
    return obj["cases"]


def encode(rows):
    return (json.dumps(dict(version=VERSION, cases=rows), indent=2, sort_keys=True) + "\n").encode()


@lru_cache(maxsize=1)
def references():
    return parse(EXPECTED.read_bytes()) if EXPECTED.exists() else {}


def revision():
    return sha(EXPECTED.read_bytes()) if EXPECTED.exists() else None


def compare(wanted, actual):
    if wanted == actual:
        return "pass", actual["ticks"], ""
    if wanted is None:
        return "missing", actual["ticks"], "No enhanced reference. Capture this new case."
    for key, status in (("inputs", "input"), ("ticks", "length")):
        if wanted[key] != actual[key]:
            return status, actual["ticks"], f"{key} changed from {wanted[key]} to {actual[key]}"
    if wanted.get("edm") != actual.get("edm"):
        return "edm", actual["ticks"], "Native EDM bytes changed"
    changed = [k for k in ("state", "rng") if wanted[k] != actual[k]]
    block = next((i for i, (a, b) in enumerate(zip(wanted["blocks"], actual["blocks"])) if a != b), None)
    where = (f" at ticks {block*BLOCK+1}..{min((block+1)*BLOCK, actual['ticks'])}" if block is not None else "")
    return ("rng" if changed == ["rng"] else "state", actual["ticks"],
            "Enhanced " + (" and ".join(changed) or "block index") + " changed" + where)
