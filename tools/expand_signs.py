"""
CLI: expand_signs

Runs the expansion manager to register primitives, placeholders, and
composed approximations, and emits a metrics report under
`models/signs/EXPANSION_REPORT.md`.

Usage:
    python tools/expand_signs.py

This script is safe: it only registers placeholders and "approximation"
entries (audit-marked). It does not mark anything as verified.
"""
import sys
import os
from pprint import pformat

# Ensure project root is on sys.path
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from models.signs.sign_library import get_registry
from models.signs.expansion_manager import (
    extract_reusable_primitives,
    register_primitives_as_signs,
    create_unverified_placeholders,
    compose_approximation,
    compute_expansion_metrics,
)


# High-frequency news vocabulary (placeholders only; requires verification)
HIGH_FREQ_NEWS_WORDS = [
    # politics
    "election", "vote", "president", "prime minister", "parliament",
    "government", "policy", "campaign", "candidate", "referendum",
    # economy
    "budget", "inflation", "interest rate", "economy", "market",
    "stock", "trade", "bank", "currency", "tax",
    # health
    "vaccine", "hospital", "pandemic", "covid", "doctor",
    "nurse", "healthcare", "death", "infection", "test",
    # safety & emergencies
    "fire", "flood", "storm", "earthquake", "emergency",
    "warning", "evacuation", "rescue", "accident", "police",
    # society
    "protest", "strike", "union", "worker", "unemployment",
    "education", "school", "university", "student", "teacher",
    # migration
    "refugee", "migrant", "border", "asylum", "immigration",
    # tech
    "internet", "data", "cyberattack", "ai", "technology",
    # crime & law
    "court", "judge", "law", "bill", "arrest", "crime",
    # misc
    "climate", "environment", "energy", "transport", "hospitality",
]


def main():
    registry = get_registry()

    # 1) Extract primitives summary
    primitives = extract_reusable_primitives(registry)

    # 2) Register common primitives per language
    langs = registry.get_all_languages() or ["isl", "bsl", "asl"]
    created_prims = register_primitives_as_signs(registry, languages=langs)

    # 3) Create placeholders for high-frequency words per language
    placeholders_created = {}
    for lang in langs:
        created = create_unverified_placeholders(HIGH_FREQ_NEWS_WORDS, language=lang, registry=registry)
        placeholders_created[lang] = created

    # 4) Compose approximations for a subset (only if primitives exist)
    composed = {}
    for lang in langs:
        composed[lang] = []
        for word in HIGH_FREQ_NEWS_WORDS:
            ok, reason = compose_approximation(word, language=lang, registry=registry)
            if ok:
                composed[lang].append(word)

    # 5) Metrics
    metrics = {}
    for lang in langs:
        metrics[lang] = compute_expansion_metrics(HIGH_FREQ_NEWS_WORDS, language=lang, registry=registry)

    total_attempts = sum(metrics[lang].get("attempted_count", len(HIGH_FREQ_NEWS_WORDS)) for lang in langs)
    total_covered = sum(metrics[lang].get("resolved_or_approx_count", 0) for lang in langs)
    overall_fallback_coverage = (total_covered / max(1, total_attempts)) * 100.0
    overall_canonical = sum(metrics[lang]["canonical_count"] for lang in langs)
    overall_aliases = sum(metrics[lang]["alias_count"] for lang in langs)
    overall_reusable = sum(metrics[lang]["reusable_motion_count"] for lang in langs)
    overall_approximations = sum(metrics[lang].get("approximation_count", 0) for lang in langs)

    # 6) Write report
    report_lines = []
    report_lines.append("# Expansion Report\n")
    report_lines.append("## Primitives summary\n")
    report_lines.append(pformat(primitives))
    report_lines.append("\n## Created primitives (count)\n")
    report_lines.append(str(len(created_prims)))
    report_lines.append("\n## Placeholders created per language\n")
    for lang, items in placeholders_created.items():
        report_lines.append(f"- {lang}: {len(items)} placeholders")
    report_lines.append("\n## Composed approximations per language\n")
    for lang, items in composed.items():
        report_lines.append(f"- {lang}: {len(items)} composed approximations")
    report_lines.append("\n## Metrics per language\n")
    for lang, m in metrics.items():
        report_lines.append(f"- {lang}: {pformat(m)}")

    report_lines.append("\n## Overall summary\n")
    report_lines.append(pformat({
        "canonical_count": overall_canonical,
        "alias_count": overall_aliases,
        "approximation_count": overall_approximations,
        "reusable_motion_count": overall_reusable,
        "fallback_coverage_percentage": round(overall_fallback_coverage, 2),
    }))

    out_path = os.path.join(os.path.dirname(__file__), "..", "models", "signs", "EXPANSION_REPORT.md")
    out_path = os.path.normpath(out_path)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))

    # Print summary to stdout
    print("Expansion completed. Report written to:", out_path)
    for lang in metrics:
        print(f"{lang}: {metrics[lang]}")
    print(
        "overall:",
        {
            "canonical_count": overall_canonical,
            "alias_count": overall_aliases,
            "approximation_count": overall_approximations,
            "reusable_motion_count": overall_reusable,
            "fallback_coverage_percentage": round(overall_fallback_coverage, 2),
        },
    )


if __name__ == "__main__":
    main()
