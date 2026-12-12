"""Cross-process execution lock for Blender CLI jobs (Phase 3 · T01). Stdlib only (system Python and
Blender's embedded Python).

Rules
  * at most ONE active Blender job per workspace: lock file `<workspace>/.locks/blender.lock`
  * atomic acquisition: os.open(O_CREAT | O_EXCL) — exactly one process can create the file
  * the lock records the owner: pid, process creation time (detects PID reuse), host, command, start time,
    token (handed to the child Blender process through the environment variable DOTOPIA_JOB_LOCK_TOKEN)
  * stale lock = owner process no longer exists, or the PID now belongs to a different process (creation time
    differs). Stale locks are reclaimed under a short-lived reclaim mutex (atomic mkdir) after re-reading the
    content, so two waiters can never delete a freshly created lock
  * the lock is released in `finally` / atexit, on success or failure
  * NOTHING is ever terminated: a live owner always wins; the caller waits (bounded) or exits with code 75

Usage
  with joblock.hold(cmd="..."):             # wrapper (scripts/blender_job.py) around a Blender subprocess
      ...
  joblock.guard_blender_process()          # inside Blender (called by dotopia/__init__.py): accept the
                                           # wrapper's token, or acquire for this process if run directly
"""
from __future__ import annotations

import atexit
import contextlib
import ctypes
import json
import os
import socket
import sys
import time
import uuid
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[3]
LOCK_DIR = WORKSPACE / ".locks"
LOCK_PATH = LOCK_DIR / "blender.lock"
RECLAIM_DIR = LOCK_DIR / "blender.lock.reclaim"
ENV_TOKEN = "DOTOPIA_JOB_LOCK_TOKEN"
ENV_WAIT = "DOTOPIA_JOB_LOCK_WAIT"
EXIT_BUSY = 75  # EX_TEMPFAIL
RECLAIM_STALE_S = 30.0


class LockBusy(RuntimeError):
    pass


# ------------------------------------------------------------------------------------ processes

def _win_creation_time(pid: int):
    """(alive, creation_time_100ns) through kernel32; no psutil."""
    k32 = ctypes.windll.kernel32
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
    if not h:
        # ERROR_ACCESS_DENIED (5): the process exists but belongs to someone else -> treat as alive
        return (ctypes.GetLastError() == 5), None
    try:
        code = ctypes.c_ulong()
        k32.GetExitCodeProcess(h, ctypes.byref(code))
        if code.value != 259:  # STILL_ACTIVE
            return False, None
        ft = [ctypes.c_ulonglong() for _ in range(4)]
        ok = k32.GetProcessTimes(h, *(ctypes.byref(x) for x in ft))
        return True, (int(ft[0].value) if ok else None)
    finally:
        k32.CloseHandle(h)


def process_identity(pid: int):
    """(alive, creation_marker). creation_marker distinguishes a reused PID; None if unknown."""
    if pid <= 0:
        return False, None
    if os.name == "nt":
        return _win_creation_time(pid)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False, None
    except PermissionError:
        return True, None
    try:
        with open(f"/proc/{pid}/stat", "rb") as fh:
            return True, int(fh.read().rsplit(b")", 1)[1].split()[19])
    except OSError:
        return True, None


def owner_alive(info: dict) -> bool:
    if info.get("host") not in (None, socket.gethostname()):
        return True  # another machine (shared folder): never assume stale
    alive, created = process_identity(int(info.get("pid", -1)))
    if not alive:
        return False
    if created is not None and info.get("pid_created") is not None and created != info["pid_created"]:
        return False  # PID reused by an unrelated process
    return True


# ---------------------------------------------------------------------------------------- lock

def read_lock():
    try:
        return json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        return {"unreadable": True}


def _try_create(info: dict) -> bool:
    LOCK_DIR.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(str(LOCK_PATH), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(info, fh, indent=1)
    return True


def _reclaim_if_stale(seen: dict) -> bool:
    """Remove the lock only if it is still the same stale content `seen`, under the reclaim mutex."""
    try:
        os.mkdir(RECLAIM_DIR)
    except FileExistsError:
        try:
            if time.time() - RECLAIM_DIR.stat().st_mtime > RECLAIM_STALE_S:
                os.rmdir(RECLAIM_DIR)  # a reclaimer died mid-way (held for milliseconds normally)
        except OSError:
            pass
        return False
    try:
        now = read_lock()
        if now is None:
            return True
        if now.get("token") != seen.get("token") or owner_alive(now):
            return False
        stale = LOCK_DIR / f"blender.lock.stale-{int(time.time())}-{uuid.uuid4().hex[:6]}"
        os.replace(LOCK_PATH, stale)
        return True
    finally:
        with contextlib.suppress(OSError):
            os.rmdir(RECLAIM_DIR)


def acquire(cmd: str = "", wait_s: float = 0.0, poll_s: float = 1.0, pid: int | None = None) -> dict:
    """Acquire or raise LockBusy (after waiting up to wait_s). Returns the lock record."""
    pid = os.getpid() if pid is None else pid
    info = {"pid": pid, "pid_created": process_identity(pid)[1], "host": socket.gethostname(),
            "cmd": cmd[:500], "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "token": uuid.uuid4().hex,
            "workspace": str(WORKSPACE)}
    deadline = time.time() + max(0.0, wait_s)
    while True:
        if _try_create(info):
            return info
        cur = read_lock()
        if cur is not None and not cur.get("unreadable") and not owner_alive(cur):
            if _reclaim_if_stale(cur):
                print(f"[joblock] reclaimed stale lock of pid {cur.get('pid')} ({cur.get('cmd', '')[:80]})",
                      file=sys.stderr)
                continue
        if time.time() >= deadline:
            raise LockBusy(f"Blender job lock held by pid {cur.get('pid') if cur else '?'} since "
                           f"{cur.get('started') if cur else '?'}: {(cur or {}).get('cmd', '')[:120]}")
        time.sleep(poll_s)


def release(info: dict) -> bool:
    """Delete the lock only if it is still ours (token match)."""
    cur = read_lock()
    if cur is None or cur.get("token") != info.get("token"):
        return False
    with contextlib.suppress(FileNotFoundError):
        os.remove(LOCK_PATH)
    return True


@contextlib.contextmanager
def hold(cmd: str = "", wait_s: float = 0.0):
    info = acquire(cmd, wait_s)
    try:
        yield info
    finally:
        release(info)


# ------------------------------------------------------------------------- inside Blender (guard)

_GUARD: dict = {}


def guard_blender_process():
    """Called once per Blender process by dotopia/__init__.py.
    - launched by the wrapper: the lock exists and carries our token -> nothing to do
    - launched directly: acquire for this process (wait DOTOPIA_JOB_LOCK_WAIT seconds, default 0), release at exit
    - lock busy -> print the owner and exit with code 75 before touching any output."""
    if _GUARD.get("done"):
        return
    _GUARD["done"] = True
    tok = os.environ.get(ENV_TOKEN)
    cur = read_lock()
    if tok and cur and cur.get("token") == tok and owner_alive(cur):
        _GUARD["mode"] = "wrapper"
        return
    try:
        info = acquire(" ".join(sys.argv), float(os.environ.get(ENV_WAIT, "0") or 0))
    except LockBusy as exc:
        print(f"[joblock] REFUSED: {exc}", file=sys.stderr)
        sys.stderr.flush()
        os._exit(EXIT_BUSY)
    _GUARD["mode"] = "self"
    atexit.register(release, info)
