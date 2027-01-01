# In-game console commands

Open **Show Console** (usually the backtick or tilde key). Enter commands without a leading dash. Use quotes around arguments with spaces. Angle brackets indicate required values and square brackets mark optional ones. Omit the brackets when typing.

- [Bindable actions](console-actions.md) lists the 97 `gamefunc_` commands.
- [Console variables](console-variables.md) lists the 320 settings and their ranges.
- [Launcher arguments](launch-options.md) covers startup options such as `-record`.

Try these commands to inspect your build without changing settings.

```text
listsymbols
listsymbols r_
help vidmode
bind showkeys
```

## Game coverage

A check means the port registers the command. A dash means it was absent. Some commands need a running game, specific hardware or a particular game mode. The tables cover the standard Windows x64 builds. Use `listsymbols` to check other builds.

| Port | Games | Commands | Actions | Variables |
| --- | --- | --- | --- | --- |
| NBlood | Blood and Cryptic Passage | 37 | 60 | 167 |
| NotBlood | Blood and Cryptic Passage | 44 | 61 | 266 |
| Rednukem | Duke Nukem 3D and expansions, Duke 64, Redneck Rampage and Route 66, Rides Again, NAM, WWII GI | 48 | 63 | 202 |
| PCExhumed | PowerSlave and Exhumed | 28 | 45 | 142 |
| Witchaven | Witchaven I and II | 25 | 49 | 134 |
| TekWar | TekWar | 25 | 48 | 128 |

Rednukem uses the same registrations across games. **Shareware** (`VOLUMEONE`) omits `demo` and `map` and takes just a level number for `changelevel`. Games can interpret items, music and cheats differently. Both Witchaven games share one command set.

## Console and configuration

| Command | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Usage |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `listsymbols [prefix]` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | List commands, actions, variables and aliases. Use the exact prefix case. An asterisk marks a modified variable. |
| `help <symbol>` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Show usage or a variable’s description and range. |
| `history` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Show previous commands. |
| `clear` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Clear the console display. |
| `echo <text>` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Print a message. |
| `exec <file>` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Run console commands from a file. |
| `alias [name ["commands"]]` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | List aliases, inspect one or define a shortcut. Built-in names are reserved. |
| `unalias <name>` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Remove an alias. |
| `toggle <variable>` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Flip a Boolean setting. |
| `bind [key ["command"]]` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | List bindings, inspect a key or replace its command. `bind showkeys` lists key names. |
| `unbind <key>` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Remove the binding for one key. |
| `unbindall` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **Remove all bindings.** Save your configuration first. |
| `quit` | ✓ | ✓ | ✓ | ✓ | ✓ | Limited | Exit the game. TekWar only closes the console. |
| `exit` | ✓ | ✓ | ✓ | ✓ | ✓ | Limited | Same as `quit`, including the TekWar limitation. |

In Rednukem, `bind mouse1 gamefunc_Fire` updates the single-click action in Mouse Setup. A script or `norepeat` binding takes over the button and appears as Custom. Use `unbind mouse1` to clear the command and the single-click action.

## Files and levels

| Command | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Usage |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `fileinfo <file>` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Report file information, including size and checksum. |
| `addpath <directory>` | — | — | ✓ | ✓ | ✓ | ✓ | Add a search directory for subsequent file lookups. |
| `initgroupfile <archive>` | — | — | ✓ | ✓ | ✓ | ✓ | Mount an archive. Already loaded assets may require a restart with [launcher options](launch-options.md). |
| `changelevel <episode> <level>` | ✓ | ✓ | ✓ | ✓ | — | — | Warp using one-based numbers. PCExhumed takes only `changelevel <level>` (retail 1–32, Exhumed demo 1–3, PowerSlave demo 1–4). |
| `map [file or pattern]` | ✓ | ✓ | ✓ | — | — | — | Load a user map or list available maps with no argument or a wildcard. |
| `restartmap` | ✓ | ✓ | ✓ | — | — | — | Restart the current map. |
| `cmenu <id>` | — | — | ✓ | — | — | — | Open a menu by numeric ID. |
| `quicksave` | ✓ | ✓ | ✓ | — | — | — | Save during gameplay. In Blood, close any menu and stop demo playback first. |
| `quickload` | ✓ | ✓ | ✓ | — | — | — | Load the quicksave during gameplay. |
| `purgesaves` | — | — | ✓ | — | — | — | **Delete obsolete and unreadable saves.** Back up saves first. |
| `demo <file>` | ✓ | ✓ | ✓ | — | — | — | Play a demo outside multiplayer. Rednukem requires leaving the game first and accepts an optional profiling number after the file. |
| `record <episode> <level> <difficulty>` | — | ✓ | — | — | — | — | Start a NotBlood recording on a new level with difficulty 1–5. During playback, run once to stop it and again to record. |

## Display and sound

| Command | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Usage |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `screenshot [format]` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Capture the screen as PNG (default) or TGA. |
| `vidmode <width> <height> [bpp [fullscreen]]` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Change resolution, color depth and fullscreen flag (0 or 1). Use `vidmode <bpp>` to change only depth. |
| `setrendermode <number>` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Select Classic (0), Polymost (3) or Polymer (4) where compiled. |
| `restartvid` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Reinitialize video. |
| `crosshaircolor <red> <green> <blue>` | ✓ | ✓ | ✓ | — | — | — | Set the crosshair color with three values from 0 to 255. |
| `crosshairreset` | ✓ | ✓ | — | — | — | — | Restore the default crosshair color. |
| `music [E1L1]` | ✓ | ✓ | ✓ | — | — | — | Select music by episode and level, for example `music E1L2`. Omit the argument to query the track. |
| `restartsound` | ✓ | ✓ | ✓ | — | — | — | Reinitialize audio. |

## Single-player cheats

Use these in an active single-player game. Demo playback can block cheats, and NotBlood also restricts cheats during recording.

| Command | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Usage |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `god` | ✓ | ✓ | ✓ | ✓ | — | — | Toggle invulnerability. |
| `noclip` | ✓ | ✓ | ✓ | ✓ | — | — | Toggle movement through walls. |
| `fly` | — | ✓ | — | — | — | — | Toggle flight. |
| `notarget` | — | ✓ | — | — | — | — | Toggle whether enemies target you. |
| `automap_peek [0 or 1]` | — | ✓ | — | — | — | — | Control full-map visibility. |
| `give <item>` | ✓ | ✓ | ✓ | — | — | — | Give `all`, `health`, `weapons`, `ammo`, `armor`, `keys` or `inventory` to a living player. |
| `activatecheat <id>` | — | — | ✓ | — | — | — | Activate a cheat by numeric ID. |
| `spawn <tile> [palette [cstat [angle [x y z]]]]` | — | — | ✓ | — | — | — | Create a sprite with optional appearance, angle and coordinates. |

## Multiplayer and chat

| Command | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Usage |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `name [player]` | — | — | ✓ | — | — | — | Show or change the player name. |
| `connect <host>` | — | — | ✓ | — | — | — | Request a multiplayer connection. |
| `disconnect` | — | — | ✓ | — | — | — | Request disconnection. Rednukem’s network implementation is incomplete. |
| `password [text]` | — | — | ✓ | — | — | — | Set the multiplayer password. Omit the argument to clear it. |
| `listplayers` | — | — | ✓ | — | — | — | List connected players. |
| `say <text>` | — | ✓ | — | — | — | — | Send a chat message. |
| `say_team <text>` | — | ✓ | — | — | — | — | Send a message to your team in a team game. |
| `cl_banned_item_save <name>` | — | ✓ | — | — | — | — | Save a NotBlood banned-item preset as an `.itm` file. Use at least two characters without path separators. An existing preset can be overwritten. |

## Diagnostics

| Command | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Usage |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `glinfo` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Show OpenGL information with an OpenGL renderer. |
| `cacheinfo` | ✓ | ✓ | ✓ | — | — | — | Show cache statistics. |
| `bucketlist` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Show allocator bucket statistics when enabled. |
| `heapinfo` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Show memory usage with mimalloc support. |
| `mus_mme_debuginfo` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Show Windows MME MIDI buffer diagnostics. |
| `printtimes` | — | — | ✓ | — | — | — | Print script execution timing statistics. |

## How to verify availability

Compare `listsymbols` from a clean profile with `help <symbol>`. The tables exclude user aliases and internal configuration helpers. The hidden `unbound <function>` directive marks a game function as unbound when reading saved bindings. It takes the name without `gamefunc_`.

The inventories were checked on Windows x64 with Blood in both ports, Duke 3D, Caribbean, Nuclear Winter, Redneck Rampage, Rides Again, NAM, WWII GI, PowerSlave, both Witchaven games and TekWar. Other editions follow their port’s registration code. These checks establish which names are available. They do not exercise every command. Linux, debug builds and optional renderer, network and allocator features can change the list.

Shared commands come from [the console](../source/build/src/osd.cpp) and [engine setup](../source/build/src/baselayer.cpp). Game registrations are in [NBlood](../source/blood/src/osdcmd.cpp), [NotBlood](../source/notblood/src/osdcmd.cpp), [Rednukem](../source/rr/src/osdcmds.cpp), [PCExhumed](../source/exhumed/src/osdcmds.cpp), [Witchaven](../source/witchaven/src/osdcmds.cpp) and [TekWar](../source/tekwar/src/osdcmds.cpp).
