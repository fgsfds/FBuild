"""Assertions against data read from the DOS simulation, without using the port."""

import operator
import re
from struct import unpack_from as u

from formats import DUKE_GAMES, PS, RA, RR
from states import d, h, triple, w


def channel(r, k):
    if k in ("x", "y", "z"):
        return r.pos["xyz".index(k)]
    if k in ("hp", "angle", "sector", "input", "tick", "seed"):
        return getattr(r, k)
    if k == "nextlevel":
        return r.nextlevel
    if k == "mode":
        return r.p[300 if r.g in DUKE_GAMES else {RR: 798, RA: 808}[r.g]]
    if k.startswith("other_"):
        return channel(r.other, k[6:])
    if k == "weapon":
        return h(r.p, 0x9C if r.g in DUKE_GAMES else {RR: 0xAC, RA: 0xB4, PS: 50}[r.g])
    if k.startswith("ammo"):
        return r.ammo[int(k[4:])]
    if k == "horizon":
        return d(r.p, 12)
    if k.startswith("p_"):
        return h(r.p, int(k[2:], 16))
    if k.startswith("u_"):
        return r.p[int(k[2:], 16)]
    if k.startswith("b_"):
        return r.parts[int(k[2])][int(k[4:], 16)]
    if k.startswith("film"):
        return h(r.p, 2)
    if k.startswith("anim"):
        return h(r.p, 4)
    if k.startswith("air"):
        return h(r.p, 14)
    if k.startswith("magic"):
        return h(r.p, 22)
    if k.startswith("keys"):
        return w(r.p, 20)
    if k.startswith("tag"):
        return h(r.sect(int(k[3:] or 0)), 31 if r.ps else 34)
    if k.startswith("floor"):
        return d(r.sect(int(k[5:] or 0)), 16 if r.ps else 8)
    if k.startswith("ceil"):
        return d(r.sect(int(k[4:] or 0)), 12 if r.ps else 4)
    if k.startswith("light"):
        return r.sect(int(k[5:] or 0))[21 if r.ps else 28]
    if k.startswith("over"):
        return h(r.wall(int(k[4:])), 16 if r.ps else 18)
    if k.startswith("wall"):
        return h(r.wall(int(k[4:])), 14 if r.ps else 16)
    if k.startswith("wextra"):
        return h(r.wall(int(k[6:])), 30)
    if k.startswith("wflag"):
        return w(r.wall(int(k[5:])), 20 if r.ps else 14)
    if k.startswith("count"):
        return sum(1 for i, m, s, b in r.actors() if s == int(k[5:]))
    if k.startswith("reserve"):
        # A parked RA vehicle stores the rider's remaining ammunition in owner.
        tile = int(k[7:])
        return sum(h(s, 30) for _, pic, _, s in r.actors() if pic == tile and s[20])
    if k.startswith("tile"):
        return sum(1 for i, m, s, b in r.actors() if m == int(k[4:]))
    if k == "enemycount":
        return sum(
            1
            for _, pic, stat, s in r.actors(18)
            if stat in (1, 2) and pic in (1680, 4162) and h(s, 42) > 0 and s[20] > 0
        )
    if k.startswith("sp"):
        index, attr = k[2:].split("_")
        s = r.sprite(int(index))
        if attr == "object":
            return h(s, 14), h(s, 26), w(s, 12), s[20]
        if attr == "activity":
            return (*triple(s), h(s, 26), h(s, 28), h(s, 42), s[20])
        if attr in ("x", "y", "z"):
            return d(s, "xyz".index(attr) * 4)
        if attr == "size":
            return s[17 if r.ps else 20]
        if attr == "pal":
            return s[15 if r.ps else 17]
        if attr == "flags":
            return w(s, 12)
        if attr == "shade":
            return u("<b", s, 14 if r.ps else 16)[0]
        return h(
            s,
            dict(pic=21, stat=35, hp=41, angle=23, sector=33)[attr]
            if r.ps
            else dict(pic=14, stat=26, hp=42, angle=28, sector=24, owner=30, tag=38, hi=40)[attr],
        )
    raise ValueError(k)


def reducevals(v, how):
    if how == "start":
        return v[0]
    if how == "end":
        return v[-1]
    if how == "max":
        return max(v)
    if how == "min":
        return min(v)
    if how == "range":
        return len(set(v)) - 1 if isinstance(v[0], tuple) else max(v) - min(v)
    if how == "distinct":
        return len(set(v))
    if how == "spent":
        return sum(max(0, x - y) for x, y in zip(v, v[1:]))
    if how == "gain":
        return sum(max(0, y - x) for x, y in zip(v, v[1:]))
    if how == "jumps":
        return sum(int(a >= v[12] - 3072 and b < v[12] - 3072) for a, b in zip(v, v[1:]))
    if how.startswith("has"):
        return int(int(how[3:]) in v)
    if how.startswith("at"):
        return v[int(how[2:]) - 1]
    raise ValueError(how)


comparisons = {
    ">": operator.gt,
    "<": operator.lt,
    ">=": operator.ge,
    "<=": operator.le,
    "=": operator.eq,
    "!=": operator.ne,
}


def checks(q, t):
    results = {}
    values = {}
    frames = list(t)
    for clause in q.goals:
        m = re.fullmatch(r"([\w]+)\.(\w+)(>=|<=|!=|=|>|<)(-?\d+)", clause)
        assert m, clause
        k, how, op, n = m.groups()
        if k not in values:
            values[k] = [channel(r, k) for r in frames]
        measured = reducevals(values[k], how)
        results[clause] = (measured, comparisons[op](measured, int(n)))
    return results
