#pragma once

// Opt-in pages have a fixed title, a block of rows and a trailing background QAV.
// Leave the header and footer in place, including when a renderer hides a row.
inline void CenterMenuRows(CGameMenu &menu)
{
    // Evaluate visibility once, before measuring the block.
    for (int i = 0; i < menu.m_nItems; ++i)
        if (menu.pItemList[i]->pPreDrawCallback)
            menu.pItemList[i]->pPreDrawCallback(menu.pItemList[i]);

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
    menu.pItemList[i]->m_nY = 112 - rows * 5 + row * 10;
    return false;
}

inline void DrawBindingHint(const char *text)
{
    int width;
    gMenuTextMgr.GetFontInfo(3, text, &width, nullptr);
    viewDrawText(3, text, 160 - width / 2, 185, 0, 8, 0, true);
}
