"""New words in sentences, and review decisions that hold signs back."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'models'))
from backend.app.main import app
from pipeline.isl_grammar import build_isl_plan
from signs import motion_files

AUTO = {'SIGNIFY_MOTION_SOURCE': 'auto'}


class DecisionCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'review_decisions.json'
        patcher = patch.object(motion_files, 'DECISIONS', self.path)
        patcher.start()
        self.addCleanup(patcher.stop)


class NewWordGrammarTests(DecisionCase):
    def can_render(self, text, environment=AUTO):
        with patch.dict(os.environ, environment):
            return build_isl_plan(text)['can_render']

    def test_new_words_work_in_supported_sentences(self):
        for text in ('I drink tea.', 'Today I go to market.', 'My uncle eats rice.', 'I am tired.', 'Tomorrow I travel.', 'Are you sick?'):
            self.assertTrue(self.can_render(text), text)

    def test_new_words_need_the_switch(self):
        self.assertFalse(self.can_render('I drink tea.', {'SIGNIFY_MOTION_SOURCE': ''}))
        self.assertTrue(self.can_render('I want apple.', {'SIGNIFY_MOTION_SOURCE': ''}))

    def test_wrong_meanings_and_unsupported_patterns_stay_blocked(self):
        for text in ('I wash shirt.', 'My mother is old.', 'I go to tea.', 'I ask teacher.', 'I want new phone.'):
            self.assertFalse(self.can_render(text), text)

    def test_held_back_sign_leaves_sentences(self):
        self.path.write_text(json.dumps({'signs': {'tea': {'decision': 'fix'}}}), encoding='utf-8')
        self.assertFalse(self.can_render('I drink tea.'))
        self.assertTrue(self.can_render('I eat rice.'))


class ReviewApiTests(DecisionCase):
    def setUp(self):
        super().setUp()
        self.client = TestClient(app)

    def test_decision_round_trip(self):
        find = lambda: next(s for s in self.client.get('/api/signs').json()['signs'] if s['slug'] == 'tea')
        self.assertTrue(find()['in_use'] and find()['new'] and find()['review'] is None)
        saved = self.client.post('/api/signs/tea/review', json={'decision': 'reject', 'note': 'wrong', 'reviewer': 'A', 'signer': True})
        self.assertEqual(saved.status_code, 200)
        self.assertFalse(find()['in_use'])
        self.assertTrue(find()['review']['signer'])
        self.assertNotIn('tea', motion_files.available_words('auto'))
        self.client.post('/api/signs/tea/review', json={'decision': 'clear'})
        self.assertTrue(find()['in_use'])

    def test_video_can_be_seeked(self):
        clip = Path(self.path.parent) / 'clip.mp4'
        clip.write_bytes(b'0123456789')
        with patch('backend.app.sign_review.clip_path', return_value=clip):
            get = lambda value: self.client.get('/api/signs/tea/video', headers={'Range': value})
            self.assertEqual((get('bytes=2-4').status_code, get('bytes=2-4').content), (206, b'234'))
            self.assertEqual((get('bytes=7-').content, get('bytes=-2').content), (b'789', b'89'))
            self.assertEqual(get('bytes=50-').status_code, 416)

    def test_approval_cannot_release_a_red_sign(self):
        self.client.post('/api/signs/plate/review', json={'decision': 'approve'})
        self.assertNotIn('plate', motion_files.available_words('auto'))

    def test_bad_requests_are_refused(self):
        self.assertEqual(self.client.post('/api/signs/tea/review', json={'decision': 'maybe'}).status_code, 422)
        for slug in ('not-a-sign', '..%2F..%2Frig_rest', 'TEA'):
            self.assertEqual(self.client.post(f'/api/signs/{slug}/review', json={'decision': 'approve'}).status_code, 404)
            self.assertEqual(self.client.get(f'/api/signs/{slug}/video').status_code, 404)
        self.assertFalse(self.path.exists())


if __name__ == '__main__':
    unittest.main()
