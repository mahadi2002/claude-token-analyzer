---
description: Show your 5-hour and weekly limit use in the status line and record it for the dashboard
allowed-tools: Read, Edit, Bash
---

Set up the Token Sentinel status line.

1. Read `~/.claude/settings.json` (create `{}` if it does not exist).
2. If it already has a `statusLine` whose command does not contain `token-sentinel`, `token-analyzer`, `statusline.py` or `statusline-launcher.py`, copy that command string into `statusline_chain` in `~/.claude-token-analyzer/config.json` (keep the file's other keys; create it with just that key if needed), so the old status line keeps showing after ours.
3. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/launcher.py"` (or `python` if `python3` is missing), replacing `${CLAUDE_PLUGIN_ROOT}` with this plugin's real absolute path. It installs a small launcher at `~/.claude-token-analyzer/statusline-launcher.py`, a path that survives plugin updates, and prints the command to use.
4. Set `statusLine` in `~/.claude/settings.json` to `{"type": "command", "command": "<the printed command>"}`. Change nothing else in the file.
5. Show the user the before/after `statusLine` value and say: the status line now shows segments picked by `statusline_order` in `~/.claude-token-analyzer/config.json` (project, git branch, model, 5h/7d/ctx %, cost, time by default — colour from `statusline_theme`), readings are saved to `~/.claude-token-analyzer/limits.jsonl`, and the dashboard's Plan limits card fills in after the next refresh. A line close to a limit now warns live if the recent pace would exhaust it before it resets. To undo, restore the previous `statusLine` value shown above.
