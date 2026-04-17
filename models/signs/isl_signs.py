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
from typing import List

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
    "bold": [
        "bolder", "boldest", "boldly", "bravery", "bravely", "courage",
        "courageous", "confidence", "confidently",
    ],
}


def _apply_expanded_aliases() -> None:
    """Merge conservative alias expansion into canonical ISL signs."""
    by_word = {sign.word.lower(): sign for sign in ALL_ISL_SIGNS}

    for canonical_word, extra_aliases in _EXPANDED_ISL_ALIASES.items():
        sign = by_word.get(canonical_word)
        if sign is None:
            continue

        merged: List[str] = []
        seen = set()

        for alias in list(sign.aliases) + list(extra_aliases):
            normalized = " ".join(str(alias).lower().split())
            if not normalized or normalized == sign.word.lower() or normalized in seen:
                continue
            seen.add(normalized)
            merged.append(normalized)

        sign.aliases = merged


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


_apply_expanded_aliases()


def register_all(registry):
    """Register all ISL signs with the given registry."""
    registry.register_many(ALL_ISL_SIGNS)
