"""
Hand pose definitions — reusable finger configurations for sign language.

Each hand pose defines the rotation of each finger joint (3 segments per finger)
plus the thumb. These are combined with arm/hand positions to form complete signs.

Rotations are in radians around the local X axis (curl), Y axis (spread/splay),
and Z axis (twist). Most finger motion is X-axis curl.

Convention:
    curl = 0.0 → finger fully extended
    curl = 1.5 (~90°) → finger fully curled into fist
    spread = positive → finger spreads away from middle finger
"""

from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple
import math


@dataclass
class FingerPose:
    """Rotation values for a single finger (3 segments)."""

    # Segment rotations: (curl_x, spread_y, twist_z) in radians
    seg_1: Tuple[float, float, float] = (0.0, 0.0, 0.0)  # Proximal (base)
    seg_2: Tuple[float, float, float] = (0.0, 0.0, 0.0)  # Middle
    seg_3: Tuple[float, float, float] = (0.0, 0.0, 0.0)  # Distal (tip)


@dataclass
class HandPose:
    """Complete pose for one hand (all 5 fingers)."""

    name: str
    thumb: FingerPose = field(default_factory=FingerPose)
    index: FingerPose = field(default_factory=FingerPose)
    middle: FingerPose = field(default_factory=FingerPose)
    ring: FingerPose = field(default_factory=FingerPose)
    pinky: FingerPose = field(default_factory=FingerPose)

    # Wrist rotation (applied to the Hand bone)
    wrist_rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0)

    def get_finger(self, name: str) -> FingerPose:
        """Get a finger pose by name."""
        return getattr(self, name.lower(), FingerPose())


# ──────────────────────────────────────────────────────────────
# Common finger configurations (reusable building blocks)
# ──────────────────────────────────────────────────────────────

# Fully extended finger
FINGER_EXTENDED = FingerPose(
    seg_1=(0.0, 0.0, 0.0),
    seg_2=(0.0, 0.0, 0.0),
    seg_3=(0.0, 0.0, 0.0),
)

# Fully curled finger (fist)
FINGER_CURLED = FingerPose(
    seg_1=(1.4, 0.0, 0.0),
    seg_2=(1.5, 0.0, 0.0),
    seg_3=(1.3, 0.0, 0.0),
)

# Half-curled (relaxed)
FINGER_RELAXED = FingerPose(
    seg_1=(0.4, 0.0, 0.0),
    seg_2=(0.3, 0.0, 0.0),
    seg_3=(0.2, 0.0, 0.0),
)

# Hooked (bent at middle joint)
FINGER_HOOKED = FingerPose(
    seg_1=(0.2, 0.0, 0.0),
    seg_2=(1.3, 0.0, 0.0),
    seg_3=(1.0, 0.0, 0.0),
)

# Thumb across palm
THUMB_ACROSS = FingerPose(
    seg_1=(0.4, 0.5, 0.3),
    seg_2=(0.6, 0.0, 0.0),
    seg_3=(0.3, 0.0, 0.0),
)

# Thumb up
THUMB_UP = FingerPose(
    seg_1=(0.0, -0.3, -0.3),
    seg_2=(0.0, 0.0, 0.0),
    seg_3=(0.0, 0.0, 0.0),
)

# Thumb tucked (in fist)
THUMB_TUCKED = FingerPose(
    seg_1=(0.8, 0.6, 0.4),
    seg_2=(0.8, 0.0, 0.0),
    seg_3=(0.4, 0.0, 0.0),
)

# Thumb and index touching (O shape)
THUMB_PINCH = FingerPose(
    seg_1=(0.5, 0.3, 0.2),
    seg_2=(0.7, 0.0, 0.0),
    seg_3=(0.3, 0.0, 0.0),
)


# ──────────────────────────────────────────────────────────────
# Named hand poses (handshapes used across sign languages)
# ──────────────────────────────────────────────────────────────

HAND_POSES: Dict[str, HandPose] = {
    # ── Open hand (all fingers extended, palm forward) ──
    "open_hand": HandPose(
        name="open_hand",
        thumb=THUMB_UP,
        index=FINGER_EXTENDED,
        middle=FINGER_EXTENDED,
        ring=FINGER_EXTENDED,
        pinky=FINGER_EXTENDED,
    ),

    # ── Closed fist ──
    "fist": HandPose(
        name="fist",
        thumb=THUMB_TUCKED,
        index=FINGER_CURLED,
        middle=FINGER_CURLED,
        ring=FINGER_CURLED,
        pinky=FINGER_CURLED,
    ),

    # ── Index point (pointing finger) ──
    "point": HandPose(
        name="point",
        thumb=THUMB_ACROSS,
        index=FINGER_EXTENDED,
        middle=FINGER_CURLED,
        ring=FINGER_CURLED,
        pinky=FINGER_CURLED,
    ),

    # ── Flat hand (B handshape — palm flat, fingers together) ──
    "flat_hand": HandPose(
        name="flat_hand",
        thumb=FingerPose(seg_1=(0.6, 0.5, 0.3), seg_2=(0.3, 0, 0), seg_3=(0.1, 0, 0)),
        index=FINGER_EXTENDED,
        middle=FINGER_EXTENDED,
        ring=FINGER_EXTENDED,
        pinky=FINGER_EXTENDED,
    ),

    # ── C shape (curved open hand) ──
    "c_shape": HandPose(
        name="c_shape",
        thumb=FingerPose(seg_1=(0.3, -0.2, -0.2), seg_2=(0.3, 0, 0), seg_3=(0.2, 0, 0)),
        index=FingerPose(seg_1=(0.5, 0, 0), seg_2=(0.5, 0, 0), seg_3=(0.4, 0, 0)),
        middle=FingerPose(seg_1=(0.5, 0, 0), seg_2=(0.5, 0, 0), seg_3=(0.4, 0, 0)),
        ring=FingerPose(seg_1=(0.5, 0, 0), seg_2=(0.5, 0, 0), seg_3=(0.4, 0, 0)),
        pinky=FingerPose(seg_1=(0.5, 0, 0), seg_2=(0.5, 0, 0), seg_3=(0.4, 0, 0)),
    ),

    # ── O shape (thumb and index form circle) ──
    "o_shape": HandPose(
        name="o_shape",
        thumb=THUMB_PINCH,
        index=FingerPose(seg_1=(0.8, 0, 0), seg_2=(0.8, 0, 0), seg_3=(0.6, 0, 0)),
        middle=FingerPose(seg_1=(0.7, 0, 0), seg_2=(0.7, 0, 0), seg_3=(0.5, 0, 0)),
        ring=FingerPose(seg_1=(0.7, 0, 0), seg_2=(0.7, 0, 0), seg_3=(0.5, 0, 0)),
        pinky=FingerPose(seg_1=(0.7, 0, 0), seg_2=(0.7, 0, 0), seg_3=(0.5, 0, 0)),
    ),

    # ── V shape (peace sign: index + middle extended) ──
    "v_shape": HandPose(
        name="v_shape",
        thumb=THUMB_ACROSS,
        index=FingerPose(seg_1=(0.0, -0.15, 0), seg_2=(0, 0, 0), seg_3=(0, 0, 0)),
        middle=FingerPose(seg_1=(0.0, 0.15, 0), seg_2=(0, 0, 0), seg_3=(0, 0, 0)),
        ring=FINGER_CURLED,
        pinky=FINGER_CURLED,
    ),

    # ── Y shape (thumb + pinky extended, "hang loose") ──
    "y_shape": HandPose(
        name="y_shape",
        thumb=THUMB_UP,
        index=FINGER_CURLED,
        middle=FINGER_CURLED,
        ring=FINGER_CURLED,
        pinky=FINGER_EXTENDED,
    ),

    # ── S shape (fist with thumb over fingers) ──
    "s_shape": HandPose(
        name="s_shape",
        thumb=FingerPose(seg_1=(0.5, 0.4, 0.3), seg_2=(0.6, 0, 0), seg_3=(0.2, 0, 0)),
        index=FINGER_CURLED,
        middle=FINGER_CURLED,
        ring=FINGER_CURLED,
        pinky=FINGER_CURLED,
    ),

    # ── ILY (I Love You — thumb + index + pinky extended) ──
    "ily": HandPose(
        name="ily",
        thumb=THUMB_UP,
        index=FINGER_EXTENDED,
        middle=FINGER_CURLED,
        ring=FINGER_CURLED,
        pinky=FINGER_EXTENDED,
    ),

    # ── Relaxed (natural resting hand) ──
    "relaxed": HandPose(
        name="relaxed",
        thumb=FingerPose(seg_1=(0.2, 0.1, 0.1), seg_2=(0.15, 0, 0), seg_3=(0.1, 0, 0)),
        index=FINGER_RELAXED,
        middle=FINGER_RELAXED,
        ring=FINGER_RELAXED,
        pinky=FINGER_RELAXED,
    ),

    # ── Claw (all fingers spread and slightly curled) ──
    "claw": HandPose(
        name="claw",
        thumb=FingerPose(seg_1=(0.3, -0.3, -0.2), seg_2=(0.4, 0, 0), seg_3=(0.5, 0, 0)),
        index=FingerPose(seg_1=(0.4, -0.15, 0), seg_2=(0.6, 0, 0), seg_3=(0.5, 0, 0)),
        middle=FingerPose(seg_1=(0.4, 0, 0), seg_2=(0.6, 0, 0), seg_3=(0.5, 0, 0)),
        ring=FingerPose(seg_1=(0.4, 0.1, 0), seg_2=(0.6, 0, 0), seg_3=(0.5, 0, 0)),
        pinky=FingerPose(seg_1=(0.4, 0.2, 0), seg_2=(0.6, 0, 0), seg_3=(0.5, 0, 0)),
    ),
}


def get_hand_pose(name: str) -> HandPose:
    """
    Retrieve a hand pose by name.
    Falls back to 'relaxed' if not found.
    """
    return HAND_POSES.get(name, HAND_POSES["relaxed"])


def interpolate_finger(a: FingerPose, b: FingerPose, t: float) -> FingerPose:
    """Linearly interpolate between two finger poses."""
    t = max(0.0, min(1.0, t))

    def _lerp_tuple(ta, tb):
        return tuple(va + (vb - va) * t for va, vb in zip(ta, tb))

    return FingerPose(
        seg_1=_lerp_tuple(a.seg_1, b.seg_1),
        seg_2=_lerp_tuple(a.seg_2, b.seg_2),
        seg_3=_lerp_tuple(a.seg_3, b.seg_3),
    )


def interpolate_hand_pose(a: HandPose, b: HandPose, t: float) -> HandPose:
    """Linearly interpolate between two hand poses."""
    return HandPose(
        name=f"interp_{a.name}_{b.name}",
        thumb=interpolate_finger(a.thumb, b.thumb, t),
        index=interpolate_finger(a.index, b.index, t),
        middle=interpolate_finger(a.middle, b.middle, t),
        ring=interpolate_finger(a.ring, b.ring, t),
        pinky=interpolate_finger(a.pinky, b.pinky, t),
        wrist_rotation=tuple(
            va + (vb - va) * t
            for va, vb in zip(a.wrist_rotation, b.wrist_rotation)
        ),
    )
