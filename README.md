# Omarchy Widget Fixes & Field Guide

A record of bug fixes and battery/workflow improvements made to
[`SimonSchubert/omarchy-widgets`](https://github.com/SimonSchubert/omarchy-widgets),
[`SimonSchubert/omalauncher`](https://github.com/SimonSchubert/omalauncher), and related
widgets, plus the patterns behind them and a CLI test suite for catching the same
failures in future `.owl` files.

## What is here

| Path | Contents |
| --- | --- |
| [`docs/pr-catalog.md`](docs/pr-catalog.md) | Every relevant PR from `CoderCat346`, with outcome, root cause, fix and verification |
| [`docs/fixes/battery.md`](docs/fixes/battery.md) | Battery-drain fixes: clocks, animation, polling, fps and idle gating |
| [`docs/fixes/correctness.md`](docs/fixes/correctness.md) | Correctness fixes: shell parsing, URL probing, SQLite indexes, JSON and panels |
| [`docs/fixes/store-policy.md`](docs/fixes/store-policy.md) | The widget store's ownership rule and how PRs succeed under it |
| [`docs/patterns.md`](docs/patterns.md) | Recurring failure patterns, where they come from, and the minimal safe solution |
| [`docs/playbook.md`](docs/playbook.md) | Step-by-step runbook for finding, fixing, verifying and documenting a new bug |
| [`docs/testing.md`](docs/testing.md) | CLI test suite usage, rules and how to add regression cases |
| [`bin/wlint`](bin/wlint) | Standalone static checker for `.owl` files (`tools/wlint.py`) |
| [`tests/`](tests/) | Fixtures and self-tests for `wlint` (`./tests/run`) |

## Quick start

Requirements: Python 3.10+ (standard library only) for `wlint`, and `git` to clone.

```sh
./bin/wlint /path/to/widget.owl                 # scan one file
./bin/wlint /path/to/widgets-dir                # scan a directory tree of .owl files
./bin/wlint --format json --strict path/to/dir  # CI-friendly output; warnings fail
./bin/wlint --list-rules
./bin/wlint --explain SQL001
./tests/run                                     # self-tests
```

Exit codes: `0` clean (or warnings only without `--strict`), `1` errors (or any finding
with `--strict`), `2` usage or missing-file error.

`wlint` is deliberately conservative. `ERROR` findings are bugs that have shipped and
broken data or widgets; `WARN` findings are battery/correctness risks worth measuring.

## Maintaining this repo

Update this repository whenever a new bug is fixed — **especially every battery fix**:

1. Add or update the entry in [`docs/pr-catalog.md`](docs/pr-catalog.md).
2. Add the root cause and solution to the matching fix page
   (`battery.md`, `correctness.md`, `store-policy.md`) and, if it is a recurring
   pattern, to `patterns.md`.
3. If the bug can be detected from source, add a `wlint` rule and a bad/good fixture
   under `tests/fixtures/`, then run `./tests/run`.
4. Record measurements (before/after mAh/day, CPU/wall time, row counts) and the PR
   outcome (merged / applied upstream / closed and why).
