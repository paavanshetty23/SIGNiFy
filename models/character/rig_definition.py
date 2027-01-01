"""
Rig definition — bone hierarchy, positions, and constraints for the sign
language character armature.

This defines:
- The full skeletal hierarchy (spine, arms, hands with all fingers, head)
- Rest pose bone positions and orientations
- Bone roll values for correct deformation
- Inverse kinematics constraints for natural hand movement

All coordinates are in Blender's coordinate system (Z-up, Y-forward).
Units are in meters at default character scale (~1.7m tall).
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class BoneDef:
    """Definition for a single bone in the armature."""

    name: str
    head: Tuple[float, float, float]           # 3D position of bone head
    tail: Tuple[float, float, float]           # 3D position of bone tail
    parent: Optional[str] = None               # Parent bone name
    roll: float = 0.0                          # Bone roll angle (radians)
    connected: bool = False                    # Connected to parent tail?
    use_deform: bool = True                    # Does this bone deform mesh?
    inherit_scale: str = "FULL"                # Scale inheritance mode

    # Display settings
    display_type: str = "OCTAHEDRAL"
    use_custom_shape: bool = False


# ──────────────────────────────────────────────────────────────
# Character Dimensions (meters, approximately)
# ──────────────────────────────────────────────────────────────

BODY_HEIGHT = 1.7
SHOULDER_WIDTH = 0.40
HIP_WIDTH = 0.25
ARM_UPPER_LEN = 0.30
ARM_LOWER_LEN = 0.28
HAND_LEN = 0.18
FINGER_LEN = 0.07
THUMB_LEN = 0.09  # Includes the opposed metacarpal represented by this three-bone chain.


def _mirror_x(pos: Tuple[float, float, float]) -> Tuple[float, float, float]:
    """Mirror a position across the YZ plane (negate X)."""
    return (-pos[0], pos[1], pos[2])


def _offset(
    base: Tuple[float, float, float],
    dx: float = 0, dy: float = 0, dz: float = 0
) -> Tuple[float, float, float]:
    """Offset a position."""
    return (base[0] + dx, base[1] + dy, base[2] + dz)


# ──────────────────────────────────────────────────────────────
# Key skeleton positions
# ──────────────────────────────────────────────────────────────

ROOT_POS = (0, 0, 0)
HIPS_POS = (0, 0, 0.95)
SPINE_POS = (0, 0, 1.05)
CHEST_POS = (0, 0, 1.20)
UPPER_CHEST_POS = (0, 0, 1.35)
NECK_POS = (0, 0, 1.45)
HEAD_POS = (0, 0, 1.50)
HEAD_TOP_POS = (0, 0, 1.70)

# Shoulders
L_SHOULDER_POS = (0.08, 0, 1.42)
L_UPPER_ARM_POS = (SHOULDER_WIDTH / 2 + 0.02, 0, 1.40)
L_LOWER_ARM_POS = (L_UPPER_ARM_POS[0] + ARM_UPPER_LEN, 0, 1.40)
L_HAND_POS = (L_LOWER_ARM_POS[0] + ARM_LOWER_LEN, 0, 1.40)
L_HAND_END_POS = (L_HAND_POS[0] + HAND_LEN * 0.5, 0, 1.40)

R_SHOULDER_POS = _mirror_x(L_SHOULDER_POS)
R_UPPER_ARM_POS = _mirror_x(L_UPPER_ARM_POS)
R_LOWER_ARM_POS = _mirror_x(L_LOWER_ARM_POS)
R_HAND_POS = _mirror_x(L_HAND_POS)
R_HAND_END_POS = _mirror_x(L_HAND_END_POS)


def _finger_chain(
    hand_pos: Tuple[float, float, float],
    finger_offset_y: float,
    finger_offset_z: float,
    finger_offset_x_dir: float,
    seg_length: float,
    num_segments: int = 3,
    side_prefix: str = "L",
    finger_name: str = "Index",
) -> List[BoneDef]:
    """
    Generate bone definitions for a finger chain.

    Each finger has a metacarpal + N phalanx segments.
    """
    bones = []
    parent_name = f"{side_prefix}_Hand"
    x_dir = finger_offset_x_dir  # 1.0 for left, -1.0 for right

    # Metacarpal base
    base_offset = 0.055 if finger_name == "Thumb" else HAND_LEN * 0.45
    base = _offset(hand_pos, dx=base_offset * x_dir, dy=finger_offset_y, dz=finger_offset_z)

    for i in range(num_segments):
        bone_name = f"{side_prefix}_{finger_name}_{i+1}"
        head = _offset(base, dx=seg_length * i * x_dir)
        tail = _offset(base, dx=seg_length * (i + 1) * x_dir)
        bones.append(BoneDef(
            name=bone_name,
            head=head,
            tail=tail,
            parent=parent_name if i == 0 else f"{side_prefix}_{finger_name}_{i}",
            connected=(i > 0),
            roll=0.0,
        ))

    return bones


def build_skeleton_hierarchy() -> List[BoneDef]:
    """
    Build the complete bone hierarchy for the sign language character.

    Returns a list of BoneDef objects in creation order (parents first).
    """
    bones = []

    # ── Core Spine ──
    bones.append(BoneDef("Root", ROOT_POS, (0, 0, 0.10), parent=None))
    bones.append(BoneDef("Hips", HIPS_POS, SPINE_POS, parent="Root"))
    bones.append(BoneDef("Spine", SPINE_POS, CHEST_POS, parent="Hips", connected=True))
    bones.append(BoneDef("Chest", CHEST_POS, UPPER_CHEST_POS, parent="Spine", connected=True))
    bones.append(BoneDef("UpperChest", UPPER_CHEST_POS, NECK_POS, parent="Chest", connected=True))

    # ── Head & Neck ──
    bones.append(BoneDef("Neck", NECK_POS, HEAD_POS, parent="UpperChest", connected=True))
    bones.append(BoneDef("Head", HEAD_POS, HEAD_TOP_POS, parent="Neck", connected=True))

    # ── Left Arm ──
    bones.append(BoneDef("L_Shoulder", L_SHOULDER_POS, L_UPPER_ARM_POS, parent="UpperChest"))
    bones.append(BoneDef("L_UpperArm", L_UPPER_ARM_POS, L_LOWER_ARM_POS, parent="L_Shoulder", connected=True))
    bones.append(BoneDef("L_LowerArm", L_LOWER_ARM_POS, L_HAND_POS, parent="L_UpperArm", connected=True))
    bones.append(BoneDef("L_Hand", L_HAND_POS, L_HAND_END_POS, parent="L_LowerArm", connected=True))

    # ── Right Arm ──
    bones.append(BoneDef("R_Shoulder", R_SHOULDER_POS, R_UPPER_ARM_POS, parent="UpperChest"))
    bones.append(BoneDef("R_UpperArm", R_UPPER_ARM_POS, R_LOWER_ARM_POS, parent="R_Shoulder", connected=True))
    bones.append(BoneDef("R_LowerArm", R_LOWER_ARM_POS, R_HAND_POS, parent="R_UpperArm", connected=True))
    bones.append(BoneDef("R_Hand", R_HAND_POS, R_HAND_END_POS, parent="R_LowerArm", connected=True))

    # ── Left Hand Fingers ──
    finger_seg = FINGER_LEN / 3.0
    x_dir = 1.0  # Left hand extends in +X

    for finger_name, y_off, z_off in [
        ("Index", -0.03, 0.01),
        ("Middle", -0.01, 0.015),
        ("Ring", 0.01, 0.01),
        ("Pinky", 0.03, 0.005),
    ]:
        bones.extend(_finger_chain(
            L_HAND_POS, y_off, z_off, x_dir,
            finger_seg, 3, "L", finger_name,
        ))

    # Left Thumb (shorter, different orientation)
    thumb_seg = THUMB_LEN / 3.0
    bones.extend(_finger_chain(
        L_HAND_POS, -0.04, 0, x_dir,
        thumb_seg, 3, "L", "Thumb",
    ))

    # ── Right Hand Fingers ──
    x_dir = -1.0  # Right hand extends in -X

    for finger_name, y_off, z_off in [
        ("Index", -0.03, 0.01),
        ("Middle", -0.01, 0.015),
        ("Ring", 0.01, 0.01),
        ("Pinky", 0.03, 0.005),
    ]:
        bones.extend(_finger_chain(
            R_HAND_POS, y_off, z_off, x_dir,
            finger_seg, 3, "R", finger_name,
        ))

    # Right Thumb
    bones.extend(_finger_chain(
        R_HAND_POS, -0.04, 0, x_dir,
        thumb_seg, 3, "R", "Thumb",
    ))

    return bones


# ──────────────────────────────────────────────────────────────
# Bone groups for easy selection/coloring
# ──────────────────────────────────────────────────────────────

BONE_GROUPS = {
    "Spine": ["Root", "Hips", "Spine", "Chest", "UpperChest", "Neck", "Head"],
    "Left Arm": ["L_Shoulder", "L_UpperArm", "L_LowerArm", "L_Hand"],
    "Right Arm": ["R_Shoulder", "R_UpperArm", "R_LowerArm", "R_Hand"],
    "Left Fingers": [
        f"L_{finger}_{i}"
        for finger in ["Thumb", "Index", "Middle", "Ring", "Pinky"]
        for i in range(1, 4)
    ],
    "Right Fingers": [
        f"R_{finger}_{i}"
        for finger in ["Thumb", "Index", "Middle", "Ring", "Pinky"]
        for i in range(1, 4)
    ],
}


# List of all bone names for validation
ALL_BONE_NAMES = [b.name for b in build_skeleton_hierarchy()]
