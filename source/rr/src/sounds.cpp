//-------------------------------------------------------------------------
/*
Copyright (C) 2016 EDuke32 developers and contributors

This file is part of EDuke32.

EDuke32 is free software; you can redistribute it and/or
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

#include "compat.h"

#include "duke3d.h"
#include "renderlayer.h" // for win_gethwnd()
#include "al_midi.h"
#include <atomic>
#include <unordered_map>
#include <vector>

#define DQSIZE 128

int32_t g_numEnvSoundsPlaying, g_highestSoundIdx = 0;
int32_t g_worldTourVoice = 0;

static int32_t MusicIsWaveform = 0;
static char *MusicPtr = NULL;
static int32_t MusicVoice = -1;
static bool MusicPaused = false;
static bool SoundPaused = false;

std::atomic<uint32_t> dnum;
uint32_t dq[DQSIZE];

void S_SoundStartup(void)
{
#ifdef MIXERTYPEWIN
    void *initdata = (void *) win_gethwnd(); // used for DirectSound
#else
    void *initdata = NULL;
#endif

    initprintf("Initializing sound... ");

    if (FX_Init(ud.config.NumVoices, ud.config.NumChannels, ud.config.MixRate, initdata) != FX_Ok)
    {
        initprintf("failed! %s\n", FX_ErrorString(FX_Error));
        return;
    }

    initprintf("%d voices, %d channels, %d-bit %d Hz\n", ud.config.NumVoices, ud.config.NumChannels,
        ud.config.NumBits, ud.config.MixRate);

    for (int i = 0; i <= g_highestSoundIdx; ++i)
    {
        for (auto & voice : g_sounds[i].voices)
        {
            g_sounds[i].num = 0;
            voice.id        = 0;
            voice.owner     = -1;
            voice.dist      = UINT16_MAX;
            voice.clock     = 0;
        }

        g_soundlocks[i] = 199;
    }

    if (REALITY)
        RT_InitSound();

    S_PrecacheSounds();

    FX_SetVolume(ud.config.FXVolume);
    S_MusicVolume(ud.config.MusicVolume);

    FX_SetCallBack(S_Callback);
}

void S_SoundShutdown(void)
{
    if (MusicVoice >= 0)
        S_MusicShutdown();

    if (FX_Shutdown() != FX_Ok)
    {
        Bsprintf(tempbuf, "S_SoundShutdown(): error: %s", FX_ErrorString(FX_Error));
        G_GameExit(tempbuf);
    }
}

void S_MusicStartup(void)
{
    initprintf("Initializing MIDI driver... ");

    int status;
    if ((status = MUSIC_Init(ud.config.MusicDevice)) == MUSIC_Ok)
    {
        if (ud.config.MusicDevice == ASS_AutoDetect)
            ud.config.MusicDevice = MIDI_GetDevice();
    }
    else if ((status = MUSIC_Init(ASS_AutoDetect)) == MUSIC_Ok)
    {
        ud.config.MusicDevice = MIDI_GetDevice();
    }
    else
    {
        initprintf("S_MusicStartup(): failed initializing: %s\n", MUSIC_ErrorString(status));
        return;
    }

    MUSIC_SetVolume(ud.config.MusicVolume);

    auto const fil = kopen4load("d3dtimbr.tmb", 0);

    if (fil != buildvfs_kfd_invalid)
    {
        int l = kfilelength(fil);
        auto tmb = (uint8_t *)Xmalloc(l);
        kread(fil, tmb, l);
        AL_RegisterTimbreBank(tmb);
        Xfree(tmb);
        kclose(fil);
    }
}

void S_MusicShutdown(void)
{
    S_StopMusic();

    if (MUSIC_Shutdown() != MUSIC_Ok)
        initprintf("%s\n", MUSIC_ErrorString(MUSIC_ErrorCode));
}

void S_PauseMusic(bool paused)
{
    if (MusicPaused == paused || (MusicIsWaveform && MusicVoice < 0))
        return;

    MusicPaused = paused;

    if (REALITY && g_musicIndex == MUS_INTRO)
    {
        RT_PauseSong(paused);
        return;
    }

    if (MusicIsWaveform)
    {
        FX_PauseVoice(MusicVoice, paused);
        return;
    }

    if (paused)
        MUSIC_Pause();
    else
        MUSIC_Continue();
}

void S_PauseSounds(bool paused)
{
    if (SoundPaused == paused)
        return;

    SoundPaused = paused;

    for (int i = 0; i <= g_highestSoundIdx; ++i)
    {
        for (auto & voice : g_sounds[i].voices)
            if (voice.id > 0)
                FX_PauseVoice(voice.id, paused);
    }
}



void S_MusicVolume(int32_t volume)
{
    if (MusicIsWaveform && MusicVoice >= 0)
        FX_SetPan(MusicVoice, volume, volume, volume);

    MUSIC_SetVolume(volume);
}

void S_RestartMusic(void)
{
    if (RR)
    {
        S_EnsureRRMusic();
        return;
    }
    if (ud.recstat != 2 && g_player[myconnectindex].ps->gm&MODE_GAME)
    {
        S_PlayLevelMusicOrNothing(g_musicIndex);
    }
    else
    {
        S_PlaySpecialMusicOrNothing(MUS_INTRO);
    }
}

void S_MenuSound(void)
{
    static int SoundNum;
    int const menusnds[] = {
        LASERTRIP_EXPLODE, DUKE_GRUNT,       DUKE_LAND_HURT,   CHAINGUN_FIRE, SQUISHED,      KICK_HIT,
        PISTOL_RICOCHET,   PISTOL_BODYHIT,   PISTOL_FIRE,      SHOTGUN_FIRE,  BOS1_WALK,     RPG_EXPLODE,
        PIPEBOMB_BOUNCE,   PIPEBOMB_EXPLODE, NITEVISION_ONOFF, RPG_SHOOT,     SELECT_WEAPON,
    };
    int s = RR ? 390 : (REALITY ? 0xaa : menusnds[SoundNum++ % ARRAY_SIZE(menusnds)]);
    if (s != -1)
        S_PlaySound(s);
}

// The two retail .inst files are single-image CUE sheets with a data track
// followed by nine CD audio tracks. Only open the known companion image.
static bool S_GetDiscTrack(const char *sheet, const char *image, int track, int64_t size, int &start, int &length)
{
    constexpr int sector = 2352;
    if (track < 2 || track > 10 || size <= 0 || size > INT32_MAX || size % sector)
        return false;

    auto const file = kopen4load(sheet, 0);
    if (file == buildvfs_kfd_invalid)
        return false;

    char text[4096];
    auto const len = kfilelength(file);
    bool const ok = len > 0 && len < (int)sizeof(text) && kread(file, text, len) == len;
    kclose(file);
    if (!ok)
        return false;
    text[len] = 0;

    char *next = nullptr;
    char *line = Bstrtoken(text, "\r\n", &next, 1);
    char name[64], type[16];
    if (!line || sscanf(line, " FILE \"%63[^\"]\" %15s", name, type) != 2 ||
        Bstrcasecmp(name, image) || Bstrcasecmp(type, "BINARY"))
        return false;

    int offsets[12] = {};
    for (int i = 1; i <= 10; ++i)
    {
        int number, m, s, f;
        line = Bstrtoken(nullptr, "\r\n", &next, 1);
        if (!line || sscanf(line, " TRACK %2d %15s", &number, type) != 2 || number != i ||
            Bstrcasecmp(type, i == 1 ? "MODE1/2352" : "AUDIO"))
            return false;

        line = Bstrtoken(nullptr, "\r\n", &next, 1);
        if (!line || sscanf(line, " INDEX 01 %2d:%2d:%2d", &m, &s, &f) != 3 ||
            m < 0 || (unsigned)s >= 60 || (unsigned)f >= 75)
            return false;

        offsets[i] = ((m * 60 + s) * 75 + f) * sector;
        if (offsets[i] >= size || (i == 1 ? offsets[i] != 0 : offsets[i] <= offsets[i-1]))
            return false;
    }
    if (Bstrtoken(nullptr, "\r\n", &next, 1))
        return false;
    offsets[11] = (int)size;
    start = offsets[track];
    length = offsets[track+1] - start;
    return true;
}

// The game thread reads the image. The mixer owns each block until its next
// callback, so even a slow read never blocks the audio thread.
static struct
{
    buildvfs_kfd file = buildvfs_kfd_invalid;
    int remaining, write, read;
    bool playing;
    std::atomic<unsigned> queued{0};
    struct Block
    {
        int16_t samples[16384 * 2];
        unsigned frames;
    } blocks[6];
} rrDisc;

static void S_BufferDiscMusic()
{
    while (rrDisc.file != buildvfs_kfd_invalid && rrDisc.queued.load() < ARRAY_SIZE(rrDisc.blocks))
    {
        auto &block = rrDisc.blocks[rrDisc.write];
        int const bytes = min(rrDisc.remaining, (int)sizeof(block.samples));
        if (bytes == 0 || kread(rrDisc.file, block.samples, bytes) != bytes)
        {
            // A zero-length block ends playback after the queued audio drains.
            kclose(rrDisc.file);
            rrDisc.file = buildvfs_kfd_invalid;
            block.frames = 0;
        }
        else
        {
            rrDisc.remaining -= bytes;
            block.frames = bytes / 4;
#if B_BIG_ENDIAN
            for (unsigned i = 0; i < block.frames * 2; ++i)
                block.samples[i] = B_LITTLE16(block.samples[i]);
#endif
        }
        rrDisc.write = (rrDisc.write + 1) % ARRAY_SIZE(rrDisc.blocks);
        ++rrDisc.queued;
    }
}

static void S_FeedDiscMusic(const char **ptr, uint32_t *length, void *)
{
    if (rrDisc.playing)
    {
        rrDisc.read = (rrDisc.read + 1) % ARRAY_SIZE(rrDisc.blocks);
        --rrDisc.queued;
    }
    rrDisc.playing = rrDisc.queued.load() != 0;
    if (!rrDisc.playing)
    {
        static int16_t const silence[512 * 2] = {};
        *ptr = (const char *)silence;
        *length = 512;
        return;
    }
    auto const &block = rrDisc.blocks[rrDisc.read];
    *ptr = (const char *)block.samples;
    *length = block.frames;
}

static bool S_PlayDiscMusic(int track)
{
    char const *image = RRRA ? "RRRAGAIN.gog" : "REDNECK.gog";
    char const *sheet = RRRA ? "RRRAGAIN.inst" : "REDNECK.inst";
    auto const file = kopen4load(image, 0);
    if (file == buildvfs_kfd_invalid)
        return false;

    int start, length;
    if (!S_GetDiscTrack(sheet, image, track, kfilelength(file), start, length) || klseek(file, start, SEEK_SET) != start)
    {
        kclose(file);
        return false;
    }

    rrDisc.file = file;
    rrDisc.remaining = length;
    rrDisc.read = rrDisc.write = 0;
    rrDisc.queued = 0;
    rrDisc.playing = false;
    S_BufferDiscMusic();
    if (!rrDisc.blocks[0].frames)
        return false;

    int const volume = ud.config.MusicVolume;
    int const voice = FX_StartDemandFeedPlayback(S_FeedDiscMusic, 16, 2, 44100, 0, volume, volume, volume,
                                                  FX_MUSIC_PRIORITY, fix16_one, MUSIC_ID, nullptr);
    if (voice <= FX_Ok)
    {
        S_StopMusic();
        return false;
    }
    MusicVoice = voice;
    MusicIsWaveform = 1;
    g_musicSize = length;
    OSD_Printf("Playing track %02d from %s\n", track, image);
    return true;
}

// Takes ownership of the encoded file, including on playback failure.
static int S_PlayMusicBuffer(char *MyMusicPtr, int MyMusicSize, int loop)
{
    if (!Bmemcmp(MyMusicPtr, "MThd", 4))
    {
        if (REALITY && g_musicIndex == MUS_INTRO)
            RT_StopSong();

        int32_t retval = MUSIC_PlaySong(MyMusicPtr, MyMusicSize, loop);

        if (retval != MUSIC_Ok)
        {
            ALIGNED_FREE_AND_NULL(MyMusicPtr);
            return 5;
        }

        if (MusicIsWaveform && MusicVoice >= 0)
        {
            FX_StopSound(MusicVoice);
            MusicVoice = -1;
        }

        MusicIsWaveform = 0;
        ALIGNED_FREE_AND_NULL(MusicPtr);
        MusicPtr    = MyMusicPtr;
        g_musicSize = MyMusicSize;
    }
    else
    {
        if (REALITY && g_musicIndex == MUS_INTRO)
            RT_StopSong();

        int MyMusicVoice = FX_Play(MyMusicPtr, MyMusicSize, loop ? 0 : -1, 0, 0, ud.config.MusicVolume, ud.config.MusicVolume, ud.config.MusicVolume,
                                   FX_MUSIC_PRIORITY, fix16_one, MUSIC_ID);

        if (MyMusicVoice <= FX_Ok)
        {
            ALIGNED_FREE_AND_NULL(MyMusicPtr);
            return 5;
        }

        if (MusicIsWaveform && MusicVoice >= 0)
            FX_StopSound(MusicVoice);

        MUSIC_StopSong();

        MusicVoice      = MyMusicVoice;
        MusicIsWaveform = 1;
        ALIGNED_FREE_AND_NULL(MusicPtr);
        MusicPtr    = MyMusicPtr;
        g_musicSize = MyMusicSize;
    }

    return 0;
}

static int S_PlayMusic(const char *fn, int loop, int discTrack = 0)
{
    if (!ud.config.MusicToggle)
        return 0;

    if (fn == NULL)
        return 1;

    int32_t fp = S_OpenAudio(fn, 0, 1);
    if (EDUKE32_PREDICT_FALSE(fp < 0))
    {
        if (discTrack && !DEER && S_PlayDiscMusic(discTrack))
            return 0;
        OSD_Printf(OSD_ERROR "S_PlayMusic(): error: can't open \"%s\" for playback!\n",fn);
        return 2;
    }

    int32_t MusicLen = kfilelength(fp);

    if (EDUKE32_PREDICT_FALSE(MusicLen < 4))
    {
        OSD_Printf(OSD_ERROR "S_PlayMusic(): error: empty music file \"%s\"\n", fn);
        kclose(fp);
        return 3;
    }

    char * MyMusicPtr = (char *)Xaligned_alloc(16, MusicLen);
    int MyMusicSize = kread(fp, MyMusicPtr, MusicLen);

    if (EDUKE32_PREDICT_FALSE(MyMusicSize != MusicLen))
    {
        OSD_Printf(OSD_ERROR "S_PlayMusic(): error: read %d bytes from \"%s\", expected %d\n",
                   MyMusicSize, fn, MusicLen);
        kclose(fp);
        ALIGNED_FREE_AND_NULL(MyMusicPtr);
        return 4;
    }

    kclose(fp);

    return S_PlayMusicBuffer(MyMusicPtr, MyMusicSize, loop);
}

static void S_SetMusicIndex(unsigned int m)
{
    g_musicIndex = m;
    ud.music_episode = m / MAXLEVELS;
    ud.music_level   = m % MAXLEVELS;
}

bool S_TryPlayLevelMusic(unsigned int m)
{
    if (RR)
        return 1;
    char const * musicfn = g_mapInfo[m].musicfn;

    if (musicfn != NULL)
    {
        if (!S_PlayMusic(musicfn, 1))
        {
            S_SetMusicIndex(m);
            return false;
        }
    }

    return true;
}

void S_PlayLevelMusicOrNothing(unsigned int m)
{
    if (S_TryPlayLevelMusic(m))
    {
        S_StopMusic();
        S_SetMusicIndex(m);
    }
}

int S_TryPlaySpecialMusic(unsigned int m)
{
    if (REALITY && m == MUS_INTRO)
    {
        if (g_musicIndex != MUS_INTRO)
            S_StopMusic();
        if (ud.config.MusicToggle)
            RT_PlaySong();
        S_SetMusicIndex(m);
        return 0;
    }
    if (RR)
        return 1;
    char const * musicfn = g_mapInfo[m].musicfn;
    if (musicfn != NULL)
    {
        if (!S_PlayMusic(musicfn, 1))
        {
            S_SetMusicIndex(m);
            return 0;
        }
    }

    return 1;
}

// The VFS shares state with the game. Read ahead on the main thread, at
// most once per frame interval, and keep only one compressed track.
static struct
{
    int track, length, filled;
    uint32_t lastRead;
    buildvfs_kfd file = buildvfs_kfd_invalid;
    char *data;
} nextTrack;

static void S_ClearNextTrack()
{
    if (nextTrack.file != buildvfs_kfd_invalid)
        kclose(nextTrack.file);
    ALIGNED_FREE_AND_NULL(nextTrack.data);
    nextTrack = {};
}

static void S_BufferNextTrack()
{
    if (!nextTrack.track || !ud.config.MusicToggle || MusicPaused ||
        (nextTrack.data && nextTrack.filled == nextTrack.length))
        return;

    uint32_t const now = timerGetTicks();
    if (now - nextTrack.lastRead < 16)
        return;
    nextTrack.lastRead = now;

    if (!nextTrack.data)
    {
        char name[16];
        Bsprintf(name, "track%.2d.ogg", nextTrack.track);
        nextTrack.file = S_OpenAudio(name, 0, 1);
        if (nextTrack.file == buildvfs_kfd_invalid)
            return S_ClearNextTrack();
        nextTrack.length = kfilelength(nextTrack.file);
        if (nextTrack.length < 4 || nextTrack.length > 64 * 1024 * 1024)
            return S_ClearNextTrack();
        nextTrack.data = (char *)Xaligned_alloc(16, nextTrack.length);
    }

    int const chunk = min(128 * 1024, nextTrack.length - nextTrack.filled);
    if (kread(nextTrack.file, nextTrack.data + nextTrack.filled, chunk) != chunk)
        return S_ClearNextTrack();
    nextTrack.filled += chunk;
    if (nextTrack.filled == nextTrack.length)
    {
        kclose(nextTrack.file);
        nextTrack.file = buildvfs_kfd_invalid;
    }
}

void S_PlayRRMusic(int newTrack)
{
    if (!RR)
        return;
    g_cdTrack = newTrack != -1 ? newTrack : g_cdTrack+1;
    if (newTrack != 10 && (g_cdTrack > 9 || g_cdTrack < 2))
        g_cdTrack = 2;

    char *ready = nullptr;
    int const length = nextTrack.length;
    if (ud.config.MusicToggle && nextTrack.track == g_cdTrack && nextTrack.filled == length)
    {
        ready = nextTrack.data;
        nextTrack.data = nullptr;
    }
    S_StopMusic();
    char fileName[16];
    Bsprintf(fileName, "track%.2d.ogg", g_cdTrack);
    int const result = ready ? S_PlayMusicBuffer(ready, length, 0) : S_PlayMusic(fileName, 0, g_cdTrack);
    if (!result && MusicPtr && MusicIsWaveform && g_cdTrack != 10)
        nextTrack.track = g_cdTrack == 9 ? 2 : g_cdTrack + 1;
}

// Restore a stopped radio without skipping the selected track or restarting
// a voice already playing. A fresh session starts on the first normal track.
void S_EnsureRRMusic()
{
    if (!RR || !ud.config.MusicToggle)
        return;

    if (MusicIsWaveform && MusicVoice >= 0 && FX_SoundActive(MusicVoice))
        S_PauseMusic(false);
    else
        S_PlayRRMusic(g_cdTrack >= 2 && g_cdTrack <= 9 ? g_cdTrack : 2);
}

void S_PlaySpecialMusicOrNothing(unsigned int m)
{
    if (S_TryPlaySpecialMusic(m))
    {
        S_StopMusic();
        S_SetMusicIndex(m);
    }
}

int32_t S_GetMusicPosition(void)
{
    int32_t position = 0;

    if (MusicIsWaveform)
        FX_GetPosition(MusicVoice, &position);

    return position;
}

void S_SetMusicPosition(int32_t position)
{
    if (MusicIsWaveform)
        FX_SetPosition(MusicVoice, position);
}

void S_StopMusic(void)
{
    S_ClearNextTrack();
    MusicPaused = 0;

    if (REALITY && g_musicIndex == MUS_INTRO)
    {
        RT_StopSong();
        return;
    }

    if (MusicIsWaveform && MusicVoice >= 0)
    {
        FX_StopSound(MusicVoice);
        MusicVoice = -1;
        MusicIsWaveform = 0;
    }

    if (rrDisc.file != buildvfs_kfd_invalid)
    {
        kclose(rrDisc.file);
        rrDisc.file = buildvfs_kfd_invalid;
    }
    MUSIC_StopSong();

    ALIGNED_FREE_AND_NULL(MusicPtr);
    g_musicSize = 0;
}

void S_Cleanup(void)
{
    S_BufferNextTrack();
    S_BufferDiscMusic();
    static uint32_t ldnum;
    uint32_t const odnum = dnum;

    while (ldnum < odnum)
    {
        uint32_t num = dq[ldnum++ & (DQSIZE - 1)];

        // negative index is RTS playback
        if ((int32_t)num < 0)
        {
            if (rts_lumplockbyte[-(int32_t)num] >= 200)
                rts_lumplockbyte[-(int32_t)num]--;
            continue;
        }

        // num + (MAXSOUNDS*MAXSOUNDINSTANCES) is a sound played globally
        // for which there was no open slot to keep track of the voice
        if (num >= (MAXSOUNDS*MAXSOUNDINSTANCES))
        {
            --g_soundlocks[num-(MAXSOUNDS*MAXSOUNDINSTANCES)];
            continue;
        }

        RT_FreeSoundSlotId(num);

        int const vidx = num & (MAXSOUNDINSTANCES - 1);

        num = (num - vidx) / MAXSOUNDINSTANCES;

        auto &snd   = g_sounds[num];
        auto &voice = g_sounds[num].voices[vidx];

        int const spriteNum = voice.owner;

        if (EDUKE32_PREDICT_FALSE(snd.num > MAXSOUNDINSTANCES))
            OSD_Printf(OSD_ERROR "S_Cleanup(): num exceeds MAXSOUNDINSTANCES! g_sounds[%d].num %d wtf?\n", num, snd.num);

        if (snd.num > 0)
            --snd.num;

        // MUSICANDSFX uses t_data[0] to control restarting the sound
        // CLEAR_SOUND_T0
        if (spriteNum != -1 && S_IsAmbientSFX(spriteNum) && sector[SECT(spriteNum)].lotag < 3)  // ST_2_UNDERWATER
            actor[spriteNum].t_data[0] = 0;

        voice.owner = -1;
        voice.id    = 0;
        voice.dist  = UINT16_MAX;
        voice.clock = 0;

        --g_soundlocks[num];
    }
}

// Choose at playback time, since sound precaching precedes episode selection.
// Keep the original cache handles intact when the user switches episodes.
struct SoundClip { char *ptr; int32_t size; };
static SoundClip S_VoiceClip(int num, int episode)
{
    auto const &snd = g_sounds[num];
    SoundClip const normal = { snd.ptr, snd.siz };
    if (!WORLDTOUR || !g_worldTourVoice || !(snd.m & SF_TALK) || (g_worldTourVoice == 1 && episode == 4))
        return normal;

    static std::unordered_map<int, std::vector<char>> clips;
    auto const entry = clips.emplace(num, std::vector<char>());
    auto &clip = entry.first->second;
    if (entry.second)
    {
        auto *base = Bstrrchr(snd.filename, '\\');
        if (!base) base = Bstrrchr(snd.filename, '/');
        char path[BMAX_PATH];
        if ((unsigned)Bsnprintf(path, sizeof(path), "sound/Legacy_DukeTalk_OGG/%s",
                                base ? base + 1 : snd.filename) >= sizeof(path))
            return normal;
        int const fp = S_OpenAudio(path, g_loadFromGroupOnly, 0);
        if (fp >= 0)
        {
            int const size = kfilelength(fp);
            if (size > 0 && size < 16*1024*1024)
            {
                clip.resize(size);
                if (kread(fp, clip.data(), size) != size) clip.clear();
            }
            kclose(fp);
        }
    }
    return clip.empty() ? normal : SoundClip{ clip.data(), (int32_t)clip.size() };
}

// returns number of bytes read
int32_t S_LoadSound(int num)
{
    if ((unsigned)num > (unsigned)g_highestSoundIdx)
        return 0;

    if (g_sounds[num].filename == NULL)
    {
        if (REALITY)
            return RT_LoadSound(num);
        return 0;
    }

    auto &snd = g_sounds[num];

    int32_t fp = S_OpenAudio(snd.filename, g_loadFromGroupOnly, 0);

    if (EDUKE32_PREDICT_FALSE(fp == -1))
    {
        OSD_Printf(OSDTEXT_RED "Sound %s(#%d) not found!\n", snd.filename, num);
        return 0;
    }

    int32_t l = kfilelength(fp);
    g_soundlocks[num] = 200;
    snd.siz = l;
    g_cache.allocateBlock((intptr_t *)&snd.ptr, l, (char *)&g_soundlocks[num]);
    l = kread(fp, snd.ptr, l);
    kclose(fp);

    return l;
}

void S_PrecacheSounds(void)
{
    for (int32_t i = 0, j = 0; i <= g_highestSoundIdx; ++i)
        if (g_sounds[i].ptr == 0)
        {
            j++;
            if ((j&7) == 0)
                G_HandleAsync();

            S_LoadSound(i);
        }
}

static inline int S_GetPitch(int num)
{
    auto const &snd   = g_sounds[num];
    int const   range = klabs(snd.pe - snd.ps);

    return (range == 0) ? snd.ps : min(snd.ps, snd.pe) + wrand() % range;
}

static int S_TakeSlot(int soundNum)
{
    S_Cleanup();

    uint16_t dist  = 0;
    uint16_t clock = 0;

    int bestslot = 0;
    int slot     = 0;

    auto &snd = g_sounds[soundNum];

    while (slot < MAXSOUNDINSTANCES && snd.voices[slot].id > 0)
    {
        auto &voice = snd.voices[slot];

        if (voice.dist > dist || (voice.dist == dist && voice.clock > clock))
        {
            clock = voice.clock;
            dist  = voice.dist;

            bestslot = slot;
        }

        slot++;
    }

    if (slot != MAXSOUNDINSTANCES)
        return slot;

    if (FX_SoundActive(snd.voices[bestslot].id))
        FX_StopSound(snd.voices[bestslot].id);

    dq[dnum++ & (DQSIZE-1)] = (soundNum * MAXSOUNDINSTANCES) + bestslot;
    S_Cleanup();

    return bestslot;
}

static int S_GetSlot(int soundNum)
{
    int slot = 0;

    while (slot < MAXSOUNDINSTANCES && g_sounds[soundNum].voices[slot].id > 0)
        slot++;

    return slot == MAXSOUNDINSTANCES ? S_TakeSlot(soundNum) : slot;
}

static inline int S_GetAngle(int ang, const vec3_t *cam, const vec3_t *pos)
{
    return (2048 + ang - getangle(cam->x - pos->x, cam->y - pos->y)) & 2047;
}

static bool S_CalcDistAndAng(int32_t spriteNum, int32_t soundNum, int32_t sectNum, int32_t angle,
                                const vec3_t *cam, const vec3_t *pos,
                                int32_t *distPtr, int32_t *angPtr)
{
    int32_t sndang = 0, sndist = 0;
    bool explosion = false;

    if (PN(spriteNum) == APLAYER && P_Get(spriteNum) == screenpeek)
        goto sound_further_processing;

    sndang = S_GetAngle(angle, cam, pos);
    sndist = FindDistance3D(cam->x-pos->x, cam->y-pos->y, (cam->z-pos->z));

#ifdef SPLITSCREEN_MOD_HACKS
    if (g_fakeMultiMode==2)
    {
        // HACK for splitscreen mod: take the min of sound distances
        // to 1st and 2nd player.

        if (PN(spriteNum) == APLAYER && P_Get(spriteNum) == 1)
        {
            sndist = sndang = 0;
            goto sound_further_processing;
        }

        {
            const vec3_t *cam2 = &g_player[1].ps->pos;
            int32_t sndist2 = FindDistance3D(cam2->x-pos->x, cam2->y-pos->y, (cam2->z-pos->z));

            if (sndist2 < sndist)
            {
                cam = cam2;
                sectNum = g_player[1].ps->cursectnum;
                angle = g_player[1].ps->ang;

                sndist = sndist2;
                sndang = S_GetAngle(angle, cam, pos);
            }
        }
    }
#endif

    if ((g_sounds[soundNum].m & SF_GLOBAL) == 0 && S_IsAmbientSFX(spriteNum) && (sector[SECT(spriteNum)].lotag&0xff) < 9)  // ST_9_SLIDING_ST_DOOR
        sndist = divscale14(sndist, SHT(spriteNum)+1);

sound_further_processing:
    sndist += g_sounds[soundNum].vo;
    if (sndist < 0)
        sndist = 0;

    if ((unsigned)sectNum >= (unsigned)numsectors || (unsigned)SECT(spriteNum) >= (unsigned)numsectors
        || (sndist && PN(spriteNum) != MUSICANDSFX
        && !cansee(cam->x, cam->y, cam->z - (24 << 8), sectNum, SX(spriteNum), SY(spriteNum), SZ(spriteNum) - (24 << 8), SECT(spriteNum))))
        sndist += sndist>>(RR?2:5);

    switch (DYNAMICSOUNDMAP(soundNum))
    {
        case PIPEBOMB_EXPLODE__STATIC:
        case LASERTRIP_EXPLODE__STATIC:
        case RPG_EXPLODE__STATIC:
            explosion = true;
            if (sndist > 6144)
                sndist = 6144;
            break;
    }

    if ((g_sounds[soundNum].m & SF_GLOBAL) || sndist < ((255-LOUDESTVOLUME) << 6))
        sndist = ((255-LOUDESTVOLUME) << 6);

    *distPtr = sndist;
    *angPtr  = sndang;

    return explosion;
}

int S_PlaySound3D(int num, int spriteNum, const vec3_t *pos)
{
    int32_t j;

    if (!ud.config.SoundToggle) // check that the user returned -1, but only if -1 wasn't playing already (in which case, warn)
        return -1;

    int const sndNum = num;
    sound_t & snd    = g_sounds[sndNum];

    if (EDUKE32_PREDICT_FALSE((unsigned) sndNum > (unsigned) g_highestSoundIdx || (!(snd.m & SF_REALITY_INTERNAL) && snd.filename == NULL) || snd.ptr == NULL))
    {
        OSD_Printf("WARNING: invalid sound #%d\n", num);
        return -1;
    }

    const DukePlayer_t *const pPlayer = g_player[myconnectindex].ps;

    if (((snd.m & SF_ADULT) && ud.lockout) || (unsigned)spriteNum >= MAXSPRITES || (pPlayer->gm & MODE_MENU) || !FX_VoiceAvailable(snd.pr)
        || (pPlayer->timebeforeexit > 0 && pPlayer->timebeforeexit <= GAMETICSPERSEC * 3))
        return -1;

    if (snd.m & SF_DTAG)  // Duke-Tag sound
    {
        S_PlaySound(sndNum);
        return 0;
    }

    // Duke talk
    if (snd.m & SF_TALK)
    {
        if ((g_netServer || ud.multimode > 1) && PN(spriteNum) == APLAYER && P_Get(spriteNum) != screenpeek) // other player sound
        {
            if ((ud.config.VoiceToggle & 4) != 4)
                return -1;
        }
        else if ((ud.config.VoiceToggle & 1) != 1)
            return -1;

        // don't play if any Duke talk sounds are already playing
        for (j = 0; j <= g_highestSoundIdx; ++j)
            if ((g_sounds[j].m & SF_TALK) && g_sounds[j].num > 0)
                return -1;
    }

    int32_t    sndist, sndang;
    int const  explosionp = S_CalcDistAndAng(spriteNum, sndNum, CAMERA(sect), fix16_to_int(CAMERA(q16ang)), &CAMERA(pos), pos, &sndist, &sndang);
    int        pitch      = S_GetPitch(sndNum);
    auto const pOther     = g_player[screenpeek].ps;

#ifdef SPLITSCREEN_MOD_HACKS
    if (g_fakeMultiMode==2)
    {
        // splitscreen HACK
        if (g_player[1].ps->i == spriteNum)
            pOther = g_player[1].ps;
}
#endif

    if (pOther->sound_pitch)
        pitch += pOther->sound_pitch;

    if (explosionp)
    {
        if (pOther->cursectnum > -1 && sector[pOther->cursectnum].lotag == ST_2_UNDERWATER)
            pitch -= 1024;
    }
    else
    {
        if (!REALITY && sndist > 32767 && PN(spriteNum) != MUSICANDSFX && (snd.m & (SF_LOOP|SF_MSFX)) == 0)
            return -1;

        if (pOther->cursectnum > -1 && sector[pOther->cursectnum].lotag == ST_2_UNDERWATER
            && (snd.m & SF_TALK) == 0)
            pitch = -768;
    }

    if (snd.num > 0 && PN(spriteNum) != MUSICANDSFX)
        S_StopEnvSound(sndNum, spriteNum);

    if (++g_soundlocks[sndNum] < 200)
        g_soundlocks[sndNum] = 200;

    int const sndSlot = S_GetSlot(sndNum);

    if (sndSlot >= MAXSOUNDINSTANCES)
    {
        g_soundlocks[sndNum]--;
        return -1;
    }

    int const repeatp = (snd.m & SF_LOOP);

    if (repeatp && (snd.m & SF_ONEINST_INTERNAL) && snd.num > 0)
    {
        g_soundlocks[sndNum]--;
        return -1;
    }

    int voice = FX_Ok;
    if (REALITY && (snd.m & SF_REALITY_INTERNAL))
    {
        auto rtsnd = RT_FindSoundSlot(sndNum, (sndNum * MAXSOUNDINSTANCES) + sndSlot);
        if (rtsnd)
        {
            voice = FX_StartDemandFeedPlayback3D(RT_SoundDecodeEnv, 16, 1, rt_soundrate[sndNum] + pitch, 0, sndang >> 4, sndist >> 6,
                                                 snd.pr, snd.volume, (sndNum * MAXSOUNDINSTANCES) + sndSlot, rtsnd);
            if (voice <= FX_Ok)
                RT_FreeSoundSlot(rtsnd);
        }
    }
    else
    {
        auto const clip = S_VoiceClip(sndNum, ud.volume_number);
        voice = FX_Play3D(clip.ptr, clip.size, repeatp ? FX_LOOP : FX_ONESHOT, pitch, sndang >> 4, sndist >> 6,
                          snd.pr, snd.volume, (sndNum * MAXSOUNDINSTANCES) + sndSlot);
    }

    if (voice <= FX_Ok)
    {
        g_soundlocks[sndNum]--;
        return -1;
    }

    snd.num++;
    snd.voices[sndSlot].owner = spriteNum;
    snd.voices[sndSlot].id    = voice;
    snd.voices[sndSlot].dist  = sndist >> 6;
    snd.voices[sndSlot].clock = 0;

    return voice;
}

int S_PlaySound(int num, int episode)
{
    int sndnum;

    if (!ud.config.SoundToggle) // check that the user returned -1, but only if -1 wasn't playing already (in which case, warn)
        return -1;

    sound_t & snd = g_sounds[num];

    if (EDUKE32_PREDICT_FALSE((unsigned)num > (unsigned)g_highestSoundIdx || (!(snd.m & SF_REALITY_INTERNAL) && snd.filename == NULL) || snd.ptr == NULL))
    {
        OSD_Printf("WARNING: invalid sound #%d\n",num);
        return -1;
    }

    if ((!(ud.config.VoiceToggle & 1) && (snd.m & SF_TALK)) || ((snd.m & SF_ADULT) && ud.lockout) || !FX_VoiceAvailable(snd.pr))
        return -1;

    int const pitch = S_GetPitch(num);

    if (++g_soundlocks[num] < 200)
        g_soundlocks[num] = 200;

    sndnum = S_GetSlot(num);

    if (sndnum >= MAXSOUNDINSTANCES)
    {
        g_soundlocks[num]--;
        return -1;
    }

    int voice = FX_Ok;
    
    if (REALITY && (snd.m & SF_REALITY_INTERNAL))
    {
        auto rtsnd = RT_FindSoundSlot(num, (num * MAXSOUNDINSTANCES) + sndnum);
        if (rtsnd)
        {
            voice = (snd.m & SF_LOOP) ? FX_StartDemandFeedPlayback(RT_SoundDecodeEnv, 16, 1, rt_soundrate[num] + pitch, 0, LOUDESTVOLUME, LOUDESTVOLUME,
                                                                   LOUDESTVOLUME, snd.pr, snd.volume, (num * MAXSOUNDINSTANCES) + sndnum, rtsnd)
                                      : FX_StartDemandFeedPlayback3D(RT_SoundDecodeEnv, 16, 1, rt_soundrate[num] + pitch, 0, 0, 255 - LOUDESTVOLUME, snd.pr, snd.volume,
                                                                     (num * MAXSOUNDINSTANCES) + sndnum, rtsnd);
            if (voice <= FX_Ok)
                RT_FreeSoundSlot(rtsnd);
        }
    }
    else
    {
        auto const clip = S_VoiceClip(num, episode < 0 ? ud.volume_number : episode);
        voice = (snd.m & SF_LOOP) ? FX_Play(clip.ptr, clip.size, 0, -1, pitch, LOUDESTVOLUME, LOUDESTVOLUME,
                                            LOUDESTVOLUME, snd.pr, snd.volume, (num * MAXSOUNDINSTANCES) + sndnum)
                                  : FX_Play3D(clip.ptr, clip.size, FX_ONESHOT, pitch, 0, 255 - LOUDESTVOLUME, snd.pr, snd.volume,
                                              (num * MAXSOUNDINSTANCES) + sndnum);
    }

    if (voice <= FX_Ok)
    {
        g_soundlocks[num]--;
        return -1;
    }

    snd.num++;
    snd.voices[sndnum].owner = -1;
    snd.voices[sndnum].id    = voice;
    snd.voices[sndnum].dist  = 255 - LOUDESTVOLUME;
    snd.voices[sndnum].clock = 0;

    return voice;
}

int A_PlaySound(int soundNum, int spriteNum)
{
    if (EDUKE32_PREDICT_FALSE((unsigned)soundNum > (unsigned)g_highestSoundIdx)) return -1;

    return (unsigned)spriteNum >= MAXSPRITES ? S_PlaySound(soundNum) :
        S_PlaySound3D(soundNum, spriteNum, (vec3_t *)&sprite[spriteNum]);
}

void S_StopEnvSound(int32_t num, int32_t i)
{
    if (EDUKE32_PREDICT_FALSE((unsigned)num > (unsigned)g_highestSoundIdx) || g_sounds[num].num <= 0)
        return;

    int32_t j;

    do
    {
        for (j=0; j<MAXSOUNDINSTANCES; ++j)
        {
            if ((i == -1 && g_sounds[num].voices[j].id > FX_Ok) || (i != -1 && g_sounds[num].voices[j].owner == i))
            {
#ifdef DEBUGGINGAIDS
                if (EDUKE32_PREDICT_FALSE(i >= 0 && g_sounds[num].voices[j].id <= FX_Ok))
                    initprintf(OSD_ERROR "S_StopEnvSound(): bad voice %d for sound ID %d index %d!\n", g_sounds[num].voices[j].id, num, j);
                else
#endif
                if (g_sounds[num].voices[j].id > FX_Ok)
                {
                    FX_StopSound(g_sounds[num].voices[j].id);
                    S_Cleanup();
                    break;
                }
            }
        }
    }
    while (j < MAXSOUNDINSTANCES);
}

// Do not remove this or make it inline.
void S_StopAllSounds(void)
{
    FX_StopAllSounds();
}

void S_ChangeSoundPitch(int soundNum, int spriteNum, int pitchoffset)
{
    if ((unsigned)soundNum > (unsigned)g_highestSoundIdx || g_sounds[soundNum].num <= 0)
        return;

    for (auto &voice : g_sounds[soundNum].voices)
    {
        if ((spriteNum == -1 && voice.id > FX_Ok) || (spriteNum != -1 && voice.owner == spriteNum))
        {
            if (EDUKE32_PREDICT_FALSE(spriteNum >= 0 && voice.id <= FX_Ok))
                initprintf(OSD_ERROR "S_ChangeSoundPitch(): bad voice %d for sound ID %d!\n", voice.id, soundNum);
            else if (voice.id > FX_Ok && FX_SoundActive(voice.id))
            {
                if (g_sounds[spriteNum].m & SF_REALITY_INTERNAL)
                    FX_SetFrequency(voice.id, rt_soundrate[soundNum] + pitchoffset);
                else
                    FX_SetPitch(voice.id, pitchoffset);
            }
            break;
        }
    }
}

void S_Update(void)
{
    S_Cleanup();

    if ((g_player[myconnectindex].ps->gm & (MODE_GAME|MODE_DEMO)) == 0)
        return;

    if (RR && ud.config.MusicToggle && MusicIsWaveform && MusicVoice >= 0 && !FX_SoundActive(MusicVoice))
        S_PlayRRMusic();

    g_numEnvSoundsPlaying = 0;

    const vec3_t *c;
    int32_t ca,cs;

    if (ud.camerasprite == -1)
    {
        c = &CAMERA(pos);
        cs = CAMERA(sect);
        ca = fix16_to_int(CAMERA(q16ang));
    }
    else
    {
        c = (vec3_t *)&sprite[ud.camerasprite];
        cs = sprite[ud.camerasprite].sectnum;
        ca = sprite[ud.camerasprite].ang;
    }

    int       sndnum  = 0;
    int const highest = g_highestSoundIdx;

    do
    {
        if (g_sounds[sndnum].num == 0)
            continue;

        for (auto &voice : g_sounds[sndnum].voices)
        {
            int const spriteNum = voice.owner;

            if ((unsigned)spriteNum >= MAXSPRITES || voice.id <= FX_Ok || !FX_SoundActive(voice.id))
                continue;

            int32_t sndist, sndang;

            S_CalcDistAndAng(spriteNum, sndnum, cs, ca, c, (const vec3_t *)&sprite[spriteNum], &sndist, &sndang);

            if (S_IsAmbientSFX(spriteNum))
                g_numEnvSoundsPlaying++;

            // AMBIENT_SOUND
            FX_Pan3D(voice.id, sndang >> 4, sndist >> 6);
            voice.dist = sndist >> 6;
            voice.clock++;
        }
    } while (++sndnum <= highest);
}

void S_Callback(intptr_t num)
{
    if ((int32_t)num == MUSIC_ID)
        return;

    dq[dnum & (DQSIZE - 1)] = (uint32_t)num;
    dnum++;
}

void S_ClearSoundLocks(void)
{
#ifdef CACHING_DOESNT_SUCK
    int32_t i;
    int32_t const msp = g_highestSoundIdx;

    for (native_t i = 0; i < 11; ++i)
        if (rts_lumplockbyte[i] >= 200)
            rts_lumplockbyte[i] = 199;

    int32_t const msp = g_highestSoundIdx;

    for (native_t i = 0; i <= msp; ++i)
        if (g_soundlocks[i] >= 200)
            g_soundlocks[i] = 199;
#endif
}

bool A_CheckSoundPlaying(int spriteNum, int soundNum)
{
    if (EDUKE32_PREDICT_FALSE((unsigned)soundNum > (unsigned)g_highestSoundIdx)) return 0;

    if (g_sounds[soundNum].num > 0 && spriteNum >= 0)
    {
        for (auto &voice : g_sounds[soundNum].voices)
            if (voice.owner == spriteNum)
                return 1;
    }

    return (spriteNum == -1) ? (g_sounds[soundNum].num != 0) : 0;
}

// Check if actor <i> is playing any sound.
bool A_CheckAnySoundPlaying(int spriteNum)
{
    int const msp = g_highestSoundIdx;

    for (int j = 0; j <= msp; ++j)
    {
        for (auto &voice : g_sounds[j].voices)
            if (voice.owner == spriteNum)
                return 1;
    }

    return 0;
}

bool S_CheckSoundPlaying(int spriteNum, int soundNum)
{
    if (EDUKE32_PREDICT_FALSE((unsigned)soundNum > (unsigned)g_highestSoundIdx)) return 0;
    return (spriteNum == -1) ? (g_soundlocks[soundNum] > 200) : (g_sounds[soundNum].num != 0);
}
