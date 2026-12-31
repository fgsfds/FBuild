#pragma once

#include <stdio.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/stat.h>
#ifdef _WIN32
#include "windows_inc.h"
#include <io.h>
#else
#include <unistd.h>
#endif

// Write beside the destination so the final rename stays on one filesystem.
// An interrupted write leaves the previous generation readable.
class AtomicFile
{
    const char *target;
    char temporary[BMAX_PATH + 32];
    FILE *stream = nullptr;
    AtomicFile(AtomicFile const &) = delete;
    AtomicFile &operator=(AtomicFile const &) = delete;
public:
    explicit AtomicFile(const char *path, bool binary = false) : target(path)
    {
#ifdef _WIN32
        const unsigned pid = GetCurrentProcessId();
#else
        const unsigned pid = getpid();
        struct stat st;
        const bool existing = stat(path, &st) == 0;
        if (existing && access(path, W_OK) != 0)
            return;
#endif
        for (unsigned i = 0; i < 100; ++i)
        {
            if ((unsigned)snprintf(temporary, sizeof(temporary), "%s.tmp.%u.%u", path, pid, i) >= sizeof(temporary))
            {
                errno = ENAMETOOLONG;
                return;
            }
#ifdef _WIN32
            int fd = _open(temporary, _O_WRONLY | _O_CREAT | _O_EXCL | (binary ? _O_BINARY : _O_TEXT), _S_IREAD | _S_IWRITE);
#else
            int fd = open(temporary, O_WRONLY | O_CREAT | O_EXCL, existing ? st.st_mode & 0777 : 0600);
#endif
            if (fd < 0)
            {
                if (errno == EEXIST) continue;
                return;
            }
            stream = fdopen(fd, binary ? "wb" : "w");
            if (!stream)
            {
                int error = errno;
                close(fd);
                remove(temporary);
                errno = error;
            }
            return;
        }
    }

    FILE *get() const { return stream; }

    bool commit(bool replace = true)
    {
        if (!stream) return false;
        bool failed = ferror(stream) != 0;
        if (fclose(stream)) failed = true;
        stream = nullptr;
        if (failed) errno = EIO;
#ifdef _WIN32
        else if (MoveFileExA(temporary, target, (replace ? MOVEFILE_REPLACE_EXISTING : 0) | MOVEFILE_WRITE_THROUGH)) return true;
        else errno = EACCES;
#else
        else if (replace ? rename(temporary, target) == 0 : link(temporary, target) == 0)
        {
            if (!replace) remove(temporary);
            return true;
        }
#endif
        int error = errno;
        remove(temporary);
        errno = error;
        return false;
    }

    ~AtomicFile()
    {
        if (stream)
        {
            fclose(stream);
            remove(temporary);
        }
    }
};
