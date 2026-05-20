"""
American Sign Language (ASL) sign definitions — fallback vocabulary.

ASL serves as the fallback when a word is not found in the primary language
(ISL or BSL).  This file provides ~25 common ASL signs covering the same
core vocabulary.

References:
- Gallaudet University ASL dictionary
- Handspeak.com
- 'A Basic Course in American Sign Language' (Humphries et al.)

NOTE: These are approximated bone rotations.  For production quality the
values should be refined against reference video.
"""

import math
from typing import Dict, List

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
    return math.radians(d)


# ──────────────────────────────────────────────────────────────
# Greetings
# ──────────────────────────────────────────────────────────────

HELLO = SignDefinition(
    word="hello",
    language="asl",
    description="Hand salutes from forehead outward",
    category="greeting",
    is_two_handed=False,
    aliases=["hi", "greetings"],
    tags=["greeting", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(30), 0, _deg(-35)),
                lower_arm_rotation=(_deg(120), 0, 0),
                hand_rotation=(_deg(-10), 0, 0),
            ),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.5,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(30), 0, _deg(-50)),
                lower_arm_rotation=(_deg(80), 0, 0),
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

GOODBYE = SignDefinition(
    word="goodbye",
    language="asl",
    description="Open hand waves",
    category="greeting",
    is_two_handed=False,
    aliases=["bye"],
    tags=["greeting", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="open_hand",
            right_arm=arm_raised("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.25,
            right_hand_shape="open_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(0, 0, _deg(-70)),
                lower_arm_rotation=(_deg(30), _deg(20), 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.5,
            right_hand_shape="open_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(0, 0, _deg(-70)),
                lower_arm_rotation=(_deg(30), _deg(-20), 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.75,
            right_hand_shape="open_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(0, 0, _deg(-70)),
                lower_arm_rotation=(_deg(30), _deg(20), 0),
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
    language="asl",
    description="Point to self",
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
                upper_arm_rotation=(_deg(10), 0, _deg(-15)),
                lower_arm_rotation=(_deg(95), 0, _deg(25)),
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
    language="asl",
    description="Point forward",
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
# Nouns
# ──────────────────────────────────────────────────────────────

WATER = SignDefinition(
    word="water",
    language="asl",
    description="W-handshape taps chin (ASL water)",
    category="noun",
    is_two_handed=False,
    aliases=["drink"],
    tags=["noun", "common", "food"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="v_shape",
            right_arm=arm_at_face("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
            right_hand_shape="v_shape",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-30)),
                lower_arm_rotation=(_deg(115), 0, 0),
                hand_rotation=(_deg(-10), 0, _deg(20)),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.7,
            right_hand_shape="v_shape",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-30)),
                lower_arm_rotation=(_deg(110), 0, 0),
                hand_rotation=(_deg(-10), 0, _deg(20)),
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
    language="asl",
    description="Bunched fingers tap mouth (ASL eat)",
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
                upper_arm_rotation=(_deg(20), 0, _deg(-25)),
                lower_arm_rotation=(_deg(120), 0, 0),
                hand_rotation=(_deg(-10), 0, 0),
            ),
            left_arm=arm_at_side(),
            mouth_shape="eat",
        ),
        SignFrame(
            time=0.5,
            right_hand_shape="o_shape",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(20), 0, _deg(-25)),
                lower_arm_rotation=(_deg(115), 0, 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.7,
            right_hand_shape="o_shape",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(20), 0, _deg(-25)),
                lower_arm_rotation=(_deg(120), 0, 0),
                hand_rotation=(_deg(-10), 0, 0),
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
    language="asl",
    description="Bunched fingers touch cheek then move to jaw (ASL home)",
    category="noun",
    is_two_handed=False,
    aliases=["house"],
    tags=["noun", "common", "place"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="o_shape",
            right_arm=arm_at_face("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
            right_hand_shape="o_shape",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-30)),
                lower_arm_rotation=(_deg(115), 0, 0),
                hand_rotation=(_deg(-10), 0, _deg(15)),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.7,
            right_hand_shape="o_shape",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-30)),
                lower_arm_rotation=(_deg(110), 0, 0),
                hand_rotation=(_deg(-10), 0, _deg(20)),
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
# Verbs
# ──────────────────────────────────────────────────────────────

WANT = SignDefinition(
    word="want",
    language="asl",
    description="Clawed hands pull toward body (ASL want)",
    category="verb",
    is_two_handed=True,
    aliases=["need"],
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
    language="asl",
    description="Fist on flat palm rises (ASL help)",
    category="verb",
    is_two_handed=True,
    aliases=["assist"],
    tags=["verb", "common"],
    frames=[
        SignFrame(
            time=0.0,
            left_hand_shape="flat_hand",
            right_hand_shape="fist",
            left_arm=arm_at_chest("left"),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-20)),
                lower_arm_rotation=(_deg(80), 0, 0),
            ),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.5,
            left_hand_shape="flat_hand",
            right_hand_shape="fist",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(25)),
                lower_arm_rotation=(_deg(65), 0, 0),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-20)),
                lower_arm_rotation=(_deg(65), 0, 0),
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
    language="asl",
    description="Flat hand from chin moves outward (ASL thank-you)",
    category="verb",
    is_two_handed=False,
    aliases=["thanks", "thank"],
    tags=["verb", "common", "greeting"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-25)),
                lower_arm_rotation=(_deg(120), 0, 0),
                hand_rotation=(_deg(-15), 0, 0),
            ),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.5,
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

PLEASE = SignDefinition(
    word="please",
    language="asl",
    description="Open hand circles on chest (ASL please)",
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
                upper_arm_rotation=(_deg(10), 0, _deg(-18)),
                lower_arm_rotation=(_deg(90), _deg(12), 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.6,
            right_hand_shape="open_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-18)),
                lower_arm_rotation=(_deg(90), _deg(-12), 0),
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
    language="asl",
    description="Fingertips tap forehead (ASL know)",
    category="verb",
    is_two_handed=False,
    aliases=["understand"],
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
                upper_arm_rotation=(_deg(30), 0, _deg(-30)),
                lower_arm_rotation=(_deg(130), 0, 0),
                hand_rotation=(_deg(-15), 0, 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.7,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(30), 0, _deg(-30)),
                lower_arm_rotation=(_deg(125), 0, 0),
                hand_rotation=(_deg(-15), 0, 0),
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
    language="asl",
    description="Thumb and middle finger pull from chest (ASL like)",
    category="verb",
    is_two_handed=False,
    aliases=["enjoy"],
    tags=["verb", "common", "emotion"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="open_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(8), 0, _deg(-18)),
                lower_arm_rotation=(_deg(85), 0, _deg(20)),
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
# Emotions
# ──────────────────────────────────────────────────────────────

HAPPY = SignDefinition(
    word="happy",
    language="asl",
    description="Flat hands brush upward on chest (ASL happy)",
    category="emotion",
    is_two_handed=True,
    aliases=["glad", "joy"],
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
            time=0.35,
            left_hand_shape="flat_hand",
            right_hand_shape="flat_hand",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(20), 0, _deg(20)),
                lower_arm_rotation=(_deg(68), 0, 0),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(20), 0, _deg(-20)),
                lower_arm_rotation=(_deg(68), 0, 0),
            ),
            facial_expression="very_positive",
        ),
        SignFrame(
            time=0.65,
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
    language="asl",
    description="Open hands drop from face (ASL sad)",
    category="emotion",
    is_two_handed=True,
    aliases=["unhappy", "upset"],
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
            time=0.6,
            left_hand_shape="open_hand",
            right_hand_shape="open_hand",
            left_arm=arm_at_chest("left"),
            right_arm=arm_at_chest("right"),
            facial_expression="very_negative",
            body=BodyPose(head_rotation=(_deg(8), 0, 0)),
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
    language="asl",
    description="Flat hand from chin out (ASL good)",
    category="adjective",
    is_two_handed=False,
    aliases=["nice", "fine", "great"],
    tags=["adjective", "common", "positive"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-25)),
                lower_arm_rotation=(_deg(115), 0, 0),
                hand_rotation=(_deg(-10), 0, 0),
            ),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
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
    language="asl",
    description="Hand at chin flips down (ASL bad)",
    category="adjective",
    is_two_handed=False,
    aliases=["wrong", "terrible"],
    tags=["adjective", "common", "negative"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-25)),
                lower_arm_rotation=(_deg(115), 0, 0),
                hand_rotation=(_deg(-10), 0, 0),
            ),
            left_arm=arm_at_side(),
            facial_expression="negative",
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-25)),
                lower_arm_rotation=(_deg(100), 0, 0),
                hand_rotation=(_deg(30), 0, _deg(-30)),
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
    language="asl",
    description="Palms-up hands shake (ASL what)",
    category="question",
    is_two_handed=True,
    aliases=[],
    tags=["question", "common"],
    frames=[
        SignFrame(
            time=0.0,
            left_hand_shape="open_hand",
            right_hand_shape="open_hand",
            left_arm=arm_at_chest("left"),
            right_arm=arm_at_chest("right"),
            facial_expression="question",
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.35,
            left_hand_shape="open_hand",
            right_hand_shape="open_hand",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(35)),
                lower_arm_rotation=(_deg(78), _deg(12), 0),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-35)),
                lower_arm_rotation=(_deg(78), _deg(-12), 0),
            ),
            facial_expression="question",
        ),
        SignFrame(
            time=0.65,
            left_hand_shape="open_hand",
            right_hand_shape="open_hand",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(35)),
                lower_arm_rotation=(_deg(78), _deg(-12), 0),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-35)),
                lower_arm_rotation=(_deg(78), _deg(12), 0),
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
    language="asl",
    description="Index finger wags (ASL where)",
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
            time=0.35,
            right_hand_shape="point",
            right_arm=ArmPose(
                upper_arm_rotation=(0, 0, _deg(-65)),
                lower_arm_rotation=(_deg(25), _deg(15), 0),
            ),
            left_arm=arm_at_side(),
            facial_expression="question",
        ),
        SignFrame(
            time=0.65,
            right_hand_shape="point",
            right_arm=ArmPose(
                upper_arm_rotation=(0, 0, _deg(-65)),
                lower_arm_rotation=(_deg(25), _deg(-15), 0),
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
# Responses & extras
# ──────────────────────────────────────────────────────────────

YES = SignDefinition(
    word="yes",
    language="asl",
    description="Fist nods (S-hand nods at wrist)",
    category="response",
    is_two_handed=False,
    aliases=["correct", "okay", "ok"],
    tags=["response", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="fist",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.35,
            right_hand_shape="fist",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(18), 0, _deg(-28)),
                lower_arm_rotation=(_deg(78), 0, 0),
                hand_rotation=(_deg(20), 0, 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.65,
            right_hand_shape="fist",
            right_arm=arm_at_chest("right"),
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

NO = SignDefinition(
    word="no",
    language="asl",
    description="Index and middle snap to thumb (ASL no)",
    category="response",
    is_two_handed=False,
    aliases=["not"],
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
            time=0.4,
            right_hand_shape="point",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            body=BodyPose(head_rotation=(0, _deg(5), 0)),
        ),
        SignFrame(
            time=0.7,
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
    language="asl",
    description="Fist circles on chest (ASL sorry)",
    category="emotion",
    is_two_handed=False,
    aliases=["apologize"],
    tags=["emotion", "common"],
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
            time=0.35,
            right_hand_shape="fist",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(8), 0, _deg(-15)),
                lower_arm_rotation=(_deg(85), _deg(10), 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.65,
            right_hand_shape="fist",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(8), 0, _deg(-15)),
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
    language="asl",
    description="H-hand taps on opposite H-hand (ASL name)",
    category="noun",
    is_two_handed=True,
    aliases=["called"],
    tags=["noun", "common"],
    frames=[
        SignFrame(
            time=0.0,
            left_hand_shape="v_shape",
            right_hand_shape="v_shape",
            left_arm=arm_at_chest("left"),
            right_arm=arm_at_chest("right"),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
            left_hand_shape="v_shape",
            right_hand_shape="v_shape",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(18)),
                lower_arm_rotation=(_deg(85), 0, 0),
                hand_rotation=(0, 0, _deg(-90)),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-18)),
                lower_arm_rotation=(_deg(85), 0, 0),
                hand_rotation=(0, 0, _deg(90)),
            ),
        ),
        SignFrame(
            time=0.7,
            left_hand_shape="v_shape",
            right_hand_shape="v_shape",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(18)),
                lower_arm_rotation=(_deg(80), 0, 0),
                hand_rotation=(0, 0, _deg(-90)),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-18)),
                lower_arm_rotation=(_deg(80), 0, 0),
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
    language="asl",
    description="Pick from palm, bring to forehead (ASL learn)",
    category="verb",
    is_two_handed=True,
    aliases=["study"],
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
                upper_arm_rotation=(_deg(30), 0, _deg(-25)),
                lower_arm_rotation=(_deg(128), 0, 0),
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
    language="asl",
    description="Index fingers hook together then reverse (ASL friend)",
    category="noun",
    is_two_handed=True,
    aliases=["friendship"],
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
            time=0.35,
            left_hand_shape="point",
            right_hand_shape="point",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(12), 0, _deg(15)),
                lower_arm_rotation=(_deg(82), 0, _deg(10)),
                hand_rotation=(0, 0, _deg(-45)),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(12), 0, _deg(-15)),
                lower_arm_rotation=(_deg(82), 0, _deg(-10)),
                hand_rotation=(0, 0, _deg(45)),
            ),
        ),
        SignFrame(
            time=0.65,
            left_hand_shape="point",
            right_hand_shape="point",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(12), 0, _deg(15)),
                lower_arm_rotation=(_deg(82), 0, _deg(10)),
                hand_rotation=(0, 0, _deg(45)),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(12), 0, _deg(-15)),
                lower_arm_rotation=(_deg(82), 0, _deg(-10)),
                hand_rotation=(0, 0, _deg(-45)),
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
# Collect all ASL signs
# ──────────────────────────────────────────────────────────────

ALL_ASL_SIGNS: List[SignDefinition] = [
    HELLO, GOODBYE,
    I_ME, YOU,
    WATER, FOOD, HOME,
    WANT, HELP, THANK_YOU, PLEASE, KNOW, LIKE,
    HAPPY, SAD, GOOD, BAD,
    WHAT, WHERE,
    YES, NO,
    SORRY, NAME, LEARN, FRIEND,
]


# Trusted references for dictionary verification and review.
ASL_TRUSTED_SOURCES: List[str] = [
    "https://www.gallaudet.edu/asl-connect/asl-for-free/",
    "https://www.handspeak.com/",
    "https://asl-lex.org/",
]


# Conservative alias expansion policy:
# - Only lexical variants and near paraphrases of existing canonical entries.
# - No new sign motions are created from this mapping.
_EXPANDED_ASL_ALIASES: Dict[str, List[str]] = {
    "hello": [
        "good morning", "good afternoon", "good evening", "hello everyone",
    ],
    "goodbye": [
        "bye bye", "see you", "see you later", "take care",
    ],
    "i": [
        "my", "mine",
    ],
    "you": [
        "your", "yours", "yourself",
    ],
    "water": [
        "drinking water", "drink water", "hydration",
    ],
    "food": [
        "meal", "meals", "eat", "eating", "ate",
    ],
    "home": [
        "house", "at home", "residence",
    ],
    "want": [
        "need", "needs", "needed", "require", "required",
    ],
    "help": [
        "aid", "assistance", "support", "relief", "emergency aid",
    ],
    "thank you": [
        "thanks", "many thanks", "appreciate", "appreciation",
    ],
    "please": [
        "kindly", "please help", "please explain",
    ],
    "know": [
        "knows", "knew", "known", "understand", "understood", "aware",
    ],
    "like": [
        "likes", "liked", "enjoy", "enjoyed", "prefer",
    ],
    "happy": [
        "happiness", "joy", "joyful", "glad",
    ],
    "sad": [
        "sadness", "unhappy", "upset", "distressed",
    ],
    "good": [
        "better", "best", "positive", "successful",
    ],
    "bad": [
        "worse", "worst", "negative", "poor",
    ],
    "what": [
        "what is", "what are", "what happened", "which",
    ],
    "where": [
        "where is", "where are", "location", "at what place",
    ],
    "yes": [
        "yeah", "yep", "affirmative", "agreed",
    ],
    "no": [
        "nope", "not", "never", "cannot", "can't",
    ],
    "sorry": [
        "apology", "apologize", "apologised", "regret",
    ],
    "name": [
        "named", "called", "call", "identity",
    ],
    "learn": [
        "learning", "learned", "learnt", "education", "educate", "training",
    ],
    "friend": [
        "friends", "friendship", "ally", "companion",
    ],
}


ASL_UNRESOLVED_NEWS_REVIEW: List[Dict[str, str]] = [
    {
        "term": "parliament",
        "domain": "politics",
        "status": "unresolved",
        "reason": "No verified ASL motion mapping in current repository data",
        "source": "Handspeak / ASL-LEX review required",
    },
    {
        "term": "inflation",
        "domain": "economy",
        "status": "unresolved",
        "reason": "Needs verified ASL reference sign before adding",
        "source": "Gallaudet ASL resources review required",
    },
    {
        "term": "hurricane",
        "domain": "weather",
        "status": "unresolved",
        "reason": "Context-sensitive sign not encoded in current ASL set",
        "source": "Handspeak weather terms review required",
    },
    {
        "term": "vaccination",
        "domain": "health",
        "status": "unresolved",
        "reason": "Medical lexicon sign not yet validated for this rig",
        "source": "ASL health dictionary review required",
    },
    {
        "term": "cyberattack",
        "domain": "technology",
        "status": "unresolved",
        "reason": "No trusted ASL mapping confirmed in current corpus",
        "source": "ASL-LEX / domain glossary review required",
    },
]


def _apply_expanded_aliases() -> None:
    """Merge conservative ASL alias expansion into canonical signs."""
    by_word = {sign.word.lower(): sign for sign in ALL_ASL_SIGNS}

    for canonical_word, extra_aliases in _EXPANDED_ASL_ALIASES.items():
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


def get_asl_vocabulary() -> List[str]:
    """Return sorted unique ASL vocabulary (canonical words + aliases)."""
    vocab = set()
    for sign in ALL_ASL_SIGNS:
        vocab.add(sign.word.lower())
        vocab.update(a.lower() for a in sign.aliases)
    return sorted(vocab)


def get_asl_vocabulary_size() -> int:
    """Return total unique ASL vocabulary size (canonical words + aliases)."""
    return len(get_asl_vocabulary())


_apply_expanded_aliases()


def register_all(registry):
    """Register all ASL signs with the given registry."""
    registry.register_many(ALL_ASL_SIGNS)
