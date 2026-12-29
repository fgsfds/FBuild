#pragma once

#include "compat.h"
#include "vfs.h"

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

// The map loader uses virtual names (often with a leading slash). Register
// the containing directory for explicit filesystem maps and their sidecars.
static inline bool UserMapPath(char *out, size_t size, const char *map, bool virtualRoot)
{
    if (!map || !*map)
        return false;

    char path[BMAX_PATH];
    if ((unsigned)Bsnprintf(path, sizeof(path), "%s%s", map, PathExtension(map) ? "" : ".map") >= sizeof(path))
        return false;

    for (char *p = path; *p; ++p)
        if (*p == '\\')
            *p = '/';

    const char *name = path;
    if (buildvfs_is_absolute(path) && buildvfs_resolve_path(path))
    {
        char *base = Bstrrchr(path, '/') + 1;
        char directory[BMAX_PATH];
        Bmemcpy(directory, path, base - path);
        directory[base - path] = 0;
        if (addsearchpath(directory) != 0)
            return false;
        name = base;
    }

    if ((unsigned)Bsnprintf(out, size, "%s%s", virtualRoot ? "/" : "", name) >= size)
        return false;
    Bcorrectfilename(out, 0);
    return true;
}
