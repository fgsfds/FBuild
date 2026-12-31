#pragma once

#include "control.h"
#include "menu_confirm.h"

// Called only for interactive edits. Preserve imported layouts during startup.
// Resolve conflicts before changing either the live mapping or its saved copy.
static inline bool MenuAssignButton(int32_t (*bindings)[2], int button, int tap, int action, bool mouse)
{
    int const count = mouse ? MAXMOUSEBUTTONS : MAXJOYBUTTONS;
    if (unsigned(button) >= unsigned(count) || unsigned(tap) >= 2) return false;
    bool const custom = mouse && CONTROL_KeyIsBound(MAXBOUNDKEYS + button);
    if (!custom && bindings[button][tap] == action) return true;

    bool duplicate = false;
    if (action >= 0)
        for (int i = 0; i < count; ++i)
            for (int t = 0; t < 2; ++t)
                duplicate |= (i != button || t != tap) && bindings[i][t] == action;
    if (custom && !menuConfirmChange("Replace custom mouse command?")) return false;
    if (duplicate && !menuConfirmChange("Move action from other button?")) return false;

    auto const device = mouse ? controldevice_mouse : controldevice_joystick;
    if (custom) CONTROL_FreeMouseBind(button);
    if (duplicate)
        for (int i = 0; i < count; ++i)
            for (int t = 0; t < 2; ++t)
                if (bindings[i][t] == action)
                {
                    bindings[i][t] = -1;
                    CONTROL_MapButton(-1, i, t, device);
                }
    bindings[button][tap] = action;
    CONTROL_MapButton(action, button, tap, device);
    return true;
}

static inline bool MenuAssignAxis(int32_t (*bindings)[2], int axis, int direction, int action)
{
    if (unsigned(axis) >= MAXJOYAXES || unsigned(direction) >= 2) return false;
    int const other = direction ^ 1;
    if (action >= 0 && bindings[axis][other] == action)
    {
        if (!menuConfirmChange("Move action from opposite direction?")) return false;
        bindings[axis][other] = -1;
        CONTROL_MapDigitalAxis(axis, -1, other);
    }
    bindings[axis][direction] = action;
    CONTROL_MapDigitalAxis(axis, action, direction);
    return true;
}
