"""Compare a target with one to five local reference texts without exporting excerpts."""
import argparse
import hashlib
import json
import statistics
import sys
from pathlib import Path

import scan_ai_patterns as scan


def measure(path, args):
    text, mode, _, notes = scan.load_input(str(path), None, args.mode,
                                           args.ocr_language, args.max_ocr_pages)
    if mode == "code" or path.suffix.lower() in scan.CODE_EXTENSIONS:
        raise ValueError("Use prose samples for comparisons")
    if len(text) > scan.MAX_TEXT_CHARS or not any(c.isalpha() for c in text):
        raise ValueError("Missing readable text or input exceeds text limit")
    geo = scan.compute_geometry(text)
    _, hits = scan.analyze_prose(text, mode, 0, geo, scan.ExternalDictionaries(), args.language)
    metrics = {k: 0 for k in ("repetition", "sentence_overlap", "rhetoric", "discourse")}
    for hit in hits:
        if hit.category in metrics:
            metrics[hit.category] += hit.count
    if args.language == "en":
        del metrics["discourse"]
    if args.language in ("ur", "roman-ur"):
        del metrics["rhetoric"]
    fingerprint = hashlib.sha256(" ".join(text.split()).encode()).digest()
    return fingerprint, {"words": geo["word_count"], "sentences": geo["sentence_count"],
                         "mean_sentence_words": geo["mean_sentence_words"] if geo["sentence_count"] else None,
                         "counts": metrics, "extraction_notes": notes}


def compare(paths, args):
    samples, seen = [], set()
    for path in paths:
        key, sample = measure(path, args)
        if key in seen:
            raise ValueError("Duplicate extracted text. Provide independent samples.")
        seen.add(key)
        samples.append(sample)
    result = {"profile": args.language, "target": samples[0], "references": samples[1:],
              "interpretation": "Descriptive differences only. Check genre, topic, language, templates and extraction."}
    if any(s["words"] < 80 or s["sentences"] < 3 for s in samples):
        result["warning"] = "Short or poorly segmented sample. Compare passages manually. Rates omitted."
        return result
    rates = {}
    for key in samples[0]["counts"]:
        current, *refs = [1000 * s["counts"][key] / s["words"] for s in samples]
        median = statistics.median(refs)
        rates[key] = {"target": round(current, 2), "reference_median": round(median, 2),
                      "reference_range": [round(min(refs), 2), round(max(refs), 2)],
                      "difference": round(current - median, 2)}
    result["per_1000_words"] = rates
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("references", type=Path, nargs="+")
    parser.add_argument("--language", choices=("en", "ur", "roman-ur", "mixed"), default="en")
    parser.add_argument("--mode", choices=("prose", "academic", "creative"), default="prose")
    parser.add_argument("--ocr-language", default="eng")
    parser.add_argument("--max-ocr-pages", type=int, default=20)
    args = parser.parse_args()
    if len(args.references) > 5 or not 1 <= args.max_ocr_pages <= 200:
        parser.error("Provide 1–5 references and an OCR limit of 1–200")
    if not scan.re.fullmatch(r"[A-Za-z0-9_]+(?:\+[A-Za-z0-9_]+)*", args.ocr_language):
        parser.error("Invalid OCR language")
    try:
        print(json.dumps(compare([args.target, *args.references], args), indent=2, ensure_ascii=False))
    except Exception as exc:
        print(f"Comparison failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
