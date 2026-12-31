"""Keep test windows on a private Win32 desktop without ever switching input desktops."""

import ctypes as ct
import re
import subprocess
import sys
import uuid
from ctypes import wintypes as wt
from pathlib import Path

U = ct.WinDLL("user32", use_last_error=True)
K = ct.WinDLL("kernel32", use_last_error=True)


def bind(dll, name, result, *args):
    f = getattr(dll, name)
    f.restype = result
    f.argtypes = args
    return f


class SI(ct.Structure):
    _fields_ = (
        [("cb", wt.DWORD), ("reserved", wt.LPWSTR), ("desktop", wt.LPWSTR), ("title", wt.LPWSTR)]
        + [(n, wt.DWORD) for n in ("x", "y", "cx", "cy", "charsx", "charsy", "attr", "flags")]
        + [
            ("show", wt.WORD),
            ("reserved_size", wt.WORD),
            ("reserved2", ct.c_void_p),
            ("in0", wt.HANDLE),
            ("out1", wt.HANDLE),
            ("out2", wt.HANDLE),
        ]
    )


class PI(ct.Structure):
    _fields_ = [("proc", wt.HANDLE), ("thr", wt.HANDLE), ("pid", wt.DWORD), ("tid", wt.DWORD)]


new = bind(
    U, "CreateDesktopW", wt.HANDLE, wt.LPCWSTR, wt.LPCWSTR, ct.c_void_p, wt.DWORD, wt.DWORD, ct.c_void_p
)
desktop = bind(U, "GetThreadDesktop", wt.HANDLE, wt.DWORD)
thread = bind(K, "GetCurrentThreadId", wt.DWORD)
object_info = bind(
    U,
    "GetUserObjectInformationW",
    wt.BOOL,
    wt.HANDLE,
    ct.c_int,
    ct.c_void_p,
    wt.DWORD,
    ct.POINTER(wt.DWORD),
)
close = bind(K, "CloseHandle", wt.BOOL, wt.HANDLE)
done = bind(U, "CloseDesktop", wt.BOOL, wt.HANDLE)
start = bind(
    K,
    "CreateProcessW",
    wt.BOOL,
    wt.LPCWSTR,
    wt.LPWSTR,
    ct.c_void_p,
    ct.c_void_p,
    wt.BOOL,
    wt.DWORD,
    ct.c_void_p,
    wt.LPCWSTR,
    ct.POINTER(SI),
    ct.POINTER(PI),
)
wait = bind(K, "WaitForSingleObject", wt.DWORD, wt.HANDLE, wt.DWORD)
exitcode = bind(K, "GetExitCodeProcess", wt.BOOL, wt.HANDLE, ct.POINTER(wt.DWORD))


def current():
    b = ct.create_unicode_buffer(512)
    n = wt.DWORD()
    if not object_info(desktop(thread()), 2, b, ct.sizeof(b), ct.byref(n)):
        raise ct.WinError(ct.get_last_error())
    return b.value


def check_desktop(expected=None):
    name = current()
    if not re.fullmatch(r"FBuildTest_[0-9a-f]{32}", name) or (expected and name != expected):
        raise RuntimeError("Refusing to run outside a private test desktop")


def launch(args, report, *, worker=None):
    """Only the coordinator runs here. The worker and its children share a hidden desktop."""
    key = "FBuildTest_" + uuid.uuid4().hex
    desk = new(key, None, None, 0, 0xC7, None)
    if not desk:
        raise ct.WinError(ct.get_last_error())
    log = report / "runner.log"
    pi = PI()
    try:
        si = SI()
        si.cb = ct.sizeof(si)
        si.desktop = key
        si.flags = 1
        si.show = 0
        if worker is None:
            worker = Path(__file__).with_name("run.py")
        cmd = ct.create_unicode_buffer(
            subprocess.list2cmdline(
                [sys.executable, "-u", str(worker), *args, "--worker", key, str(report)]
            )
        )
        if not start(
            sys.executable,
            cmd,
            None,
            None,
            False,
            subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS,
            None,
            str(Path.cwd()),
            ct.byref(si),
            ct.byref(pi),
        ):
            raise ct.WinError(ct.get_last_error())
        close(pi.thr)
        pos = 0
        while True:
            res = wait(pi.proc, 1000)
            if log.is_file():
                with log.open("r", encoding="utf-8", errors="replace") as stream:
                    stream.seek(pos)
                    print(stream.read(), end="", flush=True)
                    pos = stream.tell()
            if res == 0:
                break
            if res != 258:
                raise ct.WinError(ct.get_last_error())
        val = wt.DWORD()
        if not exitcode(pi.proc, ct.byref(val)):
            raise ct.WinError(ct.get_last_error())
        return val.value
    finally:
        if pi.proc:
            close(pi.proc)
        done(desk)
