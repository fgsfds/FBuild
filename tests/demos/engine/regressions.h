// Included after Rednukem initialization in the private observer only.
{
    const char *test = getenv("CC_REGRESSION");
    auto check = [](bool ok, const char *reason) {
        if (!ok)
        {
            fprintf(stderr, "Regression failed: %s\n", reason);
            exit(1);
        }
    };
    if (!strcmp(test, "266"))
    {
#ifdef _WIN32
        char path[BMAX_PATH] = R"(\\server\Game Share\..\data\.\DUKE3D.GRP)";
        Bcorrectfilename(path, 0);
        check(!strcmp(path, "//server/Game Share/data/DUKE3D.GRP"), "UNC share root");
        Bcanonicalisefilename(path, 1);
        check(!strcmp(path, "//server/Game Share/data/"), "UNC parent");
        strcpy(path, R"(C:\Games\Duke\..\Blood\)");
        Bcorrectfilename(path, 0);
        check(!strcmp(path, "C:/Games/Blood/"), "local drive");
#endif
    }
    else if (!strncmp(test, "297-", 4))
    {
        const char *expected = !strcmp(test, "297-vaca") ? "VACATION.GRP" : "NWINTER.GRP";
        check(g_selectedGrp && !Bstrcasecmp(g_selectedGrp->filename, expected), "selected expansion");

        // Exercise D.C. variants without requiring more licensed installations.
        grpinfo_t alternate = {}, preferred = {};
        alternate.crcval = DUKEDCPP_CRC;
        preferred.crcval = DUKEDC_CRC;
        grpfile_t first = {}, second = {};
        first.type = &alternate;
        second.type = &preferred;
        auto *saved = foundgrps;
        foundgrps = &first;
        check(FindAddon(ADDON_DUKEDC) == &first, "alternate D.C.");
        check(!FindAddon(ADDON_CARIBBEAN), "unrelated expansion");
        first.next = &second;
        check(FindAddon(ADDON_DUKEDC) == &second, "D.C. preference");
        foundgrps = saved;
    }
    else if (!strcmp(test, "256"))
    {
        check(g_noLogo, "nologo not active");
        for (int attempt = 0; attempt < 2; ++attempt)
        {
            g_musicIndex = MUS_LOADING;
            G_DisplayLogo();
            check(g_musicIndex == MUS_INTRO, "title music skipped with logos");
        }
    }
    else
        check(false, "unknown case");
    puts("Regression passed");
    exit(0);
}
