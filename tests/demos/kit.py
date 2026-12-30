import hashlib
from pathlib import Path
from struct import unpack_from as u
from typing import NamedTuple

PACKAGE = Path(__file__).resolve().parent
BASE = PACKAGE / "_work"
EXPECTED = PACKAGE / "expected"
FIXTURES = PACKAGE / "fixtures"
LOCAL = PACKAGE / "local"


class NativeGame(NamedTuple):
    exe: str
    archive: str


# This order is also the DOS observer's game ID table.
GAMES = dict(
    duke=NativeGame("DUKE3D.EXE", "DUKE3D.GRP"),
    rr=NativeGame("RR.EXE", "REDNECK.GRP"),
    ra=NativeGame("RA.EXE", "REDNECK.GRP"),
    ps=NativeGame("PS.EXE", "STUFF.DAT"),
    blood=NativeGame("BLOOD.EXE", "BLOOD.RFF"),
)


def home(g):
    return LOCAL / g


def grp(g):
    return home(g) / GAMES[g].archive


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def ile(b, i):
    return u("<I", b, i)[0]


def grplist(g):
    with grp(g).open("rb") as f:
        hdr = f.read(16)
        if hdr[:12] == b"KenSilverman":
            n = ile(hdr, 12)
            start = 16 + 16 * n
            for i in range(n):
                name, size = u("<12sI", f.read(16))
                yield name.rstrip(b"\0").decode("latin1").upper(), start, size
                start += size


def asset(g, name):
    if (home(g) / name).exists():
        return (home(g) / name).read_bytes()
    for nm, start, size in grplist(g):
        if nm == name.upper():
            with grp(g).open("rb") as f:
                f.seek(start)
                return f.read(size)
    raise FileNotFoundError(name)
