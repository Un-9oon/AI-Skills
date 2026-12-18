import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "skills/ai-writing-detector"
sys.path.insert(0, str(ROOT / "scripts"))
import scan_ai_patterns as scan


def run(*args):
    return subprocess.run([sys.executable, "-B", scan.__file__, "--json", *args],
                          text=True, capture_output=True, timeout=15)


class AuditTests(unittest.TestCase):
    def report(self, text, *args):
        proc = run("--text", text, "--no-external-dicts", *args)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_repeated_location(self):
        text = "In conclusion, yes.\nIn conclusion, no."
        hit = self.report(text)["hits"][0]
        self.assertEqual([x["extracted_line"] for x in hit["locations"]], [1, 2])
        for loc in hit["locations"]:
            self.assertEqual(text[loc["extracted_offset"]:loc["extracted_end"]], "In conclusion")

    def test_word_boundary(self):
        self.assertEqual(scan.extracted_locations("delved\ndelve", ["delve (1)"])[0]["extracted_line"], 2)

    def test_duplicate_dictionary(self):
        key = ("quiet", "storm")
        d = scan.ExternalDictionaries(loaded=True, slop_score_bigrams={key}, slop_phrases_2025={key: 1})
        def hits(t):
            return scan.analyze_external_dicts(t, "prose", d, 2)[1]
        self.assertEqual(hits("quiet\nstorm")[0].count, 1)
        for gap in ("\n\n", "\f", ", ", " and ", "2 "):
            self.assertFalse(hits("quiet" + gap + "storm"))

    def test_unicode(self):
        data = self.report("In today’s digital world, it’s hard.")
        self.assertEqual(data["geometry"]["word_count"], 6)
        self.assertIn("today’s", data["hits"][0]["examples"][0])

    def test_repeated_opening(self):
        text = "We chose the first. We chose the second. We chose the third."
        hit = self.report(text, "--max-examples", "1")["hits"][0]
        self.assertEqual((hit["category"], hit["count"], len(hit["examples"])), ("repetition", 3, 1))

    def test_private(self):
        result = run("--text", "In conclusion, we delve.", "--counts-only")
        data = json.loads(result.stdout)
        self.assertEqual(data["dictionary_stats"]["source_files"], 8)
        self.assertTrue(data["hits"])
        self.assertTrue(all(not x["locations"] and not x["examples"] for x in data["hits"]))
        self.assertNotIn("delve", result.stdout)

    def test_docx_author_opt_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.docx"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("word/document.xml", '<w:p xmlns:w="urn:w"><w:t>Test</w:t></w:p>')
                z.writestr("docProps/core.xml", "<root><creator>PersonName</creator></root>")
            self.assertNotIn("PersonName", run(path).stdout)
            self.assertIn("PersonName", run(path, "--include-metadata").stdout)
            self.assertNotIn("PersonName", run(path, "--include-metadata", "--counts-only").stdout)

    def test_python_string(self):
        self.assertFalse(scan.analyze_code('x="""\n# Initialize the project\n"""', 3)[1])

    def test_binary_and_bom(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.txt"
            path.write_bytes("test".encode("utf-16"))
            self.assertEqual(scan.read_text_file(path), "test")
            for raw in (b"abc\x00def", b"\xff\xfe\xff", b"\x80"):
                path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    scan.read_text_file(path)

    def test_no_words(self):
        self.assertEqual(run("--text", "123 456", "--no-external-dicts").returncode, 2)

    def test_ambiguous_input(self):
        self.assertEqual(run("file.txt", "--text", "other").returncode, 2)

    def test_no_partial_unicode_tokens(self):
        d = scan.ExternalDictionaries(loaded=True, kobak_style_words={"test"})
        self.assertFalse(scan.analyze_external_dicts("testé test2 test_case", "prose", d, 3)[1])
