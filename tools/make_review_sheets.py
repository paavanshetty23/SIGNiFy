"""Build side-by-side sheets: video on top, avatar below, at matching moments.

  python tools/make_review_sheets.py --source auto      # after review_auto_signs.py
"""
import argparse
import json
from pathlib import Path
import sys

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'models'))
from signs.motion_files import MOTIONS, load  # noqa: E402


def video_frame(path, index):
    capture = cv2.VideoCapture(str(path))
    capture.set(cv2.CAP_PROP_POS_FRAMES, index)
    ok, image = capture.read()
    capture.release()
    if not ok:
        raise RuntimeError(f'Cannot read frame {index} of {path}')
    return image


def upper_body(image, size):
    height, width = image.shape[:2]
    side = min(width, round(height * (.62 if height > width else 1)))
    left = (width - side) // 2
    return cv2.resize(image[:side, left:left + side], (size, size))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('names', nargs='*')
    parser.add_argument('--source', default='auto', choices=['auto', 'authored', 'builtin'])
    parser.add_argument('--videos', type=Path, default=ROOT / 'data/isl_references')
    parser.add_argument('--size', type=int, default=280)
    parser.add_argument('--signs-per-sheet', type=int, default=4)
    args = parser.parse_args()
    folder = ROOT / 'data/auto-motion/review' / args.source
    names = args.names or sorted(p.name[:-len('.metadata.json')] for p in folder.glob('*.metadata.json'))
    blocks = []
    for name in names:
        data = load(MOTIONS / ('authored' if args.source == 'builtin' else args.source) / (name + '.json'))
        phases = json.loads((folder / (name + '.metadata.json')).read_text(encoding='utf-8'))['still_phases']
        total = round(data['duration_seconds'] * data['source'].get('fps', 25)) - 1
        capture = cv2.VideoCapture(str(args.videos / (data['source']['clip'] + '.mp4')))
        count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        capture.release()
        top, bottom = [], []
        for number, phase in enumerate(phases):
            index = round(phase * total) - data['source']['lead_frames'] if 'lead_frames' in data['source'] else round(phase * (count - 1))
            top.append(upper_body(video_frame(args.videos / (data['source']['clip'] + '.mp4'), int(np.clip(index, 0, count - 1))), args.size))
            bottom.append(cv2.resize(cv2.imread(str(folder / f'{name}-{number}.png')), (args.size, args.size)))
        block = np.vstack([np.hstack(top), np.hstack(bottom)])
        title = f"{data['word']} [{args.source}] {data.get('quality', {}).get('grade', '')}"
        cv2.putText(block, title, (6, 22), cv2.FONT_HERSHEY_SIMPLEX, .65, (0, 0, 255), 2)
        blocks.append(cv2.copyMakeBorder(block, 3, 3, 3, 3, cv2.BORDER_CONSTANT, value=(255, 255, 255)))
    for start in range(0, len(blocks), args.signs_per_sheet):
        group = blocks[start:start + args.signs_per_sheet]
        group += [np.full_like(group[0], 255)] * (len(group) % 2)
        sheet = np.vstack([np.hstack(group[i:i + 2]) for i in range(0, len(group), 2)])
        target = folder / f'sheet-{start // args.signs_per_sheet + 1:03}.jpg'
        cv2.imwrite(str(target), sheet)
        print(target)


if __name__ == '__main__':
    main()
