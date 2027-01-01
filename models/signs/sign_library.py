"""
Sign Library — registry and lookup engine for sign language animations.

Each sign is defined as a sequence of SignFrame objects. A SignFrame captures
the complete pose of the signer at one keyframe moment: hand shapes, arm
positions, body orientation, and any non-manual markers.

The sign library is language-agnostic; language-specific sign data lives in
separate modules (isl_signs.py, bsl_signs.py, asl_signs.py).
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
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
    # Optional reference-authoring controls in armature coordinates (metres).
    wrist_target: Optional[Tuple[float, float, float]] = None
    finger_direction: Optional[Tuple[float, float, float]] = None
    palm_normal: Optional[Tuple[float, float, float]] = None
    # Direction the elbow points, away from the shoulder-to-wrist line. None uses the solver default.
    elbow_pole: Optional[Tuple[float, float, float]] = None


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
    left_hand_pose: Optional[Any] = None
    right_hand_pose: Optional[Any] = None

    # Arm positions
    left_arm: ArmPose = field(default_factory=ArmPose)
    right_arm: ArmPose = field(default_factory=ArmPose)

    # Body
    body: BodyPose = field(default_factory=BodyPose)

    # Non-manual markers
    facial_expression: Optional[str] = None  # Override sentiment expression
    face: Optional[Dict[str, float]] = None  # Measured expression channels, 0 to 1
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
    lemma: str = ""                   # Canonical lemma if different from word
    domain: str = "general"           # Topic/domain (news, health, weather, ...)
    confidence: float = 1.0           # Confidence that the mapping is correct
    duration_scale: float = 1.0        # Multiplier for default sign duration
    description: str = ""              # Human-readable description
    category: str = "common"           # Category: "greeting", "pronoun", "emotion", etc.
    is_two_handed: bool = True         # Whether both hands are active
    dominant_hand: str = "right"       # Which hand leads ("left" or "right")

    # Aliases (other words that map to this sign)
    aliases: List[str] = field(default_factory=list)

    # Optional aliases that only apply to a specific language variant.
    # Example: {"isl": ["namaste", "hello there"], "bsl": ["hiya"]}
    aliases_by_language: Dict[str, List[str]] = field(default_factory=dict)

    # Non-manual markers / production notes.
    non_manual_markers: List[str] = field(default_factory=list)

    # Notes about uncertainty, references, or review status.
    notes: List[str] = field(default_factory=list)
    review_status: str = "verified"

    # Tags for search/filtering
    tags: List[str] = field(default_factory=list)


@dataclass
class SignLookupResult:
    """Structured sign lookup result with resolution metadata."""

    sign: Optional[SignDefinition]
    matched_word: str = ""
    matched_language: str = ""
    status: str = "unresolved"
    reason: str = ""
    candidates: List[str] = field(default_factory=list)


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
        # language -> alias -> canonical words (can contain multiple candidates)
        self._alias_map: Dict[str, Dict[str, List[str]]] = {}
        self._review_items: List[SignLookupResult] = []

        # Domain/context hints for ambiguous alias resolution.
        self._greeting_hints = {
            "hello", "hi", "hey", "greetings", "welcome", "goodbye", "bye", "farewell",
        }
        self._daypart_words = {"morning", "afternoon", "evening", "night"}
        self._time_hints = {
            "am", "pm", "clock", "time", "today", "tomorrow", "yesterday",
            "school", "class", "lesson", "sleep", "wake", "woke", "bed",
        }

    @staticmethod
    def _normalize(value: str) -> str:
        return " ".join(str(value).lower().strip().split())

    def _ensure_language(self, lang: str):
        if lang not in self._signs:
            self._signs[lang] = {}
            self._alias_map[lang] = {}

    def register(self, sign: SignDefinition):
        """Register a sign definition."""
        lang = sign.language.lower()
        word = self._normalize(sign.word)

        self._ensure_language(lang)

        self._signs[lang][word] = sign

        # Register aliases
        for alias in sign.aliases:
            normalized = self._normalize(alias)
            if normalized and normalized != word:
                if normalized not in self._alias_map[lang]:
                    self._alias_map[lang][normalized] = []
                if word not in self._alias_map[lang][normalized]:
                    self._alias_map[lang][normalized].append(word)

        for alias_lang, aliases in sign.aliases_by_language.items():
            alias_lang_norm = alias_lang.lower()
            self._ensure_language(alias_lang_norm)
            for alias in aliases:
                normalized = self._normalize(alias)
                if normalized and normalized != word:
                    if normalized not in self._alias_map[alias_lang_norm]:
                        self._alias_map[alias_lang_norm][normalized] = []
                    if word not in self._alias_map[alias_lang_norm][normalized]:
                        self._alias_map[alias_lang_norm][normalized].append(word)

    @staticmethod
    def _has_source_provenance(sign: SignDefinition) -> bool:
        """True when sign metadata includes explicit source citation markers."""
        for note in getattr(sign, "notes", []) or []:
            n = str(note).strip().lower()
            if n.startswith("source:") or n.startswith("sources:"):
                return True
        return False

    def _contextual_alias_penalty(
        self,
        candidate: str,
        sign: SignDefinition,
        context_words: Optional[List[str]] = None,
    ) -> int:
        """Return negative penalty when alias candidate mismatches local context."""
        context = {self._normalize(w) for w in (context_words or []) if w and str(w).strip()}

        # Example: keep "good morning" as greeting, but avoid mapping bare
        # daypart words to greeting signs inside scheduling/time contexts.
        if sign.word.lower() in {"hello", "goodbye"} and candidate in self._daypart_words:
            has_greeting_context = any(w in self._greeting_hints for w in context)
            has_time_context = any(w in self._time_hints for w in context)
            if has_time_context and not has_greeting_context:
                return -8

        return 0

    def _score_alias_candidate(
        self,
        candidate: str,
        sign: SignDefinition,
        sentiment_label: str = "",
        context_words: Optional[List[str]] = None,
    ) -> int:
        """Score candidate sign quality for an alias match."""
        score = 0

        review_status = str(getattr(sign, "review_status", "")).lower()
        if review_status == "verified":
            score += 3
        elif review_status == "approximation":
            score -= 2

        confidence = float(getattr(sign, "confidence", 0.0) or 0.0)
        score += int(round(confidence * 2))

        if self._has_source_provenance(sign):
            score += 2

        if sentiment_label:
            label = sentiment_label.lower().strip()
            tags = {str(t).lower() for t in (getattr(sign, "tags", []) or [])}
            if label in {"positive", "very_positive"} and "negative" in tags:
                score -= 1
            if label in {"negative", "very_negative", "anger", "concerned"} and "positive" in tags:
                score -= 1

        score += self._contextual_alias_penalty(candidate, sign, context_words)
        return score

    def register_many(self, signs: List[SignDefinition]):
        """Register multiple signs at once."""
        for sign in signs:
            self.register(sign)

    def lookup(
        self,
        word: str,
        language: str = "isl",
        fallback_languages: Optional[List[str]] = None,
        context_words: Optional[List[str]] = None,
        sentiment_label: str = "",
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
            context_words=context_words,
            sentiment_label=sentiment_label,
        )
        return sign_def

    def resolve(
        self,
        word: str,
        language: str = "isl",
        fallback_languages: Optional[List[str]] = None,
        context_words: Optional[List[str]] = None,
        sentiment_label: str = "",
    ) -> SignLookupResult:
        """Resolve a single word and return structured metadata."""
        return self.resolve_candidates(
            word_candidates=[word],
            language=language,
            fallback_languages=fallback_languages,
            context_words=context_words,
            sentiment_label=sentiment_label,
        )

    def resolve_candidates(
        self,
        word_candidates: List[str],
        language: str = "isl",
        fallback_languages: Optional[List[str]] = None,
        context_words: Optional[List[str]] = None,
        sentiment_label: str = "",
    ) -> SignLookupResult:
        """Resolve candidate words and return structured metadata."""
        sign_def, matched_word, matched_language = self.lookup_candidates(
            word_candidates=word_candidates,
            language=language,
            fallback_languages=fallback_languages,
            context_words=context_words,
            sentiment_label=sentiment_label,
        )

        normalized_candidates = [
            self._normalize(c) for c in word_candidates if c and str(c).strip()
        ]

        if sign_def is None:
            result = SignLookupResult(
                sign=None,
                matched_word="",
                matched_language="",
                status="unresolved",
                reason="no language-scoped match",
                candidates=normalized_candidates,
            )
            self._review_items.append(result)
            return result

        return SignLookupResult(
            sign=sign_def,
            matched_word=matched_word,
            matched_language=matched_language,
            status="resolved",
            candidates=normalized_candidates,
        )

    def lookup_candidates(
        self,
        word_candidates: List[str],
        language: str = "isl",
        fallback_languages: Optional[List[str]] = None,
        context_words: Optional[List[str]] = None,
        sentiment_label: str = "",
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
            self._normalize(c) for c in word_candidates if c and str(c).strip()
        ]

        if not normalized_candidates:
            return None, "", ""

        if fallback_languages is None:
            fallback_languages = []

        # Search only the requested language unless explicit fallbacks are provided.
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
                    canonicals = self._alias_map[lang][candidate]
                    best = None
                    best_word = ""
                    best_score = -10_000

                    for canonical in canonicals:
                        if lang not in self._signs or canonical not in self._signs[lang]:
                            continue
                        sign = self._signs[lang][canonical]
                        score = self._score_alias_candidate(
                            candidate=candidate,
                            sign=sign,
                            sentiment_label=sentiment_label,
                            context_words=context_words,
                        )
                        if score > best_score:
                            best = sign
                            best_word = canonical
                            best_score = score

                    # Guardrail: if all alias candidates are strongly mismatched,
                    # return unresolved so caller can try approximation/fingerspelling.
                    if best is not None and best_score > -4:
                        return best, best_word, lang

        return None, "", ""

    def get_review_items(self) -> List[SignLookupResult]:
        """Return unresolved lookup records collected via resolve()."""
        return list(self._review_items)

    def clear_review_items(self):
        """Clear unresolved lookup records."""
        self._review_items.clear()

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


def resolve_sign(word: str, language: str = "isl") -> SignLookupResult:
    """Resolve a sign and return structured metadata."""
    return _global_registry.resolve(word, language)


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
