"""Write the hand-authored signs as motion files, unchanged in motion.

  python tools/export_authored_signs.py

Reads reference_signs.py and clause_motion.ACTIVE, writes models/signs/motions/authored.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'models'))
from animation.clause_motion import ACTIVE  # noqa: E402
from animation.orientation import basis  # noqa: E402
from pipeline.reference_catalog import load_catalog  # noqa: E402
from signs.motion_files import FINGERS, MOTIONS, SCHEMA, slug, validate  # noqa: E402
from signs.reference_signs import register_reference_candidates  # noqa: E402
from signs.sign_library import SignRegistry  # noqa: E402


def hand(arm, pose):
    _, direction, palm = basis(arm.finger_direction, arm.palm_normal)
    return {'wrist': list(arm.wrist_target), 'direction': list(direction), 'palm': list(palm),
            'fingers': [list(getattr(getattr(pose, name), joint)) for name in FINGERS for joint in ('seg_1', 'seg_2', 'seg_3')]}


def authored():
    registry = SignRegistry()
    register_reference_candidates(registry)
    for entry in load_catalog()['entries']:
        sign = registry.lookup(entry['word'], 'isl')
        reference = entry['reference']
        frames = []
        for f in sign.frames:
            frame = {'t': f.time, 'head': list(f.body.head_rotation), 'easing': f.motion_type,
                     'right': hand(f.left_arm, f.left_hand_pose), 'left': hand(f.right_arm, f.right_hand_pose)}
            if f.facial_expression:
                frame['expression'] = f.facial_expression
            frames.append(frame)
        yield validate({'schema': SCHEMA, 'word': sign.word, 'language': 'isl', 'method': 'authored', 'review_status': 'unreviewed',
                        'duration_seconds': sign.duration_scale, 'active': list(ACTIVE[sign.word]), 'two_handed': sign.is_two_handed,
                        'hands': ['left', 'right'] if sign.is_two_handed else ['right'], 'contacts': [],
                        'source': {'clip': slug(sign.word), 'sha256': reference['local_research_sha256'], 'reference_id': entry['id'],
                                   **{k: reference[k] for k in ('url', 'publisher', 'title') if k in reference}},
                        'quality': {}, 'frames': frames})


def main():
    out = MOTIONS / 'authored'
    out.mkdir(parents=True, exist_ok=True)
    count = 0
    for data in authored():
        (out / (slug(data['word']) + '.json')).write_text(json.dumps(data, separators=(',', ':')), encoding='utf-8')
        count += 1
    print(f'{count} authored signs written to {out}')


if __name__ == '__main__':
    main()
