#pragma once

#include <initializer_list>

// Use the large Blood lettering in two columns without changing the
// native sizes of single-column links, text entry or Player Setup.
constexpr int kMenuAccentPalette = 8;
constexpr int kOptionFont = 5;
constexpr int kOptionRows = 10;

inline void SetupOptionRows(CGameMenu &menu)
{
    menu.centerRows = true;
    for (int i = 1; i < menu.m_nItems; ++i)
    {
        auto &item = *menu.pItemList[i];
        if (item.m_nFont != 3 || item.m_nWidth != 180) continue;
        item.m_nFont = kOptionFont;
        item.m_nX = 16;
        item.m_nWidth = 288;
    }
}

// Keep focus order and drawing order together. The title is already installed.
inline void AddOptionRows(CGameMenu &menu, std::initializer_list<CGameMenuItem *> rows, int spacing = 12)
{
    int y = 60;
    for (auto *item : rows)
    {
        item->m_nY = y;
        menu.Add(item, y == 60);
        y += spacing;
    }
    SetupOptionRows(menu);
}

// Submenus own their title and link. Each setting belongs to just one menu.
struct OptionsPage
{
    CGameMenu menu;
    CGameMenuItemTitle title;
    CGameMenuItemChain link;

    OptionsPage(const char *name, CGameMenuItem &background, std::initializer_list<CGameMenuItem *> rows,
                int spacing = 12, bool large = false)
        : title(name, 1, 160, 20, 2038),
          link(name, large ? 1 : 3, large ? 0 : 66, 60, large ? 320 : 180, large, &menu, -1, nullptr, 0)
    {
        menu.Add(&title, false);
        AddOptionRows(menu, rows, spacing);
        menu.Add(&background, false);
    }
};
