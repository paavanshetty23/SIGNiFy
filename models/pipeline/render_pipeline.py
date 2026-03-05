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
    armature_obj.rotation_euler[2] = _m.pi  # 180° Z
    bpy.context.view_layer.update()
    print("[SIGNiFy] Character built successfully")

    # ── 3. Ensure sign registry is loaded ─────────────────────
    from signs import get_registry
    registry = get_registry()
    print(f"[SIGNiFy] Sign registry: {registry.stats()}")

    # ── 4. Check which words have signs ───────────────────────
    signs_found = 0
    signs_missing = []
    for item in words:
        word = item.get("word", item.get("text", ""))
        if registry.lookup(word, language, config.language.fallback_chain):
            signs_found += 1
        else:
            signs_missing.append(word)

    print(f"[SIGNiFy] Signs found: {signs_found}/{len(words)}")
    if signs_missing:
        print(f"[SIGNiFy] Missing signs: {signs_missing}")

    # ── 5. Animate ────────────────────────────────────────────
    print("[SIGNiFy] Animating...")
    from animation.animator import SignAnimator
    animator = SignAnimator(armature_obj, mesh_obj, config)
    final_frame = animator.animate_sequence(words, start_frame=1)
    print(f"[SIGNiFy] Animation complete: {final_frame} frames")

    # ── 6. Setup scene ────────────────────────────────────────
    print("[SIGNiFy] Setting up scene...")
    from export.scene_setup import setup_scene
    setup_scene(fps=config.render.fps, frame_end=final_frame)

    # ── 7. Export ─────────────────────────────────────────────
    print(f"[SIGNiFy] Exporting as {output_format.upper()}...")
    from export.gltf_exporter import export_glb, export_gltf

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
        "language": language,
        "render_time_seconds": round(t_elapsed, 2),
    }

    print(f"[SIGNiFy] Done! Render took {t_elapsed:.1f}s")
    print(f"[SIGNiFy] Output: {exported_path} ({duration_seconds:.1f}s animation)")

    return result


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
    lang = data.get("language", language)
    out = data.get("output_path", output_path)

    return render_sign_language(words, output_path=out, language=lang)


def render_from_text(
    text: str,
    output_path: Optional[str] = None,
    language: str = "isl",
    sentiment_mode: str = "simple",
) -> Dict:
    """
    Convenience: render from plain text using the built-in sentiment adapter.

    This splits the text into words, runs the simple sentiment analyzer,
    and renders the result.

    Args:
        text: Plain text to render as sign language.
        output_path: Output file path.
        language: Sign language code.
        sentiment_mode: "simple" or "neutral".
    """
    adapter = create_sentiment_adapter(sentiment_mode)
    result = adapter.analyze(text)

    words = [
        {
            "word": tok.word,
            "sentiment_score": tok.score,
            "sentiment_label": tok.label,
            "emphasis": tok.emphasis,
        }
        for tok in result.tokens
    ]

    return render_sign_language(words, output_path=output_path, language=language)
