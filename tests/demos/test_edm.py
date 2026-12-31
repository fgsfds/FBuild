"""Native file integrity, playback isolation and reviewed fixture replacement."""

import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import blood
import blood_actions
import controls
import kit
import ports
import suites
import update_enhanced
from enhanced import cases, edm, red_edm, replay, trace


class NativeInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = suites.recipes()

    def test_every_gameplay_case_has_its_own_recording(self):
        edm.inventory(self.entries)
        self.assertEqual(len({edm.path(key) for key in self.entries}), len(self.entries))
        for key in self.entries:
            with self.subTest(case=key):
                self.assertEqual(kit.sha(edm.path(key).read_bytes()), trace.references()[key]["edm"])
        for key in ("ps/gameplay/..", "ps/custom/shot", "blood/gameplay/x/y", "other/gameplay/shot",
                    "duke/gameplay/..", "../gameplay/shot", "ra/controls/shot"):
            with self.assertRaises(ValueError):
                edm.path(key)

    def test_audit_rejects_extra_or_missing_files(self):
        key = "blood/gameplay/last-shot"
        subset = {key: self.entries[key]}
        with tempfile.TemporaryDirectory() as tmp, patch.object(trace, "EXPECTED", Path(tmp) / "expected.json"):
            path = edm.path(key)
            with self.assertRaisesRegex(ValueError, "Missing"):
                edm.inventory(subset)
            path.parent.mkdir(parents=True)
            path.touch()
            edm.inventory(subset)
            path.with_name("extra.edm").touch()
            with self.assertRaisesRegex(ValueError, "unexpected"):
                edm.inventory(subset)

    def test_truncation_extensions_and_cross_port_files(self):
        for key in ("blood/gameplay/shot", "notblood/gameplay/shot", "ps/gameplay/fractional-turns",
                    "duke/gameplay/fractional-aim"):
            entry = self.entries[key]
            data = edm.path(key).read_bytes()
            commands = cases.inputs(entry)[0]
            wrong = "notblood" if entry[0] == "blood" else "blood"
            for bad in (data[:-1], data + b"\0", b"bad" + data[3:], edm.path(f"{wrong}/gameplay/shot").read_bytes()):
                with self.subTest(case=key), self.assertRaises(ValueError):
                    edm.validate(entry, commands, bad)

    def test_decode_detects_mutations_even_with_updated_checksum(self):
        for key, offset in (("blood/gameplay/napalm-v10x", 1117),
                            ("blood/gameplay/last-weapon", -1),
                            ("notblood/gameplay/fast-switch", 1434),
                            ("notblood/gameplay/enemy-behavior", 1125),
                            ("notblood/gameplay/shot", 40),
                            ("ps/gameplay/weapon-cycle", edm.PS_HEADER+14),
                            ("ps/gameplay/fractional-turns", edm.PS_HEADER+25),
                            ("ps/gameplay/packet-item", edm.PS_HEADER+50*edm.PS_INPUT.size+19)):
            entry = self.entries[key]
            data = bytearray(edm.path(key).read_bytes())
            data[offset] ^= 1
            commands = cases.inputs(entry)[0]
            reference = trace.references()[key]
            with self.subTest(case=key), self.assertRaisesRegex(ValueError, "digest"):
                edm.verify(entry, commands, data, reference)
            with self.subTest(case=key), self.assertRaises(ValueError):
                edm.verify(entry, commands, data, dict(reference, edm=kit.sha(data)))

    def test_reader_stages_no_synthetic_input_and_uses_opposite_preference(self):
        class Started(Exception):
            pass

        def launch(folder, args, env):
            self.assertEqual(args[-2:], ["-playback", edm.OUTPUT])
            self.assertEqual((folder / edm.OUTPUT).read_bytes(), edm.path(key).read_bytes())
            for name in ("commands.bin", "polls.bin", "level.bin"):
                self.assertFalse((folder / name).exists())
            self.assertEqual((env["CC_ENHANCED"], env["CC_VANILLA_PREF"]), (1, 1))
            for flag in ("CC_BLOOD_GAME", "CC_POWER_GAME", "CC_TRAINING", "CC_WRITER"):
                self.assertNotIn(flag, env)
            raise Started

        for key in ("blood/gameplay/shot", "notblood/gameplay/fast-switch", "ps/gameplay/fractional-turns"):
            with (self.subTest(case=key), tempfile.TemporaryDirectory() as tmp,
                  patch.object(ports, "runtime", return_value=["port"]),
                  patch.object(replay, "environment", side_effect=lambda **kw: kw),
                  patch.object(replay, "files", side_effect=launch), self.assertRaises(Started)):
                replay.observe(self.entries[key], None, Path(tmp))

    def test_rednukem_plays_the_stored_file_without_a_writer_or_dmo(self):
        class Started(Exception):
            pass

        def launch(folder, args, env):
            self.assertEqual(args[-2:], ["-playback", controls.EDM+":0"])
            self.assertEqual((folder / controls.EDM).read_bytes(), edm.path(key).read_bytes())
            self.assertEqual((env["CC_CONTROL"], env["CC_VANILLA_PREF"]), ("read", "1"))
            self.assertNotIn("CC_EDM_FIXTURE", env)
            self.assertNotIn("-record", args)
            for filename in ("commands.bin", "TEST.DMO", "record", "enhanced"):
                self.assertFalse((folder / filename).exists())
            raise Started

        for game in cases.RED:
            key = game + "/gameplay/single-tick"
            with (self.subTest(game=game), tempfile.TemporaryDirectory() as tmp,
                  patch.object(ports, "runtime", return_value=["rednukem"]),
                  patch.object(ports, "environment", side_effect=lambda **kw: kw),
                  patch.object(ports, "execute", side_effect=launch), self.assertRaises(Started)):
                replay.observe(self.entries[key], None, Path(tmp))

    def test_rednukem_rejects_swapped_and_damaged_snapshots(self):
        key = "duke/gameplay/fractional-aim"
        entry = self.entries[key]
        commands = cases.inputs(entry)[0]
        data = edm.path(key).read_bytes()
        other = edm.path("rr/gameplay/fractional-aim").read_bytes()
        with self.assertRaisesRegex(ValueError, "fixture"):
            edm.validate(entry, commands, other)
        for offset, reason in (
            (13, "version"), (69, "settings"), (328, "settings"),
            (data.index(b"blK:swsp")+8, "wall count"),
            (data.index(red_edm.EMPTY_QUOTES)+5, "CON text"),
            (data.index(b"sYnC")+4, "interval"), (data.index(b"dIfF"), "snapshot difference"),
        ):
            bad = bytearray(data)
            bad[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, reason):
                edm.verify(entry, commands, bad, dict(trace.references()[key], edm=kit.sha(bad)))
        # A command mismatch at the very end must also fail offline.
        commands = bytearray(commands)
        commands[-1] ^= 1
        with self.assertRaisesRegex(ValueError, "EDM command"):
            edm.validate(entry, commands, data)

    def test_rednukem_rejects_partial_or_oversized_compressed_inputs(self):
        for bad in (b"\xf0", b"\x20a", b"\x10a\1", b"\x10a\0\0", b"\x10a\2\0", b"\x10a\1\0"):
            with self.subTest(data=bad), self.assertRaises(ValueError):
                red_edm.decode(bad, 4)

    def test_single_tick_reaches_every_game_and_has_nonzero_input(self):
        for game in suites.PORTS:
            key = game + "/gameplay/single-tick"
            with self.subTest(game=game):
                commands, _, _ = cases.inputs(self.entries[key])
                self.assertEqual(trace.references()[key]["ticks"], 1)
                if game == "ps":
                    self.assertEqual(len(commands), 40)
                    self.assertEqual(struct.unpack_from("<i", commands)[0], 1)
                    self.assertTrue(any(commands[4:16]))
                elif game in cases.RED:
                    self.assertEqual(len(commands), 20)
                    self.assertTrue(any(commands))
                else:
                    self.assertTrue(any(blood_actions.QUEUED.unpack(commands)[1:4]))

    def test_rednukem_keeps_both_fractional_axes(self):
        for g in cases.RED:
            entry = self.entries[f"{g}/gameplay/fractional-aim"]
            commands = list(struct.iter_unpack("<5i", cases.inputs(entry)[0]))
            for tick in (1, 59, 60, 61, len(commands)):
                turn, look = commands[tick-1][-2:]
                self.assertTrue(turn % 131072 and look % 65536)

    def test_selection_requires_the_whole_requested_queue(self):
        entry = next(e for e in blood.reported() if e[2] == "attract-priority")
        demo = blood.recording(entry[3]["requested"])
        commands = b"".join(blood_actions.QUEUED.pack(*c) for c in blood_actions.legacy_inputs(demo))
        raw = bytes(ports.BTICK.size * (len(commands)//blood_actions.QUEUED.size))
        with (tempfile.TemporaryDirectory() as tmp, patch.object(ports, "compare", return_value=("pass", 262, "")) as check,
              patch.object(blood_actions, "validate_group")):
            folder = Path(tmp)
            (folder / "decoded.bin").write_bytes(commands)
            (folder / "player.bin").touch()
            self.assertEqual(ports.check_blood(entry, folder, raw, [])[0], "selection")
            check.return_value = "rng", 262, "different seed"
            self.assertEqual(ports.check_blood(entry, folder, raw, [])[0], "rng")
            (folder / "decoded.bin").write_bytes(commands[:-1])
            self.assertEqual(ports.check_blood(entry, folder, raw, [])[0], "schedule")


class NativeUpdates(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.key = "ps/gameplay/fractional-turns"
        self.recording = edm.path(self.key).read_bytes()
        self.row = trace.references()[self.key]
        self.enterContext(patch.object(trace, "EXPECTED", self.root / "expected.json"))
        self.enterContext(patch.object(update_enhanced, "BASE", self.root))
        self.enterContext(patch.object(update_enhanced.build, "verify", return_value={"verified": True}))
        self.enterContext(patch.object(update_enhanced.frozen, "verify"))
        self.enterContext(patch("builtins.print"))
        self.addCleanup(trace.references.cache_clear)
        trace.EXPECTED.write_bytes(trace.encode({}))
        self.folder = self.root / "reports" / "capture-edm"
        target = self.folder / self.key
        target.mkdir(parents=True)
        self.output = target / edm.OUTPUT
        self.output.write_bytes(self.recording)
        (target / "candidate.json").write_text(json.dumps([self.row]*2))
        meta = dict(mode="capture", fast=True, suite="enhanced", baseline=trace.revision(),
                    status={"captured": 1}, builds={"ports": {"verified": True}}, capture_ids=[self.key])
        (self.folder / "summary.json").write_text(json.dumps(meta))
        (self.folder / "results.csv").write_text(
            "test,status,suite,observations\n" + self.key + ",captured,enhanced,5\n")

    def test_review_and_apply(self):
        update_enhanced.update(self.folder)
        self.assertFalse(edm.path(self.key).exists())
        update_enhanced.update(self.folder, apply=True)
        self.assertEqual(edm.path(self.key).read_bytes(), self.recording)
        self.assertEqual(trace.references()[self.key], self.row)

    def test_corrupt_file_or_partial_write_does_not_change_references(self):
        initial = trace.revision()
        path = edm.path(self.key)
        path.parent.mkdir(parents=True)
        path.write_bytes(b"old")
        self.output.write_bytes(self.recording[:-1])
        with self.assertRaisesRegex(ValueError, "digest"):
            update_enhanced.update(self.folder, apply=True)
        self.assertEqual(path.read_bytes(), b"old")
        self.output.write_bytes(self.recording)
        write = update_enhanced.atomic_write

        def fail_at_manifest(dest, data):
            if dest == trace.EXPECTED:
                raise OSError("manifest unavailable")
            write(dest, data)

        with patch.object(update_enhanced, "atomic_write", side_effect=fail_at_manifest), self.assertRaises(OSError):
            update_enhanced.update(self.folder, apply=True)
        self.assertEqual(trace.revision(), initial)
        self.assertEqual(path.read_bytes(), b"old")


if __name__ == "__main__":
    unittest.main()
