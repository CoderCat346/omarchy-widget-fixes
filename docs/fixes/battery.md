# Battery fixes

Most widget drain on a phone running Linux under proot comes from three things:
frame-clock reads while idle, always-on shells/network polls, and high-rate clocks.
The fixes below cover every battery PR in this history.

## Tap-gated animation

**Problem.** Reading the animation clock (`time`) unconditionally keeps the launcher
redrawing the tile at the widget's `fps` all day. Games, the koi pond, warp tube and
water did this on title screens, settled states and even while idle.

**Fix pattern.**

- Add `state awake = false` and a frozen clock state/value.
- Hide every non-handler `time` read behind `awake`:
  `let anim = awake ? (time >= wokeAt ? frozen + time - wokeAt : frozen) : frozen`.
- Wake on tap (`wokeAt = time`); go back to sleep on a short tick only when nothing is
  still playing (for games, effects/turns may need to finish before sleeping).
- Handlers (`onTap`, active `every` actions) may keep reading `time` because they only
  run while awake.
- For widgets whose animation is only in the full-screen view, put `time` reads inside
  `screen { }` (costs only screen-open minutes).

**Applied in.**

- `omalauncher#272` proposed koi-pond sleeping; the maintainer declined the design
  change (koi should stay alive) but applied the separate `fps:` battery-saver and
  battery-saver line instead.
- `omarchy-widgets#470` warp tube 1.1 — applied upstream by maintainer with credit.
- `omarchy-widgets#597..#600` cryptdeck, fireteam, runeclash, wildkin 1.3 — applied
  upstream in `d036d1cf` with credit; maintainer kept handlers reading `time` and
  waited until nothing was playing before sleeping.
- `omarchy-widgets#601` water 2.2 — closed as an author-design change; water belongs to
  iSlate1 and freezing it changes the look. The pattern still helped the four games.
- `omarchy-widgets#431/#435` widget-drain analyzer itself now models tap-gated and
  screen-only animation so estimates reflect it.

**Verification.** Measure with `owl-usage.py --measure --no-cache`; expected idle cost
for a curated tile drops below a few mAh/day. Check `owl-check` renders, and use the
emulator/owl review where available.

## Idle animation and clocks

### bismuth (`omarchy-widgets#1131`)

The app's background `Shader` read `time`, redrawing at 12 fps while open; a
`clock every 1s` redrew the whole view every second.

Fix:

- Draw a static backlight bloom instead of reading `time` continuously.
- `now` clock 1s → 30s.
- Search debounce uses its own 1s wait counter instead of the clock.
- Installed-package scan 30m (was 15m); `aurHelper` check 1h (was 10m).
- `version` 1.0.1 → 1.1.

Outcome: closed by maintainer because it is a patch copy of
`ghostonthe3rdfloor/bismuth`; values documented so the original author can apply them.
Analyzer with fixed model: ~0.05 mAh/day; actual installed patched idle result
0.06 mAh/day.

### widget-drain analyzer (`omarchy-widgets#1132`, #424/#431/#435)

The analyzer overcharged:

- `ANIM_RE` matched an object/map key `time:` in bismuth's version history, treating a
  static app as 60 Hz animation. Keys followed by `:` are no longer animation reads.
- Apps were charged with widget `visible` share (6 h/day) instead of only while open;
  apps now cost 5 min/day (`MODEL["appOpen"]`).
- Explicit `fps:` was ignored and everything charged at 60 Hz; parsed `fps:` 1–60 is
  now used.
- Panels not opened by any gesture cost 0; gesture panels pay sources all day but
  animation only when open (default 3 min/day).
- Tap-gated animation with a state starting `false` set `true` in `onTap` costs
  `tapAnim` 3 min/day.
- Screen-only animation (`time` only inside `screen { }`) costs screen-open minutes.

Result: bismuth reported 172.65 → 0.05 mAh/day; overall widget totals reflected real
use. Upstream versions 1.8 and 2.0 applied by maintainer (`d21d6327`, etc.).

## Polling intervals

### pressure (`omarchy-widgets#468`)

- `/proc/meminfo` `awk` every 2s → 30s (`source k`).
- `ps ... | head -10` every 15s → 2m (`source top`).
- `history(pct, 60)` → `history(pct, 20)` preserves ten-minute trace at 30s samples.
- Labels updated to match; version 1.2.
- Original author applied it in #471 (merged); #468 closed.

### water (`omarchy-widgets#601`)

While-awake gate plus `fps` 8 → 1 when asleep; 120.7 → 1.6 mAh/day in the estimator.
Closed due to ownership/design (see above).

### widgets/games (`omarchy-widgets#597..#600`)

Each game's report was 224.4 → 2.8 mAh/day with the wake/sleep gate applied upstream.

### koi pond (`omalauncher#272`)

Proposed `awake` + `frozen` clock; maintainer kept swimming as a design decision and
pointed to existing `fps:` fix (`1007cb2`) and battery-saver line (`370e626`).

## Command spawns and network

### tab view panel (`omalauncher#304`)

`tab-view.owl` reads `~/.config/omalauncher/home/layout.toml` with `awk`. A 5s poll
cost ~48.7 mAh/day; 60s polls cost 4.22 mAh/day (about 49 → 4.2 mAh/day). Branch was
rebased onto upstream `main` with 60s poll; PR remains open pending store support for
panels or a gesture decision.

### opencode-burn (`omarchy-widgets#469`, #1381, #1380)

- `#469` (1.5.2): SQLite poll 60s → 5m; ssh phone copy 60s → 10m; Zen lineup 30m → 2h;
  host battery 10m → 6h; `now` clock 1s → 5s; limits became a watched
  `file("~/.config/opencode-burn/limits.json")` source instead of spawning `jq`; added
  a refresh control. Author applied in #472.
- `#1381` (2.0.1): paid-source probe when there is no paid provider. Fixes tab-IFS field
  collapse, adds URL-scheme guard, caches `opencode api` providers for 1h invalidated
  by `opencode.json`, single `jq` read of `paid.json`, fast-path setup when no paid
  node and hourly cache is fresh/empty. Warm poll ~21 ms CPU vs ~1.1–1.4 s; cold
  refresh ~0.8s. Closed by maintainer; parsing/security part fixed upstream in
  `748dca4fc` (2.0.1), hourly cache left to original author jaquesbody.
- `#1380` (2.0.1): indexed SQLite query for today's usage. `time_created/1000 >= :day`
  prevented index range use; `time_created >= :day*1000` uses
  `session_message_time_created_idx`. ~100 → ~45 ms CPU, 175 → 125 ms wall per poll;
  same JSON output. Closed because patch copy; original author can apply.

### control face (`omarchy-widgets#579`)

- Always-on `ping` stream (also showed offline on blocked ICMP) replaced with 2-minute
  HTTPS latency probe via `curl`; `iputils` dependency removed.
- Added `android.network` byte counters for download/upload rates and net chip.
- Shell polls slowed: memory 5s → 1m, processes 3s → 15s, interfaces 1m → 5m, updates
  30m → 6h, clock 1s → 5s, system 10s → 1m, weather 30m → 1h, public IP 15m → 1h.
- Public IP read with `status` so failures show offline instead of stale address.
- Removed shell arithmetic expansion misread by store checker.
- 67.0 → 12.2 mAh/day; maintainer applied to main as `6070e564` (control 1.6).

### taskwatch (`omarchy-widgets#580`)

Merged standalone process/memory monitor: memory every 1m, processes every 15s, no
shared `sleep`; first CPU sample is 0% until a second snapshot exists. Credited control
face as inspiration/adaptation.

## Baseline snapshot (2026-12-31)

After all local patches, widget-drain analyzer (`--measure --no-cache`) reported
**25.4 mAh/day total** (~0.5%/day on a 5000 mAh battery), all widgets under 5 mAh/day:

| Widget | mAh/day |
| --- | ---: |
| heavy | 4.73 |
| opencode-burn | 4.26 |
| tab view | 4.22 |
| owl manager | 3.38 |
| fetch | 2.67 |

Green threshold in the analyzer report: 40 mAh/day per widget.
