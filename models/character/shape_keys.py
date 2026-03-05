"""
Shape key definitions for facial expressions.

Shape keys (aka blend shapes / morph targets) deform the face mesh to
create expressions. Each shape key is defined by vertex offsets from
the base (neutral) mesh.

These are used by the sentiment system to encode emotion in the signer's
face during sign language animation.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

# Note: Vertex offsets are relative to the base face mesh.
# The actual vertex indices depend on the mesh topology, so we define
# shape keys as named displacement vectors in semantic "zones" of the face.
# The build_character.py script maps these to actual vertices.


@dataclass
class ShapeKeyDef:
    """Definition for a facial shape key."""

    name: str
    description: str

    # Zones affected and their displacement direction/magnitude
    # zone_name → (dx, dy, dz) maximum displacement at full activation
    zone_displacements: Dict[str, Tuple[float, float, float]] = field(
        default_factory=dict
    )

    # Value range
    min_value: float = 0.0
    max_value: float = 1.0
    default_value: float = 0.0


# ──────────────────────────────────────────────────────────────
# Face mesh zones (named vertex groups on the face)
# These are populated during mesh creation in build_character.py
# ──────────────────────────────────────────────────────────────

FACE_ZONES = [
    "brow_inner_L",
    "brow_inner_R",
    "brow_mid_L",
    "brow_mid_R",
    "brow_outer_L",
    "brow_outer_R",
    "eyelid_upper_L",
    "eyelid_upper_R",
    "eyelid_lower_L",
    "eyelid_lower_R",
    "cheek_L",
    "cheek_R",
    "nose_tip",
    "mouth_upper",
    "mouth_lower",
    "mouth_corner_L",
    "mouth_corner_R",
    "chin",
    "jaw",
]


# ──────────────────────────────────────────────────────────────
# Shape Key Definitions
# ──────────────────────────────────────────────────────────────

SHAPE_KEY_DEFS: List[ShapeKeyDef] = [
    # — Smile / Mouth —
    ShapeKeyDef(
        name="smile",
        description="Corners of mouth pulled up and back",
        zone_displacements={
            "mouth_corner_L": (0.005, -0.002, 0.01),
            "mouth_corner_R": (-0.005, -0.002, 0.01),
            "cheek_L": (0.003, -0.002, 0.008),
            "cheek_R": (-0.003, -0.002, 0.008),
        },
    ),

    ShapeKeyDef(
        name="frown",
        description="Corners of mouth pulled down",
        zone_displacements={
            "mouth_corner_L": (0.002, 0, -0.01),
            "mouth_corner_R": (-0.002, 0, -0.01),
        },
    ),

    ShapeKeyDef(
        name="mouth_open",
        description="Jaw drops, mouth opens",
        zone_displacements={
            "mouth_lower": (0, 0, -0.015),
            "jaw": (0, 0, -0.02),
            "chin": (0, 0, -0.01),
        },
    ),

    ShapeKeyDef(
        name="mouth_down",
        description="Mouth pulled down (sadness)",
        zone_displacements={
            "mouth_upper": (0, 0, -0.003),
            "mouth_lower": (0, 0, -0.008),
            "mouth_corner_L": (0, 0, -0.006),
            "mouth_corner_R": (0, 0, -0.006),
        },
    ),

    # — Brows —
    ShapeKeyDef(
        name="brow_raise",
        description="Eyebrows raised (surprise, question)",
        zone_displacements={
            "brow_inner_L": (0, 0, 0.012),
            "brow_inner_R": (0, 0, 0.012),
            "brow_mid_L": (0, 0, 0.015),
            "brow_mid_R": (0, 0, 0.015),
            "brow_outer_L": (0, 0, 0.010),
            "brow_outer_R": (0, 0, 0.010),
        },
    ),

    ShapeKeyDef(
        name="brow_lower",
        description="Eyebrows lowered (anger, concentration)",
        zone_displacements={
            "brow_inner_L": (0.002, 0, -0.008),
            "brow_inner_R": (-0.002, 0, -0.008),
            "brow_mid_L": (0, 0, -0.006),
            "brow_mid_R": (0, 0, -0.006),
        },
    ),

    ShapeKeyDef(
        name="brow_furrow",
        description="Eyebrows furrowed together (deep concern/anger)",
        zone_displacements={
            "brow_inner_L": (0.005, 0, -0.010),
            "brow_inner_R": (-0.005, 0, -0.010),
            "brow_mid_L": (0.002, 0, -0.005),
            "brow_mid_R": (-0.002, 0, -0.005),
        },
    ),

    # — Eyes —
    ShapeKeyDef(
        name="eye_wide",
        description="Eyes opened wide",
        zone_displacements={
            "eyelid_upper_L": (0, 0, 0.006),
            "eyelid_upper_R": (0, 0, 0.006),
            "eyelid_lower_L": (0, 0, -0.003),
            "eyelid_lower_R": (0, 0, -0.003),
        },
    ),

    ShapeKeyDef(
        name="eye_squint",
        description="Eyes narrowed/squinted",
        zone_displacements={
            "eyelid_upper_L": (0, 0, -0.004),
            "eyelid_upper_R": (0, 0, -0.004),
            "eyelid_lower_L": (0, 0, 0.003),
            "eyelid_lower_R": (0, 0, 0.003),
        },
    ),

    ShapeKeyDef(
        name="blink",
        description="Full blink (both eyes closed)",
        zone_displacements={
            "eyelid_upper_L": (0, 0, -0.008),
            "eyelid_upper_R": (0, 0, -0.008),
            "eyelid_lower_L": (0, 0, 0.004),
            "eyelid_lower_R": (0, 0, 0.004),
        },
    ),

    # — Cheeks —
    ShapeKeyDef(
        name="cheek_raise",
        description="Cheeks raised (genuine smile)",
        zone_displacements={
            "cheek_L": (0.003, -0.003, 0.010),
            "cheek_R": (-0.003, -0.003, 0.010),
            "eyelid_lower_L": (0, 0, 0.002),
            "eyelid_lower_R": (0, 0, 0.002),
        },
    ),
]

# Quick lookup by name
SHAPE_KEY_MAP: Dict[str, ShapeKeyDef] = {sk.name: sk for sk in SHAPE_KEY_DEFS}

# All shape key names
ALL_SHAPE_KEY_NAMES: List[str] = [sk.name for sk in SHAPE_KEY_DEFS]
