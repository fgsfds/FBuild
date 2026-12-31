#pragma once

#include "control.h"
#include "menu_confirm.h"

// Keep aliases and compound console commands intact. Only a single, known
// game function can be moved by the two-column editor.
template<size_t N, typename Name, typename Map>
bool MenuEditKey(uint8_t (&keys)[N][2], int action, int column, int key, int console, Name name, Map map)
{
    if (unsigned(action) >= N || unsigned(column) >= 2 || action == console)
        return false;
    auto simple = [&](int code, int owner) {
        if (!code || code == 255 || !CONTROL_KeyIsBound(code)) return true;
        if (owner < 0) return false;
        char command[128];
        Bsnprintf(command, sizeof(command), "gamefunc_%s", name(owner));
        return !Bstrcasecmp(command, CONTROL_KeyBinds[code].cmdstr);
    };
    auto assign = [&](int index, int slot, int code) {
        auto &pair = keys[index];
        int const old = pair[slot];
        pair[slot] = code;
        // CONFIG_MapKey rebuilds every supplied scancode from the table.
        // Leave the untouched column alone, including any custom alias.
        map(index, code, old, 0, 0);
    };
    if (!simple(keys[action][column], action)) return false;
    if (key)
    {
        if (key < 0 || key >= MAXBOUNDKEYS || key == 255 || key == sc_Escape ||
            key == sc_Pause || key == sc_F12 || !*KB_ScanCodeToString(key)) return false;
        if (key == keys[action][column]) return true;
        int owner = -1, slot = 0;
        for (unsigned i = 0; i < N; ++i)
            for (int j = 0; j < 2; ++j)
                if (keys[i][j] == key)
                {
                    if (owner >= 0 || int(i) == console) return false;
                    owner = i;
                    slot = j;
                }
        if (!simple(key, owner)) return false;
        if (owner >= 0)
        {
            char question[96];
            Bsnprintf(question, sizeof(question), "Move %s from %.28s?", KB_ScanCodeToString(key), name(owner));
            for (char *p = question; *p; ++p) if (*p == '_') *p = ' ';
            if (!menuConfirmChange(question)) return false;
            assign(owner, slot, 255);
        }
    }
    assign(action, column, key ? key : 255);
    return true;
}
