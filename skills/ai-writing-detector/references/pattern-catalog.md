# Writing Pattern Catalog

**Interpretation:** These are observations and editorial heuristics, not evidence that can establish authorship. They have not been validated as a classifier; multiple matches do not change that. Many occur in ordinary human writing, across genres and accessibility practices.

This reference organizes the full taxonomy of AI writing indicators drawn from English Wikipedia's *Signs of AI writing* (`WP:AISIGNS`), the Kobak et al. (2024) 14M-paper PubMed excess-vocabulary study, EQ-Bench / Antislop (`sam-paech/antislop-sampler`), creative-writing slop trackers, and technical/forensic detection research.

---

## 1. Overused Vocabulary ("AI Lexicon" / Excess Words)

Single words do not prove AI generation; word frequency and clustering can vary by subject, genre, and writer.

- **Verbs:** *delve (into), underscore, showcase, highlight, foster, leverage, navigate, streamline, garner, embark, elevate, harness, spearhead, illuminate, unveil, resonate, epitomize, align, bolster, revolutionize, reimagine, unpack*
- **Adjectives:** *crucial, pivotal, intricate, meticulous, comprehensive, multifaceted, robust, holistic, seamless, dynamic, vibrant, paramount, groundbreaking, transformative, commendable, nuanced, notable, game-changing, state-of-the-art, enduring, indelible, cutting-edge, ever-evolving, fast-paced*
- **Abstract / Metaphor Nouns:** *tapestry ("rich tapestry"), realm, landscape, beacon, testament ("a testament to"), cornerstone, framework, paradigm, synergy, symbiosis, mosaic, intricacies, nuance, interplay, myriad, plethora, hallmark, trajectory, ethos, catalyst*
- **Adverbs & Transition Crutches:** *moreover, furthermore, additionally, consequently, subsequently, ultimately, notably, crucially, fundamentally, remarkably, meticulously, seamlessly, deeply, importantly, essentially, in addition, all in all, at its core, in conclusion*

---

## 2. Sentence-Level & Rhetorical Patterns

- **Negative Parallelisms ("Not X, but Y"):** Dramatic negate-then-assert framing used to manufacture profundity:
  - *"It's not just a tool—it's a movement."*
  - *"Not only X, but also Y."*
  - *"Y, rather than X."*
- **Rule of Three (Tricolon):** Habitually grouping adjectives, nouns, or clauses into symmetrical triads (*"innovative, transformative, and groundbreaking"*; *"speed, efficiency, and accuracy"*).
- **Superficial `-ing` Analyses (Participial Clauses):** Tacking vague analytical commentary onto the end of factual statements (*"..., highlighting its enduring legacy"*, *"..., underscoring the importance of"*, *"..., fostering innovation"*, *"..., reflecting broader trends"*).
- **Copula Avoidance:** Sidestepping simple verbs (`is`, `are`, `has`) in favor of inflated substitutes (*serves as, stands as, functions as, acts as, boasts, features, marks, represents*).
- **False Ranges ("From X to Y"):** Constructing a fake spectrum between concepts that do not share a quantitative or qualitative axis (*"from the Big Bang to dark matter"*, *"from innovation to cultural transformation"*).
- **Elegant Variation / Synonym Cycling:** Rotating forced synonyms for the exact same entity due to repetition-penalty sampling (*the protagonist → the key player → the central figure → the individual*).
- **Nominalization:** Replacing direct active verbs with bloated noun phrases (*"conduct an investigation into"* instead of *"investigated"*; *"utilize"* instead of *"use"*).
- **Rhetorical Question + Immediate Answer:** Opening or pivoting paragraphs with self-answered questions (*"What does this mean? It means that..."*).
- **Formulaic Openers:** *"In today's rapidly evolving digital age..."*, *"In a world where..."*, *"Let's dive in,"* *"Let's unpack this."*

---

## 3. Tone, Content & Framing Patterns

- **Inflated Significance / Puffery:** Introducing mundane subjects or ordinary biographies with grandiose historical solemnity (*"marking a pivotal turning point in the evolution of..."*).
- **Sycophantic Hedging & Editorializing:** Avoiding firm stances with protective boilerplate (*"It is important to note that..."*, *"While X has benefits, it is crucial to consider..."*, *"arguably," "tends to," "in many ways"*).
- **Vague Attribution (Weasel Words):** Citing unnamed consensus (*"Experts argue," "Observers note," "Industry reports suggest," "Critics point out"*).
- **Unnecessary Counter-Balancing:** Manufacturing artificial "On the one hand... on the other hand" tension or correcting invented straw-man misconceptions (*"...should not be confused with..."*).
- **Formulaic "Challenges and Future Prospects" Sections:** Ending sections or documents with boilerplate prospective headers and upbeat summary wrap-ups (*"As X continues to evolve, it will undoubtedly remain a cornerstone of..."*).
- **Sterile Uniformity:** Frictionless, diplomatic neutrality lacking slang, typos, lived anecdotes, or idiosyncratic authorial voice.

---

## 4. Formatting, Punctuation & Chatbot Artifacts

- **Inline-Header Bullet Lists:** Compulsive bullet points beginning with a 2–4 word bold lead-in and colon (`* **Robust Infrastructure:** The system...`).
- **Unsolicited Boldface:** Randomly bolding key terms mid-paragraph to simulate visual scannability.
- **Title Case Overuse:** Capitalizing nearly every word in section headers where sentence case is expected.
- **Rigid Section Symmetry:** Sections or bullets mirroring one another in length, paragraph count, and parallel verb openings (*"Ensures...", "Provides...", "Enables..."*).
- **Decorative Emojis:** Prefixing headings or list items with thematic icons (`🚀`, `💡`, `✅`, `🔑`).
- **Chatbot Leftovers:** Unstripped assistant framing (*"Certainly! Here is..."*, *"Great question!"*, *"I hope this helps!"*, *"As an AI..."*, knowledge-cutoff disclaimers, or plain prose accidentally left inside Markdown `` ``` `` fences).
- **Em-Dash (`—`) Overuse (Historical / Evolving):** Heavy replacement of commas or parentheses with em-dashes. Because newer models have been tuned to curb em-dashes, Wikipedia classifies this under historical indicators; treat it as supporting context rather than primary proof.

---

## 5. Creative Writing & Fiction "Slop" Patterns

- **AI "Promptonyms" (Default Invented Names):**
  - First names: *Elara, Elena, Lyra, Elias, Cassian, Marcus, Alistair, Aris, Sarah*
  - Surnames: *Vance, Voss, Thorne, Vex, Krell, Kane, Stryker, Chen* (e.g., *Elara Voss, Elena Vance, Marcus Chen*)
- **Atmosphere & Physical Clichés:**
  - *"neon-lit / neon-drenched streets reflecting in puddles"*
  - Ubiquitous *"whispers"* (*whisper of wind, barely above a whisper, whispers of doubt*)
  - *"sent a shiver down [their] spine"*, *"a pang in [their] chest"*, *"heart racing against her ribs"*, *"smirk"*, *"on the verge of a breakthrough"*
- **Epiphany Endings:** Scenes abruptly concluding with a sweeping philosophical summary of what the moment meant for the character's soul.

---

## 6. Technical, Statistical & Character-Level Signals

- **Low Perplexity:** Statistically predictable token sequences (an LLM evaluating the text is rarely "surprised").
- **Low Burstiness (Isochrony):** Flat variance in sentence length and syntactic complexity (measured heuristically via sentence-length coefficient of variation `std / mean`). Human prose alternates between short punchy lines and long multi-clausal sentences.
- **Statistical / Green-List Watermarks:** Subtle biasing of vocabulary probabilities ("green list" vs. "red list" tokens) only verifiable by the model provider with the secret key.
- **URL Tracking Artifacts:** Links copied directly from ChatGPT search/citations carrying `?utm_source=chatgpt.com`.
- **Hidden / Stray Unicode Characters:** Copy-paste or model-rendering artifacts such as:
  - `U+202F` (Narrow No-Break Space)
  - `U+200B` (Zero-Width Space) / `U+200C` (Zero-Width Non-Joiner) / `U+200D` (Zero-Width Joiner)
  - `U+00A0` (Non-Breaking Space)
  - `U+FEFF` (Byte Order Mark / Zero-Width No-Break Space)
  - *Note:* Invisible characters can indicate copy-paste from chat UIs or "humanizer" obfuscation, but removing them does not change underlying statistical prose patterns.

---

## 7. Domain-Specific & Document Forensics

- **Academic & Legal Documents:**
  - **Hallucinated Citations:** Plausible-sounding authors/titles/journals, non-existent DOIs, or real papers that do not support the attached claim.
  - **Surface-Level Synthesis:** Smooth consensus summaries lacking genuine methodological critique.
- **Source Code:**
  - **Over-Commenting the Obvious:** Formal comments explaining trivial lines (`# Initialize the configuration dictionary`).
  - **Generic Identifiers:** High concentration of `data`, `result`, `item`, `temp`, `manager`, `flag`.
  - **Over-Defensive Boilerplate:** Redundant `try/catch` blocks or textbook implementations where an idiomatic library call is standard.
- **Emails & Resumes:**
  - **Baseline Tone Shift:** Sudden jump from a person's terse natural style to hyper-polite, structured corporate prose.
  - **Cookie-Cutter Symmetry:** Every resume entry having identical 3-bullet structure starting with inflated action verbs.
- **File & PDF Metadata Forensics:**
  - **Mismatched Producer/Creator Tags:** PDFs claiming to be scanned or Word-authored while internal tags show `ReportLab`, `PyFPDF`, `Skia/PDF`, `LaTeX`, or API strings (`OpenAI`, `LangChain`).
  - **Timestamp / Revision-History Anomalies:** Complex documents created and finalized in the same second, or pasted in a single giant edit block in Google Docs/Word history.
  - **Visual / Layer Mismatches:** OCR text layers conflicting with visual glyphs, Error Level Analysis (ELA) compression mismatches, or rasterized image patches spliced over vector text.

---

## What Does *Not* Reliably Prove AI

1. **Isolated Words or Em-Dashes:** A few occurrences of *crucial*, *moreover*, or `—` prove nothing on their own.
2. **Contractions:** Modern LLMs use contractions (`don't`, `it's`, `won't`) at human-like rates.
3. **Non-Native English / Formal Academic Style:** ESL writers and formal technical editors often produce low-burstiness, structured prose with elevated connectors that trigger false positives on naive detectors.
4. **Short Excerpts (< 80 words):** Insufficient statistical sample for burstiness or lexical-density conclusions.

## Primary Sources & Bundled Dictionaries

In addition to the 170 built-in rules inside [scan_ai_patterns.py](../scripts/scan_ai_patterns.py), the skill bundles **8 open-source statistical datasets** in `resources/` totaling **58,241 raw entries** (**51,226 unique indexed words, bigrams, and n-grams**; see [SOURCES.md](../resources/SOURCES.md)):

- **`kobak_excess_words.csv` (900 rows, 393 indexed `style` words):** From `berenslab/llm-excess-vocab` (Kobak et al., *Science Advances* — 14M PubMed abstracts). Only `type == "style"` words are indexed so domain-specific biomedical nouns do not trigger false positives.
- **`antislop_full.json` (50,046 entries) & `antislop_core.json` (517 entries):** From `sam-paech/antislop-sampler`. Each entry carries a `prob_multiplier` weight (`weight = 1 - prob_multiplier`). Common English stopwords and `< 4`-character unigrams are excluded, and the 50k full lexicon uses a calibrated baseline-density threshold so isolated ordinary words do not inflate human prose.
- **`slop_words_2025.json` (2,000 ranked words) & `slop_phrases_2025.json` (2,500 ranked 3–8 word phrases):** From `sam-paech/antislop-sampler` (2025 profile). Multi-word phrases are high-precision signals across all prose modes; single creative words carry higher weight in `--mode creative`.
- **`slop_score_words.json` (1,648 words), `slop_score_bigrams.json` (200), & `slop_score_trigrams.json` (430):** From `sam-paech/slop-score` (EQ-Bench). Bigrams and trigrams are matched against stopword-stripped content tokens.
- **English Wikipedia:** `Wikipedia:Signs of AI writing` (`WP:AISIGNS`)
