import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WLLINT = ROOT / "tools" / "wlint.py"
FIXTURES = ROOT / "tests" / "fixtures"

sys.path.insert(0, str(ROOT / "tools"))
import wlint  # noqa: E402


class WlintRuleTests(unittest.TestCase):
    def test_bad_fixtures_trigger_expected_rules(self):
        expected = {
            "battery-untapped-time.owl": {"BAT001"},
            "battery-fast-clock.owl": {"BAT002"},
            "battery-short-poll.owl": {"BAT003"},
            "battery-static-fps.owl": {"BAT004"},
            "shell-tab-ifs.owl": {"SHELL001"},
            "shell-unguarded-url.owl": {"SHELL002"},
            "shell-opencode-api-uncached.owl": {"SHELL003"},
            "sql-nonsargable.owl": {"SQL001"},
        }
        for name, wanted in expected.items():
            with self.subTest(fixture=name):
                findings = wlint.lint_file(str(FIXTURES / "bad" / name))
                got = {f.rule for f in findings}
                self.assertTrue(
                    wanted <= got,
                    f"{name}: expected {wanted}, got {got}",
                )

    def test_good_fixtures_are_clean(self):
        for path in sorted((FIXTURES / "good").glob("*.owl")):
            with self.subTest(fixture=path.name):
                findings = wlint.lint_file(str(path))
                self.assertEqual(
                    [],
                    findings,
                    "\n".join(
                        f"{f.rule}:{f.line} {f.message}" for f in findings
                    ),
                )

    def test_rule_catalog_complete(self):
        self.assertEqual(
            set(wlint.RULES),
            {
                "BAT001",
                "BAT002",
                "BAT003",
                "BAT004",
                "SHELL001",
                "SHELL002",
                "SHELL003",
                "SQL001",
            },
        )
        for rule in wlint.RULES.values():
            self.assertIn(rule.severity, ("ERROR", "WARN"))
            self.assertTrue(rule.reference.startswith("docs/"))


class WlintCliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(WLLINT), *args],
            capture_output=True,
            text=True,
            timeout=20,
        )

    def test_clean_file_exits_zero(self):
        p = self.run_cli(str(FIXTURES / "good" / "battery-slow-polls.owl"))
        self.assertEqual(0, p.returncode, p.stderr)
        self.assertIn("clean", p.stdout)

    def test_error_fixture_exits_nonzero(self):
        p = self.run_cli(str(FIXTURES / "bad" / "shell-tab-ifs.owl"))
        self.assertEqual(1, p.returncode)
        self.assertIn("SHELL001", p.stdout)

    def test_strict_turns_warnings_into_failure(self):
        path = str(FIXTURES / "bad" / "sql-nonsargable.owl")
        self.assertEqual(0, self.run_cli(path).returncode)
        self.assertEqual(1, self.run_cli("--strict", path).returncode)

    def test_json_output_and_directory_scan(self):
        p = self.run_cli("--format", "json", str(FIXTURES))
        self.assertEqual(1, p.returncode, p.stderr)
        data = json.loads(p.stdout)
        self.assertEqual(12, data["files"])
        rules = {f["rule"] for f in data["findings"]}
        self.assertIn("SHELL001", rules)
        self.assertIn("SQL001", rules)

    def test_list_rules_and_explain(self):
        p = self.run_cli("--list-rules")
        self.assertEqual(0, p.returncode)
        for rid in wlint.RULES:
            self.assertIn(rid, p.stdout)
        p = self.run_cli("--explain", "SHELL001")
        self.assertEqual(0, p.returncode, p.stderr)
        data = json.loads(p.stdout)
        self.assertEqual("SHELL001", data["id"])
        self.assertEqual("ERROR", data["severity"])


if __name__ == "__main__":
    unittest.main()
