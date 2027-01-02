# Launcher command-line reference

For commands entered after startup, see the [in-game console reference](console.md).

Pass these arguments to the game executable, including when another launcher starts it. Use one dash and a separate value. Replace angle-bracket placeholders with actual values and quote paths containing spaces.

```text
nblood -nosetup -ini BLOOD.INI -episode 1 -level 2 -skill 2
notblood -nosetup -game_dir "My Campaign" -ini CAMPAIGN.INI
rednukem -nosetup -gamegrp DUKE3D.GRP -grp "My Addon.zip" -map TEST.MAP
rednukem -nosetup -path "Redneck" -con GAME66.CON
pcexhumed -nosetup -gamegrp STUFF.DAT -level 2 -record run.edm
```

**Quick lookup** · [Startup](#startup-and-diagnostics) · [Paths](#profiles-and-output-paths) · [Content](#game-data-and-custom-content) · [Gameplay](#gameplay-and-demos) · [Audio and input](#sound-video-and-input) · [Networking](#network-and-simulated-players) · [NotBlood presets](#notblood-multiplayer-presets) · [Experimental ports](#experimental-ports)

## Choosing a game

| Game or expansion | Executable | Selection example | Vanilla / enhanced demo |
| --- | --- | --- | --- |
| Blood | `nblood` or `notblood` | `-ini BLOOD.INI` | DEM / EDM |
| Cryptic Passage | `nblood` or `notblood` | `-ini CRYPTIC.INI` | DEM / EDM |
| Duke Nukem 3D | `rednukem` | `-gamegrp DUKE3D.GRP` | DMO / EDM |
| Atomic Edition (WT) | `rednukem` | `-gamegrp "D:/Games/World Tour/DUKE3D.GRP"` using the actual path from `-listgames` | DMO / EDM |
| 20th Anniversary World Tour | `rednukem` | `-gamegrp EPISODE5BOSS.CON -episode 5 -level 1` | EDM / EDM, selected by Vanilla Mode |
| Duke It Out in D.C. | `rednukem` | `-addon 1` | DMO / EDM |
| Nuclear Winter | `rednukem` | `-addon 2` | DMO / EDM |
| Duke Caribbean | `rednukem` | `-addon 3` | DMO / EDM |
| Duke Nukem 64 | `rednukem` | `-gamegrp "Duke Nukem 64 (USA).n64"` with OpenGL | EDM only |
| Redneck Rampage | `rednukem` | `-gamegrp "D:/Games/Redneck/REDNECK.GRP"` | DMO / EDM |
| Route 66 | `rednukem` | `-con GAME66.CON` with original RR and expansion files visible | DMO / EDM, no stock attract demos |
| Rides Again | `rednukem` | `-gamegrp "D:/Games/AGAIN/REDNECK.GRP"` | DMO / EDM |
| NAM or Napalm | `rednukem` | `-nam` or `-napalm` | DMO / EDM |
| WWII GI | `rednukem` | `-gamegrp WW2GI.GRP` | DMO / EDM |
| PowerSlave / Exhumed | `pcexhumed` | `-gamegrp STUFF.DAT` | VCR / EDM |

Rednukem accepts recognized releases of each expansion with `-addon`. If several versions are present, it prefers the edition previously selected by number. To select a specific archive, use `-gamegrp VACATION.GRP` or another exact filename. See [expansion checks](EDuke32-review.md#local-reproductions-and-controls-3).

Use actual paths on your system. Run `-listgames` to inspect discovery. Both Redneck games use the same archive name. Use an absolute path to register its parent before scanning. The [scanner helper](../source/build/include/pathutil.h) then selects by basename, so check the resulting game with `-listgames` if another copy is visible. For Route 66, use the literal script name `GAME66.CON` with the directory on the search path. See [resource order](resources.md) for discovery, load order and overrides. Demo columns describe format support, not the availability of a stock recording for every game. [Demo rules](../README.md#vanilla-mode-and-demos) depend on format. World Tour stores the active rules in the EDM. To record the Gearbox rules, enable **Vanilla Mode** before recording. Playback restores the recorded rules regardless of the current preference.

## Reading the tables

**Yes** means the port accepts the option. **—** means it is absent. **Legacy** means the parser accepts it but the feature may be incomplete or inactive. **Win** means Windows-specific. **Build** means conditional compilation. Rednukem shares a parser across its games. Script, gameplay and network options still require the corresponding game feature. Witchaven and TekWar use separate parsers below.

- Choose at most one from each group, without repetitions. The groups are `-setup` / `-nosetup`, `-profile` / `-portable`, `-record` / `-playback`, `-map` / `-level`, and `-gamegrp` / `-ini` / `-addon` / `-nam` / `-napalm`.
- Do not combine `-episode` with `-map`, or `-playback` with `-episode`, `-level` or `-map`. Use `-episode` and `-level` together for a particular campaign level.
- The shared validator rejects unknown switches, missing arguments and these conflicts with exit code 2. Values cannot start with a dash. Use `-path` instead of the old `-j`. Bare `-record` is rejected by the public launcher. Use a filename with the appropriate extension.
- Relative profile and output overrides resolve from the launch directory. See [profiles and saves](../README.md#profiles-and-saves) for defaults. NotBlood also accepts a single existing directory as its only positional argument for drag-and-drop.

## Startup and diagnostics

| Argument | NBlood | NotBlood | Rednukem | PCExhumed | Effect |
| --- | --- | --- | --- | --- | --- |
| `-help` | Yes | Yes | Yes | Yes | Print the options compiled into this executable and exit. |
| `-setup` | Yes | Yes | Yes | Yes | Show the graphical launcher. |
| `-nosetup` | Yes | Yes | Yes | Yes | Bypass the launcher, including on first run. |
| `-nologo` | Yes | Yes | Yes | Yes | Skip startup logos and movies. Rednukem still selects Duke title music. |
| `-nodemo` | Yes | Yes | Yes | Yes | Suppress automatic demos. Explicit playback still works. |
| `-listgames` | Yes | Yes | Yes | Yes | Print discovered games or campaigns and exit. An asterisk marks the selection. |
| `-diagnostics` | Yes | Yes | Yes | Yes | Include profile directories, display and audio details in the discovery report, then exit. |
| `-safe` | Yes | Yes | Yes | Yes | Start with temporary defaults, skip scripts and leave settings unchanged. |
| `-noinstancechecking` | Win | Win | Win | Win | Bypass the Windows single-instance check where enabled. Profile write locks still apply. |
| `-cachesize <KiB>` | Yes | Yes | Yes | Yes | Set the cache size in KiB, from 1 to 2097151. |

## Profiles and output paths

| Argument | NBlood | NotBlood | Rednukem | PCExhumed | Effect |
| --- | --- | --- | --- | --- | --- |
| `-profile <dir>` | Yes | Yes | Yes | Yes | Choose the profile root. |
| `-portable` | Yes | Yes | Yes | Yes | Use the executable directory as the profile root. |
| `-cfg <file>` | Yes | Yes | Yes | Yes | Select the main configuration file. |
| `-configdir <dir>` | Yes | Yes | Yes | Yes | Override the configuration directory. |
| `-savedir <dir>` | Yes | Yes | Yes | Yes | Override the save directory. |
| `-logdir <dir>` | Yes | Yes | Yes | Yes | Override the log directory. |
| `-demodir <dir>` | Yes | Yes | Yes | Yes | Override the demo directory. |
| `-screenshotdir <dir>` | Yes | Yes | Yes | Yes | Override the screenshot directory. |

## Game data and custom content

| Argument | NBlood | NotBlood | Rednukem | PCExhumed | Effect |
| --- | --- | --- | --- | --- | --- |
| `-game_dir <dir>` | Yes | Yes | Yes | Yes | Activate a mod folder, add it to search paths and scan its archives. |
| `-path <dir>` | Yes | Yes | Yes | Yes | Add a search directory. Repeat for more roots. Later additions take precedence within the search stack. |
| `-grp <file>` | Yes | Yes | Yes | Yes | Mount an extra archive, including ZIP or PK3. Repeat in desired mount order. |
| `-noautoload` | Yes | Yes | Yes | Yes | Skip automatic add-on folders. Explicit archives and the active mod scan still run. |
| `-def <file>` | Yes | Yes | Yes | Yes | Select the main DEF file. |
| `-defmodule <file>` | Yes | Yes | Yes | Yes | Append a DEF module. Repeat in parsing order. |
| `-ini <file>` | Yes | Yes | — | — | Select a Blood campaign, for example `CRYPTIC.INI`. An explicit campaign also suppresses automatic demos. |
| `-rff <file>` | Yes | Yes | — | — | Replace BLOOD.RFF. |
| `-snd <file>` | Yes | Yes | — | — | Replace SOUNDS.RFF. |
| `-art <prefix>` | Yes | Yes | — | — | Use a numbered ART series. For example, `-art MOD` starts at MOD000.ART. |
| `-gamegrp <file>` | — | — | Yes | Yes | Select main game data, for example DUKE3D.GRP or STUFF.DAT. See game notes below. |
| `-addon <n>` | — | — | Yes | — | Duke 3D expansions only. 1 = Duke It Out in D.C., 2 = Nuclear Winter, 3 = Caribbean. |
| `-nam` | — | — | Yes | — | Select NAM. |
| `-napalm` | — | — | Yes | — | Select Napalm. |
| `-con <file>` | — | — | Yes | — | Select the main CON script for a CON-based game. |
| `-conmodule <file>` | — | — | Yes | — | Append a CON module after the main script. |
| `-clipmap <file>` | — | — | Build | — | Add a collision map. Requires clip-shape support. |
| `-rts <file>` | — | — | Yes | — | Select an RTS sound bank. |

## Gameplay and demos

| Argument | NBlood | NotBlood | Rednukem | PCExhumed | Effect |
| --- | --- | --- | --- | --- | --- |
| `-episode <n>` | Yes | Yes | Yes | — | Select an episode starting at 1. Available episodes depend on game data. |
| `-level <n>` | Yes | Yes | Yes | Yes | Start a level starting at 1. PCExhumed clamps the number to 1–25. |
| `-map <file>` | Yes | Yes | Yes | Yes | Start a user map in a compatible format. Do not assume multiplayer map selection. |
| `-skill <n>` | Yes | Yes | Yes | — | Blood uses 0–4. Rednukem clamps to the available startup skill count. Rides Again uses zero-based skills. |
| `-nomonsters` | Yes | Yes | Yes | Yes | Disable enemies. Rednukem also resets skill to 0. |
| `-record <file>` | Yes | Yes | Yes | Yes | Record a demo. Include the extension for the desired format. |
| `-playback <file>` | Yes | Yes | Yes | Yes | Play a recording with the matching port, data and campaign. |
| `-noaim` | Yes | Yes | — | — | Disable auto-aim in Blood. |
| `-silentaim` | Yes | Yes | — | — | Suppress mouse-aiming toggle messages. |
| `-respawn <mode>` | — | — | Yes | — | Enable respawning for `enemies`, `items`, `inventory` or `all`. |
| `-weaponorder <digits>` | — | — | Yes | — | Set weapon preferences with up to ten digits. |
| `-coords` | — | — | Yes | — | Show player coordinates. |
| `-condebug <n>` | — | — | Yes | — | Set the CON debugging level. |

## Sound, video and input

| Argument | NBlood | NotBlood | Rednukem | PCExhumed | Effect |
| --- | --- | --- | --- | --- | --- |
| `-nosound` | — | — | Yes | Yes | Disable sound. |
| `-nomusic` | — | — | Yes | — | Disable music. |
| `-nocontroller` | — | — | Yes | — | Disable controller support. |
| `-nodinput` | — | — | Win | — | Disable DirectInput on Windows. |
| `-noxinput` | — | — | Win | — | Disable XInput on Windows. |
| `-rotatesprite-no-widescreen` | — | — | Yes | — | Disable widescreen adjustment for rotatesprite drawing. This is separate from the display aspect setting. |
| `-hires` | — | — | — | Yes | Request PCExhumed’s high-resolution mode. Initialization already enables high resolution. |

## Network and simulated players

| Argument | NBlood | NotBlood | Rednukem | PCExhumed | Effect |
| --- | --- | --- | --- | --- | --- |
| `-name <name>` | Yes | Yes | Yes | — | Set the player name. Quote names containing spaces. |
| `-server` | `-server <players>` | `-server <players>` | Build | — | Host a game. Blood requires a player count. Rednukem takes no value and requires networking. |
| `-connect <host>` | Yes | Yes | Build | — | Join a server. Rednukem requires networking. |
| `-port <n>` | Yes | Yes | Yes | — | Set the network port, up to 65535. |
| `-password <text>` | — | — | Build | — | Set a Rednukem network password. Requires networking. |
| `-players <n>` | — | — | Yes | — | Simulate players, minimum 2. Resets the game mode and enables respawns. |
| `-playerai` | — | — | Yes | — | Enable simulated player AI. |
| `-coop <n>` | — | — | Yes | — | Select the one-based game type. Put it after `-players` when combining them. |
| `-broadcast` | Yes | Yes | — | — | Select the alternate Blood network packet mode. |
| `-robust` | Legacy | Legacy | — | — | Legacy flag. The parser sets gRobust, with no active consumer found. |
| `-noresend` | Legacy | Legacy | — | — | Legacy flag. The parser clears bNoResend, with no active consumer found. |
| `-nullmodem` | — | — | — | Legacy | Legacy two-player serial setup. |
| `-modem` | — | — | — | Legacy | Legacy two-player modem setup. |
| `-network` | — | — | — | Legacy | Legacy network initialization. |
| `-timelimit <minutes>` | — | — | — | Legacy | Set the legacy network time limit. |

## NotBlood multiplayer presets

| Argument | NBlood | NotBlood | Rednukem | PCExhumed | Effect |
| --- | --- | --- | --- | --- | --- |
| `-auto` | — | Yes | — | — | Request quick network startup. |
| `-mp_mode <n>` | — | Yes | — | — | 0 = cooperative, 1 = Bloodbath, 2 = teams. |
| `-mp_score <n>` | — | Yes | — | — | Score or lives limit, 1–255. |
| `-mp_time <n>` | — | Yes | — | — | Time limit in minutes, 1–60. |
| `-mp_noexit` | — | Yes | — | — | Disable level exits. |
| `-mp_noflag` | — | Yes | — | — | Disable team flags. |
| `-mp_level <episode> <level>` | — | Yes | — | — | Select a multiplayer episode and level, both starting at 1. |
| `-mp_diff <n>` | — | Yes | — | — | Difficulty, 0–4. |
| `-mp_dudes <n>` | — | Yes | — | — | 0 = no monsters, 1 = monsters, 2 = respawning monsters. |
| `-mp_weaps <n>` | — | Yes | — | — | 0 = no respawn, 1 = permanent, 2 = respawn, 3 = respawn with markers. |
| `-mp_items <n>` | — | Yes | — | — | 0 = no respawn, 1 = respawn, 2 = respawn with markers. |
| `-mp_spawn <n>` | — | Yes | — | — | 0 = random, 1 = smart random, 2 = farthest from enemies. |
| `-mp_protect <n>` | — | Yes | — | — | Spawn protection in seconds, 0–3. |
| `-mp_secwind <n>` | — | Yes | — | — | Second Wind, 0 = off or 1 = on. |
| `-mp_chaseview` | — | Yes | — | — | Enable chase view. |
| `-mp_holstering` | — | Yes | — | — | Enable weapon holstering. |
| `-mp_spectating` | — | Yes | — | — | Enable spectator mode. |
| `-mp_map <file>` | — | Yes | — | — | Set the multiplayer user map. |
| `-mp_mapclient <file>` | — | Yes | — | — | Override the client map. |
| `-netretry` | — | Yes | — | — | Enable connection retries. |
| `-clientport <n>` | — | Yes | — | — | Set the local client port. |
| `-chatpipe <0 or 1>` | — | Win | — | — | Windows only. The parser tests whether the value starts with 1 even though help calls it a path. |

## Build-specific options

| Argument | Port | Availability |
| --- | --- | --- |
| `-maxalloc <number>` | NBlood and NotBlood | Only with `USE_QHEAP`. Sets the heap allocation. Absent from the checked Windows builds. |
| `-forcegl` | Rednukem | Requires `RENDERTYPEWIN` and `USE_OPENGL`. Bypasses the GL driver blacklist. Absent from the checked SDL build. |

Rednukem’s `-server`, `-connect` and `-password` require networking enabled at compile time. The three switches and `-clipmap` were present in the checked Windows build. PCExhumed’s serial and network switches are legacy parser entries. Their presence does not confirm functional multiplayer.

## Experimental ports

Witchaven I and II use `ewitchaven`. TekWar uses `etekwar`. Neither implements the shared help or option table. For mod folders see [experimental resource loading](resources.md#witchaven-i-and-ii-tekwar).

| Argument | Witchaven I / II | TekWar | Behavior |
| --- | --- | --- | --- |
| `-usecwd` | Yes | Conditional | Skip extra installation search paths. Profile handling is platform-specific. |
| `-noinstancechecking` | Win | Conditional | Bypass the Windows instance check. |
| `<board.map>` | — | First argument | A dotted first argument selects a local board. It must exist. |
| `PRACTICE` | — | Legacy | Set general play mode. |
| `NOVIDEOID` | — | Legacy | Set the video ID suppression flag. |
| `NETNAME <name>` | — | Legacy | Set the local network name in uppercase. |
| `NOGORE` | — | Legacy | Disable gore. |
| `NOENEMIES` | — | Legacy | Set the no-enemies flag. |
| `NOGUARD` | — | Legacy | Disable guard behavior. |
| `NOSTALK` | — | Legacy | Disable stalking. |
| `NOCHASE` | — | Legacy | Disable chasing. |
| `NOSTROLL` | — | Legacy | Disable strolling. |
| `DIGILOOPS` | — | Legacy | Set the digital audio loop flag. |
| `NOBRIEFS` | — | Legacy | Skip briefings. |
| `DEBUG` | — | Legacy | Set the debug flag. |
| `COOP` | — | Legacy | Set cooperative mode. |
| `SWITCHLEVELS` | — | Legacy | Set the level-switching flag. |

TekWar parses its legacy keywords **without dashes**. Its first parser exits with usage if arguments are present but no keyword or board was recognized. Consequently, the two dashed switches need a recognized keyword or board alongside them. The engine checks them separately.

## Verification and maintenance

The tables cover the 93 distinct switches listed by the local Windows x64 executables at `b880c98f5`. NBlood advertised 44, NotBlood 66, Rednukem 57 and PCExhumed 36. These counts include 29 shared options. The legacy and conditional entries were checked in source. Listing an argument does not establish end-to-end gameplay or network behavior.

When changing a switch, compare the [shared validator](../source/build/src/common.cpp) with the specific parser and rebuild the affected port. Run its `-help` and update the tables, examples and relevant tests together. The Windows help output on this revision contains literal `\n` separators.

- [NBlood](../source/blood/src/blood.cpp), [NotBlood](../source/notblood/src/blood.cpp) and [multiplayer presets](../source/notblood/src/menu.cpp)
- [Rednukem help](../source/rr/src/game.cpp), [parser](../source/rr/src/cmdline.cpp) and [expansion IDs](../source/rr/src/grpscan.h)
- [PCExhumed](../source/exhumed/src/exhumed.cpp)
- [Witchaven](../source/witchaven/src/witchaven.cpp), [TekWar](../source/tekwar/src/tekgame.cpp) and [TekWar legacy arguments](../source/tekwar/src/tekmsc.cpp)
