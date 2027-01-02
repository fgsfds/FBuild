"""Compare single-player World Tour rooms with the unmodified Steam build 386.

The legacy /d entry point can load a room without running a single simulation
tick. Probe it separately, then deliver the translated controls as keystrokes
on the isolated desktop. Only the game process started here is sampled.
"""

import ctypes as ct
import hashlib
import json
import shutil
import struct
import subprocess
import tempfile
import time
from ctypes import wintypes as win
from pathlib import Path

from porttrace import HEADER
from reference import require

EXE_HASH = "47a52c13ff607dacfeacb81db0a2b9b829d13eefea626656563bcd8aa7f00a43"
# The alternate weapon action has no retail binding. Press the shared slot
# again and record this substitution separately from direct input matches.
KEYS = {**{i << 8: ord(str(i)) for i in range(1, 10)}, 4: 0x11, 10 << 8: ord("0"),
        11 << 8: ord("Q"), 12 << 8: ord("E"), 13 << 8: ord("0")}
# Gearbox action masks captured before the wheel resolves to a weapon slot.
KEY_MASKS = {0: 0, 4: 1 << 5, **{i << 8: 1 << (18+i) for i in range(1, 11)},
             11 << 8: 1 << 51, 12 << 8: 1 << 50, 13 << 8: 1 << 28}
CONFIG = """[Setup]
SetupVersion = "1.5"
[KeyDefinitions]
Fire = "LCtrl" ""
Weapon_10 = "0" ""
Previous_Weapon = "Q" ""
Next_Weapon = "E" ""
""" + "".join(f'Weapon_{i} = "{i}" ""\n' for i in range(1, 10))
COUNTERS = ("fireball", "lava", "flame", "firefly", "boss", "commentary", "plate", "onfire", "wings",
            "corpse", "splash", "bubble", "whisp", "shrink", "grow", "smoke", "gun_pickup", "ammo_pickup",
            "rocket", "splat")
TILES = (5163, 5304, 1891, 5180, 5310, 5294, 3, 5152, 5296, 5173, 5371, 5207, 5268, 5360, 5367, 5143, 5134, 5135,
         2605, 2296)
FIELDS = (*range(64, 73), *range(76, 82), 94, 88, 90, 42, 43)
ACTORS = {1680, 1820, 1920, 2000, 2120, 2630, 2710, 2711, 2760, 2761, 4610, 5180, 5310, 5311}
SPLATS = range(2296, 2300)
TRACKED = (set(TILES) | ACTORS | set(SPLATS)) - {5294}
SPRITE = struct.Struct("<iiiHhxB2xBB4xhh2xh2xh4xh")


def recorded_buttons(record, ticks):
    """Expand the key states sampled in Gearbox, including holds and releases."""
    require(record["ticks"] == ticks and ticks > 0, "Wrong Gearbox recording length")
    # The retail game has no Alt Weapon binding. Its 0 key is always slot 10.
    commands = {mask: bits for bits, mask in KEY_MASKS.items() if bits != 13 << 8}
    buttons = []
    previous = None
    start = 1
    for tick, mask in record["keys"]:
        require(mask in commands and mask != previous and
                (tick == 1 if previous is None else start < tick <= ticks), "Invalid Gearbox key transition")
        if previous is not None:
            buttons.extend([commands[previous]] * (tick-start))
        previous, start = mask, tick
    require(previous is not None, "Missing Gearbox keys")
    buttons.extend([commands[previous]] * (ticks+1-start))
    return buttons


def translated_buttons(data, ticks):
    """Only accept the harness's single-player E5L1 stored blocks."""
    require(ticks > 0 and data[:14] == struct.pack("<I6Bhh", ticks, 124, 4, 0, 2, 0, 1, 1, 0),
            "Expected the World Tour single-player DMO header")
    buttons = []
    offset = 675
    while len(buttons) < ticks:
        # The writer resets the delta chain every 2520 ticks. One chain
        # may span two independently sized stored blocks.
        remaining = min(2520, ticks-len(buttons))*10
        row = bytearray(10)
        while remaining:
            size = min(remaining, 16380)
            require(data[offset:offset+6] == struct.pack("<HHH", size+4, size, 0)
                    and len(data) >= offset+6+size, "Invalid stored Build input block")
            offset += 6
            for delta in struct.iter_unpack("<10B", data[offset:offset+size]):
                for i, value in enumerate(delta):
                    row[i] = (row[i] + value) & 255
                bits = int.from_bytes(row[6:], "little")
                require(not any(row[:6]) and (not bits or bits in KEYS), "Unsupported World Tour controls")
                buttons.append(bits)
            offset += size
            remaining -= size
    require(offset == len(data), "Trailing World Tour controls")
    return buttons


def primary(room):
    return next((i for i, s in enumerate(room.sprites) if s.pic in ACTORS or s.pic == 3), None)


def sprite_state(sprites, target):
    """Match the FBuild observer without depending on allocation order."""
    state = dict.fromkeys(COUNTERS, 0)
    poses = 0
    if target is not None:
        state["actor"] = (0,)*6
    for slot, (x, y, z, cstat, tile, pal, width, height, status, angle, speed, zvel, hp) in enumerate(sprites):
        if not 0 <= status < 1024 or not width or (cstat & 32768 and tile != 3):
            continue
        if tile == 5295:
            tile = 5294
        counter = 2296 if tile in SPLATS else tile
        if counter in TILES:
            state[COUNTERS[TILES.index(counter)]] += 1
        if tile not in TRACKED:
            continue
        if slot == target and (tile in ACTORS or tile == 3):
            state["actor"] = (tile, status, hp, x, y, z)
        value = 2166136261
        fields = (tile, status, hp, x, y, z, width, height, pal)
        if tile == 2605 or tile in SPLATS:
            fields += (cstat, angle, speed, zvel)
        for field in fields:
            value = ((value ^ field) * 16777619) & 0xffffffff
        poses = (poses + value) & 0xffffffff
    state["poses"] = poses
    return state


def fbuild_state(row, target):
    state = dict(hp=row[4], position=row[5:8], weapon=row[10], ammo=row[28], pending=row[93],
                 rng=row[11] & 0xffffffff, poses=row[91] & 0xffffffff)
    state.update((key, row[index]) for key, index in zip(COUNTERS, FIELDS))
    if target is not None:
        alive = 0 <= row[83] < 1024 and (row[82] == 3 or (row[82] in ACTORS and not row[89] & 32768))
        state["actor"] = row[82:88] if alive else (0,)*6
    return state


def signature(rows):
    """Independent per-tick gameplay baseline. Commentary is intentionally suppressed."""
    keys = ("hp", "position", "weapon", "ammo", "pending", "rng", "poses")
    digest = hashlib.sha256()
    for row in rows:
        digest.update(json.dumps([row[key] for key in keys], separators=(",", ":")).encode("ascii"))
    return digest.hexdigest()


def transitions(rows, field):
    return [[i+1, r[field]] for i, r in enumerate(rows) if not i or r[field] != rows[i-1][field]]


def compare_ticks(name, buttons, frames, actual):
    """Check transport separately from behavior. An input mismatch invalidates a comparison."""
    require(len(frames) == len(actual) == len(buttons) > 0, "Incomplete comparison")
    expected = []
    wheel = any(bits in (11 << 8, 12 << 8) for bits in buttons)
    for tick, (bits, row, seen) in enumerate(zip(buttons, frames, actual), 1):
        require(row[1] == seen["tick"] == tick and row[49:54] == (0, 0, bits, 0, 0),
                (name, "FBuild command or tick", tick))
        # Gearbox transforms wheel actions into delayed slot commands. Verify
        # every input edge before that transformation and compare pending slots.
        require(seen["keys"] == KEY_MASKS[bits] and seen["movement"] == 0, (name, "Gearbox keys", tick))
        if not wheel:
            require(seen["bits"] == (10 << 8 if bits == 13 << 8 else bits), (name, "Gearbox command", tick))
        state = fbuild_state(row, 0 if "actor" in seen else None)
        expected.append(state)
    fields = list(expected[0])
    return {
        "ticks": len(expected),
        "reference": signature(actual),
        "fbuild_signature": signature(expected),
        "first_difference": {key: next((i for i, (a, b) in enumerate(zip(expected, actual), 1)
                                        if a[key] != b[key]), None) for key in fields},
        "fbuild": {key: transitions(expected, key) for key in fields},
        "gearbox": {key: transitions(actual, key) for key in fields + ["keys", "bits"]},
        "shared_key_instead_of_alt": [t for t, b in enumerate(buttons, 1) if b == 13 << 8],
    }


def stage(source, folder):
    for filename in ("duke3d.exe steam_appid.txt steam_api.dll bink2w32.dll DUKE3D.GRP DUKE.RTS "
                     "GAME.CON DEFS.CON USER.CON FIREFLYTROOPER.CON EPISODE5BOSS.CON FLAMETHROWER.CON "
                     "TILES009.ART TILES020.ART TILES021.ART TILES022.ART").split():
        shutil.copyfile(source / filename, folder / filename)
    require(hashlib.sha256((folder / "duke3d.exe").read_bytes()).hexdigest() == EXE_HASH,
            "World Tour telemetry requires the Steam build 386 executable")
    for directory in ("locale", "def", "fonts", "textures", "UI", "music", "videos", "sound"):
        shutil.copytree(source / directory, folder / directory)
    (folder / "maps").mkdir()


def test_keys(folder):
    # The saved keyboard profile overrides DUKE3D.CFG at startup. Use the
    # game's Reset command to activate the temporary defaults on HUD entry.
    # Do not run the keyboard menu's profile save action on exit.
    (folder / "DUKE3D.CFG").write_text(CONFIG, encoding="ascii")
    screens = folder / "def/screens"
    for filename, old, new in (
        ("OptionsKeyboardConfig.def", 'commandsOnHide: "saveProfileData";', 'commandsOnShow: "resetKeyboardConfig";'),
        ("Hud.def", "def Hud : Screen {", 'def Hud : Screen {\n\t\tcommandsOnShow: "gui_navForward OptionsKeyboardConfig";'),
    ):
        path = screens / filename
        text = path.read_text(encoding="ascii")
        require(text.count(old) == 1, ("Unrecognized retail menu", filename))
        path.write_text(text.replace(old, new), encoding="ascii")


class Observer:
    """Read fixed gameplay fields of the build-386 child. No process attachment or game writes."""

    def __init__(self, game):
        import background
        k, u, bind = background.K, background.U, background.bind
        pointer = ct.c_void_p
        module, size = pointer(), win.DWORD()
        modules = bind(k, "K32EnumProcessModulesEx", win.BOOL, win.HANDLE, ct.POINTER(pointer),
                       win.DWORD, ct.POINTER(win.DWORD), win.DWORD)
        self.handle = int(game._handle)
        if not modules(self.handle, ct.byref(module), ct.sizeof(module), ct.byref(size), 3):
            raise ct.WinError(ct.get_last_error())
        self.relocation = module.value - 0x400000
        self.read = bind(k, "ReadProcessMemory", win.BOOL, win.HANDLE, pointer, pointer, ct.c_size_t, pointer)
        self.pid = game.pid
        self.owner = bind(u, "GetWindowThreadProcessId", win.DWORD, win.HWND, ct.POINTER(win.DWORD))
        self.post = bind(u, "PostMessageW", win.BOOL, win.HWND, win.UINT, win.WPARAM, win.LPARAM)
        self.scan = u.MapVirtualKeyW
        self.find = bind(u, "FindWindowW", win.HWND, win.LPCWSTR, win.LPCWSTR)

    def field(self, address, length=4):
        buf = ct.create_string_buffer(length)
        if not self.read(self.handle, self.relocation + address, buf, length, None):
            raise ct.WinError(ct.get_last_error())
        return buf.raw

    def word(self, address):
        return int.from_bytes(self.field(address), "little")

    def key(self, code, pressed):
        pid = win.DWORD()
        window = self.find("Duke3DMainWindowClass", None)
        require(window and self.owner(window, ct.byref(pid)) and pid.value == self.pid,
                "Cannot find the private game window")
        flags = 1 | (self.scan(code, 0) << 16) | (0 if pressed else 0xc0000000)
        if not self.post(window, 0x100 if pressed else 0x101, code, flags):
            raise ct.WinError(ct.get_last_error())

    def room_ready(self, room):
        if struct.unpack("<3i", self.field(0x12e006c, 12)) != (2, 0, 4):
            return False
        # Original room sprites followed by the player, even for two sectors.
        self.target = primary(room)
        sprites = self.field(0x1086810, 44*(len(room.sprites)+1))
        return (struct.unpack_from("<h", sprites, len(room.sprites)*44+14)[0] == 1405 and
                all(struct.unpack_from("<ii6xh", sprites, i*44) == (s.x, s.y, s.pic)
                    for i, s in enumerate(room.sprites)))

    def frame(self, name, tick):
        p = self.field(0x9fd7d4, 0x1ae)
        player, = struct.unpack_from("<h", p, 0x114)
        require(0 <= player < 256, "Unexpected player sprite")
        # World Tour stores a 12-byte input_t in memory, including two bytes of padding.
        command = self.field(0xb32fc0, 12)
        sprites = self.field(0x1086810, 256*44)
        state = dict(tick=tick, position=struct.unpack_from("<iii", p), weapon=p[0xe6],
                     ammo=struct.unpack_from("<h", p, 0xde)[0], hp=struct.unpack_from("<h", sprites, 44*player+42)[0],
                     keys=self.word(0x9db314) | (self.word(0x9dbf64) << 32), pending=p[0x1ad],
                     bits=int.from_bytes(command[8:], "little"), movement=int.from_bytes(command[:6], "little"))
        state["rng"] = self.word(0x12b5b58)
        state.update(sprite_state(SPRITE.iter_unpack(sprites), self.target))
        return state


def observe(game, name, room, buttons, direct):
    start = time.perf_counter()
    observer = None
    first = None
    frames = []
    previous = 0
    sample = None
    while game.poll() is None and time.perf_counter() - start < 12 + len(buttons)/30:
        time.sleep(0.002)
        now = time.perf_counter()
        if now-start < 1:
            continue
        if observer is None:
            observer = Observer(game)
        if first is None:
            if not observer.room_ready(room):
                continue
            first = now
            require(observer.word(0xb415ec) == 0, "Missed initial room state")
        clock = observer.word(0xb415ec)
        if direct:
            left = observer.word(0x12dfca4)
            require(observer.word(0x12e0030) == 2, "Retail game did not enter /d")
            if left != len(buttons) or clock or now-first >= 5:
                return dict(requested=len(buttons), remaining=left, clock=clock, seconds=round(now-first, 2))
            continue
        tick = clock // 100
        if not tick:
            continue
        if tick != previous:
            require(tick == previous+1, (name, "Missed Gearbox tick", previous+1, tick))
            if previous:
                require(sample is not None, (name, "No stable sample", previous))
                frames.append(sample)
                if len(frames) == len(buttons):
                    return frames
            previous, edge, sample = tick, now, None
        # The retail clock advances before simulation. Keep the latest
        # complete sample before the next clock edge, not a mid-update read.
        if now-edge < 0.005:
            continue
        current = observer.frame(name, tick)
        if observer.word(0xb415ec) != clock:
            continue
        if sample is None and tick < len(buttons):
            before, after = buttons[tick-1], buttons[tick]
            if before != after:
                if before:
                    observer.key(KEYS[before], False)
                if after:
                    observer.key(KEYS[after], True)
        sample = current
    raise ValueError((name, "Incomplete Gearbox run", game.poll(), len(frames)))


def run(folder, work, name, room, buttons, direct=False):
    import background
    # A hidden desktop alone cannot prevent this game from clipping the
    # interactive cursor. Never launch it with access to the input station.
    background.check_desktop(isolate_input=True)
    args = [str(work / "duke3d.exe"), "-app_fullScreen 0", "-app_windowedResolution 640 480", "-skiplogos"]
    args += ["/dWTTEST.DMO"] if direct else ["/v5", "/l1", "/s2"]
    log = folder / ("direct.log" if direct else "keyboard.log")
    flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS
    with log.open("wb") as out, subprocess.Popen(args, cwd=work, stdout=out, stderr=out, creationflags=flags) as game:
        try:
            result = observe(game, name, room, buttons, direct)
        finally:
            if game.poll() is None:
                game.terminate()
    lines = log.read_text(errors="replace")
    require("newgame - 4 vol, 0 lvl, 2 diff" in lines and ("Play demo WTTEST.DMO." in lines) == direct,
            ("Unexpected Gearbox startup", log))
    return result


def differences(name, result):
    """Only the deliberately disabled commentary markers can differ."""
    return {key: tick for key, tick in result["first_difference"].items()
            if tick is not None and not (name == "commentary" and key == "commentary")}


def compare(source, root, cases, folders):
    import background
    background.check_desktop(isolate_input=True)
    report = {name: {} for name in cases}
    failures = []
    with tempfile.TemporaryDirectory(prefix="retail-", dir=root) as tmp:
        work = Path(tmp)
        stage(source, work)
        for direct in (True, False):
            mode = "direct" if direct else "keyboard"
            if not direct:
                test_keys(work)
            for name, (room, ticks) in cases.items():
                folder = folders[name]
                for path in ("maps/E5L1.map", "WTTEST.DMO"):
                    shutil.copyfile(folder / path, work / path)
                buttons = translated_buttons((work / "WTTEST.DMO").read_bytes(), ticks)
                if not direct:
                    trace = list(HEADER.iter_unpack((root / (name+"-read") / "port-trace.bin").read_bytes()))
                # A dropped sample or missed key invalidates the run. Never
                # retry valid measurements to mask a gameplay mismatch.
                for attempt in range(1, 6):
                    try:
                        rows = run(folder, work, name, room, buttons, direct=direct)
                        if not direct:
                            result = compare_ticks(name, buttons, trace, rows)
                    except ValueError as error:
                        if attempt < 5:
                            print(f"Retrying {name} ({mode}) after {error}", flush=True)
                            continue
                        report[name][mode+"_error"] = str(error)
                        failures.append((name, mode, str(error)))
                        print(f"FAIL {name} ({mode}) {error}", flush=True)
                        break
                    if direct:
                        report[name]["direct"] = rows
                        print(f"Gearbox /d {name}: room loaded, {rows['remaining']}/{ticks} inputs left", flush=True)
                    else:
                        report[name].update(result)
                        changed = differences(name, result)
                        if changed or result["reference"] != result["fbuild_signature"]:
                            failures.append((name, mode, changed))
                            summary = f"FAIL first divergences {changed}"
                        elif result["first_difference"]["commentary"] is not None:
                            summary = "match except the hidden commentary markers"
                        else:
                            summary = "all measured fields match"
                        print(f"Gearbox keyboard {name}: {ticks} ticks, {summary}", flush=True)
                    break
                (root / "gearbox.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    require(not failures, ("World Tour comparison failed", failures))
    print(f"PASS Gearbox comparison ({len(cases)} rooms, {sum(t for _, t in cases.values())} ticks)", flush=True)
