"""Calibrate full-clip 2D wrist paths and estimated finger bends to our rig.

Depth and thumb opposition are intentionally retained from manual candidates:
single-camera landmarks are insufficient evidence to certify contact or depth.
"""
import json
import math
import sys
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]


def bend(a, b, c):
    first = [b[i] - a[i] for i in range(3)]
    second = [c[i] - b[i] for i in range(3)]
    divisor = math.sqrt(sum(x*x for x in first) * sum(x*x for x in second))
    return min(1.55, math.acos(max(-1, min(1, sum(x*y for x, y in zip(first, second)) / max(divisor, 1e-9)))))


def main():
    catalog_path = ROOT / 'models/signs/isl_reference_library.json'
    catalog = json.loads(catalog_path.read_text(encoding='utf-8'))
    output = {'schema_version': 1, 'method': 'source_image_plane_wrist_and_estimated_finger_bends',
              'limitations': 'Manual depth, palm orientation and thumb opposition retained; signer approval pending.', 'entries': {}}
    tracks_path = ROOT / 'models/signs/isl_reference_tracks.json'
    if sys.argv[1:]:
        output = json.loads(tracks_path.read_text(encoding='utf-8'))
    for entry in catalog['entries']:
        if sys.argv[1:] and entry['word'] not in sys.argv[1:]:
            continue
        raw = json.loads((ROOT / 'data/isl_references/landmarks' / (entry['word'].replace(' ', '-') + '.json')).read_text())
        source = raw['frames']; width, height = raw['width'], raw['height']
        poses = [f['pose'] for f in source if f['pose'] and min(f['pose'][11][3], f['pose'][12][3]) > .8]
        if not poses:
            raise RuntimeError('No stable shoulders: ' + entry['word'])
        center_x = median((p[11][0] + p[12][0]) * width / 2 for p in poses)
        shoulder_y = median((p[11][1] + p[12][1]) * height / 2 for p in poses)
        horizontal_scale = .44 / median(abs(p[11][0] - p[12][0]) * width for p in poses)
        vertical_scale = .16 / max(30, shoulder_y - median(p[0][1] * height for p in poses))
        frames = [{'time': round(i / (len(source) - 1), 6)} for i in range(len(source))]
        head_values = []
        for frame in source:
            pose = frame['pose']
            if pose is None:
                head_values.append(None); continue
            ear_width = abs(pose[7][0] - pose[8][0]) * width
            if ear_width < width * .04:
                head_values.append(None); continue
            head_values.append(((pose[0][0] - (pose[7][0] + pose[8][0]) / 2) * width / ear_width,
                                (pose[0][1] - (pose[7][1] + pose[8][1]) / 2) * height / ear_width))
        neutral = [value for i, value in enumerate(head_values) if value is not None and (i < len(source)*.15 or i > len(source)*.85)]
        baseline = [median(value[axis] for value in neutral) for axis in range(2)]
        for i, value in enumerate(head_values):
            if value is not None:
                nearby = [v for v in head_values[max(0, i-1):i+2] if v is not None]
                yaw = max(-.25, min(.25, .9 * (median(v[0] for v in nearby) - baseline[0])))
                pitch = max(-.18, min(.18, .7 * (median(v[1] for v in nearby) - baseline[1])))
                frames[i]['head_proxy'] = [round(pitch, 5), round(yaw, 5)]
        quality = {'source_frames': len(source), 'fps': raw['fps'], 'right_hand_frames': 0, 'left_hand_frames': 0,
                   'head_proxy_frames': sum(v is not None for v in head_values),
                   'detected_right_hand_frames': sum(f['right_hand'] is not None for f in source),
                   'detected_left_hand_frames': sum(f['left_hand'] is not None for f in source),
                   'rejected_jumps': 0, 'retained_manual_components': ['depth', 'palm orientation', 'thumb opposition', 'mouth and eyebrow expressions']}
        for side in ['right', 'left']:
            if side == 'left' and entry['word'] not in {
                'help', 'sorry', 'happy', 'friend', 'home', 'school', 'sleep', 'fine',
                'want', 'read', 'book', 'banana', 'teacher', 'love', 'we', 'computer', 'play', 'bring',
                'husband', 'children', 'meet', 'carry', 'create', 'live', 'study',
                'doctor', 'hospital', 'need',
                'family', 'time', 'stand', 'small',
            }:
                continue
            samples = []
            for frame in source:
                hand, pose = frame[side + '_hand'], frame['pose']
                if hand is None or pose is None or min(pose[11][3], pose[12][3]) < .8:
                    samples.append(None); continue
                x, z = -(hand[0][0] * width - center_x) * horizontal_scale, 1.4 - (hand[0][1] * height - shoulder_y) * vertical_scale
                if abs(x) > .65 or not .85 <= z <= 1.72:
                    samples.append(None); continue
                points = [[p[0] * width, p[1] * height, p[2] * width] for p in hand]
                curls = {}
                for name, base in [('index', 5), ('middle', 9), ('ring', 13), ('pinky', 17)]:
                    curls[name] = [round(bend(points[0], points[base], points[base+1]), 4),
                                   round(bend(points[base], points[base+1], points[base+2]), 4),
                                   round(bend(points[base+1], points[base+2], points[base+3]), 4)]
                samples.append({'xz': [x, z], 'curls': curls})
            # Isolated implausible position jumps are withheld rather than hidden.
            for i in range(1, len(samples) - 1):
                if all(samples[j] is not None for j in [i-1, i, i+1]):
                    a, b, c = [samples[j]['xz'] for j in [i-1, i, i+1]]
                    if math.dist(a, b) > .12 and math.dist(b, c) > .12:
                        samples[i] = None; quality['rejected_jumps'] += 1
            for i, sample in enumerate(samples):
                if sample is None:
                    continue
                neighbors = [samples[j] for j in range(max(0, i-1), min(len(samples), i+2)) if samples[j] is not None]
                smoothed = [median(s['xz'][axis] for s in neighbors) for axis in range(2)]
                # Feather each detection run into the manually authored pose.
                distance = min([abs(j-i) for j in range(max(0, i-3), min(len(samples), i+4)) if samples[j] is None] or [4])
                weight = min(1, distance / 3)
                frames[i][side] = {'xz': [round(v, 5) for v in smoothed], 'curls': sample['curls'], 'weight': round(weight, 3)}
                quality[side + '_hand_frames'] += 1
        output['entries'][entry['word']] = {'source_sha256': raw['source_sha256'], 'frames': frames, 'quality': quality}
        entry['motion_review']['full_clip_tracking'] = quality
        entry['motion_review']['status'] = 'full_clip_tracked'
        entry['motion_review']['analysis_method'] = 'Every decoded frame analyzed with MediaPipe Holistic 0.10.21. Image-plane wrist and bend estimates inform the authored motion, and head-motion proxies are blended into it.'
        entry['animation']['version'] = 'reference-tracked-v2'
        entry['animation']['limitations'] = ['Single-camera model estimates refine wrist paths, finger bends and head-motion proxies; depth is not measured.',
            'Palm orientation, thumb opposition, exact contacts, and mouth/eyebrow expressions remain authored and require signer review.']
        print(entry['word'], quality)
    tracks_path.write_text(json.dumps(output, separators=(',', ':')) + '\n', encoding='utf-8')
    catalog_path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
