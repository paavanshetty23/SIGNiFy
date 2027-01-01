"""Signs stored as data: one JSON motion file per sign.

Adding a sign means adding a file. No word lists or per-word code are needed:
the file carries its own active window, handedness, contacts, source and score.

Coordinates match reference_signs.py: +X performer right, +Y toward the camera,
+Z up, metres. Hands use performer handedness; the rig's legacy L bones are the
performer's right side, and that swap happens only in this module.
"""
import json
import math
import os
from pathlib import Path

from .hand_poses import FingerPose, HandPose
from .sign_library import ArmPose, BodyPose, SignDefinition, SignFrame

MOTIONS = Path(__file__).with_name('motions')
SCHEMA = 'signify-sign-motion-v1'
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
ENVIRONMENT = 'SIGNIFY_MOTION_SOURCE'
DECISIONS = MOTIONS / 'review_decisions.json'
WITHHELD = {'fix', 'reject'}


def slug(word):
    return '-'.join(word.lower().split())


def validate(data):
    """Raise ValueError when a motion file could produce a broken animation."""
    def need(condition, message):
        if not condition:
            raise ValueError(f"{data.get('word', '?')}: {message}")

    need(data.get('schema') == SCHEMA, 'unknown schema')
    need(data.get('word') and data.get('duration_seconds', 0) > 0, 'needs a word and a positive duration')
    lo, hi = data['active']
    need(0 <= lo < hi <= 1, 'active window must lie inside 0..1')
    frames = data['frames']
    need(len(frames) >= 2 and frames[0]['t'] == 0 and frames[-1]['t'] == 1, 'frames must span 0..1')
    need(all(a['t'] < b['t'] for a, b in zip(frames, frames[1:])), 'frame times must increase')
    for frame in frames:
        for side in ('right', 'left'):
            hand = frame[side]
            values = [*hand['wrist'], *hand['direction'], *hand['palm'], *hand.get('elbow', []), *(v for joint in hand['fingers'] for v in joint)]
            need(len(hand['fingers']) == 15 and all(math.isfinite(v) for v in values), 'invalid hand values')
            need(abs(math.hypot(*hand['direction']) - 1) < .01 and abs(math.hypot(*hand['palm']) - 1) < .01, 'hand axes must be unit length')
            need(abs(sum(a * b for a, b in zip(hand['direction'], hand['palm']))) < .02, 'hand axes must be perpendicular')
    return data


def load(path):
    return validate(json.loads(Path(path).read_text(encoding='utf-8')))


def _hand_pose(joints):
    joints = [tuple(j) for j in joints]
    return HandPose(name='from_motion_file', **{name: FingerPose(*joints[3 * i:3 * i + 3]) for i, name in enumerate(FINGERS)})


def to_sign(data):
    frames = []
    for frame in data['frames']:
        arms = {side: ArmPose(wrist_target=tuple(frame[side]['wrist']), finger_direction=tuple(frame[side]['direction']),
                              palm_normal=tuple(frame[side]['palm']),
                              elbow_pole=tuple(frame[side]['elbow']) if 'elbow' in frame[side] else None) for side in ('right', 'left')}
        frames.append(SignFrame(time=frame['t'], left_arm=arms['right'], right_arm=arms['left'],
                                left_hand_pose=_hand_pose(frame['right']['fingers']), right_hand_pose=_hand_pose(frame['left']['fingers']),
                                body=BodyPose(head_rotation=tuple(frame['head'])), facial_expression=frame.get('expression'), face=frame.get('face'),
                                motion_type=frame.get('easing', 'linear')))
    return SignDefinition(word=data['word'], language=data.get('language', 'isl'), frames=frames, duration_scale=data['duration_seconds'],
                          is_two_handed=data['two_handed'], category='reference_candidate', review_status='unreviewed', confidence=.5,
                          description=f"{data['method']} motion candidate", tags=['motion_file', data['method']],
                          notes=['source: ' + data['source'].get('url', 'local clip'), 'Signer review pending; not a verified translation.'])


def requested_source():
    """Return 'auto' or 'authored' when the opt-in environment switch is set."""
    value = os.getenv(ENVIRONMENT, '').strip().lower()
    if value and value not in {'auto', 'authored'}:
        raise ValueError(f'{ENVIRONMENT} must be auto or authored')
    return value or None


def decisions():
    """Review decisions by word: {'you': {'decision': 'reject', 'note': ...}}."""
    return json.loads(DECISIONS.read_text(encoding='utf-8'))['signs'] if DECISIONS.exists() else {}


def usable(data, source, reviewed):
    """Red grades and signs a reviewer held back never reach a sentence."""
    if data.get('quality', {}).get('grade') == 'red':
        return False
    return source != 'auto' or reviewed.get(data['word'], {}).get('decision') not in WITHHELD


def review_entry(data, name, built_in, reviewed):
    """What the review page shows about one converted sign."""
    source, quality = data['source'], data.get('quality', {})
    return {'slug': name, 'word': data['word'], 'grade': quality.get('grade'), 'reasons': quality.get('reasons', []),
            'new': data['word'] not in built_in, 'in_use': usable(data, 'auto', reviewed), 'two_handed': data['two_handed'],
            'duration': data['duration_seconds'], 'video_lead': source.get('lead_frames', 0) / source['fps'],
            'source': {key: source.get(key) for key in ('title', 'publisher', 'url')}}


def register_motion_files(registry, source, include_failed=False):
    """Replace or add signs from motions/<source>. Red-graded and held-back files are skipped."""
    from animation.clause_motion import ACTIVE
    registered, reviewed = [], decisions()
    for path in sorted((MOTIONS / source).glob('*.json')):
        data = load(path)
        if not include_failed and not usable(data, source, reviewed):
            continue
        registry.register(to_sign(data))
        ACTIVE[data['word']] = tuple(data['active'])
        registered.append(data['word'])
    return registered


def available_words(source):
    """Words whose motion files may be loaded, so the planner and renderer agree."""
    words, reviewed = set(), decisions()
    for path in (MOTIONS / source).glob('*.json'):
        data = json.loads(path.read_text(encoding='utf-8'))
        if usable(data, source, reviewed):
            words.add(data['word'])
    return words
