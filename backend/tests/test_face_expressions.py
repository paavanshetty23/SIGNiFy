"""Measured facial expressions reach the avatar."""
import json
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'models')]
from export_motion import MOTIONS, export  # noqa: E402
from face_expressions import CHANNELS, expressions  # noqa: E402
from signs.motion_files import load, to_sign  # noqa: E402

FACE = {'brow_right_inner': (-15, -28, 0), 'brow_right_mid': (-32, -32, 0), 'brow_right_outer': (-50, -25, 0), 'brow_left_inner': (15, -28, 0),
        'brow_left_mid': (32, -32, 0), 'brow_left_outer': (50, -25, 0), 'eye_right_top': (-32, -5, 0), 'eye_right_low': (-32, 5, 0),
        'eye_right_out': (-50, 0, 0), 'eye_right_in': (-18, 0, 0), 'eye_left_top': (32, -5, 0), 'eye_left_low': (32, 5, 0), 'eye_left_out': (50, 0, 0),
        'eye_left_in': (18, 0, 0), 'lip_top_in': (0, 60, 0), 'lip_low_in': (0, 61, 0), 'lip_top_out': (0, 55, 0), 'lip_low_out': (0, 67, 0),
        'mouth_right': (-27, 61.8, 0), 'mouth_left': (27, 61.8, 0), 'nose_base': (0, 38, 0), 'nose_bridge': (0, 0, 0), 'chin': (0, 95, 0),
        'forehead': (0, -70, 0), 'side_right': (-70, 10, 0), 'side_left': (70, 10, 0)}


def clip(change, covered=()):
    """60 frames; the middle 20 have the given landmark shifts."""
    frames = []
    for i in range(60):
        points = {k: list(v) for k, v in FACE.items()}
        if 20 <= i < 40:
            for name, shift in change.items():
                points[name] = [a + b for a, b in zip(points[name], shift)]
        frames.append({'points': points, 'covered': list(covered) if 20 <= i < 40 else []})
    return {'fps': 25, 'frames': frames}


class FaceTests(unittest.TestCase):
    def middle(self, *args, **kwargs):
        values = expressions(clip(*args, **kwargs), (20, 39))
        self.assertEqual(set(values), set(CHANNELS))
        for v in values.values():
            self.assertTrue(np.all((v >= 0) & (v <= 1)))
            self.assertLess(v[2], .05)  # The resting face stays neutral.
        return {k: float(v[30]) for k, v in values.items()}

    def test_each_movement_reaches_its_channel(self):
        self.assertGreater(self.middle({'mouth_right': (-2, -5, 0), 'mouth_left': (2, -5, 0)})['smile_closed'], .7)
        self.assertGreater(self.middle({'mouth_right': (0, 5, 0), 'mouth_left': (0, 5, 0)})['mouth_frown'], .7)
        up, down = ({n: (0, d, 0) for n in FACE if n.startswith('brow')} for d in (-6, 6))
        self.assertGreater(self.middle(up)['brow_raise'], .7)
        self.assertGreater(self.middle(down)['brow_lower'], .7)
        self.assertGreater(self.middle({'lip_low_in': (0, 22, 0), 'lip_low_out': (0, 22, 0)})['mouth_open'], .7)

    def test_hidden_mouth_is_not_guessed(self):
        hidden = self.middle({'lip_low_in': (0, 22, 0)}, covered=('mouth',))
        self.assertLess(hidden['mouth_open'], .05)

    def test_converted_signs_carry_expressions_to_the_avatar(self):
        rest = json.loads((ROOT / 'models/signs/rig_rest.json').read_text())
        for word, channel in (('happy', 'smile_closed'), ('sad', 'mouth_frown'), ('laugh', 'smile'), ('what', 'brow_raise')):
            data = load(MOTIONS / 'auto' / f'{word}.json')
            self.assertGreater(max(f.face.get(channel, 0) for f in to_sign(data).frames), .2, word)
            profile, _ = export(data, rest.get('rest', rest))
            self.assertGreater(max(f['expressions'][channel] for f in profile['frames']), .2, word)


if __name__ == '__main__':
    unittest.main()
