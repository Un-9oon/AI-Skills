import json
import sys
import tempfile
from io import BytesIO
from unittest.mock import patch
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1] / "skills/ai-writing-detector"
sys.path.insert(0, str(ROOT / "scripts"))
import scan_ai_patterns as scan
import compare_drafts as drafts
import update_dictionaries as updater


class Revision(unittest.TestCase):
    def scan(self, text, language):
        return scan.analyze_prose(text, "prose", 2, scan.compute_geometry(text),
                                  scan.ExternalDictionaries(), language)[1]

    def test_urdu(self):
        text = "کیا یہ درست ہے؟ ماہرین کے مطابق وقت کم ہے۔"
        self.assertEqual(scan.compute_geometry(text)["sentence_count"], 2)
        hit = self.scan(text, "ur")[0]
        a, b = hit.spans[0]
        self.assertEqual(text[a:b], "ماہرین کے مطابق")

    def test_roman(self):
        for opening in ("Aj k dor me", "Aaj ke daur mein", "aaj kay daur mai"):
            self.assertEqual(self.scan(opening, "roman-ur")[0].category, "discourse")

    def test_mixed(self):
        hits = self.scan("In conclusion, آخر میں", "mixed")
        self.assertTrue({"rhetoric", "discourse"} <= {h.category for h in hits})

    def test_profile_isolation(self):
        self.assertFalse(self.scan("In conclusion, we delve.", "ur"))

    def test_changed(self):
        text = "The trial did reduce the delay by 3.1 seconds. The trial did not reduce the delay by 3.2 seconds."
        pair = scan.sentence_pairs(text, 1)
        self.assertIn("1 with different", pair.label)
        self.assertEqual(len(pair.examples), 2)

    def test_boundaries(self):
        unit = "A pilot study ran for three weeks."
        for gap in ("\n\n", "\f"):
            self.assertIsNone(scan.sentence_pairs(unit + gap + unit, 1))

    def test_pair_privacy(self):
        pair = scan.sentence_pairs("The door was locked every day. " * 5, 0)
        self.assertEqual((pair.count, pair.examples, pair.spans), (4, [], []))

    def test_long_pair_example_matches_its_location(self):
        sentence = "The evidence suggests the unusually complex process " + "repeats " * 22 + "today."
        text = sentence + " " + sentence
        pair = scan.sentence_pairs(text, 1)
        self.assertIsNotNone(pair)
        for example, (start, end) in zip(pair.examples, pair.spans):
            self.assertEqual(text[start:end], example)

    def compare(self, *texts):
        args = SimpleNamespace(mode="prose", language="en", ocr_language="eng", max_ocr_pages=1)
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for i, text in enumerate(texts):
                path = Path(d) / f"{i}.txt"
                path.write_text(text)
                paths.append(path)
            return drafts.compare(paths, args)

    def test_omit_rates(self):
        self.assertNotIn("per_1000_words", self.compare("Very short.", "Also small."))

    def test_duplicates(self):
        with self.assertRaises(ValueError):
            self.compare("A test.", " A   test.")

    def test_median(self):
        a = "PrivateName had four dogs and three cats today. " * 12
        b = "The birds are flying above the street today. " * 12
        c = "We kept those records for a long time. " * 12
        result = self.compare(a, b, c)
        self.assertNotIn("PrivateName", json.dumps(result))
        self.assertEqual(result["per_1000_words"]["repetition"]["difference"], 0)

    def test_manifest(self):
        updater.verify(ROOT / "resources")

    def test_update_rejects_missing_editorial_data_without_replacing_old_files(self):
        class Response(BytesIO):
            def __enter__(self): return self
            def __exit__(self, *args): self.close()
        files = {url: (ROOT / "resources" / name).read_bytes() for name, url in updater.SOURCES}
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "resources"
            dest.mkdir()
            (dest / "original").write_text("unchanged")
            with patch.object(updater.urllib.request, "urlopen", side_effect=lambda req, timeout: Response(files[req.full_url])):
                with self.assertRaises(ValueError):
                    updater.download_all(dest)
            self.assertEqual((dest / "original").read_text(), "unchanged")

    def test_update_rejects_invalid(self):
        for row in (["word", float("nan")], ["", 1], ["word"], [False, 2]):
            with self.assertRaises(ValueError):
                updater.check_rows("antislop_core.json", [row])
