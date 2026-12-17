"""Process helpers on plain Windows API, so the skill needs no compiled package beyond pywin32 and Pillow."""
import ctypes, sys
from ctypes import wintypes as w

if sys.platform == 'win32':
    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    k32.OpenProcess.restype = k32.CreateToolhelp32Snapshot.restype = w.HANDLE
    k32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    for _f in (k32.CloseHandle, k32.GetExitCodeProcess, k32.GetProcessTimes, k32.TerminateProcess, k32.Process32FirstW, k32.Process32NextW):
        _f.argtypes = None
QUERY, TERMINATE, STILL_ACTIVE = 0x1000, 0x0001, 259


class ENTRY(ctypes.Structure):
    _fields_ = [('size', w.DWORD), ('usage', w.DWORD), ('pid', w.DWORD), ('heap', ctypes.c_size_t), ('module', w.DWORD), ('threads', w.DWORD),
                ('parent', w.DWORD), ('priority', w.LONG), ('flags', w.DWORD), ('exe', w.WCHAR * 260)]


def started(pid):
    """start time of a RUNNING process (100 ns units), or None; pid + start time identify a process even if Windows reuses the pid"""
    h = k32.OpenProcess(QUERY, False, pid)
    if not h:
        return None
    h = w.HANDLE(h)
    try:
        code, t = w.DWORD(), [w.FILETIME() for _ in range(4)]
        k32.GetExitCodeProcess(h, ctypes.byref(code))
        if code.value != STILL_ACTIVE or not k32.GetProcessTimes(h, *[ctypes.byref(x) for x in t]):
            return None
        return (t[0].dwHighDateTime << 32) | t[0].dwLowDateTime
    finally:
        k32.CloseHandle(h)


def tree(pid):
    """the process and everything it launched; empty when it is gone"""
    root = started(pid)
    if root is None:
        return set()
    snap, e, kids = w.HANDLE(k32.CreateToolhelp32Snapshot(2, 0)), ENTRY(), {}
    e.size = ctypes.sizeof(ENTRY)
    ok = k32.Process32FirstW(snap, ctypes.byref(e))
    while ok:
        kids.setdefault(e.parent, []).append(e.pid)
        ok = k32.Process32NextW(snap, ctypes.byref(e))
    k32.CloseHandle(snap)
    found, todo = {pid}, [(pid, root)]
    while todo:
        p, born = todo.pop()
        for c in kids.get(p, []):
            t = started(c)
            if c not in found and t and t >= born:        # an older "child" belongs to a previous owner of that pid
                found.add(c)
                todo.append((c, t))
    return found


def kill(pid):
    h = k32.OpenProcess(TERMINATE, False, pid)
    if h:
        k32.TerminateProcess(w.HANDLE(h), 1)
        k32.CloseHandle(w.HANDLE(h))
