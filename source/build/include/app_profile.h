#pragma once

#include "compat.h"

struct LaunchOption
{
    const char *name;
    const char *arguments;
    const char *description;
};

// -1 continues startup. Help and invalid options exit before opening any windows.
int CheckLaunchArguments(const char *port, int argc, char const *const *argv, LaunchOption const *extra);

// Command-line strings live for the duration of the application. Resolve all
// overrides before the port registers search paths or changes directories.
struct AppProfile
{
    const char *rootArg = nullptr;
    const char *configDirArg = nullptr;
    const char *logDirArg = nullptr;
    const char *configArg = nullptr;

    const char *demoDirArg = nullptr;
    const char *shotDirArg = nullptr;
    const char *record = nullptr;
    const char *playback = nullptr;
    bool explicitGame = false;
    char rememberedGroup[BMAX_PATH] = {};
    bool listGames = false;
    bool diagnostics = false;
    void printDiscovery(int depth) const;
    void printGame(const char *title, const char *filename, bool selected) const;
    bool safe = false;
    bool writable = false;
    bool portable = false;
    bool dosRecording = false;
    char demos[BMAX_PATH] = {};
    char saves[BMAX_PATH] = {};
    char groupCache[BMAX_PATH] = {};
    char configs[BMAX_PATH] = {};
    char root[BMAX_PATH] = {};
    char settings[BMAX_PATH] = {};
    char log[BMAX_PATH] = {};
    char sharedScript[BMAX_PATH] = {};
    char portScript[BMAX_PATH] = {};

    const char **option(const char *name);
    bool init(const char *port, const char *dosExt, char (&config)[BMAX_PATH]);
    bool campaign(const char *game, const char *custom = nullptr) const;
    FILE *createDemo(const char *name) const;
    int32_t openDemo(const char *name) const;
    void runAutoexec() const;
};

extern AppProfile g_appProfile;
