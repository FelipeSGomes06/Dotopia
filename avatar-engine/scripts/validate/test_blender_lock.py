"""Tests of the Blender job lock (dotopia.joblock + scripts/blender_job.py). System Python, stdlib only.

  C:/Python314/python.exe scripts/validate/test_blender_lock.py [--with-blender]

Cases (each isolated; the real lock file is used, so run it while no Blender job is active):
  1 atomic acquire / release; second acquire while held -> LockBusy (no waiting)
  2 bounded wait: a holder releases after 2 s -> a waiter with --wait 10 gets the lock
  3 race: 8 processes acquire simultaneously -> exactly one wins
  4 stale lock of a dead process (holder killed by the TEST itself: a child it started) -> reclaimed
  5 PID reuse: lock naming a LIVE pid with a different creation time -> treated as stale
  6 live owner always wins: lock owned by a live process is never removed and the process is untouched
  7 failure inside the job -> lock released (wrapper with a Blender script that raises)        [--with-blender]
  8 direct Blender run while the wrapper holds the lock -> refused with exit 75, output untouched [--with-blender]
  9 wrapper success -> exit 0, lock gone                                                      [--with-blender]
Writes previews/phase-03-bodies/validation/blender_lock_test.json
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from dotopia import joblock  # noqa: E402
from dotopia import outputs  # noqa: E402  T02 output isolation

PY = sys.executable
OUT = outputs.PREVIEWS / "validation/blender_lock_test.json"
HOLD = ("import sys,time; sys.path.insert(0, r'{lib}'); from dotopia import joblock; "
        "i=joblock.acquire('test-holder'); print('HELD', flush=True); time.sleep({t}); joblock.release(i)")
RACE = ("import sys,time; sys.path.insert(0, r'{lib}'); from dotopia import joblock\n"
        "while time.time() < {t0}: time.sleep(0.001)\n"
        "try:\n i=joblock.acquire('race'); print('WIN', flush=True); time.sleep(1.5); joblock.release(i)\n"
        "except joblock.LockBusy: print('LOSE', flush=True)")
LIB = str(ROOT / "scripts" / "lib")


def clean():
    if joblock.LOCK_PATH.exists():
        cur = joblock.read_lock()
        if cur and joblock.owner_alive(cur):
            raise SystemExit(f"a live job holds the lock ({cur}); run the test when Blender is idle")
        joblock.LOCK_PATH.unlink()


def case1():
    clean()
    a = joblock.acquire("t1")
    try:
        joblock.acquire("t1b", 0)
        busy = False
    except joblock.LockBusy:
        busy = True
    rel = joblock.release(a)
    return {"ok": busy and rel and not joblock.LOCK_PATH.exists(), "second_refused": busy, "released": rel}


def case2():
    clean()
    p = subprocess.Popen([PY, "-c", HOLD.format(lib=LIB, t=2)], stdout=subprocess.PIPE, text=True)
    p.stdout.readline()
    t0 = time.time()
    i = joblock.acquire("t2", wait_s=10, poll_s=0.2)
    waited = time.time() - t0
    joblock.release(i)
    p.wait()
    return {"ok": 1.0 < waited < 6.0, "waited_s": round(waited, 2)}


def case3():
    clean()
    t0 = time.time() + 1.5
    ps = [subprocess.Popen([PY, "-c", RACE.format(lib=LIB, t0=t0)], stdout=subprocess.PIPE, text=True) for _ in range(8)]
    outs = [p.communicate()[0].strip() for p in ps]
    return {"ok": outs.count("WIN") == 1 and outs.count("LOSE") == 7, "results": outs}


def case4():
    clean()
    p = subprocess.Popen([PY, "-c", HOLD.format(lib=LIB, t=60)], stdout=subprocess.PIPE, text=True)
    p.stdout.readline()
    held_by = joblock.read_lock()["pid"]
    p.kill()   # the test kills ITS OWN child to simulate a crashed job (the lock code never kills anything)
    p.wait()
    t0 = time.time()
    i = joblock.acquire("t4", wait_s=0)
    joblock.release(i)
    stale = sorted(joblock.LOCK_DIR.glob("blender.lock.stale-*"))
    return {"ok": held_by == p.pid and bool(stale), "reclaimed_in_s": round(time.time() - t0, 3),
            "stale_copy": stale[-1].name if stale else None}


def case5():
    clean()
    me = os.getpid()
    alive, created = joblock.process_identity(me)
    fake = {"pid": me, "pid_created": (created or 0) + 12345, "host": joblock.socket.gethostname(),
            "cmd": "fake-reused-pid", "token": "fake"}
    joblock.LOCK_DIR.mkdir(exist_ok=True)
    joblock.LOCK_PATH.write_text(json.dumps(fake), encoding="utf-8")
    stale = not joblock.owner_alive(fake)
    i = joblock.acquire("t5", 0)
    joblock.release(i)
    return {"ok": alive and created is not None and stale, "creation_time_available": created is not None}


def case6():
    clean()
    p = subprocess.Popen([PY, "-c", HOLD.format(lib=LIB, t=4)], stdout=subprocess.PIPE, text=True)
    p.stdout.readline()
    try:
        joblock.acquire("t6", wait_s=1, poll_s=0.2)
        refused = False
    except joblock.LockBusy:
        refused = True
    still = p.poll() is None and joblock.LOCK_PATH.exists()
    p.wait()
    return {"ok": refused and still and p.returncode == 0, "holder_untouched": still, "holder_exit": p.returncode}


def blender_cases():
    res = {}
    tmp = Path(tempfile.mkdtemp(prefix="dotopia_lock_"))
    fail_py = tmp / "fail.py"
    fail_py.write_text(f"import sys; sys.path.insert(0, r'{LIB}'); import dotopia\nraise RuntimeError('boom')\n",
                       encoding="utf-8")
    ok_py = tmp / "ok.py"
    marker = tmp / "written.txt"
    ok_py.write_text(f"import sys, time; sys.path.insert(0, r'{LIB}'); import dotopia\n"
                     f"open(r'{marker}', 'w').write('x'); time.sleep(float(sys.argv[-1]))\n", encoding="utf-8")
    job = [PY, str(ROOT / "scripts/blender_job.py")]
    clean()
    r = subprocess.run(job + ["--", "-b", "--factory-startup", "--python-exit-code", "3", "--python", str(fail_py)],
                       capture_output=True, text=True)
    res["7_failure_releases"] = {"ok": r.returncode == 3 and "boom" in r.stderr + r.stdout and not joblock.LOCK_PATH.exists(),
                                 "exit": r.returncode, "error_seen": "boom" in r.stderr + r.stdout}
    clean()
    holder = subprocess.Popen(job + ["--", "-b", "--factory-startup", "--python", str(ok_py), "--", "12"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    for _ in range(200):
        if marker.exists():
            break
        time.sleep(0.1)
    started = marker.exists()
    if started:
        marker.unlink()
    d = subprocess.run([joblock.os.environ.get("BLENDER", r"C:\Tools\blender-5.2-lts\blender-5.2.5-windows-x64\blender.exe"),
                        "-b", "--factory-startup", "--python", str(ok_py), "--", "0"], capture_output=True, text=True)
    res["8_direct_run_refused"] = {"ok": started and d.returncode == joblock.EXIT_BUSY and not marker.exists(),
                                   "exit": d.returncode, "stderr_tail": d.stderr.strip().splitlines()[-1:]}
    holder.wait()
    res["9_wrapper_success"] = {"ok": holder.returncode == 0 and not joblock.LOCK_PATH.exists(), "exit": holder.returncode}
    return res


def main():
    res = {}
    for n, fn in (("1_atomic", case1), ("2_bounded_wait", case2), ("3_race_8_processes", case3),
                  ("4_stale_dead_pid", case4), ("5_pid_reuse", case5), ("6_live_owner_wins", case6)):
        res[n] = fn()
        print(n, json.dumps(res[n]))
    if "--with-blender" in sys.argv:
        for n, v in blender_cases().items():
            res[n] = v
            print(n, json.dumps(v))
    for p in joblock.LOCK_DIR.glob("blender.lock.stale-*"):
        p.unlink()
    res["all_ok"] = all(v["ok"] for v in res.values() if isinstance(v, dict))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("LOCK_TEST_ALL_OK", res["all_ok"])
    return 0 if res["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
