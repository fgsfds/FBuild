# Resource loading and override order

This is a source trace of local revision `b880c98f5`. Start with the function that **opens the resource**. Discovery decides which games can be selected, mounting registers archives, and each reader decides how to resolve a name. A launcher list alone cannot tell you which bytes a game used.

## What wins when names collide?

For a normal `kopen4load(name, 0)` read, the first match wins in this order.

| Priority | Where to look | Tie breaker |
| --- | --- | --- |
| 1 | Exact filesystem argument when `pathsearchmode` is enabled | The supplied path is tried before virtual resolution. |
| 2 | Loose file under the current working directory | Virtual leading separators are removed and relative components normalized. |
| 3 | Loose files under registered search directories | Most recently **added** directory first. Only directories still registered count. |
| 4 | ZIP-backed archives including PK3 and PK4 | Most recently indexed matching entry first. Paths inside the ZIP matter. |
| 5 | Build groups including recognized GRP and SSI data | Last mounted group first, then entries from last to first. |

The [VFS](../source/build/src/vfs.cpp) implements this in `findfrompath`, `kopen_internal` and `addsearchpath_user`. The [ZIP index](../source/build/src/kplib.cpp) prepends entries to hash chains. A later GRP cannot displace a ZIP member on this path. A loose copy can mask both. On Unix, exact spelling wins within a directory, followed by separator and case correction before moving to the next directory. When several case variants match the fallback picks the lexically smallest matching component.

Exceptions worth checking first:

- `kopen4loadfrommod` tries the active mod prefix for a relative name first, then the original name. For a relative mod it runs the prefixed name through the VFS, so even an archived `mod/name` can beat an unprefixed loose file. An absolute mod uses a direct loose-file probe for ordinary reads.
- `searchfirst == 1` skips loose files and ZIPs and checks group zero only. Rednukem uses this for `DUKESW.BIN`. Other nonzero values skip loose files but allow ZIP and reverse group search. Local-only opens and ordinary C file calls bypass archive lookup.
- `initgroupfile` opens the archive itself without ZIP-member lookup. The ZIP signature path requires a filesystem filename. Do not depend on a ZIP inside a ZIP mounting automatically. A DEF directive or a resource dictionary can give a specific asset its own precedence.
- Listing merges duplicate names. `klistaddentry` sorts by name, normally ignoring case during play. The file list does not describe every mounted copy.

## Supplying custom content

See the [complete command-line tables](launch-options.md) for game selection and port-specific restrictions. The four released ports accept the following shared options unless indicated otherwise. Quote each path containing spaces. Run from a separate empty working directory when investigating collisions.

| Option | Effect |
| --- | --- |
| `-path <directory>` | Add a search root. Repeat for more roots. Later successful additions outrank earlier ones within the stack. This does not mount every archive in the directory. |
| `-game_dir <directory>` | Queue a search path and select one active mod directory. The active directory also gets a top-level archive scan. Use one such option. Repeating it can leave earlier paths queued. |
| `-grp <archive>` | Queue an extra archive, including a ZIP or PK3. Supply the extension. The helper adds `.grp` for an extensionless name. Each successful mount can trigger its own autoload scan. |
| `-gamegrp <file>` | Select the principal game data in Rednukem or PCExhumed. The Blood ports select campaigns with `-ini`. |
| `-def <file>`, `-defmodule <file>` | Select the main definition file or append a module. The engine and game-specific parsers can each visit modules. Rednukem also supports `-con` and `-conmodule` for scripts. |

Example with two ZIPs and a loose mod directory:

```sh
rednukem -path "Game Data" -gamegrp DUKE3D.GRP -game_dir "My Mod" -grp "Extras/base.zip" -grp "Extras/patch.zip"
```

With autoload off and no other overrides, a shared member in `patch.zip` wins over `base.zip`. A loose file of the same virtual name in the working directory wins for a normal read. A mod-aware read first looks for the prefixed name. Keep explicitly mounted ZIPs outside the scanned mod folder to avoid loading them twice.

## Installation discovery

[SteamInstall and library enumeration](../source/build/src/common.cpp) register directories before the game chooses data. Windows accepts an uninstall entry’s InstallLocation when the expected marker exists. Otherwise it locates Steam, tries the main library manifest and then libraries in libraryfolders.vdf. On Linux the helper visits known Steam roots and their additional libraries, with the legacy directory name as a fallback for copied installs. A manifest supplies the install directory. The port specifies the expected file and subdirectories to register. GOG lookup is separate and port-specific. No Steam client connection is required.

Keep the stock directory hierarchy. Point -path at the folder containing the main data, leave the executable and its runtime pack together, and keep generated settings under the [profile](../README.md#profiles-and-saves). Use -listgames to confirm the selection before adding optional archives. The launcher may show only the basename even when two candidates have different paths.

## Startup sequence

1. The port collects search paths and discovers installations. `G_ExtInit` adds the current directory and drains queued paths in argument order. Rednukem calls `G_AddSearchPaths` **before** parsing options and draining paths. Both Blood ports and PCExhumed call it **after** draining paths. Consequently a discovered directory can outrank a plain `-path` there. Witchaven and TekWar call it after extension initialization when discovery is enabled. Check platform branches and later cleanup of tagged paths.
2. The launcher or explicit choice identifies the campaign or main group. Scanning candidate archives does not mount them all. For an active mod, `buildvfs_add_moddir` adds an absolute directory directly, or tries the data-root path followed by the current-directory path for a relative mod. It can create the latter if missing.
3. Mount the main data as described below. When autoload is enabled, scan `autoload/` and, where supported, `autoload/<main-group>/`. Then scan the active mod directory even when autoload is off.
4. The first game DEF pass can mount `loadgrp` entries. Then mount queued `-grp` files in command-line order. After each successful one, scan `autoload/<archive-argument>/` if enabled. The helper interpolates the supplied name, including directory components. Avoid assuming it always strips the path.
5. The engine parses definitions and the game performs its later pass. A DEF available only inside a queued archive can arrive too late for first-pass directives. See [engine definitions](../source/build/src/defs.cpp) and each port’s `loaddefinitions_game`. Do not assume every directive has last-write semantics.

Each `G_LoadGroupsInDir` scan processes **GRP → ZIP → SSI → PK3 → PK4**, in ascending filename order within each extension, without recursive descent. The VFS sorts each matching list. A DAT recognized during game discovery is outside this scan. The six ports default to NoAutoLoad = 1 in Setup. Set it to 0 to exercise autoload. On the four released ports, -noautoload suppresses the automatic folders for a run. Explicit mounts and the active mod scan still run. A successful first-pass loadgrp can itself trigger per-group autoload.

## Port-specific paths

### NBlood and NotBlood

[Common loader](../source/blood/common/common.cpp) · [campaign selection](../source/blood/common/campaign.cpp) · [resource dictionary](../source/blood/common/resource.cpp) · [NBlood startup](../source/blood/src/blood.cpp) · [NotBlood startup](../source/notblood/src/blood.cpp)

- The Steam helper tries the DOS copies bundled with Fresh Supply and Refreshed Supply, then One Unit Whole Blood, then the modern roots with a Cryptic Passage search path. It returns at the first success per helper call. On Windows a successful Steam lookup ends this discovery function before the GOG fallback. On Linux other library callbacks can contribute more entries. The port removes the Cryptic Passage path when a different INI is selected.
- An explicit INI path can queue its parent for sibling resources. It does not automatically scan that directory for mods. NotBlood also recognizes a single positional directory.
- Mount the port’s own PK3, with an executable-adjacent fallback for the default pack. Scan global autoload, then mod archives. Both automatic scans exclude `nblood.pk3` and `notblood.pk3`. There is no main-PK3-specific autoload step here.
- The early DEF order is `blood_widescreen.def`, then `notblood.def` in NotBlood, then the selected DEF (explicit, `BLOODDEF`, otherwise `blood.def`). Command groups follow. The ports then initialize system, GUI and sound dictionaries from `BLOOD.RFF`, `GUI.RFF` and `SOUNDS.RFF` or the selected replacements. Named resource lookups try external registration before probing the dictionary. Numeric IDs probe the ID table directly.
- The later DEF passes repeat the built-in and selected files. With autoload enabled NotBlood additionally tries `notblood7.def` down through `notblood0.def`.

### Rednukem

World Tour and Atomic Edition can coexist even though both archives are named `DUKE3D.GRP`. The Steam scan retains the full World Tour archive path. A standalone copy of the same GRP in the working directory does not suppress the native Steam choice. If that directory also has the World Tour boss script but lacks other required files, the native profile skips the partial installation’s scripts and ART and uses the complete Steam copy. `EPISODE5BOSS.CON` identifies the native launcher choice and selects the matching GRP as its dependency. The main script is still `GAME.CON`. The native profile adds the installation directory back after discovery and reads the retail `maps/`, `music/`, `sound/` and English text table. The EDuke32 stopgap placeholder is skipped.

In Atomic mode the installation directory is removed from the discovery paths. Even if it is the working directory, loose lookups skip its `GAME.CON`, `USER.CON`, `DEFS.CON`, `FIREFLYTROOPER.CON`, `FLAMETHROWER.CON`, `EPISODE5BOSS.CON` and `TILES009/020/021/022.ART`. Files in mod folders or archives with those names remain eligible. Both profiles use `autoload/DUKE3D.GRP/`.

[Loader](../source/rr/src/common.cpp) · [discovery](../source/rr/src/grpscan.cpp) · [startup and ART](../source/rr/src/game.cpp) · [Duke 64](../source/rr/src/n64/reality.cpp)

- Original Redneck Rampage and Rides Again both use REDNECK.GRP. Keep them in separate Redneck/ and AGAIN/ folders. The Steam scan retains the original parent temporarily so Redneck/REDNECK.GRP can be found alongside the other group. The port drops search paths tagged for unselected games after loading.
- For Route 66 keep the original RR archive, GAME66.CON, DEFS66.CON, USER66.CON, GATOR66.CON, PIG66.CON, BUBBA66.CON, TILESA66.ART, TILESB66.ART and ROUTE66/START.MAP discoverable together. These are the scan markers. Retain the remaining maps, audio and ending files too.
- Load the selected dependency chain base first, then the expansion and its postprocessing. The Caribbean path can mount `VACATION.PRG`. Route 66 uses the base group with `GAME66.CON` and explicitly imports `TILESA66.ART` and `TILESB66.ART`. Its selectable script is not another GRP. Duke 64 takes the OpenGL ROM path and loads `dn64widescreen.pk3`.
- Global and main-group autoload precede the mod scan. World Tour uses `DUKE3D.GRP` for its main autoload key. The selected type can supply script, definition and RTS defaults. `DUKE3DGRP` and `DUKE3DDEF` are fallbacks when their corresponding names are unset. Additional groups follow the first DEF pass. The [CON compiler](../source/rr/src/gamedef.cpp) parses the main script before including queued modules in argument order.
- [Redneck music](../source/rr/src/sounds.cpp) checks replacement tracks before falling back to the selected game’s disc image. This is a separate audio path.

### PCExhumed

[Startup](../source/exhumed/src/exhumed.cpp) · [loader](../source/exhumed/src/common.cpp)

Steam discovery looks for PWRSLAVE/STUFF.DAT and registers the game root, PWRSLAVE and PWRSLAVE/MUSIC in that order. Windows also adds the GOG installation directory when present. Mount `pcexhumed.pk3` before `G_LoadGroups`. Add the active mod root, load the selected dependency chain or default `STUFF.DAT`, then global and main-group autoload, mod archives, first DEF pass and queued extras. The default DEF is `exhumed.def`. The directory scanner lacks the Blood runtime-pack exclusion.

### Witchaven I and II, TekWar

[Witchaven startup](../source/witchaven/src/witchaven.cpp) · [loader](../source/witchaven/src/common.cpp) · [TekWar startup](../source/tekwar/src/tekgame.cpp) · [loader](../source/tekwar/src/common.cpp)

The Witchaven Steam helper tries Enhanced/GAME/WHAVEN first, then Enhanced/GAME/WHAVEN2, stopping at the first usable data set per call. This differs from the original DOS editions used to establish keyboard references. TekWar’s Windows discovery branch is empty. On Linux it adds user and system paths. Keep each game’s loose assets together.

Both experimental ports have candidate scans, dependency handling, configured `ModDir`, global and per-group autoload, mod scans and DEF passes. Their fallback names are `witchaven.pk3` / `witchaven.def` and `tekwar.pk3` / `tekwar.def`. The build ships no matching runtime PK3 for either. The common files contain path and group queues, but the startup parsers do not wire the released ports’ full option set to them. [TekWar’s argument handler](../source/tekwar/src/tekmsc.cpp) treats a dotted first argument as a board name. Do not pass a ZIP as a positional map.

## Artwork and working directories

Rednukem, Witchaven and TekWar temporarily switch into the mod directory for the numbered ART set and can retry in the original directory. The change can affect which loose tiles are found. Rednukem imports Route 66 tiles after this step. [Blood’s tile loader](../source/blood/common/tile.cpp) and [PCExhumed initialization](../source/exhumed/src/init.cpp) call the engine ART loader directly. The archive priority table alone does not describe later tile replacement by ART and DEF code.

When a map has matching ART (for example, `arena_00.art` for `arena.map`), loose and archived map tiles can temporarily replace numbered base ART loaded from a ZIP. Clearing map ART restores the base tiles. Dummy tiles, DEF replacements and cache-locked tiles remain protected.

## Observed collision results

On 1 January 2027 the four Windows x64 release executables ran in isolated profiles with disposable data copies. A loose probe DEF included one small DEF per conflict. Each candidate contained a unique echo label. The table records the labels actually logged. For the first eight rows the results were the same with autoload on and off. The last six required autoload enabled for the full comparison. PCExhumed runs autoexec before the final engine DEF pass, so the probe omitted the early quit and stopped it after five seconds. All labels had already appeared.

| Candidates in the probe | Winner |
| --- | --- |
| Working directory, two search roots and a ZIP | Working directory |
| Two -path roots and a ZIP | Second root |
| Loose mod file, scanned mod ZIP and explicit ZIP | Loose mod file |
| Two -grp ZIPs with identical members | Second ZIP |
| Explicit ZIP followed by an explicit GRP | ZIP |
| a.zip and z.zip in the same mod folder | z.zip |
| Mod z.zip and a.pk3 | a.pk3 |
| Two -grp GRPs | Second GRP |
| Global autoload only | Global archive |
| Global and main-group autoload | Main-group archive for DUKE3D.GRP and STUFF.DAT. Global archive for both Blood ports. |
| Autoload and scanned mod ZIP | Mod ZIP |
| Scanned mod ZIP and first-pass DEF loadgrp ZIP | DEF-loaded ZIP |
| DEF-loaded ZIP and explicit -grp ZIP | Explicit ZIP |
| extras/later.zip and autoload/extras/later.zip/end.zip | Per-archive end.zip |

To repeat the probe, create t1.def through t8.def and t9.def through te.def as the shared names, one per row. For example, put `echo "PROBE_4_first"` and `echo "PROBE_4_second"` in the two versions of t4.def. In probe.def put `loadgrp extras/def.zip` before the includes. Pass `-def probe.def`, the roots, the mod directory and the extra archives in order. Compare logged markers, not just archive-open messages. Use short names for GRP members. This experiment covered ordinary DEF includes. Numeric RFF lookups, platform-specific discovery and the experimental ports were checked by source inspection only.

## Diagnosing an override

Use `-listgames` and `-diagnostics` on released builds, then read the mount messages in the profile log. Record the working directory, selected group, active mod, autoload setting and exact spelling of every duplicate. For a definitive check, inspect the winning filename or group in `kopen_internal` and the resource ID lookup if applicable. Test with disposable copies. This trace does not establish that every platform and archive combination has been exercised live.
