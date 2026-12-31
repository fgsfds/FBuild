//-------------------------------------------------------------------------
/*
Copyright (C) 2010-2019 EDuke32 developers and contributors
Copyright (C) 2019 Nuke.YKT

This file is part of NBlood.

NBlood is free software; you can redistribute it and/or
modify it under the terms of the GNU General Public License version 2
as published by the Free Software Foundation.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program; if not, write to the Free Software
Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA  02110-1301, USA.
*/
//-------------------------------------------------------------------------

#include "build.h"
#include "common.h"
#include "blood.h"
#include "misc.h"

char BloodIniFile[BMAX_PATH] = "BLOOD.INI";
char BloodIniPre[BMAX_PATH];
bool bINIOverride = false;
IniFile *BloodINI;

void levelInitINI(const char *pzIni)
{
    bool const local = buildvfs_is_absolute(pzIni);
    int fp = local ? kopen4loadlocal(pzIni) : kopen4loadfrommod(pzIni, 0);
    if (fp < 0)
        ThrowError("Initialization: %s does not exist", pzIni);
    kclose(fp);
    BloodINI = new IniFile(pzIni, local ? (INI_DEFAULT | INI_LOCAL) : INI_DEFAULT);
    Bstrncpyz(BloodIniFile, pzIni, sizeof(BloodIniFile));
    Bstrncpyz(BloodIniPre, pzIni, sizeof(BloodIniPre));
    ChangeExtension(BloodIniPre, "");
}

void levelOverrideINI(const char *pzIni)
{
    if (!*pzIni || Bstrlen(pzIni) >= sizeof(BloodIniFile))
        ThrowError("Invalid -ini path");
    bINIOverride = true;
    Bstrcpy(BloodIniFile, pzIni);
    if (!buildvfs_is_absolute(BloodIniFile) && loguru::filename(pzIni) != pzIni &&
        buildvfs_resolve_path(BloodIniFile))
    {
        // Resolve an explicit relative path before switching profiles.
        char cwd[BMAX_PATH], relative[BMAX_PATH];
        Bstrcpy(relative, BloodIniFile);
        if (!buildvfs_getcwd(cwd, sizeof(cwd)) ||
            (unsigned)Bsnprintf(BloodIniFile, sizeof(BloodIniFile), "%s/%s", cwd, relative) >= sizeof(BloodIniFile))
            ThrowError("Invalid -ini path");
    }
    if (buildvfs_is_absolute(BloodIniFile))
    {
        // Keep the exact file selection and make sibling campaign assets visible.
        buildvfs_resolve_path(BloodIniFile);
        char directory[BMAX_PATH];
        Bstrcpy(directory, BloodIniFile);
        directory[loguru::filename(directory) - directory] = 0;
        G_AddPath(directory);
    }
}

INICHAIN *pINIChain;
INICHAIN const *pINISelected;

static bool IsCampaign(const char *name)
{
    IniFile ini(name);
    return ini.FindSection("Episode1");
}

void ScanBloodINIs(INIDESCRIPTION *descriptions, int count, const char *lastIni)
{
    // Keep the original, zero-padded name. NotBlood saves identify the INI
    // by the CRC of this entire field, including the padding.
    INICHAIN **tail = &pINIChain;
    auto append = [&](const char *name)
    {
        auto *entry = new INICHAIN{};
        Bstrncpyz(entry->zName, name, sizeof(entry->zName));
        for (int i = 0; i < count; ++i)
            if (!Bstrcasecmp(loguru::filename(name), descriptions[i].pzFilename))
            {
                entry->pDescription = &descriptions[i];
                break;
            }

        *tail = entry;
        tail = &entry->pNext;
        return entry;
    };

    INICHAIN *requested = nullptr, *previous = nullptr;
    auto *files = klistpath("/", "*.ini", BUILDVFS_FIND_FILE);
    for (auto *file = files; file; file = file->next)
    {
        if (Bstrlen(file->name) >= BMAX_PATH || !IsCampaign(file->name))
            continue;
        auto *entry = append(file->name);
        if (!Bstrcasecmp(BloodIniFile, entry->zName))
            requested = entry;
        if (lastIni && !Bstrcasecmp(lastIni, entry->zName))
            previous = entry;
    }
    klistfree(files);

    // An explicit path may be outside the search list or inside a group
    // that is opened later. Keep it distinct from a matching basename.
    if (!requested && (bINIOverride || !pINIChain))
        requested = append(BloodIniFile);
    pINISelected = requested ? requested : pINIChain;
    if (!bINIOverride && previous)
        pINISelected = previous;
}
