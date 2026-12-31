
#include "compat.h"
#include "build.h"
#include "scriptfile.h"
#include "cache1d.h"
#include "kplib.h"
#include "baselayer.h"

#include "common.h"

#include "vfs.h"
#include "osd.h"
#include "pathutil.h"
#include "app_profile.h"
#ifndef _WIN32
#include <sys/file.h>
#include <fcntl.h>
#endif
#include "savedir.h"
#include "crc32.h"
#include "screenshot.h"
#ifdef USE_OPENGL
#include "texcache.h"
#endif

void PrintBuildInfo(void)
{
    buildprint(
        "Built ", s_buildTimestamp, ", "

#if defined __INTEL_COMPILER
        "ICC ", __INTEL_COMPILER / 100, ".", __INTEL_COMPILER % 100, " " __INTEL_COMPILER_BUILD_DATE " (" __VERSION__ ")"
#elif defined __clang__
        "clang "
# ifdef DEBUGGINGAIDS
        __clang_version__
# else
        , __clang_major__, ".", __clang_minor__, ".", __clang_patchlevel__,
# endif
#elif defined _MSC_VER
        "MSVC ",
# if defined _MSC_FULL_VER
            _MSC_FULL_VER / 10000000, ".", _MSC_FULL_VER % 10000000 / 100000, ".", _MSC_FULL_VER % 100000, ".", _MSC_BUILD,
# else
            _MSC_VER / 100, ".", _MSC_VER % 100,
# endif
#elif defined __GNUC__
        "GCC "
# ifdef DEBUGGINGAIDS
            __VERSION__
# else
            , __GNUC__, ".", __GNUC_MINOR__,
#  if defined __GNUC_PATCHLEVEL__
            ".", __GNUC_PATCHLEVEL__,
#  endif
# endif
#else
        "Unknown"
#endif
        ", "
#ifdef BITNESS64
        "64"
#else
        "32"
#endif
        "-bit"
#if B_BIG_ENDIAN == 1
        " big-endian"
#endif
        );

    // TODO: architecture, OS, maybe build and feature settings
}

// def/clipmap handling

// g_defNamePtr can ONLY point to a malloc'd block (length BMAX_PATH)
char *g_defNamePtr = NULL;

void clearDefNamePtr(void)
{
    Xfree(g_defNamePtr);
    // g_defNamePtr assumed to be assigned to right after
}

GrowArray<char *> g_defModules;

#ifdef HAVE_CLIPSHAPE_FEATURE
GrowArray<char *> g_clipMapFiles;
#endif

void G_AddDef(const char *buffer)
{
    clearDefNamePtr();
    g_defNamePtr = dup_filename(buffer);
    LOG_F(INFO, "Using .def file %s",g_defNamePtr);
}

void G_AddDefModule(const char *buffer)
{
    g_defModules.append(Xstrdup(buffer));
}

#ifdef HAVE_CLIPSHAPE_FEATURE
void G_AddClipMap(const char *buffer)
{
    g_clipMapFiles.append(Xstrdup(buffer));
}
#endif

//////////

int32_t getatoken(scriptfile *sf, const tokenlist *tl, int32_t ntokens)
{
    char *tok;
    int32_t i;

    if (!sf) return T_ERROR;
    tok = scriptfile_gettoken(sf);
    if (!tok) return T_EOF;

    for (i=ntokens-1; i>=0; i--)
    {
        if (!Bstrcasecmp(tok, tl[i].text))
            return tl[i].tokenid;
    }
    return T_ERROR;
}

//////////

int32_t G_CheckCmdSwitch(int32_t argc, char const * const * argv, const char *str)
{
    int32_t i;
    for (i=0; i<argc; i++)
    {
        if (str && !Bstrcasecmp(argv[i], str))
            return 1;
    }

    return 0;
}

// returns: 1 if file could be opened, 0 else
int32_t testkopen(const char *filename, char searchfirst)
{
    buildvfs_kfd fd = kopen4load(filename, searchfirst);
    if (fd != buildvfs_kfd_invalid)
        kclose(fd);
    return (fd != buildvfs_kfd_invalid);
}

// checks from path and in ZIPs, returns 1 if NOT found
int32_t check_file_exist(const char *fn)
{
    int32_t opsm = pathsearchmode;
    char *tfn;

    pathsearchmode = 1;
    if (findfrompath(fn,&tfn) < 0)
    {
        char buf[BMAX_PATH];

        Bstrcpy(buf,fn);
        kzfindfilestart(buf);
        if (!kzfindfile(buf))
        {
            LOG_F(ERROR, "File %s not found", fn);
            pathsearchmode = opsm;
            return 1;
        }
    }
    else Xfree(tfn);
    pathsearchmode = opsm;

    return 0;
}


//// FILE NAME / DIRECTORY LISTS ////
void fnlist_clearnames(fnlist_t *fnl)
{
    klistfree(fnl->finddirs);
    klistfree(fnl->findfiles);

    fnl->finddirs = fnl->findfiles = NULL;
    fnl->numfiles = fnl->numdirs = 0;
}

// dirflags, fileflags:
//  -1 means "don't get dirs/files",
//  otherwise ORed to flags for respective klistpath
int32_t fnlist_getnames(fnlist_t *fnl, const char *dirname, const char *pattern,
                        int32_t dirflags, int32_t fileflags)
{
    BUILDVFS_FIND_REC *r;

    fnlist_clearnames(fnl);

    if (dirflags != -1)
        fnl->finddirs = klistpath(dirname, "*", BUILDVFS_FIND_DIR|dirflags);
    if (fileflags != -1)
        fnl->findfiles = klistpath(dirname, pattern, BUILDVFS_FIND_FILE|fileflags);

    for (r=fnl->finddirs; r; r=r->next)
        fnl->numdirs++;
    for (r=fnl->findfiles; r; r=r->next)
        fnl->numfiles++;

    return 0;
}


////

// Copy FN to WBUF and append an extension if it's not there, which is checked
// case-insensitively.
// Returns: 1 if not all characters could be written to WBUF, 0 else.
int32_t maybe_append_ext(char *wbuf, int32_t wbufsiz, const char *fn, const char *ext)
{
    const int32_t slen=Bstrlen(fn), extslen=Bstrlen(ext);
    const int32_t haveext = (slen>=extslen && Bstrcasecmp(&fn[slen-extslen], ext)==0);

    Bassert((intptr_t)wbuf != (intptr_t)fn);  // no aliasing

    // If 'fn' has no extension suffixed, append one.
    return (Bsnprintf(wbuf, wbufsiz, "%s%s", fn, haveext ? "" : ext) >= wbufsiz);
}


int32_t ldist(const void *s1, const void *s2)
{
    auto sp1 = (vec2_t const *)s1;
    auto sp2 = (vec2_t const *)s2;
    return sepldist(sp1->x - sp2->x, sp1->y - sp2->y)
        + (enginecompatibilitymode != ENGINE_EDUKE32);
}

int32_t dist(const void *s1, const void *s2)
{
    auto sp1 = (vec3_t const *)s1;
    auto sp2 = (vec3_t const *)s2;
    return sepdist(sp1->x - sp2->x, sp1->y - sp2->y, sp1->z - sp2->z);
}

int32_t FindDistance2D(int32_t x, int32_t y)
{
    return sepldist(x, y);
}

int32_t FindDistance3D(int32_t x, int32_t y, int32_t z)
{
    return sepdist(x, y, z);
}


// Clear OSD background
void COMMON_clearbackground(int numcols, int numrows)
{
    UNREFERENCED_PARAMETER(numcols);

# ifdef USE_OPENGL
    if (videoGetRenderMode() >= REND_POLYMOST && in3dmode())
    {
//        glPushAttrib(GL_FOG_BIT);
        polymost_setFogEnabled(false);
        polymost_useColorOnly(true);

        polymostSet2dView();
        glColor4f(0.f, 0.f, 0.f, 0.67f);
        buildgl_setEnabled(GL_BLEND);
        glRecti(0, 0, xdim, 8*numrows+8);
        glColor4f(0.f, 0.f, 0.f, 1.f);
        glRecti(0, 8*numrows+4, xdim, 8*numrows+8);

//        glPopAttrib();
        polymost_useColorOnly(false);
        polymost_setFogEnabled(true);

        return;
    }
# endif

    CLEARLINES2D(0, min(ydim, numrows*8+8), blackcol*0x01010101);
}

#if defined _WIN32 && !defined EDUKE32_STANDALONE
# define NEED_SHLWAPI_H
# include "windows_inc.h"
# ifndef KEY_WOW64_64KEY
#  define KEY_WOW64_64KEY 0x0100
# endif
# ifndef KEY_WOW64_32KEY
#  define KEY_WOW64_32KEY 0x0200
# endif

int Paths_ReadRegistryValue(char const * const SubKey, char const * const Value, char * const Output, DWORD * OutputSize)
{
    // KEY_WOW64_32KEY gets us around Wow6432Node on 64-bit builds
    REGSAM const wow64keys[] = { KEY_WOW64_32KEY, KEY_WOW64_64KEY };

    for (auto &wow64key : wow64keys)
    {
        HKEY hkey;
        LONG keygood = RegOpenKeyEx(HKEY_LOCAL_MACHINE, NULL, 0, KEY_READ | wow64key, &hkey);

        if (keygood != ERROR_SUCCESS)
            continue;

        LONG retval = SHGetValueA(hkey, SubKey, Value, NULL, Output, OutputSize);

        RegCloseKey(hkey);

        if (retval == ERROR_SUCCESS)
            return 1;
    }

    return 0;
}
#endif

// A bare-bones "parser" for Valve's KeyValues VDF format.
// There is no guarantee this will function properly with ill-formed files (i.e. unbalanced or improper).
static void KeyValues_SkipWhitespace(char *& buf, char * const bufend)
{
    while (1)
    {
        while (buf < bufend && (buf[0] == ' ' || buf[0] == '\n' || buf[0] == '\r' || buf[0] == '\t'))
            ++buf;

        // comments
        if (buf + 2 < bufend && buf[0] == '/' && buf[1] == '/')
        {
            buf += 2;

            while (buf < bufend && buf[0] != '\n' && buf[0] != '\r')
                ++buf;

            continue;
        }

        break;
    }
}
static void KeyValues_SkipToEndOfNormalizedToken(char *& buf, char * const bufend)
{
    ++buf;
    while (buf < bufend && buf[0] != '\0')
        ++buf;
    while (buf < bufend && buf[0] == '\0')
        ++buf;
}
static void KeyValues_SkipToEndOfQuotedToken(char *& buf, char * const bufend)
{
    ++buf;
    while (buf < bufend)
    {
        if (buf + 2 < bufend && buf[0] == '\\' && buf[1] == '"')
            buf += 2;
        else if (buf[0] == '"')
        {
            ++buf;
            break;
        }
        else
            ++buf;
    }
}
static void KeyValues_SkipToEndOfUnquotedToken(char *& buf, char * const bufend)
{
    while (buf < bufend && buf[0] != ' ' && buf[0] != '\n' && buf[0] != '\r' && buf[0] != '\t' && buf[0] != '\0')
        ++buf;
}
static void KeyValues_SkipNextWhatever(char *& buf, char * const bufend)
{
    KeyValues_SkipWhitespace(buf, bufend);

    if (buf >= bufend)
        return;

    if (buf[0] == '{')
    {
        ++buf;

        do
            KeyValues_SkipNextWhatever(buf, bufend);
        while (buf < bufend && buf[0] != '}');

        if (buf < bufend)
            ++buf;
    }
    else if (buf[0] == '\0')
        KeyValues_SkipToEndOfNormalizedToken(buf, bufend);
    else if (buf[0] == '"')
        KeyValues_SkipToEndOfQuotedToken(buf, bufend);
    else if (buf[0] != '}')
        KeyValues_SkipToEndOfUnquotedToken(buf, bufend);

    KeyValues_SkipWhitespace(buf, bufend);
}
static char * KeyValues_NormalizeToken(char *& buf, char * const bufend)
{
    if (buf >= bufend)
        return bufend;

    char * token = buf;

    if (buf[0] == '"')
    {
        buf[0] = '\0';
        KeyValues_SkipToEndOfQuotedToken(buf, bufend);
        buf[-1] = '\0';

        ++token;

        // account for escape sequences
        const char * readseeker = token;
        char * writeseeker = token;
        while (readseeker < buf)
        {
            if (readseeker[0] == '\\')
                ++readseeker;

            writeseeker[0] = readseeker[0];

            ++writeseeker;
            ++readseeker;
        }
        if (writeseeker < buf)
            memset(writeseeker, '\0', buf - writeseeker);
    }
    else if (buf[0] == '\0')
    {
        KeyValues_SkipToEndOfNormalizedToken(buf, bufend);
        ++token;
    }
    else
    {
        KeyValues_SkipToEndOfUnquotedToken(buf, bufend);
        buf[0] = '\0';
    }

    return token;
}
static void KeyValues_SeekToKey(char *& buf, char * const bufend, const char * token)
{
    KeyValues_SkipWhitespace(buf, bufend);

    if (buf >= bufend || buf[0] == '}') // end of scope
        return;

    char * ParentKey = KeyValues_NormalizeToken(buf, bufend);
    while (buf < bufend && Bstrcasecmp(ParentKey, token) != 0)
    {
        KeyValues_SkipNextWhatever(buf, bufend);
        ParentKey = KeyValues_NormalizeToken(buf, bufend);
    }

    KeyValues_SkipWhitespace(buf, bufend);
}
static char * KeyValues_GetValue(char *& buf, char * const bufend)
{
    KeyValues_SkipWhitespace(buf, bufend);

    if (buf >= bufend)
        return nullptr;

    return KeyValues_NormalizeToken(buf, bufend);
}

// Steam uses KeyValues for both libraryfolders.vdf and appmanifest_<id>.acf.
template <typename Visitor>
static void Steam_ReadFile(const char *filename, const char *section, Visitor visit)
{
    buildvfs_fd const fd = buildvfs_open_read(filename);
    if (fd == buildvfs_fd_invalid)
        return;

    auto const size = buildvfs_length(fd);
    if (size <= 0 || size > 16*1024*1024)
    {
        buildvfs_close(fd);
        return;
    }

    char *data = (char *)Xmalloc(size+1);
    auto const count = buildvfs_read(fd, data, size);
    buildvfs_close(fd);
    if (count == size)
    {
        char *buf = data, *end = data + size;
        *end = '\0';
        KeyValues_SeekToKey(buf, end, section);
        if (buf < end && *buf == '{')
            visit(buf+1, end);
    }
    Xfree(data);
}

template <typename Visitor>
static void Steam_VisitLibraries(const char *filename, Visitor visit)
{
    Steam_ReadFile(filename, "libraryfolders", [&](char *buf, char *end)
    {
        // IDs can have gaps. Library 0 is the Steam directory already checked by the caller.
        KeyValues_SkipWhitespace(buf, end);
        while (buf < end && *buf != '}')
        {
            char const *key = KeyValues_GetValue(buf, end);
            KeyValues_SkipWhitespace(buf, end);
            if (buf >= end || *buf == '}')
                break;

            char *value = buf;
            KeyValues_SkipNextWhatever(buf, end);
            if (!key || !isdigit((unsigned char)*key) || !Bstrcmp(key, "0"))
                continue;

            // Older clients store a plain string instead of an object with a path field.
            if (*value == '{')
            {
                ++value;
                KeyValues_SeekToKey(value, buf, "path");
            }
            if (value < buf && *value == '"')
            {
                char const *path = KeyValues_GetValue(value, buf);
                if (path && *path && visit(path))
                    break;
            }
        }
    });
}

AppProfile g_appProfile;

static constexpr LaunchOption commonOptions[] = {
    { "help", "", "Show usage and exit" },
    { "setup", "", "Show the launcher" },
    { "nosetup", "", "Bypass the launcher, including on first run" },
    { "nologo", "", "Skip startup logos and movies" },
    { "nodemo", "", "Skip automatic demos, allow explicit playback" },
    { "playback", "<file>", "Play a demo" },
    { "record", "<file>", "Record a DOS demo or an enhanced .edm" },
    { "profile", "<dir>", "Use a custom profile root" },
    { "listgames", "", "List discovered games and campaigns, then exit" },
    { "diagnostics", "", "Show profile paths, display, audio and game discovery, then exit" },
    { "safe", "", "Use defaults without loading scripts or saving settings" },
    { "portable", "", "Use the executable directory for the profile" },
    { "cfg", "<file>", "Use a custom configuration file" },
    { "configdir", "<dir>", "Set the configuration directory" },
    { "savedir", "<dir>", "Set the save directory" },
    { "logdir", "<dir>", "Set the log directory" },
    { "demodir", "<dir>", "Set the demo directory" },
    { "screenshotdir", "<dir>", "Set the screenshot directory" },
    { "game_dir", "<dir>", "Select the game or mod directory" },
    { "path", "<dir>", "Add a search directory" },
    { "grp", "<file>", "Load an additional archive" },
    { "def", "<file>", "Select a definitions file" },
    { "defmodule", "<file>", "Load an additional definitions module" },
    { "map", "<file>", "Start a user map" },
    { "level", "<number>", "Start a level (one-based)" },
    { "nomonsters", "", "Disable enemies" },
    { "noautoload", "", "Disable automatic add-on loading" },
    { "cachesize", "<number>", "Set cache size in KiB" },
    { "noinstancechecking", "", "Allow another running instance" },
    { nullptr, nullptr, nullptr }
};

int CheckLaunchArguments(const char *port, int argc, char const *const *argv, LaunchOption const *extra)
{
    auto error = [port](const char *reason, const char *option)
    {
        fprintf(stderr, "%s: %s %s. Use -help for usage.\\n", port, reason, option);
        return 2;
    };
    auto find = [](LaunchOption const *list, const char *name)
    {
        while (list->name && Bstrcasecmp(list->name, name))
            ++list;
        return list;
    };
    auto print = [](LaunchOption const *list)
    {
        for (; list->name; ++list)
            printf("  -%-19s %-19s %s\\n", list->name, list->arguments, list->description);
    };
    const char *chosen[5] = {};
    bool episode = false;
    for (int i = 1; i < argc; ++i)
    {
        auto const arg = argv[i];
        if (!Bstrcasecmp(arg, "-help"))
        {
            printf("Usage: %s [options]\\n\\nCommon options\\n", port);
            print(commonOptions);
            printf("\\n%s options\\n", port);
            print(extra);
            return 0;
        }
        if (*arg != '-')
            return error("unexpected argument", arg);
        auto opt = find(commonOptions, arg + 1);
        if (!opt->name)
            opt = find(extra, arg + 1);
        if (!opt->name)
            return error("unknown option", arg);

        auto is = [opt](const char *name) { return !Bstrcmp(opt->name, name); };
        bool const selection = is("gamegrp") || is("ini") || is("addon") || is("nam") || is("napalm");
        g_appProfile.explicitGame |= selection;
        int const group = selection ? 4 : is("setup") || is("nosetup") ? 0 : is("profile") || is("portable") ? 1 :
                          is("record") || is("playback") ? 2 : is("map") || is("level") ? 3 : -1;
        if (group >= 0)
        {
            if (chosen[group])
                return error("conflicting or repeated option", arg);
            chosen[group] = arg;
        }
        episode |= is("episode");
        if (episode && chosen[3] && !Bstrcasecmp(chosen[3], "-map"))
            return error("cannot combine -episode with", "-map");
        if (chosen[2] && !Bstrcasecmp(chosen[2], "-playback") && (chosen[3] || episode))
            return error("cannot select a level or map with", "-playback");

        for (auto p = opt->arguments; *p; ++p)
        {
            if (*p != '<')
                continue;
            if (++i >= argc || !argv[i][0] || argv[i][0] == '-')
                return error("missing value for", arg);
            if (Bstrlen(argv[i]) >= BMAX_PATH)
                return error("value too long for", arg);
            if (is("weaponorder") && (Bstrlen(argv[i]) > 10 || strspn(argv[i], "0123456789") != Bstrlen(argv[i])))
                return error("invalid weapon order for", arg);
            if (is("respawn") && Bstrcasecmp(argv[i], "all") && Bstrcasecmp(argv[i], "enemies") &&
                Bstrcasecmp(argv[i], "items") && Bstrcasecmp(argv[i], "inventory"))
                return error("invalid respawn mode for", arg);
            if (!Bstrncmp(p, "<number>", 8))
            {
                char *end = nullptr;
                long const value = strtol(argv[i], &end, 10);
                if (*end || value < 0 || value >= INT32_MAX ||
                    ((is("episode") || is("level") || is("cachesize")) && !value) ||
                    (is("cachesize") && value > (INT32_MAX >> 10)) || (is("port") && value > 65535))
                    return error("invalid number for", arg);
            }
        }
    }
    return -1;
}

const char **AppProfile::option(const char *name)
{
    if (!Bstrcasecmp(name, "demodir")) return &demoDirArg;
    if (!Bstrcasecmp(name, "screenshotdir")) return &shotDirArg;
    if (!Bstrcasecmp(name, "record")) return &record;
    if (!Bstrcasecmp(name, "playback")) return &playback;
    if (!Bstrcasecmp(name, "profile"))   return &rootArg;
    if (!Bstrcasecmp(name, "configdir")) return &configDirArg;
    if (!Bstrcasecmp(name, "logdir"))    return &logDirArg;
    if (!Bstrcasecmp(name, "cfg"))       return &configArg;
    return nullptr;
}

static bool profilePath(char (&out)[BMAX_PATH], const char *base, const char *name)
{
    if (!name || !*name || *name == '-')
        return false;
    int const len = buildvfs_is_absolute(name) ? Bsnprintf(out, sizeof(out), "%s", name)
                                               : Bsnprintf(out, sizeof(out), "%s/%s", base, name);
    return (unsigned)len < sizeof(out);
}

static bool profileDirectory(char (&out)[BMAX_PATH], const char *base, const char *name)
{
    if (!profilePath(out, base, name) || !buildvfs_ensure_directory(out))
    {
        LOG_F(ERROR, "Cannot create or open profile directory '%s' under '%s'", name, base);
        return false;
    }
    return true;
}

// The lock must outlive shutdown writes. Lock a stable sibling because the
// settings file itself is replaced on each save. The OS releases the handle
// at process exit, including after a crash.
static bool reserveSettings(const char *settings)
{
    char path[BMAX_PATH + 6];
    Bsnprintf(path, sizeof(path), "%s.lock", settings);
#ifdef _WIN32
    return CreateFileA(path, GENERIC_WRITE, 0, nullptr, OPEN_ALWAYS,
                       FILE_ATTRIBUTE_NORMAL, nullptr) != INVALID_HANDLE_VALUE;
#else
    int fd = open(path, O_WRONLY | O_CREAT | O_CLOEXEC, 0600);
    if (fd < 0) return false;
    if (flock(fd, LOCK_EX | LOCK_NB) == 0) return true;
    close(fd);
    return false;
#endif
}

bool AppProfile::init(const char *port, const char *dosExt, char (&config)[BMAX_PATH])
{
    char cwd[BMAX_PATH];
    if (!buildvfs_getcwd(cwd, sizeof(cwd)))
    {
        LOG_F(ERROR, "Cannot determine the launch directory");
        return false;
    }

    if ((rootArg && portable) || (record && playback))
    {
        LOG_F(ERROR, "Choose either -profile or -portable, and either -record or -playback.");
        return false;
    }
    if (record)
    {
        const char *ext = Bstrrchr(record, '.');
        dosRecording = ext && !Bstrcasecmp(ext, dosExt);
        if (!dosRecording && (!ext || Bstrcasecmp(ext, ".edm")))
        {
            LOG_F(ERROR, "Recording requires a %s or .edm filename", dosExt);
            return false;
        }
    }
#ifdef _WIN32
    portable = !rootArg;
#endif
    bool ok;
    if (rootArg)
        ok = profileDirectory(root, cwd, !Bstrcmp(rootArg, ".") ? cwd : rootArg);
    else if (portable)
    {
        char *base = Bgetappdir();
        ok = base && profileDirectory(root, base, base);
        Xfree(base);
    }
    else
    {
        const char *xdg = getenv("XDG_CONFIG_HOME");
        char *home = Bgethomedir();
        ok = xdg && xdg[0] == '/' ? profileDirectory(root, xdg, "fbuild")
                                  : home && profileDirectory(root, home, ".config/fbuild");
        Xfree(home);
    }
    if (!ok)
    {
        LOG_F(ERROR, "Cannot initialize the FBuild profile. Specify a writable -profile directory.");
        return false;
    }

    char logs[BMAX_PATH], cache[BMAX_PATH];
    auto portDirectory = [&](char (&out)[BMAX_PATH], const char *category, const char *overrideDir = nullptr)
    {
        char base[BMAX_PATH];
        return overrideDir ? profileDirectory(out, cwd, overrideDir)
                           : profilePath(base, root, category) && profileDirectory(out, base, port);
    };
    if (!portDirectory(demos, "demos", demoDirArg) ||
        !portDirectory(screenshot_dir, "screenshots", shotDirArg) ||
        !portDirectory(cache, "cache") || !profilePath(groupCache, cache, "grpfiles.cache") ||
#ifdef USE_OPENGL
        !profilePath(TEXCACHEFILE, cache, "texturecache") || Bstrlen(TEXCACHEFILE) + 5 >= BMAX_PATH ||
#endif
        (!g_saveDir[0] && !portDirectory(saves, "saves")))
        return false;

    if (!profileDirectory(configs, configDirArg ? cwd : root, configDirArg ? configDirArg : "config") ||
        !profileDirectory(logs, logDirArg ? cwd : root, logDirArg ? logDirArg : "logs"))
        return false;

    if ((unsigned)Bsnprintf(log, sizeof(log), "%s/%s.log", logs, port) >= sizeof(log) ||
        (unsigned)Bsnprintf(sharedScript, sizeof(sharedScript), "%s/autoexec.cfg", configs) >= sizeof(sharedScript) ||
        (unsigned)Bsnprintf(portScript, sizeof(portScript), "%s/%s_autoexec.cfg", configs, port) >= sizeof(portScript) ||
        !(configArg ? profilePath(config, cwd, configArg)
                    : (unsigned)Bsnprintf(config, sizeof(config), "%s/%s.cfg", configs, port) < sizeof(config)) ||
        !SettingsPath(settings, config))
    {
        LOG_F(ERROR, "Invalid or overlong profile path for %s", port);
        return false;
    }

    if (!safe && (buildvfs_isdir(config) || buildvfs_isdir(settings)))
    {
        LOG_F(ERROR, "Expected a configuration file, not a directory: %s", config);
        return false;
    }

    OSD_SetLogFile(log);
    if (osdlogfn != log)
    {
        // A second instance must leave the first one's live log intact.
#ifdef _WIN32
        auto const pid = GetCurrentProcessId();
#else
        auto const pid = getpid();
#endif
        if ((unsigned)Bsnprintf(log, sizeof(log), "%s/%s-%u.log", logs, port, unsigned(pid)) >= sizeof(log))
            return false;
        OSD_SetLogFile(log);
        if (osdlogfn != log)
            return false;
    }
    maybe_redirect_outputs(log);
    LOG_F(INFO, "Profile: %s", root);
    if (safe)
        LOG_F(INFO, "Safe startup: ignoring configuration, bindings and startup scripts. Settings will not be saved.");
    else
    {
        LOG_F(INFO, "Configuration: %s", config);
        if (listGames) return true;
        writable = reserveSettings(settings);
        if (!writable)
            LOG_F(WARNING, "Settings are busy or read-only. Changes will not be saved: %s", settings);
    }
    return true;
}

#ifdef _WIN32
#include <mmsystem.h>
#elif defined RENDERTYPESDL
#include "renderlayer.h"
#endif

void AppProfile::printDiscovery(int depth) const
{
    if (diagnostics)
    {
        printf("Profile: %s\nSettings: %s\nLog: %s\nSave root: %s\nDemos: %s\nScreenshots: %s\n",
               root, settings, log, saves[0] ? saves : g_saveDir, demos, screenshot_dir);
        printf("Configured renderer: %s (%d bpp)\n", depth > 8 ? "OpenGL" : "Classic", depth);
        unsigned devices = 0;
#ifdef _WIN32
        for (UINT i = 0; i < waveOutGetNumDevs(); ++i)
        {
            WAVEOUTCAPSA caps = {};
            if (waveOutGetDevCapsA(i, &caps, sizeof(caps)) == MMSYSERR_NOERROR)
            {
                printf("Audio output: %s\n", caps.szPname);
                ++devices;
            }
        }
#elif defined RENDERTYPESDL
        if (SDL_InitSubSystem(SDL_INIT_AUDIO) == 0)
        {
            int const count = SDL_GetNumAudioDevices(0);
            for (int i = 0; i < count; ++i)
                if (auto name = SDL_GetAudioDeviceName(i, 0))
                {
                    printf("Audio output: %s\n", name);
                    ++devices;
                }
            SDL_QuitSubSystem(SDL_INIT_AUDIO);
        }
#endif
        if (!devices) puts("Audio output: no devices reported");
    }
    puts("Discovered games (* selected):");
}

void AppProfile::printGame(const char *title, const char *filename, bool selected) const
{
    char *path = nullptr;
    bool const resolved = findfrompath(filename, &path) == 0;
    if (resolved || diagnostics)
        printf("%c %s\t%s%s\n", selected ? '*' : ' ', title, resolved ? path : filename,
               resolved ? "" : " (unresolved)");
    Xfree(path);
}

bool AppProfile::campaign(const char *game, const char *custom) const
{
    Bstrncpyz(screenshot_game, game, sizeof(screenshot_game));
    if (!saves[0]) // explicit -savedir
        return true;
    char path[BMAX_PATH], name[96];
    if (custom || buildvfs_has_moddir())
    {
        uint32_t crc = custom ? Bcrc32(custom, Bstrlen(custom), 0) : 0;
        if (buildvfs_has_moddir())
            crc = Bcrc32(g_modDir, Bstrlen(g_modDir), crc);
        Bsnprintf(name, sizeof(name), "%s-%08x", game, crc);
        game = name;
    }
    return profilePath(path, saves, game) && G_SetSaveDir(path);
}

static bool demoHasPath(const char *name)
{
    return Bstrchr(name, '/') || Bstrchr(name, '\\') || buildvfs_is_absolute(name);
}

FILE *AppProfile::createDemo(const char *name) const
{
    char path[BMAX_PATH];
    if (!name || !*name || Bstrlen(name) >= BMAX_PATH)
        return nullptr;
    if (!demoHasPath(name))
    {
        if (!profilePath(path, demos, name))
            return nullptr;
        name = path;
    }
    int fd = Bopen(name, BO_CREAT | BO_WRONLY | BO_BINARY | O_EXCL, BS_IREAD | BS_IWRITE);
    FILE *fp = fd < 0 ? nullptr : fdopen(fd, "wb");
    if (!fp)
    {
        if (fd >= 0)
            Bclose(fd);
        if (errno == EEXIST)
            return nullptr;
        LOG_F(ERROR, "Cannot create demo '%s' (existing files are protected)", name);
    }
    return fp;
}

int32_t AppProfile::openDemo(const char *name) const
{
    char path[BMAX_PATH];
    if (!demoHasPath(name) && profilePath(path, demos, name) && buildvfs_exists(path))
        return kopen4loadlocal(path);
    return buildvfs_exists(name) ? kopen4loadlocal(name) : kopen4load(name, 0);
}

void AppProfile::runAutoexec() const
{
    if (safe) return;
    OSD_Exec(sharedScript);
    OSD_Exec(portScript);
}

void Paths_UseProfile(const char *appName, const char *baseName)
{
    char *home = Bgethomedir();
    if (!home)
        return;

    char path[BMAX_PATH];
#if defined(_WIN32)
    UNREFERENCED_PARAMETER(baseName);
    int const length = Bsnprintf(path, sizeof(path), "%s/%s", home, appName);
#else
    char const *config = getenv("XDG_CONFIG_HOME");
    int const length = config && config[0] == '/' ? Bsnprintf(path, sizeof(path), "%s/%s", config, baseName)
                                                  : Bsnprintf(path, sizeof(path), "%s/.config/%s", home, baseName);
#endif
    Xfree(home);
    if ((unsigned)length >= sizeof(path))
    {
        LOG_F(WARNING, "Profile path too long for %s", appName);
        return;
    }

    if (!buildvfs_ensure_directory(path))
    {
        LOG_F(WARNING, "Cannot create profile directory %s", path);
        return;
    }
    if (addsearchpath(path) != 0 || buildvfs_chdir(path) != 0)
        LOG_F(WARNING, "Cannot use profile directory %s", path);
}

void Paths_ParseSteamLibraryVDF(const char *fn, PathsParseFunc func)
{
    Steam_VisitLibraries(fn, [func](const char *path) { func(path); return false; });
}

#if defined __linux__
void Paths_FindSteamLibraries(const char *home, PathsParseFunc func)
{
    if (!home || !*home)
        return;

    // A native install and its compatibility symlinks often refer to the same directory.
    struct Bstat seen[6];
    int count = 0;
    auto scan = [&](const char *base, const char *suffix)
    {
        char root[BMAX_PATH], vdf[BMAX_PATH];
        struct Bstat st;
        if (!base || base[0] != '/' ||
            (unsigned)Bsnprintf(root, sizeof(root), "%s/%s", base, suffix) >= sizeof(root) ||
            Bstat(root, &st) != 0 || !S_ISDIR(st.st_mode))
            return;
        for (int i = 0; i < count; ++i)
            if (seen[i].st_dev == st.st_dev && seen[i].st_ino == st.st_ino)
                return;
        seen[count++] = st;
        func(root);
        if ((unsigned)Bsnprintf(vdf, sizeof(vdf), "%s/steamapps/libraryfolders.vdf", root) < sizeof(vdf))
            Paths_ParseSteamLibraryVDF(vdf, func);
    };

    scan(home, ".steam/steam");
    scan(home, ".local/share/Steam");
    scan(getenv("XDG_DATA_HOME"), "Steam");
    scan(home, ".var/app/com.valvesoftware.Steam/.steam/steam");
    scan(home, ".var/app/com.valvesoftware.Steam/.local/share/Steam");
    scan(home, "snap/steam/common/.local/share/Steam");
}
#endif

SteamInstall::SteamInstall(int appId, const char *library, const char *legacyName, const char *marker)
{
    auto accept = [&](const char *root)
    {
        if (!root || !*root || Bstrlen(root) >= sizeof(path))
            return false;

        char check[BMAX_PATH];
        if ((unsigned)Bsnprintf(check, sizeof(check), "%s/%s", root, marker) >= sizeof(check)
            || !buildvfs_resolve_path(check))
            return false;

        Bstrcpy(path, root);
        return true;
    };

    auto tryLibrary = [&](const char *base)
    {
        char file[BMAX_PATH];
        if ((unsigned)Bsnprintf(file, sizeof(file), "%s/steamapps/appmanifest_%d.acf", base, appId) >= sizeof(file))
            return false;

        Steam_ReadFile(file, "AppState", [&](char *buf, char *end)
        {
            KeyValues_SeekToKey(buf, end, "installdir");
            if (buf >= end || *buf != '"')
                return;
            char const *dir = KeyValues_GetValue(buf, end);
            if (!dir || !*dir || strpbrk(dir, "/\\:") || !Bstrcmp(dir, ".") || !Bstrcmp(dir, ".."))
                return;
            if ((unsigned)Bsnprintf(file, sizeof(file), "%s/steamapps/common/%s", base, dir) < sizeof(file))
                accept(file);
        });
        return path[0] != 0;
    };

    if (library)
    {
        // Retain the old Unix paths for manually copied games without manifests.
        if (!tryLibrary(library) && legacyName
            && (unsigned)Bsnprintf(path, sizeof(path), "%s/steamapps/common/%s", library, legacyName) >= sizeof(path))
            path[0] = 0;
        return;
    }

#if defined _WIN32 && !defined EDUKE32_STANDALONE
    char key[BMAX_PATH], root[BMAX_PATH] = {};
    Bsnprintf(key, sizeof(key), R"(SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Steam App %d)", appId);
    DWORD size = sizeof(root);
    if (Paths_ReadRegistryValue(key, "InstallLocation", root, &size) && accept(root))
        return;

    size = sizeof(root);
    if (!Paths_ReadRegistryValue(R"(SOFTWARE\Valve\Steam)", "InstallPath", root, &size)
        || !root[0] || !buildvfs_exists(root))
    {
        size = sizeof(root);
        if (SHGetValueA(HKEY_CURRENT_USER, R"(Software\Valve\Steam)", "SteamPath", nullptr, root, &size) != ERROR_SUCCESS
            || !root[0])
            return;
    }
    if (!tryLibrary(root) && (unsigned)Bsnprintf(key, sizeof(key), "%s/steamapps/libraryfolders.vdf", root) < sizeof(key))
        Steam_VisitLibraries(key, tryLibrary);
#endif
}

bool SteamInstall::add(const char *suffix, int user) const
{
    char dir[BMAX_PATH];
    return path[0] && (unsigned)Bsnprintf(dir, sizeof(dir), "%s%s", path, suffix) < sizeof(dir)
        && buildvfs_resolve_path(dir) && addsearchpath_user(dir, user) == 0;
}

void Paths_ParseXDGDesktopFile(const char * fn, PathsParseFunc func)
{
    buildvfs_fd const fd = buildvfs_open_read(fn);
    if (fd == buildvfs_fd_invalid)
        return;

    auto const size = buildvfs_length(fd);
    if (size <= 0 || size > 1024 * 1024)
    {
        buildvfs_close(fd);
        return;
    }
    auto const bufstart = (char *)Xmalloc(size + 1);
    auto const readsize = buildvfs_read(fd, bufstart, size);
    buildvfs_close(fd);
    if (readsize != size)
    {
        Xfree(bufstart);
        return;
    }

    bufstart[size] = 0;
    for (char *line = bufstart; *line; )
    {
        char *value = line + strspn(line, " \t");
        line += strcspn(line, "\r\n");
        if (*line)
            *line++ = 0;
        if (Bstrncmp(value, "Path", 4))
            continue;
        value += 4;
        value += strspn(value, " \t");
        if (*value != '=')
            continue;
        ++value;
        value += strspn(value, " \t");
        size_t length = Bstrlen(value);
        while (length && (value[length-1] == ' ' || value[length-1] == '\t'))
            value[--length] = 0;
        if (length >= 2 && value[0] == '"' && value[length-1] == '"')
        {
            value[length-1] = 0;
            ++value;
        }

        // Desktop entry string escapes are not shell syntax.
        char *out = value;
        for (const char *p = value; *p; ++p)
        {
            if (*p == '\\' && p[1] && strchr("s \\tnr", p[1]))
            {
                ++p;
                *out++ = *p == 's' ? ' ' : *p == 't' ? '\t' : *p == 'n' ? '\n' : *p == 'r' ? '\r' : *p;
            }
            else
                *out++ = *p;
        }
        *out = 0;
        if (*value && Bstrlen(value) < BMAX_PATH)
            func(value);
        break;
    }

    Xfree(bufstart);
}

void Paths_ParseXDGDesktopFilesFromGOG(const char * homepath, const char * game, PathsParseFunc func)
{
    static char const * const locations[] = { ".local/share/applications", "Desktop" };
    char buf[BMAX_PATH];

    const char *data = getenv("XDG_DATA_HOME");
    if (data && data[0] == '/' &&
        (unsigned)Bsnprintf(buf, sizeof(buf), "%s/applications/gog_com-%s_1.desktop", data, game) < sizeof(buf))
        Paths_ParseXDGDesktopFile(buf, func);

    for (char const *location : locations)
        if (homepath && (unsigned)Bsnprintf(buf, sizeof(buf), "%s/%s/gog_com-%s_1.desktop", homepath, location, game) < sizeof(buf))
            Paths_ParseXDGDesktopFile(buf, func);
}
