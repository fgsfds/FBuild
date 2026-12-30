#include "libretro.h"

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <windows.h>
static char path[MAX_PATH];
static int  frame;
static bool env(unsigned c, void *d)
{
    if (c == 9 || c == 31)
    {
        *(const char **)d = path;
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
            v->value = getenv("DOS_CYCLES") ? getenv("DOS_CYCLES") : "13400";
            return true;
        }
        if (!strcmp(v->key, "dosbox_pure_cpu_core"))
        {
            v->value = "dynamic";
            return true;
        }
    }
    if (c == 7)
        exit(7);
    return false;
}
static void video(const void *, unsigned, unsigned, size_t)
{
}
int main(int argc, char **argv)
{
    if (argc != 3)
        return 1;
    DWORD pathLength = GetCurrentDirectoryA(MAX_PATH, path);
    if (!pathLength || pathLength >= MAX_PATH)
        return 10;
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
    [](unsigned, unsigned, unsigned, unsigned) -> int16_t
    {
        return 0;
    });
    retro_init();
    retro_game_info g = { argv[1] };
    if (!retro_load_game(&g))
        return 3;
    for (; frame < atoi(argv[2]); frame++)
    {
        retro_run();
        if (frame % 2000 == 0)
        {
            fprintf(stderr, "frame %d\n", frame);
            fflush(stderr);
        }
    }
    ExitProcess(4);
}
