#pragma once

#include "build.h"
#include "renderlayer.h"

// Choices are rebuilt when the menu opens. Preserve custom console values
// when the user applies a change to some other display setting.
struct DisplayChoices
{
    int values[20] = {};
    char text[20][20] = {};
    const char *labels[20] = {};
    int count = 0, index = 0;

    void add(int value, const char *label)
    {
        values[count] = value;
        Bstrncpyz(text[count], label, sizeof(text[count]));
        labels[count] = text[count];
        ++count;
    }
    void number(int value, const char *format)
    {
        char buf[20];
        Bsnprintf(buf, sizeof(buf), format, value);
        add(value, buf);
    }
    void select(int current, const char *format)
    {
        for (int i = 0; i < count; ++i)
            if (values[i] == current) { index = i; return; }
        index = count;
        number(current, format);
    }
    int get() const { return values[unsigned(index) < unsigned(count) ? index : 0]; }
    void cycle(int dir) { index = (index + count + dir) % count; }
};

struct DisplayOptions
{
    enum WindowMode { Windowed, Borderless, Fullscreen };
    DisplayChoices monitor, refresh, frame, scale, window;
    int initialWindow = Windowed;

    bool isFullscreen() const { return window.index == Fullscreen; }
    bool windowChanged() const { return window.index != initialWindow; }

    void reset(int upscale)
    {
        monitor.count = refresh.count = frame.count = scale.count = window.count = 0;
        for (int i = 0; i < max(1, min(9, g_numdisplays)); ++i)
        {
            char label[20];
            Bsnprintf(label, sizeof(label), "DISPLAY %d", i+1);
            monitor.add(i, label);
        }
        monitor.index = unsigned(r_displayindex) < unsigned(monitor.count) ? r_displayindex : 0;
        refresh.add(0, "AUTO");
        frame.add(-1, "AUTO");
        frame.add(0, "NONE");
        for (int hz : { 30, 50, 60, 72, 75, 90, 100, 120, 144, 165, 180, 200, 240, 360 })
        {
            refresh.number(hz, "%d HZ");
            frame.number(hz, "%d FPS");
        }
        refresh.select(maxrefreshfreq, "%d HZ");
        frame.select(r_maxfps, "%d FPS");
        scale.add(1, "NONE");
        scale.add(2, "2X");
        scale.add(4, "4X");
        scale.select(max(1, upscale), "%dX");
        window.add(Windowed, "WINDOWED");
        window.add(Borderless, "BORDERLESS");
        window.add(Fullscreen, "FULLSCREEN");
        initialWindow = window.index = fullscreen ? Fullscreen : videoIsBorderless() ? Borderless : Windowed;
    }

    void applyFrameLimit() const
    {
        r_maxfps = frame.get();
        g_frameDelay = calcFrameDelay(r_maxfps);
    }
};

struct DisplayTarget
{
    int monitor = r_displayindex, refresh = int(maxrefreshfreq), border = r_borderless, scale = upscalefactor;
    bool differs(DisplayOptions const &options) const
    {
        return monitor != options.monitor.get() || refresh != options.refresh.get() ||
               options.windowChanged() || scale != options.scale.get();
    }
    static void set(int display, int hz, int style)
    {
        if (display != r_displayindex || hz != int(maxrefreshfreq) || style != r_borderless)
        {
            r_displayindex = display;
            maxrefreshfreq = hz;
            r_borderless = style;
            videoResetMode();
        }
    }
    void apply(DisplayOptions const &options, int width, int height) const
    {
        // Preserve legacy automatic borders when changing unrelated settings.
        int style = border;
        if (!options.isFullscreen() && (options.windowChanged() || width != xres ||
            height != yres || monitor != options.monitor.get()))
            style = options.window.index == DisplayOptions::Borderless;
        set(options.monitor.get(), options.refresh.get(), style);
    }
    void restore() const { set(monitor, refresh, border); }
};
