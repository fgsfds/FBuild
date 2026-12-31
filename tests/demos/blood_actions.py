"""DOS-verified Blood weapon traces and terminal-action controls."""

import json
import re
import struct
from functools import lru_cache

from kit import EXPECTED, FIXTURES, sha
from reference import require
from scenarios.combined import BLOOD_CASES, blood_demo

FOLDER = FIXTURES / "blood" / "actions"
COMMAND = struct.Struct("<IbhbIIIBb")
PLAYER = struct.Struct("<B14i")  # weapon, ammo[12], current target, number of candidates
# Blood 1.21's player record begins at 0xFD390 relative to DOS data object 3.
WATCH = ((0xFD390 + 0xBD, 1), (0xFD390 + 0x181, 48), (0xFD390 + 0x1D6, 8))
EDGES = {
    "ONE.DEM": 1, "TWO.DEM": 2, "EDGE1023.DEM": 1023, "EDGE1024.DEM": 1024,
    "EDGE1025.DEM": 1025, "DEAD2049.DEM": 2049, "LIVE2049.DEM": 2049,
}
NEW = ("TRIGGER.DEM", "SHOT.DEM", "IDLE.DEM", "LAST046.DEM", "LAST100.DEM", *EDGES, *BLOOD_CASES)
NO_AIM = "SHOT-NOAIM"  # Repeat SHOT.DEM byte for byte under -noaim.
QUEUED = struct.Struct("<9i")  # GINPUT fields in the order written by the observer


@lru_cache(maxsize=1)
def manifest():
    data = json.loads((EXPECTED / "blood-actions.json").read_text(encoding="utf8"))
    extra = json.loads((EXPECTED / "combined.json").read_text(encoding="utf-8"))["blood"]
    require(set(extra) == set(BLOOD_CASES), "Missing combined Blood demos")
    for name in BLOOD_CASES:
        data["state"][name] = extra[name].pop("state")
        data["demos"][name] = extra[name]
    require(set(data["demos"]) == {*NEW, NO_AIM}, "Missing terminal-action control")
    required = {f"TEST{n:03}.DEM" for n in range(144)} | {"PREFIX.DEM", *NEW, NO_AIM}
    require(set(data["state"]) == required, "Missing Blood weapon reference")
    for name, checks in data["state"].items():
        require(set(checks) == {"weapon", "ammo", "target", "candidates"}
                and all(re.fullmatch("[0-9a-f]{64}", v) for v in checks.values()),
                (name, "invalid DOS player reference"))
    require(set(data["playlists"]) == {
        "first-and-last", "refill-and-restart", "death-and-restart", "trigger-reset", "aim-off-restart",
    }, "Missing Blood playlist control")
    return data


def command_edge(count, *, both_refills=False):
    """Keep the prefix identical and put distinct commands either side of each refill."""
    raw = (FOLDER.parent / "TEST118.DEM").read_bytes()
    data = bytearray(raw[:411 + count*COMMAND.size])
    # The legacy format stores signed 8-bit movement and look, and a
    # quarter-angle turn. No terminal command in this group is neutral.
    for i, cmd in (
        (1, (32, 4, -3, 2, 1, 0, 0, 0, 7)),
        (2, (32, -5, 5, -1, 2, 0, 0, 0, -7)),
        (1023, (63, 21, 77, -5, 4, 0, 8, 2, 11)),
        (1024, (31, -9, -29, 3, 0, 64, 0, 0, -9)),
        (1025, (32, 5, 9, -7, 2, 1, 0, 0, 3)),
        (2047, (32, 9, -11, 11, 0, 16, 0, 0, -1)),
        (2048, (32, -11, 7, -10, 1, 0, 0, 0, 1)),
        (2049, (32, 3, -23, -2, 8, 0, 4, 0, -11)),
    ):
        if i <= count and (count <= 2 or i > 2) and (count < 2048 or both_refills or i > 2046):
            COMMAND.pack_into(data, 411 + (i-1)*COMMAND.size, *cmd)
    struct.pack_into("<I", data, 10, count)
    return bytes(data)


def legacy_inputs(raw):
    """Decode only the declared commands. Six DOS recordings have an unused tail."""
    count, = struct.unpack_from("<I", raw, 10)
    end = 411 + count * COMMAND.size
    require(count > 0 and len(raw) >= end, "Incomplete DOS Blood command stream")
    for sync, forward, turn, strafe, buttons, keys, items, weapon, look in COMMAND.iter_unpack(
        memoryview(raw)[411:end]
    ):
        # Turn keeps quarter angles. Signed mouse look truncates toward zero.
        yield (
            sync & 63, forward * 256, turn * 16384, strafe * 256, buttons & 63,
            keys & 0x7fff, items & 15, weapon, (abs(look) // 4) * (-65536 if look < 0 else 65536),
        )


def check_queue(names, blobs, raw):
    """Verify the command actually enqueued, including the final pre-update sample."""
    expected = sum(struct.unpack_from("<I", blob, 10)[0] for blob in blobs)
    require(len(raw) == expected * QUEUED.size, ("Blood FIFO length", len(raw), expected))
    actual = QUEUED.iter_unpack(raw)
    for name, blob in zip(names, blobs, strict=True):
        for i, command in enumerate(legacy_inputs(blob), 1):
            got = next(actual)
            require(got == command, (name, "Blood FIFO command", i, got, command))


def generate(name):
    if name in BLOOD_CASES:
        return blood_demo(name)
    if name in EDGES:
        return command_edge(EDGES[name], both_refills=name == "DEAD2049.DEM")
    # The normal capture point precedes the input. The first pair holds the
    # prefix fixed and changes just the fire button, followed by eight samples
    # to allow the weapon animation to spend ammunition.
    base = "TEST118.DEM"
    if name.startswith("LAST"):
        base = "TEST" + name[4:]
    raw = (FOLDER.parent / base).read_bytes()
    idle = COMMAND.pack(32, 0, 0, 0, 0, 0, 0, 0, 0)
    if name.startswith("LAST"):
        data = bytearray(raw + idle * 2)
    else:
        data = bytearray(raw[:411 + 119*COMMAND.size] + idle*18)
        data.extend(COMMAND.pack(32, 0, 0, 0, 0 if name == "IDLE.DEM" else 4, 0, 0, 0, 0))
        if name != "TRIGGER.DEM":
            data.extend(idle * 8)
    struct.pack_into("<I", data, 10, (len(data) - 411) // COMMAND.size)
    return bytes(data)


def recording(name):
    if name == NO_AIM:
        name = "SHOT.DEM"
    raw = (FOLDER / name).read_bytes()
    require(raw == generate(name), (name, "unexpected terminal control"))
    return raw


def entries():
    for name, row in manifest()["demos"].items():
        yield "blood", "blood", name, row
    for name, row in manifest()["playlists"].items():
        yield "blood", "sequences", name, row


def state(raw):
    require(len(raw) and len(raw) % PLAYER.size == 0, "Invalid Blood player observation")
    result = {}
    for key, left, right in (("weapon", 0, 1), ("ammo", 1, 49), ("target", 49, 53), ("candidates", 53, 57)):
        result[key] = sha(b"".join(raw[i+left:i+right] for i in range(0, len(raw), PLAYER.size)))
    return result


def validate_group(names, refs, raw, events=None):
    pos = 0
    for segment, (name, ref) in enumerate(zip(names, refs, strict=True)):
        count = int(ref["inputs"])
        end = pos + count * PLAYER.size
        validate(name, count, raw[pos:end], events, segment)
        pos = end
    require(pos == len(raw), "Extra Blood player samples")
    if events is not None:
        require(sum(line.startswith("effects ") for line in events) == len(names), "Extra effects event")


def validate(name, size, raw, events=None, segment=0):
    require(len(raw) == size * PLAYER.size, (name, "incomplete Blood player trace"))
    if name in ("SHOT.DEM", "IDLE.DEM", NO_AIM):
        before = PLAYER.unpack_from(raw, 137 * PLAYER.size)
        require(before[2] == 9, (name, "ammo before trigger"))
        require(before[-2:] == ((-1, 0) if name == NO_AIM else (313, 1)), (name, "target before trigger"))
        remaining = 9 if name == "IDLE.DEM" else 8
        require(PLAYER.unpack_from(raw, 140 * PLAYER.size)[2] == remaining, (name, "ammo after trigger"))
    if name in BLOOD_CASES:
        # Reference weapon and flare ammo at the input after the action.
        milestones = {
            "SWITCH.DEM": ((145, 1, 9), (187, 2, 9), (205, 2, 8)),
            "ALTFIRE.DEM": ((141, 2, 1), (182, 2, 0), (202, 1, 0)),
            "RECOIL.DEM": ((141, 2, 8), (174, 2, 7)),
            "TURNBACK.DEM": ((138, 2, 9), (211, 2, 9)),
        }
        for tick, weapon, ammo in milestones[name]:
            detail = PLAYER.unpack_from(raw, (tick-1) * PLAYER.size)
            require((detail[0], detail[2]) == (weapon, ammo), (name, "weapon or ammo", tick))
    expected = manifest()["state"][name]
    changed = [k for k, v in state(raw).items() if expected[k] != v]
    require(not changed, (name, "Blood player state", changed))
    if events is None:
        return
    effects = [line.split() for line in events if line.startswith(f"effects {segment} ")]
    require(len(effects) == 1, (name, "missing vanilla effects"))
    lost, crowded, vanilla = map(int, effects[0][2:])
    require(vanilla, (name, "not vanilla playback"))
    if name in ("TEST085.DEM", "TEST116.DEM"):
        require(lost > 0, (name, "no removed target"))
    if name == "TEST118.DEM":
        require(crowded > 0, (name, "no crowded slide"))
