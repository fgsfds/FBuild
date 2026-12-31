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
#include "build.h"
#include "colmatch.h"
#include "common_game.h"
#include "blood.h"
#include "gamemenu.h"
#include "loadsave.h"
#include "menu.h"
#include "resource.h"
#include "tile.h"
#include "view.h"

static char *gSaveGamePic[kSaveSlotCount];

// Append a tagged, palette-indexed image after the original save stream. The
// game-state reader stops before this optional block, including on older builds.
static constexpr int kPreviewWidth = 320, kPreviewHeight = 200;
static constexpr int kPreviewSize = kPreviewWidth * kPreviewHeight;
static constexpr char kPreviewTag[] = "NBPREV01";
static int previewSlot = -1;

static char *GetPreviewBuffer(int slot)
{
    if (!gSaveGamePic[slot])
        gSaveGamePic[slot] = (char *)Resource::Alloc(kPreviewSize);
    return gSaveGamePic[slot];
}

void CaptureSavePreview(int slot)
{
    previewSlot = -1;
    // Center a 4:3 view, accounting for the non-square pixels of a 320x200 tile.
    int const width = min(xdim, ydim * 4 / 3);
    int const height = min(ydim, xdim * 3 / 4);
    int const left = (xdim - width) / 2, top = (ydim - height) / 2;
    videoBeginDrawing();
#ifdef USE_OPENGL
    palette_t *frame = nullptr;
    if (videoGetRenderMode() >= REND_POLYMOST)
    {
        frame = (palette_t *)Xmalloc(sizeof(palette_t) * width * height);
        glReadPixels(left, top, width, height, GL_RGBA, GL_UNSIGNED_BYTE, frame);
    }
    else
#endif
    if (!frameplace)
    {
        videoEndDrawing();
        if (gSaveGamePic[slot])
            Resource::Free(gSaveGamePic[slot]);
        gSaveGamePic[slot] = nullptr;
        return;
    }

    char *dest = GetPreviewBuffer(slot);
    for (int y = 0; y < kPreviewHeight; ++y)
    {
        int const row = y * height / kPreviewHeight;
        for (int x = 0; x < kPreviewWidth; ++x)
        {
            int const col = x * width / kPreviewWidth;
#ifdef USE_OPENGL
            if (frame)
            {
                auto const &pixel = frame[(height-1-row)*width + col];
                *dest++ = paletteGetClosestColor(pixel.r, pixel.g, pixel.b);
                continue;
            }
#endif
            *dest++ = ((char const *)frameplace)[(top+row)*bytesperline + left+col];
        }
    }
#ifdef USE_OPENGL
    if (frame)
        Xfree(frame);
#endif
    videoEndDrawing();
}

void ReadSavePreview(buildvfs_kfd file, int slot)
{
    char tag[sizeof(kPreviewTag)-1];
    int const offset = kfilelength(file) - kPreviewSize - (int)sizeof(tag);
    if (offset < 0 || klseek(file, offset, SEEK_SET) < 0 ||
        kread(file, tag, sizeof(tag)) != sizeof(tag) || Bmemcmp(tag, kPreviewTag, sizeof(tag)))
        return;
    if (kread(file, GetPreviewBuffer(slot), kPreviewSize) != kPreviewSize)
    {
        Resource::Free(gSaveGamePic[slot]);
        gSaveGamePic[slot] = nullptr;
    }
}

static bool DeleteSaveSlot(int slot)
{
    char path[BMAX_PATH];
    if (!GetSavePath(path, slot) || !gSaveGameOptions[slot].zLevelName[0] || unlink(path) != 0)
        return false;

    if (gSaveGamePic[slot])
        Resource::Free(gSaveGamePic[slot]);
    gSaveGamePic[slot] = nullptr;
    previewSlot = -1;
    gSaveGameOptions[slot] = {};
    OnSaveDeleted(slot);
    return true;
}

int GetSavePreviewTile(int slot)
{
    if (!gSaveGamePic[slot])
        return -1;

    // As in Duke, draw the row-major image as a rotated Build tile.
    constexpr int tile = kSavePreviewTile;
    if (previewSlot != slot || !waloff[tile])
    {
        // Frame the preview in the display tile only, keeping the saved image intact.
        constexpr int border = 3, stride = kPreviewWidth + border*2;
        if (!waloff[tile])
            tileCreate(tile, kPreviewHeight + border*2, stride);
        auto *pixels = (char *)waloff[tile];
        int const black = paletteGetClosestColor(0, 0, 0);
        int const edge = paletteGetClosestColor(100, 94, 90);
        Bmemset(pixels, black, stride * (kPreviewHeight + border*2));
        for (int y = 1; y < kPreviewHeight + border*2 - 1; ++y)
        {
            char *row = pixels + y*stride;
            if (y == 1 || y == kPreviewHeight + border*2 - 2)
                Bmemset(row+1, edge, stride-2);
            else
                row[1] = row[stride-2] = edge;
            if (y >= border && y < kPreviewHeight + border)
                Bmemcpy(row+border, gSaveGamePic[slot] + (y-border)*kPreviewWidth, kPreviewWidth);
        }
        tileInvalidate(tile, -1, -1);
        previewSlot = slot;
    }
    return tile;
}

void WriteSavePreview(FILE *file, int slot)
{
    if (auto const preview = gSaveGamePic[slot])
    {
        if (fwrite(kPreviewTag, 1, sizeof(kPreviewTag)-1, file) != sizeof(kPreviewTag)-1 ||
            fwrite(preview, 1, kPreviewSize, file) != kPreviewSize)
            ThrowError("Error writing save preview.");
    }
}

void FreeSavePreviews()
{
    for (auto &image : gSaveGamePic)
    {
        if (image)
            Resource::Free(image);
        image = nullptr;
    }
    previewSlot = -1;
}

class SavePrompt : public CGameMenuItemYesNoQuit
{
    CGameMenu menu;
    CGameMenuItemTitle title;
    char question[64] = {};
    CGameMenuItemText text;

public:
    explicit SavePrompt(const char *heading)
        : CGameMenuItemYesNoQuit("[Y/N]", 0, 20, 110, 280, 1, 0),
          title(heading, 1, 160, 20, 2038), text(question, 0, 160, 100, 1)
    {
        extern CGameMenuItemQAV itemBloodQAV;
        menu.Add(&title, false);
        menu.Add(&text, false);
        menu.Add(this, true);
        menu.Add(&itemBloodQAV, false);
    }

    void Ask(const char *action, int slot)
    {
        Bsnprintf(question, sizeof(question), "%s \"%s\"?", action, strRestoreGameStrings[slot]);
        gGameMenuMgr.Push(&menu, -1);
    }
};

class DeleteSavePrompt : public SavePrompt
{
public:
    int slot;
    DeleteSavePrompt() : SavePrompt("DELETE") {}

    bool Event(CGameMenuEvent &event) override
    {
        if (event.at0 == kMenuEventKey && event.at2 == sc_Y)
        {
            if (!DeleteSaveSlot(slot))
                viewSetMessage("Could not delete saved game");
            return true;
        }
        return event.at0 == kMenuEventEscape || (event.at0 == kMenuEventKey && event.at2 == sc_N);
    }
};

void ConfirmDeleteSave(int slot)
{
    if ((unsigned)slot >= kSaveSlotCount || !gSaveGameOptions[slot].zLevelName[0])
        return;

    static DeleteSavePrompt prompt;
    prompt.slot = slot;
    prompt.Ask("Delete", slot);
}

class OverwritePrompt : public SavePrompt
{
public:
    CGameMenuItemZEditBitmap *target = nullptr;
    bool confirmed = false;

    OverwritePrompt() : SavePrompt("OVERWRITE") {}

    bool Event(CGameMenuEvent &event) override
    {
        if (event.at0 == kMenuEventKey && event.at2 == sc_Y)
        {
            gGameMenuMgr.Pop();
            CGameMenuEvent enter = { kMenuEventEnter, 0 };
            confirmed = true;
            target->Event(enter);
            confirmed = false;
            return false;
        }
        return event.at0 == kMenuEventEscape || (event.at0 == kMenuEventKey && event.at2 == sc_N);
    }
};

bool BeginSaveEdit(CGameMenuItemZEditBitmap *item, int slot)
{
    static OverwritePrompt prompt;
    auto const state = InspectSave(slot);
    if (state == SaveState::Incompatible)
    {
        viewSetMessage("Incompatible save. Choose another slot.");
        return false;
    }
    if (state == SaveState::Empty || (prompt.confirmed && prompt.target == item))
        return true;
    prompt.target = item;
    prompt.Ask("Overwrite", slot);
    return false;
}
