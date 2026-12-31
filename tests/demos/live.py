"""Isolated test directories and shared launch settings for the Windows observers."""

import json
import os
import shutil
import subprocess
from pathlib import Path

from formats import DUKE, DUKE_ADDONS
from kit import EXPECTED, home, sha_file


def stage_files(game, folder, files):
    """Verify originals before making private copies. Never link to installed game files."""
    folder.mkdir(parents=True, exist_ok=False)
    copy_files(game, folder, files)


def copy_files(game, folder, files):
    for name, digest in files.items():
        if Path(name).name != name:
            raise ValueError(f"Expected a filename in the data manifest: {name}")
        path = home(game) / name
        if not path.is_file():
            raise FileNotFoundError(f"{game} requires {path}")
        if sha_file(path) != digest:
            raise ValueError(f"Unexpected {game} file: {path}. Check the release and configuration.")
        dest = folder / name
        shutil.copyfile(path, dest)
        if sha_file(dest) != digest:
            raise ValueError(f"Staging failed: {name}")


def native_data(g, folder, dos):
    manifest = json.loads((EXPECTED / "native-files.json").read_text())
    files = manifest[g]
    if not dos:
        files = {
            n: h for n, h in files.items()
            if not n.upper().endswith((".EXE", ".CUE", ".BIN")) and n != "CDROM.INI"
        }
    stage_files(g, folder, files)
    if g in DUKE_ADDONS:
        shared = ["DUKE3D.GRP", "TABLES.DAT", "PALETTE.DAT"]
        if dos:
            shared.append("DUKE3D.EXE")
        copy_files(DUKE, folder, {name: manifest[DUKE][name] for name in shared})


def link_or_copy(source, target):
    try:
        os.link(source, target)
    except OSError:  # File system has no hard links.
        shutil.copyfile(source, target)


def environment(**options):
    import background

    background.check_desktop()
    return dict(
        # Ignore inherited observer switches, including the ones that choose
        # direct input over native playback. Only this case may set them.
        {k: v for k, v in os.environ.items() if not k.upper().startswith("CC_")},
        SDL_AUDIODRIVER="dummy",
        SDL_VIDEODRIVER="dummy",
        **{k: str(v) for k, v in options.items()},
    )


def launch(wd, args, env, *, timeout):
    with (wd / "stdout.txt").open("wb") as out:
        proc = subprocess.run(
            args,
            cwd=wd,
            stdout=out,
            stderr=subprocess.STDOUT,
            env=env,
            timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS,
        )
    if proc.returncode:
        raise RuntimeError(f"Playback exited with status {proc.returncode}")
