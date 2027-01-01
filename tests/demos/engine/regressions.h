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
    else
        check(false, "unknown case");
    puts("Regression passed");
    exit(0);
}
