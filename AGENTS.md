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
- Both Blood targets compile `source/blood/common` separately against their own headers. Keep compatible code there and keep divergent game rules, serialization, demos, network and menus in each port. Preserve the Windows NotBlood packing flags for shared structs and saves. See the [upstream credits](source/notblood/AUTHORS.md).
- For discovery and startup, follow the port's `src/common.cpp`, `src/grpscan.cpp` where present and `src/startwin.game.cpp`. Both Blood ports share discovery in `source/blood/common/common.cpp`. Each has its own Windows and GTK launcher and Windows resources. Keep the NotBlood startup dialogs aligned with upstream NotBlood.
- Rednukem shares code across games. Check the game and expansion conditions before changing weapons, vehicles, episode handling, demos or music. Test at least one unaffected game through the same code path.
- Standalone EDuke32, VoidSW, KenBuild, their editors and Steamworks integration were removed. Steam installation discovery still works through local files. Duke support lives in Rednukem.

## Fork behavior to preserve

These notes cover changes since the upstream base `af094bfa6`. Use `git log --oneline upstream/master..HEAD` for the current difference and `git log -p -- <path>` for implementation history.

### Discovery, command lines and profiles

- The four published ports resolve config, logs, saves, demos, screenshots and caches through [AppProfile](source/build/include/app_profile.h). Keep the launch directory independent of the [profile](README.md#profiles-and-saves). Keep generated settings and user scripts separate. Load shared autoexec first and port-specific autoexec last. Do not restore implicit imports of legacy settings.

- An empty Windows `InstallLocation` can coexist with a valid Steam installation. Search Steam libraries and app manifests, including secondary libraries. Check original Redneck Rampage's nested `Redneck` directory independently of Rides Again. Cover Blood Fresh Supply and Refreshed Supply, DOS PowerSlave and the different Duke releases.
- Linux discovery covers native, Flatpak and Snap Steam installations and GOG desktop entries. Preserve mixed-case DOS asset lookup, Windows-style map paths and custom profile locations.
- NBlood, Rednukem and PCExhumed display filenames without folder paths in their Windows launchers. Keep same-named files independently selectable. NotBlood retains its original INI paths, mod directory selection and Quick Start checkbox.
- NBlood, NotBlood, Rednukem and PCExhumed honor `-nosetup` with no existing configuration. All four ports use `-nologo` to skip intros and reject legacy aliases. `-nodemo` suppresses automatic playback, including demos that reference missing maps. Explicitly requested demos must still run.
- Test from a different working directory with spaces, non-ASCII characters and long filenames. Cover absolute archives, maps, Duke64 ROMs, mod folders, custom configuration names and relative paths after directory changes. Avoid fixed-size path truncation.
- PCExhumed loads loose campaign data and archives via `-game_dir`. Both Blood ports find resources beside external campaigns and read external CDU files. Rednukem handles add-on artwork without freeing invalid memory.

### Saves, menus and controls

- All four published ports support isolated `-savedir` folders. Create missing directories and report unusable paths. Use disposable profiles for tests.
- Keep `nblood.pk3` and `notblood.pk3` independent. Check both extraction orders, the sibling archive in a mod directory, and separate configs, bindings and logs. Use separate campaign folders for each port. Only use a dedicated `-savedir` to test known legacy NotBlood saves. Never move saves based on the filename alone.
- In NBlood, NotBlood and Rednukem, manually save, quicksave twice, then reload the manual slot. Quicksaves belong in their own top slot. Manual saves and autosaves must survive. In both Blood ports, F9 loads only the quicksave and opens Load Game when it is missing. NotBlood separately offers to restore the latest save on death.
- NBlood previews show the saved gameplay frame and correct name even with gaps in the list. Older saves without previews remain loadable. Test both cancellation and confirmation of Delete in NBlood, NotBlood and PCExhumed. Check NotBlood's ten manual slots, quicksave, level-start and key autosaves, previews and foreign-save protection.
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

## Repository hygiene

- In this checkout `origin` is `fgsfds/FBuild` and `upstream` is `NBlood/NBlood`. Local `master` tracks `upstream/master`. Inspect `git branch -vv` and `git remote -v` before synchronizing. Explicitly target the fork when a push is requested.
- Preserve unrelated work, especially local README drafts and save files. Stage only intended paths. Check `git diff --check` and the staged diff.
