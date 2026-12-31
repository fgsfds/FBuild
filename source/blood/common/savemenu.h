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
#pragma once

#include "vfs.h"
#include "save_metadata.h"

extern SaveMetadata saveInfo[];
void DrawSaveDescription(int slot, int font);

bool GetSavePath(char (&path)[BMAX_PATH], int slot);
void CaptureSavePreview(int slot);
void ReadSavePreview(buildvfs_kfd file, int slot);
void WriteSavePreview(FILE *file, int slot);
int GetSavePreviewTile(int slot);
void FreeSavePreviews();

void ConfirmDeleteSave(int slot);
void OnSaveDeleted(int slot);

class CGameMenuItemZEditBitmap;
enum class SaveState { Empty, Compatible, Incompatible };
SaveState InspectSave(int slot, bool populate = false, bool preview = true);
bool BeginSaveEdit(CGameMenuItemZEditBitmap *item, int slot);


struct CGameMenuEvent;
extern int extendedSaveId;
void SelectExtendedSave(int id);
void RememberSave(int slot);
void DrawSaveList(CGameMenuItemZEditBitmap &item);
bool NavigateSaveList(CGameMenuItemZEditBitmap &item, CGameMenuEvent &event);
void DefaultSaveName(char *name, int size);
