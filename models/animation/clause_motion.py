"""Candidate clause coarticulation and scoped grammatical nonmanual baking."""
from dataclasses import replace
import math
from animation.transitions import interpolate_arm_pose, interpolate_body_pose
from animation.facial_expressions import interpolate_face
from pipeline.complex_clauses import BOUNDARY_CURVES
from signs.hand_poses import interpolate_hand_pose

# Active intervals in the authored reference candidates, before their return to
# rest. Cropping these is a mechanical bridge, not a claim of native coarticulation.
ACTIVE = {'hello': (.30, .68), 'goodbye': (.26, .72), 'thank you': (.30, .70),
          'please': (.28, .68), 'sorry': (.16, .66), 'yes': (.26, .73), 'no': (.26, .74),
          'help': (.30, .54), 'water': (.28, .68), 'food': (.26, .73),
          'good': (.30, .64), 'bad': (.28, .68), 'happy': (.30, .60), 'sad': (.28, .64),
          'friend': (.36, .66), 'home': (.32, .65), 'come': (.28, .72), 'go': (.28, .68),
          'you': (.30, .66), 'what': (.30, .64),
          'eat': (.26, .50), 'drink': (.26, .59),
          'today': (.21, .62), 'tomorrow': (.23, .60),
          'yesterday': (.30, .62), 'i': (.30, .60), 'name': (.30, .64),
          'school': (.29, .70), 'sleep': (.28, .66), 'fine': (.22, .76),
          'want': (.36, .66), 'like': (.24, .56), 'see': (.35, .66), 'give': (.40, .66),
          'read': (.40, .74), 'book': (.28, .68), 'apple': (.22, .42), 'banana': (.28, .66),
          'mother': (.24, .66), 'teacher': (.28, .54), 'now': (.30, .60), 'love': (.25, .60),
          'he': (.31, .64), 'she': (.33, .67), 'we': (.29, .63), 'they': (.32, .71),
          'computer': (.20, .63), 'play': (.22, .67), 'bring': (.14, .64),
          'husband': (.10, .57), 'my': (.27, .50), 'children': (.18, .44), 'meet': (.22, .50),
          'leave': (.24, .48), 'all': (.28, .58), 'afternoon': (.28, .56), 'carry': (.22, .56),
          'create': (.28, .58), 'from': (.20, .50), 'live': (.28, .60), 'study': (.28, .56),
          'woman': (.30, .56), 'man': (.36, .62), 'girl': (.32, .66), 'tonight': (.30, .64),
          'understand': (.30, .58), 'stop': (.34, .62), 'know': (.30, .52), 'boy': (.20, .50),
          'father': (.24, .56), 'doctor': (.22, .54), 'hospital': (.24, .60), 'hungry': (.26, .48),
          'thirsty': (.22, .54), 'need': (.28, .62),
          'brother': (.20, .56), 'family': (.24, .56), 'sister': (.22, .56), 'evening': (.24, .62),
          'morning': (.24, .62), 'night': (.26, .60), 'time': (.26, .54), 'stand': (.28, .54),
          'wait': (.30, .58), 'small': (.22, .56), 'because': (.26, .52), 'child': (.34, .60)}


def _sample(frames, time):
    for a, b in zip(frames, frames[1:]):
        if a.time <= time <= b.time:
            t = (time-a.time)/(b.time-a.time)
            return replace(a, time=time, left_arm=interpolate_arm_pose(a.left_arm, b.left_arm, t),
                           right_arm=interpolate_arm_pose(a.right_arm, b.right_arm, t),
                           body=interpolate_body_pose(a.body, b.body, t),
                           face=interpolate_face(a.face, b.face, t),
                           left_hand_pose=interpolate_hand_pose(a.left_hand_pose, b.left_hand_pose, t),
                           right_hand_pose=interpolate_hand_pose(a.right_hand_pose, b.right_hand_pose, t))
    return replace(frames[-1], time=time)


def prepare_clause_sign(sign, continues_before, continues_after, active=None):
    if not continues_before and not continues_after:
        return sign
    lo, hi = active or ACTIVE[sign.word]
    lo = lo if continues_before else 0
    hi = hi if continues_after else 1
    frames = [_sample(sign.frames, lo)] + [f for f in sign.frames if lo < f.time < hi] + [_sample(sign.frames, hi)]
    frames = [replace(f, time=(f.time-lo)/(hi-lo)) for f in frames]
    return replace(sign, frames=frames, duration_scale=sign.duration_scale*(hi-lo))


def nonmanual_pose(timeline, words, fps):
    """Return frame -> (head offset, least eye widening, least brow raise), or None without cues."""
    ranges = [(entry['start_frame'], entry['end_frame'], word.get('nonmanuals', []))
              for entry, word in zip(timeline, words) if word.get('grammar')]
    if not any(cues for _, _, cues in ranges):
        return None
    # Use one envelope across the component, so brows and head do not reset
    # between its signs. The offsets are provisional animation values.
    boundaries = []
    for start, end, cues in ranges:
        for kind in BOUNDARY_CURVES:
            if kind not in cues:
                continue
            if boundaries and boundaries[-1][1:] == (start, kind):
                boundaries[-1] = (boundaries[-1][0], end, kind)
            else:
                boundaries.append((start, end, kind))

    def at(frame):
        pitch = yaw = eyes = brows = 0
        cues = next((c for start, end, c in ranges if start <= frame < end), [])
        if 'polar_question' in cues:
            pitch -= .10
            eyes = .35
        if 'content_question' in cues:
            pitch += .12
            brows = .65
        # NEG requires a reviewed manual asset before this path is reachable.
        if 'negation' in cues:
            yaw += .10 * math.sin(frame/fps * 2*math.pi*2)
        for start, end, kind in boundaries:
            if not start <= frame < end:
                continue
            phase = (frame - start) / max(1, end - start - 1)
            curve = BOUNDARY_CURVES[kind]
            for (lo, brow_lo, pitch_lo), (hi, brow_hi, pitch_hi) in zip(curve, curve[1:]):
                if phase <= hi:
                    weight = (phase - lo) / (hi - lo)
                    weight = weight * weight * (3 - 2 * weight)
                    brows = max(brows, (1 - weight) * brow_lo + weight * brow_hi)
                    pitch += (1 - weight) * pitch_lo + weight * pitch_hi
                    break
        return (pitch, yaw, 0), eyes, brows
    return at


def bake_clause_nonmanuals(armature, mesh, timeline, words, final_frame):
    import bpy
    head = armature.pose.bones['Head']
    keys = mesh.data.shape_keys.key_blocks
    cues = nonmanual_pose(timeline, words, bpy.context.scene.render.fps)
    if cues is None:
        return
    # Snapshot the original animation before inserting anything. Sampling while
    # writing additive keys would accumulate offsets through Bezier interpolation.
    snapshots = []
    for frame in range(1, final_frame+1):
        bpy.context.scene.frame_set(frame)
        snapshots.append((head.rotation_euler.copy(), keys['eye_wide'].value, keys['brow_raise'].value))
    for frame, (rotation, eyes, brows) in enumerate(snapshots, 1):
        offset, least_eyes, least_brows = cues(frame)
        rotation.x += offset[0]
        rotation.y += offset[1]
        eyes, brows = max(eyes, least_eyes), max(brows, least_brows)
        head.rotation_euler = rotation
        head.keyframe_insert(data_path='rotation_euler', frame=frame)
        for name, value in [('eye_wide', eyes), ('brow_raise', brows)]:
            keys[name].value = value
            keys[name].keyframe_insert(data_path='value', frame=frame)
