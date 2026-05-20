"""
Core animation engine — converts sign definitions into Blender keyframes.

This module is the beating heart of the rendering pipeline.  It takes a
list of (word, sentiment) pairs, looks up sign definitions, and inserts
keyframes on the armature and shape keys in the current Blender scene.

It handles:
- Bone rotation keyframes (arms, hands, body)
- Shape key keyframes (facial expressions)
- Finger pose application via hand pose lookup
- Transitions between consecutive signs
- Timing based on configuration

Usage (inside Blender):
    from animation.animator import SignAnimator
    animator = SignAnimator(armature_obj, mesh_obj)
    animator.animate_sequence([
        {"word": "hello", "sentiment_score": 0.7, "sentiment_label": "positive"},
        {"word": "friend", "sentiment_score": 0.5, "sentiment_label": "neutral"},
    ])
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

try:
    import bpy
    from mathutils import Euler
except ImportError:
    bpy = None
    Euler = None

# Ensure the models/ root is on sys.path for local imports
_models_root = __file__.rsplit("/", 2)[0] if "/" in __file__ else "."
if _models_root not in sys.path:
    sys.path.insert(0, _models_root)

from config.settings import get_config, AppConfig
from config.sentiment_config import get_expression, score_to_label
from signs.sign_library import (
    ArmPose,
    BodyPose,
    SignDefinition,
    SignFrame,
    arm_at_chest,
    arm_at_side,
    get_registry,
)
from signs.hand_poses import HAND_POSES, HandPose, interpolate_hand_pose
from animation.transitions import (
    get_easing,
    interpolate_arm_pose,
    interpolate_body_pose,
)
from animation.facial_expressions import (
    apply_expression_at_frame,
    apply_head_tilt,
    insert_periodic_blinks,
    reset_expression,
)


def _ensure_bpy():
    if bpy is None:
        raise RuntimeError("animator module must be run inside Blender.")


# ──────────────────────────────────────────────────────────────
# Bone mapping helpers
# ──────────────────────────────────────────────────────────────

# Maps our arm pose fields to actual bone names
ARM_BONE_MAP = {
    "left": {
        "upper_arm": "L_UpperArm",
        "lower_arm": "L_LowerArm",
        "hand": "L_Hand",
    },
    "right": {
        "upper_arm": "R_UpperArm",
        "lower_arm": "R_LowerArm",
        "hand": "R_Hand",
    },
}

BODY_BONE_MAP = {
    "spine": "Spine",
    "head": "Head",
    "neck": "Neck",
}

# Finger bone name patterns (side → finger → [proximal, middle, distal])
FINGER_BONES = {}
for _side_label, _side_prefix in [("left", "L_"), ("right", "R_")]:
    FINGER_BONES[_side_label] = {}
    for _finger in ["Thumb", "Index", "Middle", "Ring", "Pinky"]:
        FINGER_BONES[_side_label][_finger.lower()] = [
            f"{_side_prefix}{_finger}_1",
            f"{_side_prefix}{_finger}_2",
            f"{_side_prefix}{_finger}_3",
        ]


# ──────────────────────────────────────────────────────────────
# Animator
# ──────────────────────────────────────────────────────────────

@dataclass
class AnimationToken:
    """A word with its associated sentiment, ready for animation."""
    word: str
    lemma: str = ""
    original_word: str = ""
    pos_tag: str = ""
    is_stopword: bool = False
    resolved_word: str = ""
    resolved_language: str = ""
    is_fingerspelled: bool = False
    sentiment_score: float = 0.0
    sentiment_label: str = "neutral"
    emphasis: float = 1.0


class SignAnimator:
    """
    Orchestrates sign language animation on a Blender armature.

    Args:
        armature_obj: The Blender armature object.
        mesh_obj: The Blender mesh object (body) with shape keys.
        config: Optional AppConfig override.
    """

    def __init__(
        self,
        armature_obj,
        mesh_obj,
        config: Optional[AppConfig] = None,
    ):
        _ensure_bpy()
        self.armature = armature_obj
        self.mesh = mesh_obj
        self.config = config or get_config()
        self.registry = get_registry()

        # Track current frame for sequential animation
        self._current_frame = 1

    # ── Public API ────────────────────────────────────────────

    def animate_sequence(
        self,
        tokens: List[Dict],
        start_frame: int = 1,
    ) -> int:
        """
        Animate a full sequence of words with sentiment.

        Args:
            tokens: List of dicts with keys: word, sentiment_score,
                    sentiment_label (optional), emphasis (optional).
            start_frame: Frame to start the animation.

        Returns:
            The frame number after the last sign completes.
        """
        self._current_frame = start_frame
        render = self.config.render
        lang = self.config.language

        # Reset to neutral at frame 1
        self._set_neutral_pose(start_frame)
        reset_expression(self.mesh, start_frame)

        anim_tokens = self._parse_tokens(tokens)

        for i, token in enumerate(anim_tokens):
            context_window = []
            for j in range(max(0, i - 2), min(len(anim_tokens), i + 3)):
                if j == i:
                    continue
                ctx_word = (anim_tokens[j].lemma or anim_tokens[j].word or "").strip()
                if ctx_word:
                    context_window.append(ctx_word)

            lookup_candidates = [token.word]
            if token.lemma and token.lemma != token.word:
                lookup_candidates.append(token.lemma)

            sign_def, resolved_word, resolved_language = self.registry.lookup_candidates(
                word_candidates=lookup_candidates,
                language=lang.primary,
                fallback_languages=[],
                context_words=context_window,
                sentiment_label=token.sentiment_label,
            )

            # Empty placeholders should not be treated as usable signs.
            if sign_def is not None and not sign_def.frames:
                sign_def = None
                resolved_word = ""
                resolved_language = ""

            token.resolved_word = resolved_word
            token.resolved_language = resolved_language

            # If no exact match, optionally compose an auditable approximation
            # from verified source signs and reusable motion primitives.
            if sign_def is None and getattr(self.config.language, "enable_approximate_fallbacks", False):
                try:
                    from signs.expansion_manager import compose_approximation

                    composed, _ = compose_approximation(
                        token.word,
                        language=lang.primary,
                        registry=self.registry,
                        require_verified_source=getattr(
                            self.config.language,
                            "require_verified_source_for_generated_signs",
                            True,
                        ),
                    )
                    if not composed and token.lemma and token.lemma != token.word:
                        composed, _ = compose_approximation(
                            token.lemma,
                            language=lang.primary,
                            registry=self.registry,
                            require_verified_source=getattr(
                                self.config.language,
                                "require_verified_source_for_generated_signs",
                                True,
                            ),
                        )
                except Exception:
                    composed = False

                if composed:
                    approx = self.registry.lookup(
                        token.word,
                        language=lang.primary,
                        context_words=context_window,
                        sentiment_label=token.sentiment_label,
                    )
                    if approx is None and token.lemma:
                        approx = self.registry.lookup(
                            token.lemma,
                            language=lang.primary,
                            context_words=context_window,
                            sentiment_label=token.sentiment_label,
                        )
                    if approx is not None and approx.frames:
                        sign_def = approx
                        token.resolved_word = token.word if approx.word == token.word else approx.word
                        token.resolved_language = lang.primary

            if sign_def is None:
                if self.config.language.enable_fingerspelling:
                    self._current_frame = self._animate_fingerspelling(
                        token,
                        start_frame=self._current_frame,
                    )
                    token.is_fingerspelled = True
                else:
                    # Unknown word — hold neutral briefly
                    self._current_frame += render.hold_frames
                if i < len(anim_tokens) - 1:
                    self._current_frame += render.transition_frames
                continue

            # Calculate duration for this sign
            frames_for_sign = int(
                render.frames_per_sign * sign_def.duration_scale
            )

            # Apply sentiment-based tempo scaling
            tempo = self._get_tempo_scale(token.sentiment_score)
            tempo *= self._get_label_tempo_multiplier(token.sentiment_label)
            frames_for_sign = int(frames_for_sign * tempo)
            frames_for_sign = max(frames_for_sign, 8)  # minimum 8 frames

            # Animate the sign
            self._animate_sign(
                sign_def,
                token,
                self._current_frame,
                frames_for_sign,
            )

            self._current_frame += frames_for_sign

            # Add hold frames
            self._current_frame += render.hold_frames

            # Add transition frames (smooth blend to next sign or neutral)
            if i < len(anim_tokens) - 1:
                self._current_frame += render.transition_frames

        # Return to neutral at the end
        self._set_neutral_pose(self._current_frame)
        reset_expression(self.mesh, self._current_frame)

        # Insert periodic blinks over the whole animation
        insert_periodic_blinks(
            self.mesh,
            start_frame,
            self._current_frame,
            fps=render.fps,
        )

        return self._current_frame

    # ── Internal ──────────────────────────────────────────────

    def _parse_tokens(self, raw: List[Dict]) -> List[AnimationToken]:
        """Parse raw dicts into AnimationToken objects."""
        tokens = []
        for item in raw:
            word = item.get("word", item.get("text", item.get("token", "")))
            score = float(item.get("sentiment_score", item.get("score", 0.0)))
            label = item.get(
                "sentiment_label",
                item.get("label", score_to_label(score)),
            )
            emphasis = float(item.get("emphasis", 1.0))
            tokens.append(AnimationToken(
                word=word,
                lemma=str(item.get("lemma", "")),
                original_word=str(item.get("original_word", word)),
                pos_tag=str(item.get("pos_tag", "")),
                is_stopword=bool(item.get("is_stopword", False)),
                resolved_word=str(item.get("resolved_word", "")),
                resolved_language=str(item.get("resolved_language", "")),
                sentiment_score=score,
                sentiment_label=label,
                emphasis=emphasis,
            ))
        return tokens

    def _animate_fingerspelling(self, token: AnimationToken, start_frame: int) -> int:
        """Animate an unknown token by spelling it out with handshape changes."""
        render = self.config.render
        pose_bones = self.armature.pose.bones
        arm_pose = arm_at_chest("right")

        frames_per_char = max(int(getattr(render, "fingerspelling_frames_per_char", 9)), 4)
        hold_frames = max(int(getattr(render, "fingerspelling_hold_frames", 4)), 0)

        # Group letters into buckets mapped to available handshapes.
        char_shape_map = {
            "a": "fist", "b": "flat_hand", "c": "c_shape", "d": "point",
            "e": "o_shape", "f": "o_shape", "g": "point", "h": "v_shape",
            "i": "point", "j": "point", "k": "v_shape", "l": "point",
            "m": "fist", "n": "fist", "o": "o_shape", "p": "point",
            "q": "point", "r": "v_shape", "s": "s_shape", "t": "fist",
            "u": "v_shape", "v": "v_shape", "w": "open_hand", "x": "point",
            "y": "y_shape", "z": "point",
            "0": "fist", "1": "point", "2": "v_shape", "3": "open_hand",
            "4": "open_hand", "5": "open_hand", "6": "o_shape", "7": "v_shape",
            "8": "c_shape", "9": "fist",
        }

        current = start_frame
        clean_chars = [ch.lower() for ch in token.word if ch.isalnum()]
        if not clean_chars:
            return start_frame + render.hold_frames

        for ch in clean_chars:
            shape_name = char_shape_map.get(ch, "relaxed")
            self._apply_arm_pose(arm_pose, "right", current, pose_bones)
            self._apply_arm_pose(arm_at_side(), "left", current, pose_bones)
            self._apply_hand_shape(shape_name, "right", current, pose_bones)
            self._apply_hand_shape("relaxed", "left", current, pose_bones)
            apply_expression_at_frame(
                self.mesh,
                token.sentiment_label,
                current,
                self.config.sentiment.expression_intensity * token.emphasis,
            )

            current += frames_per_char

        # Hold final letter briefly for readability.
        if hold_frames > 0:
            current += hold_frames

        return current

    def _animate_sign(
        self,
        sign_def: SignDefinition,
        token: AnimationToken,
        start_frame: int,
        total_frames: int,
    ):
        """Animate a single sign definition over the given frame range."""
        frames = sign_def.frames
        if not frames:
            return

        for i in range(len(frames) - 1):
            frame_a = frames[i]
            frame_b = frames[i + 1]

            # Frame range for this segment
            seg_start = start_frame + int(frame_a.time * total_frames)
            seg_end = start_frame + int(frame_b.time * total_frames)

            if seg_end <= seg_start:
                continue

            easing = get_easing(frame_b.motion_type)

            # Insert keyframes at segment boundaries
            self._apply_sign_frame(frame_a, seg_start, token)

            # For smooth motion, add intermediate keyframes
            # Slightly denser interpolation yields smoother hand trajectories
            # and cleaner readability at sign transitions.
            n_intermediates = min(max((seg_end - seg_start) // 3, 2), 12)
            for j in range(1, n_intermediates + 1):
                t = j / n_intermediates
                t_eased = easing(t)
                interp_frame = seg_start + int(t * (seg_end - seg_start))

                self._apply_interpolated_frame(
                    frame_a, frame_b, t_eased, interp_frame, token
                )

        # Apply the last frame
        last_frame = frames[-1]
        last_frame_num = start_frame + int(last_frame.time * total_frames)
        self._apply_sign_frame(last_frame, last_frame_num, token)

    def _apply_sign_frame(
        self,
        sign_frame: SignFrame,
        frame: int,
        token: AnimationToken,
    ):
        """Apply a single SignFrame to the armature at the given frame."""
        pose_bones = self.armature.pose.bones

        # --- Arms ---
        self._apply_arm_pose(
            sign_frame.left_arm, "left", frame, pose_bones
        )
        self._apply_arm_pose(
            sign_frame.right_arm, "right", frame, pose_bones
        )

        # --- Hands (finger poses) ---
        self._apply_hand_shape(
            sign_frame.left_hand_shape, "left", frame, pose_bones
        )
        self._apply_hand_shape(
            sign_frame.right_hand_shape, "right", frame, pose_bones
        )

        # --- Body ---
        self._apply_body_pose(sign_frame.body, frame, pose_bones)

        # --- Facial expression ---
        # Use frame's explicit expression, or sentiment-based expression
        expr_label = sign_frame.facial_expression or token.sentiment_label
        intensity = (
            self.config.sentiment.expression_intensity * token.emphasis
        )

        # Apply subtle sentiment-driven body posture offsets. This keeps
        # non-manual cues aligned with tone while preserving sign readability.
        posture_offset = self._sentiment_posture_offset(expr_label, token.emphasis)
        composed_body_pose = self._combine_body_pose(sign_frame.body, posture_offset)
        self._apply_body_pose(composed_body_pose, frame, pose_bones)

        apply_expression_at_frame(self.mesh, expr_label, frame, intensity)
        apply_head_tilt(self.armature, expr_label, frame, intensity)

    def _apply_interpolated_frame(
        self,
        frame_a: SignFrame,
        frame_b: SignFrame,
        t: float,
        frame: int,
        token: AnimationToken,
    ):
        """Apply an interpolated pose between two sign frames."""
        pose_bones = self.armature.pose.bones

        # Interpolate arm poses
        left_arm = interpolate_arm_pose(frame_a.left_arm, frame_b.left_arm, t)
        right_arm = interpolate_arm_pose(
            frame_a.right_arm, frame_b.right_arm, t
        )
        self._apply_arm_pose(left_arm, "left", frame, pose_bones)
        self._apply_arm_pose(right_arm, "right", frame, pose_bones)

        # Interpolate hand shapes
        self._apply_interpolated_hands(
            frame_a.left_hand_shape, frame_b.left_hand_shape,
            "left", t, frame, pose_bones,
        )
        self._apply_interpolated_hands(
            frame_a.right_hand_shape, frame_b.right_hand_shape,
            "right", t, frame, pose_bones,
        )

        # Interpolate body
        body = interpolate_body_pose(frame_a.body, frame_b.body, t)

        # Facial expression (blend between frame expressions)
        expr_a = frame_a.facial_expression or token.sentiment_label
        expr_b = frame_b.facial_expression or token.sentiment_label
        expr_for_posture = expr_a if t < 0.5 else expr_b
        intensity = (
            self.config.sentiment.expression_intensity * token.emphasis
        )

        posture_offset = self._sentiment_posture_offset(expr_for_posture, token.emphasis)
        composed_body_pose = self._combine_body_pose(body, posture_offset)
        self._apply_body_pose(composed_body_pose, frame, pose_bones)

        if expr_a == expr_b:
            apply_expression_at_frame(self.mesh, expr_a, frame, intensity)
        else:
            # Blend between two different expressions
            from animation.facial_expressions import apply_blended_expression
            apply_blended_expression(
                self.mesh, expr_a, expr_b, t, frame, intensity
            )

    # ── Arm pose to bones ─────────────────────────────────────

    # Palm correction: with bone roll=0, palms face down in rest pose.
    # For sign language we need palms facing forward (-Y world).
    # Apply a 90° Y-twist on the hand bone so the palm faces forward
    # before any sign-specific hand rotation is layered on top.
    _HAND_CORRECTION = {
        "left":  Euler((0, -math.pi / 2, 0), "XYZ").to_matrix(),
        "right": Euler((0, math.pi / 2, 0), "XYZ").to_matrix(),
    }

    # Forward bias for upper arm bones.
    # The sign data was authored with small rotations that leave the arms
    # in near-T-pose.  In real sign language the elbows are always well
    # in front of the body.  We add a constant Z-axis bias (forward) and
    # a small X-axis bias (slight upward lift) so every pose naturally
    # brings the arms in front.
    _UPPER_ARM_FWD_BIAS = {
        "left":  (0.10, 0.0,  0.35),   # +X = slight lift, +Z = forward
        "right": (0.10, 0.0, -0.35),   # Z negated for right side
    }

    def _apply_arm_pose(
        self,
        arm_pose: ArmPose,
        side: str,
        frame: int,
        pose_bones,
    ):
        """Set bone rotations for an arm pose."""
        bone_map = ARM_BONE_MAP[side]

        rotations = {
            bone_map["upper_arm"]: arm_pose.upper_arm_rotation,
            bone_map["lower_arm"]: arm_pose.lower_arm_rotation,
            bone_map["hand"]: arm_pose.hand_rotation,
        }

        for bone_name, rotation in rotations.items():
            bone = pose_bones.get(bone_name)
            if bone is None:
                continue
            bone.rotation_mode = "XYZ"

            # For hand bones, compose palm-correction with sign rotation
            if bone_name == bone_map["hand"]:
                correction = self._HAND_CORRECTION[side]
                sign_rot = Euler(rotation, "XYZ").to_matrix()
                final = (sign_rot @ correction).to_euler("XYZ")
                bone.rotation_euler = final
            elif bone_name == bone_map["upper_arm"]:
                # Add forward bias so arms come in front of the body
                bias = self._UPPER_ARM_FWD_BIAS[side]
                rx = rotation[0] + bias[0]
                ry = rotation[1] + bias[1]
                rz = rotation[2] + bias[2]
                bone.rotation_euler = Euler((rx, ry, rz), "XYZ")
            else:
                bone.rotation_euler = Euler(rotation, "XYZ")

            bone.keyframe_insert(data_path="rotation_euler", frame=frame)

    # ── Hand shapes to finger bones ───────────────────────────

    def _apply_hand_shape(
        self,
        shape_name: str,
        side: str,
        frame: int,
        pose_bones,
    ):
        """Apply a named hand pose to finger bones."""
        hand_pose = HAND_POSES.get(shape_name)
        if hand_pose is None:
            return

        finger_bones = FINGER_BONES.get(side, {})
        finger_data = {
            "thumb": hand_pose.thumb,
            "index": hand_pose.index,
            "middle": hand_pose.middle,
            "ring": hand_pose.ring,
            "pinky": hand_pose.pinky,
        }

        for finger_name, finger_pose in finger_data.items():
            bone_names = finger_bones.get(finger_name, [])
            rotations = [
                finger_pose.seg_1,
                finger_pose.seg_2,
                finger_pose.seg_3,
            ]

            for bone_name, rotation in zip(bone_names, rotations):
                bone = pose_bones.get(bone_name)
                if bone is None:
                    continue
                bone.rotation_mode = "XYZ"
                bone.rotation_euler = Euler(rotation, "XYZ")
                bone.keyframe_insert(
                    data_path="rotation_euler", frame=frame
                )

    def _apply_interpolated_hands(
        self,
        shape_a: str,
        shape_b: str,
        side: str,
        t: float,
        frame: int,
        pose_bones,
    ):
        """Interpolate between two hand shapes and apply."""
        pose_a = HAND_POSES.get(shape_a)
        pose_b = HAND_POSES.get(shape_b)

        if pose_a is None and pose_b is None:
            return
        if pose_a is None:
            pose_a = HAND_POSES.get("relaxed", pose_b)
        if pose_b is None:
            pose_b = HAND_POSES.get("relaxed", pose_a)

        interpolated = interpolate_hand_pose(pose_a, pose_b, t)

        # Build a temporary entry and apply
        finger_bones = FINGER_BONES.get(side, {})
        finger_data = {
            "thumb": interpolated.thumb,
            "index": interpolated.index,
            "middle": interpolated.middle,
            "ring": interpolated.ring,
            "pinky": interpolated.pinky,
        }

        for finger_name, finger_pose in finger_data.items():
            bone_names = finger_bones.get(finger_name, [])
            rotations = [
                finger_pose.seg_1,
                finger_pose.seg_2,
                finger_pose.seg_3,
            ]
            for bone_name, rotation in zip(bone_names, rotations):
                bone = pose_bones.get(bone_name)
                if bone is None:
                    continue
                bone.rotation_mode = "XYZ"
                bone.rotation_euler = Euler(rotation, "XYZ")
                bone.keyframe_insert(
                    data_path="rotation_euler", frame=frame
                )

    # ── Body pose to bones ────────────────────────────────────

    def _apply_body_pose(
        self,
        body_pose: BodyPose,
        frame: int,
        pose_bones,
    ):
        """Apply body pose rotations."""
        rotations = {
            BODY_BONE_MAP["spine"]: body_pose.spine_rotation,
            BODY_BONE_MAP["head"]: body_pose.head_rotation,
            BODY_BONE_MAP["neck"]: body_pose.neck_rotation,
        }

        for bone_name, rotation in rotations.items():
            bone = pose_bones.get(bone_name)
            if bone is None:
                continue
            bone.rotation_mode = "XYZ"
            bone.rotation_euler = Euler(rotation, "XYZ")
            bone.keyframe_insert(data_path="rotation_euler", frame=frame)

    # ── Neutral pose ──────────────────────────────────────────

    def _set_neutral_pose(self, frame: int):
        """Set the character to a relaxed neutral pose."""
        pose_bones = self.armature.pose.bones
        neutral_arm = ArmPose(
            upper_arm_rotation=(0, 0, 0),
            lower_arm_rotation=(0.15, 0, 0),  # Slight elbow bend
            hand_rotation=(0, 0, 0),
        )
        neutral_body = BodyPose()

        self._apply_arm_pose(neutral_arm, "left", frame, pose_bones)
        self._apply_arm_pose(neutral_arm, "right", frame, pose_bones)
        self._apply_body_pose(neutral_body, frame, pose_bones)
        self._apply_hand_shape("relaxed", "left", frame, pose_bones)
        self._apply_hand_shape("relaxed", "right", frame, pose_bones)

    def _combine_body_pose(self, base: BodyPose, offset: BodyPose) -> BodyPose:
        """Combine two body poses by summing Euler components."""
        return BodyPose(
            spine_rotation=tuple(a + b for a, b in zip(base.spine_rotation, offset.spine_rotation)),
            head_rotation=tuple(a + b for a, b in zip(base.head_rotation, offset.head_rotation)),
            neck_rotation=tuple(a + b for a, b in zip(base.neck_rotation, offset.neck_rotation)),
        )

    def _sentiment_posture_offset(self, label: str, emphasis: float) -> BodyPose:
        """Return subtle posture offsets derived from sentiment labels."""
        intensity = max(0.0, min(1.0, emphasis))
        k = 0.06 * intensity

        if label in {"positive", "very_positive"}:
            return BodyPose(
                spine_rotation=(-k * 0.25, 0.0, 0.0),
                head_rotation=(-k * 0.2, 0.0, 0.0),
                neck_rotation=(0.0, 0.0, 0.0),
            )
        if label in {"negative", "very_negative", "concerned", "anger", "serious"}:
            return BodyPose(
                spine_rotation=(k * 0.35, 0.0, 0.0),
                head_rotation=(k * 0.25, 0.0, 0.0),
                neck_rotation=(0.0, 0.0, 0.0),
            )
        if label in {"urgent", "emphasis"}:
            return BodyPose(
                spine_rotation=(k * 0.45, 0.0, 0.0),
                head_rotation=(k * 0.2, 0.02 * intensity, 0.0),
                neck_rotation=(0.0, 0.015 * intensity, 0.0),
            )
        return BodyPose()

    def _get_label_tempo_multiplier(self, label: str) -> float:
        """Fine-tune tempo per sentiment label while keeping readability."""
        if label in {"urgent", "emphasis"}:
            return 1.08
        if label in {"serious", "very_negative", "concerned"}:
            return 0.96
        return 1.0

    # ── Tempo scaling ─────────────────────────────────────────

    def _get_tempo_scale(self, sentiment_score: float) -> float:
        """
        Adjust animation tempo based on sentiment.

        Positive → slightly faster (energetic)
        Negative → slightly slower (deliberate)
        """
        scale_range = self.config.sentiment.tempo_scale_range
        mid = (scale_range[0] + scale_range[1]) / 2
        half_range = (scale_range[1] - scale_range[0]) / 2

        # Map score (−1 to +1) → tempo (slower for negative, faster for positive)
        return mid - sentiment_score * half_range * 0.5
