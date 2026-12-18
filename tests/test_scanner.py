import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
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

    def test_invalid_input_fails_cleanly(self):
        result = scan("/does/not/exist")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Error:", result.stderr)

    def test_short_sample_warning(self):
        result = scan("--text", "Hello world.")
        self.assertTrue(any("Short sample" in n for n in json.loads(result.stdout)["notes"]))

    def test_coverage_and_extracted_locations(self):
        result = scan("--text", "An opening sentence.\nThis framework is useful.")
        data = json.loads(result.stdout)
        self.assertEqual(data["extraction_coverage"], "direct_text")
        locations = [loc for hit in data["hits"] for loc in hit["locations"]]
        self.assertTrue(any(loc["extracted_line"] == 2 for loc in locations))
        self.assertIn("extracted text", data["location_scope"])

    def test_html_discards_scripts_and_markup(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "page.html"
            path.write_text("<html><head><title>hidden</title></head><body><p>Hello world.</p><script>delve</script></body></html>")
            result = scan(str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["extraction_coverage"], "partial_or_unknown")
        self.assertEqual(data["geometry"]["word_count"], 2)
        self.assertFalse(any("delve" in str(hit) for hit in data["hits"]))

    def test_pptx_extracts_slide_text(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "slides.pptx"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("ppt/slides/slide1.xml", '<root xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:p><a:t>Hello world</a:t></a:p></root>')
            result = scan(str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["geometry"]["word_count"], 2)

    def test_odt_extracts_paragraphs(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "document.odt"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("content.xml", '<root xmlns:t="urn:test"><t:p>Hello world</t:p></root>')
            result = scan(str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["geometry"]["word_count"], 2)

    def test_xlsx_extracts_cells_if_openpyxl_available(self):
        try:
            import openpyxl
        except ImportError:
            self.skipTest("openpyxl not installed")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sheet.xlsx"
            book = openpyxl.Workbook()
            book.active["A1"] = "Hello world"
            book.save(path)
            result = scan(str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["geometry"]["word_count"], 2)

    def test_unsupported_binary_is_not_scanned_as_text(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "unknown.bin"
            path.write_bytes(b"\x00\xffbinary data")
            result = scan(str(path))
        self.assertEqual(result.returncode, 1)
        self.assertIn("Unsupported format", result.stderr)

    def test_image_ocr_if_available(self):
        import shutil
        if not shutil.which("tesseract"):
            self.skipTest("Tesseract not installed")
        try:
            from PIL import Image, ImageDraw, ImageFont
        except ImportError:
            self.skipTest("Pillow not installed")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "image.png"
            image = Image.new("RGB", (1000, 150), "white")
            font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
            if not Path(font_path).exists():
                self.skipTest("test font not installed")
            ImageDraw.Draw(image).text((20, 30), "Hello world from this document", fill="black", font=ImageFont.truetype(font_path, 40))
            image.save(path)
            result = scan(str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertGreaterEqual(data["geometry"]["word_count"], 4)
        self.assertTrue(any("OCR" in n for n in data["notes"]))


if __name__ == "__main__":
    unittest.main()
