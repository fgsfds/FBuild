#pragma once

#include "optionsmenu.h"

// Reserve a gutter between the two columns. Measure and draw with the
// same scale so right alignment and mouse bounds match the glyphs.
inline int OptionTextScale(const char *text, int *width, int *height)
{
    int w = 0;
    viewGetFontInfo(1, text, &w, nullptr);
    int const zoom = min(49152, divscale16(140, max(1, w)));
    if (width) *width = mulscale16(w, zoom);
    if (height) *height = 12;
    return zoom;
}

inline void DrawOptionText(const char *text, int x, int y, int shade, int pal)
{
    if (!text || !*text) return;
    auto const &font = gFont[1];
    int const zoom = OptionTextScale(text, nullptr, nullptr);
    int const top = (y << 16) + ((65536 - zoom) * font.ySize / 2) + font.yoff * zoom;
    int pos = x << 16;
    for (; *text; ++text)
    {
        int const tile = font.tile + ((*text - ' ') & 127);
        if (!tilesiz[tile].x || !tilesiz[tile].y) continue;
        rotatesprite_fs(pos + 65536, top + 65536, zoom, 0, tile, 127, pal, 26);
        rotatesprite_fs(pos, top, zoom, 0, tile, shade, pal, 26);
        pos += (tilesiz[tile].x + font.space) * zoom;
    }
}

// Opt-in pages have a fixed title, a block of rows and a trailing background QAV.
// Leave the header and footer in place, including when a renderer hides a row.
inline void CenterMenuRows(CGameMenu &menu)
{
    // Evaluate visibility once, before measuring the block.
    for (int i = 0; i < menu.m_nItems; ++i)
        if (menu.pItemList[i]->pPreDrawCallback)
            menu.pItemList[i]->pPreDrawCallback(menu.pItemList[i]);

    // Compact visible settings rows, including pages with conditional settings.
    int count = 0;
    bool small = true;
    bool options = true;
    for (int i = 1; i < menu.m_nItems - 1; ++i)
    {
        auto const item = menu.pItemList[i];
        if (item->bNoDraw) continue;
        small &= item->m_nFont == 3;
        options &= item->m_nFont == kOptionFont;
        ++count;
    }
    if ((small || options) && count)
    {
        int const spacing = options ? min(18, 144 / count) : min(11, 135 / count);
        int y = 112 - ((count - 1) * spacing + (options ? 12 : 8)) / 2;
        for (int i = 1; i < menu.m_nItems - 1; ++i)
        {
            auto const item = menu.pItemList[i];
            if (item->bNoDraw) continue;
            item->m_nY = y;
            y += spacing;
        }
        return;
    }

    int top = 200, bottom = 0;
    for (int i = 1; i < menu.m_nItems - 1; ++i)
    {
        auto const item = menu.pItemList[i];
        if (item->bNoDraw) continue;
        int height = 0;
        gMenuTextMgr.GetFontInfo(item->m_nFont, nullptr, nullptr, &height);
        top = min(top, item->m_nY);
        bottom = max(bottom, item->m_nY + height);
    }
    if (bottom <= top) return;

    // Center between the lower frame edge (32) and the bottom margin (192).
    int const offset = (32 + 192 - top - bottom) / 2;
    for (int i = 1; i < menu.m_nItems - 1; ++i)
        menu.pItemList[i]->m_nY += offset;
}

// Scroll the selectable rows only. The title and background remain fixed.
inline void ScrollMenuRows(CGameMenu &menu)
{
    int const count = menu.m_nItems - 2;
    int const rows = min(count, menu.visibleRows);
    menu.firstRow = clamp(menu.firstRow, menu.m_nFocus - rows + 1, menu.m_nFocus);
    menu.firstRow = clamp(menu.firstRow, 1, count - rows + 1);
    if (count > rows)
    {
        char position[24];
        Bsnprintf(position, sizeof(position), "%d / %d", menu.m_nFocus, count);
        viewDrawText(3, position, 278, 17, 0, 0, 1, true);
    }
}

inline bool HiddenMenuRow(CGameMenu &menu, int i)
{
    if (!menu.visibleRows || i == 0 || i == menu.m_nItems - 1) return false;
    int const row = i - menu.firstRow;
    if (row < 0 || row >= menu.visibleRows) return true;
    int const rows = min(menu.m_nItems - 2, menu.visibleRows);
    int const step = menu.pItemList[i]->m_nFont == kOptionFont ? 14 : 10;
    menu.pItemList[i]->m_nY = 112 - rows * step / 2 + row * step;
    return false;
}

inline void DrawBindingHint(const char *text)
{
    int width;
    gMenuTextMgr.GetFontInfo(3, text, &width, nullptr);
    viewDrawText(3, text, 160 - width / 2, 185, 0, 8, 0, true);
}
