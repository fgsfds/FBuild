// Drive ordinary games and the real recording path from the same commands.
// Replay runs in a second process and reads only the file produced by the port.
#ifdef OBS_BLOOD
// The two ports differ in how they pack GINPUT. Ask the real input
// handler which command a shortcut produces for each inventory state.
extern void AuditWeaponButton(bool last);
static void AuditBloodButtons()
{
    auto press = [](bool last, int current, int previous)
    {
        gMe->curWeapon = current;
        gMe->lastWeapon = previous;
        gInput = {};
        AuditWeaponButton(last);
        fprintf(Audit::events, "weapon %d %d %d %d %d\n", last, current, previous,
                int(gInput.newWeapon), int(gInput.keyFlags.lastWeapon));
    };
    for (int current : { kWeaponPitchfork, kWeaponTNT, kWeaponProxyTNT, kWeaponRemoteTNT })
        press(false, current, kWeaponNone);
    press(true, kWeaponTNT, kWeaponPitchfork);
    press(true, kWeaponPitchfork, kWeaponPitchfork);
    press(true, kWeaponPitchfork, kWeaponNone);
    press(true, kWeaponPitchfork, kWeaponTNT); // No dynamite in the initial inventory.
    Audit::finish("buttons");
}

void AuditBloodGame()
{
    using namespace Audit;
    int const pref = number("CC_VANILLA_PREF");
    bool const writer = number("CC_WRITER") != 0;
    bool const vanilla = writer ? !number("CC_ENHANCED") : pref != 0;
    checkRules(vanilla, pref);
#ifdef OBS_NOTBLOOD
    if (gDemo.bPlaying || bool(gDemo.bRecording) != writer || numplayers != 1)
#else
    if (gDemo.at1 || bool(gDemo.at0) != writer || numplayers != 1)
#endif
        exit(171);
    gGameOptions = {};
    loadBloodLevel();
    int const waterStart = number("CC_WATER_START");
    if (waterStart)
    {
        gGameOptions.nEpisode = 3;
        gGameOptions.nLevel = 2;
        strcpy(gGameOptions.zLevelName, "E4M3");
        gGameOptions.nMonsterSettings = 0;
    }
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
    if (waterStart)
    {
        // Drop into the pool opposite wall 2717. Only set the initial pose.
        // The game handles both linked sectors, swimming and the jump.
        auto *s = gMe->pSprite;
        if (numsectors <= 383 || inside(waterStart, 4300, 380) != 1) exit(178);
        changespritesect(s->index, 380);
        s->x = waterStart;
        s->y = 4300;
        s->z = 17000;
        gMe->angold = s->ang = 0;
        gMe->q16ang = 0;
        gMe->posture = kPostureStand;
    }
    if (number("CC_BUTTONS")) AuditBloodButtons();
    FILE *in = fopen("commands.bin", "rb");
    if (!in || count < 1) exit(172);
    for (int i = 0; i < count; ++i)
    {
        int32_t fields[9];
        if (fread(fields, sizeof(fields), 1, in) != 1) exit(173);
        GINPUT &cmd = gFifoInput[gNetFifoHead[0]++ & 255][0];
        cmd = bloodCommand(fields);
        GINPUT const queued = cmd;
        // Sample at the original DOS breakpoint for comparisons with a DEM.
        if (!writer && pref) bloodInput(i+1, count, queued);
        int const previous = gFrame;
        ProcessFrame();
        if (waterStart)
        {
            auto const *s = gMe->pSprite;
            fprintf(events, "water %d %d %d %d %d\n", s->sectnum, s->x, s->z,
                    xvel[s->index], zvel[s->index]);
        }
        if (gFrame != previous + 1 || gNetFifoTail != i + 1) exit(174);
        // Restart after death can finalize a demo inside the last update.
        // The profile must take effect immediately, never one tick earlier.
#ifdef OBS_NOTBLOOD
        bool const closed = writer && !gDemo.bRecording;
#else
        bool const closed = writer && !gDemo.at0;
#endif
        if (closed)
        {
            if (i+1 != count) exit(176);
            fprintf(events, "autoclosed %d\n", i+1);
        }
        checkRules(closed ? pref != 0 : vanilla, pref);
        totalclock += 4;
        if (writer || !pref) bloodInput(i+1, count, queued);
    }
    exit(175); // The last sample must have closed the trace.
}
#elif defined(OBS_PS)
// A controller poll and a simulation tick need not coincide. The recorder
// receives the same fixed-point deltas as ordinary single-player games.
static bool AuditReadPoll()
{
    static FILE *in = fopen("polls.bin", "rb");
    auto &c = Audit::poll;
    if (!in) exit(172);
    size_t const n = fread(c, 1, sizeof(c), in);
    if (!n && feof(in))
    {
        fclose(in);
        return false;
    }
    if (n != sizeof(c) || c[0] < 0 || c[0] > 7) exit(173);
    nPlayerDAng += c[1];
    moveframes = c[0];
    return true;
}

static void AuditSetInput()
{
    auto const &c = Audit::poll;
    lPlayerXVel = c[2];
    lPlayerYVel = c[3];
    // Synthetic high bits request a physical shortcut. Only the numbered
    // weapon returned by the real input code can enter the demo.
    lLocalButtons = c[4] & 65535;
    int const shortcut = c[4] >> 16;
    if (shortcut)
    {
        if (shortcut < 1 || shortcut > 3) exit(176);
        int const buttons[] = { gamefunc_Last_Weapon, gamefunc_Next_Weapon, gamefunc_Previous_Weapon };
        auto const held = CONTROL_ButtonState;
        CONTROL_ButtonState = uint64_t(1) << buttons[shortcut-1];
        GetLocalInput();
        CONTROL_ButtonState = held;
        lLocalButtons |= c[4] & 8191;
    }
    lLocalCodes = 0;
    besttarget = c[5];
    // After death the simulation controls the camera tilt.
    if (PlayerList[nLocalPlayer].nHealth > 0)
        nVertPan[nLocalPlayer] = c[6];
    auto &input = sPlayerInput[nLocalPlayer];
    input.nItem = c[7];
    input.h = c[8];
    input.i = c[9];
}

static void AuditPowerGame()
{
    using namespace Audit;
    int const pref = number("CC_VANILLA_PREF");
    checkRules(pref != 0, pref);
    if (IsDemoActive() || nNetPlayerCount) exit(171);
    int const count = number("CC_TICKS");
    start("polls.bin", levelnum, count, 1, 0, 0);
    while (AuditReadPoll())
    {
        if (moveframes)
        {
            AuditSetInput();
            SetLocalInput();
        }
        powerPacket();
        bInMove = kTrue;
        while (moveframes > 0)
        {
            if (levelnew >= 0) exit(174);
            int const previous = totalmoves;
            // A catch-up tick can see a consumed item from the same poll.
            powerInput();
            GameMove();
            if (totalmoves != previous + 1) exit(175);
            powerTick();
            totalclock += 4;
        }
        bInMove = kFalse;
    }
    checkRules(pref != 0, pref);
    finish("live");
}
#endif
