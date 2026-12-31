//-------------------------------------------------------------------------
/*
Copyright (C) 2010-2019 EDuke32 developers and contributors
Copyright (C) 2019 Nuke.YKT

This file is part of NBlood.

NBlood is free software; you can redistribute it and/or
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
#include <stdio.h>
#include <string.h>
#include "app_profile.h"
#include "common.h"
#include "common_game.h"
#include "keyboard.h"
#include "control.h"
#include "osd.h"
#include "mmulti.h"

#include "blood.h"
#include "controls.h"
#include "demo.h"
#include "fire.h"
#include "gamemenu.h"
#include "globals.h"
#include "levels.h"
#include "menu.h"
#include "messages.h"
#include "misc.h"
#include "music.h"
#include "network.h"
#include "player.h"
#include "screen.h"
#include "view.h"

int nBuild = 0;

void ReadGameOptionsLegacy(GAMEOPTIONS &gameOptions, GAMEOPTIONSLEGACY &gameOptionsLegacy)
{
    gameOptions.nGameType = gameOptionsLegacy.nGameType;
    gameOptions.nDifficulty = gameOptionsLegacy.nDifficulty;
    gameOptions.nEpisode = gameOptionsLegacy.nEpisode;
    gameOptions.nLevel = gameOptionsLegacy.nLevel;
    Bmemcpy(gameOptions.zLevelName, gameOptionsLegacy.zLevelName, sizeof(gameOptionsLegacy.zLevelName));
    gameOptions.zLevelName[sizeof(gameOptionsLegacy.zLevelName)-1] = 0;
    Bmemcpy(gameOptions.zLevelSong, gameOptionsLegacy.zLevelSong, sizeof(gameOptionsLegacy.zLevelSong));
    gameOptions.zLevelSong[sizeof(gameOptionsLegacy.zLevelSong)-1] = 0;
    gameOptions.nTrackNumber = gameOptionsLegacy.nTrackNumber;
    gameOptions.nSaveGameSlot = gameOptionsLegacy.nSaveGameSlot;
    gameOptions.picEntry = gameOptionsLegacy.picEntry;
    gameOptions.uMapCRC = gameOptionsLegacy.uMapCRC;
    gameOptions.nMonsterSettings = gameOptionsLegacy.nMonsterSettings;
    gameOptions.uGameFlags = gameOptionsLegacy.uGameFlags;
    gameOptions.uNetGameFlags = gameOptionsLegacy.uNetGameFlags;
    gameOptions.nWeaponSettings = gameOptionsLegacy.nWeaponSettings;
    gameOptions.nItemSettings = gameOptionsLegacy.nItemSettings;
    gameOptions.nRespawnSettings = gameOptionsLegacy.nRespawnSettings;
    gameOptions.nTeamSettings = gameOptionsLegacy.nTeamSettings;
    gameOptions.nMonsterRespawnTime = gameOptionsLegacy.nMonsterRespawnTime;
    gameOptions.nWeaponRespawnTime = gameOptionsLegacy.nWeaponRespawnTime;
    gameOptions.nItemRespawnTime = gameOptionsLegacy.nItemRespawnTime;
    gameOptions.nSpecialRespawnTime = gameOptionsLegacy.nSpecialRespawnTime;
    gameOptions.nEnemyQuantity = gameOptions.nDifficulty;
    gameOptions.nEnemyHealth = gameOptions.nDifficulty;
    gameOptions.nEnemySpeed = 0;
    gameOptions.nPlayerSpeed = 0;
    gameOptions.nPlayerWater = 0;
    gameOptions.bEnemyShuffle = false;
    gameOptions.bPitchforkOnly = false;
    gameOptions.bPermaDeath = 0;
    gameOptions.bDamage2X = 0;
    gameOptions.bFriendlyFire = true;
    gameOptions.nKeySettings = 0;
    gameOptions.bItemWeaponSettings = 0;
    gameOptions.bAutoTeams = 1;
    gameOptions.nSpawnProtection = 0;
    gameOptions.nSpawnWeapon = 0;
    gameOptions.uSpriteBannedFlags = BANNED_NONE;
}

#include "../common/demo_dos.h"

CDemo gDemo;

CDemo::CDemo()
{
    nBuild = 4;
    bRecording = 0;
    bPlaying = 0;
    at3 = 0;
    hPFile = -1;
    hRFile = NULL;
    nInputTicks = 0;
    pFirstDemo = NULL;
    pCurrentDemo = NULL;
    nDemosFound = 0;
    at2 = 0;
    memset(&atf, 0, sizeof(atf));
}

CDemo::~CDemo()
{
    bRecording = 0;
    bPlaying = 0;
    at3 = 0;
    nInputTicks = 0;
    memset(&atf, 0, sizeof(atf));
    if (hPFile >= 0)
    {
        kclose(hPFile);
        hPFile = -1;
    }
    if (hRFile != NULL)
    {
        fclose(hRFile);
        hRFile = NULL;
    }
    auto pNextDemo = pFirstDemo;
    for (auto pDemo = pFirstDemo; pDemo != NULL; pDemo = pNextDemo)
    {
        pNextDemo = pDemo->pNext;
        delete pDemo;
    }
    pFirstDemo = NULL;
    pCurrentDemo = NULL;
    nDemosFound = 0;
}

bool CDemo::Create(const char *pzFile)
{
    if (bRecording || bPlaying)
        return false;
    const char *ext = pzFile ? Bstrrchr(pzFile, '.') : nullptr;
    m_bLegacy = pzFile ? (ext && !Bstrcasecmp(ext, ".dem")) : VanillaMode();
    if (pzFile)
        hRFile = g_appProfile.createDemo(pzFile);
    else
    {
        const char *prefix = BloodIniPre;
        for (const char *p = prefix; *p; ++p)
            if (*p == '/' || *p == '\\')
                prefix = p + 1;
        for (int i = 0; i < 1000 && !hRFile; ++i)
        {
            char name[BMAX_PATH];
            if ((unsigned)Bsnprintf(name, sizeof(name), "%s%03d.%s", prefix, i, m_bLegacy ? "dem" : "edm") >= sizeof(name))
                return false;
            hRFile = g_appProfile.createDemo(name);
            if (!hRFile && errno != EEXIST)
                break;
        }
    }
    if (!hRFile)
        return false;
    bRecording = 1;
    nInputTicks = 0;
    return true;
}

void CDemo::Write(GINPUT *pPlayerInputs)
{
    dassert(pPlayerInputs != NULL);
    if (!bRecording)
        return;
    if (nInputTicks == 0)
    {
        atf.signature = m_bLegacy ? 0x1a4d4544 : 0x1a44454e;
        atf.nVersion = m_bLegacy ? BloodVersion : BYTEVERSION;
        atf.nBuild = nBuild;
        atf.nInputCount = 0;
        atf.nNetPlayers = gNetPlayers;
        atf.nMyConnectIndex = myconnectindex;
        atf.nConnectHead = connecthead;
        memcpy(atf.connectPoints, connectpoint2, sizeof(atf.connectPoints));
        fwrite(&atf, sizeof(atf), 1, hRFile);
        if (m_bLegacy)
        {
            GAMEOPTIONSLEGACY options = {};
            WriteGameOptionsLegacy(options, gGameOptions);
            fwrite(&options, sizeof(options), 1, hRFile);
        }
        else
        {
            fwrite(&gGameOptions, sizeof(gGameOptions), 1, hRFile);
            for (int i = 0; i < 8; ++i)
            {
                auto const &profile = gProfile[i];
                profiles[i] = { uint8_t(profile.nAutoAim), uint8_t(profile.nWeaponSwitch),
                                uint8_t(profile.bWeaponFastSwitch), uint8_t(profile.nWeaponHBobbing) };
            }
            fwrite(profiles, sizeof(profiles), 1, hRFile);
        }
    }
    for (int p = connecthead; p >= 0; p = connectpoint2[p])
    {
        memcpy(&at1aa[nInputTicks&1023], &pPlayerInputs[p], sizeof(GINPUT));
        nInputTicks++;
        if ((nInputTicks&(kInputBufferSize-1))==0)
            FlushInput(kInputBufferSize);
    }
}

void CDemo::Close(void)
{
    if (bRecording)
    {
        if (nInputTicks&(kInputBufferSize-1))
            FlushInput(nInputTicks&(kInputBufferSize-1));
        atf.nInputCount = nInputTicks;
#if B_BIG_ENDIAN == 1
        atf.nInputCount = B_LITTLE32(atf.nInputCount);
#endif
        // The two formats have different options blocks. Patch only the count.
        if (fseek(hRFile, offsetof(DEMOHEADER, nInputCount), SEEK_SET) ||
            fwrite(&atf.nInputCount, sizeof(atf.nInputCount), 1, hRFile) != 1 || ferror(hRFile))
            LOG_F(ERROR, "Failed to finalize Blood demo");
    }
    if (hPFile >= 0)
    {
        kclose(hPFile);
        hPFile = -1;
    }
    if (hRFile != NULL)
    {
        fclose(hRFile);
        hRFile = NULL;
    }
    bRecording = 0;
    bPlaying = 0;
}

bool CDemo::SetupPlayback(const char *pzFile)
{
    bRecording = 0;
    bPlaying = 0;
    if (pzFile)
    {
        hPFile = g_appProfile.openDemo(pzFile);
        if (hPFile == -1)
            return false;
    }
    else
    {
        if (!pCurrentDemo)
            return false;
        hPFile = kopen4loadfrommod(pCurrentDemo->zName, 0);
        if (hPFile == -1)
            return false;
    }
    auto invalidDemo = [this]() {
        kclose(hPFile);
        hPFile = -1;
        return false;
    };
    if (kread(hPFile, &atf, sizeof(DEMOHEADER)) != sizeof(DEMOHEADER))
        return invalidDemo();
#if B_BIG_ENDIAN == 1
    atf.signature = B_LITTLE32(atf.signature);
    atf.nVersion = B_LITTLE16(atf.nVersion);
    atf.nBuild = B_LITTLE32(atf.nBuild);
    atf.nInputCount = B_LITTLE32(atf.nInputCount);
    atf.nNetPlayers = B_LITTLE32(atf.nNetPlayers);
    atf.nMyConnectIndex = B_LITTLE16(atf.nMyConnectIndex);
    atf.nConnectHead = B_LITTLE16(atf.nConnectHead);
    for (int i = 0; i < 8; i++)
        atf.connectPoints[i] = B_LITTLE16(atf.connectPoints[i]);
#endif
    m_bLegacy = atf.signature == 0x1a4d4544;
    if ((!m_bLegacy && atf.signature != 0x1a44454e) || atf.nInputCount <= 0 ||
        atf.nNetPlayers < 1 || atf.nNetPlayers > 8 || atf.nInputCount % atf.nNetPlayers ||
        (unsigned)atf.nMyConnectIndex >= 8 || (unsigned)atf.nConnectHead >= 8)
        return invalidDemo();
    int index = atf.nConnectHead;
    unsigned players = 0;
    for (int i = 0; i < atf.nNetPlayers; ++i)
    {
        if ((unsigned)index >= 8 || (players & (1u << index)))
            return invalidDemo();
        players |= 1u << index;
        index = atf.connectPoints[index];
    }
    if (index >= 0 || !(players & (1u << atf.nMyConnectIndex)))
        return invalidDemo();
    if (m_bLegacy)
    {
        GAMEOPTIONSLEGACY gameOptions;
        if (BloodVersion != atf.nVersion || kread(hPFile, &gameOptions, sizeof(gameOptions)) != sizeof(gameOptions))
            return invalidDemo();
        m_gameOptions = {};
        ReadGameOptionsLegacy(m_gameOptions, gameOptions);
    }
    else
    {
        if (BYTEVERSION != atf.nVersion || kread(hPFile, &m_gameOptions, sizeof(m_gameOptions)) != sizeof(m_gameOptions))
            return invalidDemo();
        if (kread(hPFile, profiles, sizeof(profiles)) != sizeof(profiles))
            return invalidDemo();
    }
    if ((unsigned)m_gameOptions.nEpisode >= kMaxEpisodes || (unsigned)m_gameOptions.nLevel >= kMaxLevels ||
        (unsigned)m_gameOptions.nDifficulty > 4)
        return invalidDemo();
    if (int64_t(atf.nInputCount) * (m_bLegacy ? 22 : 20) > kfilelength(hPFile) - ktell(hPFile))
        return invalidDemo();
    m_gameOptions.szRandomizerSeed[sizeof(m_gameOptions.szRandomizerSeed)-1] = 0;
    m_gameOptions.zLevelName[sizeof(m_gameOptions.zLevelName)-1] = 0;
    m_gameOptions.zLevelSong[sizeof(m_gameOptions.zLevelSong)-1] = 0;
    m_gameOptions.szUserMap[sizeof(m_gameOptions.szUserMap)-1] = 0;
#if B_BIG_ENDIAN == 1
    m_gameOptions.nEpisode = B_LITTLE32(m_gameOptions.nEpisode);
    m_gameOptions.nLevel = B_LITTLE32(m_gameOptions.nLevel);
    m_gameOptions.nTrackNumber = B_LITTLE32(m_gameOptions.nTrackNumber);
    m_gameOptions.nSaveGameSlot = B_LITTLE16(m_gameOptions.nSaveGameSlot);
    m_gameOptions.picEntry = B_LITTLE32(m_gameOptions.picEntry);
    m_gameOptions.uMapCRC = B_LITTLE32(m_gameOptions.uMapCRC);
    m_gameOptions.uGameFlags = B_LITTLE32(m_gameOptions.uGameFlags);
    m_gameOptions.uNetGameFlags = B_LITTLE32(m_gameOptions.uNetGameFlags);
    m_gameOptions.nMonsterRespawnTime = B_LITTLE32(m_gameOptions.nMonsterRespawnTime);
    m_gameOptions.nWeaponRespawnTime = B_LITTLE32(m_gameOptions.nWeaponRespawnTime);
    m_gameOptions.nItemRespawnTime = B_LITTLE32(m_gameOptions.nItemRespawnTime);
    m_gameOptions.nSpecialRespawnTime = B_LITTLE32(m_gameOptions.nSpecialRespawnTime);
#endif
    bRecording = 0;
    bPlaying = 1;
    return 1;
}

void CDemo::ProcessKeys(void)
{
    switch (gInputMode)
    {
    case INPUT_MODE_1:
    {
        const char bQuickLoadFromMenu = (gGameOptions.nGameType == kGameTypeSinglePlayer) && !gGameOptions.bPermaDeath && keyGetState(sc_F9);
        gGameMenuMgr.Process();
        if (bQuickLoadFromMenu)
            DoQuickLoad(true);
        break;
    }
    case INPUT_MODE_2:
        gPlayerMsg.ProcessKeys();
        break;
    case INPUT_MODE_0:
    {
        char nKey;
        while ((nKey = keyGetScan()) != 0)
        {
	        char UNUSED(alt) = keystatus[sc_LeftAlt] | keystatus[sc_RightAlt];
	        char UNUSED(ctrl) = keystatus[sc_LeftControl] | keystatus[sc_RightControl];
            switch (nKey)
            {
            case sc_Escape:
                if (!CGameMenuMgr::m_bActive)
                {
                    gGameMenuMgr.Push(&menuMain, -1);
                    at2 = 1;
                }
                break;
            case sc_F12:
                gViewIndex = connectpoint2[gViewIndex];
                if (gViewIndex == -1)
                    gViewIndex = connecthead;
                gView = &gPlayer[gViewIndex];
                break;
            }
        }
        if (!nKey && CONTROL_JoystickEnabled)
        {
            static int32_t joyold = 0;
            int32_t joy = JOYSTICK_GetControllerButtons() == (1 << CONTROLLER_BUTTON_START);
            if (joy && !joyold)
            {
                JOYSTICK_ClearAllButtons();
                if (!CGameMenuMgr::m_bActive)
                {
                    gGameMenuMgr.Push(&menuMain, -1);
                    at2 = 1;
                }
            }
            joyold = joy;
        }
        break;
    default:
        gInputMode = INPUT_MODE_0;
        break;
    }
    }
}

void CDemo::Playback(void)
{
    CONTROL_BindsEnabled = false;
    ready2send = 0;
    int v4 = 0;
    if (!CGameMenuMgr::m_bActive)
    {
        gGameMenuMgr.Push(&menuMain, -1);
        if (gSetup.firstlaunch)
            gGameMenuMgr.Push(&menuFirstLaunch, -1);
        at2 = 1;
    }
    gNetFifoClock = totalclock;
    gViewMode = 3;
_DEMOPLAYBACK:
    while (bPlaying && !gQuitGame)
    {
        while (totalclock >= gNetFifoClock && !gQuitGame)
        {
            if (!v4)
            {
                viewResizeView(gViewSize);
                viewSetMessage("");
                gNetPlayers = atf.nNetPlayers;
                nInputTicks = atf.nInputCount;
                myconnectindex = atf.nMyConnectIndex;
                connecthead = atf.nConnectHead;
                for (int i = 0; i < 8; i++)
                    connectpoint2[i] = atf.connectPoints[i];
                memset(gNetFifoHead, 0, sizeof(gNetFifoHead));
                gNetFifoTail = 0;
                //memcpy(connectpoint2, aimHeight.connectPoints, sizeof(aimHeight.connectPoints));
                memcpy(&gGameOptions, &m_gameOptions, sizeof(GAMEOPTIONS));
                gGameOptions.uGameFlags &= ~kGameFlagContinuing; // don't let demo attempt to load player health from gHealthTemp
                playerSetSkill(gGameOptions.nDifficulty); // set skill to same value as current difficulty
                for (int i = 0; i < kMaxPlayers; i++)
                    playerInit(i, 0);
                StartLevel(&gGameOptions);
                for (int i = 0; i < kMaxPlayers; i++) // force player settings for demos
                {
                    gProfile[i].nAutoAim = m_bLegacy ? !noAim : profiles[i].aim;
                    gProfile[i].nWeaponSwitch = m_bLegacy ? 1 : profiles[i].weaponSwitch;
                    gProfile[i].bWeaponFastSwitch = m_bLegacy ? 0 : profiles[i].fastSwitch;
                    gProfile[i].nWeaponHBobbing = m_bLegacy ? 1 : profiles[i].bobbing;
                    gProfileNet[i] = gProfile[i];
                }
            }
            ready2send = 0;
            OSD_DispatchQueued();
            if (!gDemo.bPlaying)
                break;
            ProcessKeys();
            for (int p = connecthead; p >= 0; p = connectpoint2[p])
            {
                if ((v4&1023) == 0)
                {
                    unsigned int nSize = nInputTicks-v4;
                    if (nSize > kInputBufferSize)
                        nSize = kInputBufferSize;
                    ReadInput(nSize);
                }
                memcpy(&gFifoInput[gNetFifoHead[p]&255], &at1aa[v4&1023], sizeof(GINPUT));
                gNetFifoHead[p]++;
                v4++;
                if (v4 >= atf.nInputCount)
                {
                    ready2send = 0;
                    if (nDemosFound > 1)
                    {
                        v4 = 0;
                        Close();
                        NextDemo();
                        gNetFifoClock = totalclock;
                        goto _DEMOPLAYBACK;
                    }
                    else
                    {
                        int const nOffset = sizeof(DEMOHEADER)+(m_bLegacy ? sizeof(GAMEOPTIONSLEGACY) : sizeof(GAMEOPTIONS)+sizeof(profiles));
                        klseek(hPFile, nOffset, SEEK_SET);
                        v4 = 0;
                    }
                }
            }
            gNetFifoClock += kTicsPerFrame;
            if (!gQuitGame)
                ProcessFrame();
            ready2send = 0;
        }
        if (engineFPSLimit())
        {
            if (handleevents() && quitevent)
            {
                KB_KeyDown[sc_Escape] = 1;
                quitevent = 0;
            }
            MUSIC_Update();
            viewDrawScreen();
            if (gInputMode == INPUT_MODE_1 && CGameMenuMgr::m_bActive)
            {
                if (gGameStarted && gViewDim) // dim background
                    viewDimScreen();
                gGameMenuMgr.Draw();
            }
            videoNextPage();
        }
        if (TestBitString(gotpic, 2342))
        {
            FireProcess();
            ClearBitString(gotpic, 2342);
        }
    }
    Close();
}

void CDemo::StopPlayback(void)
{
    bPlaying = 0;
}

void CDemo::LoadDemoInfo(void)
{
    auto pDemo = &pFirstDemo;
    const int opsm = pathsearchmode;
    nDemosFound = 0;
    pathsearchmode = 0;
    char zFN[BMAX_PATH];
    Bsnprintf(zFN, BMAX_PATH, "%s*.dem", loguru::filename(BloodIniPre));
    auto pList = klistpath("/", zFN, BUILDVFS_FIND_FILE);
    auto pIterator = pList;
    while (pIterator != NULL)
    {
        int const hFile = kopen4loadfrommod(pIterator->name, 0);
        if (hFile == -1)
            ThrowError("Error loading demo file header.");
        kread(hFile, &atf, sizeof(atf));
        kclose(hFile);
#if B_BIG_ENDIAN == 1
        atf.signature = B_LITTLE32(atf.signature);
        atf.nVersion = B_LITTLE16(atf.nVersion);
#endif
        if ((atf.signature == 0x1a4d4544 /* '\x1aMED' */&& atf.nVersion == BloodVersion))
        {
            *pDemo = new DEMOCHAIN;
            (*pDemo)->pNext = NULL;
            Bstrncpyz((*pDemo)->zName, pIterator->name, sizeof((*pDemo)->zName));
            nDemosFound++;
            pDemo = &(*pDemo)->pNext;
        }
        pIterator = pIterator->next;
    }
    klistfree(pList);
    pathsearchmode = opsm;
    pCurrentDemo = pFirstDemo;
}

void CDemo::NextDemo(void)
{
    pCurrentDemo = pCurrentDemo->pNext ? pCurrentDemo->pNext : pFirstDemo;
    SetupPlayback(NULL);
}

#define kInputSize 22
static char pBuffer[kInputSize*kInputBufferSize];

void CDemo::FlushInput(int nCount)
{
    if (m_bLegacy)
        WriteDosInputs(hRFile, at1aa, nCount);
    else
        fwrite(at1aa, sizeof(GINPUT), nCount, hRFile);
}

void CDemo::ReadInput(int nCount)
{
    if (!m_bLegacy)
    {
        kread(hPFile, at1aa, sizeof(GINPUT)*nCount);
        return;
    }
    kread(hPFile, pBuffer, kInputSize*nCount);
    BitReader bitReader(pBuffer, sizeof(pBuffer));
    memset(at1aa, 0, nCount * sizeof(GINPUT));
    for (int i = 0; i < nCount; i++)
    {
        GINPUT *pInput = &at1aa[i];
        pInput->syncFlags.buttonChange = bitReader.readBit();
        pInput->syncFlags.keyChange = bitReader.readBit();
        pInput->syncFlags.useChange = bitReader.readBit();
        pInput->syncFlags.weaponChange = bitReader.readBit();
        pInput->syncFlags.mlookChange = bitReader.readBit();
        pInput->syncFlags.run = bitReader.readBit();
        bitReader.skipBits(26);
        pInput->forward = bitReader.readSigned(8) << 8;
        pInput->q16turn = fix16_from_int(bitReader.readSigned(16)) >> 2;
        pInput->strafe = bitReader.readSigned(8) << 8;
        pInput->buttonFlags.jump = bitReader.readBit();
        pInput->buttonFlags.crouch = bitReader.readBit();
        pInput->buttonFlags.shoot = bitReader.readBit();
        pInput->buttonFlags.shoot2 = bitReader.readBit();
        pInput->buttonFlags.lookUp = bitReader.readBit();
        pInput->buttonFlags.lookDown = bitReader.readBit();
        bitReader.skipBits(26);
        pInput->keyFlags.action = bitReader.readBit();
        //pInput->keyFlags.jab = bitReader.readBit(); // unused
        pInput->keyFlags.isTyping = 0;
        bitReader.skipBits(1);
        pInput->keyFlags.prevItem = bitReader.readBit();
        pInput->keyFlags.nextItem = bitReader.readBit();
        pInput->keyFlags.useItem = bitReader.readBit();
        pInput->keyFlags.prevWeapon = bitReader.readBit();
        pInput->keyFlags.nextWeapon = bitReader.readBit();
        pInput->keyFlags.holsterWeapon = bitReader.readBit();
        pInput->keyFlags.lookCenter = bitReader.readBit();
        pInput->keyFlags.lookLeft = bitReader.readBit();
        pInput->keyFlags.lookRight = bitReader.readBit();
        pInput->keyFlags.spin180 = bitReader.readBit();
        pInput->keyFlags.pause = bitReader.readBit();
        pInput->keyFlags.quit = bitReader.readBit();
        pInput->keyFlags.restart = bitReader.readBit();
        pInput->keyFlags.lastWeapon = 0;
        bitReader.skipBits(17);
        pInput->useFlags.useBeastVision = bitReader.readBit();
        pInput->useFlags.useCrystalBall = bitReader.readBit();
        pInput->useFlags.useJumpBoots = bitReader.readBit();
        pInput->useFlags.useMedKit = bitReader.readBit();
        bitReader.skipBits(28);
        pInput->newWeapon = bitReader.readUnsigned(8);
        int mlook = bitReader.readSigned(8);
        pInput->q16mlook = fix16_from_int(mlook / 4);
    }
}
