#include <cassert>
#include <cstring>
#define BMAX_PATH 1024
#include "atomic_file.h"

int main(int argc, char **argv)
{
    assert(argc == 2);
    const char *path = argv[1]; // Run with a disposable path.
    assert(fopen(path, "rb") == nullptr && errno == ENOENT);
    {
        AtomicFile first(path);
        assert(first.get());
        fputs("original", first.get());
        assert(first.commit());
    }
    {
        AtomicFile collision(path);
        assert(collision.get());
        fputs("collision", collision.get());
        assert(!collision.commit(false));
    }
    {
        AtomicFile cancelled(path);
        assert(cancelled.get());
        fputs("cancelled", cancelled.get());
    }
    {
        AtomicFile failed(path);
        assert(failed.get());
        fputs("partial", failed.get());
#ifdef _WIN32
        _close(_fileno(failed.get()));
#else
        close(fileno(failed.get()));
#endif
        assert(!failed.commit());
    }
    char data[32] = {};
    FILE *input = fopen(path, "rb");
    assert(input && fgets(data, sizeof(data), input));
    fclose(input);
    assert(strcmp(data, "original") == 0);
    AtomicFile replacement(path, true);
    assert(replacement.get());
    fputs("replacement", replacement.get());
    assert(replacement.commit());
    input = fopen(path, "rb");
    assert(input && fgets(data, sizeof(data), input));
    fclose(input);
    assert(strcmp(data, "replacement") == 0);
    assert(remove(path) == 0);
}
