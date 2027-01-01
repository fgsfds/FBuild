"""Windows menu smoke tests. Only the disposable build contains the SDL driver."""

import argparse
import shutil
import subprocess
import tempfile
import time
import traceback
from pathlib import Path

import background
import build
import kit
import live
import ports
from profiles import GAMES


def inject(path, anchor, code):
    source = path.read_text(encoding="utf-8")
    if source.count(anchor) != 1:
        raise ValueError(f"Menu observer anchor changed in {path}: {anchor}")
    path.write_text(source.replace(anchor, anchor + "\n" + code), encoding="utf-8")


def compile_ports(folder):
    for name in build.sources():
        dst = folder / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(build.ROOT / name, dst)
    src = folder / "source"
    inject(src / "build/src/sdlayer.cpp", "void videoShowFrame(int32_t w)\n{",
           (kit.PACKAGE / "engine/menu_input.h").read_text())
    inject(src / "build/src/sdlayer.cpp", '#include "compat.h"', 'const char *testScreen = "";')
    for game in ("blood", "notblood"):
        inject(src / game / "src/gamemenu.cpp", "void CGameMenu::Draw(void)\n{",
               "    extern const char *testScreen;\n"
               "    testScreen = m_nItems && pItemList[0]->m_pzText ? pItemList[0]->m_pzText : \"\";")
    inject(src / "blood/common/savemenu.cpp", "int const x = SaveList::left, y = SaveList::top;", """
    extern const char *testScreen;
    for (auto const &row : list.rows)
    {
        if (row.slot < kQuickSaveSlot || row.slot == kExtendedSaveSlot) continue;
        if (item.at35) abort();
        if (row.slot == kQuickSaveSlot) testScreen = "LOAD WITH QUICK";
    }""")
    inject(src / "rr/src/menus.cpp", "static void Menu_PreDraw(MenuID_t cm, MenuEntry_t *entry, const vec2_t origin)\n{",
           '    extern const char *testScreen;\n'
           '    if (cm == g_currentMenu) testScreen = cm == MENU_KEYBOARDSETUP ? "KEYBOARD SETUP" :\n'
           '        cm == MENU_OPTIONS ? "OPTIONS":\n'
           '        cm == MENU_GAMESETUP ? "GAME SETUP":\n'
           '        cm == MENU_DISPLAYSETUP ? "DISPLAY SETUP":\n'
           '        cm == MENU_SCREENSETUP ? "HUD SETUP" :\n'
           '        cm == MENU_VIEWSETUP ? "VIEW SETUP" :\n'
           '        cm == MENU_COLCORR ? "COLOR CORRECTION" :\n'
           '        cm == MENU_VIDEOSETUP ? "VIDEO MODE" :\n'
           '        cm == MENU_RENDERERSETUP ? "RENDERER SETUP" :\n'
           '        cm == MENU_SOUND ? "SOUND SETUP":\n'
           '        cm == MENU_CONTROLS ? "CONTROL SETUP":\n'
           '        cm == MENU_KEYDEFAULTVERIFY || cm == MENU_KEYCLASSICVERIFY ? "RESET KEYS" : "OTHER";')
    # Seed two valid campaign records in the isolated profile. The test
    # cancels one deletion, confirms another and checks the untouched record.
    inject(src / "exhumed/src/menu.cpp", "int menu_Menu(int bInLevelMenus)\n{", """
    static bool seeded;
    if (!seeded)
    {
        seeded = true;
        GameStat state = {};
        state.nMap = 1;
        char first[25] = "FIRST", second[25] = "SECOND";
        if (!WriteCampaign(-1, nullptr, state) || !WriteCampaign(0, first, state) ||
            !WriteCampaign(1, second, state)) abort();
    }""")
    inject(src / "exhumed/src/menu.cpp", "static void menu_Heading(const char *title)\n{",
           "    extern const char *testScreen;\n    testScreen = title;")
    with (folder.parent / "build.log").open("wb") as log:
        subprocess.run(["make", "-j6", "blood", "notblood", "rr", "exhumed", "SDLCONFIG=", "LTO=0"],
                       cwd=folder, stdout=log, stderr=subprocess.STDOUT, check=True)


def script(port):
    # SDL scancodes. Negative delays let logos, menu transitions and saves finish.
    esc, enter, space, up, down, no, yes = 41, 40, 44, 82, 81, 17, 28
    shot = [-450, -1]
    steps = [-3600, esc, -950]
    expected = []
    if GAMES[port] == "blood":
        steps = [-4800, 59, -550, enter, 6, 21, 28, 19, 23, enter, -4900, 60] + shot
        steps += [76] + shot + [esc, esc, -530, 59, -450, enter] + shot
        # Create 12 named saves through the menu, past the old ten-slot limit.
        steps += [no, esc]
        for letter in range(4, 15):
            steps += [-800, 59, -420, 74, enter, letter, enter, -950]
        # F6 must leave the manual list alone and add a quicksave to Load.
        steps += [63, -1900, 59, -500, 74, down] + shot + [esc, -700, 60, -500, 74] + shot + [78] + shot + [77, 76] + shot
        # Load save 11 from the extended list and open the pause menu again.
        steps += [yes, -400, 77, enter, -4200, esc, -500, down, enter, -400]
        expected = ["LOAD", "DELETE", "OVERWRITE", "SAVE", "LOAD WITH QUICK", "LOAD WITH QUICK", "DELETE"]
    elif port == "rednukem":
        steps += [down, down, down, enter, -400]
    else:
        steps += [up, up, enter, -650]

    # All released ports use the same first four categories and keyboard path.
    steps += shot + [enter] + shot + [down, up, esc, -400] + shot + [down, enter] + shot
    expected += ["OPTIONS", "GAME SETUP", "OPTIONS", "DISPLAY SETUP"]
    steps += [enter] + shot + [esc, -400, down, enter] + shot + [esc, -400] + shot
    expected += ["HUD SETUP", "VIEW SETUP", "DISPLAY SETUP"]
    for page in ("SOUND SETUP", "CONTROL SETUP"):
        steps += [esc, -400, down, enter] + shot
        expected.append(page)
    steps += [enter, -400, down]
    steps += shot + [space] + shot + [no] + shot + [enter] + shot + [yes] + shot
    prompt = "CONFIRM" if port == "pcexhumed" else "RESET KEYS"
    expected += ["KEYBOARD SETUP", prompt, "KEYBOARD SETUP", prompt, "KEYBOARD SETUP"]
    if port == "pcexhumed":
        steps += [esc, esc, esc, -600, up, up, enter, -700, 76] + shot + [no, 76] + shot + [yes, -550]
        expected += ["CONFIRM", "CONFIRM"]
    return steps, expected


def check(port, folder, work):
    ports.stage(GAMES[port], work)
    for file in (port + ".exe", kit.PORT_PK3[port]):
        shutil.copyfile(folder / "output" / file, work / file)
    ports.write_config(work, port, ports.CONFIG.format(width=800, height=600))
    args = [str(work / (port + ".exe")), "-profile", ".", "-nosetup", "-nologo", "-nodemo",
            "-noautoload", "-noinstancechecking", "-level", "1"]
    if port == "rednukem":
        args.extend(["-gamegrp", "DUKE3D.GRP"])
    if port == "pcexhumed":
        args.append("-nosound")
    keys, expected = script(port)
    path = work / "keys"
    path.write_text(" ".join(map(str, keys)))
    env = live.environment(FB_MENU_SCRIPT=str(path))
    env.pop("SDL_VIDEODRIVER", None)
    with (work / "stdout.txt").open("wb") as log, subprocess.Popen(
        args, cwd=work, env=env, stdout=log, stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS,
    ) as proc:
        try:
            deadline = time.monotonic() + 120
            while path.exists() and time.monotonic() < deadline and proc.poll() is None:
                time.sleep(.1)
            if path.exists():
                raise AssertionError(f"Playback stopped or timed out, exit {proc.poll()}")
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
    screens = (work / "screens.txt").read_text(errors="replace").upper().splitlines()
    if len(screens) != len(expected) or any(want not in got for want, got in zip(expected, screens)):
        raise AssertionError(f"Expected {expected}, saw {screens}")
    if port == "pcexhumed":
        data = next(work.rglob("savgamea.sav")).read_bytes()
        if data[:25] != bytes(25) or data[25:32] != b"SECOND\0":
            raise AssertionError("Campaign deletion damaged another record or did not persist")
    if GAMES[port] == "blood":
        saved = {p.name for p in work.rglob("*.sav")}
        required = {f"game{i:04d}.sav" for i in range(10)} | {"manual0001.sav"}
        if not required <= saved or "manual0002.sav" in saved:
            raise AssertionError(f"Unexpected files after deleting manual save 12: {saved}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.worker:
        kit.BASE.mkdir(exist_ok=True)
        report = Path(tempfile.mkdtemp(prefix="menus-", dir=kit.BASE))
        print(report, flush=True)
        with tempfile.TemporaryDirectory(dir=report) as tmp:
            compile_ports(Path(tmp))
            return background.launch(["--build", tmp], report, worker=Path(__file__).resolve())
    key, folder = args.worker
    background.check_desktop(key)
    report = Path(folder)
    failed = False
    with (report / "runner.log").open("w") as log:
        for port in GAMES:
            try:
                with tempfile.TemporaryDirectory(dir=report) as tmp:
                    work = Path(tmp) / port
                    try:
                        check(port, args.build or report / "build", work)
                    finally:
                        folder = report / port
                        folder.mkdir(exist_ok=True)
                        for pattern in ("menu*.png", "screens.txt", "stdout.txt"):
                            for file in work.rglob(pattern):
                                shutil.copyfile(file, folder / file.name)
            except Exception:
                traceback.print_exc(file=log)
                print("FAIL", port, file=log, flush=True)
                failed = True
            else:
                print("PASS", port, file=log, flush=True)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
