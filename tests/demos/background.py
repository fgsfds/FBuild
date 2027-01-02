"""Keep test windows on a private Win32 desktop without ever switching input desktops."""

import ctypes as ct
import re
import subprocess
import sys
import uuid
from contextlib import contextmanager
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


get_station = bind(U, "GetProcessWindowStation", wt.HANDLE)
new_station = bind(U, "CreateWindowStationW", wt.HANDLE, wt.LPCWSTR, wt.DWORD, wt.DWORD, ct.c_void_p)
set_station = bind(U, "SetProcessWindowStation", wt.BOOL, wt.HANDLE)
close_station = bind(U, "CloseWindowStation", wt.BOOL, wt.HANDLE)
open_input = bind(U, "OpenInputDesktop", wt.HANDLE, wt.DWORD, wt.BOOL, wt.DWORD)


def object_name(handle):
    b = ct.create_unicode_buffer(512)
    n = wt.DWORD()
    if not object_info(handle, 2, b, ct.sizeof(b), ct.byref(n)):
        raise ct.WinError(ct.get_last_error())
    return b.value


def current():
    return object_name(desktop(thread()))


def check_station(station):
    # USEROBJECTFLAGS contains two BOOLs followed by the WSF_VISIBLE flags.
    flags = (wt.DWORD * 3)()
    if not station or not object_info(station, 1, flags, ct.sizeof(flags), None):
        raise ct.WinError(ct.get_last_error())
    if flags[2] & 1 or object_name(station).lower() == "winsta0":
        raise RuntimeError("Refusing to run on an interactive window station")


def check_desktop(expected=None, *, isolate_input=False):
    name = current()
    if not re.fullmatch(r"FBuildTest_[0-9a-f]{32}", name) or (expected and name != expected):
        raise RuntimeError("Refusing to run outside a private test desktop")
    if isolate_input:
        check_station(get_station())
        handle = open_input(0, False, 1)  # DESKTOP_READOBJECTS
        if handle:
            done(handle)
            raise RuntimeError("The test worker can access the input desktop")


@contextmanager
def private_desktop(key, isolate_input):
    # Different desktops on WinSta0 still share input resources. Give games
    # that capture the mouse a noninteractive station and a unique desktop.
    station = desk = None
    try:
        target = key
        if isolate_input:
            original = get_station()
            if not original:
                raise ct.WinError(ct.get_last_error())
            # Ask Windows for the noninteractive station for this logon.
            # Enumerate desktops, read attributes, create desktops and access atoms.
            station = new_station(None, 0, 0x2B, None)
            check_station(station)
            target = object_name(station) + "\\" + key
            if not set_station(station):
                raise ct.WinError(ct.get_last_error())
        try:
            desk = new(key, None, None, 0, 0xC7, None)
            if not desk:
                raise ct.WinError(ct.get_last_error())
        finally:
            if station and not set_station(original):
                raise ct.WinError(ct.get_last_error())
        yield target
    finally:
        if desk:
            done(desk)
        if station:
            close_station(station)


def launch(args, report, *, worker=None, isolate_input=False):
    """Only the coordinator runs here. The worker and its children share a hidden desktop."""
    key = "FBuildTest_" + uuid.uuid4().hex
    with private_desktop(key, isolate_input) as target:
        return run_worker(args, report, worker, key, target)


def run_worker(args, report, worker, key, target):
    log = report / "runner.log"
    pi = PI()
    try:
        si = SI()
        si.cb = ct.sizeof(si)
        si.desktop = target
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
