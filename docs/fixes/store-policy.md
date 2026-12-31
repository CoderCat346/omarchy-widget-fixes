# Widget store ownership policy

## Rule

Every store entry under `widgets/<author>/...`, `apps/<author>/...`,
`faces/<author>/...` belongs to that author. A PR may only modify files under the
contributor's own folder (`widgets/codercat346/`, `apps/codercat346/`,
`faces/codercat346/`). Modifications outside it fail the review check.

Maintainer exceptions:

- **Important security fixes** may be applied to the original author's entry while
  keeping the original author (example: shifted paid fields / URL-key confusion fixed
  upstream in `748dca4fc`).
- Fixes of broad value are often applied directly by the maintainer to the original
  author's file with the contributor credited as co-author (examples: warp tube 1.1,
  widget-drain 1.8, opencode-burn 1.5.1, control 1.6, games 1.3).
- Behavior-changing patches (e.g. water sleeping when idle, koi still until tapped)
  are declined; publish a clearly different entry under your own name with credit, or
  ask the original author to apply.

## How to submit fixes so they can land

1. **One widget/entry per PR.** Avoid mixing unrelated files or an unrelated stale
   change (e.g. `#423`/`#430` mixed quran-verse changes).
2. **Never submit a patch copy as the only fix and expect it merged.** A patch copy
   under your own username is acceptable for review/measurement but will usually be
   closed with "this belongs to @author". Prefer:
   - open a focused issue or comment with measurements and patch idea for the
     original author, or
   - open a PR under your own folder only if the store accepts a *clearly different*
     entry (rename/title/version 1.0/credit + README), or
   - patch your local installed copy for immediate use, and link the PR/measurements
     for the author to cherry-pick.
3. **Do not mix ownership changes with unrelated fixes.** Keep the diff minimal and
   explain root cause, reproduction, before/after measurements, and verification.
4. **Check file integrity.** A previous PR uploaded a widget truncated at 64 KiB
   mid-line (`#437`), losing the rest of the file and the actual fix. Verify size,
   count lines, compile with `owl-check`, and run `java -jar tools/owl.jar review`.
5. **Metadata on updates:** bump `version`, keep `requires { pacman: [...] }` matching
   commands, declare packages actually used (e.g. `curl` instead of `iputils`), and
   only include a preview if it reflects the real tile.
6. **Panels and stock files:** `omalauncher` stock widgets live under
   `app/src/main/assets/widgets/`; maintainers may prefer placing a general panel in
   the widget store once panels are supported. New stock files/gesture changes should
   be discussed in an issue first (`#310` was closed after being opened without asking).
7. **New faces/apps based on others:** rename, reset version to 1.0, publish under your
   username and credit the original in README and meta (`#462` hex nest).

## Outcome summary

| Outcome | Examples |
| --- | --- |
| Applied upstream with credit / co-author | `#434` (models JSON), `#435` (widget-drain 1.8), `#470` (warp tube), `#579` (control 1.6), `#597..#600` (games 1.3) |
| Applied by original author after patch PR | `#468` → pressure #471; `#469` → opencode-burn #472 |
| Security part fixed upstream; rest deferred to author | `#1381` → `748dca4fc` |
| Closed as patch copy (author owns entry) | `#1131`, `#1132`, `#1380`, `#1381`, `#601` (also design), `#437` (ownership + truncation) |
| Closed as duplicate or superseded | `#190..#192` (quran duplicate), `#423/#430` (succ. `#434`), `#431/#432` (succ. `#435`), `#433` |
| Declined design change | `omalauncher#272` (koi stays swimming) |
| Open | `omalauncher#304` (tab view panel) |
| Closed by author | `omalauncher#310` (gesture settings) |
