"""Generate original Build v6/v7 test rooms and native DOS input streams."""

from dataclasses import dataclass, field
from struct import pack

DUKE, RR, RA, PS = "duke", "rr", "ra", "ps"
NAM, WW2GI, VACA, NWINTER = "nam", "ww2gi", "vaca", "nwinter"
DUKE_ADDONS = {VACA: 2, NWINTER: 1}  # Zero-based campaign episode in the shipped CON.
DUKE_VARIANTS = (NAM, WW2GI, *DUKE_ADDONS)
DUKE_GAMES = (DUKE, *DUKE_VARIANTS)
TRIO = (DUKE, RR, RA)
GENERATED_GAMES = (*TRIO, PS, *DUKE_VARIANTS)
(
    JUMP,
    CROUCH,
    FIRE,
    UP,
    DOWN,
    RUN,
    LEFT,
    RIGHT,
    STEROID,
    LOOKUP,
    LOOKDOWN,
    NIGHT,
    MEDKIT,
    CENTER,
    HOLSTER,
    INVLEFT,
    KICK,
    AIM,
    HOLO,
    JET,
    INVRIGHT,
    TURN,
    USE,
    INV,
) = map(
    lambda b: 1 << b,
    (0, 1, 2, 3, 4, 5, 6, 7, 12, 13, 14, 15, 16, 18, 19, 20, 22, 23, 24, 25, 27, 28, 29, 30),
)
PJUMP, PUSE, PFIRE, PCROUCH = 1, 4, 8, 16


def weapon(n):
    return (n + 1) << 8


def pweapon(n):
    return (n + 1) << 13


def inp(n, x=0, y=0, b=0, a=0, h=0, item=-1, target=-1, frames=1):
    return [(x, y, b, a, h, item, target, frames)] * n


def key(bit, wait=1):
    return inp(1, b=bit) + inp(wait)


def demo(
    g,
    seq,
    level=0,
    episode=0,
    skill=2,
    monsters=0,
    respawn=0,
    respawn_items=0,
    respawn_inventory=0,
    aim=0,
    gear=None,
    peer=None,
    coop=0,
    ffire=1,
    peer_aim=None,
):
    if g == PS:
        player = (
            [1, 0, 0, -1, 0, 0, 0, -1, 0, -3, 0, 0, 0, 0, 0, 0]
            + [0] * 8
            + [0] * 7
            + [0] * 2
            + [0, 0, 0, 0, 0, 0, -1, 3]
        )
        if gear:
            for idx, v in gear.items():
                player[idx] = v
        hdr = pack("<B16h8B17h", level, *player)
        return hdr + b"".join(
            pack("<iiihHhBbiB11x", frames, x * 16384, y * 16384, a, b, target, 92 + h, item, 0, 0)
            for x, y, b, a, h, item, target, frames in seq
        )
    players = 1 if peer is None else 2
    count = max(1024 // players if g in (RR, RA) else 1, len(seq), len(peer or []))
    seq = seq + inp(count - len(seq))
    if players == 2:
        seq = list(zip(seq, peer + inp(count - len(peer))))
    else:
        seq = [(row,) for row in seq]
    hdr = pack(
        "<I6Bhh4I512s",
        count * players,
        117 if g in DUKE_GAMES else 108,
        episode,
        level,
        skill,
        coop,
        ffire,
        players,
        monsters,
        respawn,
        respawn_items,
        respawn_inventory,
        0,
        b"TESTER".ljust(32, b"\0") + b"PEER" if players == 2 else b"TESTER",
    )
    if g in DUKE_GAMES:
        hdr += bytes(132)
    hdr += bytes([aim])
    if players == 2:
        hdr += bytes([aim if peer_aim is None else peer_aim])
    blocks = []
    for j in range(0, count, 2520 // players):
        prev = bytes(10 * players)
        delta = bytearray()
        for row in seq[j : j + 2520 // players]:
            rec = b"".join(pack("<bbhhI", a, h, x, y, b) for x, y, b, a, h, *_ in row)
            delta.extend((v - t) & 255 for v, t in zip(rec, prev))
            prev = rec
        # Build's stored-block representation of one differential input chunk.
        blocks.extend(delta[k : k + 16380] for k in range(0, len(delta), 16380))
    return (
        hdr + b"".join(pack("<HHH", len(b) + 4, len(b), 0) + b for b in blocks)
    )


@dataclass
class Sector:
    x1: int = -2048
    x2: int = 8192
    y1: int = -3072
    y2: int = 3072
    floor: int = 0
    ceil: int = -32768
    tag: int = 0
    hi: int = 0
    extra: int = -1
    ft: int = None
    ct: int = None
    fs: int = 0
    cs: int = 0
    fh: int = 0
    ch: int = 0
    flags: int = 0
    poly: tuple = ()

    def vertices(self):
        return self.poly or (
            (self.x1, self.y1),
            (self.x2, self.y1),
            (self.x2, self.y2),
            (self.x1, self.y2),
        )


@dataclass
class Sprite:
    pic: int = 0
    x: int = 1024
    y: int = 0
    z: int = None
    sec: int = None
    tag: int = 0
    hi: int = 0
    angle: int = 1024
    pal: int = 0
    stat: int = 0
    flags: int = 0
    size: int = 32
    ys: int = 0
    shade: int = 0
    extra: int = -1
    clip: int = 32
    owner: int = -1
    xv: int = 0
    yv: int = 0
    zv: int = 0


@dataclass
class Wall:
    pic: int = None
    over: int = 0
    flags: int = 0
    tag: int = 0
    hi: int = 0
    pal: int = 0
    extra: int = -1
    shade: int = 0


@dataclass
class Room:
    sectors: list = field(default_factory=lambda: [Sector()])
    sprites: list = field(default_factory=list)
    walls: dict = field(default_factory=dict)
    start: tuple = (0, 0)
    angle: int = 0
    startz: int = None
    startsect: int = 0

    def spr(self, *args, **kw):
        self.sprites.append(Sprite(*args, **kw))
        return self

    def sector(self, x, y):
        return next(i for i, s in enumerate(self.sectors) if s.x1 <= x < s.x2 and s.y1 <= y < s.y2)

    def serialize(self, g):
        if g in DUKE_GAMES:
            g = DUKE
        ps = g == PS
        ct, ft, wt = {DUKE: (723, 814, 785), RR: (3835, 3773, 74), RA: (3835, 3773, 74), PS: (5, 5, 5)}[g]
        z = self.startz
        if z is None:
            z = self.sectors[self.startsect].floor - (8192 if ps else (38 if g == DUKE else 40) * 256)
        data = bytearray(
            pack("<4ihhH", 6 if ps else 7, *self.start, z, self.angle, self.startsect, len(self.sectors))
        )
        edges = {}
        for j, s in enumerate(self.sectors):
            v = s.vertices()
            n = len(v)
            for k, pt in enumerate(v):
                edge = (pt, v[(k + 1) % n])
                assert edge not in edges
                edges[edge] = (j, k, len(edges))
            wp = len(edges) - n
            c = s.ct if s.ct is not None else ct
            f = s.ft if s.ft is not None else ft
            if ps:
                data += pack(
                    "<HH4hii11B3h",
                    wp,
                    n,
                    c,
                    f,
                    s.ch,
                    s.fh,
                    s.ceil,
                    s.floor,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    s.cs,
                    s.fs,
                    0,
                    0,
                    0,
                    s.tag,
                    s.hi,
                    s.extra,
                )
            else:
                data += pack(
                    "<hhiiHHhhbBBBhhbBBBBBhhh",
                    wp,
                    n,
                    s.ceil,
                    s.floor,
                    s.cs,
                    s.fs,
                    c,
                    s.ch,
                    0,
                    0,
                    0,
                    0,
                    f,
                    s.fh,
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    s.tag,
                    s.hi,
                    s.extra,
                )
        data += pack("<H", len(edges))
        for (a, b), (j, k, index) in edges.items():
            ns, _, nw = edges.get((b, a), (-1, 0, -1))
            nxt = index - k + (k + 1) % len(self.sectors[j].vertices())
            w = self.walls.get((j, k), Wall())
            pic = wt if w.pic is None else w.pic
            if ps:
                data += pack(
                    "<ii5hbBH4B3h",
                    *a,
                    nxt,
                    ns,
                    nw,
                    pic,
                    w.over,
                    w.shade,
                    w.pal,
                    w.flags,
                    32,
                    16,
                    0,
                    0,
                    w.tag,
                    w.hi,
                    w.extra,
                )
            else:
                data += pack(
                    "<ii3hH2hb5B3h",
                    *a,
                    nxt,
                    nw,
                    ns,
                    w.flags,
                    pic,
                    w.over,
                    w.shade,
                    w.pal,
                    32,
                    16,
                    0,
                    0,
                    w.tag,
                    w.hi,
                    w.extra,
                )
        data += pack("<H", len(self.sprites))
        for s in self.sprites:
            sec = self.sector(s.x, s.y) if s.sec is None else s.sec
            xyz = s.x, s.y, self.sectors[sec].floor if s.z is None else s.z
            if ps:
                data += pack(
                    "<iiiHb4Bbb11h",
                    *xyz,
                    s.flags,
                    s.shade,
                    s.pal,
                    s.clip,
                    s.size,
                    s.ys or s.size,
                    0,
                    0,
                    s.pic,
                    s.angle,
                    s.xv,
                    s.yv,
                    s.zv,
                    s.owner,
                    sec,
                    s.stat,
                    s.tag,
                    s.hi,
                    s.extra,
                )
            else:
                data += pack(
                    "<iiiHhb5Bbb10h",
                    *xyz,
                    s.flags,
                    s.pic,
                    s.shade,
                    s.pal,
                    s.clip,
                    0,
                    s.size,
                    s.ys or s.size,
                    0,
                    0,
                    sec,
                    s.stat,
                    s.angle,
                    s.owner,
                    s.xv,
                    s.yv,
                    s.zv,
                    s.tag,
                    s.hi,
                    s.extra,
                )
        return bytes(data)


def strip(borders, **kw):
    return Room([Sector(x1=x, x2=y, **kw) for x, y in zip(borders, borders[1:])])


def mapname(g, episode=0, level=0):
    if g == VACA:
        if episode == 1:
            return f"VACADM{level + 1}.MAP"
        if episode == DUKE_ADDONS[VACA]:
            return "VACASL.MAP" if level == 7 else f"VACA{level + 1}.MAP"
    return f"LEV{level}.MAP" if g == PS else f"E{episode + 1}L{level + 1}.MAP"
