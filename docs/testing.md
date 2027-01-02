# Local regression testing

Run commands from the repository root. See [build instructions](development.md#build-and-smoke-test) and [compatibility checks](compatibility.md).

| Change | Start with | What it proves |
| --- | --- | --- |
| Harness or fixtures | `python -m unittest discover -s tests/demos` and `python tests/demos/run.py audit` | Python behavior and reference consistency only |
| Startup, paths or settings | `python tests/demos/profiles.py` | Production Windows binaries and disposable profiles |
| Navigation, controls or saves | `python -B tests/demos/menus.py` | Instrumented Windows UI on a private desktop |
| Simulation or recording | `python tests/demos/build.py ports` then `python tests/demos/run.py --jobs 4` | Fast-forward comparison with local references |
| Issue regressions | `python tests/demos/run.py --issues 372 425 508 678 711 964 965 986 1005 1018` | Only cases explicitly tagged with these issue numbers |

Use an MSYS2 MINGW64 build environment on Windows. If the runner reports stale source or hooks, rebuild the private binaries. A blocked check tells you nothing about gameplay. Keep the original failure report when rerunning a subset.

## Rednukem issue checks

Run `python tests/demos/build.py ports` and then `python tests/demos/regressions.py` on Windows with the local Duke, Caribbean, Nuclear Winter, Redneck Rampage and Rides Again data. The [observer](../tests/demos/engine/regressions.h) checks first-person weapons in both camera views, rear alerts for five enemy types and both switch states across saves in J. Cluck’s.

For Duke 64, put a US ROM in `tests/demos/local/duke64/duke.n64`. The harness reports a skip if the file is absent. It uses OpenGL on the isolated desktop to check missile locks, the trooper death sequence, enemy totals and repeated level retries after loading a save.

## Local demo regression tests

Use [tests/demos](../tests/demos/README.md) from the repo root. **Run and validate demos locally in FBuild fast-forward mode only.** Treat the saved DOS and Gearbox World Tour expectations as verified and immutable. Skip both original executables during routine validation, including for failures. When specifically asked to author and verify new demos in DOS, establish their references there before their first FBuild run. Keep the suite out of GitHub Actions, ordinary builds and publication. The runner records differences and continues through the remaining cases.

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
| NBlood (`blood`) | 247 DOS checks, both writers, Last Weapon and explosives, final input, weapon costs, refill boundaries and E4M3 water jumps | 301 |
| NotBlood (`notblood`) | Same 247 DOS checks, both writers, fast switching, explosives, enemy and projectile settings, player speed and E4M3 water jumps | 299 |
| Witchaven I and II (`wh1`, `wh2`), TekWar (`tw`) | DOS keyboard replays for idle, wall collision, jump, crouch and opening map movement at three fixed cycle settings | 15 each |

The default run makes **2,938 checks** in the four released ports. The separate [World Tour suite](#world-tour) requires the Steam installation. Both frozen inventories are checked before any enhanced update.

- **DOS** uses original or verified DEM, DMO and VCR files plus the keyboard recordings for the experimental games. The [lock](../tests/demos/dos.lock.json) protects the inputs and [DOS observations](../tests/demos/expected/). Preserve all existing bytes and results. For new DOS coverage, verify new inputs with the original executable before testing FBuild. Append new cases separately and review their lock changes. Never change an established expectation to accommodate a port.
- **Enhanced** plays [136 stored EDMs](../tests/demos/enhanced/edm/) with vanilla disabled by the file. The [78 Rednukem recordings](../tests/demos/enhanced/edm/rednukem/) contain x64 snapshots of generated test rooms. Use [the fixture capture procedure](../tests/demos/README.md#updating-enhanced-references) to keep game text, other levels and memory addresses out of those files. The suite also runs 42 recorder checks and 138 controls. Retain direct inputs for recording, controller polling, startup and unrecorded gameplay comparisons.
- The 2,375 native DOS checks include 247 Blood checks shared between two ports, giving 2,622 live DOS comparisons. The 45 keyboard profiles remain DOS-only. They use Steam Original Witchaven 1.1a and II 2.0c and TekWar 1.1. The offline audit counts Blood once and includes the keyboard profiles, for 2,736 checks.
- Review changes to [enhanced gameplay expectations](../tests/demos/enhanced/expected.json) and their corresponding EDMs together. Use `python tests/demos/run.py capture` with filters after an intentional change. Each pass compares real recording and playback with ordinary play in separate profiles. The two passes must match. Follow the [review and apply steps](../tests/demos/README.md#updating-enhanced-references). Keep independent assertions intact and rerun both affected suites after updating.

### From a clean checkout

All demo tests live under `tests/demos/`. Use `run.py --suite dos` for FBuild validation against DOS. The positional `run.py dos` starts the original executables. Read the loose recordings in [Blood](../tests/demos/fixtures/blood/), [Rednukem and PowerSlave](../tests/demos/fixtures/cases/), [reported cases](../tests/demos/fixtures/reported/) and [sequences](../tests/demos/fixtures/sequences/). [Witchaven and TekWar](../tests/demos/fixtures/scripted/) use keyboard plans and test rooms. The [DOS expectations](../tests/demos/expected/), [scenario generators](../tests/demos/scenarios/) and [emulator source](../tests/demos/vendor/) are part of the checkout.

Use 64-bit Python 3.12 or newer on Windows or Linux. These commands need no game data. The audit compares the fixtures with their generators and DOS reference metadata. It does not run game logic.

```sh
python -m unittest discover -s tests/demos
python tests/demos/run.py audit
python tests/demos/run.py --list --games rr ra --match 'dive|door|boat'
```

### FBuild playback

Use the [local setup](../tests/demos/README.md#local-setup) for Windows x64. Read licensed game files only from `tests/demos/local/<game-id>/`. Keep that directory and `tests/demos/_work/` out of Git. The runner uses a private desktop, disposable profiles and copies of the game data to protect focus and saves.

```powershell
python tests/demos/build.py ports
python tests/demos/run.py --jobs 4
python tests/demos/run.py --suite dos --jobs 4
python tests/demos/run.py --suite enhanced --jobs 4
python tests/demos/run.py --games notblood --sets gameplay --jobs 4
python tests/demos/run.py --games rr ra --match 'dive|door|boat'
python tests/demos/run.py --games nam ww2gi vaca nwinter --jobs 4
python tests/demos/run.py --issues 425 508 678 964 965 986
python tests/demos/run.py ports --issues 1005
python tests/demos/run.py --issues 372 711 1018
python tests/demos/run.py --sets controls recording
```

- The [four additional Rednukem suites](../tests/demos/README.md#nam-wwii-gi-and-duke-expansions) include 1,024 room tests, 84 stock maps and five longer stock routes. Use `--match '/custom/(campaign|deathmatch|route)-'` to select these cases. The eleven `route-` cases across eight games include a complete run of Nuclear Winter E2L1. The two `spawn-e2l5` runs compare fire animation, ammunition and enemy activation in Redneck Rampage with and without monsters. Keep the two Duke expansions in their own folders and their shared Atomic data in `tests/demos/local/duke/`. Keep installed maps and original retail recordings out of Git.
- The default includes both Blood ports. `--games blood` selects them together. To isolate one, use `--games blood --blood-port nblood` or `--games notblood`. The shared inputs live in `tests/demos/fixtures/blood/`. Keep the validation files out of both runtime archives. Use the distinct `blood/...` and `notblood/...` IDs with `inspect_demo.py`.
- Use `--games duke --sets reported` for the six Duke recordings. `--issues 425 678 986` also includes PowerSlave's installed demo. Keep the two #678 maps in their separate folders. See [reported playback regressions](../tests/demos/README.md#reported-playback-regressions) for DOS lengths and the original failure points.
- Use `--issues` to select all checks tied to a report, including the retail PowerSlave demo. The [issue coverage notes](../tests/demos/README.md#additional-local-recording-checks) distinguish original inputs, derived controls and recording tests. Keep #678's maps isolated. The #964 DOS control covers only the complete input prefix and cannot verify the original two kills.
- Read [what the tests check](../tests/demos/README.md#what-the-tests-check) before changing the assertions. Check colored switches in solo, co-op and deathmatch. Check DMO settings and both players’ commands at the 2,520-input refill. A one-player recording also crosses the second refill. Check the actual exit, destination and subsequent spawn separately from reaching the last input. For Blood, compare the queued commands, the player profile at each segment start, and the pre-update weapon, ammunition and targeting data for DOS. In enhanced play check the resulting state after every input, including the last one. For PowerSlave, check every packet including zero-step records and multi-step turns.
- For Rides Again #372, compare both DMO slots with their own DOS traces. Vanilla play must reproduce the original slot-zero duplication. Enhanced play and EDM must consume the vehicle and match the slot-one control with identical commands. Preserve cheat mounts and unrelated sprites in both modes.
- Run `python tests/demos/run.py --match '/controls/vanilla-'` to check ordinary vanilla games across all four ports. Compare commands, goals, game state and random stream with the same DOS results as the native files. Apply normal aiming settings before the first update.
- The [FBuild controls](../tests/demos/README.md#fbuild-playback-controls) include pause and rewind, native EDM round trips at 59, 60 and 2,537 ticks with and without compression, seeds and snapshots, map transitions, startup, music and vehicle cheats. The long EDM seeks back to the latest snapshot and then to the initial state. Use `--keep` to retain the second pass as well as the first.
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

### World Tour

The [World Tour suite](../tests/demos/README.md#world-tour) checks 85 rooms against 13,714 ticks from Gearbox build 386. Its [lock](../tests/demos/worldtour.lock.json) protects both the captured Gearbox keys and results and the corresponding FBuild EDMs. Run `python tests/demos/worldtour.py --audit` without game data. Never update the locked files after a port change.

After changing Rednukem gameplay, run `python tests/demos/worldtour.py` with Steam World Tour installed and the observer built. The runner compares a normal vanilla game driven by the original keys and a frozen EDM started with vanilla disabled in the profile. Both must use Gearbox rules. Enhanced play can change independently. Disposable recordings verify both modes with the opposite playback preference. The suite also checks game discovery, resource isolation, all eight map starts, skill selection speech, exit routing and the return to the main menu.

Use `python tests/demos/worldtour.py --compare-gearbox` to repeat the [Gearbox comparison](../tests/demos/README.md#gearbox-comparison) with Steam build 386. Gearbox runs on a private desktop in a noninteractive window station to keep focus and mouse capture separate from the user’s desktop. The harness reports direct demo loading separately from gameplay measured through the translated key stream. Only repeat this live retail comparison when specifically requested. It writes its own report without updating either reference set.


### Historical fast-forward results

These figures describe earlier snapshots. Re-run the relevant cases before making a claim about the current branch.

The Windows x64 fast-forward runs on `95456bf25` with the updated local harness covered **2,926 checks** and **7,538,127 observations**. All **304 enhanced checks passed**. The 136 EDM gameplay cases matched 31,567 updates. The 42 recorder checks and 126 controls passed, including 29 ordinary vanilla controls covering 8,964 updates.

The DOS suite matched **2,620 of 2,622** cases across 7,354,384 observations. Both Blood ports reported `selection` on [#508](../tests/demos/README.md#additional-local-recording-checks). With both files present, FBuild played the requested 262-input demo and DOS chose the 823-input attract demo. Both ports matched the requested demo's own DOS trace. There were no simulation or random number differences. The two selection differences still produce exit 1.

The standard Windows x64 Rednukem build also played all 78 stored EDMs to their expected lengths, totaling 14,387 updates. Windows and Ubuntu each passed 113 unit tests. The Windows audit with installed data and the Ubuntu data-free audit each checked 2,724 entries, including 45 DOS-only keyboard profiles. The expanded set of 56 profile startup checks passed across the four uninstrumented Windows builds after integrating `730b6ef6d`.

The initial NAM, WWII GI, Caribbean and Nuclear Winter runs matched 974 of 997 checks. The 23 repeatable differences were eight in NAM, 14 in WWII GI and one on Nuclear Winter E2L7. All 242 Caribbean checks passed before and after the fixes.

Before the demo fixes, the Windows x64 `LTO=0` build recorded 350 matches, 670 length-only differences, 51 other state differences, nine RNG-only differences, 26 aborted playbacks and three recorder assertion failures across 1,109 checks. This historical run covered Duke, Redneck Rampage, Rides Again, PowerSlave and Blood. It includes repeat playbacks in sequences and batches. Compare current runs with the saved DOS data.
