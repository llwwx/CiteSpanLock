"""Exercise the checkout as users do and compare both controls with their reports."""

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

from citespanlock import audit, main

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text(encoding="utf8"))


def run_cli(*args):
    return subprocess.run(
        [sys.executable, *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=90,
    )


class TestContract(unittest.TestCase):
    def test_direct_and_module_version(self):
        for command in (["citespanlock.py"], ["-m", "citespanlock"]):
            p = run_cli(*command, "--version")
            self.assertEqual((p.returncode, p.stdout.strip()), (0, "citespanlock 0.2.1"))

    def test_cli_and_saved_reports(self):
        cases = [
            (["examples/safe.json"], "safe-report", 0, "PASS  citations=1  issues=0"),
            (["examples/broken.json"], "broken-report", 1, "REVIEW  citations=1  issues=2"),
        ]
        for arguments, report_name, code, summary in cases:
            with self.subTest(arguments=arguments):
                obj = run_cli("-m", "citespanlock", *arguments, "--json")
                self.assertEqual(obj.returncode, code, obj.stderr)
                got, expected = json.loads(obj.stdout), load(report_name)

                self.assertEqual(got, expected)
                report = run_cli("citespanlock.py", *arguments, "--summary")
                self.assertEqual(report.returncode, code, report.stderr)
                self.assertEqual(report.stdout.strip(), summary)
                for suffix in ("", ".zh-CN"):
                    self.assertIn(
                        summary, (ROOT / f"assets/demo{suffix}.svg").read_text(encoding="utf8")
                    )

    def test_ambiguous_output_mode(self):
        p = run_cli("-m", "citespanlock", *["examples/safe.json"], "--summary", "--json")
        self.assertEqual(p.returncode, 2)
        self.assertIn("--summary", p.stderr)

    def test_invalid_input_never_looks_like_a_finding(self):
        valid = (ROOT / "examples" / "safe.json").read_text(encoding="utf8").lstrip()
        extra = [
            '"x":1,"x":2',
            '"x":NaN',
            '"x":Infinity',
            '"x":-Infinity',
            '"x":1e999',
            '"x":{"k":1,"k":2}',
        ]
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "bad.json"
            for payload in (
                "{",
                "{}",
                "null",
                "[]",
                "true",
                *("{" + s + "," + valid[1:] for s in extra),
            ):
                with self.subTest(payload=payload[:30]), redirect_stderr(io.StringIO()) as err:
                    path.write_text(payload, encoding="utf8")
                    self.assertEqual(main([str(path)]), 2)
                    self.assertIn("error:", err.getvalue())
            with path.open("wb") as f:
                f.truncate(16_000_001)
            with redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main([str(path)]), 2)
            self.assertIn("16 MB", err.getvalue())
            self.assertEqual(
                run_cli("-m", "citespanlock", str(path.with_name("absent.json"))).returncode, 2
            )

    def test_determinism_and_input_ownership(self):
        for name in ("safe", "broken"):
            b = load(name)
            first = audit(b)
            self.assertEqual(b, load(name))
            self.assertEqual(audit(b), first)
            self.assertEqual(first, load(name + "-report"))


class TestCitationChecks(unittest.TestCase):
    def test_combined_errors_keep_citation_order(self):
        b = load("safe")
        cite = b["citations"][0]
        b["citations"] += [
            dict(cite, id="second", chunk="absent", revision="unknown"),
            dict(cite, id="third", end=True),
        ]
        rows = audit(b)["citations"]
        self.assertEqual([r["citation"] for r in rows], ["cite1", "second", "third"])
        self.assertEqual(
            rows[1]["issues"], ["unknown_chunk", "not_retrieved", "unknown_document_revision"]
        )
        self.assertEqual(rows[2]["issues"], ["invalid_span"])

    def test_duplicate_record_identities(self):
        for field in ("documents", "citations", "chunks"):
            b = load("safe")
            b[field].append(b[field][0])
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "duplicate"):
                audit(b)

    def test_reject_unknown_units_and_records(self):
        for patch in (
            {"offset_unit": "utf16"},
            {"retrieved": [True]},
            {"retrieved": ["none"]},
            {"citations": []},
            {"documents": {}},
            {"chunks": [{"id": None}]},
        ):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                audit({**load("safe"), **patch})
        for field, value in (("quote", 5), ("revision", ""), ("chunk", False)):
            b = load("safe")
            b["citations"][0][field] = value
            with self.assertRaises(ValueError):
                audit(b)
        b = load("safe")
        b["documents"][0]["text"] = None
        with self.assertRaises(ValueError):
            audit(b)

    def test_code_points_are_not_normalized(self):
        b = load("safe")
        b["documents"][0]["text"] = "e\u0301 sample"
        b["citations"][0].update(start=0, end=2, quote="é")
        self.assertEqual(audit(b)["citations"][0]["issues"], ["quote_mismatch"])

    def test_layered_interfaces(self):
        import io
        from contextlib import redirect_stdout

        from citespanlock import main

        args = ["examples/safe.json"]
        with redirect_stdout(io.StringIO()) as stream:
            self.assertEqual(main(args), 0)
        self.assertTrue(json.loads(stream.getvalue())["pass"])
        with redirect_stdout(io.StringIO()) as stream:
            self.assertEqual(main([*args, "--summary"]), 0)
        self.assertTrue(stream.getvalue().startswith("PASS  "))

    def test_json_fraction_is_finite(self):
        from citespanlock import _read_json

        self.assertEqual(_read_json('{"value": 1.25}')["value"], 1.25)
