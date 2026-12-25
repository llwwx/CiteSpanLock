import unittest

from citespanlock import audit


def bundle(start=0, end=3):
    return {
        "offset_unit": "utf8_byte",
        "documents": [{"id": "p", "revision": "1", "text": "地A"}],
        "chunks": [
            {
                "id": "c",
                "doc": "p",
                "revision": "1",
                "start": 0,
                "end": 4,
                "text": "地A",
            }
        ],
        "retrieved": ["c"],
        "citations": [
            {
                "id": "q",
                "chunk": "c",
                "doc": "p",
                "revision": "1",
                "start": start,
                "end": end,
                "quote": "地",
            }
        ],
    }


class V02(unittest.TestCase):
    def test_unicode_bytes(self):
        self.assertTrue(audit(bundle())["pass"])

    def test_mid_character(self):
        self.assertFalse(audit(bundle(end=2))["pass"])

    def test_wrong_chunk_text(self):
        b = bundle()
        b["chunks"][0]["text"] = "假"
        with self.assertRaises(ValueError):
            audit(b)
