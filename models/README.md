# SIGNiFy 3D Sign Language Rendering System

## Overview

This module renders sign language 3D animations from text + sentiment data using Blender Python scripts. It is the final stage of the SIGNiFy pipeline:

```
Video → Speech-to-Text → Sentiment Analysis → 3D Sign Language Rendering (this module)
```

The system takes words/tokens along with their sentiment scores and produces animated 3D sign language models (glTF/GLB) with facial expressions encoding the sentiment.

## Architecture

```
models/
├── config/                     # Configuration & sentiment interface
│   ├── settings.py             # Global settings (paths, output format, FPS, etc.)
│   └── sentiment_config.py     # Sentiment-to-expression mapping (pluggable)
│
├── character/                  # 3D character construction
│   ├── build_character.py      # Main script to build a rigged humanoid
│   ├── rig_definition.py       # Bone hierarchy & armature definitions
│   └── shape_keys.py           # Facial shape key definitions
│
├── signs/                      # Sign language data definitions
│   ├── sign_library.py         # Sign registry & lookup engine
│   ├── isl_signs.py            # Indian Sign Language signs
│   ├── bsl_signs.py            # British Sign Language signs
│   ├── asl_signs.py            # ASL fallback signs
│   └── hand_poses.py           # Reusable hand configurations
│
├── animation/                  # Animation engine
│   ├── animator.py             # Core keyframe animation engine
│   ├── facial_expressions.py   # Sentiment → facial expression mapping
│   └── transitions.py          # Smooth inter-sign transitions
│
├── export/                     # Export & rendering
│   ├── gltf_exporter.py        # glTF/GLB export pipeline
│   └── scene_setup.py          # Camera, lights, background
│
├── pipeline/                   # Orchestration
│   ├── render_pipeline.py      # Main pipeline: words+sentiment → glTF
│   └── sentiment_adapter.py    # Adapter interface for sentiment data
│
└── run_render.py               # CLI entry point (run via Blender)
```

## Supported Sign Languages

| Language | Priority | Status |
|----------|----------|--------|
| ISL (Indian Sign Language) | Primary | ~20 common signs |
| BSL (British Sign Language) | Primary | ~20 common signs |
| ASL (American Sign Language) | Fallback | ~20 common signs |

## Sentiment → Facial Expression Mapping

The system encodes sentiment in facial expressions via Blender shape keys:

| Sentiment | Facial Expression | Shape Keys Used |
|-----------|-------------------|-----------------|
| Very Positive (0.7–1.0) | Happy/Joyful | smile, brow_raise, eye_wide |
| Positive (0.3–0.7) | Pleased | smile_slight, brow_raise_slight |
| Neutral (-0.3–0.3) | Neutral | (base pose) |
| Negative (-0.7–-0.3) | Concerned/Sad | frown, brow_lower, mouth_down |
| Very Negative (-1.0–-0.7) | Distressed | frown_deep, brow_furrow, mouth_open |
| Question | Questioning | brow_raise, head_tilt |
| Emphasis | Emphatic | brow_raise, eye_wide, lean_forward |

## Usage

### Prerequisites
- Blender 3.6+ (with Python 3.10+)
- The Blender executable must be accessible

### Running from Command Line

```bash
# Render from plain text using built-in sentiment adapter
blender --background --python models/run_render.py -- \
    --text "hello thank you sorry" \
    --language isl \
    --output output/sign_animation.glb

# Render from a JSON input file
blender --background --python models/run_render.py -- \
    --input input_data.json \
    --output output/sign_animation.glb
```

### Windows PowerShell Example

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" --background --python models/run_render.py -- `
  --text "hello thank you sorry" `
  --language isl `
  --output output/sign_animation.glb
```

### Input JSON Format

```json
{
    "language": "isl",
    "tokens": [
        {"word": "hello", "sentiment": 0.8, "type": "greeting"},
        {"word": "how", "sentiment": 0.0, "type": "question"},
        {"word": "are", "sentiment": 0.0, "type": "auxiliary"},
        {"word": "you", "sentiment": 0.0, "type": "pronoun"}
    ],
    "sentence_sentiment": 0.6,
    "output_format": "glb"
}
```

### Programmatic Usage (inside Blender Python)

```python
from pipeline.render_pipeline import render_sign_language

result = render_sign_language(
    words=[
        {"word": "hello", "sentiment_score": 0.8},
        {"word": "thank you", "sentiment_score": 0.9},
    ],
    output_path="output/greeting.glb",
    language="isl",
)

print(result)
```

## Design Principles

1. **Pluggable Sentiment Interface**: The sentiment analyzer isn't built yet, so the `SentimentAdapter` uses a protocol/interface pattern. Any sentiment system that produces `{word, score, label}` data can be plugged in.

2. **Data-Driven Signs**: Signs are defined as data (bone rotations, hand positions, motion paths) in a registry. Adding new signs means adding data, not code.

3. **Language-Agnostic Core**: The animation engine doesn't know which sign language it's rendering. Language-specific data lives in separate modules (`isl_signs.py`, `bsl_signs.py`, etc.).

4. **Graceful Degradation**: Unknown words fall back to fingerspelling. Missing sign languages fall back to ASL.

5. **Sentiment as a Continuous Spectrum**: Rather than discrete emotion categories, sentiment is a float from -1.0 to 1.0, with additional categorical metadata. This maps smoothly to facial expression intensity.

## Integration with SIGNiFy Backend

The rendering module is designed to be called from the FastAPI backend as a subprocess:

```python
import subprocess
result = subprocess.run([
    "blender", "--background",
    "--python", "models/run_render.py",
    "--", "--input", input_json_path,
    "--output", output_glb_path
], capture_output=True)
```

The output `.glb` file can then be served to the frontend for display via three.js.

## Adding New Signs

See the sign definition format in `signs/sign_library.py`. Each sign is a sequence of `SignFrame` objects defining hand poses, positions, and motion over time.
