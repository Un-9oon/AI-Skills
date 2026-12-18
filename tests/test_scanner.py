import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCANNER = Path(__file__).resolve().parents[1] / "skills/ai-writing-detector/scripts/scan_ai_patterns.py"


def scan(*args):
    return subprocess.run([sys.executable, str(SCANNER), "--no-external-dicts", "--json", *args],
                          text=True, capture_output=True)


class ScannerTests(unittest.TestCase):
    def test_observations_do_not_claim_authorship(self):
        result = scan("--text", "This is a useful framework for the project.")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["status"], "ok")
        self.assertNotIn("score", data)
        self.assertNotIn("likelihood_band", data)
        self.assertIn("no authorship determination", data["interpretation"])

    def test_empty_text_is_insufficient(self):
        result = scan("--text", "")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)["status"], "insufficient_text")

    def test_unreadable_pdf_with_metadata_is_insufficient(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "bad.pdf"
            path.write_bytes(b"%PDF-1.4\n/Producer (reportlab)\n%%EOF")
            result = scan(str(path))
        self.assertEqual(result.returncode, 2, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["status"], "insufficient_text")
        self.assertEqual(data["geometry"]["word_count"], 0)
        self.assertNotIn("score", data)

    def test_python_and_javascript_try_blocks(self):
        for source in ("try:\n pass\ntry:\n pass\ntry:\n pass", "try { }\ntry { }\ntry { }"):
            result = scan("--mode", "code", "--text", source)
            self.assertEqual(result.returncode, 0, result.stderr)
            hits = json.loads(result.stdout)["hits"]
            self.assertTrue(any(h["label"] == "Dense defensive try/catch boilerplate" and h["count"] == 3 for h in hits))

    def test_invalid_input_fails_cleanly(self):
        result = scan("/does/not/exist")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Error:", result.stderr)

    def test_short_sample_warning(self):
        result = scan("--text", "Hello world.")
        self.assertTrue(any("Short sample" in n for n in json.loads(result.stdout)["notes"]))


if __name__ == "__main__":
    unittest.main()
