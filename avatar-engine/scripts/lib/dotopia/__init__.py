"""DOTOPIA shared Blender helpers (run inside Blender's Python).

Importing this package inside Blender enforces the workspace-wide Blender job lock (dotopia.joblock):
one active Blender job at a time; a second job exits with code 75 before writing anything.
Set DOTOPIA_JOB_LOCK_DISABLE=1 only for read-only inspection sessions (documented exception)."""
import os as _os
import sys as _sys

if "bpy" in _sys.modules or _os.path.basename(_sys.executable).lower().startswith("blender"):
    if _os.environ.get("DOTOPIA_JOB_LOCK_DISABLE") != "1":
        from . import joblock as _joblock
        _joblock.guard_blender_process()
