"""
Transition helpers — smooth interpolation utilities for sign animations.

Provides easing functions and interpolation for arm poses, body poses,
and overall sign frame data used by the core animator.
"""

from __future__ import annotations

import math
from typing import Tuple

from signs.sign_library import ArmPose, BodyPose
from .orientation import interpolate_orientation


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

def _lerp_unit_vec(
    a: Tuple[float, float, float],
    b: Tuple[float, float, float],
    t: float,
    fallback: Tuple[float, float, float] = (1.0, 0.0, 0.0),
) -> Tuple[float, float, float]:
    """Interpolate two direction vectors and normalize without collapsing on 180° flips."""
    vx = a[0] + (b[0] - a[0]) * t
    vy = a[1] + (b[1] - a[1]) * t
    vz = a[2] + (b[2] - a[2]) * t
    length = math.sqrt(vx * vx + vy * vy + vz * vz)
    if length < 0.05:
        # Opposite vectors pass near zero at t=0.5; arc through a lateral axis.
        arc = math.sin(math.pi * max(0.0, min(1.0, t)))
        vx += fallback[0] * arc
        vy += fallback[1] * arc
        vz += fallback[2] * arc
        length = math.sqrt(vx * vx + vy * vy + vz * vz)
    if length < 1e-6:
        return a
    return (vx / length, vy / length, vz / length)


def interpolate_arm_pose(a: ArmPose, b: ArmPose, t: float) -> ArmPose:
    """Interpolate between two arm poses."""
    direction = normal = None
    if all(v is not None for v in (a.finger_direction, a.palm_normal, b.finger_direction, b.palm_normal)):
        direction, normal = interpolate_orientation(a.finger_direction, a.palm_normal, b.finger_direction, b.palm_normal, t)
    return ArmPose(
        shoulder_rotation=lerp_tuple(a.shoulder_rotation, b.shoulder_rotation, t),
        upper_arm_rotation=lerp_tuple(a.upper_arm_rotation, b.upper_arm_rotation, t),
        lower_arm_rotation=lerp_tuple(a.lower_arm_rotation, b.lower_arm_rotation, t),
        hand_rotation=lerp_tuple(a.hand_rotation, b.hand_rotation, t),
        wrist_target=lerp_tuple(a.wrist_target, b.wrist_target, t) if a.wrist_target is not None and b.wrist_target is not None else None,
        finger_direction=direction,
        palm_normal=normal,
        elbow_pole=lerp_tuple(a.elbow_pole or b.elbow_pole, b.elbow_pole or a.elbow_pole, t) if a.elbow_pole or b.elbow_pole else None,
    )


def interpolate_body_pose(a: BodyPose, b: BodyPose, t: float) -> BodyPose:
    """Interpolate between two body poses."""
    return BodyPose(
        spine_rotation=lerp_tuple(a.spine_rotation, b.spine_rotation, t),
        head_rotation=lerp_tuple(a.head_rotation, b.head_rotation, t),
        neck_rotation=lerp_tuple(a.neck_rotation, b.neck_rotation, t),
    )
