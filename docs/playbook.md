# Field playbook: fixing and documenting a new bug

## 1. Reproduce and measure

- Locate the installed file under `~/.config/omalauncher/widgets/` (or the
  `omalauncher-pr`/`omarchy-widgets` checkout).
- Run the static checker: `bin/wlint <file>`.
- Run `owl-check <file>` and open its PNG output.
- For battery: `owl-usage.py --measure --no-cache`, note top widgets and timings
  (CPU ms/wall ms per poll). Save before numbers.
- For data: extract the source command/query, capture JSON/rows and
  `EXPLAIN QUERY PLAN` when SQLite is involved.

## 2. Fix minimally

- Choose rule from `docs/patterns.md`.
- Preserve behavior while idle; keep animation continuity (`frozen + time - wokeAt`).
- For shell field parsing, switch to US (`\037`) and validate URLs.
- For SQLite, keep the indexed column bare; confirm units per schema branch.
- For polls, widen intervals only as much as freshness allows; use `file(...)`
  sources and on-demand refresh controls where available.
- For games, only sleep when no effect/turn is pending and keep handlers reading live
  `time`.

## 3. Verify

- `owl-check <file>` compiles and renders.
- `java -jar tools/owl.jar review . <file>` (if store checkout available) passes.
- `bin/wlint <file>` has no unexpected findings.
- Before/after measurement table (mAh/day, CPU/wall, JSON equality, query plan).
- Check file size/line counts if copying large files (avoid 64 KiB truncation).

## 4. Submit with the store policy in mind

- If you do not own the folder: open an issue/PR under your folder only when the
  store accepts a clearly different entry, or submit a patch-copy PR with complete
  measurements and explicitly tag the original author; expect it may be closed in
  favor of the maintainer applying it upstream.
- One widget per PR, minimal diff, version bump, accurate `requires`, no secrets/personal
  paths.
- Explain root cause and verification commands in the body.

## 5. Update this repository

Every fix (especially battery) gets:

1. Row in `docs/pr-catalog.md` with state, root cause, fix, verification.
2. Detail on `docs/fixes/battery.md` or `correctness.md`; policy notes in
   `store-policy.md`; pattern in `patterns.md` if recurring.
3. New `wlint` rule + bad/good fixture if machine-detectable; run `./tests/run`.
4. Commit message `docs: record <widget> <fix>` or `wlint: add RULE for <pattern>`.

## 6. Quick commands

```sh
# self-test suite
./tests/run

# scan installed widgets
./bin/wlint ~/.config/omalauncher/widgets

# strict CI mode
./bin/wlint --strict --format json widgets/

# explain a rule
./bin/wlint --explain BAT001

# widget check (local environment)
owl-check ~/.config/omalauncher/widgets/<file>.owl
python3 ~/.cache/owl-usage/owl-usage.py --measure --no-cache
```
