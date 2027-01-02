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
    if (!strcmp(test, "skill-voice"))
    {
        extern void AuditChooseSkill(int, int);
        check(getenv("CC_SKILL_CHOICE") && getenv("CC_SKILL_EPISODE") && getenv("CC_SKILL_SOUND"),
              "missing skill voice parameters");
        AuditChooseSkill(atoi(getenv("CC_SKILL_EPISODE")), atoi(getenv("CC_SKILL_CHOICE")));
        check(false, "skill menu did not start a game");
    }
    else if (!strcmp(test, "266"))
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
    else if (!strcmp(test, "187"))
    {
        auto &action = ud.config.MouseFunctions[0][0];
        OSD_Dispatch("bind mouse1 gamefunc_Move_Forward");
        check(action == gamefunc_Move_Forward && !CONTROL_KeyIsBound(MAXBOUNDKEYS), "hidden mouse override");
        OSD_Dispatch("bind mouse1 gamefunc_Fire");
        check(action == gamefunc_Fire, "menu mapping out of date");
        OSD_Dispatch("unbind mouse1");
        check(action == -1 && !CONTROL_KeyIsBound(MAXBOUNDKEYS), "old binding survived unbind");
        OSD_Dispatch("bind mouse1 norepeat gamefunc_Fire");
        check(CONTROL_KeyIsBound(MAXBOUNDKEYS) && !CONTROL_KeyBinds[MAXBOUNDKEYS].repeat, "lost norepeat");
        OSD_Dispatch("bind mouse1 gamefunc_Jump");
        check(action == gamefunc_Jump && !CONTROL_KeyIsBound(MAXBOUNDKEYS), "command still masks action");
        OSD_Dispatch("bind mouse1 echo custom");
        check(CONTROL_KeyIsBound(MAXBOUNDKEYS), "lost custom command");
        OSD_Dispatch("unbind mouse1");
        check(!CONTROL_KeyIsBound(MAXBOUNDKEYS) && action == -1, "stale mapping after custom bind");
        ud.setup.usemouse = 1;
        CONFIG_WriteSetup(0);
    }
    else if (!strcmp(test, "223"))
    {
        constexpr int tile = 12000;
        auto verify = [&](int width, int value) {
            char pixels[256] = {};
            check(tilesiz[tile].x == width && tilesiz[tile].y == 1, "wrong ART dimensions");
            tileLoadData(tile, width, pixels);
            for (int i = 0; i < width; ++i)
                check(pixels[i] == value, "wrong tile pixels");
        };
        verify(128, 1);
        int const baseSize = faketilesize[tile];
        for (auto map : { "packed.map", "loose.map" })
        {
            artSetupMapArt(map);
            verify(8, 2);
            artClearMapArt();
            verify(128, 1);
            check(faketilesize[tile] == baseSize, "compressed size not restored");
        }
        auto const oldLock = walock[tile];
        walock[tile] = CACHE1D_LOCKED;
        artSetupMapArt("packed.map");
        verify(128, 1);
        artClearMapArt();
        walock[tile] = oldLock;
        tileSetupDummy(tile);
        artSetupMapArt("packed.map");
        check(!faketiledata[tile] && tilesiz[tile].x == 128, "dummy tile replaced");
    }
    else if (!strcmp(test, "rr") || !strcmp(test, "ra"))
    {
        check(RR && !!RRRA == !strcmp(test, "ra"), "wrong Redneck game");
        G_NewGame(RRRA ? 0 : 1, RRRA ? 1 : 2, 2);
        check(!G_EnterLevel(MODE_GAME), "Redneck level");
        auto *p = g_player[0].ps;

        // #361. A first-person draw fills hudweap before drawing any tiles.
        p->over_shoulder_on = 1;
        hudweap.cur = 99;
        P_DisplayWeapon();
        check(hudweap.cur == 99, "third-person weapon");
        p->over_shoulder_on = 0;
        P_DisplayWeapon();
        check(hudweap.cur == PISTOL_WEAPON, "first-person weapon missing");

        if (RRRA)
        {
            // N16. Make noise behind a sleeping enemy and let it wake normally.
            for (int pic : { BIKER, CHEER, BIKERB, BIKERBV2, CHEERB })
            {
                check(!G_EnterLevel(MODE_GAME), "Rides Again level");
                int const i = A_Spawn(p->i, pic);
                auto &s = sprite[i];
                s.ang = 0;
                s.x += 256;
                s.z = sector[s.sectnum].floorz;
                changespritestat(i, STAT_ZOMBIEACTOR);
                int const x = s.xrepeat, y = s.yrepeat;
                p->make_noise = 1;
                p->noise_radius = 4096;
                p->noise_x = p->pos.x;
                p->noise_y = p->pos.y;
                bool woke = false;
                for (int j = 0; j < 80; ++j)
                {
                    G_MoveWorld();
                    woke |= s.statnum == STAT_ACTOR;
                    check(s.picnum == pic && s.xrepeat == x && s.yrepeat == y, "rear alert resized enemy");
                }
                check(woke && x >= 20 && y >= 20, "enemy never woke at normal size");
            }
        }
        else
        {
            // N10. J. Cluck's switch and the actual tile 285 spawner.
            int button = -1, source = -1;
            for (int i = headspritestat[STAT_DEFAULT]; i >= 0; i = nextspritestat[i])
                if (PN(i) == NUKEBUTTON) button = i;
            for (int i = headspritestat[106]; i >= 0; i = nextspritestat[i])
                if (PN(i) == RRTILE285) source = i;
            check(button >= 0 && source >= 0 && g_chickenPlant, "missing plant controls");
            for (int enabled : { 1, 0 })
            {
                savebrief_t sv("Plant");
                check(!G_SavePlayer(sv, false), "plant save");
                P_ActivateSwitch(0, button, 1);
                check(g_chickenPlant != enabled, "switch did not toggle");
                check(!G_LoadPlayer(sv) && g_chickenPlant == enabled, "plant state lost on load");
                G_MoveWorld();
                bool spawned = false;
                for (int i = headspritestat[STAT_ACTOR]; i >= 0; i = nextspritestat[i])
                    spawned |= PN(i) == RRTILE3190 && sprite[i].owner == source;
                check(spawned == !!enabled, "wrong chicken spawn state");
                P_ActivateSwitch(0, button, 1);
            }
        }
    }
    else if (!strcmp(test, "duke64"))
    {
        check(REALITY, "wrong ROM");
        G_NewGame(0, 1, 2);
        check(!G_EnterLevel(MODE_GAME), "Gun Crazy");
        auto *p = g_player[0].ps;
        // #467. Place a visible target in front of the player on Gun Crazy.
        int const i = A_Spawn(p->i, LIZTROOP);
        auto &s = sprite[i];
        auto &player = sprite[p->i];
        // Start at standing height, after the drop into the starting sector.
        player.z = sector[player.sectnum].floorz;
        p->pos.z = p->opos.z = player.z - PHEIGHT;
        bool placed = false;
        for (int angle = 0; angle < 2048; angle += 32)
        {
            s.x = player.x + (sintable[(angle+512)&2047] >> 5) * 3 / 2;
            s.y = player.y + (sintable[angle] >> 5) * 3 / 2;
            int16_t sec = p->cursectnum;
            updatesector(s.x, s.y, &sec);
            if (sec < 0 || !inside(s.x, s.y, sec) ||
                !cansee(s.x, s.y, player.z-ZOFFSET5, sec, player.x, player.y, player.z-ZOFFSET5, p->cursectnum))
                continue;
            changespritesect(i, sec);
            player.ang = angle;
            placed = true;
            break;
        }
        check(placed, "no clear firing line");
        s.z = player.z;
        s.cstat = 257;
        s.extra = 50;
        for (int aim = 4; aim >= 0; --aim)
        {
            p->auto_aim = aim;
            int const missile = A_Shoot(p->i, DN64TILE2606);
            check(missile >= 0 && sprite[missile].yvel == i && sprite[missile].xvel < 640, "no missile lock");
            if (!aim)
            {
                int const rocket = A_Shoot(p->i, RPG);
                check(rocket >= 0 && (unsigned)sprite[rocket].yvel >= MAXSPRITES, "regular rocket locked");
                A_DeleteSprite(rocket);
                // Deflect the missile, then check that the simulation turns
                // it back toward the target without global aim assistance.
                auto &m = sprite[missile];
                int const heading = (player.ang + 64) & 2047;
                m.ang = heading;
                G_MoveWorld();
                check(m.statnum == STAT_PROJECTILE && ((heading - m.ang) & 2047) == 20, "missile did not steer");
            }
            else
                A_DeleteSprite(missile);
        }

        // #675. Exercise the US ROM's suffering action through its death sequence.
        check(!G_EnterLevel(MODE_GAME), "trooper level");
        int const trooper = A_Spawn(p->i, LIZTROOP);
        auto &t = sprite[trooper];
        t.z = sector[t.sectnum].floorz;
        t.extra = 0;
        t.cstat = 0;
        constexpr int suffering = 6965;
        check(g_scriptSize > suffering && apScript[suffering] == 59, "unknown ROM action table");
        AC_ACTION_ID(actor[trooper].t_data) = suffering;
        AC_ACTION_COUNT(actor[trooper].t_data) = 14;
        for (int tick = 0; tick < 300; ++tick)
        {
            A_Execute(trooper, 0, 3000);
            // The corpse remains shootable (bit 256) but cannot block movement.
            check(t.statnum == STAT_ACTOR && !(t.cstat & 1), "trooper revived");
        }
        check(t.picnum == LIZTROOPDSPRITE, "missing trooper corpse");

        // Carry equipment into the next map and discard subsequent pickups on retry.
        p->ammo_amount[PISTOL_WEAPON] = 37;
        p->gotweapon |= 1 << SHOTGUN_WEAPON;
        p->curr_weapon = SHOTGUN_WEAPON;
        p->ammo_amount[SHOTGUN_WEAPON] = 9;
        p->inv_amount[GET_SHIELD] = 41;
        p->last_extra = 73;
        rt_levelnum = 3;
        check(!G_EnterLevel(MODE_EOL), "Duke 64 transition");
        check(RT_EnemiesLeft() == 54, "incorrect enemies left");
        p->ammo_amount[PISTOL_WEAPON] = 5;
        savebrief_t sv("Retry");
        check(!G_SavePlayer(sv, false), "Duke 64 save");
        check(!G_EnterLevel(MODE_GAME) && !G_LoadPlayer(sv), "Duke 64 load");
        for (int retry = 0; retry < 2; ++retry)
        {
            p->inv_amount[GET_SHIELD] = 0;
            p->ammo_amount[SHOTGUN_WEAPON] = 1;
            check(!G_EnterLevel(MODE_RESTART), "Duke 64 restart");
            check(p->ammo_amount[PISTOL_WEAPON] == 37 && p->ammo_amount[SHOTGUN_WEAPON] == 9 &&
                  (p->gotweapon & (1 << SHOTGUN_WEAPON)) && p->curr_weapon == SHOTGUN_WEAPON &&
                  p->inv_amount[GET_SHIELD] == 41 && sprite[p->i].extra == 73, "wrong retry inventory");
        }
    }
    else
        check(false, "unknown case");
    puts("Regression passed");
    exit(0);
}
