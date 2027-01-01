"""The public website has no server, so its engine must work on plain Python alone."""
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'models'), str(ROOT / 'tools')]

SCRIPT = '''
import json, sys
sys.path.insert(0, sys.argv[1])
import web_engine
motions = sys.argv[2]
web_engine.start(json.dumps(json.loads(sys.argv[3])))
results = []
for text, mode in json.loads(sys.argv[4]):
    planned = json.loads(web_engine.plan(text, mode, "auto"))
    if not planned["plan"]["can_render"]:
        results.append({"plan": planned["plan"]["status"]})
        continue
    files = [open(motions + "/" + "-".join(word.split()) + ".json", encoding="utf-8").read() for word in planned["need"]]
    results.append(json.loads(web_engine.render("[" + ",".join(files) + "]")))
print(json.dumps({"results": results, "extra": [name for name in ("numpy", "bpy", "spacy", "fastapi") if name in sys.modules]}))
'''


class WebsiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from build_site import ENGINE
        cls.folder = tempfile.TemporaryDirectory()
        bundle = Path(cls.folder.name) / 'engine.zip'
        with zipfile.ZipFile(bundle, 'w') as out:
            for pattern in ENGINE:
                for file in ROOT.glob(pattern):
                    out.write(file, file.relative_to(ROOT / 'models'))
        zipfile.ZipFile(bundle).extractall(cls.folder.name)
        words = json.dumps(['i', 'sorry', 'hello', 'my', 'friend', 'good', 'wedding'])
        texts = json.dumps([['I am sorry', 'grammar'], ['hello blorp wedding', 'vocabulary'], ['We are at the temple', 'grammar'], ['water', 'vocabulary']])
        # -S -I hides every installed package, as in the browser.
        run = subprocess.run([sys.executable, '-S', '-I', '-c', SCRIPT, cls.folder.name, str(ROOT / 'models/signs/motions/auto'), words, texts],
                             capture_output=True, text=True, env={k: v for k, v in os.environ.items() if k != 'SIGNIFY_MOTION_SOURCE'})
        if run.returncode:
            raise AssertionError(run.stderr)
        cls.output = json.loads(run.stdout)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_needs_no_installed_package(self):
        self.assertEqual(self.output['extra'], [])

    def test_sentence_becomes_valid_avatar_motion(self):
        motion, animation = self.output['results'][0]['motion'], self.output['results'][0]['animation']
        self.assertEqual([e['word'] for e in animation['timeline']], ['i', 'sorry'])
        self.assertTrue(all(e['motion_source'] == 'auto' for e in animation['timeline']))
        self.assertEqual(len(motion['bones']), 44)
        self.assertEqual(len(motion['frames']), animation['frame_count'])
        for frame in motion['frames']:
            for i in range(0, 176, 4):
                self.assertAlmostEqual(math.hypot(*frame['rotations'][i:i + 4]), 1, places=4)

    def test_unknown_words_rest_and_are_reported(self):
        self.assertEqual(self.output['results'][1]['animation']['signs_missing'], ['blorp'])

    def test_unsupported_sentence_returns_a_plan(self):
        self.assertIn('plan', self.output['results'][2])

    def test_hand_built_sign_is_used_when_no_converted_one_is_offered(self):
        entry = self.output['results'][3]['animation']['timeline'][0]
        self.assertFalse(entry['unsupported'])
        self.assertNotIn('motion_source', entry)

    def test_visitor_reviews_are_checked_before_merging(self):
        from import_reviews import merge
        saved = {'sorry': {'decision': 'approve', 'signer': True, 'date': '2027-01-01'}}
        incoming = {'sorry': {'decision': 'reject', 'signer': False, 'date': '2027-02-01'}, 'hello': {'decision': 'fix', 'date': '2027-01-02', 'note': 'x' * 900, 'extra': 1},
                    'nope': {'decision': 'fix', 'date': '2027-01-02'}, 'water': {'decision': 'delete', 'date': '2027-01-02'}}
        self.assertEqual(merge(saved, incoming, {'sorry', 'hello', 'water'}), ['hello'])
        self.assertEqual((len(saved['hello']['note']), sorted(saved['hello'])), (500, ['date', 'decision', 'note', 'reviewer', 'signer']))

    def test_review_email_is_read_back(self):
        from import_reviews import merge, read_email
        text = 'Hello,\n> Reviewer: Asha\n> Fluent ISL signer: yes\n>\n> - sorry: Needs fixing | Thumb should\n> touch the chin\n> - thank you: Approved\n\nRegards'
        signs, saved = read_email(text, '2027-01-02'), {}
        self.assertEqual(signs['sorry'], {'decision': 'fix', 'note': 'Thumb should touch the chin', 'date': '2027-01-02', 'reviewer': 'Asha', 'signer': True})
        self.assertEqual(merge(saved, signs, {'sorry', 'thank you'}), ['sorry', 'thank you'])


if __name__ == '__main__':
    unittest.main()
