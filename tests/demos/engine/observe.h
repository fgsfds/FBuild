// Observer for the installed DOS releases. Never modify guest RAM.
// The relevant instruction starts a dynamic block. Use the interpreter for
// just this instruction so a cached link cannot skip the next sample.
namespace SyncTrace
{
static unsigned      game, expect, tick, inputs, nregions, timeline, cycles;
static unsigned      segments;
static unsigned      regions[96][2];
static FILE         *logfile, *trace;
static unsigned char buffer[4096];
static bool          init = false;
static void          setup()
{
    init       = true;
    FILE *conf = fopen("observe.txt", "r");
    if (!conf)
        return;
    if (fscanf(conf, "%u%u%*u%u", &game, &expect, &timeline) != 3)
        exit(90);
    while (nregions < 96 && fscanf(conf, "%x%x", &regions[nregions][0], &regions[nregions][1]) == 2)
    {
        if (regions[nregions][1] > sizeof buffer)
            exit(91);
        nregions++;
    }
    fclose(conf);
    logfile = fopen("ticks.txt", "w");
    trace   = fopen("trace.bin", "wb");
    if (!logfile || !trace)
        exit(92);
}
static bool sample(PhysPt ip)
{
    if (!init)
        setup();
    if (!game || !cpu.code.big || ip < 0x100000)
        return false;
    unsigned base = 0, left = 0;
    switch (game)
    {
        case 1:
            if (mem_readd(ip) != 0xfffebde9u || mem_readd(ip - 5) != 0x001546e8u)
                return false;
            base = SegPhys(ds) + mem_readd(ip - 21) - 0xb99a3;
            left = mem_readd(base + 0xb99a3);
            break;
        case 2:
            if (mem_readd(ip) != 0xfffecfe9u || mem_readd(ip - 5) != 0x00151de8u)
                return false;
            base = SegPhys(ds) + mem_readd(ip - 23) - 0xbbd87;
            left = mem_readd(base + 0xbbd87);
            break;
        case 3:
            if (mem_readd(ip) != 0xfffec7e9u || mem_readd(ip - 5) != 0xfdaaf8e8u)
                return false;
            base = SegPhys(ds) + mem_readd(ip - 14) - 0xc7953;
            left = mem_readd(base + 0xc7953);
            break;
        case 4:
            if (mem_readd(ip) == 0xbb525153 && mem_readd(ip + 4) == 4 && mem_readd(ip + 8) == 0x1ba)
            {
                base = SegPhys(ds) + mem_readd(ip + 14) - 0x21494;
                if (!inputs)
                    fprintf(logfile, "input %x %x\n", ip, base);
                if (!timeline && inputs == expect)
                {
                    fprintf(logfile, "complete %u %u\n", inputs, tick);
                    fclose(trace);
                    fclose(logfile);
                    exit(0);
                }
                inputs++;
                return true;
            }
            if (!inputs || mem_readb(ip) != 0xa1 || mem_readd(ip - 5) != 0x002cf7e8u || (mem_readd(ip + 5) & 0xffffff) != 0x853c83)
                return false;
            base = SegPhys(ds) + mem_readd(ip + 1) - 0x7050;
            left = mem_readd(base + 0x21494);
            break;
        case 5:
            {
                bool last = mem_readd(ip) == 0x1588d230 && mem_readd(ip + 8) == 0x59ef858b;
                bool next = mem_readd(ip) == 0x04244c8b && mem_readd(ip + 4) == 0x03ffe181;
                if (!last && !next)
                    return false;
                base = SegPhys(ds) + (last ? mem_readd(ip + 4) - 0x16e3ae : mem_readd(ip + 0x24) - 0x15b2f8);
                if (next)
                    tick = mem_readd(SegPhys(ss) + reg_esp + 4) + 1;
                if (last)
                    tick = reg_esi;
                unsigned ptr = mem_readd(base + 0xfd390) + SegPhys(ds);
                if (ptr < base + 0x2396c8 || ptr >= base + 0x2396c8 + 4096 * 44 || ((ptr - base - 0x2396c8) % 44))
                    exit(94);
                unsigned extra = mem_readw(ptr + 42);
                if (extra >= 2048)
                    exit(95);
                unsigned state[] = {
                    inputs, tick, mem_readd(base + 0x1cc40), mem_readw(base + 0x52e50 + 56 * extra) & 4095u, mem_readd(ptr), mem_readd(ptr + 4), mem_readd(ptr + 8)
                };
                if (next)
                    fwrite(state, 4, 7, trace);
                if (last || tick == 1 || (tick % 512) == 0)
                {
                    fprintf(logfile, "%s %u %u %08X %u %d %d %d\n", last ? "END" : "STEP", inputs, tick, state[2], state[3], state[4], state[5], state[6]);
                    fflush(logfile);
                    fflush(trace);
                }
                if (last && ++inputs == expect)
                {
                    fclose(trace);
                    fclose(logfile);
                    exit(0);
                }
                return true;
            }
        default: return false;
    }
    ++tick;
    if (game != 4)
        ++inputs;
    if (tick <= 5 || tick % 200 == 0 || left == 0)
    {
        fprintf(logfile, "%u %u %u %x %x\n", tick, inputs, left, ip, base);
        fflush(logfile);
    }
    if (nregions)
    {
        unsigned head[] = { tick, inputs, left };
        fwrite(head, 4, 3, trace);
        for (unsigned i = 0; i < nregions; ++i)
        {
            unsigned offset = regions[i][0];
            if (offset == 0xffffffff)
            {
                const unsigned playerindex[] = { 0, 0x85dec + 0xca, 0x8938c + 0xda, 0x97794 + 0xe4, 0x42804 + 6 };
                const unsigned sprites[]     = { 0, 0x1558a4, 0x156a34, 0x172a1c, 0x1a2ac4 };
                int            index         = (short)mem_readw(base + playerindex[game]);
                if (index < 0 || index >= 4096)
                    exit(93);
                offset = sprites[game] + index * (game == 4 ? 43 : 44);
            }
            MEM_BlockRead(base + offset, buffer, regions[i][1]);
            fwrite(buffer, 1, regions[i][1], trace);
        }
    }
    if (timeline)
    {
        if ((game != 4 && left == 0) || (game == 4 && tick == expect * (segments + 1)))
        {
            fprintf(logfile, "END %u %u %u\n", ++segments, inputs, tick);
            fflush(logfile);
            fflush(trace);
            if (segments >= timeline)
            {
                fclose(trace);
                fclose(logfile);
                exit(0);
            }
        }
        return true;
    }
    if ((game == 4 && inputs == expect && left == 1) || (game != 4 && (left == 0 || tick >= expect)))
    {
        fprintf(logfile, "complete %u %u\n", inputs, tick);
        fclose(trace);
        fclose(logfile);
        exit((game == 4 || (tick == expect && left == 0)) ? 0 : 8);
    }
    return true;
}
}  // namespace SyncTrace
