# Development guide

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
- Both Blood targets compile `source/blood/common` separately against their own headers. Keep compatible code there and keep divergent game rules, serialization, demos, network and menus in each port. Preserve the Windows NotBlood packing flags for shared structs and saves. See the [integration notes](../tests/demos/NOTBLOOD.md) and [upstream credits](../source/notblood/AUTHORS.md).
- For discovery and startup, follow the port's `src/common.cpp`, `src/grpscan.cpp` where present and `src/startwin.game.cpp`. Both Blood ports share discovery in `source/blood/common/common.cpp`. Each has its own Windows and GTK launcher and Windows resources. Keep the NotBlood startup dialogs aligned with upstream NotBlood.
- Rednukem shares code across games. Check the game and expansion conditions before changing weapons, vehicles, episode handling, demos or music. Test at least one unaffected game through the same code path.
- Standalone EDuke32, VoidSW, KenBuild, their editors and Steamworks integration were removed. Steam installation discovery still works through local files. Duke support lives in Rednukem.

## Build and smoke test

Use [GNUmakefile](../GNUmakefile), [Common.mak](../Common.mak) and the [CI matrix](../.github/workflows/build.yml) as the source of truth. Run from the repo root. For Windows x64 use MSYS2 MINGW64 with GNU make and the x86_64 GCC toolchain.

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

## Change checklist

1. Identify which targets compile the changed code in GNUmakefile. Look for matching copies under both Blood source trees and shared headers. Check the Windows resources and GTK launcher when changing startup.
2. Choose a narrow regression from [compatibility](compatibility.md) or [testing](testing.md). Reproduce the old behavior in a disposable profile first. Check an unaffected game for shared paths.
3. Keep generated configuration, archived assets and original data separate. Recheck relative paths from a second working directory. For persistent changes, test an existing profile, a clean profile and a failed write.
4. Review the diff for accidental generated files, stale command names and changes to saved data. Report platform, revision, flags and any checks that could not run. Keep one bug fix per commit and cite the upstream report in its body when available.
