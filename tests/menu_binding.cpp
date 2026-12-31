// Standalone test. Compile with -Isource/build/include -Isource/mact/include.
// Replace the input backend with a small in-memory device.
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#define Bsnprintf std::snprintf
#define Bstrcasecmp std::strcmp
enum { sc_Escape = 1, sc_Pause = 69, sc_F12 = 88 };
struct Binding { const char *cmdstr; };
Binding CONTROL_KeyBinds[256];
const char *KB_ScanCodeToString(int) { return "K"; }
#define control_public_h_
enum { MAXMOUSEBUTTONS = 10, MAXJOYBUTTONS = 32, MAXJOYAXES = 9, MAXBOUNDKEYS = 256 };
enum Device { controldevice_mouse, controldevice_joystick };
static int mapped[2][MAXJOYBUTTONS][2], axes[MAXJOYAXES][2];
static bool custom, confirm;
bool menuConfirmChange(const char *) { return confirm; }
bool CONTROL_KeyIsBound(int code) { return code >= 256 ? custom : CONTROL_KeyBinds[code].cmdstr != nullptr; }
void CONTROL_FreeMouseBind(int) { custom = false; }
void CONTROL_MapButton(int value, int button, int tap, Device device) { mapped[device][button][tap] = value; }
void CONTROL_MapDigitalAxis(int axis, int value, int direction) { axes[axis][direction] = value; }
#include "menu_binding.h"
#include "menu_keys.h"

static void checkKeys()
{
    uint8_t keys[][2] = { { 20, 21 }, { 30, 31 }, { 40, 255 } };
    int calls = 0;
    auto edit = [&](int key) {
        return MenuEditKey(keys, 0, 0, key, 2, [](int id) { return id == 1 ? "Jump" : "Fire"; },
                           [&](int, int, int, int, int) { ++calls; });
    };
    CONTROL_KeyBinds[31].cmdstr = "gamefunc_Jump";
    confirm = false;
    assert(!edit(31) && !calls && keys[1][1] == 31);
    confirm = true;
    assert(!edit(sc_Escape) && !edit(sc_F12) && !edit(40));
    CONTROL_KeyBinds[30].cmdstr = "gamefunc_Jump; echo custom";
    assert(!edit(30) && !calls);
    assert(edit(31) && calls == 2 && keys[0][0] == 31 && keys[1][1] == 255);
    assert(keys[0][1] == 21 && keys[1][0] == 30);
    CONTROL_KeyBinds[31].cmdstr = "gamefunc_Fire";
    assert(edit(0) && keys[0][0] == 255 && keys[0][1] == 21);
    assert(!edit(30) && keys[0][0] == 255);
}

int main()
{
    checkKeys();
    for (int mouse = 0; mouse <= 1; ++mouse)
    {
        int32_t buttons[MAXJOYBUTTONS][2] = {};
        int const device = mouse ? controldevice_mouse : controldevice_joystick;
        assert(MenuAssignButton(buttons, 2, 1, 7, mouse));
        confirm = false;
        assert(!MenuAssignButton(buttons, 1, 0, 7, mouse));
        assert(buttons[2][1] == 7 && buttons[1][0] == 0 && mapped[device][2][1] == 7);
        confirm = true;
        assert(MenuAssignButton(buttons, 1, 0, 7, mouse));
        assert(buttons[1][0] == 7 && buttons[2][1] == -1 && mapped[device][2][1] == -1);
        assert(MenuAssignButton(buttons, 1, 0, -1, mouse));
        assert(buttons[1][0] == -1 && mapped[device][1][0] == -1);
        assert(!MenuAssignButton(buttons, -1, 0, 1, mouse));
    }
    int32_t buttons[MAXMOUSEBUTTONS][2] = {};
    custom = true;
    confirm = false;
    assert(!MenuAssignButton(buttons, 0, 0, 2, true) && custom);
    confirm = true;
    assert(MenuAssignButton(buttons, 0, 0, 2, true) && !custom);
    int32_t directions[MAXJOYAXES][2] = {};
    assert(MenuAssignAxis(directions, 0, 0, 3));
    confirm = false;
    assert(!MenuAssignAxis(directions, 0, 1, 3) && axes[0][0] == 3);
    confirm = true;
    assert(MenuAssignAxis(directions, 0, 1, 3) && axes[0][0] == -1 && axes[0][1] == 3);
}
