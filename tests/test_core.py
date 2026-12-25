import unittest, json
from pathlib import Path
from citespanlock import audit


def f(n="safe"):
    return json.loads(Path("examples/" + n + ".json").read_text(encoding="utf-8"))


class Test(unittest.TestCase):
    def test_safe(self):
        self.assertTrue(audit(f())["pass"])

    def test_revision(self):
        self.assertIn(
            "chunk_revision_mismatch", audit(f("broken"))["citations"][0]["issues"]
        )

    def test_wrong_quote(self):
        b = f()
        b["citations"][0]["quote"] = "fake"
        self.assertIn("quote_mismatch", audit(b)["citations"][0]["issues"])

    def test_unretrieved(self):
        b = f()
        b["retrieved"] = []
        self.assertFalse(audit(b)["pass"])

    def test_span(self):
        b = f()
        b["citations"][0].update(start=7, end=9, quote="测量")
        self.assertIn("outside_chunk", audit(b)["citations"][0]["issues"])

    def test_bad_chunk(self):
        b = f()
        b["chunks"][0]["end"] = 999
        with self.assertRaises(ValueError):
            audit(b)
