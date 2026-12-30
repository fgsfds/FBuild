"""Isolated test directories and shared launch settings for the Windows observers."""

import json
import os
import shutil
import subprocess
from pathlib import Path

from kit import EXPECTED, home, sha_file


def stage_files(game, folder, files):
    """Verify originals before making private copies. Never link to installed game files."""
    folder.mkdir(parents=True, exist_ok=False)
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
    files = json.loads((EXPECTED / "native-files.json").read_text())[g]
    if not dos:
        files = {n: h for n, h in files.items() if not n.upper().endswith(".EXE")}
    stage_files(g, folder, files)


def link_or_copy(source, target):
    try:
        os.link(source, target)
    except OSError:  # File system has no hard links.
        shutil.copyfile(source, target)


def environment(**options):
    import background

    background.check_desktop()
    return dict(
        os.environ,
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
