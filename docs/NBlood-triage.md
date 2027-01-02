# NBlood issue triage

Reviewed 1 January 2027 against local FBuild `b880c98f5`. The [NBlood issue list](https://github.com/NBlood/NBlood/issues?q=is%3Aissue+is%3Aopen) has 123 open reports and [historical NRedneck](https://github.com/nukeykt/NRedneck/issues?q=is%3Aissue+is%3Aopen) has 11. The previous inventory matched both sets by number, with no additions or removals. Each report appears once below. # means NBlood and N means NRedneck. Pull requests are excluded.

## Fork coverage

Strikethrough marks a resolution in the fork. Only **Passed** means the targeted simulation or recorder check ran on this revision. **Source** means the implementation is present in the current tree. It does not certify a platform, visual result or full playthrough. Existing support, partial fixes and unresolved reports remain visible.

| Evidence | Reports | Meaning |
| --- | ---: | --- |
| Passed | 12 | Current issue-specific regression evidence |
| Source | 23 | Implemented, checked by source inspection |
| Existing | 3 | Already available before the fork |
| Partial | 6 | Some aspects remain open or differ intentionally |
| Retest | 2 | Needs visual confirmation or a reproducible example |
| Open | 88 | No verified resolution |

### What changed

- Reviewed the 30 previous fixes. #711 now records deliberate silent attract playback and #1023 still needs timing measurements. #372 applies only to enhanced play. #964 protects new recordings. The original incomplete file remains incomplete.
- #508 now honors the requested demo. #798 has mouse navigation and N11 has build and data instructions. #530 and #973 use `-path` after the command-line cleanup. Quicksaves appear only in Load. #1017 remains independent of quicksave isolation.
- The original review included 114 unit tests, 2,724 offline checks, 56 profile checks and menu runs for all four released ports. The 59 issue checks made 124,003 observations. All 37 enhanced checks passed. Of 22 DOS comparisons, 20 passed and two selected a different file. Both Blood ports played the requested 262 inputs instead of the 823-input attract demo and matched the requested trace. No DOS reruns.
- The #1005 follow-up adds 12 E4M3 controls across both Blood ports. Run `python tests/demos/run.py ports --issues 1005`. All 720 frames passed the movement checks on Windows x64. The offline audit now covers 2,736 checks.
- Rednukem follow-up checks for #361, #467, #675, N10 and N16 use the [private observer](testing.md#rednukem-issue-checks).
- For priorities and validation limits see the [project review](review.md). Reproduce the exact [local checks](testing.md) before promoting source-only findings. To refresh this inventory, search each repository for open issues excluding PRs, compare IDs by repository, read changed reports, then recompute topic and impact counts.

## Severity and effort

| Reported impact | ▰▱▱ Easy | ▰▰▱ Moderate | ▰▰▰ Hard | Total |
|---|---:|---:|---:|---:|
| 🔴 Critical — saves or progress at risk | 0 | 1 | 1 | 2 |
| 🟠 High — crash, hang, startup or progression blocker | 4 | 7 | 6 | 17 |
| 🟡 Medium — broken behavior or compatibility | 11 | 24 | 19 | 54 |
| 🔵 Low — cosmetic or minor inconvenience | 5 | 5 | 6 | 16 |
| 💡 Support or enhancement | 13 | 23 | 9 | 45 |
| **Total** | **33** | **60** | **41** | **134** |

Easy means a localized change or answer. Moderate usually involves several paths, specific assets or platform testing. Hard indicates uncertain reproduction, engine-wide behavior, timing or substantial new functionality. Mixed reports are ranked by the principal problem.

## Topic index

| Topic | Reports | Passed | Source | Existing | Remaining |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Save integrity and campaign progression](#save-integrity-and-campaign-progression-7) | 7 | 1 | 3 | 0 | 3 |
| [Route 66 installation, maps and art](#route-66-installation-maps-and-art-7) | 7 | 0 | 6 | 0 | 1 |
| [Redneck music and intro playback](#redneck-music-and-intro-playback-6) | 6 | 0 | 3 | 1 | 2 |
| [Game discovery, add-ons and paths](#game-discovery-add-ons-and-paths-10) | 10 | 0 | 4 | 1 | 5 |
| [Crashes, hangs and performance](#crashes-hangs-and-performance-6) | 6 | 0 | 0 | 0 | 6 |
| [Demo recording and synchronization](#demo-recording-and-synchronization-8) | 8 | 6 | 0 | 0 | 2 |
| [Network play and command-line options](#network-play-and-command-line-options-6) | 6 | 0 | 0 | 0 | 6 |
| [MIDI, sound devices and replacements](#midi-sound-devices-and-replacements-10) | 10 | 0 | 0 | 0 | 10 |
| [Blood media, cutscenes and game assets](#blood-media-cutscenes-and-game-assets-5) | 5 | 0 | 0 | 0 | 5 |
| [Input, controllers and window focus](#input-controllers-and-window-focus-8) | 8 | 1 | 2 | 0 | 5 |
| [Skill, menus and gameplay options](#skill-menus-and-gameplay-options-9) | 9 | 2 | 3 | 1 | 3 |
| [Actors, vehicles and moving sectors](#actors-vehicles-and-moving-sectors-9) | 9 | 2 | 0 | 0 | 7 |
| [Nut House ceiling](#nut-house-ceiling-3) | 3 | 0 | 0 | 0 | 3 |
| [Rendering, models and textures](#rendering-models-and-textures-13) | 13 | 0 | 1 | 0 | 12 |
| [HUD, text and interface scaling](#hud-text-and-interface-scaling-12) | 12 | 0 | 0 | 0 | 12 |
| [Resolution, aspect ratio and widescreen](#resolution-aspect-ratio-and-widescreen-5) | 5 | 0 | 0 | 0 | 5 |
| [Builds, packaging and platform support](#builds-packaging-and-platform-support-7) | 7 | 0 | 0 | 0 | 7 |
| [Diagnostics and documentation](#diagnostics-and-documentation-3) | 3 | 0 | 1 | 0 | 2 |

## Grouped inventory

The matrix and topic counts include fixed reports because they remain open upstream. Within each topic, higher-impact bugs come first, followed by support and feature requests.

### Save integrity and campaign progression (7)

Reproduce #1017 from a clean E2M1 start. Separate slot selection from campaign state. For a full Witchaven retest, kill Illwhyrin on difficulty four, collect the pentagram and enter the final exit.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| ~~[#985](https://github.com/NBlood/NBlood/issues/985) Quick Save saves in another slot~~ | 🔴 Critical | ▰▰▱ Moderate | **Source** · Blood QuickSaveGame writes kQuickSaveSlot. SaveList excludes quick and auto slots from Save and puts them before manual slots in Load. F9 targets the quick slot. |
| [#1017](https://github.com/NBlood/NBlood/issues/1017) \[Blood\] Save file corruption | 🔴 Critical | ▰▰▰ Hard | Open |
| ~~[#984](https://github.com/NBlood/NBlood/issues/984) \[BUG\] fopen crashes the game when `$HOME/.config/notblood/{ModDir}` is not present~~ | 🟠 High | ▰▱▱ Easy | **Source** · The current profile and campaign save paths create directories. buildvfs_add_moddir also creates a missing relative profile mod folder. Retest Death Wish on Linux. |
| ~~[#888](https://github.com/NBlood/NBlood/issues/888) \[Witchaven\] Softlock on hardest difficulty when killing Illwhyrin~~ | 🟠 High | ▰▱▱ Easy | **Source** · Witchaven animation.cpp exempts JUDYDEAD from difficulty-four resurrection. The existing death and pentagram path remains reachable. Full playthrough pending. |
| [#264](https://github.com/NBlood/NBlood/issues/264) PCExhumed: Transition from level 20's cinematic intro to the map is broken | 🟠 High | ▰▰▱ Moderate | Open |
| ~~[#1005](https://github.com/NBlood/NBlood/issues/1005) It is impossible to jump from deep water to shallow water.~~ | 🟠 High | ▰▰▰ Hard | **Passed** · NBlood and NotBlood retain steering while rising from deep water in enhanced mode. Vanilla still needs momentum. The E4M3 tests cover the ledge, a running approach and a vertical jump. |
| [#288](https://github.com/NBlood/NBlood/issues/288) Redneck Rampage Rides Again freezes sometimes after finishing a level | 🟠 High | ▰▰▰ Hard | **Partial** · Preload clock waits were removed and unknown refresh rates have a fallback. Earlier scripted transitions passed, but the intermittent Linux freeze was never isolated. |

### Route 66 installation, maps and art (7)

Check the gator sprite in Carnival and play both episode endings. #974 and N6 may have the same cause.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| ~~[#867](https://github.com/NBlood/NBlood/issues/867) Redneck Rampage Route 66 crashes due to backslashes in USER66.CON on Linux~~ | 🟠 High | ▰▱▱ Easy | **Source** · Route 66 map lookup uses normalized separators and the Unix component-wise case fallback in build/src/vfs.cpp. Earlier WSL runs started all 14 maps. No new Linux run. |
| ~~[#975](https://github.com/NBlood/NBlood/issues/975) Redneck Rampage: Path issues in `USER66.CON` on Linux~~ | 🟠 High | ▰▰▱ Moderate | **Source** · Route 66 map lookup uses normalized separators and the Unix component-wise case fallback in build/src/vfs.cpp. Earlier WSL runs started all 14 maps. No new Linux run. |
| ~~[#970](https://github.com/NBlood/NBlood/issues/970) \[Redneck Rampage\]\[Original Behaviour+Bug\] Music continues to play during cutscenes and Route 66 VOC files crash Rednukem~~ | 🟠 High | ▰▰▱ Moderate | **Source** · RR screens.cpp stops the radio for ending dialogue and audiolib formats.cpp handles empty VOC data. Previous silent fixtures passed. Retest both actual endings. |
| ~~[#956](https://github.com/NBlood/NBlood/issues/956) \[Rednukem\] Redneck Route 66 loads main game demos~~ | 🟡 Medium | ▰▱▱ Easy | **Source** · RR demo.cpp skips automatic playback for RR66 and still permits the first explicit demo. |
| ~~[#974](https://github.com/NBlood/NBlood/issues/974) Redneck Rampage: Route 66 ART files not recognized~~ | 🟡 Medium | ▰▰▱ Moderate | **Source** · G_LoadRoute66Art imports both TILESA66.ART and TILESB66.ART after base art. See N6 for the separate visual check. |
| [N6](https://github.com/nukeykt/NRedneck/issues/6) route66 gator tiles | 🟡 Medium | ▰▰▱ Moderate | **Retest** · The overlay is present. Inspect the gator in Carnival E1L2 with original data before closing. |
| ~~[#631](https://github.com/NBlood/NBlood/issues/631) How to Run the Route 66 Expansion Pack in Red Nukem?~~ | 💡 Support / feature | ▰▱▱ Easy | **Source** · ScanRoute66 recognizes original data, and G_LoadGrpDependencyChain loads its base. Select Route 66 in Rednukem without renaming files. See [resource loading](resources.md#rednukem). |

### Redneck music and intro playback (6)

Compare cold load, an already playing radio, manual selection during attract playback and actual track changes separately. Test the ending mix with speakers.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| ~~[#825](https://github.com/NBlood/NBlood/issues/825) Redneck Rampage: -nologo not working~~ | 🟡 Medium | ▰▱▱ Easy | **Source** · Rednukem parses -nologo and checks g_noLogo at startup, including the Rides Again intro. Use the current option spelling. |
| [#711](https://github.com/NBlood/NBlood/issues/711) \[Rednukem - Redneck Rampage\] Music does not start playing during demos or after loading a saved game | 🟡 Medium | ▰▰▱ Moderate | **Partial** · Both new episode checks and silent attract passed. S_EnsureRRMusic runs after loading. The request for automatic demo music conflicts with the verified DOS behavior. Keep attract silent. |
| [#1023](https://github.com/NBlood/NBlood/issues/1023) \[Redneck Rampage\] Issues with music playback | 🟡 Medium | ▰▰▱ Moderate | **Partial** · S_EnsureRRMusic runs on load and player entry. Manual radio playback and bounded read-ahead remain. The prefetch can fall back to synchronous loading. The current tests do not measure FLAC transition stalls or all four reported paths. |
| ~~[#1020](https://github.com/NBlood/NBlood/issues/1020) Help rednukem redneck rampage music~~ | 💡 Support / feature | ▰▱▱ Easy | **Source** · S_PlayDiscMusic selects REDNECK.gog or RRRAGAIN.gog for the active game, with replacement tracks taking precedence. Separate loose replacements by game. |
| ~~[N13](https://github.com/nukeykt/NRedneck/issues/13) Add music/soundtrack support~~ | 💡 Support / feature | ▰▰▱ Moderate | **Source** · S_PlayDiscMusic selects REDNECK.gog or RRRAGAIN.gog for the active game, with replacement tracks taking precedence. Separate loose replacements by game. |
| [N8](https://github.com/nukeykt/NRedneck/issues/8) Interplay MVE support | 💡 Support / feature | ▰▰▰ Hard | **Existing** · Rides Again invokes the MVE decoder for REDINT.MVE when intros are enabled. |

### Game discovery, add-ons and paths (10)

Test command-line paths separately from launcher discovery. #1003 and #951 both request Deer Huntin’ support. Finding a directory does not establish gameplay compatibility.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| ~~[#686](https://github.com/NBlood/NBlood/issues/686) \[Rednukem\] Addons folder preventing game from launching~~ | 🟠 High | ▰▰▱ Moderate | **Source** · Rednukem uses a stack buffer for the saved working directory. An active mod with command ZIPs started in the [collision checks](resources.md#observed-collision-results). Prior Windows checks covered an empty directory and a ZIP with a custom CON. Retest with -game_dir and -grp. |
| ~~[#973](https://github.com/NBlood/NBlood/issues/973) \[Linux\]\[Blood\] Launch argument problem with NBlood~~ | 🟡 Medium | ▰▱▱ Easy | **Source** · The shared Blood parser consumes /absolute paths as option arguments. The current command is -path "/home/user/Blood Files". The old -j alias was retired. |
| ~~[#958](https://github.com/NBlood/NBlood/issues/958) NBlood: CDUD_WARN when -game_dir uses absolute path~~ | 🟡 Medium | ▰▰▱ Moderate | **Source** · The active absolute mod root and explicit INI parent participate in lookup. The prior Eviction 1.5.2 check loaded SEVICT and CDU resources. Repeat on the current binaries. |
| ~~[#695](https://github.com/NBlood/NBlood/issues/695) Rednukem - Duke Nukem 64 support on linux~~ | 🟡 Medium | ▰▰▱ Moderate | **Source** · ProcessDN64Groups scans .n64, .z64 and .v64. The dependency loader calls RT_InitGRP with OpenGL and reports unsupported builds. The earlier Linux test used WSL. |
| [#768](https://github.com/NBlood/NBlood/issues/768) Shareware/Demos not working | 🟡 Medium | ▰▰▱ Moderate | Open |
| [#530](https://github.com/NBlood/NBlood/issues/530) Ability to manually choose game directories? | 💡 Support / feature | ▰▰▱ Moderate | **Existing** · Repeat -path to add search roots. Use -game_dir for an active mod with archive scanning. No graphical multi-directory picker. |
| [#706](https://github.com/NBlood/NBlood/issues/706) \[Blood\] Integrate Cryptic Passage into episode menu | 💡 Support / feature | ▰▰▱ Moderate | Open |
| [#661](https://github.com/NBlood/NBlood/issues/661) \[Rednukem\] World Tour support | 💡 Support / feature | ▰▰▰ Hard | **Partial** · [Native and Atomic profiles](compatibility.md#world-tour), Episode 5 startup and [85 frozen vanilla comparisons](../tests/demos/README.md#world-tour) against Gearbox implemented. Continuous campaign completion and full audiovisual parity remain unverified. |
| [#1003](https://github.com/NBlood/NBlood/issues/1003) Redneck Deer Huntin' is now available on GOG - Will Rednukem add support? | 💡 Support / feature | ▰▰▰ Hard | Open |
| [#951](https://github.com/NBlood/NBlood/issues/951) Redneck Deer Huntin' Fix | 💡 Support / feature | ▰▰▰ Hard | Open |

### Crashes, hangs and performance (6)

Capture independent traces for the Blood ceiling hang, Duke64 multiplayer crash and Exhumed rat sequence. Compare the OpenGL startup and Polymer map crashes before grouping them further.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| [#606](https://github.com/NBlood/NBlood/issues/606) RedNukem Duke64 NetPlayer crash on frag | 🟠 High | ▰▰▱ Moderate | Open |
| [#378](https://github.com/NBlood/NBlood/issues/378) \[Blood\] Cultist pushed through ceiling causes hang | 🟠 High | ▰▰▰ Hard | Open |
| [#1009](https://github.com/NBlood/NBlood/issues/1009) Opengl problem | 🟠 High | ▰▰▰ Hard | Open |
| [#672](https://github.com/NBlood/NBlood/issues/672) Duke3d: E4L7 and E2L10 random Polymer crashes since 20220123-12971 | 🟠 High | ▰▰▰ Hard | Open |
| [#710](https://github.com/NBlood/NBlood/issues/710) \[Exhumed\] Potential OOB with sequence for rat. | 🟡 Medium | ▰▰▱ Moderate | Open |
| [#997](https://github.com/NBlood/NBlood/issues/997) NBlood CPU usage is higher when in idle | 🟡 Medium | ▰▰▰ Hard | Open |

### Demo recording and synchronization (8)

Run the [issue checks](testing.md) against the saved references. The table records the six Atomic demos in this run and historical first differences before the fix.

#### What the recordings show

All six Duke3D Atomic 1.5 recordings now reach the DOS endpoint. The earlier differences below are retained for regression testing.

| Report and level | Matching ticks | First random difference before fix | First gameplay or length difference before fix |
|---|---:|---:|---|
| #986 E1L4 | 27,083 | 4,449 | Y position at 4,767 |
| #986 E3L9 | 3,162 | 987 | Health at 1,110 |
| #986 E4L3 | 18,245 | 6,381 | Health at 6,383 |
| #986 E4L10 | 22,659 | 10,514 | Health at 10,530 |
| #678 E2L3 | 14,580 | 397 | X and Y position at 445 |
| #678 E2L2 | 8,484 | None | One tick short after an identical prefix. |

- **Blood playback** forces vanilla rules for DOS files and enhanced rules for EDM. The two selection differences concern which file starts before simulation.
- **Blood #964** declared 592 commands. The old writer encoded 137 bits per command but saved only 136. Only 587 complete commands and 93 bits remain. The fixed codec round-tripped the 587 commands and a full 1,024-command block. The DOS control leaves both zombies alive, so it cannot confirm the two kills in the report.
- **PowerSlave #425** uses the DOS grenade rule in vanilla mode. Keep the enhanced behavior separate.

#### Issue status

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| ~~[#965](https://github.com/NBlood/NBlood/issues/965) PCExhumed: can't look around when recording demos~~ | 🟡 Medium | ▰▰▱ Moderate | **Passed** · PowerSlave turn playback and recording passed, including between-tick, catch-up and mixed inputs. No physical mouse or Polymer session was run. |
| ~~[#986](https://github.com/NBlood/NBlood/issues/986) Atomic demo desync~~ | 🟡 Medium | ▰▰▰ Hard | **Passed** · All four supplied Atomic demos reached the expected final state and length. See tick counts above. |
| ~~[#678](https://github.com/NBlood/NBlood/issues/678) \[Rednukem\] Atomic demos out of sync~~ | 🟡 Medium | ▰▰▰ Hard | **Passed** · Both supplied Final Confrontation recordings passed, including the last E2L2 input. |
| [#371](https://github.com/NBlood/NBlood/issues/371) \[Duke3D\] Demo of E1L1 causes desync on playback | 🟡 Medium | ▰▰▰ Hard | **Open** · The E1L1 recording was unavailable at the previous check. Other Atomic demos cannot establish this result. |
| ~~[#964](https://github.com/NBlood/NBlood/issues/964) Recorded blood demos are desynced~~ | 🟡 Medium | ▰▰▰ Hard | **Passed** · New NBlood native recordings passed the size, mixed-format and block-boundary checks. Both ports matched the original 587 complete inputs. The damaged tail is unrecoverable. |
| ~~[#508](https://github.com/NBlood/NBlood/issues/508) NBlood: Demo issues~~ | 🟡 Medium | ▰▰▰ Hard | **Passed** · Automatic naming and occupied slots passed in NBlood. Both ports honored explicit playback with an attract demo present. The two DOS selection differences are intentional and still return exit 1. |
| ~~[#425](https://github.com/NBlood/NBlood/issues/425) PCExhumed: demo.vcr desync~~ | 🟡 Medium | ▰▰▰ Hard | **Passed** · PowerSlave retail demo matched all 4,302 ticks including the grenade RNG sequence. |
| [#929](https://github.com/NBlood/NBlood/issues/929) \[Blood\] Network Demo Support | 💡 Support / feature | ▰▰▰ Hard | Open |

### Network play and command-line options (6)

Verify map selection and mismatch handling with two peers. Check fake multiplayer, player names and RTS separately.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| [#701](https://github.com/NBlood/NBlood/issues/701) NBlood: -map cmd-line arg ignored on Multiplayer games | 🟡 Medium | ▰▱▱ Easy | Open |
| [#826](https://github.com/NBlood/NBlood/issues/826) Redneck Rampage: -name not working | 🟡 Medium | ▰▱▱ Easy | Open |
| [#828](https://github.com/NBlood/NBlood/issues/828) Redneck Rampage: Fake multiplayer not working | 🟡 Medium | ▰▰▱ Moderate | Open |
| [#827](https://github.com/NBlood/NBlood/issues/827) Redneck Rampage: RTS files not working | 🟡 Medium | ▰▰▱ Moderate | Open |
| [#215](https://github.com/NBlood/NBlood/issues/215) Detect map mismatch | 💡 Support / feature | ▰▰▱ Moderate | Open |
| [#531](https://github.com/NBlood/NBlood/issues/531) Multiplayer for Rednukem and/or PCExhumed? | 💡 Support / feature | ▰▰▰ Hard | Open |

### MIDI, sound devices and replacements (10)

Compare the Linux MIDI backends in #1007 and #532. Check #660 and #420 on the same Pi before attributing them to one audio driver.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| [#1007](https://github.com/NBlood/NBlood/issues/1007) \[LINUX\] RedNukem - Unable to select ALSA MIDI | 🟡 Medium | ▰▰▱ Moderate | Open |
| [#532](https://github.com/NBlood/NBlood/issues/532) MIDI device missing under Linux? | 🟡 Medium | ▰▰▱ Moderate | Open |
| [#603](https://github.com/NBlood/NBlood/issues/603) \[NBlood\] Skipping midi music | 🟡 Medium | ▰▰▱ Moderate | Open |
| [#962](https://github.com/NBlood/NBlood/issues/962) Duke Nukem 64 static noise on big-endian | 🟡 Medium | ▰▰▱ Moderate | Open |
| [#660](https://github.com/NBlood/NBlood/issues/660) Raspberry Pi 4 sound issue | 🟡 Medium | ▰▰▱ Moderate | Open |
| [#420](https://github.com/NBlood/NBlood/issues/420) Rednukem: No music on RPi4? | 🟡 Medium | ▰▰▱ Moderate | Open |
| [#662](https://github.com/NBlood/NBlood/issues/662) \[Rednukem\] Duke64: duke64.def and music replacements | 🟡 Medium | ▰▰▱ Moderate | Open |
| [#1010](https://github.com/NBlood/NBlood/issues/1010) \[Rednukem\] Menu option to specify the EMIDI instrument set | 💡 Support / feature | ▰▰▱ Moderate | Open |
| [#901](https://github.com/NBlood/NBlood/issues/901) \[Feature Request\] add EVENT_SOUND processing to Rednukem | 💡 Support / feature | ▰▰▱ Moderate | Open |
| [#664](https://github.com/NBlood/NBlood/issues/664) \[NBlood\] Make rffdefineid recognize sounds | 💡 Support / feature | ▰▰▱ Moderate | Open |

### Blood media, cutscenes and game assets (5)

#967 and #348 share an OGV requirement. #34 also needs Blood data and video access. The Redneck disc reader is specific to those games.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| [#630](https://github.com/NBlood/NBlood/issues/630) Cutscenes not showing: Nblood/Linux Mint 20.3 Cinnamon/Steam One Unit Whole Blood Data | 🟡 Medium | ▰▰▱ Moderate | Open |
| [#999](https://github.com/NBlood/NBlood/issues/999) Support for unused sprites, restored in FS/RS assets | 💡 Support / feature | ▰▰▱ Moderate | Open |
| [#34](https://github.com/NBlood/NBlood/issues/34) Read additional files directly from cue/bin image \[GOG\] | 💡 Support / feature | ▰▰▰ Hard | Open |
| [#967](https://github.com/NBlood/NBlood/issues/967) Refreshed Supply Cutscene Support | 💡 Support / feature | ▰▰▰ Hard | Open |
| [#348](https://github.com/NBlood/NBlood/issues/348) Blood:  (Feature) Cutscenes option not available for cooperative mode and ogv videos not supported. | 💡 Support / feature | ▰▰▰ Hard | Open |

### Input, controllers and window focus (8)

Check keyboard, mouse and controller input separately. For #1021 verify the selected preview and confirmation, then cancel with Esc before testing deletion on a disposable save.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| [#321](https://github.com/NBlood/NBlood/issues/321) macOS: Regression - "Borderless" windowed mode breaks keyboard input | 🟠 High | ▰▰▰ Hard | Open |
| ~~[#1018](https://github.com/NBlood/NBlood/issues/1018) \[Rednukem\] Alt Weapon and Last Used Weapon keys do nothing~~ | 🟡 Medium | ▰▱▱ Easy | **Passed** · Duke shortcut controls passed after pickup and with empty weapons for both alternate and last weapon. Other games sharing this code still need their own variant checks. |
| [#982](https://github.com/NBlood/NBlood/issues/982) "turnaround" gamepad key does not work in Rednukem; possible support for D-input? | 🟡 Medium | ▰▱▱ Easy | Open |
| ~~[#677](https://github.com/NBlood/NBlood/issues/677) Duke64: Alternate Ammunition only accessible via keyboard~~ | 🟡 Medium | ▰▱▱ Easy | **Source** · P_NextWeapon handles Duke 64 alternate ammunition. reality_sbar.cpp uses the same function in both directions for both preview positions. Earlier USA ROM test only. |
| [#912](https://github.com/NBlood/NBlood/issues/912) \[Blood\] Keyboard layout changes when game is running | 🟡 Medium | ▰▰▱ Moderate | Open |
| [#724](https://github.com/NBlood/NBlood/issues/724) \[wayland\] The game window appears only after the game splash screen ends | 🟡 Medium | ▰▰▰ Hard | Open |
| ~~[#798](https://github.com/NBlood/NBlood/issues/798) \[PCExhumed\] Mouse in menus~~ | 💡 Support / feature | ▰▰▱ Moderate | **Source** · PCExhumed menu.cpp maps pointer position, clicks, wheel, right-click and middle-click into menu navigation. Test hit areas at multiple aspect ratios. |
| [#1021](https://github.com/NBlood/NBlood/issues/1021) Small feature suggestions | 💡 Support / feature | ▰▰▱ Moderate | **Partial** · Save previews and confirmed deletion are implemented. The request also covers control selection and randomized MIDI/CD playback. No evidence for the full set. |

### Skill, menus and gameplay options (9)

Compare the first and last skills in each Redneck game. Distinguish displayed labels from difficulty values and game rules.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| ~~[#379](https://github.com/NBlood/NBlood/issues/379) Difficulty selection is wrong for Redneck Rampage.~~ | 🟠 High | ▰▱▱ Easy | **Source** · RR skill values remain one-based and Rides Again zero-based. Save display converts the stored value in menus.cpp. The correction is to the label, not a change in difficulty. |
| ~~[#265](https://github.com/NBlood/NBlood/issues/265) Rednukem: Pissin' Contest is visible in the episode select menu~~ | 🟡 Medium | ▰▱▱ Easy | **Source** · The single-player list filters EF_HIDEFROMSP and stock PISSIN’ CONTEST at volume index 2. Network episode construction remains separate. |
| [#467](https://github.com/NBlood/NBlood/issues/467) Rednukem (Duke Nukem 64): Auto-Aim With Heat-Seeking Missiles | 🟡 Medium | ▰▰▱ Moderate | **Existing** · Commit `75733a7b9` forces heat-seeker targeting. The US ROM acquired a target at all five settings. With auto-aim off, a deflected heat-seeker turned toward its target and a normal rocket stayed unlocked. |
| ~~[#675](https://github.com/NBlood/NBlood/issues/675) \[Rednukem/D64\] Pistol starts, Trooper fake deaths, kill counter~~ | 🟡 Medium | ▰▰▰ Hard | **Passed** · Single-player retries restore the entry inventory and health, including after loading a save containing the entry inventory. The HUD uses the results screen’s living-enemy count (54 at the start of ROM level index 3, previously 57). The US ROM’s suffering trooper already became a non-blocking corpse with respawns off. |
| ~~[#748](https://github.com/NBlood/NBlood/issues/748) \[Rednukem\] wrong prev best time~~ | 🔵 Low | ▰▱▱ Easy | **Source** · Rednukem savegame.cpp refreshes ud.playerbest via CONFIG_GetMapBestTime with the loaded map identity. Recheck a new map and a saved record. |
| [#829](https://github.com/NBlood/NBlood/issues/829) Redneck Rampage: references to Duke Nukem | 🔵 Low | ▰▱▱ Easy | Open |
| [#933](https://github.com/NBlood/NBlood/issues/933) \[REQUEST\] add autoswitch weapon option toggle on/off | 💡 Support / feature | ▰▱▱ Easy | Open |
| [#719](https://github.com/NBlood/NBlood/issues/719) \[Rednukem suggestion\] Disabled autoaim without perfect accuracy | 💡 Support / feature | ▰▱▱ Easy | Open |
| ~~[#361](https://github.com/NBlood/NBlood/issues/361) RR: Add toggle for first-person weapon display while in 3rd person view~~ | 💡 Support / feature | ▰▱▱ Easy | **Passed** · Both Redneck games hide the weapon automatically in third person and restore it on returning to first person. No toggle. |

### Actors, vehicles and moving sectors (9)

Test each bike issue separately. Compare transformations in #981 and #674 while keeping Blood portals distinct from Rednukem sprites.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| [#458](https://github.com/NBlood/NBlood/issues/458) \[RRRA\] Can't pick up motorcycle gun ammo | 🟡 Medium | ▰▱▱ Easy | **Open** · Earlier Windows test on E1L2 gained 50 rounds while mounted. No reproducer for the reported failure. Keep separate from the slot-zero vehicle bug. |
| ~~[#372](https://github.com/NBlood/NBlood/issues/372) Rednukem: duplicating bikes in Rides Again~~ | 🟡 Medium | ▰▰▱ Moderate | **Passed** · Bike and boat cases passed in slots zero and one. Enhanced play and EDM consume slot zero. Vanilla and DOS recordings intentionally reproduce duplication. |
| [N16](https://github.com/nukeykt/NRedneck/issues/16) RRRA's enemies shrink when spotted from behind | 🟡 Medium | ▰▰▱ Moderate | **Retest** · No shrink reproduced in 80 ticks after a rear noise alert for BIKER, BIKERB, BIKERBV2, CHEER or CHEERB. In a second probe across both campaigns, all 59 awakened enemies kept their size and collision flags. A save showing the symptom would help isolate it. |
| ~~[N10](https://github.com/nukeykt/NRedneck/issues/10) The chicken spawners don't work on J.CLUCK'S~~ | 🟡 Medium | ▰▰▱ Moderate | **Passed** · Fresh E2L3 already spawned chickens. Loading a save could leave the plant in the wrong state. Restore it from the saved switch and check tile 285 with the plant on and off. |
| [#981](https://github.com/NBlood/NBlood/issues/981) \[REQUEST\] Fix rotate marked sector transition bug | 🟡 Medium | ▰▰▰ Hard | Open |
| [#674](https://github.com/NBlood/NBlood/issues/674) \[Rednukem\] Sprites in rotating sectors | 🟡 Medium | ▰▰▰ Hard | Open |
| [N15](https://github.com/nukeykt/NRedneck/issues/15) RRRA enemies gibs freeze mid-air | 🔵 Low | ▰▰▱ Moderate | Open |
| [#198](https://github.com/NBlood/NBlood/issues/198) Shells are floating above elevators | 🔵 Low | ▰▰▱ Moderate | Open |
| [#934](https://github.com/NBlood/NBlood/issues/934) \[REQUEST\] add unlocked FPS vigilance cameras | 💡 Support / feature | ▰▰▱ Moderate | Open |

### Nut House ceiling (3)

Likely duplicate reports. Capture the same E2L2 viewpoint in classic and hardware renderers before consolidating.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| [#1025](https://github.com/NBlood/NBlood/issues/1025) \[Redneck Rampage\] Graphic bug in Episode 2, Level 2: Nut House | 🔵 Low | ▰▰▰ Hard | Open |
| [N17](https://github.com/nukeykt/NRedneck/issues/17) Ceiling displays hall of mirrors in E2L2 | 🔵 Low | ▰▰▰ Hard | Open |
| [N9](https://github.com/nukeykt/NRedneck/issues/9) Nut House ceiling HOM | 🔵 Low | ▰▰▰ Hard | Open |

### Rendering, models and textures (13)

Compare #382 and #364 with matching voxel orientation. Keep texture filtering, fullbright sprites and renderer-specific failures separate.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| [#938](https://github.com/NBlood/NBlood/issues/938) Rednukem: Polymer render issue | 🟡 Medium | ▰▰▰ Hard | Open |
| ~~[#920](https://github.com/NBlood/NBlood/issues/920) Rednukem: problem displaying fullbright sprites~~ | 🟡 Medium | ▰▰▰ Hard | **Source** · RR game.cpp applies full brightness to both Billy Ray variants on firing frames 5–9 in both games. Other sprites need separate evidence. |
| [#751](https://github.com/NBlood/NBlood/issues/751) \[NBlood\] Map view is broken with polymost | 🟡 Medium | ▰▰▰ Hard | Open |
| [#749](https://github.com/NBlood/NBlood/issues/749) \[NBlood\] OpenGL support on Raspberry Pi 4 | 🟡 Medium | ▰▰▰ Hard | Open |
| [#682](https://github.com/NBlood/NBlood/issues/682) \[Blood\] Bad 3D Model Render When Combining Sprite and Model in same TileNum in .DEF | 🟡 Medium | ▰▰▰ Hard | Open |
| [#600](https://github.com/NBlood/NBlood/issues/600) pcexhumed texture issue on void linux | 🟡 Medium | ▰▰▰ Hard | Open |
| [#841](https://github.com/NBlood/NBlood/issues/841) Texture filtering causes glitchy cultists on fire. Is this feature officially implemented? | 🔵 Low | ▰▰▱ Moderate | Open |
| [#386](https://github.com/NBlood/NBlood/issues/386) \[Duke Nukem 64\] Box in E1L2 with secret area inside has various display issues | 🔵 Low | ▰▰▱ Moderate | Open |
| [#860](https://github.com/NBlood/NBlood/issues/860) Distant textures are very noisy during movement | 🔵 Low | ▰▰▰ Hard | Open |
| [#382](https://github.com/NBlood/NBlood/issues/382) Floor-aligned voxels drawn incorrectly in software | 🔵 Low | ▰▰▰ Hard | Open |
| [#364](https://github.com/NBlood/NBlood/issues/364) Inverted saw voxel is drawn incorrectly in r11419 | 🔵 Low | ▰▰▰ Hard | Open |
| [#383](https://github.com/NBlood/NBlood/issues/383) Suggestion: Mirror skyboxes when using display options that allow you to see more than intended | 💡 Support / feature | ▰▰▱ Moderate | Open |
| [#922](https://github.com/NBlood/NBlood/issues/922) \[Powerslave\] - sprites & optionality | 💡 Support / feature | ▰▰▱ Moderate | Open |

### HUD, text and interface scaling (12)

Compare #507 and #491 on Duke64 with the same resolution. #932 and #910 overlap on Blood HUD customization.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| [#507](https://github.com/NBlood/NBlood/issues/507) RedNukem - A small compilation of issues with Duke64: Video mode overwriting, translucent shape-shifting menu cursor, status bar overwriting. | 🟡 Medium | ▰▰▰ Hard | Open |
| [#491](https://github.com/NBlood/NBlood/issues/491) \[Duke Nukem 64\] HUD and cursor texture are broken on the latest build | 🟡 Medium | ▰▰▰ Hard | Open |
| [#1028](https://github.com/NBlood/NBlood/issues/1028) \[Redneck Rampage\] Software renderer not showing HUD drop shadows. | 🔵 Low | ▰▱▱ Easy | Open |
| [#1024](https://github.com/NBlood/NBlood/issues/1024) Power-up timers not resizing properly | 🔵 Low | ▰▱▱ Easy | Open |
| [#286](https://github.com/NBlood/NBlood/issues/286) PCExhumed text in the end of first level not showing | 🔵 Low | ▰▱▱ Easy | Open |
| [#671](https://github.com/NBlood/NBlood/issues/671) \[Rednukem\] Buggy highres HUD status font | 🔵 Low | ▰▰▱ Moderate | Open |
| [#976](https://github.com/NBlood/NBlood/issues/976) \[Suggestion\] Crosshair size command for NBlood | 💡 Support / feature | ▰▱▱ Easy | Open |
| [#573](https://github.com/NBlood/NBlood/issues/573) Possible to increase console text font size? | 💡 Support / feature | ▰▱▱ Easy | Open |
| [#498](https://github.com/NBlood/NBlood/issues/498) Rednukem: Option to Disable Level Title on Level Start | 💡 Support / feature | ▰▱▱ Easy | Open |
| [#497](https://github.com/NBlood/NBlood/issues/497) Rednukem: Disable Flashing HUD Messages | 💡 Support / feature | ▰▱▱ Easy | Open |
| [#932](https://github.com/NBlood/NBlood/issues/932) \[Blood\] Adjustable HUD Scaling | 💡 Support / feature | ▰▰▱ Moderate | Open |
| [#910](https://github.com/NBlood/NBlood/issues/910) \[Blood\] Implement 'Fresh Supply' Minimal Hud | 💡 Support / feature | ▰▰▱ Moderate | Open |

### Resolution, aspect ratio and widescreen (5)

#907 and #400 share a sharp scaling goal. Test integer scaling independently of aspect correction, pillarboxing and missing artwork.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| [#907](https://github.com/NBlood/NBlood/issues/907) \[Feature Request\] Integer Scaling | 💡 Support / feature | ▰▰▱ Moderate | Open |
| [#883](https://github.com/NBlood/NBlood/issues/883) \[Feature Request\] Run in pillarboxed 4:3 on widescreen displays | 💡 Support / feature | ▰▰▱ Moderate | Open |
| [#589](https://github.com/NBlood/NBlood/issues/589) Rednukem: Non-square pixels for upscaling | 💡 Support / feature | ▰▰▱ Moderate | Open |
| [#535](https://github.com/NBlood/NBlood/issues/535) More Widescreen Graphics | 💡 Support / feature | ▰▰▱ Moderate | Open |
| [#400](https://github.com/NBlood/NBlood/issues/400) \[Suggestion\] Support for low resolution without them looking blurry | 💡 Support / feature | ▰▰▱ Moderate | Open |

### Builds, packaging and platform support (7)

Record platform, ABI and dependency versions. A successful current Windows build alone cannot settle the historical MinGW report.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| [#758](https://github.com/NBlood/NBlood/issues/758) Failure to start on Anbernic and Powkiddy devices running recent JelOS build due to libFLAC.so.* | 🟠 High | ▰▰▱ Moderate | Open |
| [N14](https://github.com/nukeykt/NRedneck/issues/14) Unable to build using Mingw64 with default params | 🟠 High | ▰▰▱ Moderate | Open |
| [#1006](https://github.com/NBlood/NBlood/issues/1006) \[LINUX\] Help Building RedNukem and NBlood | 💡 Support / feature | ▰▱▱ Easy | Open |
| [#877](https://github.com/NBlood/NBlood/issues/877) Why is your libSDL2.a for Windows (and thus nblood.exe) so big? | 💡 Support / feature | ▰▱▱ Easy | Open |
| [#983](https://github.com/NBlood/NBlood/issues/983) AppImage versions of NBlood and Rednukem | 💡 Support / feature | ▰▰▱ Moderate | Open |
| [N18](https://github.com/nukeykt/NRedneck/issues/18) Compile against latest eduke32 master | 💡 Support / feature | ▰▰▱ Moderate | Open |
| [#923](https://github.com/NBlood/NBlood/issues/923) \[Feature request\] Support for the French version of Duke Nukem 64 | 💡 Support / feature | ▰▰▱ Moderate | Open |

### Diagnostics and documentation (3)

Separate missing compiler diagnostics from log file location and documentation. Historical README requests refer to the old repository.

| Report | Impact | Effort | Fork status |
|---|---|---|---|
| [#902](https://github.com/NBlood/NBlood/issues/902) Rednukem: CON compiler errors not being output in the log | 🟡 Medium | ▰▱▱ Easy | Open |
| [#1012](https://github.com/NBlood/NBlood/issues/1012) how can I disable the nblood.log file in the runtime dir? | 💡 Support / feature | ▰▱▱ Easy | **Partial** · Profiles put logs in a logs subdirectory and allow relocation. This does not disable log creation. |
| ~~[N11](https://github.com/nukeykt/NRedneck/issues/11) Add some readme~~ | 💡 Support / feature | ▰▱▱ Easy | **Source** · [Build and install](../README.md#building-from-source) now includes Linux. [Resource loading](resources.md#rednukem) covers main data, add-ons and original filenames. |
