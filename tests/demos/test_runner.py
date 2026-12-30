"""Test local FBuild playback and the verified fixtures without starting a game."""

import json
import re
import struct
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import blood
import build
import catalog
import generate
import kit
import ports
import porttrace
import run
import scripted
from formats import DUKE, FIRE, PS, RA, RR, demo, inp
from kit import ile, sha
from reference import (
    check_consumption,
    compare_rows,
    expected_ticks,
    packets,
    power_key_tick,
    signatures,
    world,
)


def setUpModule():
    kit.BASE.mkdir(parents=True, exist_ok=True)


class PacketTests(unittest.TestCase):
    def test_one_tick_per_pair(self):
        data = demo(DUKE, inp(3), peer=inp(2, b=FIRE))
        self.assertEqual(packets(DUKE, data), 6)
        self.assertEqual(list(expected_ticks(DUKE, data)), [(1, 4), (2, 2), (3, 0)])
        rows = [SimpleNamespace(tick=i, input=i, left=6 - i * 2) for i in range(1, 4)]
        check_consumption(DUKE, data, rows)
        rows[1].input += 1
        with self.assertRaisesRegex(ValueError, "input stream"):
            check_consumption(DUKE, data, rows)

    def test_minimum_redneck_block(self):
        for game in (RR, RA):
            self.assertEqual(packets(game, demo(game, inp(1))), 1024)
            self.assertEqual(len(list(expected_ticks(game, demo(game, inp(1), peer=inp(1))))), 512)

    def test_bad_packet_count_and_version(self):
        data = bytearray(demo(DUKE, inp(2), peer=inp(2)))
        data[0] = 3
        with self.assertRaisesRegex(ValueError, "DMO header"):
            list(expected_ticks(DUKE, data))
        data[0] = 4
        data[4] = 108
        with self.assertRaisesRegex(ValueError, "DMO header"):
            list(expected_ticks(DUKE, data))

    def test_powerslave_input_and_tick_numbers(self):
        data = demo(PS, inp(1, frames=0) + inp(1, frames=3) + inp(1, frames=1))
        self.assertEqual(packets(PS, data), 3)
        self.assertEqual(list(expected_ticks(PS, data)), [(2, 3), (2, 2), (2, 1), (3, 1)])
        for invalid in (data[:-1], demo(PS, inp(1, frames=8)), demo(PS, inp(1, frames=-1))):
            with self.assertRaises(ValueError):
                list(expected_ticks(PS, invalid))


class TraceTests(unittest.TestCase):
    def test_transient_difference_with_equal_end_state(self):
        good = b"tick,x,hp\n1,0,100\n2,80,95\n3,0,95\n"
        bad = good.replace(b"2,80", b"2,82")
        with self.assertRaisesRegex(ValueError, "first unequal tick.*2.*x"):
            compare_rows("walk", good, bad)
        with self.assertRaisesRegex(ValueError, "tick count"):
            compare_rows("walk", good, good[:-7])

    def test_only_known_render_fields_are_ignored(self):
        for ps, size in ((False, 44), (True, 43)):
            actors = bytearray(size * 64)
            row = SimpleNamespace(
                ps=ps, parts=[memoryview(bytes(40)), memoryview(bytes(128)), memoryview(actors)]
            )
            baseline = world(row, (1, 4))
            actors[16] = 7
            actors[63 * size + 23] = 15
            self.assertEqual(world(row, (1, 4)) == baseline, not ps)
            actors[20] = 1
            self.assertNotEqual(world(row, (1, 4)), baseline)

    def test_corrupt_generated_demo_and_map(self):
        entry = next(e for e in catalog.entries(DUKE) if e[2] == "jump-land")
        q = catalog.authored(DUKE)[entry[2]]
        data, maps = q.files()
        catalog.audit(entry)
        bad = {"E1L1.MAP": maps["E1L1.MAP"][:-1]}
        for changed in [(data[:-1], maps), (data, bad)]:
            with patch.object(q, "files", return_value=changed), self.assertRaises(ValueError):
                catalog.audit(entry)

    def test_missing_last_tick_only_matches_verified_prefix(self):
        keys = ["tick", "seed", "hp"]
        rows = [(1, 0, 100), (2, 12, 95), (3, 13, 95)]
        sig = signatures(keys, rows)
        self.assertEqual(sig["prefix"], signatures(keys, rows[:-1])["full"])
        self.assertNotEqual(sig["full"], sig["prefix"])
        for index, change in enumerate(((2, 12, 94), (2, 11, 95))):
            actual = signatures(keys, [rows[0], change, rows[-1]])
            self.assertNotEqual(actual["full"][index], sig["full"][index])
            self.assertEqual(actual["full"][1 - index], sig["full"][1 - index])

    def test_segments_must_be_aligned_and_contiguous(self):
        row = bytes(porttrace.STRIDE)
        self.assertEqual(len(list(porttrace.segments(row + b"\1" + row[1:]))), 2)
        for bad in (row[:-1], b"\1" + row[1:], row + b"\2" + row[1:]):
            with self.assertRaises(ValueError):
                list(porttrace.segments(bad))

    def test_ps_seed_and_rr_angle(self):
        header = [0] * 64
        header[11] = -1
        header[48] = -2 * 65536
        fields = [("seed", 11), ("angle", 8)]
        self.assertEqual(list(porttrace.convert(header, fields, b"", 0, RR)), [4294967295, -2])
        self.assertEqual(list(porttrace.convert(header, fields, b"", 0, PS)), [4294967295, 0])


class BloodTests(unittest.TestCase):
    def test_short_map_names_leave_inputs_untouched(self):
        original = blood.recording("TEST066.DEM")
        normalized = blood.shortmap(original)
        self.assertNotEqual(normalized, original)
        self.assertEqual(normalized[:48], original[:48])
        self.assertEqual(normalized[64:], original[64:])
        self.assertEqual(ile(original, 10), ile(normalized, 10))
        self.assertEqual(blood.shortmap(normalized), normalized)

    def test_trace_ordinal_duration_and_middle_input(self):
        name = "TEST046.DEM"
        demos = [name, name]

        def data(ordinal):
            return b"".join(
                struct.pack("<IIIiiii", ordinal, i, 135, 1600, 0, -2, 9) for i in range(1, 263)
            )

        first = data(0)
        good = first + data(1)
        ref = dict(
            inputs=262,
            trace_sha256=sha(first),
            player_sha256=blood.without_seed(first),
            seed="87",
            hp=1600,
            x=0,
            y=-2,
            z=9,
        )
        with patch.object(blood, "manifest", return_value={name: ref}):
            self.assertEqual(blood.compare_trace(good, demos, {"trace_sha256": sha(good)}), 524)
            for bad in (good[:-28], good + first, first + first):
                with self.assertRaises(ValueError):
                    blood.compare_trace(bad, demos, {"trace_sha256": sha(bad)})
            for offset, expected in [(8, "rng"), (12, "state"), (16, "state")]:
                changed = bytearray(good)
                changed[28 * 100 + offset] ^= 1
                with self.assertRaises(blood.Difference) as ctx:
                    blood.compare_trace(changed, demos, {"trace_sha256": sha(changed)})
                self.assertEqual(ctx.exception.status, expected)

    def test_exact_replacement_list(self):
        rows = blood.manifest()
        self.assertEqual(len(rows), 144)
        self.assertEqual(
            [k for k, v in rows.items() if v["changed"] == "yes"], ["TEST097.DEM", "TEST117.DEM"]
        )
        for name, duration, seed in (
            ("TEST097.DEM", 8310, 0x2E7F3E4A),
            ("TEST117.DEM", 5449, 0x9B410308),
        ):
            self.assertEqual(ile(blood.recording(name), 10), duration)
            self.assertEqual(int(rows[name]["seed"], 16), seed)
            self.assertEqual(sha(blood.recording(name)), rows[name]["sha256"])

    def test_numbered_batches_cover_each_recording_once(self):
        batches = [e for e in blood.entries() if e[1] == "batches"]
        self.assertEqual(len(batches), 63)
        self.assertEqual(
            [n for e in batches for n in blood.names(e[2], e[1], e[3])], list(blood.manifest())
        )


class ReportedTests(unittest.TestCase):
    def test_issue_selection_includes_retail_and_reported_demos(self):
        for mode in ("ports", "audit", "dos"):
            with patch.object(sys, "argv", ["run.py", mode, "--issues", "425", "678", "986"]):
                _, groups = run.arguments()
            self.assertEqual(sum(map(len, groups.values())), 7)
            self.assertIn("ps/retail/demo1", groups["ps"])
            self.assertEqual(len(groups["duke"]), 6)
        with patch.object(sys, "argv", ["run.py", "--issue", "678"]):
            _, groups = run.arguments()
        self.assertEqual(set(groups[DUKE]), {"duke/reported/678-e2l2", "duke/reported/678-e2l3"})
        with (
            patch.object(sys, "argv", ["run.py", "--issues", "425", "99999"]),
            patch("sys.stderr"),
            self.assertRaises(SystemExit),
        ):
            run.arguments()

    def test_atomic_attachments_use_only_their_original_levels(self):
        rows = [e for e in catalog.entries(DUKE) if e[1] == "reported"]
        self.assertEqual(
            {e[2] for e in rows},
            {"678-e2l2", "678-e2l3", "986-e1l4", "986-e3l9", "986-e4l3", "986-e4l10"},
        )
        for e in rows:
            raw, maps = catalog.native_files(e, installed=False)
            self.assertEqual(raw[4], 117)
            self.assertEqual(
                set(maps), {f"E{raw[5] + 1}L{raw[6] + 1}.MAP"} if e[3]["issue"] == 678 else set()
            )
        self.assertFalse(list(generate.generated_files([DUKE, PS], re.compile("reported/"))))

    def test_changed_custom_map_fails_before_playback(self):
        e = next(e for e in catalog.entries(DUKE) if e[2] == "678-e2l2")
        data, maps = catalog.native_files(e, installed=False)
        with (
            tempfile.TemporaryDirectory(dir=kit.BASE) as tmp,
            patch.object(catalog, "fixture_dir", return_value=Path(tmp)),
        ):
            (Path(tmp) / e[3]["filename"]).write_bytes(data)
            with self.assertRaisesRegex(ValueError, "attachment files"):
                catalog.audit(e)
            (Path(tmp) / "E2L2.MAP").write_bytes(maps["E2L2.MAP"][:-1])
            with self.assertRaisesRegex(ValueError, "attachment map"):
                catalog.audit(e)
            (Path(tmp) / "E2L2.MAP").write_bytes(maps["E2L2.MAP"])
            (Path(tmp) / e[3]["filename"]).write_bytes(data[:-1])
            with self.assertRaisesRegex(ValueError, "recording changed"):
                catalog.audit(e)

    def test_power_key_must_be_acquired_at_the_right_time(self):
        self.assertIsNone(power_key_tick([0, 0x2000, 0x8000]))
        self.assertEqual(power_key_tick([0, 0x2000, 0x3000, 0x1000]), 3)
        self.assertEqual(catalog.baselines(PS)["demo1"]["power_key_tick"], 1871)


class CheckoutTests(unittest.TestCase):
    def test_paths_are_relative_to_the_checkout(self):
        for g in run.ALL:
            self.assertEqual(kit.home(g), kit.PACKAGE / "local" / g)
        self.assertEqual(blood.INPUTS, kit.PACKAGE / "fixtures/blood")
        self.assertTrue(build.ARCHIVE.is_relative_to(kit.PACKAGE))
        self.assertEqual(kit.sha_file(build.ARCHIVE), build.ARCHIVE_SHA256)

    def test_offline_checks_do_not_read_private_data(self):
        with patch.object(kit, "LOCAL", kit.BASE / "empty"):
            for g in kit.GAMES:
                for entry in catalog.entries(g):
                    if entry[1] in ("retail", "sequences", "reported"):
                        catalog.audit(entry)
            for entry in scripted.entries():
                scripted.audit(entry[3])
            catalog.audit(next(catalog.entries("blood")))

    def test_loose_files_are_checked_before_playback(self):
        for kind, name in [("custom", "jump-land"), ("sequences", "loop")]:
            entry = next(e for e in catalog.entries(DUKE) if e[1:3] == (kind, name))
            with tempfile.TemporaryDirectory(dir=kit.BASE) as tmp:
                directory = Path(tmp)
                original = catalog.fixture_dir(DUKE, kind, name)
                for f in original.iterdir():
                    (directory / f.name).write_bytes(f.read_bytes())
                with patch.object(catalog, "fixture_dir", return_value=directory):
                    catalog.audit(entry)
                    demo = next(directory.glob("*.DMO"))
                    demo.write_bytes(demo.read_bytes()[:-1])
                    with self.assertRaisesRegex(ValueError, "fixture differs"):
                        catalog.audit(entry)
                    demo.unlink()
                    with self.assertRaises(FileNotFoundError):
                        catalog.native_files(entry)

    def test_validated_blood_levels_and_private_aliases(self):
        ini, maps = blood.levels()
        self.assertEqual(len(maps), 22)
        with tempfile.TemporaryDirectory(dir=kit.BASE) as tmp:
            for dos in (False, True):
                folder = Path(tmp) / str(dos)
                folder.mkdir()
                with patch.object(blood, "asset", return_value=b""):
                    blood.stage(folder, dos)
                for name, blob in maps.items():
                    actual = "T" + name[4:] if dos else name
                    self.assertEqual((folder / actual).read_bytes(), blob)
                if dos:
                    self.assertNotIn(b"teste2m21", (folder / "BLOOD.INI").read_bytes().lower())
                else:
                    self.assertEqual((folder / "BLOOD.INI").read_bytes(), ini)

    def test_scripted_recordings_are_checked(self):
        entry = next(e for e in scripted.entries() if e[0] == "tw" and e[3]["scenario"] == "idle")
        with tempfile.TemporaryDirectory(dir=kit.BASE) as tmp:
            path = Path(tmp) / "scripted/tw"
            path.mkdir(parents=True)
            blobs = json.loads((kit.FIXTURES / "scripted/tw/plans.json").read_text())
            blobs[entry[2]]["n"] += 1
            (path / "plans.json").write_text(json.dumps(blobs))
            with patch.object(scripted, "FIXTURES", Path(tmp)):
                with self.assertRaisesRegex(ValueError, "Keyboard fixture"):
                    scripted.audit(entry[3])

    def test_regeneration_is_read_only_for_the_suite(self):
        with tempfile.TemporaryDirectory(dir=kit.BASE) as tmp:
            folder = Path(tmp) / "generated"
            counts = generate.export(folder, [DUKE, "wh1"], re.compile("jump-land|scripted"))
            self.assertEqual(counts, {".MAP": 2, ".DMO": 1, ".json": 1})
            for path in folder.rglob("*"):
                if path.is_file():
                    self.assertEqual(
                        path.read_bytes(), (kit.FIXTURES / path.relative_to(folder)).read_bytes()
                    )
            with self.assertRaises(ValueError):
                generate.export(folder, [DUKE], re.compile("jump-land"))
            with self.assertRaises(ValueError):
                generate.export(kit.LOCAL / "generated", [DUKE], re.compile("jump-land"))


class SuiteTests(unittest.TestCase):
    def test_inspection_needs_only_a_fast_fbuild_report(self):
        import inspect_demo

        key = "duke/custom/lean-right"
        with (
            tempfile.TemporaryDirectory(dir=kit.BASE) as tmp,
            patch.object(inspect_demo, "BASE", Path(tmp)),
        ):
            for name, fast in [("ports-1", True), ("ports-2", False)]:
                report = Path(tmp) / "reports" / name
                case = report / key
                case.mkdir(parents=True)
                (case / "port-trace.bin").touch()
                (report / "summary.json").write_text(json.dumps({"fast": fast}))
                (report / "results.csv").write_text(
                    "test,status,observations,details\n" + f"{key},state,68,68 of 69\n"
                )
            with patch.object(sys, "argv", ["inspect_demo.py", key]), patch("builtins.print") as output:
                inspect_demo.main()
            printed = str(output.call_args_list)
            self.assertIn("ports-1", printed)
            self.assertNotIn("ports-2", printed)
            self.assertIn("68 of 69", printed)

    def test_first_difference_and_prefix(self):
        from inspect_demo import difference

        before = (1, 1, {"x": 42})
        after = (1, 2, {"x": 84})
        bad = (1, 2, {"x": 83})
        self.assertEqual(difference([before, after], [before, bad]), (before, after, bad))
        self.assertEqual(difference([before, after], [before]), (before, after, None))
        self.assertEqual(difference([before], [before]), (before, None, None))

    def test_data_failure_does_not_cancel_other_games(self):
        with patch.object(
            sys, "argv", ["run.py", "ports", "--games", "duke", "rr", "--sets", "sequences"]
        ):
            args, groups = run.arguments()
        with (
            tempfile.TemporaryDirectory(dir=kit.BASE) as tmp,
            patch.object(run, "BASE", Path(tmp)),
            patch.object(run, "setup", side_effect=[FileNotFoundError("no Duke data"), None]),
            patch.object(build, "verify", return_value={}),
            patch.object(run, "play", return_value=("pass", 2, "")) as execute,
            patch("builtins.print"),
        ):
            self.assertEqual(run.run(args, groups, Path(tmp)), 2)
            self.assertEqual(execute.call_count, 2)
            self.assertEqual(
                json.loads((Path(tmp) / "summary.json").read_text())["status"], {"blocked": 2, "pass": 2}
            )

    def test_audit_can_verify_retail_demos_without_an_observer(self):
        argv = ["run.py", "audit", "--with-data", "--games", "duke", "--sets", "retail"]
        with patch.object(sys, "argv", argv):
            args, groups = run.arguments()
        with (
            tempfile.TemporaryDirectory(dir=kit.BASE) as tmp,
            patch.object(run, "setup") as stage,
            patch.object(build, "verify") as live_build,
            patch.object(catalog, "asset", return_value=b"invalid") as read,
            patch("builtins.print"),
        ):
            self.assertEqual(run.run(args, groups, Path(tmp)), 2)
            live_build.assert_not_called()
            self.assertEqual(stage.call_args.args[:2], ("duke", "audit"))
            self.assertEqual(read.call_count, 3)
            self.assertEqual(json.loads((Path(tmp) / "summary.json").read_text())["status"], {"error": 3})

    def test_stale_observer_is_rejected(self):
        with tempfile.TemporaryDirectory(dir=kit.BASE) as tmp, patch.object(build, "BASE", Path(tmp)):
            dst = Path(tmp) / "scripted"
            dst.mkdir()
            info = {
                "revision": build.PIN,
                "hooks": {},
                "files": dict.fromkeys(build.outputs_for("scripted"), "missing"),
            }
            (dst / "build.json").write_text(json.dumps(info))
            with self.assertRaisesRegex(ValueError, "Observer changed"):
                build.verify("scripted")

    def test_all_games(self):
        with patch.object(sys, "argv", ["run.py", "audit"]):
            args, groups = run.arguments()
        self.assertEqual(args.mode, "audit")
        self.assertEqual(
            {k: len(v) for k, v in groups.items()},
            dict(duke=247, rr=206, ra=259, ps=168, blood=222, wh1=15, wh2=15, tw=15),
        )
        counts = Counter(e[1] for group in groups.values() for e in group.values())
        self.assertEqual(
            counts,
            dict(custom=857, retail=9, reported=6, sequences=23, blood=144, batches=63, scripted=45),
        )
        self.assertEqual(
            sum(
                len(e[3]["observed"])
                for group in groups.values()
                for e in group.values()
                if e[1] == "custom"
            ),
            1960,
        )

    def test_default_playback_is_always_fast_fbuild(self):
        for switch in ([], ["ports"], ["ports", "--fast"], ["--fast"]):
            with patch.object(sys, "argv", ["run.py", *switch]):
                args, groups = run.arguments()
            self.assertEqual(args.mode, "ports")
            self.assertTrue(args.fast)
            self.assertEqual(set(groups), {"duke", "rr", "ra", "ps", "blood"})
            self.assertEqual(sum(map(len, groups.values())), 1102)

    def test_scripted_profiles_never_fall_back_to_dos(self):
        for game in scripted.GAMES:
            with (
                patch.object(sys, "argv", ["run.py", "--games", game]),
                patch("sys.stderr"),
                self.assertRaises(SystemExit) as err,
            ):
                run.arguments()
            self.assertEqual(err.exception.code, 2)
            with self.assertRaisesRegex(ValueError, "No FBuild playback"):
                run.setup(game, "ports", None)

    def test_acceleration_for_every_engine_and_sequence(self):
        for g, rate in [(DUKE, 2), (RR, 2), (RA, 2), (PS, 100), ("blood", 400)]:
            for kind in ("blood", "sequences", "batches") if g == "blood" else ("custom", "sequences"):
                entry = next(e for e in catalog.entries(g) if e[1] == kind)
                with (
                    tempfile.TemporaryDirectory(dir=kit.BASE) as tmp,
                    patch.object(ports, "link_or_copy"),
                    patch.object(ports, "environment", side_effect=lambda **options: options),
                ):
                    stage = Path(tmp) / "stage"
                    stage.mkdir()
                    args, env = ports.prepare(entry, stage, Path(tmp))
                    self.assertEqual(env["CC_RATE"], rate)
                    self.assertIn("-usecwd", args)
                    if rate == 2 and kind == "custom":
                        self.assertIn("-dTEST.DMO:0", args)

    def test_scripted_profiles_and_references(self):
        rows = list(scripted.entries())
        self.assertEqual(len(rows), 45)
        self.assertEqual(sum(scripted.audit(e[3])["n"] for e in rows), 93600)
        self.assertEqual(sum(int(e[3]["native_rows"]) for e in rows if e[0] == "tw"), 3917)
        for g in scripted.GAMES:
            refs = [r for k, _, _, r in rows if k == g and r["scenario"] == "level"]
            self.assertEqual(len({(r["end_x"], r["end_y"]) for r in refs}), 3)
            with self.assertRaises(ValueError):
                scripted.audit(dict(refs[0], keys_sha256="0" * 64))

    def test_exit_codes_and_failure_isolation(self):
        with patch.object(sys, "argv", ["run.py", "ports", "--games", "rr", "--sets", "sequences"]):
            args, groups = run.arguments()
        for result, code in [("pass", 0), ("state", 1), ("error", 2)]:
            with (
                tempfile.TemporaryDirectory(dir=kit.BASE) as tmp,
                patch.object(run, "BASE", Path(tmp)),
                patch.object(run, "setup"),
                patch.object(build, "verify", return_value={}),
                patch.object(run, "play", side_effect=[(result, 5, ""), ("pass", 2, "")]) as execute,
                patch("builtins.print"),
            ):
                self.assertEqual(run.run(args, groups, Path(tmp)), code)
                self.assertEqual(execute.call_count, 2)
                self.assertEqual(json.loads((Path(tmp) / "summary.json").read_text())["observations"], 7)


if __name__ == "__main__":
    unittest.main(verbosity=2)
