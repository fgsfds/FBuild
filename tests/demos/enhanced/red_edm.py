"""Read 64-bit Rednukem EDM fixtures without launching the game or loading a GRP."""

import struct

import catalog
import controls
from formats import DUKE_ADDONS
from reference import require

# savehead_t, gamevar_t and input_t from the Windows x64 recorder.
HEADER = struct.Struct("<11s3BH2I4B2I32s4B256sI")
WALL = struct.Struct("<ii24x")
VARIABLE = struct.Struct("<qqQQ")
PER_ENTITY = 0x3
POINTER = 0x14A000  # GAMEVAR_PTR_MASK
INPUT = struct.Struct("<ihhiiB3x")
START_VARS = b"savegame_endBEG: EDuke32"
END_VARS = b"EOF: EDuke32"


def label(game, name):
    title = f"{game}/{name}"
    require(len(title.encode("ascii")) < 32, "Rednukem fixture name too long")
    return title


def chunk(data, pos):
    """A dfwrite_LZ4 block has a 32-bit compressed size, no frame header."""
    require(pos + 4 <= len(data), "Missing Rednukem block size")
    size, = struct.unpack_from("<I", data, pos)
    end = pos + 4 + size
    require(size and end <= len(data), "Truncated Rednukem block")
    return data[pos+4:end], end


def decode(block, size):
    """Bounded LZ4 block decoding for inputs and game variables in the offline audit."""
    def length(n):
        nonlocal pos
        if n == 15:
            while True:
                require(pos < len(block), "Truncated LZ4 length")
                extra = block[pos]
                pos += 1
                n += extra
                if extra < 255:
                    break
        return n

    pos = 0
    buf = bytearray()
    while pos < len(block):
        token = block[pos]
        pos += 1
        count = length(token >> 4)
        require(pos+count <= len(block) and len(buf)+count <= size, "Invalid LZ4 literals")
        buf.extend(block[pos:pos+count])
        pos += count
        if pos == len(block):
            break
        require(pos+2 <= len(block), "Missing LZ4 offset")
        distance, = struct.unpack_from("<H", block, pos)
        pos += 2
        count = length(token & 15) + 4
        require(0 < distance <= len(buf) and len(buf)+count <= size, "Invalid LZ4 match")
        # Overlapping copies repeat the source bytes.
        start = len(buf) - distance
        pattern = buf[start:start+count]
        buf.extend((pattern * ((count+distance-1)//distance))[:count])
    require(len(buf) == size, "Unexpected uncompressed Rednukem block size")
    return buf


def zero_block(size):
    # The bundled LZ4 writer encodes a zero buffer with one literal, a
    # distance-one match (minimum four bytes) and five trailing literals.
    full, tail = divmod(size - 1 - 4 - 15 - 5, 255)
    block = b"\x1f\0\1\0" + b"\xff"*full + bytes((tail, 0x50)) + bytes(5)
    return struct.pack("<I", len(block)) + block


EMPTY_QUOTES = zero_block(16384//8) + zero_block(16384*128)


def snapshot(data, room):
    # Check the actual level embedded in the EDM against the generated
    # room. An installed campaign map must never enter the fixture set.
    require(data.startswith(b"blK:udnt", HEADER.size) and room, "Expected a Rednukem test room")
    pos = data.find(b"blK:swsp", HEADER.size)
    require(pos >= 0 and pos+10 <= len(data), "Missing Rednukem map")
    vertices = [xy for sector in room.sectors for xy in sector.vertices()]
    require(struct.unpack_from("<H", data, pos+8)[0] == len(vertices), "Wrong Rednukem wall count")
    block, pos = chunk(data, pos+10)
    walls = decode(block, WALL.size*len(vertices))
    require(list(WALL.iter_unpack(walls)) == vertices, "EDM geometry differs from the authored room")
    for marker in (b"blK:scri", b"blK:anms", EMPTY_QUOTES):
        index = data.find(marker, pos)
        require(index >= pos, "Missing Rednukem snapshot section or nonempty CON text")
        pos = index + len(marker)
    _, pos = chunk(data, pos)  # local player state
    require(data.startswith(START_VARS, pos), "Invalid Rednukem game variable section")
    block, pos = chunk(data, pos+len(START_VARS))
    count, = struct.unpack("<I", decode(block, 4))
    require(0 < count <= 2048, "Invalid Rednukem game variable count")
    for _ in range(count):
        block, pos = chunk(data, pos)
        value, default, flags, pointer = VARIABLE.unpack(decode(block, VARIABLE.size))
        # gamevars.h. No process addresses in the label or value slots.
        require(not pointer and not (flags & PER_ENTITY and value)
                and not (flags & POINTER and (value or default)),
                "Rednukem fixture includes a game variable pointer")
        _, pos = chunk(data, pos)  # label
        if flags & PER_ENTITY:
            _, pos = chunk(data, pos)  # per-player or per-actor values
    block, pos = chunk(data, pos)
    require(not any(decode(block, 7*64)) and data.startswith(END_VARS, pos), "Unexpected saved level")
    return pos + len(END_VARS)


def validate(entry, commands, data):
    game, _, name, row = entry
    return validate_room(data, commands, label(game, name), DUKE_ADDONS.get(game, 0), catalog.authored(game)[row["case"]].room)


def validate_room(data, commands, expected_title, expected_episode, room):
    require(len(data) > HEADER.size, "Short Rednukem header")
    (magic, major, minor, width, version, user, script, threshold, diffs, compressed, sync,
     count, size, title, players, episode, level, skill, board, screenshot) = HEADER.unpack_from(data)
    require(magic == b"E32SAVEGAME" and (major, minor, width, version, user) == (1, 8, 8, 343, 0)
            and script and size and (threshold, diffs, compressed, sync) == (8, 1, 1, 3),
            "Invalid Rednukem EDM version or recording options")
    require(title == expected_title.encode("ascii").ljust(32, b"\0")
            and (players, episode, level, skill) == (1, expected_episode, 0, 2)
            and not any(board) and not screenshot, "Unexpected Rednukem fixture, map or settings")
    require(count > 1 and (count-1)*controls.COMMAND.size == len(commands), "Wrong Rednukem EDM length")
    pos = snapshot(data, room)
    inputs = controls.COMMAND.iter_unpack(commands)
    # EDM positions start at 1. The first snapshot is before command 60.
    tick = 0
    while tick < count-1:
        if tick:
            require(data.startswith(b"dIfF", pos) and pos+8 <= len(data)
                    and 0 < struct.unpack_from("<I", data, pos+4)[0] <= size,
                    "Missing or invalid Rednukem snapshot difference")
            _, pos = chunk(data, pos+8)
        require(data.startswith(b"sYnC", pos) and pos+6 <= len(data), "Missing Rednukem inputs")
        n, = struct.unpack_from("<H", data, pos+4)
        require(n == min(60 if tick else 59, count-1-tick), "Wrong Rednukem snapshot interval")
        block, pos = chunk(data, pos+6+n)  # one random seed byte per input
        for bits, x, y, turn, look, extra in INPUT.iter_unpack(decode(block, n*INPUT.size)):
            tick += 1
            require((x, y, bits, turn, look) == next(inputs) and extra == 0,
                    ("Wrong Rednukem EDM command", tick))
    require(data[pos:] == b"EnD!", "Wrong Rednukem EDM trailer or extra data")
    return tick
