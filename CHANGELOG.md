# Changelog

## 0.4.0 (2026-12-07)

Requirements
- Python 3.10 or newer. 3.9 reached end of life in October 2025 and is no longer tested. Nothing uses 3.10-only features yet, so 3.9 (for example the `python3` from macOS's Command Line Tools) still runs today, but that may change without notice.

CI
- `actions/checkout` and `actions/setup-python` moved to v7 (Node 24), clearing GitHub's Node 20 deprecation warning.

## 0.3.1 (2026-12-07)

Fixed
- The status line no longer breaks after a plugin update. It used to run the script from the plugin's versioned folder (`.../token-sentinel/0.3.0/...`), which changes with every update. It now runs a small launcher at `~/.claude-token-analyzer/statusline-launcher.py` that always finds the installed version. Existing setups, including ones still pointing at an old `token-analyzer` folder, are switched over automatically at the next session start; only a `statusLine` that runs this plugin's own script is touched.

License
- `LICENSE` now explicitly lets you install and use the plugin, free, for personal or internal business purposes. Copying, modifying and redistributing it still need written consent.

## 0.3.0 (2026-12-07)

Renamed
- The plugin is now **Token Sentinel** (slug `token-sentinel`; was `token-analyzer`). Commands are `/token-sentinel:usage` and `/token-sentinel:setup-statusline`. Your data keeps its original location (`~/.claude-token-analyzer/`, `$CTA_HOME`) and format, so nothing needs migrating.
- **Upgrading from `token-analyzer`:** the old install won't update itself. Run `/plugin marketplace update mahadi-plugins`, `/plugin uninstall token-analyzer@mahadi-plugins`, `/plugin install token-sentinel@mahadi-plugins`, restart Claude Code, then `/token-sentinel:setup-statusline` if you use the status line.

License
- Now all rights reserved (see `LICENSE`); the README and manifests said Apache-2.0 and have been corrected.

CI
- The Linux Python 3.9 job runs on `ubuntu-22.04`; `ubuntu-latest` no longer has a 3.9 build for `setup-python`.

New
- Status line v2: themeable, multi-segment (`statusline_order`: project, git branch, model, effort, 5h/7d/ctx %, cost, session time, lines changed, cache savings -- pick and order your own). Colour via `statusline_theme` (`default`, `nord`, `gruvbox`, `light`, `mono`) and `statusline_color`.
- The 5-hour/weekly limit segments warn live, in colour, when the recent pace would exhaust the limit before it resets, using the same forecast the dashboard already calculated.
- A matching live nudge: "at the recent pace you'd hit your 5-hour/weekly limit around HH:MM" -- once per session, from the status line's own recorded samples, no transcript or extra cost needed.
- The daily report now calls out the 5-hour forecast too, not just the weekly one.

## 0.2.0 (2026-10-21)

Accuracy
- Costs now use Anthropic's price for each model, with 1-hour cache writes (2x input) and 5-minute writes (1.25x) priced separately. Earlier versions counted every write at 1.25x and treated all models alike, which under-counted usage. Prices live in `data/pricing.json`.
- "Weighted tokens" are now cost expressed in Sonnet 5 input tokens; a unit switch also shows API-equivalent dollars or % of your 5-hour limit.
- Resumed sessions are flagged once the prompt cache has expired (1 hour on a subscription, 5 minutes on an API key) instead of after 24 hours.
- New leak rules: model switch mid-session, auto-compaction, noisy tool output, top-tier model on light steps.
- Each request gets at most one leak cause, so nothing is counted twice. "Avoidable" is shown as a range: likely to possible.
- 5-hour windows are built from exact request times.
- The context target is your own 30-day median, kept between 60k and 150k (or set your own).

New
- Plan limits: an optional status line (`/token-analyzer:setup-statusline`) records Claude Code's official 5-hour and weekly limit percentages; the dashboard shows them with reset times and a "runs out at this pace" forecast.
- Live nudges: a one-line warning before a prompt when the context is large or the cache has expired. No tokens used; turn off with `"nudges": false`.
- Session drill-down: tap a session to see its context per request over time, with leaks and compactions marked.
- Copy buttons on tips (handoff prompt, /compact instruction, CLAUDE.md-style rules) and a "Copy summary" for sharing without names.
- Tools & MCP servers and Models breakdowns; calendar heatmap; tap a bar to zoom into a day or month.
- "Hide names" privacy mode.
- Claude Desktop local-agent sessions are read too when present.

Design and accessibility
- Donut charts replaced with sorted bars; text labels on every coloured element; chart summaries for screen readers; keyboard access to drill-downs; "updated" time in the header.

Engineering
- Incremental parsing: only new or changed log files are read on refresh.
- Tests for every leak rule, pricing, windows, limits, nudges and the status line; CI on Windows, macOS and Linux with Python 3.9 to 3.13; `tools/release.py`.

Settings: `resume_idle_hours` and `weights` from 0.1.x are no longer used (see above); existing config files keep working.

## 0.1.0 (2026-10-21)
- First public release.
