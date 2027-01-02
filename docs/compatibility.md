# Compatibility checklist

These notes cover changes since the upstream base `af094bfa6`. Use `git log --oneline upstream/master..HEAD` for the current difference and `git log -p -- <path>` for implementation history.

### World Tour

The native profile uses the Steam release (app 434050) with Rednukem’s renderer and gameplay code. Use the original installation with the loose files intact. The launcher checks for all eight Episode 5 maps, six scripts and four additional ART files. The separate Atomic profile remains available with only the recognized GRP.

Native support includes English text, episode music, widescreen weapon art, mode-specific touchplates, Fireflies, the final boss and the Incinerator. Saves use `saves/rednukem/world-tour`. The Atomic profile shares ordinary Duke saves. Only Atomic supports DOS rules and DMO playback. World Tour EDMs require matching game scripts.

World Tour vanilla targets Gearbox build 386. Keep its gameplay stable even where DOS Duke differs. Use `VanillaMode()` to protect the original rules from enhancements. Use `DosVanillaMode()` only where a behavior is specific to the DOS executable. Do not route World Tour through the DOS movement, projectile or scripting branches merely because vanilla is enabled.

World Tour records the active single-player rules at the start of an EDM. Bit 2 of the demo header’s `synccompress` field marks enhanced World Tour recordings. Unmarked World Tour EDMs use the original Gearbox rules. Bits 0 and 1 retain their compression and seed meanings. Playback overrides the preference for that demo alone. Other games retain their existing format rules.

When choosing a skill, finish the voice line before the level clears sounds. Choose the voice set for the selected episode, which can differ from the level still active in the menu.

The [World Tour suite](../tests/demos/README.md#world-tour) checks all eight level starts and compares generated rooms with Gearbox observations. The Incinerator spends no ammo underwater and fires every 15 ticks while held on land. With both weapons on **0**, an empty Incinerator can switch to the Freezethrower. An empty Freezethrower follows the classic weapon preference list even when the Incinerator has fuel.

Palette 21 Overlords and Cycloid Emperors use half the usual rocket offsets and spread. Palette 22 uses full-size shots. Tests check the launch and impact, including Duke’s death tick. Near-wall hits also check decal placement and the random sequence used by the next script action.

Weapon cycling previews a choice for 26 ticks. Fire confirms it early. FBuild uses a fixed six-tick repeat interval for deterministic EDM playback. Gearbox can sample a held key on the sixth or seventh tick, so closely spaced repeats can select differently.

The regular and secret E5L4 exits and the E5L8 return are tested separately with the installed button settings in generated rooms. The full-strength Cycloid Incinerator and its stay-put variant are tested with the Devastator in generated arenas. A separate E5L7 check follows the kill through the exit countdown and verifies the return to the main menu. The retail campaign has not been played continuously through the final map. Gearbox’s renderer, normal maps, dynamic lighting, rewind, commentary playback, Steam achievements and Workshop integration are outside this implementation. Commentary markers are hidden. See [Gearbox comparison](../tests/demos/README.md#gearbox-comparison) for the distinction between translated demo loading and keyboard replay.

### Discovery, command lines and profiles

- The four published ports resolve config, logs, saves, demos, screenshots and caches through [AppProfile](../source/build/include/app_profile.h). Keep the launch directory independent of the [profile](../README.md#profiles-and-saves). Keep generated settings and user scripts separate. Load shared autoexec first and port-specific autoexec last. Do not restore implicit imports of legacy settings. Run `python tests/demos/profiles.py` with the four Windows release builds in `output/` for startup regression coverage.

- An empty Windows `InstallLocation` can coexist with a valid Steam installation. Search Steam libraries and app manifests, including secondary libraries. Check original Redneck Rampage's nested `Redneck` directory independently of Rides Again. Cover Blood Fresh Supply and Refreshed Supply, DOS PowerSlave and the different Duke releases.
- Linux discovery covers native, Flatpak and Snap Steam installations and GOG desktop entries. Preserve mixed-case DOS asset lookup, Windows-style map paths and custom profile locations.
- NBlood, Rednukem and PCExhumed display filenames without folder paths in their Windows launchers. Keep same-named files independently selectable. NotBlood retains its original INI paths, mod directory selection and Quick Start checkbox.
- NBlood, NotBlood, Rednukem and PCExhumed honor `-nosetup` with no existing configuration. All four ports use `-nologo` to skip intros and reject legacy aliases. `-nodemo` suppresses automatic playback, including demos that reference missing maps. Explicitly requested demos must still run.
- Test from a different working directory with spaces, non-ASCII characters and long filenames. Cover absolute archives, maps, Duke64 ROMs, mod folders, custom configuration names and relative paths after directory changes. Avoid fixed-size path truncation.
- PCExhumed loads loose campaign data and archives via `-game_dir`. Both Blood ports find resources beside external campaigns and read external CDU files. Rednukem handles add-on artwork without freeing invalid memory.

### Saves, menus and controls

- All four published ports support isolated `-savedir` folders. Create missing directories and report unusable paths. Use disposable profiles for tests.
- Keep `nblood.pk3` and `notblood.pk3` independent. Check both extraction orders, the sibling archive in a mod directory, and separate configs, bindings and logs. Use separate campaign folders for each port. Only use a dedicated `-savedir` to test known legacy NotBlood saves. Never move saves based on the filename alone.
- In NBlood, NotBlood and Rednukem, manually save, quicksave twice, then reload the manual slot. Load Game lists quicksaves first and includes autosaves. Save Game must only offer new and existing manual saves. Manual saves and autosaves must survive. In both Blood ports, F9 loads only the quicksave and opens Load Game when it is missing. NotBlood separately offers to restore the latest save on death.
- NBlood previews show the saved gameplay frame and correct name even with gaps in the list. Older saves without previews remain loadable. Test both cancellation and confirmation of Delete in NBlood, NotBlood and PCExhumed. Both Blood ports use a scrolling list. Preserve the ten original manual files, the quicksave and NotBlood's two autosaves. Additional manual files use `manualNNNN.sav`. Their shared preview buffer is not their file identity. Check selection, foreign-save protection and death restores after scrolling.
- Run `python -B tests/demos/menus.py` from a Windows build shell with the local Blood, Duke and PowerSlave fixtures. It builds a disposable SDL input driver, tests all four ports on a private desktop and keeps screenshots and logs under `tests/demos/_work/`. It checks the shared Game, Display, Sound and Control Setup order, returning from Game Setup, HUD and View navigation, reset confirmation and cancellation, scrolling beyond ten saves, overwrite prompts, loading and deletion. Run the standalone `tests/menu_binding.cpp` test with the Build and MACT include paths for key, button and axis conflict handling.
- PCExhumed has Options on title and pause screens, with game lettering and frames, video Apply and rollback, display, sound, keyboard, mouse and controller settings. Each distinct press skips one startup sequence. Check the publisher and developer logos, the intro movie and the skull separately. Holding a button must not skip the next sequence.
- Rednukem tracks the last equipped weapon, handles Alt Weapon and cycles Duke64 alternate ammo in both directions, including wheel previews. Check the OpenGL requirement for Duke64.

### Game-specific regressions

- Route 66 is selectable using original files. Preserve Linux map and artwork lookup, incompatible demo suppression, and ending playback even with a silent or damaged VOC.
- Redneck music can stream from `REDNECK.gog` and `RRRAGAIN.gog`. Replacement tracks take priority. Keep read-ahead and stop the radio for ending dialogue.
- With music enabled, automatic Redneck demos start silent. After a fresh launch, starting either episode or loading a save starts track 02. Starting another game advances the track. Loading while the radio is playing keeps the current track, independent of what played when the save was written.
- Rednukem hides multiplayer-only episodes in single player and restores the loaded map's best time. Check Billy Ray's fullbright firing frames and texture preload progress. Rides Again fixes cover difficulty names in saves and vehicle duplication in enhanced mode.
- Witchaven's final boss must drop the exit pentagram on difficulty four. Shared display timing falls back to 60 Hz when SDL reports an unknown refresh rate.

### Demo compatibility

- Use [the shared mode policy](../source/build/include/vanilla.h) and each port’s `VanillaMode()` for simulation changes. Keep file I/O, playback controls, attract screens and save protection tied to actual recording or playback. Never write a demo override back to the profile.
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

## Cross-port UI

Keep Game, Display, Sound and Control Setup in the same order. Group HUD and View separately. Use the same Mode choices and keep Classic Scale next to the software renderer. Preserve per-game fonts, artwork and selection colors. Check long labels, disabled items, controller axes, keyboard focus after confirmation and navigation with a mouse. Compare screenshots at 4:3 and widescreen. See [local testing](testing.md) for the distinction between UI and simulation checks.
