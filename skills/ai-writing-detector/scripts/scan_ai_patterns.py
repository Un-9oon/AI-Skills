#!/usr/bin/env python3
"""Deterministic scanner for AI-generated writing patterns and document forensics."""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
import xml.etree.ElementTree as ET
from html.parser import HTMLParser


RESOURCES_DIR = Path(__file__).resolve().parent.parent / "resources"

CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".go",
    ".rs", ".c", ".cpp", ".cc", ".h", ".hpp", ".cs", ".rb", ".php",
}

STOPWORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
    "any", "are", "aren't", "as", "at", "be", "because", "been", "before", "being",
    "below", "between", "both", "but", "by", "can", "can't", "cannot", "could",
    "couldn't", "did", "didn't", "do", "does", "doesn't", "doing", "don't", "down",
    "during", "each", "few", "for", "from", "further", "had", "hadn't", "has",
    "hasn't", "have", "haven't", "having", "he", "he'd", "he'll", "he's", "her",
    "here", "here's", "hers", "herself", "him", "himself", "his", "how", "how's",
    "i", "i'd", "i'll", "i'm", "i've", "if", "in", "into", "is", "isn't", "it",
    "it's", "its", "itself", "let's", "me", "more", "most", "mustn't", "my",
    "myself", "no", "nor", "not", "of", "off", "on", "once", "only", "or",
    "other", "ought", "our", "ours", "ourselves", "out", "over", "own", "same",
    "shan't", "she", "she'd", "she'll", "she's", "should", "shouldn't", "so",
    "some", "such", "than", "that", "that's", "the", "their", "theirs", "them",
    "themselves", "then", "there", "there's", "these", "they", "they'd", "they'll",
    "they're", "they've", "this", "those", "through", "to", "too", "under",
    "until", "up", "very", "was", "wasn't", "we", "we'd", "we'll", "we're",
    "we've", "were", "weren't", "what", "what's", "when", "when's", "where",
    "where's", "which", "while", "who", "who's", "whom", "why", "why's", "with",
    "won't", "would", "wouldn't", "you", "you'd", "you'll", "you're", "you've",
    "your", "yours", "yourself", "yourselves",
    # Common everyday non-slop verbs/prepositions that appear in broad statistical lists
    "across", "after", "around", "back", "came", "come", "even", "find", "first",
    "found", "get", "give", "goes", "going", "good", "great", "help", "high",
    "just", "keep", "know", "last", "left", "life", "light", "like", "line",
    "little", "long", "look", "made", "make", "many", "might", "much", "must",
    "need", "never", "next", "now", "old", "one", "open", "part", "people",
    "place", "point", "put", "right", "said", "same", "say", "see", "seem",
    "set", "show", "side", "since", "small", "something", "state", "still",
    "take", "tell", "than", "thing", "think", "three", "time", "told", "took",
    "turn", "two", "use", "used", "using", "want", "way", "well", "went",
    "work", "working", "world", "year", "years",
}

EXCESS_VOCAB: dict[str, tuple[str, ...]] = {
    "verbs": (
        "delve", "delves", "delving", "delved",
        "underscore", "underscores", "underscoring", "underscored",
        "showcase", "showcases", "showcasing", "showcased",
        "highlight", "highlights", "highlighting",
        "foster", "fosters", "fostering", "fostered",
        "leverage", "leverages", "leveraging", "leveraged",
        "navigate", "navigates", "navigating",
        "streamline", "streamlines", "streamlining",
        "garner", "garners", "garnering", "garnered",
        "embark", "embarks", "embarking",
        "elevate", "elevates", "elevating",
        "harness", "harnesses", "harnessing",
        "spearhead", "spearheads", "spearheading",
        "illuminate", "illuminates", "illuminating",
        "unveil", "unveils", "unveiling",
        "resonate", "resonates", "resonating",
        "epitomize", "epitomizes", "epitomizing",
        "bolster", "bolsters", "bolstering",
        "revolutionize", "revolutionizes", "revolutionizing",
        "reimagine", "reimagines", "reimagining",
        "unpack", "unpacks", "unpacking",
    ),
    "adjectives": (
        "crucial", "pivotal", "intricate", "meticulous", "comprehensive",
        "multifaceted", "robust", "holistic", "seamless", "dynamic",
        "vibrant", "paramount", "groundbreaking", "transformative",
        "commendable", "nuanced", "notable", "game-changing",
        "state-of-the-art", "enduring", "indelible", "cutting-edge",
        "ever-evolving", "fast-paced",
    ),
    "nouns": (
        "tapestry", "realm", "landscape", "beacon", "testament",
        "cornerstone", "framework", "paradigm", "synergy", "symbiosis",
        "mosaic", "intricacies", "interplay", "myriad", "plethora",
        "hallmark", "trajectory", "ethos", "catalyst",
    ),
    "transitions": (
        "moreover", "furthermore", "additionally", "consequently",
        "subsequently", "ultimately", "notably", "crucially",
        "fundamentally", "remarkably", "meticulously", "seamlessly",
        "in conclusion", "all in all", "at its core",
    ),
}

RHETORIC_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    (
        "negative_parallelism",
        "Negative parallelism ('not just X, but Y' / 'not only ... but also')",
        re.compile(
            r"\b(?:is|are|was|were|it's|it is|not)\s+(?:not\s+(?:just|merely|only)\b[^.!?\n]{1,90}\b(?:but|it's|it is|rather|;)|not\s+only\b[^.!?\n]{1,90}\bbut\s+also\b)",
            re.IGNORECASE,
        ),
    ),
    (
        "superficial_ing",
        "Superficial '-ing' participial commentary",
        re.compile(
            r",\s+(?:highlighting|underscoring|illustrating|fostering|ensuring|reflecting|showcasing|demonstrating|signaling)\b[^.!?\n]{0,80}",
            re.IGNORECASE,
        ),
    ),
    (
        "copula_avoidance",
        "Copula avoidance ('serves as', 'stands as', 'boasts a', etc.)",
        re.compile(
            r"\b(?:serves as|stands as|functions as|acts as|boasts an?|features an?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "false_range",
        "Potential false range ('from X to Y')",
        re.compile(
            r"\bfrom\s+[a-z][a-z\s-]{2,28}\s+to\s+[a-z][a-z\s-]{2,28}\b",
            re.IGNORECASE,
        ),
    ),
    (
        "formulaic_framing",
        "Formulaic AI opener or closer",
        re.compile(
            r"(?:\bin today's (?:rapidly evolving|fast-paced|digital|modern)\b|\bin a world where\b|\blet's (?:dive in|unpack this)\b|\bchallenges and future\b|\bwill undoubtedly remain\b|\bin conclusion\b)",
            re.IGNORECASE,
        ),
    ),
    (
        "sycophantic_hedging",
        "Hedging / boilerplate importance phrasing",
        re.compile(
            r"(?:\bit is (?:important|crucial|worth|essential) to note\b|\bplays a (?:pivotal|crucial|vital|key) role\b|\bin many ways\b)",
            re.IGNORECASE,
        ),
    ),
    (
        "vague_attribution",
        "Vague attribution / weasel words",
        re.compile(
            r"\b(?:experts|observers|critics|analysts|scholars)\s+(?:argue|note|point out|suggest|emphasize)\b|\bindustry reports\b",
            re.IGNORECASE,
        ),
    ),
    (
        "rhetorical_qa",
        "Rhetorical question + immediate self-answer",
        re.compile(
            r"\?\s+(?:It means|This means|The answer is|Simply put|Because)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "rule_of_three",
        "Rule-of-three triad list",
        re.compile(
            r"\b[a-z]{4,},\s+[a-z]{4,},\s+and\s+[a-z]{4,}\b",
            re.IGNORECASE,
        ),
    ),
]

CREATIVE_PROMPTONYMS = re.compile(
    r"\b(?:Elara|Elena\s+Vance|Elena\s+Voss|Lyra|Elias\s+Vance|Cassian|Alistair|Aris|Marcus\s+Chen|Sarah\s+Chen|Vance|Voss|Thorne|Krell|Stryker)\b"
)

CREATIVE_CLICHES = re.compile(
    r"(?:\bneon-(?:lit|drenched)\b|\bbarely above a whisper\b|\bwhispers? of\b|\bshiver down (?:my|his|her|their) spine\b|\bpang in (?:my|his|her|their) chest\b|\bheart racing against\b|\bon the verge of a (?:major )?breakthrough\b)",
    re.IGNORECASE,
)

CHATBOT_LEFTOVERS = re.compile(
    r"(?:^\s*(?:Certainly!|Great question!|Sure,|Of course!)|I hope this helps!?|\bAs an AI(?: language model)?\b|\bAs a large language model\b|Here is the [^\n]{1,50} you requested)",
    re.IGNORECASE | re.MULTILINE,
)

HIDDEN_UNICODE: dict[str, str] = {
    "\u202f": "U+202F (Narrow No-Break Space)",
    "\u200b": "U+200B (Zero-Width Space)",
    "\u200c": "U+200C (Zero-Width Non-Joiner)",
    "\u200d": "U+200D (Zero-Width Joiner)",
    "\u00a0": "U+00A0 (Non-Breaking Space)",
    "\ufeff": "U+FEFF (Byte Order Mark / ZWNBSP)",
}

SUSPICIOUS_PDF_GENERATORS = (
    "reportlab", "pyfpdf", "skia/pdf", "openai", "langchain", "wkhtmltopdf"
)

WORD_TOKEN_RE = re.compile(r"[a-z]+(?:'[a-z]+)?")


@dataclass
class PatternHit:
    category: str
    label: str
    count: int
    examples: list[str] = field(default_factory=list)


@dataclass
class ExternalDictionaries:
    loaded: bool = False
    dataset_counts: dict[str, int] = field(default_factory=dict)
    total_raw_entries: int = 0
    total_unique_indexed: int = 0
    kobak_style_words: set[str] = field(default_factory=set)
    antislop_core_unigrams: dict[str, float] = field(default_factory=dict)
    antislop_core_phrases: dict[tuple[str, ...], float] = field(default_factory=dict)
    antislop_full_unigrams: dict[str, float] = field(default_factory=dict)
    antislop_full_phrases: dict[tuple[str, ...], float] = field(default_factory=dict)
    slop_words_2025: dict[str, float] = field(default_factory=dict)
    slop_phrases_2025: dict[tuple[str, ...], float] = field(default_factory=dict)
    slop_score_words: set[str] = field(default_factory=set)
    slop_score_bigrams: set[tuple[str, str]] = field(default_factory=set)
    slop_score_trigrams: set[tuple[str, str, str]] = field(default_factory=set)
    max_phrase_len: int = 8
    notes: list[str] = field(default_factory=list)


def _norm_tokens(text: str) -> list[str]:
    return WORD_TOKEN_RE.findall(text.lower())


def _is_valid_unigram(tok: str) -> bool:
    return len(tok) >= 4 and tok not in STOPWORDS


def load_external_dictionaries(resources_dir: Path = RESOURCES_DIR) -> ExternalDictionaries:
    """Load and index all open-source statistical AI writing dictionaries in O(entries)."""
    dicts = ExternalDictionaries()
    if not resources_dir.is_dir():
        dicts.notes.append(f"External resources directory not found at {resources_dir}; using built-in rules only.")
        return dicts

    unique_keys: set[str] = set()

    # 1. Kobak et al. excess words (filter to type == "style")
    kobak_path = resources_dir / "kobak_excess_words.csv"
    if kobak_path.is_file():
        with kobak_path.open("r", encoding="utf-8", errors="replace", newline="") as f:
            rows = list(csv.DictReader(f))
        dicts.dataset_counts["kobak_excess_words_total"] = len(rows)
        dicts.total_raw_entries += len(rows)
        for row in rows:
            if row.get("type", "").strip().lower() == "style":
                toks = _norm_tokens(row.get("word", ""))
                if len(toks) == 1 and _is_valid_unigram(toks[0]):
                    dicts.kobak_style_words.add(toks[0])
                    unique_keys.add(toks[0])
        dicts.dataset_counts["kobak_style_indexed"] = len(dicts.kobak_style_words)

    # 2. Antislop core & full weighted lexicons
    for fname, key_name, uni_target, phr_target in (
        ("antislop_core.json", "antislop_core", dicts.antislop_core_unigrams, dicts.antislop_core_phrases),
        ("antislop_full.json", "antislop_full", dicts.antislop_full_unigrams, dicts.antislop_full_phrases),
    ):
        fpath = resources_dir / fname
        if not fpath.is_file():
            continue
        entries = json.loads(fpath.read_text(encoding="utf-8"))
        dicts.dataset_counts[key_name] = len(entries)
        dicts.total_raw_entries += len(entries)
        for item in entries:
            if not isinstance(item, list) or len(item) < 2:
                continue
            toks = _norm_tokens(str(item[0]))
            if not toks:
                continue
            weight = max(0.0, 1.0 - float(item[1]))
            if len(toks) == 1:
                if _is_valid_unigram(toks[0]):
                    uni_target[toks[0]] = max(uni_target.get(toks[0], 0.0), weight)
                    unique_keys.add(toks[0])
            elif 2 <= len(toks) <= dicts.max_phrase_len:
                key = tuple(toks)
                phr_target[key] = max(phr_target.get(key, 0.0), weight)
                unique_keys.add(" ".join(key))

    # 3. 2025 ranked slop words & phrases
    sw_path = resources_dir / "slop_words_2025.json"
    if sw_path.is_file():
        entries = json.loads(sw_path.read_text(encoding="utf-8"))
        dicts.dataset_counts["slop_words_2025"] = len(entries)
        dicts.total_raw_entries += len(entries)
        max_freq = max((float(x[1]) for x in entries if len(x) >= 2), default=1.0)
        for item in entries:
            toks = _norm_tokens(str(item[0]))
            if len(toks) == 1 and _is_valid_unigram(toks[0]):
                norm_score = math.log1p(float(item[1])) / math.log1p(max_freq)
                dicts.slop_words_2025[toks[0]] = max(dicts.slop_words_2025.get(toks[0], 0.0), norm_score)
                unique_keys.add(toks[0])

    sp_path = resources_dir / "slop_phrases_2025.json"
    if sp_path.is_file():
        entries = json.loads(sp_path.read_text(encoding="utf-8"))
        dicts.dataset_counts["slop_phrases_2025"] = len(entries)
        dicts.total_raw_entries += len(entries)
        max_freq = max((float(x[1]) for x in entries if len(x) >= 2), default=1.0)
        for item in entries:
            toks = _norm_tokens(str(item[0]))
            if 2 <= len(toks) <= dicts.max_phrase_len:
                key = tuple(toks)
                norm_score = math.log1p(float(item[1])) / math.log1p(max_freq)
                dicts.slop_phrases_2025[key] = max(dicts.slop_phrases_2025.get(key, 0.0), norm_score)
                unique_keys.add(" ".join(key))

    # 4. EQ-Bench slop-score words, bigrams, trigrams
    for fname, key_name, expected_len, target_set in (
        ("slop_score_words.json", "slop_score_words", 1, dicts.slop_score_words),
        ("slop_score_bigrams.json", "slop_score_bigrams", 2, dicts.slop_score_bigrams),
        ("slop_score_trigrams.json", "slop_score_trigrams", 3, dicts.slop_score_trigrams),
    ):
        fpath = resources_dir / fname
        if not fpath.is_file():
            continue
        entries = json.loads(fpath.read_text(encoding="utf-8"))
        dicts.dataset_counts[key_name] = len(entries)
        dicts.total_raw_entries += len(entries)
        for item in entries:
            raw = item[0] if isinstance(item, list) and item else str(item)
            toks = _norm_tokens(raw)
            if expected_len == 1 and len(toks) == 1 and _is_valid_unigram(toks[0]):
                target_set.add(toks[0])
                unique_keys.add(toks[0])
            elif expected_len > 1 and len(toks) == expected_len:
                tup = tuple(toks)
                target_set.add(tup)  # type: ignore[arg-type]
                unique_keys.add(" ".join(tup))

    dicts.total_unique_indexed = len(unique_keys)
    dicts.loaded = dicts.total_unique_indexed > 0
    return dicts


def _snippet(text: str, start: int, end: int, radius: int = 28) -> str:
    lo = max(0, start - radius)
    hi = min(len(text), end + radius)
    raw = text[lo:hi].replace("\n", " ").strip()
    return ("..." if lo > 0 else "") + raw + ("..." if hi < len(text) else "")


def load_docx(path: Path) -> tuple[str, dict[str, str], list[str]]:
    """Extract paragraph text and core/app metadata from a .docx archive."""
    notes: list[str] = []
    metadata: dict[str, str] = {}
    paragraphs: list[str] = []
    try:
        with zipfile.ZipFile(path, "r") as zf:
            if "word/document.xml" in zf.namelist():
                root = ET.fromstring(zf.read("word/document.xml"))
                for p in root.iter():
                    if p.tag.endswith("}p"):
                        chunks = [t.text for t in p.iter() if t.tag.endswith("}t") and t.text]
                        if chunks:
                            paragraphs.append("".join(chunks))
            for prop_file in ("docProps/core.xml", "docProps/app.xml"):
                if prop_file in zf.namelist():
                    proot = ET.fromstring(zf.read(prop_file))
                    for elem in proot.iter():
                        tag = elem.tag.split("}")[-1]
                        if tag in {"creator", "lastModifiedBy", "created", "modified", "Application"} and elem.text:
                            metadata[tag] = elem.text.strip()
    except (zipfile.BadZipFile, ET.ParseError) as exc:
        notes.append(f"Failed to parse DOCX cleanly: {exc}")
    return "\n\n".join(paragraphs), metadata, notes


class VisibleHTML(HTMLParser):
    """Extract visible HTML text without scripts, styles, or markup."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript", "template", "head"}:
            self.hidden += 1
        elif not self.hidden and tag in {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript", "template", "head"} and self.hidden:
            self.hidden -= 1
        elif not self.hidden and tag in {"p", "div", "li", "tr"}:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def html_text(text: str) -> str:
    parser = VisibleHTML()
    parser.feed(text)
    parser.close()
    return "".join(parser.parts)


def ocr_image(path: Path) -> tuple[str, list[str]]:
    exe = shutil.which("tesseract")
    if not exe:
        return "", ["OCR requires Tesseract; install it and retry."]
    try:
        proc = subprocess.run([exe, str(path), "stdout"], capture_output=True, text=True, timeout=120, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        return "", [f"OCR failed: {exc}"]
    if proc.returncode:
        return "", [f"OCR failed: {proc.stderr.strip()[:300]}"]
    return proc.stdout, ["Text was extracted with OCR; verify recognition and reading order."]


def load_archive_text(path: Path) -> tuple[str, list[str]]:
    """Extract text from common zipped Office, OpenDocument, and EPUB files."""
    ext = path.suffix.lower()
    parts = []
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if ext == ".pptx":
            names = sorted((n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                           key=lambda n: int(re.search(r"slide(\d+)\.xml", n).group(1)))
        elif ext in {".odt", ".ods", ".odp"}:
            names = ["content.xml"]
        else:
            names = [n for n in names if n.lower().endswith((".html", ".htm", ".xhtml"))]
        if not names:
            raise ValueError("No supported text content found in archive")
        for name in names:
            info = archive.getinfo(name)
            if info.file_size > 20_000_000:
                raise ValueError(f"Archive member too large: {name}")
            raw = archive.read(name)
            if ext == ".epub":
                parts.append(html_text(raw.decode("utf-8", errors="replace")))
            else:
                root = ET.fromstring(raw)
                if ext == ".pptx":
                    parts.extend(e.text for e in root.iter() if e.tag.endswith("}t") and e.text)
                else:
                    parts.extend("".join(e.itertext()) for e in root.iter() if e.tag.endswith("}p"))
    return "\n".join(parts), ["Extracted text only; images, layout and some embedded content are not included."]


def load_xlsx(path: Path) -> tuple[str, list[str]]:
    try:
        import openpyxl
    except ImportError as exc:
        raise ValueError("XLSX requires openpyxl: install it with pip install openpyxl") from exc
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        parts = [str(value) for sheet in workbook for row in sheet.iter_rows(values_only=True)
                 for value in row if value is not None]
    finally:
        workbook.close()
    return "\n".join(parts), ["Spreadsheet cell values only; formulas without cached values, images and charts may be omitted."]


def load_legacy_office(path: Path) -> tuple[str, list[str]]:
    executable = shutil.which("libreoffice") or shutil.which("soffice")
    if not executable:
        raise ValueError(f"{path.suffix} requires LibreOffice; install it or convert the file to a modern format")
    target = {".doc": "docx", ".xls": "xlsx", ".ppt": "pptx", ".rtf": "docx"}[path.suffix.lower()]
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out"
        out.mkdir()
        profile = (Path(tmp) / "profile").as_uri()
        result = subprocess.run([executable, f"-env:UserInstallation={profile}", "--headless", "--convert-to", target,
                                 "--outdir", str(out), str(path.resolve())], capture_output=True, text=True, timeout=120, check=False)
        converted = out / (path.stem + "." + target)
        if result.returncode or not converted.is_file():
            raise ValueError("LibreOffice could not convert the document")
        if target == "docx":
            text, _, notes = load_docx(converted)
        elif target == "xlsx":
            text, notes = load_xlsx(converted)
        else:
            text, notes = load_archive_text(converted)
        return text, ["Converted from a legacy format with LibreOffice; conversion may omit content."] + notes


def load_pdf(path: Path) -> tuple[str, dict[str, str], list[str]]:
    """Extract PDF metadata from raw bytes and body text via pdftotext if available."""
    notes: list[str] = []
    metadata: dict[str, str] = {}
    raw = path.read_bytes()
    for field_name in ("Producer", "Creator", "Author", "CreationDate", "ModDate"):
        m = re.search(rf"/{field_name}\s*\(([^)]{{1,200}})\)", raw.decode("latin-1", errors="ignore"))
        if m:
            metadata[field_name] = m.group(1).strip()

    text = ""
    pdftotext = shutil.which("pdftotext")
    if pdftotext:
        try:
            proc = subprocess.run(
                [pdftotext, str(path), "-"],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            if proc.returncode == 0:
                text = proc.stdout
            else:
                notes.append("pdftotext returned non-zero status; body text may be incomplete.")
        except (OSError, subprocess.SubprocessError) as exc:
            notes.append(f"pdftotext execution failed: {exc}")
    else:
        notes.append("pdftotext not installed; analyzed PDF metadata only (paste text to scan prose).")
    if not text.strip() and shutil.which("pdftoppm") and shutil.which("tesseract"):
        try:
            with tempfile.TemporaryDirectory() as tmp:
                prefix = str(Path(tmp) / "page")
                proc = subprocess.run([shutil.which("pdftoppm"), "-f", "1", "-l", "20", "-r", "150", "-png", str(path), prefix],
                                      capture_output=True, timeout=120, check=False)
                if proc.returncode == 0:
                    pages = sorted(Path(tmp).glob("page-*.png"), key=lambda p: int(p.stem.split("-")[-1]))
                    pieces = []
                    for page in pages:
                        page_text, page_notes = ocr_image(page)
                        pieces.append(page_text)
                        if not page_text.strip():
                            notes.extend(page_notes)
                    text = "\n".join(pieces)
                    notes.append("PDF OCR fallback processes at most the first 20 pages; verify text and reading order.")
                else:
                    notes.append("PDF rasterization failed; no OCR text was extracted.")
        except (OSError, subprocess.SubprocessError) as exc:
            notes.append(f"PDF OCR failed: {exc}")
    elif not text.strip():
        notes.append("Image-only PDFs require pdftoppm and Tesseract for OCR.")
    return text, metadata, notes


def load_input(target: str | None, inline_text: str | None, requested_mode: str) -> tuple[str, str, dict[str, str], list[str]]:
    """Load input text, resolve mode, and return optional document metadata and notes."""
    if inline_text is not None:
        mode = "prose" if requested_mode == "auto" else requested_mode
        return inline_text, mode, {}, []

    if target is None or target == "-":
        if sys.stdin.isatty() and target is None:
            raise ValueError("Provide a file path, --text, or pipe text via stdin.")
        mode = "prose" if requested_mode == "auto" else requested_mode
        return sys.stdin.read(), mode, {}, []

    path = Path(target)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {target}")

    ext = path.suffix.lower()
    mode = requested_mode
    if mode == "auto":
        mode = "code" if ext in CODE_EXTENSIONS else "prose"

    if ext == ".docx":
        text, meta, notes = load_docx(path)
        return text, mode, meta, notes
    if ext == ".pdf":
        text, meta, notes = load_pdf(path)
        return text, mode, meta, notes
    if ext in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}:
        text, notes = ocr_image(path)
        return text, mode, {}, notes
    if ext in {".html", ".htm", ".xhtml"}:
        return html_text(path.read_text(encoding="utf-8", errors="replace")), mode, {}, ["Extracted visible HTML text; CSS-driven visibility and dynamically rendered content are not evaluated."]
    if ext in {".pptx", ".odt", ".ods", ".odp", ".epub"}:
        text, notes = load_archive_text(path)
        return text, mode, {}, notes
    if ext == ".xlsx":
        text, notes = load_xlsx(path)
        return text, mode, {}, notes
    if ext in {".doc", ".xls", ".ppt", ".rtf"}:
        text, notes = load_legacy_office(path)
        return text, mode, {}, notes
    text_extensions = CODE_EXTENSIONS | {".txt", ".md", ".markdown", ".csv", ".tsv", ".json", ".yaml", ".yml", ".rst", ".log", ".tex", ".xml"}
    if ext not in text_extensions:
        raise ValueError(f"Unsupported format {ext or '(no extension)'}; convert to a supported format or pass extracted text via stdin.")
    return path.read_text(encoding="utf-8", errors="replace"), mode, {}, []


def compute_geometry(text: str) -> dict[str, float | int]:
    """Calculate word counts, sentence burstiness (CV), paragraph uniformity, and TTR."""
    words = re.findall(r"\b[\w'-]+\b", text)
    word_count = len(words)
    ttr = round(len({w.lower() for w in words}) / word_count, 3) if word_count else 0.0

    cleaned = re.sub(r"^\s*(?:[-*•]|\d+\.)\s+", "", text, flags=re.MULTILINE)
    raw_sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n{2,}", cleaned) if s.strip()]
    sent_lengths = [len(re.findall(r"\b[\w'-]+\b", s)) for s in raw_sentences]
    sent_lengths = [n for n in sent_lengths if n >= 2]

    sent_count = len(sent_lengths)
    if sent_count:
        mean_len = sum(sent_lengths) / sent_count
        variance = sum((n - mean_len) ** 2 for n in sent_lengths) / sent_count
        std_len = math.sqrt(variance)
        burstiness_cv = std_len / mean_len if mean_len > 0 else 0.0
    else:
        mean_len = std_len = burstiness_cv = 0.0

    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    para_lengths = [len(re.findall(r"\b[\w'-]+\b", p)) for p in paras]
    para_lengths = [n for n in para_lengths if n >= 5]
    para_cv = 0.0
    if len(para_lengths) >= 3:
        p_mean = sum(para_lengths) / len(para_lengths)
        p_std = math.sqrt(sum((n - p_mean) ** 2 for n in para_lengths) / len(para_lengths))
        para_cv = p_std / p_mean if p_mean > 0 else 0.0

    return {
        "word_count": word_count,
        "sentence_count": sent_count,
        "mean_sentence_words": round(mean_len, 2),
        "sentence_std_words": round(std_len, 2),
        "burstiness_cv": round(burstiness_cv, 3),
        "paragraph_count": len(para_lengths),
        "paragraph_cv": round(para_cv, 3),
        "type_token_ratio": ttr,
    }


def analyze_external_dicts(
    text: str,
    mode: str,
    dicts: ExternalDictionaries,
    max_examples: int,
) -> tuple[dict[str, float], list[PatternHit]]:
    """Run O(W) hash-table matching against the 50k+ external statistical dictionaries."""
    scores: dict[str, float] = {
        "kobak_academic": 0.0,
        "antislop_core_and_phrases": 0.0,
        "antislop_50k_index": 0.0,
        "slop_phrases_ngrams": 0.0,
        "slop_creative_lexicon": 0.0,
    }
    hits: list[PatternHit] = []
    if not dicts.loaded:
        return scores, hits

    tokens = _norm_tokens(text)
    tok_count = len(tokens)
    if tok_count == 0:
        return scores, hits

    unigram_counts = Counter(tokens)
    ngram_counts: dict[int, Counter[tuple[str, ...]]] = {}
    for n in range(2, min(dicts.max_phrase_len, tok_count) + 1):
        ngram_counts[n] = Counter(tuple(tokens[i : i + n]) for i in range(tok_count - n + 1))

    content_tokens = [t for t in tokens if t not in STOPWORDS]
    content_2grams = Counter(tuple(content_tokens[i : i + 2]) for i in range(max(0, len(content_tokens) - 1)))
    content_3grams = Counter(tuple(content_tokens[i : i + 3]) for i in range(max(0, len(content_tokens) - 2)))

    # 1. Kobak style words
    kobak_matches = {w: c for w, c in unigram_counts.items() if w in dicts.kobak_style_words}
    kobak_total = sum(kobak_matches.values())
    kobak_per_1k = (kobak_total / tok_count) * 1000.0
    if kobak_matches:
        top_k = [f"{w} ({c})" for w, c in Counter(kobak_matches).most_common(max_examples)]
        hits.append(PatternHit("external_kobak", f"Kobak excess style words ({len(kobak_matches)} unique, {kobak_per_1k:.1f}/1k)", kobak_total, top_k))
    # Normal human prose naturally uses ~10-25/1k of these 407 style words; academic AI spikes well past 45-100+/1k
    kobak_excess = max(0.0, kobak_per_1k - 28.0)
    if len(kobak_matches) >= 3 and kobak_excess > 0:
        mult = 0.55 if mode == "academic" else 0.30
        scores["kobak_academic"] = min(22.0 if mode == "academic" else 14.0, kobak_excess * mult + max(0, len(kobak_matches) - 4) * 0.9)

    # 2. High-confidence antislop (antislop_core OR antislop_full weight >= 0.65 OR multi-word antislop phrases)
    hc_hits: Counter[str] = Counter()
    hc_weight_sum = 0.0
    for w, c in unigram_counts.items():
        wt = dicts.antislop_core_unigrams.get(w, 0.0)
        full_wt = dicts.antislop_full_unigrams.get(w, 0.0)
        best_wt = max(wt, full_wt if full_wt >= 0.65 else 0.0)
        if best_wt > 0:
            hc_hits[w] += c
            hc_weight_sum += best_wt * c

    for n, n_counter in ngram_counts.items():
        for ng, c in n_counter.items():
            wt = max(dicts.antislop_core_phrases.get(ng, 0.0), dicts.antislop_full_phrases.get(ng, 0.0))
            if wt > 0:
                phrase_str = " ".join(ng)
                hc_hits[phrase_str] += c
                hc_weight_sum += (wt * 1.8) * c

    if hc_hits:
        top_hc = [f"{k} ({v})" for k, v in hc_hits.most_common(max_examples)]
        hits.append(PatternHit("external_antislop", f"High-confidence Antislop matches ({len(hc_hits)} unique)", sum(hc_hits.values()), top_hc))
        hc_density = (hc_weight_sum / tok_count) * 1000.0
        scores["antislop_core_and_phrases"] = min(22.0, hc_density * 0.45 + max(0, len(hc_hits) - 1) * 1.6)

    # 3. Full 50k Weighted Antislop Index (calibrated baseline subtraction so common words don't trigger FPs)
    full_hits: Counter[str] = Counter()
    full_weight_sum = 0.0
    for w, c in unigram_counts.items():
        wt = dicts.antislop_full_unigrams.get(w, 0.0)
        if wt > 0:
            full_hits[w] += c
            full_weight_sum += wt * c
    full_density = (full_weight_sum / tok_count) * 1000.0
    # In normal human text, ~120-200 weighted units/1k appear across 50k broad words; AI runs much higher
    if full_hits and full_density > 210.0 and tok_count >= 40:
        top_full = [f"{k} ({v})" for k, v in full_hits.most_common(max_examples)]
        hits.append(PatternHit("external_50k", f"Full 50k Antislop weighted index ({full_density:.1f}/1k, {len(full_hits)} unique)", sum(full_hits.values()), top_full))
        scores["antislop_50k_index"] = min(10.0, (full_density - 210.0) * 0.08)

    # 4. High-precision multi-word slop phrases & stopword-stripped bigrams/trigrams
    phrase_hits: Counter[str] = Counter()
    for n, n_counter in ngram_counts.items():
        for ng, c in n_counter.items():
            if ng in dicts.slop_phrases_2025:
                phrase_hits[" ".join(ng)] += c
    for bg, c in content_2grams.items():
        if bg in dicts.slop_score_bigrams:
            phrase_hits[" ".join(bg)] += c
    for tg, c in content_3grams.items():
        if tg in dicts.slop_score_trigrams:
            phrase_hits[" ".join(tg)] += c

    if phrase_hits:
        top_ph = [f"{k} ({v})" for k, v in phrase_hits.most_common(max_examples)]
        hits.append(PatternHit("external_phrases", f"Overrepresented AI n-gram phrases ({len(phrase_hits)} unique)", sum(phrase_hits.values()), top_ph))
        scores["slop_phrases_ngrams"] = min(22.0, len(phrase_hits) * 5.0 + sum(phrase_hits.values()) * 1.5)

    # 5. Creative/ranked slop single words (slop_words_2025 + slop_score_words)
    creative_hits: Counter[str] = Counter()
    creative_score_sum = 0.0
    for w, c in unigram_counts.items():
        in_2025 = dicts.slop_words_2025.get(w, 0.0)
        in_ss = 0.55 if w in dicts.slop_score_words else 0.0
        wt = max(in_2025, in_ss)
        if wt > 0:
            creative_hits[w] += c
            creative_score_sum += wt * c

    creative_density = (creative_score_sum / tok_count) * 1000.0
    if creative_hits and (mode == "creative" or creative_density > 45.0):
        top_cr = [f"{k} ({v})" for k, v in creative_hits.most_common(max_examples)]
        hits.append(PatternHit("external_creative", f"Ranked creative slop lexicon ({len(creative_hits)} unique, {creative_density:.1f}/1k)", sum(creative_hits.values()), top_cr))
        if mode == "creative":
            scores["slop_creative_lexicon"] = min(18.0, max(0.0, creative_density - 20.0) * 0.25 + max(0, len(creative_hits) - 2) * 1.4)
        else:
            scores["slop_creative_lexicon"] = min(8.0, max(0.0, creative_density - 45.0) * 0.12)

    return scores, hits


def analyze_prose(
    text: str,
    mode: str,
    max_examples: int,
    geo: dict[str, float | int],
    dicts: ExternalDictionaries,
) -> tuple[dict[str, float], list[PatternHit]]:
    """Run built-in lexical, rhetorical, formatting, unicode, and external dictionary checks."""
    word_count = max(1, int(geo["word_count"]))
    hits: list[PatternHit] = []
    subscores: dict[str, float] = {
        "vocabulary": 0.0,
        "rhetoric": 0.0,
        "formatting_artifacts": 0.0,
        "burstiness": 0.0,
        "creative_slop": 0.0,
        "technical_unicode": 0.0,
    }

    # 1. Built-in high-signal excess vocabulary
    vocab_counter: Counter[str] = Counter()
    vocab_groups_hit: set[str] = set()
    for group, terms in EXCESS_VOCAB.items():
        pat = re.compile(r"\b(?:" + "|".join(re.escape(t) for t in terms) + r")\b", re.IGNORECASE)
        matches = [m.group(0).lower() for m in pat.finditer(text)]
        if matches:
            vocab_groups_hit.add(group)
            vocab_counter.update(matches)

    total_vocab = sum(vocab_counter.values())
    unique_vocab = len(vocab_counter)
    vocab_per_1k = (total_vocab / word_count) * 1000.0
    if total_vocab:
        top_terms = [f"{w} ({c})" for w, c in vocab_counter.most_common(max_examples)]
        hits.append(PatternHit("vocabulary", f"Core AI lexicon ({unique_vocab} unique, {vocab_per_1k:.1f}/1k words)", total_vocab, top_terms))
    if word_count >= 25:
        subscores["vocabulary"] = min(24.0, (vocab_per_1k * 0.40) + (unique_vocab * 1.2) + (len(vocab_groups_hit) * 1.0))
    else:
        subscores["vocabulary"] = min(14.0, unique_vocab * 2.5)

    # 2. Rhetorical / syntactic patterns
    rhetoric_total = 0
    rhetoric_types = 0
    for _, label, regex in RHETORIC_PATTERNS:
        found = list(regex.finditer(text))
        if found:
            rhetoric_types += 1
            rhetoric_total += len(found)
            examples = [_snippet(text, m.start(), m.end()) for m in found[:max_examples]]
            hits.append(PatternHit("rhetoric", label, len(found), examples))
    subscores["rhetoric"] = min(24.0, (rhetoric_types * 3.8) + (rhetoric_total * 1.3))

    # 3. Formatting & chatbot artifacts
    fmt_points = 0.0
    inline_bullets = list(re.finditer(r"^\s*(?:[-*•]|\d+\.)\s+\*\*[^*\n]{2,55}(?::\*\*|\*\*:)", text, re.MULTILINE))
    if inline_bullets:
        hits.append(PatternHit("formatting", "Inline-header bold bullet lists", len(inline_bullets), [_snippet(text, m.start(), m.end(), 10) for m in inline_bullets[:max_examples]]))
        fmt_points += min(10.0, len(inline_bullets) * 2.5)

    em_dashes = text.count("—")
    em_per_1k = (em_dashes / word_count) * 1000.0
    if em_dashes >= 2 and em_per_1k >= 6.0:
        hits.append(PatternHit("formatting", f"High em-dash density ({em_per_1k:.1f}/1k words; historical indicator)", em_dashes))
        fmt_points += min(4.0, em_per_1k * 0.25)

    headings = re.findall(r"^\s{0,3}#{1,6}\s+(.+)$", text, re.MULTILINE)
    title_case_count = 0
    for h in headings:
        long_words = [w for w in re.findall(r"[A-Za-z]+", h) if len(w) >= 4]
        if len(long_words) >= 2 and sum(1 for w in long_words if w[0].isupper()) / len(long_words) >= 0.8:
            title_case_count += 1
    if len(headings) >= 2 and title_case_count >= 2:
        hits.append(PatternHit("formatting", "Title Case headings", title_case_count, headings[:max_examples]))
        fmt_points += min(4.0, title_case_count * 1.5)

    emoji_lines = re.findall(r"^\s*(?:#{1,6}|[-*•])?\s*[\U0001F300-\U0001FAFF✅🔑🚀💡📌⚠️][^\n]{0,60}", text, re.MULTILINE)
    if emoji_lines:
        hits.append(PatternHit("formatting", "Decorative emoji headers/bullets", len(emoji_lines), [e.strip() for e in emoji_lines[:max_examples]]))
        fmt_points += min(6.0, len(emoji_lines) * 2.0)

    leftovers = list(CHATBOT_LEFTOVERS.finditer(text))
    if leftovers:
        hits.append(PatternHit("formatting", "Chatbot conversational leftovers", len(leftovers), [_snippet(text, m.start(), m.end()) for m in leftovers[:max_examples]]))
        fmt_points += min(18.0, len(leftovers) * 9.0)

    subscores["formatting_artifacts"] = min(22.0, fmt_points)

    # 4. Statistical burstiness
    sent_count = int(geo["sentence_count"])
    burst_cv = float(geo["burstiness_cv"])
    if sent_count >= 6 and burst_cv < 0.35:
        hits.append(PatternHit("burstiness", f"Low sentence-length burstiness (CV={burst_cv:.3f} < 0.35)", 1))
        subscores["burstiness"] = min(14.0, (0.35 - burst_cv) * 50.0)
    elif int(geo["paragraph_count"]) >= 4 and float(geo["paragraph_cv"]) < 0.20:
        hits.append(PatternHit("burstiness", f"Uniform paragraph length (CV={geo['paragraph_cv']:.3f})", 1))
        subscores["burstiness"] = 5.0

    # 5. Creative writing slop
    promptonyms = list(CREATIVE_PROMPTONYMS.finditer(text))
    cliches = list(CREATIVE_CLICHES.finditer(text))
    if promptonyms:
        hits.append(PatternHit("creative_slop", "AI creative promptonyms", len(promptonyms), sorted({m.group(0) for m in promptonyms})[:max_examples]))
    if cliches:
        hits.append(PatternHit("creative_slop", "Creative writing sensory/atmosphere clichés", len(cliches), [_snippet(text, m.start(), m.end()) for m in cliches[:max_examples]]))
    creative_raw = (len(promptonyms) * 4.5) + (len(cliches) * 4.0)
    subscores["creative_slop"] = min(18.0 if mode == "creative" else 10.0, creative_raw)

    # 6. Technical & Unicode signals
    tech_points = 0.0
    for ch, label in HIDDEN_UNICODE.items():
        cnt = text.count(ch)
        if cnt:
            hits.append(PatternHit("technical", f"Stray/hidden Unicode {label}", cnt))
            tech_points += min(8.0, 3.0 + cnt * 0.5)

    utm_hits = list(re.finditer(r"utm_source=chatgpt\.com", text, re.IGNORECASE))
    if utm_hits:
        hits.append(PatternHit("technical", "ChatGPT referral tag (utm_source=chatgpt.com)", len(utm_hits), [_snippet(text, m.start(), m.end()) for m in utm_hits[:max_examples]]))
        tech_points += 15.0

    subscores["technical_unicode"] = min(20.0, tech_points)

    # 7. External 50k+ statistical dictionaries
    ext_scores, ext_hits = analyze_external_dicts(text, mode, dicts, max_examples)
    subscores.update(ext_scores)
    hits.extend(ext_hits)

    return subscores, hits


def analyze_code(text: str, max_examples: int) -> tuple[dict[str, float], list[PatternHit]]:
    """Run code-specific AI-authorship heuristics."""
    lines = text.splitlines()
    non_empty = [ln for ln in lines if ln.strip()]
    comment_lines = [ln.strip() for ln in non_empty if ln.strip().startswith(("#", "//", "/*", "*"))]
    verbose_comments = [
        ln for ln in comment_lines
        if re.search(r"\b(?:Initialize|Create|Define|Configure|Iterate|Return|Check if|Helper function to)\s+the\b", ln, re.IGNORECASE)
    ]
    generic_ids = re.findall(r"\b(?:data|result|item|temp|flag|manager|payload)\b", text)
    try_blocks = re.findall(r"\btry\s*(?::|\{)", text)

    hits: list[PatternHit] = []
    subscores: dict[str, float] = {
        "code_comments": 0.0,
        "code_identifiers": 0.0,
        "code_boilerplate": 0.0,
        "technical_unicode": 0.0,
    }

    comment_ratio = len(comment_lines) / max(1, len(non_empty))
    if verbose_comments:
        hits.append(PatternHit("code", "Obvious/textbook explanatory comments", len(verbose_comments), verbose_comments[:max_examples]))
        subscores["code_comments"] = min(25.0, len(verbose_comments) * 6.0)
    elif comment_ratio > 0.30 and len(non_empty) >= 20:
        hits.append(PatternHit("code", f"High comment-to-code ratio ({comment_ratio:.0%})", len(comment_lines)))
        subscores["code_comments"] = 12.0

    id_density = (len(generic_ids) / max(1, len(non_empty))) * 100.0
    if len(generic_ids) >= 6 and id_density >= 15.0:
        hits.append(PatternHit("code", f"High generic identifier density ({id_density:.1f}/100 lines)", len(generic_ids)))
        subscores["code_identifiers"] = min(20.0, id_density * 0.6)

    if len(try_blocks) >= 3 and len(non_empty) < 120:
        hits.append(PatternHit("code", "Dense defensive try/catch boilerplate", len(try_blocks)))
        subscores["code_boilerplate"] = min(15.0, len(try_blocks) * 4.0)

    for ch, label in HIDDEN_UNICODE.items():
        cnt = text.count(ch)
        if cnt:
            hits.append(PatternHit("technical", f"Stray/hidden Unicode {label}", cnt))
            subscores["technical_unicode"] += min(10.0, 4.0 + cnt)

    return subscores, hits


def analyze_metadata(metadata: dict[str, str]) -> tuple[float, list[PatternHit]]:
    """Inspect extracted DOCX/PDF metadata for automation or timestamp anomalies."""
    hits: list[PatternHit] = []
    score = 0.0
    if not metadata:
        return score, hits

    for key in ("Producer", "Creator", "Application"):
        val = metadata.get(key, "")
        if any(gen in val.lower() for gen in SUSPICIOUS_PDF_GENERATORS):
            hits.append(PatternHit("metadata", f"Automated/programmatic {key}: {val}", 1))
            score += 10.0

    c_date = metadata.get("CreationDate") or metadata.get("created")
    m_date = metadata.get("ModDate") or metadata.get("modified")
    if c_date and m_date and c_date == m_date:
        hits.append(PatternHit("metadata", f"Identical creation and modification timestamp ({c_date})", 1))
        score += 4.0
    return score, hits


def format_markdown(report: dict[str, object]) -> str:
    """Render a concise, structured Markdown report."""
    lines = [
        f"## AI Writing Pattern Scan ({report['mode']} mode)",
        f"- **Status:** {report['status']}",
        "- **Interpretation:** Observations only; these patterns do not establish authorship or an AI-use probability.",
    ]
    geo = report["geometry"]
    lines.append(
        f"- **Text Geometry:** {geo['word_count']} words, {geo['sentence_count']} sentences, "
        f"mean={geo['mean_sentence_words']}w, burstiness CV={geo['burstiness_cv']}, TTR={geo['type_token_ratio']}"
    )
    dstats = report["dictionary_stats"]
    lines.append(
        f"- **Dictionaries Indexed:** {dstats['total_unique_external_patterns']:,} unique external patterns "
        f"({dstats['total_raw_external_entries']:,} raw entries across {len(dstats['datasets'])} tables) + "
        f"{dstats['builtin_rules_count']} built-in rules"
    )
    for note in report["notes"]:
        lines.append(f"- **Note:** {note}")

    if report["metadata"]:
        meta_str = ", ".join(f"{k}={v}" for k, v in report["metadata"].items())
        lines.append(f"- **Document Metadata:** {meta_str}")

    hits = report["hits"]
    if hits:
        lines.append("\n### Detected Pattern Evidence")
        for h in hits:
            ex = f" — Examples: `{' | '.join(h['examples'])}`" if h["examples"] else ""
            lines.append(f"- **[{h['category']}]** {h['label']} (count={h['count']}){ex}")
    else:
        lines.append("\n### Detected Pattern Evidence\n- No patterns detected in the extracted text.")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan text, documents, or code for AI-writing patterns.")
    parser.add_argument("target", nargs="?", help="Path to file (.txt, .md, .docx, .pdf, code) or '-' for stdin")
    parser.add_argument("--text", help="Inline text to analyze instead of a file")
    parser.add_argument("--mode", choices=("auto", "prose", "academic", "creative", "code"), default="auto")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    parser.add_argument("--max-examples", type=int, default=5, help="Max example snippets per matched pattern")
    parser.add_argument("--no-external-dicts", action="store_true", help="Disable loading 50k+ dictionaries from resources/")
    args = parser.parse_args()
    if args.max_examples < 0:
        parser.error("--max-examples must be non-negative")

    try:
        text, mode, metadata, notes = load_input(args.target, args.text, args.mode)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.no_external_dicts or mode == "code":
        dicts = ExternalDictionaries()
    else:
        try:
            dicts = load_external_dictionaries()
        except (OSError, ValueError, TypeError, KeyError, IndexError, ZeroDivisionError) as exc:
            print(f"Error loading dictionaries: {exc}. Use --no-external-dicts to scan without them.", file=sys.stderr)
            return 1
        notes.extend(dicts.notes)

    geo = compute_geometry(text)
    if int(geo["word_count"]) == 0:
        notes.append("Insufficient text: no words were extracted. Provide readable text or OCR the document.")
    elif 0 < int(geo["word_count"]) < 80:
        notes.append("Short sample (< 80 words): statistical burstiness and density signals have low reliability.")

    if mode == "code":
        subscores, hits = analyze_code(text, args.max_examples)
    else:
        subscores, hits = analyze_prose(text, mode, args.max_examples, geo, dicts)

    _, meta_hits = analyze_metadata(metadata)
    hits.extend(meta_hits)

    builtin_rules_count = (
        sum(len(v) for v in EXCESS_VOCAB.values())
        + len(RHETORIC_PATTERNS)
        + len(HIDDEN_UNICODE)
        + len(SUSPICIOUS_PDF_GENERATORS)
        + 22  # creative promptonyms/cliches + formatting + code checks
    )

    report = {
        "mode": mode,
        "status": "ok" if int(geo["word_count"]) else "insufficient_text",
        "interpretation": "Observations only; no authorship determination or AI-use probability is provided.",
        "geometry": geo,
        "dictionary_stats": {
            "external_loaded": dicts.loaded,
            "total_raw_external_entries": dicts.total_raw_entries,
            "total_unique_external_patterns": dicts.total_unique_indexed,
            "datasets": dicts.dataset_counts,
            "builtin_rules_count": builtin_rules_count,
        },
        "metadata": metadata,
        "hits": [asdict(h) for h in hits],
        "notes": notes,
    }

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(format_markdown(report))
    return 0 if report["status"] == "ok" else 2


if __name__ == "__main__":
    raise SystemExit(main())
