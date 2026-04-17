"""
Sign Library — registry and lookup engine for sign language animations.

Each sign is defined as a sequence of SignFrame objects. A SignFrame captures
the complete pose of the signer at one keyframe moment: hand shapes, arm
positions, body orientation, and any non-manual markers.

The sign library is language-agnostic; language-specific sign data lives in
separate modules (isl_signs.py, bsl_signs.py, asl_signs.py).
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import math


@dataclass
class ArmPose:
    """
    Position and rotation of one arm.

    Rotations are in radians, applied to the shoulder, elbow, and wrist.
    The coordinate system is:
        X = forward/back (positive = forward)
        Y = left/right (positive = left for character's perspective)
        Z = up/down (positive = up)
    """

    # Shoulder rotation (Euler XYZ in radians)
    shoulder_rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0)

    # Upper arm rotation (mainly shoulder joint)
    upper_arm_rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0)

    # Elbow bend (mainly X rotation; 0 = straight, positive = bent)
    lower_arm_rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0)

    # Hand/wrist rotation
    hand_rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0)


@dataclass
class BodyPose:
    """Body orientation (torso, head)."""

    # Torso lean
    spine_rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0)

    # Head orientation
    head_rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0)

    # Neck
    neck_rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0)


@dataclass
class SignFrame:
    """
    A single keyframe in a sign animation.

    Defines the complete pose of the signer at one point in time.
    Multiple SignFrames form a sign.
    """

    # Timing (relative to sign start, in fraction of total sign duration)
    # 0.0 = start, 1.0 = end
    time: float = 0.0

    # Hand shapes (references to HandPose names from hand_poses.py)
    left_hand_shape: str = "relaxed"
    right_hand_shape: str = "relaxed"

    # Arm positions
    left_arm: ArmPose = field(default_factory=ArmPose)
    right_arm: ArmPose = field(default_factory=ArmPose)

    # Body
    body: BodyPose = field(default_factory=BodyPose)

    # Non-manual markers
    facial_expression: Optional[str] = None  # Override sentiment expression
    mouth_shape: Optional[str] = None        # Mouthing pattern (e.g., "hello")

    # Motion type hint (for the animator to apply motion curves)
    motion_type: str = "linear"  # "linear", "ease_in", "ease_out", "ease_in_out", "arc"


@dataclass
class SignDefinition:
    """
    Complete definition of a sign language sign.
    """

    word: str                          # The word/concept this sign represents
    language: str                      # Language code: "isl", "bsl", "asl"
    frames: List[SignFrame]            # Keyframes defining the sign motion
    duration_scale: float = 1.0        # Multiplier for default sign duration
    description: str = ""              # Human-readable description
    category: str = "common"           # Category: "greeting", "pronoun", "emotion", etc.
    is_two_handed: bool = True         # Whether both hands are active
    dominant_hand: str = "right"       # Which hand leads ("left" or "right")

    # Aliases (other words that map to this sign)
    aliases: List[str] = field(default_factory=list)

    # Tags for search/filtering
    tags: List[str] = field(default_factory=list)


# ──────────────────────────────────────────────────────────────
# Sign Registry
# ──────────────────────────────────────────────────────────────

class SignRegistry:
    """
    Central registry for all sign definitions.

    Signs are stored by (language, word) key pairs with fallback chains.
    """

    def __init__(self):
        self._signs: Dict[str, Dict[str, SignDefinition]] = {}
        self._alias_map: Dict[str, Dict[str, str]] = {}  # language → alias → canonical word

    def register(self, sign: SignDefinition):
        """Register a sign definition."""
        lang = sign.language.lower()
        word = sign.word.lower()

        if lang not in self._signs:
            self._signs[lang] = {}
            self._alias_map[lang] = {}

        self._signs[lang][word] = sign

        # Register aliases
        for alias in sign.aliases:
            self._alias_map[lang][alias.lower()] = word

    def register_many(self, signs: List[SignDefinition]):
        """Register multiple signs at once."""
        for sign in signs:
            self.register(sign)

    def lookup(
        self,
        word: str,
        language: str = "isl",
        fallback_languages: Optional[List[str]] = None,
    ) -> Optional[SignDefinition]:
        """
        Look up a sign by word and language.

        Tries:
        1. Exact match in requested language
        2. Alias match in requested language
        3. Exact match in fallback languages
        4. Returns None if not found anywhere
        """
        sign_def, _, _ = self.lookup_candidates(
            word_candidates=[word],
            language=language,
            fallback_languages=fallback_languages,
        )
        return sign_def

    def lookup_candidates(
        self,
        word_candidates: List[str],
        language: str = "isl",
        fallback_languages: Optional[List[str]] = None,
    ) -> Tuple[Optional[SignDefinition], str, str]:
        """
        Look up a sign by trying candidate words in language fallback order.

        Args:
            word_candidates: Candidate tokens ordered by preference
                (for example, [original, lemma]).
            language: Primary language code.
            fallback_languages: Optional language fallback chain.

        Returns:
            Tuple: (sign_definition_or_none, matched_candidate, matched_language)
        """
        normalized_candidates = [
            c.lower().strip() for c in word_candidates if c and c.strip()
        ]

        if not normalized_candidates:
            return None, "", ""

        if fallback_languages is None:
            fallback_languages = ["bsl", "asl"]

        # Search in requested language first, then fallbacks
        search_order = [language.lower()] + [
            l.lower() for l in fallback_languages if l.lower() != language.lower()
        ]

        for candidate in normalized_candidates:
            for lang in search_order:
                # Direct match
                if lang in self._signs and candidate in self._signs[lang]:
                    return self._signs[lang][candidate], candidate, lang

                # Alias match
                if lang in self._alias_map and candidate in self._alias_map[lang]:
                    canonical = self._alias_map[lang][candidate]
                    if lang in self._signs and canonical in self._signs[lang]:
                        return self._signs[lang][canonical], canonical, lang

        return None, "", ""

    def get_all_words(self, language: str = "isl") -> List[str]:
        """Get all registered words for a language."""
        lang = language.lower()
        words = list(self._signs.get(lang, {}).keys())
        words.sort()
        return words

    def get_all_languages(self) -> List[str]:
        """Get all languages with registered signs."""
        return list(self._signs.keys())

    def stats(self) -> Dict:
        """Get registry statistics."""
        return {
            lang: len(signs)
            for lang, signs in self._signs.items()
        }


# Global registry instance
_global_registry = SignRegistry()


def get_registry() -> SignRegistry:
    """Get the global sign registry."""
    return _global_registry


def register_sign(sign: SignDefinition):
    """Register a sign in the global registry."""
    _global_registry.register(sign)


def lookup_sign(word: str, language: str = "isl") -> Optional[SignDefinition]:
    """Look up a sign from the global registry."""
    return _global_registry.lookup(word, language)


# ──────────────────────────────────────────────────────────────
# Common arm position helpers (for building sign definitions)
# ──────────────────────────────────────────────────────────────

def arm_at_chest(side: str = "right") -> ArmPose:
    """Arm positioned at chest level, bent at elbow."""
    sign = 1.0 if side == "right" else -1.0
    return ArmPose(
        upper_arm_rotation=(0.3, 0.0, -0.8 * sign),
        lower_arm_rotation=(1.2, 0.0, 0.0),
        hand_rotation=(0.0, 0.0, 0.0),
    )


def arm_at_face(side: str = "right") -> ArmPose:
    """Arm positioned near the face."""
    sign = 1.0 if side == "right" else -1.0
    return ArmPose(
        upper_arm_rotation=(0.4, 0.0, -0.6 * sign),
        lower_arm_rotation=(1.8, 0.0, 0.0),
        hand_rotation=(0.0, 0.0, 0.0),
    )


def arm_raised(side: str = "right") -> ArmPose:
    """Arm raised to shoulder height, forward."""
    sign = 1.0 if side == "right" else -1.0
    return ArmPose(
        upper_arm_rotation=(0.0, 0.0, -1.2 * sign),
        lower_arm_rotation=(0.5, 0.0, 0.0),
        hand_rotation=(0.0, 0.0, 0.0),
    )


def arm_at_side() -> ArmPose:
    """Arm resting at side (neutral position)."""
    return ArmPose(
        upper_arm_rotation=(0.0, 0.0, 0.0),
        lower_arm_rotation=(0.1, 0.0, 0.0),
        hand_rotation=(0.0, 0.0, 0.0),
    )


def arm_forward(side: str = "right") -> ArmPose:
    """Arm extended forward."""
    sign = 1.0 if side == "right" else -1.0
    return ArmPose(
        upper_arm_rotation=(1.3, 0.0, -0.3 * sign),
        lower_arm_rotation=(0.2, 0.0, 0.0),
        hand_rotation=(0.0, 0.0, 0.0),
    )
