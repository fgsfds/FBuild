#pragma once

#include "control.h"
#include "joystick.h"

// Use raw menu directions so remapping movement doesn't strand the player.
inline int menuPadPressed()
{
    static int previous;
    int buttons = CONTROL_JoystickEnabled ? JOYSTICK_GetControllerButtons() : 0;
    if (CONTROL_JoystickEnabled && joystick.isGameController && joystick.numAxes >= 2)
    {
        int const x = joystick.pAxis[0], y = joystick.pAxis[1];
        if (abs(x) > abs(y) && abs(x) > 16384)
            buttons |= 1 << (x < 0 ? CONTROLLER_BUTTON_DPAD_LEFT : CONTROLLER_BUTTON_DPAD_RIGHT);
        else if (abs(y) > 16384)
            buttons |= 1 << (y < 0 ? CONTROLLER_BUTTON_DPAD_UP : CONTROLLER_BUTTON_DPAD_DOWN);
    }
    int const pressed = buttons & ~previous;
    previous = buttons;
    return pressed;
}
