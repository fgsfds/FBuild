# NBlood / Rednukem / PCExhumed
Reverse-engineered ports of Build games using EDuke32 engine technology and development principles

## NBlood
Blood port based on EDuke32.

<img width="320" height="240" alt="screenshot" src="https://github.com/user-attachments/assets/f517d412-ac7f-4002-ab47-35e41bab9f26" />

### Installing
If you have a digital copy of Blood installed, such as from Steam or GOG, no installation is necessary! Otherwise:

1. Extract NBlood to a new directory
2. Copy the following files from Blood 1.21 to NBlood folder:
   * BLOOD.INI
   * BLOOD.RFF
   * BLOOD000.DEM, ..., BLOOD003.DEM (optional)
   * CP01.MAP, ..., CP09.MAP (optional, Cryptic Passage)
   * CPART07.AR_ (optional, Cryptic Passage)
   * CPART15.AR_ (optional, Cryptic Passage)
   * CPBB01.MAP, ..., CPBB04.MAP (optional, Cryptic Passage)
   * CPSL.MAP (optional, Cryptic Passage)
   * CRYPTIC.INI (optional, Cryptic Passage)
   * CRYPTIC.SMK (optional, Cryptic Passage)
   * CRYPTIC.WAV (optional, Cryptic Passage)
   * GUI.RFF
   * SOUNDS.RFF
   * SURFACE.DAT
   * TILES000.ART, ..., TILES017.ART
   * VOXEL.DAT

3. Optionally, if you want to use CD audio tracks instead of MIDI, provide FLAC/OGG recordings in following format: bloodXX.flac/ogg, where XX is track number. Make sure to enable Redbook audio option in sound menu.
4. Optionally, if you want cutscenes and you have the original CD, copy the `movie` folder into NBlood's folder (the folder itself too).
If you have the GOG version of the game, do the following:
   * make a copy of `game.ins` (or `game.inst`) named `game.cue`
   * mount the `.cue` as a virtual CD (for example with `WinCDEmu`)
   * copy the `movie` folder from the mounted CD into NBlood's folder
5. Launch NBlood (on Linux, to play Cryptic Passage, launch with the `-ini CRYPTIC.INI` parameter)

### Notes
NBlood now uses nblood_cvars.cfg instead of settings.cfg. Please rename your settings.cfg if you need to retain settings from a previous version.

## PCExhumed
A port of the PC version of Exhumed based on EDuke32.

<img width="320" height="240" alt="screenshot" src="https://github.com/user-attachments/assets/43ec8959-a6e6-4d8c-a4a9-3d3f9f08d65a" />

### Installing
If you have a digital copy of PowerSlave (DOS Classic Edition) installed, such as from Steam or GOG, no installation is necessary! Otherwise:

1. Extract PCExhumed to a new directory.
2. Copy the following files from the PC retail version of Exhumed or Powerslave (Exhumed preferred), or the Powerslave demo available at http://www.jonof.id.au/build.games/ps. Beta, pre-release or other demo versions not supported.

   * STUFF.DAT
   * DEMO.VCR
   * BOOK.MOV

3. Recommended (but optional) - Add the games CD audio tracks as OGG files in the format exhumedXX.ogg or trackXX.ogg (where XX is the track number) to the same folder as
   pcexhumed.exe. The game includes tracks 02 to 19.
   These will provide the game with its music soundtrack and add storyline narration by the King Ramses NPC.

4. Launch PCExhumed.

Each new key, mouse or controller press skips one startup sequence. You can skip either logo, the intro movie or the skull independently.

### Notes
Demo playback is not yet working.

### Adjusting settings
Open **Options** from the title or pause menu to change video, sound, keyboard, mouse and controller settings. Select **Apply Changes** to try a new video mode. The old mode returns if you do not confirm.

To invert the mouse, add the line 'in_mouseflip 0' to settings.cfg.
To change the FOV, add a new line to settings.cfg, e.g. 'fov "120"' where 120 is the desired FOV value between 60 and 140.

## Rednukem
A port of several BUILD Engine games derived from the Duke Nukem 3D codebase, based on EDuke32.

<img width="320" height="240" alt="screenshot" src="https://github.com/user-attachments/assets/e7650c88-3907-47c3-81eb-2fb012435ca2" />

### Supported games

* Duke Nukem 3D: Atomic Edition
* Redneck Rampage
* Redneck Rampage: Suckin' Grits on Route 66
* Redneck Rampage: Rides Again
* Duke Nukem 64
* NAM/NAPALM
* World War II GI

### Installing
1. Extract Rednukem to a new directory.
2. Copy game data files:
    * Duke Nukem 3D: DUKE3D.GRP, DUKE.RTS
    * Redneck Rampage and Rides Again: REDNECK.GRP, REDNECK.RTS
    * Duke Nukem 64: Duke 64 cartridge ROM dump, optionally MIDI tracks extracted from DUKE3D.GRP
    * NAM: NAM.GRP, NAM.RTS, CON files
    * World War II GI: WW2GI.GRP, WW2GI.RTS, CON files
3. Launch Rednukem

### Redneck Rampage music

Rednukem streams CD audio directly from the original disc image and its matching track list. Keep `REDNECK.gog` and `REDNECK.inst` together for Redneck Rampage and Route 66, or `RRRAGAIN.gog` and `RRRAGAIN.inst` for Rides Again. No extraction is required. Individual files such as `track02.ogg` take priority over the corresponding disc tracks.

### Route 66

Keep the original Redneck Rampage installation intact, including `REDNECK.GRP`, the expansion's `*66.CON`, `*66.ART` and `*66.ANM` files, and the `ROUTE66` map directory. Select **Redneck Rampage: Route 66** (`GAME66.CON`) in the launcher. No files need to be renamed.

If the installation is outside the search paths, run `rednukem -setup -j "path/to/Redneck"`. To start the expansion directly, use `rednukem -nosetup -gamegrp GAME66.CON` with the same `-j` option if needed.

## Launching from a frontend

NBlood, Rednukem and PCExhumed accept `-nosetup` on the first run. Use `-quick` to skip the intro and add `-nodemo` in NBlood or Rednukem to suppress automatic demos. Rednukem still accepts an explicit `-d DEMO1.DMO`. Use `-game_dir "path/to/mod"` for a folder campaign and `-j "path/to/game"` for game data.

Repeat `-j` to search several game folders without copying their files. For example, use `rednukem -setup -j "D:/Games/Duke Nukem 3D" -j "E:/Games/Redneck Rampage/Redneck"` to select a game in the launcher. For a direct launch, replace `-setup` with `-nosetup -gamegrp DUKE3D.GRP`. Use one `-game_dir` for the active mod and its archives.

Use `-savedir "path/to/saves"` to keep a campaign's saves separate from the game files. Relative paths start in the launch directory. The port creates missing save directories, including their parents. Existing saves stay in their original locations. Without this option the port uses its normal save location.

For example, launch Route 66 with `rednukem -nosetup -quick -nodemo -gamegrp GAME66.CON -savedir "Route 66 saves"`. To return to the original game, select `-gamegrp REDNECK.GRP` with the original game's `-j` path and a different save directory. Use `-usecwd` to disable automatic installation discovery when providing all data paths explicitly.

### Linux paths

Quote each path as one argument in the shell. Frontends that pass an argument array should supply the path as a single value without literal quotes.

```sh
./nblood -nosetup -j "$HOME/Games/One Unit Whole Blood" -ini "$HOME/Mods/My Campaign/Blood.ini" -savedir "$HOME/Saves/My Campaign"
./rednukem -nosetup -gamegrp "$HOME/Games/Redneck Rampage/Redneck/GAME66.CON"
./rednukem -nosetup -gamegrp "$HOME/Games/Duke Nukem 64 (USA).n64"
./pcexhumed -nosetup -gamegrp "$HOME/Games/PowerSlave DOS/STUFF.DAT"
```

Duke Nukem 64 requires a Rednukem build with OpenGL enabled. A build made with `USE_OPENGL=0` can recognize the ROM but cannot run it.

Automatic discovery checks native Steam, Flatpak and Snap libraries. For loose DOS assets, exact filenames take priority within each search directory. The engine also checks mixed-case names and DOS path separators.

By default, profiles are stored under `$XDG_CONFIG_HOME` when it is an absolute path, otherwise under `$HOME/.config`. Existing profiles are left in place. To keep using a previous profile under `$HOME/.config`, launch with `XDG_CONFIG_HOME="$HOME/.config" ./nblood` or the corresponding port name.

## Building from source
See: https://wiki.eduke32.com/wiki/Main_Page

## Acknowledgments
  See AUTHORS.md

