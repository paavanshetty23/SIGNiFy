"""
Sentiment configuration and mapping definitions.

This module defines how sentiment analysis results map to visual parameters
(facial expressions, animation tempo, emphasis). Designed to be flexible
so the sentiment analyzer (not yet built) can be swapped in easily.

The sentiment system uses TWO representations:
1. Continuous score: float in [-1.0, 1.0] for smooth interpolation
2. Categorical label: string for discrete expression selection

Both can be provided; if only score is given, the label is inferred.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class FacialExpressionMapping:
    """Maps a sentiment state to specific shape key values on the face mesh."""

    # Shape key name → target value (0.0 to 1.0)
    shape_keys: Dict[str, float] = field(default_factory=dict)

    # Head orientation adjustments (in radians)
    head_tilt_x: float = 0.0   # Nod (positive = down)
    head_tilt_y: float = 0.0   # Turn (positive = left)
    head_tilt_z: float = 0.0   # Tilt (positive = right ear to shoulder)

    # Blink rate modifier (1.0 = normal)
    blink_rate: float = 1.0

    # How quickly to transition to this expression (in frames)
    transition_speed: int = 6


# ──────────────────────────────────────────────────────────────
# Default sentiment → expression mappings
# ──────────────────────────────────────────────────────────────

EXPRESSION_MAPPINGS: Dict[str, FacialExpressionMapping] = {
    "eat_open": FacialExpressionMapping(shape_keys={"mouth_open": .44}),
    "very_positive": FacialExpressionMapping(
        shape_keys={
            "smile": 0.9,
            "brow_raise": 0.6,
            "eye_wide": 0.3,
            "cheek_raise": 0.5,
        },
        blink_rate=0.8,
        transition_speed=4,
    ),

    "positive": FacialExpressionMapping(
        shape_keys={
            "smile": 0.5,
            "brow_raise": 0.3,
            "cheek_raise": 0.2,
        },
        blink_rate=0.9,
        transition_speed=5,
    ),

    "neutral": FacialExpressionMapping(
        shape_keys={},       # All shape keys at 0.0 = base mesh
        blink_rate=1.0,
        transition_speed=6,
    ),

    "negative": FacialExpressionMapping(
        shape_keys={
            "frown": 0.5,
            "brow_lower": 0.4,
            "mouth_down": 0.3,
        },
        blink_rate=1.2,
        transition_speed=7,
    ),

    "very_negative": FacialExpressionMapping(
        shape_keys={
            "frown": 0.8,
            "brow_furrow": 0.7,
            "mouth_open": 0.2,
            "eye_squint": 0.3,
        },
        blink_rate=1.4,
        transition_speed=8,
    ),

    "question": FacialExpressionMapping(
        shape_keys={
            "brow_raise": 0.8,
            "eye_wide": 0.4,
        },
        head_tilt_x=-0.1,    # Slight head forward
        head_tilt_z=0.15,    # Slight head tilt
        blink_rate=0.7,
        transition_speed=5,
    ),

    "emphasis": FacialExpressionMapping(
        shape_keys={
            "brow_raise": 0.7,
            "eye_wide": 0.5,
            "mouth_open": 0.2,
        },
        head_tilt_x=0.1,     # Slight lean forward
        blink_rate=0.6,
        transition_speed=3,
    ),

    "surprise": FacialExpressionMapping(
        shape_keys={
            "brow_raise": 0.9,
            "eye_wide": 0.8,
            "mouth_open": 0.6,
        },
        blink_rate=0.3,
        transition_speed=2,
    ),

    "concerned": FacialExpressionMapping(
        shape_keys={
            "brow_furrow": 0.4,
            "brow_raise": 0.2,
            "mouth_down": 0.15,
            "eye_squint": 0.1,
        },
        head_tilt_z=0.08,
        blink_rate=1.1,
        transition_speed=6,
    ),

    "anger": FacialExpressionMapping(
        shape_keys={
            "brow_furrow": 0.8,
            "brow_lower": 0.7,
            "eye_squint": 0.5,
            "mouth_down": 0.3,
            "frown": 0.6,
        },
        head_tilt_x=0.05,
        blink_rate=1.5,
        transition_speed=3,
    ),

    "urgent": FacialExpressionMapping(
        shape_keys={
            "brow_raise": 0.45,
            "brow_lower": 0.25,
            "eye_wide": 0.45,
            "mouth_open": 0.15,
        },
        head_tilt_x=0.08,
        head_tilt_y=0.02,
        blink_rate=0.75,
        transition_speed=3,
    ),

    "serious": FacialExpressionMapping(
        shape_keys={
            "brow_lower": 0.45,
            "brow_furrow": 0.25,
            "eye_squint": 0.15,
            "mouth_down": 0.18,
        },
        head_tilt_x=0.04,
        blink_rate=1.05,
        transition_speed=5,
    ),
}


def score_to_label(score: float) -> str:
    """
    Convert a continuous sentiment score to a categorical label.

    Args:
        score: Float in [-1.0, 1.0]

    Returns:
        One of: "very_positive", "positive", "neutral", "negative", "very_negative"
    """
    if score >= 0.7:
        return "very_positive"
    elif score >= 0.3:
        return "positive"
    elif score > -0.3:
        return "neutral"
    elif score > -0.7:
        return "negative"
    else:
        return "very_negative"


def get_expression(
    score: Optional[float] = None,
    label: Optional[str] = None
) -> FacialExpressionMapping:
    """
    Get facial expression mapping from score and/or label.

    Priority: explicit label > score-derived label > neutral
    """
    if label and label in EXPRESSION_MAPPINGS:
        expression = EXPRESSION_MAPPINGS[label]
    elif score is not None:
        derived_label = score_to_label(score)
        expression = EXPRESSION_MAPPINGS[derived_label]
    else:
        expression = EXPRESSION_MAPPINGS["neutral"]

    return expression


def interpolate_expressions(
    expr_a: FacialExpressionMapping,
    expr_b: FacialExpressionMapping,
    factor: float
) -> FacialExpressionMapping:
    """
    Linearly interpolate between two expressions.

    Args:
        expr_a: Starting expression
        expr_b: Target expression
        factor: 0.0 = fully expr_a, 1.0 = fully expr_b
    """
    factor = max(0.0, min(1.0, factor))

    # Collect all shape key names
    all_keys = set(expr_a.shape_keys.keys()) | set(expr_b.shape_keys.keys())

    interpolated_keys = {}
    for key in all_keys:
        val_a = expr_a.shape_keys.get(key, 0.0)
        val_b = expr_b.shape_keys.get(key, 0.0)
        interpolated_keys[key] = val_a + (val_b - val_a) * factor

    return FacialExpressionMapping(
        shape_keys=interpolated_keys,
        head_tilt_x=expr_a.head_tilt_x + (expr_b.head_tilt_x - expr_a.head_tilt_x) * factor,
        head_tilt_y=expr_a.head_tilt_y + (expr_b.head_tilt_y - expr_a.head_tilt_y) * factor,
        head_tilt_z=expr_a.head_tilt_z + (expr_b.head_tilt_z - expr_a.head_tilt_z) * factor,
        blink_rate=expr_a.blink_rate + (expr_b.blink_rate - expr_a.blink_rate) * factor,
        transition_speed=int(
            expr_a.transition_speed + (expr_b.transition_speed - expr_a.transition_speed) * factor
        ),
    )


def supported_labels() -> List[str]:
    """
    Return all sentiment labels that have expression mappings.

    Useful for validating that the analyzer only emits known labels.
    """
    return list(EXPRESSION_MAPPINGS.keys())


def label_to_expression_priority() -> Dict[str, int]:
    """
    Return priority ordering for label conflict resolution.

    Lower number = higher priority (takes precedence when multiple
    labels could apply to the same token/sentence).

    Priority order:
      question > emphasis > surprise > anger > score-based labels
    """
    return {
        "question":      0,
        "emphasis":      1,
        "surprise":      2,
        "urgent":        3,
        "anger":         4,
        "serious":       5,
        "very_negative": 6,
        "very_positive": 7,
        "negative":      8,
        "positive":      9,
        "concerned":     10,
        "neutral":       11,
    }
