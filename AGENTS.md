# Working on FBuild

FBuild is an AI-assisted fork of NBlood. It shares one Build engine across five executables. The main compatibility targets are the original DOS games, existing saves and mods, and launchers that run the ports from another directory. Preserve original game files. A player should never have to rename an archive, edit a map or create an empty demo to get a supported game running.

## Find the right code

| Make target | Executable | Game code | Coverage |
| --- | --- | --- | --- |
| `blood` | `nblood` | `source/blood` | Blood |
| `rr` | `rednukem` | `source/rr` | Duke Nukem 3D, Duke Nukem 64, Redneck Rampage, Route 66 and Rides Again |
| `exhumed` | `pcexhumed` | `source/exhumed` | PowerSlave / Exhumed |
| `witchaven` | `ewitchaven` | `source/witchaven` | Witchaven I and II, experimental |
| `tekwar` | `etekwar` | `source/tekwar` | TekWar, experimental |

- Start in `source/build` for shared engine, filesystem, platform and rendering changes. Audio and input code also live in `source/audiolib` and `source/mact`.
- For discovery and startup, follow the port's `src/common.cpp`, `src/grpscan.cpp` where present and `src/startwin.game.cpp`. The shared Windows layout is in `source/build/include/startwin.layout.inc`. Keep the selected file's full identity separate from its display name.
- Rednukem shares code across games. Check the game and expansion conditions before changing weapons, vehicles, episode handling, demos or music. Test at least one unaffected game through the same code path.
- Standalone EDuke32, VoidSW, KenBuild, their editors and Steamworks integration were removed. Steam installation discovery still works through local files. Duke support lives in Rednukem.

## Fork behavior to preserve

This summarizes the fork through `483408238`, relative to the upstream base `af094bfa6`. Use `git log --oneline upstream/master..HEAD` for the current difference and `git log -p -- <path>` for implementation history.

### Discovery, command lines and profiles

- An empty Windows `InstallLocation` can coexist with a valid Steam installation. Search Steam libraries and app manifests, including secondary libraries. Check original Redneck Rampage's nested `Redneck` directory independently of Rides Again. Cover Blood Fresh Supply and Refreshed Supply, DOS PowerSlave and the different Duke releases.
- Linux discovery covers native, Flatpak and Snap Steam installations and GOG desktop entries. Preserve mixed-case DOS asset lookup, Windows-style map paths and custom profile locations.
- The three published Windows launchers display 16 entries and show filenames only. Same-named files in different folders remain independently selectable.
- NBlood, Rednukem and PCExhumed honor `-nosetup` with no existing configuration. Rednukem honors `-quick` and `-nologo` in the Redneck games. Its `-nodemo` suppresses automatic playback, including demos that reference missing maps. Explicitly requested demos must still run.
- Test from a different working directory with spaces, non-ASCII characters and long filenames. Cover absolute archives, maps, Duke64 ROMs, mod folders, custom configuration names and relative paths after directory changes. Avoid fixed-size path truncation.
- PCExhumed loads loose campaign data and archives via `-game_dir`. NBlood finds resources beside external campaigns and reads external CDU files. Rednukem handles add-on artwork without freeing invalid memory.

### Saves, menus and controls

- All three published ports support isolated `-savedir` folders. Create missing directories and report unusable paths. Use disposable profiles for tests.
- In NBlood and Rednukem, manually save, quicksave twice, then reload the manual slot. Quicksaves belong in their own top slot. Manual saves and autosaves must survive.
- NBlood previews show the saved gameplay frame and correct name even with gaps in the list. Older saves without previews remain loadable. Test both cancellation and confirmation of Delete in NBlood and PCExhumed.
- PCExhumed has Options on title and pause screens, with game lettering and frames, video Apply and rollback, display, sound, keyboard, mouse and controller settings. Each distinct press skips one startup sequence. Verify that a held button does not skip all three.
- Rednukem tracks the last equipped weapon, handles Alt Weapon and cycles Duke64 alternate ammo in both directions, including wheel previews. Check the OpenGL requirement for Duke64.

### Game-specific regressions

- Route 66 is selectable using original files. Preserve Linux map and artwork lookup, incompatible demo suppression, and ending playback even with a silent or damaged VOC.
- Redneck music can stream from `REDNECK.gog` and `RRRAGAIN.gog`. Replacement tracks take priority. Keep read-ahead and stop the radio for ending dialogue.
- With music enabled, automatic Redneck demos start silent. After a fresh launch, starting either episode or loading a save starts track 02. Starting another game advances the track. Loading while the radio is playing keeps the current track, independent of what played when the save was written.
- Rednukem hides multiplayer-only episodes in single player and restores the loaded map's best time. Check Billy Ray's fullbright firing frames and texture preload progress. Rides Again fixes cover difficulty names in saves and vehicle duplication when mounting sprite index zero.
- Witchaven's final boss must drop the exit pentagram on difficulty four. Shared display timing falls back to 60 Hz when SDL reports an unknown refresh rate.

## Build and smoke test

Use [GNUmakefile](GNUmakefile), [Common.mak](Common.mak) and the [CI matrix](.github/workflows/build.yml) as the source of truth. Run from the repo root. For Windows x64 use MSYS2 MINGW64 with GNU make and the x86_64 GCC toolchain.

```sh
# Windows release settings
make -j2 blood rr exhumed SDLCONFIG= LTO=0
make -j2 witchaven tekwar SDLCONFIG= LTO=0
```

```sh
# Ubuntu with GCC and SDL2
sudo apt-get install build-essential libflac-dev libvpx-dev libgtk2.0-dev libsdl2-dev
make -j2 blood rr exhumed
make -j2 witchaven tekwar
```

Build just the affected target during iteration. Rebuild all five after shared changes. Use separate build trees when comparing compiler flags.

The Build workflow runs exactly two jobs. Both compile all five ports.

| Job | Purpose |
| --- | --- |
| Windows MSYS2 x86_64 GCC | Build with `SDLCONFIG= LTO=0` and upload NBlood, Rednukem and PCExhumed as `win64` on master. |
| Linux GCC | Verify compilation with SDL2. |

The separate Publish workflow uses the Windows artifact after a successful master build. Run gameplay tests separately. CI does not verify demo synchronization or runtime support for the experimental ports.

Run game instances in the background without changing desktop focus. Isolate configs, saves, logs and game data from the user's live installation. Check launchers, saves, audio and menus separately from simulation tests.

## DOS and FBuild demo verification

The local test workspace is **outside this repository** at `../NBlood-verification/`. It is optional and absent from a normal clone. Keep retail data, DOS executables, traces, instrumented builds and generated reports out of Git. If the workspace is missing, report which checks could not run.

### Establish the reference

Read `DOS-gameplay/README.md` and `FORMAT.md`. From `DOS-gameplay`, use 64-bit Python 3.12. The first two commands inspect stored evidence. The third replays a subset in DOS and needs the staged original game files and emulator described in the README.

```powershell
python runner/check.py
python runner/read_trace.py ra/custom/bike-drive-empty --start 809 --end 811 --fields tick weapon x ammo13
python runner/check.py --dos --games rr ra --sets custom --match 'dive|door|boat'
```

The suite has 857 authored scenarios, nine retail demos and 144 Blood recordings including two DOS-validated replacements. That makes **1,010 individual recordings**. Another 23 sequences test boundaries between demos. The 63 Blood batches repeat recordings for a total of 1,096 checks. Keep these denominators separate.

### Reproduce a difference

From `fbuild-comparison`, read `METHODS.md` for instrumentation and `REPORT.md` for results. Use `CAUSES.md` for hypotheses, `reports/win64/desyncs.csv` to pick a case and `comparison.html` to browse. These commands inspect existing reports and traces.

```powershell
$env:PYTHONPATH = "$(Resolve-Path ../DOS-gameplay/runner);$PWD"
python verify_results.py win64 normal
python inspect_tick.py win64 ps/custom/fatal-fall 259 260
```

For a replay, use a fresh series name and log filename. The example uses the existing instrumented build. **To test an edit, first build an instrumented copy of the exact candidate revision and changes in a separate test tree**, then point `-e` to its executable directory. Check the binary fingerprints. A new series name alone still runs the old binaries.

```powershell
$env:Path = "C:/msys64/mingw64/bin;C:/msys64/usr/bin;" + $env:Path
python background.py my-recheck.log suite.py my-recheck '^ps/custom/fatal-fall$' -e no-lto/source
# Wait for the run to finish and check its log before comparing.
python compare.py my-recheck
python inspect_tick.py my-recheck ps/custom/fatal-fall 259 260
```

- Compare the first differing step and the preceding one. Duke, RR, Rides Again and PowerSlave sample after simulation. Blood samples before each input. Check RNG, position, health, weapons, actors and relevant world state.
- Separate playback length, RNG-only differences, other state changes, assertions and harness errors. Mark blocked later segments as unreached. Recheck a suspect case in DOS before changing the expected result.
- Use normal speed and matching compiler settings for final comparisons. Fast playback helps screen regressions but can affect timing and sprites. See `SPEED.md`, `CONTROLS.md`, `DOS-RECHECK.md` and `AFTER-CLEANUP.md`.
- Record revision, local edits, toolchain, flags, game data version, case ID, speed, first differing step and before/after values. Report existing failures separately from regressions.

### Historical baseline

Local Win64 release settings at `55da96510` with `LTO=0` and normal playback gave **284 exact matches, 661 length-only differences and 65 state differences or assertions**. Of the length-only cases, 660 ended one tick early. The 65 break down into Duke 5, RR 13, Rides Again 19, PowerSlave 10 and Blood 18. These are historical observations. Rerun affected cases before claiming current parity or a fix.

The separate `wh-tek-probe` work uses scripted DOS inputs for Steam non-enhanced Witchaven I and II and TekWar 1.1. Keep these experiments outside the totals above. Compare like-for-like executable versions and timing profiles. DOS repeatability alone does not establish FBuild compatibility.

## Repository hygiene

- In this checkout `origin` is `fgsfds/FBuild` and `upstream` is `NBlood/NBlood`. Local `master` tracks `upstream/master`. Inspect `git branch -vv` and `git remote -v` before synchronizing. Explicitly target the fork when a push is requested.
- Preserve unrelated work, especially local README drafts and save files. Stage only intended paths. Check `git diff --check` and the staged diff.
- Keep one independent fix per commit. Reference relevant upstream issues in the body when known. Use the repository owner's signed identity `fgsfds <4870330+fgsfds@users.noreply.github.com>` with key `141D19E46490A9B1`. Leave commits and publication to the user's requested scope.
