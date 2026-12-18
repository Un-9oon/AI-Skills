---
name: ai-writing-detector
description: >-
  Detects AI-generated or AI-edited writing patterns across documents, essays,
  articles, academic papers, emails, resumes, creative fiction, and source code.
  Use whenever the user asks to check, audit, score, or detect whether text or
  a file was written by AI, or to identify specific AI writing tells and artifacts.
---

# AI Writing Detector

Audit text, documents, and code for statistical, lexical, rhetorical, structural, character-level, and metadata patterns associated with LLM-generated or AI-edited content.

> **Core Principle:** No single word, dash, or metric proves AI authorship on its own. Reliable detection depends on **pattern clustering across multiple categories**, combined with qualitative verification of tone, citations, and provenance.

## Resources

- **Full Pattern Reference:** [pattern-catalog.md](./references/pattern-catalog.md)
- **Bundled Dictionaries (`51,226` unique external patterns / `58,241` raw entries):** [SOURCES.md](./resources/SOURCES.md)
- **Deterministic Scanner:** [scan_ai_patterns.py](./scripts/scan_ai_patterns.py)
- **Dictionary Updater:** [update_dictionaries.py](./scripts/update_dictionaries.py)

## Workflow

### 1. Collect Input & Context
Identify what is being evaluated and gather context before scoring:
- **Target:** Pasted text or file path(s) (`.txt`, `.md`, `.docx`, `.pdf`, or source code).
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
- For `.pdf` files without `pdftotext` installed, the script still extracts PDF metadata (`/Producer`, `/Creator`, timestamps); prompt the user to paste the body text if text extraction is unavailable.

### 3. Perform Qualitative Pattern Audit
Read [pattern-catalog.md](./references/pattern-catalog.md) for detailed definitions, then evaluate signals that regex and n-gram hashing cannot reliably judge alone:
1. **Tone & Framing:** Inflated significance/puffery on mundane facts, sterile diplomatic neutrality, unnecessary counter-balancing, or formulaic "Challenges and Future Prospects" closers.
2. **Coherence & Depth:** Superficial synthesis that summarizes consensus smoothly without real analytical tension, or "elegant variation" (cycling forced synonyms for the same entity).
3. **Domain & Citation Integrity:**
   - *Academic/Legal:* Verify suspicious DOIs, author/title combinations, and whether cited papers actually support the claims attached to them.
   - *Creative Fiction:* Check for AI promptonyms (*Elara, Vance, Voss, Thorne, Cassian*), repetitive atmospheric clichés, and abrupt epiphany endings.
   - *Code:* Look for textbook-verbose comments on trivial lines, generic variable names (`data`, `result`, `temp`), and overly defensive boilerplate.
   - *Resumes/Emails:* Look for baseline voice shifts or symmetrical 3-bullet structures across every entry.

### 4. Calibrate Verdict & Report
Synthesize the scanner output and qualitative audit into a structured report:
- **Overall Likelihood Band & Heuristic Score (0–100):**
  - `0–24`: **Low** (few or isolated signals; consistent with human writing)
  - `25–49`: **Moderate** (mixed signals; possibly AI-edited, templated, or formal human prose)
  - `50–74`: **High** (strong multi-category clustering of AI tells)
  - `75–100`: **Very High** (dense multi-category clustering and/or explicit chatbot/metadata artifacts)
- **Category Breakdown Table:** Summarize findings across Vocabulary, Rhetoric/Syntax, Tone/Framing, Formatting/Artifacts, Statistical Burstiness, External Statistical Dictionaries, and Unicode/Metadata/Domain tells.
- **Concrete Evidence:** Quote exact matched phrases, line/sentence locations, hidden codepoints, or metadata fields.
- **False-Positive Caveats:** Explicitly note non-AI explanations where applicable (e.g., ESL formal phrasing, corporate templates, short sample size under 80 words, or academic style guides).
- **Recommended Next Steps:** Suggest concrete verification (checking citations, Google Docs/Word revision history, or comparing against an author baseline) or offer to rewrite flagged patterns into natural human prose if requested.
