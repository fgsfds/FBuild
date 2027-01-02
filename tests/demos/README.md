# Local demo tests

Run from the FBuild repository root with **64-bit Python 3.12 or newer**. **Validate FBuild in fast-forward against two separate sets of references.** DOS results are fixed. Enhanced results can be updated after an intentional change to a port. These tests are local and opt-in. GitHub Actions, ordinary builds and publication workflows do not call them.

```sh
python -m unittest discover -s tests/demos
python tests/demos/run.py audit
python tests/demos/run.py --list --games rr ra --match 'dive|door|boat'
```

The offline audit needs only the Python standard library on Windows or Linux. It also checks the frozen World Tour inputs and snapshots before counting the standard cases. It verifies every frozen file, the native EDM files, their input recipes and their reference coverage. It checks the recordings and maps against their generators, verifies imported attachments, the Blood files and playback order, checks the scripted plans and verifies the DOS reference metadata. For the 13 retail recordings, the default audit checks metadata only. Add `--with-data` to check the actual files. **Only live playback tests game logic.**

For live validation on Windows x64, use the [local setup](#local-setup) and run the following commands.

```powershell
python tests/demos/build.py ports
python tests/demos/run.py --jobs 4
```

## World Tour

World Tour vanilla follows the original Gearbox release, including differences from DOS Duke. This optional Rednukem suite covers 13,714 ticks in 85 generated rooms. Its [frozen inventory](worldtour.lock.json) protects the [original Gearbox key recordings](worldtour/gearbox-inputs.json), [retail gameplay signatures](worldtour/gearbox.json) and [85 FBuild EDMs](worldtour/). The EDMs preserve the verified inputs and starting snapshots. Gearbox itself produced only an empty header with `/r`.

The standard runner and enhanced update tool check both frozen inventories before processing any tests or captures. Even a filtered World Tour run checks every file. If a reference changes, restore the original bytes. If gameplay diverges, fix the vanilla implementation. Never recapture or overwrite these files to accommodate a change to FBuild.

| Command from the repository root | What it checks |
| --- | --- |
| `python tests/demos/worldtour.py --audit` | Verify the fixture inventory and retail reference keys, read each x64 snapshot, check its authored geometry, empty quote table and game variables, and compare every input. No game installation is required. |
| `python tests/demos/worldtour.py` | Discover the Steam installation and start both profiles on a private Windows desktop. Check local and external Atomic data, Steam fallback behind duplicate or partial installations, loose and ZIP overrides, DMO format guards, all eight Episode 5 starts, Red Ruckus plates, normal and secret exits, and the finale. Replay the original key recordings in vanilla play and separately verify each frozen EDM. |
| `python tests/demos/worldtour.py --export-gearbox` | Export a separate `WTTEST.DMO` and `maps/E5L1.map` pair for each scenario under `_work/gearbox-*`. No game is launched. |
| `python tests/demos/worldtour.py --compare-gearbox` | Run the live FBuild checks and the [two Gearbox probes](#gearbox-comparison) below. |

Each ordinary game starts in vanilla mode with auto-aim off and receives the original Gearbox key states. Each frozen EDM starts with the opposite preference and must force vanilla for every tick. The observer checks both against Gearbox. Two rooms also test the FBuild Alt Weapon shortcut against the original shared **0** key. The runner checks one fresh recording in each mode in disposable profiles. An enhanced recording has to replay its own simulation with vanilla disabled, even when the player prefers vanilla. It is free to diverge from Gearbox.

The skill menu checks activate all four difficulties in Atomic and with both World Tour voice sets. They verify the clip, duration and mixer completion before level loading, plus episode-specific voice selection and disabled speech or sound. The private Windows observer uses a silent audio device.

Use a regular expression to select cases, for example `python tests/demos/worldtour.py --match '^(firefly|boss)'`. Live runs always perform startup and exit checks. The exit tests read the button palette and destination from the installed maps and issue Use in small rooms. They check the punch animation, end-of-level state and E5L4 to E5L5, E5L4 to E5L8 and E5L8 to E5L5 transitions independently. These are direct control checks because Rednukem closes a recording during the punch.

The two full-strength boss EDMs use the Devastator and its regular ammo pickups. Both cover the kill and the end of the death animation. The live finale check repeats the roaming boss encounter in the E5L7 slot, runs the exit countdown to tick 497 and verifies that the end-of-game dispatcher returns to the main menu without starting E5L8. It skips the bonus screen.

For live checks install the Steam release and [build the FBuild observer](#build-the-fbuild-observer). Run with 64-bit Python on Windows. Both engines use the same synthetic rooms in the E5L1 slot on skill 2 with unassisted shots. The actual campaign levels are used only for startup and exit data checks. A recording that ends in player death includes the fatal hit.

| Coverage | Examples |
| --- | --- |
| Incinerator | Single-player pickup rules, ammo cap and depletion, refire after release, water and wall impacts, projectile trails and lava lifetime |
| Weapon selection | Freezethrower pairing, fallback after each side runs dry, remembered slot, the complete arsenal in both directions, deferred selection, rapid input, fire confirmation and direct shortcuts |
| Environmental effects | Lava contact and damage, splashes, bubbles, smoke, burning enemies, corpses and underwater behavior |
| Firefly | Flight, wings, palette variants, growth, shrinking, close flames, distant fireballs, immunity, freezing, direct hits, splash damage, death and ammo drops |
| Cycloid Incinerator | Near and far attacks, lobbing Fireflies, palette variants, stay-put bosses, shrinking, freezing damage, a miniboss kill and both 6,000 HP boss variants |
| Episode 5 encounters | Battlelord, Overlord and Cycloid Emperor variants, including miniature and full-sized rocket trajectories, stay-put attacks and fatal hit timing |
| Wall impacts | Near-wall rockets, chaingun hits and shotgun pellets, blood decal placement and random draws used by later script branches |
| Map actors | Mode-specific touchplates and suppression of unsupported commentary markers |

### Gearbox comparison

Keep Steam running and allow space for a temporary copy of the game (about 1.1 GB) and the observer output. The runner checks the Steam build 386 executable's SHA-256 digest before using its layout. It starts only private child processes and leaves the installed files untouched.

Gearbox can capture the mouse even on a hidden desktop in the interactive window station. The comparison creates a private desktop in a **noninteractive window station**. Before launching the retail game the worker verifies that the station is hidden and that it cannot open the input desktop. If isolation fails, the comparison stops. The FBuild-only checks still work without the retail process.

1. **Direct DMO probe.** The experimental translation uses the retail recording header version 124. The DOS writer still uses 117. The runner checks the loaded room and the number of unconsumed inputs during a five-second observation. A room load with its clock at zero is not a successful playback.
2. **Keyboard replay.** The runner decodes the translated stream and posts each key transition to the private game window. Temporary menu settings reset the keyboard bindings without saving the profile. It samples only the child’s gameplay state, checks every tick, action and movement value, and retries missed inputs or samples. Avoid concurrent builds or playback suites during this real-time step. Use `--match` to repeat any room with dropped samples. A gameplay difference is reported on the first valid run. Gearbox has no Alt Weapon binding, so the comparison uses the shared **0** key for that action and lists the affected ticks.

In the verified Steam build 386 run, all 85 translated demos loaded their intended rooms through `/d`. The clock stayed at zero in every room. Replaying their decoded controls by keyboard matched all 13,714 measured gameplay ticks. The commentary case deliberately hides the unsupported markers.

The report in `tests/demos/_work/tour-*/gearbox.json` records the direct probe, first differences and state changes per room. The per-tick signature covers position, health, current and pending weapon, Incinerator ammo, random seed and a slot-independent fingerprint of the visible actors and effects. That fingerprint includes tile, status, health, position, size and palette. Rockets and wall blood decals also include flags, angle and horizontal and vertical speed. The live comparison also checks effect counts and the primary actor. Commentary markers are the only intentional visibility exception. These checks do not measure rendered frames, audio or continuous campaign progression.

A fresh comparison writes evidence only under `_work/`. Keep the existing recordings and results immutable. New cases require independent Gearbox observations before they can join this reference set.


## Profile startup checks

After [building the four standard Windows ports](../../README.md#building-from-source), run `python tests/demos/profiles.py` from the repository root. By default it reads the executables and matching PK3 files from `output/`. Use `--bin <directory>` for another build with its matching PK3 files. The checks use the local Blood, Duke and PowerSlave data and run on a private desktop. They exercise startup and shutdown without playing demos. The 56 checks cover default and portable profiles, custom paths, script order, locked settings, safe mode, game selection, diagnostics and audio fallback. See `tests/demos/_work/profile-tests-*/runner.log` for the results.

## Files in this checkout

| Location under `tests/demos/` | Contents |
| --- | --- |
| [fixtures/blood/](fixtures/blood/) | 144 original test slots, 16 derived `.DEM` controls, 22 validation maps and the test episode list |
| [fixtures/cases/](fixtures/cases/) | `TEST.DMO` or `DATA.VCR`, plus a test map for cases that replace a level |
| [fixtures/reported/](fixtures/reported/) | Issue attachments, isolated map overrides and DOS controls |
| [fixtures/sequences/](fixtures/sequences/) | The native files for the next-demo and loop tests |
| [fixtures/scripted/](fixtures/scripted/) | `plans.json` and `ROOM.MAP` for each keyboard-driven game |
| [expected/](expected/) | DOS checksums, timing, event measurements and game file manifests |
| [dos.lock.json](dos.lock.json) | Read-only inventory of original recordings, maps, validation files and expectations |
| [enhanced/edm/](enhanced/edm/) | 136 native recordings across all four ports |
| [enhanced/edm/rednukem/](enhanced/edm/rednukem/) | 78 of those recordings, organized by game and expansion |
| [enhanced/](enhanced/) | Recipes for all four ports, native file checks and independent gameplay signatures |
| [engine/](engine/) and [vendor/](vendor/) | Local observer code, patches and the pinned DOSBox Pure source |
| `local/<game-id>/` | Private copies of licensed files for playback, ignored by Git |
| `_work/` | Private builds, temporary runs and reports, ignored by Git |

The runner reads the loose fixtures directly. For example, [Duke's jump test](fixtures/cases/duke/jump-land/) has both its input recording and the level it uses. No unpack or generation step is required.

## Coverage

The default FBuild run makes **2,938 checks** across four ports. The separate World Tour suite needs its own Steam data and runs on request.

| Reference set | Input | What must match |
| --- | --- | --- |
| **DOS** | Original or DOS-verified Blood DEM, Rednukem DMO and PowerSlave VCR files. Keyboard plans for the three games without a native recorder. | The original DOS results in [expected/](expected/). The runner checks the [frozen inventory](dos.lock.json) before playback. A failure requires investigation. Never replace a DOS result with output from a port. |
| **World Tour** | [Frozen Gearbox recordings and EDMs](#world-tour) for 85 additional rooms. | Vanilla play and the frozen EDMs must match Gearbox. Enhanced gameplay is independent. |
| **Enhanced** | Native EDM playback in all four ports. [Recordings](enhanced/edm/) are ready for playback. [Recipes](enhanced/cases.py) reproduce them during capture. | Gameplay and random numbers must match [independent FBuild results](enhanced/expected.json) with vanilla off. See [updating enhanced references](#updating-enhanced-references) after an intentional change. |

Each row below counts case IDs. A case can use several processes. The enhanced suite also runs fixed checks on recorders, controls and mode changes. Those checks may deliberately enter vanilla mode, exercise both formats or run without a demo. Only **Gameplay** cases have replaceable enhanced references.

| Game or port | ID | DOS playback | Enhanced gameplay | Recorder | Controls | Total |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Duke Nukem 3D | `duke` | 286 | 15 | 1 | 24 | 326 |
| NAM | `nam` | 282 | 10 | 1 | 8 | 301 |
| WWII GI | `ww2gi` | 277 | 10 | 1 | 8 | 296 |
| Duke Caribbean | `vaca` | 272 | 10 | 1 | 8 | 291 |
| Duke Nuclear Winter | `nwinter` | 294 | 10 | 1 | 8 | 313 |
| Redneck Rampage | `rr` | 236 | 11 | 1 | 14 | 262 |
| Rides Again | `ra` | 293 | 12 | 1 | 12 | 318 |
| PowerSlave | `ps` | 188 | 21 | 6 | 16 | 231 |
| NBlood | `blood` | 247 | 15 | 19 | 20 | 301 |
| NotBlood | `notblood` | 247 | 22 | 10 | 20 | 299 |
| **FBuild** | | **2,622** | **136** | **42** | **138** | **2,938** |

The two Blood ports share 247 DOS checks. The **2,375 distinct native DOS checks** comprise 2,092 authored cases, 13 retail demos, 161 standalone Blood playbacks, 36 sequences, 63 batches and 10 reported cases. The [scenario generators](scenarios/) specify 6,782 conditions alongside the per-tick comparisons. Blood uses 144 original slots, 16 derived recordings and a second run with auto-aim disabled. Its individual demos, 15 pairs, five other playlists, 63 batches and reported cases cover 355 segment starts per port.

The [keyboard plans](scenarios/keys.py) for Witchaven I, Witchaven II and TekWar cover idle, both wall contacts, jumping, crouching and movement with turn and attack inputs on the original opening map. Each runs at 13,400, 21,300 and 26,800 DOSBox cycles. These **45 DOS-only profiles** remain part of the frozen set. FBuild skips them during live validation. The offline audit checks the shared Blood files once and includes those profiles, for **2,736** checks.

### Enhanced gameplay

All **136 gameplay cases** use `-playback` with a native EDM and a fresh profile set to vanilla. The test build checks the rules the game actually uses. State and random numbers have independent signatures. A combined digest every 128 ticks narrows down the first difference. The [reference file](enhanced/expected.json) also identifies the input recipe, map, settings and a checksum of the exact file bytes.

- **Rednukem** plays 78 stored EDMs from [Duke](enhanced/edm/rednukem/duke/), [Redneck Rampage](enhanced/edm/rednukem/rr/), [Rides Again](enhanced/edm/rednukem/ra/), [NAM](enhanced/edm/rednukem/nam/), [WWII GI](enhanced/edm/rednukem/ww2gi/), [Caribbean](enhanced/edm/rednukem/vaca/) and [Nuclear Winter](enhanced/edm/rednukem/nwinter/). Each game has a fractional look and turn case spanning the first snapshot and the final input. Other checks cover weapon history, vehicles, force fields, NAM airstrikes, the WWII GI Colt and expansion-specific enemies.
- **NBlood and NotBlood** play the [NBlood](enhanced/edm/nblood/) and [NotBlood](enhanced/edm/notblood/) recordings directly. The reader starts with opposing weapon or mutator settings. Compare the resulting settings, command queue, player, view, ammunition, targets, actors and random numbers through the final update. Cases include the 1,024-input refill, Last Weapon with usable and depleted ammunition, NBlood's napalm and voodoo costs, and NotBlood's fast switching, speed, enemy behavior and projectiles.
- **PCExhumed** plays [PowerSlave EDMs](enhanced/edm/pcexhumed/) on the training map. Check the full fixed-point turn and look values, zero-tick polls, multiple updates per poll, one-shot inventory use, the death camera and weapon cycling. A shortcut must skip unavailable weapons and respect firing and ammunition restrictions.

Each of the ten game and port combinations has a `single-tick` EDM with nonzero input. It must update the simulation exactly once. The NotBlood recorder also checks the last command before, on and after a 1,024-command flush and the tail of a second flush. Its final command carries signed fractional axes and the Last Weapon bit.

Normal playback reads commands only from the selected EDM. Each port has its own format and needs its matching local game assets. The 58 Blood and PowerSlave files store inputs and settings. Rednukem also stores an initial snapshot and periodic differences. These files need a compatible x64 build and matching CON scripts. The harness supplies the single-shot override for the two WWII GI `colt-single-` cases.

The [Rednukem audit](enhanced/red_edm.py) checks the EDM header, compares the stored wall coordinates with the generated room, checks for empty quote tables and saved levels, and decodes every compressed input. Live playback verifies the snapshots, random stream, controls and resulting game state.

### What the tests check

DOS files select vanilla rules and EDMs select enhanced rules during playback and recording. The observer checks that the saved preference survives format changes. The [recorder tests](writers.py) reopen newly written files. These include both Blood DOS writers and a 2,537-input DMO for every Rednukem game. The [startup tests](demo_paths.py) check named playback with `-nodemo`, profile and custom demo directories, existing file protection, invalid arguments, incomplete files and incompatible Blood EDMs.

- **Live input controls.** The 42 recorder checks and 138 controls cover behavior an existing recording cannot test by itself. For example, the Blood ports turn Last Weapon into a numbered selection in DOS mode and a dedicated input bit in enhanced mode. PowerSlave resolves shortcuts before storing a weapon number. Selected recorder tests compare the writer, playback and ordinary gameplay on every run.
- **Combined inputs.** The [additional fixed recordings](scenarios/combined.py) cover jumping through signed turns, collecting ammo and inventory on adjacent respawn ticks, PowerSlave item use across skipped polls, and Blood turning, alternate fire, weapon changes and recoil. The [additional DOS observations](expected/combined.json) leave the pre-existing results intact.
- **Ordinary vanilla play.** The test harness also feeds the same commands through the ordinary single-player path with vanilla enabled and no demo active. It compares these runs with the frozen DOS observations. This covers all seven Rednukem games, five recordings per Blood port and ten PowerSlave inputs including fatal falls, grenade handling and the death camera.
- **DMO playback** checks difficulty, cooperative play, friendly fire, aiming mode and the three respawn switches. [Boundary cases](scenarios/boundaries.py) exercise one- and two-input files, turns at input 1,638, and the final commands at 2,519, 2,520, 2,521 and 5,041. The `switch-solo`, `switch-coop` and `switch-deathmatch` cases test a multiplayer-only switch, a linked switch and a colored lock on the same tag. The pickup cases independently enable item or inventory respawn and return for the refill.
- **All 151 multiplayer demos** compare both players’ commands, positions, headings, sectors, health, weapons and ammunition. [Paired inputs](scenarios/paired.py) stop at 1,259, 1,260 and 1,261 ticks, bracketing the 2,520-command buffer. Player two also gets a separate viewpoint with independent mouse aim. Death, respawn and friendly fire straddle the refill.
- **Level progression** starts with [a door, a kill and an exit](scenarios/routes.py) in one run. [Other cases](scenarios/progression.py) distinguish end of file from level completion, check normal and secret destinations, try a wrong key and die during an exit timer. The [finales](scenarios/finales.py) and Overlord case cover all four Duke bosses, both Redneck games, Caribbean and both active Nuclear Winter boss forms. NAM and WWII GI have proximity and officer triggers. WWII GI also has a delayed rescue. Separate FBuild checks follow the transition to the next spawn or the episode menu and verify inventory, health and access-key reset.
- **Installed maps.** Eleven `route-` recordings exercise the original maps without edits. The [longer routes](scenarios/campaigns.py) check the death of an enforcer and a disabled duct switch in Duke E4L8. Nuclear Winter E2L1 checks both key readers, a floor trigger, two chaingun pickups and the exact exit to E2L2. The `spawn-e2l5` pair follows ammunition, fire animation and the first enemy encounter with monsters enabled and disabled in Redneck Rampage. Use `--match '/custom/(route-|spawn-e2l5)'` to select these recordings.
- **Storm timing.** Thunder on Redneck Rampage E2L5 depends on which frames show the sky. The private observer sets the original 320×200 projection for these three tests only. They run in fast-forward using display ticks and interpolation fractions captured in DOS. Released builds always use widescreen correction. FBuild determines visibility and random state independently. Ordinary DMO files contain no display times, so a different rendering speed can change the weather sequence.
- **Weapons and actors.** [Weapon cases](scenarios/weapon_checks.py) pair Duke's numbered DOS selections with FBuild's Last Weapon and Alt Weapon commands (#1018). They check weapon history, ammo and depletion. Other cases follow falling bombs, sniper interruptions, Colt impact counts, a two-shot CON override, armor drops, an island dragon, elves and a beach ball at a closing door. Four inherited Nuclear Winter bosses and the inactive Rides Again tornado are negative controls. Nuclear Winter also watches sprites 450, 453 and 454 on E2L7.
- **Rides Again.** [Vehicle controls](scenarios/riding.py) cover both starting slots, steering while firing, dismount speed, remounts, ownership and ammunition. In #372, vanilla play and DMO playback match the DOS slot-zero duplication. Two additional controls run the same commands in ordinary play with each setting and record and replay an EDM. Enhanced play must match the healthy slot-one DOS trace even when the map puts the vehicle in slot zero. Both cheats must leave an unrelated sprite in slot zero intact in each mode. A separate slope test follows a moving rock until impact and splitting.
- **PowerSlave** [VCR cases](scenarios/packets.py) cover zero through seven updates per packet, including zero-step packets at either end, a single packet, target changes, health and inventory headers, item use, motion and held fire. Every packet is checked before use. One sarcophagus test reaches the exit on the last of seven updates. Its six-update counterpart must stay in the level.
- **Blood** checks the active player’s auto-aim, difficulty, episode and map on every start. A separate decoder checks the command placed in the input queue, including the last command, while respecting the declared length of files with unused trailing bytes. [DOS player traces](expected/blood-actions.json) cover the active weapon, all 12 ammunition counters, the target and the number of candidates before each update. TEST085 and TEST116 must encounter a removed target in vanilla mode. TEST118 must reach the crowded sliding collision.
- **Blood’s [action controls](fixtures/blood/actions/)** use one and two inputs, bracket the 1,024-command refill and run through a second refill with the player alive or dead. Five playlists check state after restarts. `TRIGGER` ends on a shot. `SHOT` and `IDLE` differ by one trigger bit and allow eight more samples to check ammo use. `SHOT-NOAIM` replays `SHOT.DEM` without acquiring the target. `LAST046` and `LAST100` retain two extra samples. DOS stopped at input 7,190 even with extra inputs appended to TEST058, so its original endpoint remains.

### FBuild playback controls

Run `python tests/demos/run.py ports --issues 1005` to check the E4M3 water exit in both Blood ports. These [ordinary gameplay tests](ordinary.py) drop the player into the retail pool with monsters disabled and feed 60 frames of input. They verify that the player dives into sector 383, surfaces in 380 and lands in the shallows of 379 with momentum in both modes. From a dead stop against the underwater ledge, only enhanced play should clear the lip. Jumping without directional input must return the player to the pool in either mode. These are live controls with no changes to DOS references.

[The controls](controls.py) reuse verified recordings or generated inputs in isolated profiles. The private observer drives the normal engine APIs. These checks have no separate DOS execution.

- Run `python tests/demos/run.py --match vanilla-game` to start an ordinary single-player game with vanilla mode on in each Rednukem suite. After the player’s aiming preferences take effect, the observer feeds the same commands as the DMO from the first tick. It checks inputs, scenario goals, game state and the random stream against DOS. The cases cover a shooting trooper in Duke, a bottle in Redneck Rampage, a rock impact in Rides Again, an airstrike in NAM, the Colt in WWII GI, a beach ball in Caribbean and a gun elf in Nuclear Winter.
- All seven Rednukem games pause before the last input, hold position and random state, rewind to tick 2,518 and compare both passes with uninterrupted playback. The final tick must appear exactly once. Each game also writes and reopens native EDMs of 59, 60 and 2,537 inputs. The short pair brackets the first default snapshot. The long case also runs without snapshots. A third configuration writes uncompressed input and snapshots every seven ticks with seeds disabled. The tests check the requested file format, each snapshot and every simulated tick against the original run. The long recording with snapshots seeks back to position 2,524 using the latest snapshot, then to position 3 using the initial state. Both passes must reproduce the recorded commands, player state, map and sprites.
- **Force fields.** Duke shoots the final wall on maps with 32 and 8,192 walls. The last wall changes on tick 37 and settles on tick 38. Compare both DOS recordings and reopen both native EDMs to check the last field after snapshot restoration. The larger map subdivides two distant edges without changing the player's route. Use `--games duke --match forcefield` to exercise both wall counts across DOS, native and ordinary play.
- Duke's `-nodemo` test supplies an actual attract DMO referring to a missing map. The guard must skip it before any file open. A valid explicit demo must still play. Route 66 uses the original CON files, a generated room and two one-pixel ART overlays to test automatic suppression and explicit playback.
- Redneck Rampage's automatic demo must stay silent with audio enabled. A new game in either episode must start track 02. The mixer runs on dummy output with a generated silent PCM file.

### NAM, WWII GI and Duke expansions

[The four suites](scenarios/editions.py) contain 1,113 generated recordings, four distinct installed demos, eight checks for looping and automatic demo changes, 40 enhanced gameplay cases, four DOS recorder checks and 32 FBuild controls. Each recording has a separate reference from the corresponding DOS game. Both expansions use Duke Nukem 3D Atomic 1.5 with the expansion archive and script. The observer checks the game, episode and level so an accidental launch of the base game fails the test.

- **1,024 test rooms** exercise movement, map logic, inventory, combat and scripted actors. Examples include [planting a claymore](fixtures/cases/nam/plant-claymore/), [firing the Colt 1911](fixtures/cases/ww2gi/colt-1911/), [bouncing a beach ball](fixtures/cases/vaca/beach-ball/) and [spawning snow](fixtures/cases/nwinter/snowmaker/).
- **84 installed levels** cover all 45 single-player maps and all 39 multiplayer maps in the four releases. The `campaign-` and `deathmatch-` cases use only a DMO, including [Caribbean's secret level](fixtures/cases/vaca/campaign-vacasl/). Five additional `route-` recordings exercise longer runs through these maps. Deathmatch recordings contain two players. Checks account for automatic weapon pickups and starts without ammunition.
- The NAM and WWII GI groups contain no retail demos. Caribbean ships three copies of the same recording, tested once. Nuclear Winter has three different recordings.

## Reported playback regressions

```sh
python tests/demos/run.py --issues 425 678 986
python tests/demos/run.py --sets reported --list
python tests/demos/run.py --issue 678 --keep
python tests/demos/inspect_demo.py duke/reported/678-e2l3
```

The `reported` set includes six original Duke Nukem 3D Atomic 1.5 recordings. The issue filter also finds the existing PowerSlave retail test for #425. All seven demos completed in DOS. The table preserves the first differences seen before the playback fixes. The runner always compares the current build with the full DOS traces.

| NBlood issue | Recording | Level | DOS ticks | First difference before the fixes |
| --- | --- | --- | ---: | --- |
| #678 | [DEMO1.DMO](fixtures/reported/duke/678-e2l3/) | E2L3 | 14,580 | RNG at 397, position at 445 |
| #678 | [DEMO2.DMO](fixtures/reported/duke/678-e2l2/) | E2L2 | 8,484 | Ends one tick early. All 8,483 shared ticks match. |
| #986 | [ATOM1_04.DMO](fixtures/reported/duke/986-e1l4/) | E1L4 | 27,083 | RNG at 4,449, position at 4,767 |
| #986 | [ATOM3_09.DMO](fixtures/reported/duke/986-e3l9/) | E3L9 | 3,162 | RNG at 987, health at 1,110 |
| #986 | [ATOM4_03.DMO](fixtures/reported/duke/986-e4l3/) | E4L3 | 18,245 | RNG at 6,381, health at 6,383 |
| #986 | [ATOM4_10.DMO](fixtures/reported/duke/986-e4l10/) | E4L10 | 22,659 | RNG at 10,514, health at 10,530 |
| #425 | Installed `DEMO.VCR` | PowerSlave | 4,302 | RNG only at 3,577. Both engines acquire the Power Key at tick 1,871. |

The Final Confrontation demos from `tfc_demos.zip` each load their own map from the same folder. Both reach zero health in the last two DOS ticks. The four stock Atomic demos came from `d3ddmos.zip`, `ATOM4_10.zip` and `ATOM1_04.zip`. [The Duke references](expected/duke.jsonl) record the source archive, level and checksums for each attachment. The audit verifies the original bytes and the episode and level in each header. The generator leaves these files untouched.

## Additional local recording checks

Select by upstream NBlood issue number. The first command below selects **11 DOS-verified playback cases** and **17 FBuild recording checks**. PowerSlave's installed demo remains a single retail case.

```sh
python tests/demos/run.py --issues 425 508 678 964 965 986
python tests/demos/run.py --issues 678 986 --keep
python tests/demos/inspect_demo.py duke/reported/678-e2l3
```

| Issue | Input and expected behavior |
| --- | --- |
| #986 | [Four Duke Atomic recordings](fixtures/reported/duke/) from `d3ddmos.zip`, `ATOM4_10.zip` and `ATOM1_04.zip`. The headers identify E3L9, E4L3, E4L10 and E1L4. All four reach the end in DOS with the player alive. |
| #678 | The Final Confrontation from `tfc_demos.zip`. Play [DEMO1.DMO on E2L3](fixtures/reported/duke/678-e2l3/) and [DEMO2.DMO on E2L2](fixtures/reported/duke/678-e2l2/) with the matching loose maps. Both DOS runs reach zero health in the last two ticks. A much earlier death is a desync. |
| #425 | The installed `DEMO.VCR` must acquire the Power Key at tick 1,871. The runner also compares all 4,302 updates, including the random state. |
| #965 | The [turn control](fixtures/reported/ps/965-turn/) checks nine headings. [Mixed turns](fixtures/cases/ps/mixed-turns/) add signed fractional mouse deltas, attacks, movement, inventory and targets. [Catch-up turns](fixtures/cases/ps/catch-up/) produce 14 one-step packets from five controller updates. All three tests feed polls between and during updates to `-level 1 -record DATA.VCR`, compare every saved packet and replay the resulting VCR against DOS. |
| #508 | Request `TEST046.DEM` as `ONE.DEM` by itself and again with `TEST019.DEM` as `BLOOD000.DEM`. DOS Blood 1.21 plays the requested 262 inputs alone. When both files exist it selects the 823-input attract demo. Both FBuild ports honor `-playback ONE.DEM`. The original `attract-priority` case reports `selection` only after checking the complete requested demo against its own DOS reference. That difference still produces exit 1. An input, state or random number mismatch remains a separate failure. The recorder checks an empty directory, occupied slots 000 and 002, a custom INI prefix, a single free slot at 999 and a full directory. It must use the first free slot or decline when full. All existing files must keep their original bytes. |
| #964 | [TEST.DEM](fixtures/reported/blood/964-e1m1/TEST.DEM) is the unmodified NBlood v108 attachment from `testdemo.zip`. DOS Blood 1.21 rejects its EDM header. The recorder checks all 587 intact commands and generated streams of 1, 2, 1,023, 1,024, 1,025, 2,048 and 2,049 commands. Each must use 17 bytes. An independent decoder checks all nine fields, including last weapon, items, weapon changes and signed fractional turns and mouse look. FBuild reopens the finalized recording and checks every decoded command. A mixed playlist plays a native recording between two DOS demos, skips a truncated header and checks the rules, weapon settings and queued inputs at each transition. |

The #964 attachment declares 592 commands. Each needs 137 bits, while the file reserves 136. Only 587 complete commands and 93 bits of the next survive. [PREFIX.DEM](fixtures/reported/blood/964-e1m1/PREFIX.DEM) is a separate DOS control. [The converter](blood_964.py) preserves complete inputs and rounds the accumulated heading to whole Build angles. It supplies no missing commands. Both zombies survived the DOS run, so this control cannot verify the reporter's two kills. The original file and the control have independent checksums.

The #371 E1L1 attachment was unavailable. No other demo is counted as that reproduction. The #508 and #965 reports supplied steps only. Native recording takes place in disposable profiles. PowerSlave has matching DOS playback controls. Blood’s port-specific native recordings are checked separately from the DOS controls.

## Local setup

Live playback uses Windows x64. For building the observers, have Git, MSYS2 MINGW64, GNU Make, MinGW-w64 GCC and zlib available in the build shell. The build places its runtime DLLs beside the observers. Use a 64-bit Python interpreter for all commands.

Keep licensed game files in the following Git-ignored directories under `tests/demos/local/`. Populate only the games you want to run. Copy the data directly into the game directories. The runner stages disposable copies. FBuild playback needs no DOS executable or disc image.

| Directory | Key data |
| --- | --- |
| `duke/` | Duke Nukem 3D, `DUKE3D.GRP`, scripts and tables |
| `nam/` | NAM 1.0, `NAM.GRP` and `GAME.CON` |
| `ww2gi/` | WWII GI 1.0, `WW2GI.GRP`, `GAME.CON`, `XDEFS.CON` and `XUSER.CON` |
| `vaca/` | `VACATION.GRP` and `VACATION.CON` with the Atomic base in `duke/` |
| `nwinter/` | `NWINTER.GRP` and `NWINTER.CON` with the Atomic base in `duke/` |
| `rr/` | Redneck Rampage, `REDNECK.GRP`, scripts and tables |
| `ra/` | Rides Again, its own `REDNECK.GRP`, scripts and tables |
| `ps/` | PowerSlave DOS, `STUFF.DAT` and the retail `DEMO.VCR` |
| `blood/` | One Unit Whole Blood 1.21, `BLOOD.RFF`, `GUI.RFF`, `SOUNDS.RFF`, data tables and art |

The [native manifest](expected/native-files.json) lists the release files and their SHA-256 hashes. The two Duke expansions share `DUKE3D.GRP`, `PALETTE.DAT` and `TABLES.DAT` from `duke/`. The DOS references used `NAM.EXE` (CRC32 `CAEB9D33`), `WW2GI.EXE` (`4BA75278`) and `DUKE3D.EXE` (`0BDED204`). FBuild skips the DOS executables, WWII GI's hidden `CDROM.INI` and its `WW2GI.BIN` and `WW2GI.CUE` disc files. The 13 retail inputs stay with the game data. Duke and both Redneck games accept the original numbered demos as loose files or in a group. The [Blood fixtures](fixtures/blood/) include their validation maps and episode list.

To check the game files without starting a port, run the data-inclusive audit. It checks only the selected games.

```sh
python tests/demos/run.py audit --with-data --games duke nam ww2gi vaca nwinter rr ra ps blood
```

The [scripted manifest](expected/scripted-files.json) also preserves file identities for the archived keyboard tests. These used Steam Original Witchaven 1.1a (`wh1`, `WH.EXE` CRC32 `C0D73B83`), Witchaven II 2.0c (`wh2`, `WH2.EXE` CRC32 `C6EF9266`) and TekWar 1.1 (`tw`, `TEKWAR.EXE` CRC32 `7232AD5E`). Their private data directories include `DISC.ISO` for either Witchaven and `TEKWAR.ISO` for TekWar. No files for these three games are required for FBuild validation.

### Build the FBuild observer

```powershell
python tests/demos/build.py ports -j 4
```

The build requires a Git checkout. It reads the working files, including local edits, and builds private Win64 binaries with `SDLCONFIG= LTO=0`. It takes each executable and its PK3 from the temporary checkout’s `output/` and stores them in `tests/demos/_work/ports/`. This leaves the production `output/` untouched. It checks the source fingerprint and all eight file hashes before running. Rebuild after changing the game or shared engine. The [observation hooks](engine/ports.patch) apply only to the private build. The [emulator source](vendor/) is preserved for reference work and stays unused during FBuild validation.

## Run the tests

```powershell
# Both suites, all four released ports
python tests/demos/run.py --jobs 4

# FBuild against the frozen DOS corpus, then just enhanced gameplay
python tests/demos/run.py --suite dos --jobs 4
python tests/demos/run.py --suite enhanced --sets gameplay --jobs 4

# Play all 78 stored Rednukem recordings
python tests/demos/run.py --sets gameplay --games duke rr ra nam ww2gi vaca nwinter --jobs 4

# Include recorder and control checks in the enhanced run
python tests/demos/run.py --suite enhanced --jobs 4

# Select both Blood ports, NBlood alone or NotBlood alone
python tests/demos/run.py --games blood --sets blood --match 'TEST097|TEST117'
python tests/demos/run.py --games blood --blood-port nblood
python tests/demos/run.py --games notblood --jobs 4

# Other examples
python tests/demos/run.py --games nam ww2gi vaca nwinter --jobs 4
python tests/demos/run.py --games duke rr ra --sets custom --match 'jump-land|lean-right'
python tests/demos/run.py --sets controls recording
python tests/demos/run.py --issues 372 711 1018
python tests/demos/run.py --match 'route-|spawn-e2l5|switch-|objective|finale|pair-|peer-|solo-|pause-rewind|native-edm'
```

`--games blood` uses both ports and the same private `local/blood/` files. Their results use separate `blood/...` and `notblood/...` IDs. The older selector `--blood-port notblood` still runs NotBlood alone and accepts the previous `^blood/` filter. Tests load the loose [Blood fixtures](fixtures/blood/) independently of `notblood.pk3`. See [NotBlood verification](NOTBLOOD.md).

The default command and `ports --fast` are equivalent. Rednukem uses its untimed profiler, the Blood and PowerSlave readers use accelerated timers and the live input controls run without waiting for the wall clock. **Use `--suite dos` to test DOS compatibility in FBuild.** The positional `dos` mode runs the original executables and is reserved for explicitly requested DOS verification. Never rerun DOS to confirm a port failure.

Filter by `--issues`, `--games`, `--sets` or a case-sensitive `--match` regex on the full case ID. Add `--list` to preview. The DOS groups are `custom`, `retail`, `blood`, `sequences`, `batches` and `reported`. Use `audit --list --sets scripted` for the 45 keyboard profiles. The enhanced groups are `gameplay`, `recording` and `controls`.

Each game runs on a private Windows desktop with dummy audio and video. The runner sends no system keystrokes. Data is staged in a temporary copy, then each case gets a disposable working directory. A sequence or batch keeps one process for all its segments. An unavailable game is reported as blocked and the other games continue.

## Updating enhanced references

First identify the intended gameplay change, review the first differing interval and check the affected assertions. Rebuild the observer after source changes. Capture only the cases whose new behavior is intended. For example, after a deliberate change to NotBlood’s fast weapon switch, run the following commands from the repository root. Substitute the capture directory printed by the first command.

```powershell
python tests/demos/run.py capture --games notblood --match '/gameplay/fast-switch$' --keep
python tests/demos/update_enhanced.py capture-YYYYMMDD-HHMMSS-ffffff
python tests/demos/update_enhanced.py capture-YYYYMMDD-HHMMSS-ffffff --apply
python tests/demos/run.py --games notblood --match '/gameplay/(fast|normal)-switch$'
python tests/demos/run.py audit
```

`capture` runs each selected case twice in independent profiles. For every pass it uses the port's real `-record` writer, reopens the result in another process and checks ordinary play against the recording and replay. The two passes must agree. Direct inputs and controller polls are used to create recordings and test controls, never to drive an EDM reader.

Each captured case includes `candidate.json` and `OUTPUT.EDM`. Review lists changed fields without writing. Only `--apply` updates [enhanced/expected.json](enhanced/expected.json) and selected files under [enhanced/edm/](enhanced/edm/). It checks the complete selection, build, recipe and previous baseline, verifies each recording's layout, commands and checksum, and preserves unselected files. Include changed EDMs with their reviewed signatures.

For Rednukem, use only the generated rooms in the [gameplay recipes](enhanced/cases.py). The private capture build writes a stable case label, clears game-variable addresses and leaves the quote tables empty so the local installation supplies its own text. It rejects additional saved levels. The regular recorder checks still use the normal writer. Keep unrelated saves, raw recorder output and installed game files out of Git.

Do not refresh an unexplained difference. Normal runs never update references. The updater cannot write the DOS directory, the lock or the separate checks for recording, controls and mode transitions.

## Read a failure

Default playback uses the `ports-` report prefix. The dedicated `--blood-port notblood` selector uses `notblood-`. Each invocation creates a dated folder under `tests/demos/_work/reports/` with `results.csv` and `summary.json`. The CSV identifies each case’s suite. The summary groups status and observation counts by suite and records observer builds and fingerprints. Live runs also have `runner.log`. A failing test does not cancel the remaining cases. Exit 0 means all selected checks succeeded, 1 indicates port differences and 2 indicates a blocked or errored test, an invalid selection or a failed reference check.

FBuild compares corresponding player, actor and map fields, the random state and input schedule. The original Blood trace samples the queue before each update. Enhanced Blood checks and all eight other native games sample the resulting state after each update. A one-tick-short recording earns `length` only when the whole shared prefix agrees. A different seed alone earns `rng`. An `assertion` identifies a failed gameplay or recording condition. An `error` includes the exception and a traceback in `errors.log`. Check `state`, `schedule`, `header`, `aborted` and setup errors independently.

For enhanced gameplay, `input` flags a changed recipe, `edm` a change in the recorded bytes, `missing` a missing reference and `unstable` two captures that disagree. A malformed or modified input file fails validation before playback. A state or random-stream difference identifies the first affected block of at most 128 updates. For a detailed comparison, retain a **small** selection. Raw traces can be large.

```powershell
python tests/demos/run.py --match '^duke/custom/lean-right$' --keep
python tests/demos/inspect_demo.py duke/custom/lean-right

python tests/demos/run.py --blood-port notblood --match '^blood/blood/TEST046[.]DEM$' --keep
python tests/demos/inspect_demo.py notblood/blood/TEST046.DEM

python tests/demos/run.py --match '^blood/gameplay/last-shot$' --keep
python tests/demos/inspect_demo.py blood/gameplay/last-shot
```

The inspector shows the retained FBuild verdict and sample count. For enhanced gameplay, recording and control checks it reports the result directly. With `--keep`, each gameplay case retains `OUTPUT.EDM`. Rednukem also retains the playback copy `edemo001.edm`. Secondary traces appear under `record/`, `replay/`, `uninterrupted/`, `vanilla/`, `enhanced/` or `repeat/` when applicable. Capture keeps controller polls in `polls.bin` and queued commands in `commands.bin` for the input-driven steps. If a matching DOS trace was saved previously, it also reports the first unequal step or earlier end. Use `--ports` and `--dos` with folder names under `tests/demos/_work/reports/` to select existing reports. When both Blood traces include `player.bin`, the inspector also identifies weapon, ammo and targeting differences. It never starts a game.

The inspector uses each Rides Again recording’s original DOS trace. Run `--issues 372 --keep` to retain the ordinary vanilla and enhanced traces alongside the two vehicle EDM round trips.

## Fixture provenance

The [verified expectations](expected/) contain DOS digests, sample counts and measurements. These are the reference for playback. The recorder tests compare written data with the inputs sent to the recorder. Never replace them with output from a port.

The [Blood fixtures](fixtures/blood/) come from NotBlood validation revision `06207b1393dcc89b045f30a5546775c3f199b5e9`. TEST097 jumps at input 5,591 and ends at 8,310. TEST117 changes forward motion to −8 at inputs 5,025–5,046. These edits avoid reproducible DOS failures. The other 142 recordings and the 22 validation maps retain their original bytes. The [test INI](fixtures/blood/TEST.INI) preserves episode slots, exits and map credits. The DOS runner creates temporary 8.3 aliases. Both engines read the same maps.

Run `python tests/demos/generate.py` to recreate the authored scenarios, Blood action controls, sequences, rooms and keyboard plans in a new `tests/demos/_work/regenerated/` directory for comparison. It leaves the checked-in files alone. Imported Blood recordings, reported cases and retail demos are separate inputs.
