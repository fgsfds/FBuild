"""Suite boundaries, independent enhanced observations and safe local updates."""

import csv
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import blood_actions
import frozen
import inspect_demo
import kit
import live
import ports
import run
import suites
import update_enhanced as update
from enhanced import cases, edm, replay, trace


def select(*options):
    with patch.object(sys, "argv", ["run.py", *options]):
        args, groups = run.arguments()
    return args, {key: entry for items in groups.values() for key, entry in items.items()}


class Boundaries(unittest.TestCase):
    def test_default_is_disjoint_union(self):
        _, default = select()
        _, dos = select("--suite", "dos")
        _, enhanced = select("--suite", "enhanced")
        self.assertEqual(len(dos), 2622)
        self.assertEqual(len(enhanced), 316)
        self.assertTrue(dos.keys().isdisjoint(enhanced))
        self.assertEqual(default, {**dos, **enhanced})
        self.assertTrue(all(e[1] in suites.DOS for e in dos.values()))
        self.assertTrue(all(e[1] in suites.ENHANCED for e in enhanced.values()))
        self.assertEqual({e[0] for e in enhanced.values() if e[1] == "gameplay"}, set(suites.PORTS))

    def test_dos_verification_never_selects_port_inputs(self):
        args, entries = select("dos")
        self.assertFalse(args.fast)
        self.assertEqual(len(entries), 2420)
        self.assertEqual(sum(e[1] == "scripted" for e in entries.values()), 45)
        self.assertFalse(any(e[0] == "notblood" or e[1] in suites.ENHANCED for e in entries.values()))
        self.assertEqual(entries, select("audit", "--suite", "dos")[1])

    def test_capture_cannot_select_dos_or_supporting_probes(self):
        args, entries = select("capture")
        self.assertTrue(args.fast)
        self.assertEqual(args.suite, "enhanced")
        self.assertEqual(entries, suites.recipes())
        for options in (("capture", "--suite", "dos"), ("capture", "--sets", "recording"),
                        ("capture", "--games", "wh1"), ("dos", "--suite", "enhanced"),
                        ("dos", "--games", "notblood"), ("--suite", "dos", "--sets", "gameplay"),
                        ("--suite", "enhanced", "--sets", "custom")):
            with self.subTest(options=options), patch("sys.stderr"), self.assertRaises(SystemExit):
                select(*options)

    def test_both_ports_get_distinct_identifiers(self):
        _, both = select("--games", "blood", "--match", "ONE.DEM$", "--sets", "blood")
        self.assertEqual(set(both), {"blood/blood/ONE.DEM", "notblood/blood/ONE.DEM"})
        _, single = select("--blood-port", "notblood", "--match", "^blood/blood/ONE.DEM$")
        self.assertEqual(list(single), ["notblood/blood/ONE.DEM"])
        _, single = select("--blood-port", "nblood", "--games", "blood", "--match", "^blood/blood/ONE.DEM$")
        self.assertEqual(list(single), ["blood/blood/ONE.DEM"])

    def test_notblood_writer_is_an_explicit_separate_probe(self):
        _, entries = select("--games", "notblood")
        for name, expected in (("blood/ONE.DEM", False), ("recording/dos-writer", True)):
            entry = suites.source(entries["notblood/" + name])
            with (tempfile.TemporaryDirectory() as tmp,
                  patch.object(ports, "runtime", return_value=["notblood.exe"]),
                  patch.object(ports, "environment", side_effect=lambda **kw: kw)):
                _, env = ports.prepare(entry, None, Path(tmp), blood_port="notblood")
                self.assertEqual("CC_DOS_RECORD" in env, expected)

    def test_environment_cannot_change_recording_mode(self):
        with (patch.dict(os.environ, {"CC_BLOOD_GAME": "1", "CC_ENHANCED": "1", "CC_RECORD": "964"}),
              patch.dict(sys.modules, {"background": Mock()})):
            env = live.environment(CC_RECORD=0)
        self.assertEqual(env["CC_RECORD"], "0")
        self.assertNotIn("CC_BLOOD_GAME", env)
        self.assertNotIn("CC_ENHANCED", env)

    def test_enhanced_audit_needs_no_licensed_data(self):
        with patch.object(kit, "LOCAL", kit.BASE / "empty"):
            _, selected = select("audit", "--sets", "gameplay")
            self.assertEqual(selected.keys(), trace.references().keys())
            for entry in selected.values():
                self.assertEqual(replay.check("audit", entry, None, None), ("checked", 0, ""))

    def test_mixed_report_inspects_notblood_without_reading_nblood(self):
        key = "notblood/gameplay/fast-switch"
        with tempfile.TemporaryDirectory() as tmp, patch.object(inspect_demo, "BASE", Path(tmp)):
            report = Path(tmp) / "reports" / "ports-123"
            case = report / key
            case.mkdir(parents=True)
            (case / "stdout.txt").touch()
            (report / "summary.json").write_text(json.dumps({"fast": True, "blood_port": "both"}))
            (report / "results.csv").write_text("test,status,observations,details\n" + key + ",state,5,drift\n")
            with patch.object(sys, "argv", ["inspect_demo.py", key]), patch("builtins.print") as out:
                inspect_demo.main()
            self.assertIn("enhanced gameplay", str(out.call_args_list))
            self.assertIn("drift", str(out.call_args_list))

    def test_dos_lock_catches_missing_new_and_changed_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for name in ("fixtures/cases/duke/first/TEST.DMO", "expected/first.json"):
                p = base / name
                p.parent.mkdir(parents=True)
                p.write_bytes(b"unchanged")
            lock = base / "dos.lock.json"
            lock.write_text(json.dumps(frozen.inventory(base)))
            frozen.verify_dos(base)
            for p in (base / "expected/first.json", base / "fixtures/cases/duke/first/TEST.DMO"):
                p.write_bytes(b"tampered")
                with self.assertRaisesRegex(ValueError, "Frozen DOS data"):
                    frozen.verify_dos(base)
                p.unlink()
                with self.assertRaisesRegex(ValueError, "Frozen DOS data"):
                    frozen.verify_dos(base)
                p.write_bytes(b"unchanged")
            (base / "fixtures/new").touch()
            with self.assertRaisesRegex(ValueError, "Frozen DOS data"):
                frozen.verify_dos(base)


class Observations(unittest.TestCase):
    def test_channels_and_first_bad_block(self):
        samples = [(bytes([i]), i) for i in range(200)]
        expected = trace.measure("a"*64, samples)
        self.assertEqual(trace.compare(expected, expected), ("pass", 200, ""))
        for field, value, status in ((0, b"!", "state"), (1, 42, "rng")):
            changed = samples.copy()
            pair = list(changed[135])
            pair[field] = value
            changed[135] = tuple(pair)
            observed = trace.measure("a"*64, changed)
            result, count, detail = trace.compare(expected, observed)
            self.assertEqual((result, count), (status, 200))
            self.assertIn("129..200", detail)
        for wanted, result, status in ((None, expected, "missing"),
                                       (expected, trace.measure("b"*64, samples), "input"),
                                       (expected, trace.measure("a"*64, samples[:-1]), "length")):
            self.assertEqual(trace.compare(wanted, result)[0], status)
        with self.assertRaises(ValueError):
            trace.measure("a"*64, [])

    def test_rejects_duplicate_and_corrupt_references(self):
        key = "blood/gameplay/shot"
        valid = trace.measure("a"*64, [(b"one", 0)])
        self.assertEqual(trace.parse(trace.encode({key: valid})), {key: valid})
        for bad in (dict(valid, state="bad"), dict(valid, ticks=True), dict(valid, blocks=[]),
                    dict(valid, ticks=0), dict(valid, extra=1)):
            with self.assertRaises(ValueError):
                trace.parse(trace.encode({key: bad}))
        with self.assertRaises(ValueError):
            trace.parse(trace.encode({"duke/custom/shot": valid}))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            trace.parse('{"version":1,"cases":{},"cases":{}}')

    def test_identity_includes_settings_and_real_input_bytes(self):
        recipes = suites.recipes()
        normal = recipes["notblood/gameplay/normal-switch"]
        fast = recipes["notblood/gameplay/fast-switch"]
        a, b = cases.inputs(normal), cases.inputs(fast)
        self.assertEqual(a[:2], b[:2])
        self.assertNotEqual(a[2], b[2])
        cmd = blood_actions.QUEUED.unpack_from(a[0], 139*blood_actions.QUEUED.size)
        self.assertEqual(cmd[5], 1 << 6)
        with patch.object(cases, "blood_commands", return_value=a[0] + b"extra"):
            self.assertNotEqual(cases.inputs(normal)[2], a[2])

    def test_profile_pairs_exercise_different_gameplay(self):
        rows = trace.references()
        for game, a, b in (
            ("notblood", "normal-switch", "fast-switch"), ("notblood", "encounter", "enemy-behavior"),
            ("notblood", "encounter", "projectiles-raze"), ("notblood", "collision", "projectiles"),
            ("notblood", "turnback", "fast-player"), ("notblood", "original-weapons", "enhanced-weapons"),
            ("blood", "napalm-alt", "napalm-v10x"), ("blood", "voodoo-alt", "voodoo-v10x"),
            ("ww2gi", "colt-default-damage", "colt-single-damage"),
        ):
            with self.subTest(game=game, first=a, second=b):
                self.assertNotEqual(rows[f"{game}/gameplay/{a}"]["state"], rows[f"{game}/gameplay/{b}"]["state"])

    def test_capture_rejects_an_unstable_replay(self):
        entry = suites.recipes()["ps/gameplay/fractional-turns"]
        results = [trace.measure("a"*64, [(b"one", i)]) for i in (1, 2)]
        with tempfile.TemporaryDirectory() as tmp, patch.object(replay, "observe", side_effect=results) as observe:
            wd = Path(tmp)
            self.assertEqual(replay.check("capture", entry, None, wd)[0], "unstable")
            self.assertEqual(observe.call_count, 2)
            self.assertNotEqual(*[call.args[2] for call in observe.call_args_list])
            self.assertFalse((wd / "candidate.json").exists())


class Updates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.folder = base / "reports" / "capture-1"
        self.dest = base / "expected.json"
        self.key = "duke/gameplay/single-tick"
        original = trace.references()
        reference = original[self.key]
        self.second_key = "duke/gameplay/lean-right"
        self.original = trace.encode({self.key: reference, self.second_key: original[self.second_key]})
        self.dest.write_bytes(self.original)
        self.candidate = trace.measure(reference["inputs"], [(b"new", 33)])
        self.file = self.folder / self.key / "candidate.json"
        self.file.parent.mkdir(parents=True)
        self.candidate["edm"] = reference["edm"]
        self.recording = edm.path(self.key).read_bytes()
        (self.file.parent / edm.OUTPUT).write_bytes(self.recording)
        self.file.write_text(json.dumps([self.candidate]*2))
        self.meta = dict(mode="capture", fast=True, suite="enhanced", baseline=kit.sha(self.original),
                         status={"captured": 1}, builds={"ports": {"version": 1}}, capture_ids=[self.key])
        self.save_report()
        self.enterContext(patch.object(update, "BASE", base))
        self.enterContext(patch.object(trace, "EXPECTED", self.dest))
        self.enterContext(patch.object(update.build, "verify", return_value={"version": 1}))
        self.enterContext(patch.object(frozen, "verify"))
        self.enterContext(patch("builtins.print"))
        self.addCleanup(trace.references.cache_clear)

    def save_report(self):
        (self.folder / "summary.json").write_text(json.dumps(self.meta))
        with (self.folder / "results.csv").open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["test", "status", "suite", "observations"])
            writer.writerow([self.key, "captured", "enhanced", 1])

    def test_review_is_read_only_and_apply_preserves_other_cases(self):
        update.update(self.folder.name)
        self.assertEqual(self.dest.read_bytes(), self.original)
        self.assertFalse(edm.path(self.key).exists())
        update.update(self.folder, apply=True)
        frozen.verify.assert_called()
        self.assertEqual(edm.path(self.key).read_bytes(), self.recording)
        self.assertEqual(trace.parse(self.dest.read_bytes()), {**trace.parse(self.original), self.key: self.candidate})
        with self.assertRaisesRegex(ValueError, "baseline changed"):
            update.update(self.folder, apply=True)

    def test_no_unsupported_or_incomplete_report_can_write(self):
        for field, invalid in (("mode", "ports"), ("fast", False), ("suite", "dos"),
                               ("capture_ids", [self.key, self.key]), ("status", {"error": 1}),
                               ("capture_ids", ["../dos"]), ("capture_ids", [self.key, self.second_key]),
                               ("builds", {"ports": {"version": 2}})):
            old = self.meta[field]
            self.meta[field] = invalid
            self.save_report()
            with self.subTest(field=field), self.assertRaises(ValueError):
                update.update(self.folder, apply=True)
            self.meta[field] = old
            self.assertEqual(self.dest.read_bytes(), self.original)
        with self.assertRaises(ValueError):
            update.update(self.folder.parent, apply=True)

    def test_changed_recipe_or_disagreeing_samples_cannot_be_applied(self):
        for pair in ([self.candidate, dict(self.candidate, rng="f"*64)],
                     [dict(self.candidate, inputs="a"*64)]*2, [self.candidate]):
            self.file.write_text(json.dumps(pair))
            with self.assertRaises(ValueError):
                update.update(self.folder, apply=True)
            self.assertEqual(self.dest.read_bytes(), self.original)

    def test_replace_rechecks_baseline_and_cleans_up(self):
        with self.assertRaisesRegex(ValueError, "Another update"):
            update.replace("out-of-date", b"invalid")
        self.assertEqual(self.dest.read_bytes(), self.original)
        self.assertEqual(list(self.dest.parent.glob("tmp*")), [])


if __name__ == "__main__":
    unittest.main()
