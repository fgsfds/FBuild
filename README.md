# FBuild

FBuild is a fork of [NBlood](https://github.com/NBlood/NBlood) with AI-assisted bugfixes and QoL improvements.

## Getting started

Download the [Windows x64 release](https://github.com/fgsfds/FBuild/releases/latest) for your game and extract it to a writable folder. You’ll need your own game data.

| Download | Games |
| --- | --- |
| **NBlood** | Blood and Cryptic Passage, with a focus on the DOS games |
| **NotBlood** | Blood and Cryptic Passage with extra gameplay options, mutators and multiplayer modes |
| **Rednukem** | Duke Nukem 3D including World Tour, Duke Nukem 64, Redneck Rampage, Route 66, Rides Again, NAM and WWII GI |
| **PCExhumed** | The DOS versions of PowerSlave and Exhumed |

See [resource loading and override order](docs/resources.md) for game directories, loose files, add-on archives and autoload.

### Choosing a Blood port

Extract `notblood_win64_*.zip` and run `notblood.exe` to play [NotBlood](https://github.com/clipmove/NotBlood). Keep `notblood.pk3` beside it. You can install it on its own or alongside NBlood. Both can use the same Blood game files. For multiplayer, use the same port and a compatible version on every machine.

### Duke Nukem 3D World Tour

The Steam installation provides two launcher choices. No stopgap pack or file changes are needed.

- **Duke Nukem 3D: Atomic Edition (WT)** runs the classic four episodes from the installed GRP. Choose this for Atomic mods and DOS demos. Rednukem ignores the World Tour installation’s loose scripts and extra artwork.
- **Duke Nukem 3D: 20th Anniversary World Tour** uses the retail scripts, maps, art and audio, including Alien World Order. Press **0** to switch between the Freezethrower and Incinerator. This mode has separate saves. Vanilla Mode follows the Gearbox release, including its weapon and enemy behavior.

See [World Tour compatibility](docs/compatibility.md#world-tour) for limitations.

### Launch options

See the [command-line tables by port and game](docs/launch-options.md) for arguments, examples and restrictions. NBlood, NotBlood, Rednukem and PCExhumed list their compiled options with `-help`. Use one dash and a separate value. Quote paths containing spaces. Unknown options, missing values and conflicting modes exit with code 2.

```text
rednukem -nosetup -nologo -nodemo -game_dir "D:\Games\Redneck Rampage" -grp "My Addon.grp"
nblood -ini BLOOD.INI -episode 1 -level 2 -skill 2
pcexhumed -cfg "My settings.cfg" -playback run.vcr
```

Legacy aliases are removed. Use `-nologo` to skip intros and `-nodemo` to skip automatic demos. Use `-grp`, `-path`, `-def` and `-defmodule` for extra archives, search paths, definitions and definition modules. Rednukem also accepts `-con` and `-conmodule`. Episode and level numbers start at 1.

### Options

All four ports start with the same four menus. Player Setup follows them in the Blood ports and Rednukem.

| Menu | Where to look |
| --- | --- |
| Game Setup | Gameplay settings appear directly alongside Vanilla Mode where supported. In NotBlood, open Mutators for Fast Weapon Switch when Vanilla Mode is off. |
| Display Setup | HUD Setup, View Setup, Color Correction, Video Mode and, where available, Renderer Setup. |
| Sound Setup | Sound and music switches, volumes and mute when unfocused come before Device Setup. |
| Control Setup | Keyboard, Mouse and Controller Setup each have their own bindings and reset actions. NotBlood also has Radial Setup. |

### Controls and screenshots

Open **Show Console** to enter [console commands](docs/console.md), inspect [settings and ranges](docs/console-variables.md) or [bind game actions](docs/console-actions.md). The tables show availability by port and game.

**Q** recalls the last weapon. **V** selects an alternate weapon where supported, including Blood’s explosives. **X** uses alternate fire where available. Rednukem’s Quick Kick moves to **Z**. Select either key column with Left or Right. Press Enter to bind a key or Delete to clear only that column. Moving a key from another action requires confirmation. Custom commands stay protected. Keyboard Setup asks before restoring modern or classic defaults and stays open afterward. Mouse and controller menus ask before moving an assigned action or replacing a custom mouse command. Press Escape to cancel. In PCExhumed, use the arrows to choose an action and Enter to apply it.

**F12** saves a timestamped PNG. The console also accepts `screenshot tga`. The game reports success or failure, and captures taken in the same second get separate filenames.

### Display and audio

Sound Setup offers output device selection and an option to mute mixed audio while the game is unfocused. Choose **Device Setup** and select **Apply Changes** to switch outputs. Backing out discards pending device changes. Volume changes take effect immediately. If the selected output is missing, the game tries the system default and retains your preference. External MIDI devices use their own output settings.

HUD Setup controls status indicators, messages and other overlays. View Setup controls field of view and camera motion where supported. Renderer Setup groups available visual effects and texture options. Both Blood ports use maximum detail.

Widescreen correction is always enabled, including for profiles that previously disabled it. The Video Mode menus share a Mode selector (Windowed, Borderless, Fullscreen), monitor selection, maximum refresh rate, VSync and frame limits. Auto follows the display refresh rate for the frame limit and removes the maximum refresh cap. Classic scaling lowers the internal software rendering resolution.

After applying a display mode in the video menu, press Enter to keep it or Escape to revert. The previous mode returns automatically after 15 seconds without confirmation.

### Profiles and saves

Explicit game or campaign options take priority over launcher selections and do not replace your remembered choice. Otherwise the launcher can override the last loaded selection. If that installation disappears, the port tries its default game, then another discovered game. A missing explicit game stops startup.

Use `-listgames` to print the discovered games or campaigns and exit before the launcher. An asterisk marks the current selection. Use `-diagnostics` for profile paths, unresolved candidates, the configured renderer and available audio outputs. These reports may contain personal folder names.

Use `-safe -nosetup` to start with defaults if a graphics setting or startup script prevents launch. Safe mode requests a 640x480 window using the classic renderer. Duke Nukem 64 still requires OpenGL. This skips the configuration, generated bindings and both autoexecs for one session. Changes to settings during that session are discarded. Saves and screenshots still use the selected profile.

Only the first running instance of a configuration saves settings. Other instances can play with temporary changes. The empty `.lock` file beside the generated settings may remain after exit. Its presence alone does not block future writes.

Windows uses the executable directory by default. Linux uses `$XDG_CONFIG_HOME/fbuild` or `~/.config/fbuild`. Use `-portable` to write beside the executable or `-profile <dir>` to select another root. For example, `rednukem -profile .` uses the launch directory. The old marker files and `-usecwd` no longer select a profile.

| Profile folder | Contents | Override |
| --- | --- | --- |
| `config/` | `<port>.cfg`, `<port>_cvars.cfg` and startup scripts | `-configdir <dir>` |
| `logs/` | `<port>.log` and separate logs for concurrent launches | `-logdir <dir>` |
| `saves/<port>/<campaign>/` | Saved games or PowerSlave progress | `-savedir <dir>` |
| `screenshots/<port>/` | Screenshots | `-screenshotdir <dir>` |
| `demos/<port>/` | User recordings | `-demodir <dir>` |
| `cache/<port>/` | Group and texture caches | |

The port name is `nblood`, `notblood`, `rednukem` or `pcexhumed`. Directory overrides select the exact destination. Relative paths resolve from the launch directory. Use `-cfg <file>` to choose a configuration file and place its generated `_cvars.cfg` beside it. The port loads generated settings, then `config/autoexec.cfg`, then `config/<port>_autoexec.cfg`.

In NBlood and NotBlood, choose **New Save Game** to create a manual save. Type a name or accept the map title. Both menus scroll through existing saves with the arrow keys or mouse wheel. Home and End jump to the first and last entries. Page Up and Page Down move by one screen. Delete asks for confirmation. The original ten manual slots still work, and additional saves use separate files.

Save menus show local modification times and the saved map, difficulty and screenshot where available. PowerSlave lists the names of its five campaign slots under the original logo.

FBuild leaves older files in place. To use older saves, select the same campaign and point `-savedir` to a folder containing only saves from that port. The two Blood ports use similar filenames.

### Vanilla mode and demos

Choose **Options → Game Setup → Vanilla Mode** for the original single-player rules. DOS games follow their DOS release. **World Tour** follows Gearbox’s release, even where it differs from DOS Duke. Turn Vanilla Mode off for the port’s enhancements. Both of NotBlood’s previous vanilla settings now include DOS mouse look.

Playback automatically selects the recorded rules and leaves your single-player setting unchanged.

| Port | Vanilla recording | Enhanced recording |
| --- | --- | --- |
| NBlood and NotBlood | `.dem` | `.edm` |
| Rednukem DOS games | `.dmo` | `.edm` |
| Rednukem World Tour | `.edm` with Vanilla Mode on | `.edm` with Vanilla Mode off |
| PCExhumed | `.vcr` | `.edm` |

Use `-record <file>` and start a new game. The extension selects the format. World Tour stores the active rules in its EDM header. Use Atomic Edition (WT) for DOS DMOs. Use `-playback <file>` with the same game and campaign. For example, `pcexhumed -record run.edm` and `pcexhumed -playback run.edm` use `demos/pcexhumed/run.edm`. Supplying a directory in the filename selects that path. Existing recordings are protected against overwriting. `-nodemo` skips automatic demos and still allows explicit playback.

Enhanced recordings use each port's own format. Play them with the same port and a compatible build, including when switching between NBlood and NotBlood. Duke Nukem 64 has no DOS format.

NBlood also recognizes its earlier enhanced recordings by their header.

## Changelog compared with upstream NBlood

### Finding and launching games

- **Game detection.** FBuild searches all Steam libraries, even when Windows has no installation path on record. It recognizes more editions of Duke Nukem 3D, both Redneck Rampage games, both Witchaven games, and the DOS files bundled with Blood: Fresh Supply, Blood: Refreshed Supply and PowerSlave.
- **Windows launchers.** NBlood, Rednukem and PCExhumed show filenames without folder paths. Same-named files remain independently selectable. NotBlood keeps its original launcher with Quick Start.
- **Startup options.** NBlood, NotBlood, Rednukem and PCExhumed honor `-nosetup` on the first run. Use `-nologo` to skip startup sequences. The `-nodemo` option skips automatic demos that could crash on missing maps. You can still play a demo explicitly.

### Saves and profiles

- **Quicksaves** appear at the top of Load Game in NBlood, NotBlood and Rednukem. Save Game lists only manual saves. In both Blood ports, F6 saves to that slot and F9 loads it. With no quicksave, F9 opens the Load Game menu. Manual saves and autosaves stay intact.
- **Save menus** in NBlood and NotBlood show gameplay screenshots and the correct names even when some slots are empty. The date appears above the map title and difficulty at the bottom of the screen. Older saves still load without previews. All four released ports let you delete saves by pressing **Delete** and confirming.
- **Campaign saves** are separated by port and campaign automatically. PowerSlave keeps its progress slots.

### Mods and Linux support

- **Custom campaigns.** PCExhumed loads loose files and archives from `-game_dir`. Both Blood ports find resources beside external campaign files and open external CDU files. Rednukem loads add-on artwork without crashing.
- **File paths.** Games handle absolute paths, spaces, quotes, non-English characters and long filenames more reliably. Changing folders no longer breaks relative search paths.
- **Linux.** FBuild finds native, Flatpak and Snap Steam installations, reads GOG shortcuts more reliably and respects custom profile locations. It also recognizes mixed-case DOS filenames and Windows-style map paths.

### Redneck Rampage and Rides Again

- Third-person view automatically hides the first-person weapon. Loading a save in J. Cluck’s restores the chicken plant switch.
- **Route 66** appears in the launcher and runs from its original files, including maps and artwork on Linux. It skips incompatible demos and plays the correct ending even if a sound is silent or damaged.
- **Music** plays directly from the original GOG disc images, with replacement tracks taking priority. FBuild reads ahead to reduce pauses and stops the radio for ending dialogue.
- **Radio playback** follows DOS behavior. Automatic demos stay silent unless you start the radio. With music enabled, starting or loading a game after launch plays track 02 in either episode. Starting another game advances the track, while loading a save keeps the current song playing.
- **Gameplay and menus.** Single-player menus hide multiplayer-only episodes. Rides Again shows the correct difficulty in saves. Enhanced play fixes duplicate motorcycles and boats. Vanilla mode reproduces the original duplication when a vehicle occupies the first sprite slot. Both games restore Billy Ray’s bright firing animation and show loading progress during level changes.

### PowerSlave and Exhumed

- Open **Options** from the title or pause menu to change video, sound, keyboard, mouse and controller settings. Select **Apply Changes** to try a new video mode. The old mode returns if you do not confirm.
- Each new key, mouse or controller press skips one startup sequence. You can skip either logo, the intro movie or the skull independently.

### Other gameplay fixes

- **NBlood and NotBlood** let you steer while jumping out of deep water in enhanced mode. On E4M3, hold Forward and Jump against the underwater ledge to reach the shallows. Vanilla mode still requires momentum.

- **Rednukem** handles Alt Weapon and Last Weapon correctly and restores the right map’s best time when loading a save.
- **Duke Nukem 64** restores level-entry equipment and health on single-player retries. Older saves without an entry snapshot retain pistol starts. The HUD counts remaining enemies the same way as the results screen. The weapon wheel and its preview include alternate ammo in both directions. Linux users can launch ROMs by absolute path and get a clear message when OpenGL is required.

### Demo playback and recording

- **Duke Nukem 3D** plays the final input in DOS demos. Projectile aim, explosions, water movement, multiplayer switches and respawns now follow the original game during playback.
- **Rednukem recordings** play and rewind through snapshots. Older recordings with damaged snapshots replay from the original inputs.
- **Nuclear Winter** no longer treats E2L7 scenery as Duke Nukem 64 characters, keeping the demo in sync.
- **NAM** reproduces DOS airstrike movement, sniper rifle timing, leaning and sprite effects during demo playback.
- **WWII GI** demos use the original Colt firing pattern, lean angles and debris behavior.
- **Redneck Rampage and Rides Again** follow DOS weapon, collision and pickup rules during playback. Hidden skies no longer trigger thunder in Redneck Rampage. Rides Again also reproduces vehicle movement and debris.
- **Demo recording** supports DOS and enhanced formats across all four ports and protects existing recordings.
- **NBlood and NotBlood** use the same DOS aiming, enemy reactions and crowded collisions in vanilla play and original Blood demos.
- **PowerSlave recording** keeps turns made between updates and records one frame per game tick.
- **PowerSlave playback** keeps enemies, grenades and level effects in sync with DOS. The original demo picks up the Power Key at the correct time.

### Stability and releases

- FBuild falls back to 60 Hz if the display reports no refresh rate, preventing a freeze.
- Windows x64 and Linux builds cover NBlood, NotBlood, Rednukem, PCExhumed and the experimental Witchaven and TekWar ports. Releases include the four Windows x64 ports listed above.
- The standalone EDuke32, VoidSW and KenBuild programs and bundled editors have been removed. Steam game discovery still works without Steamworks.

## Building from source

Run GNU Make from the repository root. The default build produces NBlood, NotBlood, Rednukem and PCExhumed. Add `witchaven tekwar` to the `all` target to build the two experimental ports as well.

| Platform | Prerequisites | Build all six |
| --- | --- | --- |
| Windows x64 | MSYS2 MINGW64 with Git, GNU Make and the x86_64 GCC toolchain | `make -j4 all witchaven tekwar SDLCONFIG= LTO=0` |
| Ubuntu | `sudo apt install build-essential libflac-dev libvpx-dev libgtk2.0-dev libsdl2-dev` | `make -j4 all witchaven tekwar` |

Run the executables from `output/`. Make copies each port’s PK3 there and stores intermediate files in `output/obj/`. For a single game, replace `all witchaven tekwar` with [its Make target](docs/development.md#find-the-right-code). VS Code’s debug configurations build the selected port and launch it from `output/`. Start VS Code with Make, GCC and GDB on your `PATH`.

`make clean` removes the executables for your platform, the copied PK3 files and build intermediates. It leaves your settings, saves, recordings and other game data in `output/` intact. Keep personal files outside `output/obj/`.

## Demo tests

The [local demo suite](tests/demos/README.md) runs all four released ports in fast-forward. The DOS suite compares vanilla play with fixed results from the original games. The enhanced suite plays [136 native EDMs](tests/demos/enhanced/edm/) against separately reviewed results, including [78 Rednukem recordings](tests/demos/enhanced/edm/rednukem/) across seven games and expansions. Run `python tests/demos/run.py audit` without game data. Live playback requires your own game files. The separate [World Tour tests](tests/demos/README.md#world-tour) check vanilla play and 85 frozen EDMs against the original Gearbox game.

## Credits and licenses

See the [original contributors](AUTHORS.md), [NotBlood credits](source/notblood/AUTHORS.md), [Build license](package/common/buildlic.txt) and [GNU GPL v2](package/common/gpl-2.0.txt).
