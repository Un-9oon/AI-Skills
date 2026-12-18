#!/usr/bin/env python3
"""Download or refresh the open-source AI writing dictionaries into resources/."""

from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path


RESOURCES_DIR = Path(__file__).resolve().parent.parent / "resources"

SOURCES: list[tuple[str, str]] = [
    (
        "kobak_excess_words.csv",
        "https://raw.githubusercontent.com/berenslab/llm-excess-vocab/main/results/excess_words.csv",
    ),
    (
        "antislop_full.json",
        "https://raw.githubusercontent.com/sam-paech/antislop-sampler/main/slop_phrase_prob_adjustments_full_list.json",
    ),
    (
        "antislop_core.json",
        "https://raw.githubusercontent.com/sam-paech/antislop-sampler/main/slop_phrase_prob_adjustments.json",
    ),
    (
        "slop_words_2025.json",
        "https://raw.githubusercontent.com/sam-paech/antislop-sampler/main/slop_words_2025-04-07.json",
    ),
    (
        "slop_phrases_2025.json",
        "https://raw.githubusercontent.com/sam-paech/antislop-sampler/main/slop_phrases_2025-04-07.json",
    ),
    (
        "slop_score_words.json",
        "https://raw.githubusercontent.com/sam-paech/slop-score/main/data/slop_list.json",
    ),
    (
        "slop_score_bigrams.json",
        "https://raw.githubusercontent.com/sam-paech/slop-score/main/data/slop_list_bigrams.json",
    ),
    (
        "slop_score_trigrams.json",
        "https://raw.githubusercontent.com/sam-paech/slop-score/main/data/slop_list_trigrams.json",
    ),
]


def download_all(target_dir: Path = RESOURCES_DIR) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    for filename, url in SOURCES:
        dest = target_dir / filename
        req = urllib.request.Request(url, headers={"User-Agent": "ai-writing-detector-updater"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
        if filename.endswith(".json"):
            parsed = json.loads(raw.decode("utf-8"))
            count = len(parsed)
        else:
            count = max(0, len(raw.decode("utf-8").splitlines()) - 1)
        dest.write_bytes(raw)
        print(f"Downloaded {filename} ({len(raw):,} bytes, {count:,} entries)")


if __name__ == "__main__":
    try:
        download_all()
    except Exception as exc:
        print(f"Error updating dictionaries: {exc}", file=sys.stderr)
        raise SystemExit(1)
