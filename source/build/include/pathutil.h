#pragma once

#include "compat.h"

// A dot in a parent directory or the leading dot of a hidden file is not an extension.
static inline const char *PathExtension(const char *path)
{
    const char *base = path;
    for (const char *p = path; *p; ++p)
        if (*p == '/' || *p == '\\')
            base = p + 1;
    const char *dot = Bstrrchr(base, '.');
    return dot == base ? nullptr : dot;
}

// Settings live next to a custom config. Keep the historical default filenames.
static inline bool SettingsPath(char (&out)[BMAX_PATH], const char *config, const char *defaultConfig,
                                const char *defaultName, const char *suffix)
{
    if (!Bstrcmp(config, defaultConfig))
        return (unsigned)Bsnprintf(out, sizeof(out), "%s", defaultName) < sizeof(out);

    const char *ext = PathExtension(config);
    int const length = ext ? int(ext - config) : int(Bstrlen(config));
    return (unsigned)Bsnprintf(out, sizeof(out), "%.*s%s", length, config, suffix) < sizeof(out);
}
