// Small libretro frontend for a read-only DOS input feasibility probe.
// The only input delivered is via the core's private keyboard callback.
#include "libretro.h"

#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <windows.h>
#include <zlib.h>
static char                    basepath[MAX_PATH];
static int                     frame;
static retro_keyboard_callback kb {};
static bool                    down[RETROK_LAST + 1];
static const uint8_t          *ram;
static size_t                  memlen;
static FILE                   *screens, *watch, *hits;
struct Event
{
    int begin, end, key;
};
struct Pair
{
    int32_t x, y;
};
static std::vector<Event>    events;
static std::vector<Pair>     coords;
static std::vector<int>      seeks;
static std::vector<unsigned> offsets;
static FILE                 *timing;
static void                  inspect();
static int                   calls;
static bool                  env(unsigned c, void *d)
{
    if (c == 0xD051000u)
    {
        const int *info = static_cast<const int *>(d);
        ++calls;
        fprintf(timing, "%d,%d,%d,%d\n", frame, info[0], info[1], info[2]);
        inspect();
        for (auto ev : events)
            if (frame == ev.begin || frame == ev.end)
            {
                bool pressed = frame == ev.begin;
                down[ev.key] = pressed;
                kb.callback(pressed, ev.key, 0, 0);
            }
        return true;
    }
    if (c == RETRO_ENVIRONMENT_SET_KEYBOARD_CALLBACK)
    {
        kb = *(retro_keyboard_callback *)d;
        return true;
    }
    if (c == RETRO_ENVIRONMENT_SET_MEMORY_MAPS)
    {
        auto mm = static_cast<retro_memory_map *>(d);
        for (unsigned i = 0; i < mm->num_descriptors; i++)
        {
            const auto &r = mm->descriptors[i];
            if (r.start == 0x200000 && r.ptr && r.len > 0x200000)
            {
                ram    = (const uint8_t *)r.ptr + r.offset;
                memlen = r.len;
            }
        }
        return true;
    }
    if (c == 9 || c == 31)
    {
        *(const char **)d = basepath;
        return true;
    }
    if (c == 10 || c == 18)
        return true;
    if (c == 17)
    {
        *(bool *)d = false;
        return true;
    }
    if (c == 15)
    {
        auto v = (retro_variable *)d;
        if (!strcmp(v->key, "dosbox_pure_memory_size"))
        {
            v->value = "32";
            return true;
        }
        if (!strcmp(v->key, "dosbox_pure_cycles"))
        {
            v->value = getenv("DOS_CYCLES");
            return true;
        }
        if (!strcmp(v->key, "dosbox_pure_cpu_core"))
        {
            v->value = getenv("DOS_CPU") ? getenv("DOS_CPU") : "dynamic";
            return true;
        }
    }
    if (c == 7)
        exit(7);
    return false;
}
static void video(const void *p, unsigned w, unsigned h, size_t pitch)
{
    if (!p || w * 4 > pitch || w > 2048 || h > 1600)
        return;
    unsigned crc = 0;
    for (unsigned y = 0; y < h; y++) crc = crc32(crc, (const Bytef *)p + y * pitch, w * 4);
    fprintf(screens, "%d,%u,%u,%08x\n", frame, w, h, crc);
}
static int32_t value(unsigned offset)
{
    int32_t v = 0;
    if (ram && size_t(offset) + 4 <= memlen)
        memcpy(&v, ram + offset, 4);
    return v;
}
static void inspect()
{
    if (!ram)
        return;
    for (int n : seeks)
        if (n == frame)
        {
            for (auto q : coords)
            {
                if (!q.x || !q.y)
                    continue;
                const uint8_t *s = ram, *end = ram + memlen - 260;
                while (s < end)
                {
                    s = (const uint8_t *)memchr(s, (q.x & 255), end - s);
                    if (!s)
                        break;
                    unsigned pos = (unsigned)(s - ram);
                    if (value(pos) == q.x)
                    {
                        for (unsigned dist : { 4, 8, 16, 32, 64, 128, 256 })
                            if (value(pos + dist) == q.y)
                                fprintf(hits, "%d,%d,%d,%x,%u,%d\n", frame, q.x, q.y, pos, dist, value(pos + 2 * dist));
                    }
                    s++;
                }
            }
            fflush(hits);
        }
    if (!offsets.empty())
    {
        fprintf(watch, "%d", frame);
        for (auto pos : offsets) fprintf(watch, ",%d", value(pos));
        fputc('\n', watch);
    }
}
int main(int argc, char **argv)
{
    if (argc != 3 || !getenv("DOS_CYCLES"))
        return 1;
    DWORD pathLength = GetCurrentDirectoryA(MAX_PATH, basepath);
    if (!pathLength || pathLength >= MAX_PATH)
        return 10;
    FILE *conf = fopen("probe.txt", "r");
    if (!conf)
        return 2;
    char     line[192];
    int      a, b, c;
    unsigned off;
    while (fgets(line, sizeof(line), conf))
    {
        if (sscanf(line, "key %d %d %d", &a, &b, &c) == 3 && c >= 0 && c < RETROK_LAST)
            events.push_back({ a, b, c });
        if (sscanf(line, "coord %d %d", &a, &b) == 2)
            coords.push_back({ a, b });
        if (sscanf(line, "seek %d", &a) == 1)
            seeks.push_back(a);
        if (sscanf(line, "watch %x", &off) == 1)
            offsets.push_back(off);
    }
    fclose(conf);
    timing = fopen("timing.csv", "w");
    if (!timing)
        return 12;
    fprintf(timing, "frame,cycles,skipped,auto\n");
    screens = fopen("frames.csv", "w");
    if (!screens)
        return 12;
    fprintf(screens, "frame,width,height,crc\n");
    hits = fopen("hits.csv", "w");
    if (!hits)
        return 12;
    fprintf(hits, "frame,x,y,offset,spacing,z\n");
    watch = fopen("watch.csv", "w");
    if (!watch)
        return 12;
    fprintf(watch, "frame");
    for (auto p : offsets) fprintf(watch, ",%x", p);
    fputc('\n', watch);
    retro_set_environment(env);
    retro_set_video_refresh(video);
    retro_set_audio_sample(
    [](int16_t, int16_t)
    {
    });
    retro_set_audio_sample_batch(
    [](const int16_t *, size_t n)
    {
        return n;
    });
    retro_set_input_poll(
    []()
    {
    });
    retro_set_input_state(
    [](unsigned, unsigned dev, unsigned, unsigned id) -> int16_t
    {
        return dev == RETRO_DEVICE_KEYBOARD && id < RETROK_LAST && down[id];
    });
    retro_init();
    retro_game_info g = { argv[1] };
    if (!retro_load_game(&g))
        return 3;
    if (!kb.callback)
        return 5;
    for (; frame < atoi(argv[2]); frame++)
    {
        retro_run();
        if (calls != frame + 1)
        {
            fprintf(stderr, "missing pre-resume callback at %d, count=%d\n", frame, calls);
            ExitProcess(19);
        }
        if (frame % 100 == 0)
            fflush(nullptr);
    }
    fprintf(stderr, "emulated frames %d, expanded bytes %zu\n", frame, memlen);
    fflush(nullptr);
    ExitProcess(ram ? 0 : 6);
}
