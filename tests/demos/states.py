from struct import unpack_from as u

from formats import DUKE, DUKE_ADDONS, DUKE_GAMES, NAM, PS, RA, RR, WW2GI
from kit import ile

# DOS linear addresses are normalized to the start of Watcom data object 3.
# player (position origin), camera angle, player actor slot, sprite, sector, wall, RNG
LAYOUT = {
    DUKE: (0x85DEC, 0x70, 0xCA, 0x1558A4, 0x1CD2A4, 0x181AA4, 0x1D8EC4),
    NAM: (0x86A9C, 0x70, 0xCA, 0x155D24, 0x1CD724, 0x181F24, 0x1D9344),
    WW2GI: (0xA510C, 0x70, 0xCA, 0x175354, 0x1ECD54, 0x1A1554, 0x1F8974),
    RR: (0x8938C, 0x80, 0xDA, 0x156A34, 0x1CE434, 0x182C34, 0x1DA054),
    RA: (0x97794, 0x80, 0xE4, 0x172A1C, 0x1EB71C, 0x19FC1C, 0x1F861C),
    PS: (0x42804, None, 6, 0x1A2AC4, 0x2196C4, 0x1CEAC4, 0x7070),
}
LAYOUT.update(dict.fromkeys(DUKE_ADDONS, LAYOUT[DUKE]))


# Multiplayer demos interleave two independently simulated players. These
# offsets are relative to the same DOS data object as LAYOUT.
PLAYER_STRIDE = {**dict.fromkeys(DUKE_GAMES, 911), RR: 1439, RA: 1551}
LEVEL = {
    **dict.fromkeys((DUKE, *DUKE_ADDONS), 0xB99A3 + 904),
    NAM: 0xB9E23 + 904, WW2GI: 0xD9453 + 904, RR: 0xBBD87 + 968, RA: 0xC7953 + 1224,
}


def regions(g, stock=False):
    p, a, j, sp, sc, wall, rng = LAYOUT[g]
    if g in DUKE_GAMES:
        g = DUKE
    items = [
        (p, {DUKE: 0x17B, RR: 0x38B, RA: 0x3FB, PS: 64}[g]),
        (rng, 12 if g == PS else 4),
        (0xFFFFFFFF, 43 if g == PS else 44),
    ]
    if g == PS:
        items.extend([(0x427D4, 48), (0x42A04, 112), (0x123148, 32)])
    if not stock:
        items.extend(
            [(sc, (37 if g == PS else 40) * 12), (wall, 32 * 48), (sp, (43 if g == PS else 44) * 64)]
        )
    return items


def h(s, i):
    return u("<h", s, i)[0]


def w(s, i):
    return u("<H", s, i)[0]


def d(s, i):
    return u("<i", s, i)[0]


def triple(s, i=0):
    return u("<iii", s, i)


class Frame:
    def __init__(self, g, row, lo, extra=(), watch=()):
        self.g = g
        self.tick, self.input, self.left = u("<III", row)
        self.parts = [row[a:b] for a, b in lo]
        self.p, self.rand, self.spr = self.parts[:3]
        self.id = h(self.p, LAYOUT[g][2])
        self.ps = g == PS
        self.stock = len(self.parts) == (6 if self.ps else 3)
        if watch:
            self.watched = {k: row[a:b] for k, (a, b) in zip(watch, extra[-len(watch):], strict=True)}
            extra = extra[:-len(watch)]
        if len(extra) >= 2:
            self.other = Frame(g, row, [extra[0], lo[1], extra[1]])
        if len(extra) % 2:
            self.nextlevel = d(row, extra[-1][0])

    @property
    def pos(self):
        return triple(self.spr if self.ps else self.p)

    @property
    def hp(self):
        return h(self.p, 0) if self.ps else h(self.spr, 42)

    @property
    def angle(self):
        return h(self.spr, 23) if self.ps else h(self.p, LAYOUT[self.g][1])

    @property
    def sector(self):
        return h(self.spr, 33 if self.ps else 24)

    @property
    def ammo(self):
        g = DUKE if self.g in DUKE_GAMES else self.g
        return (
            u("<7h", self.p, 32)
            if self.ps
            else u(
                {DUKE: "<12h", RR: "<13h", RA: "<17h"}[g],
                self.p,
                {DUKE: 0x7E, RR: 0x8C, RA: 0x8C}[g],
            )
        )

    @property
    def seed(self):
        return [*u("<III", self.rand)] if self.ps else ile(self.rand, 0)

    def sprite(self, i):
        if self.stock:
            return self.watched[i]
        size = 43 if self.ps else 44
        return self.parts[-1][size * i : size * (i + 1)]

    def sect(self, i=0):
        size = 37 if self.ps else 40
        return self.parts[-3][size * i : size * (i + 1)]

    def wall(self, i):
        return self.parts[-2][i * 32 : i * 32 + 32]

    def actors(self, n=64):
        for i in range(n):
            s = self.sprite(i)
            stat = h(s, 35 if self.ps else 26)
            if 0 <= stat < 1024:
                yield i, h(s, 21 if self.ps else 14), stat, s

    def short(self):
        return dict(
            tick=self.tick,
            input=self.input,
            x=self.pos[0],
            y=self.pos[1],
            z=self.pos[2],
            angle=self.angle,
            sector=self.sector,
            hp=self.hp,
            seed=self.seed,
            ammo=list(self.ammo),
        )


class Trace:
    def __init__(self, g, out, stock=False, case=None):
        self.g = g
        self.out = out
        self.stock = stock
        self.data = memoryview((out / "trace.bin").read_bytes())
        self.stride = 12
        self.lo = []
        base = regions(g, stock)
        for _, n in case.samples() if case else base:
            self.lo.append((self.stride, self.stride + n))
            self.stride += n
        self.watch = case.watch if case else ()
        self.extra = self.lo[len(base):]
        self.lo = self.lo[:len(base)]
        assert len(self.data) % self.stride == 0, (out, len(self.data), self.stride)

    def __len__(self):
        return len(self.data) // self.stride

    def __getitem__(self, i):
        if i < 0:
            i += len(self)
        if not 0 <= i < len(self):
            raise IndexError(i)
        return Frame(self.g, self.data[i * self.stride : (i + 1) * self.stride], self.lo, self.extra, self.watch)

    def every(self, step=1):
        for i in range(0, len(self), step):
            yield self[i]
