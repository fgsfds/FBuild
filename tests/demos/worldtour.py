"""Check frozen World Tour demos and vanilla play against Gearbox observations."""
import argparse
import json
import re
import shutil
import struct
import sys
import tempfile
import traceback
import zipfile
from pathlib import Path

from enhanced.red_edm import validate_room
import build
import controls
import frozen
import gearbox
import live
import ports
from formats import DUKE, Room, Sector, demo
from porttrace import HEADER, STRIDE
from reference import require

FIXTURES = Path(__file__).resolve().parent / "worldtour"
ENHANCED_FLAG = 1 << 2  # Rednukem kTourEnhanced in the EDM header
CASES = {}
ACTIONS = {}


def scenario(name, room, ticks, *, fire=(), keys=None, width=None, water=0):
    """All input edges use one-based simulation ticks, including the end of a hold."""
    require(name not in CASES and ticks > 0, name)
    if width:
        room.sectors[0].x2 = width
    room.sectors[0].tag = water
    buttons = [0]*ticks
    for start, end in fire:
        require(1 <= start <= end <= ticks, name)
        buttons[start-1:end] = [4]*(end-start+1)
    for tick, key in (keys or {}).items():
        require(1 <= tick <= ticks and not buttons[tick-1] and 1 <= key <= 13, name)
        buttons[tick-1] = key << 8
    ACTIONS[name] = buttons
    CASES[name] = room, ticks


def gun():
    return Room().spr(5134, x=128)


def shared_slot():
    return Room().spr(24, x=150).spr(5134, x=230)


def fly(weapon, x):
    return Room().spr(weapon, x=110).spr(5180, x=x)


# Pickups, shared weapon slots, input timing and the Incinerator projectile.
scenario("incinerator", gun().spr(5135, x=220), 96, fire=[(37, 78)])
scenario("ammo", Room().spr(5135, x=160), 54, keys={42: 10})
scenario("multipickup", Room().spr(5134, x=100, pal=1).spr(5135, x=160, pal=1), 42)
full = gun()
for x in (135, 150, 180, 195, 205, 215, 225, 235, 245):
    full.spr(5135, x=x)
scenario("maxammo", full, 75, fire=[(37, 56)])
scenario("deplete", gun(), 430, fire=[(37, 420)])
scenario("cooldown", gun(), 135, fire=[(37, 38), (53, 53), (56, 66), (73, 79), (93, 117)])
scenario("wall", gun(), 86, width=2800, fire=[(37, 42)])
scenario("water", gun(), 96, water=1, fire=[(37, 62)])
scenario("submerged", gun(), 96, water=2, fire=[(37, 78)])
scenario("toggle", Room().spr(24, x=180).spr(5134, x=280), 130, keys={41: 10, 76: 10, 111: 10})
scenario("dual", Room().spr(5134, x=130).spr(24, x=210), 166, keys={45: 10, 80: 2, 109: 10, 138: 10})
scenario("weaponpair", Room().spr(24, x=160).spr(5134, x=220), 199,
         fire=[(50, 58), (115, 128), (171, 190)], keys={79: 10, 143: 10})
scenario("wheel", Room().spr(24, x=180).spr(5134, x=280), 160, keys={39: 10, 71: 12, 103: 11, 135: 13})
scenario("wheelmulti", shared_slot(), 150, keys={39: 12, 50: 12, 93: 11, 107: 11})
scenario("wheelburst", shared_slot(), 175, keys={42: 11, 51: 11, 67: 11, 75: 12, 79: 11, 108: 12, 129: 12, 140: 12})
scenario("wheelfire", shared_slot(), 145, fire=[(48, 57), (94, 100)], keys={40: 11, 80: 12, 110: 11})
scenario("wheeldirect", shared_slot(), 155, keys={40: 11, 48: 2, 86: 11, 92: 10, 110: 12})
scenario("alternate", shared_slot(), 170, keys={40: 13, 77: 13, 118: 13})
scenario("wheelshrink", Room().spr(25, x=125).spr(45, x=190).spr(24, x=220).spr(5134, x=240),
         197, keys={40: 11, 85: 11, 120: 11, 160: 11})

# Fire, lava, smoke and interactions with the original cast.
scenario("lifetime", gun(), 425, fire=[(37, 42)])
scenario("placedlava", Room().spr(5304, x=512), 120)
scenario("lavahurt", gun().spr(2000, x=6440), 147, fire=[(37, 42)])
scenario("lavatrooper", Room().spr(5304, x=605).spr(1680, x=890), 147)
scenario("embers", Room().spr(5173, x=2000).spr(5143, x=2450).spr(5371, x=3100)
         .spr(5360, x=4000).spr(5367, x=4400), 190)
scenario("burn", gun().spr(1680, x=2048), 82, fire=[(37, 78)])
scenario("corpse", gun().spr(1680, x=2048), 210, fire=[(37, 42)])
scenario("watertroop", gun().spr(1680, x=2440), 112, fire=[(37, 60)], water=1)
scenario("fireballnear", gun().spr(1680, x=1350), 98, fire=[(37, 41)], width=1900)
for name, tile in (("burnpig", 2000), ("burnliz", 2120), ("burncommander", 1920), ("burnocta", 1820),
                   ("burnbeast", 4610), ("burnboss", 5310)):
    scenario(name, gun().spr(tile, x=3000), 106, fire=[(37, 99)])

# Firefly flight, attack modes, immunities and death. A pit keeps the flying
# actor high enough above its floor to use the long-range attack naturally.
scenario("firefly", Room().spr(5180, x=3000), 90)
scenario("fireflylong", Room().spr(5180, x=3000), 135)
scenario("fireflyfar", Room().spr(5180, x=6000), 220, width=10000)
scenario("flight", Room().spr(5180, x=6500), 192, width=20500)
scenario("flypit", Room([Sector(x2=2000), Sector(x1=2000, x2=32000, floor=16384)]).spr(5180, x=14025), 470)
scenario("doublefly", Room().spr(5180, x=3000, y=180).spr(5180, x=3900, y=-450), 124)
scenario("fireflywater", Room().spr(5180, x=3000), 142, water=2)
scenario("fireflypistol", Room().spr(5180, x=3000), 110, fire=[(24, 109)])
scenario("fireflyfreeze", Room().spr(24, x=160).spr(5180, x=4000), 134, fire=[(39, 105)])
scenario("frozen", fly(24, 2500), 297, fire=[(40, 114)])
scenario("fireflyshrink", fly(25, 4000), 150, fire=[(38, 140)])
scenario("expand", Room().spr(25, x=110).spr(45, x=170).spr(5180, x=2350), 103, fire=[(83, 103)], keys={49: 7})
scenario("fireflyrpg", fly(23, 4000), 130, fire=[(38, 95)])
scenario("bullets", Room().spr(22, x=120).spr(5180, x=3100), 154, fire=[(41, 144)])
scenario("fireflydeath", gun().spr(5180, x=3000), 169, fire=[(37, 81)])
scenario("ammodrop", gun().spr(5180, x=1993), 120, fire=[(39, 106)])
scenario("splatfly", gun().spr(5180, x=1920), 113, width=2470, fire=[(37, 88)])

# Cycloid Incinerator and the Episode 5 stay-put and palette variants.
scenario("cycloid", Room().spr(5310, x=16000), 158, width=22000)
scenario("bossnear", Room().spr(5310, x=5300), 154, width=11000)
scenario("bossfar", Room().spr(5310, x=23000), 228, width=31000)
for name, tile, palette in (("boss2stay", 2711, 22), ("boss3stay", 2761, 21), ("boss5stay", 5311, 0),
                            ("boss5pal", 5310, 21)):
    scenario(name, Room().spr(tile, x=6750, pal=palette), 88, width=12500)
scenario("bossballs", Room().spr(5310, x=7800).spr(5173, x=2700, y=-2300), 210, width=15500, fire=[(49, 49)])
scenario("summon", Room().spr(5310, x=8240).spr(5173, x=2700, y=-2300), 290, width=15500, fire=[(50, 50)])
scenario("pistolboss", Room().spr(5310, x=6500), 92, width=10500, fire=[(36, 75)])
scenario("bossshrink", Room().spr(25, x=120).spr(5310, x=4950, pal=21), 198, width=10500, fire=[(37, 123)])
scenario("bossice", Room().spr(24, x=115).spr(5310, x=5100, pal=21), 163, width=11000, fire=[(37, 119)])
scenario("bossdeath", Room().spr(23, x=115).spr(44, x=215).spr(5310, x=8400, pal=21),
         240, width=14500, fire=[(37, 207)])
scenario("commentary", Room().spr(5294, x=512).spr(5295, x=1024), 40)
scenario("plates", Room().spr(3, x=600, pal=1, tag=5).spr(3, x=900, pal=2, tag=5), 40)

# Episode 5 palette variants and enemy rockets. Stop at the fatal hit.
scenario("fireflypal", Room().spr(5180, x=3500, pal=21), 130)
for name, tile, palette, ticks in (("battlelord", 2630, 21, 127), ("overlord", 2710, 21, 72),
                                    ("overlordstay", 2711, 21, 41), ("cycloidpal", 2760, 21, 81),
                                    ("cycloidlarge", 2760, 22, 81)):
    scenario(name, gun().spr(tile, x=4950, pal=palette), ticks, width=11500, fire=[(37, min(94, ticks))])
scenario("bosswater", Room().spr(5310, x=5300), 128, width=11000, water=2)
scenario("flyburn", Room().spr(5304, x=1890).spr(5180, x=2250), 103)
scenario("icyfly", fly(24, 2500), 136, fire=[(40, 65), (100, 111)], keys={73: 2})

# Near-wall combat exercises splat placement and the following CON random branches.
for name, tile, x, width, ticks in (("flywall", 23, 2870, 3010, 118), ("wallclose", 23, 1900, 2100, 44),
                                    ("wallbullet", 22, 2870, 3010, 81), ("wallspray", 28, 2870, 3020, 81)):
    scenario(name, Room().spr(tile, x=130).spr(5180, x=x), ticks, width=width, fire=[(40, min(ticks, 46))])

# Depletion of the two weapons on 0 is deliberately asymmetric.
scenario("sharedempty", shared_slot(), 421, fire=[(37, 402)])
scenario("reversedempty", Room().spr(5134, x=100).spr(24, x=185), 164, fire=[(37, 145)], width=25000)
arsenal = Room()
for index, tile in enumerate((28, 22, 23, 26, 25, 45, 29, 27, 24, 5134)):
    arsenal.spr(tile, x=100+index*15)
scenario("wheelall", arsenal, 532, keys={41+40*i: 12 for i in range(12)})
scenario("wheelback", arsenal, 532, keys={41+40*i: 11 for i in range(12)})

# Fight the full 6,000 HP Cycloid Incinerator with ordinary Devastator
# pickups. The sector boundary confines the stay-put version as it wakes.
for name, tile, x in (("battlerun", 5310, 17500), ("battlestayfull", 5311, 15000)):
    arena = Room([Sector(x2=x-1300), Sector(x1=x-1300, x2=x+1500)]).spr(29, x=105)
    for i in range(7):
        arena.spr(42, x=145+10*i)
    scenario(name, arena.spr(tile, x=x), 450, fire=[(37, 430)])


def commands(name, ticks):
    require(ticks == len(ACTIONS[name]), (name, ticks))
    for bits in ACTIONS[name]:
        yield controls.COMMAND.pack(0, 0, bits, 0, 0)


def original_buttons(name):
    recordings = json.loads((FIXTURES / "gearbox-inputs.json").read_bytes())
    require(recordings.keys() == CASES.keys(), "Missing or unexpected Gearbox recordings")
    buttons = gearbox.recorded_buttons(recordings[name], CASES[name][1])
    require(buttons == [10 << 8 if bits == 13 << 8 else bits for bits in ACTIONS[name]],
            (name, "Gearbox keys differ from the EDM controls"))
    return buttons


def prepare_room(root, label, room, level, *, preference=True):
    wd = root / label
    wd.mkdir()
    args = ports.runtime(root / "empty", wd, "rednukem")
    args += ["-gamegrp", "EPISODE5BOSS.CON"]
    ports.write_config(wd, "rednukem", ports.CONFIG.format(width=640, height=480))
    # Disable assisted shots in the disposable profile, matching the retail test profile.
    (wd / "config/autoexec.cfg").write_text(f"cl_autoaim 0\ncl_vanilla {int(preference)}\n", encoding="ascii")
    (wd / "maps").mkdir()
    (wd / f"maps/E5L{level}.map").write_bytes(room.serialize(DUKE))
    return wd, args


def run_case(root, name, action, *, enhanced=False, recording=None, alternate=False):
    room, ticks = CASES[name]
    reading = action == "read"
    # Force playback to override the opposite preference in both directions.
    preference = enhanced if reading else not enhanced
    label = f"{name}-{action}"
    if enhanced:
        label += "-enhanced"
    elif recording:
        label += "-fresh"
    elif alternate:
        label += "-alt"
    wd, args = prepare_room(root, label, room, 1, preference=preference)
    env = live.environment(CC_CONTROL=action, CC_WORLD_TOUR=1, CC_RATE=1, CC_TICKS=ticks,
                           CC_EXPECT_VANILLA=int(not enhanced), CC_VANILLA_PREF=int(preference))
    target = gearbox.primary(room)
    if target is not None:
        env["CC_SLOT2"] = str(target)
    if action == "play" and not alternate:
        stream = b"".join(controls.COMMAND.pack(0, 0, bits, 0, 0) for bits in original_buttons(name))
    else:
        stream = b"".join(commands(name, ticks))
    if reading:
        source = recording or FIXTURES / (name + ".edm")
        shutil.copyfile(source, wd / controls.EDM)
        args += ["-playback", controls.EDM + ":0"]
    else:
        (wd / "commands.bin").write_bytes(stream)
        args += ["-episode", "5", "-level", "1", "-skill", "2"]
        if action == "write":
            args += ["-record", controls.EDM]
    reason = ports.execute(wd, args, env)
    require(not reason, (name, reason, wd))
    raw = (wd / "port-trace.bin").read_bytes()
    require(len(raw) == STRIDE*ticks, (name, len(raw)//STRIDE))
    entry = (DUKE, "gameplay", name, {"ticks": ticks})
    controls.check_commands(entry, raw, stream)
    if not enhanced:
        check(name, list(HEADER.iter_unpack(raw)))
    events = (wd / "port-events.txt").read_text().splitlines()
    if reading:
        require(f"end 0 {ticks} {ticks} 0 0 edm" in events and not controls.numbers(events, "unsynced"),
                (name, events))
        require(controls.numbers(events, "snapshot") == [(i, 0) for i in range(60, ticks+1, 60)],
                (name, "Wrong snapshot sequence", events))
    elif action == "write":
        controls.check_recording(entry, wd, raw, events, extra_sync_flags=ENHANCED_FLAG if enhanced else 0)
    else:
        require(f"end 0 {ticks} {ticks} 0 0 live" in events, (name, events))
    return raw, wd / controls.EDM


def references():
    data = json.loads((FIXTURES / "gearbox.json").read_text(encoding="ascii"))
    require(data.keys() == CASES.keys() and all(len(bytes.fromhex(value)) == 32 for value in data.values()),
            "Missing or invalid World Tour retail baselines")
    return data


def check(name, frames):
    room, ticks = CASES[name]
    require(len(frames) == ticks and all(row[73:75] == (len(room.sectors), 4) and row[56] == 0 for row in frames),
            (name, "Unexpected room, episode, input settings or duration"))
    target = gearbox.primary(room)
    states = [gearbox.fbuild_state(row, target) for row in frames]
    last = states[-1]
    peak = {key: max(row[key] for row in states) for key in gearbox.COUNTERS}
    switches = {
        "toggle": [(7, 12), (41, 9), (76, 12), (111, 9)],
        "dual": [(7, 9), (45, 12), (80, 1), (109, 12), (138, 9)],
        "wheel": [(7, 12), (97, 0), (129, 12)],
        "wheelmulti": [(7, 12), (76, 1), (133, 12)],
        "wheelburst": [(7, 12), (101, 1), (166, 0)],
        "wheelfire": [(7, 12), (48, 9), (94, 12), (136, 9)],
        "wheeldirect": [(7, 12), (48, 1), (92, 9), (136, 1)],
        "wheelshrink": [(7, 12), (66, 9), (111, 11), (146, 6), (186, 1)],
        "alternate": [(7, 12), (77, 9), (118, 12)],
        "weaponpair": [(7, 12), (79, 9), (143, 12)],
        "deplete": [(7, 12), (401, 1)],
        "sharedempty": [(7, 12), (401, 9)],
        "reversedempty": [(7, 9), (138, 1)],
        "icyfly": [(7, 9), (73, 1)],
        "wheelall": [(7, 12), (9, 5), (67, 6), (107, 11), (147, 7), (187, 8), (227, 9),
                     (267, 12), (307, 0), (347, 1), (387, 2), (427, 3), (467, 4), (507, 5)],
        "wheelback": [(7, 12), (9, 5), (67, 4), (107, 3), (147, 2), (187, 1), (227, 0),
                      (267, 12), (307, 9), (347, 8), (387, 7), (427, 11), (467, 6), (507, 5)],
    }
    # The recorder finalizes at death. Pin the fatal hit, without adding
    # unrecorded inputs during the following death animation.
    if name in ("fireflylong", "fireflyfreeze", "expand", "splatfly", "bossnear", "bossballs",
                "overlord", "overlordstay", "cycloidpal", "cycloidlarge", "wallclose"):
        require(states[-2]["hp"] > 0 and last["hp"] <= 0, (name, "Expected fatal hit on last tick"))
    if name in switches:
        actual = gearbox.transitions(states, "weapon")
        require(actual == [[1, 1]] + [list(pair) for pair in switches[name]], (name, actual))
    if name == "incinerator":
        require(gearbox.transitions(states, "ammo") == [[1, 0], [7, 50], [41, 49], [56, 48], [71, 47]]
                and peak["fireball"] == 5 and peak["lava"] == 3, name)
    elif name == "ammo":
        require(last["ammo"] == 25 and last["weapon"] == 1 and not peak["fireball"], name)
    elif name == "multipickup":
        require(not last["ammo"] and last["weapon"] == 1 and not peak["gun_pickup"] and not peak["ammo_pickup"], name)
    elif name == "maxammo":
        require(gearbox.transitions(states, "ammo") == [[1, 0], [7, 99]] and peak["lava"] == 2
                and gearbox.transitions(states, "ammo_pickup") == [[1, 9], [7, 6], [41, 5], [56, 4]], name)
    elif name in ("sharedempty", "reversedempty"):
        require(last["ammo"] == (0 if name == "sharedempty" else 25), name)
    elif name == "cooldown":
        require(gearbox.transitions(states, "ammo") == [[1, 0], [7, 25], [54, 24], [74, 23], [94, 22], [109, 21]], name)
    elif name == "submerged":
        require(last["weapon"] == 12 and last["ammo"] == 25 and not peak["fireball"] and not peak["lava"], name)
    elif name in ("wall", "water"):
        require(peak["fireball"] and not peak["lava"], name)
    elif name == "lifetime":
        require(peak["lava"] and peak["splash"] and peak["bubble"] and not last["lava"], name)
    elif name == "placedlava":
        require(last["hp"] == 79 and peak["onfire"] and peak["bubble"], name)
    elif name == "lavahurt":
        require(peak["lava"] and peak["onfire"] and last["actor"][2] == 16, name)
    elif name == "embers":
        require(all(peak[key] and not last[key] for key in ("splash", "whisp", "smoke", "shrink", "grow")), name)
    elif name in ("burn", "corpse", "burnpig", "burnliz", "lavatrooper", "watertroop", "fireballnear"):
        require(last["corpse"] and not last["actor"][0], name)
    elif name == "burnboss":
        require(0 < last["actor"][2] < 6000 and not peak["onfire"], name)
    elif name in ("burncommander", "burnocta", "burnbeast"):
        require(peak["onfire"] and last["actor"][2] < states[0]["actor"][2], name)
    elif name == "firefly":
        require(peak["flame"] and last["hp"] == 93 and last["actor"][2] == 50, name)
    elif name in ("fireflypal", "fireflyfar"):
        require(peak["flame"] and last["hp"] == 84 and last["actor"][2] == 50, name)
        if name == "fireflyfar":
            require(states[22]["actor"][1] == 2 and states[23]["actor"][1] == 1
                    and peak["shrink"] and last["actor"][3] < 1024, name)
    elif name == "flyburn":
        require(peak["lava"] and peak["onfire"] and last["hp"] == 64 and last["actor"][2] == 50, name)
    elif name == "icyfly":
        require(last["actor"][:3] == (5180, 1, 0) and not last["wings"], name)
    elif name in ("flywall", "wallclose", "wallbullet", "wallspray"):
        require(peak["splat"] == {"flywall": 2, "wallclose": 0, "wallbullet": 9, "wallspray": 28}[name], name)
        if name in ("flywall", "wallclose"):
            require(peak["rocket"] and not last["firefly"], name)
        else:
            require(last["actor"][2] == (19 if name == "wallbullet" else -32), name)
    elif name == "doublefly":
        require(peak["firefly"] == 2 and peak["flame"] and last["hp"] == 4, name)
    elif name == "fireflywater":
        require(last["hp"] == 100 and peak["shrink"] and not peak["flame"], name)
    elif name in ("fireflypistol", "fireflyfreeze", "fireflyrpg", "fireflyshrink"):
        require(peak["shrink"] and all(row["actor"][2] == 50 for row in states), name)
    elif name == "frozen":
        require(states[52]["actor"][2] == 7 and states[53]["actor"][2] == 0 and not last["wings"], name)
    elif name == "expand":
        require(last["weapon"] == 11 and last["actor"][2] == 8, name)
    elif name in ("fireflydeath", "ammodrop", "bullets", "splatfly"):
        require(peak["firefly"] and peak["wings"] and not last["firefly"] and not last["wings"], name)
        if name == "ammodrop":
            require(gearbox.transitions(states, "ammo_pickup") == [[1, 0], [57, 1]], name)
    elif name == "flight":
        require(peak["wings"] and peak["shrink"] and peak["grow"], name)
    elif name == "flypit":
        require(states[371]["fireball"] and last["hp"] == 66 and not peak["lava"], name)
    elif name == "summon":
        require(peak["firefly"] == 3 and peak["wings"] == 3, name)
    elif name == "cycloid":
        require(states[61]["actor"][1] == 2 and states[62]["actor"][1] == 1
                and last["actor"][2:4] == (6000, 4232) and not peak["flame"], name)
    elif name == "bossballs":
        require(peak["flame"] and peak["fireball"] and peak["lava"] and last["hp"] == 0, name)
    elif name in ("boss2stay", "boss3stay", "boss5stay"):
        require(last["actor"][0] == states[0]["actor"][0]-1 and last["actor"][2] > 0, name)
    elif name in ("bossfar", "boss5pal"):
        require(peak["flame"] == 16 and last["actor"][2] == (1000 if name == "boss5pal" else 6000), name)
    elif name in ("bossshrink", "bossice", "pistolboss"):
        require(last["actor"][2] == {"bossshrink": 1000, "bossice": 561, "pistolboss": 5940}[name], name)
    elif name == "battlelord":
        require(last["hp"] == 20 and last["actor"][2] == 873, name)
    elif name in ("overlord", "overlordstay", "cycloidpal", "cycloidlarge"):
        require(peak["rocket"] == (3 if name == "overlord" else 2) and
                last["actor"][2] == {"overlord": 933, "overlordstay": 1000,
                                     "cycloidpal": 899, "cycloidlarge": 4399}[name], name)
    elif name in ("battlerun", "battlestayfull"):
        fatal, health, rockets, fallen = (376, -24, 17, 446) if name == "battlerun" else (366, -11, 16, 437)
        require(states[0]["actor"][2] == 6000 and states[fatal-2]["actor"][2] > 0
                and states[fatal-1]["actor"][2] == health and last["hp"] == 100
                and peak["rocket"] == rockets and peak["flame"] == 16
                and gearbox.transitions(states, "weapon") == [[1, 1], [7, 7], [338, 1]]
                and gearbox.transitions(frames, 89) == [[1, 257], [fallen, 0]], name)
    elif name == "bosswater":
        require(last["actor"][2] == 6000 and last["hp"] == 100 and not peak["flame"] and not peak["fireball"], name)
    elif name == "bossdeath":
        require(last["actor"][2] <= 0 and last["hp"] > 0, name)
    elif name == "commentary":
        require(not peak["commentary"], name)
    elif name == "plates":
        require(all(row["plate"] == 1 for row in states), name)
    # Pin vanilla gameplay and the frozen EDM to the independent retail run.
    # Never rewrite these references or verified EDMs from FBuild output.
    actual = gearbox.signature(states)
    require(actual == references()[name], (name, "Gearbox baseline mismatch", actual))


def map_exits(data):
    """Read only the nuke button palette and destination from a local Build v7 or v8 map."""
    require(len(data) >= 22 and struct.unpack_from("<I", data)[0] in (7, 8), "Expected a Build v7 or v8 map")
    offset = 20
    for stride in (40, 32):
        require(offset+2 <= len(data), "Truncated map geometry")
        offset += 2 + struct.unpack_from("<H", data, offset)[0]*stride
    require(offset+2 <= len(data), "Missing map sprites")
    count = struct.unpack_from("<H", data, offset)[0]
    offset += 2
    require(offset+44*count <= len(data), "Truncated map sprites")
    # spritetype offsets 14, 17 and 38 are picnum, pal and lotag.
    return {(pal, tag) for pic, pal, tag in struct.iter_unpack("<14xhxB20xh4x", data[offset:offset+44*count])
            if pic == 142}


def live_room(root, label, room, level, buttons, target):
    wd, args = prepare_room(root, label, room, level)
    args += ["-episode", "5", "-level", str(level), "-skill", "2"]
    (wd / "commands.bin").write_bytes(b"".join(buttons))
    env = live.environment(CC_CONTROL="play", CC_WORLD_TOUR=1, CC_TICKS=len(buttons), CC_SLOT2=target,
                           CC_EXPECT_VANILLA=1, CC_VANILLA_PREF=1)
    reason = ports.execute(wd, args, env)
    require(not reason, (wd, reason))
    frames = list(HEADER.iter_unpack((wd / "port-trace.bin").read_bytes()))
    require(len(frames) == len(buttons) and all(row[74] == 4 for row in frames), (label, "Incomplete playback"))
    return frames, (wd / "port-events.txt").read_text().splitlines()


def check_exits(root, source):
    # Use the installed exits' palette and tag in a minimal room. These
    # commands are live checks because the recorder stops during the punch,
    # before the destination is selected. No retail map is written to an EDM.
    for level, pal, tag, destination in ((4, 0, -1, 5), (4, 14, 8, 8), (8, 14, 5, 5)):
        filename = f"maps/E5L{level}.map"
        require((pal, tag) in map_exits((source / filename).read_bytes()), (filename, pal, tag))
        room = Room([Sector(x2=768)]).spr(142, x=705, z=-5632, flags=80, tag=tag, pal=pal, size=20)
        buttons = [controls.COMMAND.pack(0, 0, (1 << 29) if tick == 24 else 0, 0, 0) for tick in range(1, 81)]
        frames, _ = live_room(root, f"exit-{level}-{destination}", room, level, buttons, 0)
        require(gearbox.transitions(frames, 55) == [[1, 4], [80, 8]]
                and gearbox.transitions(frames, 57) == [[1, level-1], [80, destination-1]]
                and gearbox.transitions(frames, 82) == [[1, 142], [30, 143], [38, 144], [63, 145]],
                (filename, "Wrong exit sequence", destination))
    print("PASS E5L4 normal and secret exits, E5L8 return", flush=True)


def check_finale(root):
    # Run the same fight in the final map slot. The EDM covers the death
    # animation. Continue past it here to exercise G_EndOfLevel as well.
    name = "battlerun"
    room, ticks = CASES[name]
    buttons = list(commands(name, ticks)) + [bytes(controls.COMMAND.size)]*(497-ticks)
    frames, events = live_room(root, "finale", room, 7, buttons, gearbox.primary(room))
    require(gearbox.transitions(frames, 55) == [[1, 4], [497, 8]]
            and frames[374][84] > 0 and frames[375][84] <= 0
            and controls.only(events, "exit")[:5] == (0, 4, 7, 8, 1)
            and controls.only(events, "spawn")[:5] == (2, 4, 7, 1, 0),
            ("World Tour finale did not return to the menu", events))
    print("PASS E5L7 boss death, exit countdown and return to main menu", flush=True)


def check_formats(root, atomic):
    # The same synthetic 1.5 stream must select Atomic rules, but it cannot
    # identify the native Tour's fifth episode and weapon/actor extensions.
    stream = demo(DUKE, [(0, 0, 0, 0, 0)]*8)
    for label in ("atomic-read", "tour-read", "tour-write"):
        wd = root / label
        wd.mkdir()
        cmd = ports.runtime(root / "empty", wd, "rednukem")
        cmd += ["-gamegrp", str(atomic) if label == "atomic-read" else "EPISODE5BOSS.CON"]
        ports.write_config(wd, "rednukem", ports.CONFIG.format(width=640, height=480))
        target = wd / "TEST.DMO"
        env = live.environment(CC_CONTROL="guard", CC_RATE=400)
        if label == "tour-write":
            reason = ports.execute(wd, cmd + ["-record", target.name], env)
            require(reason == "exit 2" and not target.exists() and
                    "This game has no DOS recording format" in (wd / "stdout.txt").read_text(errors="replace"),
                    (label, reason))
            continue
        target.write_bytes(stream)
        reason = ports.execute(wd, cmd + ["-nodemo", "-playback", target.name], env)
        require(not reason and target.read_bytes() == stream, (label, reason))
        selected = controls.only((wd / "port-events.txt").read_text().splitlines(), "selected")
        require((selected[0], selected[3]) == ((1, 1) if label == "atomic-read" else (0, 10)),
                (label, selected))
    print("PASS Atomic DMO selection and native World Tour format guards", flush=True)


SKILL_SOUNDS = ((227, "PIECE02"), (195, "LETSRK03"), (107, "GETSOM1A"), (226, "IMGOOD12"))


def skill_voice(root, source, skill, *, episode=1, voice=0, atomic=False, speech=True, sound=True):
    """Activate a real difficulty menu entry and wait for its mixer callback."""
    snd, basename = SKILL_SOUNDS[skill]
    label = "atomic" if atomic else f"wt{voice}"
    label += "-speech-off" if not speech else "-sound-off" if not sound else ""
    wd = root / f"skill-{label}-e{episode}-{skill}"
    wd.mkdir()
    args = ports.runtime(root / "empty", wd, "rednukem")
    args += ["-nodemo", "-gamegrp", str(source / "DUKE3D.GRP") if atomic else "EPISODE5BOSS.CON"]
    config = ports.CONFIG.format(width=640, height=480).replace("SoundToggle = 0", "SoundToggle = 1")
    ports.write_config(wd, "rednukem", config)
    (wd / "config/autoexec.cfg").write_text(
        f"mus_enabled 0\nsnd_enabled {int(sound)}\nsnd_speech {5 if speech else 0}\nsnd_wtvoice {voice}\n",
        encoding="ascii")
    env = live.environment(CC_REGRESSION="skill-voice", CC_SKILL_CHOICE=skill,
                           CC_SKILL_EPISODE=episode-1, CC_SKILL_SOUND=snd)
    live.launch(wd, args, env, timeout=20)
    lines = (wd / "stdout.txt").read_text(errors="replace").splitlines()
    volume, choice, start = controls.only(lines, "skillstart")
    handle, playing, end = controls.only(lines, "skillend")
    clips = controls.numbers(lines, "skillclip")
    require((volume, choice) == (episode-1, skill), (wd, "Incorrect skill menu"))
    elapsed = (end-start) & 0xffffffff
    if not sound or not speech:
        require(handle < 0 and not playing and not clips, (wd, "Muted skill speech started"))
        return elapsed
    require(handle > 0 and not playing and len(clips) == 1 and clips[0][0] == snd,
            (wd, "Skill voice missing or still pending at level load", handle, playing, clips, elapsed))
    if atomic:
        require(elapsed >= 300, (wd, "Truncated Atomic skill line", elapsed))
    else:
        folder = source / "sound"
        if voice == 2 or (voice == 1 and episode != 5):
            folder /= "Legacy_DukeTalk_OGG"
        data = (folder / (basename + ".ogg")).read_bytes()
        require(clips[0][1] == len(data), (wd, "Wrong skill voice set", clips))
        # Check the decoded duration, allowing for audio device buffering.
        rate, = struct.unpack_from("<I", data, data.index(b"\x01vorbis")+12)
        samples, = struct.unpack_from("<Q", data, data.rindex(b"OggS")+6)
        require(elapsed >= 0.75 * samples*1000/rate, (wd, "Truncated World Tour skill line", elapsed))
    return elapsed


def check_skill_voices(root, source):
    for skill in range(4):
        skill_voice(root, source, skill, atomic=True)
        skill_voice(root, source, skill)
        skill_voice(root, source, skill, voice=2)
    for episode in (1, 5):
        skill_voice(root, source, 1, voice=1, episode=episode)
    skill_voice(root, source, 1, speech=False)
    skill_voice(root, source, 1, sound=False)
    print("PASS all four Atomic, modern and legacy skill voices, episode selection and mute controls", flush=True)


def startup(root):
    def launch(label, args, stage=None):
        wd = root / label
        wd.mkdir()
        cmd = ports.runtime(root / "empty", wd, "rednukem")
        ports.write_config(wd, "rednukem", ports.CONFIG.format(width=640, height=480))
        if stage and stage.is_file():
            shutil.copyfile(stage, wd / stage.name)
        elif stage:
            for path in stage.iterdir():
                if path.suffix.lower() in (".con", ".art", ".grp") and not path.name.lower().startswith("e32wt"):
                    shutil.copyfile(path, wd / path.name)
            (wd / "maps").mkdir()
            for path in (stage / "maps").glob("E5L?.map"):
                shutil.copyfile(path, wd / "maps" / path.name)
        if label in ("atomic-mod", "atomic-loose"):
            # Only files from the installation should be filtered. A mod with
            # overlapping names must work both in a ZIP and next to a copied GRP.
            script = b"definelevelname 0 0 E1L1.MAP 01:00 00:30 MOD CHECK\r\n"
            art = struct.pack("<4i2hi", 1, 1, 5134, 5134, 7, 9, 0) + bytes(63)
            if label == "atomic-mod":
                with zipfile.ZipFile(wd / "mod.zip", "w") as mod:
                    mod.writestr("EPISODE5BOSS.CON", script)
                    mod.writestr("TILES020.ART", art)
                args += ["-grp", "mod.zip", "-conmodule", "EPISODE5BOSS.CON"]
            else:
                (wd / "FLAMETHROWER.CON").write_bytes(script)
                (wd / "TILES020.ART").write_bytes(art)
                args += ["-conmodule", "FLAMETHROWER.CON"]
        elif label == "tour-partial":
            # This incomplete installation must not provide the boss script.
            (wd / "EPISODE5BOSS.CON").write_text("include MISSING-WT-FILE.CON\n", encoding="ascii")
        (wd / "commands.bin").write_bytes(bytes(controls.COMMAND.size * 8))
        vanilla = int(label.startswith("E5L") or label == "tour-partial")
        (wd / "config/autoexec.cfg").write_text(f"cl_vanilla {vanilla}\n", encoding="ascii")
        env = live.environment(CC_CONTROL="play", CC_TICKS=8, CC_WORLD_TOUR=1,
                               CC_EXPECT_VANILLA=vanilla, CC_VANILLA_PREF=vanilla)
        reason = ports.execute(wd, cmd + args, env)
        require(not reason, (label, reason))
        if label == "E5L2":
            first = HEADER.unpack_from((wd / "port-trace.bin").read_bytes())
            require(first[70] == 6, ("Red Ruckus single-player plates", first[70]))
        if not label.startswith("list"):
            events = (wd / "port-events.txt").read_text().splitlines()
            tour, volumes, width, height, dummy, script = controls.only(events, "tour")
            if label.startswith("atomic"):
                mod = label in ("atomic-mod", "atomic-loose")
                require((tour, volumes, width, height, script) == (0, 4, 7 if mod else 0, 9 if mod else 0,
                                                                   int(label == "atomic-mod")),
                        (label, events))
            else:
                require(tour and volumes == 5 and width and height and not dummy and script, (label, events))
        return (wd / "stdout.txt").read_text(errors="replace")

    listing = launch("list", ["-listgames"])
    titles = ("Duke Nukem 3D: Atomic Edition (WT)", "Duke Nukem 3D: 20th Anniversary World Tour")
    paths = []
    for title in titles:
        matches = [line.split("\t")[-1] for line in listing.splitlines() if line.lstrip("* ").startswith(title + "\t")]
        require(len(matches) == 1, (title, matches))
        paths.append(Path(matches[0]))
    require(paths[0].parent == paths[1].parent and paths[0].name.upper() == "DUKE3D.GRP", paths)
    for local in (False, True):
        args = ["-gamegrp", paths[0].name if local else str(paths[0]), "-episode", "1", "-level", "1"]
        text = launch("atomic-local" if local else "atomic", args, paths[0].parent if local else None)
        require("E1L1: HOLLYWOOD HOLOCAUST" in text and "World Tour resources:" not in text, text[-500:])
    duplicate = launch("list-local", ["-listgames"], paths[0])
    for title in titles:
        require(sum(line.lstrip("* ").startswith(title + "\t") for line in duplicate.splitlines()) == 1, title)
    for label, stage in (("atomic-mod", paths[0].parent), ("atomic-loose", paths[0])):
        text = launch(label, ["-gamegrp", "DUKE3D.GRP", "-episode", "1", "-level", "1"], stage)
        require("E1L1: MOD CHECK" in text, text[-500:])
    text = launch("tour-partial", ["-gamegrp", "EPISODE5BOSS.CON", "-episode", "5", "-level", "1"], paths[0])
    require("World Tour resources:" in text and "E5L1: HIGH TIMES" in text, text[-500:])
    for level in range(1, 9):
        label = f"E5L{level}"
        text = launch(label, ["-gamegrp", "EPISODE5BOSS.CON", "-episode", "5", "-level", str(level)])
        require("World Tour resources:" in text and label + ": " in text and label + ": #" not in text, text[-500:])
    print("PASS discovery, Steam fallback, Atomic isolation, loose and ZIP overrides, E5L1-E5L8", flush=True)
    check_formats(root, paths[0])
    check_skill_voices(root, paths[0].parent)
    check_exits(root, paths[0].parent)
    check_finale(root)
    return paths[0].parent


def audit(name, path):
    room, ticks = CASES[name]
    original_buttons(name)
    validate_room(path.read_bytes(), b"".join(commands(name, ticks)), "wt/" + name, 4, room)


def audit_fixtures(selected):
    references()
    require({p.stem for p in FIXTURES.glob("*.edm")} == CASES.keys(), "Unexpected World Tour EDMs")
    for name in selected:
        audit(name, FIXTURES / (name + ".edm"))


def export_room(root, name):
    """Write an audited map and single-player input stream, never retail assets."""
    room, ticks = CASES[name]
    audit(name, FIXTURES / (name + ".edm"))
    seq = list(controls.COMMAND.iter_unpack(b"".join(commands(name, ticks))))
    require(all(not turn and not horizon for _, _, _, turn, horizon in seq),
            "Legacy export cannot directly represent fixed-point aiming")
    # Retail build 386 writes 124 in /r headers. It rejects the bundled
    # Atomic version (117) before loading a level. Keep the DOS writer intact.
    data = bytearray(demo(DUKE, seq, episode=4))
    data[4] = 124
    folder = root / name
    (folder / "maps").mkdir(parents=True)
    (folder / "maps/E5L1.map").write_bytes(room.serialize(DUKE))
    (folder / "WTTEST.DMO").write_bytes(data)
    return folder


def export_gearbox(cases):
    ports.BASE.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="gearbox-", dir=ports.BASE))
    for name in cases:
        export_room(root, name)
    print(root)


def main(root, cases, compare):
    (root / "empty").mkdir()
    installation = startup(root)
    for name, (_, ticks) in cases.items():
        # A snapshot can conceal a change to initialization. Also simulate
        # each room from a normal vanilla new game without a demo active.
        first, _ = run_case(root, name, "play")
        if 13 << 8 in ACTIONS[name]:
            # The original 0 key was checked above. Check the port-only
            # shortcut separately so the EDM comparison has identical inputs.
            first, _ = run_case(root, name, "play", alternate=True)
        replay, _ = run_case(root, name, "read")
        diff = controls.compare_state(first, replay, ticks, native=True)
        require(not diff, (name, diff))
        print(f"PASS {name} ({ticks} ticks, vanilla play and frozen EDM)", flush=True)
    # Ordinary user recordings live only in the disposable test profile.
    # Enhanced behavior may change. Require a round trip, not retail parity.
    name = next(iter(cases))
    for enhanced in (False, True):
        first, file = run_case(root, name, "write", enhanced=enhanced)
        replay, _ = run_case(root, name, "read", enhanced=enhanced, recording=file)
        diff = controls.compare_state(first, replay, cases[name][1], native=True)
        require(not diff, (name, diff))
    print("PASS vanilla and enhanced World Tour recording with opposite playback preferences", flush=True)
    if compare:
        folders = {name: export_room(root / "translations", name) for name in cases}
        gearbox.compare(installation, root, cases, folders)


def select(pattern):
    match = re.compile(pattern)
    cases = {name: data for name, data in CASES.items() if match.search(name)}
    require(cases, "No matching World Tour scenarios")
    return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--audit", action="store_true", help="Validate fixtures without launching a game")
    modes.add_argument("--export-gearbox", action="store_true", help="Write translated DMO and room pairs")
    modes.add_argument("--compare-gearbox", action="store_true", help="Also run Steam build 386 on a noninteractive window station")
    parser.add_argument("--match", default="", help="Regular expression matching scenario names")
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    options = parser.parse_args()
    try:
        selected = select(options.match)
        frozen.verify_worldtour()
        audit_fixtures(selected)
        if not (options.worker or options.audit or options.export_gearbox):
            build.verify("ports")
    except (re.error, ValueError, OSError) as error:
        parser.error(str(error))
    if options.export_gearbox:
        export_gearbox(selected)
        sys.exit(0)
    if options.audit:
        print(f"Validated {len(selected)} frozen World Tour EDMs")
        sys.exit(0)
    import background
    if not options.worker:
        ports.BASE.mkdir(parents=True, exist_ok=True)
        root = Path(tempfile.mkdtemp(prefix="tour-", dir=ports.BASE))
        print(root)
        sys.exit(background.launch(sys.argv[1:], root, worker=Path(__file__).resolve(),
                                   isolate_input=options.compare_gearbox))
    desktop, folder = options.worker
    background.check_desktop(desktop, isolate_input=options.compare_gearbox)
    root = Path(folder)
    with (root / "runner.log").open("w", encoding="utf8") as log:
        sys.stdout = sys.stderr = log
        try:
            main(root, selected, options.compare_gearbox)
        except Exception:
            traceback.print_exc()
            sys.exit(1)
