#pragma once

// Blood 1.21 uses the same 22-byte input packets in both ports.
static void WriteGameOptionsLegacy(GAMEOPTIONSLEGACY &gameOptionsLegacy, GAMEOPTIONS &gameOptions)
{
    gameOptionsLegacy.nGameType = gameOptions.nGameType;
    gameOptionsLegacy.nDifficulty = gameOptions.nDifficulty;
    gameOptionsLegacy.nEpisode = gameOptions.nEpisode;
    gameOptionsLegacy.nLevel = gameOptions.nLevel;
    memset(gameOptionsLegacy.zLevelName, '\0', sizeof(gameOptionsLegacy.zLevelName));
    memset(gameOptionsLegacy.zLevelSong, '\0', sizeof(gameOptionsLegacy.zLevelSong));
    Bstrncpyz(gameOptionsLegacy.zLevelName, gameOptions.zLevelName, sizeof(gameOptionsLegacy.zLevelName));
    Bstrncpyz(gameOptionsLegacy.zLevelSong, gameOptions.zLevelSong, sizeof(gameOptionsLegacy.zLevelSong));
    gameOptionsLegacy.nTrackNumber = gameOptions.nTrackNumber;
    memset(gameOptionsLegacy.szSaveGameName, '\0', sizeof(gameOptionsLegacy.szSaveGameName));
    memset(gameOptionsLegacy.szUserGameName, '\0', sizeof(gameOptionsLegacy.szUserGameName));
    gameOptionsLegacy.nSaveGameSlot = gameOptions.nSaveGameSlot;
    gameOptionsLegacy.picEntry = gameOptions.picEntry;
    gameOptionsLegacy.uMapCRC = gameOptions.uMapCRC;
    gameOptionsLegacy.nMonsterSettings = gameOptions.nMonsterSettings;
    gameOptionsLegacy.uGameFlags = gameOptions.uGameFlags;
    gameOptionsLegacy.uNetGameFlags = gameOptions.uNetGameFlags;
    gameOptionsLegacy.nWeaponSettings = gameOptions.nWeaponSettings;
    gameOptionsLegacy.nItemSettings = gameOptions.nItemSettings;
    gameOptionsLegacy.nRespawnSettings = gameOptions.nRespawnSettings;
    gameOptionsLegacy.nTeamSettings = gameOptions.nTeamSettings;
    gameOptionsLegacy.nMonsterRespawnTime = gameOptions.nMonsterRespawnTime;
    gameOptionsLegacy.nWeaponRespawnTime = gameOptions.nWeaponRespawnTime;
    gameOptionsLegacy.nItemRespawnTime = gameOptions.nItemRespawnTime;
    gameOptionsLegacy.nSpecialRespawnTime = gameOptions.nSpecialRespawnTime;
}

static void WriteDosInputs(FILE *hRFile, GINPUT *at1aa, int nCount)
{
    char pBuffer[22*kInputBufferSize] = {};
    BitWriter bitWriter(pBuffer, sizeof(pBuffer));
    for (int i = 0; i < nCount; i++)
    {
        GINPUT *pInput = &at1aa[i];
        bitWriter.writeBit(pInput->syncFlags.buttonChange);
        bitWriter.writeBit(pInput->syncFlags.keyChange);
        bitWriter.writeBit(pInput->syncFlags.useChange);
        bitWriter.writeBit(pInput->syncFlags.weaponChange);
        bitWriter.writeBit(pInput->syncFlags.mlookChange);
        bitWriter.writeBit(pInput->syncFlags.run);
        bitWriter.skipBits(26);
        bitWriter.write(pInput->forward>>8, 8);
        bitWriter.write(fix16_to_int(pInput->q16turn*4), 16);
        bitWriter.write(pInput->strafe>>8, 8);
        bitWriter.writeBit(pInput->buttonFlags.jump);
        bitWriter.writeBit(pInput->buttonFlags.crouch);
        bitWriter.writeBit(pInput->buttonFlags.shoot);
        bitWriter.writeBit(pInput->buttonFlags.shoot2);
        bitWriter.writeBit(pInput->buttonFlags.lookUp);
        bitWriter.writeBit(pInput->buttonFlags.lookDown);
        bitWriter.skipBits(26);
        bitWriter.writeBit(pInput->keyFlags.action);
        //bitWriter.writeBit(pInput->keyFlags.jab); // unused
        bitWriter.skipBits(1);
        bitWriter.writeBit(pInput->keyFlags.prevItem);
        bitWriter.writeBit(pInput->keyFlags.nextItem);
        bitWriter.writeBit(pInput->keyFlags.useItem);
        bitWriter.writeBit(pInput->keyFlags.prevWeapon);
        bitWriter.writeBit(pInput->keyFlags.nextWeapon);
        bitWriter.writeBit(pInput->keyFlags.holsterWeapon);
        bitWriter.writeBit(pInput->keyFlags.lookCenter);
        bitWriter.writeBit(pInput->keyFlags.lookLeft);
        bitWriter.writeBit(pInput->keyFlags.lookRight);
        bitWriter.writeBit(pInput->keyFlags.spin180);
        bitWriter.writeBit(pInput->keyFlags.pause);
        bitWriter.writeBit(pInput->keyFlags.quit);
        bitWriter.writeBit(pInput->keyFlags.restart);
        bitWriter.skipBits(17);
        bitWriter.writeBit(pInput->useFlags.useBeastVision);
        bitWriter.writeBit(pInput->useFlags.useCrystalBall);
        bitWriter.writeBit(pInput->useFlags.useJumpBoots);
        bitWriter.writeBit(pInput->useFlags.useMedKit);
        bitWriter.skipBits(28);
        bitWriter.write(pInput->newWeapon, 8);
        bitWriter.write(fix16_to_int(pInput->q16mlook*4), 8);
    }
    fwrite(pBuffer, 1, 22*nCount, hRFile);
}
