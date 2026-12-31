---
name: New fix to document
about: Record a new widget bug fix (especially a battery fix)
title: "fix: "
labels: documentation
---

## Widget / entry
- Name, version, link to PR/commit:

## Bug / root cause
- What was wrong, and why (include measurement if battery-related):

## Fix
- What changed:

## Verification
- Before/after mAh/day, CPU/wall, JSON/rows, query plan, `owl-check`, `owl.jar review`:

## Repository updates
- [ ] `docs/pr-catalog.md` updated
- [ ] `docs/fixes/battery.md` or `correctness.md` updated
- [ ] `docs/patterns.md` updated if recurring
- [ ] `wlint` rule + bad/good fixtures added if machine-detectable, `./tests/run` passes
