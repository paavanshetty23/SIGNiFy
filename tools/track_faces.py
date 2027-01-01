"""Track the signer's face in detail: brows, eyelids, lips and mouth corners.

The main tracker sees a small face. This enlarges the face first, so small changes
such as raised brows, pursed lips or a smile can be measured. It uses only
MediaPipe models (Apache 2.0) and needs the output of tools/track_signs.py.
Resumable: finished clips are skipped.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import gzip
import json
import os
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'facemesh-crop-v1'
# 'right' and 'left' are the signer's own.
POINTS = {
    'brow_right_inner': 55, 'brow_right_mid': 105, 'brow_right_outer': 46, 'brow_left_inner': 285, 'brow_left_mid': 334, 'brow_left_outer': 276,
    'eye_right_top': 159, 'eye_right_low': 145, 'eye_right_out': 33, 'eye_right_in': 133,
    'eye_left_top': 386, 'eye_left_low': 374, 'eye_left_out': 263, 'eye_left_in': 362,
    'lip_top_in': 13, 'lip_low_in': 14, 'lip_top_out': 0, 'lip_low_out': 17, 'mouth_right': 61, 'mouth_left': 291,
    'nose_base': 2, 'nose_bridge': 168, 'chin': 152, 'forehead': 10, 'side_right': 234, 'side_left': 454}


def source_video(clip):
    folder = ROOT / 'data/isl_references'
    return next((p for p in [folder / f'{clip}.mp4', *sorted(folder.glob(f'batches/*/{clip}.mp4'))] if p.is_file()), None)


def hand_boxes(frame, width, height):
    boxes = []
    for side in ('right', 'left'):
        if frame[side]:
            points = [(x * width, y * height) for x, y in frame[side]['image']]
            xs, ys = zip(*points)
            boxes.append((min(xs), min(ys), max(xs), max(ys)))
    return boxes


def track_face(track_path, out):
    import cv2
    import mediapipe as mp
    import numpy as np

    track_path = Path(track_path)
    clip = track_path.name.removesuffix('.json.gz')
    with gzip.open(track_path, 'rt', encoding='utf-8') as handle:
        track = json.load(handle)
    target = Path(out) / f'{clip}.json.gz'
    if target.exists():
        try:
            with gzip.open(target, 'rt', encoding='utf-8') as handle:
                old = json.load(handle)
            if old['source_sha256'] == track['source_sha256'] and old['tracker'] == VERSION:
                return {'clip': clip, 'status': 'cached'}
        except (OSError, EOFError, KeyError, ValueError):
            pass
    video = source_video(clip)
    if not video:
        raise FileNotFoundError('source video is not on this computer')
    width, height = track['width'], track['height']
    boxes = []
    for frame in track['frames']:
        if frame['face']:
            p = np.array(list(frame['face'].values()))[:, :2] * [width, height]
            boxes.append([*p.min(0), *p.max(0)])
    if len(boxes) < 4:
        raise ValueError('no face found by the main tracker')
    x0, y0 = np.percentile(np.array(boxes)[:, :2], 5, axis=0)
    x1, y1 = np.percentile(np.array(boxes)[:, 2:], 95, axis=0)
    size = max(x1 - x0, y1 - y0) * 1.5
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    left, top = int(max(0, cx - size / 2)), int(max(0, cy - size / 2))
    right, low = int(min(width, cx + size / 2)), int(min(height, cy + size / 2))
    scale = 480 / max(right - left, low - top)
    capture, frames = cv2.VideoCapture(str(video)), []
    with mp.solutions.face_mesh.FaceMesh(static_image_mode=False, max_num_faces=1, refine_landmarks=True, min_detection_confidence=.4, min_tracking_confidence=.5) as mesh:
        for frame in track['frames']:
            ok, image = capture.read()
            if not ok:
                break
            crop = cv2.resize(image[top:low, left:right], None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
            found = mesh.process(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
            if not found.multi_face_landmarks:
                frames.append(None)
                continue
            marks, h, w = found.multi_face_landmarks[0].landmark, *crop.shape[:2]
            points = {name: [round(marks[i].x * w, 2), round(marks[i].y * h, 2), round(marks[i].z * w, 2)] for name, i in POINTS.items()}
            # A hand over the mouth or brows hides them, so those readings are guesses.
            covered = {'mouth': False, 'eyes': False}
            for a, b, c, d in hand_boxes(frame, width, height):
                a, b, c, d = ((a - left) * scale, (b - top) * scale, (c - left) * scale, (d - top) * scale)
                for part, names in (('mouth', ('mouth_right', 'mouth_left', 'lip_top_out', 'lip_low_out')), ('eyes', ('brow_right_mid', 'brow_left_mid', 'eye_right_low', 'eye_left_low'))):
                    covered[part] |= any(a <= points[n][0] <= c and b <= points[n][1] <= d for n in names)
            frames.append({'points': points, 'covered': [k for k, v in covered.items() if v]})
    capture.release()
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(f'.{os.getpid()}.tmp')
    with gzip.open(temporary, 'wt', encoding='utf-8') as handle:
        json.dump({'tracker': VERSION, 'clip': clip, 'source_sha256': track['source_sha256'], 'fps': track['fps'], 'frames': frames}, handle, separators=(',', ':'))
    os.replace(temporary, target)
    return {'clip': clip, 'status': 'tracked', 'seen': sum(f is not None for f in frames), 'frames': len(frames)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('names', nargs='*', help='clip names; default is all tracked clips')
    parser.add_argument('--tracks', type=Path, default=ROOT / 'data/auto-motion/tracks')
    parser.add_argument('--out', type=Path, default=ROOT / 'data/auto-motion/faces')
    parser.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) // 2))
    args = parser.parse_args()
    paths = [args.tracks / f'{n}.json.gz' for n in args.names] or sorted(args.tracks.glob('*.json.gz'))
    began, failed = time.time(), 0
    with ProcessPoolExecutor(args.workers) as pool:
        jobs = {pool.submit(track_face, path, args.out): path for path in paths}
        for number, job in enumerate(as_completed(jobs), 1):
            try:
                result = job.result()
                if result['status'] != 'cached':
                    print(f'[{number}/{len(jobs)}]', result, flush=True)
            except Exception as error:  # One bad clip must not stop a long batch.
                failed += 1
                print(f'[{number}/{len(jobs)}] no face data for {jobs[job].name}: {error}', flush=True)
    print(f'{len(jobs) - failed} faces ready, {failed} without face data, {time.time() - began:.0f} s')


if __name__ == '__main__':
    main()
