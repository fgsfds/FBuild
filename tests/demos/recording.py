"""Recorder checks use real FBuild writers and a second playback process."""

import shutil
import struct

import blood_964
from formats import PS, demo, inp
from kit import FIXTURES
from reference import require
from scenarios.terminals import catchup_inputs, mixed_inputs

# One mouse poll between updates and one at the update, in units of four Build angles.
POLLS = ((0, 0), (8, 0), (0, 0), (-8, 0), (0, 0), (0, 4), (0, 0), (0, -4), (0, 0))
TURNS = [a + b for a, b in POLLS]
# Half-angle deltas. Partial turns cross update boundaries in both directions.
MIXED = ((1, 1), (3, 1), (2, 0), (-3, -3), (0, -2), (-7, -9),
         (14, 2), (1, -1), (0, 0), (0, 0), (25, 1), (-9, -1))
COMMAND = struct.Struct("<9i")
HEADER = 1382
WIDTH = 17
MIXED_DEMOS = ("ONE.DEM", "OUTPUT.EDM", "TWO.DEM")


def entries(game):
    if game == PS:
        yield game, "recording", "965-turn-between-ticks", dict(issue=965, case="965-turn")
        yield game, "recording", "965-mixed", dict(issue=965, case="mixed-turns")
        yield game, "recording", "965-catch-up", dict(issue=965, case="catch-up")
    elif game == "blood":
        for name, prefix, used in (
            ("automatic-name", "BLOOD", ()),
            ("occupied", "BLOOD", (0, 2)),
            ("custom-ini", "EPISODE", (0, 2)),
            ("last-slot", "BLOOD", range(999)),
            ("full", "BLOOD", range(1000)),
        ):
            yield game, "recording", "508-" + name, dict(issue=508, prefix=prefix, used=used)
        yield game, "recording", "964-input-size", dict(issue=964, count=587)
        yield game, "recording", "964-mixed-formats", dict(issue=964, count=2, mixed=True)
        for n in (1, 2, 1023, 1024, 1025, 2048, 2049):
            yield game, "recording", f"964-inputs-{n}", dict(issue=964, count=n)


def turn_demo():
    return demo(PS, [inp(1, a=a)[0] for a in TURNS], level=1)


def expected_vcr(case):
    if case == "965-turn":
        return turn_demo()
    seq = {"mixed-turns": mixed_inputs, "catch-up": catchup_inputs}[case]()
    return demo(PS, seq, level=1)


def polls(case):
    if case == "catch-up":
        # Five controller updates produce fourteen one-step VCR records. A
        # partial turn arrives between updates, the rest on the active poll.
        pairs = [(1, 7), (3, -19), (-7, 23), (-3, -5), (15, 9)]
        frames, seq, scale = (1, 2, 3, 4, 4), catchup_inputs(), 32768
    elif case == "mixed-turns":
        pairs, seq, scale = MIXED, mixed_inputs(), 32768
        frames = [1] * len(seq)
    else:
        pairs = POLLS
        seq = [inp(1, a=a)[0] for a in TURNS]
        frames, scale = [1] * len(seq), 262144
    pos = 0
    for pair, steps in zip(pairs, frames, strict=True):
        x, y, buttons, _, h, item, target, _ = seq[pos]
        require(seq[pos:pos+steps] == [seq[pos]] * steps, "Inconsistent catch-up inputs")
        pos += steps
        for step, delta in zip((0, steps), pair, strict=True):
            yield struct.pack("<10i", step, delta*scale, x*16384, y*16384, buttons, target, (92+h)*65536, item, 0, 0)
    require(pos == len(seq), "Missing controller polls")


def commands(count):
    """Supply signed and fractional fields across both sides of a 1,024-command flush."""
    if count == 587:
        original = (blood_964.FOLDER / "TEST.DEM").read_bytes()
        for fields in blood_964.commands(original):
            yield (*fields, 0, 0, 0)
        return
    for t in range(1, count+1):
        sign = 1 if t % 2 else -1
        # Exercise all command bits except pause, quit and restart. End each
        # run with a distinct, nonzero command rather than neutral padding.
        active = t >= 1023 or t % 23 == 0
        keys = (1 << (t % 12)) | (0x8000 if active else 0)
        yield (
            63 if active else t % 64, sign * (t % 2048), sign * (65536 + 97*t),
            -sign * (t % 997 + 1), 1 << (t % 6), keys,
            (1 << (t % 4)) if active else 0, 1 + (t % 10) if active else 0, -sign * (32768 + t),
        )


def decode(raw):
    """Independent little-endian reader for a v109 native command."""
    require(len(raw) == WIDTH, "Blood commands must be exactly 17 bytes")
    word = int.from_bytes(raw, "little")

    def bits(pos, width, signed=False):
        value = (word >> pos) & ((1 << width)-1)
        return value - (1 << width) if signed and value & (1 << (width-1)) else value

    return (
        bits(0, 6), bits(6, 16, True), bits(22, 32, True), bits(54, 16, True),
        bits(70, 6), bits(76, 16), bits(92, 4), bits(96, 8), bits(104, 32, True),
    )


def audit(entry):
    game, _, _, row = entry
    require(entry in entries(game), "Unknown recording check")
    if row["issue"] == 964:
        blood_964.recording()
        require(len(list(commands(row["count"]))) == row["count"], "Missing Blood commands")
    elif row["issue"] == 965:
        expected = expected_vcr(row["case"])
        group = "reported" if row["case"] == "965-turn" else "cases"
        path = FIXTURES / group / PS / row["case"] / "DATA.VCR"
        require(path.read_bytes() == expected, "Wrong #965 VCR")


def existing(row):
    return {f"{row['prefix']}{n:03}.DEM": b"existing demo\0" + struct.pack("<H", n) for n in row["used"]}


def prepare(entry, folder):
    row = entry[3]
    if row["issue"] == 508:
        require(not any(p.suffix.lower() == ".dem" for p in folder.iterdir()),
                "Automatic name needs an isolated demo directory")
        for name, sentinel in existing(row).items():
            (folder / name).write_bytes(sentinel)
        if row["prefix"] != "BLOOD":
            relative = "episodes/" + row["prefix"] + ".INI"
            (folder / "episodes").mkdir()
            shutil.copyfile(folder / "BLOOD.INI", folder / relative)
            return ["-ini", relative, "-nodemo"]
        return ["-nodemo"]
    if row["issue"] == 964:
        data = b"".join(COMMAND.pack(*cmd) for cmd in commands(row["count"]))
        (folder / "commands.bin").write_bytes(data)
        return ["-record", "OUTPUT.EDM"]
    require(row["issue"] == 965, "Unknown recording check")
    (folder / "polls.bin").write_bytes(b"".join(polls(row["case"])))
    return ["-nosound", "-level", "1", "-record", "DATA.VCR"]


def check_names(row, folder, events):
    before = existing(row)
    after = {p.name.upper(): p.read_bytes() for p in folder.iterdir() if p.suffix.lower() == ".dem"}
    changed = [n for n, data in before.items() if after.get(n) != data]
    if changed:
        return "assertion", 0, f"Overwrote or removed {changed[0]}"
    first = next((n for n in range(1000) if n not in row["used"]), None)
    created = set(after) - set(before)
    if first is None:
        if events != ["record 0 0"] or created:
            return "assertion", 0, "Full prefix should decline recording and leave all files unchanged"
    elif events != ["record 1 1"] or created != {f"{row['prefix']}{first:03}.DEM"}:
        return "assertion", 0, f"Wrong automatic filename or open state: {created}, {events}"
    return "pass", len(before) + int(first is not None), ""


def check_blood(raw, count, events):
    if len(raw) != HEADER + WIDTH*count:
        return "assertion", count, f"Expected {count} complete 17-byte inputs after header, got {len(raw)} bytes"
    if (raw[:6] != b"EDM\x1a\x6d\0" or struct.unpack_from("<IIhh8h", raw, 10) != (
            count, 1, 0, 0, -1, -1, 0, 0, 0, 0, 0, 0)
            or raw[38:42] != bytes((0, 3, 3, 3)) or raw[42:50] != bytes(8) or raw[50:55] != b"e1m1\0"):
        return "header", 0, "Wrong native signature, format, player, input count, difficulty or level"
    chunks = [min(1024, count-i) for i in range(0, count, 1024)]
    expected = ["record 1 1", *(f"encoded {n} {n*136}" for n in chunks), f"closed {count} {HEADER} 1"]
    if events != expected:
        return "assertion", count, f"Wrong recorder chunks or close event: {events}"
    for i, wanted in enumerate(commands(count)):
        start = HEADER + WIDTH*i
        got = decode(raw[start:start+WIDTH])
        if got != wanted:
            return "assertion", i+1, f"Native command {i+1}: {got} != {wanted}"
    return "pass", count, ""


def check(entry, folder, events):
    row = entry[3]
    if row["issue"] == 508:
        return check_names(row, folder, events)
    if row["issue"] == 964:
        path = folder / "OUTPUT.EDM"
        return check_blood(path.read_bytes() if path.is_file() else b"", row["count"], events)
    require(row["issue"] == 965, "Unknown recording check")
    path = folder / "DATA.VCR"
    raw = path.read_bytes() if path.is_file() else b""
    expected = expected_vcr(row["case"])
    size = (len(expected) - 75) // 36
    if len(raw) != len(expected) or raw[:75] != expected[:75]:
        return "header", 0, f"Expected the original level 1 inventory and {size} VCR packets"
    for n in range(size):
        offset = 75 + n*36
        if raw[offset:offset+4] != expected[offset:offset+4]:
            return "schedule", n+1, f"Expected one update in VCR packet {n+1}"
        if raw[offset:offset+36] != expected[offset:offset+36]:
            return "assertion", n+1, f"Recorded VCR packet {n+1} differs from DOS control"
    return "pass", size, ""


def playback(entry, folder):
    """Reopen the actual output through the normal reader or attract loop."""
    if entry[0] == PS:
        return ["-nosound", "-playback", "DATA.VCR"]
    if entry[3].get("mixed"):
        import blood

        for i, name in enumerate(MIXED_DEMOS):
            data = (folder / name).read_bytes() if name == "OUTPUT.EDM" else blood.recording(name)
            (folder / f"BLOOD{i:03}.DEM").write_bytes(data)
        # A short header after the native DEM must not inherit its other fields.
        (folder / "BLOOD001A.DEM").write_bytes(b"EDM\x1a")
        return []
    return ["-playback", "OUTPUT.EDM"]


def mixed_readback(folder, raw, lines, count):
    import blood
    from blood_actions import legacy_inputs
    from porttrace import BTICK, event

    expected, ticks = [], []
    for i, name in enumerate(MIXED_DEMOS):
        inputs = list(commands(count) if name == "OUTPUT.EDM" else legacy_inputs(blood.recording(name)))
        start = event(lines, "start", i)
        stop = event(lines, "end", i)
        if start[2].upper() != f"BLOOD{i:03}.DEM" or int(start[4]) != len(inputs):
            return "header", len(ticks), f"Wrong recording at playlist position {i+1}"
        if tuple(map(int, stop[2:4])) != (len(inputs), len(inputs)) or stop[5:] != ["0", "last-input"]:
            return "schedule", len(ticks), f"Incomplete playback of {name}"
        expected.extend(inputs)
        ticks.extend((i, t+1) for t in range(len(inputs)))
    if len(raw) != len(ticks)*BTICK.size or [t[:2] for t in BTICK.iter_unpack(raw)] != ticks:
        return "schedule", len(raw)//BTICK.size, "Wrong mixed-format input boundaries"
    if (folder / "decoded.bin").read_bytes() != b"".join(COMMAND.pack(*cmd) for cmd in expected):
        return "assertion", len(ticks), "Command changed after switching Blood demo formats"
    return "pass", len(ticks), ""


def readback(entry, folder, raw, lines):
    import catalog
    from porttrace import BTICK, compare, event

    row = entry[3]
    if entry[0] == PS:
        case = next(e for e in catalog.entries(PS) if e[2] == row["case"])
        return compare(case, raw, lines)
    count = row["count"]
    if row.get("mixed"):
        return mixed_readback(folder, raw, lines, count)
    start = event(lines, "start", 0)
    stop = event(lines, "end", 0)
    profile = event(lines, "profile", 0)
    if (int(start[3]), int(start[4]), int(start[5]), int(start[7]), int(profile[5])) != (0, count, 1, 0, 3):
        return "header", 0, "Native Blood replay changed the start profile"
    if (len(raw) != count * BTICK.size or tuple(map(int, stop[2:4])) != (count, count)
            or stop[5:] != ["0", "last-input"]):
        return "schedule", len(raw)//BTICK.size, "Incomplete native Blood playback"
    data = (folder / "decoded.bin").read_bytes()
    if len(data) != COMMAND.size * count:
        return "schedule", 0, "Incomplete native Blood command trace"
    for n, (got, wanted) in enumerate(zip(COMMAND.iter_unpack(data), commands(count), strict=True), 1):
        if got != wanted or BTICK.unpack_from(raw, (n-1)*BTICK.size)[:2] != (0, n):
            return "assertion", n, f"Reopened Blood input {n} changed"
    return "pass", count, ""
