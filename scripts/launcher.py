"""Keeps the status line pointed at a path that survives plugin updates.

install()          copy statusline_launcher.py to ~/.claude-token-analyzer/statusline-launcher.py and
                   record this plugin's folder in plugin_root.txt (run at every session start)
repair_settings()  if ~/.claude/settings.json runs statusline.py from a versioned plugin-cache folder
                   (token-sentinel, or token-analyzer before the rename), point it at the launcher
command()          the statusLine command string

Run directly (as /token-sentinel:setup-statusline does) to install and print the command.
"""
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import HOME, PLUGIN_ROOT  # noqa: E402

LAUNCHER = os.path.join(HOME, "statusline-launcher.py")
VERSIONED = re.compile(r"plugins[\\/]+cache[\\/].*(token-sentinel|token-analyzer)[\\/].*statusline\.py")


def settings_path():
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    return os.path.join(base, "settings.json")


def command():
    p = LAUNCHER.replace("\\", "/")
    return f'python3 "{p}" 2>/dev/null || python "{p}"'


def install():
    os.makedirs(HOME, exist_ok=True)
    src = os.path.join(PLUGIN_ROOT, "scripts", "statusline_launcher.py")
    with open(src, encoding="utf-8") as f:
        new = f.read()
    old = open(LAUNCHER, encoding="utf-8").read() if os.path.exists(LAUNCHER) else None
    if old != new:
        shutil.copyfile(src, LAUNCHER)
    root_file = os.path.join(HOME, "plugin_root.txt")
    prev = open(root_file, encoding="utf-8").read().strip() if os.path.exists(root_file) else None
    if prev != PLUGIN_ROOT:
        with open(root_file, "w", encoding="utf-8") as f:
            f.write(PLUGIN_ROOT)


def repair_settings():
    """Returns True if settings.json was changed. Touches only a statusLine that runs our own script."""
    path = settings_path()
    if not os.path.exists(path):
        return False
    with open(path, encoding="utf-8-sig") as f:
        s = json.load(f)
    sl = s.get("statusLine")
    if not isinstance(sl, dict) or not VERSIONED.search(sl.get("command") or ""):
        return False
    sl["command"] = command()
    tmp = path + ".token-sentinel.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)
    return True


if __name__ == "__main__":
    install()
    print(command())
