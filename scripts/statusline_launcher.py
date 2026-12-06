"""Token Sentinel status line launcher.

Copied by the plugin into ~/.claude-token-analyzer/statusline-launcher.py, a path that never changes,
so the status line command keeps working when a plugin update moves to a new versioned folder.
It runs the installed version's scripts/statusline.py: the one recorded at the last session start,
else the newest token-sentinel found in Claude Code's plugin cache. Prints nothing if neither exists.
"""
import glob
import os
import re
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _version_key(path):
    ver = os.path.basename(os.path.dirname(os.path.dirname(path)))
    return tuple(int(x) if x.isdigit() else -1 for x in re.split(r"[.\-+]", ver))


def target():
    try:
        with open(os.path.join(HERE, "plugin_root.txt"), encoding="utf-8") as f:
            p = os.path.join(f.read().strip(), "scripts", "statusline.py")
        if os.path.isfile(p):
            return p
    except OSError:
        pass
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    found = glob.glob(os.path.join(base, "plugins", "cache", "*", "token-sentinel", "*", "scripts", "statusline.py"))
    return max(found, key=_version_key) if found else None


if __name__ == "__main__":
    t = target()
    if t:
        sys.argv[0] = t
        runpy.run_path(t, run_name="__main__")
