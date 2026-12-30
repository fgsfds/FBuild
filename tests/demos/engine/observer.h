// Passive trace writer linked only into the comparison copy.
// CC_RATE accelerates Blood's wall clock. CC_SEGMENTS stops at a fixture boundary.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <stdint.h>
namespace Audit
{
static FILE *fp, *events;
static int   segment = -1, tick = 0, packets = 0, draws = 0, wanted = 1, focus = 0;
static int   number(const char *name, int fallback = 0)
{
    const char *s = getenv(name);
    return (s && *s) ? atoi(s) : fallback;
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
static void bloodInput(int input, int total)
{
    auto const *s = gPlayer[myconnectindex].pSprite;
    static bool wasInvalid;
    if (input == 1)
    {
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
        finish("last-input");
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
    if (!(tick % 8) || tick == 1)
        fflush(fp);
}
#ifdef OBS_PS
static void powerTick()
{
    if (!fp)
        return;
    const auto &p = PlayerList[nLocalPlayer];
    if ((unsigned)p.nSprite >= MAXSPRITES)
    {
        fflush(fp);
        exit(155);
    }
    const auto &s     = sprite[p.nSprite];
    int32_t     v[64] = {};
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
    const auto &a = sPlayerInput[nLocalPlayer];
    v[49]         = a.xVel;
    v[50]         = a.yVel;
    v[51]         = a.buttons;
    v[52]         = a.nAngle;
    v[53]         = a.horizon;
    v[54]         = a.nItem;
    v[55]         = a.nTarget;
    v[56]         = bPlayback;
    v[57]         = p.bIsMummified;
    saveState(v);
}
#else
static void redTick(int left, int index, const input_t *a)
{
    if (!fp)
        return;
    const auto &p = *g_player[focus].ps;
    if ((unsigned)p.i >= MAXSPRITES)
    {
        fflush(fp);
        exit(155);
    }
    int32_t v[64] = {};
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
    v[62] = (int)totalclock;
    v[63] = (int)lockclock;
    ++packets;
    saveState(v);
}
#endif
#endif
}  // namespace Audit
