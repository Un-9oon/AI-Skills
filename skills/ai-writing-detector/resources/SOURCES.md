# Bundled Open-Source Dictionary Sources

All datasets in `resources/` are downloaded directly from public research and open-source repositories via [update_dictionaries.py](../scripts/update_dictionaries.py).

| Local File | Upstream Repository | Raw URL | Schema | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `kobak_excess_words.csv` | `berenslab/llm-excess-vocab` (MIT / Science Advances 2025, Kobak et al.) | `https://raw.githubusercontent.com/berenslab/llm-excess-vocab/main/results/excess_words.csv` | CSV (`word, type, part_of_speech, comment`) | Academic excess vocabulary; scanner uses `type == "style"` rows to avoid biomedical content false positives |
| `antislop_full.json` | `sam-paech/antislop-sampler` (MIT) | `https://raw.githubusercontent.com/sam-paech/antislop-sampler/main/slop_phrase_prob_adjustments_full_list.json` | JSON list of `[phrase, prob_multiplier]` | Full 50,046-entry weighted LLM phrase/word probability-adjustment lexicon |
| `antislop_core.json` | `sam-paech/antislop-sampler` (MIT) | `https://raw.githubusercontent.com/sam-paech/antislop-sampler/main/slop_phrase_prob_adjustments.json` | JSON list of `[phrase, prob_multiplier]` | Curated 517 high-signal core AI slop words and phrases |
| `slop_words_2025.json` | `sam-paech/antislop-sampler` (MIT) | `https://raw.githubusercontent.com/sam-paech/antislop-sampler/main/slop_words_2025-04-07.json` | JSON list of `[word, score]` | Top 2,000 ranked overrepresented single words (2025 profile) |
| `slop_phrases_2025.json` | `sam-paech/antislop-sampler` (MIT) | `https://raw.githubusercontent.com/sam-paech/antislop-sampler/main/slop_phrases_2025-04-07.json` | JSON list of `[phrase, score]` | Top 2,500 ranked overrepresented multi-word phrases (2025 profile) |
| `slop_score_words.json` | `sam-paech/slop-score` | `https://raw.githubusercontent.com/sam-paech/slop-score/main/data/slop_list.json` | JSON list of `[word]` | 1,648 creative/prose slop words (EQ-Bench slop-score baseline) |
| `slop_score_bigrams.json` | `sam-paech/slop-score` | `https://raw.githubusercontent.com/sam-paech/slop-score/main/data/slop_list_bigrams.json` | JSON list of `[bigram]` | 200 stopword-stripped overrepresented bigrams |
| `slop_score_trigrams.json` | `sam-paech/slop-score` | `https://raw.githubusercontent.com/sam-paech/slop-score/main/data/slop_list_trigrams.json` | JSON list of `[trigram]` | 430 stopword-stripped overrepresented trigrams |

## Additional editorial resources

The locally authored discourse.json contains illustrative Urdu and Roman Urdu phrases. These are uncalibrated editorial prompts. The upstream updater preserves this file. The offline verification command compares nine local data files with checksums.json. A match verifies consistency with the snapshot only. The manifest is regenerated on an explicit update. Check source changes and run the full regression suite before adopting refreshed lists.
