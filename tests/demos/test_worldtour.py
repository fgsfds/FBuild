"""Data-free checks for the optional World Tour comparison."""

import hashlib
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import controls
import frozen
import gearbox
import worldtour
from formats import DUKE, demo


class WorldTourTests(unittest.TestCase):
    def test_world_tour_lock_protects_recordings_inputs_and_results(self):
        frozen.verify_worldtour()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "worldtour"
            folder.mkdir()
            original = {"a.edm": b"EDM", "b.edm": b"another", "gearbox-inputs.json": b"keys",
                        "gearbox.json": b"expected"}
            lock = {key: hashlib.sha256(data).hexdigest() for key, data in original.items()}
            (root / "worldtour.lock.json").write_text(json.dumps(lock))
            for key, data in original.items():
                (folder / key).write_bytes(data)
            frozen.verify_worldtour(root)
            for key, data in original.items():
                path = folder / key
                with self.subTest(key=key):
                    path.write_bytes(data+b"changed")
                    with self.assertRaisesRegex(ValueError, key):
                        frozen.verify_worldtour(root)
                    path.unlink()
                    with self.assertRaisesRegex(ValueError, key):
                        frozen.verify_worldtour(root)
                    path.write_bytes(data)
            (folder / "unverified.edm").touch()
            with self.assertRaisesRegex(ValueError, "unverified.edm"):
                frozen.verify_worldtour(root)

    def test_gearbox_keys_cover_the_whole_frozen_suite_and_use_slot_zero_for_alt(self):
        substitutions = []
        for name, (_, ticks) in worldtour.CASES.items():
            buttons = worldtour.original_buttons(name)
            self.assertEqual(len(buttons), ticks)
            for tick, (command, recorded) in enumerate(zip(worldtour.ACTIONS[name], buttons), 1):
                if command != recorded:
                    self.assertEqual((command, recorded), (13 << 8, 10 << 8))
                    substitutions.append((name, tick))
        self.assertEqual(substitutions, [("wheel", 135), ("alternate", 40), ("alternate", 77), ("alternate", 118)])

    def test_round_trip_uses_physical_key_edges_before_wheel_selection(self):
        edges = [[1, 0], [2, 32], [5, 0], [6, 1 << 50], [7, 1 << 51]]
        self.assertEqual(gearbox.recorded_buttons(dict(keys=edges, ticks=7), 7),
                         [0, 4, 4, 4, 0, 12 << 8, 11 << 8])
        for keys in ([], [[2, 0]], [[1, 0], [1, 32]], [[1, 0], [2, 0]], [[1, 0], [8, 32]], [[1, 123]]):
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                gearbox.recorded_buttons(dict(keys=keys, ticks=7), 7)
        with self.assertRaises(ValueError):
            gearbox.recorded_buttons(dict(keys=edges, ticks=7), 8)

    def test_gearbox_refuses_to_launch_without_input_isolation(self):
        background = Mock()
        background.check_desktop.side_effect = RuntimeError("interactive station")
        with patch.dict(sys.modules, {"background": background}), patch.object(gearbox.subprocess, "Popen") as start:
            with self.assertRaisesRegex(RuntimeError, "interactive station"):
                gearbox.run(Path(), Path(), "incinerator", None, [0], direct=True)
            background.check_desktop.assert_called_once_with(isolate_input=True)
            start.assert_not_called()

    @unittest.skipUnless(sys.platform == "win32", "Win32 window station")
    def test_input_station_and_accessible_input_desktop_are_rejected(self):
        import background

        def info(handle, kind, flags, size, needed):
            flags[2] = int(handle == 1)
            return True

        with patch.object(background, "object_info", info), patch.object(background, "object_name", return_value="WinSta0"):
            for station in (1, 2):
                with self.assertRaisesRegex(RuntimeError, "interactive window station"):
                    background.check_station(station)
        with (patch.object(background, "current", return_value="FBuildTest_" + "a"*32),
              patch.object(background, "check_station"), patch.object(background, "open_input", return_value=5),
              patch.object(background, "done") as close):
            with self.assertRaisesRegex(RuntimeError, "input desktop"):
                background.check_desktop(isolate_input=True)
            close.assert_called_once_with(5)

    @unittest.skipUnless(sys.platform == "win32", "Win32 window station")
    def test_private_desktop_creation_failure_restores_the_coordinator(self):
        import background
        with (patch.object(background, "get_station", return_value=10),
              patch.object(background, "new_station", return_value=11),
              patch.object(background, "check_station"), patch.object(background, "object_name", return_value="Hidden"),
              patch.object(background, "set_station", return_value=True) as switch,
              patch.object(background, "new", return_value=None), patch.object(background, "close_station") as close):
            with self.assertRaises(OSError):
                with background.private_desktop("Test", True):
                    self.fail("The game must never start on the default desktop")
            self.assertEqual([call.args[0] for call in switch.call_args_list], [11, 10])
            close.assert_called_once_with(11)

    def test_gearbox_translations_keep_each_room_and_all_edm_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, (room, ticks) in worldtour.CASES.items():
                with self.subTest(name=name):
                    folder = worldtour.export_room(Path(tmp), name)
                    self.assertEqual((folder / "maps/E5L1.map").read_bytes(), room.serialize(DUKE))
                    data = (folder / "WTTEST.DMO").read_bytes()
                    sequence = [controls.COMMAND.unpack(cmd) for cmd in worldtour.commands(name, ticks)]
                    dos = demo(DUKE, sequence, episode=4)
                    self.assertEqual(dos[4], 117)
                    self.assertEqual(data, dos[:4] + bytes([124]) + dos[5:])
                    self.assertEqual(gearbox.translated_buttons(data, ticks), [cmd[2] for cmd in sequence])

    def test_read_only_exit_inspection_finds_only_nuke_buttons_and_rejects_truncation(self):
        room = worldtour.Room().spr(142, tag=-1).spr(142, pal=14, tag=8).spr(3, pal=1, tag=8)
        data = room.serialize(DUKE)
        for version in (7, 8):
            self.assertEqual(worldtour.map_exits(bytes([version])+data[1:]), {(0, -1), (14, 8)})
        for damaged in (b"", data[:22], data[:-1], b"\0" + data[1:]):
            with self.assertRaises(ValueError):
                worldtour.map_exits(damaged)

    def test_filter_preserves_scenario_order_and_rejects_an_empty_selection(self):
        self.assertEqual(list(worldtour.select("^(water|incinerator)$")), ["incinerator", "water"])
        self.assertEqual(worldtour.select(""), worldtour.CASES)
        with self.assertRaises(ValueError):
            worldtour.select("^missing$")

    def test_keyboard_replay_rejects_unrepresentable_or_invalid_streams(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = worldtour.export_room(Path(tmp), "incinerator")
            data = (folder / "WTTEST.DMO").read_bytes()
            with self.assertRaises(ValueError):
                gearbox.translated_buttons(data[:-1], 96)
            for offset in (4, 5, 6, 7, 10, 675, 679, 681, 687):
                broken = bytearray(data)
                broken[offset] ^= 1
                with self.subTest(offset=offset), self.assertRaises(ValueError):
                    gearbox.translated_buttons(broken, 96)

    def test_long_retail_input_blocks_preserve_holds_and_reset_between_chains(self):
        # A hold crosses the 16,380-byte boundary and continues into a fresh delta chain.
        buttons = [0]*100 + [4]*2450 + [2 << 8, 0]
        stream = bytearray(demo(DUKE, [(0, 0, b, 0, 0) for b in buttons], episode=4))
        stream[4] = 124
        self.assertEqual(gearbox.translated_buttons(stream, len(buttons)), buttons)
        for invalid in (stream[:-1], stream+b"\0"):
            with self.assertRaises(ValueError):
                gearbox.translated_buttons(invalid, len(buttons))
        stream[675+6+16380] ^= 1
        with self.assertRaises(ValueError):
            gearbox.translated_buttons(stream, len(buttons))

    def test_sprite_measurements_cover_the_entire_attack_without_slot_dependencies(self):
        # Include two identical trail segments, a hidden wing effect, a plate
        # and an inactive tile. A different origin must change the fingerprint.
        def entity(tile, x, flags=0, status=1):
            return (x, 0, -20, flags, tile, 0, 32, 32, status, 0, 0, 0, 10)

        ball = entity(5163, 5)
        sprites = [ball, entity(5296, 7, 32768), entity(3, 10, 32768), entity(5180, 2, status=1024), ball]
        self.assertEqual(gearbox.SPRITE.size, 44)
        trace = gearbox.sprite_state(sprites, None)
        self.assertEqual((trace["fireball"], trace["wings"], trace["plate"], trace["firefly"]), (2, 0, 1, 0))
        self.assertEqual(trace, gearbox.sprite_state(reversed(sprites), None))
        for replacement in (entity(5163, 6), entity(5163, 5, status=4), entity(5163, 5, 32768)):
            self.assertNotEqual(trace["poses"], gearbox.sprite_state([replacement]+sprites[1:], None)["poses"])

    def test_rocket_launch_and_splat_fields_are_part_of_the_retail_signature(self):
        tiles = (2605, 2296, 2297, 2298, 2299)
        sprites = [struct.pack("<iiiHhb5Bbb10h", 4950, 0, -8128, 16, tile, 0, 0, 0, 0, 10, 14, 0, 0,
                               0, 4, 1076, 0, 772, 0, -327, 0, 0, 1) for tile in tiles]

        def state(data):
            return gearbox.sprite_state(gearbox.SPRITE.iter_unpack(data), None)

        raw = b"".join(sprites)
        baseline = state(raw)
        self.assertEqual((baseline["rocket"], baseline["splat"]), (1, 4))
        # cstat, xrepeat, yrepeat, ang, xvel and zvel in a Build sprite.
        for slot, tile in enumerate(tiles):
            for field in (12, 20, 21, 28, 32, 36):
                with self.subTest(tile=tile, field=field):
                    changed = bytearray(raw)
                    changed[slot*gearbox.SPRITE.size+field] ^= 1
                    self.assertNotEqual(state(changed)["poses"], baseline["poses"])

    def test_gearbox_baselines_require_each_tick_and_actor_pose(self):
        self.assertEqual(worldtour.references().keys(), worldtour.CASES.keys())
        row = dict(hp=100, position=[0, 0, 0], weapon=1, ammo=0, pending=255, rng=0, poses=0)
        baseline = gearbox.signature([row, row, row])
        for key in ("hp", "position", "weapon", "ammo", "pending", "rng", "poses"):
            with self.subTest(key=key):
                changed = dict(row, **{key: [0, 1, 0] if key == "position" else 42})
                self.assertNotEqual(gearbox.signature([row, changed, row]), baseline)
        self.assertNotEqual(gearbox.signature([row, row]), baseline)

    def test_sampler_uses_the_last_complete_state_and_sends_each_key_edge_once(self):
        # One retail tic can be sampled while movement is still updating.
        now = [0.0]

        def advance(_):
            now[0] += 0.007

        game = Mock()
        game.poll.return_value = None
        observer = Mock()
        observer.word.side_effect = lambda _: max(0, int((now[0]-1.02)/0.035))*100
        observer.frame.side_effect = lambda name, tick: (tick, now[0])
        with patch.object(gearbox, "Observer", return_value=observer), \
                patch.object(gearbox.time, "perf_counter", lambda: now[0]), patch.object(gearbox.time, "sleep", advance):
            samples = gearbox.observe(game, "incinerator", None, [0, 4, 0], False)
        self.assertEqual([tick for tick, _ in samples], [1, 2, 3])
        for tick, timestamp in samples:
            self.assertLess(1.02 + (tick+1)*0.035 - timestamp, 0.008)
        self.assertEqual([args.args for args in observer.key.call_args_list], [(0x11, True), (0x11, False)])

    def test_transport_error_is_distinct_from_gameplay_difference(self):
        frame = [0]*96
        frame[1], frame[28], frame[51] = 1, 24, 4
        row = dict(tick=1, keys=32, movement=0, bits=4, hp=0, position=(0, 0, 0),
                   weapon=0, ammo=25, pending=255, poses=0, rng=0, **dict.fromkeys(gearbox.COUNTERS, 0))

        def compare(**changes):
            return gearbox.compare_ticks("submerged", [4], [tuple(frame)], [dict(row, **changes)])

        result = compare()
        self.assertEqual(result["first_difference"]["ammo"], 1)
        self.assertNotIn("bits", result["first_difference"])
        self.assertNotEqual(result["reference"], result["fbuild_signature"])
        for key in ("tick", "keys", "bits", "movement"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                compare(**{key: 2})

    def test_only_marker_visibility_is_exempt_from_the_live_comparison(self):
        result = dict(first_difference=dict(commentary=1, ammo=None, hp=7))
        self.assertEqual(gearbox.differences("commentary", result), {"hp": 7})
        self.assertEqual(gearbox.differences("bossballs", result), {"commentary": 1, "hp": 7})

    def test_wheel_checks_the_action_and_reports_the_native_selection_separately(self):
        frame = [0]*96
        frame[1], frame[51] = 1, 12 << 8
        row = dict(tick=1, keys=1 << 50, movement=0, bits=0, hp=0, position=(0, 0, 0),
                   weapon=0, ammo=0, pending=0, poses=0, rng=0, **dict.fromkeys(gearbox.COUNTERS, 0))
        result = gearbox.compare_ticks("wheel", [12 << 8], [tuple(frame)], [row])
        self.assertIsNone(result["first_difference"]["pending"])
        self.assertEqual(result["gearbox"]["bits"], [[1, 0]])
        self.assertEqual(result["reference"], result["fbuild_signature"])
        row["pending"] = 255
        self.assertEqual(gearbox.compare_ticks("wheel", [12 << 8], [tuple(frame)], [row])
                         ["first_difference"]["pending"], 1)
        row["keys"] = 1 << 51
        with self.assertRaises(ValueError):
            gearbox.compare_ticks("wheel", [12 << 8], [tuple(frame)], [row])
