# AI Skills

A collection of reusable AI agent skills following the Antigravity / Agent Skills specification (`SKILL.md` + `references/` + `resources/` + `scripts/`).

## Available Skills

| Skill | Path | Description |
| :--- | :--- | :--- |
| **ai-writing-detector** | [skills/ai-writing-detector](skills/ai-writing-detector/SKILL.md) | Detects AI-generated or AI-edited writing patterns across prose, academic papers, creative fiction, resumes, emails, `.docx`/`.pdf` documents, and source code using **170 built-in rules** plus **51,226 unique weighted external patterns** (**58,241 raw entries** across 8 open-source datasets). |

## Quick Install

Copy the skill into your global skills directory or a project's `.agents/skills/` directory:

```bash
# Global install (applies across all workspaces)
mkdir -p ~/.gemini/config/skills
cp -r skills/ai-writing-detector ~/.gemini/config/skills/

# Or project-level install
mkdir -p .agents/skills
cp -r skills/ai-writing-detector .agents/skills/
```

## Direct CLI Usage (`ai-writing-detector`)

Requires Python 3 (zero third-party dependencies):

```bash
# Scan a file (.txt, .md, .docx, .pdf, or source code)
python3 skills/ai-writing-detector/scripts/scan_ai_patterns.py path/to/file.md --mode auto

# Scan academic, creative, or code explicitly, or emit JSON
python3 skills/ai-writing-detector/scripts/scan_ai_patterns.py paper.txt --mode academic --json

# Pipe text via stdin
cat draft.txt | python3 skills/ai-writing-detector/scripts/scan_ai_patterns.py -
```

### Refreshing Upstream Dictionaries

To re-download the latest upstream dictionaries into `skills/ai-writing-detector/resources/`:

```bash
python3 skills/ai-writing-detector/scripts/update_dictionaries.py
```

## Upstream Sources & Credits

- **Wikipedia:** `Wikipedia:Signs of AI writing` (`WP:AISIGNS`)
- **Kobak et al. (2024 / Science Advances):** [`berenslab/llm-excess-vocab`](https://github.com/berenslab/llm-excess-vocab) (`excess_words.csv`)
- **Sam Paech / EQ-Bench:** [`sam-paech/antislop-sampler`](https://github.com/sam-paech/antislop-sampler) & [`sam-paech/slop-score`](https://github.com/sam-paech/slop-score)
