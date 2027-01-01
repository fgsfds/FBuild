# FBuild project review

See also the [EDuke32 issue comparison and NBlood and NotBlood branch review](EDuke32-review.md).

1 January 2027 · Local master `b880c98f5` · upstream base `af094bfa6`

This review covers all six port entry points, shared resource handling, selected gameplay and persistence paths, test infrastructure, build targets and release workflows. It focuses on fork changes and regressions in the [issue inventory](NBlood-triage.md). Vendored libraries, every gameplay branch, multiplayer sessions and every platform combination were outside the live test pass. No gameplay changes were made.

## What to investigate first

| Priority | Finding and evidence | Proposed change and acceptance check |
| --- | --- | --- |
| High | **Blood can run out of 2D sound channels.** In [NBlood](../source/blood/src/sound.cpp) and [NotBlood](../source/notblood/src/sound.cpp), `FindChannel` returns null when all slots are occupied. NBlood lines 281, 306, 347 and 376 and NotBlood lines 316, 359 and 388 read `pChannel->hVoice` without a guard. One NotBlood caller already handles this case. GCC also flagged these paths. | Share an acquisition helper or guard each use before touching the channel. Balance resource locks on all exits. Hold all slots, request one additional auto-assigned sample, then free a slot and retry. Check explicit channels too. This is a source finding, not a reproduced crash. |
| High | **Missing tile dimensions can break the Blood viewport border.** Both [NBlood](../source/blood/src/view.cpp) and [NotBlood](../source/notblood/src/view.cpp) pass the dimensions in `viewTileSprite` to `DecBy` and `IncBy`, then increment loops by them. [DecBy](../source/blood/src/common_game.h) uses a remainder operation. A zero dimension would fail before drawing. Reachability with shipped art is unconfirmed. | Validate the tile index before accessing its size and require positive effective dimensions. Preserve NotBlood’s explicit size overrides. Test a reduced viewport with ordinary and missing border art. |
| High | **Save progression remains unresolved.** [#1017](https://github.com/NBlood/NBlood/issues/1017) describes an unexpected next map after repeated custom-difficulty reloads. The UI checks exercise slot isolation and deletion. They do not prove that campaign progression survives death and reload. | Compare a clean E2M1 exit to a repeated save, death and reload sequence. Record INI identity, difficulty, exit type and next level before and after restoration. Preserve the original save. |
| Medium | **A failed ZIP index can be reported as a mounted archive.** [initgroupfile](../source/build/src/vfs.cpp) ignores the return from [kzaddstack](../source/build/src/kplib.cpp) and returns the ZIP success sentinel. The indexer returns -1 on some failures and 0 on both normal completion and some early exits. | Establish an unambiguous result for the indexer and discard partial additions on failure. Propagate the result through explicit archive diagnostics. Check that earlier overrides remain readable after an unsuccessful mount. |
| Medium | **Witchaven and TekWar ignore failed dependencies.** Both [Witchaven](../source/witchaven/src/common.cpp) and [TekWar](../source/tekwar/src/common.cpp) discard the recursive result in `G_LoadGrpDependencyChain`. [PCExhumed](../source/exhumed/src/common.cpp) checks it. | Propagate failures and identify the missing parent. Exercise a valid chain, an absent parent and a self-reference. Protect the special Rednukem Route 66 and ROM branches if sharing this code. |
| Medium | **Directory changes during ART loading are unchecked.** [Rednukem](../source/rr/src/game.cpp), [Witchaven](../source/witchaven/src/witchaven.cpp) and [TekWar](../source/tekwar/src/tekgame.cpp) temporarily change working directory. A failed switch can silently load base art instead of the intended mod. | Check the change and restoration results. Prefer an explicit lookup root after a regression test captures current fallback behavior. Test a relative mod, an absolute mod and a missing folder. |
| Medium | **Autoload names can be truncated.** The `G_DoAutoload` copies construct `autoload/%s` in a fixed buffer without checking the formatted length. A directory-qualified or absolute archive argument becomes part of the key. | Validate length and log a skipped scan. Document any change to basename semantics first. Retest duplicate archive names from different directories. |

## Optimization and deduplication

These are candidates for measurement. No performance gain is claimed.

1. **Consolidate common archive handling first.** The five loader implementations in [resource loading](resources.md) repeat path queues, archive sorting, command group mounts and autoload construction. Move enumeration and checked path composition into Build. Pass the exclusions, main-group autoload key and logging callback explicitly. Keep campaign selection and dependency policy in each port. Use the 14 collision checks as acceptance criteria.
2. **Measure save menu entry time.** [SaveList](../source/blood/common/savemenu.cpp) enumerates and sorts extended IDs and calls `InspectSave` for every one. Benchmark 10, 100 and 1,000 saves on local and slower disks. Reuse immutable header metadata by full path and file identity, invalidate it on changes and keep preview decoding tied to the selection. Preserve incompatible slots, gaps and overwrite protection.
3. **Measure Unix lookup misses.** [buildvfs_resolve_path](../source/build/src/vfs.cpp) can enumerate a directory for each mismatched component in each search root. Count directory scans during Route 66 startup. If material, reuse component mappings for one discovery pass only. Keep exact spelling, search priority and deterministic case ties. Do not cache failures across mod or directory changes.
4. **Profile Redneck track transitions.** [sounds.cpp](../source/rr/src/sounds.cpp) reads up to 128 KiB per eligible update with a 16 ms minimum interval and a 64 MiB file cap. An incomplete buffer falls back to synchronous playback. Collect frame-time percentiles and fallback counts for loose FLAC, ZIP and disc playback before changing buffering. See #1023.
5. **Keep shared UI policy small.** [Blood shared layout](../source/blood/common/menulayout.h) and [option rows](../source/blood/common/optionsmenu.h) are useful boundaries. Share display choices and availability predicates where both ports agree. Keep artwork, simulation, serializer layouts and enhanced rules port-specific. Check focus and hitboxes after filtering disabled entries.
6. **Separate build and runtime coverage.** The two [build jobs](../.github/workflows/build.yml) cover compilation and packaging. Run the [local suites](testing.md) separately. Keep the DOS references immutable. Witchaven and TekWar keyboard scenarios provide no live FBuild replay coverage.

## Validation record

| Check | Result | Limits |
| --- | --- | --- |
| Python unit tests | 114 passed | Harness logic |
| Offline audit | 2,724 checked | No game simulation |
| Released Windows profile runs | 56 passed | Existing production binaries, disposable profiles |
| Menu checks | All four released ports passed | Fresh private build, includes extended Blood saves and F6. No full campaign playthrough. |
| Fresh instrumented Windows x64 build | Four released ports built | MSYS2 GCC, private desktop for playback |
| Issue-tagged fast-forward run | 57 passed, two expected selection differences, 124,003 observations | 59 checks covering nine issue numbers. Both differences are #508. The command returns exit 1. |
| Resource collisions | 14 winners per released port with autoload enabled, eight per port with it disabled | Windows, synthetic DEF markers. The PCExhumed test stopped by timeout after logging every marker. [Probe details](resources.md#observed-collision-results) |

The [test matrix](testing.md) gives commands and interpretation. The earlier Linux path tests, Duke 64 ROM checks and Witchaven boss check in the triage remain historical evidence. No fresh Linux build, DOS playback, physical controller run, multiplayer session or full demo suite was performed in this review.
