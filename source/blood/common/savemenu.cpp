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
#include "savedir.h"
#include <algorithm>
#include <vector>
#include "colmatch.h"
#include "common_game.h"
#include "blood.h"
#include "gamemenu.h"
#include "loadsave.h"
#include "menu.h"
#include "resource.h"
#include "tile.h"
#include "view.h"

SaveMetadata saveInfo[kSaveSlotCount];
int extendedSaveId = 1;
static int lastManual = -1, lastLoad = -1;
static unsigned saveRevision;

void RememberSave(int slot)
{
    lastLoad = slot == kExtendedSaveSlot ? kExtendedSaveSlot + extendedSaveId : slot;
    if (slot < kQuickSaveSlot || slot == kExtendedSaveSlot) lastManual = lastLoad;
    ++saveRevision;
}

void DefaultSaveName(char *name, int size)
{
    auto const &game = gGameOptions;
    const char *title = game.zLevelName;
    if (unsigned(game.nEpisode) < unsigned(gEpisodeCount))
    {
        auto const &episode = gEpisodeInfo[game.nEpisode];
        if (unsigned(game.nLevel) < unsigned(episode.nLevels))
        {
            auto const &level = episode.levelsInfo[game.nLevel];
            if (level.Title[0] && !Bstrcasecmp(level.Filename, game.zLevelName))
                title = level.Title;
        }
    }
    Bstrncpyz(name, title, size);
}

static void DrawSaveLine(const char *text, int font, int y)
{
    int width;
    gMenuTextMgr.GetFontInfo(font, text, &width, nullptr);
    gMenuTextMgr.DrawText(text, font, 160 - width / 2, y, 0, 0, true);
}

void DrawSaveDescription(int slot, int font)
{
    auto const &info = saveInfo[slot];
    if (info.modified[0])
        DrawSaveLine(info.modified, font, 174);
    if (info.problem)
    {
        DrawSaveLine(info.problem, font, 185);
        return;
    }

    auto const &save = gSaveGameOptions[slot];
    if (!save.zLevelName[0])
        return;

    // A different campaign can reuse the same episode and level numbers.
    const char *map = save.zLevelName;
    if (unsigned(save.nEpisode) < unsigned(gEpisodeCount))
    {
        auto const &episode = gEpisodeInfo[save.nEpisode];
        if (unsigned(save.nLevel) < unsigned(episode.nLevels))
        {
            auto const &level = episode.levelsInfo[save.nLevel];
            if (level.Title[0] && !Bstrcasecmp(level.Filename, save.zLevelName))
                map = level.Title;
        }
    }
    for (const char *p = map; *p; ++p)
        if (*p == '/' || *p == '\\')
            map = p + 1;

    int const skill = restoreGameDifficulty[slot];
    const char *difficulty = unsigned(skill) < 5 ? zDiffStrings[skill] : "CUSTOM";
    char line[96];
    for (int n = min(60, (int)Bstrlen(map)); ; --n)
    {
        Bsnprintf(line, sizeof(line), "%.*s%s / %s", n, map, map[n] ? "..." : "", difficulty);
        int width;
        gMenuTextMgr.GetFontInfo(font, line, &width, nullptr);
        if (width <= 304 || n == 0)
            break;
    }
    DrawSaveLine(line, font, 185);
}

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
    saveInfo[slot] = {};
    int const id = slot == kExtendedSaveSlot ? kExtendedSaveSlot + extendedSaveId : slot;
    if (id == lastManual) lastManual = -1;
    if (id == lastLoad) lastLoad = -1;
    ++saveRevision;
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
        if (event.at0 == kMenuEventEnter || event.at0 == kMenuEventSpace || (event.at0 == kMenuEventKey && event.at2 == sc_Y))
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
        if (event.at0 == kMenuEventEnter || event.at0 == kMenuEventSpace || (event.at0 == kMenuEventKey && event.at2 == sc_Y))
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
        viewSetMessage(saveInfo[slot].problem);
        return false;
    }
    if (state == SaveState::Empty || (prompt.confirmed && prompt.target == item))
        return true;
    prompt.target = item;
    prompt.Ask("Overwrite", slot);
    return false;
}

// The original slots stay resident for quickload and NotBlood's automatic
// restores. All additional manual saves share one preview and header buffer.
void SelectExtendedSave(int id)
{
    extendedSaveId = id;
    if (gSaveGamePic[kExtendedSaveSlot])
        Resource::Free(gSaveGamePic[kExtendedSaveSlot]);
    gSaveGamePic[kExtendedSaveSlot] = nullptr;
    previewSlot = -1;
    gSaveGameOptions[kExtendedSaveSlot] = {};
    strRestoreGameStrings[kExtendedSaveSlot][0] = 0;
    InspectSave(kExtendedSaveSlot, true);
}

namespace
{
struct SaveRow
{
    int slot, file;
    char name[16];
    bool incompatible;

    int id() const { return slot == kExtendedSaveSlot ? slot + file : slot; }
};

struct SaveList
{
    // The 206-pixel framed preview is drawn at half scale around y=110.
    // Distribute the rows over its height, allowing for the font's 7 pixels.
    static constexpr int visible = 11, left = 199, top = 58;
    static int lineY(int row) { return top + (row * 96 + 5) / (visible - 1); }
    std::vector<SaveRow> rows;
    int cursor = 0, first = 0;
    unsigned revision = 0;

    bool newEntry(const CGameMenuItemZEditBitmap &item) const { return item.at35 && cursor == 0; }

    void select(CGameMenuItemZEditBitmap &item, int index)
    {
        cursor = clamp(index, 0, max(0, int(rows.size()) - 1));
        first = clamp(first, max(0, cursor - visible + 1), min(cursor, max(0, int(rows.size()) - visible)));
        item.at2c->at24 = -1;
        if (rows.empty()) return;
        auto const &row = rows[cursor];
        if (row.slot == kExtendedSaveSlot)
            SelectExtendedSave(row.file);
        item.at28 = row.slot;
        item.at20 = strRestoreGameStrings[row.slot];
    }

    void refresh(CGameMenuItemZEditBitmap &item, bool opening = false)
    {
        revision = saveRevision;
        rows.clear();
        LoadSavedInfo();
        // Reserve a single creation row, then list occupied slots only.
        if (item.at35) rows.push_back({ -1, 0, "New Save Game", false });
        auto append = [&](int slot, int file) {
            bool const invalid = saveInfo[slot].problem != nullptr;
            auto const &save = gSaveGameOptions[slot];
            if (!invalid && !save.zLevelName[0]) return;
            SaveRow row = { slot, file, {}, invalid };
            const char *label = strRestoreGameStrings[slot];
            if (invalid) label = "<Incompatible>";
            else if (!*label) label = save.zLevelName;
            Bstrncpyz(row.name, label, sizeof(row.name));
            rows.push_back(row);
        };
        if (!item.at35)
            for (int slot = kQuickSaveSlot; slot < kExtendedSaveSlot; ++slot)
                append(slot, 0);
        int freeSlot = -1;
        for (int slot = 0; slot < kQuickSaveSlot; ++slot)
        {
            if (freeSlot < 0 && !saveInfo[slot].problem && !gSaveGameOptions[slot].zLevelName[0])
                freeSlot = slot;
            append(slot, 0);
        }

        std::vector<int> ids;
        if (auto *dir = Bopendir(g_saveDir[0] ? g_saveDir : "."))
        {
            while (auto *entry = Breaddir(dir))
            {
                if (Bstrncmp(entry->name, "manual", 6)) continue;
                char *end;
                long const id = strtol(entry->name + 6, &end, 10);
                if (id <= 0 || id >= INT_MAX - kExtendedSaveSlot || Bstrcmp(end, ".sav")) continue;
                char canonical[32];
                Bsnprintf(canonical, sizeof(canonical), "manual%04ld.sav", id);
                if (!Bstrcmp(canonical, entry->name)) ids.push_back(int(id));
            }
            Bclosedir(dir);
        }
        std::sort(ids.begin(), ids.end());
        int freeId = 1;
        for (int id : ids)
        {
            if (id == freeId) ++freeId;
            extendedSaveId = id;
            gSaveGameOptions[kExtendedSaveSlot] = {};
            InspectSave(kExtendedSaveSlot, true, false);
            append(kExtendedSaveSlot, id);
        }
        if (item.at35)
        {
            rows[0].slot = freeSlot >= 0 ? freeSlot : kExtendedSaveSlot;
            rows[0].file = freeId;
        }
        int const remembered = item.at35 ? lastManual : lastLoad;
        if (opening && remembered >= 0)
            for (int i = item.at35 ? 1 : 0; i < int(rows.size()); ++i)
                if (rows[i].id() == remembered) cursor = i;
        select(item, cursor);
    }
};

SaveList &listFor(const CGameMenuItemZEditBitmap &item)
{
    static SaveList save, load;
    return item.at35 ? save : load;
}
}

bool NavigateSaveList(CGameMenuItemZEditBitmap &item, CGameMenuEvent &event)
{
    auto &list = listFor(item);
    if (event.at0 == kMenuEventInit || list.revision != saveRevision)
        list.refresh(item, event.at0 == kMenuEventInit);
    int const count = int(list.rows.size());
    if (event.at0 == kMenuEventEscape) return false;
    if (!count) return true;
    int next = list.cursor;
    switch (event.at0)
    {
    case kMenuEventUp: next = (next + count - 1) % count; break;
    case kMenuEventDown: next = (next + 1) % count; break;
    case kMenuEventTop: next = event.at2 == sc_Home ? 0 : next - SaveList::visible; break;
    case kMenuEventBottom: next = event.at2 == sc_End ? count - 1 : next + SaveList::visible; break;
    case kMenuEventDelete: return list.newEntry(item) || list.rows[next].incompatible;
    case kMenuEventEnter:
        if (list.rows[next].incompatible) return true;
        if (item.at35 && item.at28 >= kQuickSaveSlot && item.at28 != kExtendedSaveSlot) return true;
        return false;
    default: return true;
    }
    list.select(item, next);
    return true;
}

void DrawSaveList(CGameMenuItemZEditBitmap &item)
{
    auto &list = listFor(item);
    if (list.revision != saveRevision) list.refresh(item);
    int const count = int(list.rows.size());
    int const x = SaveList::left, y = SaveList::top;
    int const font = item.m_nFont;
    if (!count)
    {
        gMenuTextMgr.DrawText("No saved games", font, x, y, 24, 0, true);
        return;
    }

    auto &mgr = gGameMenuMgr;
    int const end = min(count, list.first + SaveList::visible);
    if (!item.bScan && MOUSEACTIVECONDITION)
    {
        auto hit = [&](const vec2_t &pos) {
            int const py = pos.y >> 16;
            if ((pos.x >> 16) < x - 4 || (pos.x >> 16) > 311 || py < y) return -1;
            for (int i = list.first; i < end; ++i)
                if (py < SaveList::lineY(i - list.first + 1)) return i;
            return -1;
        };
        int const row = hit(mgr.m_mousepos);
        bool const click = !mgr.m_mousecaught && g_mouseClickState == MOUSE_RELEASED && hit(mgr.m_mousedownpos) == row;
        if (row >= 0 && (click || hit(mgr.m_prevmousepos) != row))
        {
            if (row != list.cursor) list.select(item, row);
            if (click)
            {
                mgr.m_mousecaught = 1;
                CGameMenuEvent enter = { kMenuEventEnter, 0 };
                item.Event(enter);
                return;
            }
        }
    }
    if (!list.newEntry(item))
    {
        DrawSaveDescription(item.at28, font);
        item.at2c->at24 = list.rows[list.cursor].incompatible ? -1 : GetSavePreviewTile(item.at28);
    }
    for (int i = list.first; i < end; ++i)
    {
        auto const &row = list.rows[i];
        int const line = SaveList::lineY(i - list.first);
        bool const active = i == list.cursor;
        bool const editing = active && item.bScan;
        int const shade = active ? -((int)totalclock & 31) : row.incompatible ? 48 : 24;
        const char *name = editing ? item.at20 : row.name;
        gMenuTextMgr.DrawText(name, font, x, line, editing ? -128 : shade, 0, true);
        if (editing && (int(totalclock) & 32))
        {
            int width;
            gMenuTextMgr.GetFontInfo(font, name, &width, nullptr);
            gMenuTextMgr.DrawText("_", font, x + width, line, shade, 0, true);
        }
    }
}
