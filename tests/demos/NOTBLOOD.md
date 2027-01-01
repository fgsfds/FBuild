# Verifying NotBlood in FBuild

Use the [shared test setup](README.md#local-setup). Keep game data in `tests/demos/local/blood/`, use disposable profiles and run games on a private desktop or a headless display. Run demos in fast-forward only. DOS and enhanced gameplay use separate references.

## What to compare

| Check | Reference | Pass condition |
| --- | --- | --- |
| Vanilla demo playback | Stored Blood 1.21 traces | Check all 247 cases. The #508 `attract-priority` case reports `selection` on current master because explicit playback wins. Preserve the original DOS result. |
| Enhanced gameplay | [NotBlood EDMs](enhanced/edm/notblood/) and [FBuild results](enhanced/expected.json) | All 22 cases match, including weapon history, fast switching, enemy behavior, player speed and projectile collision. |
| Additional mutators, saves and network | [NotBlood 06207b139](https://github.com/clipmove/NotBlood/tree/06207b1393dcc89b045f30a5546775c3f199b5e9) | Match the pinned build with the same data and settings. |
| Other ports | Default local suite and existing save files | Preserve the default test selection, recorded outcomes and player files. |

Build the private observers once for both ports. The default run exercises both ports and writes distinct `blood/...` and `notblood/...` entries in one report. Both ports record DOS DEM and enhanced EDM files. The two EDM formats are incompatible.

```powershell
python tests/demos/build.py ports -j 4
python tests/demos/run.py --games notblood --suite dos --jobs 4
python tests/demos/run.py --games notblood --suite enhanced --jobs 4
python tests/demos/run.py --games blood --jobs 4
```

The [FBuild harness](README.md) is the only validation path. It checks the command queue, player state and random seed against the saved DOS references in vanilla mode. The [Blood fixtures](fixtures/blood/) include the DOS-compatible TEST097 and TEST117. Keep the fixtures, maps and test INI out of `notblood.pk3`.

The saved Vanilla Mode preference controls ordinary single-player gameplay. Both legacy on values use DOS mouse look, weapon selection and collision behavior. DOS DEMs force vanilla rules even with mutators enabled. Playlists exercise the legacy `VanillaMode = 2` setting. The DOS writer checks cover a single input, a shot and the 1,024-input boundary. The separate `dos-writer` probe verifies restoration immediately after closing `PROBE.DEM`.

Enhanced cases use `-playback OUTPUT.EDM` in a profile with vanilla enabled and opposing mutator settings. Verify the active settings, each command and the post-update player, actors and random state through the last input. The NotBlood writer stores a 20-byte input and per-player profiles. Last Weapon uses the high key bit. On the restart input in `refill`, the enhanced writer closes and restores the prior mode. Five additional controls run ordinary vanilla gameplay against frozen DOS results.

Use the [enhanced review procedure](README.md#updating-enhanced-references) for intentional changes. Capture verifies recording and replay against unrecorded play with the same [input recipe](enhanced/cases.py). Keep `notblood.pk3` free of fixtures.

### Differences from the original upstream build

The pinned Windows x64 build used MinGW-w64 GCC 16.2 with `make blood SDLCONFIG= LTO=0`. Its validator passed 140 demos and skipped TEST038, TEST085, TEST096 and TEST098 with these compiler settings. In separate instrumented runs, pinned NotBlood and the initial integration produced identical traces for both differences below. The same recordings accounted for two batch failures.

| Recording | First difference from the matching NBlood trace | Resolution |
| --- | --- | --- |
| TEST038 | The seed diverged at input 11,197 after a fire pod lost its target. | Use the shared vanilla lost-target check after choosing a direction. |
| TEST118 | The seed diverged at input 6,697 and recovered before the final check. | Use DOS crowded collisions in both vanilla play and demos. |

The Linux reference comparison with GCC 15.2 and link-time optimization exposed two more lost targets in recordings that the pinned validator skips. The first differing random seeds occurred at input 5,711 in TEST096 (a butcher) and 8,484 in TEST098 (a gill beast). Using the same vanilla check for these enemies restored agreement with the Windows trace for all 26,280 inputs across the two recordings.

`LAST046.DEM` extends the original recording by two inputs. After the death animation, pressing Use must clear the four remaining TNT charges at input 263 and leave the random seed unchanged at input 264. Demo playback must never restore a local save.

## Profiles and legacy saves

Keep `notblood.pk3` beside `notblood.exe` or `notblood`. Both Blood ports can read the same installation. Follow [settings and logs](../../README.md#profiles-and-saves) for the profile layout. NotBlood uses `config/notblood.cfg`, `config/notblood_cvars.cfg`, `config/notblood_autoexec.cfg` and `logs/notblood.log`. Test saves separately with a disposable `-savedir`.

The pinned port searched the active game or mod directory for saves. FBuild keeps NotBlood saves in `saves/notblood/blood/` for the base game. Custom campaigns use sibling folders keyed by the selected INI and mod directory. The save header also identifies that exact name, including any path.

| Slot | File |
| --- | --- |
| Manual, 0 through 9 | `game0000.sav` through `game0009.sav` |
| Quicksave | `game0010.sav` |
| Level start | `gameautosave0.sav` |
| Key pickup | `gameautosave1.sav` |

The top row in both menus is reserved for F6 quicksaves. F9 always loads that row, even after a manual save, a manual load or an autosave. With no quicksave, F9 opens Load Game. The separate prompt on death follows the last save or load in the current session.

Use `-savedir` to read and write directly in a chosen folder. Resolve relative paths from the launch directory. Copy only known NotBlood saves into a dedicated folder and use the same INI spelling and path. The ports share filenames, so never infer the save format from a name alone. A legacy file without a preview can still load.

## Integration checks

1. Build `notblood` alone, build all six targets together and rebuild `blood notblood` in both orders. Use [the platform flags](../../docs/development.md#build-and-smoke-test) and separate output trees. Inspect dependencies for cross-port headers. Shared sources compile once per game with different include paths and distinct object directories.
2. Test each Blood executable with only its own PK3. Repeat with both installed and a sibling PK3 in a mod directory. Launch from another folder with spaces and Unicode, try first-run `-nosetup` and check selection of same-named INIs. Check the original NotBlood dialog, Quick Start and automatic mod folder selection separately from the NBlood launcher from master. Exercise Steam manifests, Linux GOG desktop entries, mixed-case assets, Cryptic Passage, custom maps, external INIs and CDU files.
3. Compare software and OpenGL rendering, mirror mode, interpolation and controller snap settings. With enhanced play enabled, start the same map and compare position, health and random state at fixed ticks before and after saving. The reference smoke test used Quad Damage, mirror mode 3 and axis 0 snap zone 16384.
4. Start with an empty profile and press F9. Save manually, quicksave twice and trigger both autosaves. Load the manual slot. Check that F9 restores the second quicksave, then restart and check previews. Cancel and confirm deletion of the quicksave. Verify F9 opens Load Game and F6 recreates the first row without changing the other files. Load a copy of a pinned version `0x83` save with the same INI and a dedicated `-savedir`. Try an incompatible file and check its hash. Repeat with NBlood in the same folder and compare both profiles' files. Keep `-mno-ms-bitfields` specific to NotBlood on Windows to preserve the reference record layouts.
5. Test two NotBlood peers on loopback with the same map and options. The Windows smoke test connected the integrated and pinned builds and compared the simulation at tick 80. This checks initial synchronization only. NBlood uses protocol `0x215` and NotBlood uses `0x250`.
6. Exercise the [package step](../../.github/workflows/publish.yml) locally. Check the three original 7z files and the separate ZIP. Verify each of its seven required files, reject missing or empty inputs and exclude player data. Extract alone and alongside NBlood, compare existing files and start the game without development tools on PATH. Verify the runtime PK3 has no validation directory, test INI, maps or recordings.

## Source and asset review

The [upstream credits](../../source/notblood/AUTHORS.md) identify the pinned revision, archive hash, authors and embedded soundfont credits. Preserve the source notices, Build license, GPL text and the archive's internal notices. The runtime package retains the upstream art, sounds and soundfont. The source tree does not establish separate redistribution permissions for every bundled asset. Confirm those rights before public distribution. Licensed retail game files stay outside the release.
