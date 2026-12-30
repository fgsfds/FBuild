from cli import suite
from formats import PS, RA, demo


def parts(g, mode):
    if g == PS:
        which = ["sarcophagus-side", "sarcophagus"] if mode == "next" else ["sarcophagus"]
    else:
        which = ["exit", "jump-land", "pistol-hold"] if mode != "loop" else ["jump-land"] * 3
    found = {
        q.name: q
        for q in suite(["motion.movement", "exitcases.exits", "arms.weapons"], [g])
        if q.name in which
    }
    return [found[n] for n in which]


def playlist(g, mode):
    qs = parts(g, mode)
    files = {}
    if g == PS:
        b, m = qs[0].files()
        files.update(m)
        files["DEMO.VCR"] = qs[-1].files()[0]
        args = "/nosound" + (" /playback" if mode == "next" else "")
        count = 2
    else:
        for j, q in enumerate(qs):
            level = 0 if mode == "loop" else (3 if j == 2 and g == RA else j)
            b = demo(g, q.seq, level=level)
            files[f"DEMO{j + 1}.DMO"] = b
            files[f"E1L{level + 1}.MAP"] = q.room.serialize(g)
        b = files["DEMO1.DMO"]
        args = "/ns /nm" + (" /ni" if g == RA else "")
        count = 4
    return b, files, args, count
