# Local demo tests

Run from the FBuild repository root with **64-bit Python 3.12 or newer**. **Run FBuild only, in fast-forward, against the verified DOS results.** These tests are local and opt-in. GitHub Actions, ordinary builds and publication workflows do not call them.

```sh
python tests/demos/test_runner.py
python tests/demos/run.py audit
python tests/demos/run.py --list --games rr ra --match 'dive|door|boat'
```

The offline audit needs only the Python standard library on Windows or Linux. It checks the recordings and maps against their generators, checks the reported demo files and map hashes, validates Blood playback order, checks the scripted plans and verifies the DOS reference metadata. For the nine retail recordings, the default audit checks metadata only. Add `--with-data` to check the actual files. **Only live playback tests game logic.**

For live validation on Windows x64, use the [local setup](#local-setup) and run the following commands.

```powershell
python tests/demos/build.py ports
python tests/demos/run.py --jobs 4
```

## Files in this checkout

| Location under `tests/demos/` | Contents |
| --- | --- |
| [fixtures/blood/](fixtures/blood/) | 144 loose `.DEM` files, 22 validation maps and the test episode list |
| [fixtures/cases/](fixtures/cases/) | Each case has a `TEST.DMO` or `DATA.VCR` and its test map |
| [fixtures/reported/duke/](fixtures/reported/duke/) | Six Duke Atomic recordings and two maps attached to upstream reports |
| [fixtures/sequences/](fixtures/sequences/) | The native files for the next-demo and loop tests |
| [fixtures/scripted/](fixtures/scripted/) | `plans.json` and `ROOM.MAP` for each keyboard-driven game |
| [expected/](expected/) | DOS checksums, timing, event measurements and game file manifests |
| [engine/](engine/) and [vendor/](vendor/) | Local observer code, patches and the pinned DOSBox Pure source |
| `local/<game-id>/` | Private copies of licensed files for playback, ignored by Git |
| `_work/` | Private builds, temporary runs and reports, ignored by Git |

The runner reads the loose fixtures directly. For example, [Duke's jump test](fixtures/cases/duke/jump-land/) has both its input recording and the level it uses. No unpack or generation step is required.

## Coverage

| Game | ID | Generated | Installed | Reported | Blood demos | Sequences | Batches | Scripted | Total |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Duke Nukem 3D | `duke` | 236 | 3 | 6 | | 2 | | | 247 |
| Redneck Rampage | `rr` | 201 | 3 | | | 2 | | | 206 |
| Redneck Rampage Rides Again | `ra` | 255 | 2 | | | 2 | | | 259 |
| PowerSlave | `ps` | 165 | 1 | | | 2 | | | 168 |
| Blood | `blood` | | | | 144 | 15 | 63 | | 222 |
| Witchaven | `wh1` | | | | | | | 15 | 15 |
| Witchaven II | `wh2` | | | | | | | 15 | 15 |
| TekWar | `tw` | | | | | | | 15 | 15 |
| **Total** | | **857** | **9** | **6** | **144** | **23** | **63** | **45** | **1,147** |

- The [scenario generators](scenarios/) cover movement, collision, water, falls, vehicles, pickups, inventory limits, weapons, enemies, co-op, moving geometry, switches, traps and exits. They generate native DMO and VCR inputs and small Build v6/v7 maps. Their **1,960 assertions** check events throughout playback.
- The first five games have 1,016 individual recordings. The sequence tests exercise transitions and looping. Blood's 63 numbered batches replay the same 144 recordings in groups of up to five, with 81 transitions. These bring the native suite to 1,102 checks.
- The [keyboard plans](scenarios/keys.py) for Witchaven I, Witchaven II and TekWar cover idle, both wall contacts, jumping, crouching and movement with turn and attack inputs on the original opening map. Each runs at 13,400, 21,300 and 26,800 DOSBox cycles. These 45 reference profiles are covered by the offline audit. FBuild has no scripted playback for these games yet, so the live run skips them.

## Reported playback regressions

```sh
python tests/demos/run.py --issues 425 678 986
python tests/demos/run.py --sets reported --list
python tests/demos/run.py --issue 678 --keep
python tests/demos/inspect_demo.py duke/reported/678-e2l3
```

The `reported` set contains six original Duke Nukem 3D Atomic 1.5 recordings. The issue filter also finds the existing PowerSlave retail test for #425. All seven demos completed in DOS. The runner compares FBuild with those DOS traces. Each difference remains a failing test until playback matches.

| NBlood issue | Recording | Level | DOS ticks | First difference in FBuild at `2382f7484` |
| --- | --- | --- | ---: | --- |
| #678 | [DEMO1.DMO](fixtures/reported/duke/678-e2l3/) | E2L3 | 14,580 | RNG at 397, position at 445 |
| #678 | [DEMO2.DMO](fixtures/reported/duke/678-e2l2/) | E2L2 | 8,484 | Ends one tick early. All 8,483 shared ticks match. |
| #986 | [ATOM1_04.DMO](fixtures/reported/duke/986-e1l4/) | E1L4 | 27,083 | RNG at 4,449, position at 4,767 |
| #986 | [ATOM3_09.DMO](fixtures/reported/duke/986-e3l9/) | E3L9 | 3,162 | RNG at 987, health at 1,110 |
| #986 | [ATOM4_03.DMO](fixtures/reported/duke/986-e4l3/) | E4L3 | 18,245 | RNG at 6,381, health at 6,383 |
| #986 | [ATOM4_10.DMO](fixtures/reported/duke/986-e4l10/) | E4L10 | 22,659 | RNG at 10,514, health at 10,530 |
| #425 | Installed `DEMO.VCR` | PowerSlave | 4,302 | RNG only at 3,577. Both engines acquire the Power Key at tick 1,871. |

The Final Confrontation demos from `tfc_demos.zip` each load their own map from the same folder. Both reach zero health in the last two DOS ticks. The four stock Atomic demos came from `d3ddmos.zip`, `ATOM4_10.zip` and `ATOM1_04.zip`. [The Duke references](expected/duke.jsonl) record the source archive, level and checksums for each attachment. The audit verifies the original bytes and the episode and level in each header. The generator leaves these files untouched.

## Local setup

Live playback uses Windows x64. For building the observers, have Git, MSYS2 MINGW64, GNU Make, MinGW-w64 GCC and zlib available in the build shell. The build places its runtime DLLs beside the observers. Use a 64-bit Python interpreter for all commands.

Keep licensed game files in the following Git-ignored directories under `tests/demos/local/`. Populate only the games you want to run. Copy the data directly into the game directories. The runner stages disposable copies. FBuild playback needs no DOS executable or disc image.

| Directory | Key data |
| --- | --- |
| `duke/` | Duke Nukem 3D, `DUKE3D.GRP`, scripts and tables |
| `rr/` | Redneck Rampage, `REDNECK.GRP`, scripts and tables |
| `ra/` | Rides Again, its own `REDNECK.GRP`, scripts and tables |
| `ps/` | PowerSlave DOS, `STUFF.DAT` and the retail `DEMO.VCR` |
| `blood/` | One Unit Whole Blood 1.21, `BLOOD.RFF`, `GUI.RFF`, `SOUNDS.RFF`, data tables and art |

The [native manifest](expected/native-files.json) lists the release files and their SHA-256 hashes. The port runner skips all `.EXE` entries. The nine retail inputs stay with the game data. Duke and both Redneck games accept the original numbered demos as loose files or in a group. The [Blood fixtures](fixtures/blood/) include their validation maps and episode list.

To check the game files without starting a port, run the data-inclusive audit. It checks only the selected games.

```sh
python tests/demos/run.py audit --with-data --games duke rr ra ps blood
```

The [scripted manifest](expected/scripted-files.json) also preserves file identities for the archived keyboard tests. These used Steam Original Witchaven 1.1a (`wh1`, `WH.EXE` CRC32 `C0D73B83`), Witchaven II 2.0c (`wh2`, `WH2.EXE` CRC32 `C6EF9266`) and TekWar 1.1 (`tw`, `TEKWAR.EXE` CRC32 `7232AD5E`). Their private data directories include `DISC.ISO` for either Witchaven and `TEKWAR.ISO` for TekWar. No files for these three games are required for FBuild validation.

### Build the FBuild observer

```powershell
python tests/demos/build.py ports -j 4
```

The build requires a Git checkout. It reads the working files, including local edits, and builds private Win64 binaries with `SDLCONFIG= LTO=0`. It checks the source fingerprint before running. Rebuild after changing the game or shared engine. The [observation hooks](engine/ports.patch) apply only to the private build. The [emulator source](vendor/) is preserved for reference work and stays unused during FBuild validation.

## Run the tests

```powershell
# Run all 1,102 FBuild checks in fast-forward
python tests/demos/run.py --jobs 4

# Run selected tests using the same playback speed
python tests/demos/run.py --games duke rr ra --sets custom --match 'jump-land|lean-right'
python tests/demos/run.py --games blood --sets blood --match 'TEST097|TEST117'
python tests/demos/run.py --games blood --sets sequences batches
```

The default command and the explicit `ports --fast` form are equivalent. Rednukem uses its untimed demo profiler. Blood and PowerSlave use accelerated timers. The runner compares each result with the verified DOS reference. Always use fast-forward for reruns. Do not run DOS to confirm failures.

Select by `--issues`, `--games`, `--sets` or a case-sensitive `--match` regex on the full case ID. Add `--list` to preview a selection. The six FBuild sets are `custom`, `retail`, `reported`, `blood`, `sequences` and `batches`. Use `audit --list --sets scripted` for the 45 keyboard profiles.

Each game runs on a private Windows desktop with dummy audio and video. The runner sends no system keystrokes. Data is staged in a temporary copy, then each case gets a disposable working directory. A sequence or batch keeps one process for all of its segments. An unavailable game is reported as blocked and the other games continue.

## Read a failure

Each invocation creates a dated folder under `tests/demos/_work/reports/` with `results.csv` and `summary.json`. The latter records observer builds and fingerprints. Live runs also have `runner.log`. A failing test does not cancel the remaining cases. Exit 0 means all selected checks succeeded, 1 indicates port differences and 2 indicates a blocked or errored test, an invalid selection or a failed reference check.

FBuild compares corresponding player, actor and map fields, the random state and input schedule. Blood is sampled before each input. The other four native games are sampled after each update. A one-tick-short recording earns `length` only when the whole shared prefix agrees. A different seed alone earns `rng`. Check `state`, `schedule`, `header`, `aborted` and setup errors independently.

For a detailed comparison, retain a **small** selection. Raw traces can be large.

```powershell
python tests/demos/run.py --match '^duke/custom/lean-right$' --keep
python tests/demos/inspect_demo.py duke/custom/lean-right
```

The inspector shows the retained FBuild verdict and sample count. If a matching DOS trace was saved previously, it also reports the first unequal step or earlier end. Use `--ports` and `--dos` with folder names under `tests/demos/_work/reports/` to select existing reports. The inspector never starts a game.

## Fixture provenance

The [verified expectations](expected/) contain DOS digests, sample counts and measurements. These are the verified standard for every run. Never replace them with output from a port.

The [Blood fixtures](fixtures/blood/) come from NotBlood validation revision `06207b1393dcc89b045f30a5546775c3f199b5e9`. TEST097 jumps at input 5,591 and ends at 8,310. TEST117 changes forward motion to −8 at inputs 5,025–5,046. These edits avoid reproducible DOS failures. The other 142 recordings and the 22 validation maps retain their original bytes. The [test INI](fixtures/blood/TEST.INI) preserves episode slots, exits and map credits. The DOS runner creates temporary 8.3 aliases. Both engines read the same maps.

Run `python tests/demos/generate.py` to recreate the authored scenarios, sequences, rooms and keyboard plans in a new `tests/demos/_work/regenerated/` directory for comparison. It leaves the checked-in files alone. Imported Blood recordings, reported demos and retail demos are separate inputs.
