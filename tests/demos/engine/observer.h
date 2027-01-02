// Passive trace writer linked only into the comparison copy.
// CC_RATE accelerates Blood's wall clock. CC_SEGMENTS stops at a fixture boundary.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <stdint.h>
#ifdef OBS_BLOOD
#include "config.h"
void ReadGameOptionsLegacy(GAMEOPTIONS &, GAMEOPTIONSLEGACY &);
#endif
namespace Audit
{
static FILE *fp, *events;
static int   segment = -1, tick = 0, packets = 0, draws = 0, wanted = 1, focus = 0;
static int   number(const char *name, int fallback = 0)
{
    const char *s = getenv(name);
    return (s && *s) ? atoi(s) : fallback;
}
// Compare the actual gameplay switch and the untouched profile separately.
// The harness selects the opposite preference for native and DOS recordings.
static void checkRules(bool expected, int preference)
{
    if (VanillaMode() == expected && gVanilla == preference)
        return;
    if (FILE *out = fopen("rules-error.txt", "w"))
    {
        fprintf(out, "Expected vanilla %d with preference %d, got %d with preference %d at segment %d, tick %d\n",
                expected, preference, VanillaMode(), gVanilla, segment, tick);
        fclose(out);
    }
    exit(166);
}

static void openFiles()
{
    if (fp)
        return;
    events = fopen("port-events.txt", "w");
    fp     = fopen("port-trace.bin", "wb");
    if (!fp || !events)
        exit(153);
    setvbuf(fp, nullptr, _IOFBF, 524288);
    wanted = number("CC_SEGMENTS", 1);
    focus  = number("CC_FOCUS", 0);
    if (focus < 0 || focus > 1 || wanted < 1 || wanted > 5)
        exit(156);
}
static void start(const char *filename, int level, int count, int players, int flags, int which)
{
    openFiles();
    ++segment;
#ifdef OBS_BLOOD
    auditLostTargets = auditCrowdedSlides = 0;
#endif
    tick = packets = draws = 0;
    fprintf(events, "start %d %s %d %d %d %d %d\n", segment, filename, level, count, players, flags, which);
    fflush(events);
    if (segment >= wanted)
        exit(154);
}
static void finish(const char *why, int left = 0)
{
    if (!fp)
        return;
    fprintf(events, "end %d %d %d %d %d %s\n", segment, tick, packets, draws, left, why);
    fflush(events);
    fflush(fp);
    if (segment + 1 >= wanted)
    {
        fclose(fp);
        fclose(events);
        exit(0);
    }
}
#ifdef OBS_BLOOD
static void loadBloodLevel()
{
    GAMEOPTIONSLEGACY level;
    FILE *in = fopen("level.bin", "rb");
    if (!in || fread(&level, sizeof(level), 1, in) != 1 || fgetc(in) != EOF)
        exit(176);
    fclose(in);
    ReadGameOptionsLegacy(gGameOptions, level);
}

static GINPUT bloodCommand(int32_t const *fields)
{
    GINPUT cmd = {};
    cmd.syncFlags.byte = fields[0];
    cmd.forward = fields[1];
    cmd.q16turn = fields[2];
    cmd.strafe = fields[3];
    cmd.buttonFlags.byte = fields[4];
    cmd.keyFlags.word = fields[5];
    cmd.useFlags.byte = fields[6];
    cmd.newWeapon = fields[7];
    cmd.q16mlook = fields[8];
    return cmd;
}

#ifndef OBS_NOTBLOOD
// Narrow recorder probes. Gameplay cases go through StartLevel and ProcessFrame.
static void checkRecording(CDemo &demo)
{
    openFiles();
    // The CLI requires a filename. Exercise the automatic-name API separately.
    if (number("CC_RECORD") == 508)
    {
        checkRules(true, 1);
        demo.Create(nullptr);
    }
    fprintf(events, "record %d %d\n", (int)demo.at0, demo.hRFile != nullptr);
    if (number("CC_RECORD") == 964 && demo.hRFile)
    {
        FILE *commands = fopen("commands.bin", "rb");
        if (!commands) exit(157);
        checkRules(false, 1);
        connecthead = myconnectindex = 0;
        connectpoint2[0] = -1;
        gNetPlayers = 1;
        gGameOptions.nEpisode = gGameOptions.nLevel = 0;
        gGameOptions.nDifficulty = gGameOptions.nDifficultyQuantity = gGameOptions.nDifficultyHealth = 3;
        strcpy(gGameOptions.zLevelName, "e1m1");
        gGameOptions.weaponsV10x = number("CC_MIXED_DEMOS");
        int32_t fields[9];
        int count = 0;
        while (fread(fields, sizeof(fields), 1, commands) == 1)
        {
            GINPUT cmd = bloodCommand(fields);
            demo.Write(&cmd);
            ++count;
        }
        fclose(commands);
        demo.Close();
        checkRules(true, 1);
        fprintf(events, "closed %d %u %d\n", count, unsigned(sizeof(DEMOHEADER)+sizeof(GAMEOPTIONS)),
                demo.hRFile == nullptr && !demo.at0);
    }
    fflush(events);
    exit(0);
}
#endif

static void bloodInput(int input, int total, GINPUT const &cmd)
{
    auto const &p = gPlayer[myconnectindex];
    if (number("CC_READBACK"))
    {
        static FILE *decoded = fopen("decoded.bin", "wb");
        int32_t fields[] = { cmd.syncFlags.byte, cmd.forward, cmd.q16turn, cmd.strafe,
                             cmd.buttonFlags.byte, (uint16_t)cmd.keyFlags.word, cmd.useFlags.byte,
                             cmd.newWeapon, cmd.q16mlook };
        if (!decoded || fwrite(fields, sizeof(fields), 1, decoded) != 1) exit(159);
    }
    if (number("CC_PLAYER"))
    {
        static FILE *detail = fopen("player.bin", "wb");
        if (!detail) exit(158);
        fwrite(&p.curWeapon, 1, 1, detail);
        fwrite(p.ammoCount, 4, 12, detail);
        fwrite(&p.aimTarget, 4, 1, detail);
        fwrite(&p.aimTargetsCount, 4, 1, detail);
        if (number("CC_ENHANCED"))
        {
            static FILE *angles = fopen("angles.bin", "wb");
            int32_t values[] = { p.q16ang, p.q16look, p.q16horiz, p.weaponState, p.nextWeapon };
            if (!angles || fwrite(values, sizeof(values), 1, angles) != 1) exit(177);
            // Record the simulation lists in update order. Never hash native
            // structs, object addresses, interpolated state or padding.
            static FILE *actors = fopen("actors.bin", "wb");
            int32_t count = 0;
            for (int stat = kStatThing; stat <= kStatDude; ++stat)
                for (int s = headspritestat[stat]; s >= 0; s = nextspritestat[s])
                    if (++count > MAXSPRITES) exit(178);
            if (!actors || fwrite(&count, sizeof(count), 1, actors) != 1) exit(178);
            for (int stat = kStatThing; stat <= kStatDude; ++stat)
                for (int s = headspritestat[stat]; s >= 0; s = nextspritestat[s])
                {
                    auto const &a = sprite[s];
                    if (a.extra >= kMaxXSprites) exit(178);
                    int const health = a.extra > 0 ? xsprite[a.extra].health : -1;
                    int32_t actor[] = { s, stat, a.type, a.x, a.y, a.z, a.ang, a.sectnum, health };
                    if (fwrite(actor, sizeof(actor), 1, actors) != 1) exit(178);
                }
        }
        if (input == total)
            fprintf(events, "effects %d %u %u %d\n", segment, auditLostTargets, auditCrowdedSlides, VanillaMode());
    }
    auto const *s = gPlayer[myconnectindex].pSprite;
    static bool wasInvalid;
    if (input == 1)
    {
        // The mixed playlist puts an enhanced recording between two DOS demos.
        bool const mixed = number("CC_MIXED_DEMOS") != 0;
        bool const dos = !number("CC_ENHANCED") && (number("CC_PLAYER") || (mixed && segment != 1));
        checkRules(dos, number("CC_VANILLA_PREF"));
#ifndef OBS_NOTBLOOD
        if (gGameOptions.weaponsV10x != number("CC_WEAPONS", int(mixed && !dos)))
            exit(169); // Neither the profile nor the previous DEM can supply this option.
#endif
#ifdef OBS_NOTBLOOD
        // Read the effective player options after StartLevel and demo setup,
        // not the saved profile, which is deliberately different on playback.
        if (number("CC_ENHANCED"))
            fprintf(events, "settings %d %d %d %d %d %d\n", gGameOptions.nWeaponsVer,
                    gGameOptions.nEnemyBehavior, gGameOptions.nProjectileBehavior, gGameOptions.nPlayerSpeed,
                    gGameOptions.bQuadDamagePowerup, gProfile[myconnectindex].bWeaponFastSwitch);
#endif
        wasInvalid = false;
        fprintf(events, "profile %d %d %d %u %d\n", segment, gAutoAim, gProfile[myconnectindex].nAutoAim, (unsigned)gGameOptions.uGameFlags,
                gGameOptions.nDifficulty);
        fflush(events);
    }
    bool invalid = (!s || s->extra < 0 || s->extra >= kMaxXSprites);
    if (invalid != wasInvalid)
    {
        fprintf(events, "%s %d %d %d\n", invalid ? "invalid" : "recovered", segment, input, s ? s->extra : -32768);
        fflush(events);
        fflush(fp);
        wasInvalid = invalid;
    }
    uint32_t record[7] = { (uint32_t)segment,
                           (uint32_t)input,
                           (uint32_t)wrandomseed,
                           invalid ? 0x80000000u : (uint32_t)xsprite[s->extra].health,
                           s ? (uint32_t)s->x : 0x80000000u,
                           s ? (uint32_t)s->y : 0x80000000u,
                           s ? (uint32_t)s->z : 0x80000000u };
    fwrite(record, sizeof(record), 1, fp);
    ++tick;
    ++packets;
    if (input % 16 == 0 || input == 1 || invalid)
        fflush(fp);
    if (input >= total)
    {
        if (number("CC_WRITER")) gDemo.Close();
        finish("last-input");
    }
}
#else
// Explicit little-endian fields. The remaining data uses Build v7 structures.
static void saveState(int32_t *v)
{
    static_assert(sizeof(sectortype) == 40 && sizeof(walltype) == 32 && sizeof(spritetype) == 44, "Build map layout");
    v[0]  = segment;
    v[1]  = ++tick;
    v[2]  = packets;
    v[3]  = draws;
    v[60] = numsectors;
    v[61] = numwalls;
    fwrite(v, 4, 64, fp);
    fwrite(&sector[0], 40, 12, fp);
    fwrite(&wall[0], 32, 48, fp);
    fwrite(&sprite[0], 44, 64, fp);
    fwrite(v + 64, 4, 32, fp);
    if (!(tick % 8) || tick == 1)
        fflush(fp);
}
#ifdef OBS_PS
static int32_t decoded[9];
static void powerInput()
{
    auto const &a = sPlayerInput[nLocalPlayer];
    decoded[0] = a.xVel;
    decoded[1] = a.yVel;
    decoded[2] = a.buttons;
    decoded[3] = a.nAngle;
    decoded[4] = a.horizon;
    decoded[5] = a.nItem;
    decoded[6] = a.nTarget;
    decoded[7] = a.h;
    decoded[8] = a.i;
}

static void powerPacket()
{
    // Include controller polls that have no game updates.
    powerInput();
    fprintf(events, "packet %d %d %d", segment, ++packets, moveframes);
    for (auto x : decoded) fprintf(events, " %d", x);
    fputc('\n', events);
}

static void powerHeader()
{
    auto const &p = GameStats.player;
    fprintf(events, "gear %d %d %d %d %d %d %d", segment, GameStats.nWeapons, GameStats.nCurrentWeapon,
            GameStats.clip, GameStats.items, p.nHealth, p.nMagic);
    for (int j = 0; j < 8; ++j) fprintf(events, " %u", (uint8_t)p.items[j]);
    for (int j = 0; j < 7; ++j) fprintf(events, " %d", p.nAmmo[j]);
    fprintf(events, " %d %d\n", p.nCurrentWeapon, GameStats.nLives);
}

static int32_t poll[10];
static void powerTick()
{
    if (!tick) checkRules(!number("CC_ENHANCED"), number("CC_VANILLA_PREF"));
    if (!fp)
        return;
    const auto &p = PlayerList[nLocalPlayer];
    if ((unsigned)p.nSprite >= MAXSPRITES)
    {
        fflush(fp);
        exit(155);
    }
    const auto &s     = sprite[p.nSprite];
    int32_t     v[96] = {};
    v[4]              = p.nHealth;
    v[5]              = s.x;
    v[6]              = s.y;
    v[7]              = s.z;
    v[8]              = s.ang;
    v[9]              = s.sectnum;
    v[10]             = p.nCurrentWeapon;
    v[11]             = ObserveExhumedRng();
    v[12]             = p.nSprite;
    v[13]             = moveframes;
    v[14]             = levelnew;
    v[15]             = bInDemo;
    for (int i = 0; i < 7; i++) v[16 + i] = p.nAmmo[i];
    v[33] = p.nFrame;
    v[34] = p.nAction;
    v[35] = p.nAir;
    v[36] = p.nMagic;
    v[37] = p.keys;
    for (int i = 0; i < 8; i++) v[38 + i] = (uint8_t)p.items[i];
    v[46]         = nPlayerLives[nLocalPlayer];
    v[47]         = p.q16angle;
    v[48]         = p.q16horiz;
    memcpy(v + 49, decoded, 7 * sizeof(int32_t));
    v[56]         = bPlayback;
    v[57]         = p.bIsMummified;
    v[58]         = nVertPan[nLocalPlayer];
    saveState(v);
}
#else
// Observe the imported DMO settings before G_NewGame initializes the players.
static void redOptions()
{
    // Only timed DOS storm fixtures need the original 320x200 projection.
    if (RR && number("CC_FRAMES") > 0)
        r_usenewaspect = 0;
    openFiles();
    fprintf(events, "options %d %d %d %d %d %d %d %d", segment+1, ud.player_skill,
            ud.m_coop, ud.m_ffire, ud.m_monsters_off, ud.m_respawn_monsters,
            ud.m_respawn_items, ud.m_respawn_inventory);
    for (int i = 0; i < ud.multimode; ++i)
        fprintf(events, " %d %d", int(g_player[i].ps->aim_mode), int(g_player[i].ps->auto_aim));
    fputc('\n', events);
}

// Identify the loaded ruleset, since these games share Rednukem and DMO version 117.
static int redGame()
{
    if (WORLDTOUR)
        return 10;
    if (RR)
        return RRRA ? 3 : 2;
    if (WW2GI)
        return 7;
    if (NAM)
        return 6;
    if (g_gameType & GAMEFLAG_ADDON)
    {
        if (!Bstrcasecmp(G_ConFile(), "VACATION.CON"))
            return 8;
        if (!Bstrcasecmp(G_ConFile(), "NWINTER.CON"))
            return 9;
        return 0;
    }
    return DUKE ? 1 : 0;
}

static void redTick(int left, int index, const input_t *a)
{
    if (WORLDTOUR && getenv("CC_WORLD_TOUR"))
    {
        // Check the effective rules on every update, including across EDM
        // snapshots. Never apply DOS-specific behavior to the Gearbox game.
        checkRules(number("CC_EXPECT_VANILLA"), number("CC_VANILLA_PREF"));
        if (!VanillaModeSupported() || DosDemoSupported() || DosVanillaMode())
            exit(166);
    }
    else if (!tick)
    {
        const char *action = getenv("CC_CONTROL");
        bool const edm = action && !number("CC_DOS_WRITER")
                         && (!strcmp(action, "write") || !strcmp(action, "read"));
        bool const live = action && !strcmp(action, "play");
        int const pref = number("CC_VANILLA_PREF");
        checkRules(live ? pref != 0 : !edm, pref);
    }
    if (!fp)
        return;
    const auto &p = *g_player[focus].ps;
    if ((unsigned)p.i >= MAXSPRITES)
    {
        fflush(fp);
        exit(155);
    }
    int32_t v[96] = {};
    v[4]          = sprite[p.i].extra;
    v[5]          = p.pos.x;
    v[6]          = p.pos.y;
    v[7]          = p.pos.z;
    v[8]          = (p.q16ang >> 16) & 2047;
    v[9]          = sprite[p.i].sectnum;
    v[10]         = p.curr_weapon;
    v[11]         = randomseed;
    v[12]         = p.i;
    v[13]         = left;
    v[14]         = ud.multimode;
    v[15]         = index;
    for (int i = 0; i < 17; i++) v[16 + i] = p.ammo_amount[i];
    v[33] = p.q16horiz;
    v[34] = p.look_ang;
    v[35] = p.airleft;
    v[36] = p.inv_amount[GET_SCUBA];
    v[37] = p.inv_amount[GET_STEROIDS];
    v[38] = p.inv_amount[GET_BOOTS];
    v[39] = p.heat_on;
    v[40] = p.holster_weapon;
    v[41] = p.inv_amount[GET_FIRSTAID];
    v[42] = p.drink_amt;
    v[43] = p.eat_amt;
    v[44] = p.yehaa_timer;
    v[45] = p.on_motorcycle;
    v[46] = p.on_boat;
    v[47] = p.moto_speed;
    v[48] = p.q16ang;
    v[49] = a->fvel;
    v[50] = a->svel;
    v[51] = a->bits;
    v[52] = a->q16avel;
    v[53] = a->q16horz;
    v[54] = p.cursectnum;
    v[55] = p.gm;
    v[56] = p.auto_aim;
    v[57] = ud.level_number;
    v[58] = p.aim_mode;
    v[59] = ud.player_skill;
    v[93] = !!(p.gotweapon & (1 << MOTORCYCLE_WEAPON));
    v[94] = !!(p.gotweapon & (1 << BOAT_WEAPON));
    v[95] = p.last_used_weapon;
    if (ud.multimode == 2)
    {
        auto const &b = *g_player[1-focus].ps;
        auto const &other = a[1 - 2*focus];
        if ((unsigned)b.i >= MAXSPRITES) exit(155);
        v[64] = sprite[b.i].extra;
        v[65] = b.pos.x;
        v[66] = b.pos.y;
        v[67] = b.pos.z;
        v[68] = b.q16ang >> 16;
        v[69] = sprite[b.i].sectnum;
        v[70] = b.curr_weapon;
        for (int i = 0; i < 17; ++i) v[71+i] = b.ammo_amount[i];
        v[88] = other.fvel;
        v[89] = other.svel;
        v[90] = other.bits;
        v[91] = other.q16avel;
        v[92] = other.q16horz;
    }
    else
    {
        static int const watchedWall = number("CC_WALL", -1);
        if (watchedWall >= 0)
        {
            if (watchedWall >= numwalls)
                exit(167);
            v[91] = wall[watchedWall].extra;
        }
        v[92] = p.inv_amount[GET_SHIELD];
        static int const slots[] = { number("CC_SLOT0", -1), number("CC_SLOT1", -1), number("CC_SLOT2", -1) };
        for (int i = 0; i < 3; ++i)
        {
            if ((unsigned)slots[i] >= MAXSPRITES)
                continue;
            auto const &s = sprite[slots[i]];
            int32_t *a = &v[64 + 9*i];
            a[0] = s.picnum;
            a[1] = s.statnum;
            a[2] = s.extra;
            a[3] = s.x;
            a[4] = s.y;
            a[5] = s.z;
            a[6] = s.sectnum;
            a[7] = s.cstat;
            a[8] = s.owner;
        }
    }
    if (WORLDTOUR && getenv("CC_WORLD_TOUR"))
    {
        // A fixture is one authored rectangle, or two for the Firefly pit.
        // Never allow a campaign level into an EDM. The Python audit also
        // verifies every vertex of the snapshot against the authored room.
        if (getenv("CC_EDM_FIXTURE") && ((numsectors != 1 && numsectors != 2) || numwalls != 4*numsectors))
            exit(171);
        int const tiles[] = { WT_FIREBALL, WT_LAVA, WT_FLAME, WT_FIREFLY, WT_BOSS5, WT_COMMENTARY,
                              TOUCHPLATE, WT_ONFIRE, WT_WINGS, WT_CORPSE, WT_SPLASH, WT_BUBBLE, WT_WHISP,
                              WT_SHRINK, WT_GROW, WT_SMOKE, WT_WEAPON, WT_AMMO, RPG, BLOODSPLAT1 };
        int const fields[] = { 64, 65, 66, 67, 68, 69, 70, 71, 72, 76, 77, 78, 79, 80, 81, 94, 88, 90, 42, 43 };
        static_assert(ARRAY_SIZE(tiles) == ARRAY_SIZE(fields), "World Tour trace layout");
        // Reuse the actor sector and owner and the Redneck-only counters.
        // Clear their slots before counting, including the four splat tiles.
        for (int field : fields) v[field] = 0;
        uint32_t poses = 0;
        for (int i = 0; i < MAXSPRITES; ++i)
        {
            auto const &s = sprite[i];
            if (s.statnum >= MAXSTATUS || !s.xrepeat || ((s.cstat & 32768) && s.picnum != TOUCHPLATE))
                continue;
            int const tile = s.picnum == WT_COMMENTARY_PLAYING ? WT_COMMENTARY : s.picnum;
            bool watched = tile == BOSS1 || tile == WT_BOSS2STAY || tile == WT_BOSS3STAY ||
                           tile == WT_BOSS5STAY || tile == BOSS2 || tile == BOSS3 || tile == LIZTROOP || tile == LIZMAN ||
                           tile == PIGCOP || tile == COMMANDER || tile == OCTABRAIN || tile == NEWBEAST;
            bool const splat = tile >= BLOODSPLAT1 && tile <= BLOODSPLAT4;
            int const counter = splat ? BLOODSPLAT1 : tile;
            for (unsigned j = 0; j < ARRAY_SIZE(tiles); ++j)
                if (counter == tiles[j])
                {
                    ++v[fields[j]];
                    watched = true;
                    break;
                }
            if (!watched || tile == WT_COMMENTARY) continue;
            // Slot-independent fingerprint of every visible test actor, including
            // all trail segments and boss offspring. Keep in sync with gearbox.py.
            uint32_t hash = 2166136261u;
            int const state[] = { tile, s.statnum, s.extra, s.x, s.y, s.z, s.xrepeat, s.yrepeat, s.pal };
            for (int value : state)
                hash = (hash ^ uint32_t(value)) * 16777619u;
            if (tile == RPG || splat)
            {
                int const motion[] = { s.cstat, s.ang, s.xvel, s.zvel };
                for (int value : motion)
                    hash = (hash ^ uint32_t(value)) * 16777619u;
            }
            poses += hash;
        }
        v[91] = int32_t(poses);
        // Replace Redneck vehicle flags only for the Tour observer.
        v[93] = p.tourWheelTicks > 0 ? p.tourWheelWeapon : 255;
        v[73] = numsectors;
        v[74] = ud.volume_number;
        v[75] = p.gotweapon;
    }
    v[62] = (int)totalclock;
    v[63] = (int)lockclock;
    ++packets;
    saveState(v);
}
#endif
#endif
}  // namespace Audit
