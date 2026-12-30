# FBuild

FBuild is a fork of [NBlood](https://github.com/NBlood/NBlood) with AI-assisted bugfixes and QoL improvements.

## Getting started

Download the [Windows x64 release](https://github.com/fgsfds/FBuild/releases/latest) for your game and extract it to a writable folder. You’ll need your own game data.

| Download | Games |
| --- | --- |
| **NBlood** | Blood and Cryptic Passage |
| **Rednukem** | Duke Nukem 3D, Duke Nukem 64, Redneck Rampage, Route 66, Rides Again, NAM and WWII GI |
| **PCExhumed** | The DOS versions of PowerSlave and Exhumed |

## Changelog compared with upstream NBlood

### Finding and launching games

- **Game detection.** FBuild searches all Steam libraries, even when Windows has no installation path on record. It recognizes more editions of Duke Nukem 3D, both Redneck Rampage games, both Witchaven games, and the DOS files bundled with Blood: Fresh Supply, Blood: Refreshed Supply and PowerSlave.
- **Windows launchers.** All five launchers share a larger window size. Game lists show up to 16 entries at once and hide folder paths. Games with identical filenames remain separately selectable.
- **Startup options.** NBlood, Rednukem and PCExhumed honor `-nosetup` on the first run. Rednukem respects `-quick` and `-nologo` in both Redneck games. Its new `-nodemo` option skips automatic demos that could crash on missing maps. You can still play a demo explicitly.

### Saves and profiles

- **Quicksaves** have their own slot at the top of the list in NBlood and Rednukem. Manual saves and autosaves stay intact.
- **Save menus** in NBlood show gameplay screenshots and the correct names even when some slots are empty. Older saves still load without previews. NBlood and PCExhumed let you delete saves by pressing **Delete** and confirming.
- **Campaign saves** can be kept separate with `-savedir` in NBlood, Rednukem and PCExhumed. The ports create missing folders and warn about unusable paths.

### Mods and Linux support

- **Custom campaigns.** PCExhumed loads loose files and archives from `-game_dir`. NBlood finds resources beside external campaign files and opens external CDU files. Rednukem loads add-on artwork without crashing.
- **File paths.** Games and editors handle absolute paths, spaces, quotes, non-English characters and long filenames more reliably. Playtests preserve launch arguments, and changing folders no longer breaks relative search paths.
- **Linux.** FBuild finds native, Flatpak and Snap Steam installations, reads GOG shortcuts more reliably and respects custom profile locations. It also recognizes mixed-case DOS filenames and Windows-style map paths.

### Redneck Rampage and Rides Again

- **Route 66** appears in the launcher and runs from its original files, including maps and artwork on Linux. It skips incompatible demos and plays the correct ending even if a sound is silent or damaged.
- **Music** plays directly from the original GOG disc images, with replacement tracks taking priority. FBuild reads ahead to reduce pauses and stops the radio for ending dialogue.
- **Radio playback** follows DOS behavior. Automatic demos stay silent unless you start the radio. With music enabled, starting or loading a game after launch plays track 02 in either episode. Starting another game advances the track, while loading a save keeps the current song playing.
- **Gameplay and menus.** Single-player menus hide multiplayer-only episodes. In Rides Again, mounting a vehicle no longer creates a duplicate, and saves display the correct difficulty. Both games restore Billy Ray’s bright firing animation and show loading progress during level changes.

### Other gameplay fixes

- **Rednukem** handles Alt Weapon and Last Weapon correctly and restores the right map’s best time when loading a save.
- **Duke Nukem 64** includes alternate ammo in both directions of the weapon wheel and its preview. Linux users can launch ROMs by absolute path and get a clear message when OpenGL is required.

### Stability and releases

- FBuild falls back to 60 Hz if the display reports no refresh rate, preventing a freeze.
- Releases include Windows x64 builds only. Linux builds still run as checks. macOS and 32-bit Windows builds are disabled.

## Credits and licenses

See the [original contributors](AUTHORS.md), [Build license](package/common/buildlic.txt) and [GNU GPL v2](package/common/gpl-2.0.txt).
