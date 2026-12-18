#!/usr/bin/env python3
"""Download or refresh the open-source AI writing dictionaries into resources/."""

from __future__ import annotations

import argparse
import hashlib
import math
import json
import os
import shutil
import sys
import tempfile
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


def check_rows(filename, entries):
    width = 1 if filename.startswith("slop_score_") else 2
    for row in entries:
        if (not isinstance(row, list) or len(row) != width or
                not isinstance(row[0], str) or not row[0].strip()):
            raise ValueError(f"Invalid phrase in {filename}")
        if width == 2 and (type(row[1]) not in (int, float) or
                           not math.isfinite(row[1]) or row[1] < 0):
            raise ValueError(f"Invalid weight in {filename}")


def manifest(folder):
    files = [name for name, _ in SOURCES] + ["discourse.json"]
    return {name: hashlib.sha256((folder / name).read_bytes()).hexdigest()
            for name in files if (folder / name).is_file()}


def verify(folder):
    expected = json.loads((folder / "checksums.json").read_text(encoding="utf-8"))
    if len(expected) != len(SOURCES) + 1 or expected != manifest(folder):
        raise ValueError("Missing or altered dictionary files")


def download_all(target_dir: Path = RESOURCES_DIR) -> None:
    target_dir = target_dir.resolve()
    target_dir.parent.mkdir(parents=True, exist_ok=True)
    # Stage and validate the complete set before touching the installed data.
    with tempfile.TemporaryDirectory(dir=target_dir.parent, prefix=".dictionary-update-") as tmp:
        stage = Path(tmp) / "new"
        if target_dir.exists():
            shutil.copytree(target_dir, stage)
        else:
            stage.mkdir()
        for filename, url in SOURCES:
            req = urllib.request.Request(url, headers={"User-Agent": "ai-writing-detector-updater"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read(25_000_001)
            if len(raw) > 25_000_000:
                raise ValueError(f"{filename} exceeds download limit")
            if filename.endswith(".json"):
                parsed = json.loads(raw.decode("utf-8"))
                if not isinstance(parsed, list) or not parsed:
                    raise ValueError(f"{filename} is not a nonempty list")
                check_rows(filename, parsed)
                count = len(parsed)
            else:
                import csv
                import io
                rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
                if not rows or not {"word", "type"}.issubset(rows[0]):
                    raise ValueError(f"{filename} has an invalid CSV schema")
                if not any(r.get("type") == "style" and r.get("word") for r in rows):
                    raise ValueError("No style vocabulary found")
                count = len(rows)
            (stage / filename).write_bytes(raw)
            print(f"Staged {filename} ({len(raw):,} bytes, {count:,} entries)")
        # Validate the staged dictionaries using the scanner's real loader.
        from scan_ai_patterns import load_external_dictionaries
        loaded = load_external_dictionaries(stage)
        if not loaded.loaded or loaded.notes:
            raise ValueError("Staged dictionary set is incomplete or invalid")
        (stage / "checksums.json").write_text(json.dumps(manifest(stage), indent=2) + "\n", encoding="utf-8")
        verify(stage)
        backup = Path(tmp) / "previous"
        existed = target_dir.exists()
        if existed:
            os.replace(target_dir, backup)
        try:
            os.replace(stage, target_dir)
        except BaseException:
            if existed:
                os.replace(backup, target_dir)
            raise


if __name__ == "__main__":
    try:
        parser = argparse.ArgumentParser()
        parser.add_argument("--verify", action="store_true", help="Check bundled hashes offline")
        if parser.parse_args().verify:
            verify(RESOURCES_DIR)
            print("Verified nine dictionary resources")
        else:
            download_all()
    except Exception as exc:
        print(f"Error updating dictionaries: {exc}", file=sys.stderr)
        raise SystemExit(1)
