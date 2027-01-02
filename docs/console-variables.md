# Console variables

See [console commands and game coverage](console.md) and [bindable actions](console-actions.md). Enter a name alone to inspect its current value or add a value to request a change. For example, `help r_usenewaspect` shows the aspect correction setting. It is read-only in the released ports.

Each cell shows the range reported by the port’s `help` command. **0/1** means off or on, **Text** takes a string and **—** means absent for that description. Some names have separate rows where ports describe them differently. Reported ranges can include special values or rounded limits. Support can depend on renderer, game mode or platform. These are limits, not defaults.


## Console

| Variable | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Meaning |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `osdclipboard` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | paste text into console from system clipboard with RMB |
| `osdeditpal` | 0 to 255 | 0 to 255 | 0 to 255 | 0 to 255 | 0 to 255 | 0 to 255 | console input text palette |
| `osdeditshade` | 0 to 7 | 0 to 7 | 0 to 7 | 0 to 7 | 0 to 7 | 0 to 7 | console input text shade |
| `osdhightile` | — | — | 0/1 | — | — | — | enable/disable hires art replacements for console text |
| `osdhistorydepth` | 32 to 256 | 32 to 256 | 32 to 256 | 32 to 256 | 32 to 256 | 32 to 256 | number of lines of command history to cycle through with the up and down cursor keys |
| `osdlogcutoff` | -1 to 4096 | -1 to 4096 | -1 to 4096 | -1 to 4096 | -1 to 4096 | -1 to 4096 | maximum number of error messages to log to the console |
| `osdpromptpal` | 0 to 255 | 0 to 255 | 0 to 255 | 0 to 255 | 0 to 255 | 0 to 255 | console prompt palette |
| `osdpromptshade` | -128 to 127 | -128 to 127 | -128 to 127 | -128 to 127 | -128 to 127 | -128 to 127 | console prompt shade |
| `osdrows` | 0 to 540 | 0 to 540 | 0 to 540 | 0 to 540 | 0 to 540 | 0 to 540 | lines of text to display in console |
| `osdscale` | — | — | 1 to 4 | — | — | — | adjust console text size |
| `osdtextmode` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | console character mode: 0: sprites  1: simple glyphs |
| `osdtextpal` | 0 to 255 | 0 to 255 | 0 to 255 | 0 to 255 | 0 to 255 | 0 to 255 | unformatted console text palette |
| `osdtextshade` | 0 to 7 | 0 to 7 | 0 to 7 | 0 to 7 | 0 to 7 | 0 to 7 | unformatted console text shade |

## HUD

| Variable | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Meaning |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `hud_althud` | — | — | 0/1 | — | — | — | enable/disable alternate mini-hud |
| `hud_bgnewborder` | — | 0/1 | — | — | — | — | enable/disable new hud bottom border background image (only for r_size 5) |
| `hud_bgscale` | — | 0/1 | — | — | — | — | enable/disable hud background image scaling for resolution |
| `hud_bgstretch` | — | — | 0/1 | — | — | — | enable/disable background image stretching in wide resolutions |
| `hud_bgvanilla` | — | 0 to 2 | — | — | — | — | enable/disable hud vanilla background image override (0: default, 1: use new tile, 2: use original tile) |
| `hud_competitivemode` | — | 0/1 | — | — | — | — | enable/disable large hud frame for view size 4 |
| `hud_custom` | — | — | 0 to 0 | — | — | — | change the custom hud |
| `hud_flashing` | — | — | 0/1 | — | — | — | enable/disable althud flashing |
| `hud_glowingquotes` | — | — | 0/1 | — | — | — | enable/disable "glowing" quote text |
| `hud_messages` | 0/1 | 0/1 | — | — | — | — | enable/disable showing messages |
| `hud_messagetime` | — | — | 0 to 3600 | — | — | — | length of time to display multiplayer chat messages |
| `hud_numberpal` | — | — | 0 to 255 | — | — | — | pal for alt hud numbers |
| `hud_numbertile` | — | — | 0 to 30454 | — | — | — | first tile in alt hud number set |
| `hud_position` | — | — | 0/1 | — | — | — | aligns the status bar to the bottom/top |
| `hud_powerupduration` | 0/1 | — | — | — | — | — | enable/disable displaying the remaining seconds for power-ups |
| `hud_powerupduration` | — | 0 to 5 | — | — | — | — | enable/disable displaying the remaining time for power-ups (0: off, 1: on [default], 2: on [4:3], 3: on [16:10], 4: on [16:9], 5: on [21:9]) |
| `hud_powerupdurationshowdivingsuit` | — | 0/1 | — | — | — | — | enable/disable diving suit as a power-up |
| `hud_powerupdurationshowoxygen` | — | 0 to 2 | — | — | — | — | enable/disable oxygen supply as a power-up (0: off, 1: show as power-up, 2: show on hud bar) |
| `hud_powerupdurationstyle` | — | 0/1 | — | — | — | — | set the display style for the remaining time for power-ups (0: nblood, 1: notblood) |
| `hud_powerupdurationticks` | — | 20 to 240 | — | — | — | — | set the tickrate divide value used for displaying the remaining time for power-ups (default: 100, realtime seconds: 120) |
| `hud_ratio` | — | 0 to 4 | — | — | — | — | set aspect ratio screen position for hud (0: native, 1: 4:3, 2: 16:10, 3: 16:9, 3: 21:9) |
| `hud_scale` | — | — | 36 to 100 | — | — | — | changes the hud scale |
| `hud_secretstyle` | — | 0 to 2 | — | — | — | — | set secrets message style (0: original, 1: notblood, 2: gzdoom) |
| `hud_shadows` | — | — | 0/1 | — | — | — | enable/disable althud shadows |
| `hud_showendtime` | — | 0/1 | — | — | — | — | enable/disable displaying the level completion time on end screen |
| `hud_showmapname` | — | — | 0/1 | — | — | — | enable/disable map name display on load |
| `hud_showmaptitle` | 0/1 | 0/1 | — | — | — | — | enable/disable displaying the map title at the beginning of the maps |
| `hud_showweaponselect` | — | 0 to 2 | — | — | — | — | enable/disable weapon select bar display (0: none, 1: bottom, 2: top) |
| `hud_showweaponselectposition` | — | 10 to 50 | — | — | — | — | position offset for selected weapon weapon bar |
| `hud_showweaponselectscale` | — | 5 to 20 | — | — | — | — | sets scale for selected weapon weapon bar (default: 10, range: 5-20) |
| `hud_showweaponselecttimeend` | — | 2 to 25 | — | — | — | — | length of time for selected weapon weapon bar to disappear |
| `hud_showweaponselecttimehold` | — | 10 to 100 | — | — | — | — | length of time to display selected weapon bar |
| `hud_showweaponselecttimestart` | — | 2 to 25 | — | — | — | — | length of time for selected weapon bar to appear |
| `hud_stats` | 0 to 2 | — | 0/1 | — | — | — | enable/disable level statistics display |
| `hud_stats` | — | 0 to 5 | — | — | — | — | enable/disable level statistics display (0: off, 1: on [default], 2: on [4:3], 3: on [16:10], 4: on [16:9], 5: on [21:9]) |
| `hud_statsautomaponly` | — | 0/1 | — | — | — | — | enable/disable showing level statistics display only on map view |
| `hud_statusbarmode` | — | — | 0/1 | — | — | — | change overlay mode of status bar |
| `hud_teamscorestyle` | — | 0/1 | — | — | — | — | set the display style for the teams score display (0: original, 1: nblood) |
| `hud_textscale` | — | — | 100 to 400 | — | — | — | sets multiplayer chat message size |
| `hud_weaponscale` | — | — | 10 to 100 | — | — | — | changes the weapon scale |

## Input

| Variable | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Meaning |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `in_aimmode` | 0/1 | 0/1 | — | — | — | — | 0: toggle, 1: hold to aim |
| `in_aimmode` | — | — | 0/1 | 0/1 | 0/1 | — | 0:toggle, 1:hold to aim |
| `in_centerviewondrop` | 0/1 | 0/1 | — | — | — | — | enable/disable recenter view when dropping down onto ground |
| `in_crouchauto` | — | 0/1 | — | — | — | — | enable/disable automatic crouching for small crawl spaces |
| `in_crouchmode` | — | 0/1 | — | — | — | — | toggles crouch button (0: hold, 1: toggle) |
| `in_joystick` | — | — | 0/1 | 0/1 | 0/1 | 0/1 | enables input from the joystick if it is present |
| `in_joystickaimweight` | — | — | 0 to 10 | — | — | — | weight joystick aiming input towards whichever axis is moving the most at any given time |
| `in_joystickviewcentering` | — | — | 0 to 10 | — | — | — | automatically center the player's view vertically when moving while using a controller |
| `in_joystickviewleveling` | — | — | 0/1 | — | — | — | automatically adjusts the player's view vertically to aim at enemies |
| `in_joyunit` | 0 to 1 | 0 to 1 | 0 to 1 | 0 to 1 | 0 to 1 | 0 to 1 | base controller input unit |
| `in_mouse` | — | — | 0/1 | 0/1 | 0/1 | 0/1 | enables input from the mouse if it is present |
| `in_mousebias` | 0 to 32 | 0 to 32 | 0 to 32 | 0 to 32 | 0 to 32 | 0 to 32 | emulates the original mouse code's weighting of input towards whichever axis is moving the most at any given time |
| `in_mousedeadzone` | 0 to 512 | 0 to 512 | 0 to 512 | 0 to 512 | 0 to 512 | 0 to 512 | amount of mouse movement to filter out |
| `in_mouseflip` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | — | invert vertical mouse movement |
| `in_mousemode` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | — | toggles vertical mouse view |
| `in_mouseunit` | 0 to 1 | 0 to 1 | 0 to 1 | 0 to 1 | 0 to 1 | 0 to 1 | base mouse input unit |
| `in_mousexsens` | 0 to 100 | 0 to 100 | 0 to 100 | 0 to 100 | 0 to 100 | 0 to 100 | horizontal mouse sensitivity multiplier |
| `in_mousexsensitivity` | — | — | — | — | 0 to 25 | 0 to 25 | horizontal mouse sensitivity |
| `in_mouseysens` | 0 to 100 | 0 to 100 | 0 to 100 | 0 to 100 | 0 to 100 | 0 to 100 | vertical mouse sensitivity multiplier |
| `in_mouseysensitivity` | — | — | — | — | 0 to 25 | 0 to 25 | vertical mouse sensitivity |
| `in_radialmenuclick` | — | 0 to 3 | — | — | — | — | set radial menu sound effect click |
| `in_radialmenuclickvol` | — | 0 to 1 | — | — | — | — | set radial menu sound effect click volume (0: normal: 1: quiet) |
| `in_radialmenudim` | — | 0/1 | — | — | — | — | enable/disable radial menu dimming background |
| `in_radialmenudimhud` | — | 0/1 | — | — | — | — | enable/disable radial menu dimming hud |
| `in_radialmenumousesensitivity` | — | 0 to 196608 | — | — | — | — | sets the radial menu mouse sensitivity |
| `in_radialmenupitch` | — | 0 to 3 | — | — | — | — | sets the radial menu pitch input (0: strafe, 1: move, 2: turn, 3: look) |
| `in_radialmenupitchinvert` | — | 0/1 | — | — | — | — | enable/disable invert radial menu pitch input |
| `in_radialmenuposition` | — | 0 to 320 | — | — | — | — | sets the radial menu position |
| `in_radialmenureticle` | — | 0 to 3 | — | — | — | — | show radial menu reticle (0: off, 1: small: 2: medium, 3: large) |
| `in_radialmenuslowdown` | — | 0/1 | — | — | — | — | enable/disable the radial menu slow down behavior |
| `in_radialmenuthresholdx` | — | 0 to 1024 | — | — | — | — | sets the radial x menu threshold (0-1024) |
| `in_radialmenuthresholdy` | — | 0 to 1024 | — | — | — | — | sets the radial y menu threshold (0-1024) |
| `in_radialmenutoggle` | — | 0 to 3 | — | — | — | — | sets the radial menu behavior (0: held, 1: toggle, 2: on next/prev weapon, 3: disabled) |
| `in_radialmenuyaw` | — | 0 to 3 | — | — | — | — | sets the radial menu yaw input (0: strafe, 1: move, 2: turn, 3: look) |
| `in_radialmenuyawinvert` | — | 0/1 | — | — | — | — | enable/disable invert radial menu yaw input |
| `in_targetaimassist` | — | 0/1 | — | — | — | — | enable/disable slowing camera movement when aiming towards a target (joystick only) |
| `in_turnaccelmode` | 0 to 2 | 0 to 2 | — | — | — | — | set keyboard turning acceleration mode (0: off, 1: only when running, 2: always on) |
| `in_turnspeed` | 64 to 124 | 64 to 124 | — | — | — | — | keyboard turning speed |

## Music

| Variable | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Meaning |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `mus_al_additivemode` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable alternate additive AdLib timbre mode |
| `mus_al_postamp` | 1 to 6 | 1 to 6 | 1 to 6 | 1 to 6 | 1 to 6 | 1 to 6 | controls post-synthesization OPL3 volume amplification |
| `mus_al_stereo` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable OPL3 stereo mode |
| `mus_device` | 0 to 6 | 0 to 6 | 0 to 6 | — | — | — | music device |
| `mus_emidicard` | -1 to 10 | -1 to 10 | -1 to 10 | -1 to 10 | -1 to 10 | -1 to 10 | force a specific EMIDI instrument set |
| `mus_enabled` | 0/1 | 0/1 | 0/1 | 0/1 | — | — | enables/disables music |
| `mus_mme_device` | -1 to 0 | -1 to 0 | -1 to 0 | -1 to 0 | -1 to 0 | -1 to 0 | select Windows MME MIDI output device |
| `mus_redbook` | 0/1 | 0/1 | — | — | — | — | enables/disables redbook audio |
| `mus_redbookfallback` | — | 0/1 | — | — | — | — | enables/disables redbook audio if midi song is not specified for level (mus_redbook must already be enabled) |
| `mus_restartonload` | 0/1 | 0/1 | — | — | — | — | restart the music when loading a saved game with the same map or not |
| `mus_sf2_bank` | Text | Text | Text | Text | Text | Text | SoundFont 2 (.sf2) bank filename |
| `mus_sf2_sampleblocksize` | 1 to 64 | 1 to 64 | 1 to 64 | 1 to 64 | 1 to 64 | 1 to 64 | number of samples per effect processing block |
| `mus_volume` | 0 to 255 | 0 to 255 | 0 to 255 | 0 to 255 | — | — | controls music volume |
| `mus_xmp_interpolation` | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | XMP output interpolation: 0: none  1: linear  2: spline |

## Networking

| Variable | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Meaning |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `net_address` | Text | Text | — | — | — | — | sets network address used for multiplayer |
| `net_chatpipe` | — | 0/1 | — | — | — | — | enable/disable chatpipe used for nukemnet multiplayer (requires restart) |
| `net_port` | Text | Text | — | — | — | — | sets network port used for multiplayer |

## Player and gameplay

| Variable | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Meaning |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `cl_autoaim` | 0 to 3 | 0 to 4 | 0 to 3 | — | — | — | enable/disable weapon autoaim |
| `cl_autoaimrange` | — | 0 to 9 | — | — | — | — | set auto aim range angle modifier (default: 4, single-player only) |
| `cl_autodivingsuit` | — | 0/1 | — | — | — | — | enable/disable automatic diving suit equipping when entering water (always enabled in multiplayer) |
| `cl_automedkit` | — | 0/1 | — | — | — | — | enable/disable automatic medkit healing |
| `cl_automsg` | — | — | 0/1 | — | — | — | enable/disable automatically sending messages to all players |
| `cl_autorun` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | — | enable/disable autorun |
| `cl_autosave` | — | — | 0/1 | — | — | — | enable/disable autosaves |
| `cl_autosavedeletion` | — | — | 0/1 | — | — | — | enable/disable automatic deletion of autosaves |
| `cl_autovote` | — | — | 0 to 2 | — | — | — | enable/disable automatic voting |
| `cl_calebtalk` | — | 0 to 3 | — | — | — | — | enable/disable Caleb's dialog lines (0: on, 1: no idle, 2: no explosion/gib, 3: off) |
| `cl_chatsnd` | — | 0/1 | — | — | — | — | enable/disable multiplayer chat message beep |
| `cl_cheatmask` | — | — | Unsigned mask | — | — | — | Cheat menu visibility mask. Help displays the unsigned upper bound as -1. The menu is hidden in FBuild. |
| `cl_colormsg` | — | 0/1 | — | — | — | — | enable/disable colored player names in messages |
| `cl_democams` | — | — | 0/1 | — | — | — | enable/disable demo playback cameras |
| `cl_dim` | — | 0/1 | — | — | — | — | enable/disable dimming background when menu is active |
| `cl_ghostshutup` | — | 0/1 | — | — | — | — | enable/disable reducing the screaming of ghost enemies |
| `cl_healthblink` | — | 0/1 | — | — | — | — | enable/disable health blinking when under 15 health points |
| `cl_idplayers` | — | — | 0/1 | — | — | — | enable/disable name display when aiming at opponents |
| `cl_interpolate` | 0/1 | 0/1 | — | — | — | — | enable/disable view interpolation |
| `cl_interpolatechase` | — | 0/1 | — | — | — | — | enable/disable view interpolation for chase view |
| `cl_interpolatemethod` | — | 0/1 | — | — | — | — | set view interpolation method (0: original [integer], 1: notblood [floating-point]) |
| `cl_interpolateweapon` | — | 0 to 2 | — | — | — | — | enable/disable view interpolation for drawn weapon (0: disable, 1: position, 2: position/qav animation) |
| `cl_killmsg` | — | 0/1 | — | — | — | — | enable/disable kill messages |
| `cl_killobituaries` | — | 0/1 | — | — | — | — | enable/disable random obituary kill messages |
| `cl_maxautosaves` | — | — | 1 to 100 | — | — | — | number of autosaves to keep before deleting the oldest |
| `cl_multikill` | — | 0 to 2 | — | — | — | — | enable/disable multi kill messages (0: disable, 1: enable, 2: enable + audio alert) |
| `cl_multitimealarm` | — | 0/1 | — | — | — | — | enable/disable multi time limit alarm |
| `cl_obituaries` | — | — | 0/1 | — | — | — | enable/disable multiplayer death messages |
| `cl_packitemswitch` | — | 0/1 | — | — | — | — | enable/disable item slot switching to activated item (always enabled in multiplayer) |
| `cl_projectileoldsprite` | — | 0/1 | — | — | — | — | enable/disable old pink sprite for hitscan projectiles |
| `cl_randomizerscale` | — | 0 to 2 | — | — | — | — | enable/disable randomly scaling enemies for randomizer mode (0: disable, 1: only with seed cheats, 2: always) (always use 1 in multiplayer) |
| `cl_rollangle` | — | -5 to 5 | — | — | — | — | sets how much your screen tilts when strafing (polymost) |
| `cl_runmode` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | — | enable/disable modernized run key operation |
| `cl_shadowsfake3d` | — | 0/1 | — | — | — | — | enable/disable 3d projection for fake sprite shadows |
| `cl_shotgunaltfirereload` | — | 0/1 | — | — | — | — | enable/disable alt fire as reload for shotgun when fired one shell (always off in multiplayer) |
| `cl_showcoords` | — | — | 0 to 2 | — | — | — | show your position in the game world |
| `cl_showdamage` | — | 0 to 3 | — | — | — | — | enable/disable showing player damage to other enemies (0: off, 1-3: on [small/medium/large]) |
| `cl_showdamageticks` | — | 0 to 255 | — | — | — | — | set player damage counter duration (0-255) |
| `cl_showdamagex` | — | 0 to 320 | — | — | — | — | set player damage counter x position (0-320) |
| `cl_showdamagey` | — | 0 to 200 | — | — | — | — | set player damage counter y position (0-200) |
| `cl_showloadsavebackdrop` | — | 0/1 | — | — | — | — | enable/disable the menu backdrop for loading/saving game |
| `cl_showplayernames` | 0/1 | 0/1 | — | — | — | — | enable/disable showing player names in multiplayer when looking at other players |
| `cl_showplayertyping` | — | 0/1 | — | — | — | — | enable/disable player typing indicator |
| `cl_showspeed` | — | 0/1 | — | — | — | — | enable/disable showing player speed |
| `cl_showweapon` | 0 to 2 | 0 to 2 | — | — | — | — | enable/disable show weapons (0: disable, 1: sprite, 2: voxel) |
| `cl_slopecrosshair` | — | 0/1 | — | — | — | — | enable/disable adjusting crosshair position for slope tilting |
| `cl_slopetilting` | 0/1 | 0/1 | — | — | — | — | enable/disable slope tilting |
| `cl_slowroomflicker` | — | 0/1 | — | — | — | — | enable/disable slowed flickering speed for sectors (such as E1M4's snake pit room) |
| `cl_smoketrail3d` | — | 0/1 | — | — | — | — | enable/disable 3d smoke trail positioning for tnt/spray can (single-player only) |
| `cl_vanilla` | — | — | 0/1 | 0/1 | — | — | Use original single-player rules. World Tour follows Gearbox and DOS games follow DOS. |
| `cl_viewbob` | — | — | 0/1 | — | — | — | enable/disable player head bobbing |
| `cl_viewhbob` | 0/1 | 0/1 | — | — | — | — | enable/disable view horizontal bobbing |
| `cl_viewscreenred` | — | 0/1 | — | — | — | — | enable/disable view screen red hurt effect |
| `cl_viewscreenshake` | — | 0/1 | — | — | — | — | enable/disable view screen shake |
| `cl_viewvbob` | 0/1 | 0/1 | — | — | — | — | enable/disable view vertical bobbing |
| `cl_weaponfastswitch` | — | 0/1 | — | — | — | — | enable/disable fast weapon switching |
| `cl_weaponhbob` | — | 0 to 2 | — | — | — | — | enable/disable weapon horizontal bobbing (0: off, 1: original, 2: V1.0x) |
| `cl_weaponsway` | — | — | 0/1 | — | — | — | enable/disable player weapon swaying |
| `cl_weaponswitch` | 0 to 3 | 0 to 3 | 0 to 7 | — | — | — | enable/disable auto weapon switching |
| `cl_weather` | — | 0/1 | — | — | — | — | enable/disable weather effect (only for software renderer) |

## Polymer

| Variable | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Meaning |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `r_pr_artmapping` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable art mapping |
| `r_pr_ati_fboworkaround` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable this to workaround an ATI driver bug that causes sprite shadows to be square - you need to restart the renderer for it to take effect |
| `r_pr_ati_nodepthoffset` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable this to workaround an ATI driver bug that causes sprite drawing to freeze the game on Radeon X1x00 hardware - you need to restart the renderer for it to take effect |
| `r_pr_billboardingmode` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | face sprite display method. 0: classic mode; 1: polymost mode |
| `r_pr_buckets` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | controls batching of primitives. 0: no batching. 1: buckets of materials. |
| `r_pr_constrained` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | tessellation mode. 0: normal. 1: constrained Delaunay triangulation. |
| `r_pr_customaspect` | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | if non-zero, forces the 3D view aspect ratio |
| `r_pr_gpusmoothing` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | toggles model animation interpolation |
| `r_pr_highpalookups` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable highpalookups |
| `r_pr_hudangadd` | -1024 to 1024 | -1024 to 1024 | -1024 to 1024 | -1024 to 1024 | -1024 to 1024 | -1024 to 1024 | overriden HUD angadd; see r_pr_overridehud |
| `r_pr_hudfov` | 0 to 1023 | 0 to 1023 | 0 to 1023 | 0 to 1023 | 0 to 1023 | 0 to 1023 | overriden HUD fov; see r_pr_overridehud |
| `r_pr_hudxadd` | -100 to 100 | -100 to 100 | -100 to 100 | -100 to 100 | -100 to 100 | -100 to 100 | overriden HUD xadd; see r_pr_overridehud |
| `r_pr_hudyadd` | -100 to 100 | -100 to 100 | -100 to 100 | -100 to 100 | -100 to 100 | -100 to 100 | overriden HUD yadd; see r_pr_overridehud |
| `r_pr_hudzadd` | -100 to 100 | -100 to 100 | -100 to 100 | -100 to 100 | -100 to 100 | -100 to 100 | overriden HUD zadd; see r_pr_overridehud |
| `r_pr_lighting` | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | enable/disable dynamic lights - restarts renderer |
| `r_pr_maxlightpasses` | 0 to 32 | 0 to 32 | 0 to 32 | 0 to 32 | 0 to 32 | 0 to 32 | the maximal amount of lights a single object can by affected by |
| `r_pr_maxlightpriority` | 0 to 6 | 0 to 6 | 0 to 6 | 0 to 6 | 0 to 6 | 0 to 6 | lowering that value removes less meaningful lights from the scene |
| `r_pr_normalmapping` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable virtual displacement mapping |
| `r_pr_nullrender` | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | disable all draws when enabled, 2: disables updates too |
| `r_pr_overridehud` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | overrides hud model parameters with values from the pr_hud* cvars; use it to fine-tune DEF tokens |
| `r_pr_overridemodelscale` | 0 to 500 | 0 to 500 | 0 to 500 | 0 to 500 | 0 to 500 | 0 to 500 | overrides model scale if non-zero; use it to fine-tune DEF tokens |
| `r_pr_overrideparallax` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | overrides parallax mapping scale and bias values with values from the pr_parallaxscale and pr_parallaxbias cvars; use it to fine-tune DEF tokens |
| `r_pr_overridespecular` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | overrides specular material power and factor values with values from the pr_specularpower and pr_specularfactor cvars; use it to fine-tune DEF tokens |
| `r_pr_parallaxbias` | -10 to 10 | -10 to 10 | -10 to 10 | -10 to 10 | -10 to 10 | -10 to 10 | overriden parallax mapping offset bias |
| `r_pr_parallaxscale` | -10 to 10 | -10 to 10 | -10 to 10 | -10 to 10 | -10 to 10 | -10 to 10 | overriden parallax mapping offset scale |
| `r_pr_shadowcount` | 0 to 64 | 0 to 64 | 0 to 64 | 0 to 64 | 0 to 64 | 0 to 64 | maximal amount of shadow emitting lights on screen - you need to restart the renderer for it to take effect |
| `r_pr_shadowdetail` | 0 to 5 | 0 to 5 | 0 to 5 | 0 to 5 | 0 to 5 | 0 to 5 | sets the shadow map resolution - you need to restart the renderer for it to take effect |
| `r_pr_shadowfiltering` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable shadow edges filtering - you need to restart the renderer for it to take effect |
| `r_pr_shadows` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable dynamic shadows |
| `r_pr_specularfactor` | -10 to 1000 | -10 to 1000 | -10 to 1000 | -10 to 1000 | -10 to 1000 | -10 to 1000 | overriden specular material factor |
| `r_pr_specularmapping` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable specular mapping |
| `r_pr_specularpower` | -10 to 1000 | -10 to 1000 | -10 to 1000 | -10 to 1000 | -10 to 1000 | -10 to 1000 | overriden specular material power |
| `r_pr_verbosity` | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | verbosity level of the polymer renderer |
| `r_pr_wireframe` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | toggles wireframe mode |
| `r_precache` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable the pre-level caching routine |
| `r_projectionhack` | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | enable/disable projection hack |

## Rendering

| Variable | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Meaning |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `r_ambientlight` | 0 to 10 | 0 to 10 | 0 to 10 | — | — | — | sets the global map light level |
| `r_animsmoothing` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable model animation smoothing |
| `r_anisotropy` | 1 to 16 | 1 to 16 | 1 to 16 | 1 to 16 | 1 to 16 | 1 to 16 | changes the OpenGL texture anisotropy setting (requires r_useindexedcolortextures to be off) |
| `r_borderless` | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | borderless windowed mode: 0: never  1: always  2: if resolution matches desktop |
| `r_camrefreshdelay` | — | — | 1 to 240 | — | — | — | minimum delay between security camera sprite updates, 120 = 1 second |
| `r_detailmapping` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable detail mapping |
| `r_displayindex` | 0 to 8 | 0 to 8 | 0 to 8 | 0 to 8 | 0 to 8 | 0 to 8 | index of output display |
| `r_downsize` | 0 to 5 | 0 to 5 | 0 to 5 | 0 to 5 | 0 to 5 | 0 to 5 | controls downsizing factor (quality) for hires textures |
| `r_drawinvisiblesprites` | — | 0/1 | — | — | — | — | draw invisible sprites |
| `r_drawpolyVertsBufferLength` | 8 to 1000000 | 8 to 1000000 | 8 to 1000000 | 8 to 1000000 | 8 to 1000000 | 8 to 1000000 | sets the size of the vertex buffer for polymost's streaming VBO rendering (requires renderer restart) |
| `r_drawweapon` | — | — | 0 to 2 | — | — | — | enable/disable weapon drawing |
| `r_finishbeforeswap` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | run glFinish() before swapping when 'r_glfinish' is 1 and when not using KMT vsync |
| `r_flatsky` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable flat skies |
| `r_fpgrouscan` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | use floating-point numbers for slope rendering |
| `r_fullbrights` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable fullbright textures |
| `r_glfinish` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | run glFinish() after swapping buffers when not using KMT vsync |
| `r_glowmapping` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable glow mapping |
| `r_hightile` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable hightile texture rendering |
| `r_maxfps` | -2 to 1000 | -2 to 1000 | -2 to 1000 | -2 to 1000 | -2 to 1000 | -2 to 1000 | limit the frame rate |
| `r_maxspritesonscreen` | 0 to 4096 | 0 to 4096 | 0 to 4096 | 0 to 4096 | 0 to 4096 | 0 to 4096 | maximum number of sprites to draw per frame |
| `r_memcache` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable texture cache memory cache |
| `r_mirrormode` | — | 0 to 3 | — | — | — | — | mirror view: 0 off, 1 horizontal, 2 vertical, 3 both |
| `r_models` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable model rendering |
| `r_nofog` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable GL fog |
| `r_novoxmips` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | turn off/on the use of mipmaps when rendering 8-bit voxels |
| `r_npotwallmode` | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | enable/disable emulation of walls with non-power-of-two height textures (Polymost, r_hightile 0) |
| `r_parallaxskyclamping` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable parallaxed floor/ceiling sky texture clamping |
| `r_parallaxskypanning` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable parallaxed floor/ceiling panning when drawing a parallaxing sky |
| `r_persistentStreamBuffer` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable persistent stream buffering (requires renderer restart) |
| `r_polygonmode` | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | debugging feature |
| `r_polymostDebug` | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | Set the verbosity of Polymost GL debug messages |
| `r_renderscale` | — | 1 to 32 | — | — | — | — | adjust internal rendering resolution by scale while keeping hud elements native to full resolution (only for software renderer) |
| `r_rotatespriteinterp` | 0/1 | 0 to 4 | 0/1 | 0/1 | 0/1 | 0/1 | interpolate repeated rotatesprite calls |
| `r_rotatespriteinterpquantize` | — | 0/1 | — | — | — | — | quantize interpolated HUD positions |
| `r_rotatespritenowidescreen` | — | — | 0/1 | — | — | — | pass bit 1024 to all CON rotatesprite calls |
| `r_screenaspect` | 0 to 9999 | 0 to 9999 | 0 to 9999 | 0 to 9999 | — | — | fullscreen aspect ratio in the form XXYY, e.g. 1609 for 16:9 |
| `r_screenaspect` | — | — | — | — | 0 to 9999 | 0 to 9999 | if using r_usenewaspect and in fullscreen, screen aspect ratio in the form XXYY, e.g. 1609 for 16:9 |
| `r_shadeinterpolate` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable shade interpolation |
| `r_shadescale` | 0 to 10 | 0 to 10 | 0 to 10 | 0 to 10 | 0 to 10 | 0 to 10 | multiplier for shading |
| `r_shadescale_unbounded` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable allowance of complete blackness |
| `r_shadows` | — | — | 0/1 | — | — | — | enable/disable sprite and model shadows |
| `r_shadowvoxels` | — | 0/1 | — | — | — | — | draw voxels for translucent shadows |
| `r_showfps` | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | 0 to 3 | — | show the frame rate counter |
| `r_showfpsperiod` | 0 to 5 | 0 to 5 | 0 to 5 | — | — | — | time in seconds before averaging min and max stats for r_showfps 2+ |
| `r_size` | 0 to 7 | 0 to 9 | 0 to 64 | — | — | — | change size of viewable area |
| `r_skyzbufferhack` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable polymost sky z-buffer hack |
| `r_spritedepth` | 1 to 10 | 1 to 10 | 1 to 10 | 1 to 10 | 1 to 10 | 1 to 10 | depth offset for sprites |
| `r_spritedepthmul` | 0 to 1 | 0 to 1 | 0 to 1 | 0 to 1 | 0 to 1 | 0 to 1 | depth offset multiplier for sprites |
| `r_texcache` | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | enable/disable OpenGL compressed texture cache |
| `r_texcompr` | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | enable/disable OpenGL texture compression: 0: off  1: hightile only  2: ART and hightile |
| `r_texfilter` | 0 to 5 | 0 to 5 | 0 to 5 | 0 to 5 | 0 to 5 | 0 to 5 | changes the texture filtering settings (overrides r_useindexedcolortextures) |
| `r_texturemaxsize` | 0 to 4096 | 0 to 4096 | 0 to 4096 | 0 to 4096 | 0 to 4096 | 0 to 4096 | changes the maximum OpenGL texture size limit |
| `r_texturemiplevel` | 0 to 6 | 0 to 6 | 0 to 6 | 0 to 6 | 0 to 6 | 0 to 6 | changes the highest OpenGL mipmap level used |
| `r_tror_nomaskpass` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable additional pass in TROR software rendering |
| `r_upscalefactor` | 1 to 16 | 1 to 16 | 1 to 16 | — | — | — | increase performance by rendering at upscalefactor less than the screen resolution and upscale to the full resolution in the software renderer |
| `r_useindexedcolortextures` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable indexed color texture rendering (disabled by r_texfilter, disables r_anisotropy) |
| `r_usenewaspect` | 0/1 | 0/1 | 0/1 | 0/1 | — | — | automatic widescreen aspect correction |
| `r_usenewaspect` | — | — | — | — | 0/1 | 0/1 | enable/disable new screen aspect ratio determination code |
| `r_usenewshading` | 0 to 4 | 0 to 4 | 0 to 4 | 0 to 4 | 0 to 4 | 0 to 4 | visibility/fog code: 0: orig. Polymost   1: 07/2011   2: linear 12/2012   3: no neg. start 03/2014   4: base constant on shade table 11/2017 |
| `r_usesamplerobjects` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable OpenGL sampler objects |
| `r_usetileshades` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable apply shade tables to art tiles |
| `r_vbocount` | 1 to 256 | 1 to 256 | 1 to 256 | 1 to 256 | 1 to 256 | 1 to 256 | sets the number of Vertex Buffer Objects to use when drawing models |
| `r_vertexarrays` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable using vertex arrays when drawing models |
| `r_voxels` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable automatic sprite-&gt;voxel rendering |
| `r_vsync` | -1 to 2 | -1 to 2 | -1 to 2 | -1 to 2 | -1 to 2 | -1 to 2 | VSync mode: |
| `r_yshearing` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | enable/disable y-shearing |

## Sound

| Variable | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Meaning |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `snd_ambience` | — | — | 0/1 | — | — | — | enables/disables ambient sounds |
| `snd_ding` | — | 0/1 | — | — | — | — | enable/disable hit noise when damaging an enemy. the sound can be changed by replacing the 'notblood.pk3/NOTHIT.RAW' file |
| `snd_dingkill` | — | 0/1 | — | — | — | — | enable/disable kill noise when killing an enemy. the sound can be changed by replacing the 'notblood.pk3/NOTKILL.RAW' file |
| `snd_dingkillfreq` | — | 11025 to 44100 | — | — | — | — | set frequency for kill sound (default: 22050, range: 11025-44100) |
| `snd_dingkillvol` | — | 1 to 255 | — | — | — | — | set volume for kill sound (default: 255, range: 1-255) |
| `snd_dingmaxfreq` | — | 11025 to 44100 | — | — | — | — | set max damage frequency for hit sound (default: 22050, range: 11025-44100) |
| `snd_dingminfreq` | — | 11025 to 44100 | — | — | — | — | set min damage frequency for hit sound (default: 22050, range: 11025-44100) |
| `snd_dingvol` | — | 1 to 255 | — | — | — | — | set volume for hit sound (default: 75, range: 1-255) |
| `snd_doppler` | — | 0/1 | — | — | — | — | enables/disables audio doppler effect (stereo only) |
| `snd_earangle` | — | 15 to 90 | — | — | — | — | set the listening ear offset (15-90 degrees) |
| `snd_enabled` | 0/1 | 0/1 | 0/1 | 0/1 | — | — | enables/disables sound effects |
| `snd_fmpianofix` | 0/1 | 0/1 | — | — | — | — | enable/disable fm piano timbre fix |
| `snd_fxvolume` | 0 to 255 | 0 to 255 | 0 to 255 | 0 to 255 | — | — | controls volume for sound effects |
| `snd_lazyalloc` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | use lazy sound allocations |
| `snd_mixrate` | 0 to 48000 | 0 to 48000 | 0 to 48000 | 0 to 48000 | — | — | sound mixing rate |
| `snd_muteunfocused` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | mute mixed audio while the window is inactive |
| `snd_numchannels` | 1 to 2 | — | 0 to 2 | 0 to 2 | — | — | the number of sound channels |
| `snd_numchannels` | — | 1 to 2 | — | — | — | — | the number of sound channels (1: mono, 2: stereo) |
| `snd_numvoices` | 1 to 255 | 1 to 255 | 1 to 128 | 1 to 128 | — | — | the number of concurrent sounds |
| `snd_occlusion` | — | 0/1 | — | — | — | — | enable/disable lowering sound volume by 50% for occluded sound sources |
| `snd_sdl_audiodriver` | Text | Text | Text | Text | Text | Text | select SDL audio driver (platform-specific) |
| `snd_wtvoice` | — | — | 0 to 2 | — | — | — | World Tour speech. 0 selects modern recordings, 1 uses legacy speech in episodes 1–4, 2 uses legacy speech wherever available. Missing lines fall back to modern recordings. |
| `snd_speech` | — | — | 0 to 5 | — | — | — | enables/disables player speech |
| `snd_speed` | — | 10 to 1000 | — | — | — | — | set the speed of sound m/s used for doppler calculation (default: 343, range: 10-1000) |
| `snd_stereo` | 0/1 | 0/1 | — | — | — | — | enable/disable 3d stereo sound |
| `snd_tryformats` | — | — | 0/1 | — | — | — | enables/disables automatic discovery of replacement sounds and music in .flac and .ogg formats |

## Video

| Variable | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Meaning |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `vid_contrast` | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | contrast correction |
| `vid_gamma` | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | gamma/brightness correction |
| `vid_saturation` | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | saturation correction |

## Other settings

| Variable | NBlood | NotBlood | Rednukem | PCExhumed | Witchaven | TekWar | Meaning |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `automap_enemies` | — | 0/1 | — | — | — | — | enable/disable enemies on automap (single-player and co-op only) |
| `color` | — | 0 to 7 | — | — | — | — | set preferred player color palette in multiplayer (0: none, 1: blue, 2: red, 3: teal, 4: gray, 5: yellow, 6: brown, 7: copper) |
| `color` | — | — | 0 to 255 | — | — | — | changes player palette |
| `crosshair` | 0/1 | — | 0/1 | 0/1 | — | — | enable/disable crosshair |
| `crosshair` | — | 0 to 2 | — | — | — | — | enable/disable crosshair (0: off, 1: on, 2: on [autoaim]) |
| `crosshairoffsetx` | — | -32 to 32 | — | — | — | — | set X axis offset for crosshair (-32 to 32) |
| `crosshairoffsety` | — | -32 to 32 | — | — | — | — | set Y axis offset for crosshair (-32 to 32) |
| `crosshairscale` | — | — | 10 to 100 | — | — | — | changes the size of the crosshair |
| `deliriumblur` | 0/1 | 0/1 | — | — | — | — | enable/disable delirium blur effect(polymost) |
| `demoplay_diffs` | — | — | 0/1 | — | — | — | enable/disable application of diffs in demo playback |
| `demoplay_showsync` | — | — | 0/1 | — | — | — | enable/disable display of sync status |
| `demorec_diffcompress` | — | — | 0 to 1 | — | — | — | Compression method for diffs. (0: none, 1: KSLZW) |
| `demorec_diffs` | — | — | 0/1 | — | — | — | enable/disable diff recording in demos |
| `demorec_difftics` | — | — | 2 to 1800 | — | — | — | sets game tic interval after which a diff is recorded |
| `demorec_force` | — | — | 0/1 | — | — | — | enable/disable forced demo recording |
| `demorec_seeds` | — | — | 0/1 | — | — | — | enable/disable recording of random seed for later sync checking |
| `demorec_synccompress` | — | — | 0 to 1 | — | — | — | Compression method for input. (0: none, 1: KSLZW) |
| `fov` | 75 to 140 | 75 to 140 | 70 to 120 | 60 to 140 | — | — | change the field of view |
| `horizcenter` | 0/1 | 0/1 | — | — | — | — | enable/disable centered horizon line |
| `lz4compressionlevel` | 1 to 32 | 1 to 32 | 1 to 32 | 1 to 32 | 1 to 32 | 1 to 32 | adjust LZ4 compression level used for savegames |
| `model` | — | 0/1 | — | — | — | — | set player model for multiplayer (0: caleb, 1: cultist) |
| `sensitivity` | 0 to 100 | 0 to 100 | 0 to 100 | 0 to 100 | 0 to 100 | 0 to 100 | master mouse sensitivity multiplier |
| `skill` | — | 0 to 4 | — | — | — | — | changes the skill handicap for multiplayer (default: 2, range: 0-4) |
| `skill` | — | — | 0 to 5 | — | — | — | changes the game skill setting |
| `sys_timer` | 0 to 4 | 0 to 4 | 0 to 4 | 0 to 4 | 0 to 4 | 0 to 4 | engine timing backend: |
| `team` | — | 0 to 2 | — | — | — | — | set preferred team in multiplayer (0: none, 1: blue, 2: red) |
| `team` | — | — | 0 to 3 | — | — | — | change team in multiplayer |
| `wchoice` | — | — | Text | — | — | — | sets weapon autoselection order |
| `win_boostpriority` | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | 0 to 2 | Windows process priority class: |
| `win_performancemode` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | Windows performance mode: |
| `win_systemtimermode` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | Windows timer interrupt resolution: |
| `win_togglecomposition` | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | disables Windows Vista/7 DWM composition |
