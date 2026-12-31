# Correctness fixes

## opencode-burn paid candidate parsing

PRs `#1381` (closed as patch copy; security part fixed upstream in `748dca4fc` for
2.0.1) and `#1379` sibling `#1380` (DB index).

**Bugs.**

1. **Tab IFS collapse.** The paid/candidate reader used
   `IFS=$(printf '\t') read -r cpid cu ckey cmdl`. Tab is an IFS whitespace character,
   so `read` collapses empty fields and shifts columns. A local model with no
   `baseURL` (`ollama`, model `qwen-coder-local`) moved the model id into the URL
   field, which was then probed with curl twice (6s each) plus node. The same shift
   could mix URL/key/model in `paid-cands` and the remote cache.
2. **Unvalidated URL probe.** Candidate values reached `curl` without checking for an
   `http://` or `https://` scheme, causing failed DNS/network work (and potentially
   sending credentials/requests to wrong hosts if fields shifted).
3. **Uncached discovery.** `opencode api GET /api/provider` ran twice on every 5m poll
   even though providers change rarely.
4. **No fast path.** With no `paid.json`/remote provider, the poll still started
   probes and node scripts.
5. **Repeated jq reads.** `paid.json` was read with eight jq calls per poll.

**Fixes.**

- Use US (`0x1f`, `printf '\037'`) as the field separator so empty fields survive.
- Guard candidate URLs before probing:
  `case "$cu" in http://*|https://*) ;; *) continue ;; esac`.
- Cache the `opencode api` provider query for 1 hour with a marker file
  (`paid-local.v2.at`), invalidated when `opencode.json` is newer (`-nt`).
- Read `paid.json` once with jq.
- Fast path: if no `paid.json`/remote, hourly cache is fresh and empty, return
  `{"ok":0,"why":"setup"}` immediately.
- Warm poll ~21 ms CPU vs ~1.1–1.4 s before; cold refresh ~0.8s.

`wlint`: `SHELL001` (ERROR tab IFS), `SHELL002` (unguarded URL probe),
`SHELL003` (uncached `opencode api`).

## opencode-burn models JSON (`omarchy-widgets#423/#430/#432/#434`)

**Bug.** The `models` array in the `db` source was built with nested
`json_group_array(...)` inside `json_object(...)` without `json(...)` around the
subselect. SQLite emitted it as a JSON *string*:

```json
"models": "[{\"m\":\"big-pickle\",\"used\":118,...}]"
```

`let lrows = db.models ?? []` then held one text value, so `cur` was null; the tile
showed `…`/quiet and the screen said "nothing today".

**Fix.** Wrap the subselect: `json((SELECT json_group_array(json_object(...)) ...))`.
Version 1.5.0 → 1.5.1. Verified by extracting the `db` command and checking the JSON
type before/after, plus rendering screen comparison (~3800 pixels differed).
Maintainer applied directly to `jaquesbody/opencode-burn` as `fcd6ae43`; earlier
duplicate PRs were closed.

## opencode-burn DB time index (`omarchy-widgets#1380`)

**Bug.** Today's usage query filtered `time_created/1000 >= :day` on
`session_message` (milliseconds schema). Wrapping the indexed column in arithmetic
prevented SQLite range search: `SCAN session_message USING INDEX ...` plus temp
B-tree. On a 96 MB DB this cost ~100 ms CPU / 175 ms wall per 5m poll.

**Fix.** For the `session_message` branch use native milliseconds:
`time_created >= :day*1000` (older `message` branch keeps its units). Query plan
becomes `SEARCH session_message USING INDEX session_message_time_created_idx
(time_created>?)`; ~45 ms CPU / 125 ms wall, same rows and totals. Closed as patch
copy; original author welcome to apply. `wlint`: `SQL001`.

## quran-verse widget (`omarchy-widgets#190/#191/#192`)

Initial widget attempts failed/duplicated an existing widget: review noted the API
wraps the ayah in an object (so the tile never showed an ayah); #192 closed as
duplicate of #223. Lesson: capture API response shape and check the store for
duplicates before submitting.

## tab-view panel (`omalauncher#304`)

New `tab-view.owl` panel for swiping down: each home page as a card with tiles drawn
in their cells and faces; tap jumps with `launcher("page:…")` (owl 15). Reads
`~/.config/omalauncher/home/layout.toml` with `awk` (base install, no extra package),
parses both generated and hand-written `[[page.tiles]]`, single quotes, `[cover]` /
`[unfolded]` sections. Source is `optional` so panel still opens without Linux.
Poll 5s → 60s (49 → 4.2 mAh/day estimate); rebased onto upstream `main` in two commits
(`d5d72663` feature, `c11506f1` 60s poll). PR is open; maintainer prefers store
placement once panels are supported.

## hex nest face (`omarchy-widgets#462`)

Based on druspect's hex command; after review moved to `faces/codercat346/hex-nest`
with new title/version 1.0 and README credit. Merged. Pattern: changes that alter
workflow substantially become a new entry under your own name with credit.

## taskwatch (`omarchy-widgets#580`)

Merged standalone process/memory monitor adapted from control face with credit in
header, meta and README. Uses two `/proc` snapshots for recent CPU; first poll shows 0%
until second snapshot exists. No shared `sleep`; memory 1m, processes 15s.

## Control face network display (`omarchy-widgets#579`)

See battery page for polling changes. Correctness fixes: ping stream showed `offline`
forever because ICMP blocked even though HTTP worked; replaced with HTTPS latency
probe, failed probes show offline instead of stale number; public IP read with
`status` so failures show offline; removed arithmetic expansion misread as a command by
the store checker. Applied as `6070e564` (control 1.6).
