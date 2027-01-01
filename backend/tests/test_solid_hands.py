"""Two hands that meet in the video must stay two hands in the converted sign."""
import copy
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'models')]
import convert_signs as convert  # noqa: E402


def hand(x, lean=0.0):
    image = [[x + lean * k * .002, .6 - k * .008, 0] for k in range(21)]
    world = [[lean * k * .002, -k * .008, 0] for k in range(21)]
    return {'image': image, 'world': world, 'score': .95, 'handedness_agrees': True}


def track(count, shared):
    pose = [[.5, .5, 0, 1] for _ in range(33)]
    pose[11], pose[12], pose[15], pose[16] = [.7, .4, 0, 1], [.3, .4, 0, 1], [.54, .6, 0, 1], [.46, .6, 0, 1]
    frames = []
    for i in range(count):
        both = i in shared
        frames.append({'pose': pose, 'right': hand(.47 if both else .40), 'left': hand(.47 if both else .60)})
    return {'width': 1000, 'height': 1000, 'frames': frames}


class SharedHandTests(unittest.TestCase):
    def test_short_overlap_is_left_for_the_neighbouring_frames(self):
        source = track(20, range(8, 12))
        before = copy.deepcopy(source)
        frames = convert.split_shared_hand(source)['frames']
        self.assertEqual(source, before)
        self.assertIsNone(frames[9]['left'])
        self.assertIsNotNone(frames[9]['right'])
        self.assertTrue(frames[9]['left_hidden'])
        self.assertIsNotNone(frames[3]['left'])

    def test_long_overlap_mirrors_the_visible_hand(self):
        frames = convert.split_shared_hand(track(40, range(8, 32)))['frames']
        right, left = frames[20]['right'], frames[20]['left']
        self.assertTrue(left['guessed'])
        self.assertGreater(left['image'][0][0], right['image'][0][0])
        self.assertLess(left['image'][0][0] - right['image'][0][0], .07)

    def test_pressed_palms_end_flat_and_apart(self):
        n = 30
        def side(sign):
            direction = convert.unit(np.tile([sign * .25, .2, .94], (n, 1)))
            palm = np.tile([-sign * .9, -.3, .1], (n, 1))
            palm = convert.unit(palm - direction * (palm * direction).sum(1, keepdims=True))
            return {'direction': direction, 'palm': palm, 'angles': np.full((n, 15, 3), .05), 'wrist': np.tile([sign * .002, .25, 1.2], (n, 1)),
                    'detected': np.ones(n, bool), 'image': np.zeros((n, 21, 2)), 'pixels': np.zeros((n, 2))}
        right, left = side(1), side(-1)
        convert.press_palms(right, left, np.ones(n), n, 100)
        gap = right['wrist'][15] - left['wrist'][15]
        self.assertAlmostEqual(float(np.linalg.norm(gap)), convert.PALM_GAP, places=2)
        self.assertGreater(gap[0], .03)
        self.assertLess(float(right['palm'][15] @ left['palm'][15]), -.9)


if __name__ == '__main__':
    unittest.main()
