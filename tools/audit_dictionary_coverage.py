"""Probe the app's vocabulary and grammar plans and find reference candidates."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))

from pipeline.demo_plan import build_demo_plan
from pipeline.isl_grammar import build_isl_plan
from pipeline.reference_catalog import load_catalog


DEFAULT_TERMS = (
    "eat", "drink", "today", "tomorrow", "where", "school", "teacher",
    "doctor", "hospital", "cold", "gravity", "computer", "affidavit", "tractor",
)
SENTENCE_PROBES = (
    "You go home.", "You eat food.", "You drink water.",
    "Where do you go?", "Today you go home.",
)
DEFAULT_INDEX = ROOT / "data/sources/ai4bharat-index.json"
VARIANT_SUFFIX = re.compile(r"\s*\(sign \d+\)\s*$", re.IGNORECASE)


def normalized(value):
    return " ".join(value.casefold().split())


def reference_candidates(rows):
    """Index literal labels and explicit comma-separated synonyms for discovery."""
    by_term = defaultdict(dict)
    for row in rows:
        label = VARIANT_SUFFIX.sub("", row["Title"])
        for term in {normalized(label), *(normalized(part) for part in label.split(","))}:
            if term:
                key = (row["Source"], row["URL"], row["Title"])
                by_term[term][key] = {
                    "source": row["Source"], "title": row["Title"],
                    "domain": row["Domain"], "url": row["URL"],
                }
    return by_term


def audit(terms, rows, index_used):
    catalog = load_catalog()["entries"]
    candidates = reference_candidates(rows)
    term_report = []
    for term in dict.fromkeys(normalized(value) for value in terms):
        units = build_demo_plan(term, [{"text": term, "start": 0, "end": 1}])
        exact_unit = len(units) == 1 and units[0]["word"] == term
        references = sorted(
            candidates[term].values(),
            key=lambda row: (row["source"] != "ISLRTC", row["title"], row["url"]),
        )
        term_report.append({
            "term": term,
            "has_app_motion": exact_unit and not units[0]["unsupported"],
            "units": [{"word": unit["word"], "unsupported": unit["unsupported"]} for unit in units],
            "reference_candidates": references,
        })
    sentence_report = []
    for sentence in SENTENCE_PROBES:
        plan = build_isl_plan(sentence)
        sentence_report.append({
            "text": sentence, "can_render": plan["can_render"],
            "missing_motions": plan["missing_motions"],
            "issues": [issue["code"] for issue in plan["issues"]],
        })
    return {
        "catalog_motion_candidates": len({entry["word"] for entry in catalog}),
        "catalog_signer_review": dict(Counter(entry["animation"]["signer_review"] for entry in catalog)),
        "discovery_index_used": index_used,
        "indexed_video_rows_by_source": dict(Counter(row["Source"] for row in rows)),
        "terms": term_report,
        "sentences": sentence_report,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("terms", nargs="*", help="Terms to probe, including quoted phrases")
    parser.add_argument("--index", type=Path, help="Local AI4Bharat all_videos.json discovery index")
    args = parser.parse_args()
    index = args.index or DEFAULT_INDEX
    if args.index and not index.is_file():
        parser.error(f"Discovery index does not exist at {index}")
    index_used = index.is_file()
    rows = json.loads(index.read_text(encoding="utf-8")) if index_used else []
    terms = args.terms or DEFAULT_TERMS
    if any(not re.search(r"[^\W_]", term) for term in terms):
        parser.error("Each term must contain at least one letter or number")
    print(json.dumps(audit(terms, rows, index_used), ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
