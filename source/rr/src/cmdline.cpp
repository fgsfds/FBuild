//-------------------------------------------------------------------------
/*
Copyright (C) 2016 EDuke32 developers and contributors

This file is part of EDuke32.

EDuke32 is free software; you can redistribute it and/or
modify it under the terms of the GNU General Public License version 2
as published by the Free Software Foundation.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program; if not, write to the Free Software
Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA  02110-1301, USA.
*/
//-------------------------------------------------------------------------

#include "app_profile.h"
#include "pathutil.h"
#include "duke3d.h"
#include "savedir.h"
#include "demo.h"
#include "screens.h"
#include "renderlayer.h"
#include "cmdline.h"

int32_t g_commandSetup = 0;
int32_t g_noSetup = 0;
int32_t g_noAutoLoad = 0;
int32_t g_noSound = 0;
int32_t g_noMusic = 0;
const char *CommandMap = NULL;
const char *CommandName = NULL;
int32_t g_forceWeaponChoice = 0;
int32_t g_fakeMultiMode = 0;

static void G_AddDemo(const char* param)
{
    Bstrncpyz(tempbuf, param, sizeof(tempbuf));
    char * colon = (char *) Bstrrchr(tempbuf, ':');
    int32_t framespertic=-1, numrepeats=1;

    if (colon && colon > tempbuf+1 && Bisdigit(colon[1]))
    {
        // -playback <filename>:<num>[,<num>]
        // profiling options
        *(colon++) = 0;
        Bsscanf(colon, "%d,%d", &framespertic, &numrepeats);
    }

    Demo_SetFirst(tempbuf);

    if (framespertic < 0)
    {
        initprintf("Play demo %s.\n", g_firstDemoFile);
    }
    else
    {
        framespertic = clamp(framespertic, 0, 8)+1;
        // TODO: repeat count and gathering statistics.
        initprintf("Profile demo %s, %d frames/gametic, repeated 1x.\n", g_firstDemoFile,
            framespertic-1);
        Demo_PlayFirst(framespertic, 1);
        g_noLogo = 1;
    }
}

void G_CheckCommandLine(int32_t argc, char const * const * argv)
{
    int16_t i = 1, j;
    const char *c;

    ud.fta_on = 1;
    ud.god = 0;
    ud.m_respawn_items = 0;
    ud.m_respawn_monsters = 0;
    ud.m_respawn_inventory = 0;
    ud.warp_on = 0;
    ud.cashman = 0;
    ud.m_player_skill = ud.player_skill = 2;
    g_player[0].wchoice[0] = 3;
    g_player[0].wchoice[1] = 4;
    g_player[0].wchoice[2] = 5;
    g_player[0].wchoice[3] = 7;
    g_player[0].wchoice[4] = 8;
    g_player[0].wchoice[5] = 6;
    g_player[0].wchoice[6] = 0;
    g_player[0].wchoice[7] = 2;
    g_player[0].wchoice[8] = 9;
    g_player[0].wchoice[9] = 1;
    Bsprintf(ud.wchoice, "3457860291");

#ifdef HAVE_CLIPSHAPE_FEATURE
    // pre-form the default 10 clipmaps
    for (j = '0'; j<='9'; ++j)
    {
        char clipshape[16] = "_clipshape0.map";

        clipshape[10] = j;
        g_clipMapFiles.append(Xstrdup(clipshape));
    }
#endif

    if (argc > 1)
    {
        do
        {
            c = argv[i];
            if (!Bstrcasecmp(c+1, "addon"))
            {
                if (argc > i+1)
                {
                    g_addonNum = Batoi(argv[i+1]);

                    if (g_addonNum > ADDON_NONE && g_addonNum < NUMADDONS)
                        g_noSetup = 1;
                    else
                    {
                        LOG_F(ERROR, "Invalid expansion number: %s", argv[i + 1]);
                        Bexit(1);
                    }

                    i++;
                }
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "grp"))
            {
                if (argc > i+1)
                {
                    G_AddGroup(argv[i+1]);
                    i++;
                }
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "savedir"))
            {
                if (++i >= argc || !G_SetSaveDir(argv[i]))
                {
                    LOG_F(ERROR, "Invalid or inaccessible -savedir directory");
                    Bexit(1);
                }
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "game_dir"))
            {
                if (++i >= argc || !argv[i][0] || Bstrlen(argv[i]) >= sizeof(g_modDir))
                {
                    LOG_F(ERROR, "Missing or overlong -game_dir path");
                    Bexit(1);
                }
                Bstrcpy(g_modDir, argv[i]);
                G_AddPath(g_modDir);
                ++i;
                continue;
            }
            if (auto *target = g_appProfile.option(c+1))
            {
                if (++i >= argc || !argv[i][0] || argv[i][0] == '-')
                {
                    LOG_F(ERROR, "Expected a path after %s", c);
                    Bexit(2);
                }
                *target = argv[i++];
                if (target == &g_appProfile.playback)
                    G_AddDemo(*target);
                if (target == &g_appProfile.record)
                    ud.m_recstat = 1;
                continue;
            }
            if (!Bstrcasecmp(c+1, "gamegrp"))
            {
                if (argc > i+1)
                {
                    auto const name = MainGroupName(argv[i + 1]);
                    if (!name)
                    {
                        LOG_F(ERROR, "Invalid -gamegrp path: %s", argv[i + 1]);
                        Bexit(1);
                    }
                    clearGrpNamePtr();
                    g_grpNamePtr = dup_filename(name);
                    i++;
                }
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "nam"))
            {
                g_gameType = GAMEFLAG_NAM;
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "napalm"))
            {
                g_gameType = GAMEFLAG_NAM|GAMEFLAG_NAPALM;
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "setup"))
            {
                g_commandSetup = TRUE;
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "nosetup"))
            {
                g_noSetup = 1;
                g_commandSetup = 0;
                i++;
                continue;
            }
#ifdef _WIN32
            if (!Bstrcasecmp(c+1, "nodinput"))
            {
                VLOG_F(LOG_INPUT, "DirectInput (controller) support disabled");
                g_controllerSupportFlags |= CONTROLLER_NO_DINPUT;
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "noxinput"))
            {
                VLOG_F(LOG_INPUT, "XInput (controller) support disabled");
                g_controllerSupportFlags |= CONTROLLER_NO_XINPUT;
                i++;
                continue;
            }
#endif
            if (!Bstrcasecmp(c+1, "nocontroller"))
            {
                VLOG_F(LOG_INPUT, "Controller support disabled.");
                g_controllerSupportFlags |= CONTROLLER_DISABLED;
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "noautoload"))
            {
                initprintf("Autoload disabled\n");
                g_noAutoLoad = 1;
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "port"))
            {
                if (argc > i+1)
                {
                    g_netPort = Batoi(argv[i+1]);
                    i++;
                }
                i++;
                continue;
            }
#ifndef NETCODE_DISABLE
            if (!Bstrcasecmp(c+1, "server"))
            {
                g_networkMode = NET_SERVER;
                g_noSetup = g_noLogo = TRUE;
                i++;
                continue;
            }
            //if (!Bstrcasecmp(c+1, "dedicated"))
            //{
            //    g_networkMode = NET_DEDICATED_SERVER;
            //    g_noSetup = g_noLogo = TRUE;
            //    i++;
            //    continue;
            //}
            if (!Bstrcasecmp(c+1, "connect"))
            {
                if (argc > i+1)
                {
                    Net_Connect(argv[i+1]);
                    g_noSetup = g_noLogo = TRUE;
                    i++;
                }
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "password"))
            {
                if (argc > i+1)
                {
                    Bstrncpyz(g_netPassword, argv[i+1], sizeof(g_netPassword));
                    i++;
                }
                i++;
                continue;
            }
#endif
            if (!Bstrcasecmp(c+1, "name"))
            {
                if (argc > i+1)
                {
                    CommandName = argv[i+1];
                    i++;
                }
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "map"))
            {
                if (argc > i+1)
                {
                    CommandMap = argv[i+1];
                    i++;
                }
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "rts"))
            {
                if (argc > i+1)
                {
                    free(g_rtsNamePtr);
                    g_rtsNamePtr = dup_filename(argv[i+1]);
                    initprintf("Using RTS file \"%s\".\n", g_rtsNamePtr);
                    i++;
                }
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "con"))
            {
                if (argc > i+1)
                {
                    G_AddCon(argv[i+1]);
                    i++;
                }
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "conmodule"))
            {
                if (argc > i+1)
                {
                    G_AddConModule(argv[i+1]);
                    i++;
                }
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "def"))
            {
                if (argc > i+1)
                {
                    G_AddDef(argv[i+1]);
                    i++;
                }
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "defmodule"))
            {
                if (argc > i+1)
                {
                    G_AddDefModule(argv[i+1]);
                    i++;
                }
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "path"))
            {
                if (argc > i+1)
                {
                    G_AddPath(argv[i+1]);
                    i++;
                }
                i++;
                continue;
            }
#ifdef HAVE_CLIPSHAPE_FEATURE
            if (!Bstrcasecmp(c+1, "clipmap"))
            {
                if (argc > i+1)
                {
                    G_AddClipMap(argv[i+1]);
                    i++;
                }
                i++;
                continue;
            }
#endif
            if (!Bstrcasecmp(c+1, "condebug"))
            {
                g_scriptDebug = max(1, Batoi(argv[++i]));
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "nodemo"))
            {
                g_noDemo = true;
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "nologo"))
            {
                g_noLogo = 1;
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "rotatesprite-no-widescreen"))
            {
                g_rotatespriteNoWidescreen = 1;
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "listgames") || !Bstrcasecmp(c+1, "diagnostics"))
            {
                g_appProfile.listGames = true;
                g_appProfile.diagnostics |= !Bstrcasecmp(c+1, "diagnostics");
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "safe"))
            {
                g_appProfile.safe = true;
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "portable"))
            {
                g_appProfile.portable = true;
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "cachesize"))
            {
                if (argc > i+1)
                {
                    uint32_t j = Batol(argv[i+1]);
                    MAXCACHE1DSIZE = j<<10;
                    initprintf("Cache size: %dkB\n", j);
                    i++;
                }
                i++;
                continue;
            }
            if (!Bstrcasecmp(c+1, "noinstancechecking"))
            {
                i++;
                continue;
            }
#if defined(RENDERTYPEWIN) && defined(USE_OPENGL)
            if (!Bstrcasecmp(c+1, "forcegl"))
            {
                forcegl = 1;
                i++;
                continue;
            }
#endif
            // the following two dummy entries allow us to serve as a drop-in replacement for NAM on Steam
            if (!Bstrcasecmp(c+1, "level"))
            {
                ud.warp_on = 1;
                ud.m_level_number = ud.level_number = clamp(Batoi(argv[++i]), 1, MAXLEVELS) - 1;
            }
            else if (!Bstrcasecmp(c+1, "episode"))
            {
                ud.warp_on = 1;
                ud.m_volume_number = ud.volume_number = clamp(Batoi(argv[++i]), 1, MAXVOLUMES) - 1;
            }
            else if (!Bstrcasecmp(c+1, "skill"))
            {
                ud.m_player_skill = ud.player_skill = clamp(Batoi(argv[++i]), 0, g_skillCnt);
                if (ud.m_player_skill == 4)
                    ud.m_respawn_monsters = ud.respawn_monsters = 1;
            }
            else if (!Bstrcasecmp(c+1, "nomonsters"))
            {
                ud.m_monsters_off = 1;
                ud.m_player_skill = ud.player_skill = 0;
            }
            else if (!Bstrcasecmp(c+1, "nosound"))
                g_noSound = 2;
            else if (!Bstrcasecmp(c+1, "nomusic"))
                g_noMusic = 1;
            else if (!Bstrcasecmp(c+1, "playerai"))
                ud.playerai = 1;
            else if (!Bstrcasecmp(c+1, "coords"))
                ud.coords = 1;
            else if (!Bstrcasecmp(c+1, "coop"))
                ud.m_coop = max(0, Batoi(argv[++i])-1);
            else if (!Bstrcasecmp(c+1, "players"))
            {
                ud.multimode = g_fakeMultiMode = clamp(Batoi(argv[++i]), 2, MAXPLAYERS);
                ud.m_coop = ud.coop = 0;
                ud.m_marker = ud.marker = 1;
                ud.m_respawn_monsters = ud.respawn_monsters = 1;
                ud.m_respawn_items = ud.respawn_items = 1;
                ud.m_respawn_inventory = ud.respawn_inventory = 1;
            }
            else if (!Bstrcasecmp(c+1, "respawn"))
            {
                auto const mode = argv[++i];
                if (!Bstrcasecmp(mode, "enemies") || !Bstrcasecmp(mode, "all")) ud.m_respawn_monsters = 1;
                if (!Bstrcasecmp(mode, "items") || !Bstrcasecmp(mode, "all")) ud.m_respawn_items = 1;
                if (!Bstrcasecmp(mode, "inventory") || !Bstrcasecmp(mode, "all")) ud.m_respawn_inventory = 1;
            }
            else if (!Bstrcasecmp(c+1, "weaponorder"))
            {
                g_forceWeaponChoice = 1;
                char const *order = argv[++i];
                for (j = 0; j < 10; ++j)
                {
                    ud.wchoice[j] = *order ? *order++ : j == 9 ? '1' : '2';
                    g_player[0].wchoice[j] = ud.wchoice[j] - '0';
                }
            }
            ++i;
        } while (i < argc);
    }
}
