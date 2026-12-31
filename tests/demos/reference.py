"""Portable reference rows and independent validation of packet consumption."""

import csv
import io
import zlib
from hashlib import sha256

from formats import DUKE_GAMES, PS
from kit import ile
from states import d, w
from verify import channel, checks


def require(condition, message):
    if not condition:
        raise ValueError(message)


def display_frames(lines):
    """Display times only. The renderer decides which tiles are visible."""
    return [list(map(int, line.split()[1:])) for line in lines if line.startswith("view ")]


def expected_ticks(g, dem):
    if g == PS:
        require(len(dem) > 75 and (len(dem) - 75) % 36 == 0, "VCR record length")
        for n, k in enumerate(range(75, len(dem), 36), 1):
            count = d(dem, k)
            require(0 <= count <= 7, ("VCR frame count", n, count))
            for f in range(count, 0, -1):
                yield n, f
    else:
        total = ile(dem, 0)
        players = w(dem, 10)
        require(
            dem[4] == (117 if g in DUKE_GAMES else 108) and 1 <= players <= 2 and total % players == 0,
            "DMO header",
        )
        for i in range(1, total // players + 1):
            yield i, total - i * players


def packets(g, dem):
    return (len(dem) - 75) // 36 if g == PS else ile(dem, 0)


def check_consumption(g, dem, trace):
    ticks = list(expected_ticks(g, dem))
    require(
        len(trace) == len(ticks) and len(trace) > 0, ("expected ticks", len(ticks), "seen", len(trace))
    )
    for index, (pair, row) in enumerate(zip(ticks, trace), 1):
        if pair != (row.input, row.left) or row.tick != index:
            raise ValueError(("input stream", index, pair, row.input, row.left, row.tick))


def power_key_tick(samples):
    """#425: PowerSlave's Power Key occupies bit 12 of the inventory."""
    return next((tick for tick, keys in enumerate(samples, 1) if keys & 0x1000), None)


def scenario_check(q, trace):
    if not q:
        return {}
    results = checks(q, trace)
    errors = {key: value for key, (value, ok) in results.items() if not ok}
    require(not errors, ("unmet conditions", q.g, q.name, errors))
    return {key: value for key, (value, _) in results.items()}


def observation_keys(q):
    if not q:
        return []
    core = {"tick", "input", "hp", "x", "y", "z", "angle", "sector", "weapon", "seed"}
    extra = set()
    if "peer" in q.options:
        # Include the non-viewpoint player in the portable state digest even
        # when there are no explicit secondary objectives on this map.
        extra.update("other_" + k for k in ("x", "y", "z", "hp", "sector", "angle", "weapon"))
        slots = 12 if q.g in DUKE_GAMES else (13 if q.g == "rr" else 17)
        extra.update(f"other_ammo{i}" for i in range(slots))
    return sorted(
        extra | {
            clause.split(".")[0]
            for clause in q.goals
            if clause.split(".")[0] not in core and not clause.startswith("ammo")
        }
    )


def world_size(q):
    if not q or q.room is None:
        return 0, 0
    return len(q.room.sectors), sum(len(s.vertices()) for s in q.room.sectors)


def world(row, geometry):
    secs, walls = geometry
    if not secs:
        return b""
    require(0 < secs <= 12 and 0 < walls * 32 <= len(row.parts[-2]), geometry)
    geom = (
        row.parts[-3][: secs * (37 if row.ps else 40)].tobytes() + row.parts[-2][: 32 * walls].tobytes()
    )
    actors = bytearray(row.parts[-1])
    if not row.ps:
        # Sprite shade and y-offset are modified by the renderer between game ticks.
        actors[16::44] = bytes(64)
        actors[23::44] = bytes(64)
    return geom + actors


def columns(g, ammo, extra, geometry):
    result = ["tick", "input", "hp", "x", "y", "z", "angle", "sector", "weapon", "seed"]
    if g == PS:
        result += ["seed_b", "seed_c"]
    return (
        result + ["ammo" + str(i) for i in range(ammo)] + extra + (["world_crc32"] if geometry[0] else [])
    )


def core(row, extra, blob):
    seed = row.seed
    line = [row.tick, row.input, row.hp, *row.pos, row.angle, row.sector, channel(row, "weapon")]
    line.extend(seed if isinstance(seed, list) else [seed])
    line.extend(row.ammo)
    for key in extra:
        value = channel(row, key)
        if isinstance(value, tuple):
            value = "/".join(map(str, value))
        line.append(value)
    if blob:
        line.append("%08x" % zlib.crc32(blob))
    return line


def emit(q, trace):
    g = trace.g
    layout = world_size(q)
    extra = observation_keys(q)
    txt = io.StringIO(newline="")
    writer = csv.writer(txt, lineterminator="\n")
    writer.writerow(columns(g, len(trace[0].ammo), extra, layout))
    out = bytearray()
    for r in trace:
        s = world(r, layout)
        writer.writerow(core(r, extra, s))
        out.extend(s)
    return txt.getvalue().encode("ascii"), out


def compare_rows(name, expected, actual):
    if expected == actual:
        return
    a = expected.splitlines()
    b = actual.splitlines()
    for idx, (x, y) in enumerate(zip(a, b)):
        if x == y:
            continue
        keys = a[0].decode().split(",")
        diff = {
            k: (v, w) for k, v, w in zip(keys, x.decode().split(","), y.decode().split(",")) if v != w
        }
        raise ValueError((name, "first unequal tick", idx, diff))
    raise ValueError((name, "tick count or file length", len(a), len(b)))


def signatures(keys, rows):
    """Hash each step. Keep a separate final-tick prefix for legacy DMO playback."""
    data, seed = sha256(), sha256()
    index = keys.index("seed")
    prefix = None
    for i, row in enumerate(rows):
        if i == len(rows) - 1:
            prefix = [data.hexdigest(), seed.hexdigest()]
        seed.update(int(row[index]).to_bytes(4, "little"))
        data.update((",".join(str(v) for j, v in enumerate(row) if j != index) + "\n").encode("ascii"))
    return {"full": [data.hexdigest(), seed.hexdigest()], "prefix": prefix}


def port_columns(g, columns):
    # PowerSlave's third DOS random state is the one represented in the port.
    return [
        "seed" if c == "seed_c" else c
        for c in columns
        if c != "world_crc32" and (g != PS or c not in ("seed", "seed_b"))
    ]


def verify_report_signatures(g, ticks, row):
    """Recompute both playback comparison digests from a DOS trace."""
    reader = csv.reader(io.StringIO(ticks.decode("ascii")))
    fields = next(reader)
    columns_for_port = port_columns(g, fields)
    # Exclude the full DOS world from the portable signature. PowerSlave's
    # third RNG channel is the only one shared by both implementations.
    keep = [
        i for i, k in enumerate(fields)
        if k != "world_crc32" and (g != PS or k not in ("seed", "seed_b"))
    ]
    rows = [[line[i] for i in keep] for line in reader]
    for name, values in signatures(columns_for_port, rows).items():
        require(values == row[name], (row["id"], "DOS comparison digest", name))
