#pragma once

#include "compat.h"
#include <time.h>

// Native DOS saves do not necessarily store a timestamp. Use the local
// modification time and keep the formatted value off the per-frame I/O path.
struct SaveMetadata
{
    char modified[24] = {};
    const char *problem = nullptr;

    void readTime(const char *path)
    {
        modified[0] = 0;
        struct Bstat info;
        if (Bstat(path, &info) != 0) return;
        time_t t = info.st_mtime;
        if (auto local = localtime(&t))
            strftime(modified, sizeof(modified), "%Y-%m-%d %H:%M", local);
    }
};
