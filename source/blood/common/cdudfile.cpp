//-------------------------------------------------------------------------
/*
Copyright (C) 2010-2019 EDuke32 developers and contributors
Copyright (C) 2019 Nuke.YKT
Copyright (C) NoOne

*********************************************************************
NoOne: Custom Dude system. Includes compatibility with older versions
For full documentation visit: http://cruo.bloodgame.ru/xxsystem/cdud/v2/
*********************************************************************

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

#ifdef NOONE_EXTENSIONS
#include "aicdud.h"
#include "nnextcdud.h"
#include "blood.h"
#include "globals.h"

char CUSTOMDUDE_SETUP::DescriptLoad(int nID)
{
    static char tmp[BMAX_PATH]; unsigned char* pRawIni = NULL;
    const char* fname = kCdudeFileNamePrefix;
    const char* fext = kCdudeFileExt;
    static IDLIST ignore(true);

    if (rngok(nID, 0, 10000) && !ignore.Exists(nID))
    {
        Bsprintf(tmp, "%s%d", fname, nID);
#ifdef NNEXTS_USE_RES_SYS
        if ((hIni = nnExtResFileSearch(&gSysRes, tmp, fext)) == NULL) // name not found
            hIni = gSysRes.Lookup(nID, fext); // try by ID

        if (hIni && (pRawIni = (unsigned char*)gSysRes.Load(hIni)) != NULL)
        {
            pIni = new IniFile((unsigned char*)pRawIni, gSysRes.Size(hIni));
            return true;
        }
#else
        BDIR* pDir; Bdirent* pEntry; static DICTNODE node;
        static char path[BMAX_PATH], type[16];
        char dir[BMAX_PATH] = {}, *p;

        Bmemset(&node, 0, sizeof(node));

        // Loose definitions live alongside the selected campaign. An
        // explicit mod directory continues to take priority.
        if (buildvfs_has_moddir())
        {
            if ((unsigned)Bsnprintf(dir, sizeof(dir), "%s/", g_modDir) >= sizeof(dir))
                return false;
        }
        else if (buildvfs_is_absolute(BloodIniFile))
        {
            size_t const length = loguru::filename(BloodIniFile) - BloodIniFile;
            Bmemcpy(dir, BloodIniFile, length);
        }
        else
            Bstrcpy(dir, "./");
        if ((unsigned)Bsnprintf(path, sizeof(path), "%s%s.%s", dir, tmp, fext) >= sizeof(path))
            return false;
        Bstrcpy(type, fext);

        node.type = (char*)type;
        node.name = (char*)tmp;

        // Search "CDUDNNNN.CDU"
        if (buildvfs_resolve_path(path))
        {
            node.flags |= DICT_EXTERNAL;
            node.path = path;
            hIni = &node;

            pIni = new IniFile(path, INI_DEFAULT | INI_LOCAL);
            return true;
        }

        // Search "CDU" file type with ID NNNN or with name "CDUDNNNN"
        if ((hIni = gSysRes.Lookup(nID, fext)) != NULL || (hIni = gSysRes.Lookup(tmp, fext)) != NULL)
        {
            if ((pRawIni = (unsigned char*)gSysRes.Load(hIni)) != NULL)
            {
                pIni = new IniFile(pRawIni, gSysRes.Size(hIni));
                return true;
            }
        }

        // Search "CDUDNNNN_SOMETEXT.CDU"
        if ((pDir = Bopendir(dir)) != NULL)
        {
            while ((pEntry = Breaddir(pDir)) != NULL)
            {
                if ((p = Bstrrchr(pEntry->name, '.')) == NULL)                       continue;
                else if (Bstrcasecmp(fext, p+1) != 0)                                continue;
                else if ((p = Bstrchr(pEntry->name, '_')) == NULL)                   continue;
                else if (p-pEntry->name != (bssize_t)Bstrlen(tmp) || Bstrncasecmp(pEntry->name, tmp, p-pEntry->name))
                    continue;

                if ((unsigned)Bsnprintf(path, sizeof(path), "%s%s", dir, pEntry->name) >= sizeof(path))
                    continue;

                node.flags |= DICT_EXTERNAL;
                node.path = path;
                hIni = &node;

                pIni = new IniFile(path, INI_DEFAULT | INI_LOCAL);
                Bclosedir(pDir);
                return true;
            }

            Bclosedir(pDir);
        }
#endif

        ignore.Add(nID);
    }

    return false;
}
#endif
