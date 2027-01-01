"""Contracts for data-driven signs: file validity, opt-in loading, safe grading."""
import copy
import json
import math
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'models'))
from animation import clause_motion
from pipeline.reference_catalog import load_catalog
from signs.motion_files import MOTIONS, available_words, load, register_motion_files, requested_source, to_sign, validate
from signs.reference_signs import register_reference_candidates
from signs.sign_library import SignRegistry


class MotionFileTests(unittest.TestCase):
    def setUp(self):
        patcher = patch.dict(clause_motion.ACTIVE)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_every_catalogue_sign_has_valid_auto_and_authored_files(self):
        entries = {entry['word']: entry for entry in load_catalog()['entries']}
        for source in ('auto', 'authored'):
            files = {data['word']: data for data in map(load, (MOTIONS / source).glob('*.json'))}
            self.assertTrue(set(entries) <= set(files), source)
            for data in files.values():
                self.assertEqual(data['review_status'], 'unreviewed')

    def test_authored_files_reproduce_the_python_signs(self):
        built_in, from_files = SignRegistry(), SignRegistry()
        register_reference_candidates(built_in)
        register_motion_files(from_files, 'authored')
        for entry in load_catalog()['entries']:
            a, b = (r.lookup(entry['word'], 'isl') for r in (built_in, from_files))
            self.assertEqual([f.time for f in a.frames], [f.time for f in b.frames])
            self.assertEqual((a.duration_scale, a.is_two_handed), (b.duration_scale, b.is_two_handed))
            for x, y in zip(a.frames, b.frames):
                self.assertEqual(x.left_arm.wrist_target, y.left_arm.wrist_target)
                self.assertEqual(x.right_hand_pose.index, y.right_hand_pose.index)
                self.assertEqual((x.motion_type, x.facial_expression), (y.motion_type, y.facial_expression))

    def test_red_graded_signs_are_never_registered(self):
        red = {d['word'] for d in map(load, (MOTIONS / 'auto').glob('*.json')) if d['quality']['grade'] == 'red'}
        self.assertFalse(red & set(register_motion_files(SignRegistry(), 'auto')))

    def test_loading_is_opt_in(self):
        with patch.dict(os.environ, {'SIGNIFY_MOTION_SOURCE': ''}):
            self.assertIsNone(requested_source())
        with patch.dict(os.environ, {'SIGNIFY_MOTION_SOURCE': 'typo'}):
            self.assertRaises(ValueError, requested_source)

    def test_broken_motion_is_rejected(self):
        good = load(MOTIONS / 'auto/hello.json')
        self.assertEqual(to_sign(good).word, 'hello')
        for change in (lambda d: d['frames'][3]['right']['wrist'].__setitem__(0, math.nan),
                       lambda d: d['frames'][3]['right'].__setitem__('palm', d['frames'][3]['right']['direction']),
                       lambda d: d.__setitem__('active', [.8, .2]),
                       lambda d: d['frames'][3].__setitem__('t', 0)):
            bad = copy.deepcopy(good)
            change(bad)
            self.assertRaises(ValueError, validate, bad)

    def test_planner_and_renderer_agree_on_new_words(self):
        from pipeline.demo_plan import build_demo_plan
        self.assertEqual(available_words('auto'), set(register_motion_files(SignRegistry(), 'auto')))
        segments = [{'start': 0, 'end': 1, 'text': 'teapot'}]
        for setting, unsupported in (('', True), ('auto', False)):
            with patch.dict(os.environ, {'SIGNIFY_MOTION_SOURCE': setting}), patch('signs.motion_files.available_words', return_value={'teapot'}):
                self.assertEqual(build_demo_plan('teapot', segments)[0]['unsupported'], unsupported)

    def test_batch_prefers_a_words_own_dictionary_entry(self):
        sys.path.insert(0, str(ROOT / 'tools'))
        from fetch_sign_batch import choose
        row = lambda title, video, source='ISLRTC': {'Title': title, 'URL': 'https://www.youtube.com/watch?v=' + video, 'Domain': '', 'Source': source}
        index = [row('Hard, difficult', 'a' * 11), row('Difficult (sign 2)', 'b' * 11), row('Difficult (sign 1)', 'c' * 11),
                 row('Difficult explanation 1', 'd' * 11), row('Tea', 'e' * 11, 'WinVinaya')]
        picked, missing = choose(index, ['difficult', 'tea', 'hello'], {'hello'})
        self.assertEqual([p['video_id'] for p in picked], ['c' * 11])
        self.assertEqual(missing, ['tea'])


if __name__ == '__main__':
    unittest.main()
