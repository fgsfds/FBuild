# Ordered resource loading implementation plan

**Status — proposed.** The examples below describe future behavior. See [current lookup rules and collision results](resources.md) and [supported launch options](launch-options.md#game-data-and-custom-content) before changing code.

## Goal and scope

Let a launcher supply directories and archives in the exact order a player wants them applied. A small GRP patch should be able to override a ZIP, and reversing the arguments should reverse the winner. Users should never need to extract an archive into a game installation to control priority.

Implement this in the shared Build engine for NBlood, NotBlood, Rednukem and PCExhumed. Keep Witchaven and TekWar on their existing paths. Preserve the original game detection, save formats, profile isolation and demo rules. Reuse the existing readers where they can identify and reopen an exact entry.

## Proposed command line

```sh
rednukem -gamegrp "Duke/DUKE3D.GRP" -file "Campaign.zip" "Weapons.grp" "Local Fixes" -con GAME.CON -addcon patch.con -adddef models.def
nblood -path "Blood" -file "Campaign.zip" -file "Patch.pk3" -ini CAMPAIGN.INI
```

| Argument | Contract |
| --- | --- |
| No `-file` | Keep legacy discovery, mod prefix, mount timing, autoload and format precedence. Existing launcher commands must keep working. |
| `-file <source> ...` | Opt into ordered loading for this run. Accept repeated switches and multiple operands. Preserve their order across occurrences. Stop at the next switch or console command. Reject an empty list, missing source or unsupported format with the offending argument. |
| `-path` | Locate base data and explicit sources. Search roots do not implicitly become high-priority overlays. Resolve relative source paths from the launch directory first, then search roots. |
| `-gamegrp`, `-ini` | Keep existing base and campaign selectors. Add `-iwad` as an alias only where `-gamegrp` exists. Apply the same conflict checks to aliases. |
| `-grp`, `-game_dir` with `-file` | Follow Raze's choice of the ordered list and warn once about ignored legacy operands. Suppress persisted mod directories for this run without changing the saved configuration. |
| `-rff`, `-snd` | Preserve Blood's explicit base dictionary replacements. Additional RFF overlays require the ID handling in step 5. |
| `-def`, `-con` | Select the main definition or script. Keep port-specific defaults when omitted. |
| `-adddef`, `-addcon` | Append one or more modules in argument order, including interleaved `-defmodule` and `-conmodule`. Retain the old switches' single-operand syntax. CON options apply to Rednukem only. |
| `-noautoload` | Suppress automatic loads only. Never suppress explicit resources or their required dependencies. |
| `-dumpfs` | Write a diagnostic listing under the profile logs with mount order, virtual names, source paths, member identities and winners. Keep routine startup quiet. |

## Resolution rules

Build one ordered list from low to high priority. Keep the list separate from the directories searched to discover games.

1. Mount required engine resources and the base game's dependencies in the order required by the port.
2. Add the selected base data directory, then expansion content. Include game-specific postprocessing, such as Vacation resources and Route 66 artwork, in the appropriate game layer.
3. Add enabled global and game-specific autoload content in deterministic order. Keep legacy per-archive autoload behavior outside ordered mode. In ordered mode place automatic additions below explicit user sources.
4. Add the explicit sources from left to right. Index directory trees by relative path. Treat archives inside a directory as ordinary files unless named explicitly. This makes adding a final directory predictable and avoids double mounting.
5. Resolve ordinary virtual reads from the newest matching entry. Keep physical paths, local-only opens, group-zero reads and archive-only reads distinct. Do not let a working-directory file or a mod prefix silently bypass the ordered list. Keep saves, configuration, logs and other writes outside the resource index.

Use normalized separators and case-insensitive virtual keys consistent with Build. Preserve original spelling for diagnostics. Define a stable tie breaker for case variants within one directory and log ambiguities. Preserve GRP name limits and ZIP subdirectories. Keep the first occurrence of an identical normalized physical mount and report duplicates. Do not merge unrelated archives with the same basename.

## Implementation sequence

### 1. Capture the legacy baseline

- [ ] Convert the [existing collision probes](resources.md#observed-collision-results) into repeatable tests under `tests/`. Generate small synthetic GRPs, ZIPs and loose files with unique payloads. Assert the bytes read, including when the process starts in another directory.
- [ ] Cover normal, mod-prefixed, local-only, group-zero and archive-only opens. Compare enumeration with lookup. Record deliberate differences in legacy mode.
- [ ] Lock down argument validation and defaults in the [shared options code](../source/build/src/common.cpp) and port parsers. Test quoted paths, repeated options, missing operands and `+command` boundaries.

**Exit criterion:** All existing probes pass without a change to production load order.

### 2. Give each resource a stable identity

- [ ] Extend [VFS interfaces](../source/build/include/vfs.h), [lookup and enumeration](../source/build/src/vfs.cpp) and the [ZIP reader](../source/build/src/kplib.cpp). Store mount ID, source kind, origin, virtual key and exact member locator. Keep a chain of candidates per key for filtered reads and diagnostics.
- [ ] Reopen ZIP streams by archive and member identity when switching handles. The current name-only reopen can select a different copy. For GRPs retain group and entry indices. Open loose files through the chosen physical path.
- [ ] Build each mount in temporary storage. Publish it only after success. On failure discard partial entries and retain valid earlier mounts. Address the [archive handling review](review.md) here.
- [ ] Derive enumeration and the filesystem dump from the same index. Keep directory traversal bounded and avoid following directory cycles. Release entries and open streams on teardown.

**Exit criterion:** Reversing any pair of directory, GRP and ZIP sources reverses the winner. Alternating reads and seeks on two same-named members preserve their individual bytes. A failed mount leaves the prior winner intact.

### 3. Connect the four released ports

- [ ] Collect a per-run resource plan in shared code. Pass port-specific base selection and dependency callbacks from [Blood and NotBlood](../source/blood/common/common.cpp), [Rednukem](../source/rr/src/common.cpp) and [PCExhumed](../source/exhumed/src/common.cpp). Avoid a separate ordering implementation in each port.
- [ ] Wire the CLI contract into validation, help and diagnostics. Resolve source arguments independently of previously mounted archives. Support GRP, SSI, ZIP, PK3, PK4 and directories first. Retain existing game-specific DAT and ROM paths.
- [ ] Mount all explicit sources before the first game DEF pass. Remove working-directory changes from ordered ART loading. Audit direct filesystem reads for maps, music, campaign INIs, cutscenes and artwork.

**Exit criterion:** The same generated collision matrix passes on all four ports with autoload enabled and disabled. Launching without `-file` still passes step 1.

### 4. Preserve script and artwork semantics

- [ ] Keep required built-in definitions. Resolve the selected main DEF and ordered modules through the index. Preserve each port's early and late passes. Track modules per parser and pass so adding a second built-in file does not replay unrelated modules.
- [ ] Preserve DEF `loadgrp`. Resolve dependencies relative to their declaring source where supported, then through normal lookup. Place them below explicit overlays and above automatic content. Detect duplicate requests and cycles. Report unsupported nested archives explicitly.
- [ ] Keep Rednukem's [main CON followed by modules](../source/rr/src/gamedef.cpp). Verify includes and explicit main scripts inside archives. Add `-art` only after testing numbered ART, expansion replacements and explicit artwork before final DEF overrides.

**Exit criterion:** A DEF supplied only inside the last ZIP can execute early directives. Module order is observable and stable. Test Route 66, both Redneck games, Caribbean, Nuclear Winter, Duke64 and PowerSlave separately.

### 5. Integrate Blood dictionaries

- [ ] Keep system, GUI and sound dictionaries separate. Adapt the ordered index to named resources and typed numeric IDs. Preserve external registration, `rffdefineid` and explicit base replacements.
- [ ] Specify behavior for a replacement with the same name but a different ID, and for an ID-only collision. Never infer a numeric ID from an unrelated filename. Test both lookup routes and report the chosen dictionary in diagnostics.
- [ ] Test Blood and Cryptic Passage on both ports, including INIs inside archives, sound replacements and campaign-specific ART.

**Exit criterion:** A patch targeting a known ID reaches the intended resource through both applicable access paths. Unrelated resources and the other dictionaries remain unchanged.

### 6. Validate and roll out

- [ ] Run data-free tests on Windows x64 and Linux. Build all six targets after shared changes. Compare startup time, index memory and repeated resource opens for a base game, a large loose tree and several overlapping archives.
- [ ] Follow the [test matrix](testing.md) for disposable profiles and local FBuild fast-forward checks. Exercise DOS-compatible and enhanced suites without regenerating references. Verify mod selection does not change vanilla rules.
- [ ] Update [launch options](launch-options.md), [resource precedence](resources.md) and the [player guide](../README.md) with tested examples. Document which launcher workarounds can be retired after the equivalent commands pass. Keep legacy mode available.

**Release gate:** Ship ordered mode as an opt-in only after the released ports pass the relevant collision and game-specific checks. Keep unsupported features out of help. Do not change the default as part of this plan.

## Follow-up work

Consider `GAMEINFO.TXT`, automatic Blood INI selection, game filters, cumulative FBuild-specific definitions and additional archive formats separately. Explicit game and script selections should take precedence over inferred metadata. If metadata adds dependencies, carry them through to the final mount list and test the files actually opened.

## Raze reference

The design follows Raze revision `fa99ac629` for [argument collection](https://github.com/ZDoom/Raze/blob/fa99ac62924d5b2cbb67f46b932bd6acf8952b63/source/core/gamecontrol.cpp#L318-L460), [mount ordering](https://github.com/ZDoom/Raze/blob/fa99ac62924d5b2cbb67f46b932bd6acf8952b63/source/core/initfs.cpp#L329-L450) and [indexed lookup](https://github.com/ZDoom/Raze/blob/fa99ac62924d5b2cbb67f46b932bd6acf8952b63/source/common/filesystem/source/filesystem.cpp#L764-L820). FBuild deliberately retains DEF-driven dependencies and Blood dictionary selection. The proposed directory policy requires explicit archive operands instead of special handling for the final directory.
