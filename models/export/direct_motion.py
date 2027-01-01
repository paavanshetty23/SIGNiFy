"""Turn a sign plan into avatar motion without Blender or any extra package.

Runs the same SignAnimator as the Blender pipeline, but records its poses instead of
keying bones, then solves the joints directly. The public website uses this inside the
visitor's browser, so this module must stay pure Python.
"""
import json
import math
from pathlib import Path
from types import SimpleNamespace

from animation import animator as animator_module, facial_expressions
from animation.clause_motion import nonmanual_pose
from animation.sentence_flow import blend
from config.settings import get_config, update_config
from export.motion_profile import BONES

FPS = 30
UPPER, LOWER, SEGMENT, THUMB_SEGMENT = .30, .28, .07 / 3, .03
# Rig space (+X performer right, +Y forward, +Z up) to the avatar's Y-up space.
TO_AVATAR = ((-1, 0, 0), (0, 0, 1), (0, 1, 0))
FACE = ('smile', 'frown', 'mouth_open', 'mouth_down', 'brow_raise', 'brow_lower', 'brow_furrow', 'eye_wide', 'eye_squint', 'blink',
        'smile_closed', 'mouth_frown', 'mouth_teeth', 'mouth_round', 'brow_sad')
FINGERS = ('Thumb', 'Index', 'Middle', 'Ring', 'Little')
POSE_NAMES = dict(zip(FINGERS, ('thumb', 'index', 'middle', 'ring', 'pinky')))


# -- small matrix helpers (3x3, row tuples) --------------------------------------------

def mul(a, b):
    (a0, a1, a2), (a3, a4, a5), (a6, a7, a8) = a
    (b0, b1, b2), (b3, b4, b5), (b6, b7, b8) = b
    return ((a0 * b0 + a1 * b3 + a2 * b6, a0 * b1 + a1 * b4 + a2 * b7, a0 * b2 + a1 * b5 + a2 * b8),
            (a3 * b0 + a4 * b3 + a5 * b6, a3 * b1 + a4 * b4 + a5 * b7, a3 * b2 + a4 * b5 + a5 * b8),
            (a6 * b0 + a7 * b3 + a8 * b6, a6 * b1 + a7 * b4 + a8 * b7, a6 * b2 + a7 * b5 + a8 * b8))


def turn(m, v):
    return tuple(r[0] * v[0] + r[1] * v[1] + r[2] * v[2] for r in m)


def flip(m):
    return tuple(zip(*m))


def add(a, b, scale=1):
    return (a[0] + b[0] * scale, a[1] + b[1] * scale, a[2] + b[2] * scale)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(v):
    size = math.sqrt(dot(v, v)) or 1e-9
    return (v[0] / size, v[1] / size, v[2] / size)


def euler(angles):
    (cx, sx), (cy, sy), (cz, sz) = ((math.cos(a), math.sin(a)) for a in angles)
    return ((cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx),
            (sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx),
            (-sy, cy * sx, cy * cx))


def axes(along, normal):
    y = unit(along)
    z = add(normal, y, -dot(normal, y))
    if dot(z, z) < 1e-6:
        z = cross(y, (1, 0, 0)) if abs(y[0]) < .9 else cross(y, (0, 1, 0))
    z = unit(z)
    return flip((cross(y, z), y, z))


def to_matrix(q):
    x, y, z, w = q
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)),
            (2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)),
            (2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)))


def to_quaternion(m):
    (a, b, c), (d, e, f), (g, h, i) = m
    # Use the largest component as the divisor; it is always safely above zero.
    size = (1 + a - e - i, 1 - a + e - i, 1 - a - e + i, 1 + a + e + i)
    k = size.index(max(size))
    s = 2 * math.sqrt(size[k])
    q = ((s / 4, (b + d) / s, (c + g) / s, (h - f) / s), ((b + d) / s, s / 4, (f + h) / s, (c - g) / s),
         ((c + g) / s, (f + h) / s, s / 4, (d - b) / s), ((h - f) / s, (c - g) / s, (d - b) / s, s / 4))[k]
    size = math.sqrt(sum(v * v for v in q))
    return [v / size for v in q]


# -- recording the animator ------------------------------------------------------------

class Key:
    """Stands in for one Blender shape key and remembers its keyframes."""

    def __init__(self, name):
        self.name, self.value, self.keys = name, 0.0, {}

    def keyframe_insert(self, data_path, frame):
        self.keys[int(frame)] = self.value


class Face:
    """Stands in for the Blender mesh. It has no geometry, only face channels."""

    def __init__(self):
        self.blocks = {name: Key(name) for name in FACE}
        self.data = SimpleNamespace(shape_keys=SimpleNamespace(key_blocks=Blocks(self.blocks)))


class Blocks:
    def __init__(self, blocks):
        self.blocks, self.get = blocks, blocks.get

    def __iter__(self):
        return iter(self.blocks.values())

    def __getitem__(self, name):
        return self.blocks[name]


class Recorder(animator_module.SignAnimator):
    """The real animator, with poses written to a table instead of bones."""

    def __init__(self, config):
        self.poses, self.bodies = {}, {}
        super().__init__(SimpleNamespace(pose=SimpleNamespace(bones={})), Face(), config)

    def _record(self, frame, **parts):
        self.poses.setdefault(int(frame), {}).update(parts)

    def _apply_arm_pose(self, arm_pose, side, frame, pose_bones):
        if arm_pose.wrist_target is None:
            raise ValueError('This sign has no wrist path, so it needs Blender.')
        self._record(frame, **{side + '_arm': arm_pose})

    def _apply_hand_pose(self, hand_pose, side, frame, pose_bones):
        self._record(frame, **{side + '_hand_pose': hand_pose})

    def _apply_body_pose(self, body_pose, frame, pose_bones):
        self._record(frame, body=body_pose)

    def _bake_nonmanuals(self, tokens):
        """Applied while solving, see solve()."""


def _between(keys, count, mix):
    """Fill every frame from sparse keys; hold the ends."""
    at, result, index = sorted(keys), [], 0
    for frame in range(1, count + 1):
        while index + 1 < len(at) and at[index + 1] <= frame:
            index += 1
        a = at[index]
        if frame <= a or index + 1 == len(at):
            result.append(keys[a])
        else:
            b = at[index + 1]
            result.append(mix(keys[a], keys[b], (frame - a) / (b - a)))
    return result


def _blend_pose(a, b, t):
    empty = {'face': None}
    result = blend(_Pose(**a, **empty), _Pose(**b, **empty), t)
    return {name: getattr(result, name) for name in a}


def _pose_class():
    from dataclasses import make_dataclass
    return make_dataclass('_Pose', ['left_arm', 'right_arm', 'left_hand_pose', 'right_hand_pose', 'body', 'face'])


_Pose = _pose_class()


# -- solving the joints ----------------------------------------------------------------

class Rig:
    def __init__(self, rest):
        self.rest, self.names = rest, list(rest)
        back = flip(TO_AVATAR)
        self.r = {b: mul(back, to_matrix(v['rotation'])) for b, v in rest.items()}
        self.p = {b: turn(back, v['position']) for b, v in rest.items()}
        self.parent, self.local, self.offset = {}, {}, {}
        chain = ['hips', 'spine', 'chest', 'upperChest', 'neck', 'head']
        self.parent.update(zip(chain[1:], chain))
        for side in ('right', 'left'):
            self.parent[side + 'Shoulder'] = 'upperChest'
            self.parent[side + 'UpperArm'] = side + 'Shoulder'
            for finger in FINGERS:
                last = side + 'Hand'
                for bone in self.segments(side, finger):
                    self.parent[bone], last = last, bone
        for bone, parent in self.parent.items():
            back = flip(self.r[parent])
            self.local[bone] = mul(back, self.r[bone])
            self.offset[bone] = turn(back, add(self.p[bone], self.p[parent], -1))
        self.eye = turn(flip(self.r['head']), add((0, .093, 1.586), self.p['head'], -1))

    @staticmethod
    def segments(side, finger):
        return [side + finger + part for part in (('Metacarpal', 'Proximal', 'Distal') if finger == 'Thumb' else ('Proximal', 'Intermediate', 'Distal'))]

    def solve(self, pose, head_offset):
        r, p = {'hips': self.r['hips']}, {'hips': self.p['hips']}

        def child(bone, angles=None):
            parent = self.parent[bone]
            r[bone] = mul(r[parent], self.local[bone])
            if angles and any(angles):
                r[bone] = mul(r[bone], euler(angles))
            p[bone] = add(p[parent], turn(r[parent], self.offset[bone]))
        body = pose['body']
        child('spine', body.spine_rotation)
        child('chest')
        child('upperChest')
        child('neck', body.neck_rotation)
        child('head', add(body.head_rotation, head_offset))
        pinch = []
        # The animator's "left" bones are the performer's right side.
        for side, field, sign in (('left', 'right', -1), ('right', 'left', 1)):
            arm, hand = pose[field + '_arm'], pose[field + '_hand_pose']
            goal = arm.wrist_target
            child(side + 'Shoulder', (0, 0, sign * max(0, min(.18, (goal[2] - 1.32) * .45))))
            bone = side + 'UpperArm'
            parent = self.parent[bone]
            shoulder = add(p[parent], turn(r[parent], self.offset[bone]))
            line = add(goal, shoulder, -1)
            reach = min(max(math.sqrt(dot(line, line)), abs(UPPER - LOWER) + .001), UPPER + LOWER - .001)
            line = unit(line)
            wrist = add(shoulder, line, reach)
            along = (UPPER ** 2 - LOWER ** 2 + reach ** 2) / (2 * reach)
            height = math.sqrt(max(0, UPPER ** 2 - along ** 2))
            pole = arm.elbow_pole or (.7 * sign, .5, -.8)
            across = add(pole, line, -dot(pole, line))
            across = unit(across if dot(across, across) > 1e-6 else cross((0, 1, 0), line))
            elbow = add(add(shoulder, line, along), across, height)
            bend = cross(line, across)
            p[bone], r[bone] = shoulder, axes(add(elbow, shoulder, -1), bend)
            p[side + 'LowerArm'], r[side + 'LowerArm'] = elbow, axes(add(wrist, elbow, -1), bend)
            p[side + 'Hand'], r[side + 'Hand'] = wrist, axes(arm.finger_direction or (0, 0, 1), arm.palm_normal or (0, 1, 0))
            tips = []
            for finger in FINGERS:
                shape = getattr(hand, POSE_NAMES[finger])
                for name, angles in zip(self.segments(side, finger), (shape.seg_1, shape.seg_2, shape.seg_3)):
                    child(name, (angles[0], angles[1] * sign, angles[2] * sign))
                direction = flip(r[name])[1]
                tips.append(add(p[name], direction, THUMB_SEGMENT if finger == 'Thumb' else SEGMENT))
            spread = max(math.dist(a, b) for a in tips for b in tips)
            pinch.append(round(max(0, min(1, (.055 - spread) / .025)), 5))
        eyes = add(p['head'], turn(r['head'], self.eye))
        return r, p, eyes, pinch


def _rounded(v):
    return [round(x, 6) for x in turn(TO_AVATAR, v)]


def build_motion(plan, rest, prepare=None, preview_units=None):
    """Return (motion profile, animation details) for a plan from BlenderService.plan_text.

    prepare(registry) may add signs before the words are looked up.
    """
    from pipeline.reference_catalog import load_catalog
    from pipeline.render_pipeline import _even_pace
    from signs import get_registry
    from signs.motion_files import requested_source
    update_config({'language': {'demo_mode': True, 'enable_fingerspelling': False, 'enable_approximate_fallbacks': False}})
    config = get_config()
    config.language.primary = 'isl'
    registry = get_registry()
    from_files = set(prepare(registry) if prepare else ())
    words, missing = [dict(w) for w in preview_units or plan['units']], []
    for item in words:
        sign = registry.lookup(item['word'], 'isl') if not item.get('unsupported') else None
        item['unsupported'] = not bool(sign and sign.frames and sign.word == item['word'])
        if item['unsupported']:
            missing.append(item['word'])

    # The face helpers only refuse to run without Blender because they usually key a real mesh.
    guards = [(module, module._ensure_bpy) for module in (animator_module, facial_expressions)]
    for module, _ in guards:
        module._ensure_bpy = lambda: None
    try:
        recorder = Recorder(config)
        count = recorder.animate_sequence(words, start_frame=1)
    finally:
        for module, original in guards:
            module._ensure_bpy = original

    poses = _between(recorder.poses, count, _blend_pose)
    face = {name: _between(key.keys, count, lambda a, b, t: a + (b - a) * t) if key.keys else [0] * count
            for name, key in recorder.mesh.blocks.items()}
    cues = nonmanual_pose(recorder.timeline, words, FPS) if any(w.get('grammar') for w in words) else None
    rig, frames, previous = Rig(rest), [], None
    for i, pose in enumerate(poses):
        offset, eyes_wide, brows = cues(i + 1) if cues else ((0, 0, 0), 0, 0)
        r, p, eyes, pinch = rig.solve(pose, offset)
        quaternions = [to_quaternion(mul(TO_AVATAR, r[name])) for name in rig.names]
        if previous:
            quaternions = [[-v for v in q] if sum(a * b for a, b in zip(q, old)) < 0 else q for q, old in zip(quaternions, previous)]
        previous = quaternions
        expressions = {name: round(min(1, max(0, values[i])), 4) for name, values in face.items()}
        expressions['eye_wide'] = round(max(expressions['eye_wide'], eyes_wide), 4)
        expressions['brow_raise'] = round(max(expressions['brow_raise'], brows), 4)
        frames.append({'rotations': [round(v, 7) for q in quaternions for v in q],
                       'positions': {name: _rounded(p[name]) for name in ('head', 'leftHand', 'rightHand', 'leftLowerArm', 'rightLowerArm')},
                       'eyes': _rounded(eyes), 'pinch': pinch, 'expressions': expressions})
    profile = {'schema': 'signify-motion-v1', 'coordinates': 'Y-up/front+Z/metres', 'fps': FPS, 'start_time': 1 / FPS,
               'duration': count / FPS, 'bones': rig.names, 'rest': rest, 'frames': frames, 'review_status': 'unreviewed_avatar_retarget',
               'notes': ['Made without Blender. Needs fluent ISL review.']}

    timeline = [dict(entry, source_start=word.get('source_start'), source_end=word.get('source_end'), unsupported=word.get('unsupported', False))
                for entry, word in zip(recorder.timeline, words)]
    _even_pace(timeline)
    for entry in timeline:
        if entry['word'] in from_files:
            entry['motion_source'] = requested_source()
    used = {w['word'] for w in words if not w['unsupported']}
    details = {'frame_count': count, 'duration_seconds': round(count / FPS, 2), 'fps': FPS, 'signs_found': len(words) - len(missing),
               'signs_missing': missing, 'timeline': timeline, 'signer_review': 'required', 'exporter': 'direct',
               'references': [entry for entry in load_catalog()['entries'] if entry['word'] in used],
               'motion_profile': {'schema': profile['schema'], 'finger_bones': 30}}
    return profile, details


def load_rest():
    return json.loads((Path(__file__).resolve().parents[1] / 'signs/rig_rest.json').read_text(encoding='utf-8'))['rest']


assert len(BONES) == 44
