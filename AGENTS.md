# Working on FBuild

FBuild is an AI-assisted fork of NBlood. It shares one Build engine across six executables. The main compatibility targets are the original DOS games, existing saves and mods, and launchers that run the ports from another directory. Preserve original game files. A player should never have to rename an archive, edit a map or create an empty demo to get a supported game running.

## Find the right code

| Make target | Executable | Runtime archive | Game code | Coverage |
| --- | --- | --- | --- | --- |
| `blood` | `nblood` | `nblood.pk3` | `source/blood/src` | Blood and Cryptic Passage, DOS compatibility |
| `notblood` | `notblood` | `notblood.pk3` | `source/notblood/src` | Blood and Cryptic Passage, enhanced gameplay and multiplayer |
| `rr` | `rednukem` | `dn64widescreen.pk3` | `source/rr` | Duke Nukem 3D and expansions, Duke Nukem 64, NAM, WWII GI, Redneck Rampage, Route 66 and Rides Again |
| `exhumed` | `pcexhumed` | `pcexhumed.pk3` | `source/exhumed` | PowerSlave / Exhumed |
| `witchaven` | `ewitchaven` | None | `source/witchaven` | Witchaven I and II, experimental |
| `tekwar` | `etekwar` | None | `source/tekwar` | TekWar, experimental |

- Start in `source/build` for shared engine, filesystem, platform and rendering changes. Audio and input code also live in `source/audiolib` and `source/mact`.
- Both Blood targets compile `source/blood/common` separately against their own headers. Keep compatible code there and keep divergent game rules, serialization, demos, network and menus in each port. Preserve the Windows NotBlood packing flags for shared structs and saves. See the [integration notes](tests/demos/NOTBLOOD.md) and [upstream credits](source/notblood/AUTHORS.md).
- For discovery and startup, follow the port's `src/common.cpp`, `src/grpscan.cpp` where present and `src/startwin.game.cpp`. Both Blood ports share discovery in `source/blood/common/common.cpp`. Each has its own Windows and GTK launcher and Windows resources. Keep the NotBlood startup dialogs aligned with upstream NotBlood.
- Rednukem shares code across games. Check the game and expansion conditions before changing weapons, vehicles, episode handling, demos or music. Test at least one unaffected game through the same code path.
- Standalone EDuke32, VoidSW, KenBuild, their editors and Steamworks integration were removed. Steam installation discovery still works through local files. Duke support lives in Rednukem.

## Fork behavior to preserve

These notes cover changes since the upstream base `af094bfa6`. Use `git log --oneline upstream/master..HEAD` for the current difference and `git log -p -- <path>` for implementation history.

### Discovery, command lines and profiles

- The four published ports resolve config, logs, saves, demos, screenshots and caches through [AppProfile](source/build/include/app_profile.h). Keep the launch directory independent of the [profile](README.md#profiles-and-saves). Keep generated settings and user scripts separate. Load shared autoexec first and port-specific autoexec last. Do not restore implicit imports of legacy settings. Run `python tests/demos/profiles.py` with the four Windows release builds in `output/` for startup regression coverage.

- An empty Windows `InstallLocation` can coexist with a valid Steam installation. Search Steam libraries and app manifests, including secondary libraries. Check original Redneck Rampage's nested `Redneck` directory independently of Rides Again. Cover Blood Fresh Supply and Refreshed Supply, DOS PowerSlave and the different Duke releases.
- Linux discovery covers native, Flatpak and Snap Steam installations and GOG desktop entries. Preserve mixed-case DOS asset lookup, Windows-style map paths and custom profile locations.
- NBlood, Rednukem and PCExhumed display filenames without folder paths in their Windows launchers. Keep same-named files independently selectable. NotBlood retains its original INI paths, mod directory selection and Quick Start checkbox.
- NBlood, NotBlood, Rednukem and PCExhumed honor `-nosetup` with no existing configuration. All four ports use `-nologo` to skip intros and reject legacy aliases. `-nodemo` suppresses automatic playback, including demos that reference missing maps. Explicitly requested demos must still run.
- Test from a different working directory with spaces, non-ASCII characters and long filenames. Cover absolute archives, maps, Duke64 ROMs, mod folders, custom configuration names and relative paths after directory changes. Avoid fixed-size path truncation.
- PCExhumed loads loose campaign data and archives via `-game_dir`. Both Blood ports find resources beside external campaigns and read external CDU files. Rednukem handles add-on artwork without freeing invalid memory.

### Saves, menus and controls

- All four published ports support isolated `-savedir` folders. Create missing directories and report unusable paths. Use disposable profiles for tests.
- Keep `nblood.pk3` and `notblood.pk3` independent. Check both extraction orders, the sibling archive in a mod directory, and separate configs, bindings and logs. Use separate campaign folders for each port. Only use a dedicated `-savedir` to test known legacy NotBlood saves. Never move saves based on the filename alone.
- In NBlood, NotBlood and Rednukem, manually save, quicksave twice, then reload the manual slot. Load Game lists quicksaves first and includes autosaves. Save Game must only offer new and existing manual saves. Manual saves and autosaves must survive. In both Blood ports, F9 loads only the quicksave and opens Load Game when it is missing. NotBlood separately offers to restore the latest save on death.
- NBlood previews show the saved gameplay frame and correct name even with gaps in the list. Older saves without previews remain loadable. Test both cancellation and confirmation of Delete in NBlood, NotBlood and PCExhumed. Both Blood ports use a scrolling list. Preserve the ten original manual files, the quicksave and NotBlood's two autosaves. Additional manual files use `manualNNNN.sav`. Their shared preview buffer is not their file identity. Check selection, foreign-save protection and death restores after scrolling.
- Run `python -B tests/demos/menus.py` from a Windows build shell with the local Blood, Duke and PowerSlave fixtures. It builds a disposable SDL input driver, tests all four ports on a private desktop and keeps screenshots and logs under `tests/demos/_work/`. It checks the shared Game, Display, Sound and Control Setup order, returning from Game Setup, HUD and View navigation, reset confirmation and cancellation, scrolling beyond ten saves, overwrite prompts, loading and deletion. Run the standalone `tests/menu_binding.cpp` test with the Build and MACT include paths for key, button and axis conflict handling.
- PCExhumed has Options on title and pause screens, with game lettering and frames, video Apply and rollback, display, sound, keyboard, mouse and controller settings. Each distinct press skips one startup sequence. Check the publisher and developer logos, the intro movie and the skull separately. Holding a button must not skip the next sequence.
- Rednukem tracks the last equipped weapon, handles Alt Weapon and cycles Duke64 alternate ammo in both directions, including wheel previews. Check the OpenGL requirement for Duke64.

### Game-specific regressions

- Route 66 is selectable using original files. Preserve Linux map and artwork lookup, incompatible demo suppression, and ending playback even with a silent or damaged VOC.
- Redneck music can stream from `REDNECK.gog` and `RRRAGAIN.gog`. Replacement tracks take priority. Keep read-ahead and stop the radio for ending dialogue.
- With music enabled, automatic Redneck demos start silent. After a fresh launch, starting either episode or loading a save starts track 02. Starting another game advances the track. Loading while the radio is playing keeps the current track, independent of what played when the save was written.
- Rednukem hides multiplayer-only episodes in single player and restores the loaded map's best time. Check Billy Ray's fullbright firing frames and texture preload progress. Rides Again fixes cover difficulty names in saves and vehicle duplication in enhanced mode.
- Witchaven's final boss must drop the exit pentagram on difficulty four. Shared display timing falls back to 60 Hz when SDL reports an unknown refresh rate.

### Demo compatibility

- Use [the shared mode policy](source/build/include/vanilla.h) and each port’s `VanillaMode()` for simulation changes. Keep file I/O, playback controls, attract screens and save protection tied to actual recording or playback. Never write a demo override back to the profile.
- DOS Blood DEM, Rednukem DMO and PowerSlave VCR files force vanilla rules. Each released port records and replays its own enhanced EDM format. Use `-record <file>` and `-playback <file>`. Keep the original Blood formats recognizable by header. Check the active rules during initialization, recording, playback and rewind, then verify that the saved preference is restored.
- Ordinary single-player games use **Options → Game Setup → Vanilla Mode**. The Blood ports store `VanillaMode` in Game Options. Both nonzero legacy NotBlood values enable the same DOS rules. Rednukem and PCExhumed save `cl_vanilla` in the profile. The setting does not override live multiplayer rules or apply to Duke Nukem 64.

- Duke Atomic playback processes the last complete input, including after rewind. Keep projectiles, blast damage, lean, underwater kicks and respawn positions in sync. Run all six reported recordings for #678 and #986.
- Multiplayer switches disabled by a DOS demo have zero flags in solo and cooperative play. Check Duke E4L8 and all three switch modes. Deathmatch keeps the switches active.
- Rednukem writes version 1.8 only for EDM recordings with periodic snapshots. A snapshot needs one change bit for every saved field. Keep reading 1.7 recordings from their initial state and inputs. Savegames and input-only recordings stay at 1.7. Check the first snapshot, both rewind paths and the final wall update in both force-field cases. Reserve the all-ones index for the end marker at both index widths.
- Check Nuclear Winter E2L7 after changing sprite initialization. Tile 3805 is scenery on this map. Treating it as a Duke 64 actor changes the random stream on tick 85. Run Caribbean alongside Nuclear Winter.
- In NAM demos, keep the 31-tick sniper firing interval and the airstrike bomb's scripted movement. Check right lean, wrapped angles and bottle debris as well.
- In WWII GI demos, the Colt fires one bullet per shot unless the CON supplies its own burst count. Check right lean, wrapped angles and breakable objects.
- Check both Redneck games after changing shared legacy playback. Cover friendly fire, projectile speeds, pickups and knockback. In Rides Again, check vehicles on land and water, including the random draws for pitch and debris. In the classic 1996 renderer, let the drawn sky strips determine whether Redneck thunder can advance the random stream. Test all three E2L5 routes.
- NBlood uses 17 bytes per EDM input, NotBlood uses 20 and DOS Blood uses 22. Preserve existing files and reserve unused names. Check #508 and #964 separately from DOS playback. In the mixed playlist, switch from DOS to enhanced and back without leaking weapon settings. The damaged #964 attachment cannot recover its missing inputs.
- Test DOS Blood playback separately in NBlood and NotBlood. Preserve the requested aim setting, the order of enemy decisions after losing a target and the vanilla collision behavior in crowded scenes. Check that NotBlood writes a DOS DEM with vanilla disabled in the profile and restores the preference after closing it. Keep non-vanilla gameplay unchanged.
- In PCExhumed, preserve accumulated turns until the next game tick. Check #965 with both VCR and EDM. VCR uses coarse look axes. EDM retains both fixed-point axes and writes one input per update. Check one-shot actions during catch-up, cycling while firing, unavailable weapons and the death camera.
- Check PowerSlave enemy decisions, reused animations, grenade timing and the sector after a fatal fall. The #425 retail demo must acquire the Power Key at tick 1,871 and match the full random stream for all 4,302 updates.

## Build and smoke test

Use [GNUmakefile](GNUmakefile), [Common.mak](Common.mak) and the [CI matrix](.github/workflows/build.yml) as the source of truth. Run from the repo root. For Windows x64 use MSYS2 MINGW64 with GNU make and the x86_64 GCC toolchain.

```sh
# Windows release settings
make -j2 blood notblood rr exhumed SDLCONFIG= LTO=0
make -j2 witchaven tekwar SDLCONFIG= LTO=0
```

```sh
# Ubuntu with GCC and SDL2
sudo apt-get install build-essential libflac-dev libvpx-dev libgtk2.0-dev libsdl2-dev
make -j2 blood notblood rr exhumed
make -j2 witchaven tekwar
```

Build just the affected target during iteration, for example `make notblood SDLCONFIG= LTO=0` on Windows or `make notblood` on Linux. Rebuild all six after shared changes. Use separate build trees when comparing compiler flags.

### Build output

- GNU Make writes executables to `output/` and object files, dependency files, generated sources and linker intermediates to `output/obj/`. The default `all` target builds the four released ports. The short targets in the table above and direct binary names such as `make rednukem.exe` on Windows still work.
- Keep the tracked PK3 files at the repository root. Make copies the archive listed for each port beside its executable. Use the copies in `output/` for packaging and runtime checks.
- Before rebuilding, use `make clean` for all ports or a target such as `make cleanrr` for one port. Clean only build products. The default Windows profile can live beside the executables, so deleting `output/` can destroy saves and settings.
- VS Code builds the selected port with `RELEASE=0` and separate objects in `output/obj/debug/`. Start it with GNU Make, GCC and GDB available on `PATH`. On Windows use the MSYS2 MINGW64 environment. The Visual Studio solution puts its intermediates and static libraries under `output/obj/msvc/`. Use separate checkouts for concurrent builds that share executable names.

The Build workflow runs exactly two jobs. Both compile all six ports, check the output files and PK3 hashes, and verify that `make clean` preserves settings and saves.

| Job | Purpose |
| --- | --- |
| Windows MSYS2 x86_64 GCC | Build with `SDLCONFIG= LTO=0` and upload NBlood, NotBlood, Rednukem and PCExhumed as `win64` on master. |
| Linux GCC | Verify compilation with SDL2. |

The separate Publish workflow uses the Windows artifact after a successful master build. It creates three 7z packages and a separate `notblood_win64_YYYYMMDD-rNNNN.zip` with the seven required files. Test a clean extraction with no development tools on PATH. Run gameplay tests separately. CI does not verify demo synchronization or runtime support for the experimental ports.

Run game instances in the background without changing desktop focus. Isolate configs, saves, logs and game data from the user's live installation. Check launchers, saves, audio and menus separately from simulation tests.

## Local demo regression tests

Use [tests/demos](tests/demos/README.md) from the repo root. **Run and validate demos locally in FBuild fast-forward mode only.** Treat the saved DOS expectations as verified and authoritative. Skip DOS playback, including for failures. When specifically asked to author and verify new demos in DOS, establish their references there before their first FBuild run. Keep the suite out of GitHub Actions, ordinary builds and publication. The runner records differences and continues through the remaining cases.

| Game | Inputs and coverage | Checks |
| --- | --- | ---: |
| Duke Nukem 3D (`duke`) | Weapons, co-op, force fields on the last wall, level transitions, all four boss deaths, missing-map demo suppression and six reported Atomic demos | 326 |
| NAM (`nam`) | M16, sniper timing, airstrike trajectory, claymores, Huey flight, officer and exit triggers and 34 installed levels | 301 |
| WWII GI (`ww2gi`) | Thompson, Colt impacts and CON burst override, TNT, vehicles, prisoners and officers and 30 installed levels | 296 |
| Duke Caribbean (`vaca`) | Island enemies, beach ball and closing door, all 12 maps and one distinct retail recording | 291 |
| Duke Nuclear Winter (`nwinter`) | Elves, snow, Santa, inactive enemies, E2L7 scenery, all eight maps and three retail recordings | 313 |
| Redneck Rampage (`rr`) | Weapons, animals, both boss finales, locks, timed exits, Route 66, music and silent attract mode | 262 |
| Rides Again (`ra`) | Redneck mechanics, moving rocks, El Peso, Mama’s finale, boats, motorcycles and cheat mounts in both modes | 318 |
| PowerSlave (`ps`) | VCR and EDM packets, fractional turns, inventory, weapon shortcuts, traps, exits and Power Key pickup | 231 |
| NBlood (`blood`) | 247 DOS checks, both writers, Last Weapon and explosives, final input, weapon costs and refill boundaries | 295 |
| NotBlood (`notblood`) | Same 247 DOS checks, both writers, fast switching, explosives, enemy and projectile settings and player speed | 293 |
| Witchaven I and II (`wh1`, `wh2`), TekWar (`tw`) | DOS keyboard replays for idle, wall collision, jump, crouch and opening map movement at three fixed cycle settings | 15 each |

The default run makes **2,926 checks** in the four released ports. It has two reference sets.

- **DOS** uses original or verified DEM, DMO and VCR files plus the keyboard recordings for the experimental games. The [lock](tests/demos/dos.lock.json) protects the inputs and [DOS observations](tests/demos/expected/). Preserve all existing bytes and results. For new DOS coverage, verify new inputs with the original executable before testing FBuild. Append new cases separately and review their lock changes. Never change an established expectation to accommodate a port.
- **Enhanced** plays [136 stored EDMs](tests/demos/enhanced/edm/) with vanilla disabled by the file. The [78 Rednukem recordings](tests/demos/enhanced/edm/rednukem/) contain x64 snapshots of generated test rooms. Use [the fixture capture procedure](tests/demos/README.md#updating-enhanced-references) to keep game text, other levels and memory addresses out of those files. The suite also runs 42 recorder checks and 126 controls. Retain direct inputs for recording, controller polling, startup and unrecorded gameplay comparisons.
- The 2,375 native DOS checks include 247 Blood checks shared between two ports, giving 2,622 live DOS comparisons. The 45 keyboard profiles remain DOS-only. They use Steam Original Witchaven 1.1a and II 2.0c and TekWar 1.1. The offline audit counts Blood once and includes the keyboard profiles, for 2,724 checks.
- Review changes to [enhanced gameplay expectations](tests/demos/enhanced/expected.json) and their corresponding EDMs together. Use `python tests/demos/run.py capture` with filters after an intentional change. Each pass compares real recording and playback with ordinary play in separate profiles. The two passes must match. Follow the [review and apply steps](tests/demos/README.md#updating-enhanced-references). Keep independent assertions intact and rerun both affected suites after updating.

### From a clean checkout

All demo tests live under `tests/demos/`. Use `run.py --suite dos` for FBuild validation against DOS. The positional `run.py dos` starts the original executables. Read the loose recordings in [Blood](tests/demos/fixtures/blood/), [Rednukem and PowerSlave](tests/demos/fixtures/cases/), [reported cases](tests/demos/fixtures/reported/) and [sequences](tests/demos/fixtures/sequences/). [Witchaven and TekWar](tests/demos/fixtures/scripted/) use keyboard plans and test rooms. The [DOS expectations](tests/demos/expected/), [scenario generators](tests/demos/scenarios/) and [emulator source](tests/demos/vendor/) are part of the checkout.

Use 64-bit Python 3.12 or newer on Windows or Linux. These commands need no game data. The audit compares the fixtures with their generators and DOS reference metadata. It does not run game logic.

```sh
python -m unittest discover -s tests/demos
python tests/demos/run.py audit
python tests/demos/run.py --list --games rr ra --match 'dive|door|boat'
```

### FBuild playback

Use the [local setup](tests/demos/README.md#local-setup) for Windows x64. Read licensed game files only from `tests/demos/local/<game-id>/`. Keep that directory and `tests/demos/_work/` out of Git. The runner uses a private desktop, disposable profiles and copies of the game data to protect focus and saves.

```powershell
python tests/demos/build.py ports
python tests/demos/run.py --jobs 4
python tests/demos/run.py --suite dos --jobs 4
python tests/demos/run.py --suite enhanced --jobs 4
python tests/demos/run.py --games notblood --sets gameplay --jobs 4
python tests/demos/run.py --games rr ra --match 'dive|door|boat'
python tests/demos/run.py --games nam ww2gi vaca nwinter --jobs 4
python tests/demos/run.py --issues 425 508 678 964 965 986
python tests/demos/run.py --issues 372 711 1018
python tests/demos/run.py --sets controls recording
```

- The [four additional Rednukem suites](tests/demos/README.md#nam-wwii-gi-and-duke-expansions) include 1,024 room tests, 84 stock maps and five longer stock routes. Use `--match '/custom/(campaign|deathmatch|route)-'` to select these cases. The eleven `route-` cases across eight games include a complete run of Nuclear Winter E2L1. The two `spawn-e2l5` runs compare fire animation, ammunition and enemy activation in Redneck Rampage with and without monsters. Keep the two Duke expansions in their own folders and their shared Atomic data in `tests/demos/local/duke/`. Keep installed maps and original retail recordings out of Git.
- The default includes both Blood ports. `--games blood` selects them together. To isolate one, use `--games blood --blood-port nblood` or `--games notblood`. The shared inputs live in `tests/demos/fixtures/blood/`. Keep the validation files out of both runtime archives. Use the distinct `blood/...` and `notblood/...` IDs with `inspect_demo.py`.
- Use `--games duke --sets reported` for the six Duke recordings. `--issues 425 678 986` also includes PowerSlave's installed demo. Keep the two #678 maps in their separate folders. See [reported playback regressions](tests/demos/README.md#reported-playback-regressions) for DOS lengths and the original failure points.
- Use `--issues` to select all checks tied to a report, including the retail PowerSlave demo. The [issue coverage notes](tests/demos/README.md#additional-local-recording-checks) distinguish original inputs, derived controls and recording tests. Keep #678's maps isolated. The #964 DOS control covers only the complete input prefix and cannot verify the original two kills.
- Read [what the tests check](tests/demos/README.md#what-the-tests-check) before changing the assertions. Check colored switches in solo, co-op and deathmatch. Check DMO settings and both players’ commands at the 2,520-input refill. A one-player recording also crosses the second refill. Check the actual exit, destination and subsequent spawn separately from reaching the last input. For Blood, compare the queued commands, the player profile at each segment start, and the pre-update weapon, ammunition and targeting data for DOS. In enhanced play check the resulting state after every input, including the last one. For PowerSlave, check every packet including zero-step records and multi-step turns.
- For Rides Again #372, compare both DMO slots with their own DOS traces. Vanilla play must reproduce the original slot-zero duplication. Enhanced play and EDM must consume the vehicle and match the slot-one control with identical commands. Preserve cheat mounts and unrelated sprites in both modes.
- Run `python tests/demos/run.py --match '/controls/vanilla-'` to check ordinary vanilla games across all four ports. Compare commands, goals, game state and random stream with the same DOS results as the native files. Apply normal aiming settings before the first update.
- The [FBuild controls](tests/demos/README.md#fbuild-playback-controls) include pause and rewind, native EDM round trips at 59, 60 and 2,537 ticks with and without compression, seeds and snapshots, map transitions, startup, music and vehicle cheats. The long EDM seeks back to the latest snapshot and then to the initial state. Use `--keep` to retain the second pass as well as the first.
- Build only the `ports` observer for validation. Rebuild it after editing game or engine sources. The instrumented build uses a private copy of the checkout and records its source fingerprint. It collects the executables and PK3 files from that copy’s `output/` into `tests/demos/_work/ports/`. Keep these separate from the production builds. The recording tests use the private build to check output files. They never send keystrokes to the desktop.
- The default command and `run.py ports --fast` both run FBuild in fast-forward. Use the same mode for targeted checks, controls and reruns. Never start an emulator or retry at normal speed when validating demos.
- The three Redneck Rampage E2L5 checks replay DOS display times in fast-forward. Preserve the real renderer and the full state comparison. The frame schedule contains no visibility flags or random values.
- Read `results.csv` and `summary.json` in `tests/demos/_work/reports/`. Record the revision, local edits, case ID, status and available evidence. Separate length, input scheduling, RNG, other state, aborted playback and setup failures. Compare against the selected suite’s reference. Never update DOS expectations from FBuild output.
- For #508, keep the DOS `attract-priority` expectation. With both files present, the current ports honor `-playback`. A `selection` result requires the complete requested recording to match its own DOS trace, queue and player observations. It is still a DOS difference. Investigate a changed input, random number or state separately.
- DOS Blood traces sample before each input. Enhanced Blood traces and the other eight native games sample after each simulation step. A one-tick-short demo counts as a length difference only if the entire shared prefix matches.
- Use `--keep` for a small selection to inspect an individual result. The inspector uses a previously saved DOS trace when available and always leaves the reference untouched.

```powershell
python tests/demos/run.py --match '^duke/custom/lean-right$' --keep
python tests/demos/inspect_demo.py duke/custom/lean-right
```

### Recorded fast-forward results

The Windows x64 fast-forward runs on `95456bf25` with the updated local harness covered **2,926 checks** and **7,538,127 observations**. All **304 enhanced checks passed**. The 136 EDM gameplay cases matched 31,567 updates. The 42 recorder checks and 126 controls passed, including 29 ordinary vanilla controls covering 8,964 updates.

The DOS suite matched **2,620 of 2,622** cases across 7,354,384 observations. Both Blood ports reported `selection` on [#508](tests/demos/README.md#additional-local-recording-checks). With both files present, FBuild played the requested 262-input demo and DOS chose the 823-input attract demo. Both ports matched the requested demo's own DOS trace. There were no simulation or random number differences. The two selection differences still produce exit 1.

The standard Windows x64 Rednukem build also played all 78 stored EDMs to their expected lengths, totaling 14,387 updates. Windows and Ubuntu each passed 113 unit tests. The Windows audit with installed data and the Ubuntu data-free audit each checked 2,724 entries, including 45 DOS-only keyboard profiles. The expanded set of 56 profile startup checks passed across the four uninstrumented Windows builds after integrating `730b6ef6d`.

The initial NAM, WWII GI, Caribbean and Nuclear Winter runs matched 974 of 997 checks. The 23 repeatable differences were eight in NAM, 14 in WWII GI and one on Nuclear Winter E2L7. All 242 Caribbean checks passed before and after the fixes.

Before the demo fixes, the Windows x64 `LTO=0` build recorded 350 matches, 670 length-only differences, 51 other state differences, nine RNG-only differences, 26 aborted playbacks and three recorder assertion failures across 1,109 checks. This historical run covered Duke, Redneck Rampage, Rides Again, PowerSlave and Blood. It includes repeat playbacks in sequences and batches. Compare current runs with the saved DOS data.

## Repository hygiene

- In this checkout `origin` is `fgsfds/FBuild` and `upstream` is `NBlood/NBlood`. Local `master` tracks `upstream/master`. Inspect `git branch -vv` and `git remote -v` before synchronizing. Explicitly target the fork when a push is requested.
- Preserve unrelated work, especially local README drafts and save files. Stage only intended paths. Check `git diff --check` and the staged diff.
