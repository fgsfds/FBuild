"""Independent playback checks for inputs and events outside the DOS state digest."""

import struct

from formats import DUKE_GAMES, PS, weapon
from reference import require

VCR_HEADER = struct.Struct("<B16h8B17h")
VCR_INPUT = struct.Struct("<iiihHhBbiB11x")


def check_dmo_options(g, data, j, events):
    # The original RR header omits the four-byte autorun field and map name.
    skill, coop, friendly, players, monsters, respawn, items, inventory = struct.unpack_from("<3Bhh3i", data, 7)
    expected = [skill, coop, friendly, monsters, respawn, items, inventory]
    offset = 674 if g in DUKE_GAMES else 542
    for i in range(players):
        expected.extend([data[offset+i], 1])
    saved = [line.split() for line in events if line.startswith(f"options {j} ")]
    if len(saved) != 1 or list(map(int, saved[0][2:])) != expected:
        return "header", "wrong DMO skill, multiplayer, respawn or aiming settings"


def vcr_controls(data):
    for frames, x, y, turn, buttons, target, look, item, h, i in VCR_INPUT.iter_unpack(data[75:]):
        yield frames, x, y, buttons, turn * 262144, look * 65536, item, target, h, i


def check_vcr(data, j, events):
    """Also validate zero-step inputs, which can never appear in a per-tick trace."""
    _, *gear = VCR_HEADER.unpack_from(data)
    expected = [gear[i] for i in (0, 1, 2, 3, 4, 15, *range(16, 31), 33, 40)]
    saved = [line.split() for line in events if line.startswith(f"gear {j} ")]
    if len(saved) != 1 or list(map(int, saved[0][2:])) != expected:
        return "header", "wrong VCR health, inventory, weapons or lives"
    packets = [line.split() for line in events if line.startswith(f"packet {j} ")]
    if len(packets) != (len(data) - 75) // 36:
        return "schedule", "missing or extra decoded VCR packet"
    for i, (packet, wanted) in enumerate(zip(packets, vcr_controls(data), strict=True), 1):
        actual = tuple(map(int, packet[2:]))
        if actual != (i, *wanted):
            return "schedule", f"VCR packet {i}: {actual} != {(i, *wanted)}"


def shortcut_inputs(q):
    seq = q.seq.copy()
    for tick, command in q.shortcuts:
        x, y, buttons, *rest = seq[tick-1]
        require(command in (12, 13) and buttons & ~(15 << 8) == 0, (q.name, "shortcut", tick))
        seq[tick-1] = (x, y, weapon(command), *rest)
    return seq


def dmo_controls(commands, t):
    if t >= len(commands):
        return (0,) * 5
    x, y, buttons, angle, horizon, *_ = commands[t]
    return x, y, buttons, angle * 131072, (horizon >> 1) * 65536


def watched_wall(q):
    if not q:
        return None
    slots = {int(key.split(".")[0][6:]) for key in q.goals if key.startswith("wextra")}
    if not slots:
        return None
    require(len(slots) == 1 and "peer" not in q.options, "One watched wall per solo recording")
    return slots.pop()


def red_fields(q):
    fields = {"nextlevel": 57, "mode": 55, "u_354": 93, "u_355": 94}
    slot = watched_wall(q)
    if slot is not None:
        fields[f"wextra{slot}"] = 91
    if q and "peer" in q.options:
        for i, field in enumerate(("hp", "x", "y", "z", "angle", "sector", "weapon"), 64):
            fields["other_" + field] = i
        fields.update({f"other_ammo{i}": 71 + i for i in range(17)})
    if q and q.watch:
        for i, slot in enumerate(q.watch):
            for j, key in enumerate(("pic", "stat", "hp", "x", "y", "z", "sector", "flags", "owner")):
                fields[f"sp{slot}_{key}"] = 64 + i*9 + j
    return fields


def end_event(g, name, attract):
    if g != PS:
        return ["0", "loop-end"]
    if name in ("sarcophagus", "sarcophagus-side", "sarcophagus-burst", "demo1") and not attract:
        return ["100", "end-level"]
    return ["0", "vcr-eof"]
