"""Run ONE Blender CLI job under the workspace lock (Phase 3 · T01). System Python, stdlib only.

  C:/Python314/python.exe scripts/blender_job.py [--wait SECONDS] -- <blender args...>
  e.g. ... scripts/blender_job.py --wait 600 -- -b --factory-startup --python scripts/compose/compose_dotopia.py -- --combo all

* acquires .locks/blender.lock atomically (waits up to --wait seconds, default 0 -> exit 75 if busy)
* starts Blender with DOTOPIA_JOB_LOCK_TOKEN so the in-Blender guard (dotopia/__init__.py) accepts it
* releases the lock in `finally` (success, failure, Ctrl+C); never kills any process
* exit code = Blender's exit code (75 = lock busy)
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from dotopia import joblock  # noqa: E402  (system Python: no bpy -> no guard side effect)

BLENDER = os.environ.get("BLENDER", r"C:\Tools\blender-5.2-lts\blender-5.2.5-windows-x64\blender.exe")


def main(argv):
    wait = 0.0
    if "--" not in argv:
        print(__doc__)
        return 2
    head, args = argv[:argv.index("--")], argv[argv.index("--") + 1:]
    if "--wait" in head:
        wait = float(head[head.index("--wait") + 1])
    try:
        info = joblock.acquire("blender " + " ".join(args), wait)
    except joblock.LockBusy as exc:
        print(f"[blender_job] BUSY: {exc}", file=sys.stderr)
        return joblock.EXIT_BUSY
    env = dict(os.environ, **{joblock.ENV_TOKEN: info["token"]})
    proc = None
    try:
        proc = subprocess.Popen([BLENDER, *args], env=env, cwd=str(ROOT))
        while True:
            try:
                return proc.wait()
            except KeyboardInterrupt:  # the console delivers Ctrl+C to the child too; wait for it to finish
                continue
    finally:
        if proc is not None and proc.poll() is None:
            proc.wait()
        joblock.release(info)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
