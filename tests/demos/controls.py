"""FBuild-only controls around verified DMO inputs. Never change the DOS references."""

import struct
import wave

import playback
from formats import DUKE, DUKE_ADDONS, DUKE_GAMES, NAM, NWINTER, RA, RR, VACA, WW2GI, Room, mapname
from live import link_or_copy
from reference import require

EDM = "edemo001.edm"
SINGLE_SHOT = b"gamevar WEAPON7_SHOTSPERBURST 1 0\r\n"
ENTRY = (1930, 870, 384)
COMMAND = struct.Struct("<5i")
VANILLA_CASES = {
    DUKE: "ai-trooper-shooting", RR: "shoot-bottle", RA: "rock-impact",
    NAM: "airstrike", WW2GI: "colt-1911", VACA: "beach-ball", NWINTER: "gun-elf",
}


def entries(g):
    def control(name, case="normal-eof", **opts):
        return g, "controls", name, dict(case=case, **opts)

    if g in (*DUKE_GAMES, RR, RA):
        yield control("vanilla-game", VANILLA_CASES[g])
        yield control("pause-rewind", "final-refill")
        # The first default EDM snapshot falls between the 59th and 60th input.
        for count in (59, 60):
            yield control(f"native-edm-{count}", "walk-stop", ticks=count)
        yield control("native-edm", "final-refill", ticks=2537, seek=True)
        yield control("native-edm-inputs", "final-refill", ticks=2537, config={"diffs": 0})
        yield control("native-edm-raw", "walk-stop", ticks=60,
                      config={"diffcompress": 0, "synccompress": 0, "seeds": 0, "difftics": 7})
        yield control("next-spawn", "objective")
    if g == DUKE:
        import catalog
        for q in catalog.authored(g).values():
            if q.shortcuts:
                # Also test the legacy DMO reader with the extended input bits.
                yield control("shortcut-" + q.name, q.name, issue=1018)
        # Restore the changed last wall at a regular and an early snapshot.
        for walls, interval in ((32, 60), (8192, 7)):
            yield control(f"native-edm-forcefield-{walls}", f"forcefield-{walls}", ticks=60,
                          walls=walls, config={"difftics": interval})
        yield control("nodemo-missing-map")
        yield control("nodemo-explicit")
        yield control("secret-spawn", "button-secret")
        yield control("episode-end", "overlord-finale")
    if g == RR:
        yield control("route66-guard")
        yield control("route66-explicit")
        yield control("silent-attract", issue=711)
        yield control("music-episode-1", issue=711)
        yield control("music-episode-2", issue=711)
        yield control("episode-end", "boss-finale")
    if g == RA:
        for vehicle in ("bike", "boat"):
            yield control(f"native-edm-{vehicle}-slot-0", f"{vehicle}-slot-0", ticks=1024, issue=372)
        yield control("cheat-bike", issue=372)
        yield control("cheat-boat", issue=372)


def source(entry):
    import catalog

    g, _, _, row = entry
    name = row["case"]
    return g, "custom", name, catalog.baselines(g)[name]


def audit(entry):
    import catalog

    require(entry in entries(entry[0]), "Unknown startup check")
    catalog.audit(source(entry))
    if "ticks" in entry[3]:
        q = catalog.authored(entry[0])[entry[3]["case"]]
        # DOS pads these two recordings with idle commands to a full block.
        if entry[3].get("issue") == 372:
            paired = catalog.authored(RA)[q.name[:-1]+"1"]
            require(q.files()[0] == paired.files()[0] and q.room.sprites == paired.room.sprites[::-1]
                    and q.room.sectors == paired.room.sectors, "Unpaired vehicle controls")
            require(len(q.seq) <= entry[3]["ticks"] == source(entry)[3]["ticks"], "Missing padded vehicle input")
        else:
            require(0 < entry[3]["ticks"] <= len(q.seq), "Missing EDM inputs")


def missing_map(demo):
    # The optional user map follows the autorun field in Atomic 1.5.
    data = bytearray(demo)
    require(data[4] == 117 and not any(data[546:674]), "Expected a stock DMO header")
    data[6] = 7
    data[546:674] = b"MISSING.MAP".ljust(128, b"\0")
    return bytes(data)


def route66(wd, args):
    # Use the shipped loose CONs and the same small verified room. Two
    # single-pixel ART overlays make the launch independent of extra artwork.
    args[args.index("-gamegrp")+1] = "GAME66.CON"
    (wd / "ROUTE66").mkdir()
    link_or_copy(wd / "E1L1.MAP", wd / "ROUTE66/START.MAP")
    for i, letter in enumerate("AB"):
        tile = 7500+i
        (wd / f"TILES{letter}66.ART").write_bytes(struct.pack("<4i2hiB", 1, 1, tile, tile, 1, 1, 0, 1))


def audio(wd, args):
    # Enable the real audio path on SDL's dummy output. A silent PCM file
    # exercises the waveform decoder without requiring any commercial tracks.
    args.remove("-nomusic")
    args.remove("-nosound")
    cfg = wd / "config" / "rednukem.cfg"
    cfg.write_text(cfg.read_text().replace("Toggle = 0", "Toggle = 1"), encoding="ascii")
    with wave.open(str(wd / "track02.ogg"), "wb") as out:
        out.setparams((1, 2, 22050, 0, "NONE", ""))
        out.writeframes(bytes(22050*2*12))


def command_bytes(seq, ticks):
    return b"".join(COMMAND.pack(*playback.dmo_controls(seq, i)) for i in range(ticks))


def launch(entry, stage, wd, read=None, *, vanilla=None, commands=None):
    import catalog
    import ports

    g, _, name, row = entry
    base = source(entry)
    args, env = ports.prepare(base, stage, wd)
    q = catalog.authored(g)[row["case"]]
    demo = wd / "TEST.DMO"
    explicit = args[-2:]
    require(explicit == ["-playback", "TEST.DMO:0"], "Expected an explicit legacy demo")
    del args[-2:]
    if row.get("single"):
        from scenarios.weapon_checks import create_script
        (wd / "BURST.CON").write_bytes(SINGLE_SHOT)
        create_script(wd)
        args += ["-con", "TEST.CON"]
    action = "explicit"
    if name.startswith(("nodemo", "route66")):
        if name.startswith("nodemo"):
            args += ["-nodemo"]
            attract = missing_map(demo.read_bytes())
        else:
            route66(wd, args)
            # A real base-game attract DMO should never run under the expansion.
            retail = next(e for e in catalog.entries(RR) if e[1] == "retail" and e[2] == "demo1")
            attract = catalog.native_files(retail)[0]
        (wd / "DEMO1.DMO").write_bytes(attract)
        if name.endswith("explicit"):
            args.extend(explicit)
        else:
            demo.unlink()
            action = "guard"
    elif name == "silent-attract":
        action = "silent"
        audio(wd, args)
        demo.rename(wd / "DEMO1.DMO")
    elif name.startswith("music-"):
        action = "music"
        audio(wd, args)
        episode = int(name[-1])
        if episode == 2:
            link_or_copy(wd / "E1L1.MAP", wd / "E2L1.MAP")
        args += ["-episode", str(episode), "-level", "1", "-skill", "2"]
    elif name.startswith("cheat-"):
        action = name[6:]
        room = Room().spr(40, x=-1700, y=-1200)
        if action == "boat":
            room.sectors[0].tag = 1
        (wd / "E1L1.MAP").write_bytes(room.serialize(g))
        args += ["-episode", "1", "-level", "1", "-skill", "2"]
    elif name == "vanilla-game" or name.startswith("native-edm") or row.get("writer") == "dmo":
        if read:
            demo.unlink()  # Only the requested EDM belongs in this profile.
            action = "read"
            if row.get("seek"):
                env["CC_EDM_SEEK"] = "1"
            link_or_copy(read, wd / EDM)
            args += ["-playback", f"{EDM}:0"]
        else:
            action = "write" if vanilla is None else "play"
            ticks = row.get("ticks", base[3]["ticks"])
            env["CC_TICKS"] = str(ticks)
            args += ["-episode", str(DUKE_ADDONS.get(g, 0)+1), "-level", "1", "-skill", "2"]
            if action == "write":
                if row.get("writer") == "dmo":
                    env["CC_DOS_WRITER"] = "1"
                    args += ["-record", "OUTPUT.DMO"]
                else:
                    args += ["-record", EDM]
                    if entry[1] == "gameplay":
                        # Keep regular recorder controls on the unmodified writer.
                        env["CC_EDM_FIXTURE"] = row["fixture"]
            if commands is None:
                commands = command_bytes(q.seq, ticks)
            require(len(commands) == ticks*COMMAND.size, "Wrong number of Rednukem inputs")
            (wd / "commands.bin").write_bytes(commands)
    elif name == "pause-rewind":
        action = "rewind"
        args.extend(explicit)
        env["CC_SEGMENTS"] = "2"
    else:
        action = "advance"
        args.extend(explicit)
        if name != "episode-end":
            level = 5 if name == "secret-spawn" else 1
            room = Room(start=ENTRY[:2], angle=ENTRY[2])
            (wd / mapname(g, episode=DUKE_ADDONS.get(g, 0), level=level)).write_bytes(room.serialize(g))
    if (action in ("write", "read") and not env.get("CC_DOS_WRITER")) or vanilla:
        # An EDM must suppress the preference. Ordinary gameplay must honor it.
        script = "cl_vanilla 1\n"
        if action == "write":
            script += "".join(f"demorec_{k} {v}\n" for k, v in row.get("config", {}).items())
        (wd / "config" / "autoexec.cfg").write_text(script, encoding="ascii")
        env["CC_VANILLA_PREF"] = "1"
    env["CC_CONTROL"] = action
    reason = ports.execute(wd, args, env)
    require(not reason, (action, reason))
    events = (wd / "port-events.txt").read_text().splitlines()
    raw = (wd / "port-trace.bin").read_bytes()
    if name.startswith(("nodemo", "route66")):
        demos = {p.name.upper(): p.read_bytes() for p in wd.iterdir() if p.suffix.lower() == ".dmo"}
        expected = {"DEMO1.DMO": attract}
        if action == "explicit":
            expected["TEST.DMO"] = q.files()[0]
        require(demos == expected and not (wd / "MISSING.MAP").exists(), "Unexpected demo or missing-map placeholder")
    return raw, events


def numbers(lines, tag):
    return [tuple(map(int, line.split()[1:])) for line in lines if line.startswith(tag+" ")]


def only(lines, tag):
    rows = numbers(lines, tag)
    require(len(rows) == 1, (tag, rows))
    return rows[0]


def selected(entry, lines):
    from porttrace import RED_GAME

    g, _, name, _ = entry
    found, route, nodemo, game, explicit, toggle, track = only(lines, "selected")
    guard = name.endswith(("guard", "missing-map"))
    require((found, route, nodemo, game, explicit) ==
            (int(not guard), int(name.startswith("route66")), int(name.startswith("nodemo")),
             RED_GAME[g], int(not guard and name != "silent-attract")), ("startup selection", lines[:5]))
    if guard:
        require(not any(s.startswith(("start ", "attempt ")) for s in lines), "An attract file was opened")
    if name == "silent-attract":
        require(toggle == 1 and track == -1 and not numbers(lines, "music"), "Played a track during attract mode")


def check_cheat(name, lines):
    # The original USER.CON defines MAXMOTOAMMO and MAXBOATAMMO independently.
    slot, maximum = (13, 300) if name == "cheat-bike" else (14, 50)
    rows = numbers(lines, "vehicle")
    require(len(rows) == 4, "Expected cheat mount, dismount, remount and dismount")
    for i, row in enumerate(rows):
        riding = 1 - i % 2
        require(row == (i, slot if riding else 1, riding, riding, 1-riding,
                        maximum, maximum, 0 if riding else maximum, 1, 40),
                ("Vehicle count, ownership, slot zero or transferred ammo", row))


def check_spawn(g, name, lines):
    before = only(lines, "exit")
    after = only(lines, "spawn")
    require(before[3] == 8 and before[8] > 0, ("Unexpected level exit", before))
    if name == "episode-end":
        target = (1, 9, 8, 1) if g == DUKE else (0, 1, 8, 1)
        require(before[1:5] == target and after[0] == 2 and after[3:5] == (1, 0),
                ("Episode did not return to menu", before, after))
        return
    level = 5 if name == "secret-spawn" else 1
    episode = DUKE_ADDONS.get(g, 0)
    require(before[1:5] == (episode, level, 8, 0), ("Wrong exit destination", before))
    require(after[:8] == (1, episode, level, 4, 0, *ENTRY), ("Wrong next spawn", after))
    require(before[8:14] == after[8:14] and before[15] == after[15] and after[14] == 0,
            ("Health, selected weapon, ammunition, armor, ownership or access keys", before, after))


def compare_state(first, second, ticks, *, offset=0, native=False):
    """Compare play state and commands independently of rendering and disk reads."""
    from porttrace import HEADER, STRIDE

    for i in range(ticks):
        pos = i * STRIDE
        left, right = (HEADER.unpack_from(buf, pos) for buf in (first, second))
        for field in (1, 2, *range(4, 12), *range(16, 55), *range(57, 62)):
            # The observer counts every update, including those replayed after a seek.
            expected = left[field] + (offset if field in (1, 2) else 0)
            if expected != right[field]:
                return ("rng" if field == 11 else "state", i+1,
                        f"tick {i+1}, trace field {field}: {expected} != {right[field]}")
        # Native runs use identical rooms and sprite slots. Compare the captured
        # sectors, walls, sprites, armor, vehicle ownership and last weapon too.
        if native and left[91] != right[91]:
            return "state", i+1, f"tick {i+1}, watched wall changed from {left[91]} to {right[91]}"
        if native and first[pos+256:pos+STRIDE] != second[pos+256:pos+STRIDE]:
            return "state", i+1, f"tick {i+1}, map, sprites or inventory changed"


def edm_passes(events, ticks, interval, seek):
    """Return half-open input ranges for the original pass and each replay."""
    if not seek:
        return [(0, ticks)]
    # Demo position 1 precedes the first input. A snapshot at position N
    # contains the state after input N-1. The first seek uses the last diff,
    # the second must discard it and restore the initial snapshot.
    last = (ticks // interval) * interval
    before = ticks - 1
    resumed = before + ticks - last
    require(numbers(events, "restored") == [(before, last, 2524), (resumed, 1, 3)],
            "Wrong native snapshot or rewind position")
    require(numbers(events, "seek") == [(2524, 2524), (3, 3)], "Missed native seek target")
    return [(0, before), (last-1, before), (0, ticks)]


def rewind(entry, stage, wd, raw, lines):
    import ports
    from porttrace import HEADER, STRIDE, check_part, segments

    base = source(entry)
    ticks = base[3]["ticks"]
    uninterrupted = wd / "uninterrupted"
    uninterrupted.mkdir()
    result = ports.single(base, stage, uninterrupted)
    if result[0] != "pass":
        return result
    reference = (uninterrupted / "port-trace.bin").read_bytes()
    groups = list(segments(raw))
    require([len(b) for b in groups] == [(ticks-1)*STRIDE, ticks*STRIDE], "Incomplete pause or rewind")
    current = HEADER.unpack_from(reference, (ticks-2)*STRIDE)
    frozen = (ticks-1, 1, current[11] & 0xFFFFFFFF, current[5], current[6], current[48], current[17])
    require(numbers(lines, "paused") == [(1, *frozen), (2, *frozen)], "Input or world advanced while paused")
    require(only(lines, "seek") == (2518, 2518), "Did not rewind across input 2520")
    for data, count in zip(groups, (ticks-1, ticks)):
        mismatch = compare_state(reference, data, count)
        if mismatch:
            return mismatch
    status, detail = check_part(base, 1, base[2], groups[1], lines)
    return status, ticks*2-1, detail


def check_live_game(g, label, folder, live, events):
    """Verify simulation against DOS while the game is neither playing nor recording a demo."""
    import catalog
    from porttrace import HEADER, STRIDE, convert, gameplay_digests, goals, layout

    q = catalog.authored(g)[label]
    ref = catalog.baselines(g)[label]
    keys, fields = layout(g, q)
    require(len(live) == STRIDE * ref["ticks"] and not (folder / EDM).exists(), "Expected a full unrecorded game")
    require(only(events, "newgame")[3] == 4, "Expected normal gameplay")
    rows = []
    for t in range(ref["ticks"]):
        offset = t * STRIDE
        header = HEADER.unpack_from(live, offset)
        require(header[1] == t+1 and header[49:54] == playback.dmo_controls(q.seq, t), ("live input", label, t+1))
        require(header[56] == 1 and header[59] == q.options.get("skill", 2), ("aim or difficulty", label, t+1))
        rows.append(tuple(convert(header, fields, live, offset, g)))
    errors = goals(q, keys, rows, ref["observed"])
    require(not errors, (label, errors))
    require(gameplay_digests(keys, rows) == ref["full"], ("live state or RNG differs", label))
    return ref["ticks"]


def vehicle_modes(entry, stage, wd, recording):
    """Compare unrecorded play with the slot-zero DOS behavior and the enhanced EDM."""
    case = entry[3]["case"]
    for vanilla in (True, False):
        folder = wd / ("vanilla" if vanilla else "enhanced")
        folder.mkdir()
        live, events = launch(entry, stage, folder, vanilla=vanilla)
        # The slot-one DOS control has the same inputs, but consumes the
        # vehicle correctly. Enhanced play should match it even at slot zero.
        label = case if vanilla else case[:-1]+"1"
        ticks = check_live_game(RA, label, folder, live, events)
        if not vanilla:
            mismatch = compare_state(live, recording, ticks, native=True)
            require(not mismatch, ("enhanced play vs recording", mismatch))


def check_recording(entry, wd, raw, lines, *, extra_sync_flags=0):
    from porttrace import STRIDE

    ticks = entry[3]["ticks"]
    data = (wd / EDM).read_bytes()
    require(data[:11] == b"E32SAVEGAME" and data[-4:] == b"EnD!" and b"sYnC" in data,
            "Missing EDM header, synchronization block or trailer")
    config = entry[3].get("config", {})
    diffs = config.get("diffs", 1)
    sync = config.get("synccompress", 1) | (config.get("seeds", 1) << 1) | extra_sync_flags
    require(data[25:28] == bytes((diffs, config.get("diffcompress", 1), sync)), "Wrong EDM recording options")
    require(struct.unpack_from("<I", data, 28)[0] == ticks+1, "Wrong EDM header count")
    require(only(lines, "closed") == (ticks+1, 0, 1), "EDM was not finalized")
    commands = (wd / "commands.bin").read_bytes()
    require(len(raw) == ticks*STRIDE and len(commands) == ticks*COMMAND.size, "Wrong recorded length")
    check_commands(entry, raw, commands)


def native(entry, stage, wd, raw, lines):
    check_recording(entry, wd, raw, lines)
    folder = wd / "replay"
    folder.mkdir()
    replay, events = launch(entry, stage, folder, read=wd / EDM)
    result = check_playback(entry, replay, events, raw)
    if result[0] == "pass" and entry[3].get("issue") == 372:
        vehicle_modes(entry, stage, wd, raw)
    return result


def check_commands(entry, raw, commands):
    from porttrace import HEADER, STRIDE

    walls = entry[3].get("walls")
    for i, cmd in enumerate(COMMAND.iter_unpack(commands)):
        row = HEADER.unpack_from(raw, i*STRIDE)
        require(row[49:54] == cmd, ("recording input", i+1))
        if walls:
            # The DOS recording hits the force field on tick 37 and clears
            # the animation flag one tick later, before the next snapshot.
            expected = -1 if i < 36 else int(i == 36)
            require((row[61], row[91]) == (walls, expected), ("recorded force field", i+1))


def check_playback(entry, replay, events, raw=None):
    """Validate the native reader both with and without a fresh writer trace."""
    from porttrace import STRIDE, event

    ticks = entry[3]["ticks"]
    config = entry[3].get("config", {})
    diffs = config.get("diffs", 1)
    selected(entry, events)
    start = event(events, "start", 0)
    end = event(events, "end", 0)
    require(start[2].lower() == EDM and tuple(map(int, start[3:6])) == (0, ticks+1, 1)
            and int(start[7]) == DUKE_ADDONS.get(entry[0], 0), "Wrong EDM or starting map")
    if end[-1] == "corrupt":
        count = len(replay) // STRIDE
        if raw is not None:
            mismatch = compare_state(raw, replay, min(count, ticks), native=True)
            if mismatch:
                return mismatch
        snapshots = numbers(events, "snapshot")
        detail = f"EDM reader rejected the recording, code {end[5]} after {count}/{ticks} ticks"
        if snapshots and snapshots[-1][1]:
            detail += f", sv_readdiff returned {snapshots[-1][1]} at {snapshots[-1][0]}"
        return "truncated", count, detail
    interval = config.get("difftics", 60)
    passes = edm_passes(events, ticks, interval, entry[3].get("seek"))
    total = sum(stop-start for start, stop in passes)
    require(len(replay) == total*STRIDE and tuple(map(int, end[2:4])) == (total, total)
            and end[5:] == ["0", "edm"], ("Incomplete reopened EDM", end))
    # Restoring a cached snapshot does not read it again from the file.
    expected = [(i, 0) for start, stop in passes for i in range(interval, stop+1, interval)
                if diffs and i > start+1]
    require(numbers(events, "snapshot") == expected, "Missing, extra or mistimed EDM snapshot")
    errors = numbers(events, "unsynced")
    if errors:
        return "rng", errors[0][0], "Native seed check failed"
    if raw is None:
        return "pass", total, ""
    position = 0
    for start, stop in passes:
        result = compare_state(memoryview(raw)[start*STRIDE:], memoryview(replay)[position*STRIDE:],
                               stop-start, offset=position-start, native=True)
        if result:
            return result[0], position+result[1], f"input {start+result[1]}, {result[2]}"
        position += stop-start
    return "pass", total, ""


def run(entry, stage, wd):
    from porttrace import compare

    g, _, name, _ = entry
    if name == "vanilla-game":
        raw, lines = launch(entry, stage, wd, vanilla=True)
        return "pass", check_live_game(g, entry[3]["case"], wd, raw, lines), ""
    raw, lines = launch(entry, stage, wd)
    if name.startswith("native-edm"):
        return native(entry, stage, wd, raw, lines)
    if name.startswith("cheat-"):
        check_cheat(name, lines)
        folder = wd / "vanilla"
        folder.mkdir()
        _, events = launch(entry, stage, folder, vanilla=True)
        check_cheat(name, events)
        return "pass", 8, ""
    if name.startswith("music-"):
        game = only(lines, "newgame")
        require(game[:4] == (2, int(name[-1])-1, 0, 4) and game[-1] == 1, ("Wrong new game", game))
        require(only(lines, "music") == (2, 0, 1, 1), "Did not start track 02 on the audio mixer")
        return "pass", 1, ""
    selected(entry, lines)
    if name.endswith(("guard", "missing-map")):
        require(not raw, "Skipped attract demo emitted game ticks")
        return "pass", 1, ""
    if name == "pause-rewind":
        return rewind(entry, stage, wd, raw, lines)
    if name.endswith("spawn") or name == "episode-end":
        check_spawn(g, name, lines)
    return compare(source(entry), raw, lines, filename="DEMO1.DMO" if name == "silent-attract" else "TEST.DMO")


def replay(entry, stage, wd):
    if entry[2].startswith("shortcut-"):
        import ports
        return ports.single(source(entry), stage, wd, shortcuts=True)
    try:
        return run(entry, stage, wd)
    except ValueError as exc:
        return "assertion", 0, str(exc)
