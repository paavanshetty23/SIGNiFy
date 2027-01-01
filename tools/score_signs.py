"""Score sign motion files against their videos and the blind pose labels.

  python tools/score_signs.py            # score auto, write grades into the files
  python tools/score_signs.py --source authored

Two independent checks:
  labels     palm, direction, finger and handedness labels made by eye before tracking
  video fit  the avatar hand's bones projected back over the tracked hand in every frame
Neither one measures whether a sign is correct ISL.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'models'))
sys.path.insert(0, str(ROOT / 'tools'))
from convert_signs import CHAINS, rig_joints, unit  # noqa: E402
from signs.motion_files import MOTIONS, load, slug, to_sign  # noqa: E402
from track_signs import load_track  # noqa: E402

LABELS = MOTIONS / 'pose_labels.json'


def angle(a, b):
    a, b = unit(a), unit(b)
    return math.degrees(math.acos(max(-1, min(1, float(a @ b)))))


def sample(data, t):
    """Pose at time t, using the same interpolation as the animator."""
    from animation.transitions import get_easing, interpolate_arm_pose
    sign = data.setdefault('_sign', to_sign(data))
    frames = sign.frames
    i = max(0, min(len(frames) - 2, next((k for k, f in enumerate(frames) if f.time > t), len(frames)) - 1))
    a, b = frames[i], frames[i + 1]
    u = get_easing(b.motion_type)((t - a.time) / (b.time - a.time))
    pose = {}
    for side, attribute in (('right', 'left'), ('left', 'right')):
        arm = interpolate_arm_pose(getattr(a, attribute + '_arm'), getattr(b, attribute + '_arm'), u)
        fa, fb = (np.array(data['frames'][k][side]['fingers'], float) for k in (i, i + 1))
        pose[side] = {'wrist': np.array(arm.wrist_target), 'direction': np.array(arm.finger_direction), 'palm': np.array(arm.palm_normal), 'fingers': fa * (1 - u) + fb * u}
    return pose


def clip_time(data, frame, count):
    total = max(2, round(data['duration_seconds'] * data['source']['fps'])) if 'lead_frames' in data['source'] else count
    return min(1, (frame + data['source'].get('lead_frames', 0)) / (total - 1))


def hand_joints(hand, side):
    return rig_joints(hand['direction'][None], hand['palm'][None], hand['fingers'][None], side)[0]


def extended(fingers):
    """Which of index, middle, ring and pinky are straight."""
    flex = np.asarray(fingers)[3:, 0].reshape(4, 3)
    return ''.join('1' if f[1] + f[2] < 1.15 and f.sum() < 1.9 else '0' for f in flex)


def video_fit(data, track):
    """Median angle between avatar and video bones in the image, over the active window."""
    size = np.array([track['width'], track['height']], float)
    lo, hi = data['active']
    count = len(track['frames'])
    errors = {'palm_bones': [], 'finger_bones': []}
    bones = [('palm_bones', 0, k) for k in (5, 9, 17)] + [('finger_bones', c[0], c[3]) for c in CHAINS[1:]]
    for i, frame in enumerate(track['frames']):
        t = clip_time(data, i, count)
        if not lo <= t <= hi:
            continue
        pose = sample(data, t)
        for side in data['hands']:
            if frame[side] is None:
                continue
            image = np.array(frame[side]['image']) * size
            joints = hand_joints(pose[side], side)
            flat = np.stack([-joints[:, 0], -joints[:, 2]], 1)
            span = np.linalg.norm(image[9] - image[0]) + np.linalg.norm(image[5] - image[17])
            for name, a, b in bones:
                v, r = image[b] - image[a], flat[b] - flat[a]
                # A bone pointing at the camera has no reliable image direction.
                if np.linalg.norm(v) < .28 * span or np.linalg.norm(r) < .02:
                    continue
                errors[name].append(angle(v, r))
    return {k: round(float(np.median(v)), 1) if v else None for k, v in errors.items()}


def smoothness(data):
    """Largest hand turn per 1/30 s inside the active window."""
    from animation.orientation import dot, quaternion
    worst = 0
    steps = max(8, round(data['duration_seconds'] * 30))
    previous = {}
    for i in range(steps + 1):
        pose = sample(data, i / steps)
        for side in ('right', 'left'):
            q = quaternion(pose[side]['direction'], pose[side]['palm'])
            if side in previous:
                worst = max(worst, math.degrees(2 * math.acos(min(1, abs(dot(q, previous[side]))))))
            previous[side] = q
    return round(worst, 1)


def label_score(data, label, count):
    pose = sample(data, clip_time(data, label['frame'], count))['right']
    # The labels describe what is visible: where straight fingers point and which way their pads face.
    # A bent knuckle makes that differ from the palm bones (MEET, FAMILY), so use the finger's own frame.
    joints = hand_joints(pose, 'right')
    seen = {'palm': pose['palm'], 'direction': pose['direction']}
    straight = [c for c, flag in zip(CHAINS[1:], label['extended_index_to_pinky'] or '0000') if flag == '1']
    if straight:
        seen['direction'] = unit(sum(unit(joints[c[3]] - joints[c[0]]) for c in straight))
        across = np.cross(pose['direction'], pose['palm'])
        seen['palm'] = unit(np.cross(across, seen['direction']))
    row = {}
    for name in ('palm', 'direction'):
        if label[name]:
            row[name] = round(angle(np.array(label[name], float), seen[name]))
    if label['extended_index_to_pinky']:
        row['fingers'] = sum(a == b for a, b in zip(extended(pose['fingers']), label['extended_index_to_pinky']))
    if label['two_handed'] is not None:
        row['handedness'] = data['two_handed'] == label['two_handed']
    return row


def grade(quality, data):
    """Green: quick review. Amber: inspect and maybe fix. Red: redo by hand; never registered."""
    # A hand hidden behind the other is a known gap, filled from its neighbours or its mirror.
    hidden = quality.get('hidden_by_other_hand', {})
    detected = min(share + hidden.get(side, 0) for side, share in quality['hand_detected_in_active'].items())
    palm, fingers = quality['video_fit']['palm_bones'], quality['video_fit']['finger_bones']
    reasons = []
    if palm is None or palm > 30 or detected < .5 or quality['max_hand_turn_degrees'] > 60:
        level = 'red'
    elif palm > 15 or (fingers or 0) > 25 or detected < .85 or quality['max_hand_turn_degrees'] > 40:
        level = 'amber'
    else:
        level = 'green'
    if detected < .85:
        reasons.append('hand lost by tracker')
    if max(hidden.values(), default=0) > .1:
        reasons.append('one hand hides the other: its shape is inferred')
        level = 'amber' if level == 'green' else level
    if palm is None or palm > 15:
        reasons.append('hand direction differs from video')
    if (fingers or 0) > 25:
        reasons.append('finger shape differs from video')
    if quality['max_hand_turn_degrees'] > 40:
        reasons.append('abrupt hand rotation')
    if any(c['type'] == 'hands' for c in data['contacts']):
        # Touching or clasped hands hide each other from a single camera.
        reasons.append('hands touch: check contact and depth')
        level = 'amber' if level == 'green' else level
    return level, reasons


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--source', default='auto', choices=['auto', 'authored'])
    parser.add_argument('--tracks', type=Path, default=ROOT / 'data/auto-motion/tracks')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    labels = json.loads(LABELS.read_text(encoding='utf-8'))['labels']
    report = {'source': args.source, 'signs': {}, 'labels': {}}
    for path in sorted((MOTIONS / args.source).glob('*.json')):
        data = load(path)
        track = load_track(args.tracks / (data['source']['clip'] + '.json.gz'))
        if data['source']['sha256'] != track['source_sha256']:
            report.setdefault("source_mismatches", []).append(data["word"])
        data['source'].setdefault('fps', track['fps'])
        fit = {'video_fit': video_fit(data, track), 'max_hand_turn_degrees': smoothness(data)}
        if data['word'] in labels:
            report['labels'][data['word']] = label_score(data, labels[data['word']], len(track['frames']))
        if args.source == 'auto':
            quality = {**data['quality'], **fit}
            quality['grade'], quality['reasons'] = grade(quality, data)
            data.pop('_sign', None)
            data['quality'] = fit = quality
            path.write_text(json.dumps(data, separators=(',', ':')), encoding='utf-8')
        report['signs'][data['word']] = fit
    rows = list(report['labels'].values())
    pick = lambda key: [r[key] for r in rows if key in r]
    fits = [s['video_fit'] for s in report['signs'].values()]
    values = lambda key: [f[key] for f in fits if f[key] is not None]
    report['summary'] = {
        'signs': len(fits), 'labelled_signs': len(rows),
        'palm_within_50_degrees': f"{sum(v <= 50 for v in pick('palm'))}/{len(pick('palm'))}",
        'direction_within_45_degrees': f"{sum(v <= 45 for v in pick('direction'))}/{len(pick('direction'))}",
        'fingers_correct': f"{sum(pick('fingers'))}/{4 * len(pick('fingers'))}",
        'handedness_correct': f"{sum(pick('handedness'))}/{len(pick('handedness'))}",
        'median_palm_error': float(np.median(pick('palm'))), 'median_direction_error': float(np.median(pick('direction'))),
        'median_video_palm_bone_error': round(float(np.median(values('palm_bones'))), 1),
        'median_video_finger_bone_error': round(float(np.median(values('finger_bones'))), 1)}
    if args.source == 'auto':
        report['summary']['grades'] = {g: sum(s['grade'] == g for s in report['signs'].values()) for g in ('green', 'amber', 'red')}
    target = args.report or ROOT / f'data/auto-motion/score-{args.source}.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(json.dumps(report['summary'], indent=1))
    print('Report:', target)


if __name__ == '__main__':
    main()
