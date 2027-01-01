"""Avatar-independent Y-up signing tracks, using performer handedness."""
import json
import math
from pathlib import Path

BONES = {'hips': 'Hips', 'spine': 'Spine', 'chest': 'Chest', 'upperChest': 'UpperChest', 'neck': 'Neck', 'head': 'Head'}
for side, prefix in [('right', 'L'), ('left', 'R')]:
    for part in ['Shoulder', 'UpperArm', 'LowerArm', 'Hand']:
        BONES[side+part] = prefix+'_'+part
    for finger in ['Thumb', 'Index', 'Middle', 'Ring', 'Little']:
        segments = ['Metacarpal', 'Proximal', 'Distal'] if finger == 'Thumb' else ['Proximal', 'Intermediate', 'Distal']
        for index, segment in enumerate(segments, 1):
            BONES[side+finger+segment] = f'{prefix}_{"Pinky" if finger == "Little" else finger}_{index}'


def export_motion_profile(armature, mesh, output_path, frame_count, fps):
    import bpy
    from mathutils import Matrix, Vector
    convert = Matrix.Rotation(-math.pi/2, 4, 'X') @ armature.matrix_world
    def quat(matrix):
        q = matrix.to_quaternion().normalized()
        return [round(v, 7) for v in (q.x, q.y, q.z, q.w)]
    def vec(value):
        return [round(v, 6) for v in value]
    rest = {name: {'rotation': quat(convert @ armature.data.bones[bone].matrix_local),
                   'position': vec(convert @ armature.data.bones[bone].head_local)} for name, bone in BONES.items()}
    frames, previous = [], {}
    keys = mesh.data.shape_keys.key_blocks
    expressions = ['smile', 'frown', 'mouth_open', 'mouth_down', 'brow_raise', 'brow_lower', 'brow_furrow', 'eye_wide', 'eye_squint', 'blink',
                   'smile_closed', 'mouth_frown', 'mouth_teeth', 'mouth_round', 'brow_sad']
    head_rest_inverse = armature.data.bones['Head'].matrix_local.inverted()
    for frame in range(1, frame_count+1):
        bpy.context.scene.frame_set(frame)
        rotations = []
        for name, bone in BONES.items():
            values = quat(convert @ armature.pose.bones[bone].matrix)
            if name in previous and sum(a*b for a, b in zip(values, previous[name])) < 0:
                values = [-v for v in values]
            previous[name] = values
            rotations.extend(values)
        positions = {name: vec(convert @ armature.pose.bones[BONES[name]].head)
                     for name in ['head', 'leftHand', 'rightHand', 'leftLowerArm', 'rightLowerArm']}
        eyes = convert @ armature.pose.bones['Head'].matrix @ head_rest_inverse @ Vector((0, .093, 1.586))
        pinch = []
        for prefix in ['R', 'L']:
            tips = [armature.pose.bones[f'{prefix}_{finger}_3'].tail.copy() for finger in ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky']]
            diameter = max((a-b).length for a in tips for b in tips)
            pinch.append(round(max(0, min(1, (.055-diameter)/.025)), 5))
        frames.append({'rotations': rotations, 'positions': positions, 'eyes': vec(eyes), 'pinch': pinch,
                       'expressions': {name: round(keys[name].value, 5) for name in expressions if name in keys}})
    profile = {'schema': 'signify-motion-v1', 'coordinates': 'Y-up/front+Z/metres', 'fps': fps,
               'start_time': 1/fps, 'duration': frame_count/fps, 'bones': list(BONES), 'rest': rest, 'frames': frames,
               'review_status': 'unreviewed_avatar_retarget',
               'notes': ['Retargeted motions need per-avatar finger/contact and fluent ISL review.']}
    path = Path(output_path).with_suffix('.motion.json')
    path.write_text(json.dumps(profile, separators=(',', ':')), encoding='utf-8')
    return {'file': path.name, 'schema': profile['schema'], 'finger_bones': 30,
            'avatar_independent': True, 'review_status': profile['review_status']}
