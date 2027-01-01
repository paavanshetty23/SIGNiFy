"""Export isolated signs as avatar motion JSON without Blender.

  python tools/export_motion.py                # every usable auto sign
  python tools/export_motion.py hello my
  python tools/export_motion.py --compare DIR  # measure against Blender exports

Writes the same signify-motion-v1 files as the Blender pipeline, using the rig's
rest pose in models/signs/rig_rest.json. Sentences still go through Blender.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'models'))
from signs.motion_files import MOTIONS, load, slug  # noqa: E402

FPS, HOLD = 30, 6
UPPER, LOWER, SEGMENT, THUMB_SEGMENT = .30, .28, .07 / 3, .03
# Rig space (+X performer right, +Y forward, +Z up) to the avatar's Y-up space.
TO_AVATAR = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)
FINGERS = ['Thumb', 'Index', 'Middle', 'Ring', 'Little']
SEGMENTS = {f: ['Metacarpal', 'Proximal', 'Distal'] if f == 'Thumb' else ['Proximal', 'Intermediate', 'Distal'] for f in FINGERS}


def quat_to_matrix(q):
    x, y, z, w = np.moveaxis(np.asarray(q, float), -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1),
                     np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1),
                     np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)


def matrix_to_quat(m):
    """Largest eigenvector of the quaternion form; stable for every rotation."""
    k = np.zeros((*m.shape[:-2], 4, 4))
    k[..., 0, 0] = m[..., 0, 0] - m[..., 1, 1] - m[..., 2, 2]
    k[..., 1, 1] = m[..., 1, 1] - m[..., 0, 0] - m[..., 2, 2]
    k[..., 2, 2] = m[..., 2, 2] - m[..., 0, 0] - m[..., 1, 1]
    k[..., 3, 3] = m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2]
    for i, j, v in [(0, 1, m[..., 0, 1] + m[..., 1, 0]), (0, 2, m[..., 0, 2] + m[..., 2, 0]), (1, 2, m[..., 1, 2] + m[..., 2, 1]),
                    (0, 3, m[..., 2, 1] - m[..., 1, 2]), (1, 3, m[..., 0, 2] - m[..., 2, 0]), (2, 3, m[..., 1, 0] - m[..., 0, 1])]:
        k[..., i, j] = k[..., j, i] = v
    return np.linalg.eigh(k)[1][..., -1]


def euler(angles):
    x, y, z = np.moveaxis(np.asarray(angles, float), -1, 0)
    o, i = np.zeros_like(x), np.ones_like(x)
    make = lambda rows: np.stack([np.stack(r, -1) for r in rows], -2)
    rx = make([(i, o, o), (o, np.cos(x), -np.sin(x)), (o, np.sin(x), np.cos(x))])
    ry = make([(np.cos(y), o, np.sin(y)), (o, i, o), (-np.sin(y), o, np.cos(y))])
    rz = make([(np.cos(z), -np.sin(z), o), (np.sin(z), np.cos(z), o), (o, o, i)])
    return rz @ ry @ rx


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def frame_axes(y, normal):
    y = unit(y)
    z = unit(normal - y * (normal * y).sum(-1, keepdims=True))
    return np.stack([np.cross(y, z), y, z], -1)


def poses(data):
    """Pose at each avatar frame, placed on whole frames like the Blender animator."""
    from animation.orientation import interpolate_orientation
    total = max(8, int(FPS * data['duration_seconds']))
    frames = data['frames']
    at = np.array([int(f['t'] * total) for f in frames])
    keep = np.concatenate([np.diff(at) > 0, [True]])
    frames, at = [f for f, k in zip(frames, keep) if k], at[keep]
    count = 1 + total + HOLD
    index = np.arange(count) - 0
    index = np.clip(index, 0, total)
    left = np.clip(np.searchsorted(at, index, 'right') - 1, 0, len(at) - 2)
    u = np.clip((index - at[left]) / (at[left + 1] - at[left]), 0, 1)
    result = {'head': None}
    head = np.array([f['head'] for f in frames], float)
    mix = lambda v: v[left] * (1 - u).reshape(-1, *[1] * (v.ndim - 1)) + v[left + 1] * u.reshape(-1, *[1] * (v.ndim - 1))
    result['head'] = mix(head)
    for side in ('right', 'left'):
        values = {k: np.array([f[side][k] for f in frames], float) for k in ('wrist', 'direction', 'palm', 'fingers')}
        turned = [interpolate_orientation(tuple(values['direction'][a]), tuple(values['palm'][a]), tuple(values['direction'][a + 1]), tuple(values['palm'][a + 1]), float(b)) for a, b in zip(left, u)]
        result[side] = {'wrist': mix(values['wrist']), 'fingers': mix(values['fingers']),
                        'elbow': mix(np.array([f[side]['elbow'] for f in frames], float)) if all('elbow' in f[side] for f in frames) else None,
                        'direction': np.array([t[0] for t in turned]), 'palm': np.array([t[1] for t in turned])}
    return result, total, count


def export(data, rest):
    pose, total, count = poses(data)
    rest_r = {b: TO_AVATAR.T @ quat_to_matrix(v['rotation']) for b, v in rest.items()}
    rest_p = {b: TO_AVATAR.T @ np.array(v['position']) for b, v in rest.items()}
    still = lambda bone: np.repeat(rest_r[bone][None], count, 0)
    rotation = {b: still(b) for b in ('hips', 'spine', 'chest', 'upperChest', 'neck')}
    rotation['head'] = rest_r['head'] @ euler(pose['head'])
    positions = {'head': np.repeat(rest_p['head'][None], count, 0)}
    pinch = np.zeros((count, 2))
    for column, side in enumerate(('left', 'right')):
        hand, sign = pose[side], 1 if side == 'right' else -1
        lift = np.clip((hand['wrist'][:, 2] - 1.32) * .45, 0, .18)
        clavicle = euler(np.stack([lift * 0, lift * 0, sign * lift], -1))
        rotation[side + 'Shoulder'] = rest_r[side + 'Shoulder'] @ clavicle
        offset = rest_r[side + 'Shoulder'].T @ (rest_p[side + 'UpperArm'] - rest_p[side + 'Shoulder'])
        shoulder = rest_p[side + 'Shoulder'] + rotation[side + 'Shoulder'] @ offset
        line = hand['wrist'] - shoulder
        distance = np.clip(np.linalg.norm(line, axis=1), abs(UPPER - LOWER) + .001, UPPER + LOWER - .001)
        line = unit(line)
        wrist = shoulder + line * distance[:, None]
        along = (UPPER ** 2 - LOWER ** 2 + distance ** 2) / (2 * distance)
        height = np.sqrt(np.maximum(0, UPPER ** 2 - along ** 2))
        pole = hand['elbow'] if hand['elbow'] is not None else np.repeat(np.array([[.7 * sign, .5, -.8]]), count, 0)
        across = unit(pole - line * (line * pole).sum(-1, keepdims=True))
        elbow = shoulder + line * along[:, None] + across * height[:, None]
        bend = np.cross(line, across)
        rotation[side + 'UpperArm'] = frame_axes(elbow - shoulder, bend)
        rotation[side + 'LowerArm'] = frame_axes(wrist - elbow, bend)
        palm = rotation[side + 'Hand'] = frame_axes(hand['direction'], hand['palm'])
        positions[side + 'LowerArm'], positions[side + 'Hand'] = elbow, wrist
        tips = []
        for finger, name in enumerate(FINGERS):
            parent, parent_rest, point = palm, rest_r[side + 'Hand'], None
            for joint, segment in enumerate(SEGMENTS[name]):
                bone = side + name + segment
                angles = hand['fingers'][:, 3 * finger + joint] * np.array([1, sign, sign])
                turned = parent @ (parent_rest.T @ rest_r[bone]) @ euler(angles)
                if point is None:
                    point = wrist + palm @ (rest_r[side + 'Hand'].T @ (rest_p[bone] - rest_p[side + 'Hand']))
                point = point + turned[:, :, 1] * (THUMB_SEGMENT if name == 'Thumb' else SEGMENT)
                rotation[bone], parent, parent_rest = turned, turned, rest_r[bone]
            tips.append(point)
        tips = np.stack(tips, 1)
        spread = np.linalg.norm(tips[:, :, None] - tips[:, None], axis=-1).max((1, 2))
        pinch[:, column] = np.clip((.055 - spread) / .025, 0, 1)
    eyes = positions['head'] + rotation['head'] @ (rest_r['head'].T @ (np.array([0, .093, 1.586]) - rest_p['head']))
    bones = list(rest)
    quaternions = np.stack([matrix_to_quat(TO_AVATAR @ rotation[b]) for b in bones], 1)
    for i in range(1, count):
        quaternions[i] *= np.where((quaternions[i] * quaternions[i - 1]).sum(-1, keepdims=True) < 0, -1, 1)
    convert = lambda v: np.round(v @ TO_AVATAR.T, 6)
    moved = {k: convert(v) for k, v in positions.items()}
    eyes = convert(eyes)
    names = ['smile', 'frown', 'mouth_open', 'mouth_down', 'brow_raise', 'brow_lower', 'brow_furrow', 'eye_wide', 'eye_squint', 'blink',
             'smile_closed', 'mouth_frown', 'mouth_teeth', 'mouth_round', 'brow_sad']
    at, key_times = np.clip(np.arange(count) / total, 0, 1), [f['t'] for f in data['frames']]
    face = {n: np.interp(at, key_times, [f.get('face', {}).get(n, 0) for f in data['frames']]) for n in names}
    profile = {'schema': 'signify-motion-v1', 'coordinates': 'Y-up/front+Z/metres', 'fps': FPS, 'start_time': 1 / FPS, 'duration': count / FPS,
               'bones': bones, 'rest': rest, 'review_status': 'unreviewed_avatar_retarget',
               'notes': ['Exported without Blender. Needs fluent ISL review.'],
               'frames': [{'rotations': np.round(quaternions[i], 7).ravel().tolist(), 'positions': {k: v[i].tolist() for k, v in moved.items()},
                           'eyes': eyes[i].tolist(), 'pinch': np.round(pinch[i], 5).tolist(), 'expressions': {n: round(float(face[n][i]), 4) for n in names}} for i in range(count)]}
    timeline = [{'word': data['word'], 'start_frame': 1, 'end_frame': count, 'motion_end_frame': 1 + total, 'unsupported': False,
                 'motion_source': 'authored' if data['method'] == 'authored' else 'auto', 'motion_phase_start': 0, 'motion_phase_end': 1}]
    metadata = {'frame_count': count, 'duration_seconds': round(count / FPS, 2), 'fps': FPS, 'timeline': timeline, 'signer_review': 'required',
                'source': data['source'], 'quality': data['quality'], 'exporter': 'direct'}
    return profile, metadata


def compare(ours, blender):
    a, b = (np.array([f['rotations'] for f in p['frames']]).reshape(len(p['frames']), -1, 4) for p in (ours, blender))
    if a.shape != b.shape:
        return None
    angle = np.degrees(2 * np.arccos(np.clip(np.abs((a * b).sum(-1)), 0, 1)))
    wrists = [np.array([[f['positions'][k] for k in ('leftHand', 'rightHand')] for f in p['frames']]) for p in (ours, blender)]
    return float(np.median(angle)), float(np.percentile(angle, 99)), float(np.linalg.norm(wrists[0] - wrists[1], axis=-1).max() * 1000)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('names', nargs='*')
    parser.add_argument('--motions', type=Path, default=MOTIONS / 'auto')
    parser.add_argument('--out', type=Path, default=ROOT / 'data/auto-motion/export')
    parser.add_argument('--compare', type=Path, help='folder of Blender .motion.json files')
    args = parser.parse_args()
    rest = json.loads((ROOT / 'models/signs/rig_rest.json').read_text(encoding='utf-8'))['rest']
    args.out.mkdir(parents=True, exist_ok=True)
    paths = [args.motions / (slug(n) + '.json') for n in args.names] or sorted(args.motions.glob('*.json'))
    written, results = 0, []
    for path in paths:
        data = load(path)
        if data['quality'].get('grade') == 'red':
            (args.out / (path.stem + '.motion.json')).unlink(missing_ok=True)
            continue
        profile, metadata = export(data, rest)
        (args.out / (path.stem + '.motion.json')).write_text(json.dumps(profile, separators=(',', ':')), encoding='utf-8')
        (args.out / (path.stem + '.metadata.json')).write_text(json.dumps(metadata), encoding='utf-8')
        written += 1
        if args.compare and (args.compare / (path.stem + '.motion.json')).exists():
            results.append((path.stem, compare(profile, json.loads((args.compare / (path.stem + '.motion.json')).read_text(encoding='utf-8')))))
    print(f'{written} signs exported to {args.out}')
    if results:
        bad = [name for name, r in results if r is None]
        good = np.array([r for _, r in results if r is not None])
        print(f'Compared with Blender: {len(good)} signs, {len(bad)} with a different length {bad[:5]}')
        print(f'  joint angle: median {np.median(good[:, 0]):.2f} deg, worst 99th percentile {good[:, 1].max():.2f} deg; largest wrist gap {good[:, 2].max():.1f} mm')


if __name__ == '__main__':
    main()
