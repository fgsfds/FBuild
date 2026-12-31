#pragma once

#include "config.h"
#include "gamemenu.h"

// The two Blood ports use the same prompt in the classic and modern menus.
class ControlResetPrompt : public CGameMenuItemYesNoQuit
{
    void (*const reset)();
    CGameMenu menu;
    CGameMenuItemTitle title;
    CGameMenuItemText question;

public:
    ControlResetPrompt(const char *heading, const char *message, void (*action)())
        : CGameMenuItemYesNoQuit("[Y/N]", 0, 20, 110, 280, 1, 0), reset(action),
          title(heading, 1, 160, 20, 2038),
          question(message, 0, 160, 100, 1)
    {
        extern CGameMenuItemQAV itemBloodQAV;
        menu.Add(&title, false);
        menu.Add(&question, false);
        menu.Add(this, true);
        menu.Add(&itemBloodQAV, false);
    }

    bool Event(CGameMenuEvent &event) override
    {
        if (event.at0 == kMenuEventEnter || event.at0 == kMenuEventSpace || (event.at0 == kMenuEventKey && event.at2 == sc_Y))
        {
            reset();
            return true;
        }
        return event.at0 == kMenuEventEscape || (event.at0 == kMenuEventKey && event.at2 == sc_N);
    }

    void Show() { gGameMenuMgr.Push(&menu, -1); }
};

static void ResetKeys(CGameMenuItemChain *)
{
    static ControlResetPrompt prompt("RESET KEYS", "Restore default keys?", [] { CONFIG_SetDefaultKeys(keydefaults); });
    prompt.Show();
}

static void ResetKeysClassic(CGameMenuItemChain *)
{
    static ControlResetPrompt prompt("RESET KEYS", "Restore classic keys?", [] { CONFIG_SetDefaultKeys(oldkeydefaults); });
    prompt.Show();
}
