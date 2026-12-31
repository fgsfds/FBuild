"""Make a one-sector test room using the same v6 and v7 writers as the earlier DOS trials."""

from formats import DUKE, PS, Room, Sector, Wall

X, Y = 1232, 1072
near, far = -816, 3280
tiles = {"wh1": (9, 3, 20), "wh2": (191, 143, 22), "tw": (131, 150, 196)}


def box(game):
    ceiling, floor, wall = tiles[game]
    z = {"wh1": -12288, "wh2": -16384, "tw": -10752}[game]
    s = Sector(x1=near, x2=far, y1=Y - 2048, y2=Y + 2048, ct=ceiling, ft=floor, ceil=-40960, floor=0)
    r = Room(sectors=[s], start=(X, Y), angle=0, startz=z)
    r.walls = {(0, i): Wall(pic=wall) for i in range(4)}
    return r.serialize(DUKE if game == "wh2" else PS)
