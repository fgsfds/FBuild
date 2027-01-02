// Compiled only in the private Rednukem test build. All controls are opt-in.
// Playback goes through the real startup, recording, rewind and level code.
#include "source/rr/src/cheats.h"
#include "source/rr/src/osdcmds.h"

extern int AuditEndLevel();

namespace Audit
{
static char const *const action = getenv("CC_CONTROL");
static bool control(char const *name)
{
    return action && !strcmp(action, name);
}

static void selected(int found)
{
    if (!action)
        return;
    openFiles();
    fprintf(events, "selected %d %d %d %d %d %d %d\n", found, !!RR66, g_noDemo, redGame(),
            !!g_firstDemoFile[0], ud.config.MusicToggle, g_cdTrack);
    fflush(events);
    if (control("guard"))
        exit(0);
}

static void position(char const *label, int result)
{
    auto const &p = *g_player[myconnectindex].ps;
    fprintf(events, "%s %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d\n",
            label, result, ud.volume_number, ud.level_number, p.gm, ud.eog,
            p.pos.x, p.pos.y, (p.q16ang >> 16) & 2047, int(sprite[p.i].extra), p.curr_weapon,
            p.ammo_amount[1], p.ammo_amount[2], p.ammo_amount[7], p.inv_amount[GET_SHIELD],
            p.got_access, p.gotweapon, ud.config.MusicToggle);
    fflush(events);
}

static void advance()
{
    // A DMO normally returns to the attract loop. Exercise the same end-of-level
    // dispatcher as ordinary gameplay, without waiting on the bonus screen.
    position("exit", 0);
    if (g_player[myconnectindex].ps->gm & MODE_EOL)
        position("spawn", AuditEndLevel());
}

static void pause()
{
    static int polls;
    auto const &p = *g_player[myconnectindex].ps;
    fprintf(events, "paused %d %d %d %u %d %d %d %d\n", ++polls, g_demo_cnt, ud.reccnt,
            randomseed, p.pos.x, p.pos.y, p.q16ang, p.ammo_amount[1]);
    if (polls == 2)
    {
        g_demo_paused = 0;
        g_demo_rewind = 1;
        g_demo_goalCnt = 2518;
        Demo_PrepareWarp();
    }
}

// The storm sky can trigger a thunder check after a rendered frame. Drive
// the actual renderer with the DOS frame clock, never with visibility or RNG.
static void drawFrames()
{
    static int left = number("CC_FRAMES");
    if (!left)
        return;
    static FILE *file = fopen("frames.txt", "r");
    static int at = -1, ratio;
    while (left)
    {
        if (at < 0 && (!file || fscanf(file, "%d%d", &at, &ratio) != 2))
            exit(165);
        if (at > tick)
            return;
        if (at < tick || ratio < 0 || ratio > 65536)
            exit(166);

        // G_DrawRooms computes the interpolation fraction from these clocks.
        auto const saved = totalclock;
        totalclock = ototalclock + (ratio >> 14);
        G_DrawRooms(screenpeek, ratio);
        G_DisplayRest(ratio);
        totalclock = saved;
        fprintf(events, "view %d %d\n", tick, ratio);
        ++draws;
        --left;
        at = -1;
    }
    fclose(file);
}

// Rewind the long recording twice just before its last input. First seek
// inside the newest snapshot, then across it to the initial game state.
static bool rewindEdm()
{
    static int const goals[] = { 2524, 3 };
    static int pass;
    if (g_demo_cnt != g_demo_totalCnt - 1 || pass >= 2 || !number("CC_EDM_SEEK"))
        return false;
    g_demo_rewind = 1;
    g_demo_goalCnt = goals[pass++];
    Demo_PrepareWarp();
    return true;
}

static void restart()
{
    finish("rewind", ud.reccnt);
    start(g_firstDemoFile, ud.level_number, g_demo_totalCnt, ud.multimode, redGame(), ud.volume_number);
}

static void vehicle(bool boat)
{
    auto p = g_player[myconnectindex].ps;
    int const slot = boat ? BOAT_WEAPON : MOTORCYCLE_WEAPON;
    int const tile = boat ? EMPTYBOAT : EMPTYBIKE;
    // A real inventory pickup in slot zero must survive the cheat.
    spritetype const original = sprite[0];
    osdcmd_cheatsinfo_stat.cheatnum = boat ? CHEAT_RADONUT : CHEAT_RAJOSEPH;
    G_DoCheats();
    for (int i = 0; i < 4; ++i)
    {
        int count = 0, owner = 0, source = -1;
        for (int j = 0; j < MAXSPRITES; ++j)
            if (sprite[j].statnum < MAXSTATUS && sprite[j].picnum == tile && sprite[j].xrepeat)
            {
                ++count;
                source = j;
                owner += sprite[j].owner;
            }
        fprintf(events, "vehicle %d %d %d %d %d %d %d %d %d %d\n", i, p->curr_weapon,
                !!(p->gotweapon & (1 << slot)), boat ? p->on_boat : p->on_motorcycle, count,
                p->ammo_amount[slot], p->max_ammo_amount[slot], owner,
                original.statnum < MAXSTATUS && !memcmp(&sprite[0], &original, sizeof(original)), int(original.picnum));
        if (i == 1)
        {
            if (count != 1 || source <= 0) break;
            if (boat) G_OnBoat(p, source); else G_OnMotorcycle(p, source);
        }
        else if (i != 3)
        {
            if (boat) G_OffBoat(p); else G_OffMotorcycle(p);
        }
    }
}

static void playCommands(bool recording)
{
    if (ud.recstat != int(recording) || bool(g_demo_filePtr) != recording)
        exit(160);
    FILE *in = fopen("commands.bin", "rb");
    if (!in) exit(161);
    int32_t c[5];
    start(recording ? g_appProfile.record : "live", ud.level_number, number("CC_TICKS"), ud.multimode, redGame(), ud.volume_number);
    while (fread(c, sizeof(c), 1, in) == 1)
    {
        input_t a = {};
        a.fvel = c[0];
        a.svel = c[1];
        a.bits = c[2];
        a.q16avel = c[3];
        a.q16horz = c[4];
        inputfifo[movefifoplc & (MOVEFIFOSIZ-1)][myconnectindex] = a;
        G_DoMoveThings();
        redTick(ud.reccnt, g_demo_cnt, &a);
    }
    fclose(in);
    if (!recording)
    {
        // Only the finale sets eog. Check the real return to the main menu
        // after the countdown, without entering the bonus screen.
        if (WORLDTOUR && getenv("CC_WORLD_TOUR") && ud.eog)
            advance();
        finish("live");
        return;
    }
    G_CloseDemoWrite();
    int const pref = number("CC_VANILLA_PREF");
    checkRules(pref != 0, pref);
    fprintf(events, "closed %d %d %d\n", g_demo_cnt, ud.recstat, g_demo_filePtr == nullptr);
    finish("record");
}
} // namespace Audit

void AuditNewGame()
{
    if (!Audit::action)
        return;
    Audit::openFiles();
    Audit::position("newgame", Audit::redGame());
    if (getenv("CC_WORLD_TOUR"))
    {
        if (WORLDTOUR)
            Audit::checkRules(Audit::number("CC_EXPECT_VANILLA"), Audit::number("CC_VANILLA_PREF"));
        fprintf(Audit::events, "tour %d %d %d %d %d %d\n", !!WORLDTOUR, g_volumeCnt,
                tilesiz[WT_WEAPON].x, tilesiz[WT_WEAPON].y, !!g_mapInfo[4*MAXLEVELS+8].filename,
                testkopen("EPISODE5BOSS.CON", 0) != 0);
        fflush(Audit::events);
    }
    if (Audit::control("write") || Audit::control("play"))
        Audit::playCommands(Audit::control("write"));
    if (ud.recstat == 0)
        Audit::checkRules(Audit::number("CC_VANILLA_PREF"), Audit::number("CC_VANILLA_PREF"));
    if (Audit::control("bike") || Audit::control("boat"))
        Audit::vehicle(Audit::control("boat"));
    exit(0);
}

void AuditMusic(int track, int result, int active)
{
    if (!Audit::action)
        return;
    Audit::openFiles();
    fprintf(Audit::events, "music %d %d %d %d\n", track, result, active, ud.config.MusicToggle);
    fflush(Audit::events);
}
