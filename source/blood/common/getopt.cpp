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
#include <stdlib.h>
#include <string.h>
#include "compat.h"
#include "getopt.h"

int margc;
char const * const *margv;

const char *OptArgv[16];
int OptArgc;
const char *OptFull;

// The shared launch validator has already checked option names and arity.
// Values are separate arguments, including absolute Unix paths.
int GetOptions(SWITCH *switches)
{
    static int index = 1;
    if (index >= margc)
        return kOptEnd;
    OptFull = margv[index++];
    for (auto opt = switches; opt->name; ++opt)
    {
        if (OptFull[0] != '-' || Bstrcasecmp(OptFull + 1, opt->name))
            continue;
        OptArgc = 0;
        while (OptArgc < opt->nArgs && index < margc)
            OptArgv[OptArgc++] = margv[index++];
        return opt->nID;
    }
    return kOptInvalid;
}
