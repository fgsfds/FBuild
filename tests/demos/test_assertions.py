"""Data-free regression tests for previously unchecked demo fields."""

import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import blood
import blood_actions
import catalog
import controls
import dos
import kit
import playback
import porttrace
import recording
import suites
from formats import DUKE, PS, RA, RR, demo, inp
from reference import observation_keys


def setUpModule():
    kit.BASE.mkdir(parents=True, exist_ok=True)


class RecorderTests(unittest.TestCase):
    def test_existing_recordings_cannot_be_overwritten(self):
        e = next(e for e in recording.entries("blood") if e[2] == "508-occupied")
        with tempfile.TemporaryDirectory(dir=kit.BASE) as tmp:
            folder = Path(tmp)
            recording.prepare(e, folder)
            events = ["record 1 1"]
            self.assertEqual(recording.check(e, folder, events)[0], "assertion")
            (folder / "BLOOD001.DEM").touch()
            self.assertEqual(recording.check(e, folder, events)[0], "pass")
            (folder / "BLOOD002.DEM").write_bytes(b"overwritten")
            self.assertEqual(recording.check(e, folder, events)[0], "assertion")

    def test_native_commands_have_a_fixed_width_and_match_all_fields(self):
        # Concatenate complete fields independently of the game encoder
        # and the offset-based decoder under test.
        widths = (6, 16, 32, 16, 6, 16, 4, 8, 32)
        for count in (1, 2, 587, 1023, 1024, 1025, 2048, 2049):
            with self.subTest(count=count):
                raw = bytearray(1382)
                struct.pack_into("<6s4xIIhh8h", raw, 0, b"EDM\x1a\x6d\0", count, 1, 0, 0, -1, -1, *([0]*6))
                raw[39:42] = bytes((3, 3, 3))
                raw[50:54] = b"e1m1"
                for command in recording.commands(count):
                    encoded = 0
                    for value, width in reversed(list(zip(command, widths, strict=True))):
                        encoded = (encoded << width) | (value % (1 << width))
                    raw += encoded.to_bytes(17, "little")
                blocks, tail = divmod(count, 1024)
                chunks = [1024]*blocks + ([tail] if tail else [])
                events = ["record 1 1", *(f"encoded {n} {n*136}" for n in chunks), f"closed {count} 1382 1"]
                check = recording.check_blood
                self.assertEqual(check(raw, count, events)[0], "pass")
                for k in (0, 10, 31, 38, 42, 50, 1382+11, len(raw)-1):
                    raw[k] ^= 1
                    self.assertNotEqual(check(raw, count, events)[0], "pass", k)
                    raw[k] ^= 1
                self.assertNotEqual(check(raw[:1382] + bytes(17*count), count, events)[0], "pass")
                self.assertNotEqual(check(raw[:-1], count, events)[0], "pass")
                narrow = ["record 1 1", f"encoded {count} {count*128}", events[-1]]
                self.assertNotEqual(check(raw[:-count], count, narrow)[0], "pass")
                self.assertNotEqual(check(raw, count, narrow)[0], "pass")
                self.assertNotEqual(check(raw, count, events[:-1])[0], "pass")

    def test_catch_up_records_one_packet_per_step(self):
        entry = next(e for e in recording.entries(PS) if e[2] == "965-catch-up")
        polls = [struct.unpack("<10i", raw) for raw in recording.polls("catch-up")]
        self.assertEqual([p[0] for p in polls], [0, 1, 0, 2, 0, 3, 0, 4, 0, 4])
        with tempfile.TemporaryDirectory(dir=kit.BASE) as tmp:
            folder = Path(tmp)
            vcr = bytearray(recording.expected_vcr("catch-up"))
            path = folder / "DATA.VCR"
            path.write_bytes(vcr)
            self.assertEqual(recording.check(entry, folder, []), ("pass", 14, ""))
            vcr[75 + 10*36] = 4
            path.write_bytes(vcr)
            self.assertEqual(recording.check(entry, folder, [])[:2], ("schedule", 11))

    def test_incomplete_replay_cannot_match_a_valid_encoder(self):
        entry = next(e for e in recording.entries("blood") if e[2] == "964-inputs-1025")
        events = ["start 0 - 0 1025 1 0 0", "profile 0 1 1 0 3", "end 0 1025 1025 0 0 last-input"]
        ticks = b"".join(porttrace.BTICK.pack(0, i, 1, 16, 2, 3, 4) for i in range(1, 1026))
        with tempfile.TemporaryDirectory(dir=kit.BASE) as tmp:
            folder = Path(tmp)
            recording.prepare(entry, folder)
            data = bytearray((folder / "commands.bin").read_bytes())
            decoded = folder / "decoded.bin"
            decoded.write_bytes(data)
            self.assertEqual(recording.readback(entry, folder, ticks, events)[0], "pass")
            data[-1] ^= 1
            decoded.write_bytes(data)
            self.assertEqual(recording.readback(entry, folder, ticks, events)[:2], ("assertion", 1025))
            decoded.write_bytes(data[:-36])
            self.assertEqual(recording.readback(entry, folder, ticks, events)[0], "schedule")

    def test_mixed_dem_playlist_checks_order_boundaries_and_commands(self):
        entry = next(e for e in recording.entries("blood") if e[2] == "964-mixed-formats")
        events, ticks = [], bytearray()
        for i, count in enumerate((1, 2, 2)):
            events.append(f"start {i} BLOOD00{i}.DEM 0 {count} 1 0 0")
            events.append(f"end {i} {count} {count} 0 0 last-input")
            for t in range(count):
                ticks.extend(porttrace.BTICK.pack(i, t+1, 1, 16, 2, 3, 4))
        commands = [
            *blood_actions.legacy_inputs(blood.recording("ONE.DEM")),
            *recording.commands(2),
            *blood_actions.legacy_inputs(blood.recording("TWO.DEM")),
        ]
        with tempfile.TemporaryDirectory(dir=kit.BASE) as tmp:
            folder = Path(tmp)
            decoded = folder / "decoded.bin"
            decoded.write_bytes(b"".join(recording.COMMAND.pack(*cmd) for cmd in commands))
            self.assertEqual(recording.readback(entry, folder, ticks, events), ("pass", 5, ""))
            wrong = [s.replace("BLOOD001", "BLOOD002") for s in events]
            self.assertEqual(recording.readback(entry, folder, ticks, wrong)[0], "header")
            self.assertEqual(recording.readback(entry, folder, ticks[:-1], events)[0], "schedule")
            decoded.write_bytes(decoded.read_bytes()[:-1])
            self.assertEqual(recording.readback(entry, folder, ticks, events)[0], "assertion")


class PlaybackTests(unittest.TestCase):
    def test_missing_map_guard_preserves_the_command_stream(self):
        raw = catalog.authored(DUKE)["normal-eof"].files()[0]
        attract = controls.missing_map(raw)
        self.assertEqual(attract[546:674].rstrip(b"\0"), b"MISSING.MAP")
        self.assertEqual(attract[674:], raw[674:])
        test = next(e for e in controls.entries(DUKE) if e[2] == "nodemo-missing-map")
        lines = ["selected 0 0 1 1 0 1 0"]
        controls.selected(test, lines)
        with self.assertRaisesRegex(ValueError, "opened"):
            controls.selected(test, lines + ["attempt DEMO1.DMO"])

    def test_power_packets_cover_zero_frames_and_every_control(self):
        raw = demo(PS, inp(2, 3, -5, b=8, a=-2, h=-7, target=99, item=2, frames=0)
                   + inp(1, a=7, frames=5), level=1)
        gear = "gear 0 1 0 0 -1 0 0 " + "0 "*16 + "3"
        first = "0 49152 -81920 8 -524288 5570560 2 99 0 0"
        lines = [gear, f"packet 0 1 {first}", f"packet 0 2 {first}",
                 "packet 0 3 5 0 0 0 1835008 6029312 -1 -1 0 0"]
        self.assertIsNone(playback.check_vcr(raw, 0, lines))
        for i in range(2, len(lines[2].split())):
            changed = lines[2].split()
            changed[i] = str(int(changed[i])+1)
            events = [*lines[:2], " ".join(changed), lines[-1]]
            self.assertEqual(playback.check_vcr(raw, 0, events)[0], "schedule")
        self.assertEqual(playback.check_vcr(raw, 0, lines[1:])[0], "header")
        self.assertEqual(playback.check_vcr(raw, 0, lines[:-1])[0], "schedule")

    def test_both_players_and_watched_sprites_are_addressable(self):
        total = 0
        for g in catalog.COUNTS:
            for q in catalog.authored(g).values():
                if "peer" not in q.options and not q.watch:
                    continue
                fields = dict(porttrace.layout(g, q)[1])
                if "peer" in q.options:
                    total += 1
                    self.assertEqual(fields["other_x"], 65)
                    self.assertEqual(fields["other_angle"], 68)
                    count = 17 if g == RA else 13 if g == RR else 12
                    for slot in range(count):
                        self.assertEqual(fields[f"other_ammo{slot}"], 71+slot)
                for key in observation_keys(q):
                    if q.watch and key.startswith("sp"):
                        self.assertIsNotNone(fields.get(key), (g, q.name, key))
        self.assertEqual(total, 151)

    def test_dmo_header_checks_each_player_and_independent_respawn_flags(self):
        for g in (DUKE, RR, RA):
            data = demo(g, inp(3), skill=4, peer=inp(3), coop=1, ffire=0, monsters=1,
                        respawn=0, respawn_items=1, respawn_inventory=0, aim=1)
            correct = "options 1 4 1 0 1 0 1 0 1 1 1 1"
            self.assertIsNone(playback.check_dmo_options(g, data, 1, [correct]))
            for i in range(1, len(correct.split())):
                altered = correct.split()
                altered[i] = str(int(altered[i]) ^ 1)
                self.assertEqual(playback.check_dmo_options(g, data, 1, [" ".join(altered)])[0], "header")
            self.assertEqual(playback.check_dmo_options(g, data, 1, [correct, correct])[0], "header")

    def test_short_dmo_reports_an_empty_run_or_the_first_prefix_difference(self):
        one, two = (next(e for e in catalog.entries(DUKE) if e[2] == f"short-{n}") for n in (1, 2))
        opts = "options 0 2 0 1 0 0 0 0 0 1"
        events = [opts, "start 0 TEST.DMO 0 1 1 1 0", "end 0 0 0 0 1 loop-end"]
        self.assertEqual(porttrace.compare(one, b"", events)[:2], ("truncated", 0))
        events = [opts, "start 0 TEST.DMO 0 2 1 1 0", "end 0 1 1 0 1 loop-end"]
        fields = [0] * 96
        fields[1:3], fields[13:15], fields[59:62] = [1, 1], [1, 1], [2, 1, 4]
        q = catalog.authored(DUKE)["short-2"]
        fields[49:54] = playback.dmo_controls(q.seq, 0)
        raw = porttrace.HEADER.pack(*fields)
        ref = two[3]["prefix"]
        for pair, status in ((ref, "length"), ([ref[0], ""], "rng"), (["", ref[1]], "state")):
            with patch.object(porttrace, "signatures", return_value={"full": pair}):
                self.assertEqual(porttrace.compare(two, raw, events)[:2], (status, 1))
        for end in ("end 0 1 1 0 2 loop-end", "end 0 1 0 0 1 loop-end", "end 0 1 1 0 1 corrupt"):
            self.assertEqual(porttrace.compare(two, raw, [*events[:2], end])[0], "schedule")

    def test_storm_clock_requires_ordered_dos_frames(self):
        entry = next(e for e in catalog.entries(RR) if e[2] == "route-e2l5")
        ref = dict(entry[3])
        frames = ref.pop("frames")
        for bad in (None, [], frames[1:], [frames[0], frames[0]], [[0, 1]], [[0, 0], [ref["ticks"], 0]]):
            with self.subTest(frames=bad and bad[:2]), self.assertRaisesRegex(ValueError, "frame"):
                if bad is not None:
                    ref["frames"] = bad
                catalog.native_files((*entry[:3], ref), regenerate=True)

    def test_storm_playback_checks_each_display_time_and_the_draw_count(self):
        entry = next(e for e in catalog.entries(RR) if e[2] == "route-e2l5")
        start = ["options 0 2 0 1 0 0 0 0 0 1", "start 0 TEST.DMO 4 1024 1 2 1"]
        frames = entry[3]["frames"]
        views = [f"view {tick} {ratio}" for tick, ratio in frames]

        def check(lines, count):
            events = [*start, *lines, f"end 0 0 0 {count} 0 loop-end"]
            return porttrace.check_part(entry, 0, entry[2], b"", events)[0]

        self.assertEqual(check(views, len(views)), "truncated")
        self.assertEqual(check(views, len(views) - 1), "schedule")
        tick, ratio = frames[1]
        shifted = [views[0], f"view {tick} {ratio ^ 16384}", *views[2:]]
        for bad in (views[1:], [views[0], *views], shifted):
            self.assertEqual(check(bad, len(views)), "schedule")

    def test_both_force_fields_target_the_last_word_of_the_wall_array(self):
        for count in (32, 8192):
            q = catalog.authored(DUKE)[f"forcefield-{count}"]
            self.assertEqual(playback.watched_wall(q), count-1)
            self.assertEqual(porttrace.world_size(q), (8, count))
            self.assertEqual(dict(porttrace.layout(DUKE, q)[1])[f"wextra{count-1}"], 91)
            reads = [tuple(int(n, 16) for n in s.split()) for s in dos.watch_regions(q.samples()).splitlines()]
            self.assertTrue(all(0 < n <= 4096 for off, n in reads))
            base, size = q.samples()[-2]
            self.assertGreaterEqual(size, count*32)
            self.assertEqual([(off, n) for off, n in reads if base <= off < base+size],
                             [(base+j, min(4096, size-j)) for j in range(0, size, 4096)])
        with self.assertRaisesRegex(ValueError, "region limit"):
            dos.watch_regions([(0, 4096*97)])

    def test_native_replay_compares_walls_beyond_the_first_48(self):
        fields = [0] * 96
        fields[61] = 8192
        expected = porttrace.HEADER.pack(*fields)
        fields[91] = -1
        result = controls.compare_state(expected, porttrace.HEADER.pack(*fields), 1, native=True)
        self.assertEqual(result[:2], ("state", 1))
        self.assertIn("watched wall", result[2])

    def test_player_commands_cannot_be_swapped_at_a_refill(self):
        entry = next(e for e in catalog.entries(DUKE) if e[2] == "pair-1261")
        q = catalog.authored(DUKE)[entry[2]]
        events = ["start 0 TEST.DMO 0 1261 2 1 0", "options 0 2 1 1 0 0 0 0 0 1 0 1",
                  "end 0 1261 1261 0 0 loop-end"]
        trace = bytearray(1261 * porttrace.STRIDE)
        for t in range(1261):
            fields = [0] * 96
            fields[1:3] = [t+1, t+1]
            fields[13:15] = [2522 - (t+1)*2, 2]
            fields[55] = 2
            fields[59:62] = [2, 1, 4]
            for index, stream in ((49, q.seq), (88, q.options["peer"])):
                fields[index:index+5] = playback.dmo_controls(stream, t)
            porttrace.HEADER.pack_into(trace, t * porttrace.STRIDE, *fields)
        for tick in (1259, 1260, 1261):
            offset = (tick-1) * porttrace.STRIDE
            frame = list(porttrace.HEADER.unpack_from(trace, offset))
            self.assertNotEqual(frame[49:54], frame[88:93])
            for player in (1, 2):
                edited = frame.copy()
                if player == 1:
                    edited[49:54], edited[88:93] = frame[88:93], frame[49:54]
                else:
                    edited[88:93] = frame[49:54]
                porttrace.HEADER.pack_into(trace, offset, *edited)
                result = porttrace.check_part(entry, 0, entry[2], trace, events)
                self.assertEqual(result, ("schedule", f"player {player} input at tick {tick}"))
            porttrace.HEADER.pack_into(trace, offset, *frame)

    def test_inspector_uses_the_same_vehicle_reference_as_the_runner(self):
        import inspect_demo

        for vehicle, options in (("boat", []), ("bike", ["--raw-dos"])):
            key = f"ra/custom/{vehicle}-slot-0"
            with (
                patch("sys.argv", ["inspect_demo.py", key, *options]),
                patch.object(inspect_demo, "find_run", side_effect=[Path("."), None]) as find,
                patch.object(inspect_demo, "show_result"),
                patch("builtins.print"),
            ):
                inspect_demo.main()
            self.assertEqual(find.call_args.args, ("dos", None, key, "trace.bin"))

    def test_every_goal_has_a_source_in_the_port_trace(self):
        for game in catalog.COUNTS:
            for q in catalog.authored(game).values():
                fields = dict(porttrace.layout(game, q)[1])
                self.assertEqual(len(set(q.watch)), len(q.watch))
                self.assertLessEqual(len(q.watch), 3)
                # The extra trace words store either sprites or the second player.
                if "peer" in q.options:
                    self.assertFalse(q.watch)
                    self.assertNotIn("p_116", fields)
                for clause in q.goals:
                    key = clause.split(".")[0]
                    self.assertIn(key, fields, (game, q.name, clause))
                    if key.startswith(("p_", "u_", "b_")):
                        self.assertIsNotNone(fields[key], (game, q.name, clause))
                    if key.startswith("sp") and int(key[2:].split("_")[0]) >= 64:
                        self.assertIsNotNone(fields[key], (game, q.name, clause))

    def test_blood_terminal_action_checks_weapon_ammo_target_and_vanilla_effects(self):
        player = blood_actions.PLAYER
        raw = bytearray(146 * player.size)
        for i in range(146):
            player.pack_into(raw, i * player.size, 2, 0, 9 if i < 140 else 8, *([0]*10), 313, 1)
        state = blood_actions.state(raw)
        with patch.object(blood_actions, "manifest", return_value={"state": {"SHOT.DEM": state}}):
            events = ["effects 0 0 0 1"]
            blood_actions.validate("SHOT.DEM", 146, raw, events)
            for field in (0, 1, 49, 53):
                changed = raw.copy()
                changed[145 * player.size + field] ^= 1
                with self.assertRaisesRegex(ValueError, "player state"):
                    blood_actions.validate("SHOT.DEM", 146, changed, events)
            with self.assertRaisesRegex(ValueError, "ammo after trigger"):
                raw[140 * player.size + 5] = 9
                blood_actions.validate("SHOT.DEM", 146, raw, events)
            raw[140 * player.size + 5] = 8
            with self.assertRaisesRegex(ValueError, "not vanilla"):
                blood_actions.validate("SHOT.DEM", 146, raw, ["effects 0 0 0 0"])

    def test_legacy_fifo_checks_the_last_command_and_ignores_stale_disk_bytes(self):
        one, two = (blood.recording(k) for k in ("ONE.DEM", "TWO.DEM"))
        a = blood_actions.QUEUED.pack(32, 1024, -3*16384, 512, 1, 0, 0, 0, 65536)
        b = blood_actions.QUEUED.pack(32, -1280, 5*16384, -256, 2, 0, 0, 0, -65536)
        names = ["ONE.DEM", "TWO.DEM"]
        pair = [one + two[-22:], two]
        blood_actions.check_queue(names, pair, a+a+b)
        with self.assertRaisesRegex(ValueError, "Incomplete DOS"):
            list(blood_actions.legacy_inputs(two[:-1]))
        for raw in (a+a, a+a+a, a+b+a, a+a+b+b):
            with self.assertRaisesRegex(ValueError, "Blood FIFO"):
                blood_actions.check_queue(names, pair, raw)
        for field in range(9):
            raw = bytearray(a+a+b)
            raw[len(a)*2 + field*4] ^= 1
            with self.assertRaisesRegex(ValueError, "Blood FIFO command"):
                blood_actions.check_queue(names, pair, raw)

    def test_blood_terminal_pair_differs_only_by_the_trigger(self):
        shot, idle, trigger = (blood.recording(name+".DEM") for name in ("SHOT", "IDLE", "TRIGGER"))
        self.assertEqual(trigger[411:], shot[411:len(trigger)])
        changes = [(i, a, b) for i, (a, b) in enumerate(zip(shot, idle, strict=True)) if a != b]
        self.assertEqual(changes, [(411 + 137*blood_actions.COMMAND.size + 8, 4, 0)])
        for name in blood_actions.NEW:
            self.assertEqual(blood.recording(name), blood_actions.generate(name))

    def test_blood_playlist_checks_samples_and_effects_per_segment(self):
        names = ["ONE.DEM", "TWO.DEM"]
        refs = [{"inputs": 1}, {"inputs": 2}]
        player = blood_actions.PLAYER
        a = player.pack(2, *range(12), 313, 1)
        b = player.pack(3, *range(12), -1, 0)
        data = {"state": {name: blood_actions.state(raw) for name, raw in zip(names, [a, a+b])}}
        events = ["effects 0 0 0 1", "effects 1 0 0 1"]
        with patch.object(blood_actions, "manifest", return_value=data):
            check = blood_actions.validate_group
            check(names, refs, a+a+b, events)
            for wrong in (a+b, a+a+b+b, b+a+a, a+a+a):
                with self.assertRaises(ValueError):
                    check(names, refs, wrong, events)
            for bad in (events[:1], events*2, [events[0], events[0]], [events[0], "effects 1 0 0 0"]):
                with self.assertRaises(ValueError):
                    check(names, refs, a+a+b, bad)

    def test_blood_inspector_pinpoints_ammo_and_target_differences(self):
        from inspect_demo import blood_rows, difference

        with tempfile.TemporaryDirectory(dir=kit.BASE) as tmp:
            folder = Path(tmp)
            one = blood_actions.PLAYER.pack(2, *range(12), -1, 0)
            two = blood_actions.PLAYER.pack(2, *range(11), 50, 313, 1)
            (folder / "trace.bin").write_bytes(porttrace.BTICK.pack(0, 1, 1, 16, 2, 3, 4)*2)
            (folder / "player.bin").write_bytes(one + two)
            a = list(blood_rows(folder, "trace.bin", True))
            (folder / "player.bin").write_bytes(one*2)
            prev, before, after = difference(a, blood_rows(folder, "trace.bin", True))
            self.assertEqual(prev, a[0])
            self.assertEqual((before[2]["ammo11"], after[2]["ammo11"]), (50, 11))
            self.assertEqual((before[2]["target"], after[2]["target"]), (313, -1))
            (folder / "player.bin").write_bytes(one)
            with self.assertRaisesRegex(ValueError, "Incomplete Blood"):
                list(blood_rows(folder, "trace.bin", True))

    def test_blood_map_profile_and_skill_are_checked_before_the_digest(self):
        entry = next(e for e in catalog.entries("blood") if e[2] == "TEST001.DEM")
        blob, _, aim = blood.inputs([entry[2]], entry[3])
        _, skill, episode, level = struct.unpack_from("<BBii", blob[0], 38)
        count = int(entry[3]["inputs"])
        start = f"start 0 BLOOD000.DEM {level} {count} 1 0 {episode}"
        profile = f"profile 0 {aim} {aim} 0 {skill}"
        end = f"end 0 {count} {count} 0 0 last-input"
        with patch.object(blood, "compare_trace") as match:
            self.assertEqual(porttrace.compare(entry, b"", [start, profile, end])[0], "pass")
            for line, field in ((0, 3), (0, 5), (0, 7), (1, 3), (1, 5)):
                lines = [start, profile, end]
                words = lines[line].split()
                words[field] = str(int(words[field]) ^ 1)
                lines[line] = " ".join(words)
                self.assertEqual(porttrace.compare(entry, b"", lines)[0], "header")
            match.assert_called_once()

    def test_tagged_regressions_remain_selectable(self):
        tagged = {}
        for g in (DUKE, RR, RA):
            for game, kind, name, info in suites.entries(g):
                if info.get("issue") in (372, 711, 1018):
                    tagged.setdefault(info["issue"], set()).add((game, kind, name))
        self.assertEqual(tagged[372], {
            (RA, kind, f"{vehicle}-slot-{slot}") for vehicle in ("bike", "boat") for slot in (0, 1)
            for kind in ("custom", "gameplay")
        } | {
            (RA, "controls", name) for vehicle in ("bike", "boat")
            for name in (f"cheat-{vehicle}", f"native-edm-{vehicle}-slot-0")
        })
        self.assertEqual(tagged[711], {
            (RR, "controls", name) for name in ("silent-attract", "music-episode-1", "music-episode-2")
        })
        self.assertEqual(tagged[1018], {
            (DUKE, kind, f"{prefix}{key}-{state}")
            for key in ("last", "alternate") for state in ("empty", "after-pickup")
            for kind, prefix in (("custom", ""), ("gameplay", ""), ("controls", "shortcut-"))
        })

    def test_vanilla_slot_zero_requires_the_original_dos_duplicate(self):
        for vehicle in ("bike", "boat"):
            zero, one = (f"{vehicle}-slot-{i}" for i in range(2))
            e = next(entry for entry in catalog.entries(RA) if entry[2] == zero)
            self.assertNotEqual(catalog.baselines(RA)[zero]["full"], catalog.baselines(RA)[one]["full"])
            for result in (("pass", ""), ("state", "missing DOS duplicate")):
                with patch.object(porttrace, "check_part", return_value=result) as check:
                    verdict = porttrace.compare(e, bytes(porttrace.STRIDE), [])
                self.assertEqual(check.call_args.args[2], zero)
                self.assertEqual(verdict[0], result[0])

    def test_vehicle_ammo_and_sentinel_are_independent_of_the_cheat(self):
        lines = [
            "vehicle 0 13 1 1 0 300 300 0 1 40",
            "vehicle 1 1 0 0 1 300 300 300 1 40",
            "vehicle 2 13 1 1 0 300 300 0 1 40",
            "vehicle 3 1 0 0 1 300 300 300 1 40",
        ]
        controls.check_cheat("cheat-bike", lines)
        for wrong in ([line.replace("300", "299") for line in lines],
                      lines[:3], [*lines[:3], lines[3].replace("1 40", "0 0")]):
            with self.assertRaises(ValueError):
                controls.check_cheat("cheat-bike", wrong)

    def test_next_level_keeps_inventory_and_clears_access_keys(self):
        before = "exit 0 0 1 8 0 13335 0 0 100 1 41 0 0 0 1 1031 1"
        after = "spawn 1 0 1 4 0 1930 870 384 100 1 41 0 0 0 0 1031 1"
        controls.check_spawn(DUKE, "next-spawn", [before, after])
        for i in range(1, 17):
            words = after.split()
            words[i] = str(int(words[i]) ^ 1)
            with self.assertRaises(ValueError, msg=f"spawn field {i}"):
                controls.check_spawn(DUKE, "next-spawn", [before, " ".join(words)])

    def test_rewind_compares_both_commands_and_simulation(self):
        n = 3
        raw = bytes(n * porttrace.STRIDE)
        for word, status in ((1, "state"), (4, "state"), (11, "rng"), (49, "state"), (53, "state")):
            data = bytearray(raw)
            data[2 * porttrace.STRIDE + 4 * word] = 1
            self.assertIsNone(controls.compare_state(raw, data, n-1))
            self.assertEqual(controls.compare_state(raw, data, n)[:2], (status, 3))

    def test_native_rewind_requires_both_restores_and_replayed_state(self):
        events = ["restored 2536 2520 2524", "seek 2524 2524",
                  "restored 2553 1 3", "seek 3 3"]
        self.assertEqual(controls.edm_passes(events, 2537, 60, True),
                         [(0, 2536), (2519, 2536), (0, 2537)])
        for i, line in enumerate(events):
            with self.subTest(line=line), self.assertRaises(ValueError):
                controls.edm_passes(events[:i] + events[i+1:], 2537, 60, True)
        reference = porttrace.HEADER.pack(0, 2520, 2520, *([0]*93))
        replay = porttrace.HEADER.pack(0, 2537, 2537, *([0]*93))
        self.assertIsNone(controls.compare_state(reference, replay, 1, offset=17, native=True))
        for pos in (4, 8, 49*4, 256, 736, 2272, porttrace.STRIDE-4):
            changed = bytearray(replay)
            changed[pos] ^= 1
            result = controls.compare_state(reference, changed, 1, offset=17, native=True)
            self.assertEqual(result[:2], ("state", 1))

    def test_raw_edm_requires_all_snapshots_and_the_requested_format(self):
        entry = next(e for e in controls.entries(DUKE) if e[2] == "native-edm-raw")
        header = bytearray(32)
        header[:11] = b"E32SAVEGAME"
        header[25:28] = bytes((1, 0, 0))
        struct.pack_into("<I", header, 28, 61)
        raw = b"".join(porttrace.HEADER.pack(0, i+1, *([0] * 94)) for i in range(60))
        events = ["selected 1 0 0 1 1 1 0", "start 0 edemo001.edm 0 61 1 1 0",
                  *(f"snapshot {t} 0" for t in range(7, 61, 7)), "end 0 60 60 0 0 edm"]
        for fault in ("none", "format", "missing", "timing", "extra"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory(dir=kit.BASE) as tmp:
                wd = Path(tmp)
                data, lines = header.copy(), events.copy()
                if fault == "format":
                    data[26] = 1
                if fault == "missing":
                    del lines[2]
                if fault == "timing":
                    lines[2] = "snapshot 8 0"
                if fault == "extra":
                    lines.insert(3, lines[2])
                (wd / controls.EDM).write_bytes(data + b"sYnCEnD!")
                (wd / "commands.bin").write_bytes(bytes(controls.COMMAND.size * 60))
                with patch.object(controls, "launch", return_value=(raw, lines)):
                    args = (entry, None, wd, raw, ["closed 61 0 1"])
                    if fault == "none":
                        self.assertEqual(controls.native(*args), ("pass", 60, ""))
                    else:
                        with self.assertRaisesRegex(ValueError, "recording options|EDM snapshot"):
                            controls.native(*args)

    def test_edm_round_trip_requires_the_last_tick_and_reports_reader_errors(self):
        for ticks in (59, 60):
            name = f"native-edm-{ticks}"
            e = next(item for item in controls.entries(DUKE) if item[2] == name)
            header = bytearray(32)
            header[:11] = b"E32SAVEGAME"
            header[25:28] = bytes((1, 1, 3))
            struct.pack_into("<I", header, 28, ticks+1)
            raw = b"".join(porttrace.HEADER.pack(0, i+1, *([0] * 94)) for i in range(ticks))
            lines = [f"closed {ticks+1} 0 1"]
            events = ["selected 1 0 0 1 1 1 0", f"start 0 edemo001.edm 0 {ticks+1} 1 1 0"]
            if ticks == 59:
                events.append("end 0 59 59 0 0 edm")
            else:
                events += ["snapshot 60 -8", "end 0 59 59 0 6 corrupt"]
            replay = raw[:59*porttrace.STRIDE]
            with tempfile.TemporaryDirectory(dir=kit.BASE) as tmp:
                wd = Path(tmp)
                (wd / controls.EDM).write_bytes(header + b"sYnCEnD!")
                (wd / "commands.bin").write_bytes(bytes(controls.COMMAND.size * ticks))
                with patch.object(controls, "launch", return_value=(replay, events)):
                    status, count, detail = controls.native(e, None, wd, raw, lines)
                self.assertEqual(count, 59)
                if ticks == 59:
                    self.assertEqual(status, "pass")
                else:
                    self.assertEqual(status, "truncated")
                    self.assertIn("code 6", detail)
                    self.assertIn("-8 at 60", detail)
