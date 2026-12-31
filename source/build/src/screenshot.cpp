#include "compat.h"
#include "build.h"

#include "pngwrite.h"
#include <ctime>

#include "vfs.h"

#include "screenshot.h"

char screenshot_dir[BMAX_PATH] = "screenshots";

//
// screencapture
//

buildvfs_FILE OutputFileCounter::opennextfile(char *fn, char *zeros)
{
    do      // JBF 2004022: So we don't overwrite existing screenshots
    {
        if (count > 9999) return nullptr;

        zeros[0] = ((count/1000)%10)+'0';
        zeros[1] = ((count/100)%10)+'0';
        zeros[2] = ((count/10)%10)+'0';
        zeros[3] = (count%10)+'0';
        if (!buildvfs_exists(fn))
            break;
        count++;
    } while (1);

    return buildvfs_fopen_write(fn);
}

buildvfs_FILE OutputFileCounter::opennextfile_withext(char *fn, const char *ext)
{
    char *dot = strrchr(fn, '.');
    strcpy(dot+1, ext);
    return opennextfile(fn, dot-4);
}

static OutputFileCounter capturecounter;

char screenshot_game[64] = "game";
static char captureMessage[BMAX_PATH];
static buildvfs_FILE openCapture(char *path, const char *ext, bool automatic)
{
    if (!automatic)
        return capturecounter.opennextfile_withext(path, ext);

    char stamp[32];
    time_t now = time(nullptr);
    tm *local = localtime(&now);
    if (!local || !strftime(stamp, sizeof(stamp), "%Y-%m-%d_%H-%M-%S", local))
        return nullptr;
    for (int n = 0; n <= 9999; ++n)
    {
        char suffix[8] = {};
        if (n)
            Bsnprintf(suffix, sizeof(suffix), "_%04d", n);
        if ((unsigned)Bsnprintf(path, BMAX_PATH, "%s/%s_%s%s.%s", screenshot_dir, screenshot_game, stamp, suffix, ext) >= BMAX_PATH)
            return nullptr;
        int fd = Bopen(path, BO_CREAT | BO_WRONLY | BO_BINARY | O_EXCL, BS_IREAD | BS_IWRITE);
        if (fd >= 0)
        {
            FILE *fp = fdopen(fd, "wb");
            if (!fp)
            {
                Bclose(fd);
                remove(path);
            }
            return fp;
        }
        if (errno != EEXIST)
            break;
    }
    return nullptr;
}

const char *videoScreenshot(bool tga)
{
    if ((tga ? videoCaptureScreenTGA : videoCaptureScreen)("", 0) < 0)
    {
        OSD_Printf("Screenshot failed in %s\n", screenshot_dir);
        return "Screenshot failed";
    }
    return captureMessage;
}

static int screencapture_end(char *fn, buildvfs_FILE * filptr)
{
    bool const failed = ferror(*filptr) != 0;
    if (buildvfs_fclose(*filptr) || failed)
    {
        remove(fn);
        Xfree(fn);
        return -1;
    }
    const char *name = Bstrrchr(fn, '/');
    Bsnprintf(captureMessage, sizeof(captureMessage), "Saved %s", name ? name + 1 : fn);
    OSD_Printf("Saved screenshot to %s\n", fn);
    Xfree(fn);
    capturecounter.count++;
    return 0;
}

# ifdef USE_OPENGL
#  define HICOLOR (videoGetRenderMode() >= REND_POLYMOST && in3dmode())
# else
#  define HICOLOR 0
# endif

static char* getScreenshotPath(const char* filename)
{
    char fn[BMAX_PATH];

    if (screenshot_dir[0] && !buildvfs_ensure_directory(screenshot_dir))
        return nullptr;
    if (!*filename)
        return (char *)Xmalloc(BMAX_PATH);
    int const length = screenshot_dir[0] ? Bsnprintf(fn, sizeof(fn), "%s/%s", screenshot_dir, filename)
                                         : Bsnprintf(fn, sizeof(fn), "%s", filename);
    if ((unsigned)length >= sizeof(fn))
        return nullptr;

    char* ret = Xstrdup(fn);

    return ret;
}

int videoCaptureScreen(const char *filename, char inverseit)
{
    char* fn = getScreenshotPath(filename);
    if (!fn)
        return -1;
    buildvfs_FILE fp = openCapture(fn, "png", !*filename);

    if (fp == nullptr)
    {
        Xfree(fn);
        return -1;
    }

    uint8_t * const imgBuf = (uint8_t *) Xmalloc(xdim * ydim * (HICOLOR ? 3 : 1));

    videoBeginDrawing(); //{{{

#ifdef USE_OPENGL
    if (HICOLOR)
    {
        glReadPixels(0, 0, xdim, ydim, GL_RGB, GL_UNSIGNED_BYTE, imgBuf);
        int const bytesPerLine = xdim * 3;

        if (inverseit)
        {
            for (int i=0, j = ydim * bytesPerLine; i<j; i+=3)
                swapchar(&imgBuf[i], &imgBuf[i+2]);
        }

        // flip rows
        uint8_t* rowBuf = (uint8_t *) Xmalloc(bytesPerLine);

        for (int i = 0, numRows = ydim >> 1; i < numRows; ++i)
        {
            Bmemcpy(rowBuf, imgBuf + i * bytesPerLine, bytesPerLine);
            Bmemcpy(imgBuf + i * bytesPerLine, imgBuf + (ydim - i - 1) * bytesPerLine, bytesPerLine);
            Bmemcpy(imgBuf + (ydim - i - 1) * bytesPerLine, rowBuf, bytesPerLine);
        }

        Xfree(rowBuf);
    }
    else
#endif
    {
        struct {
            uint8_t r, g, b;
        } palette[256];

        if (inverseit)
        {
            for (bssize_t i = 0; i < 256; ++i)
            {
                palette[i].r = 255 - curpalettefaded[i].r;
                palette[i].g = 255 - curpalettefaded[i].g;
                palette[i].b = 255 - curpalettefaded[i].b;
            }
        }
        else
        {
            for (bssize_t i = 0; i < 256; ++i)
                Bmemcpy(&palette[i], &curpalettefaded[i], sizeof(palette[0]));
        }

        png_set_pal((uint8_t *)palette, 256);

        for (int i = 0; i < ydim; ++i)
            Bmemcpy(imgBuf + i * xdim, (uint8_t *)frameplace + ylookup[i], xdim);
    }

    videoEndDrawing(); //}}}

    png_set_text("Software", osd->version.buf);
    png_write(fp, xdim, ydim, HICOLOR ? PNG_TRUECOLOR : PNG_INDEXED, imgBuf);
    Xfree(imgBuf);
    return screencapture_end(fn, &fp);
}

int videoCaptureScreenTGA(const char *filename, char inverseit)
{
    int32_t i;
    char head[18] = { 0,1,1,0,0,0,1,24,0,0,0,0,0/*wlo*/,0/*whi*/,0/*hlo*/,0/*hhi*/,8,0 };
    //char palette[4*256];
    char* fn = getScreenshotPath(filename);
    if (!fn)
        return -1;

    buildvfs_FILE fil = openCapture(fn, "tga", !*filename);
    if (fil == nullptr)
    {
        Xfree(fn);
        return -1;
    }

#ifdef USE_OPENGL
    if (HICOLOR)
    {
        head[1] = 0;    // no colourmap
        head[2] = 2;    // uncompressed truecolour
        head[3] = 0;    // (low) first colourmap index
        head[4] = 0;    // (high) first colourmap index
        head[5] = 0;    // (low) number colourmap entries
        head[6] = 0;    // (high) number colourmap entries
        head[7] = 0;    // colourmap entry size
        head[16] = 24;  // 24 bits per pixel
    }
#endif

    head[12] = xdim & 0xff;
    head[13] = (xdim >> 8) & 0xff;
    head[14] = ydim & 0xff;
    head[15] = (ydim >> 8) & 0xff;

    buildvfs_fwrite(head, 18, 1, fil);

    // palette first
#ifdef USE_OPENGL
    if (!HICOLOR)
#endif
    {
        if (inverseit)
        {
            for (i=0; i<256; i++)
            {
                buildvfs_fputc(255 - curpalettefaded[i].b, fil);
                buildvfs_fputc(255 - curpalettefaded[i].g, fil);
                buildvfs_fputc(255 - curpalettefaded[i].r, fil);
            }
        }
        else
        {
            for (i=0; i<256; i++)
            {
                buildvfs_fputc(curpalettefaded[i].b, fil);
                buildvfs_fputc(curpalettefaded[i].g, fil);
                buildvfs_fputc(curpalettefaded[i].r, fil);
            }
        }
    }

    videoBeginDrawing(); //{{{

# ifdef USE_OPENGL
    if (HICOLOR)
    {
        // 24bit
        int const size = xdim * ydim * 3;
        uint8_t *inversebuf = (uint8_t *) Xmalloc(size);

        glReadPixels(0, 0, xdim, ydim, GL_RGB, GL_UNSIGNED_BYTE, inversebuf);

        for (i = 0; i < size; i += 3)
            swapchar(&inversebuf[i], &inversebuf[i + 2]);

        buildvfs_fwrite(inversebuf, xdim*ydim, 3, fil);
        Xfree(inversebuf);
    }
    else
# endif
    {
        char * const ptr = (char *) frameplace;

        for (i = ydim-1; i >= 0; i--)
            buildvfs_fwrite(ptr + i * bytesperline, xdim, 1, fil);
    }

    videoEndDrawing();   //}}}

    return screencapture_end(fn, &fil);
}
#undef HICOLOR
