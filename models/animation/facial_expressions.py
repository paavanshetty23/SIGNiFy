"""
Facial expression animation system.

Applies sentiment-driven facial expressions to the character's shape keys.
This module bridges the sentiment configuration (config/sentiment_config.py)
with Blender's shape key animation system.

Usage (inside Blender):
    import bpy
    from animation.facial_expressions import apply_expression_at_frame

    mesh = bpy.data.objects['Body']
    apply_expression_at_frame(mesh, 'positive', frame=30, intensity=0.8)
"""

from __future__ import annotations

import sys
from typing import Optional, Dict

# Blender's bpy may not be available outside Blender; guard the import
try:
    import bpy
except ImportError:
    bpy = None

# Local imports (work both inside Blender and for testing)
sys.path.insert(0, __file__.rsplit("/", 2)[0]) if "/" in __file__ else None
from config.sentiment_config import (
    EXPRESSION_MAPPINGS,
    FacialExpressionMapping,
    get_expression,
    interpolate_expressions,
)


def _ensure_bpy():
    if bpy is None:
        raise RuntimeError(
            "facial_expressions module must be run inside Blender "
            "(bpy not available)."
        )


# ──────────────────────────────────────────────────────────────
# Core expression application
# ──────────────────────────────────────────────────────────────

def apply_expression_at_frame(
    mesh_obj,
    expression_label: str,
    frame: int,
    intensity: float = 1.0,
    *,
    insert_keyframes: bool = True,
):
    """
    Set shape key values for a given expression at a specific frame.

    Args:
        mesh_obj: Blender mesh object with shape keys.
        expression_label: Key into EXPRESSION_MAPPINGS (e.g. 'positive').
        frame: Frame number to set the expression at.
        intensity: 0.0–1.0 multiplier on the expression strength.
        insert_keyframes: Whether to insert animation keyframes.
    """
    _ensure_bpy()

    expr = get_expression(label=expression_label)
    if expr is None:
        return

    shape_keys = mesh_obj.data.shape_keys
    if shape_keys is None:
        return

    for sk_name, value in expr.shape_keys.items():
        key_block = shape_keys.key_blocks.get(sk_name)
        if key_block is None:
            continue

        key_block.value = value * intensity

        if insert_keyframes:
            key_block.keyframe_insert(data_path="value", frame=frame)


FACE_CHANNELS = ('smile', 'smile_closed', 'mouth_frown', 'mouth_open', 'mouth_teeth', 'mouth_round',
                 'brow_raise', 'brow_lower', 'brow_sad', 'eye_wide', 'eye_squint', 'blink')


def interpolate_face(a, b, t):
    """Blend two sets of measured channels. None means the sign has no face data."""
    if a is None and b is None:
        return None
    a, b = a or {}, b or {}
    return {name: a.get(name, 0) * (1 - t) + b.get(name, 0) * t for name in {*a, *b}}


def apply_face(mesh_obj, face, frame):
    """Key the channels measured from the source video."""
    _ensure_bpy()
    for name in FACE_CHANNELS:
        keys = mesh_obj.data.shape_keys
        key = keys.key_blocks.get(name) if keys else None
        if key is None:
            # The Blender character has no such shape. An empty one still carries
            # the value to the displayed avatar.
            key = mesh_obj.shape_key_add(name=name, from_mix=False)
        key.value = min(1, max(0, face.get(name, 0)))
        key.keyframe_insert(data_path='value', frame=frame)


def apply_blended_expression(
    mesh_obj,
    label_a: str,
    label_b: str,
    t: float,
    frame: int,
    intensity: float = 1.0,
    *,
    insert_keyframes: bool = True,
):
    """
    Apply a blend of two expressions at a frame.

    Args:
        mesh_obj: Blender mesh object with shape keys.
        label_a: First expression label.
        label_b: Second expression label.
        t: Interpolation factor (0.0 = label_a, 1.0 = label_b).
        frame: Frame number.
        intensity: Overall intensity multiplier.
        insert_keyframes: Whether to insert keyframes.
    """
    _ensure_bpy()

    expr_a = get_expression(label=label_a)
    expr_b = get_expression(label=label_b)
    if expr_a is None or expr_b is None:
        return
    blended = interpolate_expressions(expr_a, expr_b, t)
    if blended is None:
        return

    shape_keys = mesh_obj.data.shape_keys
    if shape_keys is None:
        return

    for sk_name, value in blended.shape_keys.items():
        key_block = shape_keys.key_blocks.get(sk_name)
        if key_block is None:
            continue

        key_block.value = value * intensity

        if insert_keyframes:
            key_block.keyframe_insert(data_path="value", frame=frame)


def apply_head_tilt(
    armature_obj,
    expression_label: str,
    frame: int,
    intensity: float = 1.0,
    *,
    insert_keyframes: bool = True,
):
    """
    Apply the head tilt from an expression mapping to the Head bone.

    Some expressions (e.g., questioning) involve a head tilt.
    This applies only the head_tilt component from the expression mapping.
    """
    _ensure_bpy()

    expr = get_expression(label=expression_label)
    if expr is None:
        return
    # Check if any tilt component is significant
    if (abs(expr.head_tilt_x) < 0.001
            and abs(expr.head_tilt_y) < 0.001
            and abs(expr.head_tilt_z) < 0.001):
        return

    head_bone = armature_obj.pose.bones.get("Head")
    if head_bone is None:
        return

    head_bone.rotation_mode = "XYZ"
    # Apply tilt on all three axes
    head_bone.rotation_euler[0] = expr.head_tilt_x * intensity
    head_bone.rotation_euler[1] = expr.head_tilt_y * intensity
    head_bone.rotation_euler[2] = expr.head_tilt_z * intensity

    if insert_keyframes:
        head_bone.keyframe_insert(data_path="rotation_euler", frame=frame)


# ──────────────────────────────────────────────────────────────
# Blink animation
# ──────────────────────────────────────────────────────────────

def insert_blink(
    mesh_obj,
    frame_start: int,
    blink_duration: int = 4,
    intensity: float = 1.0,
):
    """
    Insert a blink animation over a few frames.

    Args:
        mesh_obj: Blender mesh object with shape keys.
        frame_start: Frame where the blink begins.
        blink_duration: Number of frames for the full blink cycle.
        intensity: Blink intensity (1.0 = full close).
    """
    _ensure_bpy()

    shape_keys = mesh_obj.data.shape_keys
    if shape_keys is None:
        return

    blink_key = shape_keys.key_blocks.get("blink")
    if blink_key is None:
        return

    # Blink curve: open → closed → open
    half = max(blink_duration // 2, 1)

    # Open (before blink)
    blink_key.value = 0.0
    blink_key.keyframe_insert(data_path="value", frame=frame_start)

    # Closed
    blink_key.value = intensity
    blink_key.keyframe_insert(data_path="value", frame=frame_start + half)

    # Open (after blink)
    blink_key.value = 0.0
    blink_key.keyframe_insert(data_path="value", frame=frame_start + blink_duration)


def insert_periodic_blinks(
    mesh_obj,
    frame_start: int,
    frame_end: int,
    blink_rate: float = 1.0,
    fps: int = 30,
):
    """
    Insert periodic blinks throughout a frame range.

    Args:
        mesh_obj: Blender mesh object.
        frame_start: First frame.
        frame_end: Last frame.
        blink_rate: Multiplier. 1.0 = normal (~every 3 seconds).
        fps: Frames per second.
    """
    if blink_rate <= 0:
        return

    # Normal blink interval: about 3 seconds
    interval_frames = int((3.0 / blink_rate) * fps)
    interval_frames = max(interval_frames, 8)  # Don't blink faster than 8 frames apart

    frame = frame_start + interval_frames // 2  # Offset from start
    while frame + 4 < frame_end:
        insert_blink(mesh_obj, frame)
        frame += interval_frames


# ──────────────────────────────────────────────────────────────
# Reset
# ──────────────────────────────────────────────────────────────

def reset_expression(
    mesh_obj,
    frame: int,
    *,
    insert_keyframes: bool = True,
):
    """
    Reset all shape keys to 0 at a given frame (neutral face).
    """
    _ensure_bpy()

    shape_keys = mesh_obj.data.shape_keys
    if shape_keys is None:
        return

    for key_block in shape_keys.key_blocks:
        if key_block.name == "Basis":
            continue
        key_block.value = 0.0
        if insert_keyframes:
            key_block.keyframe_insert(data_path="value", frame=frame)
