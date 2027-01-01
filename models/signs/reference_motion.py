"""Refine authored candidates using reliable full-clip reference measurements."""
from bisect import bisect_right
from dataclasses import replace
from functools import lru_cache
import json
from pathlib import Path

from animation.transitions import interpolate_arm_pose, interpolate_body_pose, get_easing
from .hand_poses import HAND_POSES, interpolate_hand_pose


# Signs whose iconic handshapes (fist, thumb_up, pinched_all, c_shape, o_shape, point, claw)
# are distorted by single-camera 2D curl estimation should keep authored curls.
_PRESERVE_AUTHORED_HANDSHAPES = {"fist", "thumb_up", "pinched_all", "gathered_soft", "c_shape", "o_shape", "point", "claw", "temporal_hook", "v_shape", "see_v", "we_clasp", "y_shape"}
_PRESERVE_AUTHORED_HANDSHAPES.update({"husband_open", "husband_pinch"})

# Signs where authored contact/trajectory is critical for intelligibility.
_PRESERVE_AUTHORED_WRIST_XZ = {
    "hello", "goodbye", "help", "thank you", "please", "sorry", "yes", "no", "water", "food",
    "good", "bad", "happy", "sad", "friend", "home", "come", "go", "you", "what",
    "eat", "drink", "today", "tomorrow",
    "yesterday", "i", "name", "school", "sleep", "fine",
    "want", "like", "see", "give", "read", "book", "apple", "banana", "mother", "teacher", "now", "love",
    "he", "she", "we", "they", "computer", "play", "bring",
    "husband", "my", "children", "meet", "leave", "all", "afternoon", "carry", "create", "from", "live", "study",
    "woman", "man", "girl", "tonight", "understand", "stop", "know", "boy", "father", "doctor", "hospital", "hungry", "thirsty", "need",
    "brother", "family", "sister", "evening", "morning", "night", "time", "stand", "wait", "small", "because", "child",
}


@lru_cache(maxsize=1)
def _all_tracks():
    return json.loads(Path(__file__).with_name('isl_reference_tracks.json').read_text(encoding='utf-8'))['entries']


def refine_frames(word, authored):
    tracks = _all_tracks()[word]['frames']
    # Downsample dense 25fps tracks to <=45 evenly-spaced samples (always keeping
    # endpoints) so Blender's integer-frame mapping never skips or collides frames.
    if len(tracks) > 45:
        step_indices = sorted({0, len(tracks) - 1} | {int(round(i * (len(tracks) - 1) / 44)) for i in range(45)})
        tracks = [tracks[i] for i in step_indices]
    # Keep exact authored contact, reversal and handshape keys. Uniform sampling
    # alone can miss a short hold or soften a deliberate fingertip contact.
    samples = {sample['time']: sample for sample in tracks}
    for key in authored:
        if key.time not in samples:
            nearest = min(tracks, key=lambda sample: abs(sample['time'] - key.time))
            samples[key.time] = dict(nearest, time=key.time)
    tracks = [samples[time] for time in sorted(samples)]
    times = [frame.time for frame in authored]
    frames = []
    for sample in tracks:
        time = sample['time']
        index = max(0, min(len(authored) - 2, bisect_right(times, time) - 1))
        first, second = authored[index:index+2]
        fraction = (time - first.time) / (second.time - first.time)
        t = get_easing(second.motion_type)(fraction)
        frame = replace(first, time=time,
            left_arm=interpolate_arm_pose(first.left_arm, second.left_arm, t),
            right_arm=interpolate_arm_pose(first.right_arm, second.right_arm, t),
            body=interpolate_body_pose(first.body, second.body, t),
            left_hand_pose=interpolate_hand_pose(HAND_POSES[first.left_hand_shape], HAND_POSES[second.left_hand_shape], t),
            right_hand_pose=interpolate_hand_pose(HAND_POSES[first.right_hand_shape], HAND_POSES[second.right_hand_shape], t))
        if 'head_proxy' in sample:
            pitch, yaw = sample['head_proxy']
            manual = frame.body.head_rotation
            # Preserve strong authored head nods/shakes while blending subtle natural motion.
            frame.body = replace(
                frame.body,
                head_rotation=(
                    manual[0] if abs(manual[0]) > 0.05 else (.4 * manual[0] + .6 * pitch),
                    manual[1] if abs(manual[1]) > 0.05 else .6 * yaw,
                    manual[2],
                ),
            )
        for source_side, rig_side in [('right', 'left'), ('left', 'right')]:
            tracked = sample.get(source_side)
            if tracked is None:
                continue
            weight = tracked['weight']
            if word not in _PRESERVE_AUTHORED_WRIST_XZ:
                arm = getattr(frame, rig_side + '_arm')
                x, y, z = arm.wrist_target
                arm.wrist_target = (x + weight * (tracked['xz'][0] - x), y, z + weight * (tracked['xz'][1] - z))
            shape_a = getattr(first, rig_side + '_hand_shape')
            shape_b = getattr(second, rig_side + '_hand_shape')
            if word == 'home' or shape_a in _PRESERVE_AUTHORED_HANDSHAPES or shape_b in _PRESERVE_AUTHORED_HANDSHAPES:
                continue
            hand = getattr(frame, rig_side + '_hand_pose')
            for finger_name, bends in tracked['curls'].items():
                finger = getattr(hand, finger_name)
                for joint, measured in zip(['seg_1', 'seg_2', 'seg_3'], bends):
                    curl, spread, twist = getattr(finger, joint)
                    setattr(finger, joint, (curl + .35 * weight * (measured - curl), spread, twist))
        frames.append(frame)
    return frames
