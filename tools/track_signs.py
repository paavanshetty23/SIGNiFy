"""Track sign clips: body, both hands (2D and metric 3D) and face landmarks.

Holistic finds the body and face. Each hand is then re-detected in an enlarged
crop around the wrist, which recovers hands Holistic drops and supplies metric
hand landmarks. Resumable: a clip whose SHA-256 is unchanged is skipped.

Uses only MediaPipe (Apache-2.0). Run in the motion environment:
  .tools/motion-env/Scripts/python.exe tools/track_signs.py                 # catalogue clips
  .tools/motion-env/Scripts/python.exe tools/track_signs.py hello husband
  .tools/motion-env/Scripts/python.exe tools/track_signs.py --videos D:/clips --out data/auto-motion/tracks
"""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import gzip
import hashlib
import json
import os
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'holistic+handcrop-v1'
# Lips, eyes, brows, forehead, chin and face sides: enough for contact and face cues.
FACE = {'lip_top': 13, 'lip_bottom': 14, 'mouth_right': 61, 'mouth_left': 291, 'nose': 1, 'forehead': 10, 'chin': 152,
        'eye_right': 159, 'eye_right_low': 145, 'eye_left': 386, 'eye_left_low': 374, 'brow_right': 105, 'brow_left': 334,
        'side_right': 234, 'side_left': 454}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def output_path(video, out):
    return Path(out) / (Path(video).stem + '.json.gz')


def load_track(path):
    with gzip.open(path, 'rt', encoding='utf-8') as handle:
        return json.load(handle)


def _points(landmarks, visibility=False):
    if landmarks is None:
        return None
    return [[round(p.x, 5), round(p.y, 5), round(p.z, 5)] + ([round(p.visibility, 3)] if visibility else []) for p in landmarks.landmark]


def track_video(video, out):
    import cv2
    import mediapipe as mp
    import numpy as np

    video, target = Path(video), output_path(video, out)
    digest = sha256(video)
    if target.exists():
        try:
            old = load_track(target)
            if old['source_sha256'] == digest and old['tracker'] == VERSION:
                return {'clip': video.stem, 'status': 'cached', 'frames': len(old['frames'])}
        except (OSError, EOFError, KeyError, ValueError):
            pass  # Interrupted or old file: track again.
    capture = cv2.VideoCapture(str(video))
    if not capture.isOpened():
        raise RuntimeError('Cannot open ' + str(video))
    fps = capture.get(cv2.CAP_PROP_FPS) or 25
    frames, began = [], time.time()
    width = height = 0
    with mp.solutions.holistic.Holistic(model_complexity=1, min_detection_confidence=.5, min_tracking_confidence=.5) as body, \
            mp.solutions.hands.Hands(static_image_mode=True, max_num_hands=2, model_complexity=1, min_detection_confidence=.35) as hands:
        while True:
            ok, image = capture.read()
            if not ok:
                break
            height, width = image.shape[:2]
            image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            result = body.process(image)
            frame = {'pose': _points(result.pose_landmarks, True), 'pose_world': _points(result.pose_world_landmarks, True),
                     'face': None, 'right': None, 'left': None}
            if result.face_landmarks:
                face = result.face_landmarks.landmark
                frame['face'] = {name: [round(face[i].x, 5), round(face[i].y, 5), round(face[i].z, 5)] for name, i in FACE.items()}
            fallback = {'right': _points(result.right_hand_landmarks), 'left': _points(result.left_hand_landmarks)}
            if frame['pose']:
                pose = np.array(frame['pose'])
                size = np.array([width, height])
                shoulder = np.linalg.norm((pose[11, :2] - pose[12, :2]) * size)
                wrists = {'right': pose[16, :2] * size, 'left': pose[15, :2] * size}
                for side, elbow, knuckle in [('right', 14, 20), ('left', 13, 19)]:
                    other = wrists['left' if side == 'right' else 'right']
                    wrist = wrists[side]
                    centre = pose[knuckle, :2] * size
                    if fallback[side]:
                        centre = np.array(fallback[side])[:, :2].mean(0) * size
                    half = max(40, shoulder * .55)
                    x0, y0 = (np.maximum(centre - half, 0)).astype(int)
                    x1, y1 = (np.minimum(centre + half, size)).astype(int)
                    if x1 - x0 < 24 or y1 - y0 < 24:
                        continue
                    crop = cv2.resize(image[y0:y1, x0:x1], None, fx=320 / (x1 - x0), fy=320 / (x1 - x0), interpolation=cv2.INTER_CUBIC)
                    found = hands.process(crop)
                    best = None
                    for i, landmarks in enumerate(found.multi_hand_landmarks or []):
                        points = np.array([[p.x, p.y, p.z] for p in landmarks.landmark])
                        pixels = points[:, :2] * [x1 - x0, y1 - y0] + [x0, y0]
                        distance = np.linalg.norm(pixels[0] - wrist)
                        # MediaPipe labels assume a mirrored selfie image; these clips are not mirrored.
                        label = found.multi_handedness[i].classification[0]
                        same = (label.label == 'Left') == (side == 'right')
                        # When hands meet, a wrong-handed detection is the other hand.
                        cost = distance + (0 if same else shoulder * .35)
                        if distance < shoulder * .40 and distance < np.linalg.norm(pixels[0] - other) + shoulder * .12 and (best is None or cost < best[0]):
                            world = [[round(p.x, 5), round(p.y, 5), round(p.z, 5)] for p in found.multi_hand_world_landmarks[i].landmark]
                            best = (cost, {'image': [[round(float(a / width), 5), round(float(b / height), 5)] for a, b in pixels],
                                           'world': world, 'score': round(label.score, 3), 'handedness_agrees': bool(same), 'origin': 'crop'})
                    if best:
                        frame[side] = best[1]
                    elif fallback[side]:
                        points = np.array(fallback[side]) * [width, height, width]
                        points -= points[0]
                        points *= .09 / max(np.linalg.norm(points[9]), 1e-6)
                        frame[side] = {'image': [p[:2] for p in fallback[side]], 'world': np.round(points, 5).tolist(),
                                       'score': .4, 'handedness_agrees': True, 'origin': 'holistic'}
            frames.append(frame)
    capture.release()
    if not frames:
        raise RuntimeError('No frames decoded from ' + str(video))
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(f'.{os.getpid()}.tmp')
    with gzip.open(temporary, 'wt', encoding='utf-8') as handle:
        json.dump({'schema_version': 1, 'tracker': VERSION, 'clip': video.stem, 'source_sha256': digest, 'fps': fps,
                   'width': width, 'height': height, 'frames': frames}, handle, separators=(',', ':'))
    os.replace(temporary, target)
    return {'clip': video.stem, 'status': 'tracked', 'frames': len(frames), 'seconds': round(time.time() - began, 1),
            'right': sum(f['right'] is not None for f in frames), 'left': sum(f['left'] is not None for f in frames)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('names', nargs='*', help='clip names; default is all')
    parser.add_argument('--videos', type=Path, default=ROOT / 'data/isl_references')
    parser.add_argument('--out', type=Path, default=ROOT / 'data/auto-motion/tracks')
    parser.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) // 2))
    args = parser.parse_args()
    if args.names:
        videos = [args.videos / (name.replace(' ', '-') + '.mp4') for name in args.names]
    elif args.videos == ROOT / 'data/isl_references':
        catalog = json.loads((ROOT / 'models/signs/isl_reference_library.json').read_text(encoding='utf-8'))
        videos = [args.videos / (entry['word'].replace(' ', '-') + '.mp4') for entry in catalog['entries']]
    else:
        videos = sorted(args.videos.glob('*.mp4'))
    failures, began = [], time.time()
    with ProcessPoolExecutor(args.workers) as pool:
        jobs = {pool.submit(track_video, video, args.out): video for video in videos}
        for number, job in enumerate(as_completed(jobs), 1):
            try:
                print(f'[{number}/{len(jobs)}]', job.result(), flush=True)
            except Exception as error:  # One bad clip must not stop a long batch.
                failures.append({'clip': jobs[job].stem, 'error': str(error)})
                print(f'[{number}/{len(jobs)}] FAILED', failures[-1], flush=True)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'failures.json').write_text(json.dumps(failures, indent=2), encoding='utf-8')
    print(f'{len(jobs) - len(failures)} ok, {len(failures)} failed, {time.time() - began:.0f} s')
    raise SystemExit(bool(failures))


if __name__ == '__main__':
    main()
