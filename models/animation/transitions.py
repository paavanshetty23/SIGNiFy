"""
Transition helpers — smooth interpolation utilities for sign animations.

Provides easing functions and interpolation for arm poses, body poses,
and overall sign frame data used by the core animator.
"""

from __future__ import annotations

import math
from typing import Tuple

from signs.sign_library import ArmPose, BodyPose


# ──────────────────────────────────────────────────────────────
# Easing functions (t ∈ [0, 1] → [0, 1])
# ──────────────────────────────────────────────────────────────

def ease_linear(t: float) -> float:
    return t


def ease_in(t: float) -> float:
    """Quadratic ease-in."""
    return t * t


def ease_out(t: float) -> float:
    """Quadratic ease-out."""
    return t * (2 - t)


def ease_in_out(t: float) -> float:
    """Smooth-step (cubic Hermite)."""
    return t * t * (3 - 2 * t)


def ease_arc(t: float) -> float:
    """
    Arc easing — slight overshoot then settle.
    Useful for when hands arc through space.
    """
    return 1 - math.cos(t * math.pi / 2)


EASING_FUNCTIONS = {
    "linear": ease_linear,
    "ease_in": ease_in,
    "ease_out": ease_out,
    "ease_in_out": ease_in_out,
    "arc": ease_arc,
}


def get_easing(name: str):
    """Get an easing function by name."""
    return EASING_FUNCTIONS.get(name, ease_linear)


# ──────────────────────────────────────────────────────────────
# Tuple interpolation
# ──────────────────────────────────────────────────────────────

def lerp_tuple(
    a: Tuple[float, ...],
    b: Tuple[float, ...],
    t: float,
) -> Tuple[float, ...]:
    """Linear interpolation between two tuples."""
    return tuple(a_i + (b_i - a_i) * t for a_i, b_i in zip(a, b))


def lerp_float(a: float, b: float, t: float) -> float:
    """Linear interpolation between two floats."""
    return a + (b - a) * t


# ──────────────────────────────────────────────────────────────
# Pose interpolation
# ──────────────────────────────────────────────────────────────

def interpolate_arm_pose(a: ArmPose, b: ArmPose, t: float) -> ArmPose:
    """Interpolate between two arm poses."""
    return ArmPose(
        shoulder_rotation=lerp_tuple(a.shoulder_rotation, b.shoulder_rotation, t),
        upper_arm_rotation=lerp_tuple(a.upper_arm_rotation, b.upper_arm_rotation, t),
        lower_arm_rotation=lerp_tuple(a.lower_arm_rotation, b.lower_arm_rotation, t),
        hand_rotation=lerp_tuple(a.hand_rotation, b.hand_rotation, t),
    )


def interpolate_body_pose(a: BodyPose, b: BodyPose, t: float) -> BodyPose:
    """Interpolate between two body poses."""
    return BodyPose(
        spine_rotation=lerp_tuple(a.spine_rotation, b.spine_rotation, t),
        head_rotation=lerp_tuple(a.head_rotation, b.head_rotation, t),
        neck_rotation=lerp_tuple(a.neck_rotation, b.neck_rotation, t),
    )
