//-------------------------------------------------------------------------
/*
Copyright (C) 2010-2019 EDuke32 developers and contributors
Copyright (C) 2019 sirlemonhead, Nuke.YKT

This file is part of PCExhumed.

PCExhumed is free software; you can redistribute it and/or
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

#include "compat.h"
#include "savedir.h"
#include "atomic_file.h"
#include "build.h"
#include "exhumed.h"
#include "typedefs.h"
#include "player.h"
#include "sequence.h"
#include "menu.h"
#include "menu_binding.h"
#include "menu_nav.h"
#include "menu_keys.h"
#include "display_options.h"
#include "audio_options.h"
#include "names.h"
#include "engine.h"
#include "keyboard.h"
#include "status.h"
#include "random.h"
#include "sound.h"
#include "names.h"
#include "init.h"
#include "input.h"
#include "gun.h"
#include "view.h"
#include "object.h"
#include "light.h"
#include "cd.h"
#include "config.h"
#include "mouse.h"
#include "osdcmds.h"

#include <assert.h>
#include <map>
#include <string>

#ifdef __WATCOMC__
#include <stdlib.h>
#endif

static char const kSaveFileName[] = "savgamea.sav";

#define kMaxSaveSlots       5
#define kMaxSaveSlotChars   25

// PowerSlave stores all progress records in one unversioned file. Validate
// the entire layout before trusting names or updating a single record.
static bool ValidCampaignFile(FILE *fp)
{
    char names[kMaxSaveSlots][kMaxSaveSlotChars];
    if (fread(names, sizeof(names), 1, fp) != 1)
        return false;
    for (auto &name : names)
    {
        GameStat stats;
        if (!memchr(name, 0, sizeof(name)) || fread(&stats, sizeof(stats), 1, fp) != 1 ||
            (name[0] && (!stats.nMap || stats.nMap > 25)))
            return false;
    }
    int const marker = fgetc(fp);
    return (marker == EOF || (marker == 0x0f && fgetc(fp) == EOF)) && !ferror(fp) && fseek(fp, 0, SEEK_SET) == 0;
}

static FILE *OpenSaveFile()
{
    char path[BMAX_PATH];
    if (G_SavePath(path, kSaveFileName) < 0)
    {
        errno = EINVAL;
        return nullptr;
    }
    FILE *fp = fopen(path, "rb");
    if (fp && !ValidCampaignFile(fp))
    {
        fclose(fp);
        LOG_F(ERROR, "Incompatible campaign file: %s", path);
        errno = EINVAL;
        return nullptr;
    }
    return fp;
}

// All five campaigns share a single DOS file. Read the latest validated
// records and preserve the optional trailing marker when updating a slot.
static bool WriteCampaign(int slot, const char *name, GameStat const &stats)
{
    char path[BMAX_PATH];
    if (G_SavePath(path, kSaveFileName) < 0 || slot >= kMaxSaveSlots)
        return false;
    char names[kMaxSaveSlots][kMaxSaveSlotChars] = {};
    GameStat records[kMaxSaveSlots] = {};
    bool marker = true;
    if (slot >= 0)
    {
        FILE *fp = OpenSaveFile();
        if (!fp) return false;
        bool const ok = fread(names, sizeof(names), 1, fp) == 1 && fread(records, sizeof(records), 1, fp) == 1;
        marker = fgetc(fp) == 0x0f;
        bool const failed = ferror(fp);
        fclose(fp);
        if (!ok || failed) return false;
        if (name) memcpy(names[slot], name, sizeof(names[slot]));
        records[slot] = stats;
    }
    AtomicFile output(path, true);
    FILE *fp = output.get();
    return fp && fwrite(names, sizeof(names), 1, fp) == 1 && fwrite(records, sizeof(records), 1, fp) == 1
        && (!marker || fputc(0x0f, fp) != EOF) && output.commit(slot >= 0);
}

GameStat GameStats;

short nCinemaSeen[30];

// this might be static within the DoPlasma function?
uint8_t plasmaBuffer[25600];

uint8_t energytile[66 * 66] = {0};

uint8_t cinemapal[768];
short nLeft[50] = {0};
int line;

short SavePosition = -1;

uint8_t *cur;
uint8_t *dest;

unsigned int nSmokeBottom;
unsigned int nSmokeRight;
unsigned int nSmokeTop;
unsigned int nSmokeLeft;

unsigned int nRandom = 0x41C6167E;
int dword_9AB57 = 0x1F;
short word_9AB5B = 0;

int keytimer = 0;

int plasma_A[5] = {0};
int plasma_B[5] = {0};
int plasma_C[5] = {0};

short nMenuKeys[] = { sc_N, sc_L, sc_M, sc_O, sc_Q, sc_None };

int zoomsize = 0;

void menu_ResetKeyTimer();

enum {
    kMenuNewGame = 0,
    kMenuLoadGame,
    kMenuTraining,
    kMenuSettings,
    kMenuQuitGame,
    kMenuMaxItems
};


void ClearCinemaSeen()
{
    memset(nCinemaSeen, 0, sizeof(nCinemaSeen));
}

unsigned int menu_RandomBit2()
{
    unsigned int result = nRandom & 1;

    if ( --dword_9AB57 > 0 )
    {
        nRandom = (result << 31) | (nRandom >> 1);
    }
    else
    {
        dword_9AB57 = 31;
        nRandom ^= nRandom >> 4;
    }
    return result;
}

int menu_RandomLong2()
{
    int randLong = 0;

    for (int i = 0; i < 32; i++)
    {
        int val = menu_RandomBit2();
        randLong *= 2;
        randLong |= val;
    }

    return randLong;
}

void InitEnergyTile()
{
    memset(energytile, 96, sizeof(energytile));
    for (int i = 0; i < 16; i++)
    {
        int nTile = kClockSymbol1 + i;
        if (waloff[nTile] == 0) tileLoad(nTile);
    }
}

void DoEnergyTile()
{
    if (!waloff[kEnergy1]) tileLoad(kEnergy1);
    if (!waloff[kEnergy2]) tileLoad(kEnergy2);

    nButtonColor += nButtonColor < 0 ? 8 : 0;

    uint8_t *ptr1 = (uint8_t*)(waloff[kEnergy1] + 1984);
    uint8_t *ptr2 = (uint8_t*)(waloff[kEnergy1] + 2048);

    short nColor = nButtonColor + 161;

    int i, j;

    for (i = 0; i < 32; i++)
    {
        memset(ptr1, nColor, 64);
        memset(ptr2, nColor, 64);

        ptr1 -= 64;
        ptr2 += 64;

        nColor++;

        if (nColor >= 168) {
            nColor = 160;
        }
    }

    tileInvalidate(kEnergy1, -1, -1);

    if (nSmokeSparks)
    {
        uint8_t *c = &energytile[67]; // skip a line
        uint8_t *ptrW = (uint8_t*)waloff[kEnergy2];

        for (i = 0; i < 64; i++)
        {
            for (j = 0; j < 64; j++)
            {
                uint8_t val = *c;

                if (val != 96)
                {
                    if (val > 158) {
                        *ptrW = val - 1;
                    }
                    else {
                        *ptrW = 96;
                    }
                }
                else
                {
                    if (menu_RandomBit2()) {
                        *ptrW = *c;
                    }
                    else
                    {
                        uint8_t al = *(c + 1);
                        uint8_t ah = *(c - 1);

                        if (al <= ah) {
                            al = ah;
                        }

                        uint8_t cl = al;

                        al = *(c - 66);
                        if (cl <= al) {
                            cl = al;
                        }

                        al = *(c + 66);
                        if (cl <= al) {
                            cl = al;
                        }

                        al = *(c + 66);
                        if (cl <= al) {
                            cl = al;
                        }

                        al = *(c + 66);
                        if (cl <= al) {
                            cl = al;
                        }

                        al = *(c - 65);
                        if (cl <= al) {
                            cl = al;
                        }

                        al = *(c - 67);
                        if (cl > al) {
                            al = cl;
                        }

                        cl = al;

                        if (al <= 159) {
                            *ptrW = 96;
                        }
                        else
                        {
                            if (!menu_RandomBit2()) {
                                cl--;
                            }

                            *ptrW = cl;
                        }
                    }     
                }

                c++;
                ptrW++;
            }

            c += 2;
        }

        c = &energytile[67];
        ptrW = (uint8_t*)waloff[kEnergy2];

        // copy back to energytile[]
        for (i = 0; i < 64; i++)
        {
            memcpy(c, ptrW, 64);
            c += 66;
            ptrW += 64;
        }

        ptrW = (uint8_t*)waloff[kEnergy2];

        // kEnergy2 is 64 x 64
        for (i = 0; i < 4096; i++)
        {
            if (ptrW[i] == 96) {
                ptrW[i] = 255; // -1?
            }
        }

        word_9AB5B--;
        if (word_9AB5B <= 0)
        {
            int randSize  = (RandomSize(5) & 0x1F) + 16;
            int randSize2 = (RandomSize(5) & 0x1F) + 16;

            int val = randSize << 5;
            val += randSize;
            val *= 2;
            val += randSize2;

            assert(val < 4356);

            energytile[val] = 175;
            word_9AB5B = 1;
        }
        tileInvalidate(kEnergy2, -1, -1);
    }
}

int nPlasmaTile = kTile4092;
int nLogoTile;

#define kPlasmaWidth	320
#define kPlasmaHeight	80

static void menu_DrawPrompt(const char *message);

void menu_DoPlasma(bool wide)
{
    menuDrawPrompt = menu_DrawPrompt;
    if (!nLogoTile)
        nLogoTile = EXHUMED ? kExhumedLogo : kPowerslaveLogo;
    if (waloff[kTile4092] == 0)
    {
        tileCreate(kTile4092, kPlasmaWidth, kPlasmaHeight);

        memset((void*)waloff[kTile4092], 96, kPlasmaWidth*kPlasmaHeight);

        waloff[kTile4093] = (intptr_t)plasmaBuffer;
        memset(plasmaBuffer, 96, sizeof(plasmaBuffer));

        nSmokeLeft = 160 - tilesiz[nLogoTile].x / 2;
        nSmokeRight = nSmokeLeft + tilesiz[nLogoTile].x;

        tilesiz[kTile4093].x = kPlasmaWidth;
        tilesiz[kTile4093].y = kPlasmaHeight;

        nSmokeTop    = 40 - tilesiz[nLogoTile].y / 2;
        nSmokeBottom = nSmokeTop + tilesiz[nLogoTile].y - 1;

        //uint32_t t = time(0) << 16;
        //uint32_t t2 = time(0) | t;
        nRandom = timerGetPerformanceCounter();

        for (int i = 0; i < 5; i++)
        {
            int logoWidth = tilesiz[nLogoTile].x;
#if 1
            plasma_C[i] = (nSmokeLeft + wrand() % logoWidth) << 16;
            plasma_B[i] = (menu_RandomLong2() % 327680) + 0x10000;
#else
            int r = wrand();
            int rand2 = menu_RandomLong2();

            __asm {
                mov		ebx, i
                mov		ecx, logoWidth
                mov     eax, r
                mov		edx, eax
                sar     edx, 31
                idiv    ecx

                add     edx, nSmokeLeft
                shl     edx, 16
                mov     ecx, 327680
                mov     plasma_C[ebx * 4], edx
                xor     edx, edx
                mov		eax, rand2
//				call    menu_RandomLong2
                div     ecx
                add     edx, 10000h
                mov     plasma_B[ebx * 4], edx
            };
#endif

            if (menu_RandomBit2()) {
                plasma_B[i] = -plasma_B[i];
            }

            plasma_A[i] = menu_RandomBit2();
        }
    }

    videoClearScreen(overscanindex);

    uint8_t *r_ebx = (uint8_t*)waloff[nPlasmaTile] + 81;
    uint8_t *r_edx = (uint8_t*)waloff[nPlasmaTile ^ 1] + 81; // flip between value of 4092 and 4093 with xor

    for (int x = 0; x < kPlasmaWidth - 2; x++)
//	for (int x = 1; x < 318; x++)
    {
//		for (int y = 1; y < 79; y++)
        for (int y = 0; y < kPlasmaHeight - 2; y++)
        {
            uint8_t al = *r_edx;

            if (al != 96)
            {
                if (al > 158) {
                    *r_ebx = al - 1;
                }
                else {
                    *r_ebx = 96;
                }
            }
            else
            {
                if (menu_RandomBit2()) {
                    *r_ebx = *r_edx;
                }
                else
                {
                    uint8_t al = *(r_edx + 1);
                    uint8_t cl = *(r_edx - 1);

                    if (al <= cl) {
                        al = cl;
                    }

                    cl = al;
                    al = *(r_edx - 80);
                    if (cl <= al) {
                        cl = al;
                    }

                    al = *(r_edx + 80);
                    if (cl <= al) {
                        cl = al;
                    }

                    al = *(r_edx + 80);
                    if (cl <= al) {
                        cl = al;
                    }

                    al = *(r_edx + 80);
                    if (cl <= al) {
                        cl = al;
                    }

                    al = *(r_edx - 79);
                    if (cl > al) {
                        al = cl;
                    }

                    cl = *(r_edx - 81);
                    if (al <= cl) {
                        al = cl;
                    }

                    cl = al;

                    if (al <= 159) {
                        *r_ebx = 96;
                    }
                    else
                    {
                        if (!menu_RandomBit2()) {
                            cl--;
                        }

                        *r_ebx = cl;
                    }
                }
            }

            // before restarting inner loop
            r_edx++;
            r_ebx++;
        }

        // before restarting outer loop
        r_edx += 2;
        r_ebx += 2;
    }

    if (!waloff[nLogoTile]) tileLoad(nLogoTile);

    for (int j = 0; j < 5; j++)
    {
        int pB = plasma_B[j];
        int pC = plasma_C[j];
        int badOffset =  (pC>>16) < nSmokeLeft || (pC>>16) >= nSmokeRight;

        uint8_t *ptr3 = (uint8_t*)(waloff[nLogoTile] + ((pC >> 16) - nSmokeLeft) * tilesiz[nLogoTile].y);

        plasma_C[j] += plasma_B[j];

        if ((pB > 0 && (plasma_C[j] >> 16) >= nSmokeRight) || (pB < 0 && (plasma_C[j] >> 16) <= nSmokeLeft))
        {
            int esi = plasma_A[j];
            plasma_B[j] = -plasma_B[j];
            plasma_A[j] = esi == 0;
        }

        if (badOffset)
            continue;

        unsigned int nSmokeOffset = 0;

        if (plasma_A[j])
        {
            nSmokeOffset = nSmokeTop;

            while (nSmokeOffset < nSmokeBottom)
            {
                uint8_t al = *ptr3;
                if (al != 255 && al != 96) {
                    break;
                }

                nSmokeOffset++;
                ptr3++;
            }
        }
        else
        {
            nSmokeOffset = nSmokeBottom;

            ptr3 += tilesiz[nLogoTile].y - 1;

            while (nSmokeOffset > nSmokeTop)
            {
                uint8_t al = *ptr3;
                if (al != 255 && al != 96) {
                    break;
                }

                nSmokeOffset--;
                ptr3--;
            }
        }

        uint8_t *v28 = (uint8_t*)(80 * (plasma_C[j] >> 16) + waloff[nPlasmaTile]);
        v28[nSmokeOffset] = 175;
    }

    tileInvalidate(nPlasmaTile,-1,-1);

    overwritesprite(0, 0, nPlasmaTile, 0, 2, kPalNormal);
    overwritesprite(160, 40, nLogoTile, 0, 3, kPalNormal);

    // flip between tile 4092 and 4093
    if (nPlasmaTile == kTile4092) {
        nPlasmaTile = kTile4093;
    }
    else if (nPlasmaTile == kTile4093) {
        nPlasmaTile = kTile4092;
    }

    // draw the fire urn/lamp thingies
    int dword_9AB5F = ((int)totalclock/16) & 3;

    if (wide)
    {
        // Leave space for the cursor and the outer key binding columns.
        for (int side = 0; side < 2; ++side)
            rotatesprite((side ? 306 : 14) << 16, 145 << 16, 40960, 0,
                         kTile3512 + ((dword_9AB5F + side * 2) & 3), 0, kPalNormal, RS_AUTO, 0, 0, xdim - 1, ydim - 1);
    }
    else
    {
        overwritesprite(50, 150, kTile3512 + dword_9AB5F, 0, 3, kPalNormal);
        overwritesprite(270, 150, kTile3512 + ((dword_9AB5F + 2) & 3), 0, 3, kPalNormal);
    }

    // TEMP
    int time = (int)totalclock + 4;
    while ((int)totalclock < time) {
        HandleAsync();
    }
}


int8_t MapLevelOffsets[] = { 0, 50, 10, 20, 0, 45, -20, 20, 5, 0, -10, 10, 30, -20, 0, 20, 0, 0, 0, 0 };

struct TILEFRAMEDEF
{
    short nTile;
    short xOffs;
    short yOffs;
};

// 22 bytes
struct MapNamePlaque
{
    short xPos;
    short yPos;
    TILEFRAMEDEF tiles[2];
    TILEFRAMEDEF text;
};

MapNamePlaque mapNamePlaques[] = {
    { 100, 170, {{kTile3376, 0, 0}, {kTile3377, 0, 0}}, {kTile3411, 18, 6} },
    { 230, 10,  {{kTile3378, 0, 0}, {kTile3379, 0, 0}}, {kTile3414, 18, 6} }, // DENDUR (level 2)
    { 180, 125, {{kTile3380, 0, 0}, {kTile3381, 0, 0}}, {kTile3417, 18, 6} }, // Kalabash
    { 10,  95,  {{kTile3382, 0, 0}, {kTile3383, 0, 0}}, {kTile3420, 18, 6} },
    { 210, 160, {{kTile3384, 0, 0}, {kTile3385, 0, 0}}, {kTile3423, 18, 6} },
    { 10,  110, {{kTile3371, 0, 0}, {kTile3386, 0, 0}}, {kTile3426, 18, 6} },
    { 10,  50,  {{kTile3387, 0, 0}, {kTile3388, 0, 0}}, {kTile3429, 18, 6} },
    { 140, 0,   {{kTile3389, 0, 0}, {kTile3390, 0, 0}}, {kTile3432, 18, 6} },
    { 30,  20,  {{kTile3391, 0, 0}, {kTile3392, 0, 0}}, {kTile3435, 18, 6} },
    { 200, 150, {{kTile3409, 0, 0}, {kTile3410, 0, 0}}, {kTile3418, 20, 4} },
    { 145, 170, {{kTile3393, 0, 0}, {kTile3394, 0, 0}}, {kTile3438, 18, 6} },
    { 80,  80,  {{kTile3395, 0, 0}, {kTile3396, 0, 0}}, {kTile3441, 18, 6} },
    { 15,  0,   {{kTile3397, 0, 0}, {kTile3398, 0, 0}}, {kTile3444, 18, 5} },
    { 220, 35,  {{kTile3399, 0, 0}, {kTile3400, 0, 0}}, {kTile3447, 18, 6} },
    { 190, 40,  {{kTile3401, 0, 0}, {kTile3402, 0, 0}}, {kTile3450, 18, 6} },
    { 20,  130, {{kTile3403, 0, 0}, {kTile3404, 0, 0}}, {kTile3453, 19, 6} },
    { 220, 160, {{kTile3405, 0, 0}, {kTile3406, 0, 0}}, {kTile3456, 18, 6} },
    { 20,  10,  {{kTile3407, 0, 0}, {kTile3408, 0, 0}}, {kTile3459, 18, 6} },
    { 200, 10,  {{kTile3412, 0, 0}, {kTile3413, 0, 0}}, {kTile3419, 18, 5} },
    { 20,  10,  {{kTile3415, 0, 0}, {kTile3416, 0, 0}}, {kTile3421, 19, 4} }
};

// 3 different types of fire, each with 4 frames
TILEFRAMEDEF FireTiles[3][4] = {
    {{ kTile3484,0,3 },{ kTile3485,0,0 },{ kTile3486,0,3 },{ kTile3487,0,0 }},
    {{ kTile3488,1,0 },{ kTile3489,1,0 },{ kTile3490,0,1 },{ kTile3491,1,1 }},
    {{ kTile3492,1,2 },{ kTile3493,1,0 },{ kTile3494,1,2 },{ kTile3495,1,0 }}
};

struct Fire
{
    short nFireType;
    short xPos;
    short yPos;
};

// 20 bytes
struct MapFire
{
    short nFires;
    Fire fires[3];
};

/*
 level 1 - 3 fires
 level 2 - 3 fires
 level 3 - 1 fire

*/

MapFire MapLevelFires[] = {
    {3, {{0, 107, 95}, {1, 58,  140}, {2, 28,   38}}},
    {3, {{2, 240,  0}, {0, 237,  32}, {1, 200,  30}}},
    {2, {{2, 250, 57}, {0, 250,  43}, {2, 200,  70}}},
    {2, {{1, 82,  59}, {2, 84,   16}, {0, 10,   95}}},
    {2, {{2, 237, 50}, {1, 215,  42}, {1, 210,  50}}},
    {3, {{0, 40,   7}, {1, 75,    6}, {2, 100,  10}}},
    {3, {{0, 58,  61}, {1, 85,   80}, {2, 111,  63}}},
    {3, {{0, 260, 65}, {1, 228,   0}, {2, 259,  15}}},
    {2, {{0, 81,  38}, {2, 58,   38}, {2, 30,   20}}},
    {3, {{0, 259, 49}, {1, 248,  76}, {2, 290,  65}}},
    {3, {{2, 227, 66}, {0, 224,  98}, {1, 277,  30}}},
    {2, {{0, 100, 10}, {2, 48,   76}, {2, 80,   80}}},
    {3, {{0, 17,   2}, {1, 29,   49}, {2, 53,   28}}},
    {3, {{0, 266, 42}, {1, 283,  99}, {2, 243, 108}}},
    {2, {{0, 238, 19}, {2, 240,  92}, {2, 190,  40}}},
    {2, {{0, 27,   0}, {1, 70,   40}, {0, 20,  130}}},
    {3, {{0, 275, 65}, {1, 235,   8}, {2, 274,   6}}},
    {3, {{0, 75,  45}, {1, 152, 105}, {2, 24,   68}}},
    {3, {{0, 290, 25}, {1, 225,  63}, {2, 260, 110}}},
    {0, {{1, 20,  10}, {1, 20,   10}, {1, 20,   10}}}
};

int menu_DrawTheMap(int nLevel, int nLevelNew, int nLevelBest)
{
    int i;
    int x = 0;
    int var_2C = 0;
    int nIdleSeconds = 0;
    int bFadeDone = kFalse;

    int startTime = (int)totalclock;

    ClearAllKeys();
    UnMaskStatus();
    videoSetViewableArea(0, 0, xdim - 1, ydim - 1);

    // 0-offset the level numbers
    nLevel--;
    nLevelNew--;
    nLevelBest--;

    if (nLevel >= kMap20) { // max single player levels
        return -1;
    }

    if (nLevelNew >= kMap20) {
        return -1;
    }

    if (nLevel < 0) {
        nLevel = 0;
    }

    if (nLevelNew < 0) {
        nLevelNew = nLevel;
    }

    int curYPos = MapLevelOffsets[nLevel] + (200 * (nLevel / 2));
    int destYPos = MapLevelOffsets[nLevelNew] + (200 * (nLevelNew / 2));

    if (curYPos < destYPos) {
        var_2C = 2;
    }

    if (curYPos > destYPos) {
        var_2C = -2;
    }

    int runtimer = (int)totalclock;

    // Trim smoke in widescreen
    vec2_t mapwinxy1 = windowxy1, mapwinxy2 = windowxy2;
    int32_t width = mapwinxy2.x - mapwinxy1.x + 1, height = mapwinxy2.y - mapwinxy1.y + 1;
    if (3 * width > 4 * height)
    {
        mapwinxy1.x += (width - 4 * height / 3) / 2;
        mapwinxy2.x -= (width - 4 * height / 3) / 2;
    }

    // User has 12 seconds to do something on the map screen before loading the current level
    while (nIdleSeconds < 12)
    {
        HandleAsync();

        videoClearScreen(overscanindex); // fix hall of mirrors when console renders offscreen in widescreen resolutions.

        if (((int)totalclock - startTime) / kTimerTicks)
        {
            nIdleSeconds++;
            startTime = (int)totalclock;
        }

        int tileY = curYPos;

        // Draw the background screens
        for (i = 0; i < 10; i++)
        {
            overwritesprite(x, tileY, kTile3353 + i, 0, 2, kPalNormal);
            tileY -= 200;
        }

        // for each level - drawing the 'level completed' on-fire smoke markers
        for (i = 0; i < kMap20; i++)
        {
            int screenY = (i >> 1) * -200;

            if (nLevelBest >= i) // check if the player has finished this level
            {
                for (int j = 0; j < MapLevelFires[i].nFires; j++)
                {
                    int nFireFrame = (((int)totalclock >> 4) & 3);
                    assert(nFireFrame >= 0 && nFireFrame < 4);

                    int nFireType = MapLevelFires[i].fires[j].nFireType;
                    assert(nFireType >= 0 && nFireType < 3);

                    int nTile = FireTiles[nFireType][nFireFrame].nTile;
                    int smokeX = MapLevelFires[i].fires[j].xPos + FireTiles[nFireType][nFireFrame].xOffs;
                    int smokeY = MapLevelFires[i].fires[j].yPos + FireTiles[nFireType][nFireFrame].yOffs + curYPos + screenY;

                    // Use rotatesprite to trim smoke in widescreen
                    rotatesprite(smokeX << 16, smokeY << 16, 65536L, 0,
                                 nTile, 0, kPalNormal, 16 + 2, mapwinxy1.x, mapwinxy1.y, mapwinxy2.x, mapwinxy2.y);
//                    overwritesprite(smokeX, smokeY, nTile, 0, 2, kPalNormal);
                }
            }

            int t = ((((int)totalclock & 16) >> 4));

            int nTile = mapNamePlaques[i].tiles[t].nTile;

            int nameX = mapNamePlaques[i].xPos + mapNamePlaques[i].tiles[t].xOffs;
            int nameY = mapNamePlaques[i].yPos + mapNamePlaques[i].tiles[t].yOffs + curYPos + screenY;

            // Draw level name plaque
            overwritesprite(nameX, nameY, nTile, 0, 2, kPalNormal);

            int8_t shade = 96;

            if (nLevelNew == i)
            {
                shade = (Sin(16 * (int)totalclock) + 31) >> 8;
            }
            else if (nLevelBest >= i)
            {
                shade = 31;
            }

            int textY = mapNamePlaques[i].yPos + mapNamePlaques[i].text.yOffs + curYPos + screenY;
            int textX = mapNamePlaques[i].xPos + mapNamePlaques[i].text.xOffs;
            nTile = mapNamePlaques[i].text.nTile;

            // draw the text, alternating between red and black
            overwritesprite(textX, textY, nTile, shade, 2, kPalNormal);
        }

        videoNextPage();
        if (!bFadeDone)
        {
            bFadeDone = kTrue;
            FadeIn();
        }

        if (curYPos == destYPos)
        {
            if (KB_KeyDown[sc_UpArrow])
            {
                KB_KeyDown[sc_UpArrow] = 0;

                if (nLevelNew <= nLevelBest)
                {
                    nLevelNew++;
                    assert(nLevelNew < 20);

                    destYPos = MapLevelOffsets[nLevelNew] + (200 * (nLevelNew / 2));

                    if (curYPos <= destYPos) {
                        var_2C = 2;
                    }
                    else {
                        var_2C = -2;
                    }

                    nIdleSeconds = 0;
                }
            }

            if (KB_KeyDown[sc_DownArrow])
            {
                KB_KeyDown[sc_DownArrow] = 0;

                if (nLevelNew > 0)
                {
                    nLevelNew--;
                    assert(nLevelNew >= 0);

                    destYPos = MapLevelOffsets[nLevelNew] + (200 * (nLevelNew / 2));

                    if (curYPos <= destYPos) {
                        var_2C = 2;
                    }
                    else {
                        var_2C = -2;
                    }

                    nIdleSeconds = 0;
                }
            }

            if (KB_KeyDown[sc_Escape] || KB_KeyDown[sc_Space] || KB_KeyDown[sc_Return])
            {
                KB_KeyDown[sc_Escape] = 0;
                KB_KeyDown[sc_Return] = 0;
                KB_KeyDown[sc_Space] = 0;
                return nLevelNew + 1;
            }
        }
        else
        {
            // scroll the map every couple of ms
            if (totalclock - runtimer >= (kTimerTicks / 32)) {
                curYPos += var_2C;
                runtimer = (int)totalclock;
            }

            if (KB_KeyDown[sc_Escape] || KB_KeyDown[sc_Space] || KB_KeyDown[sc_Return])
            {
                if (var_2C < 8) {
                    var_2C *= 2;
                }

                KB_KeyDown[sc_Escape] = 0;
                KB_KeyDown[sc_Return] = 0;
                KB_KeyDown[sc_Space] = 0;
            }

            if (curYPos > destYPos&& var_2C > 0) {
                curYPos = destYPos;
            }

            if (curYPos < destYPos && var_2C < 0) {
                curYPos = destYPos;
            }

            nIdleSeconds = 0;
        }
    }

    MySetView(nViewLeft, nViewTop, nViewRight, nViewBottom);
    return nLevelNew + 1;
}

// All campaign names precede the corresponding GameStat records in savgamea.sav.
static bool DeleteCampaign(int slot)
{
    char const emptyName[kMaxSaveSlotChars] = {};
    return slot >= 0 && WriteCampaign(slot, emptyName, GameStat{});
}

static bool menu_Pressed(int key)
{
    if (!KB_KeyDown[key])
        return false;
    KB_KeyDown[key] = 0;
    return true;
}

// Feed the classic campaign and title loops as well as the options screens.
static void menu_Navigate(int &row, int count, int y, int spacing, int first = 0, int visible = 0, int *column = nullptr)
{
    int const pad = menuPadPressed();
    auto button = [pad](int id) { return pad & (1 << id); };
    auto const mouse = MOUSE_GetButtons();
    static vec2_t last;
    vec2_t pos = {};
    bool const active = mouseReadAbs(&pos, &g_mouseAbs);
    bool const click = mouse & M_LEFTBUTTON;
    if (active && !last.x && !last.y && !click) last = pos;
    if (active && (click || pos.x != last.x || pos.y != last.y))
    {
        int const offset = (pos.y >> 16) - y + spacing / 2;
        if (offset >= 0 && offset / spacing < (visible ? visible : count) && first + offset / spacing < count)
        {
            row = first + offset / spacing;
            if (column && (pos.x >> 16) >= 165)
                *column = (pos.x >> 16) >= 230;
            if (click) KB_KeyDown[sc_Return] = 1;
        }
        last = pos;
    }
    if (click) MOUSE_ClearButton(M_LEFTBUTTON);
    if (mouse & M_RIGHTBUTTON) MOUSE_ClearButton(M_RIGHTBUTTON);
    if (mouse & M_MIDDLEBUTTON) MOUSE_ClearButton(M_MIDDLEBUTTON);
    if (mouse & M_WHEELUP) MOUSE_ClearButton(M_WHEELUP);
    if (mouse & M_WHEELDOWN) MOUSE_ClearButton(M_WHEELDOWN);
    if (button(CONTROLLER_BUTTON_B) || button(CONTROLLER_BUTTON_BACK) || (mouse & M_RIGHTBUTTON))
        KB_KeyDown[sc_Escape] = 1;
    else if (button(CONTROLLER_BUTTON_A) || menu_Pressed(sc_kpad_Enter) || menu_Pressed(sc_Space))
        KB_KeyDown[sc_Return] = 1;
    else if (button(CONTROLLER_BUTTON_X) || (mouse & M_MIDDLEBUTTON)) KB_KeyDown[sc_Delete] = 1;
    else if (button(CONTROLLER_BUTTON_DPAD_UP) || (mouse & M_WHEELUP)) KB_KeyDown[sc_UpArrow] = 1;
    else if (button(CONTROLLER_BUTTON_DPAD_DOWN) || (mouse & M_WHEELDOWN)) KB_KeyDown[sc_DownArrow] = 1;
    else if (button(CONTROLLER_BUTTON_DPAD_LEFT)) KB_KeyDown[sc_LeftArrow] = 1;
    else if (button(CONTROLLER_BUTTON_DPAD_RIGHT)) KB_KeyDown[sc_RightArrow] = 1;
    else if (menu_Pressed(sc_Tab)) KB_KeyDown[KB_KeyDown[sc_LeftShift] || KB_KeyDown[sc_RightShift] ? sc_UpArrow : sc_DownArrow] = 1;
    else if (menu_Pressed(sc_Home)) row = 0;
    else if (menu_Pressed(sc_End)) row = count - 1;
    else if (menu_Pressed(sc_PgUp) || button(CONTROLLER_BUTTON_LEFTSHOULDER)) row = max(0, row - (visible ? visible : count));
    else if (menu_Pressed(sc_PgDn) || button(CONTROLLER_BUTTON_RIGHTSHOULDER)) row = min(count - 1, row + (visible ? visible : count));
}

static bool HandleCampaignDelete(int slot, char *name)
{
    if (!menu_Pressed(sc_Delete))
        return false;
    if (name[0] && menuConfirmChange("DELETE THIS CAMPAIGN?"))
    {
        if (DeleteCampaign(slot))
        {
            memset(name, 0, kMaxSaveSlotChars);
            if (SavePosition == slot)
                SavePosition = -1;
        }
        else
            PlayLocalSound(4, 0);
    }
    KB_ClearKeysDown();
    KB_FlushKeyboardQueue();
    return true;
}

int menu_NewGameMenu()
{
    char nameList[kMaxSaveSlots][kMaxSaveSlotChars];
    int nameListSize = sizeof(nameList);

    int nNameOffset = 0; // char index into slot name string
    static int nSlot = 0;

    int arg_3E = tilesiz[kMenuBlankTitleTile].x - 10;

    FILE *fp = OpenSaveFile();
    if (!fp && errno != ENOENT)
    {
        Query(2, 4, errno == EINVAL ? "Invalid campaign format" : "Cannot read campaign file", "Press Enter", 13, 13, 27, 27);
        return -1;
    }
    if (fp == NULL)
    {
        memset(nameList,   0, nameListSize);
        memset(&GameStats, 0, sizeof(GameStat));

        if (!WriteCampaign(-1, nullptr, GameStats))
            return -1;
    }
    else
    {
        int nRead = fread(nameList, 1, nameListSize, fp);
        if (nRead != nameListSize)
        {
            memset(nameList, 0, nameListSize);
        }

        fclose(fp);
    }

    //	while (1)
    {
        ClearAllKeys();

        while (1)
        {
            HandleAsync();
            menu_DoPlasma();

            overwritesprite(80, 60, kMenuNewGameTile, 0, 2, kPalNormal);

            int edi = 0;

            int arg_4A = 85;
            int arg_4E = 93;

            // Loop #3
            for (int i = 0; i < 5; i++)
            {
                int8_t shade = ((Sin((int)totalclock << 4) >> 9) * (i == nSlot)) + ((i != nSlot) * 31);

                overwritesprite(55, arg_4A, kMenuBlankTitleTile, shade, 2, kPalNormal);
                myprintext(63, arg_4E, nameList[i][0] ? nameList[i] : "EMPTY", 0);

                arg_4E += 22;
                arg_4A += 22;

                edi++;
            }

            edi = nSlot * 22;

            // draw selection markers
            overwritesprite(35, edi + 73, kMenuCursorTile, 0, 2, kPalNormal);
            overwritesprite(233, edi + 73, kMenuCursorTile, 0, 10, kPalNormal);
            videoNextPage();

            menu_Navigate(nSlot, kMaxSaveSlots, 97, 22);
            if (HandleCampaignDelete(nSlot, nameList[nSlot]))
                continue;

            //nPages--;
            //if (nPages > 0) {
            //    continue;
            //}

            if (KB_KeyDown[sc_Escape])
            {
                PlayLocalSound(StaticSound[kSoundSwitchFoot], 0);
                KB_KeyDown[sc_Escape] = 0;
                return -1;
            }

            if (KB_KeyDown[sc_UpArrow])
            {
                PlayLocalSound(StaticSound[kSoundSwitchWtr1], 0);
                if (nSlot <= 0) {
                    nSlot = 4;
                }
                else {
                    nSlot--;
                }

                KB_KeyDown[sc_UpArrow] = 0;
                ClearAllKeys();
                continue;
            }

            if (KB_KeyDown[sc_DownArrow])
            {
                PlayLocalSound(StaticSound[kSoundSwitchWtr1], 0);
                if (nSlot >= 4) {
                    nSlot = 0;
                }
                else {
                    nSlot++;
                }

                KB_KeyDown[sc_DownArrow] = 0;
                ClearAllKeys();
                continue;
            }

            if (KB_KeyDown[sc_Return] || KB_KeyWaiting())
            {
                break;
            }
        }
    }

    PlayLocalSound(StaticSound[kSoundSwitchFoot], 0);
    if (KB_KeyDown[sc_Return]) {
        ClearAllKeys();
    }

    char *pName = nameList[nSlot];
    int nNameLength = strlen(pName);

    memset(pName, 0, nNameLength);

    menu_DoPlasma();
    overwritesprite(55, (nSlot * 22) + 85, kMenuBlankTitleTile, 0, 2, kPalNormal);

    int arg_5A = 85;
    int arg_52 = 93;

    for (int i = 0; i < 5; i++)
    {
        overwritesprite(55, arg_5A, kMenuBlankTitleTile, (i != nSlot) * 31, 2, kPalNormal);
        myprintext(63, arg_52, nameList[i], 0);

        arg_52 += 22;
        arg_5A += 22;
    }

    int x = 35;
    int y = (nSlot * 22) + 73;

    while (1)
    {
        HandleAsync();

        overwritesprite(x, y, kMenuCursorTile, 0, 2, kPalNormal);
        overwritesprite(233, y, kMenuCursorTile, 0, 10, kPalNormal);
        videoNextPage();

        char ch = 0;

check_keys:
        if (KB_KeyWaiting())
        {
            HandleAsync();

            ch = KB_GetCh();
            if (!ch)
            {
                KB_GetCh();
                goto check_keys;
            }

            // handle key input
            if (ch == asc_Enter)
            {
                // loc_39ACA:
                nameList[nSlot][nNameOffset] = 0;

                PlayLocalSound(StaticSound[kSoundSwitchFoot], 0);
                KB_KeyDown[sc_Return] = 0;

                if (nameList[nSlot][0] == 0) {
                    return -1;
                }

                if (nNameLength) // does the save slot already exist?
                {
                    menu_DoPlasma();
                    if (!menuConfirmChange("OVERWRITE THIS CAMPAIGN?")) {
                        return -1;
                    }
                }

                memset(&GameStats, 0, sizeof(GameStat));
                GameStats.nWeapons = 1;
                GameStats.nMap = 1;

                if (!WriteCampaign(nSlot, nameList[nSlot], GameStats))
                    return -1;
                return nSlot;
            }
            else
            {
                // Enter wasn't pressed
                PlayLocalSound(4, 0); // ??

                if (ch == asc_BackSpace)
                {
                    nameList[nSlot][nNameOffset] = 0;

                    if (nNameOffset > 0) {
                        nNameOffset--;
                    }

                    nameList[nSlot][nNameOffset] = 0;
                }
                else if (ch == asc_Escape)
                {
                    PlayLocalSound(StaticSound[kSoundSwitchFoot], 0);
                    KB_ClearKeysDown();
                    KB_FlushKeyboardQueue();
                    KB_KeyDown[sc_Escape] = 0;
                    return -1;
                }
                else
                {
                    // check if a slot name is being typed
                    if ((ch >= '0' && ch <= '9')
                    ||  (ch >= 'A' && ch <= 'Z')
                    ||  (ch >= 'a' && ch <= 'z')
                    ||  (ch == ' '))
                    {
                        ch = toupper(ch);
                        if (nNameOffset < 24) // n chars per slot name
                        {
                            nameList[nSlot][nNameOffset] = ch;
                            nNameOffset++;
                            nameList[nSlot][nNameOffset] = '\0'; // null terminate in the new offset

                            int nLen = MyGetStringWidth(nameList[nSlot]);
                            if (nLen > arg_3E)
                            {
                                nNameOffset--;
                                nameList[nSlot][nNameOffset] = '\0';
                            }
                        }
                    }
                }
            }
        }

        // loc_399FD:
        menu_DoPlasma();

        int arg_5E = ((int)totalclock / 30) & 1;

        int y = 85;
        int arg_42 = 93;

        for (int i = 0; i < 5; i++)
        {
            overwritesprite(55, y, kMenuBlankTitleTile, (i != nSlot) * 31, 2, kPalNormal);
            int nTextWidth = myprintext(63, arg_42, nameList[i], 0);

            // flash a full-stop to show the current typing position
            if (arg_5E != 0 && nSlot == i)
            {
                myprintext(nTextWidth, arg_42, ".", 0);
            }

            arg_42 += 22;
            y += 22;
        }
    }
}

int menu_LoadGameMenu()
{
    char nameList[kMaxSaveSlots][kMaxSaveSlotChars];

    static int nSlot = 0;

    FILE *fp = OpenSaveFile();
    if (!fp && errno != ENOENT)
    {
        Query(2, 4, errno == EINVAL ? "Invalid campaign format" : "Cannot read campaign file", "Press Enter", 13, 13, 27, 27);
        return -1;
    }
    if (fp == NULL)
    {
        memset(nameList, 0, sizeof(nameList));
    }
    else
    {
        if (fread(nameList, sizeof(nameList), 1, fp) != 1)
            memset(nameList, 0, sizeof(nameList));
        fclose(fp);
    }

    while (1)
    {
        menu_DoPlasma();

        HandleAsync();

        overwritesprite(80, 60, kMenuLoadGameTile, 0, 2, kPalNormal);

        int spriteY = 85;
        int textY = 93;

        for (int i = 0; i < kMaxSaveSlots; i++)
        {
            int8_t shade = ((Sin((int)totalclock << 4) >> 9)* (i == nSlot)) + ((i != nSlot) * 31);
            overwritesprite(55, spriteY, kMenuBlankTitleTile, shade, 2, kPalNormal);

            myprintext(63, textY, nameList[i][0] ? nameList[i] : "EMPTY", 0);
            textY += 22;
            spriteY += 22;
        }

        int y = (nSlot * 22) + 73;

        overwritesprite(35,  y, kMenuCursorTile, 0, 2, kPalNormal);
        overwritesprite(233, y, kMenuCursorTile, 0, 10, kPalNormal);
        videoNextPage();

        menu_Navigate(nSlot, kMaxSaveSlots, 97, 22);
        if (HandleCampaignDelete(nSlot, nameList[nSlot]))
            continue;

        if (KB_KeyDown[sc_Escape])
        {
            PlayLocalSound(StaticSound[kSoundSwitchFoot], 0);
            KB_KeyDown[sc_Escape] = 0;
            return -1;
        }

        if (KB_KeyDown[sc_UpArrow])
        {
            PlayLocalSound(StaticSound[kSoundSwitchWtr1], 0);
            if (nSlot > 0) {
                nSlot--;
            }
            else {
                nSlot = kMaxSaveSlots - 1;
            }

            KB_KeyDown[sc_UpArrow] = 0;
        }

        if (KB_KeyDown[sc_DownArrow]) // checkme - is 0x5b in disassembly
        {
            PlayLocalSound(StaticSound[kSoundSwitchWtr1], 0);
            if (nSlot < kMaxSaveSlots - 1) {
                nSlot++;
            }
            else {
                nSlot = 0;
            }

            KB_KeyDown[sc_DownArrow] = 0;
        }

        if (!KB_KeyDown[sc_Return]) {
            continue;
        }

        PlayLocalSound(StaticSound[kSoundSwitchFoot], 0);
        KB_KeyDown[sc_Return] = 0;
        KB_ClearKeysDown();
        KB_FlushKeyboardQueue();

        if (nameList[nSlot][0] != '\0')
        {
            PlayLocalSound(StaticSound[33], 0);
            return nSlot;
        }

        PlayLocalSound(4, 0);
    }
}

void menu_ResetKeyTimer()
{
    keytimer = (int)totalclock + 2400;
}

void menu_GameLoad2(buildvfs_kfd hFile, bool bIsDemo)
{
    if (bIsDemo)
    {
        demo_header header;
        kread(hFile, &header, sizeof(demo_header));

        GameStats.nMap = header.nMap;
        GameStats.nWeapons = B_LITTLE16(header.nWeapons);
        GameStats.nCurrentWeapon = B_LITTLE16(header.nCurrentWeapon);
        GameStats.clip = B_LITTLE16(header.clip);
        GameStats.items = B_LITTLE16(header.items);
        GameStats.player.nHealth = B_LITTLE16(header.nHealth);
        GameStats.player.nFrame = B_LITTLE16(header.nFrame);
        GameStats.player.nAction = B_LITTLE16(header.nAction);
        GameStats.player.nSprite = B_LITTLE16(header.nSprite);
        GameStats.player.bIsMummified = B_LITTLE16(header.bIsMummified);
        GameStats.player.someNetVal = B_LITTLE16(header.someNetVal);
        GameStats.player.invincibility = B_LITTLE16(header.invincibility);
        GameStats.player.nAir = B_LITTLE16(header.nAir);
        GameStats.player.nSeq = B_LITTLE16(header.nSeq);
        GameStats.player.nMaskAmount = B_LITTLE16(header.nMaskAmount);
        GameStats.player.keys = B_LITTLE16(header.keys);
        GameStats.player.nMagic = B_LITTLE16(header.nMagic);
        Bmemcpy(GameStats.player.items, header.item, sizeof(header.item));

        for (int i = 0; i < 7; i++)
        {
            GameStats.player.nAmmo[i] = B_LITTLE16(header.nAmmo[i]);
        }

        Bmemcpy(GameStats.player.pad, header.pad, sizeof(header.pad));
        GameStats.player.nCurrentWeapon = B_LITTLE16(header.nCurrentWeapon2);
        GameStats.player.nWeaponFrame = B_LITTLE16(header.nWeaponFrame);
        GameStats.player.bIsFiring = B_LITTLE16(header.bIsFiring);
        GameStats.player.nNewWeapon = B_LITTLE16(header.nNewWeapon);
        GameStats.player.nWeaponState = B_LITTLE16(header.nWeaponState);
        GameStats.player.nLastWeapon = B_LITTLE16(header.nLastWeapon);
        GameStats.player.nRun = B_LITTLE16(header.nRun);
        GameStats.nLives = B_LITTLE16(header.nLives);
    }
    else {
        kread(hFile, &GameStats, sizeof(GameStats));
    }

    nPlayerWeapons[nLocalPlayer] = GameStats.nWeapons;

    PlayerList[nLocalPlayer].nCurrentWeapon = GameStats.nCurrentWeapon;
    nPlayerClip[nLocalPlayer] = GameStats.clip;

    int nPistolBullets = PlayerList[nLocalPlayer].nAmmo[kWeaponPistol];
    if (nPistolBullets >= 6) {
        nPistolBullets = 6;
    }

    nPistolClip[nLocalPlayer] = nPistolBullets;

    memcpy(&PlayerList[nLocalPlayer], &GameStats.player, sizeof(Player));

    nPlayerItem[nLocalPlayer]  = GameStats.items;
    nPlayerLives[nLocalPlayer] = GameStats.nLives;

    SetPlayerItem(nLocalPlayer, nPlayerItem[nLocalPlayer]);
    CheckClip(nLocalPlayer);
}

short menu_GameLoad(int nSlot)
{
    memset(&GameStats, 0, sizeof(GameStats));

    FILE *check = OpenSaveFile();
    if (!check || unsigned(nSlot) >= kMaxSaveSlots)
    {
        if (check) fclose(check);
        return 0;
    }
    fclose(check);
    buildvfs_kfd hFile = G_OpenSave(kSaveFileName);
    if (hFile < 0) {
        return 0;
    }

    klseek(hFile, 125, SEEK_SET);
    klseek(hFile, nSlot * sizeof(GameStats), SEEK_CUR);

    menu_GameLoad2(hFile);
    kclose(hFile);

    return GameStats.nMap;
}

void menu_DemoGameSave(FILE* fp)
{
    demo_header dh = {};
    memset(&dh, 0, sizeof(dh));

    Player* pPlayer = &PlayerList[nLocalPlayer];

    dh.nMap = (uint8_t)levelnew;
    dh.nWeapons = B_LITTLE16(nPlayerWeapons[nLocalPlayer]);
    dh.nCurrentWeapon = B_LITTLE16(pPlayer->nCurrentWeapon);
    dh.clip   = B_LITTLE16(nPlayerClip[nLocalPlayer]);
    dh.items  = B_LITTLE16(nPlayerItem[nLocalPlayer]);
    dh.nLives = B_LITTLE16(nPlayerLives[nLocalPlayer]);

    dh.nHealth = B_LITTLE16(pPlayer->nHealth);
    dh.nFrame = B_LITTLE16(pPlayer->nFrame);
    dh.nAction = B_LITTLE16(pPlayer->nAction);
    dh.nSprite = B_LITTLE16(pPlayer->nSprite);
    dh.bIsMummified = B_LITTLE16(pPlayer->bIsMummified);
    dh.someNetVal = B_LITTLE16(pPlayer->someNetVal);
    dh.invincibility = B_LITTLE16(pPlayer->invincibility);
    dh.nAir = B_LITTLE16(pPlayer->nAir);
    dh.nSeq = B_LITTLE16(pPlayer->nSeq);
    dh.nMaskAmount = B_LITTLE16(pPlayer->nMaskAmount);
    dh.keys = B_LITTLE16(pPlayer->keys);
    dh.nMagic = B_LITTLE16(pPlayer->nMagic);

    Bmemcpy(dh.item, pPlayer->items, sizeof(pPlayer->items));
    for (int i = 0; i < 7; i++)
    {
        dh.nAmmo[i] = B_LITTLE16(pPlayer->nAmmo[i]);
    }
    Bmemcpy(dh.pad, pPlayer->pad, sizeof(pPlayer->pad));

    dh.nCurrentWeapon2 = B_LITTLE16(pPlayer->nCurrentWeapon);
    dh.nWeaponFrame = B_LITTLE16(pPlayer->nWeaponFrame);
    dh.bIsFiring = B_LITTLE16(pPlayer->bIsFiring);
    dh.nNewWeapon  = B_LITTLE16(pPlayer->nNewWeapon);
    dh.nWeaponState  = B_LITTLE16(pPlayer->nWeaponState);
    dh.nLastWeapon  = B_LITTLE16(pPlayer->nLastWeapon);
    dh.nRun = B_LITTLE16(pPlayer->nRun);

    fwrite(&dh, sizeof(dh), 1, fp);
}

static void CaptureCampaign()
{
    memset(&GameStats, 0, sizeof(GameStats));

    GameStats.nMap = (uint8_t)levelnew;
    GameStats.nWeapons = nPlayerWeapons[nLocalPlayer];
    GameStats.nCurrentWeapon = PlayerList[nLocalPlayer].nCurrentWeapon;
    GameStats.clip   = nPlayerClip[nLocalPlayer];
    GameStats.items  = nPlayerItem[nLocalPlayer];
    GameStats.nLives = nPlayerLives[nLocalPlayer];

    memcpy(&GameStats.player, &PlayerList[nLocalPlayer], sizeof(GameStats.player));

}

void menu_GameSave(int nSaveSlot)
{
    if (unsigned(nSaveSlot) >= kMaxSaveSlots) {
        return;
    }

    CaptureCampaign();
    if (!WriteCampaign(nSaveSlot, nullptr, GameStats))
        LOG_F(ERROR, "Could not save campaign progress.");
}

void menu_ResetZoom()
{
    zoomsize = 0;
    PlayLocalSound(StaticSound[kSoundItemUse], 0);
}

// The game ships whole buttons rather than a title font. Source the letter
// columns from those buttons so the colors follow the installed game's art.
struct TitleLetter { char ch; int tile, x, width; };

static const TitleLetter *menu_TitleLetter(char ch)
{
    static constexpr TitleLetter letters[] = {
        { ' ', 0, 0, 5 },                { 'A', kMenuLoadGameTile, 49, 14 },
        { 'B', kTile3467, 42, 10 },      { 'C', kMenuMusicTile, 95, 13 },
        { 'D', kMenuLoadGameTile, 64, 13 }, { 'E', kMenuNewGameTile, 115, 12 },
        { 'F', kMenuSoundFxTile, 101, 11 }, { 'G', kMenuNewGameTile, 73, 12 },
        { 'H', kTile3462, 75, 12 },      { 'I', kTile3462, 75, 4 },
        { 'K', kTile3462, 48, 11 },      { 'L', kMenuLoadGameTile, 22, 10 },
        { 'M', kMenuMusicTile, 50, 13 }, { 'N', kTile3462, 80, 11 },
        { 'O', kMenuLoadGameTile, 33, 15 }, { 'P', kTile3467, 42, 10 },
        { 'R', kTile3462, 48, 11 },      { 'S', kMenuSoundFxTile, 32, 11 },
        { 'T', kTile3462, 36, 11 },      { 'U', kMenuMusicTile, 64, 13 },
        { 'V', kTile3463, 39, 12 },      { 'W', kMenuNewGameTile, 55, 13 },
        { 'X', kMenuSoundFxTile, 112, 12 }, { 'Y', kTile3467, 77, 11 },
    };
    for (auto const &letter : letters)
        if (letter.ch == ch)
            return &letter;
    return nullptr;
}

static void menu_CopyLetter(int tile, int x, TitleLetter const &letter)
{
    // B, H and K do not appear on the original buttons. Use the bowls of
    // P, the stems of I and the diagonal leg of R for these three letters.
    switch (letter.ch)
    {
        case ' ': break;
        case 'B':
            tileCopySection(letter.tile, letter.x, 4, 10, 6, tile, x, 4);
            for (int i = 0; i < 6; ++i)
                tileCopySection(letter.tile, letter.x, 9 - i, 10, 1, tile, x, 10 + i);
            break;
        case 'H':
            tileCopySection(letter.tile, letter.x, 3, 4, 14, tile, x, 3);
            tileCopySection(letter.tile, letter.x, 3, 4, 14, tile, x + 8, 3);
            tileCopySection(kTile3462, 38, 4, 6, 3, tile, x + 3, 8);
            break;
        case 'K':
            for (int i = 0; i < 6; ++i)
            {
                tileCopySection(letter.tile, letter.x, 10 + i, 11, 1, tile, x, 10 + i);
                tileCopySection(letter.tile, letter.x, 10 + i, 11, 1, tile, x, 9 - i);
            }
            break;
        case 'Y':
            // The A in PLAYER extends underneath the left arm of the Y.
            tileCopySection(letter.tile, letter.x, 3, 11, 7, tile, x, 3);
            tileCopySection(letter.tile, letter.x + 3, 10, 5, 7, tile, x + 3, 10);
            break;
        default:
            tileCopySection(letter.tile, letter.x, 3, letter.width, 14, tile, x, 3);
            break;
    }
}

// Keep the main button intact and reuse one scratch tile for the active page.
// Extend the middle of the frame for long names without scaling its borders.
static int menu_TitleTile(const char *title)
{
    constexpr int canvas = 255;
    static char lastTitle[64];
    bool const mainButton = !Bstrcmp(title, "OPTIONS");
    int const tile = MAXUSERTILES + (mainButton ? 0 : 1);
    if (waloff[tile] && (mainButton || !Bstrcmp(title, lastTitle)))
        return tile;

    int width = -1;
    for (auto p = title; *p; ++p)
    {
        auto const *letter = menu_TitleLetter(*p);
        if (!letter || (letter->tile && (tilesiz[letter->tile].x != 157 || tilesiz[letter->tile].y != 20)))
            return -1;
        width += letter->width + 1;
    }

    int const frame = max(157, width + 18) | 1;
    int const size = mainButton ? 157 : canvas;
    if (frame > size || tilesiz[kMenuNewGameTile].x != 157 || tilesiz[kMenuNewGameTile].y != 20 ||
        tilesiz[kMenuBlankTitleTile].x < 157 || tilesiz[kMenuBlankTitleTile].y < 20 ||
        (!waloff[tile] && !tileCreate(tile, size, 20)))
        return -1;

    Bmemset((void *)waloff[tile], 255, size * 20);
    int const left = (size - frame) / 2;
    tileCopySection(kMenuNewGameTile, 0, 0, 8, 20, tile, left, 0);
    tileCopySection(kMenuNewGameTile, 149, 0, 8, 20, tile, left + frame - 8, 0);
    for (int i = 8; i < frame - 8; i += 128)
    {
        int const span = min(128, frame - 8 - i);
        tileCopySection(kMenuNewGameTile, 8, 0, span, 3, tile, left + i, 0);
        tileCopySection(kMenuBlankTitleTile, 12, 3, span, 14, tile, left + i, 3);
        tileCopySection(kMenuNewGameTile, 8, 17, span, 3, tile, left + i, 17);
    }
    int x = (size - width) / 2;
    for (auto p = title; *p; ++p)
    {
        auto const &letter = *menu_TitleLetter(*p);
        menu_CopyLetter(tile, x, letter);
        x += letter.width + 1;
    }
    tileInvalidate(tile, -1, -1);
    if (!mainButton)
        Bsnprintf(lastTitle, sizeof(lastTitle), "%s", title);
    return tile;
}

static int menu_OptionsTile()
{
    int const tile = menu_TitleTile("OPTIONS");
    return tile < 0 ? kTile3463 : tile;
}

enum class MenuAlign { Left, Center, Right };

// Keep text legible over the flames. Fit long labels and key names within
// their columns, using the same glyph advances for sizing and drawing.
static void menu_Text(int anchor, int y, const char *text, int shade, int width = 276, int zoom = 65536, MenuAlign align = MenuAlign::Center, int palette = kPalNormal)
{
    int const length = MyGetStringWidth(text);
    if (!length)
        return;
    zoom = min(zoom, (width << 16) / length);
    int x = anchor << 16;
    // MyGetStringWidth includes one unit of spacing after the final glyph.
    if (align == MenuAlign::Right)
        x -= (length - 1) * zoom;
    else if (align == MenuAlign::Center)
        x -= length * zoom / 2;
    int const top = ((y + 4) << 16) - 4 * zoom;
    for (; *text; ++text)
    {
        int const pic = seq_GetSeqPicnum(kSeqFont2, 0, *text - 32);
        for (int shadow = 1; shadow >= 0; --shadow)
        {
            int const offset = shadow << 16;
            rotatesprite(x + offset, top + offset, zoom, 0, pic, shadow ? 63 : shade, shadow ? kPalNormal : palette,
                         RS_AUTO | RS_TOPLEFT, 0, 0, xdim - 1, ydim - 1);
        }
        x += (tilesiz[pic].x + 1) * zoom;
    }
}

static void menu_Heading(const char *title)
{
    menu_DoPlasma(true);
    int const tile = menu_TitleTile(title);
    if (tile >= 0)
        rotatesprite(160 << 16, 70 << 16, 65536, 0, tile, 0, 0, RS_AUTO, 0, 0, xdim - 1, ydim - 1);
    else
        menu_Text(160, 66, title, -12, 256, 81920);
}

static void menu_DrawPrompt(const char *message)
{
    char text[128];
    Bsnprintf(text, sizeof(text), "%s", message);
    for (char *p = text; *p; ++p) *p = Btoupper(*p);
    menu_Heading("CONFIRM");
    menu_Text(160, 118, text, 0);
    menu_Text(160, 143, "Y YES   N NO", 0, 276, 65536, MenuAlign::Center, kPalGreenBrite);
}

static void menu_Markers(int y, int offset, int center = 160, int zoom = 28000)
{
    int const centerY = (y + 4) << 16;
    rotatesprite((center - offset) << 16, centerY, zoom, 0, kMenuCursorTile, 0, 0, RS_AUTO, 0, 0, xdim - 1, ydim - 1);
    rotatesprite((center + offset) << 16, centerY, zoom, 1024, kMenuCursorTile, 0, 0, RS_AUTO | RS_YFLIP, 0, 0, xdim - 1, ydim - 1);
}

// The heading ends at 80 and the footer begins at 184. Rows are eight units tall.
static constexpr int menu_FirstRow(int count, int spacing)
{
    return 128 - (count - 1) * spacing / 2;
}

// Keep both edges equidistant from the center, with room for the markers.
static void menu_Columns(int y, const char *name, const char *value, int shade, int nameWidth, int zoom)
{
    constexpr int margin = 52, gap = 8;
    menu_Text(margin, y, name, shade, nameWidth, zoom, MenuAlign::Left);
    menu_Text(320 - margin, y, value, shade, 320 - 2 * margin - nameWidth - gap, zoom, MenuAlign::Right);
}

static void menu_Row(int y, bool selected, const char *name, const char *value = nullptr, bool disabled = false, int spacing = 19, bool accent = false)
{
    int const shade = disabled ? 26 : selected ? -12 + (Sin((int)totalclock << 4) >> 11) : 6;
    if (selected)
    {
        // Dense pages need smaller markers to clear adjacent labels and the header.
        int const zoom = spacing <= 10 ? 18000 : spacing < 16 ? 22000 : 28000;
        menu_Markers(y, value ? 124 : min(MyGetStringWidth(name), 204) / 2 + 17, 160, zoom);
    }
    if (!value)
        menu_Text(160, y, name, shade, 204, 65536, MenuAlign::Center,
                  accent && !disabled ? kPalGreenBrite : kPalNormal);
    else
        menu_Columns(y, name, value, shade, 132, 57344);
}

enum MenuInput { Idle, Back, Select, Left, Right, Clear };

static MenuInput menu_Input(int &row, int count, const char *hint, int y, int spacing, int first = 0, int visible = 0, int *column = nullptr)
{
    menu_Text(160, 184, hint, 0, 240, 49152, MenuAlign::Center, kPalGreenBrite);
    videoNextPage();
    menu_Navigate(row, count, y, spacing, first, visible, column);
    if (quitevent || menu_Pressed(sc_Escape))
        return Back;
    int const move = menu_Pressed(sc_DownArrow) - menu_Pressed(sc_UpArrow);
    if (move)
    {
        row = (row + move + count) % count;
        PlayLocalSound(StaticSound[kSoundSwitchWtr1], 0);
    }
    else if (menu_Pressed(sc_Return) || menu_Pressed(sc_Space))
        return Select;
    else if (menu_Pressed(sc_LeftArrow))
        return Left;
    else if (menu_Pressed(sc_RightArrow))
        return Right;
    else if (menu_Pressed(sc_Delete))
        return Clear;
    return Idle;
}

static DisplayOptions displayChoices;

struct VideoOptions
{
    int w = xres, h = yres, depth = bpp, fs = fullscreen, sync = vsync;

    bool changed() const
    {
        return w != xres || h != yres || depth != bpp || fs != fullscreen || sync != vsync || displayChoices.frame.get() != r_maxfps || DisplayTarget{}.differs(displayChoices);
    }

    // When switching renderers or fullscreen state, prefer the same size.
    // Otherwise cycle only through resolutions supported in the chosen mode.
    void choose(int direction, int newDepth, int newFs)
    {
        int best = -1, distance = INT_MAX;
        for (int i = 0; i < validmodecnt; ++i)
        {
            auto const &m = validmode[i];
            if (m.bpp != newDepth || m.fs != newFs || m.xdim < 640 || m.ydim < 400)
                continue;
            int const d = abs(m.xdim - w) + abs(m.ydim - h);
            if (d < distance)
            {
                best = i;
                distance = d;
            }
        }
        if (best < 0)
            return;
        if (direction && !distance)
        {
            do
                best = (best + direction + validmodecnt) % validmodecnt;
            while (validmode[best].bpp != newDepth || validmode[best].fs != newFs ||
                   validmode[best].xdim < 640 || validmode[best].ydim < 400);
        }
        w = validmode[best].xdim;
        h = validmode[best].ydim;
        depth = newDepth;
        fs = newFs;
    }

    bool apply()
    {
        VideoOptions const old;
        int const renderer = videoGetRenderMode();
        DisplayTarget const target;
        target.apply(displayChoices, w, h);
        bool success = videoSetGameMode(fs, w, h, depth, displayChoices.scale.get()) >= 0;
        if (success)
        {
            videoSetRenderMode(bpp > 8 ? REND_POLYMOST : REND_CLASSIC);
            vsync = videoSetVsync(sync);
            onvideomodechange(bpp > 8);
            if (old.w != xres || old.h != yres || old.fs != fullscreen || old.depth != bpp || old.sync != vsync || target.differs(displayChoices))
                success = videoConfirmMode();
        }
        if (!success)
        {
            target.restore();
            if (videoSetGameMode(old.fs, old.w, old.h, old.depth, target.scale) < 0)
                bail2dos("Could not restore video mode");
            videoSetRenderMode(renderer);
            vsync = videoSetVsync(old.sync);
            onvideomodechange(bpp > 8);
        }
        else
            displayChoices.applyFrameLimit();
        displayChoices.reset(upscalefactor);
        UpdateScreenSize();
        videoSetViewableArea(0, 0, xdim - 1, ydim - 1);
        gSetup.xdim = xres;
        gSetup.ydim = yres;
        gSetup.bpp = bpp;
        gSetup.fullscreen = fullscreen;
        *this = VideoOptions{};
        return success;
    }
};

static void menu_Video()
{
    enum { Resolution,
#ifdef USE_OPENGL
        Renderer,
#endif
        Scale, WindowMode, VSync, Limit, Monitor, Refresh, Apply, Count };
    displayChoices.reset(upscalefactor);
    VideoOptions pending;
    int row = 0;
    const char *status = nullptr;
    while (!quitevent)
    {
        menu_Heading("VIDEO MODE");
        char size[32];
        Bsprintf(size, "%dX%d", pending.w, pending.h);
        int const count = Count - (pending.depth != 8);
        int const rowSpacing = 100 / count, firstRow = menu_FirstRow(count, rowSpacing);
        int items[Count], visible = 0;
        auto draw = [&](int i, const char *label, const char *value) {
            items[visible] = i;
            menu_Row(firstRow + rowSpacing * visible, visible == row, label, value, false, rowSpacing);
            ++visible;
        };
        draw(Resolution, "RESOLUTION", size);
#ifdef USE_OPENGL
        draw(Renderer, "RENDERER", pending.depth > 8 ? "OPENGL" : "CLASSIC");
#endif
        if (pending.depth == 8) draw(Scale, "CLASSIC SCALE", displayChoices.scale.labels[displayChoices.scale.index]);
        draw(WindowMode, "MODE", displayChoices.window.labels[displayChoices.window.index]);
        draw(VSync, "VSYNC", pending.sync < 0 ? "ADAPTIVE" : pending.sync ? "ON" : "OFF");
        draw(Limit, "FRAME LIMIT", displayChoices.frame.labels[displayChoices.frame.index]);
        draw(Monitor, "MONITOR", displayChoices.monitor.labels[displayChoices.monitor.index]);
        draw(Refresh, "MAX REFRESH", displayChoices.refresh.labels[displayChoices.refresh.index]);
        items[visible] = Apply;
        bool const canApply = pending.changed();
        menu_Row(firstRow + rowSpacing * visible, row == visible, "APPLY CHANGES", nullptr, !canApply, rowSpacing, true);
        if (!canApply && row >= visible) row = 0;
        MenuInput const input = menu_Input(row, canApply ? count : visible, status ? status : "ARROWS CHANGE   ESC BACK",
                                          firstRow + 4, rowSpacing);
        if (input == Back)
            return;
        if (input != Left && input != Right && input != Select)
            continue;
        int const dir = input == Left ? -1 : 1;
        status = nullptr;
        switch (items[row])
        {
            case Resolution: pending.choose(dir, pending.depth, pending.fs); break;
#ifdef USE_OPENGL
            case Renderer: pending.choose(0, pending.depth > 8 ? 8 : 32, pending.fs); break;
#endif
            case WindowMode:
                displayChoices.window.cycle(dir);
                pending.choose(0, pending.depth, displayChoices.isFullscreen());
                if (pending.fs != displayChoices.isFullscreen())
                    displayChoices.window.cycle(-dir);
                break;
            case VSync: pending.sync = (pending.sync + dir + 4) % 3 - 1; break;
            case Limit: displayChoices.frame.cycle(dir); break;
            case Monitor: displayChoices.monitor.cycle(dir); break;
            case Refresh: displayChoices.refresh.cycle(dir); break;
            case Scale: displayChoices.scale.cycle(dir); break;
            case Apply:
                if (input == Select && pending.changed())
                    status = pending.apply() ? "CHANGES APPLIED" : "PREVIOUS MODE RESTORED";
                break;
        }
    }
}

static void menu_Keyboard()
{
    int action = 0, slot = 0;
    bool waiting = false;
    const char *message = nullptr;
    while (!quitevent)
    {
        menu_Heading("CONFIGURE KEYS");
        int const first = clamp(action - 3, 0, kMaxGameFunctions - 7);
        for (int i = first; i < first + 7; ++i)
        {
            char name[kMaxGameFuncLen];
            Bstrcpy(name, gamefunctions[i]);
            for (char *p = name; *p; ++p)
                *p = *p == '_' ? ' ' : Btoupper(*p);
            int const y = menu_FirstRow(7, 13) + (i - first) * 13;
            bool const locked = i == gamefunc_Escape || i == gamefunc_Show_Console;
            int const shade = locked ? 25 : i == action ? -12 : 8;
            menu_Text(39, y, name, shade, 120, 49152, MenuAlign::Left);
            for (int j = 0; j < 2; ++j)
            {
                char key[32];
                Bstrcpy(key, KB_ScanCodeToString(KeyboardKeys[i][j]));
                for (char *p = key; *p; ++p)
                    *p = Btoupper(*p);
                bool const selected = i == action && j == slot;
                const char *label = selected && waiting ? "PRESS" : key[0] ? key : "NONE";
                int const right = 220 + j * 61;
                constexpr int width = 40, zoom = 49152;
                if (selected)
                {
                    int const half = min(width << 16, MyGetStringWidth(label) * zoom) >> 17;
                    menu_Markers(y, half + 10, right - half, 16000);
                }
                menu_Text(right, y, label, selected ? -12 : 12, width, zoom, MenuAlign::Right);
            }
        }

        int key = 0;
        if (waiting)
        {
            menu_Text(160, 184, "PRESS A KEY OR ESC TO CANCEL", 0, 240, 49152, MenuAlign::Center, kPalGreenBrite);
            videoNextPage();
            key = KB_GetLastScanCode();
            if ((menuPadPressed() & (1 << CONTROLLER_BUTTON_B)) || (MOUSE_GetButtons() & M_RIGHTBUTTON))
            {
                MOUSE_ClearButton(M_RIGHTBUTTON);
                key = sc_Escape;
            }
            if (!key)
                continue;
            KB_ClearKeysDown();
            waiting = false;
            if (key == sc_Escape || key == KeyboardKeys[action][slot])
                continue;
        }
        else
        {
            int previous = action;
            MenuInput input = menu_Input(action, kMaxGameFunctions, message ? message : "ENTER SET  DEL CLEAR  ESC BACK", menu_FirstRow(7, 13) + 4, 13, first, 7, &slot);
            if (input == Back)
                return;
            if (input == Idle && previous == action)
                continue;
            message = nullptr;
            if (input == Left || input == Right)
                slot ^= 1;
            if (action == gamefunc_Escape || action == gamefunc_Show_Console)
            {
                message = "RESERVED";
                continue;
            }
            if (input == Select)
            {
                KB_ClearLastScanCode();
                waiting = true;
            }
            if (input != Clear)
                continue;
        }

        message = MenuEditKey(KeyboardKeys, action, slot, key, gamefunc_Show_Console,
                              [](int id) { return gamefunctions[id]; }, CONFIG_MapKey) ? nullptr : "KEY UNCHANGED";
    }
}

struct Option
{
    const char *name;
    void (*open)() = nullptr;
    int *value = nullptr;
    int low = 0, high = 1, step = 1;
    const char *off = "OFF", *on = "ON";
    float *decimal = nullptr;
    bool accent = false;
};

static Option resetAction(const char *label, void (*action)())
{
    Option item{label, action};
    item.accent = true;
    return item;
}

static Option toggle(const char *label, int &value, const char *off = "OFF", const char *on = "ON")
{
    return {label, nullptr, &value, 0, 1, 1, off, on};
}

static Option range(const char *label, int &value, int low, int high, int step = 1)
{
    return {label, nullptr, &value, low, high, step};
}

static Option slider(const char *label, float &value, int low, int high, int step)
{
    return {label, nullptr, nullptr, low, high, step, nullptr, nullptr, &value};
}

static void menu_Change(const Option &item, int dir)
{
    if (item.decimal)
    {
        // Color controls use hundredths. Mouse sensitivities use whole units.
        bool const color = item.decimal == &g_videoGamma || item.decimal == &g_videoContrast ||
                           item.decimal == &g_videoSaturation;
        float const factor = color ? 100.f : 1.f;
        *item.decimal = clamp(Blrintf(*item.decimal * factor) + dir * item.step, item.low, item.high) / factor;
        if (color)
            videoSetGamma();
        return;
    }

    int &v = *item.value;
    v = item.high == 1 ? !v : clamp(v + dir * item.step, item.low, item.high);
    if (&v == &screensize)
    {
        UpdateScreenSize();
        videoSetViewableArea(0, 0, xdim - 1, ydim - 1);
    }
    else if (&v == &nGamma)
        mysetbrightness(nGamma);
    else if (&v == &gSetup.usemouse)
        CONTROL_MouseEnabled = v && CONTROL_MousePresent;
    else if (&v == &gSetup.usejoystick)
        CONTROL_JoystickEnabled = v && CONTROL_JoyPresent;
    else if (&v == &aimmode)
        mouseaiming = 0;
    else if (&v == &mouseaiming)
        aimmode = !mouseaiming;
    else if (&v == &MusicVolume || &v == &MusicToggle)
        setCDaudiovolume(MusicVolume);
    else if (&v == &FXVolume)
        SetMasterFXVolume(FXVolume);
    else if (&v == &SoundToggle && !v)
        StopAllSounds();
}

template <size_t N>
static void menu_Page(const char *title, Option const (&items)[N])
{
    static std::map<std::string, int> selections;
    int &row = selections[title];
    while (!quitevent)
    {
        menu_Heading(title);
        int const spacing = min(19, 100 / (int)N);
        int const firstRow = menu_FirstRow(N, spacing);
        for (int i = 0; i < (int)N; ++i)
        {
            auto const &item = items[i];
            char buf[32];
            const char *value = nullptr;
            if (item.decimal)
            {
                Bsnprintf(buf, sizeof(buf), item.step == 1 ? "%.0f" : "%.2f", *item.decimal);
                value = buf;
            }
            else if (item.value)
            {
                int const n = *item.value;
                Bsprintf(buf, "%d", item.value == &screensize ? 15 - n : n);
                value = item.high == 1 ? (n ? item.on : item.off) : buf;
            }
            menu_Row(firstRow + i * spacing, i == row, item.name, value, false, spacing, item.accent);
        }
        auto const &current = items[row];
        const char *hint = current.open ? "ENTER SELECT   ESC BACK" : "ARROWS CHANGE   ESC BACK";
        if (current.value == &gSetup.noautoload)
            hint = "APPLIES ON NEXT START";
        auto const input = menu_Input(row, N, hint, firstRow + 4, spacing);
        if (input == Back)
            return;
        auto const &item = items[row];
        if (item.open)
        {
            if (input == Select)
            {
                PlayLocalSound(StaticSound[kSoundSwitchFoot], 0);
                item.open();
                if (!quitevent)
                    PlayLocalSound(StaticSound[kSoundSwitchFoot], 0);
            }
        }
        else if (input == Select || input == Left || input == Right)
            menu_Change(item, input == Left ? -1 : 1);
    }
}

static void menu_GameSetup()
{
    Option const items[] = {
        toggle("ALWAYS RUN", auto_run),
        toggle("RUN KEY", runkey_mode, "REVERSE", "RUN"),
        toggle("AUTOLOAD MODS", gSetup.noautoload, "ON", "OFF"),
        toggle("VANILLA MODE", gVanilla),
    };
    menu_Page("GAME SETUP", items);
}

static void menu_Hud()
{
    Option const items[] = {
        range("SCREEN SIZE", screensize, 0, 14, -1),
        toggle("CROSSHAIR", gShowCrosshair),
        toggle("SHOW FPS", r_showfps),
    };
    menu_Page("HUD SETUP", items);
}

static void menu_Color()
{
    Option const items[] = {
        range("BRIGHTNESS", nGamma, 0, 4),
        slider("GAMMA", g_videoGamma, 75, 125, 5),
        slider("CONTRAST", g_videoContrast, 50, 150, 5),
        slider("SATURATION", g_videoSaturation, 0, 200, 5),
        resetAction("RESET TO DEFAULTS", [] {
            if (!menuConfirmChange("RESET COLOR CORRECTION?")) return;
            g_videoGamma = DEFAULT_GAMMA;
            g_videoContrast = DEFAULT_CONTRAST;
            g_videoSaturation = DEFAULT_SATURATION;
            mysetbrightness(nGamma = 2);
            videoSetGamma();
        }),
    };
    menu_Page("COLOR CORRECTION", items);
}

static void menu_ViewSetup()
{
    Option const items[] = {
        range("FIELD OF VIEW", gFov, 60, 140, 5),
    };
    menu_Page("VIEW SETUP", items);
}

static void menu_DisplaySetup()
{
    Option const items[] = {
        { "HUD SETUP", menu_Hud },
        { "VIEW SETUP", menu_ViewSetup },
        { "COLOR CORRECTION", menu_Color },
        { "VIDEO MODE", menu_Video },
    };
    menu_Page("DISPLAY SETUP", items);
}

static void menu_DeviceSetup()
{
    audioOptions.refresh();
    int row = 0;
    while (!quitevent)
    {
        menu_Heading("DEVICE SETUP");
        constexpr int firstRow = menu_FirstRow(2, 19);
        menu_Row(firstRow, row == 0, "OUTPUT", audioOptions.labels[audioOptions.index]);
        menu_Row(firstRow + 19, row == 1, "APPLY CHANGES", nullptr, !audioOptions.changed(), 19, true);
        auto const input = menu_Input(row, 2, "ARROWS CHANGE   ESC BACK", firstRow + 4, 19);
        if (input == Back) break;
        if (!row && (input == Left || input == Right || input == Select))
            audioOptions.index = (audioOptions.index + audioOptions.count + (input == Left ? -1 : 1)) % audioOptions.count;
        if (row && input == Select && audioOptions.changed())
        {
            audioOptions.select(audioOptions.index);
            RestartAudio();
            audioOptions.refresh();
        }
    }
    audioOptions.refresh();
}

static void menu_SoundSetup()
{
    Option const items[] = {
        toggle("SOUND", SoundToggle),
        toggle("MUSIC", MusicToggle),
        range("SOUND VOLUME", FXVolume, 0, 255, 4),
        range("MUSIC VOLUME", MusicVolume, 0, 255, 4),
        toggle("MUTE UNFOCUSED", audioOptions.muteUnfocused),
        { "DEVICE SETUP", menu_DeviceSetup },
    };
    menu_Page("SOUND SETUP", items);
}

static void menu_ResetKeys(bool classic)
{
    if (menuConfirmChange(classic ? "USE CLASSIC KEYS?" : "RESTORE DEFAULT KEYS?"))
        CONFIG_SetDefaultKeys(classic ? oldkeydefaults : keydefaults);
}

static void menu_KeyboardSetup()
{
    Option const items[] = {
        { "CONFIGURE KEYS", menu_Keyboard },
        resetAction("RESET TO DEFAULTS", [] { menu_ResetKeys(false); }),
        resetAction("CLASSIC DEFAULTS", [] { menu_ResetKeys(true); }),
    };
    menu_Page("KEYBOARD SETUP", items);
}

static void menu_Buttons(bool mouse)
{
    static const char *const names[] = {
        "LEFT", "RIGHT", "MIDDLE", "BUTTON 4", "WHEEL UP", "WHEEL DOWN",
        "BUTTON 5", "BUTTON 6", "BUTTON 7", "BUTTON 8"
    };
    int const count = mouse ? MAXMOUSEBUTTONS : MAXJOYBUTTONS;
    auto *buttons = mouse ? MouseFunctions : JoystickFunctions;
    int row = 0, pending = -2;
    while (!quitevent)
    {
        menu_Heading(mouse ? "MOUSE BUTTONS" : "CONTROLLER BUTTONS");
        int const first = clamp(row - 3, 0, count - 7);
        for (int i = first; i < first + 7; ++i)
        {
            int const y = menu_FirstRow(7, 13) + (i - first) * 13;
            char label[32], action[kMaxGameFuncLen];
            Bsprintf(label, "BUTTON %d", i + 1);
            int const id = i == row && pending != -2 ? pending : buttons[i][0];
            Bstrcpy(action, (unsigned)id < kMaxGameFunctions ? gamefunctions[id] : "NONE");
            for (char *p = action; *p; ++p)
                *p = *p == '_' ? ' ' : Btoupper(*p);
            if ((i != row || pending == -2) && mouse && CONTROL_KeyIsBound(MAXBOUNDKEYS + i))
                Bstrcpy(action, "CUSTOM BIND");
            int const shade = i == row ? -12 : 8;
            if (i == row)
                menu_Markers(y, 124, 160, 22000);
            menu_Columns(y, mouse ? names[i] : label, action, shade, 84, 49152);
        }
        int const previous = row;
        auto const input = menu_Input(row, count, "ARROWS CHANGE  ENTER APPLY  DEL CLEAR  ESC CANCEL", menu_FirstRow(7, 13) + 4, 13, first, 7);
        if (row != previous) pending = -2;
        if (input == Back)
        {
            if (pending == -2) return;
            pending = -2;
            continue;
        }
        if (input == Idle) continue;
        if (input == Select || input == Clear)
        {
            if (input == Clear || pending != -2)
                MenuAssignButton(buttons, row, 0, input == Clear ? -1 : pending, mouse);
            pending = -2;
            continue;
        }
        if (pending == -2) pending = buttons[row][0];
        int const dir = input == Left ? -1 : 1;
        do
            pending = (pending + dir + kMaxGameFunctions + 2) % (kMaxGameFunctions + 1) - 1;
        while (pending == gamefunc_Show_Console);
    }
}

static void menu_Axes()
{
    static constexpr int functions[] = { -1, analog_turning, analog_strafing, analog_lookingupanddown, analog_moving };
    static const char *const names[] = { "NONE", "TURN", "STRAFE", "LOOK", "MOVE" };
    int axis = 0, row = 0;
    while (!quitevent)
    {
        menu_Heading("EDIT AXES");
        int mapping = 0;
        for (int i = 1; i < ARRAY_SSIZE(functions); ++i)
            if (functions[i] == JoystickAnalogueAxes[axis])
                mapping = i;
        char number[16], scaleText[24];
        Bsprintf(number, "%d", axis + 1);
        Bsprintf(scaleText, "%.2f", JoystickAnalogueScale[axis] / 24576.f);
        char dead[16], saturation[16];
        Bsprintf(dead, "%d%%", JoystickAnalogueDead[axis] * 100 / 65536);
        Bsprintf(saturation, "%d%%", JoystickAnalogueSaturate[axis] * 100 / 65536);
        constexpr int firstRow = menu_FirstRow(6, 15);
        menu_Row(firstRow, row == 0, "AXIS", number);
        menu_Row(firstRow + 15, row == 1, "FUNCTION", names[mapping]);
        menu_Row(firstRow + 30, row == 2, "SENSITIVITY", scaleText);
        menu_Row(firstRow + 45, row == 3, "INVERT", JoystickAnalogueInvert[axis] ? "ON" : "OFF");
        menu_Row(firstRow + 60, row == 4, "DEAD ZONE", dead);
        menu_Row(firstRow + 75, row == 5, "SATURATION", saturation);
        auto const input = menu_Input(row, 6, "ARROWS CHANGE   ESC BACK", firstRow + 4, 15);
        if (input == Back)
            return;
        if (input == Idle || input == Clear)
            continue;
        int const dir = input == Left ? -1 : 1;
        if (row == 0)
            axis = (axis + dir + MAXJOYAXES) % MAXJOYAXES;
        else if (row == 1)
        {
            JoystickAnalogueAxes[axis] = functions[(mapping + dir + ARRAY_SSIZE(functions)) % ARRAY_SSIZE(functions)];
            CONTROL_MapAnalogAxis(axis, JoystickAnalogueAxes[axis]);
        }
        else if (row == 2)
        {
            int &v = JoystickAnalogueScale[axis];
            v = clamp(v + dir * 3072, 0, 98304);
            CONTROL_SetAnalogAxisScale(axis, v, controldevice_joystick);
        }
        else if (row >= 4)
        {
            int &value = row == 4 ? JoystickAnalogueDead[axis] : JoystickAnalogueSaturate[axis];
            value = clamp(value + dir * 1638, 0, 32768);
            JOYSTICK_SetDeadZone(axis, JoystickAnalogueDead[axis], JoystickAnalogueSaturate[axis]);
        }
        else
        {
            JoystickAnalogueInvert[axis] ^= 1;
            CONTROL_SetAnalogAxisInvert(axis, JoystickAnalogueInvert[axis]);
        }
    }
}


static void menu_MouseSetup()
{
    Option const items[] = {
        { "EDIT BUTTONS", [] { menu_Buttons(true); } },
        toggle("ENABLE MOUSE", gSetup.usemouse),
        slider("SENSITIVITY", CONTROL_MouseSensitivity, 0, 100, 1),
        slider("HORIZONTAL", CONTROL_MouseAxesSensitivity[0], 0, 100, 1),
        slider("VERTICAL", CONTROL_MouseAxesSensitivity[1], 0, 100, 1),
        toggle("INVERT MOUSE", mouseflip),
        toggle("AIM KEY", mouseaiming, "TOGGLE", "HOLD"),
        toggle("MOUSE LOOK", aimmode),
        range("DEAD ZONE", MouseDeadZone, 0, 512, 4),
        resetAction("RESET TO DEFAULTS", [] { if (menuConfirmChange("RESET MOUSE SETTINGS AND BINDS?")) CONFIG_ResetMouse(); }),
    };
    menu_Page("MOUSE SETUP", items);
}

static void menu_ControllerSetup()
{
    Option const items[] = {
        toggle("ENABLE CONTROLLER", gSetup.usejoystick),
        { "EDIT BUTTONS", [] { menu_Buttons(false); } },
        { "EDIT AXES AND TRIGGERS", menu_Axes },
        resetAction("RESET TO DEFAULTS", [] { if (menuConfirmChange("RESET CONTROLLER BINDINGS AND AXES?")) CONFIG_ResetController(); }),
    };
    menu_Page("CONTROLLER SETUP", items);
}

static void menu_Controls()
{
    Option const items[] = {
        { "KEYBOARD SETUP", menu_KeyboardSetup },
        { "MOUSE SETUP", menu_MouseSetup },
        { "CONTROLLER SETUP", menu_ControllerSetup },
    };
    menu_Page("CONTROL SETUP", items);
}

static void menu_Settings()
{
    Option const items[] = {
        { "GAME SETUP", menu_GameSetup },
        { "DISPLAY SETUP", menu_DisplaySetup },
        { "SOUND SETUP", menu_SoundSetup },
        { "CONTROL SETUP", menu_Controls },
    };
    menu_Page("OPTIONS", items);
    KB_FlushKeyboardQueue();
    KB_ClearKeysDown();
}


int menu_Menu(int bInLevelMenus)
{
    struct MenuMouse
    {
        bool const locked = g_mouseLockedToWindow;
        MenuMouse()
        {
            mouseLockToWindow(0);
#ifdef RENDERTYPESDL
            SDL_ShowCursor(SDL_ENABLE);
#endif
        }
        ~MenuMouse() { mouseLockToWindow(locked); }
    } mouse;
    GrabPalette();

    int var_1C = 0;

    videoSetViewableArea(0, 0, xdim - 1, ydim - 1);

    KB_KeyDown[sc_Escape] = 0;

    StopAllSounds();
    StopLocalSound();

    menu_ResetKeyTimer();

    KB_FlushKeyboardQueue();
    KB_ClearKeysDown();

    menu_ResetZoom();

    short ptr[kMenuMaxItems];
    memset(ptr, 1, sizeof(ptr));

    // disable new game and load game if in multiplayer?
    if (nNetPlayerCount)
    {
        ptr[1] = 0;
        ptr[0] = 0;
    }

    // denote which menu item we've currently got selected
    int nMenu = 0;

    while (1)
    {
        HandleAsync();
        OSD_DispatchQueued();

        // skip any disabled menu items so we're selecting the first active one
        while (!ptr[nMenu])
        {
            nMenu++;
            if (nMenu == kMenuMaxItems) {
                nMenu = 0;
            }
        }

        // handle the menu zoom-in
        if (zoomsize < 0x10000)
        {
            zoomsize += 4096;
            if (zoomsize >= 0x10000) {
                zoomsize = 0x10000;
            }
        }

        // menu idle timer - will play the demo file if no keys pressed after timer runs out
        if (!gNoDemo && !bInLevelMenus && (int)totalclock > keytimer) {
            return 9;
        }

        // loc_39F54:
        menu_DoPlasma();

        int y = 65 - tilesiz[kMenuNewGameTile].y / 2;

        for (int j = 0; j < kMenuMaxItems; j++)
        {
            int8_t shade;

            if (nMenu == j) { // currently selected menu item
                shade = Sin((int)totalclock << 4) >> 9;
            }
            else if (ptr[j]) {
                shade = 0;
            }
            else {
                shade = 25;
            }

            picanm[j + kMenuNewGameTile].xofs = 0;
            picanm[j + kMenuNewGameTile].yofs = 0;
            int const tile = j == kMenuSettings ? menu_OptionsTile() : kMenuNewGameTile + j;
            rotatesprite(160 << 16, (y + tilesiz[tile].y) << 16, zoomsize, 0, tile, shade, 0,
                         RS_AUTO, 0, 0, xdim - 1, ydim - 1);

            y += 22;
        }

        // tilesizx is 51
        // tilesizy is 33

        int markerY = (22 * nMenu) + 53;
        overwritesprite(62,       markerY, kMenuCursorTile, 0, 2, kPalNormal);
        overwritesprite(62 + 146, markerY, kMenuCursorTile, 0, 10, kPalNormal);

        videoNextPage();

        menu_Navigate(nMenu, kMenuMaxItems, 75, 22);
        if (!ptr[nMenu])
        {
            KB_KeyDown[sc_Return] = 0;
            var_1C = 0;
        }
        int l = 0; // edi

        // ORANGE loop
        for (l = 0; ; l++)
        {
            int nKey = nMenuKeys[l];
            if (!nKey) {
                break;
            }

            if (KB_KeyDown[nKey] || (l == kMenuSettings && (menu_Pressed(sc_V) || menu_Pressed(sc_S))))
            {
                goto LABEL_21; // TEMP
            }
        }

        // loc_3A0A7
        while (KB_KeyDown[sc_Escape])
        {
            HandleAsync();

            PlayLocalSound(StaticSound[kSoundSwitchFoot], 0);
            KB_KeyDown[sc_Escape] = 0;

            if (bInLevelMenus)
            {
                StopAllSounds();
                PlayLocalSound(StaticSound[kSoundSwitchFoot], 0);
                MySetView(nViewLeft, nViewTop, nViewRight, nViewBottom);
                return -1;
            }

            l = 4;
LABEL_21:

            menu_ResetKeyTimer();

            if (l != nMenu)
            {
                PlayLocalSound(StaticSound[kSoundSwitchWtr1], 0);
                KB_KeyDown[nMenuKeys[l]] = 0;
                nMenu = l;
            }
        }

        if (KB_KeyDown[sc_Space] || KB_KeyDown[sc_Return])
        {
            KB_KeyDown[sc_Return] = 0;
            var_1C = 1;
        }
        else if (var_1C)
        {
            var_1C = 0;

            PlayLocalSound(StaticSound[kSoundSwitchFoot], 0);

            switch (nMenu) // TODO - change var name?
            {
                case kMenuNewGame:
                {
                    if (nTotalPlayers > 1) {
                        menu_ResetZoom();
                        menu_ResetKeyTimer();
                        break;
                    }

                    if (bInLevelMenus && !menuConfirmChange("ABANDON CURRENT GAME?"))
                        break;
                    SavePosition = menu_NewGameMenu();
                    if (SavePosition == -1) {
                        menu_ResetZoom();
                        menu_ResetKeyTimer();
                        break;
                    }

                    FadeOut(1);
                    StopAllSounds();

                    StopAllSounds();
                    PlayLocalSound(StaticSound[kSoundSwitchFoot], 0);
                    MySetView(nViewLeft, nViewTop, nViewRight, nViewBottom);
                    return 1;
                }

                case kMenuLoadGame:
                {
                    if (nTotalPlayers > 1) {
                        menu_ResetZoom();
                        menu_ResetKeyTimer();
                        break;
                    }

                    SavePosition = menu_LoadGameMenu();

                    if (SavePosition == -1) {
                        menu_ResetZoom();
                        menu_ResetKeyTimer();
                        break;
                    }

                    StopAllSounds();

                    StopAllSounds();
                    PlayLocalSound(StaticSound[kSoundSwitchFoot], 0);
                    MySetView(nViewLeft, nViewTop, nViewRight, nViewBottom);
                    return 2;
                }

                case kMenuTraining:
                {
                    if (nTotalPlayers > 1) {
                        menu_ResetZoom();
                        menu_ResetKeyTimer();
                        break;
                    }

                    StopAllSounds();
                    PlayLocalSound(StaticSound[kSoundSwitchFoot], 0);
                    MySetView(nViewLeft, nViewTop, nViewRight, nViewBottom);
                    return 3;
                }

                case kMenuSettings:
                {
                    menu_Settings();
                    if (!quitevent)
                        PlayLocalSound(StaticSound[kSoundSwitchFoot], 0);
                    menu_ResetZoom();
                    menu_ResetKeyTimer();
                    break;
                }

                case kMenuQuitGame:
                {
                    if (!menuConfirmChange("QUIT THE GAME?")) break;
                    StopAllSounds();
                    StopAllSounds();
                    PlayLocalSound(StaticSound[kSoundSwitchFoot], 0);
                    MySetView(nViewLeft, nViewTop, nViewRight, nViewBottom);
                    return 0;
                }

                default:
                    menu_ResetZoom();
                    menu_ResetKeyTimer();
                    break;
            }
        }

        if (KB_KeyDown[sc_UpArrow])
        {
            PlayLocalSound(StaticSound[kSoundSwitchWtr1], 0);
            if (nMenu <= 0) {
                nMenu = 4;
            }
            else {
                nMenu--;
            }

            KB_KeyDown[sc_UpArrow] = 0;
            menu_ResetKeyTimer();
        }

        if (KB_KeyDown[sc_DownArrow]) // FIXME - is this down arrow? value is '5B' in disassembly
        {
            PlayLocalSound(StaticSound[kSoundSwitchWtr1], 0);
            if (nMenu >= 4) {
                nMenu = 0;
            }
            else {
                nMenu++;
            }

            KB_KeyDown[sc_DownArrow] = 0;
            menu_ResetKeyTimer();
        }

        // TODO - change to #defines
        if (KB_KeyDown[0x5c]) {
            KB_KeyDown[0x5c] = 0;
        }

        if (KB_KeyDown[0x5d]) {
            KB_KeyDown[0x5d] = 0;
        }
    }

    return 0;// todo
}

#define kMaxCinemaPals	16
const char *cinpalfname[kMaxCinemaPals] = {
    "3454.pal",
    "3452.pal",
    "3449.pal",
    "3445.pal",
    "set.pal",
    "3448.pal",
    "3446.pal",
    "hsc1.pal",
    "2972.pal",
    "2973.pal",
    "2974.pal",
    "2975.pal",
    "2976.pal",
    "heli.pal",
    "2978.pal",
    "terror.pal"
};

int linecount;
int nextclock;
short nHeight;
short nCrawlY;
short cinematile;


// TODO - moveme
int LoadCinemaPalette(int nPal)
{
    nPal--;

    if (nPal < 0 || nPal >= kMaxCinemaPals) {
        return -2;
    }

    // original code strcpy'd into a buffer first...

    int hFile = kopen4loadfrommod(cinpalfname[nPal], 0);
    if (hFile < 0) {
        return -2;
    }

    kread(hFile, cinemapal, sizeof(cinemapal));

    for (auto &c : cinemapal)
        c <<= 2;

    kclose(hFile);

    return nPal;
}

//int IncrementCinemaFadeIn()
//{
//    dest = cinemapal;
//    cur = curpal;
//
//    int ebx = 0;
//
//    for (int i = 0; i < 768; i++)
//    {
//        ebx++;
//
//        if (*cur < *dest)
//        {
//            (*cur)++;
//        }
//        else if (*cur == *dest)
//        {
//            ebx--;
//        }
//        else
//        {
//            (*cur)--;
//        }
//
//        cur++;
//        dest++;
//    }
//
//    MySetPalette(curpal);
//    return ebx;
//}

void CinemaFadeIn()
{
    BlackOut();

    paletteSetColorTable(ANIMPAL, cinemapal);
    videoSetPalette(0, ANIMPAL, 2+8);

#ifdef USE_OPENGL
    if (videoGetRenderMode() >= REND_POLYMOST)
    {
        videoNextPage();
        return;
    }
#endif

    int val;

    do
    {
        val = DoFadeIn();
        WaitTicks(2);

        // need to page flip in each iteration of the loop for non DOS version
        videoNextPage();

    } while (val > 0);
}

void ComputeCinemaText(int nLine)
{
    linecount = 0;

    while (1)
    {
        if (!strcmp(gString[linecount + nLine], "END")) {
            break;
        }

        int nWidth = MyGetStringWidth(gString[linecount + nLine]);
        nLeft[linecount] = 160 - nWidth / 2;

        linecount++;
    }

    nCrawlY = 199;
    nHeight = linecount * 10;

    ClearAllKeys();
}

void ReadyCinemaText(uint16_t nVal)
{
    line = FindGString("CINEMAS");
    if (line < 0) {
        return;
    }

    while (nVal)
    {
        while (strcmp(gString[line], "END")) {
            line++;
        }

        line++;
        nVal--;
    }

    ComputeCinemaText(line);
}

bool AdvanceCinemaText()
{
    bool bDoText = nHeight + nCrawlY > 0;

    if (bDoText || CDplaying())
    {
        nextclock = (int)totalclock + 15; // NOTE: Value was 14 in original code but seems a touch too fast now

        if (bDoText)
        {
            short y = nCrawlY;
            int i = 0;

            while (i < linecount && y <= 199)
            {
                if (y >= -10) {
                    myprintext(nLeft[i], y, gString[line + i], 0);
                }

                i++;
                y += 10;
            }

            nCrawlY--;
        }

        while (1)
        {
            HandleAsync();

            if (KB_KeyDown[sc_Escape] || KB_KeyDown[sc_Return] || KB_KeyDown[sc_Space]) {
                break;
            }

            if (nextclock <= (int)totalclock) {
                return true;
            }
        }
    }

    return false;
}

void DoCinemaText(short nVal)
{
    ReadyCinemaText(nVal);

    bool bContinue = true;

    while (bContinue)
    {
        overwritesprite(0, 0, cinematile, 0, 2, kPalNormal);

        bContinue = AdvanceCinemaText();

        WaitVBL();
        videoNextPage();
    }
}

void GoToTheCinema(int nVal)
{
    UnMaskStatus();

    switch (nVal - 1)
    {
        default:
            return;

        case 0:
        {
            LoadCinemaPalette(1);
            cinematile = 3454;
            break;
        }

        case 1:
        {
            LoadCinemaPalette(2);
            cinematile = 3452;
            break;
        }

        case 2:
        {
            LoadCinemaPalette(3);
            cinematile = 3449;
            break;
        }

        case 3:
        {
            LoadCinemaPalette(4);
            cinematile = 3445;
            break;
        }

        case 4:
        {
            LoadCinemaPalette(5);
            cinematile = 3451;
            break;
        }

        case 5:
        {
            LoadCinemaPalette(6);
            cinematile = 3448;
            break;
        }

        case 6:
        {
            LoadCinemaPalette(7);
            cinematile = 3446;
            break;
        }
    }

    if (ISDEMOVER) {
        if (!waloff[cinematile]) {
            tileCreate(cinematile, 320, 200);
        }
    }

    FadeOut(kFalse);
    StopAllSounds();
    NoClip();

    overwritesprite(0, 0, kMovieTile, 100, 2, kPalNormal);
    videoNextPage();

//	int386(16, (const union REGS *)&val, (union REGS *)&val)

    overwritesprite(0, 0, cinematile, 0, 2, kPalNormal);
    videoNextPage();

    CinemaFadeIn();
    ClearAllKeys();

    int ebx = -1;
    int edx = -1;

    switch (nVal - 1)
    {
        default:
            WaitAnyKey(10);
            break;

        case 0:
            ebx = 4;
            edx = ebx;
            break;

        case 1:
            ebx = 0;
            break;

        case 2:
            ebx = 2;
            edx = ebx;
            break;

        case 3:
            ebx = 7;
            break;

        case 4:
            ebx = 3;
            edx = ebx;
            break;

        case 5:
            ebx = 8;
            edx = ebx;
            break;

        case 6:
            ebx = 6;
            edx = ebx;
            break;
    }

    if (ebx != -1)
    {
        if (edx != -1)
        {
            if (CDplaying()) {
                fadecdaudio();
            }

            playCDtrack(edx + 2, false);
        }

        DoCinemaText(ebx);
    }

    FadeOut(kTrue);

    overwritesprite(0, 0, kMovieTile, 100, 2, kPalNormal);
    videoNextPage();

    GrabPalette();
    Clip();

    // quit the game if we've finished the last level and displayed the advert text
    if (ISDEMOVER && ((EXHUMED && nVal == 2) || nVal == 3)) {
        ExitGame();
    }
}


short nBeforeScene[] = { 0, 0, 0, 0, 0, 3, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0 };


void CheckBeforeScene(int nLevel)
{
    if (nLevel == kMap20)
    {
        DoLastLevelCinema();
        return;
    }

    short nScene = nBeforeScene[nLevel];

    if (nScene)
    {
        if (!nCinemaSeen[nScene])
        {
            GoToTheCinema(nScene);
            nCinemaSeen[nScene] = 1;
        }
    }
}

int showmap(short nLevel, short nLevelNew, short nLevelBest)
{
    FadeOut(0);
    EraseScreen(overscanindex);
    GrabPalette();
    BlackOut();

    if (nLevelNew != 11) {
        CheckBeforeScene(nLevelNew);
    }

    int selectedLevel = menu_DrawTheMap(nLevel, nLevelNew, nLevelBest);
    if (selectedLevel == 11) {
        CheckBeforeScene(selectedLevel);
    }

    return selectedLevel;
}

void DoAfterCinemaScene(int nLevel)
{
    short nAfterScene[] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5, 0, 0, 0, 0, 7, 0, 0, 0, 0, 6 };

    if (nAfterScene[nLevel]) {
        GoToTheCinema(nAfterScene[nLevel]);
    }
}

void DoFailedFinalScene()
{
    videoSetViewableArea(0, 0, xdim - 1, ydim - 1);

    if (CDplaying()) {
        fadecdaudio();
    }

    playCDtrack(9, false);
    FadeToWhite();

    GoToTheCinema(4);
}

int FindGString(const char *str)
{
    int i = 0;

    while (1)
    {
        if (!strcmp(gString[i], str))
            return i + 1;

        if (!strcmp(gString[i], "EOF"))
            break;

        i++;
    }

    return -1;
}

uint8_t CheckForEscape()
{
    if (!KB_KeyWaiting() || (KB_GetCh() != 27)) {
        return kFalse;
    }

    return kTrue;
}

void DoStatic(int a, int b)
{
    RandomLong(); // nothing done with the result of this?

    tileLoad(kTileLoboLaptop);

    int v2 = 160 - a / 2;
    int v4 = 81  - b / 2;

    int var_18 = v2 + a;
    int v5 = v4 + b;

    uint8_t *pTile = (uint8_t*)(waloff[kTileLoboLaptop] + (200 * v2)) + v4;

    tileInvalidate(kTileLoboLaptop, -1, -1);

    while (v2 < var_18)
    {
        uint8_t *pStart = pTile;
        pTile += 200;

        int v7 = v4;

        while (v7 < v5)
        {
            *pStart = RandomBit() * 16;

            v7++;
            pStart++;
        }
        v2++;
    }

    overwritesprite(0, 0, kTileLoboLaptop, 0, 2, kPalNormal);
    videoNextPage();
}

void DoLastLevelCinema()
{
    FadeOut(0);
    UnMaskStatus();

    videoSetViewableArea(0, 0, xdim - 1, ydim - 1);

    EraseScreen(-1);
    RestorePalette();

    int nString = FindGString("LASTLEVEL");

    PlayLocalSound(StaticSound[kSoundScorpionZap], 0);

    tileLoad(kTileLoboLaptop);

    int var_24 = 16;
    int var_28 = 12;

    int nEndTime = (int)totalclock + 240;

    while (KB_KeyWaiting()) {
        KB_GetCh();
    }

    while (nEndTime > (int)totalclock)
    {
        HandleAsync();

        if (var_24 >= 116)
        {
            if (var_28 < 192)
                var_28 += 20;
        }
        else
        {
            var_24 += 20;
        }

        DoStatic(var_28, var_24);

        // WaitVBL();
        int time = (int)totalclock + 4;
        while ((int)totalclock < time) {
            HandleAsync();
        }
    }

//	loadtilelockmode = 1;
    tileLoad(kTileLoboLaptop);
//	loadtilelockmode = 0;

    // loc_3AD75

    do
    {  
    LABEL_11:

        HandleAsync();

        if (strlen(gString[nString]) == 0)
            break;

        int esi = nString;

        tileLoad(kTileLoboLaptop);

        while (strlen(gString[esi]) != 0)
            esi++;

        int ebp = esi;

        ebp -= nString;
        ebp <<= 2;
        ebp = 81 - ebp;

        int var_1C = esi - nString;

        // loc_3ADD7
        while (1)
        {
            HandleAsync();

            if (strlen(gString[nString]) == 0)
                break;

            int xPos = 70;

            const char *nChar = gString[nString];

            nString++;

            while (*nChar)
            {
                HandleAsync();

                if (*nChar != ' ') {
                    PlayLocalSound(StaticSound[kSoundPotPc1], 0);
                }

                xPos += CopyCharToBitmap(*nChar, kTileLoboLaptop, xPos, ebp);
                nChar++;

                overwritesprite(0, 0, kTileLoboLaptop, 0, 2, kPalNormal);
                videoNextPage();

                // WaitVBL();
                int time = (int)totalclock + 4;
                while ((int)totalclock < time) {
                    HandleAsync();
                }

                if (CheckForEscape())
                    goto LABEL_28;
            }

            ebp += 8;
        }

        nString++;

        KB_FlushKeyboardQueue();
        KB_ClearKeysDown();

        int v11 = (kTimerTicks * (var_1C + 2)) + (int)totalclock;

        do
        {
            HandleAsync();

            if (v11 <= (int)totalclock)
                goto LABEL_11;
        } while (!KB_KeyWaiting());
    }
    while (KB_GetCh() != 27);

LABEL_28:
    PlayLocalSound(StaticSound[kSoundScorpionZap], 0);

    nEndTime = (int)totalclock + 240;

    while (nEndTime > (int)totalclock)
    {
        HandleAsync();

        DoStatic(var_28, var_24);

        // WaitVBL();
        int time = (int)totalclock + 4;
        while ((int)totalclock < time) {
            HandleAsync();
        }

        if (var_28 > 20) {
            var_28 -= 20;
            continue;
        }

        if (var_24 > 20) {
            var_24 -= 20;
            continue;
        }

        break;
    }

    EraseScreen(-1);
    tileLoad(kTileLoboLaptop);
// FIXME - Revert this when fixing fades    FadeOut(0);
    MySetView(nViewLeft, nViewTop, nViewRight, nViewBottom);
    MaskStatus();
}
