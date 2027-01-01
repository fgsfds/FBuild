"""Build private playback observers from the checkout and its bundled DOSBox Pure source."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from kit import BASE, PACKAGE, PORT_PK3, sha_file

ROOT = PACKAGE.parents[1]
ENGINE = PACKAGE / "engine"
PIN = "a4a0bab7f8931433588f2fcad9045c85b277373d"
ARCHIVE = PACKAGE / "vendor/dosbox-pure-1.0-preview6.tar.xz"
ARCHIVE_SHA256 = "5ec361e8b5edf02fda018165b87e215b6c51d81f52e1ac7f1290e3aca433a6ce"
RUNTIME = ("libgcc_s_seh-1.dll", "libstdc++-6.dll", "libwinpthread-1.dll")
TARGETS = ("ports", "dos", "scripted")
PORT_FILES = (*(app + ".exe" for app in PORT_PK3), *PORT_PK3.values())
CORE = "dosbox_pure_libretro.so"


def git(folder, *args):
    return subprocess.check_output(["git", "-C", folder, *args])


def sources():
    # Test local edits, including new files. Never copy prior build products or a user's profile.
    paths = git(
        ROOT,
        "ls-files",
        "-z",
        "--cached",
        "--others",
        "--exclude-standard",
        "--",
        "source",
        "platform",
        "Common.mak",
        "GNUmakefile",
        *PORT_PK3.values(),
    )
    return [os.fsdecode(p) for p in paths.split(b"\0") if p and (ROOT / os.fsdecode(p)).is_file()]


def fingerprint(files):
    stamp = hashlib.sha256()
    for name in sorted(files):
        stamp.update(name.encode() + b"\0" + bytes.fromhex(sha_file(ROOT / name)))
    return stamp.hexdigest()


def inputs(target):
    patch = ENGINE / (target + ".patch")
    if target == "ports":
        return [patch, ENGINE / "observer.h", ENGINE / "red_controls.h", ENGINE / "input_replay.h",
                ENGINE / "regressions.h"]
    if target == "dos":
        return [patch, ENGINE / "observe.h", ENGINE / "head.cpp"]
    return [patch, ENGINE / "clockhead.cpp"]


def outputs_for(target):
    if target == "ports":
        return PORT_FILES
    if target == "dos":
        return (CORE, "dosrunner.exe", *RUNTIME)
    return (CORE, "clockhead.exe", *RUNTIME, "zlib1.dll")


def unpack_core(folder):
    if sha_file(ARCHIVE) != ARCHIVE_SHA256:
        raise ValueError("Bundled DOSBox Pure source checksum mismatch.")
    with tarfile.open(ARCHIVE, mode="r:xz") as archive:
        if archive.pax_headers.get("comment") != PIN:
            raise ValueError("Unexpected DOSBox Pure revision.")
        archive.extractall(folder, filter="data")


def verify(target):
    folder = BASE / target
    manifest = folder / "build.json"
    if not manifest.is_file():
        raise ValueError(f"Build {target} first with python tests/demos/build.py {target}")
    info = json.loads(manifest.read_text(encoding="utf-8"))
    if set(info["files"]) != set(outputs_for(target)):
        raise ValueError(f"Incomplete {target} manifest. Rebuild the observer.")
    if info["hooks"] != {p.name: sha_file(p) for p in inputs(target)}:
        raise ValueError(f"Observer changed. Rebuild {target}.")
    if target == "ports" and info["sources"] != fingerprint(sources()):
        raise ValueError("FBuild source changed. Rebuild ports before testing.")
    if target != "ports" and (
        info["revision"] != PIN
        or info.get("source_sha256") != ARCHIVE_SHA256
        or sha_file(ARCHIVE) != ARCHIVE_SHA256
    ):
        raise ValueError("Rebuild the pinned emulator.")
    for name, expected in info["files"].items():
        if sha_file(folder / name) != expected:
            raise ValueError(f"Rebuild {target}. File changed: {name}")
    return info


def apply(folder, patch):
    # A Windows checkout can contain both CRLF and LF source files.
    for line in patch.read_text(encoding="utf-8").splitlines():
        if line.startswith("--- a/"):
            path = folder / line[6:]
            path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
    git(folder, "-c", "core.autocrlf=false", "apply", "--whitespace=nowarn", str(patch))


def build(target, args):
    BASE.mkdir(exist_ok=True, parents=True)
    out = BASE / target
    log = BASE / (target + "-build.log")
    print(f"Building {target}. Log: {log}", flush=True)
    patch, *headers = inputs(target)
    info = {
        "hooks": {p.name: sha_file(p) for p in inputs(target)},
        "compiler": subprocess.check_output(["g++", "--version"], text=True).splitlines()[0],
    }
    with tempfile.TemporaryDirectory(prefix="build-", dir=BASE) as tmp, log.open("wb") as stream:
        folder = Path(tmp)

        def compile_cmd(*cmd):
            stream.write((subprocess.list2cmdline(cmd) + "\n").encode())
            stream.flush()
            subprocess.run(cmd, cwd=folder, stdout=stream, stderr=subprocess.STDOUT, check=True)

        # A private .git keeps git apply confined to this temporary build tree.
        git(folder, "init", "-q")
        outputs = outputs_for(target)
        if target == "ports":
            files = sources()
            info["sources"] = fingerprint(files)
            info["revision"] = git(ROOT, "rev-parse", "HEAD").decode().strip()
            for name in files:
                dst = folder / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, dst)
            for header in headers:
                shutil.copyfile(header, folder / header.name)
            apply(folder, patch)
            compile_cmd(
                "make",
                f"-j{args.jobs}",
                "blood",
                "notblood",
                "rr",
                "exhumed",
                "SDLCONFIG=",
                "LTO=0",
                "VC_REV=local",
                "VC_BRANCH=master",
                "VC_HASH=" + info["revision"][:9],
            )
            if info["sources"] != fingerprint(sources()):
                raise ValueError("Sources changed during the build. Run the build again.")
        else:
            unpack_core(folder)
            info["revision"] = PIN
            info["source_sha256"] = ARCHIVE_SHA256
            apply(folder, patch)
            if target == "dos":
                shutil.copyfile(headers[0], folder / "observe.h")
            compile_cmd("make", f"-j{args.jobs}")
            exe = "dosrunner.exe" if target == "dos" else "clockhead.exe"
            compile_cmd(
                "g++",
                "-O2",
                "-Ilibretro-common/include",
                str(headers[-1]),
                CORE,
                *(["-lz"] if target == "scripted" else []),
                "-o",
                exe,
            )
            # Keep the runtime next to each observer for playback from a regular shell.
            bindir = Path(shutil.which("g++")).resolve().parent
            for name in outputs:
                if name.endswith(".dll"):
                    shutil.copyfile(bindir / name, folder / name)
        products = folder / "output" if target == "ports" else folder
        info["files"] = {name: sha_file(products / name) for name in outputs}
        out.mkdir(exist_ok=True)
        for name in outputs:
            shutil.copyfile(products / name, out / name)
        (out / "build.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    verify(target)
    print("Verified", out, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=(*TARGETS, "all"))
    parser.add_argument("--jobs", "-j", type=int, default=4)
    options = parser.parse_args()
    if not 1 <= options.jobs <= 64:
        parser.error("Use 1 to 64 build jobs.")
    if sys.platform != "win32":
        parser.error("The live observers use the Windows x64 MinGW toolchain.")
    for name in TARGETS if options.target == "all" else (options.target,):
        build(name, options)
