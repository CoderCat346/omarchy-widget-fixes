#!/usr/bin/env python3
"""wlint - static regression checks for Omarchy widget fixes.

The rules in this file encode failure modes found in real Omarchy widget
PRs.  They are intentionally conservative: warnings highlight patterns worth
measuring, while errors are patterns that have caused real breakage.

Usage:
    python3 tools/wlint.py [--format text|json] [--strict] [--list-rules]
                           [--explain RULE] path [path ...]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from typing import Callable, Iterable


@dataclass
class Rule:
    id: str
    name: str
    severity: str  # "ERROR" or "WARN"
    summary: str
    reference: str
    check: Callable[[str], list[tuple[int, str]]]


@dataclass
class Finding:
    rule: str
    severity: str
    path: str
    line: int
    message: str
    reference: str


def _line_no(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _noncomment_lines(text: str) -> list[tuple[int, str]]:
    """Yield (1-based line number, line) outside obvious comment lines."""
    out: list[tuple[int, str]] = []
    for i, line in enumerate(text.splitlines(), 1):
        st = line.lstrip()
        if st.startswith("//") or st.startswith("#") or st.startswith("*"):
            continue
        out.append((i, line))
    return out


def _owl_code_lines(text: str) -> list[tuple[int, str]]:
    """Owl expression lines, skipping comments and triple-quoted payloads."""
    out: list[tuple[int, str]] = []
    in_triple = False
    for i, line in enumerate(text.splitlines(), 1):
        # Count triple quotes before deciding; a one-line """...""" is skipped.
        count = line.count('"""')
        active = not in_triple
        if active:
            st = line.lstrip()
            if not (st.startswith("//") or st.startswith("#") or st.startswith("*")):
                # Strip an inline triple-quoted segment so it is not mistaken
                # for Owl expression code, while keeping the surrounding line.
                cleaned = re.sub(r'""".*?"""', "", line)
                if cleaned.strip():
                    out.append((i, cleaned))
        if count % 2 == 1:
            in_triple = not in_triple
    return out


def _parse_interval(seconds: int, unit: str) -> int:
    return seconds * {"s": 1, "m": 60, "h": 3600}[unit]


def _sources(text: str) -> list[dict]:
    """Extract source declarations, interval and kind with a small scanner."""
    lines = text.splitlines()
    found: list[dict] = []
    for i, line in enumerate(lines):
        m = re.match(r"^(\s*)source\s+(\w+)\s*=\s*(.*)$", line)
        if not m:
            continue
        indent = len(m.group(1))
        name, expr = m.group(2), m.group(3).strip()
        if expr.startswith("clock"):
            kind = "clock"
        elif re.match(r"cmd\s*\(", expr):
            kind = "cmd"
        elif re.match(r"http\s*\(", expr):
            kind = "http"
        elif re.match(r"stream\s*\(", expr):
            kind = "stream"
        elif re.match(r"file\s*\(", expr):
            kind = "file"
        elif expr.startswith("android."):
            kind = "android." + expr.split(".", 1)[1].split("(")[0].split()[0]
        else:
            kind = "other"

        chunk = [line]
        in_triple = line.count('"""') % 2 == 1
        j = i + 1
        while j < len(lines):
            nxt = lines[j]
            st = nxt.strip()
            if not in_triple and st:
                nindent = len(nxt) - len(nxt.lstrip(" "))
                if nindent <= indent and (
                    re.match(
                        r"^(source|state|let|on\b|when\b|every\b|at\b|screen\s*\{|"
                        r"widget\b|panel\b|app\b|face\b|keybar\b|strip\b|wallpaper\b|"
                        r"Text\b|Row\b|Column\b|Box\b|Canvas\b|Shader\b|\})",
                        st,
                    )
                    or st.startswith("}")
                ):
                    break
            chunk.append(nxt)
            if nxt.count('"""') % 2 == 1:
                in_triple = not in_triple
            j += 1

        # Interval is wherever `every Ns|m|h` appears in the declaration,
        # ignoring comment lines.
        interval = None
        for cl in chunk:
            if cl.lstrip().startswith("//") or cl.lstrip().startswith("#"):
                continue
            em = re.search(r"\bevery\s+(\d+)\s*([smh])\b", cl)
            if em:
                interval = _parse_interval(int(em.group(1)), em.group(2))
                break
        found.append(
            {"line": i + 1, "name": name, "kind": kind, "every": interval}
        )
    return found


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------

def check_time_without_awake(text: str) -> list[tuple[int, str]]:
    if re.search(r"\bstate\s+awake\b", text):
        return []
    # Skip wallpapers: their shader clock is managed by the wallpaper surface.
    if re.search(r'^\s*wallpaper\s+"', text, re.M):
        return []
    hits: list[tuple[int, str]] = []
    pat = re.compile(r"(?<![\w.$-])time(?![\w.:])")
    for lineno, line in _owl_code_lines(text):
        st = line.strip()
        if st.startswith("source ") and "= clock" in st:
            continue
        if pat.search(line):
            hits.append(
                (
                    lineno,
                    "reads the animation clock `time` without a `state awake` "
                    "gate; gate animation on a tap/active state so the launcher "
                    "can park the tile (see koi pond / games / warp tube fixes)",
                )
            )
    return hits


def check_fast_clock(text: str) -> list[tuple[int, str]]:
    hits: list[tuple[int, str]] = []
    for s in _sources(text):
        if s["kind"] == "clock" and s["every"] is not None and s["every"] < 5:
            hits.append(
                (
                    s["line"],
                    f"clock source `{s['name']}` polls every {s['every']}s; "
                    "prefer >= 5s (30s for relative labels) to avoid constant wakeups",
                )
            )
    return hits


def check_short_poll(text: str) -> list[tuple[int, str]]:
    hits: list[tuple[int, str]] = []
    for s in _sources(text):
        if s["kind"] in ("cmd", "http") and s["every"] is not None and s["every"] < 30:
            hits.append(
                (
                    s["line"],
                    f"{s['kind']} source `{s['name']}` polls every {s['every']}s; "
                    "command spawns/network polls under 30s are a common battery drain",
                )
            )
    return hits


def check_static_fps(text: str) -> list[tuple[int, str]]:
    hits: list[tuple[int, str]] = []
    for lineno, line in _noncomment_lines(text):
        if re.match(r"^\s*fps:\s*\d+(?:\.\d+)?\s*$", line):
            hits.append(
                (
                    lineno,
                    "static `fps:` keeps a fixed animation budget; make fps "
                    "conditional on active/idle state or omit it when idle "
                    "(see bismuth idle fix)",
                )
            )
    return hits


def check_tab_ifs(text: str) -> list[tuple[int, str]]:
    hits: list[tuple[int, str]] = []
    for lineno, line in _noncomment_lines(text):
        if not re.search(r"\bIFS\s*=", line):
            continue
        # printf '\t', $'\t', or a literal tab after IFS=
        after = line.split("IFS=", 1)[1]
        bad = (
            ("printf" in line and re.search(r"\\t", line))
            or re.search(r"\$['\"]\\t", line)
            or "\t" in after
        )
        if bad:
            hits.append(
                (
                    lineno,
                    "tab is an IFS whitespace character, so `read` collapses "
                    "empty fields and shifts columns; use a non-whitespace "
                    "delimiter (US, \\037) or a parser when fields may be empty",
                )
            )
    return hits


def check_unguarded_probe(text: str) -> list[tuple[int, str]]:
    code = "\n".join(line for _, line in _noncomment_lines(text))
    if not re.search(r"\bcurl\b", code):
        return []
    if not re.search(r"\bread\s+-(?:r|a|d)\b|\bpick\s*=", code):
        return []
    guard = (
        re.search(r"case\s+[^\n;]+\s+in\s+http://\*\|https://\*", code)
        or re.search(r"\^https\?://", code)
        or re.search(r"https\?://", code)
    )
    if guard:
        return []
    for lineno, line in _noncomment_lines(text):
        if re.search(r"\bcurl\b[^\n]*(?:\$\w+|\"\$\{?\w+\}?)", line):
            return [
                (
                    lineno,
                    "a candidate/value read from external data reaches curl "
                    "without an http(s):// scheme guard; validate URLs before "
                    "probing so model names or malformed fields cannot trigger DNS",
                )
            ]
    return []


def check_uncached_opencode_api(text: str) -> list[tuple[int, str]]:
    code = "\n".join(line for _, line in _noncomment_lines(text))
    if not re.search(r"\bopencode\s+api\b", code):
        return []
    if any(marker in code for marker in ("-nt", "paid-local", "lage=")):
        return []
    for lineno, line in enumerate(text.splitlines(), 1):
        if re.search(r"\bopencode\s+api\b", line):
            return [
                (
                    lineno,
                    "`opencode api` discovery runs without a freshness/cache "
                    "guard; cache its provider/session list and invalidate only "
                    "when config changes or after an interval",
                )
            ]
    return []


def check_nonsargable_time(text: str) -> list[tuple[int, str]]:
    hits: list[tuple[int, str]] = []
    pat = re.compile(
        r"\bAND\s+time_created\s*/\s*1000\s*>=\s*:day\b", re.IGNORECASE
    )
    for lineno, line in _noncomment_lines(text):
        if pat.search(line):
            hits.append(
                (
                    lineno,
                    "filtering `time_created/1000 >= :day` wraps the indexed "
                    "column in arithmetic; for the milliseconds `session_message` "
                    "schema use `time_created >= :day*1000` so SQLite can use "
                    "the index",
                )
            )
    return hits


RULES: dict[str, Rule] = {
    "BAT001": Rule(
        "BAT001",
        "untapped-animation-clock",
        "WARN",
        "Owl `time` read without `state awake` gating.",
        "docs/fixes/battery.md#tap-gated-animation",
        check_time_without_awake,
    ),
    "BAT002": Rule(
        "BAT002",
        "fast-clock-poll",
        "WARN",
        "Clock source polls faster than 5 seconds.",
        "docs/fixes/battery.md#polling-intervals",
        check_fast_clock,
    ),
    "BAT003": Rule(
        "BAT003",
        "short-command-or-http-poll",
        "WARN",
        "cmd/http source polls faster than 30 seconds.",
        "docs/fixes/battery.md#polling-intervals",
        check_short_poll,
    ),
    "BAT004": Rule(
        "BAT004",
        "static-fps-budget",
        "WARN",
        "Static `fps:` can keep an idle animation expensive.",
        "docs/fixes/battery.md#idle-animation-and-clocks",
        check_static_fps,
    ),
    "SHELL001": Rule(
        "SHELL001",
        "tab-ifs-collapse",
        "ERROR",
        "Tab IFS in `read` collapses empty fields and shifts columns.",
        "docs/fixes/correctness.md#opencode-burn-paid-candidate-parsing",
        check_tab_ifs,
    ),
    "SHELL002": Rule(
        "SHELL002",
        "unguarded-url-probe",
        "WARN",
        "Unvalidated candidate value passed to curl.",
        "docs/fixes/correctness.md#opencode-burn-paid-candidate-parsing",
        check_unguarded_probe,
    ),
    "SHELL003": Rule(
        "SHELL003",
        "uncached-opencode-api",
        "WARN",
        "`opencode api` discovery not cached across polls.",
        "docs/fixes/correctness.md#opencode-burn-paid-candidate-parsing",
        check_uncached_opencode_api,
    ),
    "SQL001": Rule(
        "SQL001",
        "non-sargable-time-filter",
        "WARN",
        "Arithmetic on indexed `time_created` defeats index lookup.",
        "docs/fixes/correctness.md#opencode-burn-db-time-index",
        check_nonsargable_time,
    ),
}


def collect_paths(paths: Iterable[str]) -> list[str]:
    out: list[str] = []
    for raw in paths:
        path = os.path.expanduser(raw)
        if os.path.isdir(path):
            for root, dirs, files in os.walk(path):
                dirs[:] = sorted(d for d in dirs if not d.startswith("."))
                for fn in sorted(files):
                    if fn.endswith(".owl") and not fn.startswith("."):
                        out.append(os.path.join(root, fn))
        else:
            out.append(path)
    return out


def lint_file(path: str) -> list[Finding]:
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    findings: list[Finding] = []
    for rule in RULES.values():
        for lineno, msg in rule.check(text):
            findings.append(
                Finding(
                    rule=rule.id,
                    severity=rule.severity,
                    path=path,
                    line=lineno,
                    message=msg,
                    reference=rule.reference,
                )
            )
    findings.sort(key=lambda x: (x.path, x.line, x.rule))
    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="*", help=".owl files or directories (default: .)")
    ap.add_argument("--format", choices=("text", "json"), default="text")
    ap.add_argument(
        "--strict",
        action="store_true",
        help="treat warnings as failures (exit 1 if any finding)",
    )
    ap.add_argument("--list-rules", action="store_true", help="print rule index")
    ap.add_argument("--explain", metavar="RULE", help="explain one rule")
    args = ap.parse_args(argv)

    if args.list_rules:
        for r in RULES.values():
            print(f"{r.id}  {r.severity:5}  {r.name}  {r.summary}")
            print(f"      see {r.reference}")
        return 0

    if args.explain:
        rid = args.explain.upper()
        if rid not in RULES:
            print(f"unknown rule: {args.explain}", file=sys.stderr)
            return 2
        r = RULES[rid]
        print(json.dumps({k: v for k, v in r.__dict__.items() if k != "check"}, indent=2))
        return 0

    targets = collect_paths(args.paths or ["."])
    missing = [p for p in targets if not os.path.isfile(p)]
    if missing:
        for p in missing:
            print(f"wlint: no such file: {p}", file=sys.stderr)
        return 2

    all_findings: list[Finding] = []
    for path in targets:
        all_findings.extend(lint_file(path))

    if args.format == "json":
        print(
            json.dumps(
                {
                    "files": len(targets),
                    "findings": [asdict(f) for f in all_findings],
                },
                indent=2,
            )
        )
    else:
        for f in all_findings:
            print(
                f"{f.path}:{f.line}: {f.severity} [{f.rule}] {f.message} ({f.reference})"
            )
        counts: dict[str, int] = {"ERROR": 0, "WARN": 0}
        for f in all_findings:
            counts[f.severity] = counts.get(f.severity, 0) + 1
        if all_findings:
            print(
                f"wlint: {len(all_findings)} finding(s) in {len(targets)} file(s): "
                f"{counts.get('ERROR', 0)} error(s), {counts.get('WARN', 0)} warning(s)",
                file=sys.stderr,
            )
        else:
            print(f"wlint: clean ({len(targets)} file(s))")

    if any(f.severity == "ERROR" for f in all_findings):
        return 1
    if args.strict and all_findings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
