"""Sentences move without stopping between signs and keep one tone."""
import math
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'models'))
from animation.sentence_flow import NEGATIVE, TONES, compose, gap  # noqa: E402
from backend.app.blender_service import BlenderService  # noqa: E402
from pipeline.render_pipeline import _even_pace  # noqa: E402
from pipeline.sentence_tone import TONES as NAMES, detect_tone, strip_cues  # noqa: E402
from signs.motion_files import MOTIONS, load, slug, to_sign  # noqa: E402


def items(words, **extra):
    result = []
    for word in words.split():
        data = load(MOTIONS / 'auto' / f'{slug(word)}.json')
        result.append({'sign': to_sign(data), 'active': tuple(data['active']), **extra})
    return result


class FlowTests(unittest.TestCase):
    def test_hands_do_not_stop_or_drop_between_signs(self):
        for words in ('i tea drink', 'you home go', 'my uncle rice eat', 'sorry friend come home'):
            frames, spans = compose(items(words))
            speed = [gap(a, b) * 30 for a, b in zip(frames, frames[1:])]
            for before, after in zip(spans, spans[1:]):
                bridge = range(before['end'], after['start'])
                self.assertLessEqual(len(bridge), 14, words)
                self.assertGreater(max(speed[i] for i in bridge), .15, words)
                lifted = [max(f.left_arm.wrist_target[2], f.right_arm.wrist_target[2]) for f in frames[before['end']:after['start'] + 1]]
                self.assertGreater(min(lifted), 1.05, words)  # Hands at rest hang at .91 m.
            self.assertLess(max(speed), 3.2, words)
            still = longest = 0
            for value in speed[spans[0]['start'] + 12:spans[-1]['end'] - 12]:
                still = still + 1 if value < .08 else 0
                longest = max(longest, still)
            self.assertLessEqual(longest, 15, words)

    def test_stream_starts_and_ends_at_rest_with_valid_hands(self):
        frames, _ = compose(items('my wife beautiful'))
        self.assertLess(gap(frames[0], frames[-1]), .05)
        for frame in frames:
            for arm in (frame.left_arm, frame.right_arm):
                self.assertAlmostEqual(math.hypot(*arm.finger_direction), 1, places=3)
                self.assertAlmostEqual(sum(a * b for a, b in zip(arm.finger_direction, arm.palm_normal)), 0, places=2)

    def test_tone_replaces_a_clashing_face_and_spans_the_sentence(self):
        plain, _ = compose(items('i sad'))
        joking, _ = compose(items('i sad', tone='playful', tone_strength=1))
        worst = lambda frames: max(max(f.face.get(c, 0) for c in NEGATIVE) for f in frames)
        self.assertGreater(worst(plain), .7)
        self.assertLess(worst(joking), .2)
        middle = joking[len(joking) // 5:-len(joking) // 5]
        self.assertGreater(min(f.face.get('smile', 0) for f in middle), .4)

    def test_every_tone_can_be_played(self):
        self.assertEqual(set(NAMES), set(TONES))
        for name in NAMES:
            frames, _ = compose(items('i happy', tone=name, tone_strength=1))
            self.assertTrue(all(0 <= v <= 1 for f in frames for v in f.face.values()))


class ToneTests(unittest.TestCase):
    def test_detection(self):
        for text, name in (('Sorry haha.', 'playful'), ('I am sorry 😂', 'playful'), ('I am very sad.', 'sad'), ('I am not happy.', 'sad'),
                           ('I am angry!', 'angry'), ('Sorry.', None), ('I am not sad.', None), ('Today I go to market.', None), ('I like lollipop.', None)):
            self.assertEqual((detect_tone(text) or {}).get('name'), name, text)
        self.assertEqual(strip_cues('Sorry, haha.'), 'Sorry.')

    def test_plan_carries_the_tone_and_choice_wins(self):
        with patch.dict(os.environ, {'SIGNIFY_MOTION_SOURCE': 'auto'}):
            plan = BlenderService().plan_text('I am sorry haha.')
            self.assertTrue(plan['can_render'])
            self.assertEqual({u['tone']['name'] for u in plan['units']}, {'playful'})
            chosen = BlenderService().plan_text('I am sorry haha.', tone='sad')
            self.assertEqual({u['tone']['name'] for u in chosen['units']}, {'sad'})
            neutral = BlenderService().plan_text('I am sorry haha.', tone='neutral')
            self.assertFalse(any('tone' in u for u in neutral['units']))
            two = BlenderService().plan_text('I am happy. My mother is sad.')
            self.assertEqual([u['tone']['name'] for u in two['units']], ['happy', 'happy', 'sad', 'sad', 'sad'])

    def test_video_playback_speed_is_even_inside_a_clause(self):
        entry = lambda a, b, s, e: {'flow': True, 'grammar_clause_id': 0, 'start_frame': a, 'end_frame': b, 'source_start': s, 'source_end': e}
        timeline = [entry(1, 31, 0, 1), entry(31, 121, 1, 2)]
        _even_pace(timeline)
        speeds = [(t['end_frame'] - t['start_frame']) / (t['source_end'] - t['source_start']) for t in timeline]
        self.assertAlmostEqual(speeds[0], speeds[1])
        self.assertEqual((timeline[0]['source_start'], timeline[1]['source_end']), (0, 2))


if __name__ == '__main__':
    unittest.main()
