// Private observer hooks for ordinary single-player input comparisons.
// No recording or playback flag is set. Use the same input queue and update
// functions as an ordinary game, with one deterministic clock step per tick.
#ifdef OBS_BLOOD
void AuditBloodGame()
{
    using namespace Audit;
    int const pref = number("CC_VANILLA_PREF");
    checkRules(pref != 0, pref);
#ifdef OBS_NOTBLOOD
    if (gDemo.bPlaying || gDemo.bRecording || numplayers != 1)
#else
    if (gDemo.at1 || gDemo.at0 || numplayers != 1)
#endif
        exit(171);
    gGameOptions = {};
    loadBloodLevel();
    gGameOptions.uGameFlags &= ~kGameFlagContinuing;
#ifdef OBS_NOTBLOOD
    playerSetSkill(gGameOptions.nDifficulty);
#else
    gSkill = gGameOptions.nDifficulty;
#endif
    gNetPlayers = 1;
    connecthead = myconnectindex = 0;
    connectpoint2[0] = -1;
    memset(gNetFifoHead, 0, sizeof(gNetFifoHead));
    gNetFifoTail = 0;
    gGameMenuMgr.Deactivate();
    for (int i = 0; i < kMaxPlayers; i++)
        playerInit(i, 0);
    int const count = number("CC_TICKS");
    start("commands.bin", gGameOptions.nLevel, count, 1, gGameOptions.uGameFlags, gGameOptions.nEpisode);
    StartLevel(&gGameOptions);
    ready2send = 0;
    FILE *in = fopen("commands.bin", "rb");
    if (!in || count < 1) exit(172);
#ifdef OBS_NOTBLOOD
    fprintf(events, "settings %d %d %d %d %d %d\n", gGameOptions.nWeaponsVer,
            gGameOptions.nEnemyBehavior, gGameOptions.nProjectileBehavior, gGameOptions.nPlayerSpeed,
            gGameOptions.bQuadDamagePowerup, gWeaponFastSwitch);
#endif
    for (int i = 0; i < count; ++i)
    {
        int32_t fields[9];
        if (fread(fields, sizeof(fields), 1, in) != 1) exit(173);
        GINPUT &cmd = gFifoInput[gNetFifoHead[0]++ & 255][0];
        cmd = bloodCommand(fields);
        GINPUT const queued = cmd;
        // Sample at the original DOS breakpoint for comparisons with a DEM.
        if (pref) bloodInput(i+1, count, queued);
        int const previous = gFrame;
        ProcessFrame();
        if (gFrame != previous + 1 || gNetFifoTail != i + 1) exit(174);
        checkRules(pref != 0, pref);
        totalclock += 4;
        if (!pref) bloodInput(i+1, count, queued);
    }
    exit(175); // The last sample must have closed the trace.
}
#elif defined(OBS_PS)
static void AuditPowerGame()
{
    using namespace Audit;
    int const pref = number("CC_VANILLA_PREF");
    checkRules(pref != 0, pref);
    if (IsDemoActive() || nNetPlayerCount) exit(171);
    int const count = number("CC_TICKS");
    FILE *in = fopen("commands.bin", "rb");
    if (!in || count < 1) exit(172);
    start("commands.bin", levelnum, count, 1, 0, 0);
    for (int packet = 0; packet < count; ++packet)
    {
        int32_t c[10];
        if (fread(c, sizeof(c), 1, in) != 1 || c[0] < 0 || c[0] > 7) exit(173);
        // A zero-step poll accumulates turns but cannot use an item or fire.
        nPlayerDAng += c[1];
        moveframes = c[0];
        if (moveframes)
        {
            lPlayerXVel = c[2];
            lPlayerYVel = c[3];
            lLocalButtons = c[4];
            lLocalCodes = 0;
            besttarget = c[5];
            // SetLocalInput samples a controller horizon. After death the
            // simulation owns the camera tilt and advances it each tick.
            if (PlayerList[nLocalPlayer].nHealth > 0)
                nVertPan[nLocalPlayer] = c[6];
            auto &input = sPlayerInput[nLocalPlayer];
            input.nItem = c[7];
            input.h = c[8];
            input.i = c[9];
            SetLocalInput();
        }
        powerPacket();
        bInMove = kTrue;
        while (moveframes > 0)
        {
            if (levelnew >= 0) exit(174);
            int const previous = totalmoves;
            GameMove();
            if (totalmoves != previous + 1) exit(175);
            powerTick();
            totalclock += 4;
        }
        bInMove = kFalse;
    }
    fclose(in);
    checkRules(pref != 0, pref);
    finish("live");
}
#endif
