# Common problems, patterns and solutions

## 1. Battery drain shapes

| Pattern | Why it costs | Minimal safe fix | Detection |
| --- | --- | --- | --- |
| Continuous `time` reads | Keeps frame clock at full `fps` even when tile is idle | `state awake` gate + frozen clock state; screen-only `time` inside `screen { }` | `wlint BAT001`; analyzer duty model |
| Static `fps:` on animated app | Idle still renders at fixed rate | Conditional `fps: awake ? N : low` or omit animation when idle | `wlint BAT004` |
| `clock every 1s` | Re-renders whole view every second | ≥5s for display clock, 30s for relative labels/debounce via own timer | `wlint BAT002` |
| 2–5s kernel/process poll | Shell spawn + fork cost on proot; data changes slowly | 30s–2m; keep history length by lowering sample count, update labels | `wlint BAT003` |
| Network/SSH/sqlite polls every 30–60s | `curl`/`ssh`/`sqlite3` process overhead and radio | 5m for DBs/logs, 10m–6h for remote/static data; add manual refresh if staleness matters | measurement + review |
| Polling a static file with a command | Spawns `jq`/`awk` on schedule | `source x = file("path") json` (watched, zero idle cost) | review |
| Always-on `ping`/stream | Outlives screen and fails on blocked ICMP | Occasional HTTPS probe with timeout; report offline on failure | measurement |
| Assumed 60 Hz/long duty in analyzer | Overestimates and hides real bugs | Parse normal-speed `fps:`, exclude map keys (`time:`), model app-open/panel/tap/screen duties | widget-drain analyzer |
| Missing `wokeAt`/freeze continuity | Animation jumps when sleeping/waking | `frozen + time - wokeAt` and `when (awake && time < wokeAt)` re-anchor | visual test |
| Sleeping mid-effect | Game freezes during long turn/effect | Only return to sleep once nothing is still playing | emulator/owl-check |
| Handlers gated unnecessarily | Input/tap handlers break | Handlers only run while awake; they may read live `time` | code review |

## 2. Shell parsing and probing

- **Never set `IFS` to tab, space, newline or any IFS-whitespace char for `read` when
  fields can be empty.** Whitespace IFS collapses adjacent delimiters. Use a
  non-whitespace delimiter (`\037` unit separator) or a JSON/structured parser
  (`jq`/python).
- **Validate external values before network tools.** Check `http://*|https://*` before
  `curl`; a shifted field or model name otherwise becomes a hostname (DNS delay,
  credential mix-up).
- **Cache slow discovery.** `opencode api` can take seconds; cache provider/session
  lists with a marker timestamp, invalidate on config file change (`-nt`), and give
  empty results a fast path.
- **Batch JSON reads.** One `jq` invocation reads multiple fields vs eight spawns.
- **Avoid shared `sleep`.** Snapshot twice for CPU deltas; show 0% on first poll.

## 3. SQLite

- **Keep predicates sargable.** Never wrap an indexed column in arithmetic
  (`time_created/1000 >= :day`); convert the bind value instead
  (`time_created >= :day*1000`) after confirming units per schema branch.
- **Verify with `EXPLAIN QUERY PLAN`** and compare rows/totals before/after.
- **Embed nested JSON arrays with `json(...)`.** Otherwise SQLite stores them as
  quoted strings and the Owl expression receives text instead of rows.

## 4. Owl language / data flow

- `source x = file(...)` is watched and costs nothing idle; command sources always
  spawn.
- Sources marked `optional` let panels/widgets still open when Linux data is missing.
- Use `state` booleans for tap/visibility gating rather than recomputing.
- Check API response envelope shape before binding (`#192`).

## 5. Testing and measurement

1. Static checks: `owl-check <file>` (compile + preview) and
   `java -jar tools/owl.jar review . <file>`.
2. Battery: `python3 ~/.cache/owl-usage/owl-usage.py --measure --no-cache` (or the
   repo's analyzer) comparing per-widget mAh/day before/after.
3. Data correctness: extract the source command or query and diff JSON/rows
   before/after; use `EXPLAIN QUERY PLAN` for SQL changes; check file size/line count
   for truncation.
4. Runtime: run `wlint` in CI/hooks to catch known patterns early.

## 6. Contribution patterns

- Patch copies under your username are usually closed for co-authored entries. Prefer
  focused PRs the maintainer can apply upstream with credit, or patch only your own
  clearly different entry with attribution.
- One widget per PR; never bundle unrelated stale changes.
- Provide measurements and verification commands in the PR body; maintainers often
  apply directly and credit co-authors.
- Avoid opening large design changes without an issue first (`#310`).
- For behavior-changing redesigns, publish your own entry (new name/version 1.0,
  README credit) or pitch the change to the original author.
