#pragma once

#include "vfs.h"

// An explicit save directory is not a game data search path.
extern char g_saveDir[BMAX_PATH];
bool G_SetSaveDir(char const *dir);
int G_SavePath(char (&path)[BMAX_PATH], char const *name);
buildvfs_kfd G_OpenSave(char const *name);
