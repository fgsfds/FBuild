"""Recover the complete #964 input prefix for a separate Blood 1.21 control."""

import json
import struct

from kit import EXPECTED, FIXTURES, ile, sha
from reference import require

FOLDER = FIXTURES / "reported/blood/964-e1m1"
DEMO = "PREFIX.DEM"


def reference():
    row = json.loads((EXPECTED / "blood-964.json").read_text(encoding="utf-8"))
    require(
        row["demo"] == DEMO and row["source"] == "TEST.DEM" and row["issue"] == 964,
        "Invalid #964 reference",
    )
    return row


def recording():
    row = reference()
    raw = (FOLDER / row["source"]).read_bytes()
    require(sha(raw) == row["source_sha256"], "Changed #964 NBlood attachment")
    control = (FOLDER / DEMO).read_bytes()
    require(control == dos_prefix_964(raw), "Changed #964 DOS control")
    return control


def dos_prefix_964(raw):
    """Derive a DOS 1.21 control from only the complete commands in #964.

    NBlood v108 wrote a last-weapon bit AND a padding bit (137 bits
    per command), but saved only 17 bytes per command. This particular
    file ends 93 bits into input 588. Do not synthesize the lost tail.
    """
    inputs = list(commands(raw))
    count = len(inputs)
    # The 38-byte network header is shared. Convert GAMEOPTIONS to its
    # legacy string widths and remove the port-only difficulty fields.
    legacy = bytearray(
        b"DEM\x1a\x15\x01" + raw[6:10] + struct.pack("<I", count) + raw[14:40] + raw[42:50]
    )
    for offset, width in ((50, 144), (306, 144), (562, 4), (566, 16), (822, 16), (1078, 39)):
        legacy.extend(raw[offset : offset + width])
    require(len(legacy) == 411, "Wrong #964 DOS header size")
    angle = 0
    for flags, forward, turn, strafe, buttons, keys in inputs:
        # DOS discards fractional Build angles at each update. Round the
        # cumulative heading, carrying the residual into the next turn.
        angle += turn
        whole = (angle + 32768) // 65536
        angle -= whole * 65536
        legacy.extend(
            struct.pack(
                "<IbhbIIIBb", flags, forward // 256, whole * 4, strafe // 256, buttons, keys, 0, 0, 0
            )
        )
    return bytes(legacy)


def commands(raw):
    """Read the v108 attachment without rounding on native recording checks."""
    header = 1382
    data = raw[header:]
    require(
        raw[:6] == b"EDM\x1a\x6c\x00" and ile(raw, 10) == 592 and len(data) == 592 * 17,
        "Wrong #964 source",
    )
    require(
        raw[38:42] == bytes((0, 3, 3, 3)) and raw[42:50] == bytes(8) and raw[50:55] == b"e1m1\0",
        "Wrong #964 map or skill",
    )
    count, tail = divmod(8 * len(data), 137)
    require((count, tail) == (587, 93), "Unexpected #964 command layout")
    for i in range(count):
        offset, shift = divmod(137 * i, 8)
        bits = int.from_bytes(data[offset : offset + 18], "little") >> shift
        flags = bits & 63
        forward, turn, strafe = struct.unpack(
            "<hih", ((bits >> 6) & ((1 << 64) - 1)).to_bytes(8, "little")
        )
        buttons = bits >> 70 & 63
        keys = bits >> 76 & 0xFFFF
        # The source never uses last-weapon, items, weapon changes or mouse look.
        require(
            not (forward % 256 or strafe % 256 or keys & 0x8000 or (bits >> 92 & ((1 << 45) - 1))),
            ("Unsupported #964 input", i),
        )
        yield flags, forward, turn, strafe, buttons, keys
