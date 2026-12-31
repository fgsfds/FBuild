# FBuild

FBuild is a fork of [NBlood](https://github.com/NBlood/NBlood) with AI-assisted bugfixes and QoL improvements.

## Getting started

Download the [Windows x64 release](https://github.com/fgsfds/FBuild/releases/latest) for your game and extract it to a writable folder. You’ll need your own game data.

| Download | Games |
| --- | --- |
| **NBlood** | Blood and Cryptic Passage, with a focus on the DOS games |
| **NotBlood** | Blood and Cryptic Passage with extra gameplay options, mutators and multiplayer modes |
| **Rednukem** | Duke Nukem 3D, Duke Nukem 64, Redneck Rampage, Route 66, Rides Again, NAM and WWII GI |
| **PCExhumed** | The DOS versions of PowerSlave and Exhumed |

### Choosing a Blood port

Extract `notblood_win64_*.zip` and run `notblood.exe` to play [NotBlood](https://github.com/clipmove/NotBlood). Keep `notblood.pk3` beside it. You can install it on its own or alongside NBlood. Both can use the same Blood game files. For multiplayer, use the same port and a compatible version on every machine.

NotBlood keeps its own settings in `notblood.cfg` and saves in `notblood-saves` under its active profile or working directory. Custom campaigns get their own subfolders. NBlood keeps its existing saves and settings.

To use **older NotBlood saves**, back them up and copy only known NotBlood files into a separate folder. Launch the same campaign with the same INI name and path, for example `notblood.exe -savedir "D:\Games\NotBlood saves"`. Keep using that option to save there. Both ports use similar filenames, so keep each port's saves separate. FBuild leaves old files in place.

### Vanilla mode and demos

Choose **Options → Game Setup → Vanilla Mode** to use the original DOS gameplay rules in single player. Turn it off to use the port’s enhancements. Rednukem offers this setting for its DOS games. Both of NotBlood’s previous vanilla settings now include DOS mouse look.

Demos select the rules automatically while recording or playing. Your single-player setting stays the same.

| Port | DOS rules | Enhanced rules |
| --- | --- | --- |
| NBlood | Original Blood DEM | Native NBlood DEM |
| NotBlood | Blood 1.21 DEM | — |
| Rednukem | Original DMO | Native EDM |
| PCExhumed | PowerSlave VCR | — |

NBlood reads the header to tell the two kinds of `.dem` files apart.

## Changelog compared with upstream NBlood

### Finding and launching games

- **Game detection.** FBuild searches all Steam libraries, even when Windows has no installation path on record. It recognizes more editions of Duke Nukem 3D, both Redneck Rampage games, both Witchaven games, and the DOS files bundled with Blood: Fresh Supply, Blood: Refreshed Supply and PowerSlave.
- **Windows launchers.** NBlood, Rednukem and PCExhumed show filenames without folder paths. Same-named files remain independently selectable. NotBlood keeps its original launcher with Quick Start.
- **Startup options.** NBlood, NotBlood, Rednukem and PCExhumed honor `-nosetup` on the first run. Rednukem respects `-quick` and `-nologo` in both Redneck games. Its new `-nodemo` option skips automatic demos that could crash on missing maps. You can still play a demo explicitly.

### Saves and profiles

- **Quicksaves** have their own top slot in NBlood, NotBlood and Rednukem. In both Blood ports, F6 saves to that slot and F9 loads it. With no quicksave, F9 opens the Load Game menu. Manual saves and autosaves stay intact.
- **Save menus** in NBlood and NotBlood show gameplay screenshots and the correct names even when some slots are empty. Older saves still load without previews. NBlood, NotBlood and PCExhumed let you delete saves by pressing **Delete** and confirming.
- **Campaign saves** can be kept separate with `-savedir` in NBlood, NotBlood, Rednukem and PCExhumed. The ports create missing folders and warn about unusable paths.

### Mods and Linux support

- **Custom campaigns.** PCExhumed loads loose files and archives from `-game_dir`. Both Blood ports find resources beside external campaign files and open external CDU files. Rednukem loads add-on artwork without crashing.
- **File paths.** Games handle absolute paths, spaces, quotes, non-English characters and long filenames more reliably. Changing folders no longer breaks relative search paths.
- **Linux.** FBuild finds native, Flatpak and Snap Steam installations, reads GOG shortcuts more reliably and respects custom profile locations. It also recognizes mixed-case DOS filenames and Windows-style map paths.

### Redneck Rampage and Rides Again

- **Route 66** appears in the launcher and runs from its original files, including maps and artwork on Linux. It skips incompatible demos and plays the correct ending even if a sound is silent or damaged.
- **Music** plays directly from the original GOG disc images, with replacement tracks taking priority. FBuild reads ahead to reduce pauses and stops the radio for ending dialogue.
- **Radio playback** follows DOS behavior. Automatic demos stay silent unless you start the radio. With music enabled, starting or loading a game after launch plays track 02 in either episode. Starting another game advances the track, while loading a save keeps the current song playing.
- **Gameplay and menus.** Single-player menus hide multiplayer-only episodes. Rides Again shows the correct difficulty in saves. Enhanced play fixes duplicate motorcycles and boats. Vanilla mode reproduces the original duplication when a vehicle occupies the first sprite slot. Both games restore Billy Ray’s bright firing animation and show loading progress during level changes.

### PowerSlave and Exhumed

- Open **Options** from the title or pause menu to change video, sound, keyboard, mouse and controller settings. Select **Apply Changes** to try a new video mode. The old mode returns if you do not confirm.
- Each new key, mouse or controller press skips one startup sequence. You can skip either logo, the intro movie or the skull independently.

### Other gameplay fixes

- **Rednukem** handles Alt Weapon and Last Weapon correctly and restores the right map’s best time when loading a save.
- **Duke Nukem 64** includes alternate ammo in both directions of the weapon wheel and its preview. Linux users can launch ROMs by absolute path and get a clear message when OpenGL is required.

### Demo playback and recording

- **Duke Nukem 3D** plays the final input in DOS demos. Projectile aim, explosions, water movement, multiplayer switches and respawns now follow the original game during playback.
- **Rednukem recordings** play and rewind through snapshots. Older recordings with damaged snapshots replay from the original inputs.
- **Nuclear Winter** no longer treats E2L7 scenery as Duke Nukem 64 characters, keeping the demo in sync.
- **NAM** reproduces DOS airstrike movement, sniper rifle timing, leaning and sprite effects during demo playback.
- **WWII GI** demos use the original Colt firing pattern, lean angles and debris behavior.
- **Redneck Rampage and Rides Again** follow DOS weapon, collision and pickup rules during playback. Hidden skies no longer trigger thunder in Redneck Rampage. Rides Again also reproduces vehicle movement and debris.
- **NBlood recording** picks an unused filename and preserves every command in new demos, including weapon changes and turns.
- **NBlood and NotBlood** use the same DOS aiming, enemy reactions and crowded collisions in vanilla play and original Blood demos.
- **PowerSlave recording** keeps turns made between updates and records one frame per game tick.
- **PowerSlave playback** keeps enemies, grenades and level effects in sync with DOS. The original demo picks up the Power Key at the correct time.

### Stability and releases

- FBuild falls back to 60 Hz if the display reports no refresh rate, preventing a freeze.
- Windows x64 and Linux builds cover NBlood, NotBlood, Rednukem, PCExhumed and the experimental Witchaven and TekWar ports. Releases include the four Windows x64 ports listed above.
- The standalone EDuke32, VoidSW and KenBuild programs and bundled editors have been removed. Steam game discovery still works without Steamworks.

## Demo tests

The [local demo suite](tests/demos/README.md) runs all four released ports in fast-forward. The DOS suite compares vanilla play with fixed results from the original games. The enhanced suite checks port-specific gameplay against separately reviewed results. Run `python tests/demos/run.py audit` without game data. Live playback requires your own game files.

## Credits and licenses

See the [original contributors](AUTHORS.md), [NotBlood credits](source/notblood/AUTHORS.md), [Build license](package/common/buildlic.txt) and [GNU GPL v2](package/common/gpl-2.0.txt).
