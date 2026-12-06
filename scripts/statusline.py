"""Optional Claude Code status line.

Default: "proj · branch · model · 5h x% · 7d y% · ctx z% · $cost · time" -- built from whatever
Claude Code sends on stdin. A segment with nothing to show (no git repo, no cost data yet, plan
without rate limits) is skipped silently, never printed as empty or "n/a".

Records the official plan-limit percentages to ~/.claude-token-analyzer/limits.jsonl (unchanged
format, read by the dashboard) and, from those same samples, warns right here -- live, in color --
when the recent pace would hit a limit before it resets, instead of only in the once-a-day report.

Pick segments and their order with "statusline_order" in config.json (comma list; drop one to
hide it, add one to show it): project, git, model, effort, 5h, 7d, ctx, cost, time, lines, savings.
Colour with "statusline_theme" (default, nord, gruvbox, light, mono) and "statusline_color"
("auto" -- off when NO_COLOR is set, "always" or "never"). To keep your previous status line too,
set "statusline_chain" to its command; its output is shown after ours.

Install: /token-sentinel:setup-statusline. It points the status line at a launcher in
~/.claude-token-analyzer/ (see launcher.py), not at this file, because this file's folder changes
with every plugin version.
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import HOME, load_config  # noqa: E402
from limits import forecast, load_samples  # noqa: E402

RESET = "\033[0m"

# dim (separator), project, git_clean, git_dirty, model, ok, warn, crit, cost, time, lines_add, lines_del
THEMES = {
    "default": dict(dim="90", project="96", git_clean="92", git_dirty="93", model="95",
                     ok="92", warn="93", crit="91", cost="96", time="90", lines_add="92", lines_del="91"),
    "nord": dict(dim="38;5;102", project="38;5;110", git_clean="38;5;150", git_dirty="38;5;222", model="38;5;139",
                 ok="38;5;150", warn="38;5;222", crit="38;5;167", cost="38;5;110", time="38;5;102",
                 lines_add="38;5;150", lines_del="38;5;167"),
    "gruvbox": dict(dim="38;5;243", project="38;5;109", git_clean="38;5;142", git_dirty="38;5;214", model="38;5;175",
                     ok="38;5;142", warn="38;5;214", crit="38;5;167", cost="38;5;109", time="38;5;243",
                     lines_add="38;5;142", lines_del="38;5;167"),
    "light": dict(dim="90", project="34", git_clean="32", git_dirty="33", model="35",
                   ok="32", warn="33", crit="31", cost="34", time="90", lines_add="32", lines_del="31"),
}


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _theme(cfg):
    name = cfg.get("statusline_theme", "default")
    if name == "mono":
        return None
    return THEMES.get(name) or THEMES["default"]


def _wants_color(cfg):
    mode = cfg.get("statusline_color", "auto")
    if mode == "always":
        return True
    if mode == "never":
        return False
    return not os.environ.get("NO_COLOR")  # "auto"


def _paint(text, key, theme, enabled):
    if not enabled or not theme or key not in theme:
        return text
    return f"\033[{theme[key]}m{text}{RESET}"


def _level(pct, theme, enabled, warn_at=50, crit_at=80):
    key = "crit" if pct >= crit_at else "warn" if pct >= warn_at else "ok"
    return _paint(f"{pct:.0f}%", key, theme, enabled)


def _git(cwd):
    """(branch, dirty) for cwd, or None if it isn't a git repo / git isn't on PATH."""
    if not cwd or not os.path.isdir(cwd):
        return None
    try:
        br = subprocess.run(["git", "-C", cwd, "branch", "--show-current"], capture_output=True, text=True, timeout=0.3)
        if br.returncode != 0:
            return None
        branch = br.stdout.strip()
        if not branch:  # detached HEAD
            rev = subprocess.run(["git", "-C", cwd, "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=0.3)
            branch = rev.stdout.strip()
        if not branch:
            return None
        st = subprocess.run(["git", "-C", cwd, "status", "--porcelain"], capture_output=True, text=True, timeout=0.3)
        return branch, bool(st.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        return None


def _fmt_duration(ms):
    secs = int(ms / 1000)
    h, rem = divmod(secs, 3600)
    m = rem // 60
    return f"{h}h{m:02d}m" if h else f"{m}m" if m else f"{secs}s"


def _write_sample(p5, p7, five, seven):
    """Unchanged format/dedup from 0.2.x, so existing limits.jsonl history and the dashboard keep working."""
    if p5 is None and p7 is None:
        return
    try:
        os.makedirs(HOME, exist_ok=True)
        path = os.path.join(HOME, "limits.jsonl")
        last = os.path.join(HOME, ".limits_last")
        sig = f"{p5}|{p7}|{five.get('resets_at')}|{seven.get('resets_at')}"
        prev = open(last).read() if os.path.exists(last) else ""
        now = time.time()
        prev_sig, _, prev_t = prev.partition("@")
        if sig != prev_sig or now - float(prev_t or 0) > 600:
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"ts": round(now), "five_pct": p5, "five_reset": five.get("resets_at"),
                                    "seven_pct": p7, "seven_reset": seven.get("resets_at")}) + "\n")
            with open(last, "w") as f:
                f.write(f"{sig}@{now}")
    except OSError:
        pass


def build_line(data, cfg):
    theme, color = _theme(cfg), _wants_color(cfg)

    rl = data.get("rate_limits") or {}
    five, seven = rl.get("five_hour") or {}, rl.get("seven_day") or {}
    p5, p7 = _num(five.get("used_percentage")), _num(seven.get("used_percentage"))
    ctx = _num((data.get("context_window") or {}).get("used_percentage"))

    _write_sample(p5, p7, five, seven)
    samples = load_samples()
    fc = forecast(samples) if samples else None

    cwd = (data.get("workspace") or {}).get("current_dir") or data.get("cwd")
    model = (data.get("model") or {}).get("display_name") or (data.get("model") or {}).get("id")
    effort = (data.get("effort") or {}).get("level")
    cost = data.get("cost") or {}
    cur = (data.get("context_window") or {}).get("current_usage") or {}

    def limit_seg(pct, window_name, label):
        if pct is None:
            return None
        text = _level(pct, theme, color)
        if (fc or {}).get(window_name, {}).get("hits_at"):
            text += _paint("⚠", "crit", theme, color)  # pace would exhaust it before it resets
        return f"{label} {text}"

    def git_seg():
        g = _git(cwd)
        if not g:
            return None
        branch, dirty = g
        return _paint(branch + ("*" if dirty else ""), "git_dirty" if dirty else "git_clean", theme, color)

    def lines_seg():
        added, removed = cost.get("total_lines_added") or 0, cost.get("total_lines_removed") or 0
        if not added and not removed:
            return None
        return _paint(f"+{added}", "lines_add", theme, color) + "/" + _paint(f"-{removed}", "lines_del", theme, color)

    def savings_seg():
        cr = _num(cur.get("cache_read_input_tokens"))
        if not cr:
            return None
        total = (_num(cur.get("input_tokens")) or 0) + (_num(cur.get("cache_creation_input_tokens")) or 0) + cr
        return _paint(f"sav {cr / total * 100:.0f}%", "ok", theme, color) if total > 0 else None

    segments = {
        "project": lambda: _paint(os.path.basename(os.path.normpath(cwd)), "project", theme, color) if cwd else None,
        "git": git_seg,
        "model": lambda: _paint(str(model), "model", theme, color) if model else None,
        "effort": lambda: _paint(f"eff {effort}", "model", theme, color) if effort else None,
        "5h": lambda: limit_seg(p5, "five_hour", "5h"),
        "7d": lambda: limit_seg(p7, "seven_day", "7d"),
        "ctx": lambda: f"ctx {_level(ctx, theme, color)}" if ctx is not None else None,
        "cost": lambda: _paint(f"${_num(cost.get('total_cost_usd')):.2f}", "cost", theme, color) if _num(cost.get("total_cost_usd")) is not None else None,
        "time": lambda: _paint(_fmt_duration(_num(cost.get("total_duration_ms"))), "time", theme, color) if _num(cost.get("total_duration_ms")) is not None else None,
        "lines": lines_seg,
        "savings": savings_seg,
    }
    order = [s.strip() for s in cfg.get("statusline_order", "").split(",") if s.strip()]
    parts = [out for name in order for out in [segments.get(name, lambda: None)()] if out]
    return " · ".join(parts)


def main():
    try:  # stdout can default to a non-UTF-8 codepage (e.g. Windows); segments may use unicode (·, ⚠)
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass
    cfg = load_config()
    raw = sys.stdin.read()
    try:
        data = json.loads(raw or "{}")
    except ValueError:
        data = {}
    line = build_line(data, cfg)
    try:
        chain = cfg.get("statusline_chain")
        if chain:
            r = subprocess.run(chain, input=raw, capture_output=True, text=True, shell=True, timeout=3)
            extra = r.stdout.strip()
            if extra:
                line = f"{line}  {extra}" if line else extra
    except Exception:
        pass
    print(line)


if __name__ == "__main__":
    main()
