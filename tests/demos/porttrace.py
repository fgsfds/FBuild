"""Compare FBuild observations to DOS without committing process dumps to Git."""

import re
import struct

import blood
import catalog
import playback
from formats import DUKE, DUKE_ADDONS, DUKE_GAMES, NAM, NWINTER, PS, RA, RR, VACA, WW2GI
from reference import (
    columns,
    display_frames,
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

# Keep the original 64-word header and raw map layout. The last 32 words
# contain the second player or explicitly watched retail sprites.
HEADER = struct.Struct("<64i4832x32i")
BTICK = struct.Struct("<IIIiiii")
STRIDE = HEADER.size
COMMON = dict(tick=1, input=2, hp=4, x=5, y=6, z=7, angle=8, sector=9, weapon=10, seed=11)
COMMON.update({f"ammo{i}": 16 + i for i in range(17)})
# Player properties used by scenario-specific predicates. Values indexed by
# DOS offsets are read from the corresponding named field in observer.h.
P_FIELDS = {
    "duke": dict(p_78=34, p_b0=35, p_110=36, p_114=37, p_126=38, u_15a=39, u_15b=40, p_c4=41, p_116=92),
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


RED_GAME = {DUKE: 1, RR: 2, RA: 3, NAM: 6, WW2GI: 7, VACA: 8, NWINTER: 9}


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
            if k == "mode":
                # DOS clears gm during playback. Rednukem sets MODE_DEMO (2).
                yield 0 if v[idx] == 2 else v[idx]
            elif k == "keys":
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
    if g in DUKE_GAMES:
        g = DUKE
    ammo = {DUKE: 12, RR: 13, RA: 17, PS: 7}[g]
    keys = port_columns(g, columns(g, ammo, observation_keys(q), geometry))
    indexes = {**P_FIELDS[g], **COMMON}
    if g != PS:
        indexes.update(playback.red_fields(q))
    fields = [(k, indexes.get(k)) for k in keys]
    return keys, fields


def check_part(entry, j, name, raw, events, shortcuts=False, filename="TEST.DMO"):
    g, kind, label, info = entry
    is_list = kind == "sequences"
    ref = catalog.baselines(g)[name]
    q = catalog.authored(g).get(name)
    count = ref["ticks"]
    start = event(events, "start", j)
    stop = event(events, "end", j)
    attract = bool(is_list and (j or label == "loop"))
    if g == PS:
        filename = "DEMO.VCR" if attract else "DATA.VCR"
        demo = q.files()[0] if q else catalog.native_files(entry)[0]
        if start[2].upper() != filename or tuple(map(int, start[3:])) != (demo[0], 0, 1, int(attract), 0):
            return "header", "wrong VCR, map, player count or playback mode"
        failure = playback.check_vcr(demo, j, events)
        if failure:
            return failure
        if int(stop[3]) != ref["packets"]:
            return "schedule", f"read {stop[3]} of {ref['packets']} packets"
    else:
        if tuple(map(int, start[4:7])) != (count, ref["players"], RED_GAME[g]):
            return "header", "wrong demo length, player count or game"
        if is_list and int(start[7]) != DUKE_ADDONS.get(g, 0):
            return "header", "wrong playlist episode"
        if not is_list:
            demo = q.files()[0] if q else catalog.native_files(entry)[0]
            if start[2].upper() != filename or (int(start[7]), int(start[3])) != (demo[5], demo[6]):
                return "header", "wrong campaign or level"
        if kind == "reported" and (int(start[7]) + 1, int(start[3]) + 1) != (
            ref["episode"],
            ref["level"],
        ):
            return "header", "wrong episode or level for reported demo"
        if is_list:
            level = 0 if label == "loop" or j == 3 else 3 if j == 2 and g == RA else j
            if start[2].lower() != f"demo{j % 3 + 1}.dmo" or int(start[3]) != level:
                return "header", "wrong playlist order"
            demo = catalog.native_files(entry)[1][f"DEMO{j % 3 + 1}.DMO"]
        # Rewinding an open file does not re-read the original header.
        failure = playback.check_dmo_options(g, demo, j if is_list else 0, events)
        if failure:
            return failure
    ending = playback.end_event(g, name, attract)
    observed = len(raw) // STRIDE
    # A DMO that stopped one tick early may still have one command per
    # player pending. Always fail it, but compare the verified prefix first
    # so that a real simulation difference is not hidden by the early end.
    early = (g != PS and observed == count - 1 and stop[5:] == [str(ref["players"]), "loop-end"])
    if stop[5:] != ending and not early:
        return "schedule", f"end event {stop[5:]}, expected {ending}"
    if "frames" in ref and (display_frames(events) != ref["frames"] or int(stop[4]) != len(ref["frames"])):
        return "schedule", "missing or mistimed display frames"
    if observed != int(stop[2]) or (g != PS and observed != int(stop[3])):
        return "schedule", "missing samples or inconsistent end event"
    if not observed:
        return "truncated", f"0 of {count}, demo ended before the first update"
    if observed > count:
        return "overrun", f"{observed} of {count}"
    if observed < count - 1:
        return "truncated", f"{observed} of {count}"
    geometry = world_size(q)
    keys, fields = layout(g, q)
    values = []
    if g == PS:
        schedule = iter(expected_ticks(g, demo))
        decoded = list(playback.vcr_controls(demo))
    elif q:
        commands = (q.options["peer"] if q.focus else q.seq)
        if shortcuts:
            commands = playback.shortcut_inputs(q)
        partner = q.seq if q.focus else q.options.get("peer")
    previous_weapon = None
    last_weapon = -1
    for t in range(observed):
        offset = t * STRIDE
        header = HEADER.unpack_from(raw, offset)
        packet, left = next(schedule) if g == PS else (t + 1, ref["packets"] - (t + 1) * ref["players"])
        if (header[0], header[1], header[2], header[13]) != (j, t + 1, packet, left - int(g == PS)):
            return "schedule", f"input or tick mismatch at tick {t + 1}"
        if q and q.room and tuple(header[60:62]) != geometry:
            return "state", f"sector or wall count at tick {t + 1}"
        if g == PS:
            if header[49:56] != decoded[packet-1][1:8]:
                return "schedule", f"VCR controls at tick {t + 1}"
            marker = 100 if ending[0] == "100" and t + 1 == count else -1
            if header[14:16] != (marker, int(attract)):
                return "assertion", f"level change or attract mode at tick {t + 1}"
        elif header[59] != (q.options.get("skill", 2) if q else demo[7]) or header[14] != ref["players"]:
            return "header", f"wrong difficulty or player count at tick {t + 1}"
        elif q:
            if q.shortcuts:
                # The numbered selection is the DOS reference. The history
                # should advance exactly once per successful weapon change.
                if previous_weapon is not None and previous_weapon != header[10]:
                    last_weapon = previous_weapon
                previous_weapon = header[10]
                if header[95] != last_weapon:
                    return "assertion", f"last weapon {header[95]} at tick {t+1}, expected {last_weapon}"
            if "mode" in keys and header[55] not in (2, 8):
                return "assertion", f"unexpected player mode {header[55]} at tick {t + 1}"
            for stream, start_at, player in ((commands, 49, q.focus), (partner, 88, 1-q.focus)):
                if stream is None:
                    continue
                x, y, bits, angle, horizon = header[start_at:start_at+5]
                if (x, y, bits & 0xFFFFFFFF, angle, horizon) != playback.dmo_controls(stream, t):
                    return "schedule", f"player {player + 1} input at tick {t + 1}"
        values.append(tuple(convert(header, fields, raw, offset, g)))
    errors = goals(q, keys, values, ref["observed"])
    if (
        "angles" in ref
        and [HEADER.unpack_from(raw, i * STRIDE)[8] for i in range(observed)] != ref["angles"]
    ):
        return "assertion", "unexpected heading after recording turns"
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


def reference_label(entry):
    """Use the same DOS control in the comparator and saved-trace inspector."""
    g, kind, name, _ = entry
    if g == RA and kind == "custom" and name in ("boat-slot-0", "bike-slot-0"):
        return name[:-1] + "1"
    return name


def compare(entry, raw, events, shortcuts=False, filename="TEST.DMO"):
    g, kind, label, row = entry
    if g == "blood":
        names = blood.names(label, kind, row)
        blobs, _, aim = blood.inputs(names, row)
        samples = len(raw) // BTICK.size
        for j, name in enumerate(names):
            start = event(events, "start", j)
            end = event(events, "end", j)
            expected = int(blood.reference(name)["inputs"])
            profile = event(events, "profile", j)
            _, skill, episode, level = struct.unpack_from("<BBii", blobs[j], 38)
            players = struct.unpack_from("<I", blobs[j], 14)[0]
            if (int(start[7]), int(start[3]), int(start[5])) != (episode, level, players):
                return "header", samples, f"{name}: wrong episode, map or player count"
            # Profile field 3 is the active player. Field 2 is the global preference.
            if (int(profile[3]), int(profile[5])) != (aim, skill) or start[6] != profile[4]:
                return "header", samples, f"{name}: wrong auto-aim, difficulty or game flags"
            if int(end[3]) != expected or end[5:] != ["0", "last-input"]:
                return "schedule", samples, f"{name}: unexpected playback end"
            # Explicit playback may leave the automatic list cursor on the other file.
            # The recorded input count and complete trace identify which demo really ran.
            if int(start[4]) != expected or (
                "requested" not in row and start[2].upper() != f"BLOOD{j:03}.DEM"
            ):
                return (
                    "header",
                    samples,
                    f"slot {j + 1}: expected {name} ({expected} inputs), got {start[2]} ({start[4]})",
                )
            if int(end[2]) != expected:
                return "length", samples, f"{name}: {end[2]} of {expected}"
        try:
            blood.compare_trace(raw, names, row)
        except blood.Difference as exc:
            return exc.status, samples, str(exc)
        if "competing" in row:
            return (
                "pass",
                samples,
                "DOS and FBuild both selected the attract demo over the requested file",
            )
        return "pass", samples, ""
    # In the original RA executable sprite slot zero also denotes a cheat
    # mount. #372 intentionally fixes that ambiguity. The identical input
    # and map with the two sprite records reversed is the healthy DOS control.
    # Require its complete player, RNG, loose vehicle and ammo traces. Restoring
    # the DOS slot-zero duplication must fail even if it matches the raw DOS run.
    counterpart = reference_label(entry)
    paired = counterpart != label
    if paired:
        source, control = (catalog.authored(g)[key] for key in (label, counterpart))
        require(source.files()[0] == control.files()[0] and source.room.sprites == control.room.sprites[::-1]
                and source.room.sectors == control.room.sectors, "Unpaired vehicle controls")
        label = counterpart
    names = row["steps"] if kind == "sequences" else [label]
    samples = len(raw) // STRIDE
    groups = list(segments(raw))
    if not raw and len(names) == 1:
        groups = [raw]  # The file opened but playback might have skipped its only input.
    if len(groups) != len(names):
        return "schedule", samples, f"{len(groups)} of {len(names)} segments"
    issues = []
    for j, (name, data) in enumerate(zip(names, groups, strict=True)):
        status, detail = check_part(entry, j, name, data, events, shortcuts, filename)
        if status != "pass":
            issues.append((status, f"{j + 1} {name}: {status} {detail}"))
    if not issues:
        return "pass", samples, "Matched the slot-one DOS control for #372" if paired else ""
    order = ["header", "schedule", "state", "rng", "assertion", "overrun", "truncated", "length"]
    return min((s for s, _ in issues), key=order.index), samples, " | ".join(d for _, d in issues)
