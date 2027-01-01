#!/usr/bin/env python3
"""
SIGNiFy — CLI entry point for Blender sign language rendering.

Run with Blender:
    blender --background --python models/run_render.py -- \\
        --input data.json --output output/sign.glb --language isl

    blender --background --python models/run_render.py -- \\
        --text "hello friend" --language bsl

Arguments after '--' are parsed by this script (Blender ignores them).

Input JSON format:
{
    "words": [
        {"word": "hello", "sentiment_score": 0.6, "sentiment_label": "positive"},
        {"word": "friend", "sentiment_score": 0.3, "sentiment_label": "neutral"}
    ],
    "language": "isl"
}
"""

from __future__ import annotations

import argparse
import json
import os
import sys


def main():
    # ── Parse CLI args after Blender's '--' separator ─────────
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []

    parser = argparse.ArgumentParser(
        description="SIGNiFy — Sign Language 3D Model Renderer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--input", "-i",
        help="Path to input JSON file with words and sentiment data",
    )
    parser.add_argument(
        "--text", "-t",
        help="Plain text to render (uses built-in sentiment analysis)",
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="Output file path (default: output/sign_output.glb)",
    )
    parser.add_argument(
        "--language", "-l",
        default="isl",
        choices=["isl", "bsl", "asl"],
        help="Primary sign language (default: isl)",
    )
    parser.add_argument(
        "--format", "-f",
        default="glb",
        choices=["glb", "gltf"],
        help="Output format (default: glb)",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=30,
        help="Frames per second (default: 30)",
    )
    parser.add_argument(
        "--sentiment-mode",
        default="lexicon",
        choices=["lexicon", "auto", "simple", "neutral"],
        help="Sentiment analysis mode for --text input (default: lexicon)",
    )
    parser.add_argument(
        "--list-signs",
        action="store_true",
        help="List all available signs for the specified language and exit",
    )

    args = parser.parse_args(argv)

    # ── Ensure models/ root is on sys.path ────────────────────
    models_dir = os.path.dirname(os.path.abspath(__file__))
    if models_dir not in sys.path:
        sys.path.insert(0, models_dir)

    # ── List signs mode ───────────────────────────────────────
    if args.list_signs:
        from signs import get_registry
        registry = get_registry()
        words = registry.get_all_words(args.language)
        print(f"\nAvailable {args.language.upper()} signs ({len(words)}):")
        print("-" * 40)
        for w in words:
            print(f"  {w}")
        print()
        return

    # ── Validate input ────────────────────────────────────────
    if not args.input and not args.text:
        parser.error("Either --input (JSON file) or --text is required")

    # ── Configure ─────────────────────────────────────────────
    from config.settings import update_config
    update_config({"render": {"fps": args.fps}})

    # ── Run pipeline ──────────────────────────────────────────
    from pipeline.render_pipeline import (
        render_from_json,
        render_from_text,
        render_sign_language,
    )

    if args.input:
        print(f"[SIGNiFy] Loading input from: {args.input}")
        result = render_from_json(
            args.input,
            output_path=args.output,
            language=args.language,
        )
    else:
        print(f"[SIGNiFy] Rendering text: '{args.text}'")
        result = render_from_text(
            args.text,
            output_path=args.output,
            language=args.language,
            sentiment_mode=args.sentiment_mode,
        )

    # ── Report ────────────────────────────────────────────────
    if args.output:
        from pathlib import Path
        Path(args.output).with_suffix(".metadata.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("\n" + "=" * 50)
    print("  SIGNiFy Render Complete")
    print("=" * 50)
    print(f"  Output:     {result['output_path']}")
    print(f"  Language:   {result['language'].upper()}")
    print(f"  Frames:     {result['frame_count']}")
    print(f"  Duration:   {result['duration_seconds']}s")
    print(f"  Signs used: {result['signs_found']}")
    if result["signs_missing"]:
        print(f"  Missing:    {', '.join(result['signs_missing'])}")
    print(f"  Render time: {result['render_time_seconds']}s")
    print("=" * 50)


if __name__ == "__main__":
    main()
