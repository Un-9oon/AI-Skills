---
name: ai-writing-detector
description: >-
  Identifies writing patterns sometimes associated with AI-generated or AI-edited text across documents, essays,
  articles, academic papers, emails, resumes, creative fiction, and source code.
  Use whenever the user asks to check, audit, score, or detect whether text or
  a file was written by AI, or to identify specific AI writing tells and artifacts.
---

# AI Writing Detector

Audit text, documents, and code for statistical, lexical, rhetorical, structural, character-level, and metadata patterns associated with LLM-generated or AI-edited content.

> **Core Principle:** No single word, dash, or metric proves AI authorship on its own. Even clusters of patterns cannot establish AI authorship. The scanner is not validated as an authorship detector; use observations for editing and seek independent provenance where appropriate.

## Resources

- **Full Pattern Reference:** [pattern-catalog.md](./references/pattern-catalog.md)
- **Bundled Dictionaries (`51,226` unique external patterns / `58,241` raw entries):** [SOURCES.md](./resources/SOURCES.md)
- **Deterministic Scanner:** [scan_ai_patterns.py](./scripts/scan_ai_patterns.py)
- **Dictionary Updater:** [update_dictionaries.py](./scripts/update_dictionaries.py)

## Workflow

### 1. Collect Input & Context
Identify what is being evaluated and gather context before scanning:
- **Target:** Pasted text or supported local file path(s). See the repository README for formats and optional dependencies. For URLs, obtain the page text or save the page locally first.
- **Genre / Mode:** `prose`, `academic`, `creative`, `code`, or `auto`.
- **Baseline (optional):** Ask for or inspect any known human-written sample by the same author to detect abrupt tone, vocabulary, or formatting shifts.

### 2. Run Deterministic Scanner
Run the bundled zero-dependency Python scanner (which auto-loads all 8 statistical dictionaries from `./resources/` alongside 170 built-in rules) to extract objective counts, weighted densities, matched snippets, hidden Unicode/URL artifacts, sentence-length burstiness, and `.docx`/`.pdf` metadata:

```bash
python3 ~/.gemini/config/skills/ai-writing-detector/scripts/scan_ai_patterns.py <file_or_-> --mode auto
```

(If running from a workspace copy such as `.agents/skills/ai-writing-detector/`, invoke `./scripts/scan_ai_patterns.py` relative to that skill directory.)

- Pass `--text "..."` for short inline text, or pipe text via stdin (`-`).
- Pass `--json` when programmatic inspection of every match and `dictionary_stats` is helpful.
- Pass `--no-external-dicts` to run using built-in rules only.
- To refresh the bundled upstream datasets anytime, run:
  ```bash
  python3 ~/.gemini/config/skills/ai-writing-detector/scripts/update_dictionaries.py
  ```
- PDFs use Poppler text extraction and can fall back to Tesseract OCR for the first 20 pages when no text layer is found. Images use Tesseract; XLSX needs openpyxl; legacy Office formats need LibreOffice. OCR, conversion, embedded images, and dynamic HTML can omit content. If no text is extracted, request readable text or an OCR version.

### 3. Perform Qualitative Pattern Audit
Read [pattern-catalog.md](./references/pattern-catalog.md) for detailed definitions, then evaluate signals that regex and n-gram hashing cannot reliably judge alone:
1. **Tone & Framing:** Inflated significance/puffery on mundane facts, sterile diplomatic neutrality, unnecessary counter-balancing, or formulaic "Challenges and Future Prospects" closers.
2. **Coherence & Depth:** Superficial synthesis that summarizes consensus smoothly without real analytical tension, or "elegant variation" (cycling forced synonyms for the same entity).
3. **Domain & Citation Integrity:**
   - *Academic/Legal:* Verify suspicious DOIs, author/title combinations, and whether cited papers actually support the claims attached to them.
   - *Creative Fiction:* Check for AI promptonyms (*Elara, Vance, Voss, Thorne, Cassian*), repetitive atmospheric clichés, and abrupt epiphany endings.
   - *Code:* Look for textbook-verbose comments on trivial lines, generic variable names (`data`, `result`, `temp`), and overly defensive boilerplate.
   - *Resumes/Emails:* Look for baseline voice shifts or symmetrical 3-bullet structures across every entry.

### 4. Report Observations
- Report concrete matches and their context, not a likelihood, probability, score, or authorship verdict. Multiple matching patterns do not prove AI use.
- Explain plausible non-AI causes, including genre, accessibility, author background, templates, and ordinary document software.
- If the scanner reports `insufficient_text`, ask for readable text or an OCR version; metadata alone is not a text analysis.
- Suggest independent evidence such as document history or author-provided context where appropriate. Do not use the tool as the sole basis for consequential decisions.
