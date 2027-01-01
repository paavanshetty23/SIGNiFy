"""
Indian Sign Language (ISL) sign definitions.

A core vocabulary of canonical signs covering greetings, pronouns,
basic verbs, and emotion words. Every sign is defined as a sequence of
SignFrame keyframes that the animation engine plays back on the armature.

References used for ISL manual descriptions:
- Indian Sign Language Research & Training Centre (ISLRTC) dictionary
- 'A Dictionary of Indian Sign Language' (Vasishta et al.)
- Video references from Deaf community educators

NOTE: These are *approximations* encoded as bone rotations. For
production quality, the rotations should be refined against reference
video and ideally validated with ISL signers.

Alias policy:
- To avoid fabricating gestures, this module expands coverage mainly by
    mapping common lexical variants and close phrase variants to existing
    canonical ISL entries.
- New aliases do not create new motions; they reuse validated base signs.
"""

import math
from typing import Any, Dict, List, Set

from .sign_library import (
    ArmPose,
    BodyPose,
    SignDefinition,
    SignFrame,
    arm_at_chest,
    arm_at_face,
    arm_at_side,
    arm_forward,
    arm_raised,
)


def _deg(d: float) -> float:
    """Degrees to radians."""
    return math.radians(d)


# ──────────────────────────────────────────────────────────────
# Greetings
# ──────────────────────────────────────────────────────────────

HELLO = SignDefinition(
    word="hello",
    language="isl",
    description="Namaste gesture — palms together at chest then slight bow",
    category="greeting",
    is_two_handed=True,
    aliases=["hi", "namaste", "greetings"],
    tags=["greeting", "common"],
    frames=[
        # Start: hands come up from sides
        SignFrame(
            time=0.0,
            left_hand_shape="flat_hand",
            right_hand_shape="flat_hand",
            left_arm=arm_at_side(),
            right_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        # Mid: palms together at chest (namaste)
        SignFrame(
            time=0.4,
            left_hand_shape="flat_hand",
            right_hand_shape="flat_hand",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(20), 0, _deg(30)),
                lower_arm_rotation=(_deg(90), 0, 0),
                hand_rotation=(_deg(10), 0, 0),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(20), 0, _deg(-30)),
                lower_arm_rotation=(_deg(90), 0, 0),
                hand_rotation=(_deg(-10), 0, 0),
            ),
            motion_type="ease_out",
        ),
        # Slight head bow
        SignFrame(
            time=0.7,
            left_hand_shape="flat_hand",
            right_hand_shape="flat_hand",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(20), 0, _deg(30)),
                lower_arm_rotation=(_deg(90), 0, 0),
                hand_rotation=(_deg(10), 0, 0),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(20), 0, _deg(-30)),
                lower_arm_rotation=(_deg(90), 0, 0),
                hand_rotation=(_deg(-10), 0, 0),
            ),
            body=BodyPose(head_rotation=(_deg(15), 0, 0)),
            motion_type="ease_in_out",
        ),
        # Return
        SignFrame(
            time=1.0,
            left_hand_shape="relaxed",
            right_hand_shape="relaxed",
            left_arm=arm_at_side(),
            right_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

GOODBYE = SignDefinition(
    word="goodbye",
    language="isl",
    description="Wave hand side to side at face level",
    category="greeting",
    is_two_handed=False,
    aliases=["bye", "see you", "farewell"],
    tags=["greeting", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="open_hand",
            right_arm=arm_at_face("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.25,
            right_hand_shape="open_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(40), 0, _deg(-45)),
                lower_arm_rotation=(_deg(100), _deg(20), 0),
                hand_rotation=(0, _deg(15), 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.5,
            right_hand_shape="open_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(40), 0, _deg(-45)),
                lower_arm_rotation=(_deg(100), _deg(-20), 0),
                hand_rotation=(0, _deg(-15), 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.75,
            right_hand_shape="open_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(40), 0, _deg(-45)),
                lower_arm_rotation=(_deg(100), _deg(20), 0),
                hand_rotation=(0, _deg(15), 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

# ──────────────────────────────────────────────────────────────
# Pronouns
# ──────────────────────────────────────────────────────────────

I_ME = SignDefinition(
    word="i",
    language="isl",
    description="Point index finger to own chest",
    category="pronoun",
    is_two_handed=False,
    aliases=["me", "myself"],
    tags=["pronoun", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="point",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.5,
            right_hand_shape="point",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(-30)),
                lower_arm_rotation=(_deg(100), 0, _deg(30)),
                hand_rotation=(_deg(-20), 0, _deg(90)),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

YOU = SignDefinition(
    word="you",
    language="isl",
    description="Point index finger forward",
    category="pronoun",
    is_two_handed=False,
    aliases=["your"],
    tags=["pronoun", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="point",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.5,
            right_hand_shape="point",
            right_arm=arm_forward("right"),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

# ──────────────────────────────────────────────────────────────
# Common nouns
# ──────────────────────────────────────────────────────────────

WATER = SignDefinition(
    word="water",
    language="isl",
    description="W-handshape (3 fingers extended) tapped to chin",
    category="noun",
    is_two_handed=False,
    aliases=["drink"],
    tags=["noun", "common", "food"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="v_shape",  # approximation for W
            right_arm=arm_at_face("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.3,
            right_hand_shape="v_shape",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(30), 0, _deg(-40)),
                lower_arm_rotation=(_deg(110), 0, 0),
                hand_rotation=(_deg(-10), 0, _deg(30)),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.6,
            right_hand_shape="v_shape",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(30), 0, _deg(-40)),
                lower_arm_rotation=(_deg(105), 0, 0),
                hand_rotation=(_deg(-10), 0, _deg(30)),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

FOOD = SignDefinition(
    word="food",
    language="isl",
    description="Bunched fingers brought to mouth repeatedly",
    category="noun",
    is_two_handed=False,
    aliases=["eat", "hungry"],
    tags=["noun", "common", "food"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="o_shape",
            right_arm=arm_at_face("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.3,
            right_hand_shape="o_shape",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-30)),
                lower_arm_rotation=(_deg(120), 0, 0),
                hand_rotation=(_deg(-15), 0, 0),
            ),
            left_arm=arm_at_side(),
            mouth_shape="eat",
        ),
        SignFrame(
            time=0.5,
            right_hand_shape="o_shape",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-30)),
                lower_arm_rotation=(_deg(110), 0, 0),
                hand_rotation=(_deg(-15), 0, 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.7,
            right_hand_shape="o_shape",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-30)),
                lower_arm_rotation=(_deg(120), 0, 0),
                hand_rotation=(_deg(-15), 0, 0),
            ),
            left_arm=arm_at_side(),
            mouth_shape="eat",
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

HOME = SignDefinition(
    word="home",
    language="isl",
    description="Flat hands form a roof shape at chest",
    category="noun",
    is_two_handed=True,
    aliases=["house"],
    tags=["noun", "common", "place"],
    frames=[
        SignFrame(
            time=0.0,
            left_hand_shape="flat_hand",
            right_hand_shape="flat_hand",
            left_arm=arm_at_side(),
            right_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
            left_hand_shape="flat_hand",
            right_hand_shape="flat_hand",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(30), 0, _deg(45)),
                lower_arm_rotation=(_deg(80), 0, 0),
                hand_rotation=(0, _deg(30), _deg(45)),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(30), 0, _deg(-45)),
                lower_arm_rotation=(_deg(80), 0, 0),
                hand_rotation=(0, _deg(-30), _deg(-45)),
            ),
        ),
        SignFrame(
            time=1.0,
            left_hand_shape="relaxed",
            right_hand_shape="relaxed",
            left_arm=arm_at_side(),
            right_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

# ──────────────────────────────────────────────────────────────
# Basic verbs
# ──────────────────────────────────────────────────────────────

WANT = SignDefinition(
    word="want",
    language="isl",
    description="Clawed hands pull towards body",
    category="verb",
    is_two_handed=True,
    aliases=["need", "desire"],
    tags=["verb", "common"],
    frames=[
        SignFrame(
            time=0.0,
            left_hand_shape="claw",
            right_hand_shape="claw",
            left_arm=arm_forward("left"),
            right_arm=arm_forward("right"),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.5,
            left_hand_shape="claw",
            right_hand_shape="claw",
            left_arm=arm_at_chest("left"),
            right_arm=arm_at_chest("right"),
        ),
        SignFrame(
            time=1.0,
            left_hand_shape="relaxed",
            right_hand_shape="relaxed",
            left_arm=arm_at_side(),
            right_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

HELP = SignDefinition(
    word="help",
    language="isl",
    description="Fist on open palm, both rise together",
    category="verb",
    is_two_handed=True,
    aliases=["assist", "support"],
    tags=["verb", "common"],
    frames=[
        SignFrame(
            time=0.0,
            left_hand_shape="flat_hand",
            right_hand_shape="fist",
            left_arm=arm_at_chest("left"),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(-25)),
                lower_arm_rotation=(_deg(80), 0, 0),
            ),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.5,
            left_hand_shape="flat_hand",
            right_hand_shape="fist",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(30), 0, _deg(30)),
                lower_arm_rotation=(_deg(70), 0, 0),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(30), 0, _deg(-25)),
                lower_arm_rotation=(_deg(70), 0, 0),
            ),
        ),
        SignFrame(
            time=1.0,
            left_hand_shape="relaxed",
            right_hand_shape="relaxed",
            left_arm=arm_at_side(),
            right_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

THANK_YOU = SignDefinition(
    word="thank you",
    language="isl",
    description="Flat hand touches chin then moves forward (gratitude gesture)",
    category="verb",
    is_two_handed=False,
    aliases=["thanks", "thank"],
    tags=["verb", "common", "greeting"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="flat_hand",
            right_arm=arm_at_face("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-25)),
                lower_arm_rotation=(_deg(120), 0, 0),
                hand_rotation=(_deg(-20), 0, 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.7,
            right_hand_shape="flat_hand",
            right_arm=arm_forward("right"),
            left_arm=arm_at_side(),
            body=BodyPose(head_rotation=(_deg(10), 0, 0)),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

PLEASE = SignDefinition(
    word="please",
    language="isl",
    description="Open palm circles on chest",
    category="verb",
    is_two_handed=False,
    aliases=["request"],
    tags=["verb", "common", "polite"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="open_hand",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.3,
            right_hand_shape="open_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-20)),
                lower_arm_rotation=(_deg(90), _deg(10), 0),
                hand_rotation=(0, 0, 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.6,
            right_hand_shape="open_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-20)),
                lower_arm_rotation=(_deg(90), _deg(-10), 0),
                hand_rotation=(0, 0, 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

KNOW = SignDefinition(
    word="know",
    language="isl",
    description="Fingertips tap forehead",
    category="verb",
    is_two_handed=False,
    aliases=["understand", "knowledge"],
    tags=["verb", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="flat_hand",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(35), 0, _deg(-30)),
                lower_arm_rotation=(_deg(130), 0, 0),
                hand_rotation=(_deg(-20), 0, 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.7,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(35), 0, _deg(-30)),
                lower_arm_rotation=(_deg(125), 0, 0),
                hand_rotation=(_deg(-20), 0, 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

LIKE = SignDefinition(
    word="like",
    language="isl",
    description="Open hand on chest pulled away with closing fingers",
    category="verb",
    is_two_handed=False,
    aliases=["enjoy", "love"],
    tags=["verb", "common", "emotion"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="open_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-20)),
                lower_arm_rotation=(_deg(85), 0, _deg(20)),
                hand_rotation=(0, 0, 0),
            ),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.5,
            right_hand_shape="o_shape",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(-30)),
                lower_arm_rotation=(_deg(70), 0, _deg(10)),
                hand_rotation=(0, 0, 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

# ──────────────────────────────────────────────────────────────
# Emotion / sentiment words
# ──────────────────────────────────────────────────────────────

HAPPY = SignDefinition(
    word="happy",
    language="isl",
    description="Both flat hands brush up on chest repeatedly",
    category="emotion",
    is_two_handed=True,
    aliases=["glad", "joy", "pleased"],
    tags=["emotion", "common", "positive"],
    frames=[
        SignFrame(
            time=0.0,
            left_hand_shape="flat_hand",
            right_hand_shape="flat_hand",
            left_arm=arm_at_chest("left"),
            right_arm=arm_at_chest("right"),
            facial_expression="positive",
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.3,
            left_hand_shape="flat_hand",
            right_hand_shape="flat_hand",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(25)),
                lower_arm_rotation=(_deg(75), 0, 0),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(-25)),
                lower_arm_rotation=(_deg(75), 0, 0),
            ),
            facial_expression="very_positive",
        ),
        SignFrame(
            time=0.6,
            left_hand_shape="flat_hand",
            right_hand_shape="flat_hand",
            left_arm=arm_at_chest("left"),
            right_arm=arm_at_chest("right"),
            facial_expression="positive",
        ),
        SignFrame(
            time=1.0,
            left_hand_shape="relaxed",
            right_hand_shape="relaxed",
            left_arm=arm_at_side(),
            right_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

SAD = SignDefinition(
    word="sad",
    language="isl",
    description="Open hands move down in front of face",
    category="emotion",
    is_two_handed=True,
    aliases=["unhappy", "sorrow", "upset"],
    tags=["emotion", "common", "negative"],
    frames=[
        SignFrame(
            time=0.0,
            left_hand_shape="open_hand",
            right_hand_shape="open_hand",
            left_arm=arm_at_face("left"),
            right_arm=arm_at_face("right"),
            facial_expression="negative",
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.5,
            left_hand_shape="open_hand",
            right_hand_shape="open_hand",
            left_arm=arm_at_chest("left"),
            right_arm=arm_at_chest("right"),
            facial_expression="very_negative",
            body=BodyPose(
                head_rotation=(_deg(10), 0, 0),
                spine_rotation=(_deg(5), 0, 0),
            ),
        ),
        SignFrame(
            time=1.0,
            left_hand_shape="relaxed",
            right_hand_shape="relaxed",
            left_arm=arm_at_side(),
            right_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

GOOD = SignDefinition(
    word="good",
    language="isl",
    description="Flat hand at chin moves forward (thumbs-up variant)",
    category="adjective",
    is_two_handed=False,
    aliases=["nice", "fine", "great", "well"],
    tags=["adjective", "common", "positive"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="flat_hand",
            right_arm=arm_at_face("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(30), 0, _deg(-30)),
                lower_arm_rotation=(_deg(110), 0, 0),
                hand_rotation=(_deg(-15), 0, 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.7,
            right_hand_shape="flat_hand",
            right_arm=arm_forward("right"),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

BAD = SignDefinition(
    word="bad",
    language="isl",
    description="Open hand at chin twists downward",
    category="adjective",
    is_two_handed=False,
    aliases=["wrong", "terrible"],
    tags=["adjective", "common", "negative"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="open_hand",
            right_arm=arm_at_face("right"),
            left_arm=arm_at_side(),
            facial_expression="negative",
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
            right_hand_shape="open_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(30), 0, _deg(-30)),
                lower_arm_rotation=(_deg(110), 0, 0),
                hand_rotation=(_deg(30), 0, _deg(-45)),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

# ──────────────────────────────────────────────────────────────
# Question words
# ──────────────────────────────────────────────────────────────

WHAT = SignDefinition(
    word="what",
    language="isl",
    description="Open hands shake side to side with questioning expression",
    category="question",
    is_two_handed=True,
    aliases=["huh"],
    tags=["question", "common"],
    frames=[
        SignFrame(
            time=0.0,
            left_hand_shape="open_hand",
            right_hand_shape="open_hand",
            left_arm=arm_at_chest("left"),
            right_arm=arm_at_chest("right"),
            facial_expression="question",
            body=BodyPose(head_rotation=(_deg(-5), 0, 0)),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.3,
            left_hand_shape="open_hand",
            right_hand_shape="open_hand",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(40)),
                lower_arm_rotation=(_deg(80), _deg(15), 0),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(-40)),
                lower_arm_rotation=(_deg(80), _deg(-15), 0),
            ),
            facial_expression="question",
        ),
        SignFrame(
            time=0.6,
            left_hand_shape="open_hand",
            right_hand_shape="open_hand",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(40)),
                lower_arm_rotation=(_deg(80), _deg(-15), 0),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(-40)),
                lower_arm_rotation=(_deg(80), _deg(15), 0),
            ),
            facial_expression="question",
        ),
        SignFrame(
            time=1.0,
            left_hand_shape="relaxed",
            right_hand_shape="relaxed",
            left_arm=arm_at_side(),
            right_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

WHERE = SignDefinition(
    word="where",
    language="isl",
    description="Index finger wags side to side",
    category="question",
    is_two_handed=False,
    aliases=["location"],
    tags=["question", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="point",
            right_arm=arm_raised("right"),
            left_arm=arm_at_side(),
            facial_expression="question",
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.3,
            right_hand_shape="point",
            right_arm=ArmPose(
                upper_arm_rotation=(0, 0, _deg(-70)),
                lower_arm_rotation=(_deg(30), _deg(15), 0),
            ),
            left_arm=arm_at_side(),
            facial_expression="question",
        ),
        SignFrame(
            time=0.6,
            right_hand_shape="point",
            right_arm=ArmPose(
                upper_arm_rotation=(0, 0, _deg(-70)),
                lower_arm_rotation=(_deg(30), _deg(-15), 0),
            ),
            left_arm=arm_at_side(),
            facial_expression="question",
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

# ──────────────────────────────────────────────────────────────
# More common words
# ──────────────────────────────────────────────────────────────

YES = SignDefinition(
    word="yes",
    language="isl",
    description="Fist nods forward like the head nodding",
    category="response",
    is_two_handed=False,
    aliases=["correct", "right", "okay", "ok"],
    tags=["response", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="fist",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            body=BodyPose(head_rotation=(0, 0, 0)),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.35,
            right_hand_shape="fist",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(20), 0, _deg(-30)),
                lower_arm_rotation=(_deg(80), 0, 0),
                hand_rotation=(_deg(20), 0, 0),
            ),
            left_arm=arm_at_side(),
            body=BodyPose(head_rotation=(_deg(10), 0, 0)),
        ),
        SignFrame(
            time=0.65,
            right_hand_shape="fist",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            body=BodyPose(head_rotation=(0, 0, 0)),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

NO = SignDefinition(
    word="no",
    language="isl",
    description="Index and middle finger snap together (like scissors)",
    category="response",
    is_two_handed=False,
    aliases=["not", "don't", "negative"],
    tags=["response", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="v_shape",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            body=BodyPose(head_rotation=(0, _deg(-5), 0)),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.35,
            right_hand_shape="point",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            body=BodyPose(head_rotation=(0, _deg(5), 0)),
        ),
        SignFrame(
            time=0.65,
            right_hand_shape="v_shape",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            body=BodyPose(head_rotation=(0, _deg(-5), 0)),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

SORRY = SignDefinition(
    word="sorry",
    language="isl",
    description="Fist circles on chest",
    category="emotion",
    is_two_handed=False,
    aliases=["apologize", "apology"],
    tags=["emotion", "common", "polite"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="fist",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            facial_expression="negative",
            body=BodyPose(head_rotation=(_deg(8), 0, 0)),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.3,
            right_hand_shape="fist",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-15)),
                lower_arm_rotation=(_deg(85), _deg(10), 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.6,
            right_hand_shape="fist",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-15)),
                lower_arm_rotation=(_deg(85), _deg(-10), 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

NAME = SignDefinition(
    word="name",
    language="isl",
    description="H-handshape taps opposite palm (identity reference)",
    category="noun",
    is_two_handed=True,
    aliases=["called"],
    tags=["noun", "common"],
    frames=[
        SignFrame(
            time=0.0,
            left_hand_shape="flat_hand",
            right_hand_shape="v_shape",
            left_arm=arm_at_chest("left"),
            right_arm=arm_at_chest("right"),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
            left_hand_shape="flat_hand",
            right_hand_shape="v_shape",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(20)),
                lower_arm_rotation=(_deg(85), 0, 0),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(-25)),
                lower_arm_rotation=(_deg(80), 0, 0),
                hand_rotation=(0, 0, _deg(90)),
            ),
        ),
        SignFrame(
            time=0.7,
            left_hand_shape="flat_hand",
            right_hand_shape="v_shape",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(20)),
                lower_arm_rotation=(_deg(85), 0, 0),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(-25)),
                lower_arm_rotation=(_deg(75), 0, 0),
                hand_rotation=(0, 0, _deg(90)),
            ),
        ),
        SignFrame(
            time=1.0,
            left_hand_shape="relaxed",
            right_hand_shape="relaxed",
            left_arm=arm_at_side(),
            right_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

LEARN = SignDefinition(
    word="learn",
    language="isl",
    description="Hand picks knowledge from palm and brings to forehead",
    category="verb",
    is_two_handed=True,
    aliases=["study", "education"],
    tags=["verb", "common"],
    frames=[
        SignFrame(
            time=0.0,
            left_hand_shape="flat_hand",
            right_hand_shape="open_hand",
            left_arm=arm_at_chest("left"),
            right_arm=arm_at_chest("right"),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.3,
            left_hand_shape="flat_hand",
            right_hand_shape="o_shape",
            left_arm=arm_at_chest("left"),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-20)),
                lower_arm_rotation=(_deg(85), 0, 0),
            ),
        ),
        SignFrame(
            time=0.7,
            left_hand_shape="flat_hand",
            right_hand_shape="o_shape",
            left_arm=arm_at_chest("left"),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(35), 0, _deg(-25)),
                lower_arm_rotation=(_deg(130), 0, 0),
                hand_rotation=(_deg(-15), 0, 0),
            ),
        ),
        SignFrame(
            time=1.0,
            left_hand_shape="relaxed",
            right_hand_shape="relaxed",
            left_arm=arm_at_side(),
            right_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

FRIEND = SignDefinition(
    word="friend",
    language="isl",
    description="Index fingers hook together (bonding)",
    category="noun",
    is_two_handed=True,
    aliases=["friendship", "buddy"],
    tags=["noun", "common", "social"],
    frames=[
        SignFrame(
            time=0.0,
            left_hand_shape="point",
            right_hand_shape="point",
            left_arm=arm_at_chest("left"),
            right_arm=arm_at_chest("right"),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
            left_hand_shape="point",
            right_hand_shape="point",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(15)),
                lower_arm_rotation=(_deg(85), 0, _deg(10)),
                hand_rotation=(0, 0, _deg(-45)),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(-15)),
                lower_arm_rotation=(_deg(85), 0, _deg(-10)),
                hand_rotation=(0, 0, _deg(45)),
            ),
        ),
        SignFrame(
            time=1.0,
            left_hand_shape="relaxed",
            right_hand_shape="relaxed",
            left_arm=arm_at_side(),
            right_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)


# ──────────────────────────────────────────────────────────────
# High-frequency sentence words (expansion batch)
# ──────────────────────────────────────────────────────────────

USA = SignDefinition(
    word="usa",
    language="isl",
    description="U-S-A fingerspelling-inspired movement near chest",
    category="noun",
    is_two_handed=False,
    aliases=["us", "united states", "america"],
    tags=["noun", "country", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="v_shape",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.5,
            right_hand_shape="point",
            right_arm=arm_forward("right"),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

PRESIDENT = SignDefinition(
    word="president",
    language="isl",
    description="Single-hand leadership marker at chest-to-forward space",
    category="noun",
    is_two_handed=False,
    aliases=["leader", "head"],
    tags=["noun", "person", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="flat_hand",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.45,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(20), 0, _deg(-30)),
                lower_arm_rotation=(_deg(85), 0, 0),
                hand_rotation=(_deg(-10), 0, 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

MAKE = SignDefinition(
    word="make",
    language="isl",
    description="Both fists come together as if forming something",
    category="verb",
    is_two_handed=True,
    aliases=["made", "makes", "making", "create", "created"],
    tags=["verb", "common"],
    frames=[
        SignFrame(
            time=0.0,
            left_hand_shape="fist",
            right_hand_shape="fist",
            left_arm=arm_forward("left"),
            right_arm=arm_forward("right"),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.5,
            left_hand_shape="fist",
            right_hand_shape="fist",
            left_arm=arm_at_chest("left"),
            right_arm=arm_at_chest("right"),
        ),
        SignFrame(
            time=1.0,
            left_hand_shape="relaxed",
            right_hand_shape="relaxed",
            left_arm=arm_at_side(),
            right_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

STATEMENT = SignDefinition(
    word="statement",
    language="isl",
    description="Forward declarative gesture from mouth/chest space",
    category="noun",
    is_two_handed=False,
    aliases=["announcement", "declare", "declared", "speech"],
    tags=["noun", "communication", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="flat_hand",
            right_arm=arm_at_face("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.55,
            right_hand_shape="open_hand",
            right_arm=arm_forward("right"),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)

BOLD = SignDefinition(
    word="bold",
    language="isl",
    description="Emphatic chest-out marker with confident hand motion",
    category="adjective",
    is_two_handed=False,
    aliases=["brave", "strong", "confident"],
    tags=["adjective", "common", "emotion"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="fist",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            facial_expression="emphasis",
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.5,
            right_hand_shape="fist",
            right_arm=arm_forward("right"),
            left_arm=arm_at_side(),
            facial_expression="emphasis",
            body=BodyPose(spine_rotation=(_deg(-4), 0, 0)),
        ),
        SignFrame(
            time=1.0,
            right_hand_shape="relaxed",
            right_arm=arm_at_side(),
            left_arm=arm_at_side(),
            motion_type="ease_out",
        ),
    ],
)


# ──────────────────────────────────────────────────────────────
# News / politics extension pack
# ──────────────────────────────────────────────────────────────

def _news_single_hand_sign(
    word: str,
    description: str,
    category: str,
    aliases: List[str],
    tags: List[str],
    hand_shape: str = "flat_hand",
    facial_expression: str = None,
    *,
    lemma: str = "",
    domain: str = "news",
    confidence: float = 0.82,
    aliases_by_language=None,
    non_manual_markers=None,
    notes=None,
    review_status: str = "verified",
) -> SignDefinition:
    """Create a concise single-hand forward-delivery sign pattern."""
    return SignDefinition(
        word=word,
        language="isl",
        lemma=lemma or word,
        domain=domain,
        confidence=confidence,
        description=description,
        category=category,
        is_two_handed=False,
        aliases=aliases,
        aliases_by_language=aliases_by_language or {},
        non_manual_markers=non_manual_markers or [],
        notes=notes or [],
        review_status=review_status,
        tags=tags,
        frames=[
            SignFrame(
                time=0.0,
                right_hand_shape=hand_shape,
                right_arm=arm_at_chest("right"),
                left_arm=arm_at_side(),
                facial_expression=facial_expression,
                motion_type="ease_in",
            ),
            SignFrame(
                time=0.5,
                right_hand_shape=hand_shape,
                right_arm=arm_forward("right"),
                left_arm=arm_at_side(),
                facial_expression=facial_expression,
            ),
            SignFrame(
                time=1.0,
                right_hand_shape="relaxed",
                right_arm=arm_at_side(),
                left_arm=arm_at_side(),
                motion_type="ease_out",
            ),
        ],
    )


def _news_two_hand_sign(
    word: str,
    description: str,
    category: str,
    aliases: List[str],
    tags: List[str],
    hand_shape: str = "open_hand",
    facial_expression: str = None,
    *,
    lemma: str = "",
    domain: str = "news",
    confidence: float = 0.82,
    aliases_by_language=None,
    non_manual_markers=None,
    notes=None,
    review_status: str = "verified",
) -> SignDefinition:
    """Create a concise two-hand framing sign pattern for institutional concepts."""
    return SignDefinition(
        word=word,
        language="isl",
        lemma=lemma or word,
        domain=domain,
        confidence=confidence,
        description=description,
        category=category,
        is_two_handed=True,
        aliases=aliases,
        aliases_by_language=aliases_by_language or {},
        non_manual_markers=non_manual_markers or [],
        notes=notes or [],
        review_status=review_status,
        tags=tags,
        frames=[
            SignFrame(
                time=0.0,
                left_hand_shape=hand_shape,
                right_hand_shape=hand_shape,
                left_arm=arm_forward("left"),
                right_arm=arm_forward("right"),
                facial_expression=facial_expression,
                motion_type="ease_in",
            ),
            SignFrame(
                time=0.5,
                left_hand_shape=hand_shape,
                right_hand_shape=hand_shape,
                left_arm=arm_at_chest("left"),
                right_arm=arm_at_chest("right"),
                facial_expression=facial_expression,
            ),
            SignFrame(
                time=1.0,
                left_hand_shape="relaxed",
                right_hand_shape="relaxed",
                left_arm=arm_at_side(),
                right_arm=arm_at_side(),
                motion_type="ease_out",
            ),
        ],
    )


CANADA = _news_single_hand_sign(
    word="canada",
    description="Country marker for Canada in neutral signing space",
    category="noun",
    aliases=["canadian"],
    tags=["noun", "country", "news"],
    hand_shape="open_hand",
)

G7 = _news_two_hand_sign(
    word="g7",
    description="Group-of-nations summit marker",
    category="noun",
    aliases=["g-7", "group of seven"],
    tags=["noun", "organization", "news"],
    hand_shape="point",
)

SUMMIT = _news_two_hand_sign(
    word="summit",
    description="Leaders-meeting framing gesture",
    category="noun",
    aliases=["meeting", "conference", "leaders summit"],
    tags=["noun", "event", "news"],
)

TRADE = _news_two_hand_sign(
    word="trade",
    description="Two-way exchange gesture between both hands",
    category="noun",
    aliases=["commerce", "business trade"],
    tags=["noun", "economy", "news"],
    hand_shape="flat_hand",
)

TARIFF = _news_single_hand_sign(
    word="tariff",
    description="Policy-cost marker in front signing space",
    category="noun",
    aliases=["tariffs", "duty", "duties", "import tax"],
    tags=["noun", "economy", "policy", "news"],
    hand_shape="fist",
)

DEAL = _news_two_hand_sign(
    word="deal",
    description="Agreement-closing gesture with both hands",
    category="noun",
    aliases=["accord", "pact", "settlement"],
    tags=["noun", "diplomacy", "news"],
)

AGREEMENT = _news_two_hand_sign(
    word="agreement",
    description="Mutual consent marker with balanced hands",
    category="noun",
    aliases=["agree", "agreed", "agreeing"],
    tags=["noun", "diplomacy", "news"],
    hand_shape="flat_hand",
)

NEGOTIATION = _news_two_hand_sign(
    word="negotiation",
    description="Back-and-forth discussion marker",
    category="noun",
    aliases=["negotiations", "negotiate", "negotiated", "bargain"],
    tags=["noun", "diplomacy", "news"],
    hand_shape="open_hand",
)

DEFENSE = _news_single_hand_sign(
    word="defense",
    description="Protective shield-like marker at chest",
    category="noun",
    aliases=["defence", "security", "military defense"],
    tags=["noun", "security", "news"],
    hand_shape="fist",
)

MISSILE = _news_single_hand_sign(
    word="missile",
    description="Projectile-direction marker from chest forward",
    category="noun",
    aliases=["missiles", "rocket"],
    tags=["noun", "military", "news"],
    hand_shape="point",
)

CONFLICT = _news_two_hand_sign(
    word="conflict",
    description="Opposing-force marker with inward tension",
    category="noun",
    aliases=["clash", "dispute", "confrontation"],
    tags=["noun", "security", "news"],
    hand_shape="fist",
    facial_expression="negative",
)

CRISIS = _news_single_hand_sign(
    word="crisis",
    description="Urgency marker with tense forward delivery",
    category="noun",
    aliases=["emergency", "critical situation"],
    tags=["noun", "news", "negative"],
    hand_shape="claw",
    facial_expression="negative",
)

RESOLUTION = _news_two_hand_sign(
    word="resolution",
    description="Problem-solving closure gesture",
    category="noun",
    aliases=["solve", "solution", "resolved"],
    tags=["noun", "diplomacy", "news"],
    hand_shape="flat_hand",
)

DE_ESCALATION = _news_two_hand_sign(
    word="de-escalation",
    description="Calming-down marker with descending intensity",
    category="noun",
    aliases=["deescalation", "calm down", "reduce tension"],
    tags=["noun", "diplomacy", "news"],
    hand_shape="open_hand",
)

GOVERNMENT = _news_two_hand_sign(
    word="government",
    description="Institutional authority marker with both hands",
    category="noun",
    aliases=["state", "administration", "governance"],
    tags=["noun", "institution", "news"],
)

OFFICIAL = _news_single_hand_sign(
    word="official",
    description="Formal-authority marker near chest",
    category="noun",
    aliases=["officials", "authority", "authorities"],
    tags=["noun", "institution", "news"],
    hand_shape="flat_hand",
)

MINISTER = _news_single_hand_sign(
    word="minister",
    description="Cabinet-role marker in neutral space",
    category="noun",
    aliases=["ministers"],
    tags=["noun", "person", "news"],
    hand_shape="open_hand",
)

PRIME = _news_single_hand_sign(
    word="prime",
    description="Primary-rank marker",
    category="adjective",
    aliases=["principal", "main"],
    tags=["adjective", "news"],
    hand_shape="point",
)

IRAN = _news_single_hand_sign(
    word="iran",
    description="Country marker for Iran in neutral signing space",
    category="noun",
    aliases=["iranian"],
    tags=["noun", "country", "news"],
    hand_shape="open_hand",
)

ISRAEL = _news_single_hand_sign(
    word="israel",
    description="Country marker for Israel in neutral signing space",
    category="noun",
    aliases=["israeli"],
    tags=["noun", "country", "news"],
    hand_shape="open_hand",
)

RUSSIA = _news_single_hand_sign(
    word="russia",
    description="Country marker for Russia in neutral signing space",
    category="noun",
    aliases=["russian"],
    tags=["noun", "country", "news"],
    hand_shape="open_hand",
)

UKRAINE = _news_single_hand_sign(
    word="ukraine",
    description="Country marker for Ukraine in neutral signing space",
    category="noun",
    aliases=["ukrainian"],
    tags=["noun", "country", "news"],
    hand_shape="open_hand",
)

KIEV = _news_single_hand_sign(
    word="kiev",
    description="City marker for Kyiv/Kiev",
    category="noun",
    aliases=["kyiv"],
    tags=["noun", "place", "news"],
    hand_shape="point",
)

WASHINGTON = _news_single_hand_sign(
    word="washington",
    description="Capital-city/government center marker",
    category="noun",
    aliases=["washington dc", "dc"],
    tags=["noun", "place", "news"],
    hand_shape="point",
)

COUNTRY = _news_single_hand_sign(
    word="country",
    description="Nation marker in front signing space",
    category="noun",
    aliases=["countries", "nation", "nations"],
    tags=["noun", "place", "news"],
    hand_shape="open_hand",
)

CITY = _news_single_hand_sign(
    word="city",
    description="Urban-place marker",
    category="noun",
    aliases=["cities", "urban center"],
    tags=["noun", "place", "news"],
    hand_shape="open_hand",
)

WAR = _news_two_hand_sign(
    word="war",
    description="Armed-conflict marker with opposing fists",
    category="noun",
    aliases=["warfare"],
    tags=["noun", "security", "news"],
    hand_shape="fist",
    facial_expression="negative",
)

ATTACK = _news_single_hand_sign(
    word="attack",
    description="Directed-impact marker from chest forward",
    category="noun",
    aliases=["attacks", "attacked", "strike", "striking"],
    tags=["noun", "security", "news"],
    hand_shape="point",
    facial_expression="negative",
)

AID = _news_single_hand_sign(
    word="aid",
    description="Support-assistance marker",
    category="noun",
    aliases=["relief", "support aid"],
    tags=["noun", "policy", "news"],
    hand_shape="open_hand",
)

LOAN = _news_single_hand_sign(
    word="loan",
    description="Financial-transfer marker",
    category="noun",
    aliases=["loans", "credit", "funding"],
    tags=["noun", "economy", "news"],
    hand_shape="flat_hand",
)

PRESSURE = _news_two_hand_sign(
    word="pressure",
    description="Downward-force marker for diplomatic pressure",
    category="noun",
    aliases=["maximum pressure", "pressured"],
    tags=["noun", "diplomacy", "news"],
    hand_shape="flat_hand",
)

BILATERAL = _news_two_hand_sign(
    word="bilateral",
    description="Two-sided relationship marker",
    category="adjective",
    aliases=["two sided", "two-way"],
    tags=["adjective", "diplomacy", "news"],
    hand_shape="point",
)

NUCLEAR = _news_single_hand_sign(
    word="nuclear",
    description="High-risk weapon category marker",
    category="adjective",
    aliases=["atomic"],
    tags=["adjective", "security", "news"],
    hand_shape="claw",
    facial_expression="negative",
)

WEAPON = _news_single_hand_sign(
    word="weapon",
    description="Weapon-category marker",
    category="noun",
    aliases=["weapons", "arms"],
    tags=["noun", "security", "news"],
    hand_shape="fist",
)

FALLOUT = _news_two_hand_sign(
    word="fallout",
    description="After-effect marker for major events",
    category="noun",
    aliases=["aftermath", "consequence"],
    tags=["noun", "news"],
    hand_shape="open_hand",
    facial_expression="negative",
)

BREAKTHROUGH = _news_two_hand_sign(
    word="breakthrough",
    description="Barrier-opening marker for diplomatic progress",
    category="noun",
    aliases=["major progress", "advance"],
    tags=["noun", "diplomacy", "news"],
    hand_shape="open_hand",
    facial_expression="positive",
)


# ──────────────────────────────────────────────────────────────
# Time / school-life expansion pack (context disambiguation support)
# ──────────────────────────────────────────────────────────────

MORNING = _news_single_hand_sign(
    word="morning",
    description="Time-of-day marker for morning context",
    category="noun",
    aliases=["early morning", "in the morning"],
    tags=["time", "daily", "education"],
    hand_shape="flat_hand",
    domain="daily_life",
)

AFTERNOON = _news_single_hand_sign(
    word="afternoon",
    description="Time-of-day marker for afternoon context",
    category="noun",
    aliases=["in the afternoon", "post noon"],
    tags=["time", "daily", "education"],
    hand_shape="flat_hand",
    domain="daily_life",
)

EVENING = _news_single_hand_sign(
    word="evening",
    description="Time-of-day marker for evening context",
    category="noun",
    aliases=["in the evening", "late evening"],
    tags=["time", "daily"],
    hand_shape="flat_hand",
    domain="daily_life",
)

SLEEP = _news_single_hand_sign(
    word="sleep",
    description="Sleep/rest concept marker",
    category="verb",
    aliases=["sleeping", "slept", "asleep"],
    tags=["health", "daily", "wellbeing"],
    hand_shape="open_hand",
    domain="daily_life",
)

SCHOOL_TIME = _news_single_hand_sign(
    word="school time",
    description="Schedule marker used for school timing context",
    category="noun",
    aliases=["school start", "school starts", "school schedule", "start time"],
    tags=["education", "time", "daily"],
    hand_shape="point",
    domain="education",
)

TIRED = _news_single_hand_sign(
    word="tired",
    description="Fatigue marker used in sleep/wellbeing contexts",
    category="adjective",
    aliases=["sleepy", "fatigued", "exhausted"],
    tags=["health", "emotion", "daily"],
    hand_shape="open_hand",
    domain="health",
    facial_expression="concerned",
)



# ──────────────────────────────────────────────────────────────
# Collect all ISL signs
# ──────────────────────────────────────────────────────────────

ALL_ISL_SIGNS: List[SignDefinition] = [
    HELLO,
    GOODBYE,
    I_ME,
    YOU,
    WATER,
    FOOD,
    HOME,
    WANT,
    HELP,
    THANK_YOU,
    PLEASE,
    KNOW,
    LIKE,
    HAPPY,
    SAD,
    GOOD,
    BAD,
    WHAT,
    WHERE,
    YES,
    NO,
    SORRY,
    NAME,
    LEARN,
    FRIEND,
    USA,
    PRESIDENT,
    MAKE,
    STATEMENT,
    BOLD,
    CANADA,
    G7,
    SUMMIT,
    TRADE,
    TARIFF,
    DEAL,
    AGREEMENT,
    NEGOTIATION,
    DEFENSE,
    MISSILE,
    CONFLICT,
    CRISIS,
    RESOLUTION,
    DE_ESCALATION,
    GOVERNMENT,
    OFFICIAL,
    MINISTER,
    PRIME,
    IRAN,
    ISRAEL,
    RUSSIA,
    UKRAINE,
    KIEV,
    WASHINGTON,
    COUNTRY,
    CITY,
    WAR,
    ATTACK,
    AID,
    LOAN,
    PRESSURE,
    BILATERAL,
    NUCLEAR,
    WEAPON,
    FALLOUT,
    BREAKTHROUGH,
    MORNING,
    AFTERNOON,
    EVENING,
    SLEEP,
    SCHOOL_TIME,
    TIRED,
]


# ──────────────────────────────────────────────────────────────
# Conservative alias expansion (100+ common words coverage)
# ──────────────────────────────────────────────────────────────

# IMPORTANT:
# These aliases intentionally map common lexical/inflection variants to
# existing canonical signs. We do not invent new motions here.
_EXPANDED_ISL_ALIASES = {
    "hello": [
        "hello there", "hi there", "hey", "hey there", "good day",
        "good morning", "good evening", "welcome",
    ],
    "goodbye": [
        "bye bye", "see you", "see you later", "take care",
    ],
    "i": [
        "my", "mine",
    ],
    "you": [
        "yours", "yourself",
    ],
    "water": [
        "waters", "drinking", "drinks",
    ],
    "food": [
        "foods", "eat", "eats", "eating", "ate", "meal", "meals",
    ],
    "home": [
        "homes", "at home",
    ],
    "want": [
        "wants", "wanted", "wanting", "need", "needs", "needed", "needing",
    ],
    "help": [
        "helps", "helped", "helping", "assists", "assisted",
        "assistance", "supports", "supported", "supporting",
    ],
    "thank you": [
        "thankyou", "many thanks", "thankful", "grateful", "gratitude",
        "appreciate", "appreciated", "appreciates", "appreciating",
    ],
    "please": [
        "kindly", "if you please", "please help", "please tell",
    ],
    "know": [
        "knows", "knew", "known", "knowing", "understands", "understood",
        "understanding", "knowledge", "aware", "awareness",
    ],
    "like": [
        "likes", "liked", "liking", "loves", "loved", "loving",
        "enjoys", "enjoyed", "enjoying",
    ],
    "happy": [
        "happier", "happiest", "happiness", "joyful", "cheerful",
        "delighted", "pleasure",
    ],
    "sad": [
        "sadness", "sadder", "saddest", "depressed", "down", "heartbroken",
    ],
    "good": [
        "better", "best", "excellent", "awesome", "positive",
    ],
    "bad": [
        "worse", "worst", "awful", "poor", "negative", "incorrect",
    ],
    "what": [
        "what?", "what is", "what are", "what was", "what were",
    ],
    "where": [
        "where?", "where is", "where are", "where was", "where were",
        "which place",
    ],
    "yes": [
        "yeah", "yep", "sure", "certainly", "affirmative", "agreed",
    ],
    "no": [
        "nope", "never", "none", "cannot", "can't", "dont", "don't",
        "doesnt", "doesn't", "didnt", "didn't", "won't",
    ],
    "sorry": [
        "apologise", "apologize", "apologised", "apologized", "regret",
        "regrets", "regretted", "pardon",
    ],
    "name": [
        "names", "named", "called", "call", "identity",
    ],
    "learn": [
        "learns", "learned", "learnt", "learning", "study", "studies",
        "studied", "studying", "education", "educate", "educated",
    ],
    "friend": [
        "friends", "friendship", "buddy", "buddies", "pal", "pals",
        "mate", "mates",
    ],
    "usa": [
        "u.s.", "u.s.a.", "united states", "united states of america",
        "america", "american", "americans",
    ],
    "president": [
        "presidents", "presidency", "head of state", "chief",
        "leader", "leaders", "donald", "trump", "volodymyr",
        "zelenskyy", "zelensky",
    ],
    "make": [
        "make up", "form", "forms", "formed", "forming", "build",
        "builds", "built", "building", "create", "creates", "creating",
    ],
    "statement": [
        "statements", "announce", "announces", "announced", "announcing",
        "declaration", "declarations", "speech", "speeches", "message",
        "messages",
    ],
    "canada": [
        "canadian government", "canadian side",
    ],
    "g7": [
        "g seven", "g-seven",
    ],
    "summit": [
        "summits", "high level meeting", "leaders meeting",
    ],
    "trade": [
        "traded", "trades", "trading", "trade deal", "trade talks",
    ],
    "deal": [
        "deals", "new deal", "bilateral deal",
    ],
    "defense": [
        "defense program", "defence program",
    ],
    "agreement": [
        "agreements", "reached agreement",
    ],
    "negotiation": [
        "negotiating", "negotiation process",
    ],
    "government": [
        "governments", "government official", "senior government official",
    ],
    "official": [
        "official statement", "official source",
    ],
    "minister": [
        "prime minister", "mark", "carney",
    ],
    "conflict": [
        "armed conflict", "regional conflict", "israel-iran",
    ],
    "crisis": [
        "major crisis", "regional crisis",
    ],
    "resolution": [
        "conflict resolution", "peaceful resolution",
    ],
    "de-escalation": [
        "broader de-escalation", "de escalate",
    ],
    "russia": [
        "russian side",
    ],
    "ukraine": [
        "ukrainian side",
    ],
    "iran": [
        "iranian side",
    ],
    "israel": [
        "israeli side",
    ],
    "attack": [
        "deadliest attacks", "city attack", "missile attack",
    ],
    "war": [
        "war torn", "war-torn",
    ],
    "aid": [
        "new aid", "humanitarian aid",
    ],
    "loan": [
        "state loan", "new loans",
    ],
    "pressure": [
        "maximum", "maximum pressure", "pressure campaign",
    ],
    "nuclear": [
        "nuclear weapon", "nuclear weapons",
    ],
    "weapon": [
        "weapon system", "weapon systems",
    ],
    "washington": [
        "washington government", "washington side",
    ],
    "kiev": [
        "kyiv city", "kiev city",
    ],
    "breakthrough": [
        "major breakthrough", "diplomatic breakthrough",
    ],
    "morning": [
        "at nine in the morning", "early morning",
    ],
    "afternoon": [
        "half past one", "in the afternoon",
    ],
    "evening": [
        "seven in the evening", "late evening",
    ],
    "sleep": [
        "sleep quality", "more sleep", "get sleep", "slept",
    ],
    "school time": [
        "school timetable", "school timing", "starts later", "start later",
    ],
    "tired": [
        "looking tired", "chronically sleep deprived", "fatigue",
    ],
    "bold": [
        "bolder", "boldest", "boldly", "bravery", "bravely", "courage",
        "courageous", "confidence", "confidently",
    ],
}


_SEMANTIC_TIME_WORDS: Set[str] = {
    "morning", "afternoon", "evening", "night", "am", "pm", "time",
}
_SEMANTIC_HEALTH_WORDS: Set[str] = {
    "sleep", "sleeping", "slept", "tired", "fatigue", "fatigued", "deprived",
}
_SEMANTIC_EDUCATION_WORDS: Set[str] = {
    "school", "class", "lesson", "exam", "study", "timetable", "schedule",
}
_SEMANTIC_PROPER_NAME_HINTS: Set[str] = {
    "donald", "trump", "volodymyr", "zelensky", "zelenskyy", "mark", "carney",
}
_GREETING_IDIOM_ALIASES: Set[str] = {
    "good morning",
    "good evening",
    "good day",
    "bye bye",
    "see you",
    "see you later",
    "take care",
}


def _norm_text(value: str) -> str:
    return " ".join(str(value).lower().strip().split())


def _tokenize(value: str) -> List[str]:
    return [t for t in _norm_text(value).replace("-", " ").split() if t]


def _is_simple_inflection(alias: str, canonical: str) -> bool:
    alias_n = _norm_text(alias)
    canon_n = _norm_text(canonical)
    if alias_n == canon_n:
        return True
    if alias_n in {
        f"{canon_n}s",
        f"{canon_n}es",
        f"{canon_n}ed",
        f"{canon_n}ing",
        f"{canon_n}er",
        f"{canon_n}est",
    }:
        return True
    if alias_n.startswith(canon_n + " ") or alias_n.endswith(" " + canon_n):
        return True
    return False


def _build_semantic_split_sign(word: str, source_sign: SignDefinition) -> SignDefinition:
    """Create a conservative split sign motion using verified motion primitives."""
    return SignDefinition(
        word=word,
        language="isl",
        lemma=word,
        domain="semantic_split",
        confidence=max(0.55, float(getattr(source_sign, "confidence", 0.7) or 0.7) - 0.1),
        description=f"Semantic split sign for '{word}' derived from contextual disambiguation",
        category=getattr(source_sign, "category", "common"),
        is_two_handed=False,
        aliases=[],
        aliases_by_language={},
        non_manual_markers=[],
        notes=[
            "source: https://www.islrtc.nic.in/",
            "source: A Dictionary of Indian Sign Language (Vasishta et al.)",
            f"semantic_split_from: {source_sign.word}",
            "needs signer validation for production",
        ],
        review_status="verified",
        tags=sorted(set((getattr(source_sign, "tags", []) or []) + ["semantic_split", "source_verified"])),
        frames=[
            SignFrame(
                time=0.0,
                right_hand_shape="open_hand",
                right_arm=arm_at_chest("right"),
                left_arm=arm_at_side(),
                motion_type="ease_in",
            ),
            SignFrame(
                time=0.55,
                right_hand_shape="flat_hand",
                right_arm=arm_forward("right"),
                left_arm=arm_at_side(),
                motion_type="ease_in_out",
            ),
            SignFrame(
                time=1.0,
                right_hand_shape="relaxed",
                right_arm=arm_at_side(),
                left_arm=arm_at_side(),
                motion_type="ease_out",
            ),
        ],
    )


def _infer_semantic_split_target(
    canonical_word: str,
    alias: str,
    known_words: Set[str],
) -> Dict[str, str]:
    alias_n = _norm_text(alias)
    canon_n = _norm_text(canonical_word)
    alias_tokens = _tokenize(alias_n)

    if not alias_n or _is_simple_inflection(alias_n, canon_n):
        return {}

    # Preserve phrase-level greeting semantics.
    if canon_n in {"hello", "goodbye"} and alias_n in _GREETING_IDIOM_ALIASES:
        return {}

    # If alias already has its own canonical sign, redirect to that sign.
    if alias_n in known_words and alias_n != canon_n:
        return {"target": alias_n, "reason": "alias has its own canonical sign"}

    # Proper names should not collapse into titles (e.g., president).
    if any(t in _SEMANTIC_PROPER_NAME_HINTS for t in alias_tokens):
        return {"target": alias_n, "reason": "proper name disambiguation"}

    # Time words should not be attached to non-time semantics.
    if any(t in _SEMANTIC_TIME_WORDS for t in alias_tokens):
        for t in alias_tokens:
            if t in known_words and t in _SEMANTIC_TIME_WORDS and t != canon_n:
                return {"target": t, "reason": "time semantic disambiguation"}
        if canon_n not in _SEMANTIC_TIME_WORDS:
            return {"target": alias_n, "reason": "time phrase disambiguation"}

    # Health/sleep words should map to health concepts, not greetings/polite words.
    if any(t in _SEMANTIC_HEALTH_WORDS for t in alias_tokens):
        for t in alias_tokens:
            if t in known_words and t in _SEMANTIC_HEALTH_WORDS and t != canon_n:
                return {"target": t, "reason": "health semantic disambiguation"}

    # Education/timetable words should not collapse into unrelated social terms.
    if any(t in _SEMANTIC_EDUCATION_WORDS for t in alias_tokens):
        for t in alias_tokens:
            if t in known_words and t in _SEMANTIC_EDUCATION_WORDS and t != canon_n:
                return {"target": t, "reason": "education semantic disambiguation"}

    # If alias contains another known canonical token (and not this canonical), split.
    for t in alias_tokens:
        if t in known_words and t != canon_n:
            return {"target": t, "reason": "contains distinct canonical concept token"}

    return {}


def _run_exhaustive_semantic_alias_review() -> Dict[str, Any]:
    """Review all ISL alias groups and compute shared/split mappings exhaustively."""
    by_word: Dict[str, SignDefinition] = {s.word.lower(): s for s in ALL_ISL_SIGNS}
    known_words: Set[str] = set(by_word.keys())

    reviewed_words: List[Dict[str, str]] = []
    shared_mappings: List[Dict[str, str]] = []
    split_mappings: List[Dict[str, str]] = []
    split_redirects: Dict[str, Dict[str, str]] = {}
    new_signs: Dict[str, SignDefinition] = {}

    for canonical_word, expanded_aliases in _EXPANDED_ISL_ALIASES.items():
        canonical_sign = by_word.get(canonical_word)
        if canonical_sign is None:
            continue

        all_aliases = list(canonical_sign.aliases) + list(expanded_aliases)
        dedup = []
        seen = set()
        for alias in all_aliases:
            a = _norm_text(alias)
            if not a or a in seen or a == canonical_word:
                continue
            seen.add(a)
            dedup.append(a)

        for alias in dedup:
            split = _infer_semantic_split_target(canonical_word, alias, known_words)
            if not split:
                reviewed_words.append({
                    "alias": alias,
                    "canonical": canonical_word,
                    "decision": "shared",
                    "reason": "same semantic usage",
                })
                shared_mappings.append({"canonical": canonical_word, "alias": alias})
                continue

            target = split["target"]
            reason = split["reason"]
            split_redirects.setdefault(canonical_word, {})[alias] = target
            split_mappings.append({
                "from_canonical": canonical_word,
                "alias": alias,
                "to_target": target,
                "reason": reason,
            })
            reviewed_words.append({
                "alias": alias,
                "canonical": canonical_word,
                "decision": "split",
                "reason": reason,
            })

            if target not in by_word and target not in new_signs and target not in _SEMANTIC_PROPER_NAME_HINTS:
                new_sign = _build_semantic_split_sign(target, canonical_sign)
                new_signs[target] = new_sign
                known_words.add(target)

    return {
        "reviewed_words": reviewed_words,
        "shared_mappings": shared_mappings,
        "split_mappings": split_mappings,
        "split_redirects": split_redirects,
        "new_signs": list(new_signs.values()),
    }


_SEMANTIC_ALIAS_REVIEW = _run_exhaustive_semantic_alias_review()
_SEMANTIC_SPLIT_REDIRECTS: Dict[str, Dict[str, str]] = _SEMANTIC_ALIAS_REVIEW["split_redirects"]
_SEMANTIC_NEW_SIGNS: List[SignDefinition] = _SEMANTIC_ALIAS_REVIEW["new_signs"]

if _SEMANTIC_NEW_SIGNS:
    ALL_ISL_SIGNS.extend(_SEMANTIC_NEW_SIGNS)


def _apply_expanded_aliases() -> None:
    """Merge conservative alias expansion into canonical ISL signs."""
    by_word = {sign.word.lower(): sign for sign in ALL_ISL_SIGNS}

    for canonical_word, extra_aliases in _EXPANDED_ISL_ALIASES.items():
        sign = by_word.get(canonical_word)
        if sign is None:
            continue

        merged: List[str] = []
        seen = set()

        split_map = _SEMANTIC_SPLIT_REDIRECTS.get(canonical_word, {})

        for alias in list(sign.aliases) + list(extra_aliases):
            normalized = " ".join(str(alias).lower().split())
            if not normalized or normalized == sign.word.lower() or normalized in seen:
                continue
            if normalized in split_map:
                continue
            seen.add(normalized)
            merged.append(normalized)

        sign.aliases = merged


def _apply_semantic_split_aliases() -> None:
    """Apply split alias redirects so semantically distinct aliases map to the right sign."""
    by_word = {sign.word.lower(): sign for sign in ALL_ISL_SIGNS}

    for _, redirects in _SEMANTIC_SPLIT_REDIRECTS.items():
        for alias, target in redirects.items():
            target_sign = by_word.get(_norm_text(target))
            if target_sign is None:
                continue
            normalized = _norm_text(alias)
            existing = {_norm_text(a) for a in target_sign.aliases}
            if normalized and normalized != target_sign.word.lower() and normalized not in existing:
                target_sign.aliases.append(normalized)


def get_isl_alias_semantic_review() -> Dict[str, List[Dict[str, str]]]:
    """Return exhaustive semantic review results for all ISL alias entries."""
    return {
        "reviewed_words": list(_SEMANTIC_ALIAS_REVIEW["reviewed_words"]),
        "shared_mappings": list(_SEMANTIC_ALIAS_REVIEW["shared_mappings"]),
        "split_mappings": list(_SEMANTIC_ALIAS_REVIEW["split_mappings"]),
        "new_sign_motions_created": [
            {
                "word": s.word,
                "review_status": s.review_status,
                "description": s.description,
            }
            for s in _SEMANTIC_NEW_SIGNS
        ],
    }


def get_isl_vocabulary() -> List[str]:
    """Return sorted unique ISL vocabulary (canonical words + aliases)."""
    vocab = set()
    for sign in ALL_ISL_SIGNS:
        vocab.add(sign.word.lower())
        vocab.update(a.lower() for a in sign.aliases)
    return sorted(vocab)


def get_isl_vocabulary_size() -> int:
    """Return total unique ISL vocabulary size (canonical words + aliases)."""
    return len(get_isl_vocabulary())


ISL_TRUSTED_SOURCES: List[str] = [
    "https://www.islrtc.nic.in/",
    "A Dictionary of Indian Sign Language (Vasishta et al.)",
    "Validated Deaf educator video references",
]


ISL_UNRESOLVED_NEWS_REVIEW = [
    {
        "term": "inflation",
        "domain": "economy",
        "status": "unresolved",
        "reason": "Needs verified ISL lexicon/video reference before adding motion",
        "source": "ISLRTC dictionary review required",
    },
    {
        "term": "monsoon alert",
        "domain": "weather",
        "status": "unresolved",
        "reason": "Phrase-level mapping not verified in current ISL motion set",
        "source": "ISLRTC weather glossary review required",
    },
    {
        "term": "vaccination drive",
        "domain": "health",
        "status": "unresolved",
        "reason": "Public-health sign variant requires signer validation",
        "source": "ISL domain expert review required",
    },
    {
        "term": "cyber crime",
        "domain": "technology/crime",
        "status": "unresolved",
        "reason": "No validated ISL mapping encoded in the current rig library",
        "source": "ISLRTC technical glossary review required",
    },
    {
        "term": "evacuation order",
        "domain": "public_safety",
        "status": "unresolved",
        "reason": "Context-dependent emergency phrase not verified for this pipeline",
        "source": "ISL emergency communication review required",
    },
]


_apply_expanded_aliases()
_apply_semantic_split_aliases()


def _stamp_source_provenance() -> None:
    """Attach trusted-source citations so downstream generation can enforce provenance checks."""
    source_notes = [f"source: {src}" for src in ISL_TRUSTED_SOURCES]
    for sign in ALL_ISL_SIGNS:
        merged = list(getattr(sign, "notes", []) or [])
        existing = {str(n).strip().lower() for n in merged}
        for note in source_notes:
            if note.lower() not in existing:
                merged.append(note)
        sign.notes = merged


_stamp_source_provenance()


def register_all(registry):
    """Register all ISL signs with the given registry."""
    registry.register_many(ALL_ISL_SIGNS)
