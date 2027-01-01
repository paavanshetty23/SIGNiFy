"""
Render pipeline — orchestrates the full sign language rendering workflow.

Ties together:
1. Character building (character/)
2. Sign lookup (signs/)
3. Sentiment-driven animation (animation/)
4. Scene setup and glTF export (export/)

This is the main programmatic API.  For CLI usage, see run_render.py.

Usage (inside Blender):
    from pipeline.render_pipeline import render_sign_language
    result = render_sign_language(
        words=[
            {"word": "hello", "sentiment_score": 0.6},
            {"word": "friend", "sentiment_score": 0.3},
        ],
        output_path="output/greeting.glb",
        language="isl",
    )
"""

from __future__ import annotations

import json
import os
import sys
import time
from typing import Dict, List, Optional

try:
    import bpy
except ImportError:
    bpy = None

# Ensure models/ root is on sys.path
_models_root = __file__.rsplit("/", 2)[0] if "/" in __file__ else "."
if _models_root not in sys.path:
    sys.path.insert(0, _models_root)

from config.settings import AppConfig, get_config, update_config
from config.sentiment_config import score_to_label
from pipeline.sentiment_adapter import (
    SentimentResult,
    SentimentToken,
    create_sentiment_adapter,
    tokens_from_dict_list,
)


STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "to", "of", "in", "on",
    "for", "at", "by", "with", "from", "as", "is", "am", "are", "was",
    "were", "be", "been", "being",
}

NON_SIGN_POS_TAGS = {"DET", "AUX", "PART", "PUNCT", "CCONJ", "SCONJ"}

LEMMA_OVERRIDES = {
    "made": "make",
    "making": "make",
    "makes": "make",
    "statements": "statement",
    "countries": "country",
}

PHRASE_REWRITES = {
    "united states": "usa",
}


def _simple_lemma(token: str) -> str:
    """Best-effort lemmatization without external dependencies."""
    w = token.lower().strip()
    if not w:
        return ""

    if w in LEMMA_OVERRIDES:
        return LEMMA_OVERRIDES[w]

    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith("ing"):
        return w[:-3]
    if len(w) > 3 and w.endswith("ed"):
        return w[:-2]
    if len(w) > 3 and w.endswith("es"):
        return w[:-2]
    if len(w) > 3 and w.endswith("s"):
        return w[:-1]
    return w


def _normalize_tokens_for_render(words: List[Dict]) -> List[Dict]:
    """Normalize render tokens and filter non-sign filler tokens."""
    normalized: List[Dict] = []

    for item in words:
        raw_word = str(item.get("word", item.get("text", ""))).strip()
        if not raw_word:
            continue

        phrase = " ".join(raw_word.lower().split())
        if phrase in PHRASE_REWRITES:
            phrase = PHRASE_REWRITES[phrase]

        token = phrase
        lemma = _simple_lemma(token)
        pos_tag = str(item.get("pos_tag", "")).upper()
        is_stopword = (
            token in STOPWORDS and " " not in token
        ) or pos_tag in NON_SIGN_POS_TAGS

        if is_stopword and item.get("entity_type") not in {"PERSON", "ORG", "GPE"}:
            continue

        out = dict(item)
        out["word"] = token
        out["lemma"] = lemma
        out["original_word"] = raw_word
        out["normalized_word"] = token
        out["is_stopword"] = is_stopword
        normalized.append(out)

    return normalized


def _ensure_bpy():
    if bpy is None:
        raise RuntimeError(
            "render_pipeline must be run inside Blender.\n"
            "Usage: blender --background --python models/run_render.py -- [args]"
        )


def render_sign_language(
    words: List[Dict],
    output_path: Optional[str] = None,
    language: str = "isl",
    output_format: str = "glb",
    config_overrides: Optional[Dict] = None,
) -> Dict:
    """
    Main entry point: render a sequence of words into a sign language GLB.

    Args:
        words: List of dicts, each with at minimum a "word" key.
               Optional keys: "sentiment_score", "sentiment_label",
               "emphasis", "pos_tag".
        output_path: Where to save the output file.
        language: Primary sign language ("isl", "bsl", "asl").
        output_format: "glb" or "gltf".
        config_overrides: Optional dict to override config settings.

    Returns:
        Dict with keys:
            - output_path: Path to the exported file
            - frame_count: Total frames in the animation
            - duration_seconds: Animation duration in seconds
            - signs_found: Number of words that had sign definitions
            - signs_missing: List of words without sign definitions
            - language: Language used
    """
    _ensure_bpy()

    t_start = time.time()

    # ── 1. Configure ──────────────────────────────────────────
    config = get_config()
    if config_overrides:
        update_config(config_overrides)
        config = get_config()

    config.language.primary = language

    if output_path is None:
        os.makedirs(config.render.output_dir, exist_ok=True)
        ext = "glb" if output_format == "glb" else "gltf"
        output_path = os.path.join(config.render.output_dir, f"sign_output.{ext}")

    print(f"[SIGNiFy] Starting render pipeline")
    print(f"[SIGNiFy] Language: {language} | Words: {len(words)} | Output: {output_path}")

    # ── 2. Build character ────────────────────────────────────
    print("[SIGNiFy] Building character...")
    from character.build_character import build_character
    char_result = build_character()
    armature_obj = char_result["armature"]
    mesh_obj = char_result["body"]

    # Rotate the entire character 180° around Z so the face (at -Y in
    # Blender) flips to +Y.  The glTF exporter converts Blender +Y to
    # glTF +Z, which is the default "toward the viewer" in most GLB
    # viewers like model-viewer, three.js, and the VS Code 3D preview.
    import math as _m
    armature_obj.rotation_euler[2] = _m.pi  # 180° Z — front-facing
    bpy.context.view_layer.update()
    print("[SIGNiFy] Character built successfully")

    # ── 3. Ensure sign registry is loaded ─────────────────────
    from signs import get_registry
    registry = get_registry()
    if config.language.demo_mode:
        from signs.reference_signs import register_reference_candidates
        register_reference_candidates(registry)
        # Opt-in: SIGNIFY_MOTION_SOURCE=auto|authored loads signs from motion files.
        from signs.motion_files import register_motion_files, requested_source
        motion_source = requested_source()
        file_words = set(register_motion_files(registry, motion_source)) if motion_source else set()
    print(f"[SIGNiFy] Sign registry: {registry.stats()}")

    # ── 4. Normalize words and check which have signs ─────────
    normalized_words = [dict(w) for w in words] if config.language.demo_mode else _normalize_tokens_for_render(words)

    signs_found = 0
    signs_missing = []
    review_items: List[Dict] = []
    animation_words: List[Dict] = []

    for item in normalized_words:
        word = item.get("word", item.get("text", ""))
        if config.language.demo_mode:
            sign = registry.lookup(word, "isl") if not item.get("unsupported") else None
            item["unsupported"] = not bool(sign and sign.frames and sign.word == word)
            if item["unsupported"]:
                signs_missing.append(word)
                review_items.append({"token": word, "reason": "Outside demo vocabulary or motion unavailable"})
            else:
                signs_found += 1
            animation_words.append(item)
            continue
        lemma = item.get("lemma", "")
        resolution = registry.resolve_candidates(
            [word, lemma],
            language,
            [],
        )
        sign_def = resolution.sign

        if sign_def and sign_def.frames:
            item["resolved_word"] = resolution.matched_word
            item["resolved_language"] = resolution.matched_language
            signs_found += 1
            animation_words.append(item)
            continue

        # Phrase-aware fallback: if phrase has no direct sign, split it into words.
        if " " in word:
            parts = [p for p in word.split() if p]
            for part in parts:
                sub_item = dict(item)
                sub_item["word"] = part
                sub_item["lemma"] = _simple_lemma(part)

                sub_resolution = registry.resolve_candidates(
                    [sub_item["word"], sub_item["lemma"]],
                    language,
                    [],
                )

                if sub_resolution.sign and sub_resolution.sign.frames:
                    sub_item["resolved_word"] = sub_resolution.matched_word
                    sub_item["resolved_language"] = sub_resolution.matched_language
                    signs_found += 1
                else:
                    signs_missing.append(part)
                    review_items.append({
                        "token": part,
                        "lemma": sub_item["lemma"],
                        "language": language,
                        "status": sub_resolution.status,
                        "reason": sub_resolution.reason,
                        "candidates": sub_resolution.candidates,
                    })

                animation_words.append(sub_item)
            continue

        signs_missing.append(word)
        review_items.append({
            "token": word,
            "lemma": lemma,
            "language": language,
            "status": resolution.status,
            "reason": resolution.reason,
            "candidates": resolution.candidates,
        })
        animation_words.append(item)

    print(f"[SIGNiFy] Signs found: {signs_found}/{len(animation_words)}")
    if signs_missing:
        print(f"[SIGNiFy] Missing signs: {signs_missing}")

    # ── 5. Animate ────────────────────────────────────────────
    print("[SIGNiFy] Animating...")
    from animation.animator import SignAnimator
    animator = SignAnimator(armature_obj, mesh_obj, config)
    final_frame = animator.animate_sequence(animation_words, start_frame=1)
    print(f"[SIGNiFy] Animation complete: {final_frame} frames")

    # ── 6. Setup scene ────────────────────────────────────────
    print("[SIGNiFy] Setting up scene...")
    from export.scene_setup import setup_scene
    setup_scene(fps=config.render.fps, frame_end=final_frame)

    # ── 7. Export ─────────────────────────────────────────────
    print(f"[SIGNiFy] Exporting as {output_format.upper()}...")
    from export.gltf_exporter import export_glb, export_gltf
    from export.motion_profile import export_motion_profile
    motion_profile = export_motion_profile(armature_obj, mesh_obj, output_path, final_frame, config.render.fps)

    if output_format == "gltf":
        exported_path = export_gltf(output_path)
    else:
        exported_path = export_glb(output_path)

    t_elapsed = time.time() - t_start
    duration_seconds = final_frame / config.render.fps

    result = {
        "output_path": exported_path,
        "frame_count": final_frame,
        "duration_seconds": round(duration_seconds, 2),
        "signs_found": signs_found,
        "signs_missing": signs_missing,
        "review_items": review_items,
        "unresolved_count": len(review_items),
        "language": language,
        "render_time_seconds": round(t_elapsed, 2),
        "timeline": [dict(entry, source_start=word.get("source_start"), source_end=word.get("source_end"), unsupported=word.get("unsupported", False)) for entry, word in zip(animator.timeline, animation_words)],
        "fps": config.render.fps,
        "timing": "estimated_within_segments",
        "signer_review": "required",
        "avatar_style": mesh_obj.get("avatar_style", "legacy"),
        "max_wrist_placement_error_m": animator.max_wrist_error,
        "references": [],
        "motion_profile": motion_profile,
    }
    if config.language.demo_mode:
        _even_pace(result["timeline"])
        for entry in result["timeline"]:
            if entry["word"] in file_words:
                entry["motion_source"] = motion_source
        from pipeline.reference_catalog import load_catalog
        used_words = {item["word"] for item in animation_words if not item.get("unsupported")}
        result["references"] = [entry for entry in load_catalog()["entries"] if entry["word"] in used_words]

    print(f"[SIGNiFy] Done! Render took {t_elapsed:.1f}s")
    print(f"[SIGNiFy] Output: {exported_path} ({duration_seconds:.1f}s animation)")

    return result


def _even_pace(timeline):
    """Play each flowing clause at one speed beside a video.

    Words were given equal shares of the speech. Long and short signs then ran at
    different speeds, which showed as a jerk at every word.
    """
    index = 0
    while index < len(timeline):
        stop = index
        while (stop + 1 < len(timeline) and timeline[stop + 1].get('flow') and timeline[index].get('flow')
               and timeline[stop + 1].get('grammar_clause_id') == timeline[index].get('grammar_clause_id')):
            stop += 1
        group = timeline[index:stop + 1]
        begin, finish = group[0].get('source_start'), group[-1].get('source_end')
        first, last = group[0]['start_frame'], group[-1]['end_frame']
        if len(group) > 1 and begin is not None and finish is not None and last > first:
            for entry in group:
                entry['source_start'] = begin + (finish - begin) * (entry['start_frame'] - first) / (last - first)
                entry['source_end'] = begin + (finish - begin) * (entry['end_frame'] - first) / (last - first)
        index = stop + 1


def render_from_json(
    json_path: str,
    output_path: Optional[str] = None,
    language: str = "isl",
) -> Dict:
    """
    Load words+sentiment from a JSON file and render.

    Expected JSON format:
    {
        "words": [
            {"word": "hello", "sentiment_score": 0.6},
            {"word": "friend", "sentiment_score": 0.3}
        ],
        "language": "isl"    // optional override
    }
    """
    with open(json_path, "r") as f:
        data = json.load(f)

    words = data.get("words", data.get("tokens", []))
    if data.get('grammar_plan') and not data['grammar_plan'].get('can_render'):
        raise ValueError('Sentence plan requires resources or review; rendering was withheld.')
    if data.get("demo_isl"):
        update_config({"language": {"demo_mode": True, "enable_fingerspelling": False, "enable_approximate_fallbacks": False}})
    lang = data.get("language", language)
    out = data.get("output_path", output_path)

    result = render_sign_language(words, output_path=out, language=lang)
    if data.get('grammar_plan'):
        result['grammar_plan'] = data['grammar_plan']
        if data['grammar_plan']['mode'] == 'grammar':
            result['timing'] = 'clause_aligned_reordered_estimate'
    if data.get('reference_plan'):
        result['reference_plan'] = data['reference_plan']
        result['preview_scope'] = data.get('preview_scope', 'reference_preview')
        result['timing'] = {'sentence_preview': 'clause_aligned_reordered_estimate',
                            'component_preview': 'component_aligned_reordered_estimate',
                            'reference_preview': 'signing_space_reference_preview'}[result['preview_scope']]
    return result


def render_from_text(
    text: str,
    output_path: Optional[str] = None,
    language: str = "isl",
    sentiment_mode: str = "lexicon",
) -> Dict:
    """
    Convenience: render from plain text using the built-in sentiment adapter.

    This splits the text into words, runs sentiment analysis, and renders
    the result. The default backend ("lexicon") provides production-quality
    analysis with negation handling, intensifiers, and phrase matching.

    Args:
        text: Plain text to render as sign language.
        output_path: Output file path.
        language: Sign language code.
        sentiment_mode: Analyzer backend — "lexicon" (default), "auto",
                        "simple", or "neutral".
    """
    adapter = create_sentiment_adapter(sentiment_mode)
    result = adapter.analyze(text)

    words = []
    for tok in result.tokens:
        # Multiword phrase tokens (e.g., "nice to meet you") need to be
        # split back into individual words for sign lookup, while each
        # word inherits the phrase's sentiment data for facial expressions.
        sub_words = tok.word.split()
        for sw in sub_words:
            words.append({
                "word": sw,
                "sentiment_score": tok.score,
                "sentiment_label": tok.label,
                "emphasis": tok.emphasis,
                "confidence": tok.confidence,
                "is_negated": tok.is_negated,
                "entity_type": tok.entity_type,
            })

    return render_sign_language(words, output_path=output_path, language=language)
