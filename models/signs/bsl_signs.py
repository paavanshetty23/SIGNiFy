"""
British Sign Language (BSL) sign definitions.

A starter vocabulary of ~25 common BSL signs.  BSL is distinct from ASL —
it uses a two-handed manual alphabet and has different sign formations.

References:
- BSL SignBank (University of Birmingham)
- 'Dictionary of British Sign Language' (Brien, 1992)
- SignBSL.com online video dictionary

NOTE: These are approximated bone rotations.  For production quality the
values should be refined against BSL reference video.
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
    language="bsl",
    description="Hand waves from forehead outward",
    category="greeting",
    is_two_handed=False,
    aliases=["hi", "greetings"],
    tags=["greeting", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="open_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(30), 0, _deg(-40)),
                lower_arm_rotation=(_deg(110), 0, 0),
                hand_rotation=(_deg(-10), 0, 0),
            ),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.5,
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

GOODBYE = SignDefinition(
    word="goodbye",
    language="bsl",
    description="Open hand waves side to side",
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
    language="bsl",
    description="Point to own chest",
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
                upper_arm_rotation=(_deg(10), 0, _deg(-20)),
                lower_arm_rotation=(_deg(95), 0, _deg(30)),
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
    language="bsl",
    description="Point forward to addressee",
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
    language="bsl",
    description="Flat hand taps chin twice",
    category="noun",
    is_two_handed=False,
    aliases=["drink"],
    tags=["noun", "common", "food"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="flat_hand",
            right_arm=arm_at_face("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.3,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-30)),
                lower_arm_rotation=(_deg(115), 0, 0),
                hand_rotation=(_deg(-15), 0, 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.5,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-30)),
                lower_arm_rotation=(_deg(110), 0, 0),
                hand_rotation=(_deg(-15), 0, 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.7,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-30)),
                lower_arm_rotation=(_deg(115), 0, 0),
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

FOOD = SignDefinition(
    word="food",
    language="bsl",
    description="Flat hand taps mouth twice",
    category="noun",
    is_two_handed=False,
    aliases=["eat", "hungry"],
    tags=["noun", "common", "food"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="flat_hand",
            right_arm=arm_at_face("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.3,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-25)),
                lower_arm_rotation=(_deg(120), 0, 0),
                hand_rotation=(_deg(-10), 0, 0),
            ),
            left_arm=arm_at_side(),
            mouth_shape="eat",
        ),
        SignFrame(
            time=0.5,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-25)),
                lower_arm_rotation=(_deg(115), 0, 0),
                hand_rotation=(_deg(-10), 0, 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.7,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-25)),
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
    language="bsl",
    description="Fingertips of both hands touch to form a roof",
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
            time=0.5,
            left_hand_shape="flat_hand",
            right_hand_shape="flat_hand",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(40)),
                lower_arm_rotation=(_deg(75), 0, 0),
                hand_rotation=(0, _deg(25), _deg(40)),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-40)),
                lower_arm_rotation=(_deg(75), 0, 0),
                hand_rotation=(0, _deg(-25), _deg(-40)),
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
# Verbs
# ──────────────────────────────────────────────────────────────

WANT = SignDefinition(
    word="want",
    language="bsl",
    description="Curved hands pull towards body",
    category="verb",
    is_two_handed=True,
    aliases=["need"],
    tags=["verb", "common"],
    frames=[
        SignFrame(
            time=0.0,
            left_hand_shape="c_shape",
            right_hand_shape="c_shape",
            left_arm=arm_forward("left"),
            right_arm=arm_forward("right"),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.5,
            left_hand_shape="c_shape",
            right_hand_shape="c_shape",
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
    language="bsl",
    description="Fist on open palm; both rise",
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
                lower_arm_rotation=(_deg(65), 0, 0),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(30), 0, _deg(-25)),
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
    language="bsl",
    description="Flat hand at chin moves forward and down",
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
            body=BodyPose(head_rotation=(_deg(8), 0, 0)),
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
    language="bsl",
    description="Flat hand circles on chest",
    category="verb",
    is_two_handed=False,
    aliases=["request"],
    tags=["verb", "common", "polite"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="flat_hand",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.3,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-20)),
                lower_arm_rotation=(_deg(90), _deg(10), 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.6,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-20)),
                lower_arm_rotation=(_deg(90), _deg(-10), 0),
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
    language="bsl",
    description="Index finger taps temple",
    category="verb",
    is_two_handed=False,
    aliases=["understand", "knowledge"],
    tags=["verb", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="point",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
            right_hand_shape="point",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(30), 0, _deg(-35)),
                lower_arm_rotation=(_deg(130), 0, 0),
                hand_rotation=(_deg(-20), _deg(15), 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.7,
            right_hand_shape="point",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(30), 0, _deg(-35)),
                lower_arm_rotation=(_deg(125), 0, 0),
                hand_rotation=(_deg(-20), _deg(15), 0),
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
    language="bsl",
    description="Thumb and middle finger flick off chin",
    category="verb",
    is_two_handed=False,
    aliases=["enjoy"],
    tags=["verb", "common", "emotion"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="open_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-25)),
                lower_arm_rotation=(_deg(115), 0, 0),
                hand_rotation=(_deg(-10), 0, 0),
            ),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.5,
            right_hand_shape="flat_hand",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(25), 0, _deg(-25)),
                lower_arm_rotation=(_deg(100), 0, 0),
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

# ──────────────────────────────────────────────────────────────
# Emotions
# ──────────────────────────────────────────────────────────────

HAPPY = SignDefinition(
    word="happy",
    language="bsl",
    description="Both flat hands circle upward on chest",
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
            time=0.3,
            left_hand_shape="flat_hand",
            right_hand_shape="flat_hand",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(20)),
                lower_arm_rotation=(_deg(70), 0, 0),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(-20)),
                lower_arm_rotation=(_deg(70), 0, 0),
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
    language="bsl",
    description="Both hands stroke down face",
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
            body=BodyPose(head_rotation=(_deg(10), 0, 0)),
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
    language="bsl",
    description="Thumbs up sign",
    category="adjective",
    is_two_handed=False,
    aliases=["nice", "fine", "great"],
    tags=["adjective", "common", "positive"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="fist",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        # Thumbs up is approximated with fist + thumb orientation
        SignFrame(
            time=0.4,
            right_hand_shape="fist",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(20), 0, _deg(-30)),
                lower_arm_rotation=(_deg(70), 0, 0),
                hand_rotation=(_deg(-90), 0, 0),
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

BAD = SignDefinition(
    word="bad",
    language="bsl",
    description="Thumbs down sign",
    category="adjective",
    is_two_handed=False,
    aliases=["wrong", "terrible"],
    tags=["adjective", "common", "negative"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="fist",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            facial_expression="negative",
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
            right_hand_shape="fist",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(20), 0, _deg(-30)),
                lower_arm_rotation=(_deg(70), 0, 0),
                hand_rotation=(_deg(90), 0, 0),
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
    language="bsl",
    description="Open hands shake with furrowed brows",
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
            time=0.3,
            left_hand_shape="open_hand",
            right_hand_shape="open_hand",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(35)),
                lower_arm_rotation=(_deg(80), _deg(10), 0),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-35)),
                lower_arm_rotation=(_deg(80), _deg(-10), 0),
            ),
            facial_expression="question",
        ),
        SignFrame(
            time=0.6,
            left_hand_shape="open_hand",
            right_hand_shape="open_hand",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(35)),
                lower_arm_rotation=(_deg(80), _deg(-10), 0),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-35)),
                lower_arm_rotation=(_deg(80), _deg(10), 0),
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
    language="bsl",
    description="Index finger points side to side",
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
                upper_arm_rotation=(0, 0, _deg(-65)),
                lower_arm_rotation=(_deg(30), _deg(15), 0),
            ),
            left_arm=arm_at_side(),
            facial_expression="question",
        ),
        SignFrame(
            time=0.6,
            right_hand_shape="point",
            right_arm=ArmPose(
                upper_arm_rotation=(0, 0, _deg(-65)),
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
# Response & common words
# ──────────────────────────────────────────────────────────────

YES = SignDefinition(
    word="yes",
    language="bsl",
    description="Fist nods (BSL version)",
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
            body=BodyPose(head_rotation=(0, 0, 0)),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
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
            time=0.7,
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
    language="bsl",
    description="Index finger wags side to side with head shake",
    category="response",
    is_two_handed=False,
    aliases=["not"],
    tags=["response", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="point",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            body=BodyPose(head_rotation=(0, _deg(-5), 0)),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.35,
            right_hand_shape="point",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(-30)),
                lower_arm_rotation=(_deg(80), _deg(15), 0),
            ),
            left_arm=arm_at_side(),
            body=BodyPose(head_rotation=(0, _deg(5), 0)),
        ),
        SignFrame(
            time=0.65,
            right_hand_shape="point",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(-30)),
                lower_arm_rotation=(_deg(80), _deg(-15), 0),
            ),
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
    language="bsl",
    description="Fist circles on chest with apologetic expression",
    category="emotion",
    is_two_handed=False,
    aliases=["apologize"],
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
            time=0.35,
            right_hand_shape="fist",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-15)),
                lower_arm_rotation=(_deg(85), _deg(12), 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.65,
            right_hand_shape="fist",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(10), 0, _deg(-15)),
                lower_arm_rotation=(_deg(85), _deg(-12), 0),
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
    language="bsl",
    description="Two fingers tap forehead twice",
    category="noun",
    is_two_handed=False,
    aliases=["called"],
    tags=["noun", "common"],
    frames=[
        SignFrame(
            time=0.0,
            right_hand_shape="v_shape",
            right_arm=arm_at_chest("right"),
            left_arm=arm_at_side(),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.3,
            right_hand_shape="v_shape",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(35), 0, _deg(-30)),
                lower_arm_rotation=(_deg(130), 0, 0),
                hand_rotation=(_deg(-20), _deg(10), 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.5,
            right_hand_shape="v_shape",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(35), 0, _deg(-30)),
                lower_arm_rotation=(_deg(125), 0, 0),
                hand_rotation=(_deg(-20), _deg(10), 0),
            ),
            left_arm=arm_at_side(),
        ),
        SignFrame(
            time=0.7,
            right_hand_shape="v_shape",
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(35), 0, _deg(-30)),
                lower_arm_rotation=(_deg(130), 0, 0),
                hand_rotation=(_deg(-20), _deg(10), 0),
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

LEARN = SignDefinition(
    word="learn",
    language="bsl",
    description="Hand opens from book shape (BSL learn)",
    category="verb",
    is_two_handed=True,
    aliases=["study", "education"],
    tags=["verb", "common"],
    frames=[
        SignFrame(
            time=0.0,
            left_hand_shape="flat_hand",
            right_hand_shape="flat_hand",
            left_arm=arm_at_chest("left"),
            right_arm=arm_at_chest("right"),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
            left_hand_shape="flat_hand",
            right_hand_shape="flat_hand",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(15)),
                lower_arm_rotation=(_deg(80), 0, _deg(10)),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(-15)),
                lower_arm_rotation=(_deg(80), 0, _deg(-10)),
            ),
        ),
        SignFrame(
            time=0.7,
            left_hand_shape="flat_hand",
            right_hand_shape="open_hand",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(15)),
                lower_arm_rotation=(_deg(80), 0, _deg(10)),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(-35)),
                lower_arm_rotation=(_deg(80), 0, _deg(-10)),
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
    language="bsl",
    description="Clasp hands together (BSL friend)",
    category="noun",
    is_two_handed=True,
    aliases=["friendship"],
    tags=["noun", "common", "social"],
    frames=[
        SignFrame(
            time=0.0,
            left_hand_shape="open_hand",
            right_hand_shape="open_hand",
            left_arm=arm_at_chest("left"),
            right_arm=arm_at_chest("right"),
            motion_type="ease_in",
        ),
        SignFrame(
            time=0.4,
            left_hand_shape="fist",
            right_hand_shape="fist",
            left_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(15)),
                lower_arm_rotation=(_deg(85), 0, _deg(10)),
            ),
            right_arm=ArmPose(
                upper_arm_rotation=(_deg(15), 0, _deg(-15)),
                lower_arm_rotation=(_deg(85), 0, _deg(-10)),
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
# Collect all BSL signs
# ──────────────────────────────────────────────────────────────

ALL_BSL_SIGNS: List[SignDefinition] = [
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
BSL_TRUSTED_SOURCES: List[str] = [
    "https://bslsignbank.ucl.ac.uk/",
    "https://www.signbsl.com/",
    "https://www.signature.org.uk/",
]


# Conservative alias expansion policy:
# - Only lexical variants and close paraphrases of existing BSL entries.
# - No new sign motion is introduced through alias expansion.
_EXPANDED_BSL_ALIASES: Dict[str, List[str]] = {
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
        "apology", "apologise", "apologized", "regret",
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


BSL_UNRESOLVED_NEWS_REVIEW: List[Dict[str, str]] = [
    {
        "term": "prime minister",
        "domain": "politics",
        "status": "unresolved",
        "reason": "No verified BSL motion mapping in current repository data",
        "source": "BSL SignBank / SignBSL review required",
    },
    {
        "term": "inflation",
        "domain": "economy",
        "status": "unresolved",
        "reason": "Needs trusted BSL reference sign before adding",
        "source": "BSL SignBank review required",
    },
    {
        "term": "heatwave",
        "domain": "weather",
        "status": "unresolved",
        "reason": "Context-dependent sign not validated for this rig",
        "source": "SignBSL weather terms review required",
    },
    {
        "term": "pandemic",
        "domain": "health",
        "status": "unresolved",
        "reason": "Medical domain sign absent in current BSL set",
        "source": "BSL health glossary review required",
    },
    {
        "term": "cybersecurity",
        "domain": "technology",
        "status": "unresolved",
        "reason": "No trusted BSL mapping confirmed in current corpus",
        "source": "BSL SignBank domain review required",
    },
]


def _apply_expanded_aliases() -> None:
    """Merge conservative BSL alias expansion into canonical signs."""
    by_word = {sign.word.lower(): sign for sign in ALL_BSL_SIGNS}

    for canonical_word, extra_aliases in _EXPANDED_BSL_ALIASES.items():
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


def get_bsl_vocabulary() -> List[str]:
    """Return sorted unique BSL vocabulary (canonical words + aliases)."""
    vocab = set()
    for sign in ALL_BSL_SIGNS:
        vocab.add(sign.word.lower())
        vocab.update(a.lower() for a in sign.aliases)
    return sorted(vocab)


def get_bsl_vocabulary_size() -> int:
    """Return total unique BSL vocabulary size (canonical words + aliases)."""
    return len(get_bsl_vocabulary())


_apply_expanded_aliases()


def register_all(registry):
    """Register all BSL signs with the given registry."""
    registry.register_many(ALL_BSL_SIGNS)
