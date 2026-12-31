"""Check the native recordings for all four released ports."""

import re
import struct

import blood
import blood_actions
import ordinary
import playback
import recording
from kit import sha
from reference import require
from . import cases, red_edm, trace

PORT = {"blood": "nblood", "notblood": "notblood", "ps": "pcexhumed"}
OUTPUT = "OUTPUT.EDM"
# The two Blood engines have different option blocks and input layouts.
NED_HEADER = 1464
NED_INPUT = struct.Struct("<BbhihBbHBBi")
PS_MAGIC = b"PSEDM\x01\0"
PS_HEADER = len(PS_MAGIC) + playback.VCR_HEADER.size
# Death hands control of the vertical axis to the simulated camera.
DEATH_TICK = {"grenade-cook": 149, "trap-fireball": 150}
PS_INPUT = struct.Struct("<iiihHhBbiBii3x")


def path(key):
    game, kind, name = key.split("/")
    require((game in PORT or game in cases.RED) and kind == "gameplay"
            and re.fullmatch("[a-z0-9-]+", name), ("Invalid recording key", key))
    root = trace.EXPECTED.parent / "edm"
    folder = root / "rednukem" / game if game in cases.RED else root / PORT[game]
    return folder / (name + ".edm")


def inventory(recipes):
    root = trace.EXPECTED.parent / "edm"
    wanted = {path(k) for k in recipes}
    actual = {p for p in root.rglob("*") if p.is_file()}
    require(wanted == actual, ("Missing or unexpected enhanced recordings", sorted(map(str, wanted ^ actual))))


def power_packets(data):
    require(data.startswith(PS_MAGIC + b"\0") and len(data) > PS_HEADER
            and (len(data) - PS_HEADER) % PS_INPUT.size == 0, "Invalid PowerSlave EDM")
    for row in PS_INPUT.iter_unpack(data[PS_HEADER:]):
        frames, x, y, _, buttons, target, _, item, h, i, angle, horizon = row
        require(frames == 1, "Expected one PowerSlave EDM packet per update")
        yield x, y, buttons, angle, horizon, item, target, h, i


def check_power(name, commands, data):
    packets = list(power_packets(data))
    gear = playback.VCR_HEADER.unpack_from(data, len(PS_MAGIC))
    require(gear[:5] == (0, 1, 0, 0, -1) and gear[-1] == 3, "Incorrect training inventory or lives")
    # Expand polls independently of both the recorder and the game reader.
    # One-shot inventory use is consumed on the first tick of a burst.
    turn = tick = 0
    for frames, delta, x, y, buttons, target, look, item, h, i in ordinary.POWER_COMMAND.iter_unpack(commands):
        turn += delta
        for j in range(frames):
            require(tick < len(packets), "Short PowerSlave EDM")
            got = packets[tick]
            if tick >= DEATH_TICK.get(name, len(packets)):
                # Checked against the previous simulation tick during playback.
                look = got[4]
            expected = x, y, buttons & 0xffff, turn, look, item if not j else -1, target, h, i
            require(got == expected, ("PowerSlave EDM command", tick+1, got, expected))
            tick += 1
        if frames:
            turn = 0
    require(tick == len(packets), "Extra PowerSlave EDM packets")
    if name == "fractional-turns":
        require([p[3] for p in packets] == [98304, -73728, -73728, 24576, 0]
                and [p[4]-92*65536 for p in packets] == [4096, -16384, -16384, 0, 0],
                "PowerSlave lost turn or look precision")
    if name == "packet-item":
        require([(t, p[5]) for t, p in enumerate(packets, 1) if p[5] != -1] == [(50, 2)],
                "A single item use must survive catch-up exactly once")
    return tick


def validate(entry, commands, data):
    """Check the wire format independently of the game's own decoder."""
    game, _, name, row = entry
    if game in cases.RED:
        return red_edm.validate(entry, commands, data)
    if game == "ps":
        return check_power(name, commands, data)

    count = len(commands) // blood_actions.QUEUED.size
    if game == "blood":
        magic, header, width = b"EDM\x1a\x6d\0", recording.HEADER, recording.WIDTH
    else:
        magic, header, width = b"NED\x1a\x83\0", NED_HEADER, NED_INPUT.size
    require(data.startswith(magic) and len(data) == header + count*width
            and struct.unpack_from("<II", data, 10) == (count, 1), "Invalid Blood EDM header or length")
    level = blood.recording(row["case"])[38:411]
    pos = 42 if game == "blood" else 40  # NBlood also stores two difficulty modifiers.
    require(data[38:40] == level[:2] and data[pos:pos+8] == level[2:10], "Wrong Blood scene or skill")
    if game == "notblood":
        # v131 GAMEOPTIONS and the local member of the eight player profiles.
        projectiles, = struct.unpack_from("<i", data, 1120)
        enemies, = struct.unpack_from("<i", data, 1125)
        settings = data[1130], enemies, projectiles, data[1161], data[1115] & 1, data[1434]
        require(settings == row["profile"], ("Wrong NotBlood EDM settings", settings))
    else:
        balance, = struct.unpack_from("<i", data, 1117)
        require(balance == row.get("balance", 0), "Wrong NBlood weapon balance")
    for i, cmd in enumerate(blood_actions.QUEUED.iter_unpack(commands)):
        pos = header + i*width
        if game == "blood":
            actual = recording.decode(data[pos:pos+width])
        else:
            sync, dx, forward, turn, strafe, buttons, dy, keys, use, weapon, look = NED_INPUT.unpack_from(data, pos)
            require(dx == dy == 0, ("Unexpected NotBlood input extension", i+1))
            actual = sync, forward, turn, strafe, buttons, keys, use, weapon, look
        require(actual == cmd, ("Wrong Blood EDM command", i+1, actual, cmd))
    return count


def verify(entry, commands, data, reference):
    require(reference.get("edm") == sha(data), ("EDM digest mismatch", entry[2]))
    require(validate(entry, commands, data) == reference["ticks"], "Wrong EDM tick count")
