"""Hand-authored paths in small original test rooms. One unit of input is one game tick."""

from cases import Case
from formats import (
    AIM,
    CENTER,
    CROUCH,
    DUKE,
    FIRE,
    JUMP,
    LEFT,
    LOOKDOWN,
    LOOKUP,
    PCROUCH,
    PFIRE,
    PJUMP,
    PS,
    RA,
    RIGHT,
    RR,
    RUN,
    TURN,
    Room,
    Sector,
    Wall,
    inp,
    key,
    strip,
)


def movement(g):
    ps = g == PS
    v = 80 if ps else 1230
    w = 140 if ps else 1980
    jump, duck, fire = (PJUMP, PCROUCH, PFIRE) if ps else (JUMP, CROUCH, FIRE)
    a = 8 if ps else 16

    def make(name, desc, seq, goal, room=None, group="movement", **options):
        return Case(
            g, name, group, desc, room or Room(), inp(14) + seq + inp(23), options, tuple(goal.split())
        )

    def move(n, x=v, y=0, **kw):
        return inp(n, x, y, **kw)

    yield make(
        "idle", "Standalone spawn, settle and idle", inp(92), "x.max=0 x.min=0 y.max=0 y.min=0 hp.min>0"
    )
    yield make(
        "walk-stop",
        "Walk forward then release the movement keys",
        move(39, v // 2),
        "x.end>1000 x.end<2000",
    )
    yield make(
        "run-coast",
        "Accelerate to a run and coast to a stop",
        move(38, w, b=0 if ps else RUN),
        "x.end>3700",
    )
    yield make(
        "reverse", "Retreat until the west wall stops the player", move(60, -v), "x.end<-1300 x.min>-2050"
    )
    yield make(
        "strafe-left", "Strafe to the left without turning", move(31, 0, -v), "y.end<-1750 x.end=0"
    )
    yield make("strafe-right", "Strafe right along a wall", move(68, 0, w), "y.end>2400 y.max<3073")
    yield make("diagonal", "Advance and strafe diagonally", move(30, v, v), "x.end>1500 y.end>1500")
    yield make(
        "brake-reverse", "Change direction at speed", move(25, w) + move(48, -w), "x.max>1800 x.end<-500"
    )
    yield make(
        "circle-strafe",
        "Turn as the direction of movement rotates through four quadrants",
        sum([move(16, x, y, a=a) for x, y in ((v, 0), (0, v), (-v, 0), (0, -v))], []),
        "x.max>650 y.max>650 angle.max>1600",
    )
    yield make(
        "turn-wrap",
        "Cross the angle wrap in both directions",
        inp(20, a=-a) + inp(45, a=a),
        "angle.max>1900 angle.end>500 angle.end<1000",
    )
    yield make(
        "jump-land",
        "Jump from rest and land on the starting floor",
        inp(12, b=jump) + inp(40),
        "z.min<-5500 z.range>3800",
    )
    yield make(
        "long-jump",
        "Run up, jump forward, and keep moving on landing",
        move(10, w) + move(19, w, b=jump) + move(15, w),
        "x.end>3200 z.range>3800",
    )
    yield make(
        "jump-release",
        "Release and press jump again after landing",
        inp(10, b=jump) + inp(45) + inp(10, b=jump) + inp(45),
        "z.jumps>=2",
    )
    yield make(
        "jump-held", "Hold the jump key through the first landing", inp(86, b=jump), "z.range>3800"
    )
    yield make(
        "duck-walk",
        "Walk while crouched then stand and advance",
        move(35, v, b=duck) + move(15),
        "x.end>900 anim.max>=5" if ps else "x.end>900 z.range>3600",
    )
    yield make(
        "crouch-release",
        "Crouch, hold, then jump from standing",
        inp(24, b=duck) + inp(12) + inp(16, b=jump) + inp(30),
        "z.range>4200",
    )
    yield make(
        "jump-low",
        "Jump under a low ceiling",
        inp(18, b=jump) + inp(34),
        "z.range>900 z.min>-16000",
        Room([Sector(ceil=-21600 if ps else -15500)]),
        "collision",
    )
    yield make(
        "face-wall",
        "Run straight into a solid wall",
        move(60, w),
        "x.end>700 x.max<1537",
        Room([Sector(x2=1536)]),
        "collision",
    )
    yield make(
        "wall-slide",
        "Hit a wall at an oblique angle and slide along it",
        move(46, w, v // 2),
        "x.end>700 x.max<1537 y.end>850",
        Room([Sector(x2=1536)]),
        "collision",
    )
    yield make(
        "corner-lock",
        "Drive diagonally into a right-angle corner",
        move(46, v, v),
        "x.end>800 y.end>800 x.max<1537 y.max<1537",
        Room([Sector(x2=1536, y2=1536)]),
        "collision",
    )
    yield make(
        "corner-exit",
        "Reverse out of a corner after sustained pressure",
        move(31, v, -v) + move(28, -v, v),
        "x.max>600 y.min<-600 x.end<600 y.end>-600",
        Room([Sector(x2=1280, y1=-1280)]),
        "collision",
    )
    yield make(
        "slanted-wall",
        "Slide against an angled boundary",
        move(46, w),
        "x.max<4600 y.range>260",
        Room([Sector(poly=((-2048, -3072), (1024, -3072), (4608, 3072), (-2048, 3072)))]),
        "collision",
    )
    yield make(
        "corridor",
        "Run along a narrow corridor while pressing the right wall",
        move(42, v, v),
        "x.end>1800 y.max<481",
        Room([Sector(y1=-480, y2=480)]),
        "collision",
    )
    yield make(
        "sector-cross",
        "Traverse four connected sectors in order",
        move(55, v),
        "sector.max=3 x.end>3400",
        strip([-2048, 768, 1600, 2600, 7000]),
        "geometry",
    )
    yield make(
        "sector-return",
        "Cross a sector boundary twice",
        move(26, v) + move(30, -v),
        "sector.max=1 sector.end=0",
        strip([-2048, 1024, 7000]),
        "geometry",
    )
    for nm, desc, z in [
        ("step-up", "Climb a short step", -2048),
        ("step-down", "Step down onto a lower floor", 3072),
        ("high-step", "Push against an unclimbable ledge", -18000),
    ]:
        r = strip([-2048, 1408, 8192])
        r.sectors[1].floor = z
        yield make(
            nm,
            desc,
            move(47, v),
            "sector.end=1 z.range>1100" if z > -10000 else "sector.max=0 x.max<1410",
            r,
            "geometry",
        )
    r = strip([-2048, 928 if g in (RR, RA) else 1344, 8192])
    r.sectors[1].floor = -4864 if g in (RR, RA) else -5888
    yield make(
        "ledge-jump",
        "Jump up onto a raised platform",
        move(5) + move(26, v, b=jump) + move(18),
        "sector.end=1 z.range>3800",
        r,
        "geometry",
    )
    r = strip([-2048, 1280, 8192])
    r.sectors[1].ceil = -5500
    yield make(
        "lintel",
        "Attempt to walk through a gap below standing height",
        move(48),
        "x.max<1281 sector.max=0",
        r,
        "geometry",
    )
    r = strip([-2048, 1408, 3072, 8192])
    r.sectors[1].floor = -2048
    r.sectors[2].floor = -4096
    yield make(
        "stairs-up", "Ascend a two-step stairway", move(69), "sector.end=2 z.range>2700", r, "geometry"
    )
    r = strip([-2048, 1408, 3072, 8192])
    r.sectors[1].floor = 3072
    r.sectors[2].floor = 6144
    yield make(
        "stairs-down", "Descend a two-step stairway", move(70), "sector.end=2 z.range>4000", r, "geometry"
    )
    for k, drop in [("fall-small", 6144), ("fall-medium", 26000), ("fall-large", 71000)]:
        r = strip([-2048, 1376, 9600])
        r.sectors[1].floor = drop
        yield make(
            k,
            "Run off a ledge with a drop of %d Build units" % drop,
            move(43) + inp(115),
            f"sector.max=1 z.range>{drop - 1500}"
            + ((" hp.min<800" if ps else " hp.min<100") if k == "fall-large" else ""),
            r,
            "gravity",
        )
    for sign in (-1, 1):
        r = Room([Sector(fs=2, fh=-16 if ps else sign * 340)])
        yield make(
            "slope-" + ("rise" if sign < 0 else "descend"),
            "Traverse a sloping floor along the Y axis",
            move(36, 0, -v if ps and sign > 0 else v),
            ("y.min<-1300 z.range>550" if ps and sign > 0 else "y.max>1300 z.range>550"),
            r,
            "geometry",
        )
    r = strip([-2048, 1536, 8192])
    r.walls[(0, 1)] = Wall(flags=1)
    r.walls[(1, 3)] = Wall(flags=1)
    yield make(
        "blocking-portal",
        "Try to pass a blocking two-sided wall",
        move(55),
        "x.max<1537 sector.max=0",
        r,
        "collision",
    )
    r = Room().spr(5 if ps else (1232 if g == DUKE else 74), x=1800, flags=1 | 256, size=24)
    yield make(
        "solid-sprite",
        "Walk into a blocking floor sprite",
        move(55),
        "x.end>200 x.max<1800",
        r,
        "collision",
    )
    if not ps:
        yield make("about-face", "Use the quick 180-degree turn", key(TURN) + inp(42), "angle.end=1024")
        yield make(
            "view-up-center",
            "Look up, then center the view",
            inp(14, b=LOOKUP) + inp(4) + key(CENTER) + inp(24),
            "horizon.range>20",
        )
        yield make(
            "view-down-center",
            "Look down, then center the view",
            inp(14, b=LOOKDOWN) + inp(4) + key(CENTER) + inp(24),
            "horizon.range>20",
        )
        yield make(
            "aim-toggle",
            "Switch to mouse aiming, pan and release aim",
            inp(13, b=AIM, h=3) + inp(11, b=AIM, h=-5) + inp(12),
            "horizon.range>10",
        )
        yield make(
            "lean-left",
            "Look left while walking forward",
            move(32, b=LEFT),
            "x.max>1300 " + ("p_78.min<-400" if g == DUKE else "p_88.min<-400"),
        )
        yield make(
            "lean-right",
            "Look right while strafing left",
            move(32, 0, -v, b=RIGHT),
            "y.min<-1300 " + ("p_78.max>400" if g == DUKE else "p_88.max>400"),
        )
    else:
        yield make(
            "batched-frames",
            "Play one, two and four simulation steps per input",
            inp(5, v, frames=4) + inp(6, v, frames=2) + inp(10, v, frames=1),
            "x.end>2600",
        )
        yield make(
            "empty-frames",
            "Interleave input records that advance zero simulation steps",
            sum((inp(1, -v, frames=0) + inp(1, v) for i in range(32)), []),
            "x.end>1900",
        )
        yield make(
            "pan-horizon",
            "Sweep through three view heights while turning",
            inp(12, h=34, a=3) + inp(16, h=-28, a=3) + inp(18, h=0, a=-2),
            "angle.max>150",
        )
