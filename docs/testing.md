# Testing and `wlint`

`tools/wlint.py` (wrapped by `bin/wlint`) is a dependency-free Python 3 static
checker that encodes failure modes from this fix history.

## Commands

```sh
./bin/wlint path/file.owl [more files/dirs]
./bin/wlint --format json --strict path/
./bin/wlint --list-rules
./bin/wlint --explain SHELL001
./tests/run
```

Directories are scanned recursively for `*.owl` (hidden files/dirs skipped).

## Rules

| Rule | Severity | Detects | Reference |
| --- | --- | --- | --- |
| `BAT001` | WARN | `time` read in widget/app code without a `state awake` gate | `docs/fixes/battery.md#tap-gated-animation` |
| `BAT002` | WARN | `clock` source polling faster than 5s | `docs/fixes/battery.md#polling-intervals` |
| `BAT003` | WARN | `cmd`/`http` source polling faster than 30s | `docs/fixes/battery.md#polling-intervals` |
| `BAT004` | WARN | Static numeric `fps:` on an entry | `docs/fixes/battery.md#idle-animation-and-clocks` |
| `SHELL001` | ERROR | Tab/whitespace `IFS` with `printf '\t'`, `$'\t'` or literal tab, causing empty-field collapse | `docs/fixes/correctness.md#opencode-burn-paid-candidate-parsing` |
| `SHELL002` | WARN | Candidate value reaching `curl` without an `http://`/`https://` scheme guard | `docs/fixes/correctness.md#opencode-burn-paid-candidate-parsing` |
| `SHELL003` | WARN | `opencode api` discovery without cache/freshness guard (`-nt`, `paid-local`, `lage=`) | `docs/fixes/correctness.md#opencode-burn-paid-candidate-parsing` |
| `SQL001` | WARN | `time_created/1000 >= :day` arithmetic preventing index use | `docs/fixes/correctness.md#opencode-burn-db-time-index` |

Notes:

- `SHELL002` and `SHELL003` are intentionally conservative heuristics; review
  findings in context. Add scheme validation patterns (`case "$u" in http://*|https://*)`,
  regex guard) to satisfy `SHELL002`.
- `BAT001` ignores wallpapers (their shader clock is managed by the wallpaper surface)
  and `clock` sources; it flags animation clock reads without an awake state.

## Fixtures

- `tests/fixtures/bad/`: one minimal `.owl` per rule (tab IFS, unguarded URL, uncached
  opencode api, non-sargable SQL, untapped `time`, fast clock, short poll, static fps).
- `tests/fixtures/good/`: fixed counterparts with awake gate, slow polls, US
  delimiter + URL guard + cache, and native millisecond SQL.

`tests/test_wlint.py` verifies every rule triggers on its bad fixture, good fixtures
are clean, the catalog is complete, CLI exit codes work (clean=0, error=1, strict
warnings=1), JSON output scans directories, and `--list-rules`/`--explain` work.

## Adding a rule

1. Implement `check_<name>(text) -> list[(line, message)]` in `tools/wlint.py`.
2. Register a `Rule` in `RULES` with a docs reference.
3. Add bad and good fixtures and extend `test_wlint.py` expectations.
4. Run `./tests/run`.
