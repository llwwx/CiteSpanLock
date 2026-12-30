import copy
import json
import unittest
from pathlib import Path

from citespanlock import audit

ROOT = Path(__file__).resolve().parents[1]


class Locate(unittest.TestCase):
    def setUp(self):
        self.b = json.loads((ROOT / "examples/shifted.json").read_text(encoding="utf-8"))
        self.c = self.b["citations"][0]
        self.ch = self.b["chunks"][0]

    def row(self):
        report = audit(self.b, locate=True)
        self.assertFalse(report["pass"])
        return report["citations"][0]

    def test_two_matches_no_automatic_repair(self):
        before = copy.deepcopy(self.b)
        self.assertEqual(
            self.row()["candidates"], [dict(chunk="window", start=i, end=i + 6) for i in (1, 9)]
        )
        self.assertEqual(self.b, before)
        self.assertNotIn("candidates", audit(self.b)["citations"][0])

    def test_utf8_offsets_and_split_byte(self):
        self.b["offset_unit"] = "utf8_byte"
        self.ch["end"] = 48
        self.c.update(start=2, end=3)
        row = self.row()
        self.assertEqual(row["issues"], ["invalid_span"])
        self.assertEqual(row["candidates"][0], dict(chunk="window", start=3, end=21))

    def test_retrieval_limits_and_half_open_windows(self):
        self.ch.update(start=1, end=7)
        self.b["chunks"].append(dict(self.ch, id="second", start=9, end=14))
        self.b["retrieved"] = ["second", "window", "window"]
        self.assertEqual(self.row()["candidates"], [dict(chunk="window", start=1, end=7)])
        self.b["retrieved"] = []
        self.assertEqual(self.row()["candidates"], [])

    def test_revisions_and_missing_sources_never_leak(self):
        self.b["documents"].append(dict(self.b["documents"][0], revision="v2"))
        for revision in ("v2", "unknown"):
            self.c["revision"] = revision
            self.assertEqual(self.row()["candidates"], [])

    def test_overlapping_and_exact_limit(self):
        self.b["documents"][0]["text"] = "a" * 16
        self.c.update(quote="aa", start=0, end=3)
        self.ch["end"] = 6
        row = self.row()
        self.assertEqual([v["start"] for v in row["candidates"]], list(range(5)))
        self.assertFalse(row["truncated"])
        self.ch["end"] = 7
        self.assertTrue(self.row()["truncated"])

    def test_empty_and_valid_quotes(self):
        self.c["quote"] = ""
        self.assertEqual(self.row()["candidates"], [])
        self.c.update(quote="地表温度正常", start=1, end=7)
        self.assertEqual(audit(self.b, locate=True), audit(self.b))
