from dataclasses import dataclass, field

from formats import RA, Room, demo, inp, mapname
from states import LAYOUT, regions


@dataclass
class Case:
    g: str
    name: str
    group: str
    description: str
    room: Room
    seq: list
    options: dict = field(default_factory=dict)
    goals: tuple = ()
    focus: int = 0

    def samples(self):
        items = regions(self.g)
        if self.focus:
            assert self.g == RA and self.focus == 1 and "peer" in self.options
            items[0] = (LAYOUT[RA][0] + 0x60F, items[0][1])
            items[2] = (LAYOUT[RA][3] + 44 * (len(self.room.sprites) - 1), 44)
        return items

    def files(self):
        name = mapname(self.g, self.options.get("episode", 0), self.options.get("level", 0))
        return demo(self.g, self.seq, **self.options), {name: self.room.serialize(self.g)}

    def src(self):
        import itertools

        options = dict(self.options)

        def compress(s):
            return [[len(list(v)), *k] for k, v in itertools.groupby(s)]

        return dict(
            game=self.g,
            id=self.name,
            group=self.group,
            scenario=self.description,
            inputs=compress(self.seq),
            peer=compress(options.pop("peer", [])),
            focus=self.focus,
            options=options,
            goals=self.goals,
        )


def coop_weapon(q, partner_fires):
    """RA's single-player weapon display consumes simulation RNG at the render rate.
    Use a genuine co-op recording. Sample the rider when it is the second player.
    """
    assert q.g == RA and len(q.seq) <= 1024
    q.options.update(peer=inp(1024), coop=1)
    q.room.spr(3845, x=-1500, y=2300, angle=0, z=-9728, tag=1)
    if partner_fires:
        q.focus = 1
        q.options["peer"] = q.seq
        q.seq = inp(1024)
        q.room.start = (-1500, 2300)
        q.room.sprites[-1].x = q.room.sprites[-1].y = 0
    return q
