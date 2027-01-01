"""Measure every decoded reference frame with MediaPipe Holistic.

Run in the optional Python 3.11 motion environment, never in the web backend.
Raw landmarks stay under ignored data/. These are model estimates, not signer
approval or measured 3D motion capture.
"""
from pathlib import Path
import json
import sys
import cv2
import mediapipe as mp

ROOT = Path(__file__).resolve().parents[1]


def coordinates(landmarks, pose=False):
    if landmarks is None:
        return None
    return [[round(point.x, 6), round(point.y, 6), round(point.z, 6)] +
            ([round(point.visibility, 4)] if pose else []) for point in landmarks.landmark]


def main():
    catalog = json.loads((ROOT / 'models/signs/isl_reference_library.json').read_text(encoding='utf-8'))
    output = ROOT / 'data/isl_references/landmarks'
    output.mkdir(parents=True, exist_ok=True)
    for entry in catalog['entries']:
        if sys.argv[1:] and entry['word'] not in sys.argv[1:]:
            continue
        word = entry['word'].replace(' ', '-')
        capture = cv2.VideoCapture(str(ROOT / 'data/isl_references' / (word + '.mp4')))
        if not capture.isOpened():
            raise RuntimeError('Missing reference clip: ' + word)
        fps = capture.get(cv2.CAP_PROP_FPS)
        width, height = capture.get(cv2.CAP_PROP_FRAME_WIDTH), capture.get(cv2.CAP_PROP_FRAME_HEIGHT)
        frames = []
        with mp.solutions.holistic.Holistic(model_complexity=1, smooth_landmarks=True,
                min_detection_confidence=.65, min_tracking_confidence=.7) as tracker:
            while True:
                ok, image = capture.read()
                if not ok:
                    break
                result = tracker.process(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
                frames.append({'time_seconds': len(frames) / fps,
                    'pose': coordinates(result.pose_landmarks, pose=True),
                    'right_hand': coordinates(result.right_hand_landmarks),
                    'left_hand': coordinates(result.left_hand_landmarks)})
        capture.release()
        payload = {'reference_id': entry['id'], 'source_sha256': entry['reference']['local_research_sha256'],
                   'estimator': 'MediaPipe Holistic 0.10.21', 'fps': fps, 'width': width, 'height': height, 'frames': frames}
        (output / (word + '.json')).write_text(json.dumps(payload, separators=(',', ':')), encoding='utf-8')
        print(word, 'frames:', len(frames), 'right hand:', sum(frame['right_hand'] is not None for frame in frames),
              'left hand:', sum(frame['left_hand'] is not None for frame in frames), flush=True)


if __name__ == '__main__':
    main()
