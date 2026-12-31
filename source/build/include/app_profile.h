#pragma once

#include "compat.h"

#define FBUILD_PROFILE_HELP \
    "-portable\tUse the executable directory for the profile\n" \
    "-screenshotdir <dir>\tOverride the screenshot directory\n" \
    "-profile <dir>\tSet the profile root\n" \
    "-configdir <dir>\tSet the configuration directory\n" \
    "-logdir <dir>\tSet the log directory\n" \
    "-cfg <file>\tUse a custom configuration file\n"

// Command-line strings live for the duration of the application. Resolve all
// overrides before the port registers search paths or changes directories.
struct AppProfile
{
    const char *rootArg = nullptr;
    const char *configDirArg = nullptr;
    const char *logDirArg = nullptr;
    const char *configArg = nullptr;

    const char *shotDirArg = nullptr;
    bool portable = false;
    char saves[BMAX_PATH] = {};
    char groupCache[BMAX_PATH] = {};
    char configs[BMAX_PATH] = {};
    char root[BMAX_PATH] = {};
    char settings[BMAX_PATH] = {};
    char log[BMAX_PATH] = {};
    char sharedScript[BMAX_PATH] = {};
    char portScript[BMAX_PATH] = {};

    const char **option(const char *name);
    bool init(const char *port, char (&config)[BMAX_PATH]);
    bool campaign(const char *game, const char *custom = nullptr) const;
    void runAutoexec() const;
};

extern AppProfile g_appProfile;
