import builtins
import os
import runpy
import sys
import threading
import traceback

_lock = threading.Lock()
_started = False
_last_error = ""

# Save original builtins.type and Chaquopy's import override
_orig_type = builtins.type
_builtin_fn_type = _orig_type(ord)
_chaquopy_import = builtins.__import__


def _patched_type(*args):
    # PYCRYPT / JXE-SHIELD v5.0 checks `type(__import__) is type(ord)`
    # across its nested shells. On Android/Chaquopy, builtins.__import__
    # is a Cython override (java.chaquopy.import_override), so that check
    # returns False and breaks decryption with ValueError in chr().
    if len(args) == 1 and args[0] is _chaquopy_import:
        return _builtin_fn_type
    return _orig_type(*args)


def _patch_builtins():
    if builtins.type is not _patched_type:
        builtins.type = _patched_type


def _run(files_dir):
    global _last_error
    try:
        app_dir = os.path.dirname(os.path.abspath(__file__))
        if app_dir not in sys.path:
            sys.path.insert(0, app_dir)
        if files_dir and files_dir not in sys.path:
            sys.path.insert(0, files_dir)

        try:
            os.chdir(app_dir)
        except Exception:
            pass

        # Ensure patch stays active while app.py and br_engine.py load
        # (including all nested JXE-SHIELD shells).
        _patch_builtins()
        runpy.run_module("app", run_name="__main__", alter_sys=True)
    except SystemExit as e:
        if e.code not in (None, 0):
            _last_error = f"Server exited with code: {e.code}"
    except Exception:
        _last_error = traceback.format_exc()


def start_in_thread(files_dir=""):
    global _started, _last_error
    with _lock:
        if _started:
            return
        _started = True
        _last_error = ""
        t = threading.Thread(target=_run, args=(files_dir,), daemon=True, name="PiyasBotServer")
        t.start()


def get_last_error():
    return _last_error
