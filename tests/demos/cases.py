from dataclasses import dataclass, field

from formats import RA, Room, demo, inp, mapname
from states import LAYOUT, LEVEL, PLAYER_STRIDE, regions


@dataclass
class Case:
    g: str
    name: str
    group: str
    description: str
    room: Room | None  # None plays the unmodified level in the installed archive.
    seq: list
    options: dict = field(default_factory=dict)
    goals: tuple = ()
    focus: int = 0
    shortcuts: tuple = ()  # one-based (tick, Rednukem command), against a numbered DOS selection
    script: str = ""
    watch: tuple = ()  # selected sprite slots outside the small-room snapshot
    render: bool = False  # replay the recorded DOS display timing for renderer-dependent simulation

    def samples(self):
        items = regions(self.g, self.room is None)
        if self.room:
            base, length = items[-2]
            walls = sum(len(s.vertices()) for s in self.room.sectors)
            items[-2] = (base, max(length, walls * 32))
        if "peer" in self.options:
            assert self.focus in (0, 1)
            first = [items[0], items[2]]
            second = [(LAYOUT[self.g][0] + PLAYER_STRIDE[self.g], items[0][1]), (0xFFFFFFFE, 44)]
            items[0], items[2] = second if self.focus else first
            items.extend(first if self.focus else second)
        if any(goal.startswith("nextlevel.") for goal in self.goals):
            items.append((LEVEL[self.g], 4))
        for slot in self.watch:
            items.append((LAYOUT[self.g][3] + 44 * slot, 44))
        return items

    def files(self):
        name = mapname(self.g, self.options.get("episode", 0), self.options.get("level", 0))
        maps = {name: self.room.serialize(self.g)} if self.room else {}
        if self.script:
            maps["BURST.CON"] = (self.script + "\r\n").encode("ascii")
        return demo(self.g, self.seq, **self.options), maps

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
            **({"shortcuts": self.shortcuts} if self.shortcuts else {}),
            **({"watch": self.watch} if self.watch else {}),
            **({"render": True} if self.render else {}),
            **({"script": self.script} if self.script else {}),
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
