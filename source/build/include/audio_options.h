#pragma once

#include "compat.h"

// Persist the SDL device name, never its enumeration index. The latter can
// change as devices are plugged in or removed.
struct AudioOptions
{
    char output[256] = {};
    int muteUnfocused = 0;
    char names[32][256] = {};
    char captions[32][24] = {};
    const char *labels[32] = { "DEFAULT" };
    int count = 1, index = 0;

    void refresh();
    bool changed() const { return Bstrcmp(output, names[index]) != 0; }
    void select(int choice)
    {
        if (unsigned(choice) >= unsigned(count)) return;
        index = choice;
        Bstrncpyz(output, names[index], sizeof(output));
    }
};

extern AudioOptions audioOptions;
bool audioOutputMuted();
