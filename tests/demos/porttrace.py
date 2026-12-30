"""Compare FBuild observations to DOS without committing process dumps to Git."""

import re
import struct

import blood
import catalog
from formats import DUKE, PS, RA, RR
from reference import (
    columns,
    expected_ticks,
    observation_keys,
    port_columns,
    power_key_tick,
    require,
    signatures,
    world_size,
)
from states import Frame
from verify import channel, comparisons, reducevals

HEADER = struct.Struct("<64i")
BTICK = struct.Struct("<IIIiiii")
STRIDE = 5088
COMMON = dict(tick=1, input=2, hp=4, x=5, y=6, z=7, angle=8, sector=9, weapon=10, seed=11)
COMMON.update({f"ammo{i}": 16 + i for i in range(17)})
# Player properties used by scenario-specific predicates. Values indexed by
# DOS offsets are read from the corresponding named field in observer.h.
P_FIELDS = {
    "duke": dict(p_78=34, p_b0=35, p_110=36, p_114=37, p_126=38, u_15a=39, u_15b=40, p_c4=41),
    "rr": dict(p_88=34, p_c0=35, p_300=36, p_304=37, p_318=38, u_33a=40, p_376=42, p_378=43, p_389=44),
    "ra": dict(
        p_88=34,
        p_ca=35,
        p_30a=36,
        p_30e=37,
        p_322=38,
        u_344=40,
        p_384=42,
        p_386=43,
        p_397=44,
        u_399=45,
        u_3bd=46,
        p_3a9=47,
    ),
    "ps": dict(
        anim=34,
        air=35,
        magic=36,
        keys=37,
        u_18=38,
        u_19=39,
        u_1a=40,
        u_1b=41,
        u_1c=42,
        u_1d=43,
        b_3_10=46,
    ),
}


class V7:
    # The captured port world always has Build v7 layout, even in PowerSlave.
    ps = False
    actors = Frame.actors
    __slots__ = ("b", "i")

    def __init__(self, b, i):
        self.b = b
        self.i = i

    def sect(self, i=0):
        a = self.i + 256 + i * 40
        return self.b[a : a + 40]

    def wall(self, i):
        a = self.i + 736 + i * 32
        return self.b[a : a + 32]

    def sprite(self, i):
        a = self.i + 2272 + i * 44
        return self.b[a : a + 44]


def convert(v, fields, raw, j, g):
    world = V7(raw, j)
    for k, idx in fields:
        if idx == 11:
            yield v[11] & 0xFFFFFFFF
        elif idx == 8 and g != "ps":
            yield v[48] >> 16
        elif idx is not None:
            if k == "keys":
                yield v[idx] & 65535
            else:
                yield v[idx]
        elif k == "horizon":
            yield v[33] >> 16
        else:
            yield channel(world, k)


def segments(raw):
    """Yield contiguous sections, rejecting partial records and missing indices."""
    require(len(raw) % STRIDE == 0, "Misaligned port trace")
    first = 0
    index = 0
    for i in range(0, len(raw), STRIDE):
        marker = struct.unpack_from("<I", raw, i)[0]
        if marker != index:
            require(i > first and marker == index + 1, ("unexpected segment", marker))
            yield memoryview(raw)[first:i]
            first, index = i, marker
    if raw:
        yield memoryview(raw)[first:]


def event(events, name, j):
    matches = [line.split() for line in events if line.startswith(f"{name} {j} ")]
    require(len(matches) == 1, ("missing or duplicate event", name, j))
    return matches[0]


def goals(q, fields, rows, expected):
    if not q:
        return []
    errors = []
    for clause in q.goals:
        col, how, op, target = re.fullmatch(r"(\w+)\.(\w+)(>=|<=|!=|=|>|<)(-?\d+)", clause).groups()
        idx = fields.index(col)
        try:
            got = reducevals([r[idx] for r in rows], how)
        except IndexError:
            errors.append(clause + " not reached")
            continue
        if not comparisons[op](got, int(target)) or got != expected[clause]:
            errors.append(f"{clause} got {got}, expected {expected[clause]}")
    return errors


def layout(g, q):
    geometry = world_size(q)
    ammo = {DUKE: 12, RR: 13, RA: 17, PS: 7}[g]
    keys = port_columns(g, columns(g, ammo, observation_keys(q), geometry))
    fields = [(k, COMMON.get(k, P_FIELDS[g].get(k))) for k in keys]
    return keys, fields


def check_part(entry, j, name, raw, events):
    g, kind, label, info = entry
    is_list = kind == "sequences"
    ref = catalog.baselines(g)[name]
    q = catalog.authored(g).get(name)
    count = ref["ticks"]
    start = event(events, "start", j)
    stop = event(events, "end", j)
    if g == PS:
        demo = "DEMO.VCR" if is_list and (j or label == "loop") else "DATA.VCR"
        if start[2].upper() != demo or (is_list and int(start[3]) != 0):
            return "header", "wrong VCR or map"
        if int(stop[3]) != ref["packets"]:
            return "schedule", f"read {stop[3]} of {ref['packets']} packets"
    else:
        if tuple(map(int, start[4:7])) != (count, ref["players"], {DUKE: 1, RR: 2, RA: 3}[g]):
            return "header", "wrong demo length, player count or game"
        if kind == "reported" and (int(start[7]) + 1, int(start[3]) + 1) != (
            ref["episode"],
            ref["level"],
        ):
            return "header", "wrong episode or level for reported demo"
        if is_list:
            level = 0 if label == "loop" or j == 3 else 3 if j == 2 and g == RA else j
            if start[2].lower() != f"demo{j % 3 + 1}.dmo" or int(start[3]) != level:
                return "header", "wrong playlist order"
    observed = len(raw) // STRIDE
    if observed != int(stop[2]) or observed == 0:
        return "schedule", "missing samples or inconsistent end event"
    if observed > count:
        return "overrun", f"{observed} of {count}"
    if observed < count - 1:
        return "truncated", f"{observed} of {count}"
    geometry = world_size(q)
    keys, fields = layout(g, q)
    values = []
    if g == PS:
        demo = q.files()[0] if q else catalog.native_files(entry)[0]
        schedule = iter(expected_ticks(g, demo))
    else:
        commands = (q.options["peer"] if q.focus else q.seq) if q else None
    for t in range(observed):
        offset = t * STRIDE
        header = HEADER.unpack_from(raw, offset)
        packet, left = next(schedule) if g == PS else (t + 1, ref["packets"] - (t + 1) * ref["players"])
        if (header[0], header[1], header[2], header[13]) != (j, t + 1, packet, left - int(g == PS)):
            return "schedule", f"input or tick mismatch at tick {t + 1}"
        if q and tuple(header[60:62]) != geometry:
            return "state", f"sector or wall count at tick {t + 1}"
        if q and g != PS:
            wanted = (0, 0, 0, 0, 0)
            if t < len(commands):
                x, y, buttons, angle, horizon, *_ = commands[t]
                wanted = (x, y, buttons, angle * 131072, (horizon >> 1) * 65536)
            if (header[49], header[50], header[51] & 0xFFFFFFFF, header[52], header[53]) != wanted:
                return "schedule", f"decoded input at tick {t + 1}"
        values.append(tuple(convert(header, fields, raw, offset, g)))
    errors = goals(q, keys, values, ref["observed"])
    if "power_key_tick" in ref:
        first = power_key_tick(
            HEADER.unpack_from(raw, t * STRIDE)[P_FIELDS[PS]["keys"]] for t in range(observed)
        )
        if first != ref["power_key_tick"]:
            return "assertion", f"Power Key acquired at tick {first}, expected {ref['power_key_tick']}"
    # Only one-tick truncation has a separately verified reference prefix.
    lines = [tuple("/".join(map(str, v)) if isinstance(v, tuple) else v for v in r) for r in values]
    state, rng = signatures(keys, lines)["full"]
    expected = ref["full"] if observed == count else ref["prefix"]
    if state != expected[0]:
        status = "state"
    elif rng != expected[1]:
        status = "rng"
    elif observed != count:
        status = "length"
    elif errors:
        status = "assertion"
    else:
        return "pass", ""
    detail = f"{observed} of {count}"
    if errors:
        detail += ". " + " / ".join(errors)
    return status, detail


def compare(entry, raw, events):
    g, kind, label, row = entry
    if g == "blood":
        names = blood.names(label, kind, row)
        samples = len(raw) // BTICK.size
        for j, name in enumerate(names):
            start = event(events, "start", j)
            end = event(events, "end", j)
            expected = int(blood.manifest()[name]["inputs"])
            if start[2].upper() != f"BLOOD{j:03}.DEM" or int(start[4]) != expected:
                return "header", samples, f"wrong recording in slot {j + 1}"
            if int(end[2]) != expected:
                return "length", samples, f"{name}: {end[2]} of {expected}"
        try:
            blood.compare_trace(raw, names, row)
        except blood.Difference as exc:
            return exc.status, samples, str(exc)
        return "pass", samples, ""
    names = row["steps"] if kind == "sequences" else [label]
    samples = len(raw) // STRIDE
    groups = list(segments(raw))
    if len(groups) != len(names):
        return "schedule", samples, f"{len(groups)} of {len(names)} segments"
    issues = []
    for j, (name, data) in enumerate(zip(names, groups, strict=True)):
        status, detail = check_part(entry, j, name, data, events)
        if status != "pass":
            issues.append((status, f"{j + 1} {name}: {status} {detail}"))
    if not issues:
        return "pass", samples, ""
    order = ["header", "schedule", "state", "rng", "assertion", "overrun", "truncated", "length"]
    return min((s for s, _ in issues), key=order.index), samples, " | ".join(d for _, d in issues)
