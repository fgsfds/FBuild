#pragma once

#include "baselayer.h"

// Scoped to startup only. Keep presses queued through fades, animation
// cleanup and input flushes. A held key must not skip subsequent stages.
class IntroInput
{
    decltype(keypresscallback) oldKey = keypresscallback;
    decltype(g_mouseCallback) oldMouse = g_mouseCallback;
    bool held[NUMKEYS] = {};
    unsigned pending = 0;
    int32_t buttons = 0;

    static IntroInput *&current()
    {
        static IntroInput *instance = nullptr;
        return instance;
    }

    static void key(int32_t code, int32_t down)
    {
        if (unsigned(code) >= NUMKEYS)
            return;
        auto &input = *current();
        if (down && !input.held[code])
            ++input.pending;
        input.held[code] = down != 0;
    }

    static void mouse(int32_t button, int32_t down)
    {
        if (down && button >= 1 && button <= 3)
            ++current()->pending;
    }

public:
    IntroInput()
    {
        current() = this;
        joyReadButtons(&buttons);
        keySetCallback(key);
        mouseSetCallback(mouse);
    }
    IntroInput(IntroInput const &) = delete;
    IntroInput &operator=(IntroInput const &) = delete;
    ~IntroInput()
    {
        keySetCallback(oldKey);
        mouseSetCallback(oldMouse);
        current() = nullptr;
    }

    static bool active() { return current() != nullptr; }

    static bool requested()
    {
        auto *input = current();
        if (!input)
            return false;
        int32_t now = 0;
        joyReadButtons(&now);
        for (uint32_t pressed = now & ~input->buttons; pressed; pressed &= pressed - 1)
            ++input->pending;
        input->buttons = now;
        return quitevent || input->pending;
    }

    void finish()
    {
        if (pending)
            --pending;
    }
};
